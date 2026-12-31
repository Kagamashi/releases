"""`release-radar-mcp` - run the MCP server over stdio or Streamable HTTP."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="release-radar-mcp",
        description=(
            "Release Radar as an MCP server. With no arguments it speaks stdio, which "
            "is what Claude Code, Claude Desktop and the IDE extensions launch."
        ),
    )
    parser.add_argument("--version", action="version", version=f"release-radar-mcp {__version__}")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="stdio (default) for a local host; streamable-http to serve it on a port.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="streamable-http only.")
    parser.add_argument("--port", type=int, default=8000, help="streamable-http only.")
    parser.add_argument(
        "--root",
        default=None,
        help="Project root to read sources.yaml and docs/data from (default: the repository).",
    )
    parser.add_argument(
        "--allow-live",
        action="store_true",
        help=(
            "Permit live upstream lookups for tools absent from the catalogue. "
            "Off by default: it turns an offline server into one that makes network "
            "calls on a caller's behalf."
        ),
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    # Set before importing .server: the module builds its Catalog at import time,
    # and FRESHENER_ROOT is how freshener.config locates the project.
    if args.root:
        os.environ["FRESHENER_ROOT"] = args.root
    if args.allow_live:
        os.environ["RELEASE_RADAR_ALLOW_LIVE"] = "1"

    # stdout is the wire on stdio - every log record must go to stderr.
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)-7s %(name)s: %(message)s",
        stream=sys.stderr,
    )

    from .server import mcp

    if args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        mcp.run()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
