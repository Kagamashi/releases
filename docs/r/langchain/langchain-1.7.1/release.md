# LangChain langchain==1.7.1

langchain 1.7.1: patch fixing PIIMiddleware detection gaps and model node trace policy, adds Python 3.15 support

- Patch release on top of langchain==1.7.0 with no breaking changes or deprecations listed in the notes.
- PIIMiddleware now detects IPv6 addresses (#42521).
- PIIMiddleware now checks new and edited user messages, not only earlier ones (#42519).
- The default trace policy is now applied to the `model` node (#42569).
- Python 3.15 support added to model-profiles standard-tests, text-splitters and langchain_v1 (#42385).

Source: https://github.com/langchain-ai/langchain/releases/tag/langchain%3D%3D1.7.1
Permalink: https://kagamashi.github.io/release-freshener/r/langchain/langchain-1.7.1/
