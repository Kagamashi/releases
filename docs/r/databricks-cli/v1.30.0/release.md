# Databricks CLI v1.30.0

Databricks CLI v1.30.0: AI tools auto-update on first run, stricter api --json, bundle fixes

- AI tools installed by an earlier CLI are now updated automatically on the first run of each new CLI version; disable with `databricks aitools auto-install disable` or `DATABRICKS_AITOOLS_AUTO_INSTALL=false`.
- `databricks api` now rejects array and object fields in `--json` on GET, HEAD and DELETE, and only sends `Content-Type: application/json` with a request body.
- `bundle validate --strict` now fails on duplicate YAML keys, which will become a hard error in a future release.
- `databricks sync` and bundle file sync warn instead of reporting a remote directory as deleted when it holds untracked files.
- Bundle fixes include `bundle run --restart` validating arguments before cancelling runs, and file sync no longer overwriting lock and state files when `workspace.state_path` is under `workspace.file_path`.

## Breaking changes
- Respecting `CODEX_HOME` and `COPILOT_HOME` when installing skill files: existing links in the default home may need cleanup after switching homes.
- `databricks api`: `--json` on GET, HEAD and DELETE is added to the existing query string and rejects array and object fields; scripts relying on the previous behaviour may fail.
- Automatic update of previously installed Databricks AI tools on the first run of CLI 1.30.0 and newer is on by default, a changed default that runs without an explicit install command.

Source: https://github.com/databricks/cli/releases/tag/v1.30.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-cli/v1.30.0/
