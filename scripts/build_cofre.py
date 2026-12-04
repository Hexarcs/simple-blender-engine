#!/usr/bin/env python3
"""Constrói as 4 cenas do curta "O Cofre Fendido e o Grão de Ouro" (vertical).

Uso:
    blender -b --python scripts/build_cofre.py -- --scene 1 --save <blend>

Lê src/videos/cofre-fendido/meta.json para alinhar os "beats" de câmera aos
tempos da narração (áudio é o relógio mestre). Formato 1080x1920 (9:16).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bmesh  # type: ignore
import bpy  # type: ignore
from mathutils import Matrix, Vector  # type: ignore

ASSET_DIR = PROJECT_ROOT / "assets" / "characters" / "kaykit-adventurers"
META_FILE = PROJECT_ROOT / "src" / "videos" / "cofre-fendido" / "meta.json"

WIDTH = 1080
HEIGHT = 1920
FPS = 24
SAMPLES = 32

CHAPTER_SCENES = {
    1: ["c1_s1_abertura", "c1_s2_balcao", "c1_s3_corte"],
    2: ["c2_s1_chegada", "c2_s2_cobranca", "c2_s3_resposta"],
    3: ["c3_s1_luxo", "c3_s2_desabafo", "c3_s3_ironia"],
    4: ["c4_s1_virada", "c4_s2_pagamento", "c4_s3_moral"],
}

TOBIAS = "Barbarian"
CLOTILDE = "Mage"
GALVAO = "Knight"


# ---------------------------------------------------------------------------
# Cores / materiais
# ---------------------------------------------------------------------------
def srgb_to_linear(value: float) -> float:
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_color: str):
    value = hex_color.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(hex_color)
    return tuple(srgb_to_linear(int(value[i : i + 2], 16) / 255.0) for i in (0, 2, 4))


def log(message: str) -> None:
    print(f"[cofre] {message}", flush=True)


def make_material(name, color, *, roughness=0.7, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return mat
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear(color), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        ec = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if ec is not None:
            ec.default_value = (*hex_to_linear(emission), 1.0)
        es = bsdf.inputs.get("Emission Strength")
        if es is not None:
            es.default_value = emission_strength
    mat.diffuse_color = (*hex_to_linear(color), 1.0)
    return mat


def clear_scene() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    bpy.context.scene.world = None
    for blocks in (
        bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras,
        bpy.data.lights, bpy.data.images, bpy.data.worlds, bpy.data.armatures,
        bpy.data.actions,
    ):
        for block in list(blocks):
            if block.users == 0:
                blocks.remove(block)


def select_only(obj) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def add_box(name, dimensions, location, material, *, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel > 0:
        mod = obj.modifiers.new("SoftEdges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj


def add_cylinder(name, radius, depth, location, material, *, vertices=24, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    return obj


def add_cone(name, radius, depth, location, material, *, vertices=24):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=0.0, depth=depth, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
    return obj


def add_ico(name, radius, location, material, *, scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def add_torus(name, major_radius, minor_radius, location, material):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_radius, minor_radius=minor_radius, major_segments=24, minor_segments=8, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def add_uv_sphere(name, radius, location, material, *, scale=(1.0, 1.0, 1.0), segments=24, ring_count=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=ring_count, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def add_mouth_curve(name, width, corner_z, center_z, location, material):
    """Boca como uma linha curva (parábola) convertida em malha.

    corner_z > center_z => sorriso (pontas para cima); corner_z < center_z =>
    franzida (pontas para baixo); iguais => neutra.
    """
    n = 9
    pts = []
    for i in range(n):
        t = (i / (n - 1)) * 2.0 - 1.0  # -1 .. 1
        x = t * width * 0.5
        z = center_z + (corner_z - center_z) * (t * t)
        pts.append((x, 0.0, z))
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.016
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(pts) - 1)
    for pt, (x, y, z) in zip(spline.points, pts):
        pt.co = (x, y, z, 1.0)
    obj = bpy.data.objects.new(name, curve)
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    select_only(obj)
    bpy.ops.object.convert(target="MESH")
    mesh = bpy.context.active_object
    mesh.name = name
    return mesh


def add_text(name, text, location, material, *, size=0.5, extrude=0.08, font_path=None):
    """Texto 3D legível de frente para a câmera (+Y), de pé e centralizado.

    ``font_path`` (opcional) aponta para um .ttf/.otf; se omitido, usa a fonte
    padrão do Blender.
    """
    fc = bpy.data.curves.new(name, type="FONT")
    fc.body = text
    fc.size = size
    fc.extrude = extrude
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    if font_path is not None:
        fc.font = bpy.data.fonts.load(font_path)
    obj = bpy.data.objects.new(name, fc)
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    # frente (+Z) -> +Y (câmera); cima (+Y) -> +Z; direita (+X) -> -X (leitura correta)
    obj.matrix_world = Matrix((
        (-1.0, 0.0, 0.0, location[0]),
        (0.0, 0.0, 1.0, location[1]),
        (0.0, 1.0, 0.0, location[2]),
        (0.0, 0.0, 0.0, 1.0),
    ))
    return obj


# ---------------------------------------------------------------------------
# Humano procedural simples (sem GLB, com rosto/expressões)
# ---------------------------------------------------------------------------
def build_human(name, location, *, rotation_z=0.0, scale=1.0,
                skin, cloth, hair, pants, shoe, eye_white, pupil, mouth_mat,
                brow_tilt=0.0, mouth="neutral", beard=False,
                headscarf_color=None, apron=None, scarf=None, mustache=False,
                dress=None):
    """Monta um humano estilizado com primitivas, de frente para +Y.

    A cabeça é um elipsoide centrado em (0,0,1.42) com raios (0.16,0.16,0.189);
    os traços do rosto acompanham essa superfície. ``brow_tilt`` inclina as
    sobrancelhas (positivo = pontas internas para cima, preocupado; negativo =
    pontas internas para baixo, severo). ``mouth``: "neutral" | "smile" | "frown".
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    def parent(obj):
        obj.parent = root
        return obj

    # Corpo (arredondado, estilo "boneco branco e arredondado")
    parent(add_uv_sphere(f"{name}_Torso", 0.30, (0, 0, 0.82), cloth, scale=(0.92, 0.72, 1.0)))
    if apron is not None:
        parent(add_box(f"{name}_Avental", (0.42, 0.36, 0.42), (0, 0.02, 0.72), apron, bevel=0.04))
    parent(add_uv_sphere(f"{name}_Quadril", 0.22, (0, 0, 0.48), pants, scale=(1.0, 0.8, 0.7)))

    # Pescoço e cabeça
    parent(add_cylinder(f"{name}_Pescoco", 0.055, 0.10, (0, 0, 1.15), skin, vertices=12))
    parent(add_uv_sphere(f"{name}_Cabeca", 0.16, (0, 0, 1.42), skin, scale=(1.0, 1.0, 1.18)))
    if scarf is not None:
        parent(add_uv_sphere(f"{name}_Lenco", 0.07, (0, 0.12, 1.12), scarf, scale=(1.4, 0.7, 0.6)))

    # Cabelo / lenço (toca recuada que deixa o rosto livre)
    if headscarf_color is not None:
        parent(add_uv_sphere(f"{name}_Lenco", 0.17, (0, -0.05, 1.56), headscarf_color, scale=(1.02, 1.0, 0.60)))
    else:
        parent(add_uv_sphere(f"{name}_Cabelo", 0.17, (0, -0.05, 1.56), hair, scale=(1.02, 1.0, 0.60)))

    # Olhos (esclera + pupila)
    for sx in (-0.062, 0.062):
        parent(add_uv_sphere(f"{name}_OlhoBranco_{sx:+.3f}", 0.045, (sx, 0.143, 1.46), eye_white, scale=(1.0, 0.7, 0.7)))
        parent(add_uv_sphere(f"{name}_Pupila_{sx:+.3f}", 0.021, (sx, 0.158, 1.46), pupil))

    # Sobrancelhas (inclinadas conforme a expressão)
    for sx in (-0.062, 0.062):
        brow = add_box(f"{name}_Sobrancelha_{sx:+.3f}", (0.11, 0.02, 0.02), (sx, 0.125, 1.52), hair)
        sign = 1.0 if sx < 0 else -1.0
        brow.rotation_euler = (0.0, sign * brow_tilt, 0.0)
        parent(brow)

    # Nariz e boca
    parent(add_box(f"{name}_Nariz", (0.05, 0.045, 0.05), (0, 0.17, 1.40), skin))
    if mouth == "smile":
        corner_z, center_z = 0.02, -0.02
    elif mouth == "frown":
        corner_z, center_z = -0.02, 0.02
    else:
        corner_z, center_z = 0.0, 0.0
    parent(add_mouth_curve(f"{name}_Boca", 0.12, corner_z, center_z, (0, 0.13, 1.30), mouth_mat))

    # Barba (opcional)
    if beard:
        parent(add_box(f"{name}_Barba", (0.14, 0.10, 0.16), (0, 0.10, 1.26), hair))

    # Bigode (opcional)
    if mustache:
        parent(add_box(f"{name}_Bigode", (0.13, 0.025, 0.03), (0, 0.15, 1.35), hair))

    # Braços e mãos
    for sx in (-0.28, 0.28):
        parent(add_cylinder(f"{name}_Braco_{sx:+.2f}", 0.05, 0.34, (sx, 0, 0.86), cloth, vertices=12))
        parent(add_uv_sphere(f"{name}_Mao_{sx:+.2f}", 0.055, (sx, 0, 0.66), skin))

    # Pernas e pés (ou vestido em cone para convidadas)
    if dress is not None:
        parent(add_cone(f"{name}_Vestido", 0.30, 0.66, (0, 0, 0.38), dress, vertices=28))
    else:
        for sx in (-0.135, 0.135):
            parent(add_cylinder(f"{name}_Perna_{sx:+.2f}", 0.075, 0.55, (sx, 0, 0.34), pants, vertices=12))
            parent(add_uv_sphere(f"{name}_Pe_{sx:+.2f}", 0.06, (sx, 0.10, 0.035), shoe, scale=(1.0, 1.7, 0.5)))

    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)
    log(f"{name} construído em {tuple(round(v, 2) for v in location)}")
    return root


