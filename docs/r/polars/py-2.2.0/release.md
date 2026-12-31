# Polars (Python) py-2.2.0

Python Polars 2.2.0: out-of-core joins, many SQL and Iceberg additions, breaking changes to str.find and SQL DELETE

- Highlight: out-of-core joins (#30679); many performance work items in joins, group-by, Parquet and cloud reads
- Breaking: Expr.str.find(_many) now returns char offsets; Expr.bin.find(_many) added; scalar function arguments required at plan time (#30914)
- Breaking: SQL DELETE now changes the registered table in a SQLContext (#30869)
- Large SQL expansion: Iceberg INSERT/UPDATE/DELETE/MERGE, COPY, query parameters, macros, PIVOT/UNPIVOT, LATERAL, many new functions
- Security: no CVEs or security fixes listed in the notes

## Breaking changes
- Expr.str.find(_many) now return char offsets (#31026), and Expr.bin.find(_many) was added in the same change
- Scalar function arguments are required at plan time (#30914)
- SQL DELETE now changes the registered table in a SQLContext (#30869)

Source: https://github.com/pola-rs/polars/releases/tag/py-2.2.0
Permalink: https://kagamashi.github.io/release-radar/r/polars/py-2.2.0/
