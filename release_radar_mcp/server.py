"""The Release Radar MCP server: three tools an agent can ask about tool versions.

    list_tools()                     what is tracked, and where each one stands
    get_latest_release(tool)         the newest stable release of one tool
    check_version(tool, version)     am I outdated - and is what I run still supported

Answers come from the data this repository already publishes (`docs/data/releases.json`,
as of the last "Refresh releases" run). In a checkout that is a file on disk, so
`list_tools` and `get_latest_release` make no network calls at all. An installed server
downloads it from the project's site, at most once an hour (see `remote.py`).
`check_version` adds one cached endoflife.date lookup for the support verdict.
"""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from freshener.models import ReleaseItem, Source
from freshener.store import iso, parse_iso

from . import __version__
from .catalog import CatalogueUnavailable, ResolutionError, Snapshot, SourceCheck
from .eol import EolClient, EolInfo
from .remote import open_catalog
from .versions import compare, normalize

log = logging.getLogger(__name__)

# How many intermediate releases to enumerate in a check_version answer. Enough to
# see what is coming, short enough that the model does not drown in a changelog.
MAX_MISSED = 10

# How old the last check may be before check_version says so in its advice. The
# schedule runs once a day, so healthy data is at most about 24 hours old. Passing 48
# hours takes two missed runs in a row: one failed or delayed run does not put a caveat
# on every answer, but a paused schedule does after two days.
STALE_AFTER = timedelta(hours=48)

mcp = MCPServer(
    "Release Radar",
    version=__version__,
    website_url="https://kagamashi.github.io/release-radar/",
    instructions=(
        "Answers questions about the current versions of infrastructure, data and AI "
        "tooling - Kubernetes, Terraform, Databricks, Airflow, the cloud CLIs, the model "
        "vendors and more. Use `list_tools` to discover what is tracked, "
        "`get_latest_release` for the newest version of one tool, and `check_version` to "
        "judge whether a version someone is running is current, behind, or past its "
        "end of life. Version data is only as fresh as the last time the pipeline "
        "checked that tool, which may be days or weeks ago: both `get_latest_release` "
        "and `check_version` return that time as `checked_at`. Anything released since "
        "is missing from the answer, so when `checked_at` is old or null, say so "
        "instead of presenting the version as current."
    ),
)

_catalog = open_catalog()
_eol: EolClient | None = None


def _eol_client(snap: Snapshot) -> EolClient:
    global _eol
    if _eol is None:
        _eol = EolClient(snap.config)
    return _eol


# --------------------------------------------------------------------- schemas
CHECKED_AT = (
    "When this tool's upstream was last successfully checked, ISO-8601 UTC. Releases "
    "published after this are not in the answer. None when that is not known: the last "
    "check failed, or none is recorded."
)


class TrackedTool(BaseModel):
    """One entry in the catalogue."""

    id: str = Field(description="Stable id; pass this to the other tools.")
    name: str
    vendor: str
    category: str
    tags: list[str]
    homepage: str = Field(description="Upstream project or changelog page.")
    latest_version: str | None = Field(description="None when nothing has been seen yet.")
    latest_released_at: str | None = Field(description="ISO-8601 UTC.")
    permalink: str | None = Field(description="Release Radar page for that release.")
    versioned: bool = Field(
        description=(
            "False for sources that publish dated changelog entries rather than "
            "version numbers; check_version cannot compare those."
        )
    )


NOTES_AVAILABLE = (
    "False when there are no release notes here, or only a link to them. `breaking` and "
    "`security` come from the notes, so then false means unknown, not no."
)


class ReleaseSummary(BaseModel):
    """The short form of a release, used for the ones you have missed."""

    version: str
    released_at: str
    breaking: bool
    security: bool
    notes_available: bool = Field(description=NOTES_AVAILABLE)
    title: str


class LatestRelease(BaseModel):
    tool_id: str
    name: str
    vendor: str
    version: str
    released_at: str = Field(description="ISO-8601 UTC.")
    url: str = Field(description="Upstream release notes.")
    permalink: str = Field(description="Release Radar page, with the summary and flags.")
    breaking: bool
    security: bool
    notes_available: bool = Field(description=NOTES_AVAILABLE)
    risk: str = Field(description="low | medium | high")
    headline: str | None = Field(description="One-line summary, when one has been generated.")
    tldr: list[str] = Field(description="3-5 bullets, when a summary has been generated.")
    data_age_hours: float = Field(description="How long ago this release was published, in hours.")
    checked_at: str | None = Field(description=CHECKED_AT)


