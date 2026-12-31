# Airbyte v1.7.0

Airbyte 1.7: files and records in one connection, low-code CDK additions, airbyte-ci deprecated

- Connections can now move files and records together, including file metadata for file-based connectors (S3, Google Drive) and attachments (ZenDesk Support).
- Low-code CDK and Connector Builder add stream templates, 1.5 GB file syncing, property chunking, and config_normalizaton_rules.
- Self-Managed Enterprise gains audit logging to blob storage and workspace-to-region assignment in the UI.
- The airbyte-ci tool is deprecated for connector development.
- abctl 0.26.0 turns the Connector Builder off in low resource mode.

## Breaking changes
- Self-Managed Enterprise: before upgrading from version 1.5.1 or earlier, service account permissions must be upgraded first, or Airbyte blocks the upgrade.
- abctl 0.26.0: deploying in low resource mode now turns off the Connector Builder; re-deploy without --low-resource-mode and with suggested resources to use it.

Source: https://github.com/airbytehq/airbyte/releases/tag/v1.7.0
Permalink: https://kagamashi.github.io/release-radar/r/airbyte/v1.7.0/
