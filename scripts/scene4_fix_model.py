#!/usr/bin/env python3
"""Conserta o Alquimista: remove o banco (assento), deixa 2 pernas humanas e
baixa o corpo para proporções em pé (como os demais bonecos).
Salva no mesmo arquivo aberto.
"""

import bpy

# 1. Remove o banco (assento).
banco = bpy.data.objects.get("Alquimista_Banco")
if banco is not None:
    bpy.data.objects.remove(banco, do_unlink=True)

# 2. Remove 2 das 4 pernas (as de trás).
for name in ("Alquimista_Perna_+0.28_-0.28", "Alquimista_Perna_-0.28_-0.28"):
    leg = bpy.data.objects.get(name)
    if leg is not None:
        bpy.data.objects.remove(leg, do_unlink=True)

# 3. Reposiciona as 2 pernas restantes como pernas humanas (esquerda/direita).
left = bpy.data.objects.get("Alquimista_Perna_-0.28_+0.28")
right = bpy.data.objects.get("Alquimista_Perna_+0.28_+0.28")
if left is not None:
    left.location = (-0.14, 0.0, 0.34)
if right is not None:
    right.location = (0.14, 0.0, 0.34)

# 4. Baixa o corpo para proporções em pé.
for name, loc in (
    ("Alquimista_Torso", (0.0, 0.0, 0.82)),
    ("Alquimista_Cabeca", (0.0, 0.0, 1.42)),
    ("Alquimista_Braco_+0.30", (0.28, 0.0, 0.86)),
    ("Alquimista_Braco_-0.30", (-0.28, 0.0, 0.86)),
):
    o = bpy.data.objects.get(name)
    if o is not None:
        o.location = loc

bpy.ops.wm.save_mainfile()
print("[fixmodel] Alquimista consertado (2 pernas) e salvo no mesmo arquivo")
