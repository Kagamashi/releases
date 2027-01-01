"""AI summaries of release notes, cached on disk so each release is paid for once."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from .config import Config
from .enrich import apply_summary_risk, plain_text
from .models import ReleaseItem
from .store import load_json, save_json

log = logging.getLogger(__name__)

CACHE_SCHEMA = 1
MIN_BODY_CHARS = 200

SYSTEM_PROMPT = """You summarise software release notes for a platform/data engineering team.

Rules:
- Be concrete. Name the feature, the flag, the API, the version. No marketing adjectives.
- "breaking" lists only changes that can break a running system: removed or renamed APIs,
  changed defaults, incompatible formats, required migrations. If there are none, return [].
- "security" lists CVEs and security fixes only. If there are none, return [].
- "deprecations" lists things announced as deprecated/retired, with the date when given.
- "impact" is one sentence: what a team running this tool should actually do or watch out for.
- "risk" is "high" only for breaking changes or security fixes, "medium" for deprecations or
  a major version bump, otherwise "low".
- Never invent details that are not in the notes. An empty list is a valid answer.
"""

OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "headline": {"type": "string", "description": "One line, max 100 chars."},
        "tldr": {
            "type": "array",
            "items": {"type": "string"},
            "description": "3-5 bullets covering the most important changes.",
        },
        "breaking": {"type": "array", "items": {"type": "string"}},
        "security": {"type": "array", "items": {"type": "string"}},
        "deprecations": {"type": "array", "items": {"type": "string"}},
        "upgrade_notes": {"type": "string"},
        "impact": {"type": "string"},
        "risk": {"type": "string", "enum": ["low", "medium", "high"]},
        "audience": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Who should care, e.g. data engineers, platform, security.",
        },
    },
    "required": [
        "headline",
        "tldr",
        "breaking",
        "security",
        "deprecations",
        "upgrade_notes",
        "impact",
        "risk",
        "audience",
    ],
    "additionalProperties": False,
}


class ReleaseSummary(BaseModel):
    headline: str
    tldr: list[str] = Field(default_factory=list)
    breaking: list[str] = Field(default_factory=list)
    security: list[str] = Field(default_factory=list)
    deprecations: list[str] = Field(default_factory=list)
    upgrade_notes: str = ""
    impact: str = ""
    risk: str = "low"
    audience: list[str] = Field(default_factory=list)


class SummaryUnavailable(RuntimeError):
    """No API key, or the model did not return usable output."""


def _cache_path(cfg: Config, item: ReleaseItem):
    return cfg.paths.summaries / f"{item.id}.json"


def load_cached(cfg: Config, item: ReleaseItem) -> dict[str, Any] | None:
    data = load_json(_cache_path(cfg, item))
    if isinstance(data, dict) and data.get("schema") == CACHE_SCHEMA:
        return data.get("summary")
    return None


def _build_prompt(cfg: Config, item: ReleaseItem) -> str:
    settings = cfg.settings["summaries"]
    language = {"pl": "Polish", "en": "English"}.get(settings["language"], "English")
    body = plain_text(item)[: settings["max_input_chars"]]
    header = (
        f"Product: {item.vendor} / {item.source_name}\n"
        f"Version: {item.version or '(dated changelog entry)'}\n"
        f"Published: {item.published_at}\n"
        f"Title: {item.title}\n"
        f"Source: {item.url}\n"
    )
    return (
        f"Write the summary in {language}.\n\n"
        f"{header}\n--- RELEASE NOTES ---\n{body}\n--- END ---"
    )


def summarise_item(client, cfg: Config, item: ReleaseItem) -> dict[str, Any]:
    settings = cfg.settings["summaries"]
    response = client.messages.create(
        model=settings["model"],
        # A release with hundreds of breaking changes fills the schema and runs
        # past a tight budget; the truncated JSON is then thrown away and the
        # release is retried on every later run. Only generated tokens are billed,
        # so a roomy ceiling costs nothing on the ordinary small release.
        max_tokens=int(settings.get("max_output_tokens", 4000)),
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _build_prompt(cfg, item)}],
        output_config={
            # Haiku 5.5 defaults to "medium" effort; this is a bounded extraction task.
            "effort": "low",
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
    )
    if response.stop_reason != "end_turn":
        raise SummaryUnavailable(f"stop_reason={response.stop_reason}")

    text = next((b.text for b in reversed(response.content) if b.type == "text"), "")
    if not text:
        raise SummaryUnavailable("empty response")
    try:
        summary = ReleaseSummary.model_validate_json(text)
    except ValidationError as exc:
        raise SummaryUnavailable(f"schema validation failed: {exc}") from exc
    return summary.model_dump()


def hydrate(cfg: Config, items: list[ReleaseItem]) -> int:
    """Attach already-cached summaries without calling the API (used by `build`)."""
    attached = 0
    for item in items:
        if item.summary:
            apply_summary_risk(item)
            continue
        cached = load_cached(cfg, item)
        if cached:
            item.summary = cached
            apply_summary_risk(item)
            attached += 1
    return attached


def needs_summary(item: ReleaseItem) -> bool:
    if item.summary:
        return False
    return len(plain_text(item)) >= MIN_BODY_CHARS


CREDENTIAL_HINTS = (
    "could not resolve authentication",
    "api_key",
    "auth_token",
    "authentication_error",
    "invalid x-api-key",
)


def _is_credential_error(exc: Exception) -> bool:
    if type(exc).__name__ in {"AuthenticationError", "PermissionDeniedError"}:
        return True
    message = str(exc).lower()
    return any(hint in message for hint in CREDENTIAL_HINTS)


def _is_unknown_model(exc: Exception) -> bool:
    """The API does not know `summaries.model`. On Foundry: no deployment has that name."""
    if type(exc).__name__ == "NotFoundError":
        return True
    # Foundry documents "Invalid model parameter" for this too, without a status code.
    return type(exc).__name__ == "BadRequestError" and "invalid model" in str(exc).lower()


def _is_out_of_reach(exc: Exception) -> bool:
    """No connection, no answer in time, or throttled - after the SDK's own retries."""
    return type(exc).__name__ in {"APIConnectionError", "APITimeoutError", "RateLimitError"}


