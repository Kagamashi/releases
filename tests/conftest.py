from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from freshener.config import load_config
from freshener.models import ReleaseItem
from freshener.sources.base import FetchContext

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).parent / "fixtures"

SETTINGS = """
site:
  title: "Test Freshener"
  tagline: "testing"
  base_url: "https://example.test/rf"
fetch:
  per_source: 5
  backfill_per_source: 20
  timeout: 5
retention:
  main_days: 180
  main_per_source: 15
  history_days: 365
  history_per_source: 40
summaries:
  enabled: true
  model: "claude-haiku-5-5"
  language: "en"
  max_per_run: 25
  max_input_chars: 2000
notify:
  daily_min_risk: "medium"
  weekly_weekday: 0
  subject_prefix: "[Test]"
categories:
  - id: ai
    name: "AI & Models"
    description: "models"
    color: "#8b5cf6"
  - id: data
    name: "Data"
    description: "data"
    color: "#0ea5e9"
"""

SOURCES = """
sources:
  - id: demo-tool
    name: Demo Tool
    vendor: Demo
    kind: github
    repo: demo/tool
    category: data
    tags: [demo]
  - id: demo-feed
    name: Demo Feed
    vendor: DemoVendor
    kind: rss
    feed: https://example.test/feed.xml
    category: ai
    tags: [llm]
"""

SUBSCRIBERS = """
subscribers:
  - email: dev@example.test
    name: Dev
    frequency: daily
    categories: [all]
    min_risk: low
  - email: security@example.test
    frequency: daily
    categories: [data]
    min_risk: high
"""


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "settings.yaml").write_text(SETTINGS, encoding="utf-8")
    (tmp_path / "sources.yaml").write_text(SOURCES, encoding="utf-8")
    (tmp_path / "subscribers.yaml").write_text(SUBSCRIBERS, encoding="utf-8")
    shutil.copytree(REPO_ROOT / "templates", tmp_path / "templates")
    shutil.copytree(REPO_ROOT / "assets", tmp_path / "assets")
    return tmp_path


@pytest.fixture
def cfg(project: Path):
    return load_config(project)


class FakeResponse:
    def __init__(self, *, status_code=200, payload=None, body=b"", headers=None):
        self.status_code = status_code
        self._payload = payload
        self.content = body
        self.text = body.decode("utf-8") if isinstance(body, bytes) else body
        self.headers = headers or {}

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300

    def json(self):
        return self._payload


class FakeSession:
    """Returns queued responses in order and records the requests made."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def get(self, url, headers=None, timeout=None):
        self.requests.append({"url": url, "headers": headers or {}})
        if not self.responses:
            raise AssertionError(f"unexpected request to {url}")
        return self.responses.pop(0)


def make_ctx(responses, **kwargs) -> FetchContext:
    return FetchContext(session=FakeSession(responses), **kwargs)


def load_fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def gh_release(tag, published, **kwargs):
    data = {
        "tag_name": tag,
        "name": kwargs.get("name", tag),
        "draft": kwargs.get("draft", False),
        "prerelease": kwargs.get("prerelease", False),
        "published_at": published,
        "created_at": published,
        "html_url": f"https://github.com/demo/tool/releases/tag/{tag}",
        "body": kwargs.get("body", "Some notes"),
    }
    return data


def item(**kwargs) -> ReleaseItem:
    base = dict(
        id="demo-tool--v1.0.0",
        source_id="demo-tool",
        source_name="Demo Tool",
        vendor="Demo",
        category="data",
        version="v1.0.0",
        title="v1.0.0",
        url="https://example.test/r",
        published_at="2026-12-01T10:00:00Z",
    )
    base.update(kwargs)
    return ReleaseItem(**base)


def write_store(cfg, items, schema_version=2):
    payload = {
        "schema_version": schema_version,
        "generated_at": "2026-12-20T00:00:00Z",
        "releases": [i.to_dict() for i in items],
    }
    cfg.paths.releases_json.parent.mkdir(parents=True, exist_ok=True)
    cfg.paths.releases_json.write_text(json.dumps(payload), encoding="utf-8")
