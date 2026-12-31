# KEDA v2.21.0

KEDA v2.21.0 released: three breaking changes, CVE-2026-77524 fix, Liiklus scaler deprecated

- Security fix CVE-2026-77524 / GHSA-637c-6jxx-4rwm: explicit service account token audiences enforced for Vault Kubernetes auth and boundServiceAccountToken TriggerAuthentication
- Breaking: Temporal scaler no longer accepts buildId, selectAllActive, selectUnversioned; affected ScaledObjects/ScaledJobs fail metadata parsing
- Breaking: Azure Pipelines scaleOnInFlight defaults to true, so queue length now includes assigned unfinished jobs; set false to keep 2.20 behaviour
- New scalers: Azure Cosmos DB Change Feed, ClickHouse, GCP Cloud Spanner; StreamMetricSpec RPC for dynamic HPA target updates
- Deprecated: Liiklus scaler (upstream unmaintained), removal planned in a later release; no removal date given

## Breaking changes
- Enforce explicit service account token audiences (commit 1e21cc7) to prevent TriggerAuthentication privilege escalation; affects Vault Kubernetes authentication (operator token, existing projected token, credential.serviceAccountName) and any TriggerAuthentication or ClusterTriggerAuthentication using boundServiceAccountToken
- Azure Pipelines scaler: scaleOnInFlight defaults to true (PR #7905); queue length includes assigned, unfinished jobs. Set scaleOnInFlight: false to retain KEDA 2.20 behaviour; for ScaledJobs, combine with the accurate scaling strategy
- Temporal scaler: removed deprecated buildId, selectAllActive, selectUnversioned settings (PR #7985); existing ScaledObjects and ScaledJobs using them fail scaler metadata parsing. Remove them for unversioned workers or migrate to workerDeploymentName and workerDeploymentBuildId

## Security
- CVE-2026-77524 / GHSA-637c-6jxx-4rwm: TriggerAuthentication privilege escalation via service account token audiences, fixed in v2.21.0 (described in the release notes as critical)

Source: https://github.com/kedacore/keda/releases/tag/v2.21.0
Permalink: https://kagamashi.github.io/release-radar/r/keda/v2.21.0/
