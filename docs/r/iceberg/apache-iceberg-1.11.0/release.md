# Apache Iceberg apache-iceberg-1.11.0

Apache Iceberg 1.11.0 released: Spark 4.0.1 and Flink 2.1.0 support, REST/refs features, and several deprecations

- Adds Flink 2.1.0 support (PR #13714) and Spark 3.5.7 upgrade (PR #14114); Spark bumped to 4.0.1 (PR #14019)
- Adds manifest list encryption (PR #7770) and a kms.endpoint AWS property (PR #14246)
- REST catalog: refs snapshot mode in reference IRC (PR #14060) and removal of deprecated RefreshingAuthManager (PR #14229)
- Spark: Trigger AvailableNow support in Structured Streaming (PR #13824); RewriteTablePath gains create_file_list option (PR #13837)
- Deprecations announced for write.metadata.path (PR #14212), Namespace Joiner/Splitter (PR #14274), Spark 3.4 support (PR #14099), and position delete files with row data (PR #14045)

## Breaking changes
- Removal of deprecated RefreshingAuthManager in REST/OAuth2 (PR #14229)
- Removal of deprecations for 1.11.0 across AWS, Core, Data, and Spark modules (PR #14059)

Source: https://github.com/apache/iceberg/releases/tag/apache-iceberg-1.11.0
Permalink: https://kagamashi.github.io/release-radar/r/iceberg/apache-iceberg-1.11.0/
