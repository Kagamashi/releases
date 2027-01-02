"""E-mail digests, sent straight from GitHub Actions over SMTP.

No address may reach the log: in a public repository everyone can read it. GitHub only
masks a secret where the whole of it is printed, not one address out of a list.
"""

from __future__ import annotations

import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import Config
from .models import RISK_ORDER, ReleaseItem
from .render import fmt_date, fmt_relative
from .store import Store, iso, load_json, retained_for, save_json
from .textutil import excerpt

log = logging.getLogger(__name__)

DEFAULT_WINDOW = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}


@dataclass
class Digest:
    recipient: str
    name: str
    frequency: str
    items: list[ReleaseItem]
    subject: str
    html: str
    text: str


class NotifyError(RuntimeError):
    pass


def _subscriber_wants(sub: dict[str, Any], item: ReleaseItem, min_risk: str) -> bool:
    categories = sub.get("categories") or ["all"]
    if "all" not in categories and item.category not in categories:
        return False
    sources = sub.get("sources")
    if sources and item.source_id not in sources:
        return False
    return RISK_ORDER.get(item.risk, 0) >= RISK_ORDER.get(min_risk, 0)


def _window_start(cfg: Config, frequency: str, since: str | None) -> str:
    if since:
        return since
    marks = load_json(cfg.paths.last_digest, {}) or {}
    if marks.get(frequency):
        return marks[frequency]
    return iso(datetime.now(UTC) - DEFAULT_WINDOW.get(frequency, timedelta(days=1)))


def _env(cfg: Config) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(cfg.paths.templates)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(date=fmt_date, relative=fmt_relative, excerpt=excerpt)
    env.globals.update(site=cfg.site, base_url=cfg.base_url)
    return env


def _plain_text(cfg: Config, items: list[ReleaseItem], heading: str, overflow: int = 0) -> str:
    lines = [heading, "=" * len(heading), ""]
    for item in items:
        summary = item.summary or {}
        # Feed entries have no version, so their own title is the headline.
        title = f"{item.source_name} {item.version}".strip() if item.version else (
            f"{item.source_name}: {item.title}"
        )
        lines.append(f"* {title} [{item.risk} risk] - {fmt_date(item.published_at)}")
        headline = summary.get("headline") or excerpt(item, 160)
        if headline:
            lines.append(f"  {headline}")
        for bullet in (summary.get("breaking") or [])[:2]:
            lines.append(f"  ! BREAKING: {bullet}")
        for bullet in (summary.get("security") or [])[:2]:
            lines.append(f"  ! SECURITY: {bullet}")
        lines.append(f"  {cfg.base_url}/{item.path}")
        lines.append("")
    if overflow:
        lines.append(f"...and {overflow} more.")
        lines.append("")
    lines.append(f"All releases: {cfg.base_url}/")
    return "\n".join(lines)


def build_digests(
    cfg: Config,
    items: list[ReleaseItem],
    *,
    frequency: str,
    since: str | None = None,
) -> list[Digest]:
    """One Digest per subscriber who has something to read."""
    start = _window_start(cfg, frequency, since)
    fresh = [i for i in items if (i.first_seen_at or i.published_at) > start]
    fresh.sort(key=lambda i: (RISK_ORDER.get(i.risk, 0), i.published_at), reverse=True)

    env = _env(cfg)
    template = env.get_template("email.html")
    prefix = cfg.settings["notify"]["subject_prefix"]
    default_min = cfg.settings["notify"]["daily_min_risk"] if frequency == "daily" else "low"

    digests: list[Digest] = []
    for number, sub in enumerate(cfg.subscribers, start=1):
        if (sub.get("frequency") or "daily") != frequency:
            continue
        email_address = sub.get("email")
        if not email_address:
            log.warning("subscribers.yaml: entry without an email - skipped")
            continue

        min_risk = sub.get("min_risk") or default_min
        selected = [i for i in fresh if _subscriber_wants(sub, i, min_risk)]
        if not selected:
            log.info("subscriber %d: nothing matching since %s", number, start)
            continue

        breaking = sum(1 for i in selected if i.flags.get("breaking"))
        heading = (
            f"{len(selected)} new release{'s' if len(selected) != 1 else ''}"
            f"{f', {breaking} with breaking changes' if breaking else ''}"
        )
        # A backfill (or a first run) can surface hundreds of releases at once;
        # the digest stays readable and the site carries the rest.
        max_items = int(cfg.settings["notify"]["max_items"])
        overflow = max(0, len(selected) - max_items)
        shown = selected[:max_items]

        subject = f"{prefix} {heading}"
        html = template.render(
            items=shown,
            overflow=overflow,
            heading=heading,
            frequency=frequency,
            name=sub.get("name", ""),
            since=start,
            generated_at=datetime.now(UTC),
        )
        digests.append(
            Digest(
                recipient=email_address,
                name=sub.get("name", ""),
                frequency=frequency,
                items=selected,
                subject=subject,
                html=html,
                text=_plain_text(cfg, shown, heading, overflow),
            )
        )
    return digests


