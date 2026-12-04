#!/usr/bin/env python3
"""Cena 3 (banquete + piscina):
1. vira as 3 mulheres da piscina (Mulher3/4/5) para a mesa;
2. decora o salão: estandartes, janelas, velas, plantas, lustre, vasos, tapete.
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


def cone(name, radius, depth, loc, material, *, vertices=24):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=0.0, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    return o


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    # 1. Virar as 3 mulheres da piscina para a mesa (alvo sobre a mesa).
    table_target = (0.0, -1.0, 1.0)
    for name in ("Mulher3", "Mulher4", "Mulher5"):
        o = bpy.data.objects.get(name)
        if o is not None:
            from mathutils import Vector
            d = Vector(table_target) - Vector(o.location)
            if d.length > 1e-6:
                d = d.normalized()
                o.rotation_euler = (0.0, 0.0, math.atan2(-d.x, d.y))

    gold = bpy.data.materials.get("Gold") or mat("Gold", "#C9A24B", roughness=0.3, metallic=0.9)
    cloth = mat("BannerCloth", "#7A1F2B", roughness=0.9)
    cloth_gold = mat("BannerTrim", "#C9A24B", roughness=0.5, metallic=0.6)
    marble_dark = mat("MarbleDark3", "#8A8272", roughness=0.3)
    window_glass = mat("WindowGlass3", "#FFE2B0", roughness=0.2, emission="#FFD9A0", strength=2.0)
    frame = gold
    plant_green = mat("PlantGreen3", "#3F6A2E", roughness=0.8)
    plant_green2 = mat("PlantGreenLight3", "#4E7A35", roughness=0.8)
    clay = mat("Clay3", "#6E4E2E", roughness=0.85)
    candle = mat("Candle3", "#FFF2C8", roughness=0.4, emission="#FFE9A8", strength=3.0)
    rug = mat("RugRed3", "#6E2E22", roughness=0.95)

    # 2. Estandartes (2) na parede de trás (y ~ -4.65).
    for sx in (-2.6, 2.6):
        box(f"Banner_{sx}", (1.3, 0.06, 2.6), (sx, -4.65, 2.8), cloth)
        box(f"Banner_{sx}_TrimTop", (1.5, 0.07, 0.1), (sx, -4.64, 4.15), cloth_gold)
        box(f"Banner_{sx}_TrimBot", (1.5, 0.07, 0.1), (sx, -4.64, 1.45), cloth_gold)
        box(f"Banner_{sx}_TrimL", (0.07, 0.07, 2.6), (sx - 0.72, -4.64, 2.8), cloth_gold)
        box(f"Banner_{sx}_TrimR", (0.07, 0.07, 2.6), (sx + 0.72, -4.64, 2.8), cloth_gold)

    # 3. Janelas (2) altas na parede de trás (junto aos pilares).
    for wx in (-3.9, 3.9):
        box(f"Win_{wx}_Glass", (1.1, 0.05, 2.2), (wx, -4.64, 3.0), window_glass)
        box(f"Win_{wx}_Top", (1.3, 0.08, 0.1), (wx, -4.63, 4.15), frame)
        box(f"Win_{wx}_Bot", (1.3, 0.08, 0.1), (wx, -4.63, 1.85), frame)
        box(f"Win_{wx}_L", (0.08, 0.08, 2.4), (wx - 0.62, -4.63, 3.0), frame)
        box(f"Win_{wx}_R", (0.08, 0.08, 2.4), (wx + 0.62, -4.63, 3.0), frame)
        box(f"Win_{wx}_Cross", (1.1, 0.05, 0.05), (wx, -4.62, 3.0), frame)

    # 4. Velas (4) sobre a mesa.
    for i, cx in enumerate((-1.6, -0.6, 0.6, 1.6)):
        cyl(f"Candle_{i}_Holder", 0.06, 0.08, (cx, -1.0, 1.14), gold, vertices=16)
        cyl(f"Candle_{i}_Body", 0.035, 0.18, (cx, -1.0, 1.26), mat("CandleWax3", "#F5E9D0", roughness=0.5), vertices=12)
        ico(f"Candle_{i}_Flame", 0.045, (cx, -1.0, 1.38), candle)

    # 5. Plantas (3) ao redor da piscina.
    for i, (px, py) in enumerate(((-3.6, 2.2), (3.6, 2.2), (0.0, 3.9))):
        cyl(f"Plant3_{i}_Pot", 0.26, 0.42, (px, py, 0.21), clay, vertices=20)
        ico(f"Plant3_{i}_F1", 0.22, (px, py, 0.6), plant_green)
        ico(f"Plant3_{i}_F2", 0.16, (px, py, 0.74), plant_green2)
        ico(f"Plant3_{i}_F3", 0.12, (px, py, 0.84), plant_green)

    # 6. Lustre (visual) acima da mesa.
    cyl("Chandelier_Chain", 0.03, 1.2, (0, -1.0, 5.0), gold, vertices=8)
    torus("Chandelier_Ring", 0.5, 0.04, (0, -1.0, 4.35), gold, rotation=(math.pi / 2, 0, 0))
    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
        ico(f"Chandelier_Flame_{a:.0f}", 0.05, (0.5 * math.cos(a), -1.0 + 0.5 * math.sin(a), 4.35), candle)

    # 7. Vasos (2) junto aos pilares.
    for vx in (-4.5, 4.5):
        cyl(f"Urn_{vx}_Base", 0.28, 0.5, (vx, -3.0, 0.25), marble_dark, vertices=24)
        cyl(f"Urn_{vx}_Neck", 0.14, 0.2, (vx, -3.0, 0.6), marble_dark, vertices=20)
        ico(f"Urn_{vx}_Top", 0.22, (vx, -3.0, 0.72), marble_dark)

    # 8. Tapete sob a mesa.
    box("Rug3", (4.5, 3.0, 0.04), (0, -1.0, 0.02), rug)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[scene3] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
