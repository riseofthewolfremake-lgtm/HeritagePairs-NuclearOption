"""LF-40 R1 / R2 / R3 model checks (docs/lf40_design.md 14: the A6M2 r8o rows + LF-40 rows; hook rows kept, mast rows gone).

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/check_lf40_model.py -- --out assets/model_lf40/lf40_check.json

Runs blender/a6m2/check_a6m2_model.py (read, never edited) on the LF-40 blend with, IN MEMORY only (the blend is never saved):
  * a6m2_spec patched by lf40_spec.apply, the contract read from lf40_contract.json;
  * the LF-40 names mapped back to the A6M2 pipeline names (LF40_root -> A6M2_root, prop_aft -> prop, prop_hub_aft -> prop_hub, aft blades
    -> prop_blade_0..2) so every A6M2 row runs on the same objects it was written for; the front-row placeholder blades are renamed out of the
    A6M2 'prop_blade_' rows (propfwd_blade_*) and checked by the LF-40 rows below.
LF-40 rows: front row = the aft blades mirrored in x and ROW_GAP ahead (one mesh, one material, no children), its hub on the thrust axis,
no radio mast object or attachment row, the hook object present and in the contract (decision 0), the turbine / exhaust / sensor empties at
their spec places, the contract identity.
"""
import bpy, sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
A6 = os.path.abspath(os.path.join(HERE, '..', 'a6m2'))
for p in (HERE, A6, os.path.abspath(os.path.join(HERE, '..', 'v2'))):
    if p not in sys.path:
        sys.path.insert(0, p)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT_L = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else None
import a6m2_spec as S
import lf40_spec as L
L.apply(S)
BACK = {b: a for a, b in L.RENAME.items()}
for o in list(bpy.data.objects):
    if o.name in BACK:
        o.name = BACK[o.name]
for k in range(3):
    o = bpy.data.objects.get(f'prop_blade_fwd_{k}')
    if o is not None:
        o.name = f'propfwd_blade_{k}'
SRC = os.path.join(A6, 'check_a6m2_model.py')
src = open(SRC, encoding='utf-8').read()
if src.count("'a6m2_contract.json'") != 1:
    raise SystemExit('check_lf40_model: contract name not found once in check_a6m2_model.py')
src = src.replace("'a6m2_contract.json'", "'lf40_contract.json'")
# R2: the Type 97 muzzle empties are gone (period guns removed, design 3.3): the A6M2 synchroniser row checks the Type 99 origins only
M97 = "m97 = [bpy.data.objects[f'muzzle_gun_{L}'].matrix_world.translation for L in 'LR']"
if src.count(M97) != 1:
    raise SystemExit('check_lf40_model: Type 97 muzzle line not found once in check_a6m2_model.py')
src = src.replace(M97, "m97 = []   # LF-40 R2: no Type 97 (design 3.3)")
# R4: the period cockpit and the A6M2 canopy generator are gone from the LF-40; their A6M2 rows (Type 98 sight mount, period stick base
# sweep, quadrant throttle sweep / lever, the A6M2 generator's own frame joints) are replaced by the check_r4_lf40 rows (stock stick /
# throttle sweeps, combiner, the new canopy's frames); the tub rays and the cockpit-contained rows keep running on the new cockpit
R4_DROP = {"C8.sight_mount(R, S, S.K)": "combiner on posts (check_r4_lf40 cockpit rows)", "C8.stick_sweep(R)": "stock stick sweep (check_r4_lf40)",
           "C8.frames(R, CAN8, AP8, S.K)": "new canopy frames (check_r4_lf40 (b) / closed shells)", "C8.throttle_sweep_clear(R)": "stock throttle sweep (check_r4_lf40)",
           "C8.throttle_lever_one_piece(R)": "stock throttle mesh (check_r4_lf40)"}
if L.R4 and 'r4' in json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'lf40_contract.json'))):
    for k_, why in R4_DROP.items():
        if src.count(k_) != 1:
            raise SystemExit('check_lf40_model: R4 line not found once in check_a6m2_model.py: ' + k_)
        src = src.replace(k_, f"pass   # LF-40 R4: replaced by the {why}")
# R8 (user test of r7b): the hook is hinged in fus_rear and lies flush in the lengthened slot; the A6M2 row's "outside the tail skin" measured the A6M2
# hook standing proud of it. The visibility half of that row is replaced by check_r8_lf40 (flush, slot open below, sweep clear); the hinge half stays.
src = src.replace('\r\n', '\n')
HK = "tail = bvh_of([BY['fus_tail']])\nhv, _ = world_tris(hk)"
for a_, b_ in ((HK, HK.replace("[BY['fus_tail']]", "[BY['fus_tail'], BY['fus_rear']]")), ("  outside > 0.6 and (dp < 0.03 or", "  (dp < 0.03 or")):
    if src.count(a_) != 1:
        raise SystemExit('check_lf40_model: R8 hook line not found once in check_a6m2_model.py: ' + a_)
    src = src.replace(a_, b_)
