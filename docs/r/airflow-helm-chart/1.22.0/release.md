# Airflow Helm Chart 1.22.0

Airflow Helm Chart 1.22.0: Helm min 3.19.0, default Airflow image 3.2.2, enableServiceLinks added

- Minimum Helm version is now 3.19.0 (#66970)
- Default Airflow image is now 3.2.2, previously 3.2.1 (#67681)
- New enableServiceLinks support; default will become false in Chart 2.0 (#67447)
- New optional OTel service, serviceAccountTokenVolume for cleanup cron, and requirePersistence for worker logGroomerSidecar
- Multiple bug fixes across RBAC, lifecycle hooks, NetworkPolicies, KEDA triggerer, and template rendering

## Breaking changes
- Minimum supported Helm version raised to 3.19.0 (#66970)
- Default Airflow image changed from 3.2.1 to 3.2.2 (#67681)

Source: https://github.com/apache/airflow/releases/tag/helm-chart/1.22.0
Permalink: https://kagamashi.github.io/release-radar/r/airflow-helm-chart/1.22.0/
