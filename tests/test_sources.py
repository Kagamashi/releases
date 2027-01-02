from __future__ import annotations

import pytest
from conftest import FakeResponse, gh_release, load_fixture, make_ctx

from freshener.http_client import NotModified, SourceError
from freshener.models import Source
from freshener.sources import github, rss


def github_source(**kwargs) -> Source:
    base = dict(id="demo-tool", name="Demo Tool", kind="github", category="data",
                vendor="Demo", repo="demo/tool")
    base.update(kwargs)
    return Source(**base)


def rss_source(**kwargs) -> Source:
    base = dict(id="demo-feed", name="Demo Feed", kind="rss", category="ai",
                vendor="DemoVendor", feed="https://example.test/feed.xml")
    base.update(kwargs)
    return Source(**base)


# --------------------------------------------------------------------- GitHub
def test_github_filters_draft_prerelease_and_hotfix():
    payload = [
        gh_release("v2.0.0", "2026-12-20T10:00:00Z"),
        gh_release("v1.9.9", "2026-12-19T10:00:00Z", draft=True),
        gh_release("v1.9.8", "2026-12-18T10:00:00Z", prerelease=True),
        gh_release("v1.9.7-hotfix", "2026-12-17T10:00:00Z"),
        gh_release("v1.9.6", "2026-12-16T10:00:00Z"),
    ]
    ctx = make_ctx([FakeResponse(payload=payload)], limit=5)
    items = github.fetch(github_source(), ctx)

    assert [i.version for i in items] == ["v2.0.0", "v1.9.6"]
    assert items[0].published_at == "2026-12-20T10:00:00Z"
    assert items[0].body_format == "markdown"


def test_github_builds_compare_url_between_kept_releases():
    payload = [
        gh_release("v2.0.0", "2026-12-20T10:00:00Z"),
        gh_release("v1.9.0", "2026-12-10T10:00:00Z"),
    ]
    ctx = make_ctx([FakeResponse(payload=payload)], limit=5)
    items = github.fetch(github_source(), ctx)

    assert items[0].compare_url == "https://github.com/demo/tool/compare/v1.9.0...v2.0.0"
    assert items[1].compare_url == ""  # nothing older in the window


def test_github_tag_filters_split_one_repo_into_two_sources():
    payload = [
        gh_release("3.4.1", "2026-12-20T10:00:00Z"),
        gh_release("helm-chart/1.22.0", "2026-12-19T10:00:00Z"),
        gh_release("3.4.0", "2026-12-18T10:00:00Z"),
    ]
    core = make_ctx([FakeResponse(payload=payload)], limit=5)
    assert [i.version for i in github.fetch(github_source(tag_include=r"^\d+\.\d+"), core)] == [
        "3.4.1",
        "3.4.0",
    ]

    helm_ctx = make_ctx([FakeResponse(payload=payload)], limit=5)
    helm = github.fetch(github_source(id="helm", tag_include=r"^helm-chart/"), helm_ctx)
    # The grouping prefix is stripped from the label but kept in the compare URL.
    assert [i.version for i in helm] == ["1.22.0"]


def test_github_sources_sharing_a_repo_get_separate_cache_keys():
    """Regression: a shared ETag key made the second source look unchanged."""
    cache: dict = {}
    first = make_ctx(
        [FakeResponse(payload=[gh_release("3.4.1", "2026-12-20T10:00:00Z")],
                      headers={"ETag": "abc"})],
        limit=5,
        cache=cache,
    )
    github.fetch(github_source(id="core", tag_include=r"^\d"), first)

    assert "github:core:releases" in cache
    assert "github:helm:releases" not in cache


def test_github_raises_not_modified_on_304():
    ctx = make_ctx([FakeResponse(status_code=304)], limit=5)
    with pytest.raises(NotModified):
        github.fetch(github_source(), ctx)


def test_github_rate_limit_message_is_actionable():
    ctx = make_ctx(
        [FakeResponse(status_code=403, headers={"X-RateLimit-Remaining": "0",
                                                "X-RateLimit-Reset": "123"})],
        limit=5,
    )
    with pytest.raises(SourceError, match="GITHUB_TOKEN"):
        github.fetch(github_source(), ctx)


def test_github_requires_owner_slash_repo():
    with pytest.raises(SourceError):
        github.fetch(github_source(repo="tool"), make_ctx([]))


