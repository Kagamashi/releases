# Databricks CLI v1.29.0

Databricks CLI v1.29.0: device code login, AI tools install changes, sandbox command removals, bundle engine fixes

- Adds `databricks auth login --use-device-code` for logging in from machines without a browser (headless servers, SSH sessions).
- Removes `databricks sandbox register` and `sandbox ssh-key`; `sandbox ssh` and `sandbox ssh-setup` replace them. Sandbox lifecycle commands now use the public Sandbox SDK, which changes native JSON output field names.
- Changes `--idle-timeout 0` on sandbox to disable auto-stop; use `--no-autostop=false` to reset to the 10-minute default.
- Changes AI tools auto-install behaviour: skill directories are no longer moved aside silently, Codex skills install into project scope, and `aitools` lookups no longer depend on the GitHub API.
- Bundles: deployment history is now recorded by default for enrolled workspaces (opt out with `experimental.deployment_history: false`), plus numerous direct-engine fixes and the new `genie_agents` resource.

## Breaking changes
- `databricks sandbox register` and `databricks sandbox ssh-key` are removed; use `sandbox ssh` or `sandbox ssh-setup`.
- Sandbox lifecycle commands use the public Sandbox SDK; native SDK JSON output requires scripts using previous field names to migrate.
- `--idle-timeout 0` on `databricks sandbox` now disables auto-stop (previously it did not); use `--no-autostop=false` to restore the 10-minute default.
- `databricks aitools` lookups of the latest skills release now read a version file on the skills host instead of the GitHub API; a `DATABRICKS_SKILLS_BASE_URL` mirror must serve `main/metaplugin/version.meta.json` and answer HEAD for each release's `manifest.json`.
- `databricks ssh connect` now fails if a reused secret scope is not Databricks-backed or its ACL grants access to principals other than the current user with MANAGE.
- Bundle deployments with the default deployment history enabled now record history for enrolled workspaces unless opted out with `experimental.deployment_history: false`.

Source: https://github.com/databricks/cli/releases/tag/v1.29.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-cli/v1.29.0/
