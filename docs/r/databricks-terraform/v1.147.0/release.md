# Databricks Terraform Provider v1.147.0

Databricks Terraform Provider v1.147.0: new scopes on tokens, GCP NCC PF rule opt-in, secret storage on schema, bug fixes

- Adds scopes, effective_scopes, disable_autoscoping to databricks_token and databricks_obo_token; provider replaces a token when workspace-reported scopes change outside Terraform
- Adds secret_storage to databricks_schema (managed or external)
- databricks_mws_ncc_private_endpoint_rule gains GCP support in the opt-in Plugin Framework implementation via DATABRICKS_TF_ENABLED_PF_RESOURCES; default SDKv2 unchanged
- databricks_permissions gains serverless_compute_id, default_serverless_compute, compute_policy_id, default_compute_policy
- Bug fixes in databricks_sql_table column quoting and plan error messages, databricks_global_init_script updates with enabled=false or position=0, and exporter error handling

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.147.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-terraform/v1.147.0/
