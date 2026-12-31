# Argo CD v3.6.6

Argo CD v3.6.6: bundled Helm 4.3.3 security fix stops resolving external $refs in values.schema.json

- Bundles Helm 4.3.2 to 4.3.3 for GHSA-93vf-7wpc-3qjq; Helm now rejects every http://, https:// and file:// $ref in values.schema.json, including subchart schemas
- Affected Applications fail manifest generation with 'external schema $ref resolution is not supported: <url>'
- Workaround: add the referenced definitions to the chart schema, or set spec.source.helm.skipSchemaValidation: true on the Application, which disables all values schema validation
- v3.6.5 was never published (ppc64le base image issue), so v3.6.6 is the first release after v3.6.4 and carries the planned 3.6.5 changes
- Bug fixes cover appset maxUpdate with negative values, Redis cache key and TTL handling, HPA transient metric failures, Azure ACR proxy auth, UI project handling, and project destination namespace negation

## Breaking changes
- Helm no longer resolves external $refs (http://, https://, file://) in a chart's values.schema.json, including subcharts; same-document refs (#/...) are unaffected. Applications rendering such charts fail manifest generation with 'external schema $ref resolution is not supported: <url>'. See #31663.

## Security
- GHSA-93vf-7wpc-3qjq: Helm upgraded from 4.3.2 to 4.3.3 (security release, via external $ref rejection)

Source: https://github.com/argoproj/argo-cd/releases/tag/v3.6.6
Permalink: https://kagamashi.github.io/release-radar/r/argo-cd/v3.6.6/
