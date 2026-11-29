#!/usr/bin/env python3
"""Render the forest benchmark locally and record timings."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine.blender import blender_environment, find_blender_executable

HERE = Path(__file__).resolve().parent
SCENE = HERE / "scene_forest.blend"
OUT = HERE / "output" / "local"
FRAMES = OUT / "frames"
VIDEO = OUT / "forest_local.mp4"
RESULT = OUT / "benchmark_local.json"
LOG = OUT / "render.log"
FPS = 24
EXPECTED = 120


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(FRAMES, ignore_errors=True)
    FRAMES.mkdir(parents=True, exist_ok=True)
    for path in (VIDEO, RESULT):
        path.unlink(missing_ok=True)

    blender = find_blender_executable()
    if blender is None:
        raise SystemExit("Blender local não encontrado")
    ffmpeg = shutil.which("ffmpeg")
    started_wall = datetime.now().isoformat(timespec="seconds")

    command = [
        str(blender),
        "-noaudio",
        "-b",
        str(SCENE),
        "-o",
        str(FRAMES / "frame_"),
        "-a",
    ]
    started = time.monotonic()
    with LOG.open("w") as log:
        result = subprocess.run(
            command,
            cwd=HERE,
            env=blender_environment(),
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    render_seconds = time.monotonic() - started
    count = len(list(FRAMES.glob("frame_*.png")))

    encode_seconds = None
    encoded = False
    if result.returncode == 0 and count == EXPECTED and ffmpeg:
        enc_started = time.monotonic()
        enc = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-framerate",
                str(FPS),
                "-start_number",
                "1",
                "-i",
                str(FRAMES / "frame_%04d.png"),
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-an",
                str(VIDEO),
            ],
            capture_output=True,
            text=True,
        )
        encode_seconds = time.monotonic() - enc_started
        encoded = enc.returncode == 0 and VIDEO.is_file() and VIDEO.stat().st_size > 0

    data = {
        "machine": "local",
        "hostname": "local",
        "hardware": "AMD Ryzen 3 3200G / Radeon Vega integrada",
        "started": started_wall,
        "blender": str(blender),
        "resolution": "1280x720",
        "fps": FPS,
        "expected_frames": EXPECTED,
        "frames_rendered": count,
        "render_seconds": round(render_seconds, 3),
        "render_seconds_per_frame": round(render_seconds / EXPECTED, 4),
        "blender_exit": result.returncode,
        "encode_seconds": round(encode_seconds, 3) if encode_seconds is not None else None,
        "encoded": encoded,
        "video": str(VIDEO),
        "video_bytes": VIDEO.stat().st_size if VIDEO.is_file() else 0,
        "total_seconds": round(
            render_seconds + (encode_seconds or 0.0), 3
        ),
    }
    RESULT.write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(data, indent=2), flush=True)
    if result.returncode != 0 or count != EXPECTED or not encoded:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
