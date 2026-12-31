# Apache Airflow 3.3.0

Apache Airflow 3.3.0 adds asset partitioning, task state store, and pluggable retry policies

- Asset partitioning expands: RollupMapper, FanOutMapper, FixedKeyMapper with SegmentWindow, wait_policy, and a new [scheduler] partition_mapper_max_downstream_keys cap
- Task and asset state store (AIP-103) via task_state_store and asset_state_store accessors, backed by the metadata DB or a custom [workers] state_store_backend
- Pluggable retry policies (AIP-105) alongside the fixed retries count
- Experimental Coordinator layer (AIP-108) with Java and Go task SDKs, marked as subject to change
- Breaking for API clients: provider example Dags now live in per-provider bundles, so bundle_name filters on 'dags-folder' must change; OpenTelemetry timer metrics switch from Gauge to Histogram

## Breaking changes
- Provider-shipped example Dags are registered as per-provider bundles named apache-airflow-providers-<distribution>-example-dags (or <distribution>-example-dags for third-party providers). REST API clients that filtered bundle_name by 'dags-folder' for these Dags must update (#66161)
- OpenTelemetry timer and timing metrics are now recorded as Histograms instead of Gauges (#64207)

Source: https://github.com/apache/airflow/releases/tag/3.3.0
Permalink: https://kagamashi.github.io/release-radar/r/airflow/3.3.0/
