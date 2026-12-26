"""FI-44 R3 cockpit / seat / canopy renders (study only: nothing is saved into the blend).

  blender --background <fi44_r1.blend> --python-exit-code 1 --python blender/fi44/render_fi44_r3.py -- --out <dir> --tag r3|r1d [--only a,b]
          [--tex assets/textures_fi44]

The same cameras on the R3 model and on the model before it (tag r1d), back faces culled as in the game. The stock parts are drawn where the
Unity build puts them and read at run time from the user's export (never stored): pilot figure at the eye, fighter1_joystick on ck_stick,
fighter1_throttle on ck_throttles (hotas texture), the stock cockpit texture on ck_art, the stock Seats texture on ck_seat_stock. The display
shows a drawn stand-in of the render texture (map + three pages at the stock rectangles), because the live one only exists in the game.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'blender', 'lf40'))
import r0_stock as RS  # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]


def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


OUT, TAG, ONLY = os.path.abspath(arg('--out')), arg('--tag', 'r3'), (arg('--only') or '').split(',') if arg('--only') else None
TEX = os.path.abspath(arg('--tex', os.path.join(ROOT, 'assets', 'textures_fi44')))
os.makedirs(OUT, exist_ok=True)
O = bpy.data.objects
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.66, 0.70, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 0.8)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    lo = O.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
for m in bpy.data.materials:
    m.use_backface_culling = True
EYE = V((0.0, -0.5085, 0.82072))


def bsdf(m):
    m.use_nodes = True
    return [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]


def plain(name, rgb, rough=0.6, met=0.0):
    m = bpy.data.materials.get(name)
    if m:
        b = bsdf(m); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = met


def textured(m, path, non=False):
    b = bsdf(m); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6


def glassy(name, rgb, a):
    m = bpy.data.materials.get(name)
    if m:
        b = bsdf(m); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Alpha'].default_value = a; b.inputs['Roughness'].default_value = 0.05
        m.surface_render_method = 'BLENDED'


T2 = os.path.join(RS.AR, 'Texture2D')
plain('ck_grey', (0.085, 0.090, 0.094)); plain('ck_black', (0.022, 0.022, 0.024), 0.5); plain('ck_panel', (0.050, 0.052, 0.055)); plain('ck_console', (0.040, 0.042, 0.045), 0.75)
plain('ck_yellow', (0.65, 0.45, 0.04)); plain('metal_dark', (0.05, 0.05, 0.055)); plain('frame', (0.10, 0.105, 0.11)); plain('ck_red', (0.5, 0.05, 0.03))
glassy('glass', (0.55, 0.70, 0.80), 0.12); glassy('sightglass', (0.70, 0.90, 0.80), 0.16); glassy('revi_glass', (0.70, 0.90, 0.80), 0.16); glassy('armour_glass', (0.70, 0.90, 0.80), 0.12)
if 'ck_art' in bpy.data.materials:
    textured(bpy.data.materials['ck_art'], os.path.join(T2, 'fighter1_cockpit_b.png'))
if 'ck_seat_stock' in bpy.data.materials:
    textured(bpy.data.materials['ck_seat_stock'], os.path.join(T2, 'seats_b.png'))
if 'gauges' in bpy.data.materials:
    g = os.path.join(ROOT, 'assets', 'textures_fi44', 'fi44_gauges.png')
    g = g if os.path.exists(g) else os.path.join(ROOT, 'assets', 'textures_me262', 'me262_gauges.png')
    if os.path.exists(g):
        textured(bpy.data.materials['gauges'], g)
sk = bpy.data.materials.get('me262_skin')
lv = os.path.join(TEX, 'fi44_livery_bdf_mattegrey.png')
if sk and os.path.exists(lv):
    textured(sk, lv)


def screen_image():
    """stand-in of the stock 1024 x 512 render texture"""
    W, H = 1024, 512
    a = np.zeros((H, W, 4), np.float32); a[..., 3] = 1
    yy, xx = np.mgrid[0:H, 0:W]
    mp = xx < 808
    a[mp, :3] = (0.015, 0.035, 0.040)
    land = np.sin(xx / 71.0) * np.cos(yy / 53.0) + 0.6 * np.sin((xx + yy) / 37.0)
    a[mp & (land > 0.35), :3] = (0.05, 0.10, 0.07)
    a[mp & ((xx % 101 < 2) | (yy % 101 < 2)), :3] = (0.08, 0.20, 0.18)
    r = np.hypot(xx - 404, yy - 256)
    a[mp & (np.abs(r - 180) < 1.5), :3] = (0.20, 0.8, 0.5)
    a[mp & (np.abs(xx - 404) < 8 - (yy - 246) * 0.4) & (yy > 246) & (yy < 268), :3] = (0.3, 1.0, 0.7)
    for (u0, u1, v0, v1) in ((0.802, 0.983, 0.718, 0.979), (0.801, 0.985, 0.390, 0.697), (0.789, 0.983, 0.025, 0.341)):      # pages: bars, turned 90 deg
        x0, x1, y0, y1 = int(u0 * W), int(u1 * W), int(v0 * H), int(v1 * H)
        a[y0:y1, x0:x1, :3] = (0.012, 0.022, 0.024)
        for k in range(4):
            ys = y0 + 14 + k * (y1 - y0 - 28) // 4
            a[ys:ys + 12, x0 + 26:x0 + 26 + int((x1 - x0 - 60) * (0.9 - 0.15 * k)), :3] = (0.15, 0.75, 0.45)
        a[y0 + 8:y1 - 8, x0 + 8:x0 + 11, :3] = (0.15, 0.6, 0.4)
    im = bpy.data.images.new('standin', W, H); im.pixels = a.ravel().tolist()
    return im


sm = bpy.data.materials.get('screen')
if sm:
    b = bsdf(sm); t = sm.node_tree.nodes.new('ShaderNodeTexImage'); t.image = screen_image()
    sm.node_tree.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
GEO = np.load(r'C:\Users\User\nuclearoption-ref\study\lf40\r0\stock_geom.npz')
STOCK = {}


def mk(name, P, Tr, mat, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in P], [], [tuple(int(i) for i in t) for t in Tr]); me.materials.append(mat)
    if uv is not None:
        l = me.uv_layers.new()
        for p in me.polygons:
            for li in p.loop_indices:
                l.data[li].uv = [float(x) for x in uv[me.loops[li].vertex_index][:2]]
    for p in me.polygons:
        p.use_smooth = smooth
    o = O.new(name, me); sc.collection.objects.link(o); STOCK[name] = o
    return o


fm = bpy.data.materials.new('fig'); bsdf(fm).inputs['Base Color'].default_value = (0.12, 0.14, 0.11, 1)
fig = mk('stock_figure', GEO['fig'].astype(float) + np.array(EYE), GEO['fig_tris'].astype(int), fm)
hm = bpy.data.materials.new('hotas')
hp = [f for f in os.listdir(T2) if f.lower().startswith('hotas') and f.lower().endswith('.png')]
HB = [f for f in hp if '_b' in f.lower()] or hp
if HB:
    textured(hm, os.path.join(T2, HB[0]))
else:
    bsdf(hm).inputs['Base Color'].default_value = (0.05, 0.05, 0.055, 1)
if TAG == 'r3':
    for nm, mesh in (('ck_stick', 'fighter1_joystick'), ('ck_throttles', 'fighter1_throttle')):
        m = RS.read_mesh(os.path.join(RS.AR, 'Mesh', mesh + '.asset'))
        mk('stock_' + mesh, RS.u2b(m['pos']) + np.array(O[nm].matrix_world.translation), m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)[:, ::-1], hm, m.get('uv'))
HIDE = ('gear_', 'irm_rail', 'pack', 'ejection_seat_col', 'door')
for o in O:
    if o.type == 'EMPTY' or o.name.endswith('_colmesh') or o.name == 'ejection_seat_col' or o.name in ('stab_L', 'stab_R', 'pack30_barrels'):
        o.hide_render = True
cd = bpy.data.cameras.new('cam'); cam = O.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.005; cd.clip_end = 300


def shot(name, loc, tgt, lens=18, ortho=None, figure=False, hide=(), clip=0.005, iso=None):
    if ONLY and name not in ONLY:
        return
    cam.location = V(loc); cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.clip_start = clip
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else:
        cd.type = 'PERSP'; cd.lens = lens
    saved = {o.name: o.hide_render for o in O}
    fig.hide_render = not figure
    for o in O:
        if any(o.name.startswith(h) for h in hide):
            o.hide_render = True
        if iso and o.type == 'MESH' and not o.name.startswith(iso):
            o.hide_render = True
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)
    for n, h in saved.items():
        O[n].hide_render = h


e = EYE
GL = ('canopy_hood',)
for nm, d, lens in (('pov_fwd', (0, 1, -0.12), 18), ('pov_wide', (0, 1, -0.30), 13), ('pov_down', (0, 1, -0.95), 18), ('pov_left', (-1, 0.35, -0.55), 18), ('pov_right', (1, 0.35, -0.55), 18),
                    ('pov_lrear', (-0.8, -1, -0.05), 18), ('pov_rrear', (0.8, -1, -0.05), 18), ('pov_up', (0, 0.35, 1), 18)):
    shot(nm, e, e + V(d), lens)
shot('in34_L', (-0.12, -0.70, 0.95), (0.06, 0.06, 0.38), 16, hide=('ejection_seat',))
shot('in34_R', (0.12, -0.70, 0.95), (-0.06, 0.06, 0.38), 16, hide=('ejection_seat',))
shot('open34', (-1.15, 0.55, 1.75), (0, -0.45, 0.50), 40, figure=True, hide=GL)
shot('open34r', (1.15, -1.75, 1.70), (0, -0.50, 0.55), 40, figure=True, hide=GL)
shot('opentop', (0, -0.25, 3.2), (0, -0.2499, 0), None, ortho=1.6, hide=GL)
shot('ext_side', (-5, -0.55, 0.80), (0, -0.55, 0.80), None, ortho=2.3, figure=True)
shot('ext34', (-2.0, 1.6, 1.75), (0, -0.45, 0.75), 50, figure=True)
shot('ext34r', (1.7, -2.6, 1.75), (0, -0.60, 0.80), 50, figure=True)
shot('cut_side', (-5, -0.35, 0.45), (0, -0.35, 0.45), None, ortho=2.0, figure=True, clip=5.0 - 0.02)
shot('well_up', (0, -0.30, -2.0), (0, -0.2999, 0), None, ortho=2.0, hide=('gear_', 'well_door', 'door'))
if TAG == 'r3':
    for nm, loc in (('f34', (1.6, 1.7, 1.6)), ('side', (3, -0.45, 0.45)), ('front', (0, 2.6, 0.8)), ('r34', (1.6, -2.6, 1.5))):
        shot('seat_' + nm, loc, (0, -0.48, 0.40), 48, iso=('ejection_seat',))
print('[render r3]', TAG, OUT, HB)
