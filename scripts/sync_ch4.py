import bpy, math, os

SC = bpy.context.scene
SC.frame_start = 1
SC.frame_end = 1663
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

def remap_action(act, old_start, old_end, new_start, new_end):
    span = old_end - old_start
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            f = kp.co[0]
            if f < old_start - 1e-6:
                nf = 1
            else:
                nf = new_start + (f - old_start) * ((new_end - new_start) / span)
                nf = min(nf, new_end)
            kp.co[0] = nf
            kp.handle_left[0] = nf
            kp.handle_right[0] = nf
        fc.update()

# ---------------- avião ----------------
plane = bpy.data.objects['Airplane']
reset_action(plane, 'Airplane_Sync')
for f, loc in [
    (1, (0, -39.6, 39.0)),
    (120, (0, -32.0, 33.0)),
    (240, (0, -22.0, 26.0)),
    (360, (0, -13.0, 20.0)),
    (420, (0, -9.0, 18.0)),
    (460, (0, -6.0, 17.0)),
    (500, (0, -2.0, 16.0)),
    (510, (0, 0.0, 16.0)),
    (560, (0, 6.0, 18.0)),
    (650, (0, 18.0, 24.0)),
    (760, (0, 32.0, 32.0)),
    (900, (0, 45.0, 40.0)),
]:
    key_loc(plane, f, loc)
key_hide(plane, 1, False)
key_hide(plane, 900, False)
key_hide(plane, 901, True)

# ---------------- bomba ----------------
bomb = bpy.data.objects['Bomb']
reset_action(bomb, 'Bomb_Sync')
for f, loc in [
    (460, (0, -6.0, 16.5)),
    (470, (0, -4.5, 14.0)),
    (480, (0, -3.0, 10.0)),
    (490, (0, -1.5, 6.0)),
    (500, (0, -0.5, 3.5)),
    (510, (0, 0.0, 2.2)),
    (513, (0, 0.0, 2.2)),
]:
    key_loc(bomb, f, loc)
key_scale(bomb, 460, 1.0)
key_scale(bomb, 510, 1.0)
key_scale(bomb, 513, 0.001)
key_hide(bomb, 1, True)
key_hide(bomb, 459, True)
key_hide(bomb, 460, False)
key_hide(bomb, 513, False)
key_hide(bomb, 514, True)

# ---------------- efeitos ----------------
fx_map = {
    'Fx_FlashAction': (102.7, 113.7, 510, 545),
    'Fx_FireAction': (102.7, 131.5, 510, 590),
    'Fx_Smoke_0Action': (105.4, 192.0, 520, 1015),
    'Fx_Smoke_1Action': (105.4, 192.0, 520, 1015),
    'Fx_Smoke_2Action': (105.4, 192.0, 520, 1015),
    'Fx_Debris_0Action': (102.7, 134.3, 510, 610),
    'Fx_Debris_1Action': (102.7, 134.3, 510, 610),
    'Fx_Debris_2Action': (102.7, 134.3, 510, 610),
    'Fx_Debris_3Action': (102.7, 134.3, 510, 610),
    'Fx_Debris_4Action': (102.7, 134.3, 510, 610),
    'Fx_Debris_5Action': (102.7, 134.3, 510, 610),
    'Market_GlassFrontAction': (102.7, 104.1, 510, 514),
    'ShockwaveRingAction': (102.7, 116.4, 510, 555),
    'WaterCannonAction': (104.1, 164.5, 510, 820),
}
for act in bpy.data.actions:
    if act.name in fx_map:
        a, b, c, d = fx_map[act.name]
        remap_action(act, a, b, c, d)

def remap_exact(act, mapping):
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            f = round(kp.co[0], 1)
            nf = mapping.get(f)
            if nf is None:
                nf = 1 if f < min(mapping) else max(mapping.values())
            kp.co[0] = nf
            kp.handle_left[0] = nf
            kp.handle_right[0] = nf
        fc.update()

