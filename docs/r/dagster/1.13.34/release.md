# Dagster 1.13.34

Dagster 1.13.34 / 0.29.34: token last-used display, S3 presigned URL log leak fix (two GHSAs), orjson removed

- UI: Tokens tab and Provisioning page now show when each token was last used
- Security fix: short-lived presigned Amazon S3 URLs could leak into logs and error messages during failed or retried file transfers in dagster-cloud, dagster-cloud-cli, dagster-dg-cli, and dagster-rest-resources
- Two advisories cover this: GHSA-qvwh-82p5-wch3 (High, Dagster+ Serverless) and GHSA-rh7c-vh57-5v55 (Medium, Dagster+ Hybrid and Serverless)
- orjson dependency removed from Dagster+ packages and dagster-dbt as a precaution after reported vulnerabilities in the library

## Security
- Presigned Amazon S3 URLs could appear in logs and error messages on failed or retried file transfers in dagster-cloud, dagster-cloud-cli, dagster-dg-cli, and dagster-rest-resources (GHSA-qvwh-82p5-wch3, High, Dagster+ Serverless; GHSA-rh7c-vh57-5v55, Medium, Dagster+ Hybrid and Serverless)
- orjson dependency removed from Dagster+ packages and dagster-dbt as a precaution following reports of vulnerabilities in the library

Source: https://github.com/dagster-io/dagster/releases/tag/1.13.34
Permalink: https://kagamashi.github.io/release-radar/r/dagster/1.13.34/
