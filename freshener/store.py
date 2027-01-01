"""Persistence: merge fresh fetches into the known set, age it out, write JSON."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import Config
from .models import ReleaseItem, Source, make_release_id, slugify

log = logging.getLogger(__name__)

SCHEMA_VERSION = 2
# Keep this many newest entries per source regardless of age, so a tool that has
# not shipped in a year still shows its current version.
ALWAYS_KEEP_PER_SOURCE = 3


def _now() -> datetime:
    return datetime.now(UTC)


def iso(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    except ValueError:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
        except (ValueError, OverflowError):  # the year 1, west of Greenwich
            return None


def migrate_v1(data: dict[str, Any], sources: list[Source]) -> list[ReleaseItem]:
    """Carry the pre-2.0 file (latest release per repo, DD-MM-YYYY dates) forward."""
    by_repo = {s.repo: s for s in sources if s.repo}
    items: list[ReleaseItem] = []
    for row in data.get("releases", []):
        repo = f"{row.get('owner', '')}/{row.get('repo', '')}"
        source = by_repo.get(repo)
        if source is None or row.get("tag_name") in (None, "", "N/A"):
            continue
        try:
            published = datetime.strptime(row["published_at"], "%d-%m-%Y").replace(
                tzinfo=UTC
            )
        except (KeyError, ValueError):
            continue
        version = row["tag_name"]
        items.append(
            ReleaseItem(
                id=make_release_id(source.id, version),
                source_id=source.id,
                source_name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                version=version,
                slug=slugify(version),
                title=row.get("name") or version,
                url=row.get("html_url", ""),
                published_at=iso(published),
                tags=list(source.tags),
                first_seen_at=iso(published),
            )
        )
    log.info("migrated %d entries from the v1 releases.json", len(items))
    return items


class Store:
    """The union of everything we have ever seen (within retention)."""

    def __init__(self, items: Iterable[ReleaseItem] | None = None) -> None:
        self.items: dict[str, ReleaseItem] = {i.id: i for i in (items or [])}

    # -- loading ---------------------------------------------------------------
    @classmethod
    def load(cls, cfg: Config) -> Store:
        # history.json is the superset; releases.json is the trimmed public view.
        for path in (cfg.paths.history_json, cfg.paths.releases_json):
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                log.warning("%s is not valid JSON - ignoring it", path)
                continue
            if data.get("schema_version") == SCHEMA_VERSION:
                return cls(ReleaseItem.from_dict(r) for r in data.get("releases", []))
            return cls(migrate_v1(data, cfg.sources))
        return cls()

    # -- mutation --------------------------------------------------------------
    def replace_source(
        self, source_id: str, fresh: list[ReleaseItem], now: datetime | None = None
    ) -> list[ReleaseItem]:
        """Merge a source's fresh fetch in; returns the items seen for the first time."""
        now = now or _now()
        stamp = iso(now)
        new_items: list[ReleaseItem] = []

        for item in fresh:
            previous = self.items.get(item.id)
            if previous is not None:
                # Never re-date a known release, and never pay for a summary twice.
                item.first_seen_at = previous.first_seen_at or stamp
                if item.summary is None:
                    item.summary = previous.summary
            else:
                item.first_seen_at = stamp
                new_items.append(item)
            self.items[item.id] = item

        # Entries that vanished upstream stay in the archive: a shared permalink
        # must not 404 because a vendor pruned its feed.
        return new_items

    def retain(
        self, days: int, per_source: int, allowed: set[str] | None = None
    ) -> list[ReleaseItem]:
        """Return the subset that survives a (days, per-source) retention policy.

        `allowed` hides sources that are disabled in sources.yaml without deleting
        their history, so re-enabling one brings its releases straight back.
        """
        cutoff = _now() - timedelta(days=days)
        by_source: dict[str, list[ReleaseItem]] = {}
        for item in self.items.values():
            if allowed is not None and item.source_id not in allowed:
                continue
            by_source.setdefault(item.source_id, []).append(item)

        kept: list[ReleaseItem] = []
        for source_items in by_source.values():
            source_items.sort(key=lambda i: i.published_at, reverse=True)
            for index, item in enumerate(source_items[:per_source]):
                published = parse_iso(item.published_at)
                if index < ALWAYS_KEEP_PER_SOURCE or (published and published >= cutoff):
                    kept.append(item)
        kept.sort(key=lambda i: i.published_at, reverse=True)
        return kept

    def all_sorted(self) -> list[ReleaseItem]:
        return sorted(self.items.values(), key=lambda i: i.published_at, reverse=True)

    # -- writing ---------------------------------------------------------------
    def write(self, cfg: Config, source_status: dict[str, dict[str, Any]]) -> dict[str, Any]:
        retention = cfg.settings["retention"]
        allowed = {s.id for s in cfg.enabled_sources()}
        main = self.retain(retention["main_days"], retention["main_per_source"], allowed)
        history = self.retain(
            retention["history_days"], retention["history_per_source"], allowed
        )

        generated_at = iso(_now())
        sources_meta = [
            {
                "id": s.id,
                "name": s.name,
                "vendor": s.display_vendor,
                "category": s.category,
                "tags": s.tags,
                "link": s.link,
                "kind": s.kind,
                # Not used by the site. An installed MCP server has no sources.yaml
                # and reads these here: the repo to resolve "owner/name", the product
                # to look up end-of-life dates.
                "repo": s.repo,
                "eol_product": s.eol_product,
            }
            for s in cfg.enabled_sources()
        ]

        payload = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": generated_at,
            "stats": compute_stats(main),
            "categories": cfg.categories,
            "sources": sources_meta,
            "releases": [i.to_dict() for i in main],
        }
        # Only rewrite when the content actually changed: these files are
        # committed twice a day, and a 1 MB timestamp-only diff each time would
        # bloat the repository for nothing.
        write_json_if_changed(cfg.paths.releases_json, payload)
        write_json_if_changed(
            cfg.paths.history_json,
            {
                "schema_version": SCHEMA_VERSION,
                "generated_at": generated_at,
                "releases": [i.to_dict() for i in history],
            },
        )
        # Per-run liveness lives in its own small file instead.
        _write_json(
            cfg.paths.status_json,
            {
                "checked_at": generated_at,
                # Which releases.json these check times belong to. The two files reach a
                # reader through a CDN separately, so one can be older than the other.
                "releases_generated_at": (load_json(cfg.paths.releases_json) or payload)[
                    "generated_at"
                ],
                "sources": source_status,
            },
        )
        return payload


