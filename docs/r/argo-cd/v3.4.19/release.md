# Argo CD v3.4.19

Argo CD v3.4.19 patch release: security hardening (GHSA patches), appset and project fixes, behavior tightening

- Patch release v3.4.19 on the 3.4 line, published 2026-12-15; the changelog references a GHSA patch branch but lists no CVE IDs
- Security-relevant fixes: badge SVG text escaping, stripping of client-supplied Argo CD headers before forwarding to extension backends, refusing implicit bare git repositories, and refusing the Helm post-renderer in the kustomize helm wrapper
- Behavior fixes: maxUpdate admission enforced on the Synced shortcut in progressive sync (appsets), and negated namespaces applied to project destinations selected by name
- UI fix hides the Azure Workload Identity option for OCI repositories
- No deprecations announced in these notes

## Breaking changes
- Implicit bare git repositories are now refused (commit e1c9552), so repo configurations relying on them will fail
- Helm post-renderer is refused in the kustomize helm wrapper (commit d8da2bc), so apps using it will stop rendering
- Negated namespaces now apply to project destinations selected by name (commit 3e81729), which may change which apps are permitted or blocked
- maxUpdate admission is now enforced on the Synced shortcut in progressive sync (commit 2ad32dc), which may slow or change rollout behavior for ApplicationSets

## Security
- Escape text inserted into the status badge SVG (commit 9d899e8)
- Do not forward client-supplied Argo CD headers to extension backends (commit 71ba861)
- Refuse implicit bare git repositories (commit e1c9552)
- Refuse helm post-renderer in kustomize helm wrapper (commit d8da2bc)

Source: https://github.com/argoproj/argo-cd/releases/tag/v3.4.19
Permalink: https://kagamashi.github.io/release-radar/r/argo-cd/v3.4.19/
