"""LF-40 round 0 (attempt 3 + fix-up): every R0 image, the shipped A6M2 r8o beside the LF-40 R0 canopy proxy, same cameras, game-like materials.

  blender --background assets/model_a6m2/a6m2.blend --python blender/lf40/render_r0_lf40.py -- <r0 dir>

Reads <r0 dir>/seat.json, nose_stores.json, stock_geom.npz (made by run_lf40_r0.py). The A6M2 blend is only read, never saved.

The LF-40 proxy (attempt 3, after the visual review of attempt 2):
  - every frame is an A6M2 frame (same mitred section, same paint / interior materials and livery UV); no frame is built from a
    sampled section any more (attempt 2's 24-bin hoops: faceted, wrong colour, doubled beside the A6M2 bow at -1.378);
  - the hood aft edge is the A6M2 rear-glazing bow at y -1.358..-1.398 (it reaches the ejection need, -1.351 in the R0 record;
    attempt 2's record said -1.354): that bow moves to the
    hood as its ONE aft bow. The rear glazing gets ONE front bow, a copy of the same bow refitted to the rear glass 46 mm aft
    (y -1.404..-1.444, 6 mm clear gap). Glass and side rails are cut inside the bows (-1.390 hood side, -1.412 fixed side), so every
    rail ends on a bow; the interior (ckcanopy_*) layer gets the same pair from its own bow;
  - the hood's own aft bow at the A6M2 split (-1.012) is KEPT (it covers the hood / extension seam, and the hood spine strip and the
    cockpit-view rails end on it as in the A6M2); the rear glazing's split bow, now inside the hood, is dropped (it would sit inside
    the kept bow);
  - the hood extension (rear glazing forward of the cut) is scaled out radially from the canopy foot so its section at the split
    equals the hood's (no glass step at -1.0, and the open hood passes OUTSIDE the fixed rear glazing);
  - everything is then lifted by the picked law (lift mode, level / trap profile from seat.json) on the cleaned station tables;
  - the hood slides aft by the picked slide (seat.json open_slide_m; the A6M2 slides 0.50); a 0.50 m LF-40 slide is rendered too, for
    the user's decision;
  - the radio mast + wire are dropped (design 0.1 #11); the A6M2 tail hook is KEPT and drawn on the LF-40 too (user decision
    2026-11-28: a real, visible, working stock TailHook); the A6M2 seat is replaced by the stock seat + figure;
  - the A6M2 cockpit interior is still the A6M2's (the LF-40 cockpit is R4): POV images judge the canopy only.
R0 fix-up (review of b916652: glass broke through the kept split bow and the inset rear front bow):
  - every bow (windscreen frames excepted: R4 rebuilds them) is pushed out radially until its outer surface stands 2.5 mm above the
    glass of its own layer and group at every station of its top surface and every angle (push_bows); the glass is not moved;
  - the rear front bow sits on its glass (no 1.5 % inset); instead the front 0.10 m of the fixed rear glazing (glass, bow, rails) is
    necked 1.5 %, and the hood extension flares 4.5 % at the sides (2.5 % at the top, unchanged), so the slid hood keeps >= 5 mm;
  - the sill rails run on from the hood across the split bow like the mid rails (no hood-to-rear step), continuations matched on
    the bounding-box centres of the two cross-sections;
  - glass_vs_bows() measures every bow (the stub gate), rail_steps() the rail joins; LF40_R0_VARIANT=b916652 rebuilds the attempt-3
    proxy for the failure path; argv[2] 'measure' writes render.json only.
R0 fix-up 2 (review of ef797df; LF40_R0_VARIANT=ef797df rebuilds that proxy for the failure paths):
  - the bows are THICKENED outward (thicken_bows: only the outer surface moves; the inner face, where the rails butt, stays the
    A6M2's). ef797df shifted whole bows out (the cockpit-view split bow 9.3 mm), so the cockpit-view rails crossed its inner face with
    the join showing;
  - the rail continuations across the kept split bow are built from the rail's own visible section just forward of the bow, swept
    aft over the hood-extension glass of their own layer (follow_glass: same angle, same height over the glass), so the section
    matches the rail end (ef797df: a copy of the rail's last 0.31 m, cockpit-view sill 6.8 mm taller / shorter) and the continuation
    follows the flared extension to the hood aft bow (ef797df: the exterior mid rail ended up to 14 mm inboard of the hood aft bow,
    the dark wedges of the open hood; the cockpit-view mid rail stood outside the exterior glass, the light rod);
  - rail_cover() checks every rail end against its bow (inner / outer face), open_clear() every hood piece of both layers against the
    fixed parts of its layer at every sampled slide (both ways), layer_nesting() the cockpit-view layer inside the exterior one.
R0 fix-up 3 (review of 4b0ff2a; LF40_R0_VARIANT=4b0ff2a rebuilds fix-up 2 for the failure paths; helpers in r0_helpers_lf40.py):
  - the bows thicken mirror-symmetrically (M.sym_deficit) and not at their feet (M.foot_fade, 30 deg): the legs on the sill stay the
    A6M2's (4b0ff2a: two-level end-bow foot, sill rail stopping short); the glass under the feet is tucked in instead (tuck_glass);
  - no clamp at the kept split bow: the hood rail and its continuation meet 5 mm inside the bow as one section (4b0ff2a: creases);
  - the continuation's path onto the extension glass is a cubic fit per section (4b0ff2a: per-vertex lookups, a lumpy rail) and it
    eases into the hood aft bow over its whole length, fitted section by section (band_fit; 4b0ff2a: per-vertex clamp + 40 mm ramp,
    serrated and dipping);
  - renders use high-resolution shadows (LF40_R0_SHADOW; the 4b0ff2a sawtooth on the rear front bow was shadow-map aliasing);
  - rail_smooth / bow_mirror / BOW_FOOT_MOVE measure it for the stubs; LF40_R0_PROBE renders a json list of shots (debug).
The stores are MEASUREMENT PROXIES: the stock store meshes at the R0 hang points, no pylons (pylons are R3), flaps at 60 deg, gear down.
Writes <r0 dir>/renders/*.png and <r0 dir>/render.json (frame table, open-hood gap and side clearance, seam step, opaque band area).
The labelled side-by-sides are composed by compose_r0_lf40.py (plain python + PIL).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_r0_math as M  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
R0 = os.path.abspath(argv[0]) if argv else r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t5'
ONLY = argv[1] if len(argv) > 1 else None          # optional: 'canopy' renders the canopy shots only, 'measure' none (json only)
VARIANT = os.environ.get('LF40_R0_VARIANT', 'fixup3')  # 'b916652' rebuilds the attempt-3 proxy as committed, 'ef797df' the first fix-up,
OLD = VARIANT == 'b916652'                             # '4b0ff2a' the second (all for the failure-path rows)
PREV = VARIANT == 'ef797df'
NEW = not OLD and not PREV
F3 = NEW and VARIANT not in ('fixup2', '4b0ff2a')     # fix-up 3 (review of 4b0ff2a)
OUTD = os.path.join(R0, 'renders')
os.makedirs(OUTD, exist_ok=True)
S = json.load(open(os.path.join(R0, 'seat.json')))
N = json.load(open(os.path.join(R0, 'nose_stores.json')))
G = np.load(os.path.join(R0, 'stock_geom.npz'))
O = bpy.data.objects
sc = bpy.context.scene

PICK = S['pick']
PROF = tuple(S['profiles'][PICK['profile']])
DZ = PICK['rise_m']
EYE = tuple(PICK['eye'])
A6_EYE = tuple(O['cockpit_eye'].matrix_world.translation)
ST = S['stations']
BASE = (np.array(ST['y']), np.array(ST['base']))
APEX = (np.array(ST['y']), np.array(ST['apex']))
HB = S['ejection']['hood_aft_bow']                  # the A6M2 rear bow that becomes the hood's aft bow
HOOD_C = HB['centre']
BOW_W = HB['y1'] - HB['y0']                          # 0.040
GAP = 0.006                                          # clean gap between the hood aft bow and the rear front bow
REAR_C = HB['y0'] - GAP - BOW_W / 2                  # rear-glazing front bow centre (-1.4238)
CUT_H = HOOD_C - 0.012                               # hood glass / rails end inside the hood aft bow
CUT_R = REAR_C + 0.012                               # fixed glass / rails start inside the rear front bow
SPLIT = S['open']['split_y']                         # the A6M2 hood / rear split bow centre (-1.012)
SLIDE = PICK['open_slide_m']
A6_SLIDE = S['open']['a6m2_slide_m']
EXT = ['canopy_hood', 'canopy_rear', 'canopy_windscreen']
INT = ['ckcanopy_fixed', 'ckcanopy_hood']
info = {'pick_profile': PICK['profile'], 'rise_m': DZ, 'eye': EYE, 'hood_aft_edge_y': HB['aft_face'], 'hood_aft_bow_centre': HOOD_C,
        'rear_front_bow_centre': round(REAR_C, 4), 'cut_hood': round(CUT_H, 4), 'cut_fixed': round(CUT_R, 4), 'slide_m': SLIDE,
        'a6m2_slide_m': A6_SLIDE}


def base_at(y):
    return float(M.interp_desc(np.array([y]), *BASE)[0])


def mname(o, idx):
    return o.data.materials[idx].name if o.data.materials else ''


# ------------------------------------------------------------------ materials (game-like: shipped livery on the livery UV, tinted glass)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
    _sh = os.environ.get('LF40_R0_SHADOW', 'hi')   # fix-up 3: 'hi' by default (the default shadow map stair-stepped the bow-pair shadow)
    if _sh == 'off':
        l.use_shadow = False
    elif _sh == 'hi':
        for _a, _v in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
            if hasattr(l, _a):
                setattr(l, _a, _v)
TEX = os.path.join(HERE, '..', '..', 'assets', 'textures_a6m2', 'a6m2_livery_bdf_mattegrey.png')
img = bpy.data.images.load(TEX, check_existing=True) if os.path.exists(TEX) else None
pm = bpy.data.materials.get('paint')
if pm is not None and img is not None:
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
        b[0].inputs['Alpha'].default_value = 0.20
        b[0].inputs['Base Color'].default_value = (0.55, 0.70, 0.80, 1)
        b[0].inputs['Roughness'].default_value = 0.05
    try:
        gm.surface_render_method = 'BLENDED'
    except Exception:
        gm.blend_method = 'BLEND'


def flat_mat(name, rgba, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough
    return m


M_FIG = flat_mat('r0_fig', (0.23, 0.25, 0.19, 1)); M_SEAT = flat_mat('r0_seat', (0.08, 0.08, 0.085, 1), 0.5)
M_STORE = flat_mat('r0_store', (0.35, 0.38, 0.33, 1), 0.5)
M_GROUND = flat_mat('r0_ground', (0.20, 0.19, 0.17, 1), 0.9)
for o in O:
    if o.name.startswith('store_'):
        o.hide_render = True                    # the A6M2's own stores are not part of either comparison


def add_mesh(name, V, T, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in t) for t in T])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ sections of the A6M2 glass (for the extension scale and bow refits)
ORIG = {n: O[n] for n in EXT + INT}


def glass_bvh(names):
    Vs, Fs, off = [], [], 0
    for n in names:
        o = ORIG[n]; Mw = o.matrix_world
        Vs.append([Mw @ v.co for v in o.data.vertices])
        Fs += [tuple(i + off for i in p.vertices) for p in o.data.polygons if mname(o, p.material_index) == 'glass']
        off += len(o.data.vertices)
    return BVHTree.FromPolygons([v for vs in Vs for v in vs], Fs)


BV = {k: glass_bvh(v) for k, v in (('hood', ['canopy_hood']), ('rear', ['canopy_rear']), ('ckhood', ['ckcanopy_hood']),
                                   ('ckfixed', ['ckcanopy_fixed']))}
TH = np.radians(np.arange(0.0, 180.01, 2.0))


def section(key, y):
    """radius of the glass from the canopy foot point (0, y, base) per angle TH (0 = right, 90 = up); nan where no glass."""
    o = Vector((0.0, y, base_at(y)))
    r = []
    for t in TH:
        h = BV[key].ray_cast(o, Vector((math.cos(t), 0.0, math.sin(t))), 2.0)
        r.append(h[3] if h[0] is not None else np.nan)
    r = np.array(r)
    ok = ~np.isnan(r)
    return np.interp(np.arange(len(r)), np.flatnonzero(ok), r[ok]) if ok.sum() >= 3 else None


def ratio(a, b):
    k = a / b
    k = np.convolve(np.pad(k, 4, mode='edge'), np.ones(9) / 9, mode='valid')    # smooth over +-8 deg (a refitted bow stays fair)
    return k


def radial(P, kfun, flared=False):
    """scale points radially from the canopy foot point of their station by k(theta) (x M.flare(y) for the hood extension); below the
    foot only x scales (k at 0 / 180)."""
    P = np.array(P, float)
    out = P.copy()
    for i, (x, y, z) in enumerate(P):
        zb = base_at(y)
        dz_ = z - zb
        t = math.atan2(max(dz_, 0.0), x)
        fl = (float(M.flare(y, SPLIT, HOOD_C)) if OLD else float(M.flare_theta(y, t, SPLIT, HOOD_C))) if flared else 1.0
        k = float(np.interp(t, TH, kfun)) * fl
        out[i, 0] = x * k
        if dz_ > 0:
            out[i, 2] = zb + dz_ * k
    return out


# b916652 sat the fixed rear front bows 1.5 % inside their glass section (the hood aft bow passed over them when it slid) and the glass
# broke through them (review). The fix-up fits them ON their glass (1.0) and gives the slid hood the room by a larger side flare
# (M.flare_theta) instead.
INSET = 0.985 if OLD else 1.0
NECK = 0.985           # fix-up: instead, the whole front of the fixed rear glazing (glass, rear front bow, rails) is necked in by 1.5 %
NECK_RAMP = 0.10       # over its first 0.10 m aft of the rear front bow, back to 1: the bow stays ON its glass, the slid hood keeps room


def refit(P, key, y_from, y_to, inset=1.0):
    """move a bow from station y_from to y_to and fit it to the glass section `key` there (radial ratio per angle)."""
    P = np.array(P, float).copy()
    P[:, 1] += y_to - y_from
    return radial(P, ratio(section(key, y_to), section(key, y_from)) * inset)


K_EXT = ratio(section('hood', SPLIT + 0.004), section('rear', SPLIT - 0.004))
ckh_V = np.array([tuple(ORIG['ckcanopy_hood'].matrix_world @ v.co) for v in ORIG['ckcanopy_hood'].data.vertices])
CK_HOOD_END = float(ckh_V[:, 1].min())               # -1.091 (the cockpit-view hood bow aft face)
CK_SPLIT = CK_HOOD_END + 0.015                       # its centre (-1.076)
_ckf = section('ckfixed', CK_SPLIT - 0.010)
_ckh = section('ckhood', CK_SPLIT + 0.010)
K_INT = ratio(_ckh, _ckf) if (_ckf is not None and _ckh is not None) else K_EXT
# the lift of every hood piece uses the hood shell's own apex (forward of the split: the A6M2 hood; aft of it: the scaled extension,
# continuous with it) and the same level H, so the hood top stays level across the kept split bow (the A6M2 table drops 23 mm there,
# from the hood glass to the lower rear glass: with it, a level lift would shear the split bow)
K_TOP = float(np.interp(math.pi / 2, TH, K_EXT))
_ys, _ap, _bs = APEX[0], APEX[1].copy(), BASE[1]
APEX_EXT = (_ys, np.where(_ys < SPLIT, _bs + (_ap - _bs) * K_TOP, _ap))
LEVEL_H = (float(M.interp_desc(np.array([PROF[5]]), *APEX)[0]) + DZ) if M.is_level(PROF) else None
info['extension_scale'] = dict(ext_top=round(float(np.interp(math.pi / 2, TH, K_EXT)), 4), ext_side=round(float(K_EXT[0]), 4),
                               int_top=round(float(np.interp(math.pi / 2, TH, K_INT)), 4), int_side=round(float(K_INT[0]), 4),
                               int_from_own_sections=_ckf is not None and _ckh is not None)
print('[render] extension scale', info['extension_scale'])


# ------------------------------------------------------------------ the LF-40 canopy proxy: pieces of the A6M2 meshes
def components(o):
    """connected components (shared vertices) of o's faces: list of (face index list, has_glass, world bbox)."""
    me = o.data
    par = list(range(len(me.vertices)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            a, b = find(vs[0]), find(v)
            if a != b:
                par[a] = b
    comp = {}
    for p in me.polygons:
        comp.setdefault(find(p.vertices[0]), []).append(p.index)
    Mw = o.matrix_world
    W = np.array([tuple(Mw @ v.co) for v in me.vertices])
    out = []
    for faces in comp.values():
        vi = sorted({i for f in faces for i in me.polygons[f].vertices})
        P = W[vi]
        glass = any(mname(o, me.polygons[f].material_index) == 'glass' for f in faces)
        out.append((faces, glass, P.min(0), P.max(0)))
    return out


def kind_of(glass, lo, hi):
    if glass:
        return 'shell'
    if hi[1] - lo[1] < 0.06 and hi[2] - lo[2] > 0.08:       # the low end bows (z span ~0.10) count too
        return 'bow'
    if hi[1] - lo[1] >= 0.06:
        return 'rail'
    return 'other'


def piece_bm(o, faces):
    """a world-space bmesh of these faces of o (materials / UVs kept)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    keep = set(faces)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
    return bm


def cut(bm, y, keep_fwd):
    """bisect at y = const and keep the forward (y > cut) or aft part."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, y, 0), plane_no=(0, 1, 0), clear_inner=keep_fwd, clear_outer=not keep_fwd)


def cap(bm, y):
    """close the open end a bisect left at y (a rail continuation's front, seen from the cockpit), with the rail's own material."""
    edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - y) < 1e-4 for v in e.verts)]
    if not edges:
        return
    mats = [f.material_index for f in bm.faces]
    mi = max(set(mats), key=mats.count)
    new = bmesh.ops.holes_fill(bm, edges=edges, sides=0)['faces']
    for f in new:
        f.material_index = mi


