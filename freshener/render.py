"""Static site generation: index, category pages, per-release permalinks, feeds."""

from __future__ import annotations

import json
import logging
import re
import shutil
from collections import defaultdict
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from . import __version__
from .config import Config
from .enrich import fallback_highlights
from .models import ReleaseItem
from .store import Store, compute_stats, parse_iso, retained_for
from .textutil import excerpt, render_body, strip_markdown, strip_markup

log = logging.getLogger(__name__)

RISK_LABELS = {"high": "High", "medium": "Medium", "low": "Low"}


# --------------------------------------------------------------------- filters
def fmt_date(value: str) -> str:
    dt = parse_iso(value)
    return dt.strftime("%d %b %Y") if dt else value


def fmt_day(value: str) -> str:
    dt = parse_iso(value)
    return dt.strftime("%Y-%m-%d") if dt else value


def fmt_relative(value: str) -> str:
    dt = parse_iso(value)
    if dt is None:
        return value
    days = (datetime.now(UTC) - dt).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 7:
        return f"{days} days ago"
    if days < 31:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    if days < 365:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''} ago"
    return fmt_date(value)


def fmt_rfc822(value: str) -> str:
    dt = parse_iso(value)
    return format_datetime(dt or datetime.now(UTC))


def search_blob(item: ReleaseItem) -> str:
    summary = item.summary or {}
    parts = [
        item.source_name,
        item.vendor,
        item.version,
        item.title,
        " ".join(item.tags),
        summary.get("headline", ""),
        " ".join(summary.get("tldr", [])),
    ]
    return " ".join(p for p in parts if p).lower()


def flag_list(item: ReleaseItem) -> str:
    return " ".join(name for name, value in item.flags.items() if value)


STATUS_RULES = (
    ("Deprecated", ("deprecat", "retire", "shut down", "shutdown", "end of life", "sunset")),
    ("GA", ("generally available", "general availability", " ga ", "(ga)", "now available")),
    ("Preview", ("preview", "beta", "experimental", "early access")),
)
SHUTDOWN_RE = re.compile(
    r"(?:shut ?down|retire[sd]?|removed|discontinued|unavailable)[^.]{0,60}?"
    r"((?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})",
    re.IGNORECASE,
)


def highlights(item: ReleaseItem) -> dict[str, list[str]]:
    """Heuristic stand-in for an AI summary: section bullets, markdown stripped."""
    return {
        kind: [strip_markdown(b) for b in bullets]
        for kind, bullets in fallback_highlights(item).items()
    }


def status_guess(item: ReleaseItem) -> str:
    summary = item.summary or {}
    text = f" {item.title} {summary.get('headline', '')} ".lower()
    for label, needles in STATUS_RULES:
        if any(n in text for n in needles):
            return label
    return "Update"


def shutdown_date(item: ReleaseItem) -> str:
    summary = item.summary or {}
    haystack = " ".join(
        [item.title, summary.get("headline", ""), *summary.get("deprecations", [])]
    )
    match = SHUTDOWN_RE.search(haystack) or SHUTDOWN_RE.search(strip_markup(item.body)[:4000])
    return match.group(1) if match else ""


