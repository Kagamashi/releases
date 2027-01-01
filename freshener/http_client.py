"""Shared HTTP plumbing: conditional GETs for the source adapters and the MCP server.

It sits outside `sources/` on purpose. Importing anything from that package loads
every adapter, and with them BeautifulSoup and feedparser, which an installed MCP
server does not have.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import requests

from . import __version__

log = logging.getLogger(__name__)

# Names the software to the servers we poll, and nothing else: no repository
# URL and no contact address, so no personal detail leaves with the request.
# Deliberately not "releases/x" - that tells an upstream operator nothing.
USER_AGENT = f"release-freshener/{__version__}"


class SourceError(RuntimeError):
    """A source could not be fetched; the run keeps its previously known items."""


class NotModified(Exception):
    """Upstream answered 304 - nothing changed since the last run."""


@dataclass
class FetchContext:
    """Everything an adapter needs besides its own Source declaration."""

    session: requests.Session
    timeout: float | tuple[float, float] = 30  # or (connect, read)
    limit: int = 5
    github_token: str = ""
    cache: dict[str, Any] = field(default_factory=dict)
    use_cache: bool = True
    now: datetime = field(default_factory=lambda: datetime.now(UTC))

    def get(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        cache_key: str = "",
    ) -> requests.Response:
        """GET with conditional-request support.

        Raises NotModified when the server reports 304, SourceError otherwise.
        """
        request_headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}
        request_headers.update(headers or {})

        entry = self.cache.get(cache_key) if (self.use_cache and cache_key) else None
        if entry:
            if entry.get("etag"):
                request_headers["If-None-Match"] = entry["etag"]
            elif entry.get("last_modified"):
                request_headers["If-Modified-Since"] = entry["last_modified"]

        try:
            response = self.session.get(url, headers=request_headers, timeout=self.timeout)
        except requests.RequestException as exc:
            raise SourceError(f"request to {url} failed: {exc}") from exc

        if response.status_code == 304:
            raise NotModified(url)

        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            reset = response.headers.get("X-RateLimit-Reset", "?")
            raise SourceError(
                f"GitHub API rate limit exhausted (resets at epoch {reset}). "
                "Set GITHUB_TOKEN to raise the limit from 60 to 5000 requests/hour."
            )

        if not response.ok:
            raise SourceError(f"{url} returned HTTP {response.status_code}")

        if self.use_cache and cache_key:
            self.cache[cache_key] = {
                "etag": response.headers.get("ETag", ""),
                "last_modified": response.headers.get("Last-Modified", ""),
                "checked_at": self.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        return response

    def github_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.github_token:
            headers["Authorization"] = f"Bearer {self.github_token}"
        return headers


def iso_utc(value: datetime) -> str:
    """Format a datetime as a UTC ISO-8601 string with a Z suffix."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