sys.argv = [a for a in sys.argv if a != '--out' and a != OUT_L]       # the A6M2 script must not write its own JSON
g = {'__name__': '__main__', '__file__': SRC}
exec(compile(src, SRC + ' (LF-40)', 'exec'), g)
R, rows = g['R'], g['rows']
from mathutils import Vector as V
C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'lf40_contract.json')))

# ---------------------------------------------------------------- LF-40 rows
world_tris, bvh_of = g['world_tris'], g['bvh_of']
MESHES = g['MESHES']
fb = [bpy.data.objects.get(f'propfwd_blade_{k}') for k in range(3)]
ab = [bpy.data.objects.get(f'prop_blade_{k}') for k in range(3)]
worst = 0.0; ok_m = all(o is not None for o in fb + ab)
if ok_m:
    for f, a in zip(fb, ab):
        fw = sorted(tuple(round(c, 5) for c in (f.matrix_world @ v.co)) for v in f.data.vertices)
        aw = sorted(tuple(round(c, 5) for c in (-(a.matrix_world @ v.co).x, (a.matrix_world @ v.co).y + L.ROW_GAP, (a.matrix_world @ v.co).z)) for v in a.data.vertices)
        if len(fw) != len(aw):
            ok_m = False; continue
        worst = max(worst, max(max(abs(p - q) for p, q in zip(u, w)) for u, w in zip(fw, aw)))
R(f'LF-40 front row (R2, design 3.4): 3 blades, each the x-mirror of its aft blade {L.ROW_GAP} m ahead (mirror-handed for turnDirection -1, procedural A6M2 loft), one mesh, material prop only, no children',
  ok_m and worst < 1e-4 and all(len(o.children) == 0 and [m.name for m in o.data.materials] == ['prop'] for o in fb), f'worst vertex {worst:.2e} m')
R('LF-40 aft row: 3 blades, one mesh each, material prop only, no children (memory prop-blade-one-renderer: 6 blades in all)',
  all(o is not None and len(o.children) == 0 and [m.name for m in o.data.materials] == ['prop'] for o in ab) and len([o for o in bpy.data.objects if 'blade' in o.name and o.type == 'MESH']) == 6, '')
hf, ha = bpy.data.objects.get('prop_hub_fwd'), bpy.data.objects.get('prop_hub')
R('LF-40 front hub on the thrust axis, ROW_GAP ahead of the aft hub, parent prop_fwd -> fus_engine (a sibling of prop_aft, never its child)', hf is not None and ha is not None
  and abs(hf.matrix_world.translation.x - ha.matrix_world.translation.x) < 1e-5 and abs(hf.matrix_world.translation.z - ha.matrix_world.translation.z) < 1e-5
  and abs(hf.matrix_world.translation.y - ha.matrix_world.translation.y - L.ROW_GAP) < 1e-5 and hf.parent is not None and hf.parent.name == 'prop_fwd'
  and hf.parent.parent is not None and hf.parent.parent.name == 'fus_engine' and ha.parent.name == 'prop' and ha.parent.parent.name == 'fus_engine',
  f'fwd {tuple(round(x, 4) for x in hf.matrix_world.translation) if hf else None}')
R('LF-40 no radio mast (design 3.5): no aerial object, no aerial / aerial_wire attachment row', not any(o.name.startswith('aerial') for o in bpy.data.objects)
  and not any(a['obj'] in L.REMOVE_ATTACH for a in C['attach']), '')
R('LF-40 hook kept (decision 0, user 2026-11-28): the A6M2 tailhook object and the contract tailhook row', 'tailhook' in bpy.data.objects and 'tailhook' in C
  and C['tailhook'].get('length', 0) > 0.3, f"{C.get('tailhook')}")
import lf40_parts as LP
bad_e = []
for n, parent, p, note in L.EMPTIES:
    o = bpy.data.objects.get(n)
    want = LP.empty_pos(n, p)        # R2 attempt 2: the exhaust IR points sit at their slot mouths
    if o is None or o.type != 'EMPTY' or (o.matrix_world.translation - want).length > 1e-5 or o.parent is None or o.parent.name != parent:
        bad_e.append(n)
R('LF-40 empties (design 3.3): engine_L / _R, exhaust_point_L / _R, sensor_irst / _cam / _laser at their spec places under fus_engine', not bad_e, f'bad {bad_e}')
R(f"LF-40 contract: jsonKey LF40, round {'R4' if L.R4 else 'R3'}, two prop rows" + ' (aft +1 / fwd -1), the remaining placeholders named (no 30 mm / front-row placeholder left), the nose block, the R3 block', C['meta']['jsonKey'] == 'LF40' and C['meta']['round'] == ('R4' if L.R4 else 'R3')
  and C['props']['aft']['turn'] == 1 and C['props']['fwd']['turn'] == -1 and 'placeholders' in C['meta'] and 'front prop row' not in C['meta']['placeholders']
  and '30 mm' not in C['meta']['placeholders'] and C.get('r3', {}).get('round') == 'R3'
  and C.get('nose', {}).get('round') == 'R2' and 'type97' not in C.get('guns', {}), json.dumps(C['meta'])[:200])

