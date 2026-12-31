# KEDA v2.20.2

KEDA v2.20.2: patch release fixing nil-pointer panics, gRPC reconnect backoff, and RBAC for events

- Adds HPAActive condition on ScaledObject so transient HPA metric gaps no longer flip Ready to False (#7914)
- Fixes several nil pointer panics in the operator (AWS Secret Manager TriggerAuthentication, customScalingStrategy, GetCurrentReplicas)
- Restores gRPC reconnect backoff in the metrics service client, which had caused a zero-delay reconnect loop when keda-operator was unreachable
- Restores core "" API group in events RBAC so client-go event broadcaster can write legacy events (#7922)
- Shares HTTP transports across scalers; treats negative external metric values as zero to avoid incorrect HPA scaling

Source: https://github.com/kedacore/keda/releases/tag/v2.20.2
Permalink: https://kagamashi.github.io/release-radar/r/keda/v2.20.2/
