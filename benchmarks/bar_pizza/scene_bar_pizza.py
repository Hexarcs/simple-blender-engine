#!/usr/bin/env python3
"""Bar-room scene: four characters, a pizza, a lateral camera move and an orbit.

Camera timeline:
  frames 1..60   lateral float, left -> right, wide view of the table
  frames 61..84  easing transition toward the pizza
  frames 85..144 one 360-degree orbit around the pizza
"""

from __future__ import annotations

import argparse
import math
import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bpy  # type: ignore
from mathutils import Vector  # type: ignore

from engine.character import PROFILES  # noqa: E402

HERE = Path(__file__).resolve().parent
ASSET_DIR = PROJECT_ROOT / "assets" / "characters" / "kaykit-adventurers"
DEFAULT_BLEND = HERE / "scene_bar_pizza.blend"

WIDTH = 1280
HEIGHT = 720
FPS = 24
FRAMES = 144
SAMPLES = 32
ENGINE = "EEVEE"

LATERAL_END = 60
TRANSITION_END = 84
ORBIT_RADIUS = 1.6
ORBIT_HEIGHT = 1.85
PIZZA_TARGET = (0.0, 0.0, 1.08)


def srgb_to_linear(value: float) -> float:
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_color: str) -> tuple[float, float, float, float]:
    value = hex_color.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(hex_color)
    return tuple(
        srgb_to_linear(int(value[index : index + 2], 16) / 255.0)
        for index in (0, 2, 4)
    ) + (1.0,)


def log(message: str) -> None:
    print(f"[bar] {message}", flush=True)