def delete_faces(bm, pred):
    bm.faces.ensure_lookup_table()
    bad = [f for f in bm.faces if pred(f)]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context='FACES')


def set_coords(bm, fn):
    vs = list(bm.verts)
    if not vs:
        return
    P = np.array([tuple(v.co) for v in vs])
    Q = fn(P)
    for v, q in zip(vs, Q):
        v.co = Vector(tuple(q))


def section_of(P, E, y):
    """cross-section points (x, z) where the edges E (index pairs into P) cross the plane y = const."""
    a, b = P[E[:, 0]], P[E[:, 1]]
    s_ = (a[:, 1] - y) * (b[:, 1] - y)
    m = s_ < 0
    t = ((y - a[m, 1]) / (b[m, 1] - a[m, 1]))[:, None]
    q = a[m] + t * (b[m] - a[m])
    return q[:, [0, 2]]


def obj_section(ob, y):
    Mw = ob.matrix_world
    P = np.array([tuple(Mw @ v.co) for v in ob.data.vertices])
    E = np.array([tuple(e.vertices) for e in ob.data.edges])
    return section_of(P, E, y)


EDGES_CUR = [None]
WS_NAMES = set()
PIECES = []       # dicts: obj, src, layer, group, kind, name


RAIL_TUCK = 0.97       # fixed rail ends inside the rear front bow are tucked 3 % in (hidden by the bow): the hood aft bow passes over them


def tuck(P):
    P = np.array(P, float)
    sel = P[:, 1] > REAR_C - BOW_W / 2 + 0.001
    if sel.any():
        P[sel] = radial(P[sel], np.full(len(TH), RAIL_TUCK))
    return P


def neck(P):
    """the fix-up neck of the fixed rear glazing: radial scale NECK from the rear front bow's front face to its aft face, smoothly back
    to 1 over NECK_RAMP aft of it (glass, bow and rails alike, so the bow keeps sitting on its glass) and over 20 mm forward of it
    (only the fixed sill band runs on forward, under the hood)."""
    P = np.array(P, float)
    y_full, y_front = REAR_C - BOW_W / 2, REAR_C + BOW_W / 2
    t = np.clip(np.maximum((y_full - P[:, 1]) / NECK_RAMP, (P[:, 1] - y_front) / 0.02), 0.0, 1.0)
    k = NECK + (1.0 - NECK) * t * t * (3 - 2 * t)
    out = P.copy()
    for i, (x, y, z) in enumerate(P):
        zb = base_at(y)
        out[i, 0] = x * k[i]
        if z > zb:
            out[i, 2] = zb + (z - zb) * k[i]
    return out


def emit(bm, o, name, layer, group, kind, scale=None, bow_fit=None, shift=0.0, post=None):
    """finish a piece: optional extension scale / bow refit (in A6M2 space), then the lift law, then an optional shift aft (a rail
    continuation is lifted at its source stations, so it keeps its height under the level top); make an object."""
    if bow_fit is not None:
        set_coords(bm, lambda P: refit(P, *bow_fit))
    if scale is not None:
        set_coords(bm, lambda P: radial(P, scale, flared=True))
    if group == 'fixed' and kind == 'rail' and name.endswith('_fixed'):
        set_coords(bm, tuck)
    if not OLD and group == 'fixed' and o.name == 'canopy_rear':
        set_coords(bm, neck)          # exterior only: the open-hood clearance is an exterior matter; necking the cockpit-view shell made
                                      # it cross the exterior glass behind the rear front bow (seen in the first fix-up top view)
    set_coords(bm, lambda P: M.raise_points(P, DZ, PROF, BASE, APEX_EXT if group == 'hood' else APEX, 'lift', level_h=LEVEL_H, band=M.LIFT_BAND))
    if shift:
        set_coords(bm, lambda P: P + np.array([0.0, shift, 0.0]))
    if post is not None:
        set_coords(bm, post)
    if not bm.faces:
        bm.free(); return None
    me = bpy.data.meshes.new('lf40p_' + name)
    bm.to_mesh(me); bm.free()
    for m in o.data.materials:
        me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob)
    PIECES.append(dict(obj=ob, src=o.name, layer=layer, group=group, kind=kind, name=name))
    return ob


DROPPED = []
CONT_TODO = []
for n in EXT + INT:
    o = ORIG[n]
    layer = 'ext' if n.startswith('canopy') else 'int'
    kext = K_EXT if layer == 'ext' else K_INT
    for ci, (faces, glass, lo, hi) in enumerate(components(o)):
        kind = kind_of(glass, lo, hi)
        yc = 0.5 * (lo[1] + hi[1])
        nm = f'{n}_{ci}_{kind}'
        mid_rail = kind == 'rail' and hi[2] > base_at(yc) + 0.08 and max(-lo[0], hi[0]) > 0.10      # side rails at mid height
        if not OLD:
            # R0 fix-up (review: the sill rail stepped hood-to-rear): the sill rails get the same continuation as the mid rails, so
            # both run unbroken from the hood across the kept split bow to the hood aft bow
            mid_rail = kind == 'rail' and max(-lo[0], hi[0]) > 0.10
        if n in ('canopy_hood', 'ckcanopy_hood'):
            ob0 = emit(piece_bm(o, faces), o, nm, layer, 'hood', kind)
            if mid_rail and NEW:
                CONT_TODO.append(dict(ob0=ob0, nm=nm, layer=layer))      # built once every glass piece exists (follow_glass)
            elif mid_rail:
                # the hood's side rail continued over the extension to the hood aft bow: its own aft part, lifted at its source
                # stations, moved aft (the A6M2 rear-glazing rail sits lower and inboard; lifted to the level top it rose 40 mm
                # going aft and stepped at the split)
                L = lo[1] - CUT_H
                V0 = np.array([tuple(v.co) for v in ob0.data.vertices])
                if OLD:
                    end0 = V0[V0[:, 1] < lo[1] + 0.004][:, [0, 2]].mean(0)       # the lifted rail's aft end (x, z)
                else:
                    # fix-up (review: the side rails stepped a few mm across the split bow): match the bounding-box centres of the two
                    # full cross-sections (the vertex mean of the end cap vs a bisect section was biased)
                    sec = obj_section(ob0, lo[1] + 0.003)
                    end0 = 0.5 * (sec.min(0) + sec.max(0))
                    # and its direction where it shows, forward of the kept split bow (sections 25 / 45 mm forward of its end)
                    sf1, sf2 = obj_section(ob0, lo[1] + 0.025), obj_section(ob0, lo[1] + 0.045)
                    dir0 = ((0.5 * (sf1.min(0) + sf1.max(0)) - 0.5 * (sf2.min(0) + sf2.max(0))) / 0.020
                            if len(sf1) and len(sf2) else None)          # d(x, z) per metre going aft
                    if dir0 is not None:
                        # the A6M2 rail's last 3 mm flare into its bow mitre: the join is aimed at the visible rail extrapolated
                        # to the join station instead (a section there caught the flare: 4 mm inboard)
                        end0 = 0.5 * (sf1.min(0) + sf1.max(0)) + dir0 * 0.024

                def match(P, end0=end0, y_j=lo[1], L=L, dir0=None if OLD else dir0):
                    """the continuation's front meets the rail end exactly; the offset fades to 0 at its aft end (inside the bow).
                    Fix-up: a Hermite blend that also turns the continuation's front onto the visible rail's direction (no kink
                    across the bow), still 0 offset and 0 slope change at its aft end."""
                    if OLD:
                        c1 = P[P[:, 1] > y_j - 0.002][:, [0, 2]].mean(0)
                        t = np.clip((P[:, 1] - CUT_H) / L, 0.0, 1.0)[:, None]
                        Q = P.copy()
                        Q[:, [0, 2]] += t * (end0 - c1)
                        return Q
                    E = EDGES_CUR[0]
                    a1, a2 = section_of(P, E, y_j + 0.001), section_of(P, E, y_j - 0.019)
                    c1 = 0.5 * (a1.min(0) + a1.max(0))
                    d_c = (c1 - 0.5 * (a2.min(0) + a2.max(0))) / 0.020
                    dd = (dir0 - d_c) if dir0 is not None else np.zeros(2)
                    u = np.clip((y_j + 0.001 - P[:, 1]) / (y_j + 0.001 - CUT_H), 0.0, 1.0)[:, None]
                    Ls = y_j + 0.001 - CUT_H
                    h = (end0 - c1) * (2 * u ** 3 - 3 * u ** 2 + 1) + dd * Ls * (u ** 3 - 2 * u ** 2 + u)
                    Q = P.copy()
                    Q[:, [0, 2]] += h
                    return Q
                b = piece_bm(o, faces); cut(b, lo[1] + L + 0.002, False); cap(b, lo[1] + L + 0.002)
                b.verts.index_update()
                EDGES_CUR[0] = np.array([[e.verts[0].index, e.verts[1].index] for e in b.edges])
                emit(b, o, nm + '_cont', layer, 'hood', 'rail', shift=-L, post=match)
            continue
        if n == 'canopy_windscreen' or (n == 'ckcanopy_fixed' and hi[1] > -0.5 and kind != 'shell'):
            if emit(piece_bm(o, faces), o, nm, layer, 'fixed', 'windscreen' if kind != 'bow' else 'bow') is not None:
                PIECES[-1]['ws'] = True           # the windscreen frames (R4 rebuilds the windscreen with flat panes)
                WS_NAMES.add(PIECES[-1]['name'])
            continue
        if kind == 'bow':
            if (n == 'canopy_rear' and abs(yc - SPLIT) < 0.01) or (n == 'ckcanopy_fixed' and abs(yc - CK_SPLIT) < 0.01):
                DROPPED.append(nm); continue          # the rear glazing's split bow: inside the kept hood bow now
            if n == 'canopy_rear' and abs(yc - HOOD_C) < 0.005:
                emit(piece_bm(o, faces), o, nm + '_hoodaft', layer, 'hood', 'bow', scale=kext)
                emit(piece_bm(o, faces), o, nm + '_rearfront', layer, 'fixed', 'bow', bow_fit=('rear', HOOD_C, REAR_C, INSET))
                continue
            if n == 'ckcanopy_fixed' and lo[1] <= HOOD_C + 0.06 and hi[1] >= REAR_C - 0.06:
                # the cockpit-view bow nearest the new edge (-1.408): replaced by the interior pair at the exterior stations
                emit(piece_bm(o, faces), o, nm + '_hoodaft', layer, 'hood', 'bow', scale=kext, bow_fit=('ckfixed', yc, HOOD_C))
                emit(piece_bm(o, faces), o, nm + '_rearfront', layer, 'fixed', 'bow', bow_fit=('ckfixed', yc, REAR_C, INSET))
                continue
            emit(piece_bm(o, faces), o, nm, layer, 'fixed', 'bow')
            continue
        # rails, shells, other: what lies forward of the cut goes with the hood (scaled out), what lies aft stays
        if hi[1] <= CUT_R:
            emit(piece_bm(o, faces), o, nm, layer, 'fixed', kind)
            continue
        if n == 'canopy_rear' or kind == 'rail':
            # rails of both layers: the part forward of the cut goes with the hood (it ends on the kept split bow and on the hood
            # aft bow), the part aft of it stays (it ends on the rear front bow and the end bow); a mid-height rail's forward part
            # is replaced by the hood rail's continuation (above)
            if mid_rail:
                DROPPED.append(nm + '_hood (replaced by the hood rail continuation)')
            else:
                b1 = piece_bm(o, faces); cut(b1, CUT_H, True)
                emit(b1, o, nm + '_hood', layer, 'hood', kind, scale=kext)
            b2 = piece_bm(o, faces); cut(b2, CUT_R, False)
            emit(b2, o, nm + '_fixed', layer, 'fixed', kind)
            continue
        # ckcanopy_fixed shell (glass + sill band): only the part above the foot and aft of the cockpit-view hood goes with the hood; the sill
        # band (below the foot) and everything forward of the cockpit-view hood stays
        above = lambda f: f.calc_center_median().z > base_at(f.calc_center_median().y) + 0.005
        to_hood = lambda f: above(f) and f.calc_center_median().y < CK_SPLIT and f.calc_center_median().y > CUT_H - 1e-4
        b1 = piece_bm(o, faces); cut(b1, CUT_H, True)
        delete_faces(b1, lambda f: not to_hood(f))
        if b1.faces:
            emit(b1, o, nm + '_hood', layer, 'hood', kind, scale=kext)
        else:
            b1.free()
        b3 = piece_bm(o, faces)
        geom = list(b3.verts) + list(b3.edges) + list(b3.faces)
        bmesh.ops.bisect_plane(b3, geom=geom, dist=1e-6, plane_co=(0, CUT_H, 0), plane_no=(0, 1, 0))
        geom = list(b3.verts) + list(b3.edges) + list(b3.faces)
        bmesh.ops.bisect_plane(b3, geom=geom, dist=1e-6, plane_co=(0, CUT_R, 0), plane_no=(0, 1, 0))
        # fixed keeps: the sill band everywhere, and above the foot: forward of the cockpit-view hood, or aft of the fixed cut
        delete_faces(b3, lambda f: above(f) and CUT_R - 1e-4 < f.calc_center_median().y < CK_SPLIT)
        emit(b3, o, nm + '_fixed', layer, 'fixed', kind)
