# Polars (Python) py-2.1.0

Polars Python 2.1.0: breaking mixed string/numeric arithmetic change, many performance and SQL/Iceberg enhancements

- Breaking: mixed string <=> numeric arithmetic is now disallowed in eager mode (#30071)
- Breaking-adjacent: String operands in eager Series true division now raise (#30021), and Python 3.10 support is dropped (#29888)
- Large batch of performance work: out-of-core/spill memory handling, Parquet decoding, joins, and sorts
- New SQL features: CREATE TABLE, recursive CTEs, CURRENT_DATE/TIME/TIMESTAMP, ASOF join, read_csv/read_parquet/read_ipc/read_ndjson table functions
- Iceberg additions: sink_iceberg overwrite_filter and create_if_not_exists, pl.delete_iceberg, register_catalog for SQLContext; also encrypted Parquet read/write

## Breaking changes
- Disallow mixed string <=> numeric arithmetic in eager (#30071)
- Raise on String operands in eager Series true division (#30021)
- Drop support for Python 3.10; tests run on Python 3.15 (#29888)

Source: https://github.com/pola-rs/polars/releases/tag/py-2.1.0
Permalink: https://kagamashi.github.io/release-radar/r/polars/py-2.1.0/
