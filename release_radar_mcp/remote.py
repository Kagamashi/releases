"""The catalogue for an installed server: the published site, cached on disk.

A checkout has `sources.yaml` and `docs/data/` next to the code and reads them from
there, without the network. A wheel has neither, and a copy frozen into it would be
out of date the day after it was published. So an installed server reads the same
JSON the site serves:

    GET {site}/data/status.json       when each source was last checked
    GET {site}/data/releases.json     the sources and their releases

At most once per TTL, with a conditional request, and from the cache in between. When
the site cannot be reached the cached copy answers, however old. The snapshot bundled
in the wheel is used only when there is no cached copy either. None of this needs to
be announced separately: `checked_at` comes from the same data, so old data says so.
"""

from __future__ import annotations

import copy
import json
import logging
import os
import sys
import tempfile
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

from freshener.config import DEFAULT_SETTINGS, Config, Paths
from freshener.http_client import FetchContext, NotModified, SourceError
from freshener.models import ReleaseItem, Source
from freshener.store import SCHEMA_VERSION, iso, parse_iso

from .catalog import Catalog, CatalogueUnavailable, Snapshot, group_by_source, parse_checks
from .eol import RETRY_AFTER, TIMEOUT

log = logging.getLogger(__name__)

SITE_URL = "https://kagamashi.github.io/release-radar"
BUNDLED = Path(__file__).resolve().parent / "snapshot"
CACHE_FILE = "catalogue.json"
CACHE_FORMAT = 1

# The data changes once a day. Asking once an hour means a new release shows up within
# the hour, and nearly every one of those requests is answered with an empty 304.
DEFAULT_TTL_HOURS = 1.0