def build_cash_register(name, location, *, rotation_z=0.0, scale=1.0, brass, dark, display):
    """Caixa registradora antiga, base na altura de ``location`` (topo da mesa)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    def parent(obj):
        obj.parent = root
        return obj

    # Corpo, gaveta e puxador
    parent(add_box(f"{name}_Corpo", (0.46, 0.36, 0.30), (0, 0, 0.15), brass))
    parent(add_box(f"{name}_Gaveta", (0.42, 0.04, 0.15), (0, 0.20, 0.10), dark))
    parent(add_cylinder(f"{name}_Puxador", 0.018, 0.12, (0, 0.22, 0.10), brass, vertices=10, rotation=(0, math.pi / 2, 0)))

    # Chapa superior, teclado e teclas
    parent(add_box(f"{name}_Chapa", (0.50, 0.40, 0.06), (0, 0, 0.33), brass))
    parent(add_box(f"{name}_Teclado", (0.42, 0.32, 0.08), (0, -0.01, 0.40), dark))
    for kx in (-0.14, -0.07, 0.0, 0.07, 0.14):
        parent(add_cylinder(f"{name}_Tecla_{kx:+.2f}", 0.022, 0.05, (kx, -0.01, 0.47), brass, vertices=8))

    # Visor e bandeirinha "pop-up"
    parent(add_box(f"{name}_Visor", (0.18, 0.05, 0.20), (0, -0.05, 0.60), display))
    parent(add_box(f"{name}_Bandeirinha", (0.10, 0.03, 0.20), (0.13, -0.06, 0.62), dark))

    # Manivela lateral
    parent(add_cylinder(f"{name}_Manivela", 0.018, 0.14, (0.27, 0, 0.24), brass, vertices=10, rotation=(0, math.pi / 2, 0)))
    parent(add_cylinder(f"{name}_ManivelaBotao", 0.028, 0.06, (0.27, 0, 0.33), dark, vertices=10, rotation=(0, math.pi / 2, 0)))

    root.location = location
    root.rotation_euler = (0.0, 0.0, rotation_z)
    root.scale = (scale, scale, scale)
    return root


# ---------------------------------------------------------------------------
# Personagens (materiais e instanciação compartilhados)
# ---------------------------------------------------------------------------
def make_human_materials():
    """Cria os materiais dos humanos no estilo 'boneco branco e arredondado'."""
    shared = dict(
        eye_white=make_material("EyeWhite", "#E8E4DA", roughness=0.4),
        pupil=make_material("Pupil", "#120E0B", roughness=0.3),
        mouth=make_material("Mouth", "#8A5240", roughness=0.6),
    )
    tobias = dict(
        skin=make_material("SkinTobias", "#F2EEE6", roughness=0.55),
        cloth=make_material("ClothTobias", "#F5F2EC", roughness=0.8),   # camisa branca
        apron=make_material("ApronTobias", "#5A3A28", roughness=0.75),  # avental de couro
        scarf=make_material("ScarfTobias", "#C24030", roughness=0.7),   # lenço vermelho
        hair=make_material("HairTobias", "#2A201A", roughness=0.8),
        pants=make_material("PantsTobias", "#4A3A2C", roughness=0.85),
        shoe=make_material("ShoeTobias", "#1A130E", roughness=0.7),
    )
    clotilde = dict(
        skin=make_material("SkinClotilde", "#F5F0E8", roughness=0.55),
        cloth=make_material("ClothClotilde", "#E8E0D0", roughness=0.8),   # vestido creme
        headscarf=make_material("ScarfClotilde", "#6A4A5A", roughness=0.8),
        hair=make_material("HairClotilde", "#4A3A30", roughness=0.8),
        pants=make_material("PantsClotilde", "#D8CBB8", roughness=0.8),
        shoe=make_material("ShoeClotilde", "#3A3228", roughness=0.7),
    )
    galvao = dict(
        skin=make_material("SkinGalvao", "#F2EEE6", roughness=0.55),
        cloth=make_material("ClothGalvao", "#3A3440", roughness=0.8),   # túnica escura
        hood=make_material("HoodGalvao", "#2E2834", roughness=0.8),     # capuz
        hair=make_material("HairGalvao", "#1E1A16", roughness=0.8),
        pants=make_material("PantsGalvao", "#2A252E", roughness=0.85),
        shoe=make_material("ShoeGalvao", "#14110E", roughness=0.7),
    )
    return shared, tobias, clotilde, galvao


def add_tobias(location, *, rotation_z=0.0, shared, mats, brow_tilt=0.0, mouth="neutral"):
    return build_human(
        "Tobias", location, rotation_z=rotation_z,
        skin=mats["skin"], cloth=mats["cloth"], hair=mats["hair"],
        pants=mats["pants"], shoe=mats["shoe"],
        eye_white=shared["eye_white"], pupil=shared["pupil"], mouth_mat=shared["mouth"],
        brow_tilt=brow_tilt, mouth=mouth, beard=True,
        apron=mats["apron"], scarf=mats["scarf"],
    )


def add_clotilde(location, *, rotation_z=0.0, shared, mats, brow_tilt=0.0, mouth="neutral"):
    return build_human(
        "Clotilde", location, rotation_z=rotation_z,
        skin=mats["skin"], cloth=mats["cloth"], hair=mats["hair"],
        pants=mats["pants"], shoe=mats["shoe"],
        eye_white=shared["eye_white"], pupil=shared["pupil"], mouth_mat=shared["mouth"],
        brow_tilt=brow_tilt, mouth=mouth, headscarf_color=mats["headscarf"],
    )


def add_galvao(location, *, rotation_z=0.0, shared, mats, brow_tilt=0.0, mouth="neutral"):
    return build_human(
        "Galvao", location, rotation_z=rotation_z,
        skin=mats["skin"], cloth=mats["cloth"], hair=mats["hair"],
        pants=mats["pants"], shoe=mats["shoe"],
        eye_white=shared["eye_white"], pupil=shared["pupil"], mouth_mat=shared["mouth"],
        brow_tilt=brow_tilt, mouth=mouth, mustache=True, headscarf_color=mats["hood"],
    )


def add_party_man(name, location, *, rotation_z, shared, cloth, hat, brow_tilt=0.0, mouth="neutral"):
    """Homem convidado: cabeça esférica, bigode e chapéu/cabelo geométrico."""
    skin = make_material(f"Skin_{name}", "#F2EEE6", roughness=0.55)
    pants = make_material(f"Pants_{name}", "#3A3228", roughness=0.85)
    shoe = make_material(f"Shoe_{name}", "#1A130E", roughness=0.7)
    hair = make_material(f"Hair_{name}", "#241E16", roughness=0.8)
    return build_human(
        name, location, rotation_z=rotation_z,
        skin=skin, cloth=cloth, hair=hair, pants=pants, shoe=shoe,
        eye_white=shared["eye_white"], pupil=shared["pupil"], mouth_mat=shared["mouth"],
        brow_tilt=brow_tilt, mouth=mouth, mustache=True, headscarf_color=hat,
    )


def add_pool_woman(name, location, *, rotation_z, shared, dress, hair, brow_tilt=0.0, mouth="neutral"):
    """Mulher na piscina: sem bigode, vestido em cone, cabelo geométrico."""
    skin = make_material(f"Skin_{name}", "#F7F2EA", roughness=0.55)
    shoe = make_material(f"Shoe_{name}", "#3A3228", roughness=0.7)
    return build_human(
        name, location, rotation_z=rotation_z,
        skin=skin, cloth=dress, hair=hair, pants=dress, shoe=shoe,
        eye_white=shared["eye_white"], pupil=shared["pupil"], mouth_mat=shared["mouth"],
        brow_tilt=brow_tilt, mouth=mouth, dress=dress,
    )


# ---------------------------------------------------------------------------
# Mundo e luz (point lights: sem orientação, robusto)
# ---------------------------------------------------------------------------
def build_world(scene, color="#0E0B09", strength=0.25):
    world = bpy.data.worlds.new("CofreWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*hex_to_linear(color), 1.0)
    bg.inputs["Strength"].default_value = strength
    scene.world = world


def add_light(name, location, energy, color, *, soft_size=0.4, use_shadow=True):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.color = hex_to_linear(color)
    data.shadow_soft_size = soft_size
    data.use_shadow = use_shadow
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    return obj


# ---------------------------------------------------------------------------
# Personagens
# ---------------------------------------------------------------------------
def _fcurves(action):
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        try:
            curves = list(legacy)
        except (AttributeError, RuntimeError, TypeError):
            curves = []
        if curves:
            return curves
    curves = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            bags = getattr(strip, "channelbags", None)
            if bags:
                for bag in bags:
                    curves.extend(list(getattr(bag, "fcurves", [])))
    return curves


def retime_action(action, end_frame: int) -> None:
    curves = _fcurves(action)
    if not curves:
        return
    start, end = action.frame_range
    duration = float(end) - float(start)
    if duration <= 1e-6:
        return
    scale = (end_frame - 1.0) / duration
    for curve in curves:
        for point in curve.keyframe_points:
            point.co.x = 1.0 + (point.co.x - start) * scale
            point.handle_left.x = 1.0 + (point.handle_left.x - start) * scale
            point.handle_right.x = 1.0 + (point.handle_right.x - start) * scale
        curve.update()


def import_character(profile_name, scene, location, rotation_z, scale, end_frame):
    from engine.character import PROFILES
    profile = PROFILES[profile_name]
    before_objects = set(scene.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_DIR / profile.filename))

    imported = [o for o in scene.objects if o not in before_objects]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError(f"armature não encontrada em {profile.filename}")
    rig = armatures[0]
    rig.name = f"Cofre_{profile.name}_Rig"
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = (0.0, 0.0, rotation_z)
    rig.scale = (scale, scale, scale)
    rig.location = location
    rig.show_in_front = True

    coll = bpy.data.collections.new(f"Cofre_{profile.name}")
    scene.collection.children.link(coll)
    for o in imported:
        for owner in list(o.users_collection):
            owner.objects.unlink(o)
        coll.objects.link(o)

    helper_meshes = {pb.custom_shape for pb in rig.pose.bones if pb.custom_shape is not None}
    for o in imported:
        if o.type != "MESH":
            continue
        if o.name == "Icosphere" or o in helper_meshes:
            o.hide_render = True
            o.hide_viewport = True
            o.hide_set(True)
            continue
        keep = o.name.startswith(f"{profile.name}_") or o.name in profile.equipment
        o.hide_render = not keep
        o.hide_viewport = not keep
        o.hide_set(not keep)

    if rig.animation_data is None:
        rig.animation_data_create()
    for track in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(track)

    new_actions = [a for a in bpy.data.actions if a not in before_actions]
    idle = next((a for a in new_actions if a.name.split(".")[0] == "Idle"), None)
    if idle is not None:
        rig.animation_data.action = idle
        try:
            if getattr(idle, "slots", None):
                rig.animation_data.action_slot = idle.slots[0]
        except (AttributeError, TypeError):
            pass
        retime_action(idle, end_frame + 1)

    log(f"{profile.name} posicionado em {tuple(round(v,2) for v in location)}")
    return rig


# ---------------------------------------------------------------------------
# Meta (áudio)
# ---------------------------------------------------------------------------
def read_meta():
    with open(META_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh)


def chapter_frames(meta, chapter: int):
    ids = CHAPTER_SCENES[chapter]
    scenes = {s["id"]: s for s in meta["scenes"]}
    first = scenes[ids[0]]
    chapter_start = first["startFrame"]
    out = []
    for sid in ids:
        s = scenes[sid]
        out.append((sid, s["startFrame"] - chapter_start + 1, s["durationInFrames"]))
    total = out[-1][1] + out[-1][2] - 1
    return total, out


# ---------------------------------------------------------------------------
# Câmera (look-at explícito, "up" = +Z do mundo)
# ---------------------------------------------------------------------------
def look_at(camera, target_pos) -> None:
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
    # Colunas da rotação (local->mundo): right, up, -fwd.
    rot = Matrix((right, up, -fwd)).transposed()
    camera.rotation_euler = rot.to_euler()


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


def animate_camera(scene, camera, keyframes, total):
    keyframes = sorted(keyframes, key=lambda k: k[0])
    for frame in range(1, total + 1):
        seg = 0
        for i in range(len(keyframes) - 1):
            if keyframes[i][0] <= frame <= keyframes[i + 1][0]:
                seg = i
                break
        else:
            seg = len(keyframes) - 2 if frame > keyframes[-1][0] else 0
        f0, cp0, tp0 = keyframes[seg]
        f1, cp1, tp1 = keyframes[seg + 1]
        span = max(1, f1 - f0)
        raw = min(1.0, max(0.0, (frame - f0) / span))
        e = ease(raw)
        camera.location = tuple(cp0[k] + (cp1[k] - cp0[k]) * e for k in range(3))
        look_at(camera, tuple(tp0[k] + (tp1[k] - tp0[k]) * e for k in range(3)))
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
    action = camera.animation_data.action if camera.animation_data else None
    if action:
        for curve in _fcurves(action):
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"


def make_camera(scene, lens=45.0):
    cam_data = bpy.data.cameras.new("CofreCameraData")
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 200.0
    camera = bpy.data.objects.new("CofreCamera", cam_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    return camera


def configure_render(scene, total_frames):
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = SAMPLES
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = False
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    log(f"render {WIDTH}x{HEIGHT} @ {FPS}fps, {total_frames} frames")


# ---------------------------------------------------------------------------
# Cenas
# ---------------------------------------------------------------------------
def build_scene_1(scene, total, beats):
    """Quarto/oficina com mesa e caixa registradora. Tobias atrás, Clotilde na frente.

    Personagens são humanos simples procedurais (sem GLB), com rosto e
    expressões. Câmera estática — apenas montagem da cena por enquanto.
    """
    build_world(scene, "#181209", 0.30)
    floor = make_material("Floor", "#3A2A1E", roughness=0.85)
    wall = make_material("Wall", "#241A13", roughness=0.9)
    wood = make_material("TableWood", "#6A4326", roughness=0.55)
    wood_dark = make_material("TableWoodDark", "#4A2C18", roughness=0.6)
    brass = make_material("Brass", "#B8892A", roughness=0.28, metallic=0.85)
    dark_metal = make_material("DarkMetal", "#2A2018", roughness=0.5, metallic=0.5)
    display = make_material("RegisterDisplay", "#D8E8C8", roughness=0.3, emission="#CFF2B0", emission_strength=1.2)
    coin = make_material("Coin", "#C9A24B", roughness=0.25, metallic=0.95)

    # Materiais dos humanos (compartilhados)
    shared, tobias, clotilde, _galvao = make_human_materials()

    # Quarto (ampliado)
    add_box("Floor", (11.0, 8.6, 0.2), (0, 0, -0.1), floor)
    add_box("BackWall", (11.0, 0.25, 7.0), (0, -4.3, 3.5), wall)
    add_box("SideWallL", (0.25, 8.6, 7.0), (-5.5, 0, 3.5), wall)
    add_box("SideWallR", (0.25, 8.6, 7.0), (5.5, 0, 3.5), wall)

    # Mesa (ampliada)
    add_box("MesaTopo", (4.6, 1.15, 0.12), (0, -0.4, 1.0), wood)
    for lx in (-2.05, 2.05):
        for ly in (-0.85, 0.05):
            add_box(f"MesaPerna_{lx}_{ly}", (0.14, 0.14, 0.95), (lx, ly, 0.475), wood_dark)

    # Caixa registradora sobre a mesa
    build_cash_register("CaixaRegistradora", (0.0, -0.4, 1.06), brass=brass, dark=dark_metal, display=display)

    # Moedas sobre a mesa
    add_cylinder("Moeda1", 0.09, 0.03, (-0.5, -0.1, 1.08), coin, vertices=24, rotation=(math.pi / 2, 0, 0))
    add_cylinder("Moeda2", 0.09, 0.03, (-0.32, -0.12, 1.08), coin, vertices=24, rotation=(math.pi / 2, 0, 0))

    # Personagens (ambos voltados para a câmera, levemente inclinados um ao outro)
    add_tobias((-0.55, -1.6, 0.0), rotation_z=0.25, shared=shared, mats=tobias, brow_tilt=-0.28, mouth="neutral")
    add_clotilde((0.45, 1.15, 0.0), rotation_z=-0.4, shared=shared, mats=clotilde, brow_tilt=0.30, mouth="frown")

    # Iluminação
    add_light("KeyLight", (0.0, 3.4, 3.0), 900.0, "#FFD9A0", soft_size=0.8)
    add_light("FillLight", (-2.8, 2.2, 2.0), 400.0, "#C8D8FF", soft_size=1.0)
    add_light("ForgeGlow", (-2.8, -2.6, 1.6), 260.0, "#FF9A4D", soft_size=0.8)
    add_light("TopFill", (0.0, -2.0, 4.0), 200.0, "#FFE8C8", soft_size=1.2)

    # Câmera estática (sem movimento por enquanto)
    camera = make_camera(scene, lens=35.0)
    scene.camera = camera
    camera.location = (0.0, 4.2, 1.9)
    look_at(camera, (0.0, -0.3, 1.0))


def build_scene_2(scene, total, beats):
    """Oficina ampliada + porta fria. Galvão chega, Tobias e Clotilde reagem."""
    build_world(scene, "#0F0B08", 0.22)
    floor = make_material("Floor", "#3A2A1E", roughness=0.85)
    wall = make_material("Wall", "#241A13", roughness=0.9)
    wood = make_material("TableWood", "#6A4326", roughness=0.55)
    wood_dark = make_material("TableWoodDark", "#4A2C18", roughness=0.6)
    brass = make_material("Brass", "#B8892A", roughness=0.28, metallic=0.85)
    dark_metal = make_material("DarkMetal", "#2A2018", roughness=0.5, metallic=0.5)
    display = make_material("RegisterDisplay", "#D8E8C8", roughness=0.3, emission="#CFF2B0", emission_strength=1.2)
    coin = make_material("Coin", "#C9A24B", roughness=0.25, metallic=0.95)
    door_light = make_material("DoorLight", "#B7DFFF", roughness=0.2, emission="#CFE8FF", emission_strength=2.5)
    door_frame = make_material("DoorFrame", "#2A1E14", roughness=0.7)
    book = make_material("Book", "#4A3A2A", roughness=0.7)

    shared, tobias, clotilde, galvao = make_human_materials()

    # Quarto (ampliado)
    add_box("Floor", (11.0, 8.6, 0.2), (0, 0, -0.1), floor)
    add_box("BackWall", (11.0, 0.25, 7.0), (0, -4.3, 3.5), wall)
    add_box("SideWallL", (0.25, 8.6, 7.0), (-5.5, 0, 3.5), wall)
    add_box("SideWallR", (0.25, 8.6, 7.0), (5.5, 0, 3.5), wall)

    # Porta fria na parede do fundo (por onde Galvão entra)
    add_box("Door", (1.5, 0.14, 2.7), (-1.7, -4.2, 1.55), door_light)
    add_box("DoorFrameL", (0.18, 0.28, 3.0), (-2.55, -4.25, 1.7), door_frame)
    add_box("DoorFrameR", (0.18, 0.28, 3.0), (-0.85, -4.25, 1.7), door_frame)
    add_box("DoorFrameTop", (1.9, 0.28, 0.18), (-1.7, -4.25, 3.2), door_frame)
    add_light("ColdDoorLight", (-1.7, -3.4, 1.8), 220.0, "#A8C8FF", soft_size=0.5)

    # Mesa + caixa registradora (mesma oficina da cena 1)
    add_box("MesaTopo", (4.6, 1.15, 0.12), (0, -0.4, 1.0), wood)
    for lx in (-2.05, 2.05):
        for ly in (-0.85, 0.05):
            add_box(f"MesaPerna_{lx}_{ly}", (0.14, 0.14, 0.95), (lx, ly, 0.475), wood_dark)
    build_cash_register("CaixaRegistradora", (0.0, -0.4, 1.06), brass=brass, dark=dark_metal, display=display)
    add_cylinder("Moeda1", 0.09, 0.03, (-0.5, -0.1, 1.08), coin, vertices=24, rotation=(math.pi / 2, 0, 0))
    add_box("TaxBook", (0.5, 0.08, 0.7), (0.4, -0.1, 1.2), book)

    # Personagens
    add_galvao((-1.5, -3.0, 0.0), rotation_z=0.15, shared=shared, mats=galvao, brow_tilt=-0.3, mouth="neutral")
    add_tobias((-0.55, -1.6, 0.0), rotation_z=0.25, shared=shared, mats=tobias, brow_tilt=0.2, mouth="frown")
    add_clotilde((0.45, 1.15, 0.0), rotation_z=-0.4, shared=shared, mats=clotilde, brow_tilt=0.3, mouth="frown")

    # Iluminação
    add_light("KeyLight", (0.0, 3.4, 3.0), 900.0, "#FFD9A0", soft_size=0.8)
    add_light("FillLight", (-2.8, 2.2, 2.0), 400.0, "#C8D8FF", soft_size=1.0)
    add_light("ForgeGlow", (-2.8, -2.6, 1.6), 260.0, "#FF9A4D", soft_size=0.8)
    add_light("TopFill", (0.0, -2.0, 4.0), 200.0, "#FFE8C8", soft_size=1.2)

    # Câmera estática
    camera = make_camera(scene, lens=35.0)
    scene.camera = camera
    camera.location = (0.0, 4.5, 2.0)
    look_at(camera, (0.0, -0.5, 1.0))


def build_scene_3(scene, total, beats):
    """Palácio do Governo: salão bege, piscina, banquete e convidados (referência)."""
    build_world(scene, "#1A150F", 0.28)
    beige = make_material("Beige", "#D8C4A0", roughness=0.8)
    pillar = make_material("Pillar", "#ECE6DA", roughness=0.5)
    gold = make_material("Gold", "#C9A24B", roughness=0.22, metallic=0.9)
    black = make_material("BlackText", "#1A1613", roughness=0.5)
    table_wood = make_material("TableWood", "#3A2416", roughness=0.6)
    plate = make_material("Plate", "#D8A23A", roughness=0.25, metallic=0.85)
    dome_brown = make_material("DomeBrown", "#6B4A2A", roughness=0.5)
    dome_orange = make_material("DomeOrange", "#C87A2A", roughness=0.5)
    glass = make_material("Glass", "#CFE4E8", roughness=0.12, metallic=0.1)
    straw = make_material("Straw", "#E84A6A", roughness=0.5)
    water = make_material("Water", "#2E9AA8", roughness=0.08, emission="#2E9AA8", emission_strength=0.3)
    pool_floor = make_material("PoolFloor", "#2A8A94", roughness=0.15)

    shared, _tobias, clotilde, galvao = make_human_materials()

    # Salão (paredes bege)
    add_box("Floor", (12.0, 10.0, 0.2), (0, 0, -0.1), beige)
    add_box("BackWall", (12.0, 0.3, 8.0), (0, -4.8, 4.0), beige)
    add_box("SideWallL", (0.3, 10.0, 8.0), (-5.8, 0, 4.0), beige)
    add_box("SideWallR", (0.3, 10.0, 8.0), (5.8, 0, 4.0), beige)

    # Pilares brancos nas extremidades (altura 1.5x de um boneco ~ 2.5m)
    add_box("PilarL", (0.8, 0.8, 2.5), (-4.5, -2.0, 1.25), pillar)
    add_box("PilarR", (0.8, 0.8, 2.5), (4.5, -2.0, 1.25), pillar)
    add_box("PilarCapL", (1.0, 1.0, 0.25), (-4.5, -2.0, 2.62), gold)
    add_box("PilarCapR", (1.0, 1.0, 0.25), (4.5, -2.0, 2.62), gold)

    # Placa dourada com texto preto "PALÁCIO DO GOVERNO"
    add_box("Placa", (4.6, 0.12, 1.15), (0, -4.62, 4.0), gold)
    add_text("TituloPalacio", "PALÁCIO DO GOVERNO", (0, -4.55, 4.0), black, size=0.5, extrude=0.06)

    # Piscina de água turquesa com borda dourada (primeiro plano)
    add_box("PoolBasin", (7.0, 2.4, 0.3), (0, 2.2, 0.05), pool_floor)
    add_box("Water", (6.6, 2.0, 0.08), (0, 2.2, 0.2), water)
    add_box("PoolRimL", (0.25, 2.4, 0.12), (-3.35, 2.2, 0.26), gold)
    add_box("PoolRimR", (0.25, 2.4, 0.12), (3.35, 2.2, 0.26), gold)
    add_box("PoolRimF", (7.0, 0.25, 0.12), (0, 3.4, 0.26), gold)
    add_box("PoolRimB", (7.0, 0.25, 0.12), (0, 1.0, 0.26), gold)

    # Mesa de madeira escura com banquete
    add_box("Table", (5.0, 2.0, 0.15), (0, -1.0, 1.0), table_wood)
    add_box("TableLeg1", (0.25, 0.25, 1.0), (-2.2, -1.0, 0.5), table_wood)
    add_box("TableLeg2", (0.25, 0.25, 1.0), (2.2, -1.0, 0.5), table_wood)

    # 3 linhas da mesa (perpendiculares ao lado menor, igualmente espaçadas)
    row_back = -1.667
    row_mid = -1.0
    row_front = -0.333

    # Linha de trás: domes + latinhas
    add_cylinder("Prato1", 0.32, 0.05, (-1.1, row_back, 1.1), plate, vertices=32)
    add_ico("Dome1", 0.26, (-1.1, row_back, 1.22), dome_brown, scale=(1.0, 1.0, 0.65))
    add_cylinder("Prato2", 0.32, 0.05, (1.1, row_back, 1.1), plate, vertices=32)
    add_ico("Dome2", 0.26, (1.1, row_back, 1.22), dome_orange, scale=(1.0, 1.0, 0.65))
    can_colors = ["#D8A23A", "#C0392B", "#3A6EA5", "#3E8E5A", "#E0B43C"]
    for i, cx in enumerate((-0.6, -0.3, 0.0, 0.3, 0.6)):
        can_mat = make_material(f"LatinhaCor{i+1}", can_colors[i], roughness=0.3, metallic=0.6)
        add_cylinder(f"Latinha{i+1}", 0.055, 0.14, (cx, row_back, 1.15), can_mat, vertices=20)
        add_cylinder(f"Canudo{i+1}", 0.011, 0.34, (cx + 0.02, row_back, 1.33), straw, vertices=8, rotation=(0.25, 0, 0))

    # Linha do meio: frangos
    frango = make_material("Frango", "#C8823A", roughness=0.55)
    for i, fx in enumerate((-0.2, 0.55)):
        add_ico(f"Frango{i+1}_Corpo", 0.13, (fx, row_mid, 1.13), frango, scale=(1.4, 1.0, 0.75))
        add_ico(f"Frango{i+1}_Cabeca", 0.055, (fx + 0.17, row_mid, 1.16), frango)

    # Linha da frente: garrafas
    bottle_specs = [(-2.0, "#3E6B3A"), (-0.4, "#8A5A2A"), (0.9, "#7A2A3A")]
    for i, (bx, bcolor) in enumerate(bottle_specs):
        bmat = make_material(f"Garrafa{i+1}", bcolor, roughness=0.25, metallic=0.15)
        add_cylinder(f"Garrafa{i+1}_Corpo", 0.055, 0.2, (bx, row_front, 1.18), bmat, vertices=16)
        add_cylinder(f"Garrafa{i+1}_Gargalo", 0.022, 0.1, (bx, row_front, 1.32), bmat, vertices=12)

    # Bolinhas coloridas distribuídas nas 3 linhas
    ball_rows = [
        (row_back, [(-2.0, "#C0392B"), (-1.5, "#3A6EA5"), (-0.1, "#3E8E5A"), (0.8, "#E0B43C"), (1.8, "#E88AA8")]),
        (row_mid, [(-1.8, "#8E44AD"), (-0.9, "#E67E22"), (0.9, "#1ABC9C"), (1.6, "#F39C12"), (2.2, "#3498DB")]),
        (row_front, [(-1.6, "#C0392B"), (-0.9, "#3A6EA5"), (0.2, "#3E8E5A"), (0.55, "#E0B43C"), (1.6, "#E88AA8")]),
    ]
    ball_idx = 0
    for row_y, positions in ball_rows:
        for px, color in positions:
            ball_idx += 1
            add_ico(f"Bolinha{ball_idx}", 0.055, (px, row_y, 1.13), make_material(f"CorBolinha{ball_idx}", color, roughness=0.4))

    # 6 homens de bigode atrás da mesa (Galvão + 5 convidados)
    add_galvao((-0.5, -2.4, 0.0), rotation_z=0.1, shared=shared, mats=galvao, brow_tilt=-0.15, mouth="neutral")
    men = [
        (-2.5, "#5A3A6A", "#2E2834"), (-1.5, "#7A3040", "#3A2A30"),
        (1.5, "#3A5A7A", "#24303E"), (2.5, "#8A5A2A", "#4A3A28"),
    ]
    for i, (mx, tunic, hat) in enumerate(men):
        add_party_man(
            f"Homem{i+1}", (mx, -2.4, 0.0), rotation_z=0.0, shared=shared,
            cloth=make_material(f"Tunica{i+1}", tunic, roughness=0.7),
            hat=make_material(f"Chapeu{i+1}", hat, roughness=0.7), mouth="neutral",
        )

    # Clotilde (protagonista) atrás da mesa (fora da área da mesa)
    add_clotilde((0.5, -2.4, 0.0), rotation_z=0.0, shared=shared, mats=clotilde, brow_tilt=0.3, mouth="frown")

    # Mulheres: 3 na linha central da piscina + 3 reposicionadas
    women = [
        (-3.1, -2.4, "#E8A8C0", "#C9A24B"),   # Mulher1: ao lado do 1º homem (Homem1)
        (-4.5, -1.0, "#B0A0D0", "#2A2018"),    # Mulher2: em frente à coluna esquerda
        (-1.1, 2.2, "#A0C0E0", "#6A3040"),     # Mulher3: linha central (esquerda)
        (1.1, 2.2, "#C8B8E0", "#3A2A5A"),      # Mulher4: linha central (direita)
        (0.0, 2.2, "#A0D8B0", "#5A3A2A"),      # Mulher5: linha central (centro)
        (-0.7, 0.5, "#F0C0A0", "#7A4A30"),     # Mulher6: ao lado do homem da piscina
    ]
    for i, (wx, wy, dress, hair) in enumerate(women):
        add_pool_woman(
            f"Mulher{i+1}", (wx, wy, 0.0), rotation_z=0.0, shared=shared,
            dress=make_material(f"Vestido{i+1}", dress, roughness=0.6),
            hair=make_material(f"Cabelo{i+1}", hair, roughness=0.7), mouth="smile",
        )

    # Homem fora da piscina (no chão, à direita)
    add_party_man(
        "HomemPiscina", (-1.2, 0.5, 0.0), rotation_z=0.0, shared=shared,
        cloth=make_material("TunicaPiscina", "#5A3A6A", roughness=0.7),
        hat=make_material("ChapeuPiscina", "#2E2834", roughness=0.7), mouth="neutral",
    )

    # Iluminação quente de estúdio com sombras suaves
    add_light("KeyWarm", (0.0, 3.0, 3.6), 800.0, "#FFE0B0", soft_size=1.2)
    add_light("FillWarm", (-3.0, 2.5, 2.6), 400.0, "#FFD9A0", soft_size=1.0)
    add_light("ChandelierLight", (0, 0, 6.0), 260.0, "#FFE9B8", soft_size=0.7)
    add_light("PoolGlow", (0, 2.2, 1.6), 220.0, "#6FD0E0", soft_size=0.9)
    add_light("Ambient", (0, 0, 4.0), 120.0, "#FFF4D8", soft_size=1.4)

    # Câmera estática
    camera = make_camera(scene, lens=18.0)
    scene.camera = camera
    camera.location = (0.0, 4.6, 2.1)
    look_at(camera, (0.0, -0.6, 1.3))


def build_flat_poly(name, points, location, thickness, material):
    """Polígono 2D preenchido no plano XZ, extrudado ao longo de +Y.

    ``points`` são pares (x, z). A malha é construída com bmesh e orientada para
    a frente (+Y), na espessura ``thickness``.
    """
    bm = bmesh.new()
    verts = [bm.verts.new((x, 0.0, z)) for (x, z) in points]
    face = bm.faces.new(verts)
    bm.faces.ensure_lookup_table()
    if face.normal.y < 0.0:
        face.normal_flip()
        bm.faces.ensure_lookup_table()
        face = bm.faces[0]
    geom = bmesh.ops.extrude_face_region(bm, geom=[face])
    for g in geom["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            g.co.y += thickness
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    return obj


def build_bitcoin_symbol(name, material, *, thickness=0.10):
    """Símbolo ₿ em relevo, no plano XZ (frente +Y), centrado na origem.

    Construído com primitivas: haste vertical, duas protuberâncias (topo/base)
    e dois bojos elipsoidais (as duas voltas do "B"). Todas as peças ficam
    coplanares e sobrepostas, formando uma silhueta única e limpa.
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    def parent(obj):
        obj.parent = root
        return obj

    # Haste vertical (espinha do B)
    parent(add_box(f"{name}_Haste", (0.28, thickness, 2.10), (-0.48, 0, 0), material, bevel=0.05))
    # Protuberâncias verticais (topo e base do ₿)
    parent(add_box(f"{name}_ProjTopo", (0.24, thickness, 0.35), (-0.48, 0, 1.225), material, bevel=0.04))
    parent(add_box(f"{name}_ProjBase", (0.24, thickness, 0.35), (-0.48, 0, -1.225), material, bevel=0.04))
    # Bojos (voltas do B): elipsoides achatados em Y, com a borda esquerda
    # exatamente na haste (sem saliência à esquerda) e cintura central nítida.
    # (escala Y = espessura/2 para que o diâmetro do elipsoide iguale a caixa)
    parent(add_uv_sphere(f"{name}_BojoSup", 1.0, (0.21, 0, 0.55), material, scale=(0.55, thickness / 2, 0.50)))
    parent(add_uv_sphere(f"{name}_BojoInf", 1.0, (0.28, 0, -0.55), material, scale=(0.62, thickness / 2, 0.50)))
    return root