# ------------------------------------------------------------------- rendering
class SiteRenderer:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.env = Environment(
            loader=FileSystemLoader(str(cfg.paths.templates)),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.filters.update(
            date=fmt_date,
            day=fmt_day,
            relative=fmt_relative,
            rfc822=fmt_rfc822,
            body=lambda item: Markup(render_body(item)),
            excerpt=excerpt,
            search_blob=search_blob,
            flag_list=flag_list,
            strip_markup=strip_markup,
            status_guess=status_guess,
            shutdown_date=shutdown_date,
            highlights=highlights,
        )
        self.written = 0
        self.unchanged = 0
        self.env.globals.update(
            site=cfg.site,
            base_url=cfg.base_url,
            categories=cfg.categories,
            risk_labels=RISK_LABELS,
            version=__version__,
            cfg_category_name=lambda cid: cfg.category(cid).get("name", cid),
            cfg_category_color=lambda cid: cfg.category(cid).get("color", "#64748b"),
        )

    # -- helpers ---------------------------------------------------------------
    def _write(self, rel_path: str, html: str) -> None:
        path = self.cfg.paths.docs / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        # Skip identical content so a run that found nothing new produces no diff.
        if path.exists() and path.read_text(encoding="utf-8") == html:
            self.unchanged += 1
            return
        path.write_text(html, encoding="utf-8")
        self.written += 1

    def _render(self, template: str, rel_path: str, **context: Any) -> None:
        self._write(rel_path, self.env.get_template(template).render(**context))

    # -- pages -----------------------------------------------------------------
    def build(
        self,
        store: Store,
        source_status: dict[str, dict[str, Any]],
        prune: bool = True,
    ) -> dict[str, int]:
        cfg = self.cfg
        items = retained_for(store, cfg)
        generated_at = datetime.now(UTC)
        stats = compute_stats(items)

        sources_by_id = {s.id: s for s in cfg.sources}
        by_category: dict[str, list[ReleaseItem]] = defaultdict(list)
        for item in items:
            by_category[item.category].append(item)

        failures = [
            {"id": sid, **info}
            for sid, info in source_status.items()
            if info.get("status") == "error"
        ]

        common = {
            "generated_at": generated_at,
            "sources": [s for s in cfg.sources if s.enabled],
            "source_status": source_status,
            "failures": failures,
            "category_counts": {cid: len(v) for cid, v in by_category.items()},
        }

        self._render(
            "index.html",
            "index.html",
            items=items,
            stats=stats,
            active_category=None,
            page_title=cfg.site.get("title", "Release Radar"),
            page_description=cfg.site.get("tagline", ""),
            canonical=f"{cfg.base_url}/",
            **common,
        )

        for category in cfg.categories:
            cid = category["id"]
            self._render(
                "index.html",
                f"c/{cid}/index.html",
                items=by_category.get(cid, []),
                stats=compute_stats(by_category.get(cid, [])),
                active_category=category,
                page_title=f"{category['name']} \u00b7 {cfg.site.get('title')}",
                page_description=category.get("description", ""),
                canonical=f"{cfg.base_url}/c/{cid}/",
                prefix="../../",
                **common,
            )
            self._write(
                f"c/{cid}/feed.xml",
                self.env.get_template("feed.xml").render(
                    items=by_category.get(cid, [])[:50],
                    generated_at=generated_at,
                    feed_title=f"{cfg.site.get('title')} \u2013 {category['name']}",
                    feed_url=f"{cfg.base_url}/c/{cid}/feed.xml",
                    link=f"{cfg.base_url}/c/{cid}/",
                ),
            )

        # Per-release permalinks - the pages meant to be shared.
        per_source: dict[str, list[ReleaseItem]] = defaultdict(list)
        for item in items:
            per_source[item.source_id].append(item)

        for source_id, source_items in per_source.items():
            source_items.sort(key=lambda i: i.published_at, reverse=True)
            for index, item in enumerate(source_items):
                self._render(
                    "release.html",
                    f"{item.path}index.html",
                    item=item,
                    source=sources_by_id.get(source_id),
                    category=cfg.category(item.category),
                    newer=source_items[index - 1] if index > 0 else None,
                    older=(
                        source_items[index + 1] if index + 1 < len(source_items) else None
                    ),
                    related=[i for i in source_items if i.id != item.id][:5],
                    share=build_share(cfg, item),
                    stats=stats,
                    page_title=f"{item.source_name} {item.version or ''}".strip(),
                    canonical=f"{cfg.base_url}/{item.path}",
                    prefix="../../../",
                    **common,
                )

        model_items = [
            i
            for i in items
            if i.category == "ai" and (i.flags.get("model") or i.flags.get("deprecation"))
        ]
        self._render(
            "models.html",
            "models/index.html",
            items=model_items,
            stats=stats,
            page_title=f"Model tracker \u00b7 {cfg.site.get('title')}",
            page_description="Model launches, GA promotions and shutdown dates across AI vendors.",
            canonical=f"{cfg.base_url}/models/",
            prefix="../",
            **common,
        )

        self._write(
            "feed.xml",
            self.env.get_template("feed.xml").render(
                items=items[:50],
                generated_at=generated_at,
                feed_title=cfg.site.get("title", "Release Radar"),
                feed_url=f"{cfg.base_url}/feed.xml",
                link=f"{cfg.base_url}/",
            ),
        )
        self._render(
            "404.html",
            "404.html",
            stats=stats,
            page_title="Not found",
            page_description="",
            canonical=f"{cfg.base_url}/404.html",
            **common,
        )
        self._write_sitemap(items, generated_at)
        self._copy_assets()
        pruned = self._prune_release_pages(items) if prune else 0

        return {
            "releases": len(items),
            "release_pages": len(items),
            "categories": len(cfg.categories),
            "written": self.written,
            "unchanged": self.unchanged,
            "pruned": pruned,
        }

    def _prune_release_pages(self, items: list[ReleaseItem]) -> int:
        """Delete `docs/r/<source>/<slug>/` directories no release maps to any more.

        The counterpart to `ogimage.prune_images`. Without it, a page that ages out
        of retention is simply never rewritten, so it keeps serving whatever absolute
        URLs it was built with - which is how a rename leaves dead links behind
        forever. Only directories under `docs/r/` are touched, and only when they
        hold nothing but generated files.
        """
        root = self.cfg.paths.docs / "r"
        if not root.exists():
            return 0

        keep = {(item.source_id, item.slug) for item in items}
        generated = {"index.html", "release.md"}
        pruned = 0
        for source_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            for slug_dir in sorted(p for p in source_dir.iterdir() if p.is_dir()):
                if (source_dir.name, slug_dir.name) in keep:
                    continue
                # Refuse to delete anything we did not generate ourselves.
                extra = {p.name for p in slug_dir.rglob("*") if p.is_file()} - generated
                if extra:
                    log.warning(
                        "not pruning %s: unexpected file(s) %s",
                        slug_dir.relative_to(self.cfg.paths.docs),
                        ", ".join(sorted(extra)),
                    )
                    continue
                shutil.rmtree(slug_dir)
                pruned += 1
            if not any(source_dir.iterdir()):
                source_dir.rmdir()
        return pruned

    def _write_sitemap(self, items: list[ReleaseItem], generated_at: datetime) -> None:
        base = self.cfg.base_url
        urls = [f"{base}/", f"{base}/models/"]
        urls += [f"{base}/c/{c['id']}/" for c in self.cfg.categories]
        urls += [f"{base}/{i.path}" for i in items]
        stamp = generated_at.strftime("%Y-%m-%d")
        body = "\n".join(
            f"  <url><loc>{u}</loc><lastmod>{stamp}</lastmod></url>" for u in urls
        )
        self._write(
            "sitemap.xml",
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}\n</urlset>\n",
        )
        self._write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
        self._write(".nojekyll", "")

    def _copy_assets(self) -> None:
        target = self.cfg.paths.docs / "assets"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(self.cfg.paths.assets, target)


