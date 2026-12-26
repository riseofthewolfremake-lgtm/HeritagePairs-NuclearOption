"""FI-44 R0 art review renders (study only, written outside the repo): the same cameras on the Me 262 r8h blend and on the FI-44 R0 blend,
for the side-by-side sheet (compose_fi44_r0.py). Nothing is saved; stock meshes (IRM-S1, 57 mm barrel, ejection seat + pilot figure) come
from the study extracts at render time and are never written to a .blend.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/fi44/render_fi44_r0.py -- --tag me262 --out <dir>
  blender --background assets/model_fi44/fi44_r0.blend --python-exit-code 1 --python blender/fi44/render_fi44_r0.py -- --tag fi44 --out <dir>
"""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector as V, Matrix
import bmesh

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = argv[argv.index('--tag') + 1]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
STOCK = argv[argv.index('--stock') + 1] if '--stock' in argv else r'C:\Users\User\nuclearoption-ref\study\fi44\r0'
LF40_R0 = r'C:\Users\User\nuclearoption-ref\study\lf40\r0'
os.makedirs(OUT, exist_ok=True)
O = bpy.data.objects
sc = bpy.context.scene
FI = TAG == 'fi44'
W, H = 720, 470

sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = False
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = True; sh.object_outline_color = (0.05, 0.05, 0.05)
sh.background_type = 'VIEWPORT'; sh.background_color = (0.80, 0.82, 0.84)
sc.view_settings.view_transform = 'Standard'
for o in O:
    if o.type == 'EMPTY':
        o.hide_render = True
for n in [o.name for o in O if o.name.startswith('cut_')]:
    O[n].hide_render = True


def mat(name, rgba):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba
    return m


def from_np(name, pts, tris, rgba, M=Matrix.Identity(4)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(M @ V(p)) for p in pts], [], [tuple(int(i) for i in t) for t in tris])
    me.materials.append(mat(name + '_m', rgba))
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


EXTRA = {}
if FI:
    G = np.load(os.path.join(STOCK, 'stock_fi44.npz'))
    for o in [o for o in O if o.name.startswith('irm_rail_')]:
        EXTRA.setdefault('missiles', []).append(from_np('stock_irms1_' + o.name[-4:], G['irms1_missile'], G['irms1_missile_tris'], (0.86, 0.86, 0.82, 1),
                                                        Matrix.Translation(o.matrix_world.translation)))
    EXTRA['b57'] = [from_np('stock_b57', G['b57_barrel'], G['b57_barrel_tris'], (0.20, 0.20, 0.21, 1), Matrix.Translation(O['pack57_recoil'].matrix_world.translation))]

# ------------------------------------------------------------------ seat section helpers
SG = np.load(os.path.join(LF40_R0, 'stock_geom.npz'))
EYE = O['pilot_eye'].matrix_world.translation.copy()


def ribbon(name, objs, x0, rgba, xdraw=0.7, w=0.004):
    verts, faces = [], []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=V((x0, 0, 0)), plane_no=V((1, 0, 0)))
        for e in [g for g in r['geom_cut'] if isinstance(g, bmesh.types.BMEdge)]:
            a, b = e.verts[0].co.copy(), e.verts[1].co.copy()
            d = (b - a); d.x = 0
            if d.length < 1e-6:
                continue
            nrm = V((0, -d.z, d.y)).normalized() * w
            i = len(verts)
            verts += [V((xdraw, a.y, a.z)) + nrm, V((xdraw, b.y, b.z)) + nrm, V((xdraw, b.y, b.z)) - nrm, V((xdraw, a.y, a.z)) - nrm]
            faces.append((i, i + 1, i + 2, i + 3))
        bm.free()
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(mat(name + '_m', rgba))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


SEAT = {}
def seat_objs(drop):
    if drop in SEAT:
        return SEAT[drop]
    e = EYE - V((0, 0, drop))
    s = from_np(f'stock_seat_{int(drop * 1000)}', SG['seat'], SG['seat_tris'], (0.85, 0.45, 0.10, 1), Matrix.Translation(e))
    f = from_np(f'stock_fig_{int(drop * 1000)}', SG['fig'], SG['fig_tris'], (0.35, 0.45, 0.60, 1), Matrix.Translation(e))
    SEAT[drop] = [s, f]
    return SEAT[drop]


