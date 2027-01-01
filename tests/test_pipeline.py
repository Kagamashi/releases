from __future__ import annotations

from datetime import UTC, datetime, timedelta

from conftest import FakeResponse, FakeSession, gh_release

from freshener import pipeline
from freshener.cli import main
from freshener.store import load_json, save_json
from freshener.summarize import CACHE_SCHEMA, _cache_path


def iso(days_ago: int) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_releases_older_than_retention_are_not_announced_as_new(cfg, monkeypatch):
    """Tag filters can reach back years; those entries never reach the site."""
    payload = [
        gh_release("v9.0.0", iso(2)),
        gh_release("v1.0.0", iso(900)),   # far outside the 180-day window
    ]
    monkeypatch.setattr(
        pipeline.requests, "Session", lambda: FakeSession([FakeResponse(payload=payload)])
    )
    report = pipeline.run_fetch(cfg, only=["demo-tool"], dry_run=True)

    assert [i.version for i in report.new_items] == ["v9.0.0"]
    assert report.status["demo-tool"]["items"] == 2  # both were fetched
    assert report.status["demo-tool"]["new"] == 1


def test_a_failing_source_does_not_stop_the_run(cfg, monkeypatch):
    class Boom:
        def get(self, *a, **k):
            raise pipeline.SourceError("upstream down")

    monkeypatch.setattr(pipeline.requests, "Session", Boom)
    report = pipeline.run_fetch(cfg, dry_run=True)

    assert set(report.failed) == {"demo-tool", "demo-feed"}
    assert "upstream down" in report.status["demo-tool"]["message"]
    assert "failed" in report.summary_line()


def test_a_run_that_finds_nothing_new_leaves_the_data_alone(cfg, monkeypatch):
    """Installed servers ask with an ETag: a needless rewrite costs them a full download."""
    answer = FakeResponse(payload=[gh_release("v9.0.0", iso(2))])
    monkeypatch.setattr(pipeline.requests, "Session", lambda: FakeSession([answer]))
    report = pipeline.run_fetch(cfg, only=["demo-tool"])
    summary = {"headline": "x", "tldr": ["y"], "risk": "high", "breaking": ["z"]}
    save_json(
        _cache_path(cfg, report.new_items[0]), {"schema": CACHE_SCHEMA, "summary": summary}
    )
    build = ["--root", str(cfg.paths.root), "build", "--no-og"]
    assert main(build) == 0
    published = load_json(cfg.paths.releases_json)
    assert published["releases"][0]["flags"]["breaking"] is True
    save_json(cfg.paths.releases_json, published | {"generated_at": "2026-12-20T00:00:00Z"})

    pipeline.run_fetch(cfg, only=["demo-tool"])
    assert main(build) == 0
    assert load_json(cfg.paths.releases_json)["generated_at"] == "2026-12-20T00:00:00Z"
