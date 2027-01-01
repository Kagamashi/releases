"""Fetch orchestration: run every adapter, merge results, record per-source status."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import requests

from .config import Config
from .enrich import enrich
from .models import ReleaseItem, Source
from .sources import FetchContext, NotModified, SourceError, fetch_source
from .store import Store, iso, load_json, retained_for, save_json
from .summarize import hydrate

log = logging.getLogger(__name__)


@dataclass
class FetchReport:
    started_at: str
    status: dict[str, dict[str, Any]] = field(default_factory=dict)
    new_items: list[ReleaseItem] = field(default_factory=list)

    @property
    def failed(self) -> list[str]:
        return [sid for sid, s in self.status.items() if s["status"] == "error"]

    @property
    def hard_failed(self) -> list[str]:
        return [
            sid
            for sid, s in self.status.items()
            if s["status"] == "error" and not s.get("fragile")
        ]

    def summary_line(self) -> str:
        ok = sum(1 for s in self.status.values() if s["status"] == "ok")
        cached = sum(1 for s in self.status.values() if s["status"] == "not_modified")
        return (
            f"{ok} ok, {cached} unchanged, {len(self.failed)} failed, "
            f"{len(self.new_items)} new release(s)"
        )


def _matches(source: Source, selector: str) -> bool:
    needle = selector.lower()
    return needle in {source.id.lower(), source.repo.lower()} or needle in source.id.lower()


def run_fetch(
    cfg: Config,
    *,
    only: list[str] | None = None,
    backfill: bool = False,
    dry_run: bool = False,
    no_cache: bool = False,
) -> FetchReport:
    now = datetime.now(UTC)
    report = FetchReport(started_at=iso(now))

    sources = cfg.enabled_sources()
    if only:
        sources = [s for s in sources if any(_matches(s, sel) for sel in only)]
        if not sources:
            raise SystemExit(f"no enabled source matches {only!r}")

    fetch_cfg = cfg.settings["fetch"]
    limit = fetch_cfg["backfill_per_source"] if backfill else fetch_cfg["per_source"]
    http_cache = {} if (no_cache or backfill) else (load_json(cfg.paths.http_cache, {}) or {})

    retention_cutoff = iso(now - timedelta(days=cfg.settings["retention"]["main_days"]))
    store = Store.load(cfg)
    session = requests.Session()
    ctx = FetchContext(
        session=session,
        timeout=fetch_cfg["timeout"],
        limit=limit,
        github_token=os.environ.get("GITHUB_TOKEN", ""),
        cache=http_cache,
        use_cache=not (no_cache or backfill),
        now=now,
    )

    for source in sources:
        entry: dict[str, Any] = {
            "status": "ok",
            "fragile": source.fragile,
            "checked_at": iso(now),
            "items": 0,
            "new": 0,
            "message": "",
        }
        try:
            items = [enrich(item) for item in fetch_source(source, ctx)]
        except NotModified:
            entry["status"] = "not_modified"
            log.info("%-26s unchanged (304)", source.id)
        except SourceError as exc:
            entry["status"] = "error"
            entry["message"] = str(exc)
            level = log.warning if source.fragile else log.error
            level("%-26s FAILED: %s", source.id, exc)
        # One bad source must not kill the run. log.exception() keeps the traceback,
        # which is also why ruff's BLE001 does not need suppressing here.
        except Exception as exc:
            entry["status"] = "error"
            entry["message"] = f"{type(exc).__name__}: {exc}"
            log.exception("%-26s crashed", source.id)
        else:
            new_items = store.replace_source(source.id, items, now=now)
            # A source can expose releases older than our retention window (tag
            # filters reach back years). They are new to us but never reach the
            # site, so they must not be announced - or every run reports them.
            new_items = [i for i in new_items if i.published_at >= retention_cutoff]
            entry["items"] = len(items)
            entry["new"] = len(new_items)
            report.new_items.extend(new_items)
            log.info("%-26s %2d item(s), %d new", source.id, len(items), len(new_items))

        report.status[source.id] = entry

    if dry_run:
        log.info("dry run - nothing written")
        return report

    # A fetched release arrives with flags from its notes alone. Without the part its
    # summary adds, this stage would change the files and `build` would change them back,
    # so every run would publish a "new" releases.json.
    hydrate(cfg, retained_for(store, cfg))
    store.write(cfg, report.status)
    save_json(cfg.paths.http_cache, ctx.cache)
    save_json(
        cfg.paths.state / "last_run.json",
        {
            "started_at": report.started_at,
            "finished_at": iso(datetime.now(UTC)),
            "summary": report.summary_line(),
            "new_ids": [i.id for i in report.new_items],
            "status": report.status,
        },
    )
    return report
