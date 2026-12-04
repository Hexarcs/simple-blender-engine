#!/usr/bin/env python3
"""Cena 4 (laboratório do alquimista): aumenta a decoração.
Adiciona: tapete, lustre, velas, potes na estante, pilha de livros, globo,
barris, braseiro, plantas e estandartes laterais.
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


def mat(name, color, *, roughness=0.6, metallic=0.0, emission=None, strength=0.0):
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


def ico(name, radius, loc, material):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def torus(name, major, minor, loc, material, *, rotation=(0, 0, 0)):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=32, minor_segments=8, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rotation
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    gold = bpy.data.materials.get("Gold") or mat("Gold", "#C9A24B", roughness=0.3, metallic=0.9)
    wood = mat("WoodDark4", "#4A2C18", roughness=0.7)
    metal_dark = mat("MetalDark4", "#2A2118", roughness=0.5, metallic=0.6)
    cloth = mat("ClothDark4", "#5A1F24", roughness=0.9)
    rug = mat("Rug4", "#4A2A1E", roughness=0.95)
    candle_wax = mat("CandleWax4", "#F5E9D0", roughness=0.5)
    candle = mat("Candle4", "#FFF2C8", roughness=0.4, emission="#FFE9A8", strength=3.0)
    glass_g = mat("GlassGreen4", "#2E6B3A", roughness=0.2, metallic=0.1)
    glass_b = mat("GlassBlue4", "#2E4E6B", roughness=0.2, metallic=0.1)
    glass_r = mat("GlassRed4", "#7A2E2E", roughness=0.2, metallic=0.1)
    ember = mat("Ember4", "#FF6A1F", roughness=0.9, emission="#FF5A1F", strength=4.0)
    plant = mat("PlantGreen4", "#3F6A2E", roughness=0.8)
    plant2 = mat("PlantGreenLight4", "#4E7A35", roughness=0.8)
    clay = mat("Clay4", "#6E4E2E", roughness=0.85)
    book = mat("Book4", "#5A3A22", roughness=0.7)

    # 1. Tapete central (na frente da escrivaninha).
    box("Rug4", (5.0, 3.6, 0.04), (0, 0.6, 0.02), rug)

    # 2. Lustre pendurado sobre a escrivaninha.
    cyl("Chandelier4_Chain", 0.03, 1.4, (0, -4.5, 5.6), metal_dark, vertices=8)
    torus("Chandelier4_Ring", 0.55, 0.04, (0, -4.5, 4.9), gold, rotation=(math.pi / 2, 0, 0))
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        ico(f"Chandelier4_Flame_{a:.0f}", 0.05, (0.55 * math.cos(a), -4.5 + 0.55 * math.sin(a), 4.9), candle)

    # 3. Velas (2) sobre a escrivaninha.
    for cx in (0.6, -0.6):
        cyl(f"DeskCandle_{cx}_Holder", 0.05, 0.07, (cx, -3.2, 1.07), gold, vertices=16)
        cyl(f"DeskCandle_{cx}_Body", 0.03, 0.15, (cx, -3.2, 1.18), candle_wax, vertices=12)
        ico(f"DeskCandle_{cx}_Flame", 0.04, (cx, -3.2, 1.28), candle)

    # 4. Potes coloridos (3) na prateleira superior da estante.
    for i, (px, gm) in enumerate(((-5.3, glass_g), (-4.5, glass_b), (-3.7, glass_r))):
        cyl(f"ShelfJar4_{i}", 0.09, 0.3, (px, -7.75, 4.55), gm, vertices=16)

    # 5. Pilha de livros (3) no chão.
    for i, (bx, by, bz) in enumerate(((2.0, 1.4, 0.12), (2.1, 1.4, 0.27), (1.9, 1.4, 0.42))):
        box(f"FloorBook4_{i}", (0.6, 0.45, 0.13), (bx, by, bz), book)

    # 6. Globo (astrolábio) sobre a mesa esquerda.
    cyl("Globe4_Stand", 0.12, 0.08, (-2.6, 3.8, 0.98), gold, vertices=20)
    cyl("Globe4_Arm", 0.04, 0.3, (-2.6, 3.8, 1.15), gold, vertices=12)
    ico("Globe4_Sphere", 0.22, (-2.6, 3.8, 1.4), mat("Globe4", "#8A5A30", roughness=0.5))

    # 7. Barris (2) nos cantos da frente.
    cyl("Barrel4_L", 0.45, 1.0, (-5.3, 6.0, 0.5), wood, vertices=24)
    cyl("Barrel4_R", 0.45, 1.0, (5.3, 6.0, 0.5), wood, vertices=24)

    # 8. Braseiro (canto traseiro direito) com brasa.
    cyl("Brazier4_Bowl", 0.4, 0.32, (5.2, -5.8, 0.2), metal_dark, vertices=24)
    ico("Brazier4_Ember", 0.22, (5.2, -5.8, 0.45), ember)
    d = bpy.data.lights.new("Brazier4_Light", "POINT")
    d.energy = 220.0
    d.color = (1.0, 0.5, 0.2)
    d.shadow_soft_size = 0.5
    lo = bpy.data.objects.new("Brazier4_Light", d)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = (5.2, -5.8, 0.7)

    # 9. Plantas (2) na frente.
    for px, py in ((-4.6, 4.6), (4.6, 4.6)):
        cyl(f"Plant4_{px}_Pot", 0.26, 0.42, (px, py, 0.21), clay, vertices=20)
        ico(f"Plant4_{px}_F1", 0.22, (px, py, 0.6), plant)
        ico(f"Plant4_{px}_F2", 0.16, (px, py, 0.74), plant2)
        ico(f"Plant4_{px}_F3", 0.12, (px, py, 0.84), plant)

    # 10. Estandartes laterais (2) nas paredes.
    for sx, rotz in ((-5.95, math.pi / 2), (5.95, -math.pi / 2)):
        box(f"SideBanner4_{sx}", (1.6, 0.06, 2.4), (sx, -2.0, 3.4), cloth)
        box(f"SideBanner4_{sx}_Trim", (1.7, 0.07, 0.08), (sx, -2.0, 4.62), gold)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[scene4] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
