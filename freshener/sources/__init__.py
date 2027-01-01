"""Source adapters: one module per kind of upstream."""

from __future__ import annotations

from ..http_client import FetchContext, NotModified, SourceError
from ..models import ReleaseItem, Source
from . import github, html_changelog, rss

ADAPTERS = {
    "github": github.fetch,
    "rss": rss.fetch,
    "html": html_changelog.fetch,
}


def fetch_source(source: Source, ctx: FetchContext) -> list[ReleaseItem]:
    try:
        adapter = ADAPTERS[source.kind]
    except KeyError:  # pragma: no cover - guarded by config validation
        raise SourceError(f"unsupported source kind {source.kind!r}") from None
    return adapter(source, ctx)


__all__ = ["ADAPTERS", "FetchContext", "NotModified", "SourceError", "fetch_source"]
