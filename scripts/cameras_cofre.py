#!/usr/bin/env python3
"""Converte o dolly contínuo da câmera em cortes (holds por beat da narração).

Abre um .blend já construído, amostra a pose da câmera no início de cada beat
(narração) e re-anima segurando cada pose com um leve push-in, "cortando" entre
os beats. Não altera cenário, personagens nem luz.

Uso:
    blender -b cenaN.blend --python scripts/cameras_cofre.py -- --scene N --out cenaN_cut.blend
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bpy  # type: ignore
from mathutils import Vector  # type: ignore

META_FILE = PROJECT_ROOT / "src" / "videos" / "cofre-fendido" / "meta.json"

CHAPTER_SCENES = {
    1: ["c1_s1_abertura", "c1_s2_balcao", "c1_s3_corte"],
    2: ["c2_s1_chegada", "c2_s2_cobranca", "c2_s3_resposta"],
    3: ["c3_s1_luxo", "c3_s2_desabafo", "c3_s3_ironia"],
    4: ["c4_s1_virada", "c4_s2_pagamento", "c4_s3_moral"],
}


def read_beats(chapter: int):
    with open(META_FILE, "r", encoding="utf-8") as fh:
        meta = json.load(fh)
    ids = CHAPTER_SCENES[chapter]
    scenes = {s["id"]: s for s in meta["scenes"]}
    chapter_start = scenes[ids[0]]["startFrame"]
    beats = []
    for sid in ids:
        s = scenes[sid]
        beats.append((sid, s["startFrame"] - chapter_start + 1, s["durationInFrames"]))
    total = beats[-1][1] + beats[-1][2] - 1
    return total, beats


def find_camera():
    cams = [o for o in bpy.data.objects if o.type == "CAMERA"]
    if not cams:
        raise RuntimeError("nenhuma câmera encontrada no .blend")
    return cams[0]


def apply_cuts(scene, camera, total, beats):
    # Amostra a pose da câmera no início de cada beat e no fim.
    poses = []
    for sid, start, dur in beats:
        scene.frame_set(start)
        poses.append((start, Vector(camera.location), Vector(camera.rotation_euler)))
    scene.frame_set(total)
    poses.append((total, Vector(camera.location), Vector(camera.rotation_euler)))

    # Limpa a animação existente da câmera.
    if camera.animation_data and camera.animation_data.action:
        camera.animation_data.action = None

    # Re-anima: segura cada pose com leve push-in (6%) em direção ao beat seguinte.
    for i, (sid, start, dur) in enumerate(beats):
        end = start + dur - 1
        a_loc, a_rot = poses[i][1], poses[i][2]
        b_loc, b_rot = poses[i + 1][1], poses[i + 1][2]
        for f in range(start, end + 1):
            t = (f - start) / max(1.0, dur - 1.0)
            camera.location = a_loc + (b_loc - a_loc) * (0.06 * t)
            camera.rotation_euler = a_rot + (b_rot - a_rot) * (0.06 * t)
            camera.keyframe_insert(data_path="location", frame=f)
            camera.keyframe_insert(data_path="rotation_euler", frame=f)
    print(f"[cam] {len(beats)} cortes aplicados em {camera.name}")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--scene", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)

    scene = bpy.context.scene
    total, beats = read_beats(args.scene)
    camera = find_camera()
    apply_cuts(scene, camera, total, beats)

    try:
        bpy.context.preferences.filepaths.save_version = 0
    except (AttributeError, TypeError):
        pass
    scene.frame_set(1)
    args.out = args.out.expanduser().resolve()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out))
    print(f"[cam] salvo: {args.out}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)
