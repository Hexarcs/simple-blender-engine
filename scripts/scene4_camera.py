#!/usr/bin/env python3
"""Cena 4: câmera drone percorre o laboratório.
Inicia mirando no Bitcoin, passeia pelos elementos e termina na parede com a
frase 'Não use o dinheiro que o Estado imprime'.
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

    cam = next(o for o in bpy.data.objects if o.type == "CAMERA")
    cam.data.lens = 34.0
    if cam.animation_data and cam.animation_data.action:
        cam.animation_data.action = None

    # Percurso: Bitcoin -> baú -> balança -> frascos -> telescópio -> parede da frase.
    keyframes = [
        (1,    (0.0, -1.5, 2.30), (0.0, -3.06, 1.55)),   # Bitcoin
        (130,  (0.0, -1.0, 2.00), (0.0, -3.06, 1.55)),   # push-in no Bitcoin
        (220,  (-3.5, -1.0, 2.60), (-4.3, -2.5, 1.30)),  # baú
        (300,  (-2.5, 2.5, 2.30), (-2.6, 3.8, 1.40)),    # balança (mesa esq.)
        (380,  (2.5, 2.5, 2.30), (2.6, 3.8, 1.30)),      # frascos (mesa dir.)
        (460,  (4.0, -1.5, 2.40), (4.6, -3.5, 1.30)),    # telescópio/bancada
        (total, (0.0, -5.3, 3.10), (0.0, -7.72, 3.05)),  # parede da frase
    ]

    for f in range(1, total + 1):
        t = (f - 1) / fps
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

        bob = 0.10 * math.sin(2 * math.pi * t / 5.0)
        roll = 0.06 * math.sin(2 * math.pi * t / 7.0 + 0.4)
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
    print(f"[scene4cam] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
