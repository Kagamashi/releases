"""Version normalisation and comparison.

The release store is not a package index. Across the tracked sources a "version" is any of

    v1.17.3                 GitHub tag, the common case
    azure-cli-2.94.0        repo that prefixes every tag with the component name
    langchain==1.7.1        tag written as a pip requirement
    providers-amazon/9.0.0  grouping prefix (already stripped upstream, kept here
                            as a safety net)
    v4.3.0-rc3              pre-release
    2026-12-22-zerobus      an RSS changelog entry, which has no version at all

Only the first five can be ordered. The last one must not be guessed at: an agent
told "you are 4 releases behind" when the tool does not version its changelog has
been given a fact that is not true. Hence `normalize` returns `None` rather than
reaching for something plausible, and every caller is expected to degrade to an
explicit "unknown" instead.
"""

from __future__ import annotations

import re

from packaging.version import InvalidVersion, Version

__all__ = ["compare", "is_comparable", "normalize"]

# "v1.2.3" -> "1.2.3", but never "version-2" -> "ersion-2".
_LEADING_V = re.compile(r"^[vV](?=\d)")
# "azure-cli-2.94.0" -> "2.94.0", "langchain==1.7.1" -> "1.7.1". Greedy over whole
# separated words so a multi-word prefix goes in one pass; the lookahead keeps it
# from eating a leading numeric component. The prefix must not be a version itself:
# transformers' "v4.53.2-Ernie-4.5-preview" is not a 4.5.
# Tried only after the whole string has failed to parse, so a legitimate version
# that happens to contain a separator ("1.0.0-1") is never mangled by it.
_WORD_PREFIX = re.compile(r"^(?![vV]?\d+\.)(?:[A-Za-z0-9][A-Za-z0-9._]*(?:-|==|@))+(?=[vV]?\d)")
# "2026-12-22-lakeflow-designer-updates" - a dated changelog entry, not a version.
_DATE_SLUG = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[-T]|$)")


def normalize(raw: str | None) -> Version | None:
    """Parse a release label into a comparable version, or `None` if it isn't one."""
    text = (raw or "").strip()
    if not text:
        return None
    # A date-stamped slug parses as nothing useful and must not be coerced.
    if _DATE_SLUG.match(text):
        return None
    # "providers-amazon/9.0.0" -> "9.0.0"
    text = text.rsplit("/", 1)[-1]

    for candidate in (text, _WORD_PREFIX.sub("", text, count=1)):
        try:
            return Version(_LEADING_V.sub("", candidate))
        except InvalidVersion:
            continue
    return None


def is_comparable(raw: str | None) -> bool:
    return normalize(raw) is not None


def compare(left: str | None, right: str | None) -> int | None:
    """-1 if left < right, 0 if equal, 1 if left > right; `None` if either is unparseable."""
    a, b = normalize(left), normalize(right)
    if a is None or b is None:
        return None
    if a < b:
        return -1
    return 0 if a == b else 1
