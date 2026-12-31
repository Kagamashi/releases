# Argo CD v3.6.7

Argo CD v3.6.7: security-related fixes for badge, extension headers, git bare repos, PodLogs, and Helm post-renderer

- Patch release on the 3.6 line, 3.6.6 to 3.6.7, with 7 bug fixes, 1 docs change, and 2 merge commits
- Badge SVG now escapes inserted text; extension proxy no longer forwards client-supplied Argo CD headers to backends
- Git now refuses implicit bare repositories; kustomize helm wrapper now refuses Helm post-renderers
- PodLogs no longer overflows the stack on cyclic parentRefs; UI hides Azure Workload Identity for OCI repositories
- ARGOCD_GPG_ENABLED=false now only skips the first source integrity check, per the fix in commit 4cfa3114

## Breaking changes
- git: implicit bare repositories are now refused (commit 55f358ee2a34f1b76dcc87e274c75b59c5ef82e7). Notes do not label this as breaking, but a setup relying on implicit bare repos may fail
- kustomize helm wrapper: Helm post-renderers are now refused (commit 3e1f9007979baa6e4dd072c70cf4b9b25d0689ea). Notes do not label this as breaking, but manifests using a post-renderer through this wrapper may fail to render

## Security
- fix(badge): escape text inserted into the status badge SVG (c0fb624ac3586e5a4158e1a9030b0c660515dfdd)
- fix(extension): don't forward client-supplied Argo CD headers to backends (c7cc01836f95d6c025abbfb7e7fbea71955c86ea)
- fix(git): refuse implicit bare repositories (55f358ee2a34f1b76dcc87e274c75b59c5ef82e7)
- fix(server): prevent stack overflow in PodLogs on cyclic parentRefs (edd33cb0088eb6d18758c0b453aa702c9c00f9c3)
- fix: refuse helm post-renderer in kustomize helm wrapper (3e1f9007979baa6e4dd072c70cf4b9b25d0689ea)
- No CVE identifiers are listed in the notes. A merge branch is named ghsa-patches-dec-15-2026-release-3.6, which suggests a GitHub security advisory batch, but this is not confirmed in the notes

Source: https://github.com/argoproj/argo-cd/releases/tag/v3.6.7
Permalink: https://kagamashi.github.io/release-radar/r/argo-cd/v3.6.7/