info['dropped'] = DROPPED
print('[render] pieces', len(PIECES), 'dropped', DROPPED)


# ------------------------------------------------------------------ glass vs frame (R0 fix-up, review of b916652: glass broke through
# the kept split bow and the inset rear front bow). For every bow of the built proxy: the bow's OUTER surface radius (ray from outside
# toward the canopy foot point of its station) per angle and station inside its y span, against the outermost glass of the same layer
# (ray samples, and every glass vertex inside the span). The glass must stay GLASS_MARGIN inside the bow all round the arch.
def mesh_bvh(objs, pred=None):
    Vs, Fs, off = [], [], 0
    for ob in objs:
        Mw = ob.matrix_world
        Vs += [Mw @ v.co for v in ob.data.vertices]
        Fs += [tuple(i + off for i in p.vertices) for p in ob.data.polygons if pred is None or pred(ob, p)]
        off += len(ob.data.vertices)
    return BVHTree.FromPolygons(Vs, Fs) if Fs else None


def outer_r(bvh, y, t, R_OUT=1.5):
    """radius (from the foot point of station y) of the outermost surface of bvh along angle t; None if missed."""
    o = Vector((0.0, y, base_at(y)))
    d = Vector((math.cos(t), 0.0, math.sin(t)))
    h = bvh.ray_cast(o + d * R_OUT, -d, R_OUT)
    return None if h[0] is None else R_OUT - h[3]


def is_glass(ob, p):
    return mname(ob, p.material_index) == 'glass'


TH_CHK = np.radians(np.arange(1.0, 179.01, 2.0))
BOW_EDGE = 0.002     # the A6M2 bows have rounded edges about 2 mm wide: the glass meets the bow's FACE there (as on the shipped
                     # A6M2); the check and the push use the bow's top surface from 2 mm inside each face


def glass_vs_bows(bows, glass, margin):
    """bows: [(name, layer, group, bow objects, y0, y1)]; glass: {(layer, group): glass objects}. Per bow, at 9 stations inside its y span
    (2 mm in from each face, BOW_EDGE) and every 2 deg round the arch: the bow's OUTER surface radius (ray from outside toward the canopy foot
    point of the station) against the outermost glass of the same layer and group at the same station and angle (the hood glass passes
    over the windscreen bow and the fixed rear bows by design, so other groups are not compared); and every glass vertex inside the
    span against the bow outer surface at its own station (clipped BOW_EDGE inside the faces) and angle. Clearance = bow - glass; the
    glass must stay `margin` inside the bow all round the arch. Returns rows with the worst clearance (m), where, counts and ok."""
    rows = []
    cache = {}
    for name, lay, grp, objs, y0, y1 in bows:
        key = (lay, grp)
        if key not in cache:
            gl = glass.get(key, [])
            gb = mesh_bvh(gl, is_glass)
            GV = []
            for ob in gl:
                Mw = ob.matrix_world
                gi = {i for p in ob.data.polygons if is_glass(ob, p) for i in p.vertices}
                GV += [tuple(Mw @ ob.data.vertices[i].co) for i in gi]
            cache[key] = (gb, np.array(GV).reshape(-1, 3))
        gb, GV = cache[key]
        bb = mesh_bvh(objs)
        worst, at, n = 9.0, None, 0
        if gb is not None:
            for y in np.linspace(y0 + BOW_EDGE, y1 - BOW_EDGE, 9):
                for t in TH_CHK:
                    rb = outer_r(bb, float(y), t)
                    rg = outer_r(gb, float(y), t)
                    if rb is None or rg is None:
                        continue
                    n += 1
                    if rb - rg < worst:
                        worst, at = rb - rg, (round(float(y), 4), round(math.degrees(t), 1))
        vworst, vat, nv = 9.0, None, 0
        sel = GV[(GV[:, 1] >= y0) & (GV[:, 1] <= y1)] if len(GV) else GV
        for x, y, z in sel:
            zb = base_at(y)
            if z <= zb:
                continue
            t = math.atan2(z - zb, x)
            rb = outer_r(bb, float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE)), t)
            if rb is None:
                continue
            nv += 1
            c = rb - math.hypot(x, z - zb)
            if c < vworst:
                vworst, vat = c, (round(float(y), 4), round(math.degrees(t), 1))
        rows.append(dict(name=name, layer=lay, group=grp, y0=round(y0, 4), y1=round(y1, 4), ws=name in WS_NAMES,
                         min_clear_rays_m=round(worst, 5) if n else None, at_rays=at, n_rays=n,
                         min_clear_verts_m=round(vworst, 5) if nv else None, at_verts=vat, n_verts=nv,
                         ok=bool((not n or worst >= margin) and (not nv or vworst >= margin))))
    return rows


def has_glass(ob):
    return any(is_glass(ob, p) for p in ob.data.polygons)


def proxy_bows(ws=True):
    out = []
    for p in PIECES:
        if p['kind'] == 'bow' and (ws or not p.get('ws')):
            W = np.array([tuple(p['obj'].matrix_world @ v.co) for v in p['obj'].data.vertices])
            out.append((p['name'], p['layer'], p['group'], [p['obj']], float(W[:, 1].min()), float(W[:, 1].max())))
    gl = {}
    for p in PIECES:
        if p['kind'] != 'bow' and has_glass(p['obj']):
            gl.setdefault((p['layer'], p['group']), []).append(p['obj'])
    return out, gl


PUSH_TARGET = 0.0025       # the push aims 2.5 mm (the check margin 1.5 mm)


def a6m2_bows():
    """the same check on the shipped A6M2, REPORTED ONLY: the shipped canopy fails it at 10 of its 16 bows (its glass runs within 1.5 mm
    of, or a few mm through, the outer face of most bows), so the gate is stricter than the accepted A6M2 and is not validated
    against it; the review of b916652 asked for this rule on the LF-40."""
    out, gl, tmp = [], {}, []
    for n in EXT + INT:
        o = ORIG[n]
        lay = 'ext' if n.startswith('canopy') else 'int'
        grp = 'hood' if n in ('canopy_hood', 'ckcanopy_hood') else 'fixed'
        gl.setdefault((lay, grp), []).append(o)
        for ci, (faces, glass_, lo, hi) in enumerate(components(o)):
            if kind_of(glass_, lo, hi) != 'bow':
                continue
            bm = piece_bm(o, faces)
            me = bpy.data.meshes.new(f'a6chk_{n}_{ci}'); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob); ob.hide_render = True
            tmp.append(ob)
            out.append((f'a6m2:{n}_{ci}_bow', lay, grp, [ob], float(lo[1]), float(hi[1])))
    return out, gl, tmp


# ------------------------------------------------------------------ R0 fix-up 2: rail continuations swept over the extension glass
FOLLOW_DROP = 0.10                                   # polar origin 0.10 m below the canopy foot: the sill rails get a defined angle too
TH_F = np.radians(np.arange(0.0, 180.01, 0.5))
_FT = {}


def follow_table(bvh, key, y):
    """outer glass radius per angle TH_F from the lowered origin (0, y, foot - FOLLOW_DROP); misses held from the nearest hit (the
    sill rails sit at the glass's lower edge)."""
    k = (key, round(float(y), 4))
    if k not in _FT:
        o = Vector((0.0, float(y), base_at(y) - FOLLOW_DROP))
        r = np.full(len(TH_F), np.nan)
        for i, t in enumerate(TH_F):
            d = Vector((math.cos(t), 0.0, math.sin(t)))
            h = bvh.ray_cast(o + d * 1.5, -d, 1.5)
            if h[0] is not None:
                r[i] = 1.5 - h[3]
        ok = np.flatnonzero(~np.isnan(r))
        _FT[k] = np.interp(np.arange(len(r)), ok, r[ok]) if len(ok) else None
    return _FT[k]


def follow_glass(P, src_y, dst_y, bvh, key):
    """P (n x 3): points at stations src_y (n); returns them moved to stations dst_y (n) at the same angle (from the lowered origin)
    and the same height over the glass of `bvh` (M.follow_map does the arithmetic)."""
    out = np.array(P, float).copy()
    for i, (x, _, z) in enumerate(P):
        ys, yd = float(src_y[i]), float(dst_y[i])
        zs, zd = base_at(ys) - FOLLOW_DROP, base_at(yd) - FOLLOW_DROP
        # the glass ends at CUT_H: the last 3 mm (inside the hood aft bow) read the glass 3 mm forward of it
        ts, td = follow_table(bvh, key, max(ys, CUT_H + 0.003)), follow_table(bvh, key, max(yd, CUT_H + 0.003))
        nx, nz = M.follow_map(x, z - zs, TH_F, ts, td)
        out[i] = (nx, yd, zd + nz)
    return out


def split_bow_of(layer):
    """the kept split bow of a layer (the hood bow whose span holds the A6M2 split of that layer)."""
    ys = SPLIT if layer == 'ext' else CK_SPLIT
    for p in PIECES:
        if p['kind'] == 'bow' and p['group'] == 'hood' and p['layer'] == layer:
            W = np.array([tuple(v.co) for v in p['obj'].data.vertices])
            if W[:, 1].min() - 0.005 <= ys <= W[:, 1].max() + 0.005:
                return p, float(W[:, 1].min()), float(W[:, 1].max())
    return None, None, None