# ---------------------------------------------------------------- R2 nose rows (design 15 R2)
from mathutils import Matrix
import lf40_parts as LP
RES = {}
O_ = bpy.data.objects
eng_o = O_['fus_engine']
hub_a, hub_f = ha.matrix_world.translation.copy(), hf.matrix_world.translation.copy()
EB = bvh_of([eng_o])


def swept(blades, hub):
    """every blade turned a full revolution (5 deg steps) about the hub axis; SIGNED clearance to fus_engine: a vertex behind the first
    fus_engine surface on its own fore-aft line is through the cowl (negative = depth); otherwise the nearest distance. (R0 used the
    unsigned nearest distance, which reads a blade through the lip as ~0 mm.)"""
    best = (9.0, None)
    for b in blades:
        vs = [b.matrix_world @ v.co for v in b.data.vertices]
        vs = [v for v in vs if math.hypot(v.x - hub.x, v.z - hub.z) < 0.75]
        for k in range(72):
            Rm = Matrix.Translation(hub) @ Matrix.Rotation(math.radians(5 * k), 4, 'Y') @ Matrix.Translation(-hub)
            for v in vs:
                q = Rm @ v
                h = EB.ray_cast(V((q.x, 3.5, q.z)), V((0, -1, 0)), 4.0)       # the first fus_engine surface on the vertex's fore-aft line
                if h[0] is not None and h[0].y > q.y:
                    d = -(h[0].y - q.y)                                     # behind that surface: inside / through the cowl (signed)
                else:
                    d = EB.find_nearest(q)[3]
                if d < best[0]:
                    best = (d, (b.name, 5 * k, round(math.hypot(q.x - hub.x, q.z - hub.z), 3), round(q.y, 4)))
    return best


sa = swept(ab, hub_a)
sf = swept(fb, hub_f)
RES['blade_lip_mm'] = dict(aft=round(sa[0] * 1000, 2), aft_at=sa[1], fwd=round(sf[0] * 1000, 1))
R(f'LF-40 R2 blade-lip: the aft row swept a full turn (72 positions) clears the cowl / fus_engine by >= 2.5 mm (signed; rows moved {L.PROP_SHIFT * 1000:.1f} mm forward; the shipped A6M2 row passes 53 mm through its lip)',
  sa[0] >= 0.0025, f'aft {sa[0] * 1000:.2f} mm at {sa[1]}; front row {sf[0] * 1000:.1f} mm')


def env(blades, hub):
    e = {}
    for b in blades:
        for v in b.data.vertices:
            q = b.matrix_world @ v.co
            r = math.hypot(q.x - hub.x, q.z - hub.z)
            k = int(r / 0.02)
            lo, hi = e.get(k, (9, -9))
            e[k] = (min(lo, q.y), max(hi, q.y))
    return e


ea, ef = env(ab, hub_a), env(fb, hub_f)
gaps = {k: ef[k][0] - ea[k][1] for k in ea if k in ef}
kmin = min(gaps, key=gaps.get)
RES['row_gap_min_m'] = round(gaps[kmin], 4)
R('LF-40 R2 row-to-row: swept blade envelopes of the two rows >= 0.05 m apart at every radius (design 3.4: 81 mm at R0)', gaps[kmin] >= 0.05,
  f'min {gaps[kmin] * 1000:.1f} mm at r {kmin * 0.02:.2f}-{kmin * 0.02 + 0.02:.2f} m')
hvA = [ha.matrix_world @ v.co for v in ha.data.vertices]
hvF = [hf.matrix_world @ v.co for v in hf.data.vertices]
spa = [v for v in hvA if math.hypot(v.x, v.z) > 0.215]
spf = [v for v in hvF if math.hypot(v.x, v.z) > 0.215]
if spa and spf:
    ya_front = max(v.y for v in spa); yf_back = min(v.y for v in spf)
    ra = max(math.hypot(v.x, v.z) for v in spa if v.y > ya_front - 1e-4); rf = max(math.hypot(v.x, v.z) for v in spf if v.y < yf_back + 1e-4)
else:                                   # no split spinner (e.g. the R1 placeholder hub drum, r 0.11): the row fails
    ya_front, yf_back, ra, rf = 0.0, 9.0, 0.0, 1.0
RES['spinner_joint'] = dict(gap_mm=round((yf_back - ya_front) * 1000, 2), r_aft=round(ra, 4), r_fwd=round(rf, 4))
R('LF-40 R2 split spinner: axial gap between the aft piece and the front cone 0 < gap <= 5 mm, radii matched within 10 mm (GA-25X 1 "props detached")',
  0 < yf_back - ya_front <= 0.005 and abs(ra - rf) <= 0.010, RES['spinner_joint'])
