# Delta Lake v3.3.3

Delta Lake 3.3.3: patch fixing log retention, Delta Sharing DV cache, Kernel Parquet config; delta-iceberg not published

- Spark: transaction log cleanup no longer deletes log files still needed for retained versions (time travel/CDF); tables with low commit rates may keep logs slightly past cutoff
- Delta Sharing: DV fileId→URL mappings no longer dropped on cache refresh; delta-sharing-client upgraded 1.2.2 → 1.2.8
- Spark: delta.randomizeFilePrefixes / delta.randomPrefixLength now honored on writes (opt-in); TRUNCATE TABLE fixed for Spark 3.5.6
- Kernel: Hadoop Configuration now passed to ParquetReader so custom filesystem/credential settings apply
- delta-iceberg is not published in 3.3.3; v3.3.2 delta-iceberg artifacts remain forward-compatible

Source: https://github.com/delta-io/delta/releases/tag/v3.3.3
Permalink: https://kagamashi.github.io/release-radar/r/delta-lake/v3.3.3/
