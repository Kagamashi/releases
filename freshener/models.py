"""Core data structures shared by every stage of the pipeline."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any

RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


def slugify(value: str, max_length: int = 60) -> str:
    """Turn arbitrary text into a filesystem- and URL-safe slug."""
    value = unicodedata.normalize("NFKD", value or "")
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-.")
    value = re.sub(r"-{2,}", "-", value).lower()
    if not value:
        value = "item"
    if len(value) > max_length:
        value = value[:max_length].rstrip("-.")
    # Windows-hostile names, just in case someone clones on Windows.
    if value.upper().split(".")[0] in {
        "CON", "PRN", "AUX", "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }:
        value = f"_{value}"
    return value


@dataclass
class Source:
    """One tracked product, as declared in sources.yaml."""

    id: str
    name: str
    kind: str  # github | rss | html
    category: str
    vendor: str = ""
    tags: list[str] = field(default_factory=list)
    homepage: str = ""
    enabled: bool = True
    fragile: bool = False

    # The endoflife.date product id, or "none" when the product is known not to be
    # tracked there. Every entry in sources.yaml states one or the other. Empty
    # means "nobody has checked": the MCP server then guesses from the
    # endoflife.date index, which can change without this repository noticing.
    eol_product: str = ""

    # kind: github
    repo: str = ""
    tag_include: str = ""
    tag_exclude: str = ""
    include_prerelease: bool = False
    fallback_to_tags: bool = False

    # kind: rss
    feed: str = ""
    title_strip: str = ""
    title_from_body: bool = False
    title_is_version: bool = False

    # kind: rss | html - keep/drop entries by regex over title + tags
    filter_any: str = ""
    exclude_any: str = ""

    # kind: html
    url: str = ""
    selector: str = ""
    heading_level: str = "h2"

    max_items: int = 0  # 0 -> use the global fetch.per_source value

    @property
    def display_vendor(self) -> str:
        return self.vendor or self.name

    @property
    def link(self) -> str:
        if self.homepage:
            return self.homepage
        if self.repo:
            return f"https://github.com/{self.repo}"
        return self.url or self.feed or ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReleaseItem:
    """A single release/changelog entry, normalised across all source kinds."""

    id: str
    source_id: str
    source_name: str
    vendor: str
    category: str
    version: str
    title: str
    url: str
    published_at: str  # ISO-8601, UTC, e.g. 2026-12-24T10:00:00Z
    slug: str = ""
    tags: list[str] = field(default_factory=list)
    body: str = ""
    body_format: str = "markdown"  # markdown | html
    compare_url: str = ""
    first_seen_at: str = ""
    flags: dict[str, bool] = field(default_factory=dict)
    risk: str = "low"
    summary: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if not self.slug:
            self.slug = slugify(self.version or self.title)

    @property
    def path(self) -> str:
        """Site-relative permalink path, always with a trailing slash."""
        return f"r/{self.source_id}/{self.slug}/"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ReleaseItem:
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known})


def make_release_id(source_id: str, slug: str) -> str:
    return f"{source_id}--{slugify(slug)}"
