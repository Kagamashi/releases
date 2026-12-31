# Databricks Terraform Provider v1.150.0

Databricks Terraform Provider v1.150.0: new permissions args, job accelerator pool attribute, destroy warnings for 13 resources

- databricks_permissions gains zero_ops_agent_id and app_space_id arguments; app_space_id supports CAN_READ, CAN_CREATE_APP and CAN_MANAGE levels
- databricks_job adds task.compute.accelerator_pool_id and task.for_each_task.task.compute.accelerator_pool_id
- 13 resources (including databricks_workspace_setting_v2 and databricks_lakewatch_* configs) now emit a warning on destroy and only remove themselves from Terraform state
- Documentation for those 13 resources now describes what destroy does

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.150.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-terraform/v1.150.0/
