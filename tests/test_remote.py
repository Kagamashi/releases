"""The installed server's catalogue: download, cache on disk, fall back. No network."""

from __future__ import annotations

import json
import threading
import tomllib
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import requests
import yaml
from conftest import REPO_ROOT, FakeResponse, item
from mcp import Client

from freshener.config import Paths, load_config
from freshener.store import Store, iso, load_json
from release_radar_mcp import remote, server
from release_radar_mcp.catalog import Catalog, CatalogueUnavailable
from release_radar_mcp.remote import RemoteCatalog, open_catalog

SITE = "https://example.test/rr"


def _catalogue(version: str = "v2.0.0", **overrides) -> dict:
    return {
        "schema_version": 2,
        "generated_at": "2026-12-20T00:00:00Z",
        "categories": [{"id": "data", "name": "Data"}],
        "sources": [
            {
                "id": "demo-tool",
                "name": "Demo Tool",
                "vendor": "Demo",
                "category": "data",
                "tags": ["demo"],
                "link": "https://demo.test",
                "kind": "github",
                "repo": "demo/tool",
                "eol_product": "demo",
            }
        ],
        "releases": [
            item(
                id=f"demo-tool--{v}", version=v, title=v, slug="", published_at=published
            ).to_dict()
            for v, published in (("v1.0.0", "2020-01-01T00:00:00Z"), (version, iso(_now())))
        ],
        **overrides,
    }


def _now() -> datetime:
    return datetime.now(UTC)


def _status(when: str) -> dict:
    return {"checked_at": when, "sources": {"demo-tool": {"status": "ok", "checked_at": when}}}


def _ok(payload, etag: str = "") -> FakeResponse:
    return FakeResponse(payload=payload, headers={"ETag": etag} if etag else {})


class Site:
    """A fake session keyed by document, so the order of requests can be asserted."""

    def __init__(self, **documents) -> None:
        self.documents = documents
        self.requests: list[tuple[str, dict]] = []
        self.timeouts: list = []

    def get(self, url, headers=None, timeout=None):
        name = url.rsplit("/", 1)[-1].removesuffix(".json")
        self.requests.append((name, headers or {}))
        self.timeouts.append(timeout)
        answer = self.documents.get(name, requests.ConnectionError("offline"))
        if isinstance(answer, Exception):
            raise answer
        return answer

    @property
    def names(self) -> list[str]:
        return [name for name, _ in self.requests]


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    return tmp_path / "cache"


@pytest.fixture
def bundled(tmp_path: Path) -> Path:
    folder = tmp_path / "snapshot"
    folder.mkdir()
    (folder / "releases.json").write_text(json.dumps(_catalogue("v1.5.0")), encoding="utf-8")
    (folder / "status.json").write_text(
        json.dumps(_status("2026-06-01T00:00:00Z")), encoding="utf-8"
    )
    return folder


@pytest.fixture
def open_remote(cache: Path, bundled: Path):
    def _open(site: Site) -> RemoteCatalog:
        return RemoteCatalog(SITE, cache_dir=cache, bundled=bundled, session=site)

    return _open


def _latest(catalog: RemoteCatalog) -> str:
    return catalog.snapshot().latest("demo-tool").version


def _age_cache(cache: Path, **delta) -> None:
    path = cache / "catalogue.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["fetched_at"] = iso(_now() - timedelta(**delta))
    path.write_text(json.dumps(data), encoding="utf-8")


def _make_due(catalog: RemoteCatalog) -> None:
    """Let the in-memory answer expire, without waiting for it."""
    catalog._recheck_at = 0.0


# -------------------------------------------------------------------- download
def test_the_first_answer_is_downloaded_and_cached(open_remote, cache: Path) -> None:
    when = iso(_now())
    site = Site(status=_ok(_status(when)), releases=_ok(_catalogue()))
    catalog = open_remote(site)
    assert _latest(catalog) == "v2.0.0"
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == when
    # Status before releases: see RemoteCatalog._download.
    assert site.names == ["status", "releases"]
    assert [p.name for p in cache.iterdir()] == ["catalogue.json"]


