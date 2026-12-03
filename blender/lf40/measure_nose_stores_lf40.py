"""LF-40 round 0 (offline): nose packaging, contra-row gap, target camera vs prop blur, store boxes - on the A6M2 r8o meshes.

  blender --background assets/model_a6m2/a6m2.blend --python blender/lf40/measure_nose_stores_lf40.py -- <r0 dir>

Reads <r0 dir>/stock_geom.npz + stock_facts.json (tools/lf40_r0_stock_facts.py). The A6M2 blend is only read, never saved.
Writes <r0 dir>/nose_stores.json. Design rows: 3.3 (turbines), 3.4 (rows), 3.3 check (camera), 6.1 (stores).
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_r0_math as M  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
R0 = os.path.abspath(argv[0]) if argv else r'C:\Users\User\nuclearoption-ref\study\lf40\r0'
G = np.load(os.path.join(R0, 'stock_geom.npz'))
FACTS = json.load(open(os.path.join(R0, 'stock_facts.json')))
O = bpy.data.objects
res = {}

# design values under test (docs/lf40_design.md 3.3 / 3.4 / 6.1)
ROW_GAP = 0.23                  # front hub = aft hub + 0.23
SPLIT_Y = 2.13                  # spinner split (aft piece 1.871..2.13, front cone 2.13..2.63)
FRONT_CONE_END = 2.63
TRIGGER_T = 0.06                # strike trigger thickness per row (A6M2Build.cs:886)
CORES_Y = (1.05, 1.55)          # turbine cores
CORE_X = 0.24                   # design: compressor faces at x +-0.24
WALL_CLEAR, MID_CLEAR = 0.020, 0.020
SENSOR_CAM = (0.206, 1.25, 0.55)   # right trough fairing window (design 3.3: trough x 0.206, fairing y 0.911..~1.25, floor z 0.50)


def mesh_world(o, extra=None):
    Mw = (extra @ o.matrix_world) if extra is not None else o.matrix_world
    V = [Mw @ v.co for v in o.data.vertices]
    F = [tuple(p.vertices) for p in o.data.polygons]
    return V, F


def bvh(objs, extra=None):
    Vs, Fs, off = [], [], 0
    for o in objs:
        V, F = mesh_world(o, extra.get(o.name) if isinstance(extra, dict) else None)
        Vs += V; Fs += [tuple(i + off for i in f) for f in F]; off += len(V)
    return BVHTree.FromPolygons(Vs, Fs), Vs


hub = O['prop_hub'].matrix_world.translation.copy()
AX = (hub.x, hub.z)

# ------------------------------------------------------------------ 1. cowl inner section and twin-core fit
eng = O['fus_engine']
EB, EV = bvh([eng])
sections = []
for y in np.arange(CORES_Y[0], CORES_Y[1] + 0.001, 0.05):
    poly = []
    for a in np.radians(np.arange(0, 360, 5)):
        d = Vector((math.cos(a), 0, math.sin(a)))
        o = Vector((AX[0], y, AX[1]))
        hits, t0 = [], 0.0
        for _ in range(12):
            h = EB.ray_cast(o + d * (t0 + 1e-4), d, 2.0)
            if h[0] is None:
                break
            t = (h[0] - o).length
            hits.append(t); t0 = t
        if not hits:
            poly.append((a, None)); continue
        r_out = hits[-1]
        inner = [t for t in hits[:-1] if r_out - t < 0.045]
        r_in = min(inner) if inner else r_out - 0.008       # inner face of the skin (or skin - 8 mm)
        poly.append((a, r_in))
    sections.append((float(y), poly))


def core_fits(x0, z0, r):
    """both cores (+-x0, z0) with radius r stay WALL_CLEAR inside every section polygon (ray radii) and apart."""
    if 2 * x0 - 2 * r < MID_CLEAR:
        return False
    for y, poly in sections:
        for a, rin in poly:
            if rin is None:
                continue
            p = np.array([AX[0] + rin * math.cos(a), AX[1] + rin * math.sin(a)])
            for sx in (-1, 1):
                c = np.array([sx * x0, z0])
                # the wall point must lie outside the core circle grown by the clearance, along this ray direction
                if np.linalg.norm(p - c) < r + WALL_CLEAR:
                    return False
    return True


def max_r(x0, z0):
    lo, hi = 0.0, 0.40
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if core_fits(x0, z0, mid) else (lo, mid)
    return lo


best = max(((round(max_r(x0, z0), 3), round(x0, 3), round(z0, 3)) for x0 in np.arange(0.18, 0.321, 0.02) for z0 in np.arange(-0.16, 0.121, 0.04)))
design = round(max_r(CORE_X, 0.0), 3)
res['turbines'] = dict(cores_y=CORES_Y, clearance_wall=WALL_CLEAR, clearance_between=MID_CLEAR,
                       cowl_inner_radius_min=[dict(y=round(y, 2), r_min=round(min(r for _, r in p if r), 3), r_max=round(max(r for _, r in p if r), 3)) for y, p in sections],
                       design_x0=CORE_X, design_z0=0.0, design_max_core_radius=design,
                       best=dict(max_core_radius=best[0], x0=best[1], z0=best[2]),
                       reference='1,000 kW class turboshafts: engine body ~0.40-0.55 m diameter without accessories (T700 / RTM322 class, '
                                 'published dimensions); the visual cores need r >= ~0.18-0.22 m')
print('[nose] turbines', res['turbines']['design_max_core_radius'], res['turbines']['best'])

# ------------------------------------------------------------------ 2. blade rows: lip clearance, row gap, spinner split, triggers
blades = [O[f'prop_blade_{i}'] for i in range(3)]
BV = []
for b in blades:
    BV += [b.matrix_world @ v.co for v in b.data.vertices]
lipd, lip_at = min(((EB.find_nearest(v)[3], v) for v in BV), key=lambda t: t[0])
LIP_R = round(math.hypot(lip_at.x - hub.x, lip_at.z - hub.z), 3)
per_blade = {}
for b in blades:
    d_, v_ = min(((EB.find_nearest(b.matrix_world @ v.co)[3], b.matrix_world @ v.co) for v in b.data.vertices), key=lambda t: t[0])
    per_blade[b.name] = dict(mm=round(d_ * 1000, 1), r=round(math.hypot(v_.x - hub.x, v_.z - hub.z), 3), y=round(v_.y, 3),
                             clock_deg=round(math.degrees(math.atan2(v_.z - hub.z, v_.x - hub.x)), 0))
bins = {}
for v in BV:
    r = math.hypot(v.x - AX[0], v.z - AX[1])
    k = round(r / 0.05) * 0.05
    lo, hi = bins.get(k, (9, -9))
    bins[k] = (min(lo, v.y), max(hi, v.y))
# swept clearance: blade 0 turned through a full revolution (5 deg steps) about the hub axis (+y)
sw_min, sw_at = 9.0, None
B0 = [blades[0].matrix_world @ v.co for v in blades[0].data.vertices]
for k in range(72):
    Rm = Matrix.Translation(hub) @ Matrix.Rotation(math.radians(5 * k), 4, 'Y') @ Matrix.Translation(-hub)
    for v in B0:
        d_ = EB.find_nearest(Rm @ v)[3]
        if d_ < sw_min:
            sw_min, sw_at = d_, (5 * k, Rm @ v)
res_swept = dict(mm=round(sw_min * 1000, 1), turn_deg=sw_at[0], r=round(math.hypot(sw_at[1].x - hub.x, sw_at[1].z - hub.z), 3), y=round(sw_at[1].y, 3))
aft = {k: (lo, hi) for k, (lo, hi) in bins.items()}
fwd = {k: (lo + ROW_GAP, hi + ROW_GAP) for k, (lo, hi) in bins.items()}      # front row = mirror-handed copy (same y extents)
g, gr = M.row_gap(aft, fwd)
root_aft = max(hi for k, (lo, hi) in aft.items() if k <= 0.25)
root_fwd = min(lo for k, (lo, hi) in fwd.items() if k <= 0.25)
hub_y = hub.y
trig_aft = (hub_y - TRIGGER_T / 2, hub_y + TRIGGER_T / 2)
trig_fwd = (hub_y + ROW_GAP - TRIGGER_T / 2, hub_y + ROW_GAP + TRIGGER_T / 2)
hubcol_aft = (1.871, SPLIT_Y)
hubcol_fwd = (SPLIT_Y, FRONT_CONE_END)
HV = [O['prop_hub'].matrix_world @ v.co for v in O['prop_hub'].data.vertices]
res['rows'] = dict(hub_y=round(hub_y, 3), row_gap=ROW_GAP, blade_y_extent=[round(min(v.y for v in BV), 3), round(max(v.y for v in BV), 3)],
                   blade_tip_r=round(max(math.hypot(v.x - AX[0], v.z - AX[1]) for v in BV), 3),
                   aft_blade_to_cowl_min_mm=round(lipd * 1000, 1), aft_blade_to_cowl_at=dict(r=LIP_R, y=round(lip_at.y, 3)), aft_blade_to_cowl_per_blade=per_blade, aft_blade_to_cowl_swept=res_swept,
                   row_to_row_min_gap_m=round(g, 3), at_radius=gr,
                   aft_root_max_y=round(root_aft, 3), fwd_root_min_y=round(root_fwd, 3), spinner_split_y=SPLIT_Y,
                   aft_root_to_split_mm=round((SPLIT_Y - root_aft) * 1000, 1), fwd_root_to_split_mm=round((root_fwd - SPLIT_Y) * 1000, 1),
                   a6m2_spinner_y=[round(min(v.y for v in HV), 3), round(max(v.y for v in HV), 3)], front_cone_end=FRONT_CONE_END,
                   length_growth_m=round(FRONT_CONE_END - max(v.y for v in HV), 3),
                   trigger_aft=[round(c, 3) for c in trig_aft], trigger_fwd=[round(c, 3) for c in trig_fwd],
                   trigger_aft_to_fwd_hubcollider_mm=round((hubcol_fwd[0] - trig_aft[1]) * 1000, 1),
                   trigger_fwd_to_aft_hubcollider_mm=round((trig_fwd[0] - hubcol_aft[1]) * 1000, 1),
                   note='PropStrikeDetector.OnTriggerStay has no own-aircraft filter in its code (PropStrikeDetector.cs:14-25); any '
                        'filtering is the layer matrix (trigger layer 15). The 80 mm rule keeps each trigger off the other row hub collider.')
print('[nose] rows', {k: res['rows'][k] for k in ('row_to_row_min_gap_m', 'aft_blade_to_cowl_min_mm', 'aft_root_to_split_mm', 'fwd_root_to_split_mm', 'trigger_aft_to_fwd_hubcollider_mm', 'trigger_fwd_to_aft_hubcollider_mm')})

# ------------------------------------------------------------------ 3. target camera vs the prop blur discs
cams = {c['go']: c for c in FACTS['target_cam']['cameras']}
NEAR_T = cams['TargetCamera']['near']
root = O['A6M2_root'].matrix_world.translation
a6m2_cam = (root.x, root.y + 1.60, root.z - 0.70)        # A6M2Build.cs:1314 targetCamForward (Unity root frame) -> Blender
planes = [hub_y, hub_y + ROW_GAP]
R_IN, R_OUT = 0.25, res['rows']['blade_tip_r'] * 1.01
cam_rows = {}
for tag, cam in (('LF-40 sensor_cam (right trough window)', SENSOR_CAM), ('A6M2 chin targetCamForward (shipped)', a6m2_cam)):
    row = {}
    for half in (30, 60, 89):
        D = M.cone_dirs((0, 1, 0), half, 6000, seed=half)
        n_hit, n_far, worst = M.disc_depth_fraction(cam, AX, planes, R_IN, R_OUT, NEAR_T, D)
        row[f'cone_{half}deg'] = dict(dirs=len(D), through_disc=n_hit, disc_beyond_near_clip=n_far, max_depth_m=round(worst, 3))
    # smallest off-axis angle at which the disc is drawn
    angs = []
    for d in M.cone_dirs((0, 1, 0), 89, 20000, seed=7):
        n_hit, n_far, _ = M.disc_depth_fraction(cam, AX, planes, R_IN, R_OUT, NEAR_T, [d])
        if n_far:
            angs.append(math.degrees(math.acos(max(-1, min(1, d[1])))))
    row['min_off_axis_deg_disc_drawn'] = round(min(angs), 1) if angs else None
    row['cam'] = [round(c, 3) for c in cam]
    cam_rows[tag] = row
res['target_cam'] = dict(near_clip_target_mode=NEAR_T, culling_layers=cams['TargetCamera']['layers'],
                         prop_disc_layer='14 (A6M2Build.cs:475; COIN propDisc layer %s)' % FACTS['target_cam']['coin_propdisc_layer'],
                         rows=cam_rows,
                         landing_mode='near clip 0.1 m: the blur disc is drawn in the landing view on any tractor-prop aircraft '
                                      '(A6M2 the same); shown only for VTOL or with the landing-cam setting forced (TargetCam.cs:357-361)')
print('[nose] camera', cam_rows)

# ------------------------------------------------------------------ 4. stores
STATIONS = {
    'centre': dict(hp=[O['hp_special'].matrix_world], options=['nuclearBomb1_external', 'bomb_500_single', 'bomb_250_glide_single']),
    'inner': dict(hp=[O['hp_bomb_L'].matrix_world, O['hp_bomb_R'].matrix_world],
                  options=['AAM1_single', 'AAM3_double', 'AGM1_triple', 'Rocket2_4Pod', 'bomb_glide1_double_line', 'bomb_glide1_double']),
}
# outer pylon (design 3.5): wing_mid at |x| ~3.4, inboard of the fold hinge; hang point = lower skin - the inner pylon's 0.116 m drop,
# y moved aft with the leading edge (3.97 deg sweep) from the inner hang point
WB, _ = bvh([O['wing_mid_R']])
y_out = O['hp_bomb_R'].matrix_world.translation.y - (3.4 - 2.383) * math.tan(math.radians(3.97))
h = WB.ray_cast(Vector((3.4, y_out, -2.0)), Vector((0, 0, 1)), 4.0)
z_low = h[0].z if h[0] is not None else -0.30
z_inner_skin = (lambda hh: hh[0].z if hh[0] is not None else -0.375)(bvh([O['wing_inner_R']])[0].ray_cast(Vector((2.383, -0.127, -2.0)), Vector((0, 0, 1)), 4.0))
drop = z_inner_skin - O['hp_bomb_R'].matrix_world.translation.z
hp_out = [Matrix.Translation((sx * 3.4, y_out, z_low - drop)) for sx in (-1, 1)]
STATIONS['outer'] = dict(hp=hp_out, options=['AAM3_single'])
res['outer_hardpoint'] = dict(x=3.4, y=round(y_out, 3), z=round(z_low - drop, 3), wing_lower_skin_z=round(z_low, 3), pylon_drop=round(drop, 3))

# ground lines: three-point (main wheels + tail wheel) and level (tail up, main wheels only)
MW = [v for n in ('gear_main_L_wheel', 'gear_main_R_wheel') for v in mesh_world(O[n])[0]]
TW = mesh_world(O['gear_tail_wheel'])[0]
gp = M.ground_plane(np.array([tuple(v) for v in MW]), np.array([tuple(v) for v in TW]))
z_main = min(v.z for v in MW)
level = (z_main, 0.0)
res['ground'] = dict(three_point_deg=round(M.three_point_deg(gp), 2), line=[round(gp[0], 4), round(gp[1], 4)], level_wheel_bottom_z=round(z_main, 3),
                     static_sag_band_m=[0.05, 0.09],
                     sag_note='main oleo k 200 kN/m (A6M2Build.cs:151): 2,300 kg -> ~0.05 m; 3,900 kg unscaled -> ~0.086 m (Inference)')

# obstacles
def swing(o, axis, deg):
    piv = o.matrix_world.translation
    return Matrix.Translation(piv) @ Quaternion(Vector(axis), math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-piv)


obst = {}
for L in ('L', 'R'):
    leg, wheel = O[f'gear_main_{L}_strut'], O[f'gear_main_{L}_wheel']
    info = json.loads(leg['b25_info'])
    piv, ax = Vector(info['pivot']), Vector(info['retract_axis_world'])
    sweep = []
    for k in range(0, 25):
        a = info['retract_deg'] * k / 24
        Rm = Matrix.Translation(piv) @ Quaternion(ax, math.radians(a)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
        sweep.append(bvh([leg, wheel], {leg.name: Rm, wheel.name: Rm})[0])
    obst[f'main_gear_{L}_down'] = [sweep[0]]
    obst[f'main_gear_{L}_retract_sweep'] = sweep
    obst[f'gear_door_{L}_open'] = [bvh([O[f'gear_door_{L}']])[0]]
    for nm, lim in ((f'flap_{L}', 60.0), (f'aileron_{L}', 30.0)):
        o = O[nm]
        ha = json.loads(o['b25_info'])['hinge_axis']          # each object's own hinge axis; both deflection signs are swept
        for d in (-lim, -lim / 2, lim / 2, lim):
            obst[f'{nm}_{d:+.0f}deg'] = [bvh([o], {nm: swing(o, ha, d)})[0]]
for nm in ('fus_center', 'wing_inner_L', 'wing_inner_R', 'wing_mid_L', 'wing_mid_R', 'fus_engine'):
    obst[nm] = [bvh([O[nm]])[0]]


def barrel_pts(sx):
    """the 30 mm barrels: design 3.5, from the Type 99 muzzle station 0.35 m proud, r 0.03 (+ blast fairing r 0.05 at the root)."""
    x, y, z = sx * 1.916, 0.657, -0.272
    return [Vector((x + 0.05 * math.cos(a), y + t, z + 0.05 * math.sin(a))) for t in np.linspace(-0.1, 0.35, 10) for a in np.linspace(0, 2 * math.pi, 12)]


def store_world(key, Mhp):
    P = np.asarray(G['store_' + key], float)
    T = np.asarray(G['store_' + key + '_tris'])
    Mn = np.array(Mhp)
    W = P @ Mn[:3, :3].T + Mn[:3, 3]
    return W, T


def check(key, Mhp, side, only=None):
    W, T = store_world(key, Mhp)
    sb = BVHTree.FromPolygons([Vector(p) for p in W], [tuple(int(i) for i in t) for t in T])
    out = {}
    for nm, trees in obst.items():
        if only is not None and not nm.startswith(only):
            continue
        best = 9.0
        clash = False
        for t in trees:
            if sb.overlap(t):
                clash = True
            best = min(best, min((t.find_nearest(Vector(p))[3] or 9) for p in W[::max(1, len(W) // 1500)]))
        if clash or best < 0.10:
            out[nm] = dict(overlap=clash, min_dist_m=round(best, 3))
    # prop discs (both rows): radial distance of store points in the disc slab
    slab = [(p[1], math.hypot(p[0] - AX[0], p[2] - AX[1])) for p in W if hub_y - 0.15 <= p[1] <= hub_y + ROW_GAP + 0.10]
    disc = min((r - R_OUT for _, r in slab), default=None)
    # barrels
    bar = min(min(sb.find_nearest(v)[3] or 9 for v in barrel_pts(sx)) for sx in (-1, 1))
    hz = M.height_above(W, gp)
    hl = W[:, 2] - level[0]
    return dict(airframe_contacts=out, prop_disc_radial_clear_m=None if disc is None else round(disc, 3),
                barrel_clear_m=round(bar, 3), fold_hinge_margin_m=round(5.195 - float(np.abs(W[:, 0]).max()), 3),
                ground_3pt_min_m=round(float(hz.min()), 3), ground_3pt_at_y=round(float(W[np.argmin(hz), 1]), 3),
                ground_level_min_m=round(float(hl.min()), 3),
                x_range=[round(float(W[:, 0].min()), 3), round(float(W[:, 0].max()), 3)])


stores = {}
for st, d in STATIONS.items():
    for key in d['options']:
        rows = [check(key, Mhp, i) for i, Mhp in enumerate(d['hp'])]
        r = rows[-1]                      # right side (left is the rotated copy; the checks are symmetric unless a contact differs)
        r['both_sides_contacts'] = [x['airframe_contacts'] for x in rows]
        r['half_width'] = FACTS['stores'][key]['half_width']
        r['mass_note'] = None
        stores[f'{st}:{key}'] = r
        print('[stores]', st, key, {k: r[k] for k in ('prop_disc_radial_clear_m', 'barrel_clear_m', 'ground_3pt_min_m', 'ground_level_min_m', 'x_range')}, r['airframe_contacts'])
# neighbour gaps (right side): widest inner option vs the outer option; centre vs inner
def xr(st, key):
    return stores[f'{st}:{key}']['x_range']
inner_max = max(xr('inner', k)[1] for k in STATIONS['inner']['options'])
inner_min = min(xr('inner', k)[0] for k in STATIONS['inner']['options'])
res['store_gaps'] = dict(inner_outer_lateral_m=round(xr('outer', 'AAM3_single')[0] - inner_max, 3),
                         centre_inner_lateral_m=round(inner_min - max(xr('centre', k)[1] for k in STATIONS['centre']['options']), 3))
res['stores'] = stores


def feasible(st, Mhp, keys, only, need=0.03, ground_need=None):
    worst_ground, worst_d = 9.0, 9.0
    for key in keys:
        r = check(key, Mhp, 1, only)
        for c in r['airframe_contacts'].values():
            if c['overlap'] or c['min_dist_m'] < need:
                return False, r, key
        if r['barrel_clear_m'] < need or (r['prop_disc_radial_clear_m'] is not None and r['prop_disc_radial_clear_m'] < 0.10):
            return False, r, key
        if ground_need is not None and r['ground_3pt_min_m'] < ground_need:
            return False, r, key
    return True, None, None


# centre: forward / up from the A6M2 Special hang so the long stores clear the ground in the 3-point attitude after sag
FB = bvh([O['fus_center']])[0]
SAG = 0.09
c0 = O['hp_special'].matrix_world.translation.copy()
reloc_c = None
tried = 0
for dy in np.arange(0.0, 0.71, 0.05):
    hb = FB.ray_cast(Vector((0.0, c0.y + dy, -3.0)), Vector((0, 0, 1)), 5.0)
    belly = hb[0].z if hb[0] is not None else c0.z
    for dz in np.arange(0.0, max(0.0, belly - 0.02 - c0.z) + 1e-6, 0.02):
        tried += 1
        Mhp = Matrix.Translation((0.0, c0.y + dy, c0.z + dz))
        ok, r, k = feasible('centre', Mhp, STATIONS['centre']['options'], ('gear_door', 'main_gear', 'fus_', 'wing_inner'), 0.03, SAG + 0.05)
        if ok:
            reloc_c = dict(dy=round(float(dy), 3), dz=round(float(dz), 3), hp=[0.0, round(c0.y + dy, 3), round(c0.z + dz, 3)], belly_z=round(belly, 3),
                           rows={k: {kk: check(k, Mhp, 1)[kk] for kk in ('ground_3pt_min_m', 'airframe_contacts')} for k in STATIONS['centre']['options']})
            break
    if reloc_c:
        break
res['centre_relocation'] = dict(rule=f'every centre option: no contact and >= 30 mm to doors (open), gear sweep, fuselage, wing; 3-point ground >= sag {SAG} + 0.05 m',
                                tried=tried, result=reloc_c)
print('[stores] centre relocation', res['centre_relocation'])

# inner: outboard / forward from the A6M2 rack hang so every inner option clears the flaps (+-60), flaperons (+-30), gear, barrels
i0 = O['hp_bomb_R'].matrix_world.translation.copy()
reloc_i = None
cands = sorted(((round(dx, 3), round(dy, 3)) for dx in np.arange(0.0, 0.41, 0.05) for dy in np.arange(0.0, 0.61, 0.05)), key=lambda t: (t[0] + t[1], t[1]))
tried = 0
for dx, dy in cands:
    tried += 1
    hb = bvh([O['wing_inner_R'], O['wing_mid_R']])[0].ray_cast(Vector((i0.x + dx, i0.y + dy, -3.0)), Vector((0, 0, 1)), 5.0) if dx or dy else None
    zz = (hb[0].z - drop) if hb and hb[0] is not None else i0.z
    Mhp = Matrix.Translation((i0.x + dx, i0.y + dy, zz))
    ok, r, k = feasible('inner', Mhp, STATIONS['inner']['options'], ('flap_R', 'aileron_R', 'main_gear_R', 'wing_', 'fus_'), 0.03)
    if ok:
        reloc_i = dict(dx=dx, dy=dy, hp=[round(i0.x + dx, 3), round(i0.y + dy, 3), round(zz, 3)],
                       rows={k: {kk: check(k, Mhp, 1)[kk] for kk in ('x_range', 'barrel_clear_m', 'prop_disc_radial_clear_m', 'airframe_contacts')} for k in STATIONS['inner']['options']})
        break
res['inner_relocation'] = dict(rule='every inner option: no contact and >= 30 mm to flap +-60 deg, flaperon +-30 deg, gear down + sweep, wing, fuselage, barrels; '
                                    'prop disc radial >= 0.10 m', tried=tried, result=reloc_i)
print('[stores] inner relocation', res['inner_relocation'])
if reloc_i:
    out_x0 = reloc_i['hp'][0] + max(v['x_range'][1] for v in reloc_i['rows'].values()) - reloc_i['hp'][0]
    res['inner_relocation']['widest_inner_outer_edge_x'] = round(out_x0, 3)
    res['inner_relocation']['gap_to_outer_AAM3_single_m'] = round(stores['outer:AAM3_single']['x_range'][0] - out_x0, 3)
res['store_half_widths'] = {k: v['half_width'] for k, v in FACTS['stores'].items() if v}
json.dump(res, open(os.path.join(R0, 'nose_stores.json'), 'w'), indent=1)
print('[nose] ->', os.path.join(R0, 'nose_stores.json'), res['store_gaps'], res['ground'])


# Renders: blender/lf40/render_r0_lf40.py (attempt 2: store proxies at the moved hangs, flaps 60 deg, gear down, labelled).
