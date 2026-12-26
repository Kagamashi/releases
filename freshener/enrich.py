"""Cheap, deterministic signal extraction - runs for every item, with or without AI."""

from __future__ import annotations

import re

from .models import ReleaseItem

TAG_RE = re.compile(r"<[^>]+>")

PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "breaking": (
        re.compile(r"breaking[\s-]?change", re.IGNORECASE),
        re.compile(r"\bBREAKING\b"),
        re.compile(r"backward[s]?[\s-]incompatib", re.IGNORECASE),
        re.compile(r"\bincompatible change", re.IGNORECASE),
        re.compile(r"\bmigration (?:guide|required)", re.IGNORECASE),
    ),
    "security": (
        re.compile(r"\bCVE-\d{4}-\d{4,}\b"),
        re.compile(r"\bGHSA-[0-9a-z]{4}-[0-9a-z]{4}-[0-9a-z]{4}\b", re.IGNORECASE),
        re.compile(r"security (?:fix|patch|update|advisory|release)", re.IGNORECASE),
        re.compile(r"vulnerabilit(?:y|ies)", re.IGNORECASE),
    ),
    "deprecation": (
        re.compile(r"deprecat", re.IGNORECASE),
        re.compile(r"\bend[- ]of[- ]life\b", re.IGNORECASE),
        re.compile(r"\bEOL\b"),
        re.compile(r"will be (?:removed|retired|shut down|discontinued)", re.IGNORECASE),
        re.compile(r"\bsunset(?:ting)?\b", re.IGNORECASE),
        re.compile(r"\bretirement\b", re.IGNORECASE),
    ),
}

MAJOR_VERSION = re.compile(r"^v?(\d+)\.0\.0?$|^v?(\d+)\.0$")
MODEL_HINT = re.compile(
    r"\b(gpt|claude|gemini|opus|sonnet|haiku|llama|mistral|nano banana|o\d|embedding)\b",
    re.IGNORECASE,
)


def plain_text(item: ReleaseItem) -> str:
    body = item.body or ""
    if item.body_format == "html":
        body = TAG_RE.sub(" ", body)
        body = re.sub(r"&[a-zA-Z#0-9]+;", " ", body)
    return f"{item.title}\n{body}"


def risk_from_flags(flags: dict[str, bool]) -> str:
    if flags.get("breaking") or flags.get("security"):
        return "high"
    if flags.get("deprecation") or flags.get("major"):
        return "medium"
    return "low"


def enrich(item: ReleaseItem) -> ReleaseItem:
    """Attach heuristic flags and a baseline risk level. Idempotent."""
    text = plain_text(item)
    flags = {name: any(p.search(text) for p in patterns) for name, patterns in PATTERNS.items()}
    flags["major"] = bool(item.version and MAJOR_VERSION.match(item.version))
    flags["model"] = item.category == "ai" and bool(MODEL_HINT.search(item.title))
    item.flags = flags
    item.risk = risk_from_flags(flags)
    return item


SECTION_HEADING = re.compile(
    r"^\s{0,3}(?:#{1,6}\s*|\*\*)\s*(?P<title>[^\n*]{0,60}?)\s*\**\s*$", re.MULTILINE
)
BULLET = re.compile(r"^\s{0,3}[-*+]\s+(?P<text>.+?)\s*$", re.MULTILINE)
SECTION_KINDS = (
    ("breaking", ("breaking", "incompatib", "removed", "migration")),
    ("security", ("security", "cve", "vulnerab")),
    ("deprecations", ("deprecat", "retire", "sunset")),
)
MAX_FALLBACK_BULLETS = 6


def fallback_highlights(item: ReleaseItem) -> dict[str, list[str]]:
    """Pull 'Breaking changes'/'Security' sections straight out of the notes.

    Used when no AI summary exists, so the permalink still leads with the part
    that matters instead of a wall of changelog.
    """
    if item.body_format != "markdown" or not item.body:
        return {}

    text = item.body
    headings = list(SECTION_HEADING.finditer(text))
    found: dict[str, list[str]] = {}

    for index, heading in enumerate(headings):
        title = (heading.group("title") or "").lower()
        if not title:
            continue
        kind = next(
            (name for name, needles in SECTION_KINDS if any(n in title for n in needles)),
            None,
        )
        if kind is None or kind in found:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        bullets = [
            re.sub(r"\s+", " ", m.group("text")).strip()
            for m in BULLET.finditer(text[heading.end() : end])
        ]
        bullets = [b for b in bullets if b][:MAX_FALLBACK_BULLETS]
        if bullets:
            found[kind] = bullets
    return found


def apply_summary_risk(item: ReleaseItem) -> ReleaseItem:
    """Let an AI summary raise (never silently lower) the heuristic risk level."""
    summary = item.summary or {}
    order = {"low": 0, "medium": 1, "high": 2}
    model_risk = summary.get("risk")
    if model_risk in order and order[model_risk] > order.get(item.risk, 0):
        item.risk = model_risk
    if summary.get("breaking"):
        item.flags["breaking"] = True
    if summary.get("security"):
        item.flags["security"] = True
    if summary.get("deprecations"):
        item.flags["deprecation"] = True
    return item
