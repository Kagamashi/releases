# Terraform Provider AzureRM v5.13.0

AzureRM v5.13.0: new Cosmos DB backup resource; netapp_volume unix_permissions default removed

- New resource and list resource azurerm_data_protection_backup_instance_cosmosdb_account (#33535)
- Removed the default for azurerm_netapp_volume unix_permissions, which previously blocked SMB and dual-protocol NTFS volumes (#33766)
- Added properties across compute, AKS, container apps, storage, NetApp AD and web apps, including azurerm_kubernetes_cluster key_management_service.key_vault_id and azurerm_storage_account smb_oauth_enabled
- azurerm_kubernetes_cluster tag-only updates now use PATCH (UpdateTags) instead of PUT (CreateOrUpdate) (#33611)
- Bug fixes for kusto trusted_external_tenants perpetual diff, mssql managed instance storage_iops, postgresql replica config deletion, and storage customer_managed_key compatibility

## Breaking changes
- azurerm_netapp_volume: the default for unix_permissions has been removed, so configurations relying on that default will change behaviour (#33766)

Source: https://github.com/hashicorp/terraform-provider-azurerm/releases/tag/v5.13.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azurerm/v5.13.0/
