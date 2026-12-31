# DuckDB v2.0.1

DuckDB v2.0.1 bugfix release: fixes across casts, Parquet, joins, extensions and CI

- Patch release on the v2.0 line fixing issues found after v2.0.0; no breaking changes or security fixes are listed in the notes.
- Parquet writer keeps column min/max in RETURN_STATS for row groups holding only NULLs, and adds a parquet_can_have_nan setting as the default for the can_have_nan option.
- Adds casts from TIMESTAMPTZ_NS to TIMESTAMP and fixes ANY/ALL comparisons against ARRAY(SELECT ...) and appends of oversized chunks that need a cast.
- Extension and dependency bumps include aws, azure, glue, iceberg, avro, vortex, httpfs (S3 throttling and per-file credentials), ducklake, Postgres/MySQL/SQLite, and the default extension list now includes glue and legacy_parser.
- Secrets now redact refresh_info in safe mode, and CREATE EXTENSION REPOSITORY <host> is introduced; a revert of refusing CREATE SECRET when enable_external_access is false is also included.

Source: https://github.com/duckdb/duckdb/releases/tag/v2.0.1
Permalink: https://kagamashi.github.io/release-radar/r/duckdb/v2.0.1/
