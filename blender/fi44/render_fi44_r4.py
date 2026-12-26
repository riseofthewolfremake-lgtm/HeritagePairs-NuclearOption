"""FI-44 R4 hook renders (study only: nothing is saved into the blend).

  blender --background <fi44 blend> --python-exit-code 1 --python blender/fi44/render_fi44_r4.py -- --out <dir> --tag r4|pre [--tex assets/textures_fi44]
          [--livery pala_desertsplinter] [--sil-only] [--ts <tail-strike deg>]

Shots (tag r4): belly close-ups of the recess with the hook stowed and deployed, a look into the bay, side views of the whole aircraft with
the hook stowed / deployed and the deck + a wire at 0 deg and at the tail-strike pitch (from fi44_hook_r4 numbers in the art contract), the
hook next to the stock TailHook_Multirole1 mesh (read at run time from the user's own Blueprinter project, never stored) for scale.
Both tags: flat silhouettes (side / bottom / front, orthographic, white on black) for the outline regression (compose_fi44_r4.py diffs them).
Back faces culled as in the game.
"""
import bpy, sys, os, math, json
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import fi44_spec as F  # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]


def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


OUT, TAG = os.path.abspath(arg('--out')), arg('--tag', 'r4')
TEX = os.path.abspath(arg('--tex', os.path.join(ROOT, 'assets', 'textures_fi44')))
LIV = arg('--livery', 'pala_desertsplinter')
SIL_ONLY = '--sil-only' in argv
os.makedirs(OUT, exist_ok=True)
O = bpy.data.objects
sc = bpy.context.scene
ART = os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r1.json')
TH = json.load(open(ART, encoding='utf-8')).get('tailhook') if os.path.exists(ART) else None
for o in O:
    if o.type == 'EMPTY' or o.name in ('stab_L', 'stab_R') or o.name.endswith('_colmesh') or o.name == 'ejection_seat_col':
        o.hide_render = True
cd = bpy.data.cameras.new('cam'); cam = O.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.01; cd.clip_end = 300


def aim(loc, tgt, lens=None, ortho=None, roll=0.0):
    cam.location = V(loc)
    q = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y')
    if roll:
        q = q @ Matrix.Rotation(math.radians(roll), 4, 'Z').to_quaternion()
    cam.rotation_euler = q.to_euler()
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else:
        cd.type = 'PERSP'; cd.lens = lens


def render(name):
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ silhouettes (workbench, flat white on black)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.single_color = 'FLAT', 'SINGLE', (1, 1, 1)
sh.show_object_outline = False; sh.show_cavity = False; sh.show_shadows = False
sc.render.film_transparent = False
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0, 0, 0)
sh.background_type = 'WORLD'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
for nm, loc, tgt, scale in (('sil_side', (-20, -1.0, 0.0), (0, -1.0, 0.0), 11.5), ('sil_bottom', (0, -1.0, -20), (0, -0.9999, 0), 13.5),
                            ('sil_front', (0, 20, -0.3), (0, 0, -0.3), 13.5)):
    aim(loc, tgt, ortho=scale)
    render(nm)
if SIL_ONLY or TH is None:
    print('[render r4]', TAG, 'silhouettes only'); raise SystemExit(0)

# ------------------------------------------------------------------ shaded shots
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.view_settings.view_transform = 'AgX'
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.66, 0.70, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('under', (180 - 35, 0, 20), 1.4), ('rim', (-60, 0, 180), 0.8)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    lo = O.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
for m in bpy.data.materials:
    m.use_backface_culling = True