HB = bvh_of([ha, hf])
NB = bvh_of([eng_o, ha])


def rays(tree, y0, y1, n_y, r_from=1.0):
    hits = []
    for j in range(n_y):
        yj = y0 + (y1 - y0) * j / max(n_y - 1, 1)
        for k in range(24):
            az = 2 * math.pi * k / 24
            d = V((math.cos(az), 0, math.sin(az)))
            h = tree.ray_cast(V((0, yj, 0)) + d * r_from, -d, r_from)
            hits.append((round(yj, 4), k, math.hypot(h[0].x, h[0].z) if h[0] is not None else 0.0))
    return hits


cowl = rays(NB, 1.80, 1.97, 12, r_from=0.30)          # the faceted nose case reads ~0.198          # inside the lip opening: nose case or spinner, never the axis
joint = rays(HB, L.SPLIT_Y - 0.02, L.SPLIT_Y + 0.02, 21)          # across the split, 2 mm steps
whole = [h for h in rays(HB, 1.99, LP.fwd_cone_profile()[-1][0] - 0.05, 60) if not (L.SPLIT_Y - 0.004 <= h[0] <= L.SPLIT_Y + 0.004)]


def prof_r(y):
    pr = LP.aft_spinner_profile() if y < L.SPLIT_Y else LP.fwd_cone_profile()
    for (ya_, ra_), (yb_, rb_) in zip(pr, pr[1:]):
        if ya_ <= y <= yb_:
            return ra_ + (rb_ - ra_) * (y - ya_) / (yb_ - ya_)
    return 0.0


waist = [h for h in whole if h[2] < prof_r(h[0]) - 0.012]
RES['rays'] = dict(cowl_min_r=round(min(h[2] for h in cowl), 4), joint_min_r=round(min(h[2] for h in joint), 4), waist=waist[:6], n=len(cowl) + len(joint) + len(whole))
R('LF-40 R2 radial rays: inside the lip opening (y 1.80-1.97) every ray meets the nose case / spinner at r >= 0.19 (no gap to the axis); across the spinner split every ray meets the drum or a piece at r >= 0.19; along the hub no waist',
  min(h[2] for h in cowl) >= 0.19 and min(h[2] for h in joint) >= 0.19 and not waist, RES['rays'])


def ring_off(vs):
    by = {}
    for v in vs:
        by.setdefault(round(v.y, 4), []).append(v)
    return max(math.hypot(sum(q.x for q in r) / len(r), sum(q.z for q in r) / len(r)) for r in by.values() if len(r) >= 12)


def tips_off(blades, hub):
    tips = [max((b.matrix_world @ v.co for v in b.data.vertices), key=lambda q: math.hypot(q.x - hub.x, q.z - hub.z)) for b in blades]
    c = sum(tips, V()) / 3
    return math.hypot(c.x, c.z), [round(math.hypot(t.x, t.z), 4) for t in tips]


ta, tf = tips_off(ab, hub_a), tips_off(fb, hub_f)
off = dict(hub_aft=(round(hub_a.x, 5), round(hub_a.z, 5)), hub_fwd=(round(hub_f.x, 5), round(hub_f.z, 5)), ring_aft_mm=round(ring_off(hvA) * 1000, 3),
           ring_fwd_mm=round(ring_off(hvF) * 1000, 3), tips_aft_mm=round(ta[0] * 1000, 3), tips_fwd_mm=round(tf[0] * 1000, 3), tip_r=ta[1] + tf[1])
RES['axis'] = off
R("LF-40 R2 prop hubs on the thrust line (x 0, z 0 = the A6M2 axis): spinner rings and each row's blade-tip circle centred within 0.5 mm, both rows the same tip radius (1 mm)",
  max(abs(hub_a.x), abs(hub_a.z), abs(hub_f.x), abs(hub_f.z)) < 1e-5 and ring_off(hvA) < 5e-4 and ring_off(hvF) < 5e-4 and ta[0] < 5e-4 and tf[0] < 5e-4
  and max(ta[1] + tf[1]) - min(ta[1] + tf[1]) < 0.001, off)
ca_, cf_ = O_.get('prop_aft_colmesh'), O_.get('prop_fwd_colmesh')
cav = [ca_.matrix_world @ v.co for v in ca_.data.vertices] if ca_ else []
cfv = [cf_.matrix_world @ v.co for v in cf_.data.vertices] if cf_ else []
eng_ymax = max((eng_o.matrix_world @ v.co).y for v in eng_o.data.vertices)
TRIG = 0.06
trig_a = (hub_a.y - TRIG / 2, hub_a.y + TRIG / 2); trig_f = (hub_f.y - TRIG / 2, hub_f.y + TRIG / 2)
col = dict(aft_y=[round(min(v.y for v in cav), 4), round(max(v.y for v in cav), 4)] if cav else None,
           fwd_y=[round(min(v.y for v in cfv), 4), round(max(v.y for v in cfv), 4)] if cfv else None, fus_engine_max_y=round(eng_ymax, 4))
