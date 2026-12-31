# LangChain langchain==1.6.0

LangChain 1.6.0 adds client-side tool search middleware and fallback_on for ModelFallbackMiddleware

- Adds client-side tool search middleware (feat(langchain), #42055), with embedding retriever (#42056), dispatch loading (#42057), search-only loading (#42208), and per-user search in ToolSearchMiddleware (#42213)
- Adds a native tool search mode (#42248)
- Adds fallback_on parameter to ModelFallbackMiddleware (#42349)
- Fixes jump_to="tools" so only pending tool calls are run (#41023)
- Bumps LangSmith and LangGraph SDK minimum versions in langchain-core (#42383)

Source: https://github.com/langchain-ai/langchain/releases/tag/langchain%3D%3D1.6.0
Permalink: https://kagamashi.github.io/release-radar/r/langchain/langchain-1.6.0/
