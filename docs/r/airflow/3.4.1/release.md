# Apache Airflow 3.4.1

Apache Airflow 3.4.1: connection test API changes, new Dag bundles permission, security and stability fixes

- POST /api/v2/connections/test now accepts only connection_id alone or a complete connection; partial or masked requests get a 422, and airflowctl 0.1.6 still sends the old form
- Dag Bundles page and bundle APIs require a new Dag bundles permission, so users who can read Dags but lack it get a 403
- HITL detail read endpoints now also require read permission on DagAccessEntity.TASK_INSTANCE
- Several security fixes: logged-out tokens, _token cookie revocation, trigger argument encryption, Connection secret redaction, and multi-line secret log leaks
- Rendered fields cleanup no longer removes older records during task execution; run airflow db clean periodically to keep the table bounded

## Breaking changes
- Connection test endpoint POST /api/v2/connections/test: requests must be either only connection_id (tests the stored connection, 404 if missing) or a complete connection with every field present; partial requests or ones containing masked values (***) return 422; conn_type is no longer required (#76458)
- Dag Bundles page and Dag bundle APIs require the new Dag bundles permission, returning 403 otherwise; default holders are op and admin (simple auth manager), Op and Admin (FAB), every role (Keycloak, SuperAdmin only in multi-team mode) (#76474)
- HITL detail read endpoints (taskInstances/{task_id}/{map_index}/hitlDetails, its tries/{try_number} variant, and dagRuns/{dag_run_id}/hitlDetails) additionally require read permission on DagAccessEntity.TASK_INSTANCE, returning 403 otherwise, including on the UI Required Actions page (#77794)
- Rendered fields cleanup now deletes only from the next num_dag_runs_to_retain_rendered_fields older Dag runs; records older than that are no longer removed during task execution (#77598)

## Security
- Fix HITL detail endpoints permission model; read access now also requires Task Instance read permission (#77794)
- Fix logged-out tokens being accepted again before the JWT leeway ends (#77793)
- Revoke every _token cookie a browser sends on logout (#77796)
- Authenticate with the _token cookie of the most specific path (#77959)
- Encrypt trigger arguments stored in plaintext when the triggerer picks them up (#77472)
- Redact Connection extra fields that providers declare as secrets (#73797)
- Fix multi-line secrets leaking in logs formatted with pprint (#75651)
- Mask the whole secret when one registered secret is a prefix of another, so short lines of a multi-line secret no longer leak (#76142)
- Apply per-file authorization to Dag warning messages (#76457)
- Fix the backfill list endpoint authorizing against the wrong Dag (#77795)
- Check login redirect targets the way a browser reads them (#77797)

Source: https://github.com/apache/airflow/releases/tag/3.4.1
Permalink: https://kagamashi.github.io/release-radar/r/airflow/3.4.1/
