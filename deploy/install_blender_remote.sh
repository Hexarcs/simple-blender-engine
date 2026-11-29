#!/usr/bin/env bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "ERRO: execute com sudo: sudo bash $0" >&2
    exit 1
fi

TARGET_USER="${SUDO_USER:?Execute com sudo a partir do usuário dono do staging}"
TARGET_HOME="$(getent passwd "$TARGET_USER" | cut -d: -f6)"
TARGET_GROUP="$(id -gn "$TARGET_USER")"
STAGE="$TARGET_HOME/cube_orbit_render_stage"
ARCHIVE="$TARGET_HOME/blender-4.5.9-linux-x64.tar.xz"
INSTALL_DIR="/opt/blender-4.5.9-linux-x64"
BIN_LINK="/usr/local/bin/blender"
DEST="/renderizacoes/cubo_cavaleiro"

if [ ! -f "$ARCHIVE" ]; then
    echo "ERRO: arquivo não encontrado: $ARCHIVE" >&2
    exit 1
fi
if [ ! -f "$STAGE/scene.blend" ] || [ ! -f "$STAGE/render.sh" ] || [ ! -f "$STAGE/tools/video_blender.py" ]; then
    echo "ERRO: staging incompleto em $STAGE" >&2
    exit 1
fi
if [ -e "$INSTALL_DIR" ] || [ -e "$BIN_LINK" ]; then
    echo "ERRO: já existe $INSTALL_DIR ou $BIN_LINK; abortando sem sobrescrever." >&2
    exit 1
fi
if [ -e "$DEST" ]; then
    echo "ERRO: $DEST já existe; abortando sem sobrescrever." >&2
    exit 1
fi

echo "[setup] validando arquivo do Blender..."
tar -tJf "$ARCHIVE" >/dev/null

echo "[setup] extraindo Blender em /opt..."
tar -xJf "$ARCHIVE" -C /opt
test -x "$INSTALL_DIR/blender"
ln -s "$INSTALL_DIR/blender" "$BIN_LINK"

echo "[setup] criando /renderizacoes/cubo_cavaleiro..."
mkdir -p "$DEST/frames" "$DEST/tools"
install -m 0644 "$STAGE/scene.blend" "$DEST/scene.blend"
install -m 0755 "$STAGE/render.sh" "$DEST/render.sh"
install -m 0755 "$STAGE/tools/video_blender.py" "$DEST/tools/video_blender.py"
chown -R "$TARGET_USER:$TARGET_GROUP" "$DEST"

echo "[setup] limpando staging e arquivo temporário..."
rm -rf "$STAGE"
rm -f "$ARCHIVE"

echo "[setup] verificação:"
/usr/local/bin/blender --version | head -2
ls -ld "$INSTALL_DIR" "$BIN_LINK" "$DEST"
echo "[setup] concluído."
