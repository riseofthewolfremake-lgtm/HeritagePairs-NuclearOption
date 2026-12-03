"""LF-40 round 0 (offline): the stock ejection seat + stock pilot figure under the A6M2 r8o canopy, on the real meshes.

  blender --background assets/model_a6m2/a6m2.blend --python blender/lf40/measure_seat_lf40.py -- <r0 dir>

Reads <r0 dir>/stock_geom.npz + stock_facts.json (tools/lf40_r0_stock_facts.py: the posed COIN figure and the stock seat relative to
the helmetCamPoint, the FS-12 / FS-20 benchmark cockpits). The A6M2 blend is only read, never saved (run_lf40_r0.py checks its hash).

Measures (design 3.6 / 4 / 0.1 #7):
  1. signed clearance of the figure's head and of the seat headbox to the canopy (canopy_hood / canopy_rear / canopy_windscreen +
     the cockpit-view copies, glass and frames): nearest distance, negative = the point is outside the glazing (through it);
  2. for a grid of eye positions and rise profiles the minimum apex rise (lf40_r0_math.raise_points: the glazing above its foot line is
     scaled up so the apex rises dz * w(y); the foot line on the body stays) that gives >= 15 mm to head and seat;
  3. the over-nose view angle from each eye (lower eye = worse view), against the A6M2 eye;
  4. the ejection path (rail = stock nozzle.up, 1.5 m): which object every seat / head vertex meets first; every hit on a fixed piece
     must be on the hood, so the hood's aft edge has to reach past the aftmost fixed-glazing hit (hood extension);
  5. the FS-12 / FS-20 stock benchmark: the same clearance of the stock figure / seat to their own canopy glass + frame.
Writes <r0 dir>/seat.json (with the canopy foot / apex station tables the render script reuses).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_r0_math as M  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
R0 = os.path.abspath(argv[0]) if argv else r'C:\Users\User\nuclearoption-ref\study\lf40\r0'
G = np.load(os.path.join(R0, 'stock_geom.npz'))
FACTS = json.load(open(os.path.join(R0, 'stock_facts.json')))
O = bpy.data.objects
NEED = 0.015                       # design 0.1 #7: >= 15 mm head / headbox clearance
ZMIN = 0.60                        # only points above the cockpit sill can meet the glazing
A6M2_EYE = tuple(O['cockpit_eye'].matrix_world.translation)
RAIL = np.array(FACTS['ejection']['rail_dir_blender'], float)
RAIL_LEN = FACTS['ejection']['rail_len']

CANOPY = ['canopy_hood', 'canopy_rear', 'canopy_windscreen', 'ckcanopy_fixed', 'ckcanopy_hood']
HOOD = {'canopy_hood', 'ckcanopy_hood'}


def mesh_world(o):
    Mw = o.matrix_world
    V = np.array([tuple(Mw @ v.co) for v in o.data.vertices])
    F = [tuple(p.vertices) for p in o.data.polygons]
    mats = [o.data.materials[p.material_index].name if o.data.materials else '' for p in o.data.polygons]
    return V, F, mats


CAN = {n: mesh_world(O[n]) for n in CANOPY}
FUS_V, FUS_F, _ = mesh_world(O['fus_center'])
FUS_BVH = BVHTree.FromPolygons([Vector(v) for v in FUS_V], FUS_F)

# ---- canopy foot line and apex line, from the real glass faces, per 25 mm station. The foot (the base of the lift law) is the
# highest of: the body skin under the glazing, the exterior glass foot, the cockpit-view (ckcanopy_*) glass foot. Everything below
# it (the exterior sill frame AND the taller interior sill band of ckcanopy_fixed) keeps its A6M2 height and width: attempt 2,
# review point "the lift law stretched the ckcanopy_fixed sill band into a tall opaque band".
def glass_pts(names):
    out = []
    for n in names:
        V, F, mats = CAN[n]
        idx = sorted({i for f, m in zip(F, mats) if m == 'glass' for i in f})
        out.append(V[idx])
    return np.vstack(out)


gl = glass_pts(('canopy_hood', 'canopy_rear', 'canopy_windscreen'))
ckgl = glass_pts(('ckcanopy_fixed', 'ckcanopy_hood'))


def glass_bvh(names):
    Vs, Fs, off = [], [], 0
    for n in names:
        V, F, mats = CAN[n]
        Vs.append(V); Fs += [tuple(i + off for i in f) for f, m in zip(F, mats) if m == 'glass']; off += len(V)
    return BVHTree.FromPolygons([Vector(v) for v in np.vstack(Vs)], Fs)


GL_BVH = glass_bvh(('canopy_hood', 'canopy_rear', 'canopy_windscreen'))
GL_HOOD = glass_bvh(('canopy_hood',))
GL_REAR = glass_bvh(('canopy_rear',))


def ray_apex(bvh, y):
    """the glass top on the centreline at station y (downward ray at x 0): attempt 3. Attempt 2 took the highest glass VERTEX within
    +-12.5 mm, which at sparse windscreen stations caught only low side-pane vertices (apex 0.586 at y -0.249)."""
    h = bvh.ray_cast(Vector((0.0, y, 3.0)), Vector((0, 0, -1)), 5.0)
    return None if h[0] is None else float(h[0].z)


ys = np.arange(gl[:, 1].max(), gl[:, 1].min(), -0.025)
base_z, apex_z, ys_ok, glass_foot, ck_feet = [], [], [], [], []
for y in ys:
    s = gl[np.abs(gl[:, 1] - y) < 0.0125]
    if len(s) < 4:
        continue
    # visible foot of the glazing = the body skin just outboard of the widest glass point (downward ray onto fus_center)
    xs = float(np.abs(s[:, 0]).max())
    h = FUS_BVH.ray_cast(Vector((xs + 0.03, y, 2.0)), Vector((0, 0, -1)), 3.0)
    zb = h[0].z if h[0] is not None else float(s[:, 2].min())
    sk = ckgl[np.abs(ckgl[:, 1] - y) < 0.0125]
    ck_foot = float(sk[:, 2].min()) if len(sk) else float('nan')
    az = ray_apex(GL_BVH, y)
    if az is None:
        continue
    ys_ok.append(y); base_z.append(max(zb, float(s[:, 2].min()))); ck_feet.append(ck_foot); apex_z.append(az); glass_foot.append(float(s[:, 2].min()))
# stations where a cockpit-view bow hides the glass have no ck foot: interpolate between neighbours (else the band under a bow would
# be lifted and the sill shows a hump there), then hold the foot at the max over +-2 stations (the band never thins at a bow)
ck = np.array(ck_feet)
ok = ~np.isnan(ck)
ck = np.interp(np.arange(len(ck)), np.flatnonzero(ok), ck[ok]) if ok.any() else np.full(len(ck), -9.0)
base_z = list(np.maximum(np.array(base_z), ck))
RAW_FOOT = list(base_z)
base_z, FOOT_OUTLIERS = M.clean_foot(base_z, apex_z)      # attempt 3: outliers out, then max / mean smoothed (never below the raw foot)
base_z = list(base_z)
BASE = (np.array(ys_ok), np.array(base_z))
APEX = (np.array(ys_ok), np.array(apex_z))
MODE = {'mode': 'scale'}


def canopy_bvh(dz, prof, names=CANOPY):
    out = {}
    for n in names:
        V, F, _ = CAN[n]
        Vd = M.raise_points(V, dz, prof, BASE, APEX, MODE['mode'], band=M.LIFT_BAND) if dz else V
        out[n] = BVHTree.FromPolygons([Vector(v) for v in Vd], F)
    return out


def union_bvh(dz, prof):
    Vs, Fs, off = [], [], 0
    for n in CANOPY:
        V, F, _ = CAN[n]
        Vd = M.raise_points(V, dz, prof, BASE, APEX, MODE['mode'], band=M.LIFT_BAND) if dz else V
        Vs.append(Vd); Fs += [tuple(i + off for i in f) for f in F]; off += len(V)
    return BVHTree.FromPolygons([Vector(v) for v in np.vstack(Vs)], Fs)


def signed_clear(pts, bvh):
    """min signed clearance of pts (N,3) to the canopy: + inside (an upward ray meets canopy or fuselage), - outside."""
    worst, at = 9.0, None
    up = Vector((0, 0, 1))
    for p in pts:
        if p[2] < ZMIN:
            continue
        v = Vector(p)
        loc, nrm, i, d = bvh.find_nearest(v)
        if loc is None:
            continue
        inside = bvh.ray_cast(v, up, 3.0)[0] is not None or FUS_BVH.ray_cast(v, up, 3.0)[0] is not None
        s = d if inside else -d
        if s < worst:
            worst, at = s, tuple(round(c, 3) for c in p)
    return worst, at


def placed(eye, key='fig'):
    return np.asarray(G[key], float) + np.asarray(eye, float)


def head_pts(eye):
    """the figure above the shoulders (helmet + neck): the part that can reach the glazing."""
    P = placed(eye, 'fig')
    return P[P[:, 2] > eye[2] - 0.20]


def seat_pts(eye):
    return placed(eye, 'seat')


def clear_both(eye, dz, prof):
    b = union_bvh(dz, prof)
    h, ha = signed_clear(head_pts(eye), b)
    s, sa = signed_clear(seat_pts(eye), b)
    return h, s, ha, sa


def overnose_deg(eye, coaming_z=None):
    """line of sight grazing the nose on the centreline: degrees BELOW the horizon (more = better view over the nose).
    Uses fus_engine + fus_center (+ prop hub) vertices ahead of the eye within |x| <= 0.06; coaming_z adds the planned LF-40
    coaming top (design 4: lowered to ~0.65) over y -0.28..0."""
    best = -90.0
    pts = []
    for n in ('fus_engine', 'fus_center', 'prop_hub'):
        V, _, _ = mesh_world(O[n])
        pts.append(V[(np.abs(V[:, 0]) <= 0.06) & (V[:, 1] > eye[1] + 0.35)])
    if coaming_z is not None:
        pts.append(np.array([[0, y, coaming_z] for y in np.linspace(-0.28, 0.0, 15)]))
    P = np.vstack(pts)
    ang = np.degrees(np.arctan2(P[:, 2] - eye[2], P[:, 1] - eye[1]))
    return round(float(-ang.max()), 2)


def ejection(eye, dz, prof, extra_hood_aft=None):
    """rays from every seat + head vertex along the rail for 1.5 m; first hit per ray by object, per source group:
    'head' (figure above the shoulders), 'headbox' (seat above eye - 0.20), 'seat_low' (the rest of the seat: pan, sides, handles).
    extra_hood_aft: y of the extended hood's aft edge (fixed-glazing hits forward of it count as hood hits)."""
    trees = canopy_bvh(dz, prof)
    trees['fus_center'] = FUS_BVH
    d = Vector(tuple(RAIL / np.linalg.norm(RAIL)))
    S = seat_pts(eye)
    groups = {'head': head_pts(eye), 'headbox': S[S[:, 2] > eye[2] - 0.20], 'seat_low': S[S[:, 2] <= eye[2] - 0.20]}
    out, fixed_y, n = {}, [], 0
    for g, pts in groups.items():
        hits = {}
        for p in pts:
            n += 1
            v = Vector(p)
            best = None
            for nm, t in trees.items():
                h = t.ray_cast(v, d, RAIL_LEN)
                if h[0] is not None and (best is None or h[3] < best[1]):
                    best = (nm, h[3], h[0])
            if best is None:
                continue
            nm = best[0]
            if nm in HOOD or (extra_hood_aft is not None and nm in ('canopy_rear', 'ckcanopy_fixed') and best[2].y >= extra_hood_aft):
                key = 'hood'
            else:
                key = nm
                if nm in ('canopy_rear', 'ckcanopy_fixed') and g != 'seat_low':
                    fixed_y.append(best[2].y)
            hits[key] = hits.get(key, 0) + 1
        out[g] = dict(points=len(pts), first_hits=hits)
    return out, (round(min(fixed_y), 3) if fixed_y else None), n


