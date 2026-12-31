# Databricks Terraform Provider v1.148.0

Databricks Terraform Provider v1.148.0: breaking change to databricks_custom_app_integration principal_id, plus EMAIL recipients, zero-ops resources and bug fixes

- databricks_custom_app_integration.principal_id is now computed-only; HCL assignments must be removed or plans fail
- New databricks_recipient authentication_type = "EMAIL" support, requiring the OpenSharing By Email preview
- New resources/data sources: databricks_zero_ops_agent and databricks_zero_ops_agent_notification_subscription; data source databricks_lakewatch_content_library_rule
- Bug fixes cover databricks_alert thresholds and notify_on_ok, cluster library reinstall on read, external location file events, and exporter gaps for Postgres and secrets

## Breaking changes
- databricks_custom_app_integration: principal_id is now computed-only and can no longer be set in HCL; configurations that assign it must remove the assignment (v1.147.1 accepted it but never sent it to the API)

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.148.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-terraform/v1.148.0/
