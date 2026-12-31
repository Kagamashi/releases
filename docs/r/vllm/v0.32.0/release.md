# vLLM v0.32.0

vLLM v0.32.0: new /v1/systemone endpoint, FP8 KV default for GLM-5.x on SM100, security fixes for three GHSAs, Python 3.10 dropped

- Adds POST /v1/systemone for choice/noul/score questions, served by default, plus hf tool and reasoning parsers that read the checkpoint's response_template
- Security fixes for GHSA-4hhp-h66f-j5j7, GHSA-q97c-p368-75c4 and GHSA-frvg-qw88-hww9; CORS no longer allows all origins by default
- Breaking: Python 3.10 dropped, transformers pinned to >=5.16.1,<5.20.0, cascade attention and mamba_cache_mode="all" removed, Responses reasoning stream events renamed
- GLM-5.x defaults to an FP8 KV cache on SM100, changing KV memory and throughput/TTFT behaviour
- Model Runner V2 becomes default on ROCm with model-specific MRV1 exceptions removed

## Breaking changes
- Python 3.10 dropped (#60402)
- Default CORS origins restricted; use --allowed-origins to permit browser origins (#61009)
- transformers>=5.16.1,<5.20.0 and tokenizers>=0.23.2 required (#57387, #59796)
- torch.compile sequence parallelism and AsyncTP passes removed (#60517)
- Cascade attention removed (#61126)
- mamba_cache_mode="all" removed (#58997)
- max_tokens no longer reserved from the context window, so long prompts are no longer rejected (#57035)
- Responses API reasoning stream events renamed (#59652)
- Model Runner V2 is now the default on ROCm with model-specific MRV1 exceptions removed (#56360)
- GLM-5.x defaults to FP8 KV cache on SM100 (#60140, #60281)

## Security
- GHSA-4hhp-h66f-j5j7: chat template resource exhaustion fixed; templates validated statically and rendered under VLLM_CHAT_TEMPLATE_RENDER_TIMEOUT; user-supplied chat_template in Responses chat_template_kwargs rejected (#50300)
- GHSA-q97c-p368-75c4: tokenizer max_token_id off-by-one fixed (#59491)
- GHSA-frvg-qw88-hww9: P2P ZMQ peer sessions bounded by VLLM_P2P_MAX_PEERS (default 128), VLLM_P2P_HANDSHAKE_TIMEOUT_S (default 30) and VLLM_P2P_IDLE_TIMEOUT_S (default 300) (#51504)
- CORS default no longer allows every origin in Python and Rust frontends (#61009)
- Untrusted images limited to a raster-format allowlist (ALLOWED_IMAGE_FORMATS), denying EPS/PostScript and WMF (#60022)
- Shared-memory multimodal cache handles are HMAC-signed and forged handles rejected (#59357)
- Structured-output JSON schemas nested more than 64 levels return 400 (#60036)
- Security dependency bumps: aiohttp>=3.14.3, pillow>=12.3.0, cryptography, urllib3, pyjwt and others (#59249, #59315, #59427)

Source: https://github.com/vllm-project/vllm/releases/tag/v0.32.0
Permalink: https://kagamashi.github.io/release-radar/r/vllm/v0.32.0/