def benchmark(prefix):
    """stock figure / seat vs the stock aircraft's own canopy glass + frame (interior meshes)."""
    if prefix + '_fig' not in G:
        return None
    Vs, Fs, off = [], [], 0
    k = 0
    while f'{prefix}_glass{k}' in G:
        V = np.asarray(G[f'{prefix}_glass{k}'], float); T = np.asarray(G[f'{prefix}_glass{k}_tris'])
        Vs.append(V); Fs += [tuple(int(i) + off for i in t) for t in T]; off += len(V); k += 1
    b = BVHTree.FromPolygons([Vector(v) for v in np.vstack(Vs)], Fs)
    out = {}
    for key, P in (('head', np.asarray(G[prefix + '_fig'], float)), ('seat', np.asarray(G[prefix + '_seat'], float))):
        P = P[P[:, 2] > -0.20] if key == 'head' else P
        dmin = min(b.find_nearest(Vector(p))[3] for p in P if p[2] > -0.25)
        out[key + '_min_dist_mm'] = round(dmin * 1000, 1)
    return out


res = dict(a6m2_eye=[round(c, 3) for c in A6M2_EYE], need_mm=NEED * 1000, zmin=ZMIN,
           figure=FACTS['figure'], rail=FACTS['ejection'])
res['stations'] = dict(y=[round(float(v), 4) for v in ys_ok], base=[round(float(v), 4) for v in base_z], apex=[round(float(v), 4) for v in apex_z])
res['canopy_lines'] = dict(stations=len(ys_ok), apex_max=round(float(max(apex_z)), 3),
                           apex_at=[[round(float(y), 3), round(float(z), 3)] for y, z in zip(ys_ok[::6], apex_z[::6])],
                           base_at=[[round(float(y), 3), round(float(z), 3)] for y, z in zip(ys_ok[::6], base_z[::6])])

