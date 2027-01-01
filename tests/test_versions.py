from __future__ import annotations

import pytest

from release_radar_mcp.versions import compare, is_comparable, normalize


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("v1.17.3", "1.17.3"),
        ("1.17.3", "1.17.3"),
        ("V2.0.0", "2.0.0"),
        # Component-prefixed tags, as several tracked repos publish them.
        ("azure-cli-2.94.1", "2.94.1"),
        ("airflow-helm-chart-1.21.0", "1.21.0"),
        ("langchain==1.7.1", "1.7.1"),
        ("terraform-provider-azurerm@5.15.0", "5.15.0"),
        # Grouping prefix that the GitHub adapter normally strips already.
        ("providers-amazon/9.0.0", "9.0.0"),
        # Pre-releases stay comparable, and stay below their final.
        ("v4.3.0-rc3", "4.3.0rc3"),
        ("  v1.2.3  ", "1.2.3"),
    ],
)
def test_normalize_parses_real_tag_shapes(raw: str, expected: str) -> None:
    parsed = normalize(raw)
    assert parsed is not None
    assert str(parsed) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        None,
        # Dated changelog entries: an RSS source with no version at all. These must
        # never be coerced into something comparable.
        "2026-12-22-zerobus",
        "2026-12-29-lakeflow-designer-updates-for-december-29-2026",
        "2026-11-30T00:00:00Z",
        "latest",
        "stable",
        # A version in front is not a component name: these are not 4.5 and 20260801.
        "v4.53.2-Ernie-4.5-preview",
        "v1.18.0-nightly-20260801",
    ],
)
def test_normalize_refuses_what_is_not_a_version(raw: str | None) -> None:
    assert normalize(raw) is None
    assert is_comparable(raw) is False


def test_compare_orders_versions() -> None:
    assert compare("1.16.0", "v1.17.3") == -1
    assert compare("v1.17.3", "1.17.3") == 0
    assert compare("2.0.0", "v1.17.3") == 1
    # A pre-release sorts below its final release.
    assert compare("v4.3.0-rc3", "v4.3.0") == -1


def test_compare_is_none_when_either_side_is_not_a_version() -> None:
    assert compare("1.0.0", "2026-12-22-zerobus") is None
    assert compare("2026-12-22-zerobus", "1.0.0") is None
    assert compare("", "1.0.0") is None


def test_numeric_leading_word_is_treated_as_prefix_not_version() -> None:
    # "7-zip-22.01" is version 22.01 of 7-zip, not version 7. (packaging
    # normalises the leading zero away, hence 22.1.)
    assert str(normalize("7-zip-22.01")) == "22.1"


def test_a_separator_inside_a_real_version_is_left_alone() -> None:
    # The prefix strip is a fallback, so "1.0.0-1" is not truncated to "1".
    assert compare("1.0.0-1", "1.0.0") == 1
    assert compare("1.0.0-1", "1.0.1") == -1
