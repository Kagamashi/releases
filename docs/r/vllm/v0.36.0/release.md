# vLLM v0.36.0

vLLM v0.36.0: new Qwen4 MoE and Ergo models, FP8/NVFP4 KV cache, Anthropic API, and several breaking removals

- Adds Qwen4 MoE, Amazon-FMR Ergo, Molmo3, Cohere Transcribe 2.0, SigLIP2 NaFlex and other new models across NVIDIA, ROCm, XPU and CPU
- Attention and KV cache: FP8-KV attention on Hopper SM90 via FlashAttention 4 (#63139), NVFP4 KV cache for full attention (#69031), and --attention-backend CAKE (#71023)
- Rust frontend adds Anthropic /v1/messages and /v1/responses/render, native gpt-oss Harmony renderer, and beam search (#64862)
- Breaking: gRPC Render service removed, oss-harmony dropped, gptq_gemm/ExllamaLinearKernel replaced by Humming, EPLB+LoRA now fails at startup, and several new HTTP 400/422 validation paths

## Breaking changes
- gRPC Render service removed from the Rust frontend (#71801)
- Legacy gptq_gemm and ExllamaLinearKernel replaced by Humming (#73517)
- oss-harmony dependency dropped in favor of the native Rust Harmony parser (#71095)
- nixl-cu12 dropped from CUDA 13 release images (#71639)
- prefix_cache_retention_interval restricted to 0 or None for Mamba models (#72081)
- Mixed page sizes in a multi-group layer-compact KV layout are refused (#73321)
- Combining EPLB and LoRA now fails fast at startup (#72374)
- Unreachable media URLs return HTTP 422 after retries (#63916); out-of-range top_k / stream_interval return HTTP 400 (#71061)
- Rust frontend falls back to Python for Mistral tokenizers under auto (#73338), refuses positive --video-pruning-rate (#73036), and no longer auto-selects nemotron_v3 solely because the model ID contains 'nano' (#73696)

## Security
- Replaced orjson with meteorjson (#73410)
- Validated decoded scale-out multimodal features (#66237)
- Bounded nested checkpoint name matching (#72188)
- Encoded literal special-token spellings in DeepSeek-V4 client text as plain text in the Rust frontend (#71019)
- Bounded concurrent multimodal preparation with --renderer-num-workers (#74458)

Source: https://github.com/vllm-project/vllm/releases/tag/v0.36.0
Permalink: https://kagamashi.github.io/release-radar/r/vllm/v0.36.0/
