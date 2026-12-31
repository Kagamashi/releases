# LangChain langchain==1.7.0

langchain 1.7.0: deprecates agent v3 event streaming hooks, fixes PII redaction leak, skips scrubbing omitted middleware inputs

- Deprecates the agent's v3 event streaming hooks (#42405). No removal date is given in the notes.
- Fixes PIIMiddleware so its output is redacted before it streams or persists (#41580).
- Perf: omitted middleware inputs are no longer scrubbed (#42462).
- Release commit for 1.7.0 (#42480); changes listed are since langchain==1.6.0.

## Security
- fix(langchain): redact PIIMiddleware output before it streams or persists (#41580). The notes describe this as a redaction fix and do not list a CVE.

Source: https://github.com/langchain-ai/langchain/releases/tag/langchain%3D%3D1.7.0
Permalink: https://kagamashi.github.io/release-radar/r/langchain/langchain-1.7.0/
