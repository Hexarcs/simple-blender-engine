#!/usr/bin/env bash
# Runs on the remote render node. Renders 144 PNGs and encodes the bar MP4.
set -u

BASE="/renderizacoes/cubo_cavaleiro/benchmark_bar_pizza"
SCENE="$BASE/scene_bar_pizza.blend"
FRAMES="$BASE/frames"
VIDEO="$BASE/bar_pizza_remote.mp4"
LOG="$BASE/render.log"
RESULT="$BASE/benchmark_remote.json"
FPS=24
EXPECTED=144

rm -rf "$FRAMES"
mkdir -p "$FRAMES"
rm -f "$VIDEO" "$RESULT"

START=$(date +%s.%N)
/usr/local/bin/blender -noaudio -b "$SCENE" -o "$FRAMES/frame_" -a > "$LOG" 2>&1
RC=$?
END=$(date +%s.%N)
COUNT=$(find "$FRAMES" -maxdepth 1 -type f -name 'frame_*.png' | wc -l)

ENC_START=""
ENC_END=""
if [ "$RC" -eq 0 ] && [ "$COUNT" -eq "$EXPECTED" ]; then
    ENC_START=$(date +%s.%N)
    ffmpeg -hide_banner -loglevel error -y \
        -framerate "$FPS" -start_number 1 \
        -i "$FRAMES/frame_%04d.png" \
        -c:v libx264 -preset medium -crf 18 \
        -pix_fmt yuv420p -movflags +faststart -an \
        "$VIDEO"
    ENC_RC=$?
    ENC_END=$(date +%s.%N)
else
    ENC_RC=99
fi

python3 - "$RESULT" "$START" "$END" "$ENC_START" "$ENC_END" "$ENC_RC" "$RC" "$COUNT" "$VIDEO" <<'PY'
import json
import sys
from pathlib import Path

(result_path, start, end, enc_start, enc_end, enc_rc, rc, count, video) = sys.argv[1:]
render_seconds = float(end) - float(start)
encode_seconds = None
if enc_start and enc_end:
    encode_seconds = float(enc_end) - float(enc_start)
video_path = Path(video)
data = {
    "machine": "remote",
    "hostname": "remote",
    "hardware": "AMD Radeon RX 580 2048SP / Ryzen 5 1600X",
    "resolution": "1280x720",
    "fps": 24,
    "expected_frames": 144,
    "frames_rendered": int(count),
    "render_seconds": round(render_seconds, 3),
    "render_seconds_per_frame": round(render_seconds / 144, 4),
    "blender_exit": int(rc),
    "encode_seconds": round(encode_seconds, 3) if encode_seconds is not None else None,
    "encoded": video_path.is_file() and video_path.stat().st_size > 0,
    "video": str(video_path),
    "video_bytes": video_path.stat().st_size if video_path.is_file() else 0,
    "total_seconds": round(render_seconds + (encode_seconds or 0.0), 3),
}
Path(result_path).write_text(json.dumps(data, indent=2) + "\n")
print(json.dumps(data, indent=2), flush=True)
sys.exit(1 if (int(rc) != 0 or int(count) != 144 or not data["encoded"]) else 0)
PY
