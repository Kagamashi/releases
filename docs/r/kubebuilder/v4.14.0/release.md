# Kubebuilder v4.14.0

Kubebuilder v4.14.0: helm/v2-alpha RBAC rename breaks existing Helm scaffolds; gRPC CVE bump and CI hardening

- Breaking for helm/v2-alpha users: RBAC reworked (#5579), renaming rbacHelpers to rbac.helpers; run `kubebuilder edit --plugins=helm/v2-alpha --force` or manually update values.yaml
- Security: bumps google.golang.org/grpc to v1.79.3 to address a CVE (#5554); GitHub Actions pinned to commit SHAs and hardened (#5555, #5565, #5578)
- New go/v4 features: multiple controllers per GVK (#5539), YEAR placeholder in boilerplate (#5559), --license-file flag in alpha generate (#5456)
- Upgrades: golang 1.25.3 to 1.25.7 (#5615), golangci-lint to v2.11.4 (#5653), cert-manager test version to 1.20.2 (#5626)
- Removed `init` subcommand from Grafana (#5627) and Auto Update (#5633) plugins

## Breaking changes
- helm/v2-alpha: RBAC rework (#5579) renames rbacHelpers to rbac.helpers and adds namespace/multi-namespace support with dynamic Role/ClusterRole rendering
- grafana/v1-alpha: `init` subcommand removed (#5627)
- autoupdate/v1alpha: `init` subcommand removed (#5633)

## Security
- google.golang.org/grpc bumped to v1.79.3 to address a CVE (#5554); CVE identifier not named in the notes
- GitHub Actions workflows pinned to commit SHA hashes (#5555) and hardened (#5578), plus zero-trust top-level permissions (#5570)

Source: https://github.com/kubernetes-sigs/kubebuilder/releases/tag/v4.14.0
Permalink: https://kagamashi.github.io/release-radar/r/kubebuilder/v4.14.0/
