"""Import and stage the local CC0 KayKit character.

The four included characters are low-poly, rigged chibi adventurers from the
KayKit Adventurers pack (CC0 1.0). This module is imported only inside Blender
because it depends on bpy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import bpy  # type: ignore

from engine import config as cfg


class CharacterError(RuntimeError):
    pass


@dataclass(frozen=True)
class CharacterProfile:
    name: str
    filename: str
    equipment: tuple[str, ...]
    description: str


PROFILES: dict[str, CharacterProfile] = {
    "Barbarian": CharacterProfile(
        "Barbarian",
        "Barbarian.glb",
        ("1H_Axe", "Barbarian_Round_Shield"),
        "bárbaro com machado e escudo",
    ),
    "Knight": CharacterProfile(
        "Knight",
        "Knight.glb",
        ("1H_Sword", "Round_Shield"),
        "cavaleiro com espada e escudo",
    ),
    "Mage": CharacterProfile(
        "Mage",
        "Mage.glb",
        ("1H_Wand", "Spellbook_open"),
        "maga com varinha e grimório",
    ),
    "Rogue": CharacterProfile(
        "Rogue",
        "Rogue.glb",
        ("Knife",),
        "ladina com adaga",
    ),
}


def log(message: str) -> None:
    print(f"[character] {message}", flush=True)


def _fcurves(action) -> list:
    """Return the action channels across old and new Blender action APIs."""
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        try:
            channels = list(legacy)
        except (AttributeError, RuntimeError, TypeError):
            channels = []
        if channels:
            return channels

    channels = []
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            channel_bags = getattr(strip, "channelbags", None)
            if channel_bags:
                for bag in channel_bags:
                    channels.extend(list(getattr(bag, "fcurves", [])))
    return channels


def _loop_action(action, scene_frames: int, fps: int, loop_seconds: float) -> tuple[int, float]:
    """Retime an action to whole loops that align with the video loop.

    Returns (number_of_cycles, frames_per_cycle). The action is shifted to
    start at frame 1 and stretched over exactly ``frames_per_cycle`` frames,
    then F-curve Cycles modifiers repeat it through the whole shot. Because
    the source idle/cheer animations have matching first/last poses, the MP4
    can loop with no animation pop.
    """
    channels = _fcurves(action)
    if not channels:
        raise CharacterError(
            "The glTF importer did not expose any animation F-curves in this "
            "Blender version; cannot set up a looped character animation."
        )

    start, end = action.frame_range
    duration = float(end) - float(start)
    if duration <= 1e-6:
        raise CharacterError(f"Animation {action.name!r} has no duration.")

    video_seconds = scene_frames / max(1, fps)
    cycles = max(1, round(video_seconds / max(0.1, loop_seconds)))
    period = scene_frames / cycles
    scale = period / duration

    for fcurve in channels:
        for point in fcurve.keyframe_points:
            point.co.x = 1.0 + (point.co.x - start) * scale
            point.handle_left.x = 1.0 + (point.handle_left.x - start) * scale
            point.handle_right.x = 1.0 + (point.handle_right.x - start) * scale
        fcurve.update()
        if not any(mod.type == "CYCLES" for mod in fcurve.modifiers):
            modifier = fcurve.modifiers.new(type="CYCLES")
            modifier.mode_before = "REPEAT"
            modifier.mode_after = "REPEAT"

    return cycles, period


def resolve_asset(name: str) -> tuple[CharacterProfile, Path]:
    profile = PROFILES.get(name)
    if profile is None:
        choices = ", ".join(PROFILES)
        raise CharacterError(
            f"Unknown character {name!r}. Available local characters: {choices}."
        )
    path = cfg.CHARACTERS_DIR / profile.filename
    if not path.is_file():
        raise CharacterError(
            f"Character asset not found: {path}. "
            "Run install/setup and check assets/characters/kaykit-adventurers/."
        )
    return profile, path


def add_character(scene) -> CharacterProfile | None:
    """Import the configured character, hide alternate gear, and animate it."""
    if not cfg.CHARACTER_ENABLED:
        log("personagem desativado (modo apenas cubo).")
        return None

    profile, path = resolve_asset(cfg.CHARACTER_NAME)
    if not path.is_file():
        raise CharacterError(f"Character asset not found: {path}")

    before = set(scene.objects)
    log(f"importando {profile.name} ({profile.description}) de {path.name}")
    try:
        bpy.ops.import_scene.gltf(filepath=str(path))
    except (RuntimeError, ValueError) as exc:
        raise CharacterError(f"Could not import {path}: {exc}") from exc
    imported = [obj for obj in scene.objects if obj not in before]
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise CharacterError(
            f"Expected exactly one armature in {path.name}, found {len(armatures)}."
        )
    rig = armatures[0]
    rig.name = f"{profile.name}_Rig"
    rig.show_in_front = True

    collection = bpy.data.collections.new(f"Character_{profile.name}")
    scene.collection.children.link(collection)
    for obj in imported:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        collection.objects.link(obj)

    # The glTF importer creates an icosphere used as a custom bone display
    # shape. It is a helper, not part of the character silhouette.
    helper_meshes = {
        pose_bone.custom_shape
        for pose_bone in rig.pose.bones
        if pose_bone.custom_shape is not None
    }
    kept = []
    hidden = []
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
        (kept if keep else hidden).append(obj.name)

    # Place the little character on top of the central cube, facing the
    # camera at frame 1 (native glTF forward is -Y in Blender).
    rig.rotation_mode = "XYZ"
    rig.rotation_euler[2] = math.radians(cfg.CHARACTER_ROTATION_DEG)
    rig.scale = (cfg.CHARACTER_SCALE,) * 3
    rig.location = (
        0.0,
        0.0,
        cfg.CUBE_SIZE / 2.0 + cfg.CHARACTER_TOP_GAP,
    )

    # Imported animations normally arrive as NLA tracks plus one active action.
    # Remove the NLA stack so only the chosen action drives the character.
    if rig.animation_data is None:
        rig.animation_data_create()
    for track in list(rig.animation_data.nla_tracks):
        rig.animation_data.nla_tracks.remove(track)

    requested = cfg.CHARACTER_ANIMATION
    action = bpy.data.actions.get(requested)
    if action is None and requested != "Idle":
        log(f"animação {requested!r} não encontrada; usando 'Idle'.")
        action = bpy.data.actions.get("Idle")
    if action is None:
        available = sorted(a.name for a in bpy.data.actions)[:8]
        raise CharacterError(
            f"No animation {requested!r} found in {profile.filename}. "
            f"Some available actions: {available}"
        )

    cycles, period = _loop_action(
        action,
        cfg.TOTAL_FRAMES,
        cfg.FPS,
        cfg.CHARACTER_LOOP_SECONDS,
    )
    rig.animation_data.action = action
    try:
        if hasattr(action, "slots") and len(action.slots) > 0:
            rig.animation_data.action_slot = action.slots[0]
    except (AttributeError, TypeError):
        pass

    rig["character_asset"] = profile.name
    rig["character_license"] = "CC0-1.0"
    rig["animation"] = action.name
    rig["animation_cycles"] = cycles
    rig["animation_frames_per_cycle"] = round(period, 3)
    rig["kept_meshes"] = ", ".join(sorted(kept))
    rig["hidden_gear_count"] = len(hidden)

    log(
        f"{profile.name} posicionado sobre o cubo (escala {cfg.CHARACTER_SCALE:g})."
    )
    log(
        f"animação {action.name!r}: {cycles} ciclo(s) de "
        f"{period:.2f} frames ({period / max(1, cfg.FPS):.2f}s), loop contínuo."
    )
    return profile
