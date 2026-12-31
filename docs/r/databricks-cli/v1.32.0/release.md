# Databricks CLI v1.32.0

Databricks CLI v1.32.0: stricter bundle keys and plan output, dependency vulnerability bumps

- Bundle resource keys containing `*` are now rejected; `bundle destroy`, `bundle deployment unbind` and `bundle summary` only warn.
- `bundle plan -o json` reports `update` instead of `resize` and `update_id`, and `bundle deploy --plan` rejects plans saved by earlier CLI versions.
- JSON input such as `--json` and `variable-overrides.json` now fails on content after a stray closing `}` or `]`.
- Python resources send empty lifetime-window objects as `{}`, so a materialization set deployed earlier may be recreated on the next deploy.
- Dependencies with known vulnerabilities were bumped (#9016); no CVE IDs are listed in the notes.

## Breaking changes
- Resource keys containing `*` are rejected; such resources cannot be referenced or have permissions. Renaming a deployed resource recreates it; to keep it, unbind, rename the key, and bind it again.
- `bundle deploy --plan` rejects plans saved by an earlier CLI version.
- `bundle plan -o json` reports `update` instead of `resize` and `update_id`, with `"changes_id": true` marking ID changes.
- `--json` and other JSON input now reject content after a stray closing `}` or `]` instead of silently dropping it.
- Python resources now send empty `StreamingMode()`, `TableTrigger()`, `ExternalTrigger()`, `RollingWindow()` and `SawtoothWindow()` as `{}`. A materialization set deployed from `StreamingMode()` by an earlier version was created without it, so the next deploy asks to recreate the whole set.
- `bundle validate` rejects a `thumbnail` key on an app; use `thumbnail_path` instead.
- `databricks auth token` reports an error when `DATABRICKS_CONFIG_PROFILE` names a profile for a different host or account than the one given, instead of returning that profile's token.

## Security
- Bump dependencies with known vulnerabilities (#9016). The notes list no CVE IDs.

Source: https://github.com/databricks/cli/releases/tag/v1.32.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-cli/v1.32.0/
