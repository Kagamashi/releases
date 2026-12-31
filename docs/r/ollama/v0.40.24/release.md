# Ollama v0.40.24

Ollama v0.40.24 adds MolmoWeb2 browser-agent models and tool-calling, macOS memory, and Qwen fixes

- Adds MolmoWeb2 (Ai2 browser agents, 2B/4B/9B/27B) runnable locally, e.g. `ollama pull molmoweb2:9b`; it runs through Ai2's Chrome extension.
- More reliable tool calling through the OpenAI-compatible API (PRs #20564, #20587).
- Qwen models no longer error when a reply contains a malformed tool call and no tools were requested (#20597).
- Fixes a crash when loading Qwen4 with a draft model on Apple silicon (#20592).
- Better memory tracking on macOS (#19897); `ollama launch pi` now sets up Pi via the Ollama plugin (#19798).

Source: https://github.com/ollama/ollama/releases/tag/v0.40.24
Permalink: https://kagamashi.github.io/release-radar/r/ollama/v0.40.24/