# 1. as is: A6M2 eye and the design's eye, no rise
asis = {}
for tag, eye in (('a6m2_eye', A6M2_EYE), ('design_eye', (0.0, -0.85, 0.74))):
    h, s, ha, sa = clear_both(eye, 0.0, (0, 0, 0, 0))
    asis[tag] = dict(eye=[round(c, 3) for c in eye], head_mm=round(h * 1000, 1), head_at=ha, seat_mm=round(s * 1000, 1), seat_at=sa)
res['no_rise'] = asis
print('[seat] no rise', asis)

# 2. minimum rise over eyes, profiles and the two raise modes
PROFILES = {   # (front 0, front 1, rear 1, rear 0[, shape]): ramp in from front 0, full from front 1 to rear 1, faired out by rear 0
    'P1 from the hood front frame -0.264, full -0.55..-1.25, out by -1.95': (-0.264, -0.55, -1.25, -1.95),
    'P2 from -0.40, full -0.70..-1.25, out by -1.95': (-0.40, -0.70, -1.25, -1.95),
    'P3 from -0.55, full -0.85..-1.30, out by -1.95': (-0.55, -0.85, -1.30, -1.95),
    # attempt 2 (review: "the steepest ramp was picked"): long C1 trapezoid-slope ramps, full only where the headbox needs it (-1.12)
    'P4 trap from the hood front frame -0.264, full -1.12..-1.25, out by -1.98': (-0.264, -1.12, -1.25, -1.98, 'trap'),
    'P5 trap from mid windscreen 0.00, full -1.12..-1.25, out by -1.98': (0.00, -1.12, -1.25, -1.98, 'trap'),
    'P6 trap from the windscreen foot +0.20, full -1.12..-1.25, out by -1.98': (0.20, -1.12, -1.25, -1.98, 'trap'),
    # attempt 3 (review: "bubble on a box" from the front, open hood 2.4 x the A6M2's open end): one LEVEL top (the A6M2 crown at
    # -0.65 is not lifted by the full rise), the ramp mostly inside the windscreen, the fair-out starting right after the headbox limit
    'L1 level from the windscreen foot +0.20, level -0.45..-1.15, out by -1.98': (0.20, -0.45, -1.15, -1.98, 'level', -1.12),
    'L2 level from the windscreen foot +0.20, level -0.55..-1.15, out by -1.98': (0.20, -0.55, -1.15, -1.98, 'level', -1.12),
    'L3 level from the windscreen foot +0.20, level -0.45..-1.12, out by -1.98': (0.20, -0.45, -1.12, -1.98, 'level', -1.12),
    'L4 level from the windscreen foot +0.20, level -0.35..-1.12, out by -1.98': (0.20, -0.35, -1.12, -1.98, 'level', -1.12),
}
WS_TOP_Y = -0.27                   # the windscreen top / hood front frame (canopy_hood front edge -0.245, windscreen aft edge -0.285)
SLOPE_MAX = 10.0                   # attempt 2 review: no hump. The slope a profile ADDS to the A6M2 top line <= 10 deg going aft, and the
SLOPE_MAX_ABS = 13.0               # raised line's own rise <= 13 deg (10 deg absolute is not reachable at 0.163 m from a fixed windscreen
                                   # foot: the A6M2 line already rises 3.9 deg behind the windscreen top; see design 3.6 / 20)
