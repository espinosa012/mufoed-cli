#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d .venv ]; then
    python3 -m venv .venv
fi

if [ ! -f .venv/bin/textual ]; then
    .venv/bin/pip install -q "textual[syntax]" pyperclip
fi

if [ $# -gt 0 ]; then
    uv run main.py "$1"
else
    uv run main.py
fi
