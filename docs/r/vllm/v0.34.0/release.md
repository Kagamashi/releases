# vLLM v0.34.0

vLLM v0.34.0: extensible KV cache on by default, Model Runner V1 removed, block size 64, ROCm 7.2 images dropped

- Extensible KV cache is now on by default; sizes the cache from memory free after warmup. Most users should remove gpu_memory_utilization from configs.
- Model Runner V1 removed; setting VLLM_USE_V2_MODEL_RUNNER=0 now fails at startup. Model Runner V2 is the only GPU runner.
- Default --block-size changed from 16 to 64 (pass --block-size 16 to keep old behavior).
- ROCm 7.2 artifacts dropped in favour of ROCm 10.0; huggingface_hub >= 2.0.0 now required.
- QuTLASS/fp_quant and Marlin W4A8 removed; Keye-VL and Keye-VL-1.5 models removed.

## Breaking changes
- Model Runner V1 removed (#63373); VLLM_USE_V2_MODEL_RUNNER=0 now fails at startup. V1 logits processors must move to vllm.v1.worker.gpu.sample.logits_processor.
- Default --block-size changed from 16 to 64 (#63231); ROCm paged attention still uses 16.
- Extensible KV cache on by default and gpu_memory_utilization defaults to 1.0 (#56492); opt out with --gpu-memory-utilization 0.9 or --no-enable-extensible-kv-cache.
- ROCm 7.2 artifacts dropped; -rocm72 images no longer published; use ROCm 10.0 (#61939).
- huggingface_hub >= 2.0.0 required, also tokenizers >= 0.23.3 and timm >= 1.0.30 (#64779).
- QuTLASS / fp_quant removed; fp_quant checkpoints no longer load (#65230).
- Marlin W4A8 removed (#65542); use --quantization humming with VLLM_HUMMING_INPUT_QUANT_CONFIG instead of VLLM_MARLIN_INPUT_DTYPE.
- Keye-VL and Keye-VL-1.5 models removed (#64287).

Source: https://github.com/vllm-project/vllm/releases/tag/v0.34.0
Permalink: https://kagamashi.github.io/release-radar/r/vllm/v0.34.0/
