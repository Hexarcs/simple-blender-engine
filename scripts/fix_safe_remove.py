#!/usr/bin/env python3
"""Remove o cofre e coloca o texto 'splitpayment' + moedas diretamente na mesa.
Salva no mesmo arquivo aberto.
"""

import math
import bpy

# 1. Remove o cofre (caixa) e seus componentes.
for name in ("Safe_Left", "Safe_Right", "Safe_Crack", "Safe_Dial"):
    obj = bpy.data.objects.get(name)
    if obj is not None:
        bpy.data.objects.remove(obj, do_unlink=True)

# 2. Texto "splitpayment" em pé sobre a mesa, voltado ao comerciante (-Y).
t = bpy.data.objects["SplitPaymentText"]
t.data.size = 0.12
t.rotation_euler = (math.pi / 2, 0.0, 0.0)  # encara -Y (comerciante), sem espelhar
t.scale = (1.0, 1.0, 1.0)
t.location = (1.35, -0.4, 1.12)  # em pé no tampo da mesa (topo z~1.06)

# 3. Moedas por cima: pilha em frente ao texto (sobre o tampo).
for i, name in enumerate(("CoinPile_0", "CoinPile_1", "CoinPile_2")):
    c = bpy.data.objects.get(name)
    if c is not None:
        c.location = (1.35, -0.15, 1.08 + i * 0.025)

bpy.ops.wm.save_mainfile()
print("[fix] cofre removido; texto + moedas na mesa, salvo no mesmo arquivo")
