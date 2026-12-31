"""Command line entry point: python -m freshener <command>."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Any

from .config import Config, load_config
from .ogimage import ensure_images, prune_images
from .pipeline import run_fetch
from .render import SiteRenderer, write_release_markdown
from .store import Store, load_json, retained_for
from .summarize import hydrate, run_summaries

log = logging.getLogger("freshener")


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)-7s %(message)s",
        stream=sys.stderr,
    )
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def _status(cfg: Config) -> dict[str, dict[str, Any]]:
    return (load_json(cfg.paths.state / "last_run.json", {}) or {}).get("status", {})


def _retained(cfg: Config, store: Store):
    return retained_for(store, cfg)


# ------------------------------------------------------------------ commands
def cmd_fetch(cfg: Config, args: argparse.Namespace) -> int:
    report = run_fetch(
        cfg,
        only=args.source,
        backfill=args.backfill,
        dry_run=args.dry_run,
        no_cache=args.no_cache,
    )
    log.info("fetch: %s", report.summary_line())
    for item in report.new_items[:20]:
        log.info("  new: %-28s %s", item.source_id, item.version or item.title[:60])
    if args.strict and report.hard_failed:
        log.error("strict mode: %s failed", ", ".join(report.hard_failed))
        return 1
    return 0


def cmd_summarize(cfg: Config, args: argparse.Namespace) -> int:
    store = Store.load(cfg)
    items = _retained(cfg, store)
    counts = run_summaries(cfg, items, force=args.force, limit=args.limit)
    log.info(
        "summaries: %d cached, %d generated, %d skipped, %d failed",
        counts["cached"], counts["generated"], counts["skipped"], counts["failed"],
    )
    store.write(cfg, _status(cfg))
    return 0


def cmd_build(cfg: Config, args: argparse.Namespace) -> int:
    store = Store.load(cfg)
    items = _retained(cfg, store)
    if not items:
        log.warning("no releases in the store - run `fetch` first")

    attached = hydrate(cfg, items)
    if attached:
        log.info("attached %d cached summaries", attached)

    status = _status(cfg)
    store.write(cfg, status)

    # write_release_markdown runs first: pruning only deletes a directory holding
    # nothing but generated files, and release.md is one of them.
    write_release_markdown(cfg, items)
    stats = SiteRenderer(cfg).build(store, status, prune=not args.no_prune)
    log.info(
        "rendered %d release pages across %d categories "
        "(%d files written, %d unchanged, %d stale page(s) pruned)",
        stats["release_pages"], stats["categories"],
        stats["written"], stats["unchanged"], stats["pruned"],
    )

    if not args.no_og:
        generated = ensure_images(cfg, items, force=args.force_og)
        removed = prune_images(cfg, items)
        log.info("og images: %d generated, %d pruned", generated, removed)
    return 0


def cmd_notify(cfg: Config, args: argparse.Namespace) -> int:
    from .notify import NotifyError, run_notify

    try:
        result = run_notify(
            cfg,
            frequency=args.frequency,
            dry_run=args.dry_run,
            force=args.force,
            since=args.since,
        )
    except NotifyError as exc:
        log.error("notify: %s", exc)
        return 1
    log.info("notify: %s", result)
    return 0


def cmd_all(cfg: Config, args: argparse.Namespace) -> int:
    code = cmd_fetch(cfg, args)
    if code and args.strict:
        return code
    cmd_summarize(cfg, args)
    return cmd_build(cfg, args)


def cmd_check(cfg: Config, args: argparse.Namespace) -> int:
    log.info("root: %s", cfg.paths.root)
    log.info("base url: %s", cfg.base_url or "(not set - permalinks will be relative!)")
    by_kind: dict[str, int] = {}
    for source in cfg.sources:
        by_kind[source.kind] = by_kind.get(source.kind, 0) + 1
    log.info("%d sources: %s", len(cfg.sources), by_kind)
    for category in cfg.categories:
        count = sum(1 for s in cfg.sources if s.category == category["id"])
        log.info("  %-10s %2d sources", category["id"], count)
    log.info("%d subscriber(s) configured", len(cfg.subscribers))
    store = Store.load(cfg)
    log.info("%d releases in the store", len(store.items))
    return 0


# --------------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="freshener", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--root", default=None, help="project root (defaults to the repo)")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="pull releases from every enabled source")
    fetch.add_argument("--source", action="append", help="limit to a source id or owner/repo")
    fetch.add_argument("--backfill", action="store_true", help="pull deeper history, ignore caches")
    fetch.add_argument("--dry-run", action="store_true", help="fetch but write nothing")
    fetch.add_argument("--no-cache", action="store_true", help="ignore stored ETags")
    fetch.add_argument(
        "--strict", action="store_true", help="exit 1 when a non-fragile source fails"
    )
    fetch.set_defaults(func=cmd_fetch)

    summarize = sub.add_parser("summarize", help="generate missing AI summaries")
    summarize.add_argument("--force", action="store_true", help="re-summarise everything")
    summarize.add_argument("--limit", type=int, default=None, help="override summaries.max_per_run")
    summarize.set_defaults(func=cmd_summarize)

    build = sub.add_parser("build", help="render the static site into docs/")
    build.add_argument("--no-og", action="store_true", help="skip Open Graph image generation")
    build.add_argument("--force-og", action="store_true", help="regenerate existing images")
    build.add_argument(
        "--no-prune",
        action="store_true",
        help="keep release pages that have aged out of retention (they keep stale links)",
    )
    build.set_defaults(func=cmd_build)

    notify = sub.add_parser("notify", help="send (or preview) the e-mail digest")
    notify.add_argument("--frequency", choices=["daily", "weekly"], default="daily")
    notify.add_argument("--dry-run", action="store_true", help="write .preview/ instead of sending")
    notify.add_argument("--force", action="store_true", help="ignore the weekly weekday gate")
    notify.add_argument(
        "--since", default=None, help="ISO timestamp overriding the last digest mark"
    )
    notify.set_defaults(func=cmd_notify)

    run_all = sub.add_parser("all", help="fetch + summarize + build")
    run_all.add_argument("--source", action="append")
    run_all.add_argument("--backfill", action="store_true")
    run_all.add_argument("--dry-run", action="store_true")
    run_all.add_argument("--no-cache", action="store_true")
    run_all.add_argument("--strict", action="store_true")
    run_all.add_argument("--force", action="store_true")
    run_all.add_argument("--limit", type=int, default=None)
    run_all.add_argument("--no-og", action="store_true")
    run_all.add_argument("--force-og", action="store_true")
    run_all.add_argument("--no-prune", action="store_true")
    run_all.set_defaults(func=cmd_all)

    check = sub.add_parser("check", help="validate the configuration and print a summary")
    check.set_defaults(func=cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _setup_logging(args.verbose)
    try:
        cfg = load_config(args.root)
    except (ValueError, OSError) as exc:
        log.error("configuration error: %s", exc)
        return 2
    return args.func(cfg, args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
