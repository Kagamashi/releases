# Azure Databricks

Databricks AI Functions Async API drops text and path row keys starting January 31, 2027

- Starting January 31, 2027, the AI Functions Asynchronous API stops accepting the text row key for ai_classify and ai_extract
- The path row key for ai_parse_document is also no longer accepted after that date
- Migration: rename text or path to content in the body of each JSONL input line, e.g. {"text": "..."} becomes {"content": "..."}
- Batch ai_parse_document jobs that read a volume directory instead of an input file use no row keys and need no changes

## Breaking changes
- Starting January 31, 2027, the AI Functions Asynchronous API no longer accepts the text row key for ai_classify and ai_extract, or the path row key for ai_parse_document; JSONL inputs must use content instead

Source: https://learn.microsoft.com/azure/databricks/release-notes/whats-coming#upcoming-change-the-ai-functions-asynchronous-api-will-no-longer-accept-text-and-path-row-keys
Permalink: https://kagamashi.github.io/release-freshener/r/databricks-azure/2026-12-22-upcoming-change-the-ai-functions-asynchronous-ap/