class EolStatus(BaseModel):
    product: str = Field(description="The endoflife.date product this came from.")
    cycle: str = Field(description="The release series, e.g. '1.16'.")
    is_eol: bool
    eol_from: str | None = Field(description="Date support ends or ended, when published.")
    is_maintained: bool
    is_lts: bool
    latest_in_cycle: str | None


class VersionCheck(BaseModel):
    status: str = Field(
        description=(
            "latest | outdated | ahead | end_of_life | unknown. 'end_of_life' takes "
            "precedence over 'outdated'. 'unknown' means the versions could not be "
            "compared - act on `reason`, do not assume either way."
        )
    )
    tool_id: str
    name: str
    current: str = Field(description="The version you asked about.")
    latest: str | None
    latest_released_at: str | None
    releases_behind: int | None = Field(
        description=("How many tracked releases have a higher version. None when not comparable.")
    )
    missed_releases: list[ReleaseSummary] = Field(
        description=(
            "The tracked releases above yours, up to the latest. At most "
            f"{MAX_MISSED}, highest first."
        )
    )
    eol: EolStatus | None
    permalink: str | None
    checked_at: str | None = Field(description=CHECKED_AT)
    advice: str = Field(
        description=(
            "What a human should do, in a sentence or two. Ends with a caveat when the "
            f"data is more than {STALE_AFTER.days} days old or its age is unknown; pass "
            "that on."
        )
    )
    reason: str | None = Field(description="Why the status is 'unknown', when it is.")


# ----------------------------------------------------------------------- tools
@mcp.tool()
def list_tools() -> list[TrackedTool]:
    """List every tool Release Radar tracks, with the highest stable version of each.

    Call this first to discover valid ids, or when the user's wording does not
    obviously map to a tool. Returns the whole catalogue - roughly 40 entries
    across AI models, data orchestration, cloud, Kubernetes and IaC.
    """
    try:
        snap = _catalog.snapshot()
    except CatalogueUnavailable as exc:
        raise ToolError(str(exc)) from exc
    out: list[TrackedTool] = []
    for source in snap.sources():
        latest = snap.latest(source.id)
        out.append(
            TrackedTool(
                id=source.id,
                name=source.name,
                vendor=source.display_vendor,
                category=source.category,
                tags=list(source.tags),
                homepage=source.link,
                latest_version=latest.version if latest else None,
                latest_released_at=latest.published_at if latest else None,
                permalink=snap.permalink(latest) if latest else None,
                versioned=bool(latest and normalize(latest.version)),
            )
        )
    out.sort(key=lambda t: (t.category, t.id))
    return out


@mcp.tool()
def get_latest_release(tool: str) -> LatestRelease:
    """Get the newest stable release of one tracked tool.

    `tool` is matched against ids, GitHub repos, display names, vendors, tags and
    categories, so "terraform", "hashicorp/terraform" and "Terraform" all reach the
    same entry. What comes back is the highest *stable* version, which is not always the
    most recently published one: projects keep patching older series after a new one.

    A name that matches more than one tool (a category like "k8s", or a tag several
    tools share) raises an error listing the candidates - call again with one of the
    ids it names. A name that matches nothing raises with the closest ids.
    """
    source, snap = _resolve(tool)
    item = snap.latest(source.id)
    if item is None:
        raise ToolError(
            f"{source.id!r} is tracked but no release has been recorded yet. "
            "This usually means the source was added recently or is currently failing."
        )

    summary = item.summary or {}
    return LatestRelease(
        tool_id=source.id,
        name=source.name,
        vendor=source.display_vendor,
        version=item.version or item.title,
        released_at=item.published_at,
        url=item.url,
        permalink=snap.permalink(item),
        breaking=bool(item.flags.get("breaking")),
        security=bool(item.flags.get("security")),
        notes_available=_has_notes(item),
        risk=item.risk,
        headline=summary.get("headline") or None,
        tldr=list(summary.get("tldr") or []),
        data_age_hours=_age_hours(item.published_at),
        checked_at=_checked_at(snap.check(source.id)),
    )


