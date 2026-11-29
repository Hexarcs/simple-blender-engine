#!/usr/bin/env bash
# Thin wrapper around the project-local Python CLI.
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 is required to run this project." >&2
    exit 1
fi

exec python3 "$PROJECT_DIR/engine/cli.py" "$@"
