# Databricks CLI v1.31.0

Databricks CLI v1.31.0: SSH tunnel key exchange restricted; stricter bundle validation

- SSH tunnel server from `databricks ssh connect` now negotiates only post-quantum hybrid key exchange or `ecdh-sha2-nistp384`; clients offering neither hybrid need `ecdh-sha2-nistp384`.
- Bundle validation now rejects app `config.env` entries with neither `value` nor `value_from`, and rejects `job_runs` `lifecycle.triggers.on_value_change` on a whole resource.
- `bundle validate`, `plan` and `deploy` now error on a job `table_update` trigger listing several tables without a condition.
- New `databricks sandbox create` flags `--cpu`, `--memory-mib` and `--persistence-enabled`; new `databricks air recap2026` command; HIGH and PREEMPTABLE GPU Pool priorities in `air run`.
- Go SDK updated to v0.209.0 and Go toolchain bumped to 1.27.5.

## Breaking changes
- SSH tunnel server started by `databricks ssh connect` negotiates only post-quantum hybrid key exchange or `ecdh-sha2-nistp384`; clients that offer none of the post-quantum hybrids must use `ecdh-sha2-nistp384`.
- `bundle validate` rejects app `config.env` entries that have neither `value` nor `value_from`.
- `bundle validate` rejects `job_runs` `lifecycle.triggers.on_value_change` set on a whole resource (`${resources.jobs.foo}`); previously this failed at plan time.
- `bundle validate`, `plan` and `deploy` error on a job `table_update` trigger listing several tables without a condition; previously this failed at job creation.

Source: https://github.com/databricks/cli/releases/tag/v1.31.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-cli/v1.31.0/
