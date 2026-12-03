"""LF-40 R4 (cockpit + canopy) review renders: the same cameras on the shipped A6M2 r8o and on the LF-40 R4 model, game-like materials
(read only; the .blend is never saved).

  blender --background <a6m2.blend | lf40.blend> --python blender/lf40/render_r4_lf40.py -- --out <dir> --tag a6m2|lf40

Look as render_r3_lf40.py (EEVEE, sky-grey world, four suns, the livery on the livery UV, tinted glass). Layers as the game draws them
(Aircraft.SetCockpitRenderers: exterior shots show the exterior canopy only; cockpit POVs show the cockpit-view canopy ckcanopy_* only).
Exterior: whole side, canopy side / front / top / 3-4 front-left / 3-4 rear-right, the hood-aft / rear-front bow pair (side, top, 3-4 left
and right, close), the hood sill near y -1.14 and the bow-pair foot, the windscreen front; hood OPEN at the aircraft's own slide (LF-40
0.225 m, A6M2 0.50 m, the LF40Build hinge arc 8 m below the hood centre) from the side, 3-4 rear and above. Cockpit POVs from each
aircraft's own cockpit_eye (forward, down to the panel, left, right, left-rear, right-rear, up) and console close-ups. On the LF-40 the
stock parts Unity fits are drawn where Unity puts them, read at run time from the user's export (never stored): the FS-12
fighter1_joystick on cockpit_stick, fighter1_throttle on cockpit_throttle (both identity frames), the stock ejection seat at the eye.
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]); TAG = argv[argv.index('--tag') + 1]
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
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


def transparent(name, rgba, alpha, rough=0.05):
    m = bpy.data.materials.get(name)
    if m is None:
        return
    m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if b:
        b[0].inputs['Alpha'].default_value = alpha; b[0].inputs['Base Color'].default_value = rgba; b[0].inputs['Roughness'].default_value = rough
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'


transparent('glass', (0.55, 0.70, 0.80, 1), 0.20)
transparent('sightglass', (0.70, 0.90, 0.80, 1), 0.18)
for o in bpy.data.objects:
    if o.name.startswith(('store_',)) or o.name.endswith('_colmesh') or o.name.startswith('pilot'):
        o.hide_render = True
EXT = [o for o in bpy.data.objects if o.name.startswith('canopy_') and o.type == 'MESH']
CKC = [o for o in bpy.data.objects if o.name.startswith('ckcanopy_') and o.type == 'MESH']


def layer(cockpit):
    for o in EXT:
        o.hide_render = cockpit
    for o in CKC:
        o.hide_render = not cockpit


C = None
for cn in ('lf40_contract.json', 'a6m2_contract.json'):
    p = os.path.join(os.path.dirname(bpy.data.filepath), cn)
    if os.path.exists(p) and (cn.startswith(TAG)):
        C = json.load(open(p))
SLIDE = 0.225 if TAG == 'lf40' else (C['canopy']['slide_m'] if C else 0.50)
eye_o = bpy.data.objects.get('cockpit_eye')
EYE = eye_o.matrix_world.translation.copy()
STOCK = []
if TAG == 'lf40':
    import r0_stock as RS
    G = np.load(r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_geom.npz')

    def mk(name, V, T, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in t) for t in T])
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
        for p_ in me.polygons:
            p_.use_smooth = True
        STOCK.append(ob)
        return ob

    def smat(name, rgba, rough=0.5, met=0.0):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = met
        return m
    m_seat = smat('stock_seat', (0.10, 0.10, 0.11, 1), 0.6)
    m_hotas = smat('stock_hotas', (0.06, 0.06, 0.065, 1), 0.5)
    mk('stock_ejectionSeat', np.asarray(G['seat'], float) + np.array(EYE), np.asarray(G['seat_tris'], int), m_seat)
    for nm, mesh in (('cockpit_stick', 'fighter1_joystick'), ('cockpit_throttle', 'fighter1_throttle')):
        o = bpy.data.objects.get(nm)
        m = RS.read_mesh(os.path.join(RS.AR, 'Mesh', mesh + '.asset'))
        Vb = RS.u2b(m['pos']) + np.array(o.matrix_world.translation)
        T = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)[:, ::-1]
        mk('stock_' + mesh, Vb, T, m_hotas)
    # R4B: the stock-art plates as the game draws them: material ck_art = the stock fighter1_cockpit_interior base map on UV0 (livery layer),
    # read from the user's export at run time (never stored)
    am = bpy.data.materials.get('ck_art')
    ap_ = os.path.join(os.path.dirname(RS.AR), 'Assets', 'Texture2D', 'fighter1_cockpit_b.png') if not os.path.isdir(os.path.join(RS.AR, 'Texture2D')) else os.path.join(RS.AR, 'Texture2D', 'fighter1_cockpit_b.png')
    if am is not None and os.path.exists(ap_):
        am.use_nodes = True
        nt_ = am.node_tree
        b_ = [n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        tn_ = nt_.nodes.new('ShaderNodeTexImage'); tn_.image = bpy.data.images.load(ap_, check_existing=True)
        uv_ = nt_.nodes.new('ShaderNodeUVMap'); uv_.uv_map = 'livery'
        nt_.links.new(uv_.outputs['UV'], tn_.inputs['Vector']); nt_.links.new(tn_.outputs['Color'], b_.inputs['Base Color'])
        b_.inputs['Roughness'].default_value = 0.6
    # the display: a stand-in for the stock tac map (a dark blue-grey emissive face, so the quad reads as a live screen)
    sm = bpy.data.materials.get('screen')
    if sm is not None and sm.use_nodes:
        b = [n for n in sm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        b.inputs['Emission Color'].default_value = (0.10, 0.22, 0.20, 1); b.inputs['Emission Strength'].default_value = 1.5


def hood_open(slide):
    """the LF40Build / A6M2Build hood motion: Canopy hinge = a rotation about x through a point 8 m below the hood mesh centre."""
    h = bpy.data.objects['canopy_hood']
    vs = [h.matrix_world @ v.co for v in h.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    c = (lo + hi) / 2
    piv = c - Vector((0, 0, 8.0))
    a = slide / 8.0
    M = Matrix.Translation(piv) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-piv)
    h.matrix_world = M @ h.matrix_world
    return M


cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.005; cd.clip_end = 300


def shot(name, loc, tgt, ortho=None, lens=50, up='Y'):
    if ONLY and name not in ONLY:
        return
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', up).to_euler()
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else:
        cd.type = 'PERSP'; cd.lens = lens
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)


layer(False)
yp = -1.40
shot('side', (-14.0, -0.2, 0.3), (0, -0.2, 0.3), 10.0)
shot('canopy_side', (-6.0, -0.85, 0.82), (0, -0.85, 0.82), 2.9)
shot('canopy_front', (0, 8.0, 0.86), (0, 0, 0.86), 1.5)
shot('canopy_top', (0, -0.85, 8.0), (0, -0.8499, 0), 2.9)
shot('canopy_34_fl', (-2.4, 1.4, 1.9), (0, -0.7, 0.85), None, 50)
shot('canopy_34_rr', (2.2, -3.4, 2.0), (0, -0.9, 0.85), None, 50)
shot('canopy_rear_high', (0, -4.2, 2.4), (0, -1.0, 0.85), None, 50)
shot('pair_side_L', (-3.0, yp, 0.80), (0, yp, 0.80), 0.50)
shot('pair_side_R', (3.0, yp, 0.80), (0, yp, 0.80), 0.50)
shot('pair_top', (0, yp, 4.0), (0, yp + 0.0001, 0), 0.62)
shot('pair_34_L', (-1.3, yp - 1.0, 1.75), (0, yp, 0.80), None, 75)
shot('pair_34_R', (1.3, yp - 1.0, 1.75), (0, yp, 0.80), None, 75)
shot('pair_close_L', (-0.75, yp + 0.25, 0.80), (-0.27, yp, 0.72), None, 60)
shot('sill_114_L', (-1.2, -1.14, 0.40), (-0.33, -1.14, 0.53), None, 70)
shot('sill_pair_foot_L', (-0.9, yp + 0.35, 0.36), (-0.33, yp, 0.52), None, 70)
shot('ws_front', (0.0, 1.5, 1.15), (0, -0.05, 0.85), None, 55)
shot('ws_34', (-1.1, 0.9, 1.25), (0, -0.10, 0.85), None, 55)
# R4B review shots (the visual reviewer's own cameras of 5c6a53b): side ortho of the windscreen, the arch close-up, head-on high
shot('ws_side_ortho', (-4.0, -0.25, 0.95), (0, -0.25, 0.95), 0.9)
shot('ws_arch_close', (-0.55, 0.35, 1.20), (0, -0.15, 0.95), None, 60)
shot('ws_head_on_high', (0, 1.2, 1.6), (0, -0.2, 0.9), None, 60)
shot('ws_foot_close_R', (0.0, 1.2, 1.6), (0.24, -0.25, 0.66), None, 150)
M = hood_open(SLIDE)
shot('open_side', (-6.0, -1.0, 0.82), (0, -1.0, 0.82), 3.2)
shot('open_34_rr', (2.2, -3.6, 2.0), (0, -1.1, 0.85), None, 50)
shot('open_top', (0, -1.0, 8.0), (0, -0.9999, 0), 3.2)
shot('open_pair_34_L', (-1.3, yp - 1.1, 1.7), (0, yp - 0.1, 0.80), None, 70)
bpy.data.objects['canopy_hood'].matrix_world = M.inverted() @ bpy.data.objects['canopy_hood'].matrix_world
# ---------------------------------------------------------------- cockpit POVs (cockpit-view canopy layer)
layer(True)
e = EYE
for nm, d, upv, lens in (('pov_fwd', (0, 1, -0.12), 'Y', 16), ('pov_down', (0, 1, -0.75), 'Y', 18), ('pov_left', (-1, 0.05, -0.15), 'Y', 18),
                         ('pov_right', (1, 0.05, -0.15), 'Y', 18), ('pov_left_rear', (-1, -0.9, 0.0), 'Y', 18), ('pov_right_rear', (1, -0.9, 0.0), 'Y', 18),
                         ('pov_up', (0, 0.25, 1.0), 'Y', 18), ('pov_side_L_up30', (-1, 0, 0.58), 'Y', 18), ('pov_side_R_up30', (1, 0, 0.58), 'Y', 18)):
    shot(nm, tuple(e), tuple(e + Vector(d)), None, lens)
shot('ck_right_console', tuple(e + Vector((-0.05, 0.05, 0.10))), (0.30, e.y + 0.40, 0.22), None, 24)
shot('ck_left_console', tuple(e + Vector((0.05, 0.05, 0.10))), (-0.30, e.y + 0.40, 0.22), None, 24)
shot('ck_panel_close', tuple(e + Vector((0, 0.10, -0.05))), (0, -0.30, 0.43), None, 24)
shot('pov_wide_fwd', tuple(e), tuple(e + Vector((0, 1, -0.25))), None, 12)
# outside looking in through the glass (exterior layer), as the user sees the cockpit from the chase camera
layer(False)
shot('look_in_L', (-1.4, -0.4, 1.55), (0, -0.7, 0.45), None, 40)
shot('look_in_top', (0.15, -0.55, 2.4), (0, -0.62, 0.3), None, 40)
print('[render]', TAG, 'done ->', OUT)
