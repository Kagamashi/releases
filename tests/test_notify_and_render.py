from __future__ import annotations

import json
import logging
import re
import smtplib
from datetime import UTC, datetime, timedelta

import pytest
from conftest import item, write_store

from freshener import notify
from freshener.config import subscribers_from_env
from freshener.enrich import enrich
from freshener.ogimage import ensure_images, prune_images
from freshener.render import SiteRenderer, build_share, write_release_markdown
from freshener.store import Store


def iso(days_ago: float) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def sample_items() -> list:
    breaking = enrich(item(
        id="demo-tool--v2.0.0", version="v2.0.0", title="v2.0.0",
        body="BREAKING change: the v1 endpoint is gone.",
        published_at=iso(1), first_seen_at=iso(1),
    ))
    quiet = enrich(item(
        id="demo-tool--v1.9.0", version="v1.9.0", title="v1.9.0",
        body="Bug fixes and docs.", published_at=iso(2), first_seen_at=iso(2),
    ))
    ai_news = enrich(item(
        id="demo-feed--2026-12-22-new-model", source_id="demo-feed", source_name="Demo Feed",
        vendor="DemoVendor", category="ai", version="", slug="2026-12-22-new-model",
        title="New model is generally available", body="<p>A new model shipped.</p>",
        body_format="html", published_at=iso(1), first_seen_at=iso(1),
    ))
    return [breaking, quiet, ai_news]


# --------------------------------------------------------------------- notify
def test_digest_respects_category_and_risk_filters(cfg):
    digests = notify.build_digests(cfg, sample_items(), frequency="daily", since=iso(7))
    by_recipient = {d.recipient: d for d in digests}

    assert set(by_recipient) == {"dev@example.test", "security@example.test"}
    # dev@ subscribes to everything at low risk
    assert len(by_recipient["dev@example.test"].items) == 3
    # security@ wants data-category, high risk only
    selected = by_recipient["security@example.test"].items
    assert [i.id for i in selected] == ["demo-tool--v2.0.0"]


def test_only_releases_first_seen_after_the_window_are_included(cfg):
    digests = notify.build_digests(cfg, sample_items(), frequency="daily", since=iso(1.5))
    dev = next(d for d in digests if d.recipient == "dev@example.test")
    assert {i.id for i in dev.items} == {"demo-tool--v2.0.0", "demo-feed--2026-12-22-new-model"}


def test_nothing_is_sent_when_no_release_matches(cfg):
    assert notify.build_digests(cfg, sample_items(), frequency="daily", since=iso(0)) == []


def test_digest_body_links_to_the_permalink_and_marks_breaking(cfg):
    dev = next(
        d for d in notify.build_digests(cfg, sample_items(), frequency="daily", since=iso(7))
        if d.recipient == "dev@example.test"
    )
    assert "https://example.test/rf/r/demo-tool/v2.0.0/" in dev.html
    assert "BREAKING" in dev.html
    assert "Breaking" in dev.text or "BREAKING" in dev.text
    assert dev.subject.startswith("[Test]")


def test_weekly_digest_is_gated_on_the_configured_weekday(cfg, monkeypatch):
    write_store(cfg, sample_items())
    cfg.settings["notify"]["weekly_weekday"] = (datetime.now(UTC).weekday() + 1) % 7

    result = notify.run_notify(cfg, frequency="weekly", dry_run=True)
    assert result["skipped"] == "wrong weekday"

    forced = notify.run_notify(cfg, frequency="weekly", dry_run=True, force=True)
    assert "skipped" not in forced


def test_dry_run_writes_previews_and_sends_nothing(cfg):
    write_store(cfg, sample_items())
    result = notify.run_notify(cfg, frequency="daily", dry_run=True, since=iso(7))

    assert result["sent"] == 0 and result["digests"] >= 1
    previews = list(cfg.paths.preview.glob("email-daily-*.html"))
    assert previews and "<html" in previews[0].read_text()
    # The send marker must not move on a dry run.
    assert not cfg.paths.last_digest.exists()


