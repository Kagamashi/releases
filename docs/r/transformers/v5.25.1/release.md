# Transformers v5.25.1

Transformers v5.25.1 patch: chat-template tokenizer fix, Gemma 4 tensor-parallel fix, kernel updates

- Chat templates now honor tokenizer-configured control-token sanitization (#51599)
- Fixes Gemma 4 per-layer inputs under tensor parallelism (#51566)
- Fixes the default value of activate_past_recording (#51640)
- Kernels now use mamba-ssm v6 and flash-attn4 v2 (#51587), plus kernel compat adjustments (#51621)

Source: https://github.com/huggingface/transformers/releases/tag/v5.25.1
Permalink: https://kagamashi.github.io/release-radar/r/transformers/v5.25.1/
