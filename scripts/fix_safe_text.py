#!/usr/bin/env python3
"""Corrige o texto 'splitpayment' do cofre: passa a encarar o comerciante (Tobias,
lado -Y do balcão) e remove o espelhamento. Salva no mesmo arquivo aberto.
"""

import math
import bpy

t = bpy.data.objects["SplitPaymentText"]

# Encarar -Y (lado do comerciante) em pé, sem espelhar.
t.rotation_euler = (math.pi / 2, 0.0, 0.0)
t.scale = (1.0, 1.0, 1.0)
# Move para trás do cofre (face voltada ao Tobias).
t.location = (t.location.x, -0.69, t.location.z)

bpy.ops.wm.save_mainfile()
print("[fix] texto do cofre corrigido e salvo no mesmo arquivo")
