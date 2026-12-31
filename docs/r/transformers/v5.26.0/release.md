# Transformers v5.26.0

Transformers v5.26.0: new Qwen4, Qwen4 MoE, Molmo3, WeatherNext 2 and Liquid Codec models; two breaking-tagged refactors

- Adds model support: Qwen4 (Qwen4ForCausalLM, Qwen4ForConditionalGeneration), Qwen4 MoE, Molmo3, WeatherNext 2 (0.25° and 1° Mini checkpoints), and Liquid Codec (LFM3-Audio speech codec)
- Breaking-tagged changes: RotaryEmbedding canonical parents and renaming (#50537), and Indexer refactor (#51202)
- Kernels: moves to mamba-ssm v6 and flash-attn4 v2, which no longer need pip-installed einops; fixes sonic-moe revision/version
- Attention fixes: deferred generate check for linear attention and encoder-decoder models; Flash Attention re-enabled for Gemma 4 E2B/E4B without bidirectional image attention
- No security fixes or deprecations listed in these notes

## Breaking changes
- RotaryEmbedding canonical parents and renaming (PR #50537, modular cleanup PR3); the notes do not detail the specific renamed symbols
- Indexer refactor (PR #51202); the notes do not detail the changed APIs

Source: https://github.com/huggingface/transformers/releases/tag/v5.26.0
Permalink: https://kagamashi.github.io/release-radar/r/transformers/v5.26.0/
