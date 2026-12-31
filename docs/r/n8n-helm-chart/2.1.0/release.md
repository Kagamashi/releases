# n8n Helm Chart 2.1.0

8gears n8n Helm chart 2.1.0: bundled n8n moves from 1.122.4 to 2.35.7 by default; pathType Prefix default restored

- Bundled n8n app version changes from 1.122.4 to 2.35.7, matching n8n's latest and stable Docker tags
- Deployments that do not set image.tag will move from n8n 1.x to 2.x on the next helm upgrade
- To stay on 1.x, pin image.tag to 1.123.75
- Ingress pathType is optional again: omitting it falls back to Prefix; explicit per-path values are still honoured
- Includes a fix for the ClusterIP_ service type typo (PR #305) and a CHANGELOG.md typo fix (PR #287)

## Breaking changes
- Default n8n app version moves from 1.x to 2.x for installs that do not set image.tag (n8n 2.0.0 removes npm from the n8nio/runners image; this affects only custom runners images, not this chart)

Source: https://github.com/8gears/n8n-helm-chart/releases/tag/2.1.0
Permalink: https://kagamashi.github.io/release-radar/r/n8n-helm-chart/2.1.0/