def default_cache_dir() -> Path:
    """Where this platform keeps per-user caches, unless RELEASE_RADAR_CACHE_DIR says."""
    override = os.environ.get("RELEASE_RADAR_CACHE_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    try:
        if sys.platform == "win32":
            base = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Caches"
        else:
            base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    except RuntimeError:  # a container user without a home directory
        base = tempfile.gettempdir()
    return Path(base) / "release-radar-mcp"


def _ttl_seconds() -> float:
    raw = os.environ.get("RELEASE_RADAR_CATALOG_TTL_HOURS", "").strip()
    try:
        return max(0.0, float(raw)) * 3600 if raw else DEFAULT_TTL_HOURS * 3600
    except ValueError:
        log.warning(
            "RELEASE_RADAR_CATALOG_TTL_HOURS=%r is not a number - using %s", raw, DEFAULT_TTL_HOURS
        )
        return DEFAULT_TTL_HOURS * 3600


@dataclass(frozen=True)
class _Copy:
    """One consistent download: both documents and the validators they came with.

    Kept and written as a unit, so an ETag can never be paired with a body it does not
    describe, nor a check time with releases older than it.
    """

    releases: dict[str, Any]
    status: Any
    fetched_at: datetime
    http: dict[str, Any] = field(default_factory=dict)


class RemoteCatalog(Catalog):
    """A `Catalog` that reads the published site instead of a checkout."""

    def __init__(
        self,
        site_url: str = SITE_URL,
        *,
        cache_dir: Path | None = None,
        bundled: Path = BUNDLED,
        session: requests.Session | None = None,
    ) -> None:
        super().__init__()
        self._site = site_url.rstrip("/")
        self._cache_dir = cache_dir or default_cache_dir()
        self._bundled = bundled
        self._session = session or requests.Session()
        self._held: _Copy | None = None
        # Due when either clock says so. The monotonic one may stand still while a laptop
        # sleeps; the wall clock can be set back.
        self._recheck_at = 0.0
        self._recheck_wall = 0.0

    def snapshot(self) -> Snapshot:
        with self._lock:
            due = time.monotonic() >= self._recheck_at or time.time() >= self._recheck_wall
            if self._snapshot is not None and not due:
                return self._snapshot
            self._snapshot, wait = self._load()
            self._recheck_at = time.monotonic() + wait
            self._recheck_wall = time.time() + wait
            return self._snapshot

    # -- choosing a copy -------------------------------------------------------
    def _load(self) -> tuple[Snapshot, float]:
        """The best catalogue available now, and how long to keep it in seconds."""
        ttl = _ttl_seconds()
        held = self._newest_held()
        if held is not None:
            age = (datetime.now(UTC) - held.fetched_at).total_seconds()
            # A negative age means the clock moved; the copy's age is then unknown.
            if 0 <= age < ttl:
                self._held = held
                return self._parse(held), ttl - age

        try:
            fresh = self._download(held)
            snapshot = self._parse(fresh)
        except (SourceError, ValueError) as exc:
            return self._fall_back(held, exc), RETRY_AFTER

        self._held = fresh
        self._write_cache(fresh)
        return snapshot, ttl

    def _newest_held(self) -> _Copy | None:
        """The newer of the copy in memory and the one on disk.

        Another server process may have refreshed the file, and this one may have been
        unable to write it.
        """
        copies = [c for c in (self._held, self._read_cache()) if c is not None]
        return max(copies, key=lambda c: c.fetched_at, default=None)

    def _fall_back(self, held: _Copy | None, exc: Exception) -> Snapshot:
        if held is not None:
            self._held = held
            log.warning(
                "could not refresh the catalogue (%s); using the copy from %s",
                exc,
                iso(held.fetched_at),
            )
            return self._parse(held)
        try:
            bundled = _Copy(
                releases=_read_json(self._bundled / "releases.json"),
                status=_read_json(self._bundled / "status.json"),
                fetched_at=datetime.now(UTC),
            )
            snapshot = self._parse(bundled)
        except (OSError, ValueError) as bundled_exc:
            log.error("the bundled snapshot is unusable: %s", bundled_exc)
            raise CatalogueUnavailable(
                f"The release catalogue could not be downloaded ({exc}) and there is no "
                "saved copy to fall back on. Try again once the network is back."
            ) from exc
        log.warning(
            "could not download the catalogue (%s) and nothing is cached; using the "
            "snapshot bundled with this version, which may be months old",
            exc,
        )
        return snapshot

    # -- network ---------------------------------------------------------------
    def _download(self, held: _Copy | None) -> _Copy:
        ctx = FetchContext(
            session=self._session,
            timeout=TIMEOUT,
            cache=copy.deepcopy(held.http) if held else {},
        )
        # Status first. If the site is republished between the two requests, the check
        # time is then older than the releases. The other way round, old releases would
        # be presented as freshly checked.
        status = held.status if held else None
        try:
            status = self._get(ctx, "status", status)
        except (SourceError, ValueError) as exc:
            if isinstance(exc.__cause__, requests.RequestException):
                raise  # no connection: do not wait for a second timeout
            log.warning("no usable check times (%s); keeping the previous ones", exc)
            self._keep_validators(ctx, held, "status")
        releases = self._get(ctx, "releases", held.releases if held else None)
        # The CDN caches the two files separately, so the order alone is not enough.
        if _older_than_its_status(releases, status):
            log.warning("the site served older releases than its check times; not pairing them")
            unchanged = held and held.releases.get("generated_at") == releases.get("generated_at")
            status = held.status if held and unchanged else None
            self._keep_validators(ctx, held if unchanged else None, "status")
        return _Copy(releases=releases, status=status, fetched_at=datetime.now(UTC), http=ctx.cache)

    def _get(self, ctx: FetchContext, name: str, held: Any) -> Any:
        url = f"{self._site}/data/{name}.json"
        try:
            payload = ctx.get(url, cache_key=name).json()
        except NotModified:
            log.debug("%s: not modified", url)
            return held
        if not isinstance(payload, dict):
            raise ValueError(f"{url} did not return a JSON object")
        log.debug("%s: downloaded", url)
        return payload

    @staticmethod
    def _keep_validators(ctx: FetchContext, held: _Copy | None, name: str) -> None:
        """Undo the ETag of a body that was not kept, or the next 304 would lie."""
        ctx.cache.pop(name, None)
        if held and name in held.http:
            ctx.cache[name] = held.http[name]

    # -- disk ------------------------------------------------------------------
    @property
    def cache_path(self) -> Path:
        return self._cache_dir / CACHE_FILE

    def _read_cache(self) -> _Copy | None:
        try:
            data = _read_json(self.cache_path)
            # The URL is part of the identity: an ETag means nothing on another site.
            if data.get("format") != CACHE_FORMAT or data.get("site") != self._site:
                return None
            fetched_at = parse_iso(data["fetched_at"])
            if fetched_at is None:
                raise ValueError("unreadable fetched_at")
            held = _Copy(
                releases=data["releases"],
                status=data["status"],
                fetched_at=fetched_at,
                http={name: dict(entry) for name, entry in data["http"].items()},
            )
            self._parse(held)  # an unusable copy is no copy
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            log.warning("ignoring the cached catalogue in %s: %s", self.cache_path, exc)
            return None
        return held

    def _write_cache(self, fresh: _Copy) -> None:
        payload = {
            "format": CACHE_FORMAT,
            "site": self._site,
            "fetched_at": iso(fresh.fetched_at),
            "http": fresh.http,
            "status": fresh.status,
            "releases": fresh.releases,
        }
        # Several MCP hosts may each run a server over this one file, so it is replaced
        # in one step and never seen half-written.
        try:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            handle, temp = tempfile.mkstemp(dir=self._cache_dir, prefix=CACHE_FILE, suffix=".tmp")
            try:
                with os.fdopen(handle, "w", encoding="utf-8") as out:
                    json.dump(payload, out, ensure_ascii=False)
                os.replace(temp, self.cache_path)
            except BaseException:
                Path(temp).unlink(missing_ok=True)
                raise
        except (OSError, ValueError) as exc:  # ValueError: text that UTF-8 cannot hold
            log.warning("could not write %s: %s", self.cache_path, exc)

    # -- parsing ---------------------------------------------------------------
    def _parse(self, held: _Copy) -> Snapshot:
        """Build the snapshot, raising ValueError for anything that is not our data."""
        data = held.releases
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            found = data.get("schema_version") if isinstance(data, dict) else None
            raise ValueError(
                f"the catalogue has schema version {found!r} and this release reads "
                f"{SCHEMA_VERSION}; a newer release-radar-mcp may be needed"
            )
        try:
            sources = [_source(entry) for entry in data["sources"]]
            items = [_release(entry) for entry in data["releases"]]
            categories = list(data.get("categories") or [])
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"the catalogue is malformed: {exc!r}") from exc
        if not sources or not items:
            raise ValueError("the catalogue is empty")

        config = Config(
            settings={
                **DEFAULT_SETTINGS,
                "site": {**DEFAULT_SETTINGS["site"], "base_url": self._site},
                "categories": categories,
            },
            sources=sources,
            subscribers=[],
            # Nothing here is a project. The root only decides where the endoflife.date
            # cache goes: state/ under the cache directory, not under site-packages.
            paths=Paths(root=self._cache_dir),
        )
        # No retention pass: the published file is already trimmed, and trimming it again
        # by today's date would only make an old copy worse.
        return Snapshot(
            config=config,
            releases_by_source=group_by_source(items),
            checks=parse_checks(held.status, f"{self._site}/data/status.json"),
        )


