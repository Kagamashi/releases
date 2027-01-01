#!/usr/bin/env bash
# Put the MCP registry's own tool in ./mcp-publisher, for linux/amd64 runners.
# The version and its checksum are pinned together: this tool handles the registry login.
set -euo pipefail

version="v1.8.69"
sha256="f750aaa8036cc1073286149f22e1d45a11bbc06b6854b64486d812d24e4217be"
archive="$(mktemp)"

curl -fsSL -o "$archive" \
  "https://github.com/modelcontextprotocol/registry/releases/download/$version/mcp-publisher_linux_amd64.tar.gz"
echo "$sha256  $archive" | sha256sum --check --quiet
tar -xzf "$archive" mcp-publisher
rm -f "$archive"