@mcp.tool()
def check_version(tool: str, version: str) -> VersionCheck:
    """Check whether a version someone is running is current, behind, or end-of-life.

    `version` is the version string as they would report it - "1.16.0", "v1.16.0"
    and "azure-cli-2.92.0" are all accepted.

    The verdict combines two sources: how many tracked releases are newer, and
    whether endoflife.date still considers that release series supported. A series
    that is past its end of life returns `end_of_life` even when only a patch or
    two behind - that is the more urgent fact.

    When the versions cannot be compared - some sources publish dated changelog
    entries rather than version numbers - the status is `unknown` and `reason`
    explains why. Do not report that as "up to date".

    The comparison with the newest release, a `latest` verdict included, is as of
    `checked_at`. When that is old or unknown, `advice` says so.
    """
    source, snap = _resolve(tool)
    items = snap.releases_by_source.get(source.id) or []
    latest = snap.latest(source.id)
    permalink = snap.permalink(latest) if latest else None
    eol = _lookup_eol(snap, source, version)
    check = snap.check(source.id)
    caveat = _freshness_caveat(check)

    def advise(text: str) -> str:
        return f"{text} {caveat}" if caveat else text

    base = {
        "tool_id": source.id,
        "name": source.name,
        "current": version,
        "latest": latest.version if latest else None,
        "latest_released_at": latest.published_at if latest else None,
        "permalink": permalink,
        "eol": _eol_status(eol),
        "checked_at": _checked_at(check),
    }

    if latest is None:
        return VersionCheck(
            status="unknown",
            releases_behind=None,
            missed_releases=[],
            advice=advise(
                f"No releases recorded for {source.id} yet, so there is nothing to compare against."
            ),
            reason="The catalogue has no release for this source.",
            **base,
        )

    order = compare(version, latest.version)
    if order is None:
        reason = f"{version!r} and {latest.version!r} are not both parseable as versions" + (
            " - this source publishes dated changelog entries, not version numbers."
            if normalize(latest.version) is None
            else "."
        )
        return VersionCheck(
            status="end_of_life" if eol and eol.is_eol else "unknown",
            releases_behind=None,
            missed_releases=[],
            advice=advise(
                _eol_advice(source, version, eol)
                if eol and eol.is_eol
                else f"Could not compare {version!r} against {latest.version!r}; "
                f"check {permalink or source.link} by hand."
            ),
            reason=reason,
            **base,
        )

    if order > 0:
        return VersionCheck(
            status="ahead",
            releases_behind=0,
            missed_releases=[],
            advice=advise(
                f"{version} is newer than the latest release Release Radar has seen "
                f"({latest.version}). It may be a pre-release, or the catalogue may be behind."
            ),
            reason=None,
            **base,
        )

    # Highest first, so that the latest leads and is never the one cut off. By date, a
    # run of backports to older series would come before it.
    # Pre-releases are not something to have missed, unless there is nothing else.
    stable_only = not normalize(latest.version).is_prerelease
    missed = sorted(
        (
            i
            for i in items
            if (compare(i.version, version) or 0) > 0
            and not (stable_only and normalize(i.version).is_prerelease)
            and (compare(i.version, latest.version) or 0) <= 0
        ),
        key=lambda i: normalize(i.version),
        reverse=True,
    )
    missed_models = [
        ReleaseSummary(
            version=i.version,
            released_at=i.published_at,
            breaking=bool(i.flags.get("breaking")),
            security=bool(i.flags.get("security")),
            notes_available=_has_notes(i),
            title=i.title,
        )
        for i in missed[:MAX_MISSED]
    ]

    if eol and eol.is_eol:
        return VersionCheck(
            status="end_of_life",
            releases_behind=len(missed),
            missed_releases=missed_models,
            advice=advise(_eol_advice(source, version, eol)),
            reason=None,
            **base,
        )

    if order == 0:
        return VersionCheck(
            status="latest",
            releases_behind=0,
            missed_releases=[],
            advice=advise(f"{source.name} {version} is the newest release tracked here."),
            reason=None,
            **base,
        )

    return VersionCheck(
        status="outdated",
        releases_behind=len(missed),
        missed_releases=missed_models,
        advice=advise(_outdated_advice(source, version, latest, missed)),
        reason=None,
        **base,
    )


