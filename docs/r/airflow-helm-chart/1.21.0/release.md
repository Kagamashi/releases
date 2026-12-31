# Airflow Helm Chart 1.21.0

Apache Airflow Helm Chart 1.21.0: workers config moved under workers.celery.* and workers.kubernetes.*, default image 3.2.0

- Worker options (safeToEvict, affinity, tolerations, env, labels, etc.) are deprecated at the top-level workers.* keys in favor of workers.celery.* and workers.kubernetes.*; old keys still work for now
- Default Airflow image changed from 3.1.8 to 3.2.0 (#64841)
- New: ttlSecondsAfterFinished for the database cleanup job (#64164); tpl rendering in ServiceAccount annotations, metadataConnection and config ConfigMap names (#64763)
- Bug fixes include broker URL secret ref, database cleanup default args/command, and cleanup RBAC now rendered only for KubernetesExecutor
- No security fixes listed in these notes

Source: https://github.com/apache/airflow/releases/tag/helm-chart/1.21.0
Permalink: https://kagamashi.github.io/release-radar/r/airflow-helm-chart/1.21.0/
