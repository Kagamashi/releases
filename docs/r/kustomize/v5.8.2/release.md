# Kustomize v5.8.2

kustomize v5.8.2: adds edit add configuration and edit remove component commands, loads OpenAPI schema from embedded bundle, dependency bumps

- Adds `kustomize edit add configuration` (#6037) and `kustomize edit remove component` (#6083) commands
- Built-in OpenAPI schema now loaded from a pre-compiled bundle embedded in the binary (#6190); schema still based on Kubernetes v1.21.2
- Fix: reports an error when the fetched OpenAPI schema is not JSON (#6263)
- Many dependency bumps including Go 1.25.7 and 1.26.5, go-git, otel v1.40.0, golang.org/x/text, x/sys, and kyaml/api/cmd-config v0.21.2

Source: https://github.com/kubernetes-sigs/kustomize/releases/tag/kustomize/v5.8.2
Permalink: https://kagamashi.github.io/release-radar/r/kustomize/v5.8.2/
