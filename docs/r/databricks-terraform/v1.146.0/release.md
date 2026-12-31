# Databricks Terraform Provider v1.146.0

Databricks Terraform Provider v1.146.0: breaking removal of connection secrets map, new write-only notification arguments, bug fixes

- Breaking: the `secrets` argument on Unity Catalog connections is removed; move entries into `options` as `{{secrets/...}}` references (#6211)
- New write-only arguments on `databricks_notification_destination` (`url_wo`, `username_wo`, `password_wo`, `oauth_token_wo`, `auth_secret_wo`, `integration_key_wo`) with `config_wo_version`, keeping secrets out of state
- Import of workspace-level resources via account-level or unified-host provider now supported through import block `identity` (Terraform 1.12+)
- Fixes: permanent plan diff for Microsoft Teams notification destinations; crashes on unknown enum values and on `databricks_sql_query` parameter blocks without a type now return errors
- Exporter adds Lakewatch resources as dependencies of `databricks_catalog` (#6171)

## Breaking changes
- `secrets` argument removed from connection resources; move each entry into `options` and wrap the secret name in `{{secrets/...}}` (#6211)
- Import identity state written by this version cannot be read by older provider versions on Terraform 1.12 and 1.13 (`failed to decode identity`); downgrading requires `terraform apply -refresh-only` with the older provider on Terraform 1.14+, or removing and re-importing the resource

Source: https://github.com/databricks/terraform-provider-databricks/releases/tag/v1.146.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-terraform/v1.146.0/