def bsdf(m):
    m.use_nodes = True
    return [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def plain(name, rgb, rough=0.6, met=0.0):
    """rgb = the FI44Build PlainMats numbers, which Unity reads as sRGB (linear project): converted here (review fix 2026-12-18: the sheet
    used them as linear values, so every plain part, the arm included, rendered far lighter than in the game)."""
    m = bpy.data.materials.get(name)
    if m:
        b = bsdf(m); b.inputs['Base Color'].default_value = (*[srgb2lin(c) for c in rgb], 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = met
    return m


# the Unity PlainMats colours of FI44Build (inner, structure, gear_metal, gun_steel, metal_dark; hook / hook_tip = the arm since the review fix)
plain('inner', (0.20, 0.21, 0.21), 0.7); plain('structure', (0.36, 0.37, 0.31), 0.7); plain('gear_metal', (0.45, 0.46, 0.46), 0.55, 0.6)
plain('gun_steel', (0.16, 0.16, 0.17), 0.55, 0.75); plain('metal_dark', (0.05, 0.05, 0.055), 0.8)
plain('hook', (0.29, 0.30, 0.31), 0.45, 0.15); plain('hook_tip', (0.56, 0.57, 0.58), 0.40, 0.85)
sk = bpy.data.materials.get('me262_skin')
lv = os.path.join(TEX, f'fi44_livery_{LIV}.png')
if sk and os.path.exists(lv):
    b = bsdf(sk); t = sk.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(lv, check_existing=True)
    sk.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
arm = O['tailhook']
P = V(TH['pivot_blender'])
SWING = TH['stowed_up_deg'] - TH['deployed_deg']


def hook(deg):
    arm.rotation_euler = (math.radians(deg), 0, 0)
    bpy.context.view_layer.update()


# deck + wire props (hidden unless a shot asks): the deck is a thin slab BEHIND the aircraft (x 0.3 .. 9) so the side camera sees its edge as a
# line with the hook drawn in front of it; the wire runs across under the hook end
import bmesh  # noqa: E402


def slab(name, x0, x1, half_y, t, rgb):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, 2 * half_y, t), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, 0, -t / 2), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(name); bsdf(m).inputs['Base Color'].default_value = (*rgb, 1); me.materials.append(m)
    o = O.new(name, me); sc.collection.objects.link(o); o.hide_render = True
    return o


deck = slab('deck', 0.3, 9.0, 9.0, 0.03, (0.30, 0.31, 0.33))
wm = bpy.data.meshes.new('wire')
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.02, radius2=0.02, depth=12.0); bm.to_mesh(wm); bm.free()
wmat = bpy.data.materials.new('wire'); bsdf(wmat).inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1); wm.materials.append(wmat)
wire = O.new('wire', wm); sc.collection.objects.link(wire); wire.hide_render = True
mains = [O[n] for n in ('gear_main_L_wheel', 'gear_main_R_wheel', 'gear_nose_wheel')]
low = [min((o.matrix_world @ v.co for v in o.data.vertices), key=lambda p: p.z) for o in mains]
mc = (low[0] + low[1]) / 2
nc = low[2]
look = V((1, 0, 0)).to_track_quat('-Z', 'Y').to_matrix().to_4x4()        # side camera looking along +x, up = +z


def side_deck(name, pitch):
    """the aircraft pitched nose-up `pitch` about the main contact = deck, wire and camera turned -pitch about the main contact. Deck = the
    lower of mains / nose (at 0 deg the nose wheel is 43 mm lower, so the deck passes through the nose contact there)."""
    hook(SWING)
    R = Matrix.Rotation(math.radians(-pitch), 4, 'X')
    n = R.to_3x3() @ V((0, 0, 1))
    base = mc if (nc - mc).dot(n) >= 0 else nc                            # the lowest contact along the deck normal
    end = P + V((0, -math.cos(math.radians(TH['deployed_deg'])), math.sin(math.radians(TH['deployed_deg'])))) * TH['length']
    deck.matrix_world = Matrix.Translation(base) @ R
    proj = end - n * n.dot(end - base)
    wire.matrix_world = Matrix.Translation(proj + n * 0.06) @ R @ Matrix.Rotation(math.radians(90), 4, 'Y')
    deck.hide_render = wire.hide_render = False
    c = mc + V((0, -1.6, 0)) + n * 0.9
    cd.type = 'ORTHO'; cd.ortho_scale = 6.5
    cam.matrix_world = Matrix.Translation(c - V((14, 0, 0))) @ R @ look
    render(name)
    deck.hide_render = wire.hide_render = True
    hook(0)


