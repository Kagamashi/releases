"""EolClient against recorded endoflife.date responses. No network.

`fixtures/eol_terraform.json` is the API's answer for terraform on 2027-01-01,
byte for byte. `fixtures/eol_index.json` is the product index from the same day,
cut down to four of its 489 products.
"""

from __future__ import annotations

import json

import pytest
import requests
from conftest import REPO_ROOT, FakeResponse, FakeSession, load_fixture

from freshener.config import load_config
from freshener.models import Source
from release_radar_mcp.eol import API, EolClient, _match_cycle

LONG_AGO = "2020-01-01T00:00:00Z"

TERRAFORM = json.loads(load_fixture("eol_terraform.json"))
INDEX = json.loads(load_fixture("eol_index.json"))
RELEASES = TERRAFORM["result"]["releases"]


def source(source_id: str = "terraform", eol_product: str = "terraform", **kwargs) -> Source:
    base = dict(id=source_id, name=source_id, kind="github", category="data")
    return Source(**{**base, "eol_product": eol_product, **kwargs})


def ok(payload, etag: str = '"v1"') -> FakeResponse:
    return FakeResponse(payload=payload, headers={"ETag": etag})


def not_modified() -> FakeResponse:
    return FakeResponse(status_code=304)


class BrokenJson(FakeResponse):
    """A 200 whose body is not JSON - a proxy or maintenance page, say."""

    def json(self):
        raise ValueError("not JSON")


@pytest.fixture
def make_client(cfg, monkeypatch: pytest.MonkeyPatch):
    """Build a client that answers from a queue; each call is a fresh process."""
    monkeypatch.delenv("RELEASE_RADAR_EOL_TTL_HOURS", raising=False)

    def build(*responses) -> EolClient:
        client = EolClient(cfg)
        client._session = FakeSession(responses)
        return client

    return build


def expire(client: EolClient, key: str = "product:terraform") -> None:
    """Age one entry of the on-disk cache past any TTL."""
    cache = json.loads(client.cache_path.read_text(encoding="utf-8"))
    cache[key]["fetched_at"] = LONG_AGO
    client.cache_path.write_text(json.dumps(cache), encoding="utf-8")


# ------------------------------------------------------- reading a real answer
def test_an_unsupported_series_is_read_from_the_recorded_response(make_client) -> None:
    client = make_client(ok(TERRAFORM))
    info = client.lookup(source(), "v1.15.2")

    assert info is not None
    assert (info.product, info.cycle) == ("terraform", "1.15")
    assert info.is_eol is True
    assert info.eol_from == "2026-10-21"
    assert info.is_maintained is False
    assert info.latest_in_cycle == "1.15.9"
    assert client._session.requests[0]["url"] == f"{API}/products/terraform/"


def test_a_supported_series_has_no_end_date_yet(make_client) -> None:
    info = make_client(ok(TERRAFORM)).lookup(source(), "1.17.3")
    assert info is not None
    assert (info.cycle, info.is_eol, info.eol_from) == ("1.17", False, None)
    assert info.is_maintained is True


# -------------------------------------------------------------- cycle matching
@pytest.mark.parametrize(
    ("version", "cycle"),
    [
        ("1.17.3", "1.17"),
        ("v1.16.7", "1.16"),
        ("1.1.9", "1.1"),  # not 1.17, 1.16, ... which merely start with the same characters
        ("1.17", "1.17"),
        ("1.160.0", None),  # a string prefix would claim 1.16
        ("2.0.0", None),
        ("1", None),  # too vague to name a series
        ("not-a-version", None),
    ],
)
def test_versions_match_their_own_series_only(version: str, cycle: str | None) -> None:
    found = _match_cycle(RELEASES, version)
    assert (found and found["name"]) == cycle


@pytest.mark.parametrize("names", [["1", "1.16"], ["1.16", "1"]])
def test_the_most_specific_series_wins_in_any_order(names: list[str]) -> None:
    found = _match_cycle([{"name": n} for n in names], "1.16.7")
    assert found == {"name": "1.16"}


