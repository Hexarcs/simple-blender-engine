#!/usr/bin/env python3
"""Cena 3: adiciona um ponto de luz e faz o drone percorrer o salão,
começando pela placa 'PALÁCIO DO GOVERNO' e mostrando o luxo.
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


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    total = scene.frame_end
    fps = 24

    # Ponto de luz extra sobre a mesa (realça o banquete).
    if "TableGlow" not in bpy.data.objects:
        d = bpy.data.lights.new("TableGlow", "POINT")
        d.energy = 320.0
        d.color = (1.0, 0.78, 0.5)
        d.shadow_soft_size = 0.6
        lo = bpy.data.objects.new("TableGlow", d)
        scene.collection.objects.link(lo)
    bpy.data.objects["TableGlow"].location = (0.0, -1.0, 2.6)

    # Câmera drone.
    cam = next(o for o in bpy.data.objects if o.type == "CAMERA")
    cam.data.lens = 18.0
    if cam.animation_data and cam.animation_data.action:
        cam.animation_data.action = None

    # Percurso: placa -> mesa -> lustre/pilares -> piscina.
    keyframes = [
        (1,   (0.0, -2.2, 4.30), (0.0, -4.55, 4.00)),   # placa PALÁCIO DO GOVERNO
        (130, (0.0, -2.7, 4.15), (0.0, -4.55, 4.00)),   # push-in na placa
        (270, (-2.8, -0.6, 2.90), (-2.0, -1.0, 1.50)),  # mesa (lado esquerdo)
        (410, (2.8, 0.6, 2.70), (0.6, -0.6, 1.50)),     # mesa/lustre (lado direito)
        (total, (0.0, 4.0, 2.40), (0.0, 2.0, 1.20)),    # piscina
    ]

    for f in range(1, total + 1):
        t = (f - 1) / fps
        # Acha o segmento e interpola pos/target.
        seg = 0
        for i in range(len(keyframes) - 1):
            if keyframes[i][0] <= f <= keyframes[i + 1][0]:
                seg = i
                break
        else:
            seg = len(keyframes) - 2 if f > keyframes[-1][0] else 0
        f0, p0, t0 = keyframes[seg]
        f1, p1, t1 = keyframes[seg + 1]
        raw = (f - f0) / max(1, f1 - f0)
        e = smoothstep(raw)
        pos = Vector(p0) + (Vector(p1) - Vector(p0)) * e
        tgt = Vector(t0) + (Vector(t1) - Vector(t0)) * e

        # Drone: flutuação + bank.
        bob = 0.12 * math.sin(2 * math.pi * t / 4.8)
        roll = 0.07 * math.sin(2 * math.pi * t / 6.5 + 0.4)
        pos = Vector((pos.x, pos.y, pos.z + bob))
        cam.location = pos
        drone_look_at(cam, tgt, roll)
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[scene3cam] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