def test_send_without_smtp_configuration_raises_a_clear_error(cfg, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    write_store(cfg, sample_items())
    try:
        notify.run_notify(cfg, frequency="daily", since=iso(7))
    except notify.NotifyError as exc:
        assert "SMTP_HOST" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected NotifyError")


def test_recipients_can_come_from_a_secret_as_a_bare_address_list():
    subs = subscribers_from_env(" me@example.com,\n team@example.com ")
    assert [s["email"] for s in subs] == ["me@example.com", "team@example.com"]


def test_recipients_from_a_secret_can_carry_per_recipient_filters():
    subs = subscribers_from_env("- email: me@example.com\n  frequency: weekly\n  categories: [ai]\n")
    assert subs == [{"email": "me@example.com", "frequency": "weekly", "categories": ["ai"]}]
    # The subscribers: wrapper is accepted too, so the file can be pasted verbatim.
    assert subscribers_from_env("subscribers:\n  - email: me@example.com\n") == [
        {"email": "me@example.com"}
    ]


def test_an_unset_or_empty_secret_leaves_the_file_in_charge():
    assert subscribers_from_env(None) == []
    assert subscribers_from_env("   ") == []


# The log of a public repository is public, and GitHub masks only a whole secret.
class FakeSMTP:
    refuse: frozenset[str] = frozenset()
    error: Exception | None = None

    def __init__(self, *args, **kwargs):
        self.delivered = []
        type(self).last = self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        pass

    def send_message(self, message):
        if self.error:
            raise self.error
        if message["To"] in self.refuse:
            raise smtplib.SMTPRecipientsRefused({message["To"]: (550, b"no such user")})
        self.delivered.append(message["To"])


@pytest.fixture
def smtp(cfg, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    monkeypatch.setenv("SMTP_HOST", "mail.invalid")
    monkeypatch.setenv("MAIL_FROM", "radar@lab.invalid")
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(FakeSMTP, "refuse", set())
    monkeypatch.setattr(FakeSMTP, "error", None)
    cfg.subscribers[:] = [{"email": "first@lab.invalid"}, {"email": "second@lab.invalid"}]
    write_store(cfg, sample_items())
    return FakeSMTP


def test_sending_puts_no_address_in_the_log(cfg, smtp, caplog):
    assert notify.run_notify(cfg, since=iso(7))["sent"] == 2
    assert smtp.last.delivered == ["first@lab.invalid", "second@lab.invalid"]
    cfg.subscribers.append({"email": "third@lab.invalid", "categories": ["nothing"]})
    notify.run_notify(cfg, since=iso(7))
    assert "subscriber 3: nothing matching" in caplog.text
    assert "lab.invalid" not in caplog.text


def test_one_refused_address_does_not_stop_the_others(cfg, smtp, caplog):
    smtp.refuse = {"first@lab.invalid"}
    assert notify.run_notify(cfg, since=iso(7))["sent"] == 1
    assert smtp.last.delivered == ["second@lab.invalid"]
    assert "refused the address" in caplog.text and "lab.invalid" not in caplog.text
    smtp.refuse = {"first@lab.invalid", "second@lab.invalid"}
    with pytest.raises(notify.NotifyError, match="every address"):
        notify.run_notify(cfg, since=iso(7))


def test_a_mail_server_error_does_not_quote_the_address(cfg, smtp):
    smtp.error = smtplib.SMTPDataError(554, b"rejected for first@lab.invalid")
    with pytest.raises(notify.NotifyError) as caught:
        notify.run_notify(cfg, since=iso(7))
    assert "554" in str(caught.value) and "lab.invalid" not in str(caught.value)
    assert caught.value.__suppress_context__


@pytest.mark.parametrize(
    "raw", ["- email: me@lab.invalid\n  frequency: [daily", "- mail: me@lab.invalid"]
)
def test_a_mistake_in_the_secret_is_reported_without_quoting_it(raw):
    with pytest.raises(ValueError) as caught:
        subscribers_from_env(raw)
    assert "lab.invalid" not in str(caught.value)
    assert caught.value.__cause__ is None


# --------------------------------------------------------------------- render
def test_pages_run_only_scripts_that_are_files_of_the_site(cfg):
    write_store(cfg, sample_items())
    SiteRenderer(cfg).build(Store.load(cfg), {})
    pages = list(cfg.paths.docs.rglob("*.html"))
    assert len(pages) > 3
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert "script-src 'self';" in html
        # Data blocks are not run. Anything else has to be a file.
        for tag in re.findall(r"<script[^>]*>", html):
            assert " src=" in tag or 'type="application/json"' in tag, tag
    assert (cfg.paths.docs / "assets/js/theme.js").is_file()


def test_build_produces_index_category_and_permalink_pages(cfg):
    store = Store(sample_items())
    stats = SiteRenderer(cfg).build(store, {"demo-tool": {"status": "ok"}})

    docs = cfg.paths.docs
    assert (docs / "index.html").exists()
    assert (docs / "c" / "ai" / "index.html").exists()
    assert (docs / "c" / "data" / "feed.xml").exists()
    assert (docs / "models" / "index.html").exists()
    assert (docs / ".nojekyll").exists()
    assert (docs / "robots.txt").exists()
    assert (docs / "assets" / "css" / "style.css").exists()
    assert stats["release_pages"] == 3

    permalink = docs / "r" / "demo-tool" / "v2.0.0" / "index.html"
    assert permalink.exists()
    html = permalink.read_text()
    assert 'property="og:image"' in html and "og/demo-tool--v2.0.0.png" in html
    assert 'name="twitter:card" content="summary_large_image"' in html
    assert "share-payload" in html
    assert "Breaking change" in html


def test_index_carries_the_data_attributes_the_filters_rely_on(cfg):
    SiteRenderer(cfg).build(Store(sample_items()), {})
    html = (cfg.paths.docs / "index.html").read_text()

    assert 'data-risk="high"' in html
    assert 'data-flags="' in html
    assert 'data-source="demo-tool"' in html
    assert 'data-first-seen="' in html


def test_release_body_is_sanitised_on_the_page(cfg):
    hostile = enrich(item(id="x", version="v9", body="<script>alert(1)</script><p>ok</p>",
                          body_format="html", published_at=iso(1)))
    SiteRenderer(cfg).build(Store([hostile]), {})
    html = (cfg.paths.docs / "r" / "demo-tool" / "v9" / "index.html").read_text()
    assert "<script>alert" not in html


def test_feed_is_well_formed_xml(cfg):
    import xml.etree.ElementTree as ET

    SiteRenderer(cfg).build(Store(sample_items()), {})
    tree = ET.parse(cfg.paths.docs / "feed.xml")
    links = [e.findtext("link") for e in tree.iter("item")]
    assert all(link.startswith("https://example.test/rf/r/") for link in links)


def test_share_payload_has_slack_and_plain_variants(cfg):
    target = sample_items()[0]
    target.summary = {"headline": "Drops v1", "tldr": ["a", "b"], "breaking": ["v1 gone"],
                      "security": [], "impact": "Migrate first."}
    share = build_share(cfg, target)

    assert share["url"] == "https://example.test/rf/r/demo-tool/v2.0.0/"
    assert "<https://example.test/rf/r/demo-tool/v2.0.0/|Details>" in share["slack"]
    assert ":warning: Breaking: v1 gone" in share["slack"]
    assert "**Drops v1**" not in share["markdown"]  # headline is plain, heading is bold
    assert "Impact: Migrate first." in share["plain"]


def test_markdown_twin_is_written_next_to_each_permalink(cfg):
    items = sample_items()
    SiteRenderer(cfg).build(Store(items), {})
    write_release_markdown(cfg, items)
    md = (cfg.paths.docs / "r" / "demo-tool" / "v2.0.0" / "release.md").read_text()
    assert "Permalink: https://example.test/rf/r/demo-tool/v2.0.0/" in md


def test_og_images_are_generated_once_and_pruned_when_items_age_out(cfg):
    items = sample_items()
    assert ensure_images(cfg, items) == 3
    assert ensure_images(cfg, items) == 0  # already on disk

    kept = items[:1]
    assert prune_images(cfg, kept) == 2
    assert {p.name for p in cfg.paths.og.glob("*.png")} == {f"{kept[0].id}.png"}


def test_store_json_is_consumable_by_a_third_party(cfg):
    Store(sample_items()).write(cfg, {})
    data = json.loads(cfg.paths.releases_json.read_text())
    assert data["schema_version"] == 2
    assert {"id", "source_id", "version", "published_at", "risk", "flags"} <= set(data["releases"][0])
    assert any(c["id"] == "ai" for c in data["categories"])


def test_long_digests_are_capped_with_an_overflow_link(cfg):
    cfg.settings["notify"]["max_items"] = 2
    many = [
        enrich(item(id=f"demo-tool--v{n}", version=f"v{n}", title=f"v{n}",
                    body="Routine release.", published_at=iso(1), first_seen_at=iso(1)))
        for n in range(6)
    ]
    dev = next(
        d for d in notify.build_digests(cfg, many, frequency="daily", since=iso(7))
        if d.recipient == "dev@example.test"
    )
    assert "6 new releases" in dev.subject       # the count is the real one
    assert dev.html.count("Read the summary") == 2  # only two are listed
    assert "and 4 more releases" in dev.html
    assert "...and 4 more." in dev.text


def test_feed_entries_without_a_version_use_their_own_title_in_the_digest(cfg):
    news = enrich(item(
        id="demo-feed--x", source_id="demo-feed", source_name="Demo Feed", category="ai",
        version="", slug="x", title="A brand new model is available",
        body="<p>text</p>", body_format="html", published_at=iso(1), first_seen_at=iso(1),
    ))
    dev = next(
        d for d in notify.build_digests(cfg, [news], frequency="daily", since=iso(7))
        if d.recipient == "dev@example.test"
    )
    assert "A brand new model is available" in dev.html
    assert "Demo Feed: A brand new model is available" in dev.text


def test_category_pages_show_category_scoped_stats(cfg):
    SiteRenderer(cfg).build(Store(sample_items()), {})
    data_page = (cfg.paths.docs / "c" / "data" / "index.html").read_text()
    ai_page = (cfg.paths.docs / "c" / "ai" / "index.html").read_text()

    # 2 data releases, 1 ai release - neither page may claim the global total.
    assert ">2</dd>" in data_page
    assert ">1</dd>" in ai_page


def test_share_text_falls_back_to_extracted_sections_without_a_summary(cfg):
    target = enrich(item(
        id="demo-tool--v5.0.0", version="v5.0.0",
        body="## Breaking Changes\n\n* The `v1` endpoint is removed\n\n## Security\n\n* Fixes CVE-2026-1\n",
        published_at=iso(1),
    ))
    share = build_share(cfg, target)
    assert ":warning: Breaking: The v1 endpoint is removed" in share["slack"]
    assert ":lock: Security: Fixes CVE-2026-1" in share["slack"]
