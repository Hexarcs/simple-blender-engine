#!/usr/bin/env python3
"""Cena 2 (Cofre Fendido): herda a cena 1 (decoração já aplicada) e adiciona:
- texto 'splitpayment' + moedas na mesa;
- luz ExchangeGlow;
- personagens de frente (Clotilde<->Tobias, Galvão olha o texto);
- câmera: foca no Galvão, depois POV da cabeça dele olhando o 'splitpayment'.
"""

from __future__ import annotations

import argparse
import math
import sys
import traceback
from pathlib import Path

import bpy  # type: ignore
from mathutils import Matrix, Vector  # type: ignore


def srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def hex_to_linear(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(srgb_to_linear(int(h[i : i + 2], 16) / 255.0) for i in (0, 2, 4))


def mat(name, color, *, roughness=0.5, metallic=0.0, emission=None, strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return m
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(color), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        ec = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if ec is not None:
            ec.default_value = (*hex_to_linear(emission), 1.0)
        es = bsdf.inputs.get("Emission Strength")
        if es is not None:
            es.default_value = strength
    return m


def face_target(obj, target):
    d = Vector(target) - Vector(obj.location)
    if d.length < 1e-6:
        return
    d = d.normalized()
    obj.rotation_euler = (0.0, 0.0, math.atan2(-d.x, d.y))


def look_at(camera, target_pos):
    eye = Vector(camera.location)
    fwd = Vector(target_pos) - eye
    if fwd.length < 1e-6:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    up_ref = Vector((0.0, 0.0, 1.0))
    right = fwd.cross(up_ref)
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    up = right.cross(fwd)
    up.normalize()
    rot = Matrix((right, up, -fwd)).transposed()
    camera.rotation_euler = rot.to_euler()


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    total = scene.frame_end
    gold = mat("SafeTextGold", "#F0D090", roughness=0.3, metallic=0.6, emission="#C89A4B", strength=0.15)
    coin = bpy.data.materials.get("Coin") or mat("Coin", "#C9A24B", roughness=0.25, metallic=0.95)

    # 1. Texto 'splitpayment' (mesma orientação da cena 1: rot pi/2 em X + pi em Z).
    if "SplitPaymentText" not in bpy.data.objects:
        tc = bpy.data.curves.new("SplitPaymentText", type="FONT")
        tc.body = "splitpayment"
        tc.align_x = "CENTER"
        tc.align_y = "CENTER"
        tc.size = 0.12
        tc.extrude = 0.02
        to = bpy.data.objects.new("SplitPaymentText", tc)
        scene.collection.objects.link(to)
        to.data.materials.append(gold)
    to = bpy.data.objects["SplitPaymentText"]
    to.rotation_euler = (math.pi / 2, 0.0, math.pi)
    to.scale = (1.0, 1.0, 1.0)
    to.location = (1.35, -0.4, 1.12)

    # 2. Moedas em pilha sobre o tampo, junto ao texto.
    for i in range(3):
        name = f"CoinPile_{i}"
        if name not in bpy.data.objects:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.1, depth=0.025, location=(1.35, -0.15, 1.08 + i * 0.025))
            o = bpy.context.active_object
            o.name = name
            o.rotation_euler = (math.pi / 2, 0, 0)
            o.data.materials.append(coin)
        else:
            o = bpy.data.objects[name]
            o.location = (1.35, -0.15, 1.08 + i * 0.025)

    # 3. Luz de acento (troca).
    if "ExchangeGlow" not in bpy.data.objects:
        d = bpy.data.lights.new("ExchangeGlow", "POINT")
        d.energy = 320.0
        d.color = (1.0, 0.72, 0.42)
        d.shadow_soft_size = 0.5
        lo = bpy.data.objects.new("ExchangeGlow", d)
        scene.collection.objects.link(lo)
    bpy.data.objects["ExchangeGlow"].location = (0.0, -0.4, 2.0)

    # 4. Frente a frente / Galvão olha o texto.
    tobias = bpy.data.objects["Tobias"]
    clotilde = bpy.data.objects["Clotilde"]
    galvao = bpy.data.objects["Galvao"]
    face_target(clotilde, tobias.location)
    face_target(tobias, clotilde.location)
    face_target(galvao, (1.35, -0.4, 1.12))

    # 5. Câmera: foco no Galvão -> POV da cabeça dele -> olha o texto.
    cam = next(o for o in bpy.data.objects if o.type == "CAMERA")
    cam.data.lens = 35.0
    if cam.animation_data and cam.animation_data.action:
        cam.animation_data.action = None
    galvao_head = Vector((-1.5, -3.0, 1.42))
    text_pos = Vector((1.35, -0.4, 1.12))

    keyframes = [
        (1,   (-1.5, -0.7, 1.85), (-1.5, -3.0, 1.30)),
        (347, (-1.5, -1.1, 1.70), (-1.5, -3.0, 1.35)),
        (348, tuple(galvao_head),  tuple(text_pos)),   # corte para POV
        (total, (-1.25, -2.75, 1.45), tuple(text_pos)),
    ]
    for f, cpos, tpos in keyframes:
        scene.frame_set(f)
        cam.location = cpos
        look_at(cam, tpos)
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
    print(f"[scene2] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
