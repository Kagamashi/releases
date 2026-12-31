# Dagster 1.13.31

Dagster 1.13.31 (core) / 0.29.31 (libraries): one breaking change for EU Dagster+ MCP users, UI and ECS agent performance fixes

- Breaking: the dagster Claude Code plugin no longer reads DAGSTER_CLOUD_MCP_URL, so EU organizations must add the EU MCP server directly via claude mcp add
- dg plus deploy configure and dg scaffold github-actions now generate workflows on ubuntu-24.04 instead of ubuntu-22.04
- UI: faster asset and op graph layout, tighter node spacing, faster traversal selections like group:my_group+, faster asset catalog and run Gantt chart
- Bugfixes: BigQuery and Snowflake I/O managers handle partition keys with apostrophes or backslashes; Snowflake dbt project component handles backslashes in values
- Dagster Plus: ECS agent creates code servers in parallel and makes fewer ECS API calls; global search loads the user list on open instead of every page load

## Breaking changes
- The dagster Claude Code plugin no longer reads the DAGSTER_CLOUD_MCP_URL environment variable; setting it no longer points the Dagster+ MCP server at the EU region. EU organizations must add the server directly with: claude mcp add --transport http dagster-plus https://mcp.agent.eu.dagster.cloud/mcp (otherwise the plugin connects to the US server and authentication fails)

Source: https://github.com/dagster-io/dagster/releases/tag/1.13.31
Permalink: https://kagamashi.github.io/release-radar/r/dagster/1.13.31/
