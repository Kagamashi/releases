# Polars (Python) py-2.0.0

Polars Python 2.0.0 released: SQL window and Decimal semantics change, cut/qcut deprecated, OOC enabled by default

- Breaking: SQL window functions over grouped rows and QUALIFY evaluation order changed (#29746); SQL exact numeric literals now typed as Decimal and SQL % / DIV truncate (#29536); Parquet ENUM now read as pl.String (#29331)
- Deprecated: cut/qcut (#29329), no removal date given in the notes
- Enhancements: out-of-core (OOC) enabled by default with 80% of available RAM as threshold (#29741), default OOC disk budget 64 GB (#29734), new POLARS_OOMKILL_THRESHOLD_MB (#29735), unstable scan_lance (#29413), struct.eval (#29454)
- Many performance changes across streaming engine, joins, group-by, Parquet/IPC scans and Iceberg; no security fixes listed

## Breaking changes
- SQL window functions over grouped rows now run on aggregated rows and QUALIFY is evaluated before the projection (#29746)
- SQL exact numeric literals are typed as Decimal and SQL % / DIV truncate (#29536)
- Parquet ENUM type is read as pl.String (#29331)
- More map operations (#29296) — the notes do not detail the change
- Deprecate cut/qcut (#29329) is listed under breaking changes in the notes

Source: https://github.com/pola-rs/polars/releases/tag/py-2.0.0
Permalink: https://kagamashi.github.io/release-radar/r/polars/py-2.0.0/
