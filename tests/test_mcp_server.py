"""MCP server tests.

Every test runs against the SDK's in-memory client - no subprocess, no port - and
against a throwaway project root, so nothing here touches the network or the real
catalogue. The endoflife.date client is replaced outright; its own HTTP behaviour
is not what these tests are about.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from mcp import Client

from freshener.models import ReleaseItem
from freshener.store import iso
from release_radar_mcp import server as srv
from release_radar_mcp.catalog import Catalog, newest_version
from release_radar_mcp.eol import EolInfo

SETTINGS = """
site:
  title: "Test Radar"
  base_url: "https://example.test/rr"
retention:
  main_days: 3650
  main_per_source: 50
  history_days: 3650
  history_per_source: 50
categories:
  - id: data
    name: "Data"
  - id: ai
    name: "AI"
"""

SOURCES = """
sources:
  - id: demo-tool
    name: Demo Tool
    vendor: Demo
    kind: github
    repo: demo/tool
    category: data
    tags: [cli, demo]
    eol_product: demo-tool
  - id: other-tool
    name: Other Tool
    vendor: Other
    kind: github
    repo: other/tool
    category: data
    tags: [cli]
  - id: demo-feed
    name: Demo Feed
    vendor: DemoVendor
    kind: rss
    feed: https://example.test/feed.xml
    category: ai
    tags: [llm]
"""


def _release(source_id: str, name: str, version: str, published: str, **flags):
    slug = version or published[:10]
    return {
        "id": f"{source_id}--{slug}",
        "source_id": source_id,
        "source_name": name,
        "vendor": "Demo",
        "category": "data" if source_id != "demo-feed" else "ai",
        "version": version,
        "title": version or f"Changelog {published[:10]}",
        "url": f"https://example.test/{source_id}/{slug}",
        "published_at": published,
        "slug": slug,
        "tags": [],
        "body": flags.get("body", "Fixes a crash on start."),
        "body_format": "markdown",
        "compare_url": "",
        "first_seen_at": published,
        "flags": {
            "breaking": flags.get("breaking", False),
            "security": flags.get("security", False),
            "deprecation": False,
            "major": False,
            "model": False,
        },
        "risk": flags.get("risk", "low"),
        "summary": flags.get("summary"),
    }


RELEASES = [
    _release(
        "demo-tool",
        "Demo Tool",
        "v2.0.1",
        "2026-12-20T10:00:00Z",
        security=True,
        risk="high",
        summary={"headline": "Patch with a CVE fix", "tldr": ["Fixes CVE-2026-0001"]},
    ),
    _release(
        "demo-tool", "Demo Tool", "v2.0.0", "2026-11-01T10:00:00Z", breaking=True, risk="high"
    ),
    _release("demo-tool", "Demo Tool", "v1.2.0", "2026-09-01T10:00:00Z"),
    _release("demo-tool", "Demo Tool", "v1.1.0", "2026-08-01T10:00:00Z"),
    _release("other-tool", "Other Tool", "v3.1.0", "2026-12-01T10:00:00Z"),
    # A dated changelog entry: no version at all.
    _release("demo-feed", "Demo Feed", "", "2026-12-15T10:00:00Z"),
]


def _ago(**delta) -> str:
    return iso(datetime.now(UTC) - timedelta(**delta))


def _status(checked_at: str | None, status: str = "ok") -> dict:
    return {"status": status, "checked_at": checked_at, "items": 5, "new": 0, "message": ""}


def _write_status(project: Path, payload) -> None:
    """Write status.json: a dict as JSON, a string verbatim (for malformed files)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    (project / "docs" / "data" / "status.json").write_text(text, encoding="utf-8")


