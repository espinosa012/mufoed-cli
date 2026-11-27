#!/usr/bin/env bash
# Launch vg-notebook from this checkout. All arguments are passed through.
#
# The script runs from the checkout directory, so config.json lives next to the
# code and relative path arguments are resolved against the checkout.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v uv >/dev/null 2>&1; then
    echo "vg-notebook: 'uv' is required but was not found in PATH." >&2
    echo "Install it from https://docs.astral.sh/uv/ (for example: brew install uv)." >&2
    exit 1
fi

cd "$SCRIPT_DIR"
exec uv run vg-notebook "$@"
