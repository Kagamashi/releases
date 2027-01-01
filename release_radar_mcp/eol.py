"""endoflife.date lookups: is the version someone is running still supported?

API v1, documented at https://endoflife.date/docs/api/v1/ :

    GET /api/v1/products/                 index: name, aliases, label, category
    GET /api/v1/products/{name}/          releases[] with isEol / eolFrom /
                                          isMaintained / isLts / latest{name,date}

endoflife.date is a free, community-run service. We are polite about it: one
process-wide session, conditional requests via the pipeline's existing ETag
plumbing, and an on-disk cache with a day-long TTL, so a busy agent costs it at
most one request per product per day. A failure here never fails a tool call -
the EOL field simply comes back null - and when the connection itself fails, the
next few minutes of calls do not wait for it again.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import requests

from freshener.config import Config
from freshener.http_client import FetchContext, NotModified, SourceError
from freshener.models import Source
from freshener.store import load_json, save_json

from .versions import normalize

log = logging.getLogger(__name__)

API = "https://endoflife.date/api/v1"
DEFAULT_TTL_HOURS = 24.0
# To connect, and to wait for data. Connecting is tried once per address a host has, so
# on a network that drops packets the first number is multiplied by four or eight.
TIMEOUT = (3, 10)
# How long to leave the network alone after a connection failed.
RETRY_AFTER = 300.0

# `eol_product: none` in sources.yaml - someone checked, and there is no entry.
NO_PRODUCT = "none"


def _ttl_hours() -> float:
    raw = os.environ.get("RELEASE_RADAR_EOL_TTL_HOURS", "").strip()
    try:
        return max(0.0, float(raw)) if raw else DEFAULT_TTL_HOURS
    except ValueError:
        log.warning(
            "RELEASE_RADAR_EOL_TTL_HOURS=%r is not a number - using %s", raw, DEFAULT_TTL_HOURS
        )
        return DEFAULT_TTL_HOURS


@dataclass(frozen=True)
class EolInfo:
    """The support status of the release cycle a given version belongs to."""

    product: str
    cycle: str
    is_eol: bool
    eol_from: str | None
    is_maintained: bool
    is_lts: bool
    latest_in_cycle: str | None
    link: str | None


class EolClient:
    """Cached endoflife.date client. Safe to share across tool calls."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.cache_path = cfg.paths.state / "eol_cache.json"
        self._lock = threading.Lock()
        self._session = requests.Session()
        self._cache: dict[str, Any] | None = None
        self._aliases: dict[str, str] | None = None
        self._retry_at = 0.0  # on the monotonic clock

    # -- cache -----------------------------------------------------------------
    def _load_cache(self) -> dict[str, Any]:
        if self._cache is None:
            self._cache = load_json(self.cache_path, {}) or {}
        return self._cache

    def _fresh(self, entry: dict[str, Any] | None) -> bool:
        if not entry or "fetched_at" not in entry:
            return False
        try:
            fetched = datetime.strptime(entry["fetched_at"], "%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError):
            return False
        age = datetime.now(UTC) - fetched.replace(tzinfo=UTC)
        return age.total_seconds() < _ttl_hours() * 3600

    def _store(self, key: str, payload: Any) -> None:
        cache = self._load_cache()
        cache[key] = {
            "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "payload": payload,
        }
        try:
            save_json(self.cache_path, cache)
        except OSError as exc:  # a read-only checkout must not break the server
            log.warning("could not write %s: %s", self.cache_path, exc)

    # -- fetching --------------------------------------------------------------
    def _get(self, url: str, cache_key: str) -> Any | None:
        cache = self._load_cache()
        entry = cache.get(cache_key)
        if self._fresh(entry):
            return entry["payload"]
        if time.monotonic() < self._retry_at:
            return entry["payload"] if entry else None

        # Reuse the pipeline's HTTP plumbing: conditional requests, a user agent
        # that identifies the software and nothing about its operator, and the
        # same timeout and error semantics the fetch stage has been running on.
        ctx = FetchContext(
            session=self._session,
            timeout=TIMEOUT,
            cache=cache.setdefault("_http", {}),
            use_cache=True,
        )
        try:
            payload = ctx.get(url, cache_key=f"eol:{cache_key}").json()
        except NotModified:
            # Nothing changed upstream; re-stamp what we already hold.
            if entry:
                self._store(cache_key, entry["payload"])
                return entry["payload"]
            return None
        except (SourceError, ValueError) as exc:
            log.warning("endoflife.date lookup failed for %s: %s", cache_key, exc)
            if isinstance(exc, ValueError):
                # The body was unreadable but its ETag is already recorded. Keeping
                # it would earn a 304 next time for a payload we never stored.
                ctx.cache.pop(f"eol:{cache_key}", None)
            if isinstance(exc.__cause__, requests.RequestException):
                self._retry_at = time.monotonic() + RETRY_AFTER
            # Stale beats nothing: an expired entry is still a real answer.
            return entry["payload"] if entry else None

        self._store(cache_key, payload)
        return payload

    # -- public API ------------------------------------------------------------
    def product_name(self, source: Source) -> str | None:
        """Which endoflife.date product, if any, covers this source."""
        declared = (source.eol_product or "").strip()
        if declared:
            return None if declared.lower() == NO_PRODUCT else declared
        index = self._alias_index()
        if index is None:
            # No index available (offline, first run): fall back to the plain id,
            # which is right for terraform, kubernetes, airflow and many others.
            return source.id
        for candidate in (source.id, source.name.lower(), source.id.replace("-", "")):
            if candidate in index:
                return index[candidate]
        return None

    def _alias_index(self) -> dict[str, str] | None:
        with self._lock:
            if self._aliases is not None:
                return self._aliases
            payload = self._get(f"{API}/products/", "index")
            if not isinstance(payload, dict):
                return None
            index: dict[str, str] = {}
            for product in payload.get("result", []) or []:
                name = product.get("name")
                if not name:
                    continue
                index[name] = name
                for alias in product.get("aliases") or []:
                    index.setdefault(alias, name)
                label = (product.get("label") or "").lower()
                if label:
                    index.setdefault(label, name)
            self._aliases = index
            return index

    def lookup(self, source: Source, version: str) -> EolInfo | None:
        """The support status of the cycle `version` belongs to, or None."""
        product = self.product_name(source)
        if not product:
            return None
        payload = self._get(f"{API}/products/{product}/", f"product:{product}")
        if not isinstance(payload, dict):
            return None
        releases = (payload.get("result") or {}).get("releases") or []
        cycle = _match_cycle(releases, version)
        if cycle is None:
            return None

        latest = cycle.get("latest") or {}
        return EolInfo(
            product=product,
            cycle=str(cycle.get("name", "")),
            is_eol=bool(cycle.get("isEol")),
            eol_from=cycle.get("eolFrom"),
            is_maintained=bool(cycle.get("isMaintained")),
            is_lts=bool(cycle.get("isLts")),
            latest_in_cycle=latest.get("name"),
            link=latest.get("link"),
        )


def _match_cycle(releases: list[dict[str, Any]], version: str) -> dict[str, Any] | None:
    """Find the release cycle a version falls into.

    Cycles are labelled by their series ("1.17", "3", "v2"), so the match is a
    component-wise prefix of the version's release tuple - "1.16" covers "1.16.7"
    but not "1.160.0", which a plain string prefix would wrongly claim.
    """
    parsed = normalize(version)
    if parsed is None:
        return None
    target = parsed.release

    best: tuple[int, dict[str, Any]] | None = None
    for cycle in releases:
        label = normalize(str(cycle.get("name", "")))
        if label is None:
            continue
        parts = label.release
        # Longest matching series wins: prefer "1.16" over a catch-all "1".
        if (
            len(parts) <= len(target)
            and target[: len(parts)] == parts
            and (best is None or len(parts) > best[0])
        ):
            best = (len(parts), cycle)
    return best[1] if best else None
