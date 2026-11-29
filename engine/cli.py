#!/usr/bin/env python3
"""Command-line interface for the self-contained Blender cube-orbit engine."""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from engine import config as cfg  # noqa: E402
from engine.blender import (  # noqa: E402
    InstallError,
    blender_environment,
    find_blender_executable,
    install,
)
from engine.video import VideoError, make_video  # noqa: E402


class CliError(RuntimeError):
    pass


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer: {value!r}") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be positive")
    return parsed


def _require_blender() -> Path:
    executable = find_blender_executable()
    if executable is None:
        raise CliError(
            "Blender local não encontrado. Rode primeiro: ./run.sh install"
        )
    return executable


def _scene_overrides(args: argparse.Namespace) -> dict[str, str]:
    mapping = {
        "width": "CUBE_ORBIT_WIDTH",
        "height": "CUBE_ORBIT_HEIGHT",
        "fps": "CUBE_ORBIT_FPS",
        "frames": "CUBE_ORBIT_FRAMES",
        "samples": "CUBE_ORBIT_SAMPLES",
        "engine": "CUBE_ORBIT_ENGINE",
    }
    overrides: dict[str, str] = {}
    for attribute, variable in mapping.items():
        value = getattr(args, attribute, None)
        if value is not None:
            overrides[variable] = str(value)
    if getattr(args, "character", None):
        overrides["CUBE_ORBIT_CHARACTER"] = args.character
    return overrides


def _blender_env(overrides: dict[str, str]) -> dict[str, str]:
    env = blender_environment()
    env.update(overrides)
    return env


def _run_blender_build(
    blender: Path,
    *,
    render: bool,
    env_overrides: dict[str, str],
) -> None:
    script = PROJECT_ROOT / "engine" / "scene_cube_orbit.py"
    cfg.SCENE_BLEND.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(blender),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(script),
        "--",
        "--save",
        str(cfg.SCENE_BLEND),
    ]
    if render:
        command.append("--render")

    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        env=_blender_env(env_overrides),
        check=False,
    )
    if result.returncode != 0:
        raise CliError(
            f"Blender terminou com código {result.returncode}. "
            "Veja o log acima para o detalhe do erro."
        )


def _effective_values(args: argparse.Namespace) -> tuple[int, int, int, int, int]:
    width = args.width if args.width is not None else cfg.WIDTH
    height = args.height if args.height is not None else cfg.HEIGHT
    fps = args.fps if args.fps is not None else cfg.FPS
    frames = args.frames if args.frames is not None else cfg.TOTAL_FRAMES
    samples = args.samples if args.samples is not None else cfg.SAMPLES

    if width % 2 or height % 2:
        raise CliError(
            "A largura e a altura precisam ser pares para H.264/yuv420p. "
            f"Recebido: {width}x{height}."
        )
    if frames < 2:
        raise CliError("O número de frames deve ser pelo menos 2.")
    return width, height, fps, frames, samples


def cmd_install(args: argparse.Namespace) -> int:
    print("[install] instalador local do Blender", flush=True)
    install(force=args.force)
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    blender = _require_blender()
    width, height, fps, frames, samples = _effective_values(args)
    encoder = (args.encoder or cfg.VIDEO_ENCODER).lower()

    # Remove previous output so a failed run can never masquerade as success.
    if cfg.FRAMES_DIR.exists():
        print(f"[render] limpando frames antigos em {cfg.FRAMES_DIR}")
        shutil.rmtree(cfg.FRAMES_DIR)
    cfg.FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    cfg.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cfg.VIDEO_PATH.unlink(missing_ok=True)

    print("[render] configuração efetiva:")
    print(f"         resolução : {width}x{height}")
    print(f"         fps       : {fps}")
    print(f"         frames    : {frames} ({frames / fps:.2f}s)")
    print(f"         amostras  : {samples}")
    print(f"         motor     : {args.engine or cfg.RENDER_ENGINE}")
    print(
        "         personagem: "
        f"{args.character or (cfg.CHARACTER_NAME if cfg.CHARACTER_ENABLED else 'none')}"
    )
    print(f"         câmera    : raio {cfg.ORBIT_RADIUS:g}, altura {cfg.CAMERA_HEIGHT:g}")
    print(f"         vídeo     : {cfg.VIDEO_PATH}")
    print(f"         Blender   : {blender}")
    print(flush=True)

    started = time.monotonic()
    _run_blender_build(
        blender,
        render=True,
        env_overrides=_scene_overrides(args),
    )

    rendered = sorted(cfg.FRAMES_DIR.glob("frame_*.png"))
    if len(rendered) != frames:
        raise CliError(
            f"Esperava {frames} frames, mas encontrei {len(rendered)} em "
            f"{cfg.FRAMES_DIR}."
        )
    print(f"[render] {len(rendered)} frames PNG confirmados", flush=True)

    result = make_video(
        cfg.FRAMES_DIR,
        cfg.VIDEO_PATH,
        fps,
        blender_executable=blender,
        encoder=encoder,
    )
    elapsed = time.monotonic() - started
    print()
    print("=" * 68)
    print("VÍDEO PRONTO")
    print(f"  arquivo : {result.path}")
    print(
        f"  detalhes: {result.width}x{result.height}, {result.fps} fps, "
        f"{result.frame_count} frames, {result.duration:.2f}s"
    )
    print(f"  tamanho : {result.size_bytes / 1024**2:.2f} MiB")
    print(f"  encoder : {result.encoder}")
    print(f"  cena    : {cfg.SCENE_BLEND}")
    print(f"  tempo   : {elapsed:.1f}s")
    print("=" * 68)
    return 0


