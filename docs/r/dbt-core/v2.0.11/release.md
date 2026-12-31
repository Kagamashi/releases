# dbt Core v2.0.11

dbt Core v2.0.11: --state-mode rename, env var renames, BigQuery reservations, Databricks credential redaction fix

- Adds BigQuery query reservation config at model and connection levels, plus Lake Compute support for Databricks Unity Catalog tables
- Renames --run-cache-mode to --state-mode; the old flag remains as a deprecated alias that warns
- Renames DBT_AI_PROVIDER to DBT_ENGINE_AI_PROVIDER and the info-schema env vars to DBT_ENGINE_ prefixed names, so existing env var settings need updating
- Hardens Databricks logged-SQL credential redaction (security fix; the notes are truncated and give no detail)
- Changes behavior in several places: flags: in installed packages' dbt_project.yml is now ignored, and Snowflake seeds now honor the transient config

## Breaking changes
- DBT_AI_PROVIDER is replaced by DBT_ENGINE_AI_PROVIDER
- DBT_GENERATE_INFO_SCHEMA and DBT_INFO_SCHEMA_DIR are renamed to DBT_ENGINE_GENERATE_INFO_SCHEMA and DBT_ENGINE_INFO_SCHEMA_DIR
- flags: in installed packages' dbt_project.yml is ignored; project flags only apply from the root project
- Snowflake seeds now honor the transient config instead of silently creating a permanent table
- BigQuery Iceberg tables using lakehouse_catalog no longer emit the 'with connection' clause when use_catalogs_v2 is at its default
- Adapter-specific config keys set on unsupported resource types emit a DeprecatedConfigKey warning; in dbt_project.yml such keys are dropped

## Security
- Harden Databricks logged-SQL credential redaction (notes are truncated; no further detail given)

Source: https://github.com/dbt-labs/dbt/releases/tag/v2.0.11
Permalink: https://kagamashi.github.io/release-radar/r/dbt-core/v2.0.11/