# ------------------------------------------------------------------- internals
def _resolve(tool: str) -> tuple[Source, Snapshot]:
    try:
        return _catalog.resolve(tool)
    except (ResolutionError, CatalogueUnavailable) as exc:
        # ToolError text is meant for the model: it should be enough to retry with.
        raise ToolError(str(exc)) from exc


def _lookup_eol(snap: Snapshot, source: Source, version: str) -> EolInfo | None:
    try:
        return _eol_client(snap).lookup(source, version)
    except Exception as exc:  # noqa: BLE001 - an EOL outage must not fail the call
        log.warning("EOL lookup for %s %s failed: %s", source.id, version, exc)
        return None


def _eol_status(info: EolInfo | None) -> EolStatus | None:
    if info is None:
        return None
    return EolStatus(
        product=info.product,
        cycle=info.cycle,
        is_eol=info.is_eol,
        eol_from=info.eol_from,
        is_maintained=info.is_maintained,
        is_lts=info.is_lts,
        latest_in_cycle=info.latest_in_cycle,
    )


def _eol_advice(source: Source, version: str, eol: EolInfo) -> str:
    when = f" on {eol.eol_from}" if eol.eol_from else ""
    return (
        f"{source.name} {version} is on the {eol.cycle} series, which reached end of life"
        f"{when} and no longer receives security fixes. Plan an upgrade."
    )


_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)|https?://\S+|<[^>]+>")
_WORD = re.compile(r"[A-Za-z]{2,}")
# What Kubernetes writes around its links: "See [...]. Additional binary downloads are
# linked in the [...]". Istio, Elasticsearch and Trino write less.
POINTER_WORDS = 13
# A changelog entry, however short: a list item that says something besides its links.
_ENTRY = re.compile(r"^\s*[-*+] .*[A-Za-z]{2,}\W+[A-Za-z]{2,}", re.MULTILINE)


def _has_notes(item: ReleaseItem) -> bool:
    """Whether there was anything to take the breaking and security flags from."""
    if item.flags.get("breaking") or item.flags.get("security"):
        return True  # they came from somewhere
    text, links = _LINK.subn(" ", item.body)
    if _ENTRY.search(text):
        return True
    words = len(_WORD.findall(text))
    return words > (POINTER_WORDS if links else 0)


def _outdated_advice(
    source: Source, version: str, latest: ReleaseItem, missed: list[ReleaseItem]
) -> str:
    breaking = sum(1 for i in missed if i.flags.get("breaking"))
    security = sum(1 for i in missed if i.flags.get("security"))
    unread = sum(1 for i in missed if not _has_notes(i))
    parts = [
        f"{source.name} {version} is {len(missed)} release(s) behind {latest.version}"
        f" ({latest.published_at[:10]})."
    ]
    if security:
        parts.append(f"{security} of them carry security fixes - upgrade sooner rather than later.")
    elif breaking:
        parts.append(f"{breaking} contain breaking changes; read those notes before upgrading.")
    elif not unread:
        parts.append("None are flagged breaking or security-related.")
    if unread:
        # Silence here would read as "we looked, and there is nothing".
        parts.append(
            f"Release Radar has no notes for {unread} of them, so it cannot tell whether they "
            f"fix security problems or break anything. Read {latest.url} before deciding."
        )
    return " ".join(parts)


def _checked_at(check: SourceCheck) -> str | None:
    return iso(check.checked_at) if check.checked_at else None


def _freshness_caveat(check: SourceCheck) -> str | None:
    """What to add to the advice when the data may no longer be current."""
    if check.failed:
        when = f" on {iso(check.attempted_at)[:10]}" if check.attempted_at else ""
        return f"The last check for new releases{when} failed, so newer ones may be missing."
    if check.checked_at is None:
        return (
            "It is not known when this tool was last checked for new releases, "
            "so newer ones may be missing."
        )
    age = datetime.now(UTC) - check.checked_at
    if age <= STALE_AFTER:
        return None
    return (
        f"This tool was last checked for new releases {age.days} days ago "
        f"({iso(check.checked_at)[:10]}), so newer ones may be missing."
    )


def _age_hours(published_at: str) -> float:
    moment = parse_iso(published_at)
    if moment is None:
        return 0.0
    delta = datetime.now(UTC) - moment
    return round(delta.total_seconds() / 3600, 1)


if __name__ == "__main__":  # pragma: no cover
    mcp.run()
