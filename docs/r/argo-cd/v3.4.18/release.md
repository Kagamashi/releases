# Argo CD v3.4.18

Argo CD v3.4.18: three bug fixes, dependency and CI updates; no breaking changes or CVEs listed

- v3.4.18 is the next release after v3.4.16; v3.4.17 was tagged but never published (failed build missing linux/ppc64le base image)
- Bug fixes: negative maxUpdate admitted for ApplicationSets (#31558); diff cache skipped after Unknown sync status (#28722); configured proxy used for Azure ACR workload identity Helm auth (#29675)
- Dependency updates: golang pinned to 1.26.12 with ppc64le digest, kustomize v5.8.3, ubuntu:26.04 digest bumps
- Release notes list no breaking changes, security fixes, or deprecations

Source: https://github.com/argoproj/argo-cd/releases/tag/v3.4.18
Permalink: https://kagamashi.github.io/release-radar/r/argo-cd/v3.4.18/
