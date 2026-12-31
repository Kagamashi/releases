# Apache Iceberg apache-iceberg-1.12.0

Apache Iceberg 1.12.0 removes Spark 3.4 support and deprecated partition stats read code

- Spark 3.4 support is removed (#14122), so Spark 3.4 jobs will not run on this release.
- Core/ORC removes the deprecated partition stats read functionality (#14998).
- Spark deprecates SparkFilters in favor of SparkV2Filters (#16616); no removal date is given in the notes.
- Adds content stats to the spec (#14234), v4 relative-path utilities (#16174), and the REST unregister table endpoint (#16400).
- Flink fixes DynamicCommitter duplicate commits on jobId change (#16011) and Kafka Connect now surfaces commit failures (#16237).

## Breaking changes
- Spark: Removed Spark 3.4 support (#14122).
- Core, Orc: Removed deprecated partition stats read functionality (#14998).
- Core: Disallowed setting the main branch ref to a tag (#16753).

## Security
- Build: Netty pinned to 4.2.15.Final for Trivy fixes (#16749); the notes do not list CVE IDs.

Source: https://github.com/apache/iceberg/releases/tag/apache-iceberg-1.12.0
Permalink: https://kagamashi.github.io/release-radar/r/iceberg/apache-iceberg-1.12.0/
