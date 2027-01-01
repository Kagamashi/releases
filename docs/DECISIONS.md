# Decisions

Why things are the way they are, with the source that settled each one. Newest first.
Checked against live documentation on the date given; if you are reading this much later,
re-check before relying on it.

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

### Python floor is 3.11, CI runs 3.12 and 3.13

The SDK requires 3.11+, so `requires-python = ">=3.11"`. 3.12 is the stated target and CI
exercises it; 3.13 runs alongside as an early warning. `uv` fetches whichever is missing,
so no system Python is implied.

- <https://pypi.org/pypi/mcp/json> (`requires_python: >=3.11`)

### The server reads committed data, not live APIs

`list_tools` and `get_latest_release` answer from `docs/data/releases.json` — which the
pipeline already maintains — via `freshener`'s own `Store` and `retained_for`.
That makes them free: no network, no `GITHUB_TOKEN`, no rate limit, and no way for a burst
of agent traffic to exhaust the 60-requests-an-hour anonymous GitHub budget that the fetch
stage depends on.

The cost is staleness: twelve hours at most while the twice-daily schedule runs, unbounded
while it is paused (since 2026-12-31). The answers say how old they are; see the next
entry.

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
or unknown. The schedule's longest gap is 16 hours, so passing 48 takes three missed runs
in a row: one failed run stays quiet, a paused schedule does not. The `status` itself does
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

Audited 2027-01-01 against all 489 products. Ten of the 38 sources have an entry
(`airflow` → `apache-airflow`, `spark` → `apache-spark`, and `dbt-core`, `duckdb`,
`elasticsearch`, `kubernetes`, `keda`, `istio`, `argo-cd`, `terraform` under their own
names). The other 28 are marked `eol_product: none`, and a test fails if a new source states
neither.

The automatic lookup happened to get all ten right, but it follows an index we do not
control: a new product or alias could attach itself to one of our sources unnoticed, and a
confidently wrong end-of-life verdict is the worst thing this server can return.

`claude` and `openai-api-models` exist there and are deliberately **not** mapped. Their
cycles are model names, which `versions.normalize` would read as numbers — `claude-opus-4-5`
becomes version 5. They are the right source for a separate model-lifecycle tool (#4).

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

### Commit metadata still carries two employer domains — accepted, not rewritten

14 commits have an employer address in their author and committer fields:
10 from December 2026 and 4 from February–March 2025. Repository *content* is clean — every
address in a tracked file is `example.com` or `example.test`.

Removing them means rewriting the history of a public repository and force-pushing: every
SHA changes, every clone, fork and permalink breaks, and GitHub keeps unreferenced objects
reachable for a while regardless. The decision is to **leave the objects alone** and set
`git config user.email` per clone, so no further commit can carry one.

A `.mailmap` was added first and then removed. It would have made `git log`, `git shortlog`
and `git blame` render the canonical name — but a mailmap can only map an address by naming
it, so it put both employer domains in plaintext in a tracked file at HEAD. That is a
greppable file where there had only been commit metadata: worse in form, for a cosmetic gain
on 14 old commits. Not worth the trade.

This is a deliberate decision, not an oversight, and it is tracked as an open issue so it
can be revisited rather than forgotten.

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
