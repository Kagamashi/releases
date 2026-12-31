# Transformers v5.27.1

Transformers v5.27.1: patch fixing Inkling 2 quantization and attention masks, plus Trainer gradient leak

- Inkling 2 Loop message gates' down_proj is excluded from quantization (#51740)
- Inkling 2 relative bias and dynamic conv moved into named functions (#51374)
- position_ids are now passed to attention masks for gpt-oss, AFMoE, GraniteMoeHybrid, OPT, XGLM and BioGPT (#51756)
- Trainer no longer leaks gradients across epochs with IterableDataset and gradient accumulation (#51449)

Source: https://github.com/huggingface/transformers/releases/tag/v5.27.1
Permalink: https://kagamashi.github.io/release-radar/r/transformers/v5.27.1/