yc = (F.HOOK_BAY['y_front'] + F.HOOK_BAY['y_aft']) / 2
zb = TH['bay']['belly_fit']['a'] + TH['bay']['belly_fit']['b'] * yc
hook(0)
aim((0, yc, zb - 6), (0, yc + 0.0001, zb), ortho=3.1); render('belly_stowed')
aim((-2.4, yc - 2.8, zb - 1.7), (0, yc, zb), 35); render('belly34_stowed')
aim((0.8, yc + 2.4, zb - 1.0), (0, yc - 0.4, zb + 0.05), 35); render('bay_look_aft')
aim((-0.5, P.y - 0.55, zb - 0.55), (0, P.y - 0.25, zb + 0.10), 24); render('bay_pivot_closeup')
hook(SWING)
aim((0, yc, zb - 6), (0, yc + 0.0001, zb), ortho=3.1); render('belly_deployed')
aim((-2.4, yc - 2.8, zb - 1.7), (0, yc, zb - 0.5), 30); render('belly34_deployed')
aim((-4.2, yc + 0.2, zb - 0.8), (0, yc + 0.2, zb - 0.8), 30); render('hook_side_deployed')
aim((0.8, yc + 2.4, zb - 1.0), (0, yc - 0.4, zb + 0.05), 35); render('bay_look_aft_deployed')
aim((-0.5, P.y - 0.55, zb - 0.55), (0, P.y - 0.25, zb + 0.10), 24); render('bay_pivot_closeup_deployed')
hook(SWING * 0.5)
aim((-2.4, yc - 2.8, zb - 1.7), (0, yc, zb - 0.4), 30); render('belly34_half')
hook(0)
aim((-20, -1.0, 0.2), (0, -1.0, 0.2), ortho=11.5); render('side_stowed')
hook(SWING); render('side_deployed'); hook(0)
ts = float(arg('--ts', 17.3))
side_deck('deck_0deg', 0.0)
side_deck('deck_tailstrike', ts)

# ------------------------------------------------------------------ stock TailHook_Multirole1 for scale (user's own project, read at run time)
try:
    import unity_mesh_asset as UMA
    p = r'C:\Users\User\nuclearoption-ref\BlueprinterProject\Blueprinter-Editor\Assets\Blueprinter\_donotship\Mesh\multirole1_tailHook_PLACEHOLDER.asset'
    m = UMA.read_mesh(p)
    pos, idx = m['pos'], m['idx']
    vs = [(float(x), float(z), float(y)) for x, y, z in pos]               # Unity (x, y, z) -> Blender (x, z, y): arm aft, hook point down
    tris = [tuple(int(i) for i in idx[k:k + 3])[::-1] for k in range(0, len(idx) // 3 * 3, 3)]
    me = bpy.data.meshes.new('stock_hook'); me.from_pydata(vs, [], tris)
    sm = bpy.data.materials.new('stock_hook'); bsdf(sm).inputs['Base Color'].default_value = (0.75, 0.55, 0.10, 1); me.materials.append(sm)
    st = O.new('stock_hook', me); sc.collection.objects.link(st)
    st.matrix_world = Matrix.Translation(P + V((0.45, 0, 0))) @ Matrix.Rotation(math.radians(-TH['stowed_up_deg']), 4, 'X')
    for o in O:
        if o.type == 'MESH' and o.name not in ('tailhook', 'stock_hook'):
            o.hide_render = True
    aim((-6, P.y - 0.9, P.z), (0, P.y - 0.9, P.z), ortho=2.6); render('stock_compare_side')
    aim((-2.2, P.y - 2.6, P.z - 1.0), (0.22, P.y - 0.9, P.z), 40); render('stock_compare_34')
    print('[render r4] stock hook', len(vs), 'verts, length', round(max(v[1] for v in vs) - min(v[1] for v in vs), 3))
except Exception as ex:      # the stock project is optional (render without it)
    print('[render r4] stock hook not drawn:', ex)
print('[render r4]', TAG, OUT)
