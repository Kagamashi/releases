# Terraform v1.16.7

Terraform v1.16.7: panic fix in command/test and Go 1.26.10 rebuild for CVE-2026-111943

- Fixes a panic in command/test when testing schemas with deprecated values (#39406)
- Rebuilt with Go 1.26.10, which no longer trusts certificates issued through compromised eMudhra intermediate CAs
- Addresses CVE-2026-111943 via the Go toolchain update (#39417)
- No breaking changes or deprecations listed

## Security
- CVE-2026-111943: Go 1.26.10 no longer trusts certificates issued through a set of compromised eMudhra intermediate CAs

Source: https://github.com/hashicorp/terraform/releases/tag/v1.16.7
Permalink: https://kagamashi.github.io/release-radar/r/terraform/v1.16.7/