ok_c = bool(cav and cfv) and ca_.parent.name == 'prop' and cf_.parent.name == 'prop_fwd'
if ok_c:
    col['aft_to_fwd_mm'] = round((min(v.y for v in cfv) - max(v.y for v in cav)) * 1000, 2)
    col['engine_to_aft_mm'] = round((min(v.y for v in cav) - eng_ymax) * 1000, 2)
    col['trigger_aft_to_fwd_collider_mm'] = round((min(v.y for v in cfv) - trig_a[1]) * 1000, 1)
    col['trigger_fwd_to_aft_collider_mm'] = round((trig_f[0] - max(v.y for v in cav)) * 1000, 1)
    col['radius_max'] = round(max(math.hypot(v.x, v.z) for v in cav + cfv), 4)
RES['colliders'] = col
R('LF-40 R2 hub colliders: one convex hub collider mesh per prop part (prop_aft_colmesh under prop, prop_fwd_colmesh under prop_fwd), separated from each other '
  'and from fus_engine (whose convex collider ends at its foremost vertex) by planes across the axis; spinner-sized (r <= 0.26), never a blade or disc',
  ok_c and col['aft_to_fwd_mm'] > 0 and col['engine_to_aft_mm'] > 0 and col['radius_max'] <= 0.26, col)
R("LF-40 R2 strike triggers (0.06 m, at each hub plane) >= 0.08 m clear of the OTHER row's hub collider (design 3.2: a trigger never reports the other row)",
  ok_c and col['trigger_aft_to_fwd_collider_mm'] >= 80 and col['trigger_fwd_to_aft_collider_mm'] >= 80, col)
gm = [o.name for o in MESHES if o.name == 'fus_engine' and any(m and m.name == 'gunmetal' for m in o.data.materials)]
R('LF-40 R2 period nose parts gone: no Type 97 empties (muzzle_gun_* / flash_gun_*), no gunmetal (barrels) in fus_engine',
  not any(n in O_ for n in L.REMOVE_EMPTIES) and not gm, dict(gunmetal=gm))
SK = bvh_of([eng_o], {'paint', 'interior'})
mind = 9.0
for sx in (1, -1):
    for yy in (L.CORE_Y[0] + 0.02, (L.CORE_Y[0] + L.CORE_Y[1]) / 2, L.CORE_Y[1] - 0.02):
        for k in range(36):
            az = 2 * math.pi * k / 36
            d = V((math.cos(az), 0, math.sin(az)))
            c = V((sx * L.CORE_X, yy, -0.005 * S.K))
            h = SK.ray_cast(c + d * 0.01, d, 1.0)
            if h[0] is not None:
                mind = min(mind, (h[0] - c).length - L.CAN_R)
RES['cores'] = dict(can_to_skin_min_mm=round(mind * 1000, 1), between_mm=round((2 * L.CORE_X - 2 * L.CAN_R) * 1000, 1))
R('LF-40 R2 turbines: two cores in fire cans (r 0.23 at x +-0.24) with >= 15 mm to the cowl inner skin all round (R0: 20 mm) and >= 15 mm between the cans',
  mind >= 0.015 and 2 * L.CORE_X - 2 * L.CAN_R >= 0.015, RES['cores'])
# ---- R2 attempt 2 exhaust rows (visual review of 83cbf4d: pipe hump through the skin, pipes through the can walls)
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import a6m2_internals as AI_
import a6m2_parts as AP_
from b25h_geom import MeshBuf as MB_


def mb_bvh(mbs):
    vs, fs = [], []
    for m in mbs:
        b0 = len(vs)
        vs += [V(v) for v in m.verts]
        fs += [tuple(i + b0 for i in f['idx']) for f in m.faces]
    return BVHTree.FromPolygons(vs, fs) if fs else None


ex, ok_ex = {}, True
eng_vs = [eng_o.matrix_world @ v.co for v in eng_o.data.vertices]
kd_e = KDTree(len(eng_vs))
for i, v in enumerate(eng_vs):
    kd_e.insert(v, i)
