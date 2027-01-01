# release-radar-mcp

An MCP server that answers questions about the versions of the tools you run: Kubernetes,
Terraform, Databricks, Airflow, the cloud CLIs, the AI SDKs and more.

```
You:    We're on Kubernetes 1.30. Are we in trouble?
Claude: 1.30 is past end of life and gets no further security fixes. That one needs a plan.
```

| Tool | Answers |
|---|---|
| `list_tools()` | Everything tracked, with the highest stable version of each. |
| `get_latest_release(tool)` | The highest stable version of one tool: version, date, breaking and security flags. |
| `check_version(tool, version)` | `latest`, `outdated`, `ahead`, `end_of_life` or `unknown`, plus what you missed. |

## Install

With [uv](https://docs.astral.sh/uv/):

```bash
claude mcp add release-radar -- uvx release-radar-mcp
```

Any other MCP client: run `uvx release-radar-mcp` over stdio.

## Network calls

This server makes network calls. It needs no account and no API key, and sends nothing about
you or your question beyond what is listed here.

| Where | When | What is sent |
|---|---|---|
| `kagamashi.github.io` | On the first question, then at most once an hour. | A plain download of the whole catalogue. Your question is not part of it. |
| `endoflife.date` | On `check_version`, at most once a day per product. | The product name, for example `kubernetes`. Not your version. |

A failed request is tried again sooner, but after a failed connection not for 5 minutes.

Both answers are kept in your per-user cache directory (`RELEASE_RADAR_CACHE_DIR` changes where).
Without a network the server answers from that cache, and from a snapshot bundled in the package
if there is no cache yet. Every `get_latest_release` and `check_version` answer carries
`checked_at`, the time the tool was last checked, so old data is visible as old.

Run from a [clone of the repository](https://github.com/Kagamashi/release-radar), the server reads
the catalogue from disk instead and only contacts `endoflife.date`.

## More

The data is published at <https://kagamashi.github.io/release-radar/> and refreshed once a day.
Source, issues and the list of tracked tools: <https://github.com/Kagamashi/release-radar>.

MIT licence.

<!-- The MCP registry reads this line to check that the package and its entry belong together. -->
<!-- mcp-name: io.github.Kagamashi/release-radar -->
