# OpenAI Python SDK v3.75.0

OpenAI Python SDK v3.75.0: new image edit and cost filter options, 429 retry deadline, and billing-pause fixes

- Adds image edits by saved request ID or image reference, and model family and API source cost filters (#4434, #4543).
- Sets a deadline for server-directed 429 retries (#4544), which changes how long retries can run.
- Adds shared verified billing pauses across async workers for embeddings and Responses examples (#4528, #4511, #4524).
- Fixes Pydantic tagged unions to encode with anyOf (#4531) and stops Responses tool runner retries after cancellation (#4534).
- Many example-script fixes to rate-limit, Flex, and billing-denial handling; no breaking changes or CVEs listed.

Source: https://github.com/openai/openai-python/releases/tag/v3.75.0
Permalink: https://kagamashi.github.io/release-freshener/r/openai-python/v3.75.0/