def test_the_published_fields_resolve_names_and_support_dates(open_remote) -> None:
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    source, snap = open_remote(site).resolve("demo/tool")
    assert (source.id, source.eol_product, source.link) == ("demo-tool", "demo", "https://demo.test")
    assert snap.permalink(snap.latest("demo-tool")) == f"{SITE}/r/demo-tool/v2.0.0/"


def test_old_releases_survive_because_the_site_already_trimmed_them(open_remote) -> None:
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    assert len(open_remote(site).snapshot().releases_by_source["demo-tool"]) == 2


def test_a_second_process_within_the_hour_makes_no_request(open_remote) -> None:
    open_remote(Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))).snapshot()
    offline = Site()
    assert _latest(open_remote(offline)) == "v2.0.0"
    assert offline.requests == []


def test_after_the_hour_the_request_is_conditional(open_remote, cache: Path) -> None:
    before = iso(_now() - timedelta(days=5))
    first = Site(status=_ok(_status(before), "s1"), releases=_ok(_catalogue(), "r1"))
    open_remote(first).snapshot()
    _age_cache(cache, hours=2)

    later = iso(_now())
    second = Site(status=_ok(_status(later), "s2"), releases=FakeResponse(status_code=304))
    catalog = open_remote(second)
    assert _latest(catalog) == "v2.0.0"
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == later
    assert [h.get("If-None-Match") for _, h in second.requests] == ["s1", "r1"]

    # A 304 renews the copy, and the new status ETag is stored next to the old one.
    saved = json.loads((cache / "catalogue.json").read_text(encoding="utf-8"))
    assert (saved["http"]["status"]["etag"], saved["http"]["releases"]["etag"]) == ("s2", "r1")
    offline = Site()
    open_remote(offline).snapshot()
    assert offline.requests == []


def test_a_long_running_server_asks_again(open_remote, monkeypatch) -> None:
    monkeypatch.setenv("RELEASE_RADAR_CATALOG_TTL_HOURS", "0")
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue("v2.0.0")))
    catalog = open_remote(site)
    assert _latest(catalog) == "v2.0.0"
    site.documents["releases"] = _ok(_catalogue("v3.0.0"))
    assert _latest(catalog) == "v3.0.0"


def test_the_copy_on_disk_is_kept_only_for_what_is_left_of_its_hour(
    open_remote, cache: Path, monkeypatch
) -> None:
    open_remote(Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))).snapshot()
    _age_cache(cache, minutes=50)
    clock = [1000.0]
    monkeypatch.setattr(remote.time, "monotonic", lambda: clock[0])
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue("v3.0.0")))
    catalog = open_remote(site)
    assert _latest(catalog) == "v2.0.0"
    _age_cache(cache, minutes=61)
    catalog._held = None  # only the file counts here
    clock[0] += 11 * 60
    assert _latest(catalog) == "v3.0.0"


def test_another_process_refreshing_the_file_saves_this_one_the_request(
    open_remote, cache: Path
) -> None:
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    catalog = open_remote(site)
    catalog.snapshot()
    saved = json.loads((cache / "catalogue.json").read_text(encoding="utf-8"))
    saved["releases"] = _catalogue("v3.0.0")
    catalog._held = replace(catalog._held, fetched_at=_now() - timedelta(seconds=10))
    (cache / "catalogue.json").write_text(json.dumps(saved), encoding="utf-8")
    _make_due(catalog)
    assert _latest(catalog) == "v3.0.0"
    assert len(site.requests) == 2


def test_waking_from_sleep_refreshes(open_remote, cache: Path, monkeypatch) -> None:
    # On macOS the monotonic clock stands still while the laptop is asleep.
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    catalog = open_remote(site)
    catalog.snapshot()
    _age_cache(cache, days=3)
    catalog._held = None
    awake = remote.time.time() + 3 * 86400
    monkeypatch.setattr(remote.time, "time", lambda: awake)
    catalog.snapshot()
    assert len(site.requests) == 4