SLOPE_SPAN = (-0.30, -1.95)        # top line checked from just behind the windscreen top to the end of the rear glazing
EYES = [(0.0, ey, ez) for ey in (-0.75, -0.80, -0.85, -0.90) for ez in (0.71, 0.74, 0.77)]
grid = []
for mode in ('scale', 'lift'):
    MODE['mode'] = mode
    for pname, prof in PROFILES.items():
        for eye in EYES:
            if pname[:2] != 'P2' and abs(eye[1] + 0.85) > 1e-6:
                continue
            if mode == 'scale' and len(PROFILES[pname]) > 4:
                continue                                  # the attempt-2 trap ramps are compared in the lift law only                                  # profiles compared at the design eye y; the eye sweep uses P2
            def f(dz, eye=eye, prof=prof):
                h, s, _, _ = clear_both(eye, dz, prof)
                return min(h, s)
            dz = M.min_rise(f, NEED, 0.0, 0.45 if mode == 'scale' else 0.30, 0.002)      # attempt 2: with the sill held, scaling needs > 0.30
            row = dict(mode=mode, profile=pname, eye=list(eye), rise_m=None if dz is None else round(dz, 3))
            if dz is not None:
                h, s, ha, sa = clear_both(eye, dz, prof)
                row.update(head_mm=round(h * 1000, 1), seat_mm=round(s * 1000, 1), limiting='seat' if s < h else 'head', at=sa if s < h else ha)
            grid.append(row)
            print('[seat]', row)
