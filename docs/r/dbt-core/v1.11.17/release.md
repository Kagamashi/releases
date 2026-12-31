# dbt Core v1.11.17

dbt Core v1.11.17: fixes for dbt deps git package credentials and snapshot/data test JSON schema validation

- dbt deps now passes git credentials through a git credential helper instead of embedding them in the clone URL (#16861), so redirecting repositories keep cloning with libcurl 7.81.0-1ubuntu1.30 and later
- Fixes dbt deps failing with "could not read Username" for git packages using a subdirectory with credentials in the URL, by also supplying credentials to git reset --hard
- JSON schema validation now recognizes supported dbt State configurations on snapshots and data tests
- No breaking changes, security fixes, or deprecations listed in these notes

Source: https://github.com/dbt-labs/dbt/releases/tag/v1.11.17
Permalink: https://kagamashi.github.io/release-radar/r/dbt-core/v1.11.17/