def clamp_in_bow(Q, bow_obj, y_in):
    """points of Q (n x 3) with y_in(y) true are clamped radially between the bow's inner and outer faces (0.5 mm inside each) on their
    frame ray (station held BOW_EDGE inside the bow's faces). Returns the largest move (m)."""
    W = np.array([tuple(v.co) for v in bow_obj.data.vertices])
    y0, y1 = float(W[:, 1].min()), float(W[:, 1].max())
    bb = mesh_bvh([bow_obj])
    mv = 0.0
    for i, (x, y, z) in enumerate(Q):
        if not y_in(y):
            continue
        yc = float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE))
        o, d, r = frame_ray(yc, float(x), float(z))
        bi, bo = in_out(bb, o, d)
        if bi is None or bo is None:
            continue
        r2 = min(max(r, bi + 0.0005), max(bo - 0.0005, bi + 0.0005))
        if r2 != r:
            q = o + d * r2
            mv = max(mv, abs(r2 - r))
            Q[i, 0], Q[i, 2] = q.x, q.z
    return mv


END_RAMP = 0.04       # the continuation's last 40 mm before the hood aft bow taper onto the bow's faces (slope END_SLOPE)
END_SLOPE = 0.3


def end_ramp(Q, bow_obj, y_face):
    """the rail's end at the hood aft bow (review of ef797df: its end face stood up to 9 mm above the bow's outer face and 6-12 mm
    below its inner face, seen from behind with the hood open as dark wedges). Over END_RAMP forward of the bow's front face the rail's
    outer surface comes down to the bow's outer face and its inner surface up to the bow's inner face (0.5 mm inside each) at slope
    END_SLOPE, so it ends tapered into the bow like the A6M2's rear rails end on their last bow. Returns the largest move (m)."""
    W = np.array([tuple(v.co) for v in bow_obj.data.vertices])
    y0, y1 = float(W[:, 1].min()), float(W[:, 1].max())
    bb = mesh_bvh([bow_obj])
    mv = 0.0
    for i, (x, y, z) in enumerate(Q):
        if not (y_face - 0.0001 <= y < y_face + END_RAMP + 1e-6):
            continue
        o, d, r = frame_ray(float(y), float(x), float(z))
        o2, d2, _ = frame_ray(y1 - BOW_EDGE, float(x), float(z))
        bi, bo = in_out(bb, o2, d2)
        if bi is None or bo is None:
            continue
        k = END_SLOPE * max(y - y_face, 0.0)
        r2 = min(max(r, bi + 0.0005 - k), bo - 0.0005 + k)
        if r2 != r:
            q = o + d * r2
            mv = max(mv, abs(r2 - r))
            Q[i, 0], Q[i, 2] = q.x, q.z
    return mv


RECLAMP = []          # (rail object, bow object, y predicate): clamped again once the bows are thickened (their rounded lower ends move)


def reclamp():
    mv = 0.0
    for ob, bow, pred in RECLAMP:
        Q = np.array([tuple(v.co) for v in ob.data.vertices])
        for _ in range(3):
            mv = max(mv, clamp_in_bow(Q, bow, pred))
        for v, q in zip(ob.data.vertices, Q):
            v.co = Vector(tuple(q))
        ob.data.update()
    return round(mv * 1000, 3)


exec(compile(open(os.path.join(HERE, 'r0_helpers_lf40.py'), encoding='utf-8').read(), 'r0_helpers_lf40.py', 'exec'))   # fix-up helpers


def bisect_at(bm, ys):
    for yc in ys:
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, float(yc), 0), plane_no=(0, 1, 0))


def build_conts():
    """every hood side / sill rail carried on from the kept split bow to inside the hood aft bow (R0 fix-up 2, review of ef797df):
      - the rail and its continuation meet at the split bow's centre, and inside each bow (its faces +-0.5 mm) both are clamped between
        the bow's inner and outer faces: seen from the cockpit the rail ends on the bow's front face and the continuation comes out of
        its aft face, as the A6M2's rails end on their bows; the joint is inside the bow volume, so no crack can show (ef797df: the
        cockpit-view split bow was shifted 9.3 mm out, the rails crossed its inner face 12 mm proud and the join showed);
      - the continuation is a 20 mm slice of the visible rail 3..23 mm forward of the bow, laid out (mirrored) from the joint to CUT_H and
        cut every 10 mm: one section all along, the rail's own visible one (ef797df: a copy of its last 0.31 m, which tapers: cockpit-view
        sill 6.8 mm off);
      - each point goes to its station at the same angle and height over the glass of its own layer (follow_glass: hood shell +
        extension, so it follows the extension's flare), blended in from the rail's own straight line over CONT_BLEND aft of the bow;
      - it ends inside the hood aft bow, clamped the same way (ef797df: the exterior mid rail ran 6 mm inboard of that bow to its end, the
        cockpit-view sill 12 mm: the dark wedges of the open hood)."""
    out = []
    for c in CONT_TODO:
        ob0, layer = c['ob0'], c['layer']
        bvh = mesh_bvh([p['obj'] for p in PIECES if p['group'] == 'hood' and p['layer'] == layer and p['kind'] != 'bow'
                        and has_glass(p['obj'])], is_glass)
        sbow, by0, by1 = split_bow_of(layer)
        haft = [p for p in PIECES if p['layer'] == layer and p['name'].endswith('_hoodaft')][0]
        Wh = np.array([tuple(v.co) for v in haft['obj'].data.vertices])
        hy0, hy1 = float(Wh[:, 1].min()), float(Wh[:, 1].max())
        sj = 0.5 * (by0 + by1)                       # the joint: the split bow's centre
        if F3:
            # fix-up 3 (review of 4b0ff2a: the clamped ends crumpled into the bow faces): no clamp at the split bow. The rail runs
            # on through the bow as the A6M2's rails run through its unchanged bows: the join is 5 mm inside the bow's front face,
            # forward of the A6M2 rail's last-3-mm end flare, and the continuation's front IS the rail's own section there
            sj = by1 - SPLIT_JOIN_IN
        a, b = by1 + 0.003, by1 + 0.023              # the slice of visible rail
        y_aft = CUT_H
        cen = lambda q: 0.5 * (q.min(0) + q.max(0))
        ca, cb = cen(obj_section(ob0, a)), cen(obj_section(ob0, b))
        dir_aft = (ca - cb) / (b - a)
        # the hood rail: cut at the joint, clamped inside the split bow
        bmr = bmesh.new(); bmr.from_mesh(ob0.data); cut(bmr, sj, True)
        if not F3:
            bisect_at(bmr, [by1 + 0.0003, by1 - 0.0005])
        R_ = np.array([tuple(v.co) for v in bmr.verts])
        # three passes: a point clamped across the canopy foot changes ray type (radial above the foot, sideways below it)
        mv_r = 0.0 if F3 else max(clamp_in_bow(R_, sbow['obj'], lambda y: y < by1 - 0.0001) for _ in range(3))
        for v, q in zip(bmr.verts, R_):
            v.co = Vector(tuple(q))
        me0 = bpy.data.meshes.new('lf40p_' + c['nm'] + '_r'); bmr.to_mesh(me0); bmr.free()
        # the continuation
        bm = bmesh.new(); bm.from_mesh(ob0.data)
        cut(bm, a, True); cut(bm, b, False)
        to_dst = lambda y: sj - (y - a) / (b - a) * (sj - y_aft)
        to_src = lambda y: a + (sj - y) / (sj - y_aft) * (b - a)
        for v in bm.verts:
            v.co.y = to_dst(v.co.y)
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))           # the y mirror flips the winding back
        if F3:
            bisect_at(bm, sorted(set(np.round(np.arange(y_aft + 0.003, sj - 0.002, 0.003), 4))))     # 3 mm rings all along
        else:
            bisect_at(bm, list(np.arange(y_aft + 0.01, by0 - 0.005, 0.01)) + [by0 - 0.0003, by0 + 0.0005, hy1 + 0.0003, hy1 - 0.0005]
                      + [hy1 + f * END_RAMP for f in (0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0)])
        P = np.array([tuple(v.co) for v in bm.verts])
        src = np.array([to_src(y) for y in P[:, 1]])
        F = follow_glass(P, src, P[:, 1], bvh, layer)
        Q = P.copy()
        ST = np.array([np.array([x, z]) + dir_aft * (src[i] - y) for i, (x, y, z) in enumerate(P)])     # the rail's own straight line
        if F3 and not CONT_SWEEP:
            # fix-up 3: the swept section moves as a whole: the mean offset from the straight line onto the glass of every ring, fitted
            # by a cubic in y (vertex-by-vertex glass lookups picked up the extension glass's facets: a wavy, lumpy rail)
            Dv = F[:, [0, 2]] - ST
            yr = np.round(P[:, 1], 5)
            uy = np.unique(yr)
            Dm = np.array([Dv[yr == q].mean(0) for q in uy])
            cx, cz = np.polyfit(uy, Dm[:, 0], 3), np.polyfit(uy, Dm[:, 1], 3)
            F = F.copy()
            F[:, 0] = ST[:, 0] + np.polyval(cx, P[:, 1]); F[:, 2] = ST[:, 1] + np.polyval(cz, P[:, 1])
        for i, (x, y, z) in enumerate(P):
            st = ST[i]
            u = min(max((by0 - y) / CONT_BLEND, 0.0), 1.0)
            w = 0.0 if (F3 and CONT_SWEEP) else u * u * (3 - 2 * u)
            Q[i, [0, 2]] = st + w * (F[i, [0, 2]] - st)
        if F3:
            mv_s = mv_h = mv_e = 0.0
        else:
            mv_s = max(clamp_in_bow(Q, sbow['obj'], lambda y: y > by0 + 0.0001) for _ in range(3))
            mv_h = max(clamp_in_bow(Q, haft['obj'], lambda y: y < hy1 - 0.0001) for _ in range(3))
            mv_e = end_ramp(Q, haft['obj'], hy1)
        for v, q in zip(bm.verts, Q):
            v.co = Vector(tuple(q))
        me = bpy.data.meshes.new('lf40p_' + c['nm'] + '_cont')
        bm.to_mesh(me); bm.free()
        for m in ob0.data.materials:
            me.materials.append(m); me0.materials.append(m)
        ob0.data = me0
        ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob)
        PIECES.append(dict(obj=ob, src=PIECES[[p['obj'] for p in PIECES].index(ob0)]['src'], layer=layer, group='hood', kind='rail',
                           name=c['nm'] + '_cont'))
        if F3:
            BANDFIT.append((ob, haft['obj'], 'fwd', sj - hy1 - 0.002))      # eased in over the continuation's whole length
        else:
            RECLAMP.extend([(ob0, sbow['obj'], lambda y, by1=by1: y < by1 - 0.0001), (ob, sbow['obj'], lambda y, by0=by0: y > by0 + 0.0001),
                            (ob, haft['obj'], lambda y, hy1=hy1: y < hy1 - 0.0001)])
        out.append(dict(rail=c['nm'], joint_y=round(sj, 4), slice=(round(a, 4), round(b, 4)), span=(round(y_aft, 4), round(sj, 4)),
                        split_bow=sbow['name'], clamp_mm=dict(rail_in_split=round(mv_r * 1000, 2), cont_in_split=round(mv_s * 1000, 2),
                                                             cont_in_hoodaft=round(mv_h * 1000, 2), end_ramp=round(mv_e * 1000, 2))))
    return out


# ------------------------------------------------------------------ R0 fix-up 2: bows thickened outward (inner face kept)
def frame_ray(y, x, z):
    """the radial ray of the canopy frame through (x, y, z): from the foot point of station y above the foot, horizontal below it.
    Returns (origin, unit direction, distance of the point)."""
    zb = base_at(y)
    if z > zb:
        d = Vector((x, 0.0, z - zb))
        L = d.length
        return Vector((0.0, y, zb)), d / max(L, 1e-9), L
    return Vector((0.0, y, z)), Vector((1.0 if x >= 0 else -1.0, 0.0, 0.0)), abs(x)


def in_out(bvh, o, d):
    """(inner, outer) radius of a closed frame along the ray o + t d: the first hit from o and the first hit from 1.5 m outside."""
    h1 = bvh.ray_cast(o, d, 1.5)
    h2 = bvh.ray_cast(o + d * 1.5, -d, 1.5)
    return (None if h1[0] is None else h1[3]), (None if h2[0] is None else 1.5 - h2[3])


def bow_deficit(bb, gb, gl, y0, y1, target):
    """per angle TH_CHK: how far the bow's outer surface must rise for the glass of its layer / group to stay `target` inside it (rays at
    9 stations of its top surface + every glass vertex in its span, dilated +-2 deg)."""
    dfc = np.zeros(len(TH_CHK))
    for j, t in enumerate(TH_CHK):
        for y in np.linspace(y0 + BOW_EDGE, y1 - BOW_EDGE, 9):
            rb_, rg_ = outer_r(bb, float(y), t), outer_r(gb, float(y), t)
            if rb_ is not None and rg_ is not None:
                dfc[j] = max(dfc[j], rg_ + target - rb_)
    for ob_g in gl:
        Mw = ob_g.matrix_world
        gi = {i for p in ob_g.data.polygons if is_glass(ob_g, p) for i in p.vertices}
        for i in gi:
            x, y, z = Mw @ ob_g.data.vertices[i].co
            zb = base_at(y)
            if not (y0 <= y <= y1) or z <= zb:
                continue
            t = math.atan2(z - zb, x)
            rb_ = outer_r(bb, float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE)), t)
            if rb_ is not None:
                j = int(np.argmin(np.abs(TH_CHK - t)))
                dfc[j] = max(dfc[j], math.hypot(x, z - zb) + target - rb_)
    return np.maximum(dfc, np.maximum(np.roll(dfc, 1), np.roll(dfc, -1)))