def _env(name: str) -> str:
    """Read an env var, tolerating the newline a pasted CI secret keeps.

    Without this a stray newline comes back from the API as a flat 401
    authentication_error, which reads exactly like a revoked key.
    """
    value = (os.environ.get(name) or "").strip()
    if value and value != os.environ.get(name):
        log.warning("%s has surrounding whitespace - trimming it", name)
    return value


def _default_client():
    import anthropic  # imported lazily so the rest of the CLI works without the SDK

    # Claude on Microsoft Foundry is a different endpoint with its own
    # credentials; the first-party client cannot reach it, so a Foundry key
    # handed to anthropic.Anthropic() just 401s. Pick the client from the env.
    foundry_key = _env("ANTHROPIC_FOUNDRY_API_KEY")
    if foundry_key:
        resource = _env("ANTHROPIC_FOUNDRY_RESOURCE")
        base_url = _env("ANTHROPIC_FOUNDRY_BASE_URL")
        if not resource and not base_url:
            raise ValueError(
                "ANTHROPIC_FOUNDRY_API_KEY is set but the endpoint is not: also set "
                "ANTHROPIC_FOUNDRY_RESOURCE (the resource name in "
                "https://<resource>.services.ai.azure.com/anthropic/) "
                "or ANTHROPIC_FOUNDRY_BASE_URL"
            )
        # resource and base_url are mutually exclusive in the SDK.
        endpoint = {"base_url": base_url} if base_url else {"resource": resource}
        log.info("using Claude on Microsoft Foundry (%s)", base_url or resource)
        return anthropic.AnthropicFoundry(api_key=foundry_key, **endpoint)

    key = _env("ANTHROPIC_API_KEY")
    if key:
        return anthropic.Anthropic(api_key=key)

    # No key anywhere: let the SDK resolve ANTHROPIC_AUTH_TOKEN or an
    # `ant auth login` profile - the env var is only one of several options.
    return anthropic.Anthropic()


