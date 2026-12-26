# Claude Code v2.1.354

Claude Code v2.1.354: Opus 5.6 and Sonnet 5.6 become defaults, with breaking default-model changes

- Opus 5.6 (claude-opus-5-6) and Sonnet 5.6 (claude-sonnet-5-6) are added and become the default Opus and Sonnet on most plans and providers.
- Enterprise plans get 5.6 off by default until an admin enables it; the default stays on Opus 5.5 there for now.
- Defaults change on Microsoft Foundry (Sonnet 5.6), Bedrock, Vertex and Claude Platform on AWS; without quota or deployments, requests can fail or hang unless env vars pin the models.
- Saved effort and auto-compact settings for 5.5 models do not carry over to 5.6; sonnet with CLAUDE_CODE_EXTRA_BODY thinking disabled or between_tools now errors.
- Many regression fixes for claude -p, subagents, worktrees, MCP sign-in, /usage stats and Windows long commands.

## Breaking changes
- Default Opus changes to a model that requires data retention unless the organization is confirmed for zero data retention; set ANTHROPIC_DEFAULT_OPUS_MODEL to claude-opus-5-5 to stay.
- Default Sonnet on Microsoft Foundry changes to Sonnet 5.6; deploy claude-sonnet-5-6 or set ANTHROPIC_DEFAULT_SONNET_MODEL to a deployed model.
- On Google Cloud's Agent Platform and most Bedrock regions, Opus and Sonnet move to 5.6; without quota requests fail or hang unless ANTHROPIC_DEFAULT_OPUS_MODEL and ANTHROPIC_DEFAULT_SONNET_MODEL are set.
- sonnet and opusplan move to Sonnet 5.6 in most Bedrock regions (was 4.5) and on Claude Platform on AWS (was 4.6), which turns the to-do list off unless CLAUDE_CODE_ENABLE_TODO_TOOLS=1 is set.
- Terminal and VS Code sessions on Amazon Bedrock with Sonnet 5.6 start in auto mode if no mode is set; set disableAutoMode to "disable" to stop this.
- Changed (breaking) sonnet: Sonnet 5.6 errors if CLAUDE_CODE_EXTRA_BODY sets thinking to disabled or between_tools; remove that setting or pin Sonnet 5.5.
- Claude apps gateway: auto_include_builtin_models leaves out Opus 5.6 and Sonnet 5.6, which are refused until an admin lists them under models.
- Opus 5.6 and Sonnet 5.6 are not yet available on Amazon Bedrock Mantle (bedrock-mantle).
- Changed fastMode in --settings: Opus 5.6 now runs fast on Google Cloud's Agent Platform at double the price (global, us and eu regions; no notice in -p).
- Changed mcp_tool hooks to retry (may run twice) instead of blocking when the MCP server restarts or drops connections; set "onFailure": "block" to keep blocking.
- Changed managed PostToolUse hooks: a failed tool call stays an error even when the hook rewrites its output.

Source: https://github.com/anthropics/claude-code/releases/tag/v2.1.354
Permalink: https://kagamashi.github.io/release-freshener/r/claude-code/v2.1.354/
