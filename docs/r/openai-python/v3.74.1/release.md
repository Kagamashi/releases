# OpenAI Python SDK v3.74.1

OpenAI Python SDK v3.74.1: performance-only patch release, no breaking or security changes

- v3.74.1 (2026-12-18) contains only Performance Improvements; no Features or Bug Fixes are listed in the notes
- Responses streaming: fewer copies, earlier release of snapshots, metadata, and raw events (#4487, #4488, #4502, #4495)
- Parsing/validation: large JSON parsed directly from bytes, Chat Completion chunks and messages handled in one pass, lazier schema/model loading (#4483, #4478, #4500, #4475)
- Client startup and memory: aiohttp deferred until client construction, NumPy no longer imported for the first embedding (#4485, #4484)
- Inline media and uploads: large inline media encoded directly to bytes, upload parts released before the next chunk (#4503, #4486)

Source: https://github.com/openai/openai-python/releases/tag/v3.74.1
Permalink: https://kagamashi.github.io/release-radar/r/openai-python/v3.74.1/
