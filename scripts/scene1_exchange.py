#!/usr/bin/env python3
"""Ajusta a cena 1 (Cofre Fendido):
1. Clotilde e Tobias ficam de frente um para o outro;
2. Câmera drone orbitando para capturar os dois de perfil;
3. Luz de acento quente sobre o balcão;
4. Braços/mãos animados como se trocassem algo (alcançam, alternando).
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


def face_target(obj, target):
    """Orienta o boneco (forward = +Y local) para o alvo, mantendo +Z em pé."""
    d = Vector(target) - Vector(obj.location)
    if d.length < 1e-6:
        return
    # forward após rotação Z = (-sin a, cos a) = d normalizado
    d = d.normalized()
    a = math.atan2(-d.x, d.y)
    obj.rotation_euler = (0.0, 0.0, a)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    total = scene.frame_end
    fps = 24

    tobias = bpy.data.objects["Tobias"]
    clotilde = bpy.data.objects["Clotilde"]

    # 1. Frente a frente.
    face_target(clotilde, tobias.location)
    face_target(tobias, clotilde.location)

    # 2. Câmera drone (perfil): órbita ampla ao redor do ponto médio dos dois.
    cam = next(o for o in bpy.data.objects if o.type == "CAMERA")
    cam.data.lens = 24.0
    if cam.animation_data and cam.animation_data.action:
        cam.animation_data.action = None
    mid = Vector(((tobias.location.x + clotilde.location.x) / 2,
                  (tobias.location.y + clotilde.location.y) / 2,
                  1.2))
    for f in range(1, total + 1):
        t = (f - 1) / fps
        theta = 1.35 * math.sin(2 * math.pi * t / 18.0)   # varredura ±77°
        r = 3.4 + 0.25 * math.sin(2 * math.pi * t / 9.0 + 0.7)
        x = r * math.sin(theta)
        y = r * math.cos(theta)
        z = 1.6 + 0.18 * math.sin(2 * math.pi * t / 5.0)
        roll = 0.10 * math.sin(2 * math.pi * t / 7.0 + 0.4)
        cam.location = (x, y, z)
        drone_look_at(cam, mid, roll)
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    # 3. Luz de acento quente sobre o balcão (área da troca).
    if "ExchangeGlow" not in bpy.data.objects:
        ldata = bpy.data.lights.new("ExchangeGlow", "POINT")
        ldata.energy = 320.0
        ldata.color = (1.0, 0.72, 0.42)
        ldata.shadow_soft_size = 0.5
        lo = bpy.data.objects.new("ExchangeGlow", ldata)
        scene.collection.objects.link(lo)
    bpy.data.objects["ExchangeGlow"].location = (0.0, -0.4, 2.0)

    # 4. Braços/mãos (alcançam e recolhem, alternando entre os dois).
    for char, phase in (("Tobias", 0.0), ("Clotilde", math.pi)):
        parts = []
        for side in ("+0.28", "-0.28"):
            arm = bpy.data.objects.get(f"{char}_Braco_{side}")
            hand = bpy.data.objects.get(f"{char}_Mao_{side}")
            if hand is not None:
                parts.append((arm, hand, hand.location.x, hand.location.z))
        for f in range(1, total + 1):
            t = (f - 1) / fps
            s = math.sin(2 * math.pi * t / 9.0 + phase)
            reach = 0.28 * s
            swing = 0.5 * s
            lift = 0.12 * max(0.0, s)
            for arm, hand, hx, hz in parts:
                if hand is not None:
                    hand.location = (hx, reach, hz + lift)
                    hand.keyframe_insert(data_path="location", frame=f)
                if arm is not None:
                    arm.rotation_euler = (swing, 0.0, 0.0)
                    arm.keyframe_insert(data_path="rotation_euler", frame=f)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[scene1] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