def build_bitcoin_coin(name, location, *, radius=2.2, thickness=0.30, face, symbol, edge):
    """Moeda de Bitcoin: corpo cilíndrico + rebordo + símbolo ₿ em relevo na face +Y."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    # Fator de escala do desenho-base (projetado para raio 2.2)
    k = radius / 2.2

    # Corpo (cilindro deitado, eixo ao longo de Y => face voltada para +Y)
    body = add_cylinder(f"{name}_Corpo", radius, thickness, (0, 0, 0), face, vertices=96, rotation=(math.pi / 2, 0, 0))
    body.parent = root

    # Rebordo decorativo na face frontal (anel mais escuro)
    ring = add_torus(f"{name}_Rebordo", radius * 0.82, 0.030 * k, (0, 0, 0), edge)
    ring.rotation_euler = (math.pi / 2, 0, 0)
    ring.parent = root
    ring.location = (0, thickness * 0.55, 0)

    # Símbolo ₿ em relevo, projetando-se à frente da face (escala proporcional)
    sym = build_bitcoin_symbol(f"{name}_Simbolo", symbol, thickness=0.10 * k)
    sym.parent = root
    sym.scale = (k, 1.0, k)
    sym.location = (0, thickness * 0.55 + 0.05 * k, 0)

    root.location = location
    return root


def build_lightning_bolt(name, location, material, *, size=1.0, thickness=0.12, tilt_z=0.0):
    """Raio em zigue-zague clássico (ponta para baixo), preenchido e extrudado.

    Cruzará a moeda; ``tilt_z`` inclina o raio para o efeito diagonal.
    """
    pts = [
        (0.00, 1.30), (0.50, 0.45), (0.10, 0.30), (0.55, -0.30),
        (0.05, -1.30), (-0.35, -0.05), (-0.05, 0.10), (-0.45, 0.55),
    ]
    pts = [(x * size, z * size) for (x, z) in pts]
    obj = build_flat_poly(name, pts, location, thickness, material)
    obj.rotation_euler = (0.0, 0.0, tilt_z)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def add_facet(name, radius, location, material, *, scale=(1.0, 1.0, 1.0)):
    """Esfera facetada (icosaedro, subdiv 1) com sombreamento flat — cabeça low-poly."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def build_arrow(name, location, material, *, size=0.28):
    """Seta vermelha achatada (frente +Y) apontando para baixo."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    shaft = add_box(f"{name}_Haste", (0.07, 0.05, size * 0.65), (0, 0, size * 0.2), material, bevel=0.01)
    shaft.parent = root
    head = add_cone(f"{name}_Ponta", 0.11, size * 0.35, (0, 0, -size * 0.25), material, vertices=12)
    head.rotation_euler = (math.pi, 0, 0)
    head.parent = root
    root.location = location
    return root


def build_lab_character(name, location, *, skin, cloth, stool, dark):
    """Personagem estilizado low-poly sentado (cabeça facetada), de frente +Y."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)

    def parent(obj):
        obj.parent = root
        return obj

    # Banco
    parent(add_box(f"{name}_Banco", (0.7, 0.7, 0.1), (0, 0, 0.62), stool, bevel=0.02))
    for dx in (-0.28, 0.28):
        for dy in (-0.28, 0.28):
            parent(add_box(f"{name}_Perna_{dx:+.2f}_{dy:+.2f}", (0.08, 0.08, 0.62), (dx, dy, 0.31), stool))

    # Tronco (túnica) levemente inclinado à frente
    torso = add_box(f"{name}_Torso", (0.66, 0.5, 0.8), (0, 0, 1.06), cloth, bevel=0.08)
    torso.rotation_euler = (0.16, 0, 0)
    parent(torso)

    # Cabeça facetada
    parent(add_facet(f"{name}_Cabeca", 0.33, (0, 0, 1.74), skin, scale=(0.9, 0.9, 1.08)))

    # Braços à frente (para o laptop)
    for sx in (-0.3, 0.3):
        arm = add_cylinder(f"{name}_Braco_{sx:+.2f}", 0.07, 0.55, (sx, 0.16, 1.1), cloth, vertices=10, rotation=(math.pi / 2 - 0.35, 0, 0))
        parent(arm)

    root.location = location
    return root


