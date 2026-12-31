# OpenAI Release Notes

OpenAI adds organization webhook management via Admin API keys (list event types, create endpoints, send test events)

- Admin API keys can now list webhook event types available to an organization
- Admin API keys can create webhook endpoints and send test events
- Test event responses include status_code showing how the receiving server responded
- A test can report success: true even when the server returned HTTP 500, so status_code must be checked

Source: https://openai.com/products/release-notes#CL-20261215-APIP-678
Permalink: https://kagamashi.github.io/release-radar/r/openai-release-notes/2026-12-15-organization-webhook-management-with-admin-api-k/
