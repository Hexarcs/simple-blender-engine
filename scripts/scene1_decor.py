#!/usr/bin/env python3
"""Enriquece a cena 1 (Cofre Fendido) com janelas e objetos de decoração.

Adiciona: janela grande na parede de trás, janela lateral, prateleiras com
potes, lanternas penduradas, barris, caixotes, tapete, braseiro e planta.
Idempotente: pula objetos cujo nome já exista.
"""

from __future__ import annotations

import argparse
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


def mat(name, color, *, roughness=0.7, metallic=0.0, emission=None, strength=0.0):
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


def cyl(name, radius, depth, loc, material, *, vertices=24):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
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


def light(name, loc, energy, color_hex):
    if name in bpy.data.objects:
        return bpy.data.objects[name]
    d = bpy.data.lights.new(name, "POINT")
    d.energy = energy
    d.color = hex_to_linear(color_hex)
    d.shadow_soft_size = 0.4
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    wood = mat("WoodLight", "#7A4A26", roughness=0.6)
    wood_dark = mat("WoodDarkDeco", "#3A2315", roughness=0.7)
    frame = mat("WoodFrame", "#4A2E1A", roughness=0.65)
    glass = mat("WindowGlass", "#FFE2B0", roughness=0.2, emission="#FFD9A0", strength=1.8)
    glass_cool = mat("WindowGlassCool", "#CFE8FF", roughness=0.2, emission="#BFDDFF", strength=1.4)
    metal = mat("DecoMetal", "#6E6152", roughness=0.4, metallic=0.7)
    metal_dark = mat("DecoMetalDark", "#2A2118", roughness=0.5, metallic=0.6)
    clay = mat("Clay", "#6E4E2E", roughness=0.85)
    green = mat("PlantGreen", "#3F6A2E", roughness=0.8)
    green2 = mat("PlantGreenLight", "#4E7A35", roughness=0.8)
    rug = mat("RugDeco", "#6E2E22", roughness=0.95)
    ember = mat("EmberDeco", "#FF6A1F", roughness=0.9, emission="#FF5A1F", strength=4.0)
    jar = mat("Jar", "#8A5A30", roughness=0.7)

    # 1. Janela grande na parede de trás (y ~ -4.16).
    box("WinBack_Glass", (2.6, 0.06, 1.7), (0, -4.16, 2.4), glass)
    box("WinBack_Top", (2.8, 0.1, 0.1), (0, -4.15, 3.3), frame)
    box("WinBack_Bot", (2.8, 0.1, 0.1), (0, -4.15, 1.5), frame)
    box("WinBack_Left", (0.1, 0.1, 1.9), (-1.4, -4.15, 2.4), frame)
    box("WinBack_Right", (0.1, 0.1, 1.9), (1.4, -4.15, 2.4), frame)
    box("WinBack_CrossV", (0.06, 0.06, 1.7), (0, -4.14, 2.4), frame)
    box("WinBack_CrossH", (2.6, 0.06, 0.06), (0, -4.14, 2.4), frame)
    box("WinBack_Sill", (2.9, 0.22, 0.08), (0, -4.08, 1.44), wood_dark)

    # 2. Janela lateral direita (x ~ 5.36).
    box("WinSide_Glass", (0.06, 1.5, 1.3), (5.36, 1.0, 2.4), glass_cool)
    box("WinSide_Top", (0.1, 1.7, 0.1), (5.35, 1.0, 3.1), frame)
    box("WinSide_Bot", (0.1, 1.7, 0.1), (5.35, 1.0, 1.7), frame)
    box("WinSide_Left", (0.1, 0.1, 1.5), (5.35, 0.15, 2.4), frame)
    box("WinSide_Right", (0.1, 0.1, 1.5), (5.35, 1.85, 2.4), frame)
    box("WinSide_CrossH", (0.06, 1.5, 0.06), (5.34, 1.0, 2.4), frame)

    # 3. Prateleiras com potes (parede de trás, lados da janela).
    for side, sx in (("L", -2.6), ("R", 2.6)):
        box(f"Shelf_{side}", (1.5, 0.28, 0.06), (sx, -4.1, 2.3), wood_dark)
        box(f"Shelf_{side}_Bracket1", (0.1, 0.2, 0.06), (sx - 0.6, -4.02, 2.2), frame)
        box(f"Shelf_{side}_Bracket2", (0.1, 0.2, 0.06), (sx + 0.6, -4.02, 2.2), frame)
        for j, jx in enumerate((-0.5, 0.0, 0.5)):
            cyl(f"Jar_{side}_{j}", 0.08, 0.3, (sx + jx, -4.1, 2.48), jar, vertices=16)

    # 4. Lanternas penduradas (frontes laterais).
    for side, lx in (("L", -2.8), ("R", 2.8)):
        cyl(f"Lantern_{side}_Chain", 0.02, 0.8, (lx, 0.8, 3.7), metal_dark, vertices=8)
        cyl(f"Lantern_{side}_Body", 0.13, 0.28, (lx, 0.8, 3.1), metal_dark, vertices=16)
        ico(f"Lantern_{side}_Glow", 0.09, (lx, 0.8, 3.1), ember)
        light(f"Lantern_{side}_Light", (lx, 0.8, 2.85), 150.0, "#FFC07A")

    # 5. Barris nos cantos traseiros.
    cyl("BarrelL", 0.42, 1.0, (-4.4, -3.7, 0.5), wood, vertices=24)
    cyl("BarrelR", 0.42, 1.0, (4.4, -3.7, 0.5), wood, vertices=24)

    # 6. Caixotes na frente.
    box("CrateR", (0.75, 0.75, 0.75), (4.4, 2.2, 0.375), wood)
    box("CrateL", (0.65, 0.65, 0.5), (-4.4, 3.0, 0.25), wood)

    # 7. Tapete na frente do balcão.
    box("Rug", (2.6, 1.6, 0.04), (0, 2.5, 0.02), rug)

    # 8. Braseiro (canto traseiro direito) com brasa.
    cyl("BrazierBowl", 0.35, 0.32, (3.6, -3.6, 0.16), metal_dark, vertices=24)
    ico("BrazierEmber", 0.2, (3.6, -3.6, 0.4), ember)
    light("BrazierLight", (3.6, -3.6, 0.65), 200.0, "#FF7A33")

    # 9. Planta em vaso (frente esquerda).
    cyl("PlantPot", 0.26, 0.42, (-4.3, 1.2, 0.21), clay, vertices=20)
    ico("PlantFoliage1", 0.22, (-4.3, 1.2, 0.6), green)
    ico("PlantFoliage2", 0.17, (-4.3, 1.2, 0.74), green2)
    ico("PlantFoliage3", 0.13, (-4.3, 1.2, 0.84), green)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[decor] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
