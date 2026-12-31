# Dagster 1.13.32

Dagster 1.13.32 (core) / 0.29.32 (libraries): SSH host key verification now on by default, plus dbt and Helm changes

- dagster-ssh: SSHResource and ssh_resource now verify host keys by default (no_host_key_check defaults to False); dagster-ssh requires paramiko 2.12+
- DuckDB, Snowflake and BigQuery I/O managers now validate SQL identifiers and reject aliases, expressions and Snowflake semi-structured paths in columns
- dagster-dbt gains dbt_executable setting, Python 3.14 support, and Fusion beta; GitPython dependency removed (git CLI now required for remote projects)
- Helm chart default images changed (postgres:14.25, busybox:1.37.0); bundled PostgreSQL may need text index reindexing due to collation mismatch
- Fivetran: deprecation warning when disable_schedule_on_trigger is unset; default will change from True to False

## Breaking changes
- [dagster-ssh] SSHResource and ssh_resource default no_host_key_check changed from True to False; hosts must be in known_hosts (or new known_hosts_file) or connections fail. Set no_host_key_check=True to restore previous behavior. get_tunnel also verifies host keys.
- [dagster-ssh] dagster-ssh now requires paramiko 2.12 or later.
- [dagster-dbt] @dbt_assets raises DagsterInvalidDefinitionError at definition time when distinct dbt tests map to the same asset check; give each colliding test a unique name.
- [dagster-dbt] @dbt_assets and DbtProjectComponent raise DagsterInvalidDefinitionError when the translator returns more than one distinct partitions definition.
- [dagster-dbt] With dbt Fusion, @dbt_assets raises an error when selector is combined with select or exclude.
- [dagster-dbt] With dbt Fusion, a failing dbt list during @dbt_assets selection evaluation now raises instead of loading with no assets.
- [dagster-dbt] dagster-dbt no longer depends on GitPython; remote dbt projects are shallow-cloned with the git CLI, which must be on PATH. Default clone timeout is 30 minutes, configurable via DAGSTER_DBT_GIT_CLONE_TIMEOUT_SECONDS.
- [dagster-dbt] dagster-dbt now depends on sqlglot[c]>=29 instead of sqlglot[rs].
- [dagster-dbt] DbtCliResource now honors DBT_PROFILE and DBT_TARGET environment variables when building the adapter for metadata fetches; explicit profile and target config still takes precedence.
- [dagster-sling] fetch_row_count() skips the row count with a warning when the table name is not a plain or backtick-quoted identifier.
- [dagster-ssh] SSHResource without username connects as the current OS user; without password, key_file or key_string it uses IdentityFile from ~/.ssh/config. Both previously raised DagsterInvalidInvocationError.
- [DuckDB, Snowflake, BigQuery I/O managers; BigQuery and Snowflake fetch_last_updated_timestamps; Snowflake dbt project component] Schema, table, database and column names are validated and raise DagsterInvariantViolationError if not plain or dialect-quoted identifiers. columns entries that are aliases (a AS b), expressions (count(*)), Snowflake semi-structured paths (v:path) or dotted names on Snowflake are no longer accepted. Outputs with a columns key in definition metadata are checked before writing.
- [helm] User code deployments now apply grpc, httpGet and tcpSocket handlers on readinessProbe, livenessProbe and startupProbe instead of replacing them with the default exec probe.
- [helm] Default PostgreSQL image is now postgres:14.25 and busybox is now busybox:1.37.0; chart no longer uses bitnami/minideb. An existing bundled PostgreSQL may report a collation version mismatch; reindex text indexes on persisted databases.

Source: https://github.com/dagster-io/dagster/releases/tag/1.13.32
Permalink: https://kagamashi.github.io/release-radar/r/dagster/1.13.32/
