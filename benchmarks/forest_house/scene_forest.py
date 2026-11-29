#!/usr/bin/env python3
"""Build the forest/clearing benchmark scene with a cabin and four characters.

Run with the local Blender:
    ./.blender/runtime/blender -b --factory-startup \
        --python benchmarks/forest_house/scene_forest.py

Optional:
    --save <path>   destination .blend
    --render        also render the still/animation after saving
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector  # type: ignore

from engine.character import PROFILES  # noqa: E402

HERE = Path(__file__).resolve().parent
ASSET_DIR = PROJECT_ROOT / "assets" / "characters" / "kaykit-adventurers"
DEFAULT_BLEND = HERE / "scene_forest.blend"

WIDTH = 1280
HEIGHT = 720
FPS = 24
FRAMES = 120
SAMPLES = 32
ENGINE = "EEVEE"

ORBIT_RADIUS = 18.0
CAMERA_HEIGHT = 8.5
CAMERA_TARGET_Z = 1.45
CAMERA_LENS_MM = 30.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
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
    print(f"[forest] {message}", flush=True)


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


def select_only(obj) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def add_box(
    name: str,
    dimensions: tuple[float, float, float],
    location: tuple[float, float, float],
    material,
    *,
    rotation=(0.0, 0.0, 0.0),
    bevel: float = 0.0,
):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    select_only(obj)
    obj.scale = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler = rotation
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
    vertices: int = 8,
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
    vertices: int = 9,
):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius, radius2=0.0, depth=depth, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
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


def make_empty(name: str, location, display_size: float = 0.4):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = display_size
    return obj


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
def build_world(scene) -> None:
    world = bpy.data.worlds.new("ForestSky")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = hex_to_linear("#75B2E6")
    background.inputs["Strength"].default_value = 0.65
    scene.world = world


def add_ground(scene):
    ground_mat = make_material("Grass", "#527C43", roughness=0.92)
    bpy.ops.mesh.primitive_plane_add(size=90.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Ground"
    ground.data.materials.append(ground_mat)

    clearing_mat = make_material("ClearingDirt", "#806444", roughness=0.95)
    add_cylinder(
        "Clearing",
        radius=6.5,
        depth=0.035,
        location=(0.0, 0.0, 0.018),
        material=clearing_mat,
        vertices=64,
    )

    path_mat = make_material("Path", "#AA9270", roughness=0.9)
    add_box(
        "Path",
        (1.35, 4.0, 0.045),
        (0.0, -4.5, 0.035),
        path_mat,
        bevel=0.08,
    )


def build_house():
    wall_mat = make_material("CabinWalls", "#E7D3AD", roughness=0.8)
    beam_mat = make_material("CabinBeams", "#65402A", roughness=0.75)
    roof_mat = make_material("CabinRoof", "#9C4A32", roughness=0.72)
    stone_mat = make_material("Foundation", "#6E655C", roughness=0.94)
    door_mat = make_material("Door", "#5C3522", roughness=0.62)
    wood_mat = make_material("Porch", "#8B6542", roughness=0.8)
    window_mat = make_material(
        "WarmWindow", "#F2C46B", roughness=0.2, emission="#FFD06A", emission_strength=1.4
    )

    add_box("Foundation", (4.7, 3.9, 0.3), (0, 0, 0.15), stone_mat, bevel=0.06)
    add_box("HouseBody", (4.2, 3.4, 2.4), (0, 0, 1.5), wall_mat, bevel=0.09)

    # Four corner beams.
    for x in (-2.06, 2.06):
        for y in (-1.66, 1.66):
            add_box(
                "CornerBeam",
                (0.16, 0.16, 2.35),
                (x, y, 1.48),
                beam_mat,
                bevel=0.025,
            )

    # Door and frame.
    add_box("Door", (1.0, 0.10, 1.75), (0, -1.735, 1.18), door_mat, bevel=0.04)
    for x in (-0.62, 0.62):
        add_box("DoorFrameV", (0.12, 0.14, 1.85), (x, -1.75, 1.2), beam_mat, bevel=0.02)
    add_box("DoorFrameTop", (1.35, 0.14, 0.14), (0, -1.75, 2.06), beam_mat, bevel=0.02)
    add_ico("DoorKnob", 0.055, (0.32, -1.81, 1.25), make_material("Brass", "#B88B36", metallic=0.65, roughness=0.3))

    # Front and side windows.
    add_box("FrontWindowFrame", (0.98, 0.10, 0.92), (1.15, -1.735, 1.55), beam_mat, bevel=0.035)
    add_box("FrontWindow", (0.78, 0.035, 0.72), (1.15, -1.80, 1.55), window_mat)
    for x_side in (-2.115, 2.115):
        add_box("SideWindowFrame", (0.10, 1.0, 0.94), (x_side, -0.25, 1.55), beam_mat, bevel=0.035)
        outward = -0.06 if x_side < 0 else 0.06
        add_box(
            "SideWindow",
            (0.035, 0.78, 0.72),
            (x_side + outward, -0.25, 1.55),
            window_mat,
        )
        add_box("WindowCrossV", (0.04, 0.06, 0.72), (x_side + outward * 1.6, -0.25, 1.55), beam_mat)
        add_box("WindowCrossH", (0.04, 0.78, 0.06), (x_side + outward * 1.6, -0.25, 1.55), beam_mat)

    # Porch step and posts.
    add_box("Porch", (2.3, 0.9, 0.16), (0, -2.15, 0.1), wood_mat, bevel=0.03)
    for x in (-0.95, 0.95):
        add_box("PorchPost", (0.14, 0.14, 2.25), (x, -2.5, 1.15), beam_mat, bevel=0.02)
    add_box("PorchBeam", (2.1, 0.16, 0.16), (0, -2.5, 2.25), beam_mat, bevel=0.02)

    # Gabled roof, slightly overhanging.
    verts = [
        (-2.6, -2.1, 2.7),
        (2.6, -2.1, 2.7),
        (2.6, 0.0, 3.9),
        (-2.6, 0.0, 3.9),
        (-2.6, 2.1, 2.7),
        (2.6, 2.1, 2.7),
    ]
    faces = [
        (0, 1, 2, 3),
        (3, 2, 5, 4),
        (0, 3, 4),
        (1, 5, 2),
        (0, 4, 5, 1),
    ]
    mesh = bpy.data.meshes.new("RoofMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    roof = bpy.data.objects.new("Roof", mesh)
    bpy.context.scene.collection.objects.link(roof)
    roof.data.materials.append(roof_mat)
    solid = roof.modifiers.new("Roof thickness", "SOLIDIFY")
    solid.thickness = 0.12
    solid.offset = 0.0

    # Ridge cap.
    add_cylinder(
        "RidgeCap",
        radius=0.11,
        depth=5.25,
        location=(0, 0, 3.94),
        material=roof_mat,
        vertices=12,
        rotation=(0.0, math.pi / 2.0, 0.0),
    )

    # Chimney.
    add_box("Chimney", (0.5, 0.5, 1.65), (1.25, 0.75, 3.15), stone_mat, bevel=0.035)
    add_box("ChimneyCap", (0.65, 0.65, 0.12), (1.25, 0.75, 4.0), stone_mat, bevel=0.02)

    # Small door lantern.
    add_ico("Lantern", 0.13, (0.82, -1.9, 2.15), window_mat)

    log("casa construída")
    return roof


def build_trees():
    trunk_mat = make_material("Bark", "#5A3C29", roughness=0.9)
    pine_a = make_material("PineA", "#2F5A38", roughness=0.86)
    pine_b = make_material("PineB", "#3D6B40", roughness=0.86)
    round_a = make_material("RoundA", "#558247", roughness=0.88)
    round_b = make_material("RoundB", "#6B944F", roughness=0.88)
    bush_mat = make_material("Bush", "#426B3D", roughness=0.9)
    rock_mat = make_material("Rocks", "#706A61", roughness=0.95)

    positions = [
        (8.8, 1.4, 1.10, "pine"),
        (7.2, 7.5, 0.95, "round"),
        (-6.2, 8.0, 1.15, "pine"),
        (-9.0, 2.2, 0.92, "round"),
        (-7.3, -6.3, 1.08, "pine"),
        (1.7, -9.0, 0.88, "round"),
        (9.0, -5.2, 1.02, "pine"),
        (-2.2, -8.7, 0.82, "round"),
    ]

    for index, (x, y, scale, kind) in enumerate(positions):
        trunk_height = (2.1 if kind == "pine" else 2.5) * scale
        add_cylinder(
            f"TreeTrunk_{index}",
            radius=0.16 * scale,
            depth=trunk_height,
            location=(x, y, trunk_height / 2.0),
            material=trunk_mat,
            vertices=7,
        )
        if kind == "pine":
            layers = [
                (1.55, 1.85, 1.85),
                (1.18, 1.55, 2.65),
                (0.80, 1.25, 3.35),
            ]
            for layer_index, (radius, depth, z) in enumerate(layers):
                add_cone(
                    f"Pine_{index}_{layer_index}",
                    radius=radius * scale,
                    depth=depth * scale,
                    location=(x, y, z * scale),
                    material=pine_a if layer_index % 2 == 0 else pine_b,
                )
        else:
            add_ico(
                f"RoundCrown_{index}_a",
                radius=1.35 * scale,
                location=(x, y, 3.0 * scale),
                material=round_a,
                scale=(1.0, 1.0, 1.12),
            )
            add_ico(
                f"RoundCrown_{index}_b",
                radius=1.0 * scale,
                location=(x + 0.55 * scale, y - 0.2 * scale, 3.55 * scale),
                material=round_b,
                scale=(1.0, 0.95, 1.1),
            )

    # Bushes and a few rocks in the clearing edge.
    for index, (x, y, scale) in enumerate(((4.7, 3.3, 0.75), (-4.8, 2.7, 0.65), (4.4, -4.1, 0.7))):
        add_ico(
            f"Bush_{index}",
            0.7 * scale,
            (x, y, 0.55 * scale),
            bush_mat,
            scale=(1.1, 1.0, 0.75),
        )
    for index, (x, y, scale) in enumerate(((5.8, -2.0, 0.55), (-5.2, -3.8, 0.42), (2.8, 5.6, 0.38))):
        add_ico(
            f"Rock_{index}",
            0.35 * scale,
            (x, y, 0.22 * scale),
            rock_mat,
            scale=(1.3, 1.0, 0.65),
        )

    log(f"{len(positions)} árvores criadas")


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
    """Stretch the Idle cycle to frames 1..end_frame (N+1) for a perfect loop."""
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

    path = ASSET_DIR / profile.filename
    bpy.ops.import_scene.gltf(filepath=str(path))

    imported = [obj for obj in scene.objects if obj not in before_objects]
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError(f"armature não encontrada em {path}")
    rig = armatures[0]
    rig.name = f"{profile.name}_Rig"
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = (0.0, 0.0, rotation_z)
    rig.scale = (scale, scale, scale)
    rig.location = location
    rig.show_in_front = True

    collection = bpy.data.collections.new(f"Character_{profile.name}")
    scene.collection.children.link(collection)
    for obj in imported:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)

    helper_meshes = {
        pose_bone.custom_shape
        for pose_bone in rig.pose.bones
        if pose_bone.custom_shape is not None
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

    imported_actions = [action for action in bpy.data.actions if action not in before_actions]
    idle = next(
        (action for action in imported_actions if action.name.split(".")[0] == "Idle"),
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

    log(f"{profile.name} posicionado em {location[:2]} com escala {scale}")
    return rig, idle


def build_characters(scene):
    specs = [
        ("Knight", math.radians(25), 4.0),
        ("Mage", math.radians(115), 4.0),
        ("Barbarian", math.radians(200), 4.1),
        ("Rogue", math.radians(295), 4.0),
    ]
    keep_actions = []
    for name, angle, radius in specs:
        profile = PROFILES[name]
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        rig, action = import_character(
            profile,
            scene,
            location=(x, y, 0.045),
            rotation_z=angle - math.pi / 2.0,
            scale=0.55,
        )
        if action is not None:
            keep_actions.append(action)

    # Drop all the extra imported KayKit actions; keep only the four active Idles.
    keep = set(keep_actions)
    for action in list(bpy.data.actions):
        if action not in keep:
            bpy.data.actions.remove(action)
    log(f"4 personagens posicionados; {len(bpy.data.actions)} ações mantidas")


# ---------------------------------------------------------------------------
# Camera and lights
# ---------------------------------------------------------------------------
def add_camera(scene):
    target = make_empty("DroneTarget", (0.0, 0.0, CAMERA_TARGET_Z), display_size=0.5)
    pivot = make_empty("DroneOrbit", (0.0, 0.0, 0.0), display_size=0.8)

    camera_data = bpy.data.cameras.new("DroneCameraData")
    camera_data.lens = CAMERA_LENS_MM
    camera_data.sensor_width = 36.0
    camera_data.clip_start = 0.1
    camera_data.clip_end = 200.0
    camera = bpy.data.objects.new("DroneCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (ORBIT_RADIUS, 0.0, CAMERA_HEIGHT)
    camera.parent = pivot
    point_at(camera, target)
    scene.camera = camera
    return pivot, target, camera


def animate_camera(pivot) -> None:
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except (AttributeError, TypeError):
        pass
    pivot.rotation_mode = "XYZ"
    pivot.rotation_euler[2] = 0.0
    pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
    pivot.rotation_euler[2] = math.tau
    pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=FRAMES + 1)
    action = pivot.animation_data.action if pivot.animation_data else None
    if action:
        for curve in _fcurves(action):
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    log(f"câmera: {FRAMES} frames, 360° com interpolação linear")


def add_lights(scene, target):
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(7.0)
    sun_data.color = hex_to_linear("#FFE4BE")[:3]
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52.0), 0.0, math.radians(-35.0))

    specs = [
        ("SkyFill", (-8.0, -8.0, 11.0), 850.0, "#B9D8FF", 10.0),
        ("BackFill", (8.0, 8.0, 8.0), 450.0, "#FFD5B0", 7.0),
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
    scene.name = "ForestHouseBenchmark"
    scene.unit_settings.system = "METRIC"
    log("construindo cenário...")
    build_world(scene)
    add_ground(scene)
    build_house()
    build_trees()
    build_characters(scene)

    pivot, target, camera = add_camera(scene)
    animate_camera(pivot)
    add_lights(scene, target)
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
