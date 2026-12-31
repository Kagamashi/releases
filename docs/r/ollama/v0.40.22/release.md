# Ollama v0.40.22

Ollama v0.40.22: conversation paging to disk on MLX, DeepSeek V4.1 Flash support, stop-sequence and stream fixes

- MLX runtime now pages inactive conversations to disk and restores them, bounded to 24h expiry and up to 10% of filesystem with at least 5% disk kept free
- DeepSeek V4.1 Flash (deepseek-v4.1-flash) supported locally on Apple hardware, requiring at least 300 GB VRAM (512G Mac Studio recommended)
- MLX models now honor stop sequences, finishing with done reason stop
- Go SDK and desktop app now report interrupted streams that end before done instead of showing truncated replies as complete
- Added B300 (sm103) support to the Windows CUDA build, plus MLX and llama.cpp updates

Source: https://github.com/ollama/ollama/releases/tag/v0.40.22
Permalink: https://kagamashi.github.io/release-radar/r/ollama/v0.40.22/