def clear_scene() -> None:
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    bpy.context.scene.world = None
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.images,
        bpy.data.worlds,
        bpy.data.armatures,
        bpy.data.actions,
    ):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def select_only(obj) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def make_material(
    name: str,
    color: str,
    *,
    roughness: float = 0.7,
    metallic: float = 0.0,
    emission: str | None = None,
    emission_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return mat
    bsdf.inputs["Base Color"].default_value = hex_to_linear(color)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        emission_input = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if emission_input is not None:
            emission_input.default_value = hex_to_linear(emission)
        strength_input = bsdf.inputs.get("Emission Strength")
        if strength_input is not None:
            strength_input.default_value = emission_strength
    mat.diffuse_color = hex_to_linear(color)
    return mat


def add_box(
    name: str,
    dimensions: tuple[float, float, float],
    location: tuple[float, float, float],
    material,
    *,
    bevel: float = 0.0,
):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel > 0:
        modifier = obj.modifiers.new("Soft edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 3
    return obj


def add_cylinder(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    material,
    *,
    vertices: int = 24,
    rotation=(0.0, 0.0, 0.0),
):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    return obj


def add_cone(
    name: str,
    radius: float,
    depth: float,
    location: tuple[float, float, float],
    material,
    *,
    vertices: int = 24,
):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius, radius2=0.0, depth=depth, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
    return obj


def add_torus(
    name: str,
    major_radius: float,
    minor_radius: float,
    location: tuple[float, float, float],
    material,
):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_segments=32,
        minor_segments=8,
        location=location,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def add_ico(
    name: str,
    radius: float,
    location: tuple[float, float, float],
    material,
    *,
    scale=(1.0, 1.0, 1.0),
):
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=2, radius=radius, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def point_at(obj, target) -> None:
    constraint = obj.constraints.new("TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"


def make_empty(name: str, location, display_size: float = 0.3):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = display_size
    return obj


# ---------------------------------------------------------------------------
# Room, table and pizza
# ---------------------------------------------------------------------------
def build_world(scene) -> None:
    world = bpy.data.worlds.new("BarInteriorWorld")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = hex_to_linear("#100E0D")
    background.inputs["Strength"].default_value = 0.35
    scene.world = world


def build_room(scene):
    floor_mat = make_material("WoodFloor", "#6D4A31", roughness=0.82)
    wall_mat = make_material("WarmPlaster", "#C2A27C", roughness=0.9)
    ceiling_mat = make_material("Ceiling", "#49352A", roughness=0.85)
    trim_mat = make_material("WoodTrim", "#4C2D1B", roughness=0.65)
    rug_mat = make_material("Rug", "#7B2E2D", roughness=0.98)
    rug_inner_mat = make_material("RugInner", "#B7844A", roughness=0.98)
    window_mat = make_material(
        "NightWindow", "#9FC8EA", roughness=0.2, emission="#B7DFFF", emission_strength=1.2
    )
    picture_mat = make_material("PictureCanvas", "#7A8C78", roughness=0.9)
    bottle_mats = [
        make_material("BottleGreen", "#285A3B", roughness=0.25, metallic=0.1),
        make_material("BottleAmber", "#8A4A1D", roughness=0.25, metallic=0.1),
        make_material("BottleBlue", "#294F6E", roughness=0.25, metallic=0.1),
    ]

    # Floor, walls, ceiling. The camera lives inside this room.
    add_box("Floor", (10.0, 9.0, 0.16), (0.0, 0.0, -0.08), floor_mat)
    add_box("BackWall", (10.0, 0.18, 3.6), (0.0, 4.5, 1.8), wall_mat)
    add_box("FrontWall", (10.0, 0.18, 3.6), (0.0, -4.5, 1.8), wall_mat)
    add_box("LeftWall", (0.18, 9.0, 3.6), (-5.0, 0.0, 1.8), wall_mat)
    add_box("RightWall", (0.18, 9.0, 3.6), (5.0, 0.0, 1.8), wall_mat)
    add_box("Ceiling", (10.0, 9.0, 0.14), (0.0, 0.0, 3.67), ceiling_mat)

    # Baseboards.
    add_box("BaseBack", (9.8, 0.06, 0.16), (0.0, 4.38, 0.1), trim_mat)
    add_box("BaseFront", (9.8, 0.06, 0.16), (0.0, -4.38, 0.1), trim_mat)
    add_box("BaseLeft", (0.06, 8.8, 0.16), (-4.88, 0.0, 0.1), trim_mat)
    add_box("BaseRight", (0.06, 8.8, 0.16), (4.88, 0.0, 0.1), trim_mat)

    # Rug under the table.
    add_box("Rug", (4.8, 4.2, 0.035), (0.0, 0.0, 0.024), rug_mat)
    add_box("RugInner", (4.2, 3.6, 0.012), (0.0, 0.0, 0.048), rug_inner_mat)

    # Back-wall window and frame.
    add_box("WindowPane", (2.3, 0.03, 1.25), (1.6, 4.395, 2.2), window_mat)
    add_box("WindowTop", (2.55, 0.08, 0.12), (1.6, 4.37, 2.88), trim_mat)
    add_box("WindowBottom", (2.55, 0.08, 0.12), (1.6, 4.37, 1.52), trim_mat)
    add_box("WindowLeft", (0.12, 0.08, 1.48), (0.34, 4.37, 2.2), trim_mat)
    add_box("WindowRight", (0.12, 0.08, 1.48), (2.86, 4.37, 2.2), trim_mat)
    add_box("WindowCrossV", (0.045, 0.04, 1.25), (1.6, 4.36, 2.2), trim_mat)
    add_box("WindowCrossH", (2.3, 0.04, 0.045), (1.6, 4.36, 2.2), trim_mat)

    # A shelf with bottles on the back wall.
    add_box("Shelf", (2.6, 0.34, 0.09), (-1.9, 4.2, 1.6), trim_mat)
    for index, (x, height, mat) in enumerate(
        (
            (-2.65, 0.45, bottle_mats[0]),
            (-2.25, 0.55, bottle_mats[1]),
            (-1.85, 0.42, bottle_mats[2]),
            (-1.45, 0.5, bottle_mats[0]),
            (-1.05, 0.4, bottle_mats[1]),
        )
    ):
        add_cylinder(
            f"Bottle_{index}",
            0.075,
            height,
            (x, 4.1, 1.65 + height / 2.0),
            mat,
            vertices=12,
        )

    # Framed pictures on side walls.
    for side, x in (("L", -4.88), ("R", 4.88)):
        add_box(f"PictureFrame_{side}", (0.06, 1.55, 1.15), (x, 1.7, 2.15), trim_mat)
        inward = 0.04 if x < 0 else -0.04
        add_box(
            f"Picture_{side}",
            (0.025, 1.3, 0.9),
            (x + inward, 1.7, 2.15),
            picture_mat,
        )

    log("interior construído")


def build_table_and_pizza():
    table_mat = make_material("BarTableWood", "#7B4B2D", roughness=0.55)
    table_dark = make_material("TablePedestal", "#4B2D1C", roughness=0.65)
    pizza_board_mat = make_material("PizzaBoard", "#A87C4C", roughness=0.65)
    sauce_mat = make_material("TomatoSauce", "#B83A22", roughness=0.55)
    cheese_mat = make_material("Cheese", "#E6B84A", roughness=0.42)
    crust_mat = make_material("Crust", "#C88745", roughness=0.72)
    pepperoni_mat = make_material("Pepperoni", "#8E2B20", roughness=0.5)
    basil_mat = make_material("Basil", "#3F7A35", roughness=0.65)

    add_cylinder("TableBase", 0.46, 0.1, (0, 0, 0.05), table_dark, vertices=32)
    add_cylinder("TablePedestal", 0.17, 0.72, (0, 0, 0.42), table_dark, vertices=24)
    add_cylinder("TableTop", 1.0, 0.16, (0, 0, 0.92), table_mat, vertices=64)

    # Pizza board and pizza.
    add_cylinder("PizzaBoard", 0.72, 0.035, (0, 0, 1.02), pizza_board_mat, vertices=48)
    add_cylinder("PizzaSauce", 0.58, 0.018, (0, 0, 1.048), sauce_mat, vertices=48)
    add_cylinder("PizzaCheese", 0.54, 0.025, (0, 0, 1.07), cheese_mat, vertices=48)
    add_torus("PizzaCrust", 0.58, 0.06, (0, 0, 1.055), crust_mat)

    # Pepperoni arranged in a ring plus a few green basil leaves.
    for index in range(8):
        angle = math.tau * index / 8.0 + 0.15
        radius = 0.30 if index % 2 == 0 else 0.18
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        add_cylinder(
            f"Pepperoni_{index}",
            0.067,
            0.018,
            (x, y, 1.095),
            pepperoni_mat,
            vertices=16,
        )
    for index, (x, y) in enumerate(((0.1, 0.02), (-0.13, 0.12), (0.02, -0.18))):
        add_ico(
            f"Basil_{index}",
            0.045,
            (x, y, 1.105),
            basil_mat,
            scale=(1.5, 0.8, 0.15),
        )

    log("mesa e pizza construídas")


def build_pendant_lamp():
    shade_mat = make_material("LampShade", "#2C2118", roughness=0.4, metallic=0.35)
    cord_mat = make_material("LampCord", "#16110E", roughness=0.8)
    add_cylinder("LampCord", 0.018, 1.05, (0, 0, 3.12), cord_mat, vertices=8)
    add_cone("LampShade", 0.42, 0.3, (0, 0, 2.55), shade_mat, vertices=24)
    light_data = bpy.data.lights.new("PendantLight", "POINT")
    light_data.energy = 230.0
    light_data.color = hex_to_linear("#FFC36B")[:3]
    light_data.shadow_soft_size = 0.18
    light = bpy.data.objects.new("PendantLight", light_data)
    bpy.context.scene.collection.objects.link(light)
    light.location = (0.0, 0.0, 2.3)


def add_lights(scene, target):
    specs = [
        ("FrontFill", (0.0, -4.0, 3.0), 140.0, "#A8C8FF", 3.5),
        ("BackFill", (1.6, 4.0, 2.7), 240.0, "#B9DBFF", 3.0),
        ("SideFill", (3.6, -1.0, 2.4), 110.0, "#FFB87A", 2.5),
    ]
    for name, location, energy, color, size in specs:
        data = bpy.data.lights.new(name, "AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = hex_to_linear(color)[:3]
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = location
        point_at(light, target)


# ---------------------------------------------------------------------------
# Characters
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


def import_character(profile, scene, location, rotation_z: float, scale: float):
    before_objects = set(scene.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(ASSET_DIR / profile.filename))

    imported = [obj for obj in scene.objects if obj not in before_objects]
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError(f"armature não encontrada em {profile.filename}")
    rig = armatures[0]
    rig.name = f"Bar_{profile.name}_Rig"
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = (0.0, 0.0, rotation_z)
    rig.scale = (scale, scale, scale)
    rig.location = location
    rig.show_in_front = True

    collection = bpy.data.collections.new(f"BarCharacter_{profile.name}")
    scene.collection.children.link(collection)
    for obj in imported:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)

    helper_meshes = {
        pb.custom_shape for pb in rig.pose.bones if pb.custom_shape is not None
    }
    for obj in imported:
        if obj.type != "MESH":
            continue
        if obj.name == "Icosphere" or obj in helper_meshes:
            obj.hide_render = True
            obj.hide_viewport = True
            obj.hide_set(True)
            continue
        keep = obj.name.startswith(f"{profile.name}_") or obj.name in profile.equipment
        obj.hide_render = not keep
        obj.hide_viewport = not keep
        obj.hide_set(not keep)

    if rig.animation_data is None:
        rig.animation_data_create()
    for track in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(track)

    new_actions = [action for action in bpy.data.actions if action not in before_actions]
    idle = next(
        (action for action in new_actions if action.name.split(".")[0] == "Idle"),
        None,
    )
    if idle is not None:
        rig.animation_data.action = idle
        try:
            if getattr(idle, "slots", None):
                rig.animation_data.action_slot = idle.slots[0]
        except (AttributeError, TypeError):
            pass
        retime_action(idle, FRAMES + 1)

    log(f"{profile.name} posicionado em {location[:2]}")
    return rig, idle


def build_characters(scene):
    specs = [
        ("Knight", math.radians(35)),
        ("Mage", math.radians(145)),
        ("Barbarian", math.radians(215)),
        ("Rogue", math.radians(325)),
    ]
    keep_actions = []
    for name, angle in specs:
        profile = PROFILES[name]
        radius = 2.0
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        rig, action = import_character(
            profile,
            scene,
            location=(x, y, 0.065),
            rotation_z=angle - math.pi / 2.0,
            scale=0.50,
        )
        if action is not None:
            keep_actions.append(action)

    keep = set(keep_actions)
    for action in list(bpy.data.actions):
        if action not in keep:
            bpy.data.actions.remove(action)
    log(f"4 personagens posicionados; {len(bpy.data.actions)} ações mantidas")


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (
        u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
        u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1],
        u**3 * p0[2] + 3 * u * u * t * p1[2] + 3 * u * t * t * p2[2] + t**3 * p3[2],
    )


def add_camera(scene):
    target = make_empty("PizzaTarget", PIZZA_TARGET, display_size=0.3)
    camera_data = bpy.data.cameras.new("BarCameraData")
    camera_data.lens = 24.0
    camera_data.sensor_width = 36.0
    camera_data.clip_start = 0.05
    camera_data.clip_end = 100.0
    camera = bpy.data.objects.new("BarCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (-2.6, -3.0, 2.2)
    point_at(camera, target)
    scene.camera = camera
    return camera, target


def animate_camera(camera) -> None:
    start_lateral = (-2.6, -3.0, 2.2)
    end_lateral = (2.6, -3.0, 2.2)
    transition_p0 = end_lateral
    transition_p1 = (3.0, -1.8, 2.85)
    transition_p2 = (2.4, -0.55, 2.15)
    transition_p3 = (ORBIT_RADIUS, 0.0, ORBIT_HEIGHT)

    for frame in range(1, FRAMES + 1):
        if frame <= LATERAL_END:
            raw = (frame - 1.0) / max(1.0, LATERAL_END - 1.0)
            ease = 0.5 - 0.5 * math.cos(math.pi * raw)
            x = start_lateral[0] + (end_lateral[0] - start_lateral[0]) * ease
            z = start_lateral[2] + 0.055 * math.sin(math.pi * raw)
            position = (x, start_lateral[1], z)
        elif frame <= TRANSITION_END:
            raw = (frame - LATERAL_END) / max(1.0, TRANSITION_END - LATERAL_END)
            position = cubic_bezier(
                transition_p0,
                transition_p1,
                transition_p2,
                transition_p3,
                raw,
            )
        else:
            raw = (frame - TRANSITION_END) / max(1.0, FRAMES - TRANSITION_END)
            angle = math.tau * raw
            position = (
                ORBIT_RADIUS * math.cos(angle),
                ORBIT_RADIUS * math.sin(angle),
                ORBIT_HEIGHT,
            )
        camera.location = position
        camera.keyframe_insert(data_path="location", frame=frame)

    action = camera.animation_data.action if camera.animation_data else None
    if action:
        for curve in _fcurves(action):
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    log("câmera: dolly lateral, aproximação e uma órbita de 360°")


def configure_render(scene) -> None:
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
    scene.frame_end = FRAMES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30
    scene.render.filepath = str(HERE / "output" / "frames" / "frame_")
    scene.render.use_file_extension = True
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = SAMPLES
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = True
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    log(f"render {WIDTH}x{HEIGHT}, {SAMPLES} amostras, {FPS} fps, {FRAMES} frames")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", type=Path, default=DEFAULT_BLEND)
    parser.add_argument("--render", action="store_true")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    clear_scene()
    scene = bpy.context.scene
    scene.name = "BarPizzaBenchmark"
    scene.unit_settings.system = "METRIC"
    log("construindo interior, mesa e pizza...")
    build_world(scene)
    build_room(scene)
    build_table_and_pizza()
    build_pendant_lamp()
    target = make_empty("LightTarget", (0.0, 0.0, 1.1), display_size=0.3)
    add_lights(scene, target)
    build_characters(scene)
    camera, pizza_target = add_camera(scene)
    animate_camera(camera)
    configure_render(scene)

    (HERE / "output" / "frames").mkdir(parents=True, exist_ok=True)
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

    if args.render:
        bpy.ops.render.render(animation=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
