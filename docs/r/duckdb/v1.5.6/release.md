# DuckDB v1.5.6

DuckDB v1.5.6 bugfix release: optimizer, Parquet and timezone fixes; Julia client removed

- Bugfix release for issues found after v1.5.5, mostly in the optimizer (TopNWindowElimination, UNNEST and LIMIT pushdown), Parquet, ICU strptime and the WAL recovery path.
- Timezone database updated to 2026c and then 2026d.
- Julia client removed from this repository in favor of duckdb/DuckDB.jl.
- Extensions bumped, including httpfs, vortex, DuckLake, iceberg, delta, unity_catalog, lance, MySQL and ODBC scanners.
- C-API symbol versioning unified and v1 API stabilized; DuckDB 2.0 API spellings backported to 1.5.
- No security fixes or deprecations are listed in the notes.

## Breaking changes
- Julia client removed in favor of duckdb/DuckDB.jl (PR #24127). Julia users of this client need to migrate to the new package.

Source: https://github.com/duckdb/duckdb/releases/tag/v1.5.6
Permalink: https://kagamashi.github.io/release-radar/r/duckdb/v1.5.6/
