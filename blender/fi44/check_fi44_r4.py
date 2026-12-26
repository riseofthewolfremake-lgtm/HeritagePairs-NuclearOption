"""FI-44 R4 hook / recess checks on the BUILT model (offline, geometry only; docs/fi44_design.md 2.4, 13 R4).

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/check_fi44_r4.py -- --out <json> \
      [--pre <pre-R4 fi44_r1.blend dump .npz>] [--manifest assets/textures_fi44/fi44_atlas_manifest.json]

Rows (PASS / FAIL with numbers; exit 0 always, the caller reads 'ok'):
  H_objects   tailhook (mesh, origin = pivot, parent fus_rear, no rotation), hook_bay, hp_tailhook, tailhook_end, tailhook_cast present
  H_closed    rays from below into the opening (straight up and tilted 30 / 50 deg fore, aft, left, right; arm stowed and deployed): the first
              surface hit is the recess liner / structure or the hook, never an internal part, the inside of the skin or open air (no see-through)
  H_twosided  every liner face of hook_bay has a back face (opposite normal, within 6 mm)
  H_edge      skin cut edge (fus_rear open boundary at the recess) to the liner: every edge vertex within 2 mm (joined, no slit)
  H_intrude   no face of any other object inside the recess volume (internals cut back to the walls, the fuel cell notched)
  H_stowed    stowed arm: inside the belly line (lowest arm point not proud of the skin by more than 3 mm), clearance to liner / ribs / lugs
  H_sweep     arm swept stowed -> deployed in 2 deg steps: no arm vertex inside the fuselage outside the recess, no arm / bay-structure overlap
  H_reach     MEASURED reach: hook end height over the deck at pitch -1 deg .. tail-strike, wheels just touching and at static compression;
              must be <= wire box top - 0.10 m (LF-40 R8 rule) and behind the mains at every pitch; tail-strike angle measured on the mesh.
              Judged on the COUNTED end of the game's line test (review fix 2026-12-18): TailHook.FixedUpdate takes a Linecast hit only when
              hit.distance < hookLength (= |hook pivot -> hookEnd|, TailHook.Awake), but the line starts at the hinge (tailhook_cast, 0.04 m
              over the pivot) and is longer than hookLength, so its last part never catches a wire
  H_mirror    hook objects symmetric about x = 0 within 1 mm
  H_atlas     livery atlas: every paint part except fus_rear has the manifest hash (no island moved); fus_rear texel cells vs the manifest
  H_outline   (with --pre) only the hook zone changed: same object set + the five hook objects; changed vertices only in fus_rear / int_fus_rear,
              all inside the hook zone box
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'me262')):
    if p not in sys.path:
        sys.path.insert(0, p)
import fi44_spec as F

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
PRE = argv[argv.index('--pre') + 1] if '--pre' in argv else None
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAN = argv[argv.index('--manifest') + 1] if '--manifest' in argv else os.path.join(REPO, 'assets', 'textures_fi44', 'fi44_atlas_manifest.json')
ART = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r1.json'), encoding='utf-8'))
TH = ART['tailhook']
O = bpy.data.objects
B, H = F.HOOK_BAY, F.HOOK_ARM
rows, data = [], {}
WIRE_BOX_TOP = 0.06 - 0.02101049 + 0.1584692 / 2      # FleetCarrier1 wire BoxCollider top over the deck (tools/flightmodel/lf40_hook.py)
MARGIN = 0.10


def row(rid, ok, msg, **num):
    rows.append(dict(id=rid, ok=bool(ok), msg=msg, **num))
    print('[fi44 r4 check]', rid, 'PASS' if ok else 'FAIL', msg)


def wverts(o, M=None):
    M = (M or Matrix.Identity(4)) @ o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def mats(o):
    return [m.name if m else '' for m in o.data.materials]


P = V(TH['pivot_blender'])
a_, b_ = TH['bay']['belly_fit']['a'], TH['bay']['belly_fit']['b']
roof = lambda y: a_ + b_ * y + B['depth']
yf, ya, hw = B['y_front'], B['y_aft'], B['half_w']
SWING = TH['stowed_up_deg'] - TH['deployed_deg']                       # Blender: +SWING about +X through the pivot lowers the arm


def arm_rot(deg):
    return Matrix.Translation(P) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-P)


def in_bay(p, m=0.0):
    return abs(p.x) < hw + m and ya - m < p.y < yf + m and p.z < roof(p.y) + m


# ---------------------------------------------------------------------------------------------- objects
need = {'tailhook': 'MESH', 'hook_bay': 'MESH', 'hp_tailhook': 'EMPTY', 'tailhook_end': 'EMPTY', 'tailhook_cast': 'EMPTY'}
bad = [n for n, t in need.items() if n not in O or O[n].type != t]
arm, bay = O.get('tailhook'), O.get('hook_bay')
rot_ok = arm is not None and all(abs(arm.matrix_world.to_3x3()[i][j] - (1.0 if i == j else 0.0)) < 1e-6 for i in range(3) for j in range(3))
piv_ok = arm is not None and (arm.matrix_world.translation - P).length < 1e-4
row('H_objects', not bad and rot_ok and piv_ok and arm.parent.name == 'fus_rear' and bay.parent.name == 'fus_rear'
    and O['tailhook_end'].parent.name == 'tailhook' and (O['tailhook_end'].matrix_world.translation - V(TH['end_stowed_blender'])).length < 1e-3,
    f'missing {bad}; arm origin at the pivot {piv_ok}, arm axes = aircraft axes {rot_ok}; parents fus_rear; end = pivot + length along the arm',
    arm_tris=sum(len(p.vertices) - 2 for p in arm.data.polygons), bay_tris=sum(len(p.vertices) - 2 for p in bay.data.polygons))
if bad:
    json.dump(dict(ok=False, rows=rows), open(OUT, 'w'), indent=1)
    raise SystemExit(0)

# ---------------------------------------------------------------------------------------------- one BVH of every mesh (world), face -> (object, material)
SKIP = {'stab_L', 'stab_R'}                                              # collider-source copies of the visible stab (no renderer in Unity)


def scene_bvh(arm_deg=0.0):
    vs, fs, tag = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in SKIP or o.name.startswith('stock_'):
            continue
        Mx = arm_rot(arm_deg) if o.name == 'tailhook' else Matrix.Identity(4)
        w = wverts(o, Mx)
        off = len(vs)
        vs += w
        ms = mats(o)
        for p in o.data.polygons:
            fs.append([off + i for i in p.vertices])
            tag.append((o.name, ms[p.material_index] if ms else ''))
    return BVHTree.FromPolygons(vs, fs), tag


def first_hits(arm_deg):
    bvh, tag = scene_bvh(arm_deg)
    leaks, n, hits = [], 0, {}
    dirs = [V((0, 0, 1))]
    for ang in (30, 50):
        t = math.radians(ang)
        for d in (V((0, math.sin(t), math.cos(t))), V((0, -math.sin(t), math.cos(t))), V((math.sin(t), 0, math.cos(t))), V((-math.sin(t), 0, math.cos(t)))):
            dirs.append(d)
    m = 0.004
    for y in np.linspace(ya + m, yf - m, 60):
        zb = a_ + b_ * y
        for x in np.linspace(-hw + m, hw - m, 9):
            tgt = V((x, y, zb - 0.002))                                  # a point just under the opening plane
            for d in dirs:
                org = tgt - d * 1.5
                n += 1
                loc, nrm, idx, dist = bvh.ray_cast(org, d, 3.0)
                if idx is None:
                    leaks.append(('open air', tuple(round(c, 3) for c in tgt), tuple(round(c, 2) for c in d)))
                    continue
                ob, mt = tag[idx]
                hits[ob] = hits.get(ob, 0) + 1
                if ob in ('hook_bay', 'tailhook'):
                    continue
                if ob == 'fus_rear' and mt == 'me262_skin' and nrm.dot(d) < 0 and not in_bay(loc, -0.002):
                    continue                                             # the outer skin round the opening (tilted rays clipping the edge)
                leaks.append((f'{ob}:{mt}', tuple(round(c, 3) for c in loc), tuple(round(c, 2) for c in d)))
    return n, leaks, hits


cl = {}
for name, deg in (('stowed', 0.0), ('deployed', SWING)):
    n, leaks, hits = first_hits(deg)
    cl[name] = dict(rays=n, leaks=len(leaks), examples=leaks[:5], first_hit_objects=hits)
row('H_closed', all(v['leaks'] == 0 for v in cl.values()), 'rays into the opening: ' + '; '.join(f'{k}: {v["rays"]} rays, {v["leaks"]} see-through {v["examples"][:2]}' for k, v in cl.items()),
    closed=cl)

# ---------------------------------------------------------------------------------------------- two-sided liner
bm_ = bay.data
bms = mats(bay)
Mb = bay.matrix_world
liner = [(Mb @ p.center, (Mb.to_3x3() @ p.normal).normalized()) for p in bm_.polygons if bms[p.material_index] == 'inner']
cent = np.array([tuple(c) for c, _ in liner])
nrms = np.array([tuple(n) for _, n in liner])
single = 0
for i in range(len(liner)):
    dd = np.linalg.norm(cent - cent[i], axis=1)
    cand = np.where((dd < 0.006) & (nrms @ nrms[i] < -0.99))[0]
    single += len(cand) == 0
row('H_twosided', single == 0 and len(liner) > 0, f'{len(liner)} liner faces, {single} without a back face', liner_faces=len(liner), single=single)

# ---------------------------------------------------------------------------------------------- skin cut edge to the liner
fr = O['fus_rear']
me = fr.data
Mf = fr.matrix_world
ec = {}
for p in me.polygons:
    for ek in p.edge_keys:
        ec[ek] = ec.get(ek, 0) + 1
bverts = {i for ek, c in ec.items() if c == 1 for i in ek}
edge_pts = [Mf @ me.vertices[i].co for i in bverts]
edge_pts = [p for p in edge_pts if ya - 0.01 < p.y < yf + 0.01 and abs(p.x) < hw + 0.01 and p.z < roof(p.y)]
lin_bvh = BVHTree.FromPolygons(wverts(bay), [list(p.vertices) for p in bm_.polygons if bms[p.material_index] == 'inner'])
gaps = [lin_bvh.find_nearest(p)[3] for p in edge_pts]
row('H_edge', len(edge_pts) > 20 and max(gaps) <= 0.002, f'{len(edge_pts)} open skin-edge vertices at the recess, worst distance to the liner {1000 * max(gaps):.2f} mm (limit 2)',
    edge_vertices=len(edge_pts), worst_mm=round(1000 * max(gaps), 2))

# ---------------------------------------------------------------------------------------------- nothing else inside the recess volume
intr = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name in ('tailhook', 'hook_bay') or o.name in SKIP:
        continue
    M = o.matrix_world
    ms = mats(o)
    k = 0
    for p in o.data.polygons:
        c = M @ p.center
        if in_bay(c, -0.003) and c.z > a_ + b_ * c.y + 0.003:
            k += 1
    if k:
        intr[o.name] = k
row('H_intrude', not intr, f'faces of other objects inside the recess volume: {intr}', intruding=intr, tank_notch=TH['internals_cut'].get('tank_notch'))

# ---------------------------------------------------------------------------------------------- stowed arm
skin_bvh = BVHTree.FromPolygons(wverts(fr), [list(p.vertices) for p in me.polygons if mats(fr)[p.material_index] == 'me262_skin'])
pre_skin = {}


def belly(x, y):
    """the skin under (x, y) as it was BEFORE the cut: the fitted line inside the opening, the real skin elsewhere"""
    if abs(x) < hw and ya < y < yf:
        return a_ + b_ * y
    h = skin_bvh.ray_cast(V((x, y, -3.0)), V((0, 0, 1)))
    return h[0].z if h[0] is not None else None


aw = wverts(arm)
low = min(p.z - (a_ + b_ * p.y) for p in aw)
struct_faces = [list(p.vertices) for p in bm_.polygons if bms[p.material_index] != 'gear_metal']          # liner + structure, pin excluded
bay_bvh = BVHTree.FromPolygons(wverts(bay), struct_faces)
clear = min(bay_bvh.find_nearest(p)[3] for p in aw if abs(p.x) <= H['boss_half'] + 1e-4 or (p - P).length > H['boss_r'] + 0.02)
row('H_stowed', low >= -0.003 and clear >= 0.004, f'stowed: lowest arm point {1000 * low:+.1f} mm vs the belly line (>= -3), nearest liner / rib / lug {1000 * clear:.1f} mm (>= 4)',
    lowest_mm=round(1000 * low, 1), clearance_mm=round(1000 * clear, 1))

# ---------------------------------------------------------------------------------------------- sweep
arm_faces = [list(p.vertices) for p in arm.data.polygons]
sweep_bad, ov_bad = [], []
for deg in np.arange(0.0, SWING + 1e-6, 2.0):
    w = wverts(arm, arm_rot(deg))
    k = 0
    for p in w:
        if in_bay(p, 0.001):
            continue
        zb = belly(p.x, p.y)
        if zb is not None and p.z > zb + 0.001 and ya - 0.3 < p.y < yf + 0.3:
            k += 1
    if k:
        sweep_bad.append((round(float(deg), 1), k))
    ov = BVHTree.FromPolygons(w, arm_faces).overlap(bay_bvh)
    if ov:
        ov_bad.append((round(float(deg), 1), len(ov)))
row('H_sweep', not sweep_bad and not ov_bad, f'arm swept 0..{SWING:.1f} deg in 2 deg steps: vertices inside the fuselage outside the recess {sweep_bad[:6]}; arm / bay-structure overlaps {ov_bad[:6]}')

# ---------------------------------------------------------------------------------------------- reach on the mesh
def lowest(o):
    w = wverts(o)
    i = int(np.argmin([p.z for p in w]))
    return w[i]


wheels = {n: lowest(O[n]) for n in ('gear_main_L_wheel', 'gear_main_R_wheel', 'gear_nose_wheel')}
main_c = (wheels['gear_main_L_wheel'] + wheels['gear_main_R_wheel']) / 2
nose_c = wheels['gear_nose_wheel']
CG = O[F.ROOT_NAME].matrix_world.translation
mass = 6458.9
share_n = (CG.y - main_c.y) / (nose_c.y - main_c.y)
comp = {'touching': (0.0, 0.0), 'static': ((1 - share_n) * mass * 9.81 / (2 * 600000.0), share_n * mass * 9.81 / 250000.0)}
end_dep = arm_rot(SWING) @ O['tailhook_end'].matrix_world.translation
cast_w = O['tailhook_cast'].matrix_world.translation.copy()             # TailHook.hinge (fus_rear, does not turn with the arm)
hook_len = (end_dep - P).length                                          # TailHook.hookLength = |hook (pivot) -> hookEnd|
line_s = min(1.0, hook_len / (end_dep - cast_w).length)                  # hits beyond this share of the hinge -> hookEnd line are not counted
end_cnt = cast_w + (end_dep - cast_w) * line_s                           # the counted end of the line
arm_dep = wverts(arm, arm_rot(SWING))
low_dep = min(arm_dep, key=lambda p: p.z)


def pitch(p, th, about):
    return about + Matrix.Rotation(math.radians(th), 3, 'X') @ (p - about)


def deck(th, cm, cn):
    return min(pitch(main_c + V((0, 0, cm)), th, main_c).z, pitch(nose_c + V((0, 0, cn)), th, main_c).z)


# tail strike: nose-up pitch about the main contact until the first airframe point (gear, hook, stores-free) reaches the deck
excl = ('gear_', 'tailhook', 'hook_bay', 'stab_L', 'stab_R', 'well_')
ts = {}
for k, (cm, cn) in comp.items():
    best = (90.0, None)
    zc = main_c.z + cm
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(excl) or o.name.startswith('stock_'):
            continue
        for p in wverts(o):
            dy = main_c.y - p.y
            if dy > 0.05:
                a = math.degrees(math.atan2(p.z - zc, dy))
                if a < best[0]:
                    best = (a, o.name, round(p.y, 3), round(p.z, 3))
    ts[k] = best
th_ts = min(ts['touching'][0], ts['static'][0])
pitches = [round(x, 2) for x in np.arange(-1.0, ts['touching'][0] + 1e-6, 0.5)] + [round(ts['touching'][0], 2)]
reach = []
for k, (cm, cn) in comp.items():
    for th in pitches:
        dz = deck(th, cm, cn)
        e = pitch(end_dep, th, main_c)
        ec = pitch(end_cnt, th, main_c)
        lp = pitch(low_dep, th, main_c)
        reach.append(dict(case=k, pitch=th, end_h=round(e.z - dz, 4), counted_end_h=round(ec.z - dz, 4), lowest_h=round(lp.z - dz, 4),
                          end_behind_mains=round(pitch(main_c, th, main_c).y - ec.y, 3)))
worst = max(r['counted_end_h'] for r in reach)
worst_geom = max(r['end_h'] for r in reach)
behind = min(r['end_behind_mains'] for r in reach)
data['reach'] = dict(rows=reach, tail_strike=ts, wheels={k: [round(c, 4) for c in v] for k, v in wheels.items()}, compression=comp,
                     end_deployed=[round(c, 4) for c in end_dep], counted_end_deployed=[round(c, 4) for c in end_cnt], hook_length=round(hook_len, 4),
                     line_length=round((end_dep - cast_w).length, 4), counted_share=round(line_s, 4),
                     lowest_deployed=[round(c, 4) for c in low_dep], wire_box_top=round(WIRE_BOX_TOP, 4), margin=MARGIN)
row('H_reach', worst <= WIRE_BOX_TOP - MARGIN and behind > 0.5,
    f'counted hook end (hinge -> hookEnd line cut at hookLength {hook_len:.3f} of {(end_dep - cast_w).length:.3f} m) over the deck, pitch -1 .. tail strike '
    f'{ts["touching"][0]:.2f} deg (static {ts["static"][0]:.2f}; first contact {ts["touching"][1]}): worst {worst:+.3f} m (geometric end {worst_geom:+.3f}) '
    f'(limit {WIRE_BOX_TOP - MARGIN:+.3f} = wire box top {WIRE_BOX_TOP:.3f} - {MARGIN}); end at least {behind:.2f} m behind the mains',
    worst_end_h=round(worst, 4), worst_end_geom_h=round(worst_geom, 4), tail_strike_deg=round(ts['touching'][0], 2),
    tail_strike_static_deg=round(ts['static'][0], 2), min_behind_mains=round(behind, 3))

# ---------------------------------------------------------------------------------------------- mirror
mir = 0.0
for o in (arm, bay):
    w = np.array([tuple(p) for p in wverts(o)])
    from mathutils.kdtree import KDTree
    kd = KDTree(len(w))
    for i, p in enumerate(w):
        kd.insert(p, i)
    kd.balance()
    for p in w:
        mir = max(mir, kd.find((-p[0], p[1], p[2]))[2])
row('H_mirror', mir < 1e-3, f'tailhook + hook_bay mirror about x = 0 within {1000 * mir:.2f} mm')

# ---------------------------------------------------------------------------------------------- atlas
import atlas_guard as AG
man = json.load(open(MAN, encoding='utf-8'))
mp = dict(man['parts'])
cur = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or 'me262_skin' not in mats(o) or o.name not in mp:
        continue
    si = mats(o).index('me262_skin')
    d_ = o.data.uv_layers.active.data
    pts = [(d_[li].uv[0], d_[li].uv[1]) for p in o.data.polygons if p.material_index == si for li in p.loop_indices]
    h, n = AG.part_hash(pts)
    cur[o.name] = dict(hash=h, n=n, cells=AG.part_cells(pts))
moved = sorted(k for k in cur if cur[k]['hash'] != mp[k]['hash'])
cov = AG.coverage(cur['fus_rear']['cells'], AG.decode_cells(mp['fus_rear']['cells'])) if 'fus_rear' in cur else (0, 0)
data['atlas'] = dict(parts_checked=len(cur), moved=moved, fus_rear_cover=[round(c, 4) for c in cov])
row('H_atlas', moved == ['fus_rear'] or not moved, f'{len(cur)} paint parts vs the installed manifest: hash changed {moved} (expected: fus_rear only, the opening); '
    f'fus_rear texel cells: {100 * cov[0]:.1f} % of the model in the manifest, {100 * cov[1]:.1f} % of the manifest present (Unity guard rule 99 / 95)',
    moved=moved, fus_rear_cover=[round(c, 4) for c in cov])

# ---------------------------------------------------------------------------------------------- outline regression vs the pre-R4 model
if PRE:
    z = np.load(PRE, allow_pickle=True)
    pre = {k[2:]: z[k] for k in z.files if k.startswith('v:')}
    now = {o.name: np.array([tuple(p) for p in wverts(o)]) for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices)}
    new_objs = sorted(set(now) - set(pre))
    gone = sorted(set(pre) - set(now))
    zone_lo = np.array([-hw - 0.15, ya - 0.15, a_ + b_ * yf - 0.15])
    zone_hi = np.array([hw + 0.15, yf + 0.15, roof(ya) + 0.15])
    changed, outside = {}, {}
    for n in sorted(set(pre) & set(now)):
        A_, B_ = pre[n], now[n]
        if A_.shape == B_.shape and np.abs(A_ - B_).max() < 1e-5:
            continue
        sa = {tuple(r) for r in np.round(A_, 4)}
        sb = {tuple(r) for r in np.round(B_, 4)}
        diff = np.array(sorted((sa - sb) | (sb - sa)))
        changed[n] = len(diff)
        out_ = diff[np.any((diff < zone_lo) | (diff > zone_hi), axis=1)] if len(diff) else diff
        if len(out_):
            outside[n] = [list(map(float, r)) for r in out_[:4]]
    # R5 (2026-12-20): the R5 damage internals are R5's own change, judged by check_fi44_r5.py R5_outline against the pre-R5 dump; here they are
    # left out (new R5 objects, the two Jumo cores they replace, the rebuilt int_fus_nose), so this row still guards the R4 hook zone alone
    r5o = set(ART.get('r5', {}).get('objects', {})) | set(ART.get('r5', {}).get('removed', []))
    # ENG2 (2026-12-24): the fans and nozzles are ENG2's own change, judged by check_fi44_eng2.py against the pre-ENG2 blend
    if getattr(F, 'ENG2', False):
        r5o |= {f'{n}_{s}' for n in ('fan_face', 'fan_blur', 'nozzle', 'nozzle_ring') for s in 'LR'}
    new_objs = [n for n in new_objs if n not in r5o]; gone = [n for n in gone if n not in r5o]
    changed = {k: v for k, v in changed.items() if k not in r5o}; outside = {k: v for k, v in outside.items() if k not in r5o}
    ok = not gone and set(new_objs) <= {'tailhook', 'hook_bay'} and set(changed) <= {'fus_rear', 'int_fus_rear'} and not outside
    data['outline'] = dict(new=new_objs, gone=gone, changed=changed, outside_zone=outside, zone=[zone_lo.tolist(), zone_hi.tolist()])
    row('H_outline', ok, f'vs the pre-R4 model: new mesh objects {new_objs}, gone {gone}, changed {changed} (vertex positions), changed outside the hook zone '
        f'{ {k: len(v) for k, v in outside.items()} } (zone x +-{hw + 0.15:.2f}, y {ya - 0.15:.2f}..{yf + 0.15:.2f})')

ok = all(r['ok'] for r in rows)
json.dump(dict(ok=ok, rows=rows, data=data, contract=TH), open(OUT, 'w', encoding='utf-8'), indent=1, default=str)
print('[fi44 r4 check]', 'ALL PASS' if ok else 'FAIL', len(rows), 'rows ->', OUT)
