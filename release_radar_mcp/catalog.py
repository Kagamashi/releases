"""The tracked-tool catalogue, and turning what an agent typed into one of its entries.

`Catalog` reads the artefacts the pipeline already commits - `sources.yaml` for the
catalogue, `docs/data/releases.json` for the releases and `docs/data/status.json` for
when each source was last checked - so in a checkout a tool call costs a dict lookup,
not a network round trip, an API token or a rate-limit budget. An installed server has
no checkout; `remote.py` gives it the same data from the published site.
"""

from __future__ import annotations

import difflib
import logging
import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from freshener.config import Config, load_config
from freshener.models import ReleaseItem, Source
from freshener.store import Store, load_json, parse_iso, retained_for

from .versions import normalize

log = logging.getLogger(__name__)

# How many candidates to name when a query is ambiguous or missed.
SUGGESTIONS = 6

# The pipeline statuses that mean upstream answered. "not_modified" is a 304: a
# real check that confirmed there is nothing new.
CHECKED = ("ok", "not_modified")
FAILED = "error"


class ResolutionError(LookupError):
    """A tool name could not be resolved to exactly one tracked source."""


class CatalogueUnavailable(RuntimeError):
    """There is no catalogue to answer from: no network, no cache, no snapshot."""


@dataclass(frozen=True)
class SourceCheck:
    """The pipeline's most recent attempt to check one source.

    The pipeline stamps an attempt whether or not it worked, and a failed one leaves
    the old releases in place. So the time of a failure is kept apart: it must never
    be reported as the time the data was last known to be current.
    """

    attempted_at: datetime | None = None
    failed: bool = False

    @property
    def checked_at(self) -> datetime | None:
        """When upstream was last seen to answer, or None when that is not known."""
        return None if self.failed else self.attempted_at


@dataclass(frozen=True)
class Snapshot:
    """An immutable view of the catalogue, rebuilt when the data files change."""

    config: Config
    releases_by_source: dict[str, list[ReleaseItem]]
    checks: dict[str, SourceCheck]

    def sources(self) -> list[Source]:
        return self.config.enabled_sources()

    def latest(self, source_id: str) -> ReleaseItem | None:
        return newest_version(self.releases_by_source.get(source_id) or [])

    def check(self, source_id: str) -> SourceCheck:
        return self.checks.get(source_id) or SourceCheck()

    def permalink(self, item: ReleaseItem) -> str:
        base = self.config.base_url
        return f"{base}/{item.path}" if base else item.path


def load_checks(path: Path) -> dict[str, SourceCheck]:
    """Read `status.json`, keeping whatever is usable and never raising."""
    try:
        data = load_json(path)
    except (OSError, ValueError) as exc:
        log.warning("cannot read %s: %s", path, exc)
        return {}
    return parse_checks(data, str(path))


def parse_checks(data: Any, origin: str) -> dict[str, SourceCheck]:
    """The check times in a parsed `status.json`. `origin` only names it in the log.

    A source with no entry stays absent rather than inheriting the run's own time:
    `fetch --source <id>` rewrites this file with only the sources it touched, so
    absence means "the last run did not check this". The run's time stands in only
    for a source that run did cover but whose own timestamp is unreadable.
    """
    if not isinstance(data, dict) or not isinstance(data.get("sources"), dict):
        log.warning("%s is missing or malformed; check times are unknown", origin)
        return {}

    run_at = _moment(data.get("checked_at"))
    checks: dict[str, SourceCheck] = {}
    for source_id, entry in data["sources"].items():
        # An outcome we do not recognise is neither a success nor a failure: leave the
        # source out, so it reads as unknown.
        if not isinstance(entry, dict) or entry.get("status") not in (*CHECKED, FAILED):
            continue
        checks[source_id] = SourceCheck(
            attempted_at=_moment(entry.get("checked_at")) or run_at,
            failed=entry["status"] == FAILED,
        )
    return checks


def _moment(value: Any) -> datetime | None:
    return parse_iso(value) if isinstance(value, str) else None


def newest_version(items: list[ReleaseItem]) -> ReleaseItem | None:
    """The release to call "latest" out of a source's releases, given newest first.

    That is the highest stable version, not the most recent publication. A project that
    maintains several series ships backports: Elasticsearch 8.19.27 came out after 9.6.0,
    and answering 8.19.27 would send people the wrong way. A pre-release counts only when
    there is nothing else, and the date decides only when there are no versions to compare.
    """
    versions = [(version, item) for item in items if (version := normalize(item.version))]
    if not versions:
        return items[0] if items else None
    candidates = [pair for pair in versions if not pair[0].is_prerelease] or versions
    return max(candidates, key=lambda pair: pair[0])[1]


