<img src=".github/assets/icon.svg" alt="" width="80" height="80">

# Release Radar

Tracks the releases of the tools a data/platform team actually runs — Databricks, Airflow,
Airbyte, Kubernetes, Terraform — plus the AI vendors whose models change under you
(Anthropic, OpenAI, Google). It pulls them from GitHub, RSS and changelog pages, flags the
breaking and security changes, optionally summarises each one with Claude, and publishes a
static site on GitHub Pages where **every release has its own shareable link**.

It is also an **MCP server**, so an AI agent can ask the same questions you would.

**Site:** https://kagamashi.github.io/release-radar/

> Release data is refreshed once a day. [**NEXT.md**](NEXT.md) has the current status and the
> next steps.

---

## Ask an agent

```
You:    We're on Kubernetes 1.30 and Terraform 1.16.0. Are we in trouble?

Claude: Kubernetes 1.30 is past end of life — support ended 2025-07-15, so it stops
        at 1.30.14 and gets no further security fixes. That one needs a plan.
        Terraform 1.16.0 is 5 releases behind 1.17.3; two of them carry security
        fixes, none are breaking, so that upgrade should be routine.
```

Three tools, no API key, no account:

| Tool | Answers |
|---|---|
| `list_tools()` | Everything tracked — more than 40 tools across AI, data, cloud, Kubernetes and IaC — with the highest stable version of each. |
| `get_latest_release(tool)` | The highest **stable** version of one tool: version, date, breaking/security flags and the TL;DR. |
| `check_version(tool, version)` | `latest` · `outdated` · `ahead` · `end_of_life` · `unknown` — plus what you missed and whether your release series is still supported. |

### 30-second quickstart

