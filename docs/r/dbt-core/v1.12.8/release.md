# dbt Core v1.12.8

dbt Core v1.12.8: JSON schema validation fixes for Databricks, BigQuery, Snowflake and other adapter configs

- Patch release dated 2026-12-02 with two fixes, both in JSON schema validation of config keys
- Recognizes Databricks merge_actions_explicit, row_filter, persist_constraints, environment_key and environment_dependencies configs (#16834, #16767)
- Recognizes BigQuery enable_change_history and Snowflake snapshot table_format and iceberg_version configs (#16767)
- Also recognizes function hooks and saved query export database configs (#16767)
- No breaking changes, security fixes, or deprecations listed

Source: https://github.com/dbt-labs/dbt/releases/tag/v1.12.8
Permalink: https://kagamashi.github.io/release-radar/r/dbt-core/v1.12.8/
