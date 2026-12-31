# Ollama v0.40.23

Ollama v0.40.23 adds nemotron-3.5-decision, clef-2 and d3.1-nano decision models; no breaking changes or security fixes listed

- Adds NVIDIA nemotron-3.5-decision (8B, 7.2 GB download) for text-based choices and yes/no probabilities
- Adds Cloudflare clef-2, a multimodal decision model on Qwen4-35B-A3B (default tag 35 GB), supported on Apple silicon only in this release
- Adds Semantic Router Labs d3.1-nano (2.2B, 2.6 GB) for multiple-choice, yes/no and rating questions over text and images
- Faster Qwen4, Qwen3.8 Flash Next, Qwen 3.6 and Qwen 3.5 on Apple silicon; GGUF replies cut off now report an error instead of appearing complete
- Updated MLX and llama.cpp; new docs for audio transcription, Teams and API error codes

Source: https://github.com/ollama/ollama/releases/tag/v0.40.23
Permalink: https://kagamashi.github.io/release-radar/r/ollama/v0.40.23/
