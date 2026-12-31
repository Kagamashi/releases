# OpenAI Release Notes

OpenAI self-serve fine-tuning API shut down: job creation and job history no longer available

- The self-serve fine-tuning API has shut down.
- Creating fine-tuning jobs and retrieving job history no longer work.
- Use GET /v1/models to list fine-tuned models your project can access.
- Existing fine-tuned models still serve inference until their base model shuts down.

## Breaking changes
- Self-serve fine-tuning API shut down: creating fine-tuning jobs and retrieving job history are no longer available.

Source: https://openai.com/products/release-notes#CL-20261215-APIP-676
Permalink: https://kagamashi.github.io/release-radar/r/openai-release-notes/2026-12-15-self-serve-fine-tuning-api-shutdown/
