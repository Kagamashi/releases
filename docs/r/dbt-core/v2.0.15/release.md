# dbt Core v2.0.15

dbt Core v2.0.15: BigQuery dataset-location lookup change, secret masking expanded, zip crate CVE fixes

- Features: artifact source account lists may now be empty or omitted to include all accounts in the selected deployment.
- BigQuery dataset location is now read via the BigQuery API instead of INFORMATION_SCHEMA.SCHEMATA, avoiding the INFORMATION_SCHEMA rate limit.
- state:modified and state:modified.macros now select a model when only an adapter.dispatch implementation of a macro it calls changes.
- All DBT_ENV_SECRET_* values are masked as ***** across all commands, including logs, IDE errors and telemetry; dbt deps no longer prints secrets in package URLs.
- Zip crate bumped to 9.8.2 to fix CVE-2026-115905 through CVE-2026-115909; rustls-webpki 0.101.7 removed from the dbt binary.

## Security
- Bump zip crate to 9.8.2 to fix CVE-2026-115905, CVE-2026-115906, CVE-2026-115907, CVE-2026-115908 and CVE-2026-115909.
- Removed rustls-webpki 0.101.7 from the dbt binary by disabling the legacy rustls feature of the AWS SDK crates.
- dbt deps no longer prints secrets from package URLs (git token in rejected git URLs, tarball URL tokens in download errors, install progress and telemetry).
- DBT_ENV_SECRET_* values are now masked as ***** in the output of every command, including log messages, IDE errors and exported telemetry.

Source: https://github.com/dbt-labs/dbt/releases/tag/v2.0.15
Permalink: https://kagamashi.github.io/release-radar/r/dbt-core/v2.0.15/
