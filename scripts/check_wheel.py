"""Prove that the installed package works: call all three tools through a real MCP client.

Run it with the Python of an environment that holds the built wheel and nothing else, and
with -I, so that neither this checkout nor its data can be picked up by accident:

    uv build && uv venv proof && uv pip install --python proof dist/*.whl
    proof/bin/python -I scripts/check_wheel.py downloaded
    HTTPS_PROXY=http://127.0.0.1:9 proof/bin/python -I scripts/check_wheel.py cached
    HTTPS_PROXY=http://127.0.0.1:9 proof/bin/python -I scripts/check_wheel.py bundled

The argument is where the answers must come from. Taking the network away is up to the
caller; for the offline cases the script checks that it is really gone. It starts
`release-radar-mcp` as a subprocess and speaks to it over stdio, as an MCP host does.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import os
import sys
import sysconfig
import tempfile
from pathlib import Path

import requests
from mcp import Client
from mcp.client.stdio import StdioServerParameters, stdio_client

SITE = "https://kagamashi.github.io/release-radar"
TOOLS = {"list_tools", "get_latest_release", "check_version"}
# For one server process answering three questions. It takes a few seconds.
TIMEOUT = 120
PIPELINE_ONLY = ("anthropic", "bleach", "bs4", "feedparser", "jinja2", "markdown", "PIL")


def check(condition: bool, what: str) -> None:
    print(f"  {'ok' if condition else 'FAILED'}: {what}")
    if not condition:
        raise SystemExit(1)


def check_environment() -> Path:
    """Nothing but the package, from site-packages. Returns its directory."""
    package = Path(importlib.util.find_spec("release_radar_mcp").origin).parent
    check("site-packages" in package.parts, f"the package is the installed one ({package})")
    extra = [m for m in PIPELINE_ONLY if importlib.util.find_spec(m)]
    check(not extra, f"no pipeline dependency is installed {extra or ''}")
    check(
        importlib.util.find_spec("freshener.sources") is None, "the scrapers are not in the wheel"
    )
    return package


def network_is_up() -> bool:
    # Through the library the server uses, so a proxy setting counts for both.
    try:
        requests.head(f"{SITE}/data/status.json", timeout=10)
    except requests.RequestException:
        return False
    return True


def cache_dir(home: Path) -> Path:
    """Where the server must keep its cache for a user whose home directory this is.

    Spelled out here instead of asking the package, so that a mistake in the package shows.
    """
    parents = {"win32": home, "darwin": home / "Library" / "Caches"}
    return parents.get(sys.platform, home / ".cache") / "release-radar-mcp"


def user_environment(home: Path) -> dict[str, str]:
    """The environment of an ordinary user: none of the settings that move things."""
    settings = ("RELEASE_RADAR_", "FRESHENER_", "XDG_")
    env = {k: v for k, v in os.environ.items() if not k.startswith(settings)}
    # A TTL of zero makes the server try the network even right after a download.
    env["RELEASE_RADAR_CATALOG_TTL_HOURS"] = "0"
    env["LOCALAPPDATA" if sys.platform == "win32" else "HOME"] = str(home)
    return env


async def ask(home: Path, log: Path) -> dict[str, object]:
    """One server process, every tool called once."""
    suffix = ".exe" if os.name == "nt" else ""
    server = StdioServerParameters(
        command=str(Path(sysconfig.get_path("scripts")) / f"release-radar-mcp{suffix}"),
        args=["--verbose"],
        env=user_environment(home),
    )
    answers: dict[str, object] = {}
    failure = ""  # raised after the client has closed, or it is buried in its traceback
    with log.open("w", encoding="utf-8") as errlog:
        async with Client(stdio_client(server, errlog=errlog)) as client:
            answers["names"] = {t.name for t in (await client.list_tools()).tools}
            for name, arguments in (
                ("list_tools", {}),
                ("get_latest_release", {"tool": "hashicorp/terraform"}),
                ("check_version", {"tool": "kubernetes", "version": "1.30.0"}),
            ):
                result = await client.call_tool(name, arguments)
                if result.is_error:
                    failure = f"{name} failed: {result.content[0].text}"
                    break
                answers[name] = result.structured_content
    if failure:
        print(log.read_text(encoding="utf-8"), file=sys.stderr)
        check(False, failure)
    return answers


def check_answers(answers: dict[str, object], status: dict | None, origin: str) -> None:
    check(answers["names"] == TOOLS, "the server offers the three tools")

    tools = answers["list_tools"]["result"]
    versions = {t["id"]: t["latest_version"] for t in tools}
    check(len(tools) > 30 and bool(versions["terraform"]), f"list_tools: {len(tools)} tools")

    def checked_at(source: str) -> str | None:
        # The server keeps no check times when the CDN hands out older releases with them.
        if status is None:
            return None
        entry = status["sources"][source]
        return None if entry["status"] == "error" else entry["checked_at"]

    latest = answers["get_latest_release"]
    check(
        latest["tool_id"] == "terraform" and latest["version"] == versions["terraform"],
        f"get_latest_release: hashicorp/terraform is {latest['version']}",
    )
    check(
        latest["checked_at"] == checked_at("terraform"),
        f"its checked_at is the one in the {origin} data ({latest['checked_at']})",
    )
    verdict = answers["check_version"]
    check(
        verdict["status"] in ("outdated", "end_of_life") and verdict["releases_behind"] > 0,
        f"check_version: Kubernetes 1.30.0 is {verdict['status']}",
    )
    check(verdict["checked_at"] == checked_at("kubernetes"), "its checked_at matches as well")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("source", choices=["downloaded", "cached", "bundled"])
    parser.add_argument(
        "--home",
        type=Path,
        default=Path(tempfile.gettempdir()) / "release-radar-wheel-check",
        help="Stands in for the home directory. 'downloaded' fills the cache in it and "
        "'cached' reads it.",
    )
    args = parser.parse_args()
    print(f"{args.source}, Python {sys.version.split()[0]} on {sys.platform}")
    package = check_environment()

    online = args.source == "downloaded"
    check(network_is_up() is online, f"the network is {'up' if online else 'down'}")

    with tempfile.TemporaryDirectory() as scratch:
        log = Path(scratch) / "server.log"
        home = Path(scratch) / "empty" if args.source == "bundled" else args.home
        home.mkdir(parents=True, exist_ok=True)
        cached = cache_dir(home) / "catalogue.json"
        support = cache_dir(home) / "state" / "eol_cache.json"
        if args.source == "cached":
            check(cached.is_file(), f"there is a cache from an earlier run ({cached})")

        if online:
            cached.unlink(missing_ok=True)
            support.unlink(missing_ok=True)
        try:
            answers = asyncio.run(asyncio.wait_for(ask(home, log), TIMEOUT))
        except TimeoutError:
            print(log.read_text(encoding="utf-8"), file=sys.stderr)
            check(False, f"the server answers within {TIMEOUT} seconds")
        said = log.read_text(encoding="utf-8")

        if args.source == "bundled":
            check("using the snapshot bundled" in said, "the server says it used the snapshot")
            check(not cached.exists(), "the snapshot was not saved as if it were a download")
            status = json.loads((package / "snapshot" / "status.json").read_text(encoding="utf-8"))
        else:
            status = json.loads(cached.read_text(encoding="utf-8"))["status"]
        if args.source == "cached":
            check("using the copy from" in said, "the server says it used the cached copy")
        if online:
            check(f"{SITE}/data/releases.json: downloaded" in said, "the site was read")
            # Three calls with a TTL of zero: the later ones must be conditional.
            check(f"{SITE}/data/releases.json: not modified" in said, "a repeat request got a 304")
            check("release_radar_mcp.remote: could not" not in said, "nothing fell back")

        check_answers(answers, status, args.source)
        # The server survives any error in this lookup, and mentions it only in its log.
        check("EOL lookup for" not in said, "the support lookup did not crash")
        verdict = answers["check_version"]["eol"]
        if online and verdict is None:
            # Somebody else's service. Its absence is allowed, so it is not a failure here.
            check("endoflife.date lookup failed" in said, "endoflife.date did not answer")
            print("  note: so the support verdict is untested")
        elif online:
            check(support.is_file(), "the support dates were cached")
        elif args.source == "cached" and support.is_file():
            check(verdict is not None, "the support verdict came from the cache")


if __name__ == "__main__":
    main()
