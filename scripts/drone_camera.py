#!/usr/bin/env python3
"""Aplica uma câmera "drone" (flutua + balança + varre em panorama) à cena.

Substitui a animação da câmera existente por um voo de drone suave:
- varredura horizontal em arco (panorama);
- flutuação vertical (bob);
- leve inclinação/rolagem (bank), como um drone pairando.

Uso:
    blender -b cena1.blend --python scripts/drone_camera.py -- --out cena1_drone.blend
"""

from __future__ import annotations

import argparse
import math
import sys
import traceback
from pathlib import Path

import bpy  # type: ignore
from mathutils import Matrix, Vector  # type: ignore


def drone_look_at(camera, target, roll):
    """Orienta a câmera para o alvo com uma rolagem (bank) em torno do eixo óptico."""
    eye = Vector(camera.location)
    fwd = Vector(target) - eye
    if fwd.length < 1e-6:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    up_world = Vector((0.0, 0.0, 1.0))
    right = fwd.cross(up_world)
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    up = right.cross(fwd)
    up.normalize()

    c = math.cos(roll)
    s = math.sin(roll)
    right_r = right * c + up * s
    up_r = -right * s + up * c

    rot = Matrix((right_r, up_r, -fwd)).transposed()
    camera.rotation_euler = rot.to_euler()


def find_camera():
    cams = [o for o in bpy.data.objects if o.type == "CAMERA"]
    if not cams:
        raise RuntimeError("nenhuma câmera no .blend")
    return cams[0]


def apply_drone(scene, camera, total):
    fps = 24
    if camera.animation_data and camera.animation_data.action:
        camera.animation_data.action = None

    for f in range(1, total + 1):
        t = (f - 1) / fps
        # Panorama: varredura lateral em arco (ida e volta).
        theta = 0.65 * math.sin(2 * math.pi * t / 14.0)
        # Respiração do raio (aproxima/afasta suavemente).
        radius = 3.6 + 0.35 * math.sin(2 * math.pi * t / 9.0 + 0.8)
        x = radius * math.sin(theta)
        y = radius * math.cos(theta)
        # Flutuação vertical.
        z = 1.6 + 0.22 * math.sin(2 * math.pi * t / 4.8)
        # Rolagem de drone (bank).
        roll = 0.12 * math.sin(2 * math.pi * t / 7.0 + 0.5)

        # Alvo com leve deriva para sensação de varredura.
        tx = 0.2 * math.sin(2 * math.pi * t / 12.0)
        ty = -0.2
        tz = 1.2

        camera.location = (x, y, z)
        drone_look_at(camera, (tx, ty, tz), roll)
        camera.keyframe_insert(data_path="location", frame=f)
        camera.keyframe_insert(data_path="rotation_euler", frame=f)
    print(f"[drone] {total} frames animados em {camera.name}")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    camera = find_camera()
    total = scene.frame_end
    apply_drone(scene, camera, total)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[drone] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
