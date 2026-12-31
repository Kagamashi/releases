# Where this stands

Paused 2026-12-31, mid-project, deliberately — not blocked on anything.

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

Tooling is one `pyproject.toml` + `uv.lock` with `pipeline` / `mcp` / `dev` extras,
`requires-python >=3.11`, CI on 3.12 and 3.13, ruff, and gitleaks in both pre-commit and CI.

**Green:** 119 tests (no network), `ruff check`, `pre-commit run --all-files`, gitleaks over
all 1290 commits, CI on both Python versions, and a full `update.yaml` dispatch.

**Untested / unproven.**

- `eol_product` is verified for `terraform` and `kubernetes` only. The other 35 sources rely
  on an automatic endoflife.date alias lookup that nobody has checked — a wrong product id
  yields a confidently wrong EOL verdict, which is the worst failure mode this server has.
- No test covers a real endoflife.date response; `EolClient` is stubbed in tests and was
  only ever exercised by hand.
- The Pages site has not been seen live on the new URL — verified against a local server.
- `update.yaml` is now **manual dispatch only** (paused). The twice-daily cron is commented
  out, so the site will go stale until it is switched back on.

## Next steps

1. **Merge, then load the live site** and click one release permalink. Five minutes, and it
   is the only check that has not been done against the real host.
2. **Audit `eol_product` across all 37 sources** (#4) against
   `GET https://endoflife.date/api/v1/products/`. Set it explicitly where the lookup guesses
   wrong, and record which sources genuinely have no entry so `null` is a known fact.
3. **Add one `EolClient` test against a recorded response** — the cache TTL, the 304 path and
   `_match_cycle`'s prefix logic are all untested against real JSON.
4. **Re-enable the cron in `update.yaml`** when the project resumes.
5. **PyPI** (#3), which unblocks the registry listing (#5).

## Waiting for you

| Decision | Recommendation |
|---|---|
| **#3 — where an installed wheel gets its catalogue.** A PyPI install has no `sources.yaml` or `releases.json`. | Fetch from Pages with a cached conditional request; bundle a snapshot only as cold-start fallback. A pinned snapshot is stale the day it ships, and for a "what's the latest version" tool that is a wrong answer, not a degraded one. Full reasoning in the #3 comment. |
| **#7 — adopt `ruff format`?** It would rewrite 15 files of hand-formatted pipeline code. | Either adopt it in one isolated commit plus `.git-blame-ignore-revs`, or close it. Half-adopted is the only bad outcome. No urgency. |
| **#6 — employer domains in old commit metadata.** | Leave as decided. Rewriting means force-pushing a published repo, and GitHub keeps the objects reachable anyway, so it does not even fully work. |
| **Vendor changelogs can't be version-compared.** Six sources return `unknown`. | Don't strain `check_version`. If "am I on a deprecated model?" matters, add a fourth tool over the existing `model` / `deprecation` flags (#4). |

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

**Model:** any current Claude. Steps 1 and 4 above are routine. Step 2 is wide but shallow —
37 lookups against one API — and suits a cheaper model; step 3 and the #3 design work are
worth Opus.
