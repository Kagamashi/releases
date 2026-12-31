# Terraform v1.17.2

Terraform v1.17.2: query performance improvement and two bug fixes (provider cycle, init log warnings)

- Patch release published 2026-11-11 with no breaking changes or security fixes listed
- Enhancement: reduced allocations and improved performance when generating configuration from large HCP Terraform queries (#39470)
- Bug fix: providers referencing a managed resource with destroy=false could cause a cycle (#39507)
- Bug fix: init no longer repeats unavailable-provider schema warnings in log output (#39517)

Source: https://github.com/hashicorp/terraform/releases/tag/v1.17.2
Permalink: https://kagamashi.github.io/release-radar/r/terraform/v1.17.2/
