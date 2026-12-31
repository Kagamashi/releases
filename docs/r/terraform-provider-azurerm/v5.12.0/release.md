# Terraform Provider AzureRM v5.12.0

terraform-provider-azurerm v5.12.0: new relay namespace data source, dependency bumps, and several bug fixes

- New data source azurerm_relay_namespace (#33656)
- New accepted values: azure-durabletask-scheduler for custom_rule_type in azurerm_container_app_job and azurerm_container_app
- azurerm_mssql_managed_database gains cross-region/recovery restore via recover_database_id; azurerm_postgresql_flexible_server gains ads_v6 SKUs and ds_v6 sizes
- Dependency updates including go-azure-sdk v0.20261027.1151402, datadog API version 2025-06-11, and golang.org/x/* modules
- Bug fixes for azurerm_ip_group listing, azurerm_api_management_diagnostic sampling_percentage of 0, azurerm_lb_backend_address_pool_address refresh, and azurerm_logic_app_standard app_settings deletion

Source: https://github.com/hashicorp/terraform-provider-azurerm/releases/tag/v5.12.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azurerm/v5.12.0/
