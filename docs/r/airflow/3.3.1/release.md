# Apache Airflow 3.3.1

Apache Airflow 3.3.1 released: pandas 3 XCom format change, team-scoped config masking, and many bug fixes

- Pandas 3 writes DataFrame XComs under a new class name; roll this version out to all components (especially workers) before pandas 3 reaches any of them, or pulls fail with an ImportError
- Downgrading after writing pandas 3 DataFrame XComs strands those XComs until you roll forward again
- Team-scoped values of options registered as sensitive are now masked in config APIs, CLI and as_dict(display_sensitive=False); team _cmd and _secret entries are replaced with a hidden marker
- Fixes the 2.x to 3.0+ upgrade failure with custom Dag bundles caused by the 0082 migration assigning bundle_name='dags-folder'
- Many bug fixes across scheduler, triggerer, API, CLI, UI, and secrets masking; no CVEs listed

## Breaking changes
- DataFrame XComs written under pandas 3 cannot be read by Airflow components that predate this release (ImportError: pandas.DataFrame not in allow list); the allow list is not the cause and changing it does not help
- Under pandas 3 the reader's pandas version determines DataFrame dtypes: string columns come back as str instead of object, and missing values as nan instead of None; code checking dtype == 'object', 'is None', or DataFrame.equals() may behave differently
- Team-scoped sensitive config values are now returned as '< hidden >' from as_dict(display_sensitive=False), GET /config, GET /config/section/{section}/option/{option}, and airflow config list; team _cmd and _secret entries are replaced with '< hidden >' rather than resolved
- Dags with a NULL bundle_name are deactivated during upgrade from 2.x to 3.x

## Security
- Fix open-redirect by rejecting malformed URLs in redirect validation (#70515)
- Fix team-scoped secret lookup that could return another team's secret for a crafted key (#71041)
- Fix npm vulnerabilities in the simple auth manager (#70753)
- Fix secrets recorded unmasked in the audit log for bulk Variable/Connection updates (#71043)
- Mask sensitive Variable values stored as JSON lists (#71069)
- Fix sensitive values nested inside lists, tuples, or sets not being masked in logs (#70189)
- Only resolve a team-namespaced environment secret for its own team (#70882)

Source: https://github.com/apache/airflow/releases/tag/3.3.1
Permalink: https://kagamashi.github.io/release-radar/r/airflow/3.3.1/
