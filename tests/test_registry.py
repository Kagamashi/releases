"""server.json, the MCP registry entry, agrees with the package it points at."""

from __future__ import annotations

import json
import re
import tomllib

import pytest
from conftest import REPO_ROOT

from release_radar_mcp import __version__


@pytest.fixture
def entry() -> dict:
    return json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))


@pytest.fixture
def project() -> dict:
    return tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def test_every_version_is_the_code_version(entry: dict) -> None:
    assert entry["version"] == __version__
    assert [p["version"] for p in entry["packages"]] == [__version__]


def test_it_points_at_the_package(entry: dict, project: dict) -> None:
    [package] = entry["packages"]
    assert package["identifier"] == project["name"]
    # `uvx <identifier>` runs the command of the same name, so there must be one.
    assert package["identifier"] in project["scripts"]


def test_the_package_description_names_the_entry(entry: dict, project: dict) -> None:
    """The registry's proof of ownership: this token in the description PyPI serves."""
    readme = (REPO_ROOT / project["readme"]).read_text(encoding="utf-8")
    assert re.findall(r"mcp-name: (\S+)(?=\s)", readme) == [entry["name"]]


def test_the_namespace_has_the_account_name_as_github_spells_it(entry: dict) -> None:
    # The registry grants io.github.<owner>/ to a workflow run and compares it exactly.
    owner = entry["repository"]["url"].split("/")[-2]
    assert owner == "Kagamashi"
    assert entry["name"].startswith(f"io.github.{owner}/")


def test_the_description_fits_and_mentions_the_network(entry: dict) -> None:
    assert len(entry["description"]) <= 100
    assert "Downloads" in entry["description"]
