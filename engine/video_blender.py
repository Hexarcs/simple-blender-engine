"""Encode the rendered PNG sequence with Blender's Video Sequence Editor.

This is the no-ffmpeg fallback used by engine/video.py. Blender ships with its
own FFmpeg libraries, so it can produce an H.264 MP4 without external tools.

Invoked by Blender, not directly by the user:
    blender -b --factory-startup --python engine/video_blender.py -- ...
"""

from __future__ import annotations

import argparse
import os
import sys
import traceback
from pathlib import Path

import bpy  # type: ignore  # noqa: E402


class EncodeError(RuntimeError):
    pass


def log(message: str) -> None:
    print(f"[vse] {message}", flush=True)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Encode PNG frames using Blender VSE.")
    parser.add_argument("--frames-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fps", type=int, required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    return parser.parse_args(argv)


def collect_frames(frames_dir: Path) -> list[Path]:
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise EncodeError(f"No PNG frames found in {frames_dir}")
    return frames


def get_strip_collection(scene):
    editor = scene.sequence_editor_create()
    # Blender <= 4.x calls these "sequences"; Blender 5.x uses "strips".
    for attribute in ("strips", "sequences"):
        collection = getattr(editor, attribute, None)
        if collection is not None:
            return collection
    raise EncodeError("This Blender version has no VSE strip collection API.")


def add_image_strip(scene, frames: list[Path]):
    collection = get_strip_collection(scene)
    try:
        strip = collection.new_image(
            name="RenderedFrames",
            filepath=str(frames[0]),
            channel=1,
            frame_start=1,
        )
    except TypeError:
        strip = collection.new_image(
            "RenderedFrames",
            str(frames[0]),
            1,
            frame_start=1,
        )

    if not strip.elements:
        raise EncodeError("VSE did not load the first image.")
    for frame in frames[1:]:
        strip.elements.append(frame.name)

    if len(strip.elements) != len(frames):
        raise EncodeError(
            f"VSE loaded {len(strip.elements)} of {len(frames)} frames."
        )
    if hasattr(strip, "colorspace_settings"):
        strip.colorspace_settings.name = "sRGB"
    if hasattr(strip, "transform"):
        strip.transform.scale_x = 1.0
        strip.transform.scale_y = 1.0
    scene.frame_start = 1
    scene.frame_end = len(frames)
    return strip


def find_output_file(output: Path) -> Path | None:
    if output.is_file() and output.stat().st_size > 0:
        return output
    candidates = sorted(
        output.parent.glob(f"{output.stem}*.mp4"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for candidate in candidates:
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate
    return None


def main() -> int:
    args = parse_args()
    frames_dir = args.frames_dir.expanduser().resolve()
    output = args.output.expanduser().resolve()
    frames = collect_frames(frames_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.unlink(missing_ok=True)

    log(f"codificando {len(frames)} frames com o VSE do Blender")
    log(f"saída: {output}")

    scene = bpy.context.scene
    add_image_strip(scene, frames)

    scene.frame_start = 1
    scene.frame_end = len(frames)
    scene.render.fps = args.fps
    scene.render.fps_base = 1.0
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.use_sequencer = True
    scene.render.use_file_extension = True

    # Keep the already-rendered PNGs untouched by an additional view transform.
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # A VSE-only render does not need the 3D scene renderer.
    try:
        scene.render.engine = "BLENDER_WORKBENCH"
    except (TypeError, ValueError):
        pass

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.audio_codec = "NONE"
    scene.render.filepath = str(output.with_suffix(""))

    bpy.ops.render.render(animation=True)

    encoded = find_output_file(output)
    if encoded is None:
        raise EncodeError(f"Blender did not create the expected MP4 in {output.parent}")
    if encoded != output:
        os.replace(encoded, output)
    if not output.is_file() or output.stat().st_size == 0:
        raise EncodeError(f"Encoded file is empty: {output}")

    log(f"MP4 criado: {output} ({output.stat().st_size / 1024**2:.2f} MiB)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
