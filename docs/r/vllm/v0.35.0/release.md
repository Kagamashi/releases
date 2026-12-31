# vLLM v0.35.0

vLLM v0.35.0: Python 3.14 and CUDA 13.2 default, ROCm 10.1, new models, and removals of Mamba1, DBRX and lm-format-enforcer

- Default Docker/Python build moves to Python 3.14 and CUDA 13.2.1 (FlashInfer 0.7.6.post1); ROCm images move to ROCm 10.1 with AITER v0.1.30.post2 and MORI v1.2.4
- Breaking removals: Mamba1 models/kernels, lm-format-enforcer structured-outputs backend, --mamba-cache-mode, --log-config-file, --disable-cascade-attn, and several models (DBRX, TeleChat2/3, TeleFLM, OpenPangu-VL, JinaEmbeddingsV5Model)
- Embedding and lm_head LoRA is now opt-in via --lora-enable-vocab-modules (#69354)
- Security: 24 security PRs, including CUDA int64 pointer widening, an auth middleware --root-path bypass fix, and PyNvVideoCodec >= 2.2.4 FFmpeg CVE fixes
- Legacy grpc_server, api_server, run_batch and the TorchAO quantization backend are deprecated for removal in v0.37.0

## Breaking changes
- Mamba1 models and kernels removed (#68177)
- lm-format-enforcer structured-outputs backend removed (#69564)
- Flags removed: --mamba-cache-mode (#63830), --log-config-file and indexer_tp_shard_min_rows (#67679), --disable-cascade-attn (#68789)
- Models removed: DBRX (#70133), TeleChat2/3 (#67035), TeleFLM (#69929), OpenPangu-VL (#67632), JinaEmbeddingsV5Model (#70800)
- Embedding and lm_head LoRA now opt-in via --lora-enable-vocab-modules (#69354)
- Default Python for release Docker images moves from 3.12 to 3.14 (#68457)
- Default CUDA build moves from CUDA 13.0 to CUDA 13.2.1 (#55387, #70075, #71868)

## Security
- 24 security PRs in total, including int64 pointer widening in CUDA kernels (#53131)
- Auth middleware --root-path bypass fix (#52794)
- PyNvVideoCodec >= 2.2.4 required for FFmpeg CVE fixes (#68991)
- Pre-decode checks for embedding zip archives and video frames (#67316, #67314)
- Per-prompt media preprocessing and tokenization bounds (#69098, #67348, #53473, #68904, #69939)
- Sentence Transformers module path containment (#61430)

Source: https://github.com/vllm-project/vllm/releases/tag/v0.35.0
Permalink: https://kagamashi.github.io/release-radar/r/vllm/v0.35.0/