res['rise_grid'] = grid

# 3. over-nose view
res['overnose_deg_below_horizon'] = {'a6m2_eye (A6M2 coaming)': overnose_deg(A6M2_EYE)}
for eye in EYES:
    res['overnose_deg_below_horizon'][f'eye y {eye[1]:+.2f} z {eye[2]:.2f} (LF-40 coaming 0.65)'] = overnose_deg(eye, 0.65)

# pick: the over-nose view must stay >= the A6M2's minus 2 deg; then the smallest rise; ties -> the profile starting furthest aft
on = res['overnose_deg_below_horizon']
ok_view = lambda e: on[f'eye y {e[1]:+.2f} z {e[2]:.2f} (LF-40 coaming 0.65)'] >= on['a6m2_eye (A6M2 coaming)'] - 2.0
# the posed figure's hands reach HAND_REACH ahead of the eye (above the panel-bottom level); the LF-40 panel face is at y -0.30
# (design 4): hands >= 30 mm behind it
FIG = np.asarray(G['fig'], float)
HAND_REACH = float(FIG[FIG[:, 2] > -0.59][:, 1].max())
PANEL_FACE_Y = -0.30
ok_hands = lambda e: e[1] + HAND_REACH <= PANEL_FACE_Y - 0.03
res['hand_reach_ahead_of_eye'] = round(HAND_REACH, 3)
# top-line slope of every row (the hump check) and the A6M2's own top line over the same span
YS, AZ = APEX
res['top_line'] = dict(span=list(SLOPE_SPAN), chord_m=0.10, max_deg=SLOPE_MAX,
                       max_abs_deg=SLOPE_MAX_ABS,
                       a6m2=dict(zip(('rise_deg', 'rise_y', 'fall_deg', 'fall_y', 'added_deg'), M.top_line_slopes(YS, AZ, 0.0, (0, 0, 0, 0), *SLOPE_SPAN))))
