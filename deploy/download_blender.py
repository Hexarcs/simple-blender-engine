#!/usr/bin/env python3
"""Chunked Blender downloader using curl over IPv4.

Each 16 MiB block is downloaded independently to its own file. A failed block
is fetched again from scratch; completed blocks are never discarded. After all
blocks are complete the archive is assembled and verified by SHA-256.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import time
from pathlib import Path

URL = "https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz"
TOTAL_SIZE = 377_929_956
EXPECTED_SHA256 = "dcdc3eca6c9825bb35a8033b689c053f3cb5a9b0cd2a61b2eac2a49436b4ad3d"
CHUNK_SIZE = 16 * 1024 * 1024

HOME = Path.home()
OUT = HOME / "blender-4.5.9-linux-x64.tar.xz"
PARTS = HOME / "blender_download_parts"


def log(message: str) -> None:
    print(message, flush=True)


def fetch_chunk(index: int, start: int, end: int) -> Path:
    expected = end - start + 1
    part = PARTS / f"part_{index:02d}"

    if part.exists() and part.stat().st_size == expected:
        log(f"[part {index:02d}] já completo ({expected} bytes)")
        return part

    part.unlink(missing_ok=True)
    attempts = 0
    while True:
        attempts += 1
        if attempts > 1:
            time.sleep(min(30, 5 * attempts))
        log(
            f"[part {index:02d}] tentativa {attempts}: "
            f"bytes {start}-{end} ({expected} bytes)"
        )
        command = [
            "curl",
            "-4",
            "--http2",
            "-L",
            "--fail",
            "--silent",
            "--show-error",
            "--connect-timeout", "20",
            "--max-time", "900",
            "--retry", "5",
            "--retry-delay", "5",
            "--retry-all-errors",
            "-r", f"{start}-{end}",
            "-o", str(part),
            URL,
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        size = part.stat().st_size if part.exists() else 0
        if result.returncode == 0 and size == expected:
            log(f"[part {index:02d}] OK ({size} bytes, HTTP/2 IPv4)")
            return part
        log(
            f"[part {index:02d}] falhou rc={result.returncode} size={size}; "
            f"{result.stderr.strip()[-500:]}"
        )
        part.unlink(missing_ok=True)


def main() -> int:
    PARTS.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)

    chunks: list[tuple[int, int]] = []
    start = 0
    index = 0
    while start < TOTAL_SIZE:
        end = min(start + CHUNK_SIZE, TOTAL_SIZE) - 1
        chunks.append((start, end))
        start = end + 1
        index += 1

    log(f"Blender 4.5.9: {TOTAL_SIZE} bytes em {len(chunks)} blocos via curl IPv4/HTTP2")

    parts: list[Path] = []
    for index, (start, end) in enumerate(chunks):
        parts.append(fetch_chunk(index, start, end))

    log("montando arquivo final e calculando SHA-256...")
    digest = hashlib.sha256()
    with OUT.open("wb") as output:
        for part in parts:
            with part.open("rb") as source:
                shutil.copyfileobj(source, output)
            digest.update(part.read_bytes())

    actual_size = OUT.stat().st_size
    actual_sha = digest.hexdigest()
    log(f"tamanho final: {actual_size} bytes")
    log(f"SHA-256: {actual_sha}")
    if actual_size != TOTAL_SIZE:
        log(f"ERRO: tamanho diferente de {TOTAL_SIZE}")
        return 2
    if actual_sha != EXPECTED_SHA256:
        log(f"ERRO: SHA-256 diferente de {EXPECTED_SHA256}")
        return 3

    for part in parts:
        part.unlink(missing_ok=True)
    try:
        PARTS.rmdir()
    except OSError:
        pass
    log("DOWNLOAD_COMPLETE_AND_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
