# vLLM v0.33.0rc3

vLLM v0.33.0: CUDA 12.9 and Medusa/MLP speculator removed, Ray executor cleanup, security hardening

- CUDA 12.9 wheels and images are no longer published; CUDA 13.0 is the default, and ROCm 10.0 becomes the default ROCm image (ROCm 7.2 remains as -rocm72)
- Medusa and the MLP speculator are removed, and the legacy Ray compiled-graph executor is gone (RayExecutorV2 is the only Ray executor)
- Requests sent while generation is paused now return HTTP 503, and the NIXL connector requires NIXL 1.5 or newer
- Upgrades to PyTorch 2.14.0, torchvision 0.29.0 and Triton 3.8.0; adds the vllm-openai:v0.33.0-efa image for AWS EFA
- Security fixes cover per-request media byte budgets, speculators metadata path restrictions, certifi and CA refresh, and raised floors for aiohttp, Pillow, MCP and multidict

## Breaking changes
- CUDA 12.9 wheels and the -cu129 / -cu129-ubuntu2404 images are no longer published (#62575); use the CUDA 13.0 artifacts
- Medusa and the MLP speculator removed (#61701)
- Legacy Ray compiled-graph executor removed (#61712, #62228); VLLM_USE_RAY_V2_EXECUTOR_BACKEND is gone and RayExecutorV2 is the only Ray executor
- Requests sent while generation is paused return HTTP 503 (#51488)
- NIXL connector needs NIXL 1.5 or newer (#61032)
- kv_transfer_params and ec_transfer_params moved to the top level of render output (#61241)
- LoRA on a model without LoRA support fails at validation (#61884)
- RL weight-transfer API now uses ParamMeta, iter_full() and iter_local() (#63256)

## Security
- Per-request budgets for downloaded and decoded media bytes (#61226)
- Speculators checkpoint metadata can no longer reference local verifier paths (#61587)
- certifi>=2026.10.19 and refreshed CA certificates (#62868)
- Raised dependency floors for aiohttp, Pillow, MCP and multidict (#62835)

Source: https://github.com/vllm-project/vllm/releases/tag/v0.33.0rc3
Permalink: https://kagamashi.github.io/release-radar/r/vllm/v0.33.0rc3/
