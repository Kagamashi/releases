# LangChain langchain==1.5.3

LangChain langchain==1.5.3: requires langgraph>=1.2.16, adds MCP call timeouts and message ids, replaces retiring Claude 4.5 models

- Raises the minimum langgraph requirement to 1.2.16 (#41959); langgraph 1.3 is now allowed (#42353)
- Adds IncompleteStreamError in langchain-core when a stream ends without a finish signal (#42321)
- Adds timeouts for stalled MCP calls in langchain; timed-out calls return failures to the model (#42249)
- Every BaseMessage now gets an id by default (#42073)
- Replaces retiring Claude 4.5 models in core, langchain, langchain-classic, anthropic and openrouter (#42053)

## Breaking changes
- chore(langchain): require `langgraph` 1.2.16 or newer (#41959). Environments pinned to older langgraph will fail to resolve or install.

Source: https://github.com/langchain-ai/langchain/releases/tag/langchain%3D%3D1.5.3
Permalink: https://kagamashi.github.io/release-radar/r/langchain/langchain-1.5.3/
