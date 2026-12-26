"""Generic HTML changelog adapter.

Handles the common "a heading per release, prose underneath" layout:

    <h2>January 14, 2026</h2>   or   <h2>v2.4.0 - 2026-01-14</h2>
    <ul>...</ul>

Only use this when a vendor publishes no RSS/Atom feed - mark such sources
`fragile: true` so a layout change downgrades to a warning instead of a failure.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from ..models import ReleaseItem, Source, make_release_id, slugify
from .base import FetchContext, SourceError, iso_utc

log = logging.getLogger(__name__)

MAX_BODY_CHARS = 40_000

DATE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\b(\d{4}-\d{2}-\d{2})\b", "%Y-%m-%d"),
    (r"\b([A-Z][a-z]+ \d{1,2}, \d{4})\b", "%B %d, %Y"),
    (r"\b(\d{1,2} [A-Z][a-z]+ \d{4})\b", "%d %B %Y"),
)
VERSION_RE = re.compile(r"\bv?\d+\.\d+(?:\.\d+)?\b")


def _parse_date(text: str) -> datetime | None:
    for pattern, fmt in DATE_PATTERNS:
        match = re.search(pattern, text)
        if not match:
            continue
        try:
            return datetime.strptime(match.group(1), fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def fetch(source: Source, ctx: FetchContext) -> list[ReleaseItem]:
    if not source.url:
        raise SourceError(f"{source.id}: 'url' must be set for an html source")

    response = ctx.get(source.url, cache_key=f"html:{source.id}")
    soup = BeautifulSoup(response.text, "html.parser")
    root = soup.select_one(source.selector) if source.selector else soup
    if root is None:
        raise SourceError(f"{source.id}: selector {source.selector!r} matched nothing")

    level = source.heading_level or "h2"
    headings = root.find_all(level)
    if not headings:
        raise SourceError(
            f"{source.id}: no <{level}> headings found - the page layout probably changed "
            "(or the content is rendered client-side, which this adapter cannot read)"
        )

    limit = source.max_items or ctx.limit
    items: list[ReleaseItem] = []
    seen: set[str] = set()

    for heading in headings:
        heading_text = heading.get_text(" ", strip=True)
        published = _parse_date(heading_text)
        if published is None:
            continue

        chunks: list[str] = []
        for sibling in heading.next_siblings:
            name = getattr(sibling, "name", None)
            if name == level or (name and re.fullmatch(r"h[1-6]", name) and name < level):
                break
            html = str(sibling).strip()
            if html:
                chunks.append(html)
        body = "\n".join(chunks)[:MAX_BODY_CHARS]

        version_match = VERSION_RE.search(heading_text)
        version = version_match.group(0) if version_match else ""
        day = published.strftime("%Y-%m-%d")
        slug = slugify(f"{day}-{version}" if version else day)
        if slug in seen:
            continue
        seen.add(slug)

        anchor = heading.get("id")
        url = f"{source.url}#{anchor}" if anchor else source.url

        items.append(
            ReleaseItem(
                id=make_release_id(source.id, slug),
                source_id=source.id,
                source_name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                version=version,
                slug=slug,
                title=heading_text,
                url=url,
                published_at=iso_utc(published),
                tags=list(source.tags),
                body=body,
                body_format="html",
            )
        )
        if len(items) >= limit:
            break

    items.sort(key=lambda i: i.published_at, reverse=True)
    return items