def send(digests: list[Digest]) -> int:
    """Send over SMTP using repository secrets. Returns the number sent.

    One address the server refuses does not keep the digest from the others.
    """
    host = os.environ.get("SMTP_HOST")
    if not host:
        raise NotifyError("SMTP_HOST is not set - cannot send e-mail")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("MAIL_FROM") or user
    if not sender:
        raise NotifyError("MAIL_FROM (or SMTP_USER) must be set")

    context = ssl.create_default_context()
    try:
        smtp: smtplib.SMTP
        if port == 465:
            smtp = smtplib.SMTP_SSL(host, port, context=context, timeout=60)
        else:
            smtp = smtplib.SMTP(host, port, timeout=60)
        with smtp:
            if port != 465:
                smtp.starttls(context=context)
            if user:
                smtp.login(user, password)
            return _send_each(smtp, sender, digests)
    except smtplib.SMTPException as exc:
        # The server's answer can quote an address, so only its code is repeated.
        code = getattr(exc, "smtp_code", None)
        detail = f" with code {code}" if code else ""
        raise NotifyError(f"the mail server failed{detail} ({type(exc).__name__})") from None


def _send_each(smtp: smtplib.SMTP, sender: str, digests: list[Digest]) -> int:
    sent = 0
    for number, digest in enumerate(digests, start=1):
        message = EmailMessage()
        message["Subject"] = digest.subject
        message["From"] = sender
        message["To"] = digest.recipient
        message.set_content(digest.text)
        message.add_alternative(digest.html, subtype="html")
        try:
            smtp.send_message(message)
        except smtplib.SMTPRecipientsRefused:
            log.warning("digest %d of %d: the server refused the address", number, len(digests))
            continue
        sent += 1
        log.info(
            "digest %d of %d: sent %r (%d releases)",
            number,
            len(digests),
            digest.subject,
            len(digest.items),
        )
    if digests and not sent:
        raise NotifyError("the mail server refused every address")
    return sent


def mark_sent(cfg: Config, frequency: str) -> None:
    marks = load_json(cfg.paths.last_digest, {}) or {}
    marks[frequency] = iso(datetime.now(UTC))
    save_json(cfg.paths.last_digest, marks)


def write_previews(cfg: Config, digests: list[Digest]) -> list[str]:
    cfg.paths.preview.mkdir(parents=True, exist_ok=True)
    written = []
    for index, digest in enumerate(digests):
        path = cfg.paths.preview / f"email-{digest.frequency}-{index}.html"
        path.write_text(digest.html, encoding="utf-8")
        text_path = path.with_suffix(".txt")
        text_path.write_text(digest.text, encoding="utf-8")
        written.append(str(path))
    return written


def run_notify(
    cfg: Config,
    *,
    frequency: str = "daily",
    dry_run: bool = False,
    force: bool = False,
    since: str | None = None,
) -> dict[str, Any]:
    """Entry point used by the CLI and the workflow."""
    if frequency == "weekly" and not force:
        wanted = int(cfg.settings["notify"]["weekly_weekday"])
        today = datetime.now(UTC).weekday()
        if today != wanted:
            log.info("weekly digest only runs on weekday %d (today is %d)", wanted, today)
            return {"frequency": frequency, "digests": 0, "sent": 0, "skipped": "wrong weekday"}

    store = Store.load(cfg)
    items = retained_for(store, cfg)
    digests = build_digests(cfg, items, frequency=frequency, since=since)

    if not digests:
        if not cfg.subscribers:
            log.info("subscribers.yaml is empty - nothing to send")
        return {"frequency": frequency, "digests": 0, "sent": 0}

    if dry_run:
        paths = write_previews(cfg, digests)
        log.info("dry run - wrote %d preview(s): %s", len(paths), ", ".join(paths))
        return {"frequency": frequency, "digests": len(digests), "sent": 0, "previews": paths}

    sent = send(digests)
    mark_sent(cfg, frequency)
    return {"frequency": frequency, "digests": len(digests), "sent": sent}
