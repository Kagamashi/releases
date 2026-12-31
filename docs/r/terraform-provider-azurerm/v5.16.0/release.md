# Terraform Provider AzureRM v5.16.0

terraform-provider-azurerm v5.16.0: new azurerm_machine_learning_registry resource, data source and list resource; no breaking changes or security fixes

- New azurerm_machine_learning_registry resource, data source, and list resource (#32613)
- azurerm_data_factory gains github_configuration.last_commit_id (resource and data source) (#33950)
- azurerm_public_ip_prefix gains edge_zone; azurerm_log_analytics_saved_search can now be updated in place (#33272, #33981)
- azurerm_postgresql_flexible_server sku_name accepts additional Dsv5/Dasv5/Dsv6/Dasv6/Esv5/Easv5/Esv6/Easv6 and isolated SKUs (#33979)
- Bug fix: azurerm_kubernetes_automatic_cluster parsing of lowercase system/none private_dns_zone_id (#33907)

Source: https://github.com/hashicorp/terraform-provider-azurerm/releases/tag/v5.16.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azurerm/v5.16.0/
