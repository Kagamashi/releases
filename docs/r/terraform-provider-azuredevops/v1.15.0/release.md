# Terraform Provider AzureDevOps v1.15.0

Terraform Provider AzureDevOps v1.15.0: workitem description/additional_fields_json, group filter fix, grpc bump

- azuredevops_workitem gains description and additional_fields_json parameters (#1521)
- azuredevops_group(s) now filters out project-scoped groups when project_id is set (#1523, bug fix)
- Dependency bump: google.golang.org/grpc 1.75.1 to 1.79.3 (#1527)
- No breaking changes, security fixes, or deprecations listed in these notes

Source: https://github.com/microsoft/terraform-provider-azuredevops/releases/tag/v1.15.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform-provider-azuredevops/v1.15.0/