THICKEN_LOG = {}
THICKEN_DFC = {}         # the first pass's deficit per angle TH_CHK (mm)
BOW_FOOT_MOVE = {}
def thicken_bows(passes=8, tol=5e-5):
    """review of ef797df: the bows rise on their OUTER surface only, to PUSH_TARGET over the glass of their own layer and group; each
    vertex moves by the deficit at its angle times its depth in the section (M.thicken_weight: 0 on the inner face, 1 on the outer),
    so the inner face (where the rails butt, seen from the cockpit) stays the A6M2's. Repeated until no bow is short by > 0.05 mm."""
    before = {p['name']: np.array([tuple(v.co) for v in p['obj'].data.vertices]) for p in PIECES if p['kind'] == 'bow'}
    for _ in range(passes):
        bows, gl = proxy_bows(ws=False)
        worst = 0.0
        for name, lay, grp, objs, y0, y1 in bows:
            gls = gl.get((lay, grp), [])
            gb = mesh_bvh(gls, is_glass)
            if gb is None:
                continue
            ob = objs[0]
            bb = mesh_bvh([ob])
            dfc = bow_deficit(bb, gb, gls, y0, y1, PUSH_TARGET)
            THICKEN_LOG.setdefault(name, []).append(round(float(dfc.max()) * 1000, 3))
            THICKEN_DFC.setdefault(name, [round(float(v) * 1000, 2) for v in dfc])
            if dfc.max() <= tol:
                continue
            worst = max(worst, float(dfc.max()))
            # the bow's outer vertices sit up to 8 deg apart; the glass between them comes closest to the chord: every vertex takes the
            # largest deficit within +-8 deg (a 0.8 mm sag stalled a +-2 deg version at canopy_hood_1 / canopy_rear_3)
            dfc = np.max([np.roll(dfc, k) for k in range(-4, 5)], axis=0)
            if F3:
                # fix-up 3 (review of 4b0ff2a): the same move on both sides (mirror-symmetric deficit) and none at the feet (the foot
                # stays the A6M2's and the sill rail meets it as there; the glass is tucked under the bow there instead, tuck_glass).
                # The fade caps the TOTAL thickening per angle (g x the largest total need seen), so repeated passes cannot creep it up.
                dfc = M.sym_deficit(dfc)
                A = THICK_APPLIED.setdefault(name, np.zeros(len(TH_CHK)))
                Dt = THICK_NEED.setdefault(name, np.zeros(len(TH_CHK)))
                np.maximum(Dt, A + dfc, out=Dt)
                g = np.array([M.foot_fade(t, FOOT_FADE) for t in TH_CHK])
                dfc = np.clip(np.minimum(dfc, g * Dt - A), 0.0, None)
                A += dfc
                if dfc.max() <= tol:
                    continue
            moves = []
            for v in ob.data.vertices:
                x, y, z = v.co
                yc = float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE))
                o, d, r = frame_ray(yc, x, z)
                ri, ro = in_out(bb, o, d)
                zb = base_at(yc)
                t = math.atan2(z - zb, x) if z > zb else (0.0 if x >= 0 else math.pi)
                w = M.thicken_weight(r, ri, ro)
                if F3 and z <= zb:
                    w = 0.0                   # below the canopy foot: the bow's leg on the sill is not thickened
                moves.append(d * (float(np.interp(t, TH_CHK, dfc)) * w))
            for v, mv in zip(ob.data.vertices, moves):
                v.co += mv
            ob.data.update()
        if worst <= tol:
            break
    moved = {}
    for p in PIECES:
        if p['kind'] == 'bow':
            V = np.array([tuple(v.co) for v in p['obj'].data.vertices])
            d = float(np.linalg.norm(V - before[p['name']], axis=1).max()) * 1000
            if d > 0.05:
                moved[p['name']] = round(d, 2)
            # fix-up 3 (review: two-level foot on the end bow): how far the bow's leg below the canopy foot moved (0: the A6M2's foot)
            B_ = before[p['name']]
            low = np.array([z <= base_at(y) for x, y, z in B_])
            BOW_FOOT_MOVE[p['name']] = round(float(np.linalg.norm(V[low] - B_[low], axis=1).max()) * 1000, 3) if low.any() else None
    return moved


CONT_BLEND = 0.12        # the continuation eases from the rail's own straight line onto the glass over 0.12 m aft of the cut
if NEW:
    info['conts'] = build_conts()
    print('[render] continuations', info['conts'])

GLASS_MARGIN = 0.0015      # the review asked 1-2 mm inside the bow's outer surface all round the arch
info['glass_margin_m'] = GLASS_MARGIN
info['push_target_m'] = PUSH_TARGET
info['variant'] = VARIANT
if F3:
    info.update(foot_fade_deg=round(math.degrees(FOOT_FADE), 1), split_join_in_m=SPLIT_JOIN_IN, end_ramp_m=END_RAMP3,
                band_margin_m=list(BAND_MARGIN), band_turn=BAND_TURN)
info['shadow'] = os.environ.get('LF40_R0_SHADOW', 'hi')
if F3:
    bisect_glass_at_bows()
info['bow_push_mm'] = {} if OLD else (push_bows() if PREV else thicken_bows())
info['glass_tuck_mm'] = tuck_glass() if F3 else None
print('[render] glass tuck (mm)', info['glass_tuck_mm'])
info['reclamp_mm'] = reclamp() if (NEW and not F3) else None
info['band_fit_mm'] = [round(band_fit(*bf) * 1000, 2) for bf in BANDFIT] if F3 else None
print('[render] band fit (mm)', info['band_fit_mm'])
if os.environ.get('LF40_R0_DUMP'):
    dump_pieces(os.environ['LF40_R0_DUMP'])
print('[render] re-clamp after thickening (mm)', info['reclamp_mm'])
info['thicken_log_mm'] = THICKEN_LOG
info['thicken_dfc_mm'] = THICKEN_DFC
info['bow_foot_move_mm'] = BOW_FOOT_MOVE
print('[render] thicken log', THICKEN_LOG)
info['bow_push_mode'] = 'none' if OLD else ('shift' if PREV else 'thicken (outer surface only)')
print('[render] bow push (mm)', info['bow_push_mm'])
_b, _g = proxy_bows()
info['glass_vs_bows'] = glass_vs_bows(_b, _g, GLASS_MARGIN)
_b, _g, _tmp = a6m2_bows()
info['glass_vs_bows_a6m2'] = glass_vs_bows(_b, _g, GLASS_MARGIN)
for _o in _tmp:
    bpy.data.objects.remove(_o)


def rail_steps():
    """review point 4: every hood side / sill rail that ends at the A6M2 split against the hood rail that carries on aft of it (the
    continuation, or in b916652 the scaled rear sill rail). Measured where it shows: the rail's cross-section 3 mm forward of the kept
    split bow's front face, extrapolated (from a second section 20 mm further forward) to 3 mm aft of the bow's aft face, against the
    section of the rail that carries on there (centre offset and size change, mm). Also the join itself, hidden inside the bow
    (sections 3 mm forward / 1 mm aft of the forward rail's end)."""
    out = []
    rails = [p for p in PIECES if p['kind'] == 'rail' and p['group'] == 'hood']
    bows = [p for p in PIECES if p['kind'] == 'bow' and p['group'] == 'hood']
    for A in rails:
        WA = np.array([tuple(A['obj'].matrix_world @ v.co) for v in A['obj'].data.vertices])
        if not (-1.10 < WA[:, 1].min() < -0.95) or np.abs(WA[:, 0]).max() < 0.10:
            continue
        ya = float(WA[:, 1].min())
        bw = [np.array([tuple(q['obj'].matrix_world @ v.co) for v in q['obj'].data.vertices])[:, 1] for q in bows if q['layer'] == A['layer']]
        bw = [(w.min(), w.max()) for w in bw if w.min() - 0.005 <= ya <= w.max() + 0.005]
        if not bw:
            continue
        by0, by1 = bw[0]
        e1 = 0.005 if NEW else 0.003          # fix-up 2: the hood rail ends (open) 3 mm forward of the bow; measured 5 mm forward
        s1, s2 = obj_section(A['obj'], by1 + e1), obj_section(A['obj'], by1 + e1 + 0.020)
        sa = obj_section(A['obj'], ya + 0.003)
        if not (len(s1) and len(s2) and len(sa)):
            continue
        c1, c2 = 0.5 * (s1.min(0) + s1.max(0)), 0.5 * (s2.min(0) + s2.max(0))
        pred = c1 + (c1 - c2) * ((by1 + e1) - (by0 - 0.003)) / 0.020
        best = None
        for B in rails:
            if B is A or B['layer'] != A['layer']:
                continue
            sb = obj_section(B['obj'], by0 - 0.003)
            sj = obj_section(B['obj'], ya - 0.001)
            if not len(sb) or np.sign(sb[:, 0].mean()) != np.sign(s1[:, 0].mean()):
                continue
            cb = 0.5 * (sb.min(0) + sb.max(0))
            c = float(np.linalg.norm(cb - pred) * 1000)
            sz = float(np.abs((sb.max(0) - sb.min(0)) - (s1.max(0) - s1.min(0))).max() * 1000)
            if c < 50 and (best is None or c < best[1]):
                j = M.rail_step(sa, sj) if len(sj) else (None, None)
                best = (B['name'], round(c, 2), round(sz, 2), j[0] and round(j[0], 2))
        out.append(dict(rail=A['name'], layer=A['layer'], z=round(float(s1[:, 1].mean()), 3), next=best and best[0],
                        centre_mm=best and best[1], size_mm=best and best[2], join_hidden_mm=best and best[3]))
    return out


info['rail_steps'] = rail_steps()


def rail_step_control():
    """the same visible-step measure on the A6M2's own continuous hood rails across an unchanged bow (canopy_hood_2, y -0.64..-0.60):
    what the extrapolation reads where there is no join."""
    out = {}
    P_ = {p['name']: p for p in PIECES}
    b = P_.get('canopy_hood_2_bow')
    if b is None:
        return out
    W = np.array([tuple(v.co) for v in b['obj'].data.vertices])
    by0, by1 = float(W[:, 1].min()), float(W[:, 1].max())
    for nm in ('canopy_hood_4_rail', 'canopy_hood_6_rail'):
        o = P_[nm]['obj']
        s1, s2, sb = obj_section(o, by1 + 0.003), obj_section(o, by1 + 0.023), obj_section(o, by0 - 0.003)
        if len(s1) and len(s2) and len(sb):
            c1, c2, cb = (0.5 * (q.min(0) + q.max(0)) for q in (s1, s2, sb))
            pred = c1 + (c1 - c2) * ((by1 + 0.003) - (by0 - 0.003)) / 0.020
            out[nm] = round(float(np.linalg.norm(cb - pred) * 1000), 2)
    return out


info['rail_step_control'] = rail_step_control()
print('[render] rail step control', info['rail_step_control'])


def rail_cover(pieces, tag=''):
    """R0 fix-up 2 (review of ef797df: the cockpit-view rail crossed the face of its split bow, with the join showing; the open hood
    showed the exterior rail ends inboard of the hood aft bow). For every end of every rail that lies in a bow of its layer: each rail
    vertex inside the bow's y span (0.5 mm in from its faces) against the bow's inner and outer face on the same radial ray
    (M.cover). stick_in > 0: the rail stands inboard of the bow's inner face (seen from the cockpit: the rail crosses the bow and its
    end / join shows); stick_out > 0: outboard of its outer face. pieces: dicts with obj, layer, kind, name."""
    rows = []
    bows = [(p, np.array([tuple(p['obj'].matrix_world @ v.co) for v in p['obj'].data.vertices])) for p in pieces if p['kind'] == 'bow']
    bows = [(p, W[:, 1].min(), W[:, 1].max(), mesh_bvh([p['obj']])) for p, W in bows]
    for p in pieces:
        if p['kind'] != 'rail':
            continue
        Mw = p['obj'].matrix_world
        V = np.array([tuple(Mw @ v.co) for v in p['obj'].data.vertices])
        for end, ye in (('aft', V[:, 1].min()), ('fwd', V[:, 1].max())):
            for b, y0, y1, bb in bows:
                if b["layer"] != p["layer"] or not (y0 - 0.004 <= ye <= y1 + 0.004):
                    continue
                sel = V[(V[:, 1] > y0 + 0.0005) & (V[:, 1] < y1 - 0.0005)]
                sel = sel[np.abs(sel[:, 1] - ye) < 0.045]
                rr, bi, bo = [], [], []
                for x, y, z in sel:
                    # the same station rule as the clamp / glass check: held BOW_EDGE inside the bow's faces (its rounded edges)
                    o, d, r = frame_ray(float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE)), float(x), float(z))
                    a_, b_ = in_out(bb, o, d)
                    rr.append(r); bi.append(a_); bo.append(b_)
                si, so = M.cover(rr, bi, bo)
                rows.append(dict(rail=tag + p['name'], end=end, bow=tag + b['name'], layer=p['layer'], n=len(sel),
                                 n_missed=int(sum(a_ is None for a_ in bi)),
                                 stick_in_mm=round(si * 1000, 2) if si > -9 else None, stick_out_mm=round(so * 1000, 2) if so > -9 else None))
    return rows


