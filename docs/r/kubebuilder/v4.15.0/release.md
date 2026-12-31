# Kubebuilder v4.15.0

Kubebuilder v4.15.0: Kubernetes 1.36 and Go 1.26 support, Helm enable→enabled rename (breaking)

- Adds Kubernetes 1.36 support; upgrades Go to 1.26.0, controller-runtime to v0.24.1, controller-tools to v0.21.0, golangci-lint to v2.12.2
- Breaking for helm/v2-alpha users: feature toggle `enable` renamed to `enabled`; run `kubebuilder edit --plugins=helm/v2-alpha --force` and update chart/values.yaml
- New: ENVTEST version pinned in generated go/v4 projects (requires controller-runtime v0.24.0+); helm charts generate optional NetworkPolicy by default when none are defined in Kustomize; depguard rule denies the Go `sort` package
- Bug fixes cover file descriptor/handle leaks, a panic in deprecation warnings, `alpha update` HTTP timeouts, and `edit` hanging on malformed dist/install.yaml
- No CVEs or security-specific fixes are listed in the notes

## Breaking changes
- helm/v2-alpha: feature toggle naming standardized from `enable` to `enabled` (#5736); requires running `kubebuilder edit --plugins=helm/v2-alpha --force` and renaming all `enable` occurrences to `enabled` in <path>/chart/values.yaml

Source: https://github.com/kubernetes-sigs/kubebuilder/releases/tag/v4.15.0
Permalink: https://kagamashi.github.io/release-radar/r/kubebuilder/v4.15.0/
