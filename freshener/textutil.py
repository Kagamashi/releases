"""Markdown/HTML rendering and sanitisation.

Release notes come from third parties and are injected into our pages, so every
body passes through a strict allow-list before it reaches a template.
"""

from __future__ import annotations

import re

import bleach
import markdown as markdown_lib

from .models import ReleaseItem

ALLOWED_TAGS = {
    "p", "br", "hr", "span", "div",
    "strong", "b", "em", "i", "u", "del", "s", "sup", "sub", "small",
    "code", "pre", "kbd", "samp", "blockquote",
    "ul", "ol", "li", "dl", "dt", "dd",
    "a", "img",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td",
    "details", "summary",
}

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "rel", "target"],
    "img": ["src", "alt", "title", "width", "height", "loading"],
    "th": ["colspan", "rowspan", "align"],
    "td": ["colspan", "rowspan", "align"],
    "details": ["open"],
}

ALLOWED_PROTOCOLS = ["http", "https", "mailto"]

TAG_RE = re.compile(r"<[^>]+>")
ENTITY_RE = re.compile(r"&[a-zA-Z#0-9]{1,8};")
# Release bodies start their own heading hierarchy; demote it so it nests under ours.
HEADING_RE = re.compile(r"<(/?)h([1-3])\b", re.IGNORECASE)

_cleaner = bleach.Cleaner(
    tags=ALLOWED_TAGS,
    attributes=ALLOWED_ATTRIBUTES,
    protocols=ALLOWED_PROTOCOLS,
    strip=True,
    strip_comments=True,
)


def _demote_headings(html: str) -> str:
    return HEADING_RE.sub(lambda m: f"<{m.group(1)}h{min(6, int(m.group(2)) + 3)}", html)


def _external_links(html: str) -> str:
    return html.replace("<a href=", '<a target="_blank" rel="noopener nofollow ugc" href=')


def sanitize_html(html: str) -> str:
    return _external_links(_demote_headings(_cleaner.clean(html or "")))


def markdown_to_html(text: str) -> str:
    html = markdown_lib.markdown(
        text or "",
        extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
        output_format="html",
    )
    return sanitize_html(bleach.linkify(html, parse_email=False))


def render_body(item: ReleaseItem) -> str:
    """Safe HTML for a release body, whichever format the adapter produced."""
    if not item.body:
        return ""
    if item.body_format == "html":
        return sanitize_html(item.body)
    return markdown_to_html(item.body)


def strip_markup(text: str) -> str:
    text = TAG_RE.sub(" ", text or "")
    text = ENTITY_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


_MD_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"```.*?```", re.DOTALL), " "),          # fenced code blocks
    (re.compile(r"!\[[^\]]*\]\([^)]*\)"), " "),           # images
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),        # links -> their text
    (re.compile(r"^\s{0,3}#{1,6}\s*", re.MULTILINE), ""),  # headings
    # Headings that end up mid-line once newlines collapse. `\s+` after the hashes
    # keeps issue references such as #1234 intact.
    (re.compile(r"(?:^|\s)#{1,6}\s+"), " "),
    (re.compile(r"^\s{0,3}[-*+]\s+", re.MULTILINE), "\u00b7 "),  # bullets
    (re.compile(r"^\s{0,3}>\s?", re.MULTILINE), ""),      # quotes
    (re.compile(r"\*\*|__|~~"), ""),                      # bold / strike
    (re.compile(r"(?<![\w*])\*(?![\s*])"), ""),           # italics opener
    (re.compile(r"`"), ""),                               # inline code ticks
    (re.compile(r"^\s*[-=]{3,}\s*$", re.MULTILINE), " "),  # rules
    (re.compile(r"https?://\S{40,}"), ""),                 # long bare URLs
)

# Boilerplate that opens a lot of GitHub release bodies and says nothing.
_LEAD_NOISE = re.compile(
    r"^(?:what'?s\s+changed|changelog|release\s+notes|highlights)\s*[:\u00b7-]?\s*",
    re.IGNORECASE,
)


def strip_markdown(text: str) -> str:
    for pattern, replacement in _MD_RULES:
        text = pattern.sub(replacement, text or "")
    return re.sub(r"\s+", " ", text).strip()


def excerpt(item: ReleaseItem, length: int = 220) -> str:
    """Short plain-text teaser: the AI headline when present, else the body opening."""
    summary = item.summary or {}
    if summary.get("headline"):
        return summary["headline"][:length]

    text = strip_markup(item.body) if item.body_format == "html" else strip_markdown(item.body)
    text = _LEAD_NOISE.sub("", text).strip()
    # Bodies often open by repeating the version we already show in the heading.
    if item.version and text.lower().startswith(item.version.lower()):
        text = text[len(item.version) :].lstrip(" :-\u00b7")
    text = _LEAD_NOISE.sub("", text).lstrip(" :-\u00b7")
    if len(text) <= length:
        return text
    return text[: length - 1].rsplit(" ", 1)[0] + "\u2026"
