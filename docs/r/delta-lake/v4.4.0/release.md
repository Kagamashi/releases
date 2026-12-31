# Delta Lake v4.4.0

Delta Lake 4.4.0 released: Spark 4.2 support, UC Delta API integration, identity and generated columns

- Adds Apache Spark 4.2.0 support to Delta Spark, Delta Connect, and Delta Sharing; Spark 4.1.0 and 4.0.1 remain supported
- Kernel and experimental Flink connector can use the UC Delta API for catalog-managed tables
- Spark SQL CREATE TABLE accepts GENERATED ALWAYS/BY DEFAULT AS IDENTITY; Unity Catalog tables can define generated columns
- Kernel fixes concurrent-write conflict detection and partition output for column-mapped tables; Flink adds primary-key upserts

Source: https://github.com/delta-io/delta/releases/tag/v4.4.0
Permalink: https://kagamashi.github.io/release-radar/r/delta-lake/v4.4.0/
