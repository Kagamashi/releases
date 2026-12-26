# OpenAI Python SDK v3.76.1

openai-python v3.76.1: removes source fields from project rate limits responses (bug fix)

- v3.76.1 is a patch release with one bug fix, published 2026-12-23.
- The fix removes source fields from project rate limits (api, PR #4549, commit bd0b6f5).
- The notes do not name the removed fields or the exact models affected.
- Code that reads those fields from project rate limit responses may break after upgrading.
- No security fixes or deprecations are listed.

## Breaking changes
- Source fields removed from project rate limits responses (api, #4549). The notes do not name the fields; code that reads them will fail or get missing values.

Source: https://github.com/openai/openai-python/releases/tag/v3.76.1
Permalink: https://kagamashi.github.io/release-freshener/r/openai-python/v3.76.1/
