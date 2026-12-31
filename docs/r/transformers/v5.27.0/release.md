# Transformers v5.27.0

Transformers v5.27.0: adds Cohere ASR v2, four breaking changes (Granite docling naming, Flash Attention mask error, Experts auto default, CB cache sizing), no CVEs

- Adds Cohere ASR v2 speech recognition model (2.15B and 0.45B nano sizes, 14 languages, word-level timestamps)
- Four breaking changes flagged: Granite docling v2 naming (#51383), Flash Attention now raises when it would silently drop a mask overlay (#51564), Experts 'auto' implementation default now picks batched_mm or grouped_mm on every forward (#51523), and [CB] cache sizing via measured forward passes (#51031)
- Kernels: restores MegaBlocks MoE kernel for MXFP4 GPT-OSS on CPU and XPU (#51614); fixes hub kernel init with integer device_map indices (#51810, #51748)
- Multiple bugfixes for offload (Qwen4-Exp, Qwen4 MoE, Molmo3), OpenVINO export for WeatherNext2, table-question-answering batch_size > 1, and V-JEPA 2 frame count
- No security fixes or deprecations listed in the notes

## Breaking changes
- Granite docling v2 naming change (#51383) by @nassarofficial
- Flash Attention now raises when it would silently drop a mask overlay (#51564)
- Experts: 'auto' implementation, the default, now picks batched_mm or grouped_mm on every forward (#51523)
- [CB] Measure forward passes to size the cache (#51031)

Source: https://github.com/huggingface/transformers/releases/tag/v5.27.0
Permalink: https://kagamashi.github.io/release-radar/r/transformers/v5.27.0/
