# KEDA v2.21.1

KEDA v2.21.1: patch release with scaler and HPA fixes, Go toolchain and dependency updates

- Patch release v2.21.1 of KEDA, published 2026-11-15
- Fixes: HPA management now limited to HPAs owned by the ScaledObject (#8374)
- Scaler fixes: ArangoDB honours connectionLimit, Splunk Observability honours trigger metricType, InfluxDB surfaces query errors, MySQL closes sql.DB on failed initial ping
- Improvements: skip unchanged streamed metric specs (#8306); Go toolchain updated to v1.27.3
- Dependency updates retaining Kubernetes 1.36 and distroless base image digest bump

Source: https://github.com/kedacore/keda/releases/tag/v2.21.1
Permalink: https://kagamashi.github.io/release-radar/r/keda/v2.21.1/