info['rail_cover'] = rail_cover(PIECES)
for r_ in info['rail_cover']:
    print('[render] rail cover', r_)


def a6m2_pieces():
    """the A6M2's own bows and rails as temporary objects (for the controls)."""
    out, tmp = [], []
    for n in EXT + INT:
        o = ORIG[n]
        lay = 'ext' if n.startswith('canopy') else 'int'
        for ci, (faces, glass_, lo, hi) in enumerate(components(o)):
            k = kind_of(glass_, lo, hi)
            if k not in ('bow', 'rail') or n == 'canopy_windscreen':
                continue
            bm = piece_bm(o, faces)
            me = bpy.data.meshes.new(f'a6chk_{n}_{ci}'); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob); ob.hide_render = True
            tmp.append(ob)
            out.append(dict(obj=ob, layer=lay, kind=k, name=f'{n}_{ci}_{k}'))
    return out, tmp


info['rail_smooth'] = rail_smooth(PIECES)
info['bow_mirror_mm'] = bow_mirror([(p['name'], p['obj']) for p in PIECES if p['kind'] == 'bow'])
print('[render] bow mirror (mm)', info['bow_mirror_mm'])
for r_ in info['rail_smooth']:
    print('[render] rail smooth', r_)
_ap, _tmp = a6m2_pieces()
info['rail_cover_a6m2'] = rail_cover(_ap, 'a6m2:')
info['rail_smooth_a6m2'] = rail_smooth([dict(p_, group='hood') for p_ in _ap if 'hood' in p_['name']], 'a6m2:')
info['bow_mirror_mm_a6m2'] = bow_mirror([(p_['name'], p_['obj']) for p_ in _ap if p_['kind'] == 'bow'])
print('[render] A6M2 bow mirror (mm)', info['bow_mirror_mm_a6m2'])
for r_ in info['rail_smooth_a6m2']:
    print('[render] A6M2 rail smooth', r_)
for _o in _tmp:
    bpy.data.objects.remove(_o)
for r_ in info['rail_steps']:
    print('[render] rail step', r_)
for r_ in info['glass_vs_bows'] + info['glass_vs_bows_a6m2']:
    print('[render] glass/bow', r_['name'], r_['layer'], r_['y0'], r_['y1'], 'rays', r_['min_clear_rays_m'], r_['at_rays'], r_['n_rays'],
          'verts', r_['min_clear_verts_m'], r_['at_verts'], r_['n_verts'], 'OK' if r_['ok'] else 'FAIL')

PROXY_HOOD = [p['obj'] for p in PIECES if p['group'] == 'hood']
PROXY_FIXED = [p['obj'] for p in PIECES if p['group'] == 'fixed']
FIG = add_mesh('lf40p_fig', np.asarray(G['fig'], float) + np.array(EYE), G['fig_tris'], M_FIG)
SEAT = add_mesh('lf40p_seat', np.asarray(G['seat'], float) + np.array(EYE), G['seat_tris'], M_SEAT)
PROXY = PROXY_HOOD + PROXY_FIXED + [FIG, SEAT]
# the tail hook is drawn on both (user decision 2026-11-28: the LF-40 keeps the A6M2's real, visible, working hook); the mast is A6M2 only
A6M2_OBJS = list(ORIG.values()) + [O['aerial'], O['cockpit_seat'], O['cockpit_headpad']]
info['hook_drawn_on_lf40'] = not O['tailhook'].hide_render


# ------------------------------------------------------------------ frame table (proxy and A6M2) for the stubs
def frame_rows(objs_groups, tag):
    rows = []
    for ob, src, layer, group in objs_groups:
        for ci, (faces, glass, lo, hi) in enumerate(components(ob)):
            k = kind_of(glass, lo, hi)
            if k == 'shell':
                continue
            if src == 'canopy_windscreen' or (src == 'ckcanopy_fixed' and hi[1] > -0.5 and k != 'bow'):
                k = 'windscreen' if k != 'bow' else 'bow'
            rows.append(dict(name=f'{tag}{ob.name}#{ci}', src=src, layer=layer, group=group, kind=k,
                             y0=round(float(lo[1]), 4), y1=round(float(hi[1]), 4), z1=round(float(hi[2]), 4),
                             x1=round(float(max(-lo[0], hi[0])), 4)))
    return rows


FRAMES = frame_rows([(p['obj'], p['src'], p['layer'], p['group']) for p in PIECES], '')
A6_FRAMES = frame_rows([(ORIG[n], n, 'ext' if n.startswith('canopy') else 'int', 'hood' if n in ('canopy_hood', 'ckcanopy_hood') else 'fixed')
                        for n in EXT + INT], 'a6m2:')
info['frames'] = FRAMES
info['frames_a6m2'] = A6_FRAMES
info['frame_overlaps_aft_edge'] = M.frame_overlaps(FRAMES, HOOD_C - 0.12, HOOD_C + 0.08)
info['free_rail_ends'] = M.free_rail_ends(FRAMES)
info['free_rail_ends_a6m2'] = M.free_rail_ends(A6_FRAMES)
print('[render] overlaps', info['frame_overlaps_aft_edge'], 'free ends', info['free_rail_ends'], 'A6M2 free ends', info['free_rail_ends_a6m2'])


# ------------------------------------------------------------------ measurements on the built proxy
def obj_bvh(objs, glass_only=False, dy=0.0):
    Vs, Fs, off = [], [], 0
    for ob in objs:
        Mw = Matrix.Translation((0, dy, 0)) @ ob.matrix_world
        Vs += [Mw @ v.co for v in ob.data.vertices]
        Fs += [tuple(i + off for i in p.vertices) for p in ob.data.polygons if not glass_only or mname(ob, p.material_index) == 'glass']
        off += len(ob.data.vertices)
    return BVHTree.FromPolygons(Vs, Fs)


def apex_on(bvh, y):
    h = bvh.ray_cast(Vector((0.0, y, 3.0)), Vector((0, 0, -1)), 5.0)
    return None if h[0] is None else float(h[0].z)


def bow_top(objs):
    return max((ob.matrix_world @ v.co).z for ob in objs for v in ob.data.vertices)


hood_aft_ext = [p['obj'] for p in PIECES if p['name'].endswith('_hoodaft') and p['layer'] == 'ext']
rear_glass_fixed = obj_bvh([p['obj'] for p in PIECES if p['group'] == 'fixed' and p['layer'] == 'ext' and p['kind'] == 'shell'], glass_only=True)
a6_rear = obj_bvh([ORIG['canopy_rear']], glass_only=True)
a6_hood_aft_bow = [ORIG['canopy_hood']]
A6_HOOD_BOW_TOP = max((ORIG['canopy_hood'].matrix_world @ v.co).z for v in ORIG['canopy_hood'].data.vertices
                      if (ORIG['canopy_hood'].matrix_world @ v.co).y < SPLIT + 0.021)
open_rows = {}
for tag, s_ in (('pick', SLIDE), ('050', 0.50)):
    g = bow_top(hood_aft_ext) - apex_on(rear_glass_fixed, HOOD_C - s_)
    open_rows[tag] = dict(slide=s_, gap_m=round(g, 4))
open_rows['a6m2'] = dict(slide=A6_SLIDE, gap_m=round(A6_HOOD_BOW_TOP - apex_on(a6_rear, SPLIT - A6_SLIDE), 4))
info['open_gap_mesh'] = open_rows
info['open_gap_limit_m'] = round(open_rows['a6m2']['gap_m'] + 0.015, 4)     # agreed limit: the A6M2's own open end (same mesh measure) + 15 mm


def side_clearance(hood_objs, fixed_objs, slide):
    """open hood (slid `slide` aft) vs the fixed rear parts above the canopy foot: for every fixed vertex above the foot inside the slid
    hood's y span, the slid hood (glass + frames) must lie outside it along the ray from the foot point. Returns (min margin m,
    vertices poking out)."""
    hb = obj_bvh(hood_objs, dy=-slide)
    ys = [(ob.matrix_world @ v.co).y for ob in hood_objs for v in ob.data.vertices]
    y_hi, y_lo = max(ys) - slide, min(ys) - slide
    worst, bad, at = 9.0, 0, None
    for ob in fixed_objs:
        Mw = ob.matrix_world
        for v in list(ob.data.vertices)[::3]:
            p = Mw @ v.co
            if not (y_lo + 0.01 < p.y < y_hi - 0.01):
                continue
            zb = base_at(p.y)
            if p.z < zb + 0.02:
                continue
            o = Vector((0.0, p.y, zb))
            d = p - o
            L = d.length
            h = hb.ray_cast(o, d.normalized(), 3.0)
            m = (h[3] - L) if h[0] is not None else -1.0
            if m < worst:
                worst, at = m, (ob.name, round(p.x, 3), round(p.y, 3), round(p.z, 3))
            bad += m < 0
    return round(worst, 4), int(bad), at


fixed_rear = [p['obj'] for p in PIECES if p['group'] == 'fixed' and p['src'] in ('canopy_rear',)]
info['open_side_clearance'] = {f'{s_:.3f}': side_clearance([p['obj'] for p in PIECES if p['group'] == 'hood' and p['layer'] == 'ext'], fixed_rear, s_)
                               for s_ in sorted({round(SLIDE * f, 3) for f in (0.1, 0.2, 0.3, 0.5, 0.75, 1.0)} | {0.5})}
info['open_side_clearance_a6m2_050'] = side_clearance([ORIG['canopy_hood']], [ORIG['canopy_rear']], A6_SLIDE)
print('[render] open', open_rows, info['open_side_clearance'], 'A6M2', info['open_side_clearance_a6m2_050'])


def outer_surface_r(bvh, o, d):
    h = bvh.ray_cast(o + d * 1.5, -d, 1.5)
    return None if h[0] is None else 1.5 - h[3]


def open_clear(layer, slide, step=1, hood=None, fixed=None, y_max=None):
    """R0 fix-up 2 (review of ef797df: pieces stuck out between the slid hood and the fixed rear front bow, which the glass-vs-bow
    side clearance did not see). Every piece of the layer's hood (glass, bows, rails, continuations, extension) slid `slide` aft, against
    every fixed piece of the same layer, both ways, above the canopy foot + 20 mm:
      fixed_in: each fixed vertex inside the slid hood's span lies inside the hood's innermost surface on its radial ray (margin m);
      hood_out: each slid hood vertex inside the fixed parts' span lies outside the fixed parts' outermost surface (margin m).
    y_max: only points aft of it (the aft region, where the LF-40 changed the canopy; forward of it the hood front bow passes the
    windscreen bow as on the A6M2, R4 rebuilds the windscreen). hood / fixed: object lists (default: the proxy's, by layer).
    Returns {fixed_in: (min, n bad, where), hood_out: (min, n bad, where)}."""
    hood = hood or [p['obj'] for p in PIECES if p['group'] == 'hood' and p['layer'] == layer]
    fixed = fixed or [p['obj'] for p in PIECES if p['group'] == 'fixed' and p['layer'] == layer]
    hb = obj_bvh(hood, dy=-slide)
    fb = obj_bvh(fixed)
    hy = [(ob.matrix_world @ v.co).y - slide for ob in hood for v in ob.data.vertices]
    fy = [(ob.matrix_world @ v.co).y for ob in fixed for v in ob.data.vertices if (ob.matrix_world @ v.co).z > base_at((ob.matrix_world @ v.co).y) + 0.02]
    out = {}
    for key, objs, dy, bvh, (ylo, yhi), sign in (('fixed_in', fixed, 0.0, hb, (min(hy), max(hy)), 1), ('hood_out', hood, -slide, fb, (min(fy), max(fy)), -1)):
        worst, bad, at = 9.0, 0, None
        for ob in objs:
            Mw = Matrix.Translation((0, dy, 0)) @ ob.matrix_world
            for v in list(ob.data.vertices)[::step]:
                p = Mw @ v.co
                if not (ylo + 0.01 < p.y < yhi - 0.01) or (y_max is not None and p.y > y_max):
                    continue
                zb = base_at(p.y)
                if p.z < zb + 0.02:
                    continue
                o = Vector((0.0, p.y, zb)); d = p - o; L = d.length; d = d / L
                if sign > 0:
                    h = bvh.ray_cast(o, d, 3.0)
                    m = (h[3] - L) if h[0] is not None else -1.0
                else:
                    r = outer_surface_r(bvh, o, d)
                    if r is None:
                        continue
                    m = L - r
                if m < worst:
                    worst, at = m, (ob.name, round(p.x, 3), round(p.y, 3), round(p.z, 3))
                bad += m < 0
        out[key] = (round(worst, 4), int(bad), at)
    return out


SLIDES = sorted({round(SLIDE * f, 3) for f in (0.1, 0.2, 0.3, 0.5, 0.75, 1.0)})
OPEN_AFT_Y = -0.90
info['open_clear_aft_y'] = OPEN_AFT_Y
info['open_clear'] = {lay: {f'{s_:.3f}': open_clear(lay, s_, y_max=OPEN_AFT_Y) for s_ in SLIDES} for lay in ('ext', 'int')}
info['open_clear_whole'] = {lay: {f'{s_:.3f}': open_clear(lay, s_) for s_ in SLIDES[:2]} for lay in ('ext', 'int')}
# the A6M2 control (its own hood over its windscreen / rear glazing, at the same slides): the front junction reads the same there
_A6L = {'ext': ([ORIG['canopy_hood']], [ORIG['canopy_rear'], ORIG['canopy_windscreen']]), 'int': ([ORIG['ckcanopy_hood']], [ORIG['ckcanopy_fixed']])}
info['open_clear_a6m2'] = {lay: {f'{s_:.3f}': open_clear(lay, s_, hood=_A6L[lay][0], fixed=_A6L[lay][1]) for s_ in SLIDES[:2]} for lay in ('ext', 'int')}
print('[render] open clear', info['open_clear'], 'whole', info['open_clear_whole'], 'A6M2', info['open_clear_a6m2'])


