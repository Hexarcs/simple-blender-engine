#!/usr/bin/env python3
"""Câmera da cena 2:
- início: drone voa mais longe e circunda a cena, depois converge para o Galvão;
- depois (348..fim): POV à frente do nariz do Galvão, olhando o 'splitpayment'.
Salva no mesmo arquivo aberto.
"""

import math
import bpy
from mathutils import Matrix, Vector


def drone_look_at(camera, target, roll):
    eye = Vector(camera.location)
    fwd = Vector(target) - eye
    if fwd.length < 1e-6:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    up_world = Vector((0.0, 0.0, 1.0))
    right = fwd.cross(up_world)
    if right.length < 1e-6:
        right = Vector((1.0, 0.0, 0.0))
    right.normalize()
    up = right.cross(fwd)
    up.normalize()
    c = math.cos(roll)
    s = math.sin(roll)
    right_r = right * c + up * s
    up_r = -right * s + up * c
    rot = Matrix((right_r, up_r, -fwd)).transposed()
    camera.rotation_euler = rot.to_euler()


def smoothstep(x):
    return x * x * (3.0 - 2.0 * x)


def main():
    scene = bpy.context.scene
    total = scene.frame_end
    fps = 24
    cam = next(o for o in bpy.data.objects if o.type == "CAMERA")
    if cam.animation_data and cam.animation_data.action:
        cam.animation_data.action = None

    galvao = bpy.data.objects["Galvao"]
    galvao_head = Vector((-1.5, -3.0, 1.42))
    galvao_close = Vector((-1.5, -1.2, 1.7))
    scene_center = Vector((0.0, -0.5, 1.5))
    text = Vector((1.35, -0.4, 1.12))

    # Direção que o Galvão encara (horizontal) e ponto à frente do nariz.
    rz = galvao.rotation_euler.z
    face_dir = Vector((-math.sin(rz), math.cos(rz), 0.0)).normalized()
    pov = galvao_head + face_dir * 0.26
    pov.z = 1.45
    pov_end = pov + (text - pov) * 0.08

    FA = 230  # fim da órbita (depois converge para o Galvão)

    # Posição exata no fim da órbita (para emendar com a fase de aproximação).
    t_end = (FA - 1) / fps
    theta_end = -1.4
    rad_end = 4.5 + 0.3 * math.sin(2 * math.pi * t_end / 7.0)
    orbit_end = Vector((rad_end * math.sin(theta_end),
                        rad_end * math.cos(theta_end),
                        2.6 + 0.15 * math.sin(2 * math.pi * t_end / 4.5)))

    for f in range(1, total + 1):
        t = (f - 1) / fps

        if f < 348:
            if f <= FA:
                # Órbita ampla circundando a cena.
                raw = (f - 1) / max(1, FA - 1)
                theta = 1.4 - 2.8 * raw                     # +80° -> -80°
                radius = 4.5 + 0.3 * math.sin(2 * math.pi * t / 7.0)
                bob = 0.15 * math.sin(2 * math.pi * t / 4.5)
                pos = Vector((radius * math.sin(theta),
                              radius * math.cos(theta),
                              2.6 + bob))
                roll = 0.10 * math.sin(2 * math.pi * t / 6.0 + 0.5)
                tgt = Vector((0.0 + 0.2 * math.sin(2 * math.pi * t / 8.0),
                              -0.5,
                              1.5 + 0.06 * math.sin(2 * math.pi * t / 5.0)))
            else:
                # Converge da órbita até o Galvão (foco no cobrador).
                raw = (f - FA) / max(1, 347 - FA)
                e = smoothstep(raw)
                pos = orbit_end + (galvao_close - orbit_end) * e
                tgt = scene_center + (Vector((-1.5, -3.0, 1.35)) - scene_center) * e
                roll = 0.10 * (1.0 - e) * math.sin(2 * math.pi * t / 6.0 + 0.5)
            cam.location = pos
            drone_look_at(cam, tgt, roll)
        else:
            # POV: um pouco à frente do nariz, olhando o texto, leve avanço.
            raw = (f - 348) / max(1, total - 348)
            cam.location = pov + (pov_end - pov) * raw
            drone_look_at(cam, text, 0.0)

        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    bpy.ops.wm.save_mainfile()
    print("[cam2] câmera atualizada e salva no mesmo arquivo")


main()