kd_e.balance()
cans = MB_(); LP.turbines(AP_, cans, 0.0)
truss = MB_(); LP.mount_truss_lf40(AP_, truss, S.ENGINE_AFT_Y * S.K + AI_.FIREWALL_SETBACK, S.ENGINE_AFT_Y * S.K + AI_.END_FRAME_SETBACK + 0.03)
oil = MB_(); o_ = AI_.OIL_TANK; AI_.capsule(oil, V(o_['p0']), V(o_['p1']), o_['r'])
SKB = bvh_of([eng_o], {'paint', 'interior'})
geo = {sx: LP.exhaust_geometry(sx) for sx in (1, -1)}
for sx, nm in ((1, 'exhaust_point_R'), (-1, 'exhaust_point_L')):
    g_ = geo[sx]
    lay = g_['layout']
    M_ = lay['M']
    e_ = O_[nm].matrix_world.translation
    allv = [v for k in ('pipe', 'flange', 'lip', 'recess', 'back') for v in g_[k].verts]
    lipv = set(id(v) for v in g_['lip'].verts)
    out_mm = max(-LP.skin_depth(v) for v in allv) * 1000
    pipe_out_mm = max(-LP.skin_depth(v) for k in ('pipe', 'flange') for v in g_[k].verts) * 1000
    miss = sum(1 for v in g_['pipe'].verts[::7] if kd_e.find(v)[2] > 1e-4)
    pb, fb_ = mb_bvh([g_['pipe']]), mb_bvh([g_['flange']])
    other = mb_bvh([geo[-sx]['pipe'], geo[-sx]['flange']])
    hits = {k: len(pb.overlap(t)) + (len(fb_.overlap(t)) if k != 'skin' else 0) for k, t in
            (('cans', mb_bvh([cans])), ('truss', mb_bvh([truss])), ('oil', mb_bvh([oil])), ('other_pipe', other), ('skin', SKB))}
    ex[nm] = dict(off_mm=round((M_ - e_).length * 1000, 2), mouth_depth_mm=round(LP.skin_depth(M_) * 1000, 1), wall_y=round(lay['yw'], 4),
                  worst_outside_skin_mm=round(out_mm, 2), pipe_flange_outside_mm=round(pipe_out_mm, 2), pipe_not_in_fus_engine=miss,
                  overlaps=hits, bend_ratio=round(LP.bend_ratio(sx), 3), cols=lay['cols'], stations=[round(y, 4) for y in lay['stations']])
RES['exhaust'] = ex
R('LF-40 R2 exhaust slots: each mouth centred on its engine IR source empty (<= 5 mm), INSIDE the skin (slot centre >= 25 mm in) in an aft-facing recess front wall',
  all(v['off_mm'] <= 5 and v['mouth_depth_mm'] >= 25 for v in ex.values()), {k: (v['off_mm'], v['mouth_depth_mm']) for k, v in ex.items()})
R('LF-40 R2 exhaust inside the cowl skin (R2 attempt 2): no vertex of pipe, flange, slot lip, cool-air gap, recess or its back layer more than 0.5 mm outside the built skin surface',
  all(v['worst_outside_skin_mm'] <= 0.5 for v in ex.values()), {k: (v['worst_outside_skin_mm'], v['pipe_flange_outside_mm']) for k, v in ex.items()})
R('LF-40 R2 jet pipes clear (R2 attempt 2): 0 intersecting triangle pairs of each pipe + flange with the fire cans (shell + dome) and cores, the mount truss, the oil tank, the other pipe and the cowl skin; pipe built into fus_engine; bend radius >= 1.3 x the section half size',
  all(not any(v['overlaps'].values()) and v['pipe_not_in_fus_engine'] == 0 and v['bend_ratio'] >= 1.3 for v in ex.values()), {k: (v['overlaps'], v['bend_ratio'], v['pipe_not_in_fus_engine']) for k, v in ex.items()})
# the BUILT mesh (catches what the generator view would miss): every dark / sooty vertex of fus_engine on the lower cowl
zone_out = []
me_ = eng_o.data
for pl in me_.polygons:
    if me_.materials[pl.material_index].name not in ('metal_dark', 'exhaust'):
        continue
    for vi in pl.vertices:
        p_ = eng_vs[vi]
        if not (0.96 <= p_.y <= 1.40 and p_.z < 0):
            continue
        zw_ = AP_.body_params(p_.y)[3]
        el = math.degrees(math.atan2(p_.z - zw_, abs(p_.x)))
        if -88 < el < -45:
            d_ = LP.skin_depth(p_)
            if d_ < -0.0005:
                zone_out.append((round(-d_ * 1000, 1), tuple(round(c, 3) for c in p_)))
zone_out.sort(reverse=True)
RES['exhaust_zone_outside'] = dict(count=len(zone_out), worst=zone_out[:5])
R('LF-40 R2 lower cowl, built mesh: no metal_dark / exhaust vertex of fus_engine (y 0.96-1.40, below 45 deg) more than 0.5 mm outside the skin (the attempt-1 jet-pipe hump stood 55 mm out)',
  not zone_out, RES['exhaust_zone_outside'])
# closed recess: rays from outside into the recess, and from inside the cowl at its back layer, must meet a FRONT face first (a back face
# would be culled in game: a see-through hole)
EB_all = bvh_of([eng_o])
back_hits, n_rays = [], 0
GEN_B = mb_bvh([geo[sx_][k_] for sx_ in (1, -1) for k_ in ('pipe', 'flange', 'lip', 'recess', 'back')])


