"""RSS / Atom adapter - used for vendors that publish changelogs instead of tags."""

from __future__ import annotations

import calendar
import logging
import re
from datetime import UTC, datetime

import feedparser

from ..http_client import FetchContext, SourceError, iso_utc
from ..models import ReleaseItem, Source, make_release_id, slugify

log = logging.getLogger(__name__)

MAX_BODY_CHARS = 40_000
MAX_FEED_TAGS = 5

# Some vendors (Gemini, Vertex AI) title every entry with just its date.
DATE_ONLY_TITLE = re.compile(
    r"^(?:\d{4}-\d{2}-\d{2}|[A-Z][a-z]+ \d{1,2},? \d{4}|\d{1,2} [A-Z][a-z]+ \d{4})$"
)
TAG_RE = re.compile(r"<[^>]+>")
# Final releases only: "19 Beta 1" must not become version 19.
VERSION_TITLE = re.compile(r"^v?\d+(?:\.\d+)*$")


def _derive_title(body: str, fallback: str) -> str:
    """Pull a human title out of the entry body when the feed title is just a date."""
    text = TAG_RE.sub(" ", body or "")
    text = re.sub(r"&[a-zA-Z#0-9]+;", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return fallback
    sentence = re.split(r"(?<=[.!?])\s+", text)[0].strip()
    if len(sentence) > 110:
        sentence = sentence[:107].rsplit(" ", 1)[0] + "..."
    return f"{sentence} ({fallback})" if sentence else fallback


def _entry_datetime(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        parsed = entry.get(key)
        if parsed:
            return datetime.fromtimestamp(calendar.timegm(parsed), tz=UTC)
    return None


def _entry_body(entry) -> str:
    content = entry.get("content")
    if content:
        values = [part.get("value", "") for part in content if part.get("value")]
        if values:
            return max(values, key=len)
    return entry.get("summary", "") or entry.get("description", "") or ""


def _entry_link(entry, source: Source) -> str:
    """The entry's own page. A feed can put anything here, `javascript:` included."""
    link = (entry.get("link") or "").strip()
    if link.lower().startswith(("https://", "http://")):
        return link
    return source.homepage or source.feed


def _entry_tags(entry, source: Source) -> list[str]:
    tags = list(source.tags)
    for tag in entry.get("tags", []) or []:
        term = (tag.get("term") or "").strip()
        if not term or len(term) > 32:
            continue
        slug = term.lower()
        if slug not in tags:
            tags.append(slug)
    return tags[: len(source.tags) + MAX_FEED_TAGS]


def fetch(source: Source, ctx: FetchContext) -> list[ReleaseItem]:
    if not source.feed:
        raise SourceError(f"{source.id}: 'feed' must be set for an rss source")

    response = ctx.get(source.feed, cache_key=f"rss:{source.id}")
    parsed = feedparser.parse(response.content)
    if parsed.bozo and not parsed.entries:
        raise SourceError(f"{source.id}: could not parse feed ({parsed.get('bozo_exception')})")

    limit = source.max_items or ctx.limit
    include = re.compile(source.filter_any, re.IGNORECASE) if source.filter_any else None
    exclude = re.compile(source.exclude_any, re.IGNORECASE) if source.exclude_any else None

    items: list[ReleaseItem] = []
    seen_slugs: set[str] = set()

    for entry in parsed.entries:
        published = _entry_datetime(entry)
        title = (entry.get("title") or "").strip()
        if published is None or not title:
            continue
        if source.title_strip:
            title = re.sub(source.title_strip, "", title).strip(" -\u2013\u2014:")

        if source.title_is_version and not VERSION_TITLE.match(title):
            continue

        tags = _entry_tags(entry, source)
        haystack = f"{title} {' '.join(tags)}"
        if include and not include.search(haystack):
            continue
        if exclude and exclude.search(haystack):
            continue

        body = _entry_body(entry)[:MAX_BODY_CHARS]
        if source.title_from_body or DATE_ONLY_TITLE.match(title):
            title = _derive_title(body, title)

        version = title if source.title_is_version else ""
        if version:
            # What such a feed says about a version ("the latest in the 18 series") is true
            # on the day it is read and wrong after the next release.
            body = ""
        day = published.strftime("%Y-%m-%d")
        slug = slugify(version) if version else f"{day}-{slugify(title, 48)}"
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)

        items.append(
            ReleaseItem(
                id=make_release_id(source.id, slug),
                source_id=source.id,
                source_name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                version=version,
                slug=slug,
                title=title,
                url=_entry_link(entry, source),
                published_at=iso_utc(published),
                tags=tags,
                body=body,
                body_format="html",
            )
        )
        if len(items) >= limit:
            break

    items.sort(key=lambda i: i.published_at, reverse=True)
    return items
