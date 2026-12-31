# Dagster 1.13.35

Dagster 1.13.35 / 0.29.35: GraphQL partition cap, Redis 7 default in Helm, dbt/dlt/Fivetran fixes

- GraphQL latestMaterializationByPartition now errors above 10,000 total partitions per request; over-limit requests return HTTP 400 instead of 500. Limit is configurable via DAGSTER_LATEST_MATERIALIZATION_BY_PARTITION_MAX_PARTITIONS on self-hosted.
- Helm: default redis image for redis.internal: true is now bitnamilegacy/redis:7.4.3 (was 6.0.16). Upgrading rewrites saved Redis data in Redis 7 format, so rolling back the chart requires deleting the Redis PVC first.
- Dagster Plus: Microsoft Teams and webhook alert destinations no longer follow HTTP redirects; a redirect is reported as a failed delivery.
- dagster-looker now requires python-liquid<3 to fix an import error; dagster-dbt, dagster-dlt and dagster-fivetran received several bugfixes.
- dg api default timeout raised from 5 to 60 seconds; declarative automation and Runs page UI changes added.

## Breaking changes
- AssetNode.latestMaterializationByPartition (GraphQL) returns an error when a request loads more than 10,000 partitions across all assets, including when partitions is omitted; callers must batch partitions across requests.
- Over-limit requests to latestMaterializationByPartition or assetNodesConnection now return HTTP 400 rather than 500; clients that handle 500 specifically need updating.
- Helm default Redis image (redis.internal: true) changed to bitnamilegacy/redis:7.4.3 from 6.0.16; saved data is rewritten in Redis 7 format and a helm rollback to an older chart cannot load it without deleting the Redis PVC.
- Microsoft Teams and webhook alert destinations no longer follow HTTP redirects; endpoints that rely on redirects will now show failed deliveries.
- dagster-looker now requires python-liquid<3; environments resolving python-liquid 3 must pin or downgrade it.

Source: https://github.com/dagster-io/dagster/releases/tag/1.13.35
Permalink: https://kagamashi.github.io/release-radar/r/dagster/1.13.35/
