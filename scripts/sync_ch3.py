import bpy, math, os

SC = bpy.context.scene
SC.frame_start = 1
SC.frame_end = 927
SC.render.fps = 24
SC.render.resolution_x = 1280
SC.render.resolution_y = 720
SC.render.resolution_percentage = 100
SC.render.image_settings.file_format = 'PNG'
SC.render.image_settings.color_mode = 'RGB'
SC.render.image_settings.color_depth = '8'
SC.eevee.taa_render_samples = 64
SC.render.film_transparent = False

for m in list(SC.timeline_markers):
    SC.timeline_markers.remove(m)

def add_marker(name, frame, cam):
    m = SC.timeline_markers.new(name, frame=frame)
    m.camera = cam

def reset_action(obj, name):
    ad = obj.animation_data_create()
    ad.action = None
    act = bpy.data.actions.new(name)
    ad.action = act
    return act

def key_loc(obj, frame, loc):
    obj.location = loc
    obj.keyframe_insert('location', frame=frame)

def key_rot(obj, frame, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert('rotation_euler', frame=frame)

def key_hide(obj, frame, hide):
    obj.hide_render = hide
    obj.keyframe_insert('hide_render', frame=frame)

# ---------------- tanques ----------------
TANKS = {
    1: {'start': (34.0, 0.0), 'stand': (31.55, 0.0), 'r0': 0.0, 'far': (119.05, 0.0), 'hit': 330},
    2: {'start': (17.0, 29.445), 'stand': (14.65, 25.375), 'r0': 1.047, 'far': (50.525, 87.512), 'hit': 367},
    3: {'start': (-17.0, 29.445), 'stand': (-13.525, 23.426), 'r0': 2.094, 'far': (-41.525, 71.923), 'hit': 404},
    4: {'start': (-34.0, 0.0), 'stand': (-24.8, 0.0), 'r0': 3.142, 'far': (-65.05, 0.0), 'hit': 441},
    5: {'start': (-17.0, -29.445), 'stand': (-11.275, -19.529), 'r0': 4.189, 'far': (-23.525, -40.746), 'hit': 478},
    6: {'start': (17.0, -29.445), 'stand': (10.15, -17.58), 'r0': 5.236, 'far': (14.525, -25.158), 'hit': 515},
}
for i, t in TANKS.items():
    o = bpy.data.objects[f'Tank_0{i}']
    reset_action(o, f'Tank_0{i}_Sync')
    hit = t['hit']
    key_loc(o, 1, (t['start'][0], t['start'][1], 0.0)); key_rot(o, 1, (0, 0, t['r0']))
    key_loc(o, hit - 15, (t['stand'][0], t['stand'][1], 0.0)); key_rot(o, hit - 15, (0, 0, t['r0']))
    key_loc(o, hit, (t['stand'][0], t['stand'][1], 0.0)); key_rot(o, hit, (0, 0, t['r0']))
    key_loc(o, hit + 18, (t['stand'][0], t['stand'][1], 0.0)); key_rot(o, hit + 18, (0, 0, t['r0'] + math.pi))
    key_loc(o, 927, (t['far'][0], t['far'][1], 0.0)); key_rot(o, 927, (0, 0, t['r0'] + math.pi))

# cores azuis
for i, t in TANKS.items():
    a = t['hit']
    prefix = f'Tank_0{i}_'
    for mat in bpy.data.materials:
        if not mat.name.startswith(prefix) or not mat.use_nodes:
            continue
        ad = mat.node_tree.animation_data
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves:
            if len(fc.keyframe_points) < 2:
                continue
            first = fc.keyframe_points[0].co[1]
            last = fc.keyframe_points[-1].co[1]
            while len(fc.keyframe_points):
                fc.keyframe_points.remove(fc.keyframe_points[0])
            fc.keyframe_points.insert(a - 8, first)
            fc.keyframe_points.insert(a, last)
            fc.update()

# ---------------- jatos de água ----------------
for i, t in TANKS.items():
    jet = bpy.data.objects.get(f'WaterJet_0{i}')
    if jet:
        key_hide(jet, 1, True)
        key_hide(jet, t['hit'] - 1, True)
        key_hide(jet, t['hit'], False)
        key_hide(jet, 927, False)

# ---------------- canhão ----------------
# lê os valores originais e re-ancora nos novos tempos de acerto
orig_hit_frames = [50, 95, 140, 185, 230, 275]
new_hit_frames = [TANKS[i]['hit'] for i in range(1, 7)]
for name in ['Cannon_Yaw', 'Cannon_Pitch']:
    o = bpy.data.objects.get(name)
    if not o or not o.animation_data or not o.animation_data.action:
        continue
    act = o.animation_data.action
    for fc in act.fcurves:
        vals = [fc.evaluate(f) for f in orig_hit_frames]
        # limpa e reinsere
        while len(fc.keyframe_points):
            fc.keyframe_points.remove(fc.keyframe_points[0])
        fc.keyframe_points.insert(1, vals[0])
        for nf, val in zip(new_hit_frames, vals):
            fc.keyframe_points.insert(nf - 8, val)
        fc.keyframe_points.insert(927, vals[-1])
        fc.update()

recoil = bpy.data.objects.get('Cannon_Recoil')
if recoil:
    reset_action(recoil, 'Cannon_Recoil_Sync')
    key_loc(recoil, 1, (0, 0, 0))
    for i in range(1, 7):
        a = TANKS[i]['hit']
        key_loc(recoil, a, (0, 0, 0))
        key_loc(recoil, a + 2, (0, -0.16, 0))
        key_loc(recoil, a + 7, (0, 0, 0))
    key_loc(recoil, 927, (0, 0, 0))

# ---------------- comerciante (comemoração) ----------------
for name, newname in [('Merchant', 'Merchant_Sync'),
                      ('Merchant_Head', 'Merchant_Head_Sync'),
                      ('Merchant_Arm_L', 'Merchant_Arm_L_Sync'),
                      ('Merchant_Arm_R', 'Merchant_Arm_R_Sync')]:
    o = bpy.data.objects.get(name)
    if not o or not o.animation_data or not o.animation_data.action:
        continue
    act = o.animation_data.action
    # remapeia 330..400 -> 536..584
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            f = kp.co[0]
            if f < 330:
                continue
            nf = 536 + (f - 330) * (48.0 / 70.0)
            kp.co[0] = nf
            kp.handle_left[0] = nf
            kp.handle_right[0] = nf
        fc.update()

# ---------------- câmeras ----------------
cam_siege = bpy.data.objects['Camera_Siege']
cam_hero = bpy.data.objects['Camera_Hero']
cam_gunner = bpy.data.objects['Camera_Gunner']
cam_merchant = bpy.data.objects['Camera_Merchant']
cam_finale = bpy.data.objects['Camera_Finale']
tgt_merchant = bpy.data.objects['CamTarget_Merchant']
tgt_finale = bpy.data.objects['CamTarget_Finale']

# comerciante: remapeia ação da câmera e do alvo
for o in [cam_merchant, tgt_merchant]:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                f = kp.co[0]
                nf = 536 + (f - 330) * (48.0 / 70.0)
                kp.co[0] = nf
                kp.handle_left[0] = nf
                kp.handle_right[0] = nf
            fc.update()

# finale: câmera explícita
reset_action(cam_finale, 'Camera_Finale_Sync')
key_loc(cam_finale, 585, (55.0, -31.8, 32.0))
key_loc(cam_finale, 927, (58.0, -34.0, 40.0))
reset_action(tgt_finale, 'CamTarget_Finale_Sync')
key_loc(tgt_finale, 585, (5.4, 0.0, 1.2))
key_loc(tgt_finale, 927, (5.4, 0.0, 1.2))

add_marker('01_MASTER', 1, cam_siege)
add_marker('01B_HERO_WAIT', 151, cam_hero)
add_marker('01C_MASTER', 251, cam_siege)
add_marker('02_MASTER2', 316, cam_siege)
add_marker('03_REACT1', 330, bpy.data.objects['Camera_React_1'])
add_marker('04_HERO1', 350, cam_hero)
add_marker('05_REACT2', 367, bpy.data.objects['Camera_React_2'])
add_marker('06_GUNNER1', 387, cam_gunner)
add_marker('07_REACT3', 404, bpy.data.objects['Camera_React_3'])
add_marker('08_MASTER3', 424, cam_siege)
add_marker('09_REACT4', 441, bpy.data.objects['Camera_React_4'])
add_marker('10_GUNNER2', 461, cam_gunner)
add_marker('11_HERO2', 478, cam_hero)
add_marker('12_GUNNER3', 498, cam_gunner)
add_marker('13_REACT6', 515, bpy.data.objects['Camera_React_6'])
add_marker('14_MERCHANT', 536, cam_merchant)
add_marker('15_FINALE', 585, cam_finale)
SC.camera = cam_siege

try:
    bpy.ops.file.pack_all()
except Exception as e:
    print('pack_all falhou:', e)

SC.frame_set(1)
_sync_path = os.path.join(
    os.path.dirname(bpy.data.filepath), 'market_tanks_sync.blend')
bpy.ops.wm.save_as_mainfile(filepath=_sync_path)
print('SAVED sync ch3')
