"""Consolidate rendered PNG frames into an H.264 MP4.

Primary encoder: system ffmpeg (libx264, CRF 18, yuv420p, faststart).
Fallback: Blender's bundled FFmpeg through the Video Sequence Editor, so the
pipeline still works when no system ffmpeg is installed.
"""

from __future__ import annotations

import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import config

FRAME_PATTERN = re.compile(r"^frame_(\d+)\.png$")


class VideoError(RuntimeError):
    """Raised when the MP4 cannot be produced."""


@dataclass(frozen=True)
class VideoResult:
    path: Path
    encoder: str
    frame_count: int
    width: int
    height: int
    fps: int
    size_bytes: int

    @property
    def duration(self) -> float:
        return self.frame_count / self.fps if self.fps else 0.0


def log(message: str) -> None:
    print(f"[video] {message}", flush=True)


def _collect_frames(frames_dir: Path) -> tuple[list[Path], int, int]:
    if not frames_dir.is_dir():
        raise VideoError(f"Frames directory does not exist: {frames_dir}")
    frames = sorted(frames_dir.glob("frame_*.png"))
    if not frames:
        raise VideoError(f"No frame_*.png files found in {frames_dir}")

    numbers: list[int] = []
    digits = 4
    for frame in frames:
        match = FRAME_PATTERN.match(frame.name)
        if not match:
            raise VideoError(f"Unexpected frame filename: {frame.name}")
        numbers.append(int(match.group(1)))
        digits = max(digits, len(match.group(1)))

    first = min(numbers)
    expected = list(range(first, first + len(numbers)))
    if numbers != expected:
        missing = sorted(set(expected) - set(numbers))
        raise VideoError(
            "Frame sequence has gaps or duplicates; refusing to encode an "
            f"ambiguous video. Missing: {missing[:10]}"
        )
    return frames, first, digits


def _png_size(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise VideoError(f"Not a valid PNG: {path}")
    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or height <= 0:
        raise VideoError(f"Invalid PNG dimensions in {path}: {width}x{height}")
    return width, height


def _validate_fps(fps: int) -> None:
    if fps <= 0:
        raise VideoError(f"FPS must be positive, got {fps}")


def _ffmpeg_command(
    ffmpeg: str,
    frames_dir: Path,
    first: int,
    digits: int,
    output: Path,
    fps: int,
) -> list[str]:
    pattern = frames_dir / f"frame_%0{digits}d.png"
    return [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-framerate",
        str(fps),
        "-start_number",
        str(first),
        "-i",
        str(pattern),
        "-c:v",
        "libx264",
        "-preset",
        config.FFMPEG_PRESET,
        "-crf",
        str(config.FFMPEG_CRF),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(output),
    ]


def _try_ffmpeg(
    frames_dir: Path,
    output: Path,
    fps: int,
    first: int,
    digits: int,
) -> str | None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        log("ffmpeg não encontrado no PATH; usando o encoder interno do Blender.")
        return None

    output.unlink(missing_ok=True)
    command = _ffmpeg_command(ffmpeg, frames_dir, first, digits, output, fps)
    log(f"codificando com ffmpeg (libx264, CRF {config.FFMPEG_CRF}, yuv420p)...")
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        output.unlink(missing_ok=True)
        detail = (result.stderr or result.stdout).strip()
        log("ffmpeg falhou; acionando fallback pelo VSE do Blender.")
        if detail:
            print(detail[-2000:], file=sys.stderr, flush=True)
        return None
    return "ffmpeg"


def _try_blender_vse(
    blender_executable: Path,
    frames_dir: Path,
    output: Path,
    fps: int,
    width: int,
    height: int,
) -> str:
    helper = config.PROJECT_ROOT / "engine" / "video_blender.py"
    if not helper.is_file():
        raise VideoError(f"Blender VSE helper not found: {helper}")
    if not blender_executable.is_file():
        raise VideoError(f"Blender executable not found: {blender_executable}")

    output.unlink(missing_ok=True)
    command = [
        str(blender_executable),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(helper),
        "--",
        "--frames-dir",
        str(frames_dir),
        "--output",
        str(output),
        "--fps",
        str(fps),
        "--width",
        str(width),
        "--height",
        str(height),
    ]
    log("codificando com o VSE do Blender (sem depender de ffmpeg externo)...")
    from .blender import blender_environment

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        timeout=3600,
        env=blender_environment(),
    )
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        output.unlink(missing_ok=True)
        detail = (result.stderr or result.stdout).strip()
        suffix = f"\n{detail[-3000:]}" if detail else ""
        raise VideoError(f"Blender VSE encoding failed.{suffix}")
    return "blender-vse"


def make_video(
    frames_dir: Path,
    output_path: Path,
    fps: int,
    *,
    blender_executable: Path | None = None,
    encoder: str = "auto",
) -> VideoResult:
    """Encode the PNG sequence and return details of the resulting MP4."""
    frames_dir = Path(frames_dir).expanduser().resolve()
    output_path = Path(output_path).expanduser().resolve()
    _validate_fps(fps)
    encoder = encoder.strip().lower()
    if encoder not in {"auto", "ffmpeg", "blender"}:
        raise VideoError(
            f"Unknown video encoder {encoder!r}; use auto, ffmpeg or blender."
        )

    frames, first, digits = _collect_frames(frames_dir)
    width, height = _png_size(frames[0])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.unlink(missing_ok=True)

    log(
        f"{len(frames)} frames, {width}x{height}, {fps} fps, "
        f"{len(frames) / fps:.2f}s"
    )

    used_encoder: str | None = None
    if encoder in {"auto", "ffmpeg"}:
        if encoder == "ffmpeg" and shutil.which("ffmpeg") is None:
            raise VideoError(
                "ffmpeg was requested but is not installed on this system. "
                "Use --encoder auto or --encoder blender."
            )
        used_encoder = _try_ffmpeg(frames_dir, output_path, fps, first, digits)
        if encoder == "ffmpeg" and used_encoder is None:
            raise VideoError(
                "ffmpeg failed to encode the video. "
                "Use --encoder auto or --encoder blender for the VSE fallback."
            )

    if used_encoder is None and encoder in {"auto", "blender"}:
        if blender_executable is None:
            raise VideoError(
                "ffmpeg is unavailable and no local Blender executable was "
                "provided for the VSE fallback."
            )
        used_encoder = _try_blender_vse(
            Path(blender_executable),
            frames_dir,
            output_path,
            fps,
            width,
            height,
        )

    if used_encoder is None:
        raise VideoError("No video encoder succeeded.")

    if not output_path.is_file() or output_path.stat().st_size <= 0:
        raise VideoError(f"Video was not created or is empty: {output_path}")

    result = VideoResult(
        path=output_path,
        encoder=used_encoder,
        frame_count=len(frames),
        width=width,
        height=height,
        fps=fps,
        size_bytes=output_path.stat().st_size,
    )
    log(
        f"pronto: {result.path} "
        f"({result.size_bytes / 1024**2:.2f} MiB, encoder={used_encoder})"
    )
    return result