def on_gen(p_):                  # a hit on the exhaust geometry itself (an A6M2 part met on the way, e.g. the chin, is not this row's)
    h_ = GEN_B.find_nearest(p_)
    return h_[0] is not None and h_[3] < 0.002
import random as _rnd
rg = _rnd.Random(7)
for sx in (1, -1):
    g_ = geo[sx]
    def face_pts(mbs):           # a point inside each triangle (never a vertex / edge: a ray at a shared vertex reports any neighbour)
        out = []
        for m_ in mbs:
            for f_ in m_.faces:
                ps = [m_.verts[i] for i in f_['idx']]
                for t_ in range(1, len(ps) - 1):
                    if ((ps[t_] - ps[0]).cross(ps[t_ + 1] - ps[0])).length / 2 >= 4e-6:      # >= 4 mm2: no grazing hit on a sub-mm sliver
                        out.append(ps[0] * 0.4 + ps[t_] * 0.3 + ps[t_ + 1] * 0.3)
        return out
    tg_out = face_pts([g_['recess'], g_['lip']])
    tg_in = face_pts([g_['back']])
    for k in range(300):
        q = tg_out[rg.randrange(len(tg_out))]
        o = q + LP.radial(q) * 0.5 + V((rg.uniform(-0.3, 0.3), rg.uniform(-0.45, 0.1), rg.uniform(-0.2, 0.2)))
        d = (q - o).normalized()
        h = EB_all.ray_cast(o, d, 2.0)
        n_rays += 1
        if h[0] is not None and h[1].dot(d) > 0 and on_gen(h[0]):
            back_hits.append(('out', sx, tuple(round(c, 3) for c in h[0])))
        q = tg_in[rg.randrange(len(tg_in))]
        o = V((sx * 0.42, rg.uniform(0.97, 1.02), rg.uniform(-0.32, -0.22)))     # cowl air: outside the fire cans, inside the skin
        d = (q - o).normalized()
        h = EB_all.ray_cast(o, d, 2.0)
        n_rays += 1
        if h[0] is not None and h[1].dot(d) > 0 and on_gen(h[0]):
            back_hits.append(('in', sx, tuple(round(c, 3) for c in h[0])))
RES['exhaust_rays'] = dict(rays=n_rays, back_face_first=len(back_hits), worst=back_hits[:6])
R('LF-40 R2 exhaust recess closed: rays from outside into each recess and from inside the cowl onto its back layer meet a front face first (no see-through)',
  not back_hits and n_rays >= 1000, RES['exhaust_rays'])
# fire cans closed aft (R2 attempt 2): the can's aft dome is in fus_engine (a vertex on the dome apex)
cap_ok = all(kd_e.find(V((sx * L.CORE_X, L.CORE_Y[0] - 0.005 - L.CAN_CAP, -0.005 * S.K)))[2] < 1e-4 for sx in (1, -1))
oil_gap = min((V(v) - V((sx * L.CORE_X, V(v).y, -0.005 * S.K))).length for sx in (1, -1) for v in oil.verts if L.CORE_Y[0] <= V(v).y <= L.CORE_Y[1]) - L.CAN_R
RES['cans'] = dict(aft_dome=cap_ok, oil_tank_to_can_mm=round(oil_gap * 1000, 1))
R('LF-40 R2 fire cans closed aft by a dome (the jet pipe leaves through the can wall, never across the open can); oil tank clear of both cans',
  cap_ok and oil_gap > 0.0, RES['cans'])
