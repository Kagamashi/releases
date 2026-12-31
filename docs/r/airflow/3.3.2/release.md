# Apache Airflow 3.3.2

Apache Airflow 3.3.2: backfill and auth precedence fixes with 404/401/403 behaviour changes, plus many bug fixes

- Backfill routes (GET/pause/unpause/cancel on /backfills/{backfill_id}) now authorize only against the path backfill; unauthorized Dag access returns 404 instead of 403, and pause/unpause/cancel detail text changed
- Explicit bearer/OAuth2 credentials now take precedence over the _token session cookie; requests with both are executed as the explicit credential's principal, and invalid explicit credentials are rejected instead of falling back to the cookie
- Notable fixes include airflow db clean not purging the callback table, airflow connections test returning success on failure, and Variable.set rewriting team_name
- No CVE identifiers are listed in the notes; security items are access-control fixes (backfill enumeration, cookie precedence, logout revocation, /assets/events scoping)
- Doc-only and UI translation changes make up the remainder of the release

## Breaking changes
- Backfill routes GET /backfills/{backfill_id}, pause, unpause and cancel: requests on a Dag the caller cannot read now return 404 (Backfill not found) instead of 403 (#71113)
- Backfill routes pause, unpause and cancel: unknown-id detail changed from 'Could not find backfill with id {backfill_id}' to 'Backfill not found'; clients matching on detail must be updated (#71113)
- Requests carrying both a _token cookie and an Authorization Bearer header (or cookie plus OAuth2 token) are now resolved as the explicit credential's principal, not the cookie's (#72225)
- Invalid or expired explicit credentials are now rejected with 401/403 even when a valid _token cookie is present, instead of silently succeeding as the cookie's principal (#72225)

## Security
- Backfill endpoints no longer disclose which backfill ids exist across Dags (enumeration fix, #71113)
- Explicit credentials take precedence over the session cookie; previously requests were audited under the cookie's principal (#72225)
- Logout now revokes every credential presented, not just the session cookie (#72933)
- Prevent Dag-existence disclosure on the partitioned dag runs listing (#72660)
- Scope /assets/events to the Dags the caller may read (#71785)
- Require Dag edit permission to delete asset queued events (#71828)
- Require existing-connection read access when testing an existing connection (#71428)

Source: https://github.com/apache/airflow/releases/tag/3.3.2
Permalink: https://kagamashi.github.io/release-radar/r/airflow/3.3.2/
