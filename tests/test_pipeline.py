from __future__ import annotations

from datetime import datetime, timedelta, timezone

from conftest import FakeResponse, FakeSession, gh_release
from freshener import pipeline


def iso(days_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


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
