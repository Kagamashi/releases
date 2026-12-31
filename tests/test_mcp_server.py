"""MCP server tests.

Every test runs against the SDK's in-memory client - no subprocess, no port - and
against a throwaway project root, so nothing here touches the network or the real
catalogue. The endoflife.date client is replaced outright; its own HTTP behaviour
is not what these tests are about.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from mcp import Client

from release_radar_mcp import server as srv
from release_radar_mcp.catalog import Catalog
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
        "body": "",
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


# --------------------------------------------------------------- check_version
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
