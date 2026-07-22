#!/usr/bin/env bash
# One-command install for macOS / Linux.
# Installs both the `undata` CLI and the `undata-mcp` server onto your PATH.
#
#   ./install.sh            # base install
#   ./install.sh --export   # include Parquet export support
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v uv >/dev/null 2>&1; then
    echo "uv is not installed. Get it from https://docs.astral.sh/uv/ then re-run." >&2
    exit 1
fi

target="$here"
if [[ "${1:-}" == "--export" ]]; then
    target="${here}[export]"
fi

echo "Installing undata (CLI + MCP) from $here ..."
uv tool install --force "$target"

echo
echo "Done. Try:"
echo "  undata --help"
echo "  undata dataflows"
echo "  undata-mcp        # start the MCP server on stdio"
