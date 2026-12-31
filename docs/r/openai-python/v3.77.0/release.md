# OpenAI Python SDK v3.77.0

openai-python v3.77.0: models pagination, org/API-key settings APIs, and a type-check break on prompt_cache_breakpoint=None

- Breaking for type-checked code: in Responses requests, an explicit None for prompt_cache_breakpoint is now rejected by type checkers; omit the field when not needed.
- Models list endpoint gains cursor pagination (after, limit, order) and automatic iteration; next_page_info() still returns None, use include_cursor=True or has_next_page().
- New organization profile, service tier, and API key creation settings endpoints, available in both sync and async clients.
- Adds API key expiry policy retrieval, Cyber and Daybreak Blue project access settings, and gpt-6.2-cyber in AllModels and ResponsesModel types.
- Agents, webhooks, costs, and Live features added, including new session error codes and the agent.session.async_action_requested event.

## Breaking changes
- Responses (stable and beta): an explicit None for prompt_cache_breakpoint is now rejected by type checkers. The field stays optional, so omit it instead of passing None.

Source: https://github.com/openai/openai-python/releases/tag/v3.77.0
Permalink: https://kagamashi.github.io/release-radar/r/openai-python/v3.77.0/
