# Terraform v1.17.1

Terraform v1.17.1 released: three bug fixes (fmt file preservation, destroy-plan policy evaluation, Stacks policy reporting)

- Patch release v1.17.1, published 2026-10-28, containing only bug fixes.
- fmt: original file content is preserved if Terraform fails while writing the file (#39303).
- Module policies are now always evaluated during destroy plans (#39455).
- Stacks: every policy result for a replaced resource instance is reported, not just one (#39453).

Source: https://github.com/hashicorp/terraform/releases/tag/v1.17.1
Permalink: https://kagamashi.github.io/release-radar/r/terraform/v1.17.1/
