import bpy, math, os
from mathutils import Vector

SC = bpy.context.scene
SC.frame_start = 1
SC.frame_end = 1399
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

def key_scale(obj, frame, s):
    obj.scale = (s, s, s)
    obj.keyframe_insert('scale', frame=frame)

def key_hide(obj, frame, hide):
    obj.hide_render = hide
    obj.keyframe_insert('hide_render', frame=frame)

# ---------------- câmeras ----------------
cam_police = bpy.data.objects['Camera_Police']
cam_cannon = bpy.data.objects['Camera_Cannon_Insert']
cam_owner = bpy.data.objects['Camera_Owner_Final']
tgt_police = bpy.data.objects['CamTarget_Police']
tgt_cannon = bpy.data.objects['CamTarget_Cannon_Insert']
tgt_owner = bpy.data.objects['CamTarget_Owner']

reset_action(cam_police, 'Camera_Police_Sync')
for f, loc in [
    (1, (10.5, -2.5, 1.7)),
    (120, (14.5, -6.5, 4.5)),
    (260, (19.0, -10.5, 10.8)),
    (364, (19.0, -9.5, 10.2)),
    (584, (19.0, -4.0, 9.8)),
    (760, (17.5, -3.0, 9.8)),
    (948, (12.5, 17.0, 9.0)),
    (1269, (12.5, 17.0, 9.0)),
]:
    key_loc(cam_police, f, loc)

reset_action(tgt_police, 'CamTarget_Police_Sync')
key_loc(tgt_police, 1, (5.6, 0.6, 1.3))
key_loc(tgt_police, 1399, (5.6, 0.6, 1.3))

reset_action(cam_cannon, 'Camera_Cannon_Insert_Sync')
key_loc(cam_cannon, 365, (6.0, 7.0, 6.8))
key_loc(cam_cannon, 583, (5.1, 6.0, 6.0))
reset_action(tgt_cannon, 'CamTarget_Cannon_Insert_Sync')
key_loc(tgt_cannon, 365, (2.25, 3.75, 5.0))
key_loc(tgt_cannon, 583, (2.25, 3.75, 5.0))

reset_action(cam_owner, 'Camera_Owner_Final_Sync')
key_loc(cam_owner, 1270, (10.5, -2.5, 1.7))
key_loc(cam_owner, 1399, (9.2, -1.6, 1.5))
reset_action(tgt_owner, 'CamTarget_Owner_Sync')
key_loc(tgt_owner, 1270, (5.6, 0.6, 1.3))
key_loc(tgt_owner, 1399, (5.6, 0.6, 1.3))

add_marker('01_OPEN', 1, cam_police)
add_marker('02_CANNON', 365, cam_cannon)
add_marker('03_WATER', 584, cam_police)
add_marker('04_OWNER', 1270, cam_owner)
SC.camera = cam_police

# ---------------- comerciante ----------------
mer = bpy.data.objects['Merchant']
reset_action(mer, 'Merchant_Sync')
for f, loc, rot, s in [
    (1, (5.4, 0.0, 0.09), (0, 0, 0), 0.82),
    (120, (5.4, 0.0, 0.09), (0, 0, 0), 0.82),
    (121, (5.4, 0.0, 0.09), (0, 0, 0), 0.001),
    (1269, (5.4, 0.0, 0.09), (0, 0, 0), 0.001),
    (1270, (5.7, 0.3, 0.09), (0, 0, 0), 0.82),
    (1399, (5.7, 0.3, 0.09), (0, 0, 0), 0.82),
]:
    key_loc(mer, f, loc); key_rot(mer, f, rot); key_scale(mer, f, s)

mhead = bpy.data.objects['Merchant_Head']
reset_action(mhead, 'Merchant_Head_Sync')
key_rot(mhead, 1270, (0, 0, 0))
key_rot(mhead, 1300, (0, 0, 0.12))
key_rot(mhead, 1399, (0, 0, 0.12))

for side, sign in [('L', 1), ('R', -1)]:
    arm = bpy.data.objects[f'Merchant_Arm_{side}']
    reset_action(arm, f'Merchant_Arm_{side}_Sync')
    key_rot(arm, 1270, (0, 0, 0))
    key_rot(arm, 1300, (sign * 2.25, 0, 0))
    key_rot(arm, 1399, (sign * 2.25, 0, 0))