def retained_for(store: Store, cfg: Config) -> list[ReleaseItem]:
    """The public view of the store: retention policy + only enabled sources."""
    retention = cfg.settings["retention"]
    return store.retain(
        retention["main_days"],
        retention["main_per_source"],
        {s.id for s in cfg.enabled_sources()},
    )


def compute_stats(items: list[ReleaseItem]) -> dict[str, int]:
    cutoff = _now() - timedelta(days=30)
    recent = [i for i in items if (parse_iso(i.published_at) or _now()) >= cutoff]
    return {
        "total": len(items),
        "last_30_days": len(recent),
        "breaking_30_days": sum(1 for i in recent if i.flags.get("breaking")),
        "security_30_days": sum(1 for i in recent if i.flags.get("security")),
        "sources": len({i.source_id for i in items}),
    }


def write_json_if_changed(
    path: Path, payload: dict[str, Any], ignore: tuple[str, ...] = ("generated_at",)
) -> bool:
    """Write only when something other than the timestamp differs."""
    existing = load_json(path)
    if isinstance(existing, dict):
        before = {k: v for k, v in existing.items() if k not in ignore}
        after = {k: v for k, v in payload.items() if k not in ignore}
        if before == after:
            return False
    _write_json(path, payload)
    return True


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def save_json(path: Path, payload: Any) -> None:
    _write_json(path, payload)