def build_share(cfg: Config, item: ReleaseItem) -> dict[str, str]:
    """Pre-rendered share payloads for the copy buttons on a permalink page."""
    summary = item.summary or {}
    # With no AI summary, fall back to the sections pulled out of the notes, so a
    # shared message still leads with the breaking/security part.
    extracted = {} if summary else highlights(item)
    summary = {
        **summary,
        "breaking": summary.get("breaking") or extracted.get("breaking") or [],
        "security": summary.get("security") or extracted.get("security") or [],
    }

    permalink = f"{cfg.base_url}/{item.path}"
    heading = f"{item.source_name} {item.version}".strip()
    date = fmt_date(item.published_at)
    bullets = summary.get("tldr") or []
    headline = summary.get("headline") or excerpt(item, 180)

    slack = [f"*{heading}* \u2014 {date}"]
    if headline:
        slack.append(headline)
    slack += [f"\u2022 {b}" for b in bullets[:4]]
    for bullet in summary["breaking"][:2]:
        slack.append(f":warning: Breaking: {bullet}")
    for bullet in summary["security"][:2]:
        slack.append(f":lock: Security: {bullet}")
    slack.append(f"<{permalink}|Details> \u00b7 <{item.url}|Original release notes>")

    markdown = [f"**{heading}** \u2014 {date}", ""]
    if headline:
        markdown += [headline, ""]
    markdown += [f"- {b}" for b in bullets[:4]]
    if summary.get("breaking"):
        markdown += ["", "**Breaking changes**"] + [f"- {b}" for b in summary["breaking"][:3]]
    if summary.get("security"):
        markdown += ["", "**Security**"] + [f"- {b}" for b in summary["security"][:3]]
    markdown += ["", f"[Details]({permalink}) · [Original release notes]({item.url})"]

    plain = [f"{heading} - {date}", ""]
    if headline:
        plain += [headline, ""]
    plain += [f"* {b}" for b in bullets[:4]]
    if summary.get("impact"):
        plain += ["", f"Impact: {summary['impact']}"]
    plain += ["", f"Details: {permalink}", f"Release notes: {item.url}"]

    return {
        "url": permalink,
        "title": heading,
        "slack": "\n".join(slack),
        "markdown": "\n".join(markdown),
        "plain": "\n".join(plain),
        "subject": f"{cfg.settings['notify']['subject_prefix']} {heading}",
    }


def write_release_markdown(cfg: Config, items: list[ReleaseItem]) -> None:
    """Plain-markdown twin of each permalink, for pasting into chat or tickets."""
    for item in items:
        summary = item.summary or {}
        lines = [f"# {item.source_name} {item.version}".strip(), ""]
        if summary.get("headline"):
            lines += [summary["headline"], ""]
        for bullet in summary.get("tldr", []):
            lines.append(f"- {bullet}")
        if summary.get("breaking"):
            lines += ["", "## Breaking changes"] + [f"- {b}" for b in summary["breaking"]]
        if summary.get("security"):
            lines += ["", "## Security"] + [f"- {b}" for b in summary["security"]]
        lines += ["", f"Source: {item.url}", f"Permalink: {cfg.base_url}/{item.path}"]
        path = cfg.paths.docs / item.path / "release.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
