# KEDA v2.21.2

KEDA v2.21.2 security release: fixes three advisories with behavior changes for MySQL, restricted secrets, and custom TLS CA

- Security release fixing GHSA-g2j2-cwr8-7p65 (MySQL scaler allowAllFiles file read from operator), GHSA-cq2x-jhr2-mfr4 (TriggerAuthentication cross-namespace Secret read with KEDA_RESTRICT_SECRET_ACCESS=true), and GHSA-3873-j865-m24m (operator-to-metrics-server gRPC trusted any system CA)
- MySQL connectionString containing allowAllFiles=true is now rejected; the parameter must be removed
- With restricted secret access, TriggerAuthentication outside the KEDA namespace referencing Secrets stops working; use ClusterTriggerAuthentication instead
- Custom TLS users: ca.crt must contain the issuing CA unless KEDA_SERVICE_TRUST_SYSTEM_CA_POOL=true is set on both components (not recommended)
- Fixes include Prometheus scaler panic on non-string sample values, Metrics API scaler IPv6 and query string handling, Temporal enableTLS=false with apiKey, and webhook readiness

## Breaking changes
- MySQL scaler rejects connection strings with allowAllFiles=true; trigger reports an error and the parameter must be removed, with no option to re-allow it
- With KEDA_RESTRICT_SECRET_ACCESS=true (Helm: permissions.operator.restrict.secret), Secrets resolve only for ClusterTriggerAuthentication or TriggerAuthentication in the KEDA namespace; other-namespace TriggerAuthentications referencing Secrets stop working
- Metrics service: operator-to-metrics-server gRPC trusts only the configured CA; custom-certificate users must place the issuing CA in ca.crt, and cert-manager and default self-generated certificates are not affected

## Security
- GHSA-g2j2-cwr8-7p65: MySQL scaler allowAllFiles=true allowed reading files from the KEDA operator, including its service account token; exploitable by anyone able to create a ScaledObject or ScaledJob
- GHSA-cq2x-jhr2-mfr4: with KEDA_RESTRICT_SECRET_ACCESS=true, a TriggerAuthentication in any namespace could read Secrets from the KEDA namespace
- GHSA-3873-j865-m24m: internal gRPC connection between operator and metrics server accepted certificates from any CA in the system certificate store

Source: https://github.com/kedacore/keda/releases/tag/v2.21.2
Permalink: https://kagamashi.github.io/release-radar/r/keda/v2.21.2/
