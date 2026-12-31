# Apache Airflow 3.4.0

Apache Airflow 3.4.0 released: task loops, non-Python Dag importers, psycopg3 default, and several breaking API/config changes

- Adds Task Loops (AIP-111) via .loop() and experimental Dag Importer for TypeScript, Go, Java SDKs and YAML Dags
- psycopg3 (postgresql+psycopg://) becomes default Postgres driver; bare postgresql:// URLs are rewritten, psycopg2/asyncpg require explicit extras
- Asset-triggered Dags now create one run per event by default; set batch_asset_events=True to keep batching
- Removed Dataset alias, validate_key now raises ValueError, teams names must be lowercase, and audit/reparse endpoints need new AccessViews
- Clearing a task now discards task_state_store entries by default; heartbeat retry default changed from 3 to 30 and try_number semantics changed for up_for_retry

## Breaking changes
- Removed deprecated Dataset alias from the airflow module; use Asset from airflow.sdk
- validate_key in airflow.utils.helpers raises ValueError instead of AirflowException
- airflow teams create/sync accept only lowercase names matching (?!.*__)[a-z0-9_-]{3,50}; db migrate lower-cases stored team names and refuses to run if names differ only by case
- GET /eventLogs omits NULL dag_id rows for callers without AUDIT_LOGS_ALL; GET /eventLogs/{id} returns 403 for those rows
- PUT /parseDagFile/{file_token} for files with no registered Dag returns 403 without REPARSE_ALL instead of 404
- Removed --file-io option from airflow info; use shell redirection and pass --anonymize explicitly
- POST /assets/{asset_id}/materialize now requires a JSON body; a missing body returns 422
- [workers] max_failed_heartbeats default changed from 3 to 30; heartbeats no longer retried by execution_api_retries
- Clearing a task instance now deletes its task_state_store rows unless keep_task_state=True is passed
- When a task is up_for_retry, try_number identifies the upcoming try; the failed try is at try_number - 1 (API consumers must update)
- Asset-triggered Dags default to one run per event; schedules relying on batched consumption need batch_asset_events=True
- Default Postgres driver changed to psycopg3; psycopg2/asyncpg users must install extras and configure explicitly
- Executor per-type attributes (queued_tasks, trigger_tasks, etc.) are shimmed with RemovedInAirflow4Warning; out-of-tree executors should implement trigger_workloads
- Downgrading below 3.4.0 can be slow and may leave MySQL schema partly downgraded; take a backup first

## Security
- Callbacks now redeem a single-use token via PATCH /execution/callbacks/{callback_id}/run before running; replayed messages for running or finished callbacks are refused

Source: https://github.com/apache/airflow/releases/tag/3.4.0
Permalink: https://kagamashi.github.io/release-radar/r/airflow/3.4.0/