CAN = [n for n in ('canopy_hood', 'canopy_windscreen', 'canopy_rear') if n in O]
SECT = [ribbon('sec_canopy_x0', [O[n] for n in CAN], 0.0, (0.25, 0.55, 0.95, 1), 0.70),
        ribbon('sec_canopy_x014', [O[n] for n in CAN], -0.139, (0.90, 0.10, 0.10, 1), 0.71),
        ribbon('sec_root_x0', [O['root']], 0.0, (0.15, 0.15, 0.15, 1), 0.69),
        ribbon('sec_well_x0', [O['well_main']], 0.0, (0.45, 0.30, 0.10, 1), 0.69, 0.006)]
BASE = [o for o in O if o.type == 'MESH' and not o.hide_render and o not in SECT and not o.name.startswith('stock_')]


def show(objs):
    keep = set(o.name for o in objs)
    for o in O:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep


def cam(name, loc, at, ortho=None, lens=50):
    c = bpy.data.cameras.new(name)
    if ortho:
        c.type = 'ORTHO'; c.ortho_scale = ortho
    else:
        c.lens = lens
    c.clip_start = 0.01
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o)
    o.location = V(loc)
    d = V(at) - V(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    return o


def render(view, loc, at, objs, ortho=None, lens=50, pre=None, post=None):
    show(objs)
    if pre:
        pre()
    cam('cam_' + view, loc, at, ortho, lens)
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{view}.png')
    bpy.ops.render.render(write_still=True)
    if post:
        post()
    print('[fi44 render]', TAG, view)


def hidden(*names):
    return [o for o in BASE if o.name not in names]


default = hidden('port_plugs', 'pack57_collar') + EXTRA.get('missiles', [])
gun57 = hidden('pack30_barrels') + EXTRA.get('b57', []) + EXTRA.get('missiles', [])
stab_state = {}


def stab_turn(deg):
    def f():
        for L in 'LR':
            o = O.get(f'stab_{L}_visible')
            if o is not None:
                stab_state[L] = o.matrix_world.copy()
                p = o.matrix_world.translation.copy()
                o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-p) @ o.matrix_world
        bpy.context.view_layer.update()
    return f


def stab_back():
    for L, M in stab_state.items():
        O[f'stab_{L}_visible'].matrix_world = M
    bpy.context.view_layer.update()


render('intake34', (-1.30, 3.55, -0.30), (-2.21, 1.95, -0.75), default, lens=55)
render('intake_front', (-2.209, 6.0, -0.756), (-2.209, 1.9, -0.756), default, ortho=0.80)
render('nozzle34', (-1.15, -3.45, -0.25), (-2.21, -1.85, -0.72), default, lens=55)
render('nose34', (0.95, 5.35, 0.25), (0.0, 3.65, 0.08), default, lens=55)
render('nose_front', (0.0, 7.5, 0.10), (0.0, 3.5, 0.10), default, ortho=1.15)
render('gun57', (1.25, 4.6, 0.85), (0.0, 3.55, 0.22), gun57 if FI else default, lens=50)
render('tail34', (-2.55, -7.65, 2.05), (-0.75, -5.40, 0.84), default, lens=50)
render('tail_side', (-3.6, -5.35, 0.86), (0.0, -5.35, 0.86), default, ortho=2.0, pre=stab_turn(13.0) if FI else None, post=stab_back if FI else None)
render('tail_side_m13', (-3.6, -5.35, 0.86), (0.0, -5.35, 0.86), default, ortho=2.0, pre=stab_turn(-13.0) if FI else None, post=stab_back if FI else None)
render('rack34', (-4.9, 2.4, -1.25), (-3.28, 0.0, -0.40), default, lens=45)
render('rack_front', (-3.28, 5.0, -0.36), (-3.28, 0.0, -0.36), default, ortho=1.35)
# seat sections: side view from +x, sections at x = 0 (blue canopy, black fuselage, brown wheel-well liner) and x = -0.139 (red canopy, where
# the stock headbox corner is), stock seat (orange) + figure (blue-grey) at the eye lowered by 0 / 60 mm
for drop in (0.0, 0.06):
    objs = SECT + seat_objs(drop)
    render(f'seat_{int(drop * 1000)}', (3.0, -0.45, 0.45), (0.0, -0.45, 0.45), objs, ortho=2.5)
