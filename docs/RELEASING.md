# Releasing the MCP server

Nothing here happens on its own. The site refresh does not need a release; release when the
server's code changes.

## Once: tell PyPI to trust this repository

**First**, create the environment on GitHub, under Settings → Environments → New environment:

- Name: `pypi`
- Required reviewers: yourself. Every upload then waits for your click.
- Deployment branches and tags: selected branches, `main`.

Do not skip this. PyPI checks the repository, the workflow file and the environment name, but not
the branch. Without these two rules a changed copy of the workflow on any branch could publish,
and nothing would wait for your approval.

**Then** sign in to <https://pypi.org>, open <https://pypi.org/manage/account/publishing/>, and
under "Add a new pending publisher" choose GitHub and enter exactly:

| Field | Value |
|---|---|
| PyPI Project Name | `release-radar-mcp` |
| Owner | `Kagamashi` |
| Repository name | `release-radar` |
| Workflow name | `release.yaml` |
| Environment name | `pypi` |

The project does not have to exist; the first upload creates it. A pending publisher does not
reserve the name, so do this shortly before the first release.

The [MCP registry](https://registry.modelcontextprotocol.io) needs no setup. It accepts the
GitHub identity of the workflow run, which covers every name under `io.github.Kagamashi/`.

## Every release

1. Raise the version in `release_radar_mcp/__init__.py` and twice in `server.json`, and merge
   it to `main`. A test fails if they differ. The first release can go out as it is, `2.0.0`.
   PyPI accepts each version only once.
2. Actions → **Release the MCP server** → Run workflow, on `main`, with that version and the
   target `nothing (rehearsal)`. This runs the tests, builds the package and calls the three
   tools through a real MCP client.
3. Run it again with the target `PyPI and the MCP registry`, and approve the deployment.
4. Check it: `uvx release-radar-mcp@latest --version`, and
   <https://registry.modelcontextprotocol.io/v0/servers?search=io.github.Kagamashi>.
5. After the first release, change the quickstart in `README.md` to `uvx release-radar-mcp`.

If PyPI worked and the registry did not, use "Re-run failed jobs", or start a new run with the
target `the MCP registry only`. That target does not ask for approval: it publishes at once.

If the `pypi` job fails, correct the cause and use "Re-run failed jobs" on that same run. A new
run stops early if one of the two files has already arrived.

If an upload was a mistake, yank the version on PyPI and release a higher one. A file cannot be
replaced. The registry does not notice a yank. Hide the entry there with
`mcp-publisher login github` and then `mcp-publisher status --status deleted --message "…"
io.github.Kagamashi/release-radar <version>`.
