# LangChain langchain==1.5.3.dev2

langchain 1.5.3.dev2: adds tool search middleware, raises langgraph floor to 1.2.16, drops Python 3.10 support

- Adds client-side ToolSearchMiddleware with native and automatic modes, scored BM25 and embedding retrievers, score_threshold on EmbeddingToolRetriever, and a prepare_request hook.
- Tool retrievers now return SearchHit objects; search-only and dispatch loading modes were added, and loading="auto" was removed.
- Requires langgraph 1.2.16 or newer (#41959).
- Replaces retiring Claude 4.5 models in core, langchain, langchain-classic, anthropic and openrouter (#42053).
- Core BaseMessage now gets an id by default (#42073); OpenAI Responses tools send strict: false when strict is unset (#42311).

## Breaking changes
- Minimum langgraph version raised to 1.2.16 (#41959); systems pinned to older langgraph will need upgrading.
- Python 3.10 cleanup commit (#41860) suggests 3.10 is no longer supported; confirm your runtime version before upgrading.

Source: https://github.com/langchain-ai/langchain/releases/tag/langchain%3D%3D1.5.3.dev2
Permalink: https://kagamashi.github.io/release-radar/r/langchain/langchain-1.5.3.dev2/