def layer_nesting(slide=0.0, objs_int=None, objs_ext=None, hood_int=(), hood_ext=()):
    """R0 fix-up 2 (review of ef797df: a cockpit-view rail stood outside the exterior canopy, the light rod). In the game the two
    layers are never drawn together (exterior hidden in the cockpit, the cockpit-view layer only there; A6M2Build.cs:2059), but the
    sheets draw both: every cockpit-view vertex above the foot + 20 mm must lie inside the exterior's outermost surface on its radial
    ray (margin m; hood pieces of both layers slid `slide`). Returns (min margin, n outside, where)."""
    def placed(objs, hood):
        return [(ob, Matrix.Translation((0, -slide if ob in hood else 0.0, 0)) @ ob.matrix_world) for ob in objs]
    E = placed(objs_ext, hood_ext)
    Vs, Fs, off = [], [], 0
    for ob, Mw in E:
        Vs += [Mw @ v.co for v in ob.data.vertices]
        Fs += [tuple(i + off for i in p.vertices) for p in ob.data.polygons]
        off += len(ob.data.vertices)
    eb = BVHTree.FromPolygons(Vs, Fs)
    worst, bad, at = 9.0, 0, None
    for ob, Mw in placed(objs_int, hood_int):
        for v in ob.data.vertices:
            p = Mw @ v.co
            zb = base_at(p.y)
            if p.z < zb + 0.02 or not (-1.98 < p.y < -0.30):
                continue
            o = Vector((0.0, p.y, zb)); d = p - o; L = d.length; d = d / L
            r = outer_surface_r(eb, o, d)
            if r is None:
                continue
            m = r - L
            if m < worst:
                worst, at = m, (ob.name, round(p.x, 3), round(p.y, 3), round(p.z, 3))
            bad += m < 0
    return round(worst, 4), int(bad), at


_pi = [p['obj'] for p in PIECES if p['layer'] == 'int']; _pe = [p['obj'] for p in PIECES if p['layer'] == 'ext']
_hi = [p['obj'] for p in PIECES if p['layer'] == 'int' and p['group'] == 'hood']; _he = [p['obj'] for p in PIECES if p['layer'] == 'ext' and p['group'] == 'hood']
info['layer_nesting'] = {f'{s_:.3f}': layer_nesting(s_, _pi, _pe, _hi, _he) for s_ in [0.0] + SLIDES}
info['layer_nesting_a6m2'] = {'0.000': layer_nesting(0.0, [ORIG[n] for n in INT], [ORIG[n] for n in EXT])}
# the cockpit-view rail continuations (the light rod) and hood aft bow: inside the exterior canopy, closed and at every slide
_ck = [p['obj'] for p in PIECES if p['layer'] == 'int' and (p['name'].endswith('_cont') or p['name'].endswith('_hoodaft'))]
info['layer_nesting_conts'] = {f'{s_:.3f}': layer_nesting(s_, _ck, _pe, _hi, _he) for s_ in [0.0] + SLIDES}
print('[render] layer nesting', info['layer_nesting'], 'A6M2', info['layer_nesting_a6m2'], 'conts', info['layer_nesting_conts'])
# the seat + figure against the BUILT proxy (closed): the measure script cleared the unscaled A6M2 shell; the proxy's scaled hood
# extension and its per-piece lift must keep >= 15 mm to head and headbox too
FUS = obj_bvh([O['fus_center']])
CAN_B = obj_bvh(PROXY_HOOD + PROXY_FIXED)


def signed_clear(P):
    worst, at = 9.0, None
    for p in P:
        if p[2] < 0.60:
            continue
        v = Vector(tuple(p))
        loc, nrm, i, d = CAN_B.find_nearest(v)
        if loc is None:
            continue
        inside = CAN_B.ray_cast(v, Vector((0, 0, 1)), 3.0)[0] is not None or FUS.ray_cast(v, Vector((0, 0, 1)), 3.0)[0] is not None
        sd = d if inside else -d
        if sd < worst:
            worst, at = sd, tuple(round(c, 3) for c in p)
    return round(worst * 1000, 1), at


_fig = np.asarray(G['fig'], float) + np.array(EYE)
_seat = np.asarray(G['seat'], float) + np.array(EYE)
info['proxy_clearance_mm'] = dict(head=signed_clear(_fig[_fig[:, 2] > EYE[2] - 0.20]), seat=signed_clear(_seat))
print('[render] proxy clearance', info['proxy_clearance_mm'])
# the glass top across the A6M2 split (review point 3: 12 mm unframed step), on the proxy hood: forward / aft of the kept bow
hood_glass = obj_bvh([p['obj'] for p in PIECES if p['group'] == 'hood' and p['layer'] == 'ext'], glass_only=True)
a_f, a_a = apex_on(hood_glass, SPLIT + 0.025), apex_on(hood_glass, SPLIT - 0.025)
a_f0 = apex_on(obj_bvh([ORIG['canopy_hood']], True), SPLIT + 0.025); a_a0 = apex_on(a6_rear, SPLIT - 0.025)
info['split_seam'] = dict(proxy_fwd=round(a_f, 4), proxy_aft=round(a_a, 4), proxy_step_mm=round((a_f - a_a) * 1000, 1),
                          a6m2_fwd=round(a_f0, 4), a6m2_aft=round(a_a0, 4), a6m2_step_mm=round((a_f0 - a_a0) * 1000, 1),
                          note='glass top 25 mm either side of the kept split bow; the step expected from the top line itself is the '
                               'raised line slope x 50 mm')
print('[render] seam', info['split_seam'])


def opaque_band_area(objs, band=0.20):
    """area of non-glass faces whose centre lies between the A6M2 sill line and 0.20 m above it (side-view band), hood region
    y -0.25..-1.40 (where the pilot looks sideways)."""
    tot = 0.0
    for o in objs:
        Mw = o.matrix_world
        for p in o.data.polygons:
            if mname(o, p.material_index) == 'glass':
                continue
            c = Mw @ p.center
            if -1.40 <= c.y <= -0.25:
                zb = base_at(c.y)
                if zb + 0.005 < c.z < zb + band:
                    tot += p.area
    return round(tot, 4)


info['opaque_band_m2'] = dict(a6m2=opaque_band_area([ORIG[n] for n in EXT + INT]),
                              lf40_proxy=opaque_band_area(PROXY_HOOD + PROXY_FIXED))
print('[render] opaque band', info['opaque_band_m2'])
json.dump(info, open(os.path.join(R0, 'render.json'), 'w'), indent=1, default=float)
if ONLY == 'measure':
    raise SystemExit(0)


def state(which, open_=None, layer=None):
    """which: 'a6m2' (shipped r8o) or 'lf40'; open_: slide in m (None = closed); layer: None (both canopy layers), 'ext' or 'int'."""
    a6 = which == 'a6m2'
    for o in A6M2_OBJS:
        o.hide_render = not a6
    for o in PROXY:
        o.hide_render = a6
    if layer:
        for n in EXT + INT:
            if (n.startswith('canopy')) != (layer == 'ext'):
                ORIG[n].hide_render = True
        for p in PIECES:
            if p['layer'] != layer:
                p['obj'].hide_render = True
    O['canopy_hood'].matrix_world = HOOD0.copy()
    if a6 and open_:
        O['canopy_hood'].matrix_world = Matrix.Translation((0, -open_, 0)) @ HOOD0      # the A6M2 hood (+ its ckcanopy_hood child) slid aft
    bpy.context.view_layer.update()
    for o in PROXY_HOOD:
        o.location = Vector((0, -(open_ or 0.0) if not a6 else 0.0, 0))


