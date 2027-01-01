"""GitHub Releases adapter (with a tags fallback for repos that publish none)."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from typing import Any

from ..http_client import FetchContext, SourceError, iso_utc
from ..models import ReleaseItem, Source, make_release_id, slugify

log = logging.getLogger(__name__)

API = "https://api.github.com"
MAX_BODY_CHARS = 40_000
HOTFIX = re.compile(r"hotfix", re.IGNORECASE)


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def _tag_allowed(tag: str, source: Source) -> bool:
    if source.tag_include and not re.search(source.tag_include, tag):
        return False
    return not (source.tag_exclude and re.search(source.tag_exclude, tag))


def _keep(release: dict[str, Any], source: Source) -> bool:
    """Reproduces (and extends) the original main.py filtering rules."""
    if release.get("draft"):
        return False
    if release.get("prerelease") and not source.include_prerelease:
        return False
    tag = release.get("tag_name") or ""
    name = release.get("name") or ""
    if HOTFIX.search(tag) or HOTFIX.search(name):
        return False
    return _tag_allowed(tag, source)


def _version_label(tag: str, source: Source) -> str:
    """Strip the grouping prefix so cards show `9.0.0`, not `providers-amazon/9.0.0`."""
    if source.tag_include and "/" in tag:
        return tag.rsplit("/", 1)[-1]
    return tag


def fetch(source: Source, ctx: FetchContext) -> list[ReleaseItem]:
    if not source.repo or "/" not in source.repo:
        raise SourceError(f"{source.id}: 'repo' must be set as owner/name")

    limit = source.max_items or ctx.limit
    filtered = bool(source.tag_include or source.tag_exclude)
    per_page = 100 if filtered else max(10, min(100, limit * 3))
    max_pages = 3 if filtered else 1

    kept: list[dict[str, Any]] = []
    saw_any = False
    for page in range(1, max_pages + 1):
        url = f"{API}/repos/{source.repo}/releases?per_page={per_page}&page={page}"
        response = ctx.get(
            url,
            headers=ctx.github_headers(),
            # Only page 1 participates in conditional requests: the list is ordered
            # newest-first, so an unchanged first page means nothing new shipped.
            # Keyed by source id, not repo: two sources may read the same repo with
            # different tag filters (airflow core vs. airflow providers).
            # Not for a repo without releases: its empty list never changes, and a 304
            # for it would hide every new tag.
            cache_key=(
                f"github:{source.id}:releases" if page == 1 and not source.fallback_to_tags else ""
            ),
        )
        batch = response.json()
        if not isinstance(batch, list):
            raise SourceError(f"{source.id}: unexpected GitHub response shape")
        saw_any = saw_any or bool(batch)
        kept.extend(r for r in batch if _keep(r, source))
        if len(kept) >= limit or len(batch) < per_page:
            break

    if not kept and not saw_any and source.fallback_to_tags:
        return _fetch_tags(source, ctx, limit)

    kept.sort(key=lambda r: r.get("published_at") or r.get("created_at") or "", reverse=True)

    items: list[ReleaseItem] = []
    for index, release in enumerate(kept[:limit]):
        tag = release.get("tag_name") or ""
        published = _parse_dt(release.get("published_at")) or _parse_dt(release.get("created_at"))
        if published is None:
            continue
        previous = kept[index + 1]["tag_name"] if index + 1 < len(kept) else ""
        version = _version_label(tag, source)
        items.append(
            ReleaseItem(
                id=make_release_id(source.id, version),
                source_id=source.id,
                source_name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                version=version,
                slug=slugify(version),
                title=release.get("name") or tag,
                url=release.get("html_url") or f"https://github.com/{source.repo}/releases",
                published_at=iso_utc(published),
                tags=list(source.tags),
                body=(release.get("body") or "")[:MAX_BODY_CHARS],
                body_format="markdown",
                compare_url=(
                    f"https://github.com/{source.repo}/compare/{previous}...{tag}"
                    if previous
                    else ""
                ),
            )
        )
    return items


def _fetch_tags(source: Source, ctx: FetchContext, limit: int) -> list[ReleaseItem]:
    """Fallback for repos that tag releases but never publish release objects."""
    url = f"{API}/repos/{source.repo}/tags?per_page=100"
    tags = ctx.get(url, headers=ctx.github_headers()).json()
    if not isinstance(tags, list):
        raise SourceError(f"{source.id}: unexpected GitHub tags response")

    items: list[ReleaseItem] = []
    for tag in tags:
        name = tag.get("name") or ""
        if not _tag_allowed(name, source) or HOTFIX.search(name):
            continue
        sha = (tag.get("commit") or {}).get("sha")
        if not sha:
            continue
        commit = ctx.get(
            f"{API}/repos/{source.repo}/commits/{sha}", headers=ctx.github_headers()
        ).json()
        committed = ((commit.get("commit") or {}).get("committer") or {}).get("date", "")
        date = _parse_dt(committed[:19] + "Z")
        if date is None:
            continue
        version = _version_label(name, source)
        items.append(
            ReleaseItem(
                id=make_release_id(source.id, version),
                source_id=source.id,
                source_name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                version=version,
                slug=slugify(version),
                title=version,
                url=f"https://github.com/{source.repo}/releases/tag/{name}",
                published_at=iso_utc(date),
                tags=list(source.tags),
                body="",
                body_format="markdown",
            )
        )
        if len(items) >= limit:
            break

    items.sort(key=lambda i: i.published_at, reverse=True)
    return items
