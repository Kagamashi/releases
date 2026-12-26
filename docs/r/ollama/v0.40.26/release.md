# Ollama v0.40.26

Ollama v0.40.26: tool-calling reliability, MLX prompt cache, Responses API streaming, macOS install fix

- Tool calling is more reliable with Muse Glimmer 1.0 and 1.5 (#20728, #20855)
- MLX runner keeps the prompt cache when a client edits a reply before sending it back, speeding up Claude Code (#20855)
- Long streaming responses through the OpenAI-compatible Responses API are faster (#20733)
- /v1/chat/completions no longer errors when an earlier tool call has empty arguments (#20595)
- Fixed the macOS install script failing to launch Ollama on some systems (#16640)

Source: https://github.com/ollama/ollama/releases/tag/v0.40.26
Permalink: https://kagamashi.github.io/release-freshener/r/ollama/v0.40.26/
