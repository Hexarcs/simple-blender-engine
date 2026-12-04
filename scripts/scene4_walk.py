#!/usr/bin/env python3
"""Cena 4: faz o Alquimista perambular entre os elementos do laboratório
durante todo o take (movimento + rotação para a direção + balanço de passos).
"""

from __future__ import annotations

import argparse
import math
import sys
import traceback
from pathlib import Path

import bpy  # type: ignore
from mathutils import Vector  # type: ignore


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
    alq = bpy.data.objects["Alquimista"]

    if alq.animation_data and alq.animation_data.action:
        alq.animation_data.action = None

    # Percurso errante visitando os elementos (x, y).
    waypoints = [
        (1,    (0.0, -4.6)),    # escrivaninha
        (70,   (-4.4, -2.6)),   # baú
        (145,  (-4.6, -6.0)),   # caldeirão
        (220,  (-3.0, -7.6)),   # estante de livros
        (300,  (-2.6, 3.8)),    # balança (mesa esquerda)
        (380,  (2.6, 3.8)),     # frascos (mesa direita)
        (460,  (4.6, -3.5)),    # telescópio/bancada
        (530,  (1.5, -3.0)),    # volta
        (total, (0.0, -4.6)),   # escrivaninha
    ]

    for f in range(1, total + 1):
        # Acha o segmento.
        seg = 0
        for i in range(len(waypoints) - 1):
            if waypoints[i][0] <= f <= waypoints[i + 1][0]:
                seg = i
                break
        else:
            seg = len(waypoints) - 2 if f > waypoints[-1][0] else 0
        f0, p0 = waypoints[seg]
        f1, p1 = waypoints[seg + 1]
        raw = (f - f0) / max(1, f1 - f0)
        e = smoothstep(raw)
        x = p0[0] + (p1[0] - p0[0]) * e
        y = p0[1] + (p1[1] - p0[1]) * e

        # Balanço de passos.
        bob = 0.04 * math.sin(2 * math.pi * f / 12.0)
        alq.location = (x, y, bob)

        # Rotação para a direção do próximo waypoint.
        tx, ty = p1
        d = Vector((tx - x, ty - y))
        if d.length > 1e-4:
            d = d.normalized()
            alq.rotation_euler = (0.0, 0.0, math.atan2(-d.x, d.y))

        alq.keyframe_insert(data_path="location", frame=f)
        alq.keyframe_insert(data_path="rotation_euler", frame=f)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[scene4walk] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