# --------------------------------------------------------------------- caching
def test_a_fresh_entry_is_served_from_disk_without_a_request(make_client) -> None:
    make_client(ok(TERRAFORM)).lookup(source(), "1.15.2")

    later = make_client()  # an empty queue: any request fails the test
    info = later.lookup(source(), "1.15.2")
    assert info is not None and info.is_eol is True


def test_an_expired_entry_is_fetched_again(make_client) -> None:
    first = make_client(ok(TERRAFORM))
    first.lookup(source(), "1.17.3")
    expire(first)

    changed = json.loads(json.dumps(TERRAFORM))
    changed["result"]["releases"][0].update(isEol=True, eolFrom="2027-02-01")
    later = make_client(ok(changed, etag='"v2"'))
    info = later.lookup(source(), "1.17.3")

    assert info is not None and info.eol_from == "2027-02-01"
    assert later._session.requests[0]["headers"]["If-None-Match"] == '"v1"'


def test_the_ttl_can_be_set_to_zero(make_client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELEASE_RADAR_EOL_TTL_HOURS", "0")
    client = make_client(ok(TERRAFORM), not_modified())
    client.lookup(source(), "1.17.3")
    client.lookup(source(), "1.17.3")
    assert len(client._session.requests) == 2


def test_a_304_keeps_the_answer_and_restarts_the_clock(make_client) -> None:
    first = make_client(ok(TERRAFORM))
    first.lookup(source(), "1.15.2")
    expire(first)

    second = make_client(not_modified())
    info = second.lookup(source(), "1.15.2")
    assert info is not None and info.eol_from == "2026-10-21"

    # Re-stamped, so the next process does not ask again.
    assert make_client().lookup(source(), "1.15.2") == info


def test_an_outage_falls_back_to_the_expired_answer(make_client) -> None:
    first = make_client(ok(TERRAFORM))
    first.lookup(source(), "1.15.2")
    expire(first)

    info = make_client(FakeResponse(status_code=503)).lookup(source(), "1.15.2")
    assert info is not None and info.is_eol is True


def test_an_outage_with_nothing_cached_is_no_answer(make_client) -> None:
    assert make_client(FakeResponse(status_code=503)).lookup(source(), "1.15.2") is None


def test_a_failed_connection_is_not_repeated_on_every_call(make_client, monkeypatch) -> None:
    client = make_client()
    calls = []

    def refuse(url, **kwargs):
        calls.append(url)
        raise requests.ConnectTimeout("no route")

    monkeypatch.setattr(client._session, "get", refuse)
    for _ in range(3):
        assert client.lookup(source(), "1.15.2") is None
    assert len(calls) == 1

    client._retry_at = 0.0
    client.lookup(source(), "1.15.2")
    assert len(calls) == 2


def test_an_unreadable_body_does_not_poison_the_next_request(make_client) -> None:
    # Its ETag must not be kept: we hold no matching payload, so the 304 it would
    # earn next time has nothing to stand for.
    client = make_client(BrokenJson(headers={"ETag": '"bad"'}), ok(TERRAFORM))
    assert client.lookup(source(), "1.15.2") is None
    info = client.lookup(source(), "1.15.2")
    assert info is not None and info.is_eol is True
    assert "If-None-Match" not in client._session.requests[1]["headers"]


# ------------------------------------------------------------ product mapping
def test_a_source_marked_none_is_never_looked_up(make_client) -> None:
    # The id matches a real product; `none` must win, and without a request.
    assert make_client().lookup(source("claude", eol_product="none"), "2.1") is None


def test_an_unmapped_source_is_resolved_through_the_index(make_client) -> None:
    client = make_client(ok(INDEX))
    assert client.product_name(source("airflow", eol_product="")) == "apache-airflow"
    assert client.product_name(source("vllm", eol_product="")) is None


def test_every_source_in_the_catalogue_states_its_eol_product() -> None:
    unstated = [s.id for s in load_config(REPO_ROOT).sources if not s.eol_product]
    assert not unstated, (
        f"set eol_product for {unstated} in sources.yaml: a name from "
        f"{API}/products/, or `none` if the product is not listed there"
    )
