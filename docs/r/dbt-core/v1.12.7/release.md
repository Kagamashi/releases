# dbt Core v1.12.7

dbt Core v1.12.7: freshness fallback, cache scoping, state/defer fixes, git deps credential change

- Adds state_decision_id attribute to RunResult.
- Source freshness now falls back to per-source checks when batch metadata computation fails, instead of skipping all selected sources (relevant since skip_nodes_if_on_run_start_fails defaults to True).
- --cache-selected-only is now honored by compile, show and docs generate, not only run.
- dbt deps git packages now receive credentials via a git credential helper instead of the clone URL; fixes subdirectory installs and redirecting repos with newer libcurl.
- New behavior flag builtin_macros_prefer_overrides (default false) controls macro override precedence for builtin macros.

Source: https://github.com/dbt-labs/dbt/releases/tag/v1.12.7
Permalink: https://kagamashi.github.io/release-radar/r/dbt-core/v1.12.7/
