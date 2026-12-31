# Apache Iceberg apache-iceberg-1.10.2

Apache Iceberg 1.10.2: patch release fixing CVE-2025-67721 (aircompressor), Jackson GHSA-72hv-8253-57qq, and several Core/Spark/Flink fixes

- Security: fixes CVE-2025-67721 in io.airlift:aircompressor and bumps jackson from 2.19.2 to 2.21.2 to fix GHSA-72hv-8253-57qq
- Core: snapshot is now loaded after commit to prevent accidental cleanup of files; CREATE transactions no longer clean up on HTTP 503 failures
- Core/Spark: equality deletes schema ordering made deterministic; manifest merge row ID assignment fixed for EXISTING entries
- Flink: DynamicIceberg Sink operator UIDs made deterministic; flink-metrics-dropwizard LICENSE entries added
- Hive: trailing slash issue for database paths in HMS fixed; avro bumped from 1.12.0 to 1.12.1; remaining changes are LICENSE/NOTICE fixes across AWS, Azure, GCP, Spark, Flink and Open API runtime jar build

## Security
- CVE-2025-67721 fixed in io.airlift:aircompressor (PR #15829)
- GHSA-72hv-8253-57qq fixed by bumping com.fasterxml jackson from 2.19.2 to 2.21.2 (PR #15847)

Source: https://github.com/apache/iceberg/releases/tag/apache-iceberg-1.10.2
Permalink: https://kagamashi.github.io/release-radar/r/iceberg/apache-iceberg-1.10.2/