for act in bpy.data.actions:
    if act.name == 'Market_BlastHoleAction':
        remap_exact(act, {97.2: 505, 98.6: 508, 101.3: 510, 164.5: 820})
    elif act.name == 'Market_ScorchAction':
        remap_exact(act, {97.2: 505, 98.6: 505, 104.1: 514, 112.3: 540, 164.5: 820})
    elif act.name == 'PoisonSkullAction':
        remap_exact(act, {1.0: 1, 135.7: 610, 137.0: 625, 142.5: 650, 150.8: 690,
                          164.5: 735, 178.3: 770, 181.0: 780, 186.5: 900, 192.0: 1015})

# ---------------- câmeras ----------------
cam_prop = bpy.data.objects['Camera_Propeller']
cam_cannon = bpy.data.objects['Camera_Cannon']
cam_orbit = bpy.data.objects['Camera_Orbit']
cam_street = bpy.data.objects['Camera_Street']
cam_fallen = bpy.data.objects['Camera_Fallen']
pivot = bpy.data.objects['Camera_OrbitPivot']
tgt_fallen = bpy.data.objects['Tgt_Fallen']

# órbita
reset_action(pivot, 'Camera_OrbitPivot_Sync')
key_rot(pivot, 361, (0, 0, 1.309))
key_rot(pivot, 509, (0, 0, 0.60))
key_rot(pivot, 800, (0, 0, -1.309))

# rua
reset_action(cam_street, 'Camera_Street_Sync')
for f, loc in [(801, (18.5, 0.0, 1.7)), (930, (15.0, 0.0, 1.7)),
               (1281, (17.0, 0.5, 1.8)), (1400, (14.0, 0.5, 1.7))]:
    key_loc(cam_street, f, loc)

# caído
reset_action(cam_fallen, 'Camera_Fallen_Sync')
for f, loc in [(931, (13.0, -7.0, 2.4)), (1150, (12.0, -6.2, 2.0)),
               (1401, (10.5, -5.3, 1.4)), (1663, (8.5, -4.2, 0.9))]:
    key_loc(cam_fallen, f, loc)
reset_action(tgt_fallen, 'Tgt_Fallen_Sync')
for f, loc in [(931, (5.9, -3.2, 1.0)), (1150, (6.0, -3.6, 0.8)),
               (1401, (6.1, -3.9, 0.6)), (1663, (6.2, -4.2, 0.45))]:
    key_loc(tgt_fallen, f, loc)

# câmera do canhão tombado
cd = bpy.data.cameras.new('Cam_Sync_CannonRubble'); cd.lens = 45
cam_rubble = bpy.data.objects.new('Cam_Sync_CannonRubble', cd)
SC.collection.objects.link(cam_rubble)
cam_rubble.location = (11.0, 0.5, 1.8)
tgt_rubble = bpy.data.objects.new('Cam_Sync_CannonRubble_Target', None)
SC.collection.objects.link(tgt_rubble)
tgt_rubble.location = (4.6, 4.95, 0.8)
con = cam_rubble.constraints.new('TRACK_TO')
con.target = tgt_rubble
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'

add_marker('01_PROP', 1, cam_prop)
add_marker('02_CANNON', 181, cam_cannon)
add_marker('03_ORBIT', 361, cam_orbit)
add_marker('04_STREET', 801, cam_street)
add_marker('05_FALLEN', 931, cam_fallen)
add_marker('06_RUBBLE', 1151, cam_rubble)
add_marker('07_STREET2', 1281, cam_street)
add_marker('08_FALLEN2', 1401, cam_fallen)
SC.camera = cam_prop

# ---------------- comerciante escondido até o eftermath ----------------
for o in SC.objects:
    if o.name.startswith('Merchant'):
        key_hide(o, 1, True)
        key_hide(o, 930, True)
        key_hide(o, 931, False)
        key_hide(o, 1663, False)

try:
    bpy.ops.file.pack_all()
except Exception as e:
    print('pack_all falhou:', e)

SC.frame_set(1)
_sync_path = os.path.join(
    os.path.dirname(bpy.data.filepath), 'house_bomb_sunset_sync.blend')
bpy.ops.wm.save_as_mainfile(filepath=_sync_path)
print('SAVED sync ch4')
