# Where this stands

Paused 2026-12-31, mid-project, deliberately — not blocked on anything. Picked up on
2027-01-01 for the end-of-life audit only; the refresh schedule is still off.

## Status

**Works, verified.** Release Radar is now also an MCP server. `release_radar_mcp/` exposes
`list_tools`, `get_latest_release` and `check_version` over the official MCP Python SDK
(`MCPServer` — *not* FastMCP, which is now a separate third-party project). stdio and
Streamable HTTP both exercised against a real client; `claude mcp add --scope project`
checked end to end, and the `.mcp.json` it writes is the same shape VS Code's current
portable format uses, so one command configures both.

The rename is fully repaired: no generated file still points at the old Pages URL
(`grep -rl "github.io/releases/" docs/ --exclude=DECISIONS.md` returns nothing), and 438
files carry the new one.
`SiteRenderer.build` now prunes release pages that have aged out of retention — without it
those keep dead absolute URLs forever, because the renderer never rewrites them.
The live site serves from the new address: the home page and a release permalink both answer
200, with canonical links on the new URL (checked over HTTP 2027-01-01).

Every source now states its endoflife.date product: 10 are mapped, 28 are marked
`eol_product: none` because no suitable entry exists, and a test fails if a new source
states neither.
`EolClient` is tested against a recorded response — TTL, 304, outage and cycle matching.
See `docs/DECISIONS.md` for the audit and for why `claude` and `openai-api-models` are not
mapped.

Tooling is one `pyproject.toml` + `uv.lock` with `pipeline` / `mcp` / `dev` extras,
`requires-python >=3.11`, CI on 3.12 and 3.13, ruff, and gitleaks in both pre-commit and CI.

**Green:** 141 tests (no network), `ruff check` and `pre-commit run --all-files`.

**Untested / unproven.**

- `checked_at` is the date of the newest release in the data, not the time of the last
  pipeline run, and `check_version` does not return it at all. While the schedule is off, a
  `latest` verdict can be stale without saying so.
- `--allow-live` / `RELEASE_RADAR_ALLOW_LIVE` is accepted but nothing reads it: the live
  GitHub fallback described in `docs/DECISIONS.md` does not exist.
- `update.yaml` is now **manual dispatch only** (paused). The twice-daily cron is commented
  out, so the site will go stale until it is switched back on.

## Next steps

1. **Make staleness visible.** Return the real time of the last run from `get_latest_release`
   and `check_version` (`docs/data/status.json` says when each source was last checked).
2. **Implement or remove `--allow-live`.** Today it promises something that does not happen.
3. **Re-enable the cron in `update.yaml`** when the project resumes.
4. **PyPI** (#3), which unblocks the registry listing (#5).

## Waiting for you

| Decision | Recommendation |
|---|---|
| **#3 — where an installed wheel gets its catalogue.** A PyPI install has no `sources.yaml` or `releases.json`. | Fetch from Pages with a cached conditional request; bundle a snapshot only as cold-start fallback. A pinned snapshot is stale the day it ships, and for a "what's the latest version" tool that is a wrong answer, not a degraded one. Full reasoning in the #3 comment. |
| **#7 — adopt `ruff format`?** It would rewrite 15 files of hand-formatted pipeline code. | Either adopt it in one isolated commit plus `.git-blame-ignore-revs`, or close it. Half-adopted is the only bad outcome. No urgency. |
| **#6 — employer domains in old commit metadata.** | Leave as decided. Rewriting means force-pushing a published repo, and GitHub keeps the objects reachable anyway, so it does not even fully work. |
| **Vendor changelogs can't be version-compared.** Six sources return `unknown`. | Don't strain `check_version`. If "am I on a deprecated model?" matters, add a fourth tool over the existing `model` / `deprecation` flags (#4). endoflife.date also has `claude` and `openai-api-models` products with per-model dates. |

## How to resume

Read in this order: `docs/DECISIONS.md` (why things are as they are, with sources),
this file, then `release_radar_mcp/server.py` — the three tool docstrings are the contract.
`catalog.py` holds the name-resolution tiers and `versions.py` the deliberate refusal to
compare what it cannot parse.

```bash
uv sync --all-extras
uv run pytest -q && uv run ruff check .
uv run mcp dev release_radar_mcp/server.py      # Inspector
claude mcp add --scope project release-radar -- uv run --directory "$PWD" release-radar-mcp
```

Open issues: #3 PyPI · #4 catalogue + EOL coverage · #5 MCP registry · #6 commit metadata ·
#7 ruff format.

**Model:** any current Claude. Steps 1–3 are routine; the #3 design work is worth Opus.
