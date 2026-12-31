# Delta Lake v4.3.1

Delta Lake 4.3.1: patch fixing OAuth key casing in REST Catalog, S3A fast listing via UC, and managed-table metadata leak

- Patch release on top of 4.3.0 for Delta Spark (Spark 4.1.0 and 4.0.1 builds, Scala 2.13)
- Fixes CaseInsensitiveStringMap lowercasing camelCase OAuth keys (e.g. oauth.clientId), which broke Delta REST Catalog authentication
- Enables delta.enabledFastS3AListFrom with OSS Unity Catalog (>=0.4.1) by unwrapping CredScopedFileSystem to reach S3AFileSystem
- Stops is_managed_location from being persisted into Delta Metadata.configuration at table creation
- Kernel, UniForm, Sharing and Flink have no changes; Flink connector is experimental

Source: https://github.com/delta-io/delta/releases/tag/v4.3.1
Permalink: https://kagamashi.github.io/release-radar/r/delta-lake/v4.3.1/
