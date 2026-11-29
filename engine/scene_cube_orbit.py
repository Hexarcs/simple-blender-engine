"""Build the stylised cube-orbit scene with Blender's bpy API.

Run through the CLI, or directly with:
    blender --background --factory-startup --python engine/scene_cube_orbit.py \
        -- --save build/scene.blend --render
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bpy  # type: ignore  # noqa: E402  (provided by Blender)

from engine import character as character_mod  # noqa: E402
from engine import config as cfg  # noqa: E402


class SceneError(RuntimeError):
    pass


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def log(message: str) -> None:
    print(f"[scene] {message}", flush=True)


def srgb_to_linear(value: float) -> float:
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(color: str) -> tuple[float, float, float, float]:
    value = color.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise SceneError(f"Invalid hex colour: {color!r}")
    try:
        channels = [int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    except ValueError as exc:
        raise SceneError(f"Invalid hex colour: {color!r}") from exc
    return tuple(srgb_to_linear(channel) for channel in channels) + (1.0,)  # type: ignore[return-value]


def clear_scene() -> None:
    """Remove the default scene contents and orphaned data completely."""
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)

    scene = bpy.context.scene
    scene.world = None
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


def make_empty(name: str, location=(0.0, 0.0, 0.0), display_size: float = 0.45):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = display_size
    obj.location = location
    return obj


def point_at(obj, target) -> None:
    constraint = obj.constraints.new("TRACK_TO")
    constraint.name = f"Track {target.name}"
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"


def make_material(
    name: str,
    color_hex: str,
    *,
    metallic: float,
    roughness: float,
    coat: float = 0.0,
):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        output = nodes.get("Material Output") or nodes.new("ShaderNodeOutputMaterial")
        material.node_tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    color = hex_to_linear_rgba(color_hex)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    return material


# ---------------------------------------------------------------------------
# Scene construction
# ---------------------------------------------------------------------------
def build_world(scene) -> None:
    world = bpy.data.worlds.new("CubeOrbitWorld")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is None:
        background = world.node_tree.nodes.new("ShaderNodeBackground")
        output = world.node_tree.nodes.get("World Output")
        if output is None:
            output = world.node_tree.nodes.new("ShaderNodeOutputWorld")
        world.node_tree.links.new(background.outputs["Background"], output.inputs["Surface"])
    background.inputs["Color"].default_value = hex_to_linear_rgba(cfg.WORLD_COLOR)
    background.inputs["Strength"].default_value = cfg.WORLD_STRENGTH
    scene.world = world


def add_floor(scene):
    bpy.ops.mesh.primitive_plane_add(
        size=80.0,
        location=(0.0, 0.0, -(cfg.CUBE_SIZE / 2.0) - 0.002),
    )
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.name = "FloorMesh"
    material = make_material(
        "FloorMaterial",
        cfg.FLOOR_COLOR,
        metallic=0.0,
        roughness=cfg.FLOOR_ROUGHNESS,
    )
    floor.data.materials.append(material)
    return floor


def add_hero_cube(scene):
    bpy.ops.mesh.primitive_cube_add(size=cfg.CUBE_SIZE, location=(0.0, 0.0, 0.0))
    cube = bpy.context.active_object
    cube.name = "HeroCube"
    cube.data.name = "HeroCubeMesh"

    material = make_material(
        "CubeMaterial",
        cfg.CUBE_COLOR,
        metallic=cfg.CUBE_METALLIC,
        roughness=cfg.CUBE_ROUGHNESS,
        coat=0.25,
    )
    cube.data.materials.append(material)

    bevel = cube.modifiers.new("Soft bevel", "BEVEL")
    bevel.width = cfg.CUBE_BEVEL
    bevel.segments = 5
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(30.0)
    bevel.miter_outer = "MITER_ARC"

    for polygon in cube.data.polygons:
        polygon.use_smooth = True
    weighted = cube.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    weighted.keep_sharp = True
    weighted.weight = 60

    cube["description"] = "Stylised central hero cube with bevelled edges"
    return cube


def add_three_point_lights(scene, target):
    light_specs = [
        # name, location, energy, colour, size
        ("Key_Light", (-4.8, -5.2, 6.6), cfg.KEY_LIGHT_ENERGY, cfg.KEY_LIGHT_COLOR, 5.0),
        ("Fill_Light", (5.2, -3.2, 3.4), cfg.FILL_LIGHT_ENERGY, cfg.FILL_LIGHT_COLOR, 6.0),
        ("Rim_Light", (1.2, 5.4, 5.8), cfg.RIM_LIGHT_ENERGY, cfg.RIM_LIGHT_COLOR, 3.0),
    ]
    lights = []
    for name, location, energy, color_hex, size in light_specs:
        data = bpy.data.lights.new(name=f"{name}Data", type="AREA")
        data.energy = energy
        data.shape = "DISK"
        data.size = size
        data.color = hex_to_linear_rgba(color_hex)[:3]
        data.use_shadow = True

        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        point_at(obj, target)
        obj["role"] = name.split("_")[0].lower()
        lights.append(obj)
    return lights


def add_camera(scene, target, character_present: bool = False):
    pivot = make_empty("CameraOrbitPivot", (0.0, 0.0, 0.0), display_size=0.7)

    camera_data = bpy.data.cameras.new("OrbitCameraData")
    camera_data.lens = cfg.CAMERA_LENS_MM
    camera_data.sensor_width = 36.0
    camera_data.clip_start = 0.1
    camera_data.clip_end = 200.0
    # Lens shift adds headroom for the little character while keeping the
    # TRACK_TO empty exactly at the world origin.
    camera_data.shift_y = cfg.CAMERA_SHIFT_Y if character_present else 0.0
    camera_data.dof.use_dof = True
    camera_data.dof.focus_object = target
    camera_data.dof.aperture_fstop = cfg.CAMERA_FSTOP

    camera = bpy.data.objects.new("OrbitCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (cfg.ORBIT_RADIUS, 0.0, cfg.CAMERA_HEIGHT)
    camera.parent = pivot
    point_at(camera, target)
    scene.camera = camera
    return pivot, camera


def animate_orbit(pivot) -> None:
    """Animate one exact 360-degree orbit with linear interpolation.

    Keys are placed at frame 1 (0 degrees) and frame N+1 (360 degrees), while
    the render range ends at frame N. Rendering N frames therefore gives a
    seamless loop with the same angular step at the seam and no duplicate
    frame at the start/end.
    """
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    except (AttributeError, TypeError):
        pass

    pivot.rotation_mode = "XYZ"
    pivot.rotation_euler[2] = 0.0
    pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
    pivot.rotation_euler[2] = math.tau
    pivot.keyframe_insert(
        data_path="rotation_euler",
        index=2,
        frame=cfg.TOTAL_FRAMES + 1,
    )

    action = pivot.animation_data.action if pivot.animation_data else None
    if action is not None:
        # Classic API; harmless to skip on newer slotted actions because the
        # preference above already creates linear keyframes.
        for fcurve in getattr(action, "fcurves", []):
            for keyframe in fcurve.keyframe_points:
                keyframe.interpolation = "LINEAR"

    log(
        "órbita: frame 1 = 0°, "
        f"frame {cfg.TOTAL_FRAMES} = "
        f"{360.0 * (cfg.TOTAL_FRAMES - 1) / cfg.TOTAL_FRAMES:.2f}°, "
        f"loop de 360° com N={cfg.TOTAL_FRAMES} frames"
    )


# ---------------------------------------------------------------------------
# Render setup
# ---------------------------------------------------------------------------
def resolve_engine(scene) -> str:
    requested = cfg.RENDER_ENGINE.strip()
    key = requested.upper()
    aliases = {
        "EEVEE": ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"],
        "EEVEE_NEXT": ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"],
        "BLENDER_EEVEE_NEXT": ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"],
        "BLENDER_EEVEE": ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"],
        "CYCLES": ["CYCLES"],
        "WORKBENCH": ["BLENDER_WORKBENCH"],
        "BLENDER_WORKBENCH": ["BLENDER_WORKBENCH"],
    }
    candidates = aliases.get(key, [requested])

    errors = []
    for candidate in candidates:
        try:
            scene.render.engine = candidate
        except (TypeError, ValueError) as exc:
            errors.append(f"{candidate}: {exc}")
            continue
        actual = scene.render.engine
        log(f"motor de render: {requested!r} -> {actual}")
        return actual

    available = []
    try:
        prop = bpy.types.RenderSettings.bl_rna.properties["engine"]
        available = [item.identifier for item in prop.enum_items]
    except Exception:
        pass
    detail = f" Available engines: {available}." if available else ""
    raise SceneError(
        f"Could not enable render engine {requested!r}.{detail} "
        f"Tried: {candidates}. Errors: {errors}"
    )


def configure_render(scene) -> str:
    if cfg.WIDTH <= 0 or cfg.HEIGHT <= 0:
        raise SceneError("WIDTH and HEIGHT must be positive.")
    if cfg.WIDTH % 2 or cfg.HEIGHT % 2:
        raise SceneError(
            "WIDTH and HEIGHT must be even for yuv420p / H.264 compatibility."
        )
    if cfg.FPS <= 0:
        raise SceneError("FPS must be positive.")
    if cfg.TOTAL_FRAMES < 2:
        raise SceneError("TOTAL_FRAMES must be at least 2.")
    if cfg.ORBIT_RADIUS <= 0:
        raise SceneError("ORBIT_RADIUS must be positive.")

    engine = resolve_engine(scene)
    scene.render.resolution_x = cfg.WIDTH
    scene.render.resolution_y = cfg.HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = cfg.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = cfg.TOTAL_FRAMES
    scene.render.film_transparent = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.use_stamp = False
    scene.render.use_file_extension = True
    scene.render.filepath = str(cfg.FRAMES_DIR / "frame_")
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30

    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True

    if engine == "CYCLES":
        scene.cycles.samples = max(1, cfg.SAMPLES)
        scene.cycles.use_denoising = True
        scene.cycles.device = "CPU"
        scene.cycles.max_bounces = 6
    elif engine.startswith("BLENDER_EEVEE"):
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = max(1, cfg.SAMPLES)
        if hasattr(eevee, "taa_samples"):
            eevee.taa_samples = max(1, cfg.SAMPLES)
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = False
        if hasattr(eevee, "use_gtao"):
            eevee.use_gtao = True
    elif engine == "BLENDER_WORKBENCH":
        log("Workbench não usa iluminação PBR; use EEVEE ou CYCLES para o visual final.")

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass

    cfg.FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    log(f"resolução: {cfg.WIDTH}x{cfg.HEIGHT}, {cfg.FPS} fps")
    log(f"frames: {cfg.TOTAL_FRAMES} (duração {cfg.TOTAL_FRAMES / cfg.FPS:.2f}s)")
    log(f"saída PNG: {cfg.FRAMES_DIR / 'frame_####.png'}")
    return engine


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build the cube orbit scene.")
    parser.add_argument("--save", type=Path, help="Write the .blend file to this path.")
    parser.add_argument(
        "--render",
        action="store_true",
        help="Render the PNG frame sequence after building the scene.",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    clear_scene()
    scene = bpy.context.scene
    scene.name = "CubeOrbit"
    scene.unit_settings.system = "METRIC"

    log("limpando cena padrão e construindo cena...")
    build_world(scene)

    target = make_empty("CameraTarget", (0.0, 0.0, 0.0), display_size=0.35)
    add_floor(scene)
    cube = add_hero_cube(scene)
    character = character_mod.add_character(scene)
    add_three_point_lights(scene, target)
    pivot, camera = add_camera(scene, target, character_present=character is not None)
    animate_orbit(pivot)

    engine = configure_render(scene)
    scene["orbit_degrees"] = 360.0
    scene["total_frames"] = cfg.TOTAL_FRAMES
    scene["render_engine"] = engine
    scene["loop_style"] = "Camera keys at 1 and N+1; N rendered frames, linear."
    scene["config"] = json.dumps(
        {
            "width": cfg.WIDTH,
            "height": cfg.HEIGHT,
            "fps": cfg.FPS,
            "frames": cfg.TOTAL_FRAMES,
            "orbit_radius": cfg.ORBIT_RADIUS,
            "camera_height": cfg.CAMERA_HEIGHT,
            "engine": engine,
            "samples": cfg.SAMPLES,
            "cube_color": cfg.CUBE_COLOR,
            "character": character.name if character else None,
            "character_animation": cfg.CHARACTER_ANIMATION if character else None,
        }
    )
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)

    log(f"cubo: {cube.name}; câmera: {camera.name}; alvo: {target.name}")
    if character:
        log(f"personagem: {character.name} / animação {cfg.CHARACTER_ANIMATION}")
    log("iluminação de 3 pontos: Key, Fill e Rim")

    if args.save:
        save_path = args.save.expanduser().resolve()
        save_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(save_path))
        log(f"cena salva: {save_path}")

    if args.render:
        log("iniciando render da sequência...")
        bpy.ops.render.render(animation=True)
        rendered = sorted(cfg.FRAMES_DIR.glob("frame_*.png"))
        log(f"render concluído: {len(rendered)} frames")
        if len(rendered) < cfg.TOTAL_FRAMES:
            raise SceneError(
                f"Expected at least {cfg.TOTAL_FRAMES} frames, found {len(rendered)}."
            )

    log("pronto")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
