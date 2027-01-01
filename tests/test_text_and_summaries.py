from __future__ import annotations

import json

import httpx2  # what the anthropic SDK is built on
import pytest
from conftest import item

from freshener import summarize
from freshener.textutil import excerpt, markdown_to_html, render_body, sanitize_html


# -------------------------------------------------------------------- safety
def test_scripts_and_event_handlers_are_stripped():
    hostile = '<p onclick="steal()">hi</p><script>alert(1)</script><img src=x onerror=alert(1)>'
    cleaned = sanitize_html(hostile)
    assert "script" not in cleaned.lower()
    assert "onclick" not in cleaned and "onerror" not in cleaned
    assert "hi" in cleaned


def test_javascript_urls_are_removed():
    assert "javascript:" not in sanitize_html('<a href="javascript:alert(1)">x</a>')


def test_release_headings_are_demoted_under_the_page_h1():
    html = markdown_to_html("# Title\n\n## Sub\n\ntext")
    assert "<h4>Title</h4>" in html and "<h5>Sub</h5>" in html


def test_links_open_in_a_new_tab_without_passing_referrer_trust():
    html = markdown_to_html("[x](https://example.test)")
    assert 'target="_blank"' in html and "noopener" in html


def test_markdown_tables_and_code_survive():
    html = markdown_to_html("| a | b |\n| - | - |\n| 1 | 2 |\n\n```py\nx=1\n```")
    assert "<table>" in html and "<code>" in html


def test_html_bodies_pass_through_the_sanitiser():
    assert "<b>" in render_body(item(body="<b>hi</b><script>x</script>", body_format="html"))


# ------------------------------------------------------------------ excerpts
def test_excerpt_strips_markdown_syntax():
    body = "## Highlights\n\n* **New models**: [see docs](https://example.test/a/very/long/link)\n* `--flag` added"
    text = excerpt(item(body=body))
    assert "**" not in text and "##" not in text and "](" not in text
    assert "New models" in text and "see docs" in text


def test_excerpt_drops_a_leading_repeat_of_the_version():
    text = excerpt(item(version="v0.36.0", body="v0.36.0 ## Highlights This release features 1,055 commits"))
    assert not text.startswith("v0.36.0")
    assert text.startswith("This release features")


def test_excerpt_prefers_the_ai_headline():
    assert excerpt(item(body="long body", summary={"headline": "Short and sharp"})) == "Short and sharp"


def test_excerpt_is_truncated_on_a_word_boundary():
    text = excerpt(item(body="word " * 200), length=50)
    assert len(text) <= 50 and text.endswith("\u2026")


# ----------------------------------------------------------------- summaries
VALID = {
    "headline": "Adds async ingest",
    "tldr": ["Async ingest", "New CLI flag"],
    "breaking": ["Removes the v1 endpoint"],
    "security": [],
    "deprecations": [],
    "upgrade_notes": "Re-run the migration.",
    "impact": "Update the ingest job before upgrading.",
    "risk": "high",
    "audience": ["data engineers"],
}


class FakeBlock:
    type = "text"

    def __init__(self, text):
        self.text = text


class FakeMessage:
    def __init__(self, text, stop_reason="end_turn"):
        self.content = [FakeBlock(text)]
        self.stop_reason = stop_reason


class FakeMessages:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        result = self.responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class FakeClient:
    def __init__(self, responses):
        self.messages = FakeMessages(responses)


def long_item(**kwargs):
    base = dict(body="Release notes. " * 40)
    base.update(kwargs)
    return item(**base)


def test_summary_is_validated_and_cached(cfg):
    client = FakeClient([FakeMessage(json.dumps(VALID))])
    target = long_item()

    result = summarize.summarise_item(client, cfg, target)
    assert result["risk"] == "high"

    request = client.messages.calls[0]
    assert request["model"] == "claude-haiku-5-5"
    assert request["output_config"]["format"]["type"] == "json_schema"
    assert request["output_config"]["effort"] == "low"


def test_run_summaries_writes_the_cache_and_applies_the_risk(cfg):
    target = long_item(version="v1.2.3")
    client = FakeClient([FakeMessage(json.dumps(VALID))])

    counts = summarize.run_summaries(
        cfg, [target], _client_factory=lambda: client
    )
    assert counts["generated"] == 1
    assert target.summary["headline"] == "Adds async ingest"
    assert target.risk == "high"  # raised by the summary
    assert (cfg.paths.summaries / f"{target.id}.json").exists()