# ---- R2 attempt 2 sensor fairing rows (visual review of 83cbf4d: a 1.2 mm sheet with a lip and a step; a dark triangular hole)
import bmesh as _bm
fz = {}
for nm in ('sensor_fairing_L', 'sensor_fairing_R'):
    o = O_.get(nm)
    if o is None:
        fz[nm] = 'missing'
        continue
    me = o.data
    Mw = o.matrix_world
    y1_ = L.FAIR_Y1 * S.K - 0.001
    bm_ = _bm.new(); bm_.from_mesh(me)
    hs, edge_h = [], []
    for f in bm_.faces:
        if me.materials[f.material_index].name != 'paint':
            continue
        for v in f.verts:
            p_ = Mw @ v.co
            if p_.y < y1_:
                hs.append(-LP.skin_depth(p_, trough=False))
    for e in bm_.edges:
        lf = [f for f in e.link_faces if me.materials[f.material_index].name == 'paint']
        if len(lf) == 1:
            for v in e.verts:
                p_ = Mw @ v.co
                if p_.y < y1_:
                    edge_h.append(abs(LP.skin_depth(p_, trough=True)))      # the edge sits on the skin as built (troughed)
    gl = [f for f in bm_.faces if me.materials[f.material_index].name == 'sensor_glass']
    fr_ = [f for f in bm_.faces if me.materials[f.material_index].name == 'metal_dark']
    bm_.free()
    gm_ = bpy.data.materials.get('sensor_glass')
    col = None
    if gm_ is not None and gm_.use_nodes:
        bs_ = [n for n in gm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
        col = tuple(round(c, 3) for c in bs_[0].inputs['Base Color'].default_value[:3]) if bs_ else None
    fz[nm] = dict(top_max_mm=round(max(hs) * 1000, 2), top_min_mm=round(min(hs) * 1000, 2), edge_off_skin_max_mm=round(max(edge_h) * 1000, 3) if edge_h else None,
                  glass_faces=len(gl), frame_faces=len(fr_), glass_rgb=col)
RES['fairings_flush'] = fz
R(f'LF-40 R2 sensor fairings flush (R2 attempt 2): the top stands -{L.FAIR_MIN_DIP * 1000:.1f} .. {L.FAIR_LIFT * 1000:.1f} mm from the cowl\'s flush surface (panel-line depth) and every open edge of it lies ON the skin as built (<= 0.05 mm): no sheet edge, no step',
  all(isinstance(v, dict) and -(L.FAIR_MIN_DIP * 1000 + 0.1) <= v['top_min_mm'] and v['top_max_mm'] <= L.FAIR_LIFT * 1000 + 0.1 and v['edge_off_skin_max_mm'] is not None and v['edge_off_skin_max_mm'] <= 0.05 for v in fz.values()), fz)
R('LF-40 R2 sensor windows (R2 attempt 2): each window = tinted panes (sensor_glass, base colour not black: max channel >= 0.1) in dark ring frames on a painted face',
  all(isinstance(v, dict) and v['glass_faces'] >= 8 and v['frame_faces'] >= 8 and v['glass_rgb'] is not None and max(v['glass_rgb']) >= 0.1 for v in fz.values()),
  {k: (v['glass_faces'], v['frame_faces'], v['glass_rgb']) if isinstance(v, dict) else v for k, v in fz.items()})
fr = {}
for nm in ('sensor_fairing_L', 'sensor_fairing_R'):
    o = O_.get(nm)
    if o is None:
        fr[nm] = 'missing'; continue
    me = o.data
    liv = me.uv_layers.get('livery')
    pl = [p for p in me.polygons if me.materials[p.material_index].name == 'paint']
    zero = sum(1 for p in pl for li in p.loop_indices if liv.data[li].uv.length < 1e-6)
    fr[nm] = dict(parent=o.parent.name if o.parent else None, paint_faces=len(pl), zero_uv=zero, glass=any(m.name == 'sensor_glass' for m in me.materials),
                  y=[round(min((o.matrix_world @ v.co).y for v in me.vertices), 3), round(max((o.matrix_world @ v.co).y for v in me.vertices), 3)])
RES['fairings'] = fr
R('LF-40 R2 sensor fairings L (IRST) / R (camera + laser) in the cowl troughs under fus_engine, windows in sensor_glass, every paint loop on a real livery UV (borrowed from the trough floor)',
  all(isinstance(v, dict) and v['parent'] == 'fus_engine' and v['zero_uv'] == 0 and v['glass'] and v['paint_faces'] > 10 for v in fr.values()), fr)
# ---------------------------------------------------------------- R3 wings / gear / stores rows (design 15 R3; blender/lf40/check_r3_lf40.py)
R3RES = None
if 'r3' in C:
    import check_r3_lf40 as CR3
    R3RES = CR3.run(dict(R=R, world_tris=g['world_tris'], bvh_of=g['bvh_of'], inside=g['inside'], C=C))
# ---------------------------------------------------------------- R4 cockpit + canopy rows (design 15 R4; blender/lf40/check_r4_lf40.py)
R4RES = None
if 'r4' in C:
    import check_r4_lf40 as CR4
    R4RES = CR4.run(dict(R=R, world_tris=g['world_tris'], bvh_of=g['bvh_of'], C=C))
# ---------------------------------------------------------------- R5 internals / damage rows (design 11, 15 R5; blender/lf40/check_r5_lf40.py)
R5RES = None
if 'r5' in C:
    import check_r5_lf40 as CR5
    R5RES = CR5.run(dict(R=R, C=C))
# ---------------------------------------------------------------- R8 rows (user test of r7b; blender/lf40/check_r8_lf40.py)
R8RES = None
if 'cast' in C['tailhook']:
    import check_r8_lf40 as CR8
    R8RES = CR8.run(dict(R=R, C=C))
else:
    R('R8 hook (user test of r7b): contract tailhook.cast', False, 'r7b contract')
ok = all(r['ok'] for r in rows)
print('[check]', 'LF-40 ALL PASS' if ok else 'LF-40 FAILED', f"{sum(r['ok'] for r in rows)}/{len(rows)}")
if OUT_L:
    json.dump(dict(ok=ok, rows=rows, orientation=g.get("orient"), r2=RES, r3=R3RES, r4=R4RES, r5=R5RES, r8=R8RES), open(OUT_L, 'w'), indent=1, default=str)