# attempt 3: the hood aft edge sits on an A6M2 rear bow (one hood aft bow, no new frame beside an old one); the hood extension is the
# rear glazing scaled out to the hood shell at the A6M2 split (no glass step, and the open hood passes outside the fixed glazing)
def bows_of(name):
    V, F, mats = CAN[name]
    par = list(range(len(V)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for f, m in zip(F, mats):
        if m != 'glass':
            for v in f[1:]:
                a, b = find(f[0]), find(v)
                if a != b:
                    par[a] = b
    comp = {}
    for f, m in zip(F, mats):
        if m != 'glass':
            comp.setdefault(find(f[0]), set()).update(f)
    out = []
    for idx in comp.values():
        P = V[list(idx)]
        if np.ptp(P[:, 1]) < 0.06 and np.ptp(P[:, 2]) > 0.15:
            out.append((round(float(P[:, 1].min()), 4), round(float(P[:, 1].max()), 4), round(float(P[:, 2].max()), 4)))
    return sorted(out, reverse=True)


REAR_BOWS = bows_of('canopy_rear')
SPLIT_Y = float(CAN['canopy_hood'][0][:, 1].min()) + 0.020          # the A6M2 hood / rear split bow centre (-1.012)
JUNCTION_K = (ray_apex(GL_HOOD, SPLIT_Y + 0.004) - float(M.interp_desc(np.array([SPLIT_Y]), *BASE)[0])) / \
             (ray_apex(GL_REAR, SPLIT_Y - 0.004) - float(M.interp_desc(np.array([SPLIT_Y]), *BASE)[0]))
REAR_AP = [ray_apex(GL_REAR, y) for y in ys_ok]
RY = np.array([y for y, a in zip(ys_ok, REAR_AP) if a is not None]); RA = np.array([a for a in REAR_AP if a is not None])
OPEN_GAP_MARGIN = 0.015          # agreed limit: the A6M2's own open end (same measure, slide 0.50) + 15 mm
A6M2_SLIDE = 0.50


def top_fn(dz, prof, rear_only=False, hood_ext=False):
    """raised top line at y (callable): the exterior glass apex (or the rear glazing alone), + the rise; hood_ext: the rear glazing
    scaled out by JUNCTION_K x M.flare(y) above the foot (the attempt-3 hood extension)."""
    def f(y):
        y = np.array([y], float)
        a = M.interp_desc(y, RY, RA) if (rear_only or hood_ext) else M.interp_desc(y, *APEX)
        if hood_ext:
            b = M.interp_desc(y, *BASE)
            a = b + (a - b) * JUNCTION_K * M.flare(y, SPLIT_Y, Y_AFT0)
        return float(a[0] + M.rise_amounts(y, dz, prof, APEX)[0])
    return f


A6M2_GAP = M.open_gap(top_fn(0.0, (0, 0, 0, 0)), top_fn(0.0, (0, 0, 0, 0), rear_only=True), SPLIT_Y, A6M2_SLIDE)
OPEN_GAP_LIMIT = round(A6M2_GAP + OPEN_GAP_MARGIN, 3)
FRONT_MARGIN = 0.015             # front view: the hood top may stand above the windscreen top by the A6M2's own step + 15 mm


def front_step(dz, prof):
    """front view (review point 6): highest raised top over the hood (y -0.30..-1.40) minus the raised windscreen top (y -0.27)."""
    yy = np.arange(-0.30, -1.401, -0.025)
    tops = M.interp_desc(yy, *APEX) + M.rise_amounts(yy, dz, prof, APEX)
    ws = top_fn(dz, prof)(WS_TOP_Y)
    return float(tops.max() - ws)


A6M2_FRONT = front_step(0.0, (0, 0, 0, 0))
WS_FOOT_Y = 0.20


def ws_pane_deg(dz, prof):
    """the windscreen front pane's slope on the centreline, from its foot (y +0.20) to its top (y -0.27)."""
    z0 = top_fn(dz, prof)(WS_FOOT_Y - 0.001)
    z1 = top_fn(dz, prof)(WS_TOP_Y)
    return round(math.degrees(math.atan2(z1 - z0, WS_FOOT_Y - WS_TOP_Y)), 1)


for r in grid:
    if r['rise_m'] is not None:
        prof_ = PROFILES[r['profile']]
        sl = M.top_line_slopes(YS, AZ, r['rise_m'], prof_, *SLOPE_SPAN)
        r.update(top_rise_deg=sl[0], top_rise_y=sl[1], top_fall_deg=sl[2], top_fall_y=sl[3], top_added_deg=sl[4],
                 windscreen_top_raise_mm=round(float(M.rise_amounts(np.array([WS_TOP_Y]), r['rise_m'], prof_, APEX)[0]) * 1000, 1),
                 front_step_mm=round(front_step(r['rise_m'], prof_) * 1000, 1), ws_pane_deg=ws_pane_deg(r['rise_m'], prof_))
cand = [r for r in grid if r['rise_m'] is not None and r['mode'] == 'lift' and ok_view(r['eye']) and ok_hands(r['eye'])]
rmin = min(r['rise_m'] for r in cand) if cand else None
# smallest rise (within 2 mm), then the gentlest top line, then the higher eye. Attempt 1 broke ties by "the profile starting
# furthest aft", which picked the steepest ramp (a hump behind the windscreen): rejected in review.
RISE_TOL = 0.005                 # attempt 3: +5 mm (was 2): a level profile quotes its rise at y -1.12 and lifts the A6M2 crown less
cand = [r for r in cand if r['rise_m'] <= rmin + RISE_TOL]
HOOD_BOW = None                  # set after the ejection run; the open gap uses the hood aft bow centre


def slide_of(r, y_aft):
    prof_ = PROFILES[r['profile']]
    g = lambda sl: M.open_gap(top_fn(r['rise_m'], prof_, hood_ext=True), top_fn(r['rise_m'], prof_, rear_only=True), y_aft, sl)
    s_ = M.pick_slide(g, OPEN_GAP_LIMIT)
    return s_, round(g(s_ if s_ else 0.20), 4), round(g(0.50), 4)


# the hood aft bow: the A6M2 rear bow at the hood extension (attempt 2's -1.354; re-checked after the ejection run below)
Y_AFT0 = next(0.5 * (b[0] + b[1]) for b in REAR_BOWS if b[0] <= -1.354)
for r in grid:
    if r['rise_m'] is not None and r['mode'] == 'lift':
        s_, g_, g50 = slide_of(r, Y_AFT0)
        r.update(open_slide_m=s_, open_gap_m=g_, open_gap_at_050_m=g50)
violations = lambda r: ((r['top_added_deg'] > SLOPE_MAX) + (r['top_rise_deg'] > SLOPE_MAX_ABS)
                        + (r['front_step_mm'] > (A6M2_FRONT + FRONT_MARGIN) * 1000) + (r['open_slide_m'] is None))
# attempt 3: slope rules, front step, a slide within the open-gap limit; then the LONGEST slide, then the gentlest rise, higher eye
cand.sort(key=lambda r: (violations(r), -(r['open_slide_m'] or 0), r['top_rise_deg'], -r['eye'][2]))
pick = cand[0] if cand else None
res['pick_rule'] = ('lift mode (foot = the highest of body skin, exterior and cockpit-view glass foot, outliers removed and smoothed: '
                    'the sill bands keep their A6M2 height); over-nose view >= A6M2 - 2 deg; figure hands >= 30 mm behind the panel face '
                    'y -0.30; smallest rise (+5 mm); then the rules: raised top line going aft over a 0.10 m chord, y -0.30..-1.95, '
                    f'added to the A6M2 line <= {SLOPE_MAX} deg and own rise <= {SLOPE_MAX_ABS} deg; front view: hood top above the windscreen '
                    f'top <= the A6M2 step + {FRONT_MARGIN * 1000:.0f} mm; open hood: a slide whose aft-arch gap over the rear glazing <= the '
                    f'A6M2 gap + {OPEN_GAP_MARGIN * 1000:.0f} mm; then the longest such slide, then the gentlest top line, then the higher eye')
res['stations_raw_foot'] = [round(float(v), 4) for v in RAW_FOOT]
res['foot_outliers'] = FOOT_OUTLIERS
res['front'] = dict(a6m2_step_mm=round(A6M2_FRONT * 1000, 1), limit_mm=round((A6M2_FRONT + FRONT_MARGIN) * 1000, 1),
                    a6m2_ws_pane_deg=ws_pane_deg(0.0, (0, 0, 0, 0)))
res['open'] = dict(a6m2_gap_m=round(A6M2_GAP, 4), limit_m=OPEN_GAP_LIMIT, a6m2_slide_m=A6M2_SLIDE, junction_k=round(JUNCTION_K, 4),
                   split_y=round(SPLIT_Y, 4), rear_bows=REAR_BOWS, hood_aft_bow_centre_y=round(Y_AFT0, 4))
res['pick'] = pick
res['profiles'] = {k: list(v) for k, v in PROFILES.items()}
res['ws_top_y'] = WS_TOP_Y
print('[seat] pick', pick)
if pick:
    MODE['mode'] = pick['mode']
    prof = PROFILES[pick['profile']]
    eye = tuple(pick['eye'])
    dz = pick['rise_m']
    ej0, aft0, n = ejection(eye, dz, prof)
    ext = None if aft0 is None else round(aft0 - 0.03, 3)
    ej1, _, _ = ejection(eye, dz, prof, extra_hood_aft=ext)
    fixed_up = sum(v for g in ('head', 'headbox') for k, v in ej1[g]['first_hits'].items() if k != 'hood')
    res['ejection'] = dict(rays=n, a6m2_hood=ej0, aftmost_fixed_glazing_hit_y=aft0, hood_aft_edge_needed_y=ext,
                           a6m2_hood_aft_edge_y=round(float(CAN['canopy_hood'][0][:, 1].min()), 3),
                           extended_hood=ej1, head_and_headbox_fixed_hits_after_extension=fixed_up,
                           note='the seat rides 1.5 m along nozzle.up (13 deg forward of vertical); seat_low = seat pan / sides / '
                                'handles, which pass the cockpit rim (fus_center) and the coaming / windscreen frame in every stock '
                                'fighter too; the check that matters is head + headbox')
    # attempt 3: the hood aft edge is the aft face of the first A6M2 rear bow at or aft of the needed edge (that bow becomes the
    # hood's aft bow; the hood glass is cut inside it), so the hood reaches past every head / headbox hit on the rear glazing
    hb = next((b for b in REAR_BOWS if b[0] <= ext), None) if ext is not None else None
    res['ejection']['hood_aft_bow'] = dict(y0=hb[0], y1=hb[1], centre=round(0.5 * (hb[0] + hb[1]), 4), aft_face=hb[0],
                                           reaches_needed=hb[0] <= ext, same_as_open_gap_station=abs(0.5 * (hb[0] + hb[1]) - Y_AFT0) < 1e-6) if hb else None
    print('[seat] ejection', res['ejection'])
    res['outline'] = []
    for y, a, bz in zip(ys_ok[::3], apex_z[::3], base_z[::3]):
        p = np.array([[0.0, y, a]])
        res['outline'].append(dict(y=round(float(y), 3), apex=round(float(a), 3), body_foot=round(float(bz), 3),
                                   apex_raised=round(float(M.raise_points(p, dz, prof, BASE, APEX, MODE['mode'], band=M.LIFT_BAND)[0, 2]), 3)))

# 5. stock benchmark
res['benchmark'] = {k: benchmark(v) for k, v in (('FS-12', 'Fighter1'), ('FS-20', 'SmallFighter1'))}
print('[seat] benchmark', res['benchmark'])
json.dump(res, open(os.path.join(R0, 'seat.json'), 'w'), indent=1)
print('[seat] ->', os.path.join(R0, 'seat.json'))


# Renders: blender/lf40/render_r0_lf40.py (attempt 2: one render script for every R0 image, with the cockpit-view canopy shown,
# the mast and wire dropped, the hood to the measured aft edge closed and open, store proxies labelled).
