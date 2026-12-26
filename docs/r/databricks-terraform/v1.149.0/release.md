# Databricks Terraform Provider v1.149.0

Databricks Terraform provider v1.149.0: removes lakewatch content library rule attributes, adds job power BI and trigger overrides

- Breaking: removes release_notes and revision attributes from databricks_lakewatch_content_library_rule and databricks_lakewatch_content_library_rules data sources
- New: per-trigger job parameter values via triggers.overrides.job_parameters in databricks_job, plus Power BI incremental refresh config and columns
- New: knowledge page resource and data sources, and health check and event recovery queue attributes for databricks_lakewatch_datasource(s)
- Bug fixes: databricks_grants and databricks_grant keep privileges when ALL_PRIVILEGES is removed; databricks_app delete now waits until the app is gone; global init script position = 0 fixed

## Breaking changes
- Removed release_notes attribute from data source databricks_lakewatch_content_library_rule
- Removed revision attribute from data source databricks_lakewatch_content_library_rule
- Removed content_library_rules.release_notes attribute from data source databricks_lakewatch_content_library_rules
- Removed content_library_rules.revision attribute from data source databricks_lakewatch_content_library_rules

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.149.0
Permalink: https://kagamashi.github.io/release-freshener/r/databricks-terraform/v1.149.0/
