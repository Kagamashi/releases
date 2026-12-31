# Transformers v5.25.0

Transformers v5.25.0: new models (Ergo, PI0.5, Ovis2.5, others), kernels now default, Molmo2 and ProcessorMixin breaking changes

- Kernels becomes a base dependency and use_kernels defaults to True in from_pretrained; pass use_kernels=False to restore previous behavior
- Molmo2 video frame sampling and per-item pooling indices changed; cached results should be regenerated and batch-global offsets updated
- ProcessorMixin sub-processor loading reworked (adds from_dict, deprecates non-keyword argument passing); custom processors must migrate
- Tensor parallelism on MoE is deprecated, and legacy megablocksmoe and FalconMamba mamba_inner_fn kernels are removed
- New model additions include Ergo, Kolibri1_1, MiniCPM5-15B-A2.5B, PI0.5, Param2Moe, LLaVA-OneVision-1.5, and Ovis2.5

## Breaking changes
- Kernels enabled by default in from_pretrained (use_kernels=True); RoPE, RMSNorm, activations and Mamba/FLA may load Hub kernels automatically and require a compatible kernels release
- Molmo2VideoProcessor samples frames like the Hub processor's sample_frames (e.g. 21 instead of 19 frames for a 9.72 s video at 25 fps); outputs may differ and cached results should be regenerated
- Molmo2 image_token_pooling and video_token_pooling indices are now per item with no batch-global offset; code relying on offsets must be updated
- ProcessorMixin sub-processor loading reworked to resolve from the nested processor dict; custom processors or remote code relying on old non-keyword arguments must migrate to keyword-based flow
- Causal conv1d, Mamba scan and Mamba2 SSD steps in linear attention layers exposed as kernelizable seams

Source: https://github.com/huggingface/transformers/releases/tag/v5.25.0
Permalink: https://kagamashi.github.io/release-radar/r/transformers/v5.25.0/
