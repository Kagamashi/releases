# Airflow Helm Chart 1.20.0

Airflow Helm Chart 1.20.0: drops Airflow <2.11 support, moves worker config to workers.celery/kubernetes, removes automatic env prefixes

- Minimum supported Apache Airflow is now 2.11.0; use chart 1.19.0 for older Airflow versions
- Worker config sections (command, securityContexts, nodeSelector, resources, keda, podDisruptionBudget, etc.) moved under workers.celery / workers.kubernetes; old keys deprecated but still working
- Automatic AIRFLOW__KUBERNETES_ENVIRONMENT_VARIABLES__ and AIRFLOW__KUBERNETES_SECRETS__ prefixes removed from container_extra_envs and custom_airflow_environment helpers (#60750)
- Git-Sync readiness probe deprecated; set dags.gitSync.recommendedProbeSetting to true to enable new probe behaviour
- Default Airflow image bumped from 3.1.7 to 3.1.8

## Breaking changes
- Support for Apache Airflow versions below 2.11 dropped (#61018); minimum is now 2.11.0
- Automatic KUBERNETES_ENVIRONMENT_VARIABLES and KUBERNETES_SECRETS prefixes removed from container_extra_envs and custom_airflow_environment; Kubernetes Executor worker pods no longer receive prefixed copies of component env vars or .Values.secret entries (#60750). Migrate by using .Values.env or .Values.config.kubernetes_environment_variables
- Git-Sync readiness probe removed in behaviour unless dags.gitSync.recommendedProbeSetting is set to true; liveness probe behaviour also changes (#62334)
- Default Airflow image changed to 3.1.8 (#63392)

## Security
- Removing the automatic prefix stops client_secret-type values from appearing in Airflow UI Admin -> Configuration (#60750); no CVE identifiers listed

Source: https://github.com/apache/airflow/releases/tag/helm-chart/1.20.0
Permalink: https://kagamashi.github.io/release-radar/r/airflow-helm-chart/1.20.0/
