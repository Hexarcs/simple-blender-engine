#!/usr/bin/env bash
set -euo pipefail

BASE="/renderizacoes/cubo_cavaleiro"
FRAMES="$BASE/frames"
BLENDER="/usr/local/bin/blender"
FPS=24
EXPECTED_FRAMES=96

mkdir -p "$FRAMES"
rm -f "$FRAMES"/frame_*.png
rm -f "$BASE/cube_orbit.mp4"

echo "[render] iniciando $(date -Is)"
echo "[render] host: $(hostname); usuário: $(whoami)"
echo "[render] cena: $BASE/scene.blend"
echo "[render] frames: $FRAMES"

"$BLENDER" -b "$BASE/scene.blend" -o "$FRAMES/frame_" -a

COUNT=$(find "$FRAMES" -maxdepth 1 -type f -name 'frame_*.png' | wc -l)
echo "[render] frames gerados: $COUNT"
if [ "$COUNT" -ne "$EXPECTED_FRAMES" ]; then
    echo "ERRO: esperava $EXPECTED_FRAMES frames, encontrei $COUNT" >&2
    exit 2
fi

echo "[render] codificando MP4 com ffmpeg..."
ffmpeg -hide_banner -loglevel error -y \
    -framerate "$FPS" \
    -start_number 1 \
    -i "$FRAMES/frame_%04d.png" \
    -c:v libx264 -preset medium -crf 18 \
    -pix_fmt yuv420p -movflags +faststart -an \
    "$BASE/cube_orbit.mp4"

test -s "$BASE/cube_orbit.mp4"
echo "[render] MP4: $BASE/cube_orbit.mp4"
ls -lh "$BASE/cube_orbit.mp4"
echo "[render] concluído $(date -Is)"
