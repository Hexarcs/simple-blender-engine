#!/usr/bin/env bash
set -u

HOME_DIR="${HOME:?HOME não definido}"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
OUT="$HOME_DIR/blender-4.5.9-linux-x64.tar.xz"
LOG="$HOME_DIR/blender_download.log"
EXIT_FILE="$HOME_DIR/blender_download.exit"
SHA_FILE="$HOME_DIR/blender_download.sha"

rm -f "$EXIT_FILE" "$SHA_FILE"
python3 "$SCRIPT_DIR/download_blender.py" >"$LOG" 2>&1
code=$?
echo "$code" >"$EXIT_FILE"
sha256sum "$OUT" >"$SHA_FILE" 2>&1
exit "$code"