With [uv](https://docs.astral.sh/uv/) installed, one command and no clone:

```bash
claude mcp add release-radar -- uvx --from git+https://github.com/Kagamashi/release-radar release-radar-mcp
```

The package is not on PyPI yet. Once it is, `uvx release-radar-mcp` is enough.

**An installed server makes network calls**: see [what it costs to answer](#what-it-costs-to-answer).
To keep the catalogue on your own disk, run it from a clone instead:

```bash
git clone https://github.com/Kagamashi/release-radar && cd release-radar
claude mcp add --scope project release-radar -- uv run --directory "$PWD" release-radar-mcp
```

That writes `.mcp.json` in the repository root. **VS Code reads the same file**, so one
command configures both — reload and approve the server when prompted. To write it by hand:

```json
{
  "mcpServers": {
    "release-radar": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/release-radar", "release-radar-mcp"]
    }
  }
}
```

Then ask: *"Is my Airflow 2.9 still supported?"* · *"What changed in vLLM since 0.32?"* ·
*"Which of the tools you track shipped a breaking change this month?"*

### What it costs to answer

No account, no API key, no rate limit. Where the catalogue comes from depends on how the
server was started:

| Started from | Catalogue | Network calls |
|---|---|---|
| An installed package (`uvx`, `pip`) | `releases.json` and `status.json` from this project's GitHub Pages site, cached on disk | On the first question, then at most once an hour, as a conditional request |
| A clone (`uv run --directory …`) | `docs/data/` on disk | None |

The download is the whole catalogue, so the site never learns what you asked. Without a network,
an installed server answers from its cache, however old. A snapshot bundled in the package is
used only when nothing has been cached yet.

Either way, `check_version` also asks [endoflife.date](https://endoflife.date) for the support
verdict, at most once a day per product. It sends the product name, not your version. If that
lookup fails the tool still answers; the `eol` field is simply `null`. A failed request is tried
again sooner than these limits, but after a failed connection not for 5 minutes.

The installed server caches in the platform's per-user cache directory; `RELEASE_RADAR_CACHE_DIR`
moves it. A clone keeps the endoflife.date cache in `state/eol_cache.json`.

The data can be old in both cases. `get_latest_release` and `check_version` return
`checked_at`, when that tool was last successfully checked (`null` if unknown), and
the `check_version` advice says so once that is more than two days ago.

Where a version cannot be compared — six sources publish dated changelog entries rather
than version numbers — the status is `unknown` with a reason, never a guessed "outdated".

### Serving it over HTTP

```bash
uv run release-radar-mcp --transport streamable-http --port 3001   # http://127.0.0.1:3001/mcp
```

---

## What it gives you

| | |
|---|---|
| **One page for everything** | Cards / compact table / timeline, search, filters (breaking, security, major, last 7 days), dark mode, "My stack" pinning, `/` to search and `j`/`k` to move. |
| **A link per release** | `…/r/<source>/<version>/` — TL;DR, breaking changes, security, full notes, with an Open Graph preview image so it unfurls properly in Slack, Teams and Outlook. |
| **Copy buttons** | Copy link · Copy for Slack · Copy for Teams · Share via e-mail — pre-formatted, no reformatting by hand. |
| **E-mail digests** | Daily (breaking/security only, by default) and weekly, per recipient, straight from GitHub Actions over SMTP. |
| **AI summaries** | Claude Haiku turns a 400-line changelog into 3–5 bullets, a breaking-change list and "what this means for us". Cached in the repo, so each release is paid for once. Currently off for new releases (`summaries.enabled`). |
| **Model tracker** | `…/models/` — AI model launches, GA promotions and shutdown dates in one table. |
| **Feeds** | `feed.xml` for everything and one per category, so you can subscribe from Teams or an RSS reader. |
| **JSON API** | `docs/data/releases.json` — normalised, schema-versioned, free to consume from anything else; `data/status.json` says when each source was last checked. |

---

## How it works

```
sources.yaml ──► fetch ──► store ──► summarize ──► build ──► docs/ ──► GitHub Pages
                   │                    │                      │
          GitHub API / RSS /      Claude Haiku           Jinja2 + CSS
          changelog scraper      (cached on disk)        + OG images
                                                              │
                                                           notify ──► SMTP
```

Everything is a static artefact committed to the repo — there is no backend, no database
and no hosting cost. GitHub Actions runs the pipeline once a
day, and on demand.

---

## Quick start (local)

```bash
uv sync --all-groups                      # creates .venv, installs everything, pins via uv.lock

uv run python -m freshener check          # validate the config, print what is tracked
GITHUB_TOKEN=$(gh auth token) \
  uv run python -m freshener fetch        # pull releases (anonymous works, 60 req/h)
uv run python -m freshener build          # render docs/
uv run python -m http.server -d docs 8000 # open http://localhost:8000

uv run pytest -q                          # no network
uv run ruff check .
```

Dependencies live in `pyproject.toml`, with exact versions in `uv.lock`. The project's own
dependencies are the MCP server's, because that is what gets published. The site's are in the
`pipeline` group and the tooling in `dev`; neither is part of the package. Install
[uv](https://docs.astral.sh/uv/) first; it fetches the right Python itself.

Commands:

| Command | Does |
|---|---|
| `fetch` | Pull every enabled source. `--source <id>` to limit, `--backfill` for deeper history, `--dry-run` to write nothing, `--strict` to exit non-zero when a non-fragile source fails. |
| `summarize` | Generate missing AI summaries. `--limit N` overrides the per-run cap, `--force` re-summarises. |
| `build` | Render the site into `docs/`. `--no-og` skips preview images. |
| `notify` | Send or preview the digest. `--frequency daily\|weekly`, `--dry-run`, `--force`. |
| `all` | `fetch` + `summarize` + `build`. |
| `check` | Validate `sources.yaml` / `settings.yaml` and print a summary. |

---

## Adding a tool

One entry in [`sources.yaml`](sources.yaml) — nothing else to change.

```yaml
  - id: my-tool                 # also the URL segment: /r/my-tool/<version>/
    name: My Tool
    vendor: Acme
    kind: github                # github | rss | html
    repo: acme/my-tool
    category: data              # must exist in settings.yaml
    tags: [orchestration]
    eol_product: none           # endoflife.date product id, or none if it has no entry
```

**`kind: github`** — reads GitHub Releases. Drafts, pre-releases and hotfixes are skipped.
Useful options: `tag_include` / `tag_exclude` (regexes — this is how one repo becomes two
sources, e.g. Airflow core vs. its Helm chart), `include_prerelease`, and
`fallback_to_tags` for repos that tag but never publish release objects.

**`kind: rss`** — any RSS/Atom changelog. `max_items` caps noisy vendor feeds,
`filter_any` / `exclude_any` are regexes over "title + categories" (that is how the
Azure feed is narrowed to the services we care about), and `title_from_body` derives a
real title for feeds that title every entry with its date (Gemini, Vertex AI).
`title_is_version` is for a feed whose titles are plain version numbers (PostgreSQL).

**`kind: html`** — last resort for vendors with no feed: parses a "heading per release"
changelog page. Mark these `fragile: true` so a layout change warns instead of failing.

Set `enabled: false` to mute a source without deleting its history.

---

## AI summaries

Off by default unless a key is present; the site degrades cleanly without one — it falls
back to keyword heuristics plus the "Breaking changes"/"Security" sections pulled straight
out of the notes.

```bash
export ANTHROPIC_API_KEY=sk-ant-...        # or: ant auth login
python -m freshener summarize
```

- Switch it on with `summaries.enabled: true` in `settings.yaml`. It is off at the moment.
- Model and language live in `settings.yaml` (`summaries.model`, `summaries.language: en|pl`).
- `summaries.max_per_run` (default 25) is a hard spend ceiling per run.
- Results are cached in `data/summaries/<id>.json` and committed, so a release is never
  summarised twice — the ongoing cost is only what is genuinely new (cents per month on Haiku).
- Malformed or truncated model output is discarded, never cached.

In CI, add `ANTHROPIC_API_KEY` to the repository secrets.

To authenticate locally: `ant auth login` — or set `ANTHROPIC_API_KEY`
(`ant` CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart).

### Claude on Microsoft Foundry

A Foundry key is not interchangeable with a first-party one — it is a different endpoint,
and `anthropic.Anthropic()` answers it with a 401. Set the pair instead and the Foundry
client is selected automatically:

```bash
export ANTHROPIC_FOUNDRY_API_KEY=...
export ANTHROPIC_FOUNDRY_RESOURCE=my-resource   # https://my-resource.services.ai.azure.com/anthropic/
```

In CI the same two names are repository secrets. `ANTHROPIC_API_KEY` is then not needed, and is
ignored if it is set.

`summaries.model` is sent exactly as written, and Foundry reads it as a **deployment name**, not
a model id. Foundry suggests the model id as the name when you deploy, so if you deploy Claude
Haiku 5.5 and keep the name `claude-haiku-5-5`, `settings.yaml` needs no change. With another
name, put that name in `summaries.model`. If the name matches no deployment, the run stops after
one request and the log says so.

This path is tested against a mocked endpoint only. It has not run against a real resource.

### The first run, and what it can cost

While summaries are off, new releases pile up. Once they are on, each run takes the newest
`summaries.max_per_run` (25); if more are waiting, they follow on later days. To go slower at
first:

1. Merge `summaries.enabled: true`.
2. **Actions → Refresh releases → Run workflow → `summary_limit: 2`**, and read the results.
3. Let the daily run do the rest, or lower `max_per_run` first.

The ceiling per run is `max_per_run` × (`max_input_chars` of notes + `max_output_tokens`). With
the current settings and Haiku 5.5 at $0.10 / $0.50 per million tokens, that is under $0.10
(counting three characters per token), and a typical run costs well below it. Three caveats:

- An answer cut off at `max_output_tokens` is billed, discarded and tried again the next day.
- A request that times out, is throttled or hits a server error is repeated up to twice.
- `summary_limit` takes the place of `max_per_run`, so a higher number raises the ceiling.

A budget alert on the Azure side is still worth having; this code cannot see the bill.

---

## E-mail digests

Recipients live in [`subscribers.yaml`](subscribers.yaml):

```yaml
subscribers:
  - email: me@example.com
    name: Marcin
    frequency: daily          # daily | weekly
    categories: [ai, data]    # or [all]
    min_risk: medium          # low | medium | high
  - email: platform-team@example.com
    frequency: weekly
    categories: [all]
```

**If the repository is public**, that file publishes the addresses. Set the repository secret
`DIGEST_SUBSCRIBERS` instead — when present it replaces the file. It takes either a plain list

```
me@example.com, platform-team@example.com
```

or the same YAML as above (with or without the `subscribers:` key) for per-recipient filters.

Preview without sending anything:

```bash
python -m freshener notify --frequency daily --dry-run
open .preview/email-daily-0.html
```

To actually send, set these repository secrets (Settings → Secrets → Actions):

| Secret | Example |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` (STARTTLS) or `465` (implicit TLS) |
| `SMTP_USER` | `bot@example.com` |
| `SMTP_PASSWORD` | an app password, not your account password |
| `MAIL_FROM` | `Releases <bot@example.com>` |
| `DIGEST_SUBSCRIBERS` | optional — recipients, keeping them out of a public repo |

With Gmail, `SMTP_PASSWORD` must be a 16-character [app password](https://myaccount.google.com/apppasswords)
(needs 2-step verification); the normal account password is rejected.

The daily digest only carries releases at or above `notify.daily_min_risk`; the weekly one
carries everything and runs on `notify.weekly_weekday` (0 = Monday). Nothing is sent while
`subscribers.yaml` is empty. Scheduled digests also stay off until the repository variable
`SCHEDULED_DIGESTS` is `true`.

Send one manually: **Actions → Refresh releases → Run workflow → `send_digest: daily`**.

---

## Sharing a single release

Every release gets its own page, for example
`https://kagamashi.github.io/release-radar/r/databricks-azure/2026-12-23-zerobus/`.

That page carries `og:title`, `og:description` and a generated `og:image`, so pasting the
link into Slack or Teams produces a proper preview card. Next to it, `release.md` is the
same content as plain markdown for tickets and PR descriptions.

---

## Layout

```
freshener/            pipeline package
  sources/            github.py · rss.py · html_changelog.py
  http_client.py      conditional GETs, shared with the MCP server
  models.py           ReleaseItem / Source
  store.py            merge, first_seen_at, retention, JSON output
  enrich.py           breaking / security / deprecation heuristics
  summarize.py        Claude Haiku summaries + on-disk cache
  render.py           Jinja2 → docs/
  ogimage.py          Open Graph PNGs
  notify.py           SMTP digests
  cli.py              python -m freshener …
release_radar_mcp/    MCP server package
  server.py           the MCPServer object and its three tools
  catalog.py          loads the catalogue from a checkout, resolves a name to one source
  remote.py           the same catalogue from the published site, for an installed server
  versions.py         version normalisation and comparison
  eol.py              endoflife.date client + day-long on-disk cache
  cli.py              release-radar-mcp … (stdio / streamable-http)
sources.yaml          the source catalogue
settings.yaml         site, retention, summary and digest settings
subscribers.yaml      digest recipients
templates/ assets/    page templates, CSS and JS (no npm, no build step)
data/summaries/       committed AI summary cache
state/                ETags, last run status, digest markers
docs/                 generated site (GitHub Pages serves this folder)
docs/DECISIONS.md     why things are the way they are, with sources
tests/                pytest, no network
```

The MCP server reads the pipeline's output rather than reimplementing it: it imports
`load_config`, `Store` and `retained_for` from `freshener` and adds nothing to the fetch
path. Adding a source to `sources.yaml` therefore adds it to the server too — at once in a
checkout, and after the next daily refresh for installed servers.

The wheel holds `release_radar_mcp` and the four `freshener` modules it shares, listed one by
one in `pyproject.toml`. If the server starts importing a fifth, add it there.

GitHub Pages is configured as **branch `main`, folder `/docs`**. `docs/.nojekyll` is
generated so Pages serves the files as-is.

---

## Operations

- **Schedule:** `.github/workflows/update.yaml` runs once a day at 05:23 UTC, with a
  `concurrency` group so it cannot race a manual run on the push. Scheduled digests also
  need the repository variable `SCHEDULED_DIGESTS` set to `true`.
- **Failing sources** never break a run: the site keeps serving the last known good data,
  the footer says which sources are stale, and the workflow opens (or comments on) an issue
  labelled `source-failure`.
- **Rate limits:** the workflow passes `GITHUB_TOKEN`, which raises the GitHub API limit
  from 60 to 5000 requests/hour. ETags mean an unchanged source costs a 304.
- **Retention** is set in `settings.yaml`: `docs/data/releases.json` holds 180 days
  (15 per source) and `docs/data/history.json` a year (40 per source). The three newest
  entries of every source are always kept, so a dormant tool still shows its current version.
- **Tests:** `uv run pytest -q` — no network, run on every PR against Python 3.11 to 3.13,
  alongside `ruff check` and a gitleaks scan of the full history. A second job builds the wheel,
  installs it into an empty environment on Linux, macOS and Windows and calls all three tools
  through a real MCP client: online, offline with a cache, and offline without one
  (`scripts/check_wheel.py`). That job does use the network.
- **Releasing the MCP server** is a workflow started by hand that publishes nothing by
  default: [docs/RELEASING.md](docs/RELEASING.md).
- **Secrets:** `pre-commit install` once per clone wires up gitleaks, ruff and the usual
  hygiene hooks. Configuration goes through `.env` (see `.env.example`), never the repo.
- **The build is reproducible on purpose.** Pages and data files are only rewritten when
  their content actually changes (timestamps are day-precision, the per-run check time
  lives in `docs/data/status.json`), so a run that finds nothing new produces an empty
  diff instead of committing several megabytes every day.

---

## Upgrading from 1.x

`docs/data/releases.json` from the old script is migrated automatically on first run: the
owner/repo rows are matched against `sources.yaml` and their dates converted from
`DD-MM-YYYY` to ISO-8601, so no tracked repository loses its history. The old `main.py`,
`docs/index.md`, `docs/_old.html` and the Jekyll `_config.yaml` are gone.

## License

MIT.