def _older_than_its_status(releases: dict[str, Any], status: Any) -> bool:
    """Whether the check times belong to a later releases.json than this one."""
    if not isinstance(status, dict):
        return False
    expected, found = status.get("releases_generated_at"), releases.get("generated_at")
    # Both are written by `iso`, so they sort as text. A site without the field says nothing.
    return isinstance(expected, str) and isinstance(found, str) and found < expected


# The tools sort, compare and print these without looking at them again, so a wrong type
# has to be found here, while there is still a good copy to keep.
def _text(entry: dict[str, Any], *names: str) -> None:
    for name in names:
        if not isinstance(entry[name], str):
            raise TypeError(f"{name} is not text: {entry[name]!r}")


def _texts(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise TypeError(f"not a list of texts: {value!r}")
    return value


def _source(entry: dict[str, Any]) -> Source:
    optional = {name: entry.get(name) or "" for name in ("vendor", "link", "repo", "eol_product")}
    _text(entry, "id", "name", "kind", "category")
    _text(optional, *optional)
    return Source(
        id=entry["id"],
        name=entry["name"],
        kind=entry["kind"],
        category=entry["category"],
        vendor=optional["vendor"],
        tags=_texts(entry.get("tags") or []),
        homepage=optional["link"],
        repo=optional["repo"],
        eol_product=optional["eol_product"],
    )


def _release(entry: dict[str, Any]) -> ReleaseItem:
    item = ReleaseItem.from_dict(entry)
    _text(vars(item), "id", "source_id", "version", "title", "url", "slug", "risk", "body")
    _text(vars(item), "published_at")
    _texts(item.tags)
    if parse_iso(item.published_at) is None:
        raise TypeError(f"published_at is not a time: {item.published_at!r}")
    if not isinstance(item.flags, dict) or not isinstance(item.summary, dict | None):
        raise TypeError(f"{item.id}: flags or summary is not an object")
    return item


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def open_catalog() -> Catalog:
    """A checkout's own files when there is a checkout, the published site otherwise."""
    root = os.environ.get("FRESHENER_ROOT")
    if root:
        return Catalog(root)
    checkout = Path(__file__).resolve().parent.parent
    if (checkout / "sources.yaml").is_file() and (checkout / "docs" / "data").is_dir():
        return Catalog(checkout)
    return RemoteCatalog()
