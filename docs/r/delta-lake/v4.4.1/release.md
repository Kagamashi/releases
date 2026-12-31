# Delta Lake v4.4.1

Delta Lake 4.4.1: catalog-managed table maintenance guards and S3A fast-listing snapshot fix

- Patch release on top of Delta Lake 4.4.0, built for Apache Spark 4.2.0, 4.1.0 and 4.0.1 (Scala 2.13)
- Catalog-managed tables now reject metadata cleanup, column-mapping removal and manual symlink manifest generation before changing the table
- Automatic log cleanup, auto compaction and automatic symlink manifest generation are skipped on catalog-managed tables so the original write can complete
- S3A Fast List no longer surfaces files from _delta_log/_staged_commits unless the commit coordinator has ratified them
- Delta Kernel, UniForm, Sharing and Flink have no source changes in this release

## Breaking changes
- Catalog-managed tables now reject metadata cleanup, column-mapping removal and manual symlink-format manifest generation, in addition to the direct data cleanup, data reorganization and transaction-log cleanup that were already blocked. Jobs that run these operations on such tables will fail.

Source: https://github.com/delta-io/delta/releases/tag/v4.4.1
Permalink: https://kagamashi.github.io/release-radar/r/delta-lake/v4.4.1/