HOOD0 = O['canopy_hood'].matrix_world.copy()
cam = bpy.data.objects.new('r0cam', bpy.data.cameras.new('r0cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02
SHOTS = []
if os.environ.get('LF40_R0_PROBE'):
    # debug: render only the shots of a json list [name, which, loc, tgt, ortho, lens, slide or null, layer or null] into <r0>/probe
    PD = os.path.join(R0, 'probe'); os.makedirs(PD, exist_ok=True)
    for row in json.load(open(os.environ['LF40_R0_PROBE'])):
        nm, which, loc, tgt, orth, lens, sl, lay = row[:8]
        state(which, sl, lay)
        for p_ in PIECES:
            if len(row) > 8 and any(h in p_['name'] for h in row[8]):
                p_['obj'].hide_render = True
        FIG.hide_render = lay == 'int'
        if loc == 'EYE':                  # a cockpit POV: tgt is a view direction from the aircraft's own eye
            loc = A6_EYE if which == 'a6m2' else EYE
            tgt = tuple(np.array(loc) + np.array(tgt))
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.type = 'ORTHO' if orth else 'PERSP'
        if orth:
            cam.data.ortho_scale = orth
        cam.data.lens = lens
        sc.render.filepath = os.path.join(PD, f'{nm}_{which}.png')
        bpy.ops.render.render(write_still=True)
    raise SystemExit(0)


def shot(name, loc, tgt, ortho=None, lens=50, up='Y'):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', up).to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    sc.render.filepath = os.path.join(OUTD, name + '.png')
    bpy.ops.render.render(write_still=True)
    SHOTS.append(name)
    print('[render]', name)


# name, cam, target, ortho, lens, state ('closed' | 'open' = the aircraft's slide | 'open50' = 0.50 m for both)
SH = [
    ('side', (-12.0, -0.85, 0.75), (0, -0.85, 0.75), 4.4, 50, 'closed'),
    ('side_close', (-8.0, -0.80, 0.85), (0, -0.80, 0.85), 2.6, 50, 'closed'),
    ('side_ortho_close', (-8.0, -0.8, 0.95), (0, -0.8, 0.95), 1.9, 50, 'closed'),
    ('front', (0.0, 12.0, 0.80), (0, 0, 0.80), 2.6, 50, 'closed'),
    ('front_high_close', (0.0, 2.2, 1.55), (0, -0.3, 1.0), None, 55, 'closed'),
    ('34front', (-3.4, 3.2, 1.9), (0, -0.75, 0.85), None, 50, 'closed'),
    ('34rear_low', (-3.0, -4.6, 0.55), (0, -1.0, 0.85), None, 50, 'closed'),
    ('rear_high', (0.0, -5.0, 1.9), (0, -1.0, 0.95), None, 60, 'closed'),
    ('junction_close', (-1.55, 0.55, 1.40), (0, -0.45, 0.98), None, 55, 'closed'),
    ('ws_close_r', (1.3, 0.6, 1.25), (0, -0.3, 1.0), None, 55, 'closed'),
    ('seam_close', (-1.05, -0.55, 1.45), (0, -1.01, 1.08), None, 60, 'closed'),
    ('hoopaft_side', (-2.2, -1.35, 1.05), (0, -1.35, 0.95), None, 70, 'closed'),
    ('hoopaft_close', (-0.80, -1.95, 1.42), (0, -1.40, 1.02), None, 60, 'closed'),
    ('hoopaft_34rear_high', (-1.4, -2.6, 1.7), (0, -1.35, 0.95), None, 60, 'closed'),
    ('top', (0.0, -0.9, 9.0), (0, -0.89, 0), 3.2, 50, 'closed'),
    ('top_close', (0.0, -0.8, 4.0), (0, -0.799, 0.9), 2.2, 50, 'closed'),
    ('side_open', (-12.0, -0.85, 0.75), (0, -0.85, 0.75), 4.4, 50, 'open'),
    ('34front_open', (-3.4, 3.2, 1.9), (0, -0.75, 0.85), None, 50, 'open'),
    ('rear_high_open', (0.0, -5.0, 1.9), (0, -1.0, 0.95), None, 60, 'open'),
    ('hoopaft_34rear_high_open', (-1.4, -3.1, 1.7), (0, -1.70, 0.95), None, 60, 'open'),
    ('open_junction', (-1.6, 0.2, 1.4), (0, -0.6, 0.95), None, 55, 'open'),
    ('rear_high_open50', (0.0, -5.0, 1.9), (0, -1.0, 0.95), None, 60, 'open50'),
    # R0 fix-up (review of b916652): the two bows the glass broke through, top-down ortho and 3/4 close from both sides, right side
    ('top_splitbow', (0.0, -1.012, 2.4), (0, -1.011, 1.0), 0.8, 50, 'closed'),
    ('top_rearfront', (0.0, -1.40, 2.4), (0, -1.399, 1.0), 0.8, 50, 'closed'),
    ('l34_splitbow', (-0.9, -0.55, 1.45), (0, -1.012, 1.10), None, 70, 'closed'),
    ('r34_splitbow', (0.9, -0.55, 1.45), (0, -1.012, 1.10), None, 70, 'closed'),
    ('l34_rearfront', (-0.85, -1.95, 1.45), (0, -1.42, 1.05), None, 70, 'closed'),
    ('r34_rearfront', (0.85, -1.95, 1.45), (0, -1.42, 1.05), None, 70, 'closed'),
    ('graze_top_aft', (0.0, 1.6, 1.25), (0, -1.4, 1.10), None, 70, 'closed'),
    ('r_side_close', (8.0, -0.80, 0.95), (0, -0.80, 0.95), 2.2, 50, 'closed'),
    ('r_side_rails', (1.4, -1.2, 0.85), (0, -1.2, 0.85), None, 50, 'closed'),
    ('hoopaft_34rear_high_open50', (-1.4, -3.1, 1.7), (0, -1.85, 0.95), None, 60, 'open50'),
    # R0 fix-up 2 (review of ef797df): the reviewer's open-hood views (wedges / rod), the tail hook, the rear foot of the bow pair,
    # and the bow pair close in orthographic views, both layers and each layer alone (the game never draws them together)
    ('f2_open_rear_axis', (0.0, -3.0, 1.15), (0, -1.5, 1.05), None, 70, 'open'),
    ('f2_open_rear_34', (-0.7, -2.3, 1.45), (0, -1.55, 1.05), None, 55, 'open'),
    ('f2_open_rear_34r', (0.7, -2.3, 1.45), (0, -1.55, 1.05), None, 55, 'open'),
    ('f2_open_railend_close', (-0.75, -2.25, 1.15), (-0.24, -1.56, 0.88), None, 60, 'open'),
    ('f2_open_rear_axis_both', (0.0, -3.0, 1.15), (0, -1.5, 1.05), None, 70, 'open_both'),
    ('f2_open_rear_34_both', (-0.7, -2.3, 1.45), (0, -1.55, 1.05), None, 55, 'open_both'),
    ('f2_tail_below', (-2.5, -6.0, -1.0), (0, -4.5, 0.2), None, 40, 'closed'),
    ('f2_tail_side', (-9.0, -4.0, 0.4), (0, -4.0, 0.4), 5.0, 50, 'closed'),
    ('f2_l_rearfoot', (-0.62, -1.15, 0.98), (-0.25, -1.42, 0.86), None, 50, 'closed'),
    ('f2_pair_side_ortho', (-3.0, -1.40, 0.90), (0, -1.40, 0.90), 0.42, 50, 'closed'),
    ('f2_pair_top_ortho', (0.0, -1.40, 3.0), (0, -1.399, 1.0), 0.42, 50, 'closed'),
    ('f2_pair_34_ortho', (-1.6, -2.7, 2.2), (0, -1.40, 0.98), 0.50, 50, 'closed'),
    ('f2_pair_34_ortho_both', (-1.6, -2.7, 2.2), (0, -1.40, 0.98), 0.50, 50, 'closed_both'),
    ('f2_pair_34_ortho_int', (-1.6, -2.7, 2.2), (0, -1.40, 0.98), 0.50, 50, 'closed_int'),
    ('f2_pair_inside_int', (0.0, -0.95, 0.95), (0, -1.40, 0.92), None, 40, 'closed_int'),
    # R0 fix-up 3 (review of 4b0ff2a): every joint the review named, close, from outside on both sides (the reviewer's cameras at the
    # split bow) and from the cockpit; the A6M2 cameras are lowered by the split-bow height difference (FIX_DZ)
    ('f3_split_fwd_l', (-0.55, -0.80, 0.98), (-0.25, -1.012, 0.92), None, 50, 'closed'),
    ('f3_split_aft_l', (-0.55, -1.25, 0.98), (-0.25, -1.012, 0.92), None, 50, 'closed'),
    ('f3_split_fwd_r', (0.55, -0.80, 0.98), (0.25, -1.012, 0.92), None, 50, 'closed'),
    ('f3_split_aft_r', (0.55, -1.25, 0.98), (0.25, -1.012, 0.92), None, 50, 'closed'),
    ('f3_split_low_l', (-0.62, -1.00, 0.72), (-0.27, -1.012, 0.78), None, 50, 'closed'),
    ('f3_ramp_l', (-0.45, -1.22, 1.02), (-0.235, -1.36, 0.90), None, 50, 'closed'),
    ('f3_ramp_r', (0.45, -1.22, 1.02), (0.235, -1.36, 0.90), None, 50, 'closed'),
    ('f3_ramp_low_l', (-0.55, -1.22, 0.62), (-0.32, -1.36, 0.52), None, 50, 'closed'),
    ('f3_pairfoot_l', (-0.75, -1.25, 0.75), (-0.30, -1.41, 0.60), None, 50, 'closed'),
    ('f3_pairfoot_r', (0.75, -1.25, 0.75), (0.30, -1.41, 0.60), None, 50, 'closed'),
    ('f3_rear4_l', (-0.48, -1.90, 0.60), (-0.28, -1.996, 0.53), None, 50, 'closed'),
    ('f3_rear4_r', (0.48, -1.90, 0.60), (0.28, -1.996, 0.53), None, 50, 'closed'),
    ('f3_rear4_aft_l', (-0.48, -2.12, 0.62), (-0.28, -1.996, 0.53), None, 50, 'closed'),
    ('f3_open_ramp_l', (-0.55, -1.40, 1.05), (-0.235, -1.585, 0.90), None, 50, 'open'),
    ('f3_ck_split_l', (0.0, -0.80, 0.90), (-0.30, -1.076, 0.82), None, 35, 'closed_int'),
    ('f3_ck_split_r', (0.0, -0.80, 0.90), (0.30, -1.076, 0.82), None, 35, 'closed_int'),
    ('f3_ck_ramp_l', (0.0, -1.15, 0.95), (-0.22, -1.37, 0.95), None, 40, 'closed_int'),
    ('f3_ck_rear4_l', (-0.10, -1.85, 0.75), (-0.27, -1.99, 0.63), None, 40, 'closed_int'),
]
POV = [('pov_fwd', (0, 1, -0.05)), ('pov_left', (-1, 0.15, 0.12)), ('pov_right', (1, 0.15, 0.12)), ('pov_up', (0.0, 0.05, 1)),
       ('pov_up_rear', (-0.25, -1, 0.9)), ('pov_rear_low', (-0.4, -1, 0.3)), ('pov_right_rear', (0.8, -1, 0.5)),
       ('f2_pov_side_up', (-1, -0.2, 0.8)), ('f2_pov_rear_left', (-0.7, -1, 0.35)), ('f2_pov_side_up_r', (1, -0.2, 0.8)),
       ('f2_pov_rear_right', (0.7, -1, 0.35))]
POV_F2_OPEN = [('f2_pov_rear_left_open', (-0.7, -1, 0.35)), ('f2_pov_side_up_open', (-1, -0.2, 0.8))]
POV_F2_BOTH = [('f2_pov_side_up_both', (-1, -0.2, 0.8)), ('f2_pov_rear_left_both', (-0.7, -1, 0.35))]
# the fix-up close-ups aim at the same bow on both aircraft: the A6M2 camera is lowered by the height difference of the split bow tops
_pb = [p['obj'] for p in PIECES if p['name'] == 'canopy_hood_3_bow']
FIX_DZ = round(bow_top(_pb) - A6_HOOD_BOW_TOP, 4) if _pb else 0.0
info['fix_shots_a6m2_cam_dz'] = FIX_DZ
FIXSHOTS = {'top_splitbow', 'top_rearfront', 'l34_splitbow', 'r34_splitbow', 'l34_rearfront', 'r34_rearfront', 'graze_top_aft',
            'r_side_close', 'r_side_rails'} | {f3[0] for f3 in SH if f3[0].startswith('f3_') and not any(k in f3[0] for k in ('rear4', 'pairfoot', 'low'))}
# R0 fix-up 2: every sheet draws what the game draws. Aircraft.SetCockpitRenderers (decomp Aircraft.cs:1443-1452, called by
# CameraCockpitState.cs:68 / :113) enables the cockpit renderers and disables the exterior ones together, and the A6M2 build puts the
# exterior canopy in exteriorRenderers and ckcanopy_* in cockpitRenderers (A6M2Build.cs:2055-2059). So the outside views show the
# exterior layer only and the cockpit POVs the cockpit-view layer only (attempts 2-3 drew both: the cockpit-view layer, which is not
# nested inside the exterior one even on the A6M2, showed through it). Shots ending in _both draw both, for comparison with ef797df.
GAME_LAYERS = NEW
for which in ('a6m2', 'lf40'):
    for nm, loc, tgt, orth, lens, st in SH:
        if ONLY == 'fixshots' and nm not in FIXSHOTS:
            continue
        if which == 'a6m2' and nm in FIXSHOTS and not nm.startswith('top_'):
            loc = (loc[0], loc[1], loc[2] - FIX_DZ); tgt = (tgt[0], tgt[1], tgt[2] - FIX_DZ)
        if ONLY == 'fix2' and not nm.startswith('f2_'):
            continue
        if ONLY == 'fix3' and not nm.startswith('f3_'):
            continue
        sl = None if st.startswith('closed') else (0.50 if st.startswith('open50') else (A6_SLIDE if which == 'a6m2' else SLIDE))
        lay = st.split('_')[1] if '_' in st else ('ext' if GAME_LAYERS else None)
        state(which, sl, None if lay == 'both' else lay)
        if nm.startswith('f3_ck'):
            FIG.hide_render = True            # the pilot's own shoulder hid the cockpit-view split bow
        shot(f'{nm}_{which}', loc, tgt, orth, lens)
    state(which, None)
    if ONLY in ('fixshots', 'fix3'):
        continue
    e = A6_EYE if which == 'a6m2' else EYE
    for nm, d in POV:
        if ONLY == 'fix2' and not nm.startswith('f2_'):
            continue
        state(which, None, 'int' if GAME_LAYERS else None)
        FIG.hide_render = True
        shot(f'{nm}_{which}', e, tuple(np.array(e) + np.array(d)), None, 22)
    # R0 fix-up 2: the reviewer's POV directions with the hood open (cockpit layer, as the game draws it) and with both layers drawn
    for nm, d in POV_F2_OPEN:
        state(which, A6_SLIDE if which == 'a6m2' else SLIDE, 'int' if GAME_LAYERS else None)
        FIG.hide_render = True
        shot(f'{nm}_{which}', e, tuple(np.array(e) + np.array(d)), None, 22)
    for nm, d in POV_F2_BOTH:
        state(which, None, None)
        FIG.hide_render = True
        shot(f'{nm}_{which}', e, tuple(np.array(e) + np.array(d)), None, 22)
    state(which, None)
    FIG.hide_render = False

if ONLY not in ('canopy', 'fixshots', 'fix2', 'fix3'):
    # -------------------------------------------------------------- stores: MEASUREMENT PROXIES at the moved hangs, flaps 60, gear down
    state('lf40', None)
    for L in ('L', 'R'):
        o = O[f'flap_{L}']
        ha = Vector(json.loads(o['b25_info'])['hinge_axis'])
        piv = o.matrix_world.translation.copy()
        best = None
        for sgn in (1, -1):
            Rm = Matrix.Translation(piv) @ Quaternion(ha, math.radians(60 * sgn)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
            zmin = min((Rm @ o.matrix_world @ v.co).z for v in o.data.vertices)
            if best is None or zmin < best[0]:
                best = (zmin, Rm)                     # flap DOWN = the sense that lowers the trailing edge
        o.matrix_world = best[1] @ o.matrix_world
    info['flaps_deg'] = 60

    def store_obj(key, hp, mirror=False):
        P = np.asarray(G['store_' + key], float).copy()
        T = np.asarray(G['store_' + key + '_tris'])
        if mirror:
            P[:, 0] = -P[:, 0]
            T = T[:, ::-1]
        return add_mesh(f'r0s_{key}_{"L" if mirror else "R"}', P + np.array(hp), T, M_STORE)

    cr = N['centre_relocation']['result']; ir = N['inner_relocation']['result']; oh = N['outer_hardpoint']
    HP = dict(centre=cr['hp'], inner=ir['hp'], outer=[oh['x'], oh['y'], oh['z']])
    info['store_hangs'] = HP
    gp = N['ground']['line']
    gv = [(x, y, gp[0] + gp[1] * y) for x, y in ((-4, -7.5), (-4, 3.5), (4, 3.5), (4, -7.5))]
    gv += [(x, y, z - 0.12) for x, y, z in gv]
    ground = add_mesh('r0_ground', gv, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], M_GROUND)
    ground.hide_render = True
    LOADS = {'A': dict(centre='nuclearBomb1_external', inner='AAM3_double', outer='AAM3_single'),
             'B': dict(centre='bomb_250_glide_single', inner='AGM1_triple', outer='AAM3_single')}
    for lt, ld in LOADS.items():
        made = []
        for st_, key in ld.items():
            hp = HP[st_]
            if st_ == 'centre':
                made.append(store_obj(key, hp))
            else:
                made.append(store_obj(key, hp)); made.append(store_obj(key, (-hp[0], hp[1], hp[2]), mirror=True))
        shot(f'stores_{lt}_front', (0.0, 12.0, -0.55), (0, 0, -0.55), None, 50)
        shot(f'stores_{lt}_34front_below', (6.5, 7.5, -2.6), (0, -0.2, -0.6), None, 35)
        shot(f'stores_{lt}_rear_below_flaps', (4.5, -6.5, -2.4), (1.5, -0.6, -0.55), None, 35)
        ground.hide_render = False
        shot(f'stores_{lt}_ground_3pt_side', (-12.0, -1.6, -1.3), (0, -1.6, -1.3), 5.0, 50)
        ground.hide_render = True
        for o in made:
            bpy.data.objects.remove(o)
info['shots'] = SHOTS
json.dump(info, open(os.path.join(R0, 'render.json'), 'w'), indent=1, default=float)
print('[render] ->', os.path.join(R0, 'render.json'), len(SHOTS), 'images')