def cmd_gui(args: argparse.Namespace) -> int:
    blender = _require_blender()
    print("[gui] gerando/atualizando a cena em background...")
    _run_blender_build(
        blender,
        render=False,
        env_overrides=_scene_overrides(args),
    )
    if not cfg.SCENE_BLEND.is_file() or cfg.SCENE_BLEND.stat().st_size == 0:
        raise CliError(f"A cena não foi gerada: {cfg.SCENE_BLEND}")
    print(f"[gui] cena pronta: {cfg.SCENE_BLEND}")

    if args.build_only:
        print("[gui] --build-only: não abrindo a interface gráfica.")
        return 0

    if platform.system().lower() in {"linux", "freebsd"}:
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            raise CliError(
                "Nenhum display gráfico detectado (DISPLAY/WAYLAND_DISPLAY). "
                "Use './run.sh gui --build-only' em ambiente headless."
            )

    print(f"[gui] abrindo Blender com {cfg.SCENE_BLEND}...")
    try:
        # Audio initialization can block headless/remote Linux sessions before
        # Blender creates its window. The scene has no audio, so disable it.
        result = subprocess.run(
            [str(blender), "-noaudio", str(cfg.SCENE_BLEND)],
            cwd=PROJECT_ROOT,
            env=blender_environment(),
            check=False,
        )
    except OSError as exc:
        raise CliError(f"Não foi possível abrir a interface gráfica: {exc}") from exc
    if result.returncode != 0:
        raise CliError(
            f"O Blender gráfico terminou com código {result.returncode}."
        )
    return 0


def _safe_remove(path: Path) -> None:
    resolved = path.resolve()
    root = PROJECT_ROOT.resolve()
    if resolved == root or root not in resolved.parents:
        raise CliError(f"Recusando remover caminho fora do projeto: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)
        print(f"[clean] removido: {resolved}")
    else:
        print(f"[clean] já inexistente: {resolved}")


def cmd_clean(args: argparse.Namespace) -> int:
    _safe_remove(cfg.OUTPUT_DIR)
    _safe_remove(cfg.BUILD_DIR)
    if args.all:
        _safe_remove(cfg.BLENDER_DIR)
    else:
        print(f"[clean] mantendo Blender local em {cfg.BLENDER_DIR} (use --all para remover)")
    return 0


def _add_character_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--character",
        choices=[*cfg.AVAILABLE_CHARACTERS, "none"],
        default=None,
        help="personagem CC0 sobre o cubo (padrão: Knight)",
    )


def _add_render_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--width", type=positive_int, help="largura em pixels (par)")
    parser.add_argument("--height", type=positive_int, help="altura em pixels (par)")
    parser.add_argument("--fps", type=positive_int, help="quadros por segundo")
    parser.add_argument("--frames", type=positive_int, help="total de frames")
    parser.add_argument("--samples", type=positive_int, help="amostras do Eevee/Cycles")
    parser.add_argument(
        "--engine",
        help="EEVEE, CYCLES, WORKBENCH ou identificador exato do Blender",
    )
    parser.add_argument(
        "--encoder",
        choices=["auto", "ffmpeg", "blender"],
        default=None,
        help="encoder do vídeo (padrão: auto)",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run.sh",
        description=(
            "Engine local de renderização: cubo central + câmera em órbita 360°."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_install = subparsers.add_parser(
        "install",
        help="baixa e extrai o Blender oficial dentro de .blender/",
    )
    p_install.add_argument(
        "--force",
        action="store_true",
        help="remove a instalação local e baixa novamente",
    )
    p_install.set_defaults(func=cmd_install)

    p_render = subparsers.add_parser(
        "render",
        help="renderiza os frames e gera output/cube_orbit.mp4",
    )
    _add_render_arguments(p_render)
    _add_character_argument(p_render)
    p_render.set_defaults(func=cmd_render)

    p_gui = subparsers.add_parser(
        "gui",
        help="gera build/scene.blend e abre a interface gráfica do Blender",
    )
    _add_character_argument(p_gui)
    p_gui.add_argument(
        "--build-only",
        action="store_true",
        help="apenas gera/atualiza a cena, sem abrir a interface",
    )
    p_gui.set_defaults(func=cmd_gui)

    p_clean = subparsers.add_parser(
        "clean",
        help="remove output/ e build/ (e .blender/ com --all)",
    )
    p_clean.add_argument(
        "--all",
        action="store_true",
        help="remove também o Blender local em .blender/",
    )
    p_clean.set_defaults(func=cmd_clean)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (CliError, InstallError, VideoError) as exc:
        print(f"\n[erro] {exc}", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("\n[erro] interrompido pelo usuário.", file=sys.stderr)
        return 130
    except subprocess.TimeoutExpired as exc:
        print(f"\n[erro] comando excedeu o tempo limite: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
