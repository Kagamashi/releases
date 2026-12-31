# Terraform Provider AzureDevOps v1.16.0

terraform-provider-azuredevops v1.16.0: new area resource and data sources, bug fixes, force-new change on azurecr

- New resource azuredevops_area and new data sources azuredevops_serviceendpoint_type and azuredevops_serviceendpoint_types
- New area attribute on azuredevops_team for managing team area paths, plus import support for azuredevops_securityrole_assignment and all check resources
- Bitbucket service endpoints now support email + API token authentication; AZURE_TENANT_ID and AZURE_CLIENT_SECRET environment variables are handled
- Fixes include group_membership overwrite-mode 60-minute loop, check_approval refresh failure after environment deletion, and users read timeout handling
- azuredevops_serviceendpoint_azurecr: azurecr_subscription_id and azurecr_subscription_name are now force-new

## Breaking changes
- azuredevops_serviceendpoint_azurecr: azurecr_subscription_(id|name) marked as force-new (#1552); changing either value in an existing configuration will now destroy and recreate the resource

Source: https://github.com/microsoft/terraform-provider-azuredevops/releases/tag/v1.16.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azuredevops/v1.16.0/
