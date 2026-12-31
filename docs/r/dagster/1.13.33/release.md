# Dagster 1.13.33

Dagster 1.13.33 (core) / 0.29.33 (libraries): performance, dbt and Fivetran fixes, no breaking changes

- Asset backfill ticks and run submission make fewer database queries per run; runs are no longer reloaded from the DB after most status changes
- New `priorityClassName` support for Deployments in the Dagster Helm chart
- dagster-dbt: `build_dbt_asset_selection` and `build_schedule_from_dbt_selection` raise a descriptive error instead of `StopIteration` when a `@dbt_assets` selection matches no nodes
- dagster-fivetran: fixed `UnboundLocalError` on connection-error retry exhaustion; 4xx non-retryable responses are no longer retried; `Retry-After` honored on 429
- Dagster Plus UI: idle tabs poll code location status every 30s instead of 5s; fixed cached asset records being shared between deployments

Source: https://github.com/dagster-io/dagster/releases/tag/1.13.33
Permalink: https://kagamashi.github.io/release-radar/r/dagster/1.13.33/
