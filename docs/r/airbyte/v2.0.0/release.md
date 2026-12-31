# Airbyte v2.0.0

Airbyte 2.0 released: faster sync GA, data activation GA, Enterprise Flex, new Connector Builder UI, final Helm chart V1 release

- Faster sync speed and data activation are now generally available; faster sync is stated as 4-6x faster on average
- Connector Builder UI realigned with YAML spec; per-stream URL and authentication replace global fields
- Helm chart V1 support ends after 2.0; 2.1+ supports only Helm Chart V2
- abctl must be upgraded to 0.30.2 before upgrading to Airbyte 2.0
- Organization/workspace navigation and settings reorganized; email validation disabled when adding workspace members

## Breaking changes
- Connector Builder: API base URL and Authentication method fields removed from Global Configuration; URLs and authentication now defined per stream
- Connector Builder: URL path field removed and replaced by API Endpoint URL; Parent Streams and Parameterized Requests panels merged into Partition Router
- Upgrading to Airbyte 2.0 requires abctl 0.30.2 first for abctl-based deployments

## Security
- Updated base images to address security vulnerabilities (no CVE identifiers given in notes)

Source: https://github.com/airbytehq/airbyte/releases/tag/v2.0.0
Permalink: https://kagamashi.github.io/release-radar/r/airbyte/v2.0.0/
