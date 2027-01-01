# Where this stands

2027-01-01. The MCP server can be installed from this repository with one command, and everything
for PyPI and the MCP registry is ready except the steps only the owner can do.

## Works, verified

- **Installed server:** `uvx --from git+https://github.com/Kagamashi/release-radar release-radar-mcp`
  reads the catalogue from GitHub Pages and keeps it in a cache on disk. Without a network it
  uses the cache, and without a cache a bundled snapshot. A clone works from its own files.
- **CI** installs the built wheel in an empty environment on Linux, macOS and Windows and calls all
  three tools through a real MCP client: online, offline with a cache, offline without one.
- **Answers:** "latest" is the highest stable version, not the newest date. When a release has no
  notes, `check_version` says so instead of calling it harmless.
- **Catalogue:** 46 sources, one of them switched off. All the others were fetched for real. 17 have
  an endoflife.date product, 29 are `none`.
- **Site:** the daily refresh is scheduled for 05:23 UTC. A run by hand on 2027-01-01 brought in the eight
  new sources without a failure.
- **Release workflow:** a rehearsal on `main` passed. It publishes nothing.

## Untested

- **Publishing.** The upload to PyPI and the registry entry have never run. `server.json` passes
  the registry's own validator, offline.
- **AI summaries on Azure.** The real SDK client was tested against a mocked endpoint only.
- **The new daily schedule.** It has not fired yet; since the pause only runs by hand have been
  seen. The old schedule worked, but GitHub started its last runs about seven hours late.

## Walls: what only you can do

Both are parked until after 11 January 2027. Nothing is half done, so nothing breaks by waiting.

1. **PyPI** (#3). Follow [docs/RELEASING.md](docs/RELEASING.md):
   1. Done on 2027-01-01: the GitHub environment `pypi`, with the owner as reviewer and only `main`
      allowed.
   2. On <https://pypi.org/manage/account/publishing/>, add a pending publisher: project
      `release-radar-mcp`, owner `Kagamashi`, repository `release-radar`, workflow `release.yaml`,
      environment `pypi`.
   3. Run **Release the MCP server** on `main`, version `2.0.0`, with the target `PyPI and the MCP
      registry`, and approve it.
2. **MCP registry** (#5). No setup of its own; the same run does it after PyPI.
3. **AI summaries**, after 11 January. Details and costs are in the README, "AI summaries".
   1. Deploy Claude Haiku 5.5 in Foundry. Keep the name `claude-haiku-5-5`, or put your name in
      `summaries.model` in `settings.yaml`. Set a budget alert.
   2. Add the repository secrets `ANTHROPIC_FOUNDRY_API_KEY` and `ANTHROPIC_FOUNDRY_RESOURCE` (the
      resource name, not the URL). Leave `ANTHROPIC_API_KEY` unset.
   3. Merge `summaries.enabled: true`, then run **Refresh releases** with `summary_limit: 2` and read
      the results. Expect up to about 80 waiting by then. Each run takes 25 at most, for under $0.10.

Scheduled e-mail digests are still off. If you send one in the first days after the new sources
arrive, it will announce some 40 to 60 of their older releases as new.

## First step next session

Not before 11 January, unless the daily refresh fails. If the release is out: change the quickstart in `README.md` to `uvx release-radar-mcp`, and close #3
and #5. If not: start with wall 1. Either way, check that a scheduled **Refresh releases** run is
there and green.

`docs/DECISIONS.md` says why things are as they are. To check a change:

```bash
uv sync --all-groups
uv run pytest -q && uv run ruff check . && uv run python -m freshener check
```
