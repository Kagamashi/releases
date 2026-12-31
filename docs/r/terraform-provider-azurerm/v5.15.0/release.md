# Terraform Provider AzureRM v5.15.0

Terraform AzureRM provider v5.15.0: new CDN Front Door, HorizonDB, and Search resources; .NET 11.0 support

- Adds new resources: azurerm_cdn_frontdoor_edge_action, azurerm_data_protection_backup_vault_resource_guard_association, azurerm_horizondb_cluster, azurerm_horizondb_firewall_rule, and azurerm_search_service_datasource_blob
- Adds list resources for azurerm_cdn_frontdoor_edge_action, azurerm_data_protection_backup_vault_resource_guard_association, azurerm_horizondb_cluster, and azurerm_horizondb_firewall_rule
- Adds dotnet_version 11.0 (v11.0 on Windows) for web apps, function apps, and their slots
- Adds Burstable v2 SKUs to azurerm_postgresql_flexible_server sku_name and F0, F4096, F8192 to azurerm_fabric_capacity sku.name
- Updates go-azure-sdk to v0.20261116.1144656 and postgresql API version to 2026-10-01

Source: https://github.com/hashicorp/terraform-provider-azurerm/releases/tag/v5.15.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azurerm/v5.15.0/
