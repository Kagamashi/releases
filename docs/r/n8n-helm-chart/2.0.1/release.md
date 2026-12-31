# n8n Helm Chart 2.0.1

8gears n8n Helm chart 2.0.1: ingress pathType no longer hardcoded to Prefix (breaking)

- Chart 2.0.1 removes the hardcoded `pathType: Prefix` from the ingress template (PR #271, issue #251).
- Users must now set `pathType: Prefix` explicitly in their values if they rely on Prefix matching.
- Release is marked as a breaking change; no security fixes or deprecations are listed.
- Full changelog compares against 2.0.0.

## Breaking changes
- Ingress `pathType` is no longer hardcoded to `Prefix`; `pathType: Prefix` must now be set explicitly in values.

Source: https://github.com/8gears/n8n-helm-chart/releases/tag/2.0.1
Permalink: https://kagamashi.github.io/release-radar/r/n8n-helm-chart/2.0.1/
