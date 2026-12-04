#!/usr/bin/env python3
"""Gera a moeda de Bitcoin como asset reutilizável (Blender Asset).

Uso:
    blender -b --python scripts/build_bitcoin_asset.py

Salva ``assets/props/bitcoin_coin.blend`` com uma collection ``BitcoinCoin``
marcada como asset (moeda + símbolo ₿ + raio azul), auto-contida e em escala
compacta. Pronto para o Asset Browser (adicione ``assets/props/`` como
biblioteca) ou para File > Append/Link.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bpy  # type: ignore
from mathutils import Matrix, Vector  # type: ignore

import build_cofre as bc  # reusa make_material, add_*, build_bitcoin_coin, build_lightning_bolt

OUT = PROJECT_ROOT / "assets" / "props" / "bitcoin_coin.blend"
THUMB = 256


def frame_object(cam, target_pos, distance, height):
    """Orienta a câmera temporária para o alvo (frente +Y)."""
    eye = Vector((0.0, distance, height))
    target = Vector(target_pos)
    cam.location = eye
    d = (target - eye).normalized()
    up = Vector((0.0, 0.0, 1.0))
    right = d.cross(up).normalized()
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    up2 = right.cross(d).normalized()
    rot = Matrix((right, up2, -d)).transposed()
    cam.matrix_world = Matrix.Translation(eye) @ rot.to_4x4()


def main() -> int:
    bc.clear_scene()
    scene = bpy.context.scene

    # Materiais (mesmos do cenário 4, auto-contidos neste arquivo)
    face = bc.make_material("CoinFace", "#F0C070", roughness=0.28, metallic=0.6, emission="#F0C070", emission_strength=0.25)
    symbol = bc.make_material("CoinSymbol", "#9A6A28", roughness=0.4, metallic=0.55)
    edge = bc.make_material("CoinEdge", "#C8923F", roughness=0.3, metallic=0.7)
    bolt = bc.make_material("LightningBolt", "#4C6FFF", roughness=0.2, metallic=0.0, emission="#4C6FFF", emission_strength=2.0)

    # Moeda compacta (diâmetro ~1 unidade) centrada na origem
    coin = bc.build_bitcoin_coin("BitcoinCoin", (0.0, 0.0, 0.0), radius=0.5, thickness=0.07,
                                 face=face, symbol=symbol, edge=edge)

    # Raio cruzando, proporcional à moeda
    ray = bc.build_lightning_bolt("LightningBolt", (0.40, 0.12, 0.02), bolt, size=0.45, thickness=0.03, tilt_z=0.16)
    ray.parent = coin

    # Collection única como asset
    coll = bpy.data.collections.new("BitcoinCoin")
    scene.collection.children.link(coll)
    for obj in list(scene.collection.objects):
        if obj.name in ("Cube", "Light", "Camera"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in list(scene.collection.objects):
        coll.objects.link(obj)
        scene.collection.objects.unlink(obj)

    # Marca a collection como asset (raiz da moeda também fica marcada)
    coll.asset_mark()
    coll.asset_data.description = "Moeda de Bitcoin com símbolo ₿ em relevo e raio azul cruzando. Escala compacta, reutilizável."
    coll.asset_data.author = "Hexarcs"
    coin.asset_mark()
    coin.asset_data.description = coll.asset_data.description

    # Thumbnail: câmera + luzes temporárias só para o preview do asset
    cam_data = bpy.data.cameras.new("ThumbCam")
    cam_data.lens = 45.0
    cam = bpy.data.objects.new("ThumbCam", cam_data)
    scene.collection.objects.link(cam)
    frame_object(cam, (0.0, 0.0, 0.0), 1.8, 0.0)
    lights = [
        bc.add_light("TKey", (0.0, 2.0, 1.2), 400.0, "#FFD9A0", soft_size=0.5),
        bc.add_light("TRim", (-1.0, -1.0, 0.5), 200.0, "#FF9A4D", soft_size=0.5),
        bc.add_light("TBlue", (0.6, 1.0, 0.4), 160.0, "#6E8CFF", soft_size=0.5),
    ]
    scene.camera = cam
    scene.render.film_transparent = True

    # Gera o preview do asset (renderiza com a câmera da cena)
    coll.asset_generate_preview()
    coin.asset_generate_preview()

    # Limpa os temporários antes de salvar
    for l in lights:
        bpy.data.objects.remove(l, do_unlink=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    scene.camera = None

    OUT.parent.mkdir(parents=True, exist_ok=True)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    except RuntimeError:
        pass
    print(f"[asset] salvo em {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
