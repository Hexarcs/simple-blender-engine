#!/usr/bin/env python3
"""Adiciona na mesa o cofre partido ("splitpayment") e a pilha de moedas trocadas.

O cofre é dividido em duas metades com uma fenda central; a palavra
"splitpayment" fica na frente, com a fenda entre "split" e "payment".
"""

from __future__ import annotations

import argparse
import math
import sys
import traceback
from pathlib import Path

import bpy  # type: ignore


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


def box(name, dims, loc, material):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    return o


def cyl(name, radius, depth, loc, material, *, vertices=24, rotation=(0, 0, 0)):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rotation
    o.data.materials.append(material)
    return o


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    steel = mat("SafeMetal", "#3A3A42", roughness=0.35, metallic=0.8)
    gold_text = mat("SafeTextGold", "#F0D090", roughness=0.3, metallic=0.6, emission="#C89A4B", strength=0.15)
    coin = bpy.data.materials.get("Coin") or mat("Coin", "#C9A24B", roughness=0.25, metallic=0.95)

    # Mesa: topo em z ~1.06, centro y=-0.4. Cofre à direita (x=1.35).
    cx = 1.35
    base_z = 1.06
    h = 0.6
    # Duas metades com fenda de ~0.05.
    box("Safe_Left", (0.38, 0.55, h), (cx - 0.21, -0.4, base_z + h / 2), steel)
    box("Safe_Right", (0.38, 0.55, h), (cx + 0.21, -0.4, base_z + h / 2), steel)
    # Fenda escura visível (vão central).
    box("Safe_Crack", (0.05, 0.56, h + 0.02), (cx, -0.4, base_z + h / 2), mat("SafeCrack", "#0A0806", roughness=0.9))

    # Dial (mostrador) na frente da metade direita.
    cyl("Safe_Dial", 0.06, 0.04, (cx + 0.21, -0.13, base_z + h / 2), steel, vertices=20, rotation=(math.pi / 2, 0, 0))

    # Texto "splitpayment" na frente, com a fenda entre "split" e "payment".
    if "SplitPaymentText" not in bpy.data.objects:
        tc = bpy.data.curves.new("SplitPaymentText", type="FONT")
        tc.body = "splitpayment"
        tc.align_x = "CENTER"
        tc.align_y = "CENTER"
        tc.size = 0.09
        tc.extrude = 0.02
        to = bpy.data.objects.new("SplitPaymentText", tc)
        bpy.context.scene.collection.objects.link(to)
        to.location = (cx, -0.12, base_z + h / 2)
        to.rotation_euler = (math.pi / 2, 0, 0)
        to.scale = (1, 1, -1)
        to.data.materials.append(gold_text)
    else:
        to = bpy.data.objects["SplitPaymentText"]

    # Pilha de moedas (os valores trocados) à esquerda da mesa.
    for i in range(3):
        cyl(f"CoinPile_{i}", 0.1, 0.025, (-1.3, -0.4, 1.09 + i * 0.025), coin, vertices=32, rotation=(math.pi / 2, 0, 0))

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[safe] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