def run_summaries(
    cfg: Config,
    items: list[ReleaseItem],
    *,
    force: bool = False,
    limit: int | None = None,
    _client_factory=None,
) -> dict[str, int]:
    """Fill in missing summaries, newest first. Returns counters for the CLI."""
    settings = cfg.settings["summaries"]
    counts = {"cached": 0, "generated": 0, "skipped": 0, "failed": 0}

    if not settings["enabled"]:
        log.info("summaries disabled in settings.yaml")
        return counts

    pending: list[ReleaseItem] = []
    for item in sorted(items, key=lambda i: i.published_at, reverse=True):
        if not force:
            cached = load_cached(cfg, item)
            if cached:
                item.summary = cached
                apply_summary_risk(item)
                counts["cached"] += 1
                continue
        if force or needs_summary(item):
            pending.append(item)
        else:
            counts["skipped"] += 1

    # Never negative: a slice would read -1 as "all but one".
    budget = max(0, limit if limit is not None else settings["max_per_run"])
    if len(pending) > budget:
        log.info("%d releases need a summary; capped at %d this run", len(pending), budget)
        counts["skipped"] += len(pending) - budget
        pending = pending[:budget]

    if not pending:
        return counts

    try:
        client = (_client_factory or _default_client)()
    except Exception as exc:  # noqa: BLE001 - never let the API break the build
        log.warning(
            "no Claude credentials (%s) - skipping %d summaries; "
            "the site still builds from the heuristic flags",
            exc,
            len(pending),
        )
        counts["skipped"] += len(pending)
        return counts
    for index, item in enumerate(pending):
        try:
            summary = summarise_item(client, cfg, item)
        except SummaryUnavailable as exc:
            log.warning("%s: no summary (%s)", item.id, exc)
            counts["failed"] += 1
            continue
        except Exception as exc:  # noqa: BLE001 - never let the API break the build
            # The SDK only reports missing/invalid credentials on the first
            # request, so stop the whole batch instead of logging it N times.
            if _is_credential_error(exc):
                remaining = len(pending) - index
                log.warning(
                    "no usable Claude credentials (%s) - skipping %d summaries; "
                    "the site still builds from the heuristic flags",
                    exc,
                    remaining,
                )
                counts["skipped"] += remaining
                break
            # Neither does a model name that does not exist get better with the next item.
            if _is_unknown_model(exc):
                remaining = len(pending) - index
                log.warning(
                    "the API knows no model %r (%s) - skipping %d summaries; on Microsoft "
                    "Foundry, summaries.model in settings.yaml must be the deployment name",
                    settings["model"],
                    exc,
                    remaining,
                )
                counts["skipped"] += remaining
                break
            # Waiting out the same limit for every item could take the whole job, and
            # the day's refresh with it. The rest are picked up by the next run.
            if _is_out_of_reach(exc):
                remaining = len(pending) - index
                log.warning(
                    "the API is out of reach or throttling (%s: %s) - leaving %d summaries "
                    "for the next run",
                    type(exc).__name__,
                    exc,
                    remaining,
                )
                counts["skipped"] += remaining
                break
            log.warning("%s: summary failed (%s: %s)", item.id, type(exc).__name__, exc)
            counts["failed"] += 1
            continue

        item.summary = summary
        apply_summary_risk(item)
        save_json(
            _cache_path(cfg, item),
            {
                "schema": CACHE_SCHEMA,
                "id": item.id,
                "model": settings["model"],
                "language": settings["language"],
                "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "summary": summary,
            },
        )
        counts["generated"] += 1
        log.info("%s: summarised (risk=%s)", item.id, summary.get("risk"))

    return counts
