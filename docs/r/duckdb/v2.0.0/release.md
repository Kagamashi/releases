# DuckDB v2.0.0

DuckDB v2.0.0 "Cyanoptera" released: delim joins become CTEs by default, implicit identifier string conversion deprecated

- Major version bump to v2.0.0 ("Cyanoptera"), published 2026-10-21.
- Delim joins are now rewritten as CTEs by default (Step 6 of the CTE rewrite work), a changed default that can change query plans.
- Implicit conversion of identifier strings to table-function arguments is deprecated; the notes give no removal date.
- Aggregate state export extended to lists, sort keys, quantile/median/mad, string_agg, approx_top_k and approx_quantile; ordered aggregates reworked on the list infrastructure.
- Async Parquet writes and local-file async I/O added, plus Variant shredding and iterator work, a Spark dialect compatibility setting, and nested schema creation (WIP).

## Breaking changes
- Delim joins are now implemented as CTEs by default ("Step 6: Flip the switch and have delim join as CTEs by default"); plans and possibly results of joins that previously used delim joins may change.
- Regex operators were changed to match PostgreSQL behaviour ("Make regex operators match PostgreSQL behaviour"); queries relying on previous regex semantics may return different results.
- regexp_replace now raises an error on invalid replacement strings ("raise error on invalid regexp_replace replacement strings"); queries that previously passed silently may now fail.

Source: https://github.com/duckdb/duckdb/releases/tag/v2.0.0
Permalink: https://kagamashi.github.io/release-radar/r/duckdb/v2.0.0/
