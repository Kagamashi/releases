# Argo CD v3.5.13

Argo CD v3.5.13: patch release with security hardening and bug fixes on release-3.5

- Patch release v3.5.13 on the release-3.5 branch, published 2026-12-15
- Security-related fixes: badge SVG text escaping, client-supplied Argo CD headers no longer forwarded to extension backends, implicit bare git repositories refused, Helm post-renderer refused in the kustomize helm wrapper
- Behaviour changes that may affect existing setups: implicit bare git repositories are refused, and the Helm post-renderer is refused in the kustomize helm wrapper
- Other fixes: ARGOCD_GPG_ENABLED=false now skips all source integrity checks instead of only the first, negated namespaces apply to project destinations selected by name, maxUpdate is enforced on the Synced shortcut in progressive sync, PodLogs stack overflow on cyclic parentRefs, and the Azure Workload Identity option is hidden for OCI repositories
- The notes list no CVE identifiers; the merge branch name references GHSA patches

## Breaking changes
- Implicit bare git repositories are now refused (fix(git): refuse implicit bare repositories); configurations relying on them will fail
- Helm post-renderer is now refused in the kustomize helm wrapper; applications using it will fail
- ARGOCD_GPG_ENABLED=false now skips all source integrity checks rather than only the first; verify expected behaviour if this flag is set

## Security
- Escape text inserted into the status badge SVG (a4f8fa7)
- Stop forwarding client-supplied Argo CD headers to extension backends (b6fd20d)
- Refuse implicit bare git repositories (8287ce2)
- Refuse helm post-renderer in kustomize helm wrapper (e212c9c)
- No CVE IDs are given in the release notes

Source: https://github.com/argoproj/argo-cd/releases/tag/v3.5.13
Permalink: https://kagamashi.github.io/release-radar/r/argo-cd/v3.5.13/