def test_github_without_releases_is_never_answered_by_a_304():
    """The empty release list keeps its ETag forever, while the tags move on."""
    tags = [{"name": "4.4.0", "commit": {"sha": "abc"}}]
    commit = {"commit": {"committer": {"date": "2026-10-06T10:00:00Z"}}}
    cache = {"github:demo-tool:releases": {"etag": "empty"}}
    ctx = make_ctx(
        [FakeResponse(payload=[], headers={"ETag": "empty"}), FakeResponse(payload=tags),
         FakeResponse(payload=commit)],
        cache=cache,
    )
    items = github.fetch(github_source(id="demo-tool", fallback_to_tags=True), ctx)
    assert [i.version for i in items] == ["4.4.0"]
    assert all("If-None-Match" not in r["headers"] for r in ctx.session.requests)


# ------------------------------------------------------------------------ RSS
def test_rss_parses_entries_and_keeps_feed_categories():
    ctx = make_ctx([FakeResponse(body=load_fixture("demo_feed.xml"))], limit=5)
    items = rss.fetch(rss_source(tags=["llm"]), ctx)

    assert len(items) == 3
    assert items[0].published_at == "2026-12-22T10:00:00Z"
    assert items[0].body_format == "html"
    assert "llm" in items[0].tags and "product" in items[0].tags
    # Slugs carry the date so repeated titles across time stay distinct.
    assert items[0].slug.startswith("2026-12-22-")


def test_rss_derives_a_title_when_the_feed_titles_entries_by_date():
    ctx = make_ctx([FakeResponse(body=load_fixture("demo_feed.xml"))], limit=5)
    items = rss.fetch(rss_source(), ctx)

    assert items[0].title != "December 22, 2026"
    assert "Gemini Helium" in items[0].title
    assert "December 22, 2026" in items[0].title  # the date is kept as context


def test_rss_filter_any_keeps_only_matching_entries():
    ctx = make_ctx([FakeResponse(body=load_fixture("demo_feed.xml"))], limit=5)
    items = rss.fetch(rss_source(filter_any="breaking|security"), ctx)

    titles = [i.title for i in items]
    assert any("v1 endpoint is removed" in t for t in titles)
    assert not any("Quiet maintenance" in t for t in titles)


def test_rss_exclude_any_drops_matching_entries():
    ctx = make_ctx([FakeResponse(body=load_fixture("demo_feed.xml"))], limit=5)
    items = rss.fetch(rss_source(exclude_any="maintenance"), ctx)

    assert not any("Quiet maintenance" in i.title for i in items)


def test_rss_titles_can_be_the_versions():
    entry = "<item><title>{}\n</title><description>The latest.</description><pubDate>Thu, 12 Nov 2026 00:00:00 +0000</pubDate></item>"
    titles = ["19 Beta 1", "18.7", "17.12"]
    feed = f"<rss version='2.0'><channel>{''.join(map(entry.format, titles))}</channel></rss>"
    ctx = make_ctx([FakeResponse(body=feed.encode())], limit=5)

    items = rss.fetch(rss_source(title_is_version=True), ctx)

    # Two series released on the same day, and a beta that is not a version to run.
    assert [(i.version, i.slug) for i in items] == [("18.7", "18.7"), ("17.12", "17.12")]
    # "18.7 is the latest release in the 18 series" would be stored, and soon be false.
    assert [i.body for i in items] == ["", ""]


@pytest.mark.parametrize("link", ["javascript:alert(1)", " JavaScript:alert(1)", "data:text/html,x"])
def test_rss_replaces_a_link_that_is_not_a_web_address(link):
    feed = (
        "<rss version='2.0'><channel><item><title>One</title>"
        f"<link>{link}</link><pubDate>Fri, 01 Jan 2027 10:00:00 GMT</pubDate></item></channel></rss>"
    )
    ctx = make_ctx([FakeResponse(body=feed.encode())], limit=5)
    source = rss_source(homepage="https://vendor.example/changelog")
    assert rss.fetch(source, ctx)[0].url == "https://vendor.example/changelog"


def test_rss_respects_max_items():
    ctx = make_ctx([FakeResponse(body=load_fixture("demo_feed.xml"))], limit=5)
    assert len(rss.fetch(rss_source(max_items=1), ctx)) == 1
