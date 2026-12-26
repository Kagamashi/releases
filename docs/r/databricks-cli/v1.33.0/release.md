# Databricks CLI v1.33.0

Databricks CLI v1.33.0: bundle grants and secret-scope ACL behavior changes, modular Go SDK opt-in

- bundle deploy now adopts existing grants on first add and revokes principals and privileges not in config; revocations need approval or --auto-approve
- bundle deploy leaves secret scope ACLs alone when the config has no permissions block, so removing permissions no longer revokes granted ACLs
- A failed grants read (such as HTTP 403) now fails bundle plan and bundle deploy
- Experimental DATABRICKS_CLI_GO_SDK=modular opt-in extends to many account and workspace command groups; unset or legacy keeps the classic SDK
- Several fixes: nil pointer panics in account list output, labs panics, pipelines run and logs behavior, and bundle resource key references starting with a digit

## Breaking changes
- bundle deploy adopts existing grants the first time a grants block is added and revokes principals and privileges not in the configuration; revocations require approval or --auto-approve
- A failed grants read (such as HTTP 403) now fails bundle plan and bundle deploy
- Adding grants while renaming their parent is rejected
- bundle deploy no longer revokes secret scope ACLs when a permissions block is removed from the config; ACLs added outside the bundle are kept
- bundle validate now rejects cluster policy permissions that name no principal, instead of failing at deploy or plan
- Resource keys that start with - or end with _ or -, and that have permissions or grants or are referenced by other bundle resources, are now rejected by validate, plan and deploy
- ${var.foo.1}-style text is now parsed as a reference because segments after the first may be all digits

Source: https://github.com/databricks/cli/releases/tag/v1.33.0
Permalink: https://kagamashi.github.io/release-freshener/r/databricks-cli/v1.33.0/