class FakeEol:
    """Stands in for EolClient. Returns whatever the test queued, never calls out."""

    def __init__(self, answers: dict[str, EolInfo] | None = None) -> None:
        self.answers = answers or {}
        self.calls: list[tuple[str, str]] = []

    def lookup(self, source, version):
        self.calls.append((source.id, version))
        return self.answers.get(source.id)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "settings.yaml").write_text(SETTINGS, encoding="utf-8")
    (tmp_path / "sources.yaml").write_text(SOURCES, encoding="utf-8")
    data = tmp_path / "docs" / "data"
    data.mkdir(parents=True)
    (data / "releases.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "generated_at": "2026-12-20T12:00:00Z",
                "releases": RELEASES,
            }
        ),
        encoding="utf-8",
    )
    # Healthy by default: every source checked an hour ago.
    checked = _ago(hours=1)
    _write_status(
        tmp_path,
        {
            "checked_at": checked,
            "sources": {s: _status(checked) for s in ("demo-tool", "other-tool", "demo-feed")},
        },
    )
    return tmp_path


@pytest.fixture
def eol() -> FakeEol:
    return FakeEol()


@pytest.fixture(autouse=True)
def _wire(project: Path, eol: FakeEol, monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the module-level server at the throwaway project and the fake EOL client."""
    monkeypatch.setattr(srv, "_catalog", Catalog(project))
    monkeypatch.setattr(srv, "_eol_client", lambda snap: eol)


@pytest.fixture
async def client():
    async with Client(srv.mcp, raise_exceptions=True) as c:
        yield c


def _payload(result):
    assert not result.is_error, result.content
    return result.structured_content


# ------------------------------------------------------------------ list_tools
@pytest.mark.anyio
async def test_list_tools_returns_the_catalogue(client: Client) -> None:
    tools = _payload(await client.call_tool("list_tools", {}))["result"]
    by_id = {t["id"]: t for t in tools}
    assert set(by_id) == {"demo-tool", "other-tool", "demo-feed"}

    demo = by_id["demo-tool"]
    assert demo["latest_version"] == "v2.0.1"
    assert demo["permalink"] == "https://example.test/rr/r/demo-tool/v2.0.1/"
    assert demo["versioned"] is True
    # The RSS source publishes dated entries, so it cannot be version-compared.
    assert by_id["demo-feed"]["versioned"] is False


@pytest.mark.anyio
async def test_server_exposes_exactly_the_three_documented_tools(client: Client) -> None:
    names = {t.name for t in (await client.list_tools()).tools}
    assert names == {"list_tools", "get_latest_release", "check_version"}


# ----------------------------------------------------------- get_latest_release
@pytest.mark.anyio
async def test_get_latest_release_returns_the_newest_stable(client: Client) -> None:
    out = _payload(await client.call_tool("get_latest_release", {"tool": "demo-tool"}))
    assert out["version"] == "v2.0.1"
    assert out["security"] is True
    assert out["risk"] == "high"
    assert out["headline"] == "Patch with a CVE fix"
    assert out["tldr"] == ["Fixes CVE-2026-0001"]
    assert out["permalink"] == "https://example.test/rr/r/demo-tool/v2.0.1/"


@pytest.mark.anyio
@pytest.mark.parametrize("query", ["demo-tool", "DEMO-TOOL", "demo/tool", "Demo Tool", "Demo"])
async def test_tool_names_resolve_several_ways(client: Client, query: str) -> None:
    out = _payload(await client.call_tool("get_latest_release", {"tool": query}))
    assert out["tool_id"] == "demo-tool"


@pytest.mark.anyio
async def test_an_ambiguous_name_is_an_error_naming_the_candidates(client: Client) -> None:
    # Both repos end in "tool", and both carry the "cli" tag: guessing would be worse
    # than asking.
    result = await client.call_tool("get_latest_release", {"tool": "tool"})
    assert result.is_error
    text = result.content[0].text
    assert "demo-tool" in text and "other-tool" in text


@pytest.mark.anyio
async def test_a_category_name_lists_the_tools_in_it(client: Client) -> None:
    # "data" is a category, not a tool. Naming its members beats "not tracked":
    # it is how someone actually asks, and the reply is directly actionable.
    result = await client.call_tool("get_latest_release", {"tool": "data"})
    assert result.is_error
    text = result.content[0].text
    assert "demo-tool" in text and "other-tool" in text


@pytest.mark.anyio
async def test_an_unknown_tool_suggests_near_matches(client: Client) -> None:
    result = await client.call_tool("get_latest_release", {"tool": "demo-toool"})
    assert result.is_error
    assert "demo-tool" in result.content[0].text


@pytest.mark.anyio
async def test_a_name_with_no_near_match_says_so_plainly(client: Client) -> None:
    result = await client.call_tool("get_latest_release", {"tool": "zzzzzzzz"})
    assert result.is_error
    text = result.content[0].text
    # Never "Did you mean: none?" - that reads as a suggestion and is not one.
    assert "none" not in text
    assert "list_tools" in text


@pytest.mark.parametrize(
    ("newest_first", "expected"),
    [
        (["v8.19.27", "v9.5.9", "v9.6.0", "v9.4.10"], "v9.6.0"),  # a backport came later
        (["v0.37.0rc1", "v0.36.0"], "v0.36.0"),  # pre-releases are not "stable"
        (["v2.0.0rc2", "v2.0.0rc1"], "v2.0.0rc2"),  # unless there is nothing else
        (["nightly", "v1.0.0"], "v1.0.0"),
        (["", ""], ""),
    ],
)
def test_latest_is_the_highest_stable_version(newest_first: list[str], expected: str) -> None:
    items = [
        ReleaseItem.from_dict(_release("demo-tool", "Demo Tool", v, f"2026-12-{20 - n}T10:00:00Z"))
        for n, v in enumerate(newest_first)
    ]
    found = newest_version(items)
    assert found.version == expected
    if not expected:  # dated entries: the newest one
        assert found is items[0]


def test_no_releases_means_no_latest() -> None:
    assert newest_version([]) is None


# --------------------------------------------------------------- check_version
@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("", False),
        ("[Release Notes](https://istio.io/news/releases/1.32.x/announcing-1.32.2/)", False),
        ("Downloads: https://elastic.co/downloads\nRelease notes: https://www.elastic.co/x\n", False),
        (
            "See [kubernetes-announce@](https://groups.google.com/x). Additional binary downloads "
            "are linked in the [CHANGELOG](https://github.com/x).\n\nSee the "
            "[CHANGELOG](https://github.com/x) for more details.",
            False,
        ),
        ("## What's changed\n\n- Bug fixes and reliability improvements\n", True),
        ("Fixes CVE-2026-0001.", True),
        (
            "## [3.76.0](https://github.com/x) (2026-12-23)\n\n* **api:** show inherited limits "
            "([#1](https://github.com/x))",
            True,
        ),
    ],
)
def test_a_link_to_the_notes_is_not_notes(body: str, expected: bool) -> None:
    release = ReleaseItem.from_dict(_release("x", "X", "1.0", "2026-12-01T10:00:00Z", body=body))
    assert srv._has_notes(release) is expected
    # Grafana's security releases are a heading, a link and a list of CVE numbers.
    release.flags["security"] = True
    assert srv._has_notes(release) is True


@pytest.mark.anyio
async def test_missing_notes_are_not_reported_as_harmless(client: Client, project: Path) -> None:
    def write(body: str) -> None:
        releases = [
            _release("other-tool", "Other Tool", "v3.2.0", "2026-12-20T10:00:00Z", body=body),
            _release("other-tool", "Other Tool", "v3.1.0", "2026-12-01T10:00:00Z"),
        ]
        (project / "docs" / "data" / "releases.json").write_text(
            json.dumps({"schema_version": 2, "releases": releases}), encoding="utf-8"
        )

    ask = {"tool": "other-tool", "version": "3.1.0"}
    write("")
    out = _payload(await client.call_tool("check_version", ask))
    assert "None are flagged" not in out["advice"]
    assert "no notes for 1 of them" in out["advice"]
    assert "https://example.test/other-tool/v3.2.0" in out["advice"]
    assert out["missed_releases"][0]["notes_available"] is False
    latest = _payload(await client.call_tool("get_latest_release", {"tool": "other-tool"}))
    assert latest["notes_available"] is False

    write("Nothing but a fix for the progress bar.")
    out = _payload(await client.call_tool("check_version", ask))
    assert "None are flagged" in out["advice"] and "no notes" not in out["advice"]
    assert out["missed_releases"][0]["notes_available"] is True


@pytest.mark.anyio
async def test_a_backport_is_neither_the_latest_nor_hides_it(
    client: Client, project: Path
) -> None:
    backports = [
        _release("demo-tool", "Demo Tool", f"v1.2.{n}", f"2026-12-{20 + n // 2}T{10 + n % 2}:00:00Z")
        for n in range(1, 13)
    ]
    candidate = _release("demo-tool", "Demo Tool", "v2.1.0-rc1", "2026-12-30T10:00:00Z")
    older = _release("demo-tool", "Demo Tool", "v2.0.0-rc2", "2026-12-01T10:00:00Z")
    (project / "docs" / "data" / "releases.json").write_text(
        json.dumps({"schema_version": 2, "releases": [candidate, older, *backports, *RELEASES]}),
        encoding="utf-8",
    )
    latest = _payload(await client.call_tool("get_latest_release", {"tool": "demo-tool"}))
    assert latest["version"] == "v2.0.1"
    listed = _payload(await client.call_tool("list_tools", {}))["result"]
    assert {t["id"]: t["latest_version"] for t in listed}["demo-tool"] == "v2.0.1"

    current = {"tool": "demo-tool", "version": "2.0.1"}
    assert _payload(await client.call_tool("check_version", current))["status"] == "latest"

    old = {"tool": "demo-tool", "version": "1.2.0"}
    out = _payload(await client.call_tool("check_version", old))
    assert out["status"] == "outdated"
    # Twelve backports and two newer releases; neither pre-release is one of them.
    assert out["releases_behind"] == 14
    assert [r["version"] for r in out["missed_releases"]][:3] == ["v2.0.1", "v2.0.0", "v1.2.12"]


@pytest.mark.anyio
async def test_current_version_is_reported_as_latest(client: Client) -> None:
    out = _payload(
        await client.call_tool("check_version", {"tool": "demo-tool", "version": "2.0.1"})
    )
    assert out["status"] == "latest"
    assert out["releases_behind"] == 0
    assert out["missed_releases"] == []


@pytest.mark.anyio
async def test_old_version_lists_what_was_missed(client: Client) -> None:
    out = _payload(
        await client.call_tool("check_version", {"tool": "demo-tool", "version": "v1.1.0"})
    )
    assert out["status"] == "outdated"
    assert out["releases_behind"] == 3
    assert [r["version"] for r in out["missed_releases"]] == ["v2.0.1", "v2.0.0", "v1.2.0"]
    # The advice leads with the security fix, not the breaking change.
    assert "security" in out["advice"]


@pytest.mark.anyio
async def test_a_newer_version_than_we_track_is_ahead_not_outdated(client: Client) -> None:
    out = _payload(
        await client.call_tool("check_version", {"tool": "demo-tool", "version": "9.9.9"})
    )
    assert out["status"] == "ahead"
    assert out["releases_behind"] == 0


@pytest.mark.anyio
async def test_end_of_life_outranks_merely_outdated(client: Client, eol: FakeEol) -> None:
    eol.answers["demo-tool"] = EolInfo(
        product="demo-tool",
        cycle="1.1",
        is_eol=True,
        eol_from="2026-01-01",
        is_maintained=False,
        is_lts=False,
        latest_in_cycle="1.1.9",
        link=None,
    )
    out = _payload(
        await client.call_tool("check_version", {"tool": "demo-tool", "version": "1.1.0"})
    )
    assert out["status"] == "end_of_life"
    assert out["eol"]["cycle"] == "1.1"
    assert out["eol"]["eol_from"] == "2026-01-01"
    # The releases it is behind are still reported alongside the EOL verdict.
    assert out["releases_behind"] == 3
    assert "2026-01-01" in out["advice"]


@pytest.mark.anyio
async def test_unversioned_source_returns_unknown_not_a_guess(client: Client) -> None:
    out = _payload(await client.call_tool("check_version", {"tool": "demo-feed", "version": "1.0"}))
    assert out["status"] == "unknown"
    assert out["releases_behind"] is None
    assert "dated changelog entries" in out["reason"]


@pytest.mark.anyio
async def test_an_eol_outage_does_not_fail_the_call(
    client: Client, eol: FakeEol, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(source, version):
        raise RuntimeError("endoflife.date is down")

    monkeypatch.setattr(eol, "lookup", boom)
    out = _payload(
        await client.call_tool("check_version", {"tool": "demo-tool", "version": "1.1.0"})
    )
    assert out["status"] == "outdated"
    assert out["eol"] is None


@pytest.mark.anyio
async def test_catalogue_reloads_when_the_data_file_changes(client: Client, project: Path) -> None:
    before = _payload(await client.call_tool("get_latest_release", {"tool": "demo-tool"}))
    assert before["version"] == "v2.0.1"

    releases = [_release("demo-tool", "Demo Tool", "v2.1.0", "2026-12-28T10:00:00Z"), *RELEASES]
    (project / "docs" / "data" / "releases.json").write_text(
        json.dumps(
            {"schema_version": 2, "generated_at": "2026-12-28T12:00:00Z", "releases": releases}
        ),
        encoding="utf-8",
    )

    after = _payload(await client.call_tool("get_latest_release", {"tool": "demo-tool"}))
    assert after["version"] == "v2.1.0"


# ------------------------------------------------------------------- freshness
CAVEAT = "may be missing"


async def _both(client: Client, tool: str = "demo-tool", version: str = "2.0.1"):
    latest = _payload(await client.call_tool("get_latest_release", {"tool": tool}))
    check = _payload(await client.call_tool("check_version", {"tool": tool, "version": version}))
    return latest, check


@pytest.mark.anyio
async def test_both_tools_return_the_sources_own_check_time(client: Client, project: Path) -> None:
    # Not the run's time, not another source's, and not the newest release's date.
    mine = _ago(hours=5)
    _write_status(
        project,
        {
            "checked_at": _ago(hours=1),
            "sources": {"demo-tool": _status(mine), "other-tool": _status(_ago(hours=2))},
        },
    )
    latest, check = await _both(client)
    assert latest["checked_at"] == mine
    assert check["checked_at"] == mine
    assert check["status"] == "latest"
    assert CAVEAT not in check["advice"]


@pytest.mark.anyio
async def test_a_304_counts_as_a_successful_check(client: Client, project: Path) -> None:
    when = _ago(hours=3)
    _write_status(
        project, {"checked_at": when, "sources": {"demo-tool": _status(when, "not_modified")}}
    )
    latest, check = await _both(client)
    assert latest["checked_at"] == check["checked_at"] == when
    assert CAVEAT not in check["advice"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("version", "status"),
    [("2.0.1", "latest"), ("1.1.0", "outdated"), ("9.9.9", "ahead"), ("nightly", "unknown")],
)
async def test_old_data_is_called_out_whatever_the_verdict(
    client: Client, project: Path, version: str, status: str
) -> None:
    when = _ago(days=12, hours=1)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(when)}})
    _, check = await _both(client, version=version)
    assert check["status"] == status
    assert "12 days ago" in check["advice"]
    assert when[:10] in check["advice"]
    assert CAVEAT in check["advice"]


@pytest.mark.anyio
async def test_old_data_is_called_out_on_an_end_of_life_verdict(
    client: Client, project: Path, eol: FakeEol
) -> None:
    eol.answers["demo-tool"] = EolInfo(
        product="demo-tool",
        cycle="1.1",
        is_eol=True,
        eol_from="2026-01-01",
        is_maintained=False,
        is_lts=False,
        latest_in_cycle="1.1.9",
        link=None,
    )
    when = _ago(days=12, hours=1)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(when)}})
    _, check = await _both(client, version="1.1.0")
    assert check["status"] == "end_of_life"
    assert "end of life" in check["advice"] and "12 days ago" in check["advice"]


@pytest.mark.anyio
@pytest.mark.parametrize(("hours", "stale"), [(47, False), (49, True)])
async def test_the_caveat_starts_after_two_days(
    client: Client, project: Path, hours: int, stale: bool
) -> None:
    when = _ago(hours=hours)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(when)}})
    _, check = await _both(client)
    assert (CAVEAT in check["advice"]) is stale


@pytest.mark.anyio
async def test_a_failed_check_is_not_reported_as_a_check(client: Client, project: Path) -> None:
    # The pipeline stamps failures too, but the releases on disk were not refreshed.
    when = _ago(hours=1)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(when, "error")}})
    latest, check = await _both(client)
    assert latest["checked_at"] is None
    assert check["checked_at"] is None
    assert "failed" in check["advice"] and when[:10] in check["advice"]


@pytest.mark.anyio
async def test_a_source_the_last_run_skipped_does_not_borrow_its_time(
    client: Client, project: Path
) -> None:
    # `fetch --source other-tool` leaves a status file naming only that source.
    when = _ago(hours=1)
    _write_status(project, {"checked_at": when, "sources": {"other-tool": _status(when)}})
    latest, check = await _both(client)
    assert latest["checked_at"] is None
    assert check["checked_at"] is None
    assert "not known when" in check["advice"]


@pytest.mark.anyio
@pytest.mark.parametrize("own", [None, "yesterday", 5])
async def test_the_run_time_stands_in_for_an_unreadable_source_time(
    client: Client, project: Path, own
) -> None:
    when = _ago(hours=1)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(own)}})
    latest, check = await _both(client)
    assert latest["checked_at"] == check["checked_at"] == when


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload",
    [
        None,
        "",
        "{not json",
        "[]",
        {"checked_at": "2026-12-31T20:50:29Z"},
        {"checked_at": 5, "sources": []},
        {"checked_at": None, "sources": {"demo-tool": "ok"}},
        {"checked_at": None, "sources": {"demo-tool": {"status": "ok"}}},
        {"checked_at": "2026-12-31T20:50:29Z", "sources": {"demo-tool": {"status": ["ok"]}}},
    ],
)
async def test_an_unusable_status_file_means_unknown_not_an_error(
    client: Client, project: Path, payload
) -> None:
    if payload is None:
        (project / "docs" / "data" / "status.json").unlink()
    else:
        _write_status(project, payload)
    latest, check = await _both(client)
    assert latest["version"] == "v2.0.1"
    assert latest["checked_at"] is None
    assert check["status"] == "latest"
    assert check["checked_at"] is None
    assert "not known when" in check["advice"]


@pytest.mark.anyio
async def test_a_status_file_that_is_not_text_means_unknown(client: Client, project: Path) -> None:
    (project / "docs" / "data" / "status.json").write_bytes(b"\xff\xfe\x00")
    latest, _ = await _both(client)
    assert latest["checked_at"] is None


@pytest.mark.anyio
async def test_check_time_reloads_when_only_the_status_file_changes(
    client: Client, project: Path
) -> None:
    # A run that finds nothing new rewrites status.json and leaves releases.json alone.
    before, _ = await _both(client)
    when = _ago(minutes=1)
    _write_status(project, {"checked_at": when, "sources": {"demo-tool": _status(when)}})
    after, _ = await _both(client)
    assert before["checked_at"] != when
    assert after["checked_at"] == when
