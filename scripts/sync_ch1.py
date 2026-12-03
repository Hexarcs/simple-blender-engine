import bpy, math, os
from mathutils import Vector

SC = bpy.context.scene
SC.frame_start = 1
SC.frame_end = 1377
SC.render.fps = 24
SC.render.resolution_x = 1280
SC.render.resolution_y = 720
SC.render.resolution_percentage = 100
SC.render.image_settings.file_format = 'PNG'
SC.render.image_settings.color_mode = 'RGB'
SC.render.image_settings.color_depth = '8'
SC.eevee.taa_render_samples = 64
SC.render.film_transparent = False

# limpar marcadores antigos
for m in list(SC.timeline_markers):
    SC.timeline_markers.remove(m)

def new_empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    SC.collection.objects.link(e)
    e.location = loc
    return e

def new_cam(name, loc, target_loc, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    SC.collection.objects.link(cam)
    cam.location = loc
    tgt = new_empty(name + '_Target', target_loc)
    con = cam.constraints.new('TRACK_TO')
    con.target = tgt
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    return cam, tgt

def add_marker(name, frame, cam):
    m = SC.timeline_markers.new(name, frame=frame)
    m.camera = cam
    return m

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

# ---------------- câmeras ----------------
cam_intro = bpy.data.objects['Camera_Harassment']
cam_two, _ = new_cam('Cam_Sync_TwoShot', (6.8, -4.6, 2.0), (6.3, 0.1, 1.3), 38)
cam_paper, _ = new_cam('Cam_Sync_Paper', (7.6, -2.2, 1.55), (6.45, 0.2, 1.45), 55)
cam_mer, _ = new_cam('Cam_Sync_Merchant', (7.3, -2.8, 1.75), (5.4, 0.0, 1.45), 60)
cam_bur, _ = new_cam('Cam_Sync_Buro', (4.9, -2.1, 1.75), (7.1, 0.3, 1.5), 55)
cam_point, _ = new_cam('Cam_Sync_Point', (8.2, -3.6, 1.5), (5.4, 0.0, 1.25), 40)
cam_wide, _ = new_cam('Cam_Sync_FinalWide', (8.5, -4.2, 2.2), (5.4, 0.0, 1.25), 35)

# push-in final
cam_wide.location = (8.5, -4.2, 2.2)
cam_wide.keyframe_insert('location', frame=1095)
cam_wide.location = (7.6, -3.4, 1.95)
cam_wide.keyframe_insert('location', frame=1377)

add_marker('01_INTRO', 1, cam_intro)
add_marker('02_TWO', 81, cam_two)
add_marker('03_PAPER', 217, cam_paper)
add_marker('04_TWO2', 331, cam_two)
add_marker('05_MER_TAXA', 515, cam_mer)
add_marker('06_BURO_ASSINE', 549, cam_bur)
add_marker('07_MER_ASSALTO', 665, cam_mer)
add_marker('08_BURO_LEI', 744, cam_bur)
add_marker('09_MER_LEI', 771, cam_mer)
add_marker('10_BURO_AMEACA', 812, cam_bur)
add_marker('11_MER_PORTA', 905, cam_point)
add_marker('12_BURO_RECUSA', 954, cam_bur)
add_marker('13_MER_ESTOU', 1003, cam_mer)
add_marker('14_BURO_JEITO', 1030, cam_bur)
add_marker('15_FINAL', 1095, cam_wide)
SC.camera = cam_intro

# ---------------- carro ----------------
car = bpy.data.objects['OfficialCar']
reset_action(car, 'OfficialCar_Sync')
for f, x in [(1, 24.0), (20, 21.0), (40, 16.5), (55, 13.0), (70, 11.0),
             (80, 10.5), (1180, 10.5), (1190, 11.0), (1220, 14.0),
             (1270, 20.0), (1320, 28.0), (1377, 32.0)]:
    key_loc(car, f, (x, -2.2, 0.0))

# ---------------- burocrata ----------------
bur = bpy.data.objects['Bureaucrat']
reset_action(bur, 'Bureaucrat_Sync')
for f, loc, rot in [
    (80, (10.2, -3.3, 0.0), (0, 0, -0.192)),
    (120, (7.2, 0.3, 0.0), (0, 0, -0.192)),
    (812, (7.2, 0.3, 0.0), (0, 0, -0.192)),
    (860, (7.15, 0.3, 0.0), (-0.12, 0, -0.192)),
    (954, (7.2, 0.3, 0.0), (0, 0, -0.192)),
    (1030, (7.2, 0.3, 0.0), (0, 0, -0.192)),
    (1070, (7.2, 0.3, 0.0), (0, 0, -0.192)),
    (1100, (7.3, 0.2, 0.0), (0, 0, 2.95)),
    (1180, (10.0, -0.9, 0.0), (0, 0, 2.95)),
]:
    key_loc(bur, f, loc)
    key_rot(bur, f, rot)
key_hide(bur, 1, True)
key_hide(bur, 80, False)
key_hide(bur, 1184, False)
key_hide(bur, 1185, True)

arm = bpy.data.objects['Bureaucrat_ArmR']
reset_action(arm, 'Bureaucrat_ArmR_Sync')
for f, rot in [
    (80, (0, 0, 0)),
    (120, (0, 0.10, 0)),
    (217, (0, 0.35, 0)),
    (330, (0, 0.35, 0)),
    (500, (0, 0.40, 0)),
    (549, (0, 0.62, 0)),
    (665, (0, 0.55, 0)),
    (812, (-0.18, 0.72, 0)),
    (954, (-0.18, 0.72, 0)),
    (1000, (0, 0.40, 0)),
    (1030, (0, 0.10, 0)),
    (1160, (0, 0.10, 0)),
]:
    key_rot(arm, f, rot)

head = bpy.data.objects['Bureaucrat_Head']
reset_action(head, 'Bureaucrat_Head_Sync')
for f, rot in [
    (80, (0, 0, 0)),
    (120, (0, 0, 0.10)),
    (217, (0.08, 0, 0.12)),
    (549, (0.06, 0, 0.12)),
    (812, (0.18, 0, 0.10)),
    (954, (0.05, 0, 0.10)),
    (1030, (0, 0, 0)),
    (1060, (0, 0, 0.4)),
    (1160, (0, 0, 0.4)),
]:
    key_rot(head, f, rot)

# ---------------- agente ----------------
agent = bpy.data.objects['PoliceAgent']
reset_action(agent, 'PoliceAgent_Sync')
for f, loc, rot in [
    (80, (10.8, -3.3, 0.0), (0, 0, -0.661)),
    (120, (7.8, -1.2, 0.0), (0, 0, -0.661)),
    (812, (7.45, -0.7, 0.0), (0, 0, -0.661)),
    (954, (7.45, -0.7, 0.0), (0, 0, -0.661)),
    (1030, (7.45, -0.7, 0.0), (0, 0, -0.661)),
    (1070, (7.45, -0.7, 0.0), (0, 0, -0.661)),
    (1100, (7.5, -0.8, 0.0), (0, 0, 2.48)),
    (1180, (10.4, -0.85, 0.0), (0, 0, 2.48)),
]:
    key_loc(agent, f, loc)
    key_rot(agent, f, rot)
key_hide(agent, 1, True)
key_hide(agent, 80, False)
key_hide(agent, 1184, False)
key_hide(agent, 1185, True)

# ---------------- comerciante ----------------
mer = bpy.data.objects['Merchant']
reset_action(mer, 'Merchant_Sync')
key_rot(mer, 1, (0, 0, 0))
key_rot(mer, 1377, (0, 0, 0))

mhead = bpy.data.objects['Merchant_Head']
reset_action(mhead, 'Merchant_Head_Sync')
for f, rot in [
    (1, (0, 0, 0)),
    (120, (0, 0, 0)),
    (665, (0, 0, 0)),
    (680, (0, 0, -0.12)),
    (695, (0, 0, 0.12)),
    (710, (0, 0, -0.12)),
    (725, (0, 0, 0.12)),
    (740, (0, 0, -0.12)),
    (771, (0, 0, 0.12)),
    (785, (0, 0, -0.12)),
    (800, (0, 0, 0.12)),
    (815, (0, 0, -0.12)),
    (830, (0, 0, 0.12)),
    (845, (0, 0, -0.12)),
    (860, (0, 0, 0.12)),
    (875, (0, 0, -0.12)),
    (890, (0, 0, 0.12)),
    (905, (0, 0, 0.0)),
    (1000, (0, 0, 0.0)),
    (1005, (0.10, 0, 0.0)),
    (1020, (0, 0, 0.0)),
    (1095, (0, 0, -0.10)),
    (1200, (0, 0, -0.18)),
    (1377, (0, 0, -0.14)),
]:
    key_rot(mhead, f, rot)

marm = bpy.data.objects['Merchant_Arm_R']
reset_action(marm, 'Merchant_Arm_R_Sync')
for f, rot in [
    (1, (0, 0, 0)),
    (660, (0, 0, 0)),
    (672, (0, -2.05, 0)),
    (950, (0, -2.05, 0)),
    (965, (0, 0, 0)),
    (1377, (0, 0, 0)),
]:
    key_rot(marm, f, rot)

# ---------------- ocultar/mostrar filhos do burocrata e do agente ----------------
for o in SC.objects:
    if o.name.startswith(('Bureaucrat_', 'Officer_')) or o.name == 'PoliceAgent':
        # não mexe no pai Bureaucrat (já tem chaves próprias)
        key_hide(o, 1, True)
        key_hide(o, 80, False)
        key_hide(o, 1184, False)
        key_hide(o, 1185, True)
# o papel fica visível só enquanto o burocrata o segura
paper = bpy.data.objects.get('Bureaucrat_Paper')
if paper:
    key_hide(paper, 1, True)
    key_hide(paper, 80, False)
    key_hide(paper, 1184, False)
    key_hide(paper, 1185, True)

# ---------------- re-timar ações das peças do corpo ----------------
def remap_frame(f):
    if f <= 80:
        return f
    if f <= 110:
        return 80 + (f - 80) * (40.0 / 30.0)
    if f <= 262:
        return 120 + (f - 110) * (950.0 / 152.0)
    if f <= 330:
        return 1100 + (f - 262) * (80.0 / 68.0)
    return 1180 + min(4.0, f - 330)

preserve = {'Bureaucrat', 'Bureaucrat_ArmR', 'Bureaucrat_Head', 'PoliceAgent',
            'Merchant', 'Merchant_Head', 'Merchant_Arm_R', 'OfficialCar',
            'Camera_Harassment'}
for act in bpy.data.actions:
    if act.name.startswith(('Bureaucrat_', 'Officer_')) and not act.name.endswith('_Sync'):
        for fc in act.fcurves:
            for kp in fc.keyframe_points:
                kp.co[0] = remap_frame(kp.co[0])
                kp.handle_left[0] = remap_frame(kp.handle_left[0])
                kp.handle_right[0] = remap_frame(kp.handle_right[0])
            fc.update()

# empacotar imagens para o render remoto
try:
    bpy.ops.file.pack_all()
except Exception as e:
    print('pack_all falhou:', e)

SC.frame_set(1)
_sync_path = os.path.join(
    os.path.dirname(bpy.data.filepath), 'burocratic_harassment_sync.blend')
bpy.ops.wm.save_as_mainfile(filepath=_sync_path)
print('SAVED sync ch1')