# ---------------- policiais ----------------
A = {1: 584, 2: 629, 3: 674, 4: 719, 5: 764, 6: 809, 7: 854, 8: 899}
OFF = {
    1: ((10.96, -4.88), (7.87, -3.94), -0.46),
    2: ((10.96, -4.88), (8.19, -3.21), -0.37),
    3: ((11.88, -1.67), (8.65, -1.62), -0.19),
    4: ((11.88, -1.67), (8.76, -0.83), -0.09),
    5: ((11.88, 1.67), (8.76, 0.83), 0.09),
    6: ((11.88, 1.67), (8.65, 1.62), 0.19),
    7: ((10.96, 4.88), (8.19, 3.21), 0.37),
    8: ((10.96, 4.88), (7.87, 3.94), 0.46),
}
for i in range(1, 9):
    o = bpy.data.objects.get(f'Officer_0{i}')
    if not o:
        continue
    car, stand, r0 = OFF[i]
    a = A[i]
    reset_action(o, f'Officer_0{i}_Sync')
    key_loc(o, 1, (car[0], car[1], 0.0)); key_rot(o, 1, (0, 0, r0)); key_scale(o, 1, 0.001)
    key_loc(o, 30, (car[0], car[1], 0.0)); key_rot(o, 30, (0, 0, r0)); key_scale(o, 30, 1.0)
    key_loc(o, 120, (stand[0], stand[1], 0.0)); key_rot(o, 120, (0, 0, r0)); key_scale(o, 120, 1.0)
    key_loc(o, a, (stand[0], stand[1], 0.0)); key_rot(o, a, (0, 0, r0)); key_scale(o, a, 1.0)
    key_loc(o, a + 20, (stand[0], stand[1], 0.0)); key_rot(o, a + 20, (0, 0, r0 + math.pi))
    key_loc(o, a + 60, (car[0], car[1], 0.0)); key_rot(o, a + 60, (0, 0, r0 + math.pi)); key_scale(o, a + 60, 0.001)
    key_scale(o, a + 55, 1.0)
    key_hide(o, 1, True)
    key_hide(o, 30, False)
    key_hide(o, a + 60, False)
    key_hide(o, a + 61, True)

# cores dos materiais dos policiais
for i in range(1, 9):
    a = A[i]
    prefix = f'Officer_0{i}_'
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
            # limpar e reinserir apenas dois pontos
            while len(fc.keyframe_points):
                fc.keyframe_points.remove(fc.keyframe_points[0])
            fc.keyframe_points.insert(a - 8, first)
            fc.keyframe_points.insert(a, last)
            fc.update()

# ---------------- viaturas ----------------
cars = [
    (1, (10.96, -4.88, 0.0), -0.419, 2.723, (31.06, -13.83, 0.0), 949, 1080, 1090),
    (2, (11.88, -1.67, 0.0), -0.140, 3.002, (33.67, -4.73, 0.0), 1030, 1160, 1170),
    (3, (11.88, 1.67, 0.0), 0.140, 3.281, (33.67, 4.73, 0.0), 1111, 1240, 1250),
    (4, (10.96, 4.88, 0.0), 0.419, 3.560, (31.06, 13.83, 0.0), 1192, 1320, 1330),
]
for idx, base, r0, r1, far, t0, t1, thide in cars:
    car = bpy.data.objects[f'PoliceCar_0{idx}']
    reset_action(car, f'PoliceCar_0{idx}_Sync')
    key_loc(car, 1, base); key_rot(car, 1, (0, 0, r0))
    key_loc(car, t0, base); key_rot(car, t0, (0, 0, r0))
    key_rot(car, t0 + 20, (0, 0, r1))
    key_loc(car, t1, far); key_rot(car, t1, (0, 0, r1))
    car.hide_render = False
    car.keyframe_insert('hide_render', frame=thide - 1)
    car.hide_render = True
    car.keyframe_insert('hide_render', frame=thide)

# ---------------- canhão ----------------
for name in ['Cannon_Yaw', 'Cannon_Pitch']:
    o = bpy.data.objects.get(name)
    if not o or not o.animation_data or not o.animation_data.action:
        continue
    act = o.animation_data.action
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            f = kp.co[0]
            if f < 50:
                nf = 1
            elif f <= 168:
                nf = 584 + (f - 50) * (315.0 / 118.0)
            else:
                nf = 1399
            kp.co[0] = nf
            kp.handle_left[0] = nf
            kp.handle_right[0] = nf
        fc.update()

recoil = bpy.data.objects.get('Cannon_Recoil')
if recoil:
    reset_action(recoil, 'Cannon_Recoil_Sync')
    key_loc(recoil, 1, (0, 0, 0))
    for a in A.values():
        key_loc(recoil, a, (0, 0, 0))
        key_loc(recoil, a + 2, (0, -0.16, 0))
        key_loc(recoil, a + 7, (0, 0, 0))
    key_loc(recoil, 1399, (0, 0, 0))

for arc_name in ['Cannon_WaterArc', 'PoliceJet_Sweep']:
    arc = bpy.data.objects.get(arc_name)
    if arc:
        key_hide(arc, 1, True)
        key_hide(arc, 583, True)
        key_hide(arc, 584, False)
        key_hide(arc, 1399, False)

try:
    bpy.ops.file.pack_all()
except Exception as e:
    print('pack_all falhou:', e)

SC.frame_set(1)
_sync_path = os.path.join(
    os.path.dirname(bpy.data.filepath), 'police_coercion_sync.blend')
bpy.ops.wm.save_as_mainfile(filepath=_sync_path)
print('SAVED sync ch2')
