# Delta Lake v4.5.0

Delta Lake 4.5.0: Spark 4.3.0 support, Spark 4.0 removed, native S3 conditional writes, Iceberg 1.12.0

- Adds Spark 4.3.0 support; Spark 4.0 support removed; artifacts without a Spark suffix now target Spark 4.3.0
- Native S3 conditional writes (put-if-absent) for multi-driver commits without DynamoDB, requires Hadoop 3.4.2+ with matching hadoop-aws; migrating existing S3 tables requires switching all writers together
- UniForm upgrades to Apache Iceberg 1.12.0; delta-iceberg_2.13 supports Spark 4.1 only; delta-hudi_2.13 not published
- Stricter checks now fail fast: invalid CHECK constraints, CDF reads across incompatible schema/partition changes, DROP COLUMNS on Liquid clustering struct; CHECK validation enforced by default
- Preview DynamoDB commit coordinator removed; CREATE OR REPLACE TABLE now preserves comments

## Breaking changes
- Spark 4.0 support removed and delta-hudi_2.13 not published in 4.5.0
- Artifacts without a Spark version suffix now default to Spark 4.3.0 (use _4.1 or _4.2 artifacts for older Spark 4.x)
- Requires Java 17+, Scala 2.13, and pyspark>=4.1.0,<=4.3.0
- Do not run native S3 conditional-write clients concurrently with DynamoDB-coordinated writers or older Delta/S3A single-driver writers against the same S3 table; follow migration guide and switch all writers together
- Preview DynamoDB commit coordinator removed; tables using it are no longer supported (standard delta-storage-s3-dynamodb writes unaffected)
- Invalid CHECK constraint expressions fail on CREATE TABLE, ALTER TABLE, and writes
- CREATE TABLE with explicit column list over existing Delta path fails if column order differs from the table
- DROP COLUMNS fails if a dropped struct contains a Liquid clustering column
- Internal In-Commit Timestamp enablement properties cannot be set manually
- Batch CDF reads fail if the version range crosses incompatible schema or partition changes (e.g. tightening to NOT NULL, changing partition columns)
- CREATE OR REPLACE TABLE keeps existing table and column comments unless new ones are specified (COMMENT '' clears)
- Delta Sharing CDF queries without explicit responseFormat always negotiate with the server; remove stale spark.sql.delta.sharing.enableAutoResolveForCdf and spark.sql.delta.sharing.cdfStreamingAutoResolveResponseFormat configs
- UniForm Iceberg snapshot IDs are generated independently and no longer match Delta table versions

Source: https://github.com/delta-io/delta/releases/tag/v4.5.0
Permalink: https://kagamashi.github.io/release-radar/r/delta-lake/v4.5.0/
