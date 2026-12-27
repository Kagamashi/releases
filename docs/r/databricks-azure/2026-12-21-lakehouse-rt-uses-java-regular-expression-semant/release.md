# Azure Databricks

Lakehouse//RT switches regex evaluation from RE2 to Java semantics (Public Preview, rolling out gradually)

- Lakehouse//RT now evaluates regular expressions with Java semantics instead of RE2, matching Databricks SQL and Databricks Runtime.
- Lookarounds and backreferences now work in Lakehouse//RT.
- Some regex patterns and their results change under Java semantics.
- The change is in Public Preview and is rolling out gradually, so behaviour may differ between environments during rollout.

## Breaking changes
- Lakehouse//RT regular expressions move from RE2 to Java semantics; some patterns and results change.

Source: https://learn.microsoft.com/azure/databricks/release-notes/product/2026/december#lakehousert-uses-java-regular-expression-semantics-public-preview
Permalink: https://kagamashi.github.io/releases/r/databricks-azure/2026-12-21-lakehouse-rt-uses-java-regular-expression-semant/
