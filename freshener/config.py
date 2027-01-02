"""Loading and validation of settings.yaml / sources.yaml / subscribers.yaml."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .models import Source

ROOT = Path(os.environ.get("FRESHENER_ROOT", Path(__file__).resolve().parent.parent))

DEFAULT_SETTINGS: dict[str, Any] = {
    "site": {
        "title": "Release Radar",
        "tagline": "",
        "base_url": "",
        "author": "Release Radar",
    },
    "fetch": {"per_source": 5, "backfill_per_source": 20, "timeout": 30},
    "retention": {
        "main_days": 180,
        "main_per_source": 15,
        "history_days": 365,
        "history_per_source": 40,
    },
    "summaries": {
        "enabled": True,
        "model": "claude-haiku-5-5",
        "language": "en",
        "max_per_run": 25,
        "max_input_chars": 20000,
        "max_output_tokens": 4000,
    },
    "notify": {
        "daily_min_risk": "medium",
        "weekly_weekday": 0,
        "subject_prefix": "[Release Radar]",
        "max_items": 25,
    },
    "categories": [],
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


@dataclass
class Paths:
    root: Path

    @property
    def docs(self) -> Path:
        return self.root / "docs"

    @property
    def data(self) -> Path:
        return self.docs / "data"

    @property
    def releases_json(self) -> Path:
        return self.data / "releases.json"

    @property
    def history_json(self) -> Path:
        return self.data / "history.json"

    @property
    def status_json(self) -> Path:
        return self.data / "status.json"

    @property
    def summaries(self) -> Path:
        return self.root / "data" / "summaries"

    @property
    def state(self) -> Path:
        return self.root / "state"

    @property
    def http_cache(self) -> Path:
        return self.state / "http_cache.json"

    @property
    def last_digest(self) -> Path:
        return self.state / "last_digest.json"

    @property
    def templates(self) -> Path:
        return self.root / "templates"

    @property
    def assets(self) -> Path:
        return self.root / "assets"

    @property
    def og(self) -> Path:
        return self.docs / "og"

    @property
    def preview(self) -> Path:
        return self.root / ".preview"


@dataclass
class Config:
    settings: dict[str, Any]
    sources: list[Source]
    subscribers: list[dict[str, Any]]
    paths: Paths
    category_order: list[str] = field(default_factory=list)

    # -- convenience accessors -------------------------------------------------
    @property
    def site(self) -> dict[str, Any]:
        return self.settings["site"]

    @property
    def base_url(self) -> str:
        return str(self.site.get("base_url", "")).rstrip("/")

    @property
    def categories(self) -> list[dict[str, Any]]:
        return self.settings.get("categories", [])

    def category(self, category_id: str) -> dict[str, Any]:
        for item in self.categories:
            if item.get("id") == category_id:
                return item
        return {"id": category_id, "name": category_id.title(), "icon": "??", "color": "#64748b"}

    def source(self, source_id: str) -> Source | None:
        for item in self.sources:
            if item.id == source_id:
                return item
        return None

    def enabled_sources(self) -> list[Source]:
        return [s for s in self.sources if s.enabled]


def load_sources(raw: dict[str, Any], known_categories: set[str]) -> list[Source]:
    known_fields = set(Source.__dataclass_fields__)
    sources: list[Source] = []
    seen: set[str] = set()
    for entry in raw.get("sources", []) or []:
        unknown = set(entry) - known_fields
        if unknown:
            raise ValueError(
                f"sources.yaml: entry {entry.get('id', '?')!r} has unknown field(s): "
                f"{', '.join(sorted(unknown))}"
            )
        source = Source(**entry)
        if source.id in seen:
            raise ValueError(f"sources.yaml: duplicate source id {source.id!r}")
        seen.add(source.id)
        if source.kind not in {"github", "rss", "html"}:
            raise ValueError(f"sources.yaml: {source.id!r} has unsupported kind {source.kind!r}")
        if known_categories and source.category not in known_categories:
            raise ValueError(
                f"sources.yaml: {source.id!r} uses category {source.category!r} "
                "which is not declared in settings.yaml"
            )
        sources.append(source)
    return sources


def subscribers_from_env(raw: str | None) -> list[dict[str, Any]]:
    """Parse the DIGEST_SUBSCRIBERS secret.

    Recipient addresses are personal data and this repository is public, so the
    list can live in a secret instead of subscribers.yaml. Two accepted shapes:

        a@example.com, b@example.com          -> daily, all categories
        - email: a@example.com                -> full YAML, same fields as
          frequency: weekly                      subscribers.yaml
          categories: [ai, data]
    """
    raw = (raw or "").strip()
    if not raw:
        return []

    parsed: Any = None
    if raw.lstrip().startswith(("-", "[", "{", "subscribers:")):
        try:
            parsed = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            # The parser quotes the text around the mistake, and the log of a public
            # repository is public. `from None` keeps it out of a traceback too.
            mark = getattr(exc, "problem_mark", None)
            where = f" (line {mark.line + 1})" if mark else ""
            raise ValueError(f"DIGEST_SUBSCRIBERS is not valid YAML{where}") from None
    if isinstance(parsed, dict):
        parsed = parsed.get("subscribers")
    if parsed is None:
        parsed = [p.strip() for p in raw.replace("\n", ",").replace(";", ",").split(",")]

    subscribers: list[dict[str, Any]] = []
    for number, entry in enumerate(parsed, start=1):
        if isinstance(entry, str):
            if entry.strip():
                subscribers.append({"email": entry.strip()})
        elif isinstance(entry, dict) and entry.get("email"):
            subscribers.append(dict(entry))
        elif entry:
            raise ValueError(f"DIGEST_SUBSCRIBERS: entry {number} has no e-mail address")
    return subscribers


def load_config(root: Path | None = None) -> Config:
    root = Path(root) if root else ROOT
    settings = _deep_merge(DEFAULT_SETTINGS, _read_yaml(root / "settings.yaml"))
    categories = {c["id"] for c in settings.get("categories", [])}
    sources = load_sources(_read_yaml(root / "sources.yaml"), categories)
    # The secret wins over the file: it is how a public repo keeps addresses private.
    subscribers = subscribers_from_env(os.environ.get("DIGEST_SUBSCRIBERS"))
    if not subscribers:
        subscribers = _read_yaml(root / "subscribers.yaml").get("subscribers") or []

    # Keep the category order from settings.yaml, then anything extra alphabetically.
    order = [c["id"] for c in settings.get("categories", [])]
    for source in sources:
        if source.category not in order:
            order.append(source.category)

    return Config(
        settings=settings,
        sources=sources,
        subscribers=subscribers,
        paths=Paths(root=root),
        category_order=order,
    )
