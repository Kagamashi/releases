# DuckDB v1.5.5

DuckDB v1.5.5 bugfix release: out-of-bounds read fixes, dependency tracking, ALTER/INSERT crash fix

- Bugfix release for issues found after v1.5.4; no breaking changes or deprecations listed in the notes.
- Multiple out-of-bounds read fixes (JSON path ReadKey, string to struct cast, dictionary string decompression, empty byte array decimals, ALP/ALP_RD exception positions) backported to v1.5.
- Fixes a deadlock in TemporaryMemoryManager and a segfault in external hash aggregate when radix bits grow after going external.
- Fixes DROP COLUMN metadata bookkeeping, concurrent ALTER and INSERT crash, and ALTER dependency preservation in DependencyManager.
- Bumps extensions and dependencies including Postgres, MySQL, SQLite, httpfs, iceberg, DuckLake, and unity catalog.

## Security
- Out-of-bounds read fixes backported from #23100 (PR #23197), plus separate out-of-bounds read fixes in json path ReadKey lookahead, string to struct cast, dictionary string decompression, and empty byte array decimals. The notes list no CVE identifiers.

Source: https://github.com/duckdb/duckdb/releases/tag/v1.5.5
Permalink: https://kagamashi.github.io/release-radar/r/duckdb/v1.5.5/
