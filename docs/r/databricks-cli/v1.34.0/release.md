# Databricks CLI v1.34.0

Databricks CLI v1.34.0: modular Go SDK rollout, bundle deploy hardening, and new config rejections

- Many more commands (experiments, postgres, jobs list, volumes, UC commands) can opt into DATABRICKS_CLI_GO_SDK=modular; the classic SDK stays the default
- bundle deploy gains safety checks: --plan now requires --force for saved plans with remote dashboard or Genie edits, and it fails on conflicting upload paths and reserved secret-variable references
- bundle deploy and plan recover from interrupted creates/updates, wait for monitors and apps being deleted, and fail fast on NaN/inf and out-of-range numbers
- The v1.33.0 notes misstated which SDK modules and versions shipped; v1.34.0 lists the corrected networking v0.18.0 and usagedashboards v0.12.0 baseline and bumps to networking v0.20.0 and usagedashboards v0.13.0
- No security fixes or deprecations are listed in these notes

## Breaking changes
- bundle deploy --plan now requires --force for a saved plan that captured remote dashboard or Genie Agent edits, and fails instead of overwriting edits made after the plan was saved
- bundle configs that set a secret to ${variables.X.value} or ${variables.X.default} when variable X has a default are now rejected
- bundle configs with infinite or NaN numbers are now rejected at validate, plan and deploy
- bundle plan and deploy now reject two different local files that would upload to the same remote path
- bundle genie-space generate now rejects --existing-id together with --resource instead of ignoring --existing-id
- bundle plan and deploy now fail when a reference resolves to a number that does not fit its integer field, such as 1.9 for max_concurrent_runs

Source: https://github.com/databricks/cli/releases/tag/v1.34.0
Permalink: https://kagamashi.github.io/release-radar/r/databricks-cli/v1.34.0/