def test_connecting_has_a_short_limit(open_remote) -> None:
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    open_remote(site).snapshot()
    connect, read = site.timeouts[0]
    # Four addresses for GitHub Pages, and a client that gives up after a minute.
    assert connect * 4 <= 15 and read <= 15


# ------------------------------------------------------------------- fall back
def test_offline_with_a_cache_uses_it_however_old(open_remote, cache: Path) -> None:
    when = iso(_now() - timedelta(days=40))
    open_remote(Site(status=_ok(_status(when)), releases=_ok(_catalogue()))).snapshot()
    _age_cache(cache, days=40)
    catalog = open_remote(Site())
    assert _latest(catalog) == "v2.0.0"
    # The age stays visible: the time is the data's own, not the time it was read.
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == when


def test_offline_without_a_cache_uses_the_bundled_snapshot(open_remote, cache: Path) -> None:
    catalog = open_remote(Site())
    assert _latest(catalog) == "v1.5.0"
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == "2026-06-01T00:00:00Z"
    # It must not become the cache, or it would be served as if just downloaded.
    assert not cache.exists()


def test_a_failure_is_not_retried_on_every_call(open_remote) -> None:
    site = Site()
    catalog = open_remote(site)
    for _ in range(3):
        catalog.snapshot()
    # One request, not two: without a connection the second would only time out as well.
    assert site.names == ["status"]


