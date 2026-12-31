# Kustomize v5.8.3

Kustomize v5.8.3: dependency cleanup and Go 1.27 bump, no functional changes

- Removes dependencies and compressed blobs that blocked bumping kustomize inside kubectl
- No functional changes to kustomize per release notes
- Bumps build toolchain to Go 1.27 and updates kube-openapi (#6310)
- Updates kyaml, cmd/config and api modules to v0.21.3 (#6318, #6320, #6321)

Source: https://github.com/kubernetes-sigs/kustomize/releases/tag/kustomize/v5.8.3
Permalink: https://kagamashi.github.io/release-radar/r/kustomize/v5.8.3/
