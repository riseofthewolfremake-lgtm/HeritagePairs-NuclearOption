"""LF-40 R2 (nose) review renders: the same cameras on the shipped A6M2 r8o and on the LF-40 R2 model, game-like materials (read only).

  blender --background <a6m2.blend | lf40.blend> --python blender/lf40/render_r2_lf40.py -- --out <dir> --tag a6m2|lf40

EEVEE, the render_lf40.py look (sky-grey world, four suns with high-resolution shadows, the livery on the livery UV: A6M2 BDF Matte Gray,
LF-40 the flat R1 placeholder, tinted glass, the exterior canopy layer only). Hidden: stores, the cockpit-view canopy and the two hub
collider meshes (*_colmesh: Unity turns them into colliders, they never render). Shots: the nose from 3/4, side, top and front, into the
intake, the spinner split close, the exhaust slot, the troughs / sensor fairings, under the nose, fus_engine alone seen from its aft
break (turbines in their cans), and two shots with the front row turned 40 deg against the aft row (rows at different angles: R1
visual review). The .blend is never saved. compose_lf40.py puts the pairs side by side.
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]); TAG = argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    for a_, v_ in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
        if hasattr(l, a_):
            setattr(l, a_, v_)
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
TEX = os.path.join(ROOT, 'assets', 'textures_a6m2', 'a6m2_livery_bdf_mattegrey.png') if TAG == 'a6m2' else \
    os.path.join(ROOT, 'assets', 'textures_lf40', 'lf40_livery_placeholder_bdf.png')
img = bpy.data.images.load(TEX, check_existing=True)
pm = bpy.data.materials.get('paint')
if pm is not None:
    pm.use_nodes = True
    nt = pm.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'livery'
    nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
gm = bpy.data.materials.get('glass')
if gm is not None and gm.use_nodes:
    b = [n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if b:
        b[0].inputs['Alpha'].default_value = 0.20; b[0].inputs['Base Color'].default_value = (0.55, 0.70, 0.80, 1); b[0].inputs['Roughness'].default_value = 0.05
    try:
        gm.surface_render_method = 'BLENDED'
    except Exception:
        gm.blend_method = 'BLEND'
for o in bpy.data.objects:
    if o.name.startswith(('store_', 'ckcanopy_')) or o.name.endswith('_colmesh'):
        o.hide_render = True
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.005; cd.clip_end = 300
SH = [   # name, camera, target, ortho scale or None, lens
    ('nose_34', (-2.6, 4.2, 1.1), (0, 1.9, 0.1), None, 50),
    ('nose_side', (-5.0, 1.8, 0.1), (0, 1.8, 0.1), 2.6, 50),
    ('nose_top', (0.0, 1.6, 6.0), (0, 1.6001, 0.0), 2.6, 50),
    ('nose_front', (0.0, 9.0, 0.0), (0, 0, 0.0), 3.4, 50),
    ('intake_close', (0.75, 3.5, 0.45), (0.12, 1.65, 0.0), None, 55),
    ('spinner_split', (-0.95, 2.45, 0.40), (0, 2.13, 0.0), None, 70),
    ('exhaust_L', (-1.35, 0.55, -0.95), (-0.29, 1.07, -0.57), None, 55),
    ('troughs', (-0.9, 2.3, 1.35), (0, 1.1, 0.48), None, 50),
    ('under_nose', (-1.6, 2.9, -1.5), (0, 1.5, -0.4), None, 45),
    ('rows_turned_34', (-2.6, 4.2, 1.1), (0, 1.9, 0.1), None, 50),
    ('rows_turned_front', (0.0, 9.0, 0.0), (0, 0, 0.0), 3.4, 50),
    # R2 attempt 2: the visual review close-ups (same cameras as the review scripts rv.py / rv2.py in study/lf40/review_vis_R2_t1)
    ('ex_top', (-0.55, 1.15, -0.35), (-0.30, 1.07, -0.56), None, 90),
    ('ex_side', (-0.9, 1.07, -0.62), (-0.29, 1.07, -0.57), None, 90),
    ('ex_fwd', (-0.45, 1.6, -0.75), (-0.29, 1.07, -0.57), None, 80),
    ('exhaust_R_close', (1.0, 1.0, -0.8), (0.29, 1.07, -0.55), None, 60),
    ('exhaust_L_rear', (-1.0, -0.6, -0.7), (-0.29, 1.07, -0.55), None, 60),
    ('ex_rear_low', (-0.45, 0.45, -0.85), (-0.27, 1.10, -0.52), None, 60),
    ('belly_nose', (0.0, 1.3, -3.0), (0, 1.3001, 0), 3.0, 50),
    ('side_ortho_R', (8, 1.5, 0), (0, 1.5, 0), 3.2, 50),
    ('sensor_R_close', (0.8, 2.1, 0.9), (0.15, 1.3, 0.45), None, 60),
    ('sensor_L_close', (-0.8, 2.1, 0.9), (-0.15, 1.3, 0.45), None, 60),
    ('sensor_L_win', (-0.35, 1.75, 0.62), (-0.21, 1.26, 0.52), None, 70),
    ('sensor_R_win', (0.35, 1.75, 0.62), (0.21, 1.26, 0.52), None, 70),
    ('ck_view_nose', (0, -0.75, 0.68), (0, 2.0, 0.3), None, 35),
    ('engine_break', (0.25, -0.55, 0.22), (0, 1.3, 0.0), None, 32),
    # fus_engine alone from its aft break (the review's break cameras)
    ('brk_pipe_L', (-0.15, 0.6, -0.35), (-0.24, 1.2, -0.15), None, 40),
    ('brk_top', (0.0, 0.65, 0.45), (0.1, 1.2, 0.2), None, 35),
    ('brk_side_x', (0.75, 0.9, -0.1), (0, 1.3, 0), None, 35),
    ('break_aft_side', (0.6, 0.3, 0.4), (0, 1.3, 0), None, 30),
    ('break_aft_low', (-0.3, 0.4, -0.35), (0, 1.4, 0), None, 28),
]


def turn_front(deg):
    h = bpy.data.objects.get('prop_hub_fwd')
    if h is None:
        return
    p = h.matrix_world.translation.copy()
    h.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, 'Y') @ Matrix.Translation(-p) @ h.matrix_world


hidden_for_break = []
for name, loc, tgt, ortho, lens in SH:
    if name == 'rows_turned_34':
        turn_front(40)
    if name == 'engine_break':
        turn_front(-40)
        keep = set()
        eng = bpy.data.objects.get('fus_engine')
        for o in bpy.data.objects:
            q = o
            while q is not None and q.name != 'fus_engine':
                q = q.parent
            if q is not None and not o.name.startswith(('prop', 'sensor')):
                keep.add(o.name)
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name not in keep and not o.hide_render:
                o.hide_render = True; hidden_for_break.append(o)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cd.ortho_scale = ortho
    cd.lens = lens
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', TAG, name)
