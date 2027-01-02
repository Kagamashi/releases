# Decisions

Why things are the way they are, with the source that settled each one. Newest first.
Checked against live documentation on the date given; if you are reading this much later,
re-check before relying on it.

---

## 2027-01-02 — A security review

- **No recipient address reaches a log.** The log of a workflow in a public repository is public,
  and GitHub masks a secret only where the whole of it is printed. The digest code logged single
  addresses, and a mistake in `DIGEST_SUBSCRIBERS` or a mail server error could quote one. Old
  logs are not changed by this; they have to be deleted.
- **One refused address no longer stops the other digests.**
- **A feed entry can only link to `http` or `https`.** A feed could put `javascript:` into the link
  of an entry, and the page would have used it. None of the published entries does.
- **Pages have a Content Security Policy.** Release notes come from third parties. `bleach` cleans
  them, and now the browser would also refuse a script that slipped through, because only script
  files of this site may run. The theme script moved into a file for that reason. Checked in Chromium.
- **Every action is pinned to a commit,** because the refresh job may push to `main`.
- **Two advisories for `bleach` and Pillow do not apply here.** The first needs
  `parse_email=True`, the second `ImageMath`; this project uses neither. Pillow was updated anyway.
  `bleach` has no fixed version yet. See
  [GHSA-g75f-g53v-794x](https://github.com/advisories/GHSA-g75f-g53v-794x) and
  [CVE-2026-137940](https://security-tracker.debian.org/tracker/CVE-2026-137940), read 2027-01-02.

---

## 2027-01-01 — Packaging the server

### The package is `release-radar-mcp`, not `release-radar`

`release-radar` returns 404 on PyPI and still cannot be registered. PyPI compares new names
with separators removed and look-alike characters merged, and `releaseradar` exists. Checked
against the full index of 985,304 names: `release-radar-mcp` collides with nothing. It is also
the name of the command, so `uvx release-radar-mcp` needs no `--from`.

- <https://github.com/pypi/warehouse/blob/main/warehouse/migrations/versions/d18d443f89f0_ultranormalize_name_function.py>

### An installed server reads the published site

The recommendation from issue #3, as built in `release_radar_mcp/remote.py`:

- It downloads `data/releases.json` and `data/status.json` from Pages, with `If-None-Match`,
  once an hour while it is in use. The data changes once a day; an hour bounds the extra delay,
  and a 304 costs nothing worth saving.
- Both documents and their ETags are one cache file, replaced in one step. Half of an update
  can therefore never be read, by this process or another.
- `status.json` is fetched first and kept only if the releases arrive too. The reverse could
  present old releases as checked today. The CDN caches the two files separately, so
  `status.json` also names the `releases.json` it belongs to (`releases_generated_at`). Check
  times that belong to a later file are dropped, and the check time reads as unknown.
- A download that is not our data (a captive portal, a future schema, a field of the wrong type)
  never replaces the cache.
- Offline, the cache answers however old it is. The snapshot in the wheel is used only without
  a cache, and is never written to it. After a failed connection the network is left alone for 5 minutes, and
  the same goes for endoflife.date. Connecting is limited to 3 seconds per address: GitHub Pages
  has four IPv4 addresses, so a network that drops packets costs about 12 seconds, not 40.
- Nothing marks an answer as "cached". `checked_at` comes from the data itself, so it is right
  in every case, and the 48-hour caveat follows from it.

To make this work, each entry under `sources` in `releases.json` now also carries `repo` and
`eol_product`. The schema version stays 2: nothing was removed or changed.

A checkout is recognised by `sources.yaml` and `docs/data/` next to the code. It behaves as
before, without the network.

### "Latest" is the highest stable version, not the newest date

Projects that maintain several series publish backports, and a backport is often the most
recent release. On 2027-01-01 the server answered Elasticsearch 8.19.27 (9.6.0 existed) and
Argo CD 3.5.13 (3.6.7 existed), and told anyone on the real latest that they were "ahead".
Helm, Grafana and containerd release the same way. So the server compares versions, skips
pre-releases, and falls back to the date only for sources that have no versions at all.
`missed_releases` is in the same order and leaves out pre-releases too. The site still sorts by
date: it is a news feed.

Two limits. A stray tag with a high number would stay "latest" until it ages out; the answer to
one is `tag_exclude` in `sources.yaml`. And the store keeps the newest 15 releases of a source by
date, so a highest version followed by 15 backports would be lost. Neither happens today.

### One project, and the pipeline is a dependency group

Splitting the repository into two projects would mean a second `pyproject.toml` and a third for
the code they share. Instead the one project is the server: its dependencies are the server's,
and the wheel lists the four `freshener` modules it needs by name. The pipeline's dependencies
moved from an extra to a dependency group, which is not published at all. An extra would have
offered `release-radar-mcp[pipeline]`, which installs libraries for code that is not there.

Two things were broken before and are fixed by this. In a fresh clone the README quickstart
failed with `No module named 'mcp'`, because the default install had no dependencies. And the
`mcp` extra alone failed with `No module named 'bs4'`, because the HTTP helper lived inside the
package of scrapers. CI installed every extra, so it saw neither.

### Releases are started by hand, and rehearse by default

`.github/workflows/release.yaml` has no push or tag trigger. Its default target publishes
nothing, so the whole build can be tried at any time. The job that uploads
to PyPI runs no code from the repository and uses actions pinned to commits. The registry job
does run a script from it and has the OIDC permission as well, but not the `pypi` environment that
PyPI asks for. There is no PyPI token anywhere. A tag is not created: PyPI's attestation already records the commit
each file was built from.

### The registry entry is `io.github.Kagamashi/release-radar`, and lists a package

The registry grants a workflow run `io.github.<owner>/` with the owner spelled as GitHub spells
it, and compares it exactly. The lowercase name in issue #5 would have been refused. Ownership
of the package is proved by the `mcp-name:` line in `release_radar_mcp/README.md`, which
becomes the description on PyPI. So PyPI comes first, and the workflow waits for it.

The entry has `packages` and no `remotes`: a hosted endpoint would be the only part of this
project that costs money. `mcp-publisher` is pinned by version and checksum.

- <https://modelcontextprotocol.io/registry/package-types>
- <https://github.com/modelcontextprotocol/registry/blob/main/internal/api/handlers/v0/auth/github_oidc.go>

### The first version will be 2.0.0

The version in `release_radar_mcp/__init__.py`, which the build reads. It is the server's
version: a change to the site alone does not need a release.

---

## 2026-12-31 — Release Radar as an MCP server

### The official SDK's class is `MCPServer`, not `FastMCP`

The brief asked for "the official MCP Python SDK (FastMCP)". Those are now two different
things. The official SDK (`mcp`, v2.4.1) exposes `MCPServer`:

```python
from mcp.server import MCPServer
mcp = MCPServer("Release Radar")
```

"FastMCP" is a separate third-party project that *uses* this SDK. We use the official one.

- <https://github.com/modelcontextprotocol/python-sdk>
- <https://py.sdk.modelcontextprotocol.io/>

### Python floor is 3.11, CI runs 3.11 to 3.13

The SDK requires 3.11+, so `requires-python = ">=3.11"`. 3.12 is the stated target and CI
exercises it and the floor; 3.13 runs alongside as an early warning. `uv` fetches whichever is missing,
so no system Python is implied.

- <https://pypi.org/pypi/mcp/json> (`requires_python: >=3.11`)

### The server reads committed data, not live APIs

`list_tools` and `get_latest_release` answer from `docs/data/releases.json` — which the
pipeline already maintains — via `freshener`'s own `Store` and `retained_for`.
In a checkout that makes them free: no network, no `GITHUB_TOKEN`, no rate limit, and no way for a burst
of agent traffic to exhaust the 60-requests-an-hour anonymous GitHub budget that the fetch
stage depends on.

The cost is staleness: about a day at most while the daily schedule runs. The answers say
how old they are; see the next entry.

There is no live GitHub fallback for tools outside the catalogue. A `--allow-live` flag once
claimed to enable one, but nothing ever read it, so it was removed on 2027-01-01 rather than
built: an offline tool that becomes a network client on a caller's behalf is a different
thing from what the user installed. An untracked tool is an entry to add to `sources.yaml`.

### Answers carry the time the tool was last checked

Decided 2027-01-01. `get_latest_release` and `check_version` return `checked_at`, read from
`docs/data/status.json`. It used to be the date of the newest release in the catalogue, and
only in `get_latest_release`, so `check_version` could answer `latest` from old data without
any sign of it.

It is the time of the last *successful* check of that one source, and `null` when that is
not known:

- **The last check failed.** The pipeline stamps failed attempts too, but the releases on
  disk were not refreshed. Returning that time would make stale data look fresh.
- **The source is not in the file.** `fetch --source <id>` rewrites `status.json` with only
  the sources it touched, so the run's top-level time says nothing about the others. That
  time is used only for a source the run did cover but whose own timestamp is unreadable.
- **The file is missing or malformed.** The tool call still succeeds.

`check_version` adds a caveat to `advice` when the check is more than 48 hours old, failed,
or unknown. The schedule runs once a day, so passing 48 takes at least two missed runs in
a row: one failed run stays quiet, a stopped schedule does not. The `status` itself does
not change, because "the newest release we know of" is still true and useful; the caveat
says what it does not cover.

### Only `check_version` goes to the network, and never fatally

End-of-life data is not derivable from release history, so `check_version` calls
endoflife.date API v1:

- `GET /api/v1/products/` — index with `name`, `aliases`, `label`
- `GET /api/v1/products/{name}/` — `releases[]` with `isEol`, `eolFrom`, `isMaintained`,
  `isLts`, `latest{name,date,link}`
- <https://endoflife.date/docs/api/v1/> (schema 1.2.1, 489 products, verified 2026-12-31)

It is a free community service, so we are careful with it: one process-wide session,
conditional requests through `freshener.sources.base.FetchContext` (which already sends
`If-None-Match` and a user agent naming only the software), and a 24-hour on-disk cache in
`state/eol_cache.json` — git-ignored, because it is a client cache, not pipeline state.
A failure, timeout or outage degrades to `eol: null` and a stale cache entry is preferred
over none; the tool call still succeeds.

### Every source declares its endoflife.date product, or `none`

Audited 2027-01-01 against all 489 products. Seventeen of the 46 sources have an entry
(`airflow` → `apache-airflow`, `spark` → `apache-spark`, and `dbt-core`, `duckdb`,
`elasticsearch`, `kubernetes`, `keda`, `istio`, `argo-cd`, `terraform` under their own
names; then `kafka` → `apache-kafka`, `flink` → `apache-flink`, and `postgresql`,
`containerd`, `podman`, `prometheus`, `grafana` under their own). The other 29, Helm and Trino
among them, are marked `eol_product: none`, and a test fails if a new source states
neither.

The automatic lookup happened to get the first ten right, but it follows an index we do not
control: a new product or alias could attach itself to one of our sources unnoticed, and a
confidently wrong end-of-life verdict is the worst thing this server can return.

`claude` and `openai-api-models` exist there and are deliberately **not** mapped. Their
cycles are model names, which `versions.normalize` would read as numbers — `claude-opus-4-5`
becomes version 5. A fourth tool built on them was considered in #4 and left out.

### Where the newer entries come from

Added 2027-01-01, each fetched for real first. dbt and Trino were already tracked.

- **Kafka and Flink** publish no GitHub Releases, so versions come from tags and there are no
  notes to show. Their date is that of the tagged commit, one to two weeks before the
  announcement: Kafka 4.4.0 reads 2026-10-06 and was announced on 2026-10-13.
- **PostgreSQL** tags its GitHub mirror `REL_18_7`. The project's own `versions.rss` has plain
  version numbers, one entry per series, so the source reads that (`title_is_version`).
- **Podman** lives at `podman-container-tools/podman` now; `containers/podman` only redirects.
- **containerd, Podman and Grafana** patch several series on the same day. They fetch more
  items than the default five, so old series cannot push the newest one out.

### No notes is not "no security fixes"

The breaking and security flags come from the text of the release notes. Kafka, Flink, Spark and
PostgreSQL have none here, and Kubernetes, Istio, Elasticsearch and Trino publish only a link. For those
`check_version` used to say "None are flagged breaking or security-related", which is true and
misleading: PostgreSQL 18.7 fixes dozens of CVEs. Now the advice says that there are no notes and
where to read them, and every release carries `notes_available`.

### `unknown` is a real answer

Six of the tracked sources publish dated changelog entries ("2026-12-22-zerobus") rather
than version numbers. `versions.normalize` returns `None` for those instead of reaching for
something plausible, and `check_version` returns `status: "unknown"` with a `reason`.

An agent told "you are 4 releases behind" about a tool that does not version its changelog
has been handed a fact that is not true, and will act on it. A refusal to compare is
recoverable; a fabricated comparison is not.

The same principle covers `status: "ahead"` — a version newer than anything tracked is
reported as such, not silently rounded to "latest".

### Ambiguous tool names are an error, not a guess

`catalog.resolve` matches in tiers (exact id → repo → repo basename → display name → vendor
→ tag → substring) and stops at the first tier that produces anything. A tier producing two
candidates raises, naming them; a miss raises with close matches from `difflib`. Acting on
the wrong tool's version is worse than asking the caller to be specific.

### `list_tools` keeps its name

It reads oddly beside MCP's own `tools/list`, but tool names are scoped per server, so
there is no collision — and it is the name the brief specified.

### Stale release pages are now pruned

`SiteRenderer.build` deletes `docs/r/<source>/<slug>/` directories that no retained release
maps to, the counterpart to the existing `ogimage.prune_images`. Without it a page that ages
out of retention is simply never rewritten, so it keeps serving whatever absolute URLs it
was built with — which is exactly how the rename below would have left dead links behind
forever. It refuses to delete a directory containing anything but `index.html` and
`release.md`, and `build --no-prune` turns it off.

The first run removed 6 such pages.

### `.vscode/mcp.json` is deprecated; `.mcp.json` serves both clients

VS Code's current guidance is a top-level `mcpServers` object in workspace-root `.mcp.json`
or `~/.copilot/mcp-config.json`; `.vscode/mcp.json` with a `servers` key belongs to the
deprecated local harness. Claude Code's `claude mcp add --scope project` writes `.mcp.json`
with the same `mcpServers` shape, so one command configures both.

- <https://code.visualstudio.com/docs/agents/reference/mcp-configuration>
- <https://code.claude.com/docs/en/mcp>

### Ruff lints, but does not reformat the existing code

CI runs `ruff check`, not `ruff format --check`. Adopting the formatter would rewrite 15
files of carefully hand-formatted, working pipeline code inside a pull request that is about
adding an MCP server — an unreviewable diff for no behavioural gain. New code under
`release_radar_mcp/` is formatter-clean. Tracked as an issue.

`BLE` (blind-except) is deliberately enabled: the pipeline swallows broad exceptions in
three places so one bad source cannot kill an unattended run, and each carries a
`# noqa: BLE001` explaining why. Enabling the rule keeps those comments load-bearing.

---

## 2026-12-31 — Repository hygiene

### Secret scan: clean

`gitleaks 8.30.1` over the full history (`gitleaks git --log-opts=--all`) — 1290 commits,
11.35 MB, **no leaks found**. The working tree scans clean too. No `.env`, `*.pem`, `*.key`
or credential file has ever been added. The only API-key-shaped string in the repository is
`sk-ant-should-be-ignored`, a deliberate placeholder in `tests/conftest.py`.

gitleaks now runs in two places: a pre-commit hook (catches a secret while removing it is
still free) and a CI job over the full history with `fetch-depth: 0`.

### Configuration goes through `.env`

`.env.example` documents every variable the project reads, with empty values and a note on
what each unlocks. `.env` is git-ignored. No change to how CI gets its secrets — those stay
repository secrets.

---

## 2026-12-26 — The rename to Release Radar

The repository was renamed from `releases`, which moved the Pages URL to
`kagamashi.github.io/release-radar`. `settings.yaml` still pointed at the old one, so all
450 generated files under `docs/` carried canonical URLs, `og:url` values, RSS `<link>`
elements, sitemap entries and e-mail permalinks that 404.

Fixed by updating `site.base_url` (plus `title`, `author` and the digest subject prefix) and
rebuilding. Verified with:

```bash
# This file quotes the old URL in order to document it, so exclude it - otherwise
# the check matches its own description and can never pass.
grep -rl "github.io/releases/" docs/ --exclude=DECISIONS.md
```

That returns nothing, and 438 files under `docs/` carry the new URL.
