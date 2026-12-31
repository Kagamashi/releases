# Terraform v1.17.0

Terraform v1.17.0: policy GA, -minimal-refresh, and Go 1.26.10 with eMudhra CA distrust (CVE-2026-111943)

- Terraform Policy is generally available; -policies on plan, apply, and query no longer needs experimental flags, and query policies now evaluate resources discovered by list blocks.
- New -minimal-refresh planning option refreshes only resources with proposed changes.
- Provider requirements now accept variables and locals (#39153).
- Built with Go 1.26.10, which stops trusting certificates from compromised eMudhra intermediate CAs (CVE-2026-111943).
- log and pow functions now raise errors on +/- Infinity results instead of returning them, and terraform query -policies rejects non-directory paths.

## Breaking changes
- funcs: log and pow now raise errors when they return +/- Infinity (#39304); configurations that previously evaluated to Infinity may now fail.
- query: terraform query -policies now rejects a path that is not a directory (#39238).

## Security
- CVE-2026-111943: Go 1.26.10 no longer trusts certificates issued through compromised eMudhra intermediate CAs (#39417).

Source: https://github.com/hashicorp/terraform/releases/tag/v1.17.0
Permalink: https://kagamashi.github.io/release-radar/r/terraform/v1.17.0/