def test_cached_summaries_are_reused_without_calling_the_api(cfg):
    target = long_item()
    summarize.run_summaries(cfg, [target], _client_factory=lambda: FakeClient([FakeMessage(json.dumps(VALID))]))

    fresh = long_item()
    counts = summarize.run_summaries(
        cfg, [fresh], _client_factory=lambda: pytest.fail("API must not be called")
    )
    assert counts == {"cached": 1, "generated": 0, "skipped": 0, "failed": 0}
    assert fresh.summary["headline"] == "Adds async ingest"


def test_malformed_model_output_is_skipped_not_crashed(cfg):
    target = long_item()
    counts = summarize.run_summaries(
        cfg, [target], _client_factory=lambda: FakeClient([FakeMessage("not json at all")])
    )
    assert counts["failed"] == 1
    assert target.summary is None
    assert not (cfg.paths.summaries / f"{target.id}.json").exists()


def test_truncated_output_is_rejected(cfg):
    target = long_item()
    counts = summarize.run_summaries(
        cfg,
        [target],
        _client_factory=lambda: FakeClient([FakeMessage(json.dumps(VALID), stop_reason="max_tokens")]),
    )
    assert counts["failed"] == 1


def test_short_bodies_are_not_sent_to_the_model(cfg):
    counts = summarize.run_summaries(
        cfg, [item(body="tiny")], _client_factory=lambda: pytest.fail("API must not be called")
    )
    assert counts["skipped"] == 1


def test_max_per_run_caps_spend(cfg):
    items = [long_item(id=f"demo-tool--{n}", version=f"v1.{n}") for n in range(5)]
    client = FakeClient([FakeMessage(json.dumps(VALID)) for _ in range(5)])

    counts = summarize.run_summaries(cfg, items, limit=2, _client_factory=lambda: client)
    assert counts["generated"] == 2
    assert counts["skipped"] == 3
    assert len(client.messages.calls) == 2


def test_missing_credentials_degrade_gracefully(cfg, monkeypatch):
    def boom():
        raise RuntimeError("api_key client option must be set")

    counts = summarize.run_summaries(cfg, [long_item()], _client_factory=boom)
    assert counts == {"cached": 0, "generated": 0, "skipped": 1, "failed": 0}


def test_a_foundry_key_selects_the_foundry_client(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_API_KEY", "fk-test\n")
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_RESOURCE", "my-resource")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-should-be-ignored")

    client = summarize._default_client()

    assert type(client).__name__ == "AnthropicFoundry"
    # The newline a pasted secret keeps must not reach the Authorization header.
    assert client.api_key == "fk-test"
    assert str(client.base_url).startswith("https://my-resource.services.ai.azure.com/anthropic")


def test_a_foundry_key_without_an_endpoint_says_what_is_missing(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_API_KEY", "fk-test")
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_RESOURCE", raising=False)
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_BASE_URL", raising=False)

    with pytest.raises(ValueError, match="ANTHROPIC_FOUNDRY_RESOURCE"):
        summarize._default_client()


def test_without_a_foundry_key_the_first_party_client_is_used(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")

    assert type(summarize._default_client()).__name__ == "Anthropic"


def test_hydrate_attaches_cached_summaries_without_the_api(cfg):
    target = long_item()
    summarize.run_summaries(cfg, [target], _client_factory=lambda: FakeClient([FakeMessage(json.dumps(VALID))]))

    rebuilt = long_item()
    assert summarize.hydrate(cfg, [rebuilt]) == 1
    assert rebuilt.risk == "high"


def test_credential_failure_on_the_first_call_stops_the_whole_batch(cfg):
    """The SDK reports missing credentials per request, not at construction."""
    items = [long_item(id=f"demo-tool--{n}", version=f"v2.{n}") for n in range(4)]
    boom = TypeError(
        "Could not resolve authentication method. Expected one of api_key, "
        "auth_token, or credentials to be set."
    )
    client = FakeClient([boom, boom, boom, boom])

    counts = summarize.run_summaries(cfg, items, _client_factory=lambda: client)

    assert counts == {"cached": 0, "generated": 0, "skipped": 4, "failed": 0}
    assert len(client.messages.calls) == 1  # gave up after the first failure


def test_a_single_bad_release_does_not_stop_the_others(cfg):
    items = [long_item(id=f"demo-tool--{n}", version=f"v3.{n}") for n in range(3)]
    client = FakeClient([
        RuntimeError("upstream hiccup"),
        FakeMessage(json.dumps(VALID)),
        FakeMessage(json.dumps(VALID)),
    ])

    counts = summarize.run_summaries(cfg, items, _client_factory=lambda: client)
    assert counts["failed"] == 1 and counts["generated"] == 2


# ------------------------------------------------- Foundry, through the real SDK
def foundry_client(monkeypatch, respond):
    """The client CI would build from its secrets, with only the network replaced."""
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_API_KEY", "fk-test")
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_RESOURCE", "my-resource")
    # GitHub passes a secret that does not exist as an empty string.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.delenv("ANTHROPIC_FOUNDRY_BASE_URL", raising=False)
    requests = []

    def handle(request):
        requests.append(request)
        return respond(request)

    transport = httpx2.Client(transport=httpx2.MockTransport(handle))
    return summarize._default_client().copy(http_client=transport, max_retries=0), requests


def foundry_message(text, stop_reason="end_turn"):
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-haiku-5-5",
            "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                        {"type": "text", "text": text}],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 10},
        },
    )


