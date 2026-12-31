# Databricks Terraform Provider v1.147.1

Databricks Terraform Provider v1.147.1: fixes spurious drift in databricks_model_serving replica and workload_size attributes

- Patch release v1.147.1 of the Databricks Terraform Provider, published 2026-12-09.
- Single bug fix in databricks_model_serving: no more drift reported for min/max_replicas and min/max_provisioned_concurrency on the sizing unit the configuration does not set.
- Also removes drift for an unset workload_size on served models and entities without a name.
- No breaking changes, security fixes, or deprecations are listed in the notes.

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.147.1
Permalink: https://kagamashi.github.io/release-radar/r/databricks-terraform/v1.147.1/
