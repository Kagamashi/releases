# Terraform Provider AzureRM v5.14.0

terraform-provider-azurerm v5.14.0: new Entra ID project connection resource, Key Vault secret SDK migration, and several new AKS/VNet/PE properties

- New resource and list resource azurerm_cognitive_account_project_connection_entra_id (#32628)
- azurerm_mongo_cluster storage_size_in_gb and storage_type are now optional and computed; omitted values preserve source/Azure-chosen settings
- azurerm_role_assignment name is now deterministically generated to align with ARM, Bicep, and Azure CLI (#32446)
- Key Vault secret, secrets data source and ephemeral resource migrated to go-azure-sdk (#32257)
- Bug fixes: container app environment GPU workload profiles, cost management scheduled action email_address_sender marked O+C

## Breaking changes
- azurerm_role_assignment name generation changed to deterministic (#32446); review state and plans for role assignments before upgrading

Source: https://github.com/hashicorp/terraform-provider-azurerm/releases/tag/v5.14.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azurerm/v5.14.0/
