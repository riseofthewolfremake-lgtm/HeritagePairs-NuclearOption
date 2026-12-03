"""R8 pictures (backface culling on, as Unity draws the skin): hook stowed / down / on deck at 4 deg, the cords from the pilot's eye looking up, canopy rear.

  blender --background X.blend --python blender/lf40/render_r8_lf40.py -- --out DIR --tag r7b|r8 [--contract X.json]
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector as V, Matrix
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[argv.index('--out') + 1], argv[argv.index('--tag') + 1]
C = json.load(open(argv[argv.index('--contract') + 1] if '--contract' in argv else os.path.join(os.path.dirname(bpy.data.filepath), 'lf40_contract.json')))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling, sh.show_cavity, sh.show_shadows = 'STUDIO', 'MATERIAL', True, True, False
sc.render.resolution_x, sc.render.resolution_y = 1300, 800
sc.view_settings.view_transform = 'Standard'
COL = dict(paint=(0.55, 0.60, 0.66, 1), hook=(0.10, 0.10, 0.11, 1), hook_tip=(0.85, 0.83, 0.75, 1), well=(0.75, 0.76, 0.74, 1), mdc=(0.75, 0.10, 0.05, 1),
           ck_frame=(0.22, 0.23, 0.24, 1), ck_grey=(0.40, 0.41, 0.42, 1), structure=(0.8, 0.6, 0.2, 1), interior=(0.3, 0.5, 0.35, 1))
for m in bpy.data.materials:
    m.diffuse_color = COL.get(m.name, (0.3, 0.3, 0.32, 1))
w = bpy.data.worlds.new('w')
sc.world = w
w.color = (0.95, 0.45, 0.85)
sh.background_type = 'WORLD'
for o in bpy.data.objects:
    if o.type == 'MESH' and ('canopy' in o.name or o.name == 'cockpit_combiner_glass'):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        gi = {i for i, m in enumerate(o.data.materials) if m and 'glass' in m.name}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gi], context='FACES')
        bm.to_mesh(o.data)
        bm.free()
cam = bpy.data.cameras.new('c')
co = bpy.data.objects.new('c', cam)
sc.collection.objects.link(co)
sc.camera = co
cam.clip_start = 0.02
hk = bpy.data.objects['tailhook']
M0 = hk.matrix_world.copy()
piv = M0.translation.copy()
h = C['tailhook']
cg = V(C['cg_blender'])


def show(keep):
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name.startswith('store_') or o.name.endswith('_colmesh') or not keep(o.name)


def shot(nm, at, to, deg):
    cam.angle = math.radians(deg)
    co.location = V(at)
    co.rotation_euler = (V(to) - V(at)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{nm}.png')
    bpy.ops.render.render(write_still=True)


def pose(amt):
    a = math.radians((h['stowed_up_deg'] - h['deployed_deg']) * amt)
    hk.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-piv) @ M0


def ext(n):
    return not n.startswith('ckcanopy')


show(ext)
shot('hook_stowed_below', (-1.1, -5.6, -1.6), (0, -4.6, -0.25), 55)
shot('hook_stowed_side', (-3.6, -4.6, -0.2), (0, -4.6, -0.2), 45)
shot('hook_slot_up', (0.0, -4.5, -1.9), (0, -4.501, -0.2), 60)
pose(1)
shot('hook_down_rear', (-2.2, -7.2, -0.9), (0, -4.2, -0.9), 50)
shot('hook_down_root', (-0.75, -4.6, -1.1), (0, -3.75, -0.35), 50)
# the deck at a 4 deg touchdown (wheels just touching): the aircraft stays level in the picture, the deck is tilted
m = C['gear']['main']['R']
p = math.radians(4.0)
up = V((0, math.sin(p), math.cos(p)))                  # deck normal in the aircraft frame, nose 4 deg up
con = V((0, m['wheel_down'][2], m['wheel_down'][1])) + cg - up * C['gear']['wheel_r']
R_ = Matrix.Rotation(-p, 4, 'X')
made = []
for nm, c_, sz, off in (('deck', (0.28, 0.29, 0.30, 1), (3.0, 30.0, 0.02), (0, 0, -0.01)), ('wire', (0.9, 0.75, 0.1, 1), (3.0, 0.04, 0.04), (0, -5.1, 0.06))):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    mt = bpy.data.materials.new(nm)
    mt.diffuse_color = c_
    o.data.materials.append(mt)
    o.matrix_world = Matrix.Translation(con) @ R_ @ Matrix.Translation(V(off)) @ Matrix.Diagonal((*sz, 1))
    made.append(o)
shot('hook_deck_4deg', (-7.5, -2.6, -0.9), (0, -2.6, -0.9), 60)
for o in made:
    bpy.data.objects.remove(o)
pose(0)
show(lambda n: n.startswith(('ckcanopy', 'cockpit_')))
E = V((0, -0.85, 0.74))
shot('cords_eye_up_fwd', E, E + V((0, 0.55, 0.5)), 95)
shot('cords_eye_up_back', E, E + V((0.0, -0.75, 0.45)), 95)
show(ext)
shot('canopy_rear', (-1.0, -3.3, 1.5), (0, -1.8, 0.75), 45)
shot('canopy_front', (-0.9, 1.5, 1.3), (0, 0.1, 0.75), 45)
shot('canopy_top', (-0.6, -0.8, 2.3), (0, -0.85, 0.9), 60)