def group_by_source(items: Iterable[ReleaseItem]) -> dict[str, list[ReleaseItem]]:
    """Releases keyed by source id, newest first."""
    by_source: dict[str, list[ReleaseItem]] = {}
    for item in items:
        by_source.setdefault(item.source_id, []).append(item)
    for group in by_source.values():
        group.sort(key=lambda i: i.published_at, reverse=True)
    return by_source


class Catalog:
    """Loads the catalogue once and reloads it when the committed data changes.

    The stdio server is usually short-lived, but a streamable-HTTP deployment can
    outlive several pipeline runs. Stamping the snapshot against the mtimes of the
    files it was built from keeps a long-running process from serving yesterday's
    answers, without putting a stat-and-parse on every call.
    """

    def __init__(self, root: Path | str | None = None) -> None:
        self._root = Path(root) if root else None
        self._lock = threading.Lock()
        self._snapshot: Snapshot | None = None
        self._stamp: tuple[float, ...] = ()

    # -- loading ---------------------------------------------------------------
    def _watched(self, cfg: Config) -> tuple[Path, ...]:
        return (
            cfg.paths.root / "sources.yaml",
            cfg.paths.root / "settings.yaml",
            cfg.paths.releases_json,
            cfg.paths.history_json,
            cfg.paths.status_json,
        )

    @staticmethod
    def _mtimes(paths: tuple[Path, ...]) -> tuple[float, ...]:
        return tuple(p.stat().st_mtime if p.exists() else 0.0 for p in paths)

    def snapshot(self) -> Snapshot:
        with self._lock:
            cfg = load_config(self._root)
            stamp = self._mtimes(self._watched(cfg))
            if self._snapshot is not None and stamp == self._stamp:
                return self._snapshot

            by_source = group_by_source(retained_for(Store.load(cfg), cfg))
            self._snapshot = Snapshot(
                config=cfg,
                releases_by_source=by_source,
                checks=load_checks(cfg.paths.status_json),
            )
            self._stamp = stamp
            log.info(
                "catalogue loaded: %d sources, %d releases",
                len(cfg.enabled_sources()),
                sum(len(v) for v in by_source.values()),
            )
            return self._snapshot

    # -- resolution ------------------------------------------------------------
    def resolve(self, query: str) -> tuple[Source, Snapshot]:
        """Turn a free-text tool name into exactly one tracked source.

        Matching runs widest-last, and the first tier that yields anything wins, so
        an exact id is never beaten by a substring. A tier that yields several
        candidates is an error, not a coin flip: an agent acting on the wrong tool's
        version is worse than one told to be more specific.
        """
        snap = self.snapshot()
        needle = (query or "").strip().lower()
        if not needle:
            raise ResolutionError("No tool name given. Call `list_tools` to see what is tracked.")

        sources = snap.sources()
        tiers = (
            [s for s in sources if s.id.lower() == needle],
            [s for s in sources if s.repo and s.repo.lower() == needle],
            [s for s in sources if s.repo and s.repo.lower().split("/")[-1] == needle],
            [s for s in sources if s.name.lower() == needle],
            [s for s in sources if s.display_vendor.lower() == needle],
            [s for s in sources if needle in {t.lower() for t in s.tags}],
            # Category last among the exact tiers. "k8s" and "iac" are how people
            # actually talk, and a list of the seven Kubernetes-adjacent tools is a
            # far better answer than "not tracked".
            [s for s in sources if s.category.lower() == needle],
            [s for s in sources if needle in s.id.lower() or needle in s.name.lower()],
        )
        for tier in tiers:
            if len(tier) == 1:
                return tier[0], snap
            if len(tier) > 1:
                ids = sorted(s.id for s in tier)
                shown = ", ".join(ids[:SUGGESTIONS])
                more = f" (and {len(ids) - SUGGESTIONS} more)" if len(ids) > SUGGESTIONS else ""
                raise ResolutionError(
                    f"{query!r} matches several tracked tools: {shown}{more}. "
                    "Call it again with one of those ids."
                )

        close = self._close(needle, sources)
        hint = (
            f"Did you mean: {', '.join(close)}? "
            if close
            else "No tracked tool has a similar name. "
        )
        raise ResolutionError(
            f"{query!r} is not tracked. {hint}Call `list_tools` for the full catalogue."
        )

    @staticmethod
    def _close(needle: str, sources: list[Source]) -> list[str]:
        pool = {s.id: s.id for s in sources}
        pool.update({s.name.lower(): s.id for s in sources})
        hits = difflib.get_close_matches(needle, list(pool), n=SUGGESTIONS, cutoff=0.5)
        # Preserve order while dropping the duplicates an id/name collision creates.
        return list(dict.fromkeys(pool[h] for h in hits))