def test_a_foundry_summary_end_to_end(cfg, monkeypatch):
    cfg.settings["summaries"]["model"] = "my-haiku-deployment"
    client, requests = foundry_client(monkeypatch, lambda _: foundry_message(json.dumps(VALID)))
    target = long_item()

    counts = summarize.run_summaries(cfg, [target], _client_factory=lambda: client)

    assert counts == {"cached": 0, "generated": 1, "skipped": 0, "failed": 0}
    assert target.summary["headline"] == "Adds async ingest"
    [request] = requests
    assert str(request.url) == "https://my-resource.services.ai.azure.com/anthropic/v1/messages"
    # Foundry documents both spellings of the key header.
    assert "fk-test" in (request.headers.get("api-key"), request.headers.get("x-api-key"))
    body = json.loads(request.content)
    # The deployment name goes out exactly as settings.yaml has it.
    assert body["model"] == "my-haiku-deployment"
    assert body["output_config"]["format"]["schema"] == summarize.OUTPUT_SCHEMA
    assert body["max_tokens"] == 4000


@pytest.mark.parametrize(
    ("status", "error", "says"),
    [
        (404, {"code": "DeploymentNotFound", "message": "no"}, "must be the deployment name"),
        (400, {"code": "x", "message": "Invalid model parameter"}, "must be the deployment name"),
        (401, {"code": "401", "message": "Access denied"}, "no usable Claude credentials"),
        (429, {"code": "429", "message": "Slow down"}, "for the next run"),
    ],
)
def test_a_foundry_setup_mistake_costs_one_request_not_the_batch(
    cfg, monkeypatch, caplog, status, error, says
):
    answer = {"error": error}
    client, requests = foundry_client(monkeypatch, lambda _: httpx2.Response(status, json=answer))
    items = [long_item(id=f"demo-tool--{n}", version=f"v4.{n}") for n in range(4)]

    counts = summarize.run_summaries(cfg, items, _client_factory=lambda: client)

    assert counts == {"cached": 0, "generated": 0, "skipped": 4, "failed": 0}
    assert len(requests) == 1
    assert says in caplog.text


def test_an_unreachable_endpoint_does_not_hold_up_the_refresh(cfg, monkeypatch, caplog):
    def refuse(request):
        raise httpx2.ConnectError("no such host")

    client, requests = foundry_client(monkeypatch, refuse)
    items = [long_item(id=f"demo-tool--{n}", version=f"v7.{n}") for n in range(4)]
    counts = summarize.run_summaries(cfg, items, _client_factory=lambda: client)
    assert counts["skipped"] == 4 and len(requests) == 1
    assert "for the next run" in caplog.text


def test_a_limited_run_takes_the_newest_first(cfg, monkeypatch):
    client, _ = foundry_client(monkeypatch, lambda _: foundry_message(json.dumps(VALID)))
    old = long_item(id="demo-tool--old", version="v8.0", published_at="2026-11-01T00:00:00Z")
    new = long_item(id="demo-tool--new", version="v8.1", published_at="2026-12-01T00:00:00Z")
    summarize.run_summaries(cfg, [old, new], limit=1, _client_factory=lambda: client)
    assert new.summary is not None and old.summary is None


def test_the_limit_bounds_the_requests_even_when_every_answer_is_useless(cfg, monkeypatch):
    client, requests = foundry_client(monkeypatch, lambda _: foundry_message("{", "max_tokens"))
    items = [long_item(id=f"demo-tool--{n}", version=f"v5.{n}") for n in range(9)]

    counts = summarize.run_summaries(cfg, items, limit=3, _client_factory=lambda: client)

    assert len(requests) == 3
    assert counts["failed"] == 3


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_of_nothing_sends_nothing(cfg, limit):
    items = [long_item(id=f"demo-tool--{n}", version=f"v6.{n}") for n in range(3)]
    counts = summarize.run_summaries(
        cfg, items, limit=limit, _client_factory=lambda: pytest.fail("API must not be called")
    )
    assert counts["skipped"] == 3