def test_after_a_failure_it_asks_again_within_minutes(open_remote, monkeypatch) -> None:
    clock = [1000.0]
    monkeypatch.setattr(remote.time, "monotonic", lambda: clock[0])
    site = Site()
    catalog = open_remote(site)
    catalog.snapshot()
    site.documents.update(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    clock[0] += 6 * 60
    assert _latest(catalog) == "v2.0.0"


def test_it_recovers_once_the_network_is_back(open_remote, monkeypatch) -> None:
    site = Site()
    catalog = open_remote(site)
    assert _latest(catalog) == "v1.5.0"
    site.documents.update(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    monkeypatch.setattr(catalog, "_recheck_at", 0.0)
    assert _latest(catalog) == "v2.0.0"


def test_new_check_times_are_not_paired_with_old_releases(open_remote, cache: Path) -> None:
    # Otherwise a failed download would make old data look checked today.
    old = iso(_now() - timedelta(days=5))
    open_remote(Site(status=_ok(_status(old)), releases=_ok(_catalogue()))).snapshot()
    _age_cache(cache, days=5)
    site = Site(status=_ok(_status(iso(_now()))), releases=FakeResponse(status_code=500))
    catalog = open_remote(site)
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == old


def test_missing_check_times_do_not_cost_the_releases(open_remote, cache: Path) -> None:
    site = Site(status=FakeResponse(status_code=404), releases=_ok(_catalogue()))
    catalog = open_remote(site)
    assert _latest(catalog) == "v2.0.0"
    assert catalog.snapshot().check("demo-tool").checked_at is None


def test_a_failed_status_keeps_the_previous_check_times(open_remote, cache: Path) -> None:
    old = iso(_now() - timedelta(days=5))
    first = Site(status=_ok(_status(old), "s1"), releases=_ok(_catalogue(), "r1"))
    open_remote(first).snapshot()
    _age_cache(cache, days=5)
    broken = NotJson(headers={"ETag": "s-broken"})
    catalog = open_remote(Site(status=broken, releases=_ok(_catalogue("v3.0.0"), "r2")))
    assert _latest(catalog) == "v3.0.0"
    assert iso(catalog.snapshot().check("demo-tool").checked_at) == old
    # The ETag of the body that was thrown away must go too, or the next 304 would
    # confirm something we do not hold.
    saved = json.loads((cache / "catalogue.json").read_text(encoding="utf-8"))
    assert saved["http"]["status"]["etag"] == "s1"


def test_releases_older_than_their_check_times_are_not_called_fresh(
    open_remote, cache: Path
) -> None:
    """The CDN may hand out a new status.json next to an old releases.json."""
    new = _status(iso(_now())) | {"releases_generated_at": "2026-12-21T00:00:00Z"}
    stale = Site(status=_ok(new, "s2"), releases=_ok(_catalogue(), "r1"))
    catalog = open_remote(stale)
    assert _latest(catalog) == "v2.0.0"
    assert catalog.snapshot().check("demo-tool").checked_at is None
    _age_cache(cache, hours=2)

    fresh = _catalogue("v3.0.0", generated_at="2026-12-21T00:00:00Z")
    settled = Site(status=_ok(new, "s2"), releases=_ok(fresh, "r2"))
    catalog = open_remote(settled)
    assert _latest(catalog) == "v3.0.0"
    assert catalog.snapshot().check("demo-tool").checked_at is not None
    assert "If-None-Match" not in settled.requests[0][1]


def test_stale_releases_already_held_keep_their_own_check_times(open_remote, cache: Path) -> None:
    old = iso(_now() - timedelta(days=1))
    open_remote(Site(status=_ok(_status(old), "s1"), releases=_ok(_catalogue(), "r1"))).snapshot()
    _age_cache(cache, hours=2)
    new = _status(iso(_now())) | {"releases_generated_at": "2026-12-21T00:00:00Z"}
    site = Site(status=_ok(new, "s2"), releases=FakeResponse(status_code=304))
    assert iso(open_remote(site).snapshot().check("demo-tool").checked_at) == old
    saved = json.loads((cache / "catalogue.json").read_text(encoding="utf-8"))
    assert saved["http"]["status"]["etag"] == "s1"


def _with_release(**fields) -> dict:
    data = _catalogue()
    data["releases"][1].update(fields)
    return data


def _with_source(**fields) -> dict:
    data = _catalogue()
    data["sources"][0].update(fields)
    return data


class NotJson(FakeResponse):
    def json(self):
        raise ValueError("not JSON")


@pytest.mark.parametrize(
    "answer",
    [
        NotJson(headers={"ETag": "portal"}),  # a captive portal answers 200 with HTML
        _ok([]),
        _ok({}),
        _ok(_catalogue(schema_version=3)),
        _ok(_catalogue(sources=[])),
        _ok(_catalogue(sources=[{"id": "x"}])),
        _ok(_catalogue(releases=[{"id": "x"}])),
        _ok(_catalogue(releases=None)),
        _ok(_catalogue(releases=[])),
        _ok(_with_release(published_at=None)),
        _ok(_with_release(published_at=20261220)),
        _ok(_with_release(published_at="0001-01-01T00:00:00+05:00")),
        _ok(_with_release(source_id=["demo-tool"])),
        _ok(_with_release(version=3.0)),
        _ok(_with_release(flags=None)),
        _ok(_with_release(body=None)),
        _ok(_with_release(tags=[None])),
        _ok(_with_release(summary="text")),
        _ok(_with_source(name=None)),
        _ok(_with_source(tags="demo")),
        _ok(_with_source(repo=7)),
    ],
    ids=[
        "html", "list", "empty", "schema", "no-sources", "bad-source", "bad-item", "null",
        "no-releases", "no-date", "number-date", "overflowing-date", "list-id", "number-version",
        "null-flags", "null-body", "null-tag", "text-summary", "null-name", "text-tags", "number-repo",
    ],
)
def test_an_unusable_download_never_replaces_the_cache(open_remote, cache: Path, answer) -> None:
    first = Site(status=_ok(_status(iso(_now())), "s1"), releases=_ok(_catalogue(), "r1"))
    open_remote(first).snapshot()
    _age_cache(cache, hours=2)
    before = (cache / "catalogue.json").read_bytes()
    assert _latest(open_remote(Site(status=_ok(_status(iso(_now()))), releases=answer))) == "v2.0.0"
    assert (cache / "catalogue.json").read_bytes() == before


@pytest.mark.parametrize(
    "content",
    [b"", b"{half", b"\xff\xfe", b"[]", b'{"format": 1}', b'{"format": 99}'],
)
def test_a_damaged_cache_is_ignored(open_remote, cache: Path, content: bytes) -> None:
    cache.mkdir()
    (cache / "catalogue.json").write_bytes(content)
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    assert _latest(open_remote(site)) == "v2.0.0"
    assert all("If-None-Match" not in headers for _, headers in site.requests)


@pytest.mark.parametrize(
    "fields",
    [
        {"http": None},
        {"http": []},
        {"http": "x"},
        {"http": {"status": None}},
        {"fetched_at": "0001-01-01T00:00:00+05:00"},
        {"fetched_at": 5},
        {"site": "https://elsewhere.test"},
        {"format": 99},
    ],
    ids=str,
)
def test_a_cache_with_a_bad_field_is_replaced(open_remote, cache: Path, fields: dict) -> None:
    def site(version: str) -> Site:
        return Site(status=_ok(_status(iso(_now())), "s"), releases=_ok(_catalogue(version), "r"))

    open_remote(site("v2.0.0")).snapshot()
    path = cache / "catalogue.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | fields), encoding="utf-8")
    again = site("v3.0.0")
    assert _latest(open_remote(again)) == "v3.0.0"
    assert all("If-None-Match" not in headers for _, headers in again.requests)
    offline = Site()
    assert _latest(open_remote(offline)) == "v3.0.0" and offline.requests == []


def test_an_unreadable_check_time_is_unknown_not_fatal(open_remote) -> None:
    status = _status("0001-01-01T00:00:00+05:00")
    site = Site(status=_ok(status), releases=_ok(_catalogue()))
    assert open_remote(site).snapshot().check("demo-tool").checked_at is None


def test_the_cache_is_replaced_in_one_step(open_remote, cache: Path) -> None:
    """A reader running next to a writer sees the old file or the new one, never half."""
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    writer = open_remote(site)
    writer.snapshot()
    big = remote._Copy(_catalogue(padding="x" * 3_000_000), _status(iso(_now())), _now())
    done = threading.Event()

    def write() -> None:
        for _ in range(15):
            writer._write_cache(big)
        done.set()

    thread = threading.Thread(target=write)
    thread.start()
    while not done.is_set():
        json.loads((cache / "catalogue.json").read_text(encoding="utf-8"))
    thread.join()


def test_a_cache_from_the_future_is_checked_again(open_remote, cache: Path) -> None:
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    open_remote(site).snapshot()
    _age_cache(cache, days=-30)
    open_remote(site).snapshot()
    assert len(site.requests) == 4


def test_an_unwritable_cache_directory_still_answers(tmp_path: Path, bundled: Path) -> None:
    blocked = tmp_path / "file"
    blocked.write_text("", encoding="utf-8")
    site = Site(status=_ok(_status(iso(_now()))), releases=_ok(_catalogue()))
    catalog = RemoteCatalog(SITE, cache_dir=blocked / "sub", bundled=bundled, session=site)
    assert _latest(catalog) == "v2.0.0"
    # Offline later, the copy in memory is all there is, and better than the snapshot.
    site.documents.clear()
    _make_due(catalog)
    catalog._held = replace(catalog._held, fetched_at=_now() - timedelta(hours=2))
    assert _latest(catalog) == "v2.0.0"
    assert site.names[-1] == "status"


def test_no_home_directory_is_no_reason_to_fail(monkeypatch) -> None:
    for name in ("RELEASE_RADAR_CACHE_DIR", "XDG_CACHE_HOME", "LOCALAPPDATA"):
        monkeypatch.delenv(name, raising=False)

    def homeless() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr(Path, "home", homeless)
    assert remote.default_cache_dir().name == "release-radar-mcp"


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_with_nothing_at_all_the_tools_say_why(
    cache: Path, tmp_path: Path, monkeypatch, anyio_backend
) -> None:
    catalog = RemoteCatalog(SITE, cache_dir=cache, bundled=tmp_path / "gone", session=Site())
    with pytest.raises(CatalogueUnavailable):
        catalog.snapshot()
    monkeypatch.setattr(server, "_catalog", catalog)
    async with Client(server.mcp) as client:
        for name, args in (("list_tools", {}), ("get_latest_release", {"tool": "demo-tool"})):
            result = await client.call_tool(name, args)
            assert result.is_error
            assert "could not be downloaded" in result.content[0].text


# ------------------------------------------------------------ choosing a source
def test_a_checkout_reads_its_own_files(monkeypatch) -> None:
    monkeypatch.delenv("FRESHENER_ROOT", raising=False)
    catalog = open_catalog()
    assert type(catalog) is Catalog
    monkeypatch.setattr(requests.Session, "get", lambda *a, **k: pytest.fail("network call"))
    assert catalog.snapshot().config.paths.root == REPO_ROOT


def test_an_installed_server_reads_the_site(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("FRESHENER_ROOT", raising=False)
    monkeypatch.setenv("RELEASE_RADAR_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(
        remote, "__file__", str(tmp_path / "site-packages" / "release_radar_mcp" / "remote.py")
    )
    catalog = open_catalog()
    assert isinstance(catalog, RemoteCatalog)
    assert catalog.cache_path == tmp_path / "catalogue.json"


def test_an_explicit_root_wins(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FRESHENER_ROOT", str(tmp_path))
    assert type(open_catalog()) is Catalog


# --------------------------------------------- the repository keeps its promises
def test_the_site_url_is_the_one_the_pipeline_publishes_to() -> None:
    settings = yaml.safe_load((REPO_ROOT / "settings.yaml").read_text(encoding="utf-8"))
    assert settings["site"]["base_url"] == remote.SITE_URL


def test_the_committed_data_is_a_usable_catalogue(cache: Path) -> None:
    """What the site serves and the wheel bundles can be read by the installed server."""
    catalog = RemoteCatalog(cache_dir=cache, bundled=REPO_ROOT / "docs" / "data", session=Site())
    snap = catalog.snapshot()
    assert snap.latest("terraform") is not None
    assert snap.check("terraform").attempted_at is not None


def test_what_the_pipeline_publishes_says_what_a_checkout_says(tmp_path: Path, cache: Path) -> None:
    cfg = load_config(REPO_ROOT)
    store = Store.load(cfg)
    cfg.paths = Paths(root=tmp_path)
    store.write(cfg, {})
    published = tmp_path / "docs" / "data"
    installed = RemoteCatalog(cache_dir=cache, bundled=published, session=Site()).snapshot()
    checkout = Catalog(REPO_ROOT).snapshot()

    fields = ("id", "name", "display_vendor", "category", "tags", "link", "repo", "eol_product")

    def described(snap) -> list[tuple]:
        return [tuple(getattr(s, f) for f in fields) for s in snap.sources()]

    assert described(installed) == described(checkout)
    # The stamp that ties the two files together is the one on disk, also when a run
    # changes nothing and leaves releases.json alone.
    earlier = load_json(published / "releases.json") | {"generated_at": "2026-12-20T00:00:00Z"}
    (published / "releases.json").write_text(json.dumps(earlier), encoding="utf-8")
    store.write(cfg, {})
    assert load_json(published / "releases.json")["generated_at"] == "2026-12-20T00:00:00Z"
    status = load_json(published / "status.json")
    assert status["releases_generated_at"] == "2026-12-20T00:00:00Z"


def test_pipeline_dependencies_are_not_published() -> None:
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "optional-dependencies" not in project["project"]
    names = {d.split(">")[0].lower() for d in project["project"]["dependencies"]}
    assert names == {"mcp", "packaging", "pydantic", "pyyaml", "requests"}