def build_scene_4(scene, total, beats):
    """Laboratório medieval low-poly à luz de velas e tochas (referência do prompt).

    Centro: personagem sentado atrás da mesa com laptop branco, símbolo ₿ dourado
    brilhante cercado por raios amarelos e pergaminho com "$" e setas vermelhas.
    Fundo: parede de pedra com janela em arco, tochas, estandarte e prateleiras.
    Esquerda: telescópio e bancada; canto: caldeirão com fumaça; direita: baú
    com moedas; primeiro plano: balança dourada e frascos de vidro. Sem câmera.
    """
    build_world(scene, "#18110A", 0.24)

    # ---- Materiais ----
    stone = make_material("Stone", "#6E6456", roughness=0.9)
    stone_dark = make_material("StoneDark", "#453E34", roughness=0.9)
    wood = make_material("Wood", "#7A5230", roughness=0.7)
    wood_dark = make_material("WoodDark", "#57371F", roughness=0.75)
    metal = make_material("Metal", "#7E7E86", roughness=0.45, metallic=0.7)
    brass = make_material("Brass", "#B8892A", roughness=0.3, metallic=0.85)
    gold = make_material("Gold", "#E8B863", roughness=0.25, metallic=0.9)
    white = make_material("WhitePlastic", "#E9E9EE", roughness=0.5)
    screen = make_material("LaptopScreen", "#9AC8E8", roughness=0.3, emission="#A8D0F0", emission_strength=1.4)
    parchment = make_material("Parchment", "#E8DFC0", roughness=0.85)
    ink = make_material("Ink", "#3A2A1A", roughness=0.6)
    red = make_material("RedArrow", "#C0392B", roughness=0.5)
    window_glass = make_material("WindowGlass", "#2A4A6E", roughness=0.2, emission="#2A5A8A", emission_strength=0.6)
    flame = make_material("Flame", "#FF9A2A", roughness=0.4, emission="#FF8A1F", emission_strength=3.0)
    smoke = make_material("Smoke", "#9A9590", roughness=0.9)
    cauldron_mat = make_material("Cauldron", "#2A2420", roughness=0.5, metallic=0.6)
    flask_glass = make_material("FlaskGlass", "#A8D0D8", roughness=0.15, metallic=0.05)
    banner_cloth = make_material("BannerCloth", "#5A3A6A", roughness=0.8)
    shield_gold = make_material("ShieldGold", "#C9A24B", roughness=0.35, metallic=0.8)
    shield_red = make_material("ShieldRed", "#8A2A2A", roughness=0.6)
    gear = make_material("Gear", "#8A8A90", roughness=0.4, metallic=0.7)
    skin = make_material("SkinLab", "#E8D8C0", roughness=0.55)
    cloth_lab = make_material("ClothLab", "#4A3A6A", roughness=0.8)
    stool = make_material("Stool", "#6A4326", roughness=0.7)

    # ---- Quarto de pedra (estreito p/ enquadramento 9:16) ----
    add_box("Floor", (12.0, 16.0, 0.2), (0, 0, -0.1), stone_dark)
    add_box("BackWall", (12.0, 0.3, 9.0), (0, -8.0, 4.5), stone)
    add_box("SideWallL", (0.3, 16.0, 9.0), (-6.0, 0, 4.5), stone)
    add_box("SideWallR", (0.3, 16.0, 9.0), (6.0, 0, 4.5), stone)
    # Vergas de pedra no chão (sugerem blocos)
    for i in range(1, 4):
        add_box(f"FloorSeam{i}", (0.14, 16.0, 0.02), (0, 0, 0.01), stone)

    # ---- Fundo: janela em arco, tochas, estandarte, prateleiras ----
    # Janela em arco (fundo, alta e discreta)
    add_box("WindowGlass", (1.8, 0.12, 1.6), (0, -7.75, 5.0), window_glass)
    add_uv_sphere("WindowArch", 0.9, (0, -7.75, 5.8), window_glass, scale=(1.0, 0.05, 1.0))
    add_box("WindowSill", (2.2, 0.25, 0.14), (0, -7.85, 4.2), stone)
    add_box("WindowLintel", (2.2, 0.2, 0.14), (0, -7.85, 6.7), stone)

    # Frase escrita na parede (giz claro, legível)
    wall_ink = make_material("WallInk", "#D8D0C0", roughness=0.6)
    add_text("WallPhrase", "Não use o dinheiro que o Estado imprime", (0.0, -7.72, 3.05), wall_ink, size=0.45, extrude=0.03)

    # Tochas (paredes laterais)
    for tx in (-4.5, 4.5):
        add_box(f"TorchBracket_{tx}", (0.12, 0.3, 0.12), (tx, -7.9, 3.2), metal)
        add_cylinder(f"TorchStick_{tx}", 0.05, 0.5, (tx, -7.8, 3.4), wood_dark, vertices=8)
        add_uv_sphere(f"TorchFlame_{tx}", 0.14, (tx, -7.8, 3.72), flame, scale=(0.7, 0.7, 1.4))
        add_light(f"TorchLight_{tx}", (tx, -6.5, 3.6), 180.0, "#FF9A4D", soft_size=1.0, use_shadow=False)

    # Estandarte com escudo e engrenagem
    add_box("Banner", (1.7, 0.06, 1.2), (4.2, -7.8, 4.2), banner_cloth)
    add_box("BannerTrim", (1.7, 0.08, 0.12), (4.2, -7.8, 3.55), shield_gold)
    add_box("Shield", (0.62, 0.06, 0.7), (4.2, -7.75, 4.25), shield_gold, bevel=0.05)
    add_cone("ShieldPoint", 0.31, 0.25, (4.2, -7.75, 3.82), shield_gold, vertices=4)
    add_cylinder("GearDisc", 0.22, 0.07, (4.2, -7.72, 4.5), gear, vertices=16, rotation=(math.pi / 2, 0, 0))
    for g in range(6):
        a = g * math.pi / 3
        add_box(f"GearTooth{g}", (0.09, 0.07, 0.05), (4.2 + 0.27 * math.cos(a), -7.72, 4.5 + 0.27 * math.sin(a)), gear)

    # Prateleiras com frascos, livros e pergaminhos
    add_box("ShelfBoard1", (2.6, 0.6, 0.08), (-4.2, -7.75, 2.4), wood)
    add_box("ShelfBoard2", (2.6, 0.6, 0.08), (-4.2, -7.75, 3.4), wood)
    add_box("ShelfBoard3", (2.6, 0.6, 0.08), (-4.2, -7.75, 4.4), wood)
    for sx in (-5.4, -3.0):
        add_box(f"ShelfSupport_{sx}", (0.12, 0.6, 2.3), (sx, -7.75, 3.4), wood_dark)
    potion_colors = ["#C0392B", "#3A6EA5", "#3E8E5A", "#E0B43C", "#8E44AD", "#E67E22"]
    for i, pc in enumerate(potion_colors):
        px = -5.5 + (i % 3) * 1.0
        pz = 2.5 + (i // 3) * 1.0
        pm = make_material(f"Potion{i}", pc, roughness=0.3, metallic=0.1, emission=pc, emission_strength=0.5)
        add_cylinder(f"Potion{i}_Body", 0.08, 0.22, (px, -7.75, pz), pm, vertices=12)
        add_cylinder(f"Potion{i}_Neck", 0.035, 0.09, (px, -7.75, pz + 0.14), pm, vertices=10)
    book_colors = ["#8A5A2A", "#4A3A6A", "#3A6E5A", "#7A3040"]
    for i, bc in enumerate(book_colors):
        bm = make_material(f"Book{i}", bc, roughness=0.7)
        add_box(f"Book{i}", (0.16, 0.55, 0.24), (-3.5 + i * 0.28, -7.75, 2.52), bm, bevel=0.02)
    for i, rx in enumerate((-5.3, -4.5, -3.7)):
        add_cylinder(f"ScrollRoll{i}", 0.05, 0.5, (rx, -7.75, 3.5), parchment, vertices=10, rotation=(math.pi / 2, 0, 0))

    # ---- Centro: mesa, personagem, laptop, ₿ + raios, pergaminho ----
    add_box("DeskTop", (2.8, 1.1, 0.1), (0, -3.2, 1.0), wood)
    for dx in (-1.25, 1.25):
        add_box(f"DeskLeg_{dx}", (0.14, 0.14, 0.95), (dx, -3.2, 0.48), wood_dark)
    add_box("DeskSkirt", (2.7, 0.06, 0.3), (0, -3.9, 0.75), wood_dark)

    # Personagem sentado atrás da mesa
    build_lab_character("Alquimista", (0, -4.6, 0.0), skin=skin, cloth=cloth_lab, stool=stool, dark=wood_dark)

    # Laptop branco sobre a bancada
    add_box("LaptopBase", (0.85, 0.6, 0.05), (3.9, -3.5, 1.07), white, bevel=0.02)
    add_box("LaptopScreen", (0.85, 0.05, 0.62), (3.9, -3.35, 1.42), white, bevel=0.02)
    add_box("LaptopDisplay", (0.76, 0.04, 0.52), (3.9, -3.34, 1.42), screen)

    # Papel com a palavra "bitcoin" escrita à mão (traços e curvas)
    add_box("BitcoinPaper", (0.95, 0.05, 0.7), (0.0, -3.1, 1.55), parchment, bevel=0.02)
    add_text("BitcoinWord", "bitcoin", (0.0, -3.06, 1.55), ink, size=0.4, extrude=0.04,
             font_path="/usr/share/fonts/opentype/urw-base35/Z003-MediumItalic.otf")

    # Pergaminho vertical com "$" e setas vermelhas
    add_box("ScrollSheet", (0.7, 0.06, 1.15), (-1.15, -3.05, 1.45), parchment, bevel=0.02)
    add_cylinder("ScrollTopRoll", 0.06, 0.72, (-1.15, -3.05, 2.03), wood_dark, vertices=10, rotation=(math.pi / 2, 0, 0))
    add_cylinder("ScrollBotRoll", 0.06, 0.72, (-1.15, -3.05, 0.87), wood_dark, vertices=10, rotation=(math.pi / 2, 0, 0))
    for i, sz in enumerate((1.85, 1.45, 1.05)):
        add_text(f"Dollar{i}", "$", (-1.15, -3.0, sz), ink, size=0.2, extrude=0.03)
    build_arrow("Arrow1", (-1.15, -3.0, 1.62), red, size=0.22)
    build_arrow("Arrow2", (-1.15, -3.0, 1.22), red, size=0.22)

    # ---- Esquerda: bancada e telescópio ----
    add_box("WorkbenchTop", (2.4, 1.0, 0.1), (4.6, -3.5, 1.0), wood)
    for dx in (-1.0, 1.0):
        add_box(f"WorkbenchLeg_{dx}", (0.14, 0.14, 0.95), (4.6 + dx, -3.5, 0.48), wood_dark)
    # Telescópio apontando para cima/direita
    add_cylinder("TelescopeTube", 0.09, 1.2, (4.6, -3.5, 1.35), brass, vertices=16, rotation=(math.pi / 2 - 0.45, 0, 0))
    add_cylinder("TelescopeEye", 0.11, 0.2, (4.6, -3.4, 1.55), metal, vertices=14, rotation=(math.pi / 2 - 0.45, 0, 0))
    add_cylinder("TelescopeMount", 0.06, 0.5, (4.6, -3.5, 1.05), metal, vertices=10)
    add_box("TelescopeBase", (0.5, 0.5, 0.08), (4.6, -3.5, 1.02), metal)

    # ---- Canto do fundo: caldeirão com fumaça low-poly ----
    cauldron = add_uv_sphere("CauldronPot", 0.55, (-4.6, -6.0, 0.55), cauldron_mat, scale=(1.0, 1.0, 0.8))
    add_torus("CauldronRim", 0.52, 0.05, (-4.6, -6.0, 1.0), cauldron_mat)
    for ca in (0.0, math.pi * 2 / 3, math.pi * 4 / 3):
        add_box("CauldronLeg", (0.09, 0.09, 0.5), (-4.6 + 0.32 * math.cos(ca), -6.0 + 0.32 * math.sin(ca), 0.3), cauldron_mat)
    for si, (sx, sy, sz, sr) in enumerate([(0.0, -0.1, 1.6, 0.28), (-0.15, -0.05, 1.95, 0.22), (0.12, 0.05, 2.25, 0.16)]):
        add_facet(f"CauldronSmoke{si}", sr, (-4.6 + sx, -6.0 + sy, sz), smoke, scale=(1.0, 1.0, 1.25))

    # ---- Direita: baú aberto com moedas ----
    add_box("ChestBody", (1.4, 0.8, 0.7), (-4.4, -2.6, 0.4), wood, bevel=0.05)
    add_box("ChestTrimL", (0.06, 0.8, 0.7), (-5.05, -2.6, 0.4), metal)
    add_box("ChestTrimR", (0.06, 0.8, 0.7), (-3.75, -2.6, 0.4), metal)
    lid = add_box("ChestLid", (1.4, 0.06, 0.8), (-4.4, -2.6, 0.9), wood, bevel=0.03)
    lid.rotation_euler = (-math.pi / 2 + 0.3, 0, 0)
    for ci in range(6):
        add_cylinder(f"ChestCoin{ci}", 0.11, 0.03, (-4.3 + (ci % 3) * 0.16 - 0.16, -2.6 - 0.1, 0.55 + (ci // 3) * 0.04), gold, vertices=16, rotation=(math.pi / 2, 0, 0))
    for ci in range(3):
        add_cylinder(f"ChestCoinSpill{ci}", 0.1, 0.03, (-3.9 + ci * 0.12, -2.2, 0.03), gold, vertices=16, rotation=(math.pi / 2, 0, 0))

    # ---- Primeiro plano: duas mesinhas (balança e frascos) ----
    add_box("SmallTableL", (1.1, 0.7, 0.08), (-2.6, 3.8, 0.9), wood)
    add_box("SmallTableL_Leg", (0.1, 0.1, 0.86), (-2.6, 3.8, 0.43), wood_dark)
    add_box("SmallTableR", (1.1, 0.7, 0.08), (2.6, 3.8, 0.9), wood)
    add_box("SmallTableR_Leg", (0.1, 0.1, 0.86), (2.6, 3.8, 0.43), wood_dark)

    # Balança dourada
    add_box("ScaleBase", (0.5, 0.5, 0.1), (-2.6, 3.8, 0.94), gold)
    add_cylinder("ScalePillar", 0.04, 0.55, (-2.6, 3.8, 1.25), brass, vertices=10)
    add_box("ScaleArm", (1.1, 0.04, 0.06), (-2.6, 3.8, 1.55), gold, bevel=0.01)
    for sx in (-0.5, 0.5):
        add_cylinder(f"ScaleChain{sx}", 0.012, 0.22, (-2.6 + sx, 3.8, 1.4), brass, vertices=8)
        add_cylinder(f"ScalePan{sx}", 0.24, 0.04, (-2.6 + sx, 3.8, 1.27), gold, vertices=20, rotation=(math.pi / 2, 0, 0))

    # Frascos de vidro sobre suporte
    add_box("FlaskStandBase", (0.7, 0.5, 0.06), (2.6, 3.8, 0.98), metal)
    for sx in (-0.24, 0.24):
        add_cylinder(f"FlaskStandPost{sx}", 0.03, 0.6, (2.6 + sx, 3.8, 1.3), metal, vertices=10)
    add_box("FlaskStandBar", (0.6, 0.06, 0.05), (2.6, 3.8, 1.6), metal)
    for i, (fx, fcolor) in enumerate([(-0.15, "#C0392B"), (0.15, "#3A6EA5")]):
        fm = make_material(f"Flask{i}", fcolor, roughness=0.2, emission=fcolor, emission_strength=0.4)
        add_uv_sphere(f"Flask{i}_Bulb", 0.11, (2.6 + fx, 3.8, 1.15), fm, scale=(0.8, 0.8, 1.2))
        add_cylinder(f"Flask{i}_Neck", 0.035, 0.14, (2.6 + fx, 3.8, 1.34), fm, vertices=10)

    # ---- Iluminação quente de velas e tochas ----
    add_light("CandleKey", (0.0, 3.0, 2.4), 600.0, "#FFD9A0", soft_size=1.4)
    add_light("DeskCandle", (0.2, -2.0, 1.6), 300.0, "#FFC98A", soft_size=0.7, use_shadow=False)
    add_light("WindowGlow", (0.0, -6.0, 3.5), 160.0, "#5A7A9A", soft_size=1.4, use_shadow=False)
    add_light("BitcoinGlowLight", (0.0, -3.2, 2.4), 260.0, "#FFC44A", soft_size=0.8, use_shadow=False)
    add_light("FireWarmL", (-4.5, -5.5, 3.0), 200.0, "#FF9A4D", soft_size=1.2, use_shadow=False)
    add_light("FireWarmR", (4.5, -5.5, 3.0), 200.0, "#FF9A4D", soft_size=1.2, use_shadow=False)
    add_light("TopFill", (0.0, -2.0, 6.5), 140.0, "#FFE8C8", soft_size=1.6, use_shadow=False)

    # Câmera para capturar a cena toda (altura e distância razoáveis)
    camera = make_camera(scene, lens=34.0)
    scene.camera = camera
    camera.location = (0.0, 6.6, 2.6)
    look_at(camera, (0.0, -2.5, 1.9))


# ---------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--scene", type=int, required=True)
    p.add_argument("--save", type=Path, required=True)
    return p.parse_args(argv)


def main() -> int:
    args = parse_args()
    meta = read_meta()
    total, beats = chapter_frames(meta, args.scene)
    log(f"capítulo {args.scene}: {total} frames; beats {[b[1] for b in beats]}")

    clear_scene()
    scene = bpy.context.scene
    scene.name = f"CofreCena{args.scene}"
    scene.unit_settings.system = "METRIC"

    builders = {1: build_scene_1, 2: build_scene_2, 3: build_scene_3, 4: build_scene_4}
    builders[args.scene](scene, total, beats)

    configure_render(scene, total)
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    try:
        bpy.ops.file.pack_all()
    except RuntimeError:
        pass

    args.save = args.save.expanduser().resolve()
    args.save.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.save))
    log(f"cena salva: {args.save}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
