from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from conftest import item, write_store
from freshener.enrich import apply_summary_risk, enrich
from freshener.store import Store, migrate_v1


def iso(days_ago: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------- store
def test_first_seen_is_set_once_and_never_rewritten(cfg):
    store = Store()
    now = datetime(2026, 12, 20, tzinfo=timezone.utc)
    new = store.replace_source("demo-tool", [item()], now=now)
    assert [i.id for i in new] == ["demo-tool--v1.0.0"]
    assert store.items["demo-tool--v1.0.0"].first_seen_at == "2026-12-20T00:00:00Z"

    later = datetime(2026, 12, 25, tzinfo=timezone.utc)
    again = store.replace_source("demo-tool", [item()], now=later)
    assert again == []  # already known - not "new" a second time
    assert store.items["demo-tool--v1.0.0"].first_seen_at == "2026-12-20T00:00:00Z"


def test_existing_summary_survives_a_refetch(cfg):
    store = Store()
    store.replace_source("demo-tool", [item(summary={"headline": "cached"})])
    store.replace_source("demo-tool", [item()])  # fresh fetch has no summary
    assert store.items["demo-tool--v1.0.0"].summary == {"headline": "cached"}


def test_entries_that_vanish_upstream_stay_in_the_archive(cfg):
    store = Store()
    store.replace_source("demo-tool", [item(id="a", version="v1"), item(id="b", version="v2")])
    store.replace_source("demo-tool", [item(id="b", version="v2")])
    assert set(store.items) == {"a", "b"}


def test_retention_keeps_the_newest_three_per_source_even_when_old(cfg):
    old = [
        item(id=f"demo-tool--old{n}", version=f"v0.{n}", published_at=iso(900 + n))
        for n in range(5)
    ]
    store = Store(old)
    kept = store.retain(days=180, per_source=15)
    assert len(kept) == 3  # ALWAYS_KEEP_PER_SOURCE
    assert kept[0].published_at > kept[-1].published_at


def test_retention_caps_items_per_source(cfg):
    recent = [
        item(id=f"demo-tool--r{n}", version=f"v1.{n}", published_at=iso(n)) for n in range(20)
    ]
    assert len(Store(recent).retain(days=180, per_source=5)) == 5


def test_write_produces_both_files_and_stats(cfg):
    store = Store([
        item(id="a", version="v2", published_at=iso(1), flags={"breaking": True}),
        item(id="b", version="v1", published_at=iso(2), flags={"security": True}),
    ])
    payload = store.write(cfg, {"demo-tool": {"status": "ok"}})

    assert cfg.paths.releases_json.exists() and cfg.paths.history_json.exists()
    assert payload["schema_version"] == 2
    assert payload["stats"]["breaking_30_days"] == 1
    assert payload["stats"]["security_30_days"] == 1
    on_disk = json.loads(cfg.paths.releases_json.read_text())
    assert len(on_disk["releases"]) == 2
    # Per-run liveness lives in its own small file so releases.json stays stable.
    status = json.loads((cfg.paths.data / "status.json").read_text())
    assert status["sources"]["demo-tool"]["status"] == "ok"


def test_v1_file_is_migrated_and_old_history_is_not_lost(cfg):
    legacy = {
        "last_fetched": "2026-11-06 18:54 UTC",
        "releases": [
            {"owner": "demo", "repo": "tool", "tag_name": "v0.9.0",
             "name": "v0.9.0", "html_url": "https://example.test/x",
             "published_at": "28-10-2026"},
            {"owner": "demo", "repo": "tool", "tag_name": "N/A",
             "name": "No main release found", "html_url": "#", "published_at": "-"},
            {"owner": "unknown", "repo": "gone", "tag_name": "v1",
             "name": "v1", "html_url": "#", "published_at": "01-01-2026"},
        ],
    }
    migrated = migrate_v1(legacy, cfg.sources)
    assert len(migrated) == 1
    assert migrated[0].source_id == "demo-tool"
    assert migrated[0].published_at == "2026-10-28T00:00:00Z"


def test_store_load_reads_v1_through_the_public_api(cfg):
    cfg.paths.releases_json.parent.mkdir(parents=True, exist_ok=True)
    cfg.paths.releases_json.write_text(json.dumps({
        "last_fetched": "x",
        "releases": [{"owner": "demo", "repo": "tool", "tag_name": "v0.9.0", "name": "v0.9.0",
                      "html_url": "https://example.test/x", "published_at": "28-10-2026"}],
    }), encoding="utf-8")
    assert len(Store.load(cfg).items) == 1


def test_store_load_prefers_schema_v2(cfg):
    write_store(cfg, [item(id="x")])
    assert set(Store.load(cfg).items) == {"x"}


# --------------------------------------------------------------------- enrich
def test_heuristics_detect_breaking_security_and_deprecation():
    flagged = enrich(item(body="This is a BREAKING change. Fixes CVE-2026-1234. The old API is deprecated."))
    assert flagged.flags["breaking"] and flagged.flags["security"] and flagged.flags["deprecation"]
    assert flagged.risk == "high"


def test_major_version_bump_is_medium_risk():
    assert enrich(item(version="v3.0.0", body="Routine release.")).risk == "medium"


def test_quiet_release_is_low_risk():
    quiet = enrich(item(version="v1.2.3", body="Bug fixes and docs."))
    assert quiet.risk == "low"
    assert not any(quiet.flags.values())


def test_html_bodies_are_stripped_before_matching():
    # The word only appears inside an attribute-free tag body, not in markup noise.
    assert enrich(item(body="<p>Contains a <b>breaking change</b></p>", body_format="html")).flags["breaking"]


def test_summary_can_raise_but_not_lower_the_risk():
    low = enrich(item(version="v1.2.3", body="Bug fixes."))
    low.summary = {"risk": "high", "breaking": ["drops python 3.9"]}
    apply_summary_risk(low)
    assert low.risk == "high" and low.flags["breaking"]

    high = enrich(item(version="v1.2.3", body="BREAKING change here."))
    high.summary = {"risk": "low", "breaking": []}
    apply_summary_risk(high)
    assert high.risk == "high"


# --------------------------------------------------------- fallback sections
BODY = """## What's Changed

### Breaking Changes
* Remove `release_notes` attribute from data source `x`
* Remove `revision` attribute

### Security
* Fix CVE-2026-9999 in the auth path

### New Features
* Something unrelated
"""


def test_fallback_highlights_extract_the_sections_that_matter():
    from freshener.enrich import fallback_highlights

    found = fallback_highlights(item(body=BODY))
    assert len(found["breaking"]) == 2
    assert found["security"] == ["Fix CVE-2026-9999 in the auth path"]
    assert "new features" not in found


def test_fallback_highlights_skip_html_bodies_and_empty_notes():
    from freshener.enrich import fallback_highlights

    assert fallback_highlights(item(body="<p>x</p>", body_format="html")) == {}
    assert fallback_highlights(item(body="")) == {}


def test_fallback_highlights_cap_the_bullet_count():
    from freshener.enrich import MAX_FALLBACK_BULLETS, fallback_highlights

    body = "### Breaking Changes\n" + "".join(f"* item {n}\n" for n in range(20))
    assert len(fallback_highlights(item(body=body))["breaking"]) == MAX_FALLBACK_BULLETS


def test_disabled_sources_are_hidden_but_their_history_is_kept(cfg):
    from freshener.store import retained_for

    store = Store([
        item(id="live", source_id="demo-tool", published_at=iso(1)),
        item(id="muted", source_id="retired-tool", published_at=iso(1)),
    ])
    assert {i.id for i in retained_for(store, cfg)} == {"live"}
    assert "muted" in store.items  # still archived, returns if re-enabled


def test_unchanged_data_is_not_rewritten(cfg):
    """A run that finds nothing new must produce no diff to commit."""
    store = Store([item(id="a", version="v2", published_at=iso(1))])
    store.write(cfg, {})
    first = cfg.paths.releases_json.read_text()

    store.write(cfg, {})
    assert cfg.paths.releases_json.read_text() == first  # timestamp not bumped

    store.replace_source("demo-tool", [item(id="b", version="v3", published_at=iso(0))])
    store.write(cfg, {})
    assert cfg.paths.releases_json.read_text() != first
