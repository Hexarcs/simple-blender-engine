"""Central configuration for the cube-orbit scene.

Edit the values below for permanent changes. The render command can also
override the main render values for a single run, e.g.:

    ./run.sh render --width 1920 --height 1080 --fps 30 --frames 240

Environment variables are read when this module is imported. The CLI uses
them to pass one-off overrides to Blender without modifying this file.
"""

from __future__ import annotations

import os
from pathlib import Path


# ---------------------------------------------------------------------------
# Paths (everything stays inside the project)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

BLENDER_VERSION = "4.5.9"
BLENDER_DIR = PROJECT_ROOT / ".blender"
BLENDER_RUNTIME_DIR = BLENDER_DIR / "runtime"
# Keep Blender's config, shader cache and data inside the project.
BLENDER_LOCAL_HOME = BLENDER_DIR / "home"

OUTPUT_DIR = PROJECT_ROOT / "output"
FRAMES_DIR = OUTPUT_DIR / "frames"
VIDEO_FILENAME = "cube_orbit.mp4"
VIDEO_PATH = OUTPUT_DIR / VIDEO_FILENAME

BUILD_DIR = PROJECT_ROOT / "build"
SCENE_BLEND = BUILD_DIR / "scene.blend"

ASSETS_DIR = PROJECT_ROOT / "assets"
CHARACTERS_DIR = ASSETS_DIR / "characters" / "kaykit-adventurers"
AVAILABLE_CHARACTERS = ("Barbarian", "Knight", "Mage", "Rogue")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def _env_str(name: str, default: str) -> str:
    raw = os.environ.get(name)
    return raw.strip() if raw and raw.strip() else default


# ---------------------------------------------------------------------------
# Output / render
# ---------------------------------------------------------------------------
WIDTH = _env_int("CUBE_ORBIT_WIDTH", 1280)
HEIGHT = _env_int("CUBE_ORBIT_HEIGHT", 720)
FPS = _env_int("CUBE_ORBIT_FPS", 24)
TOTAL_FRAMES = _env_int("CUBE_ORBIT_FRAMES", 96)

# "EEVEE", "CYCLES", "WORKBENCH", or an exact Blender engine identifier.
# EEVEE resolves to BLENDER_EEVEE_NEXT (4.x) or BLENDER_EEVEE (5.x) as needed.
RENDER_ENGINE = _env_str("CUBE_ORBIT_ENGINE", "EEVEE")
SAMPLES = _env_int("CUBE_ORBIT_SAMPLES", 32)

# "auto" tries ffmpeg first and falls back to Blender's VSE encoder.
# Use "ffmpeg" or "blender" to force a path.
VIDEO_ENCODER = _env_str("CUBE_ORBIT_VIDEO_ENCODER", "auto")
FFMPEG_CRF = 18
FFMPEG_PRESET = "medium"


# ---------------------------------------------------------------------------
# Camera orbit
# ---------------------------------------------------------------------------
ORBIT_RADIUS = 10.5
CAMERA_HEIGHT = 3.83
CAMERA_LENS_MM = 50.0
CAMERA_FSTOP = 4.0
# Lente deslocada para abrir espaço acima do cubo para o personagem,
# mantendo o Empty de target exatamente na origem.
CAMERA_SHIFT_Y = 0.06


# ---------------------------------------------------------------------------
# Scene look
# ---------------------------------------------------------------------------
CUBE_SIZE = 2.0
CUBE_BEVEL = 0.075
CUBE_COLOR = "#FF6B2C"
CUBE_METALLIC = 0.18
CUBE_ROUGHNESS = 0.27

FLOOR_COLOR = "#141820"
FLOOR_ROUGHNESS = 0.48

WORLD_COLOR = "#070A0F"
WORLD_STRENGTH = 0.35

KEY_LIGHT_COLOR = "#FFE7CF"
KEY_LIGHT_ENERGY = 900.0

FILL_LIGHT_COLOR = "#A9C8FF"
FILL_LIGHT_ENERGY = 420.0

RIM_LIGHT_COLOR = "#FFD5AC"
RIM_LIGHT_ENERGY = 1000.0


# ---------------------------------------------------------------------------
# Character (CC0 KayKit Adventurers, local assets)
# ---------------------------------------------------------------------------
# Use "none" to render the cube only. The CLI also accepts --character.
CHARACTER_NAME = _env_str("CUBE_ORBIT_CHARACTER", "Knight")
CHARACTER_ENABLED = CHARACTER_NAME.strip().lower() not in {"", "none", "off", "0", "false"}
CHARACTER_ANIMATION = _env_str("CUBE_ORBIT_CHARACTER_ANIMATION", "Cheer")
CHARACTER_SCALE = _env_float("CUBE_ORBIT_CHARACTER_SCALE", 0.42)
CHARACTER_ROTATION_DEG = _env_float("CUBE_ORBIT_CHARACTER_ROTATION", 90.0)
CHARACTER_LOOP_SECONDS = _env_float("CUBE_ORBIT_CHARACTER_LOOP_SECONDS", 2.0)
CHARACTER_TOP_GAP = 0.004


def describe() -> str:
    """A compact human-readable summary used by the CLI."""
    return (
        f"{WIDTH}x{HEIGHT} @ {FPS} fps, {TOTAL_FRAMES} frames "
        f"({TOTAL_FRAMES / FPS:.2f}s), engine={RENDER_ENGINE}, "
        f"samples={SAMPLES}, orbit_radius={ORBIT_RADIUS:g}, "
        f"character={CHARACTER_NAME if CHARACTER_ENABLED else 'none'}"
    )
