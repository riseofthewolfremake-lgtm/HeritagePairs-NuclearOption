"""FI-44 R3 checks on the built model: fitted ejection seat, glass cockpit, jettison frames (offline, geometry only, read only).

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/check_fi44_r3.py -- --out <json>
          [--before <fi44_r1.blend of the round before>]

The stock figure / joystick / throttle come from the user's export at run time (study\\lf40\\r0\\stock_geom.npz, blender/lf40/r0_stock.py).
Rows: S1 seat to closed canopy (whole seat; headbox table by piece), S2 seat out of the main-wheel well, S3 recess tub to the stowed wheels,
S4 seat against cockpit parts, S5 figure against the cockpit, S6 ejection sweep (stock rail), C1 eye sees every display, C2 stick / throttle
sweep, C3 everything inside the hull and under the glass, C4 no hole from the eye, C5 over-nose angle, C6 left / right symmetry of the shell,
C7 no period part left, K1 canopy meshes unchanged, K2 canopy frames, K3 cord strips end in the bows. Writes <json> and <json>.npz (centre-line section for the sheet).
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(REPO, 'blender', 'lf40')]
import fi44_spec as F  # noqa: E402
import r0_stock as RS  # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
BEFORE = argv[argv.index('--before') + 1] if '--before' in argv else None
O = bpy.data.objects
AC = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r1.json')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fi44_me262_base      # the pinned r8h contract (2026-12-24)
MC = json.load(open(fi44_me262_base.base('me262_contract.json')))
R3 = AC['r3']
EYE = V(R3['eye'])
rows, num = [], {}


def fl(x):
    return x.item() if hasattr(x, 'item') else str(x)


def row(rid, ok, msg, **n):
    n = json.loads(json.dumps(n, default=fl)); rows.append(dict(id=rid, ok=bool(ok), msg=msg, **n)); print('[fi44 r3]', rid, 'PASS' if ok else 'FAIL', msg, json.dumps(n, default=fl))


def vf(names, M=None, mats=None, skip=None):
    Vs, Fs, off = [], [], 0
    for n in names:
        o = O[n]; Mw = (M or Matrix()) @ o.matrix_world
        Vs += [Mw @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            mn = o.data.materials[p.material_index].name if o.data.materials else ''
            if (mats and mn not in mats) or (skip and mn in skip):
                continue
            Fs.append([i + off for i in p.vertices])
        off += len(o.data.vertices)
    return Vs, Fs


def bv(names, **k):
    return BVHTree.FromPolygons(*vf(names, **k))


def samples(names):
    """vertices + edge thirds + face centres"""
    P = []
    for n in names:
        o = O[n]; Mw = o.matrix_world; c = [Mw @ v.co for v in o.data.vertices]; P += c
        for e in o.data.edges:
            a, b = c[e.vertices[0]], c[e.vertices[1]]; P += [a.lerp(b, 0.333), a.lerp(b, 0.667)]
        P += [Mw @ p.center for p in o.data.polygons]
    return P


CAN = ['canopy_hood', 'canopy_windscreen', 'canopy_rear']
can = bv(CAN + ['canopy_mdc']); rear = bv(['canopy_rear']); hood = bv(['canopy_hood'])
G = np.load(r'C:\Users\User\nuclearoption-ref\study\lf40\r0\stock_geom.npz')
FIG = [V(p) + EYE for p in G['fig'].astype(float)]; FT = [list(map(int, t)) for t in G['fig_tris']]
fig = BVHTree.FromPolygons(FIG, FT)
CK_ = [n for n in R3['cockpit'] if n in O and O[n].type == 'MESH']

# ------------------------------------------------------------------ S1 seat to canopy
SP = samples(['ejection_seat'])


def clear(p):
    loc, _, _, d = can.find_nearest(p)
    under = can.ray_cast(p, V((0, 0, 1)), 3.0)[0] is not None
    return d if under else -d


zone = {'headbox, pad, plates (z >= 0.66)': lambda p: p.z >= 0.66, 'top face (z >= 0.915)': lambda p: p.z >= 0.915, 'back face (y <= -0.80, z >= 0.66)': lambda p: p.y <= -0.80 and p.z >= 0.66,
        'side plates (|x| >= 0.12, z >= 0.66)': lambda p: abs(p.x) >= 0.12 and p.z >= 0.66, 'shoulder level (0.45 <= z < 0.66)': lambda p: 0.45 <= p.z < 0.66}
tab = {}
for k, fn in zone.items():
    c = [(clear(p), p) for p in SP if fn(p)]
    m = min(c, key=lambda t: t[0]); tab[k] = dict(min_mm=round(m[0] * 1000, 1), at=[round(v, 3) for v in m[1]], points=len(c))
grid = []
for y in (-0.70, -0.74, -0.78, -0.82):
    for x in (0.0, 0.07, 0.13):
        q = [clear(p) for p in SP if p.z >= 0.66 and abs(p.y - y) <= 0.02 and abs(abs(p.x) - x) <= 0.035]
        if q:
            grid.append([x, y, round(min(q) * 1000, 1)])
num['headbox_clearance'] = tab; num['headbox_grid_x_y_mm'] = grid
worst = min(t['min_mm'] for t in tab.values())
row('S1', worst >= F.R3_CLEAR * 1000, 'every seat point to the closed canopy (glass + frames), all under it', min_mm=worst, zones={k: v['min_mm'] for k, v in tab.items()}, stock_headbox_mm=-75.1)
head = min(clear(p) for p in FIG if p.z > 0.70)
row('S1b', head >= 0.015, 'stock helmet to the closed canopy', min_mm=round(head * 1000, 1))

# ------------------------------------------------------------------ S2 / S3 well
tub = O['well_seat_tub']; tb = [tub.matrix_world @ v.co for v in tub.data.vertices]
TB = BVHTree.FromPolygons(tb, [list(p.vertices) for p in tub.data.polygons])
smin = min(p.z for p in SP)
below = [p for p in SP if p.z < -0.072 and TB.ray_cast(p, V((0, 0, -1)), 1.0)[0] is None]
well = bv(['well_main']); ov = len(BVHTree.FromPolygons(*vf(['ejection_seat'])).overlap(well))
row('S2', not below and ov == 0, 'the seat is inside the recess tub, none of it in the wheel well', seat_bottom_z=round(smin, 4), tub_bottom_z=round(min(v.z for v in tb), 4), points_in_well=len(below), overlaps_well=ov)


def desc(o):
    r = [o]
    for c in o.children:
        r += desc(c)
    return r


gap = 9.0; hit = 0
for L in ('L', 'R'):
    g = MC['gear']['gear_main_%s_leg' % L]; p = V(g['pivot']); ax = V(g['retract_axis_world'])
    obs = [o.name for o in desc(O['gear_main_%s_leg' % L]) if o.type == 'MESH']
    for s in np.linspace(0.3, 1.0, 15):
        M = Matrix.Translation(p) @ Matrix.Rotation(math.radians(g['retract_deg'] * s), 4, ax) @ Matrix.Translation(-p)
        Vs, Fs = vf(obs, M=M); B = BVHTree.FromPolygons(Vs, Fs)
        hit += len(B.overlap(TB))
        for v in Vs:
            r = TB.find_nearest(v, 0.3)
            if r[0] is not None:
                gap = min(gap, r[3])
row('S3', gap >= F.R3_WHEEL_CLEAR and hit == 0, 'recess tub to the main gear over the last 70 % of the retraction', min_mm=round(gap * 1000, 1), overlaps=hit)
for n in ('root',):
    r_ = BVHTree.FromPolygons(*vf(['ejection_seat'])); a_, b_ = vf([n])
    num['seat_root_contact'] = [[round(v, 3) for v in sum((a_[i] for i in b_[y]), V()) / len(b_[y])] for x, y in r_.overlap(bv([n]))][:6]
    print('seat/root', num['seat_root_contact'])
for n in ('well_ribs', 'int_root', 'root'):
    if n in O and O[n].type == 'MESH':
        num.setdefault('tub_overlaps', {})[n] = len(TB.overlap(bv([n])))
lo, hi = [min(v[k] for v in tb) for k in range(3)], [max(v[k] for v in tb) for k in range(3)]
fl_ = 0.017                                                    # the flange rim round the tub top; the ribs end in the tub wall (1 mm weld)
deep = [v for v in (O['well_ribs'].matrix_world @ q.co for q in O['well_ribs'].data.vertices) if abs(v.x) < hi[0] - fl_ - 0.003 and lo[1] + 0.012 < v.y < hi[1] - fl_ - 0.003 and v.z > lo[2] + 0.004]
row('S3b', not num['tub_overlaps']['int_root'] and not num['tub_overlaps']['root'] and not deep, 'recess tub clear of the fuselage and its structure; the well ribs end in its walls', ribs_inside=len(deep), **num['tub_overlaps'])

# ------------------------------------------------------------------ S4 / S5 seat, figure, cockpit
SB = BVHTree.FromPolygons(*vf(['ejection_seat']))
o4 = {n: len(SB.overlap(bv([n]))) for n in CK_}
g4 = min(bv([n]).find_nearest(p)[3] for n in ('ck_consoles', 'ck_tub', 'ck_panel') for p in [O['ejection_seat'].matrix_world @ v.co for v in O['ejection_seat'].data.vertices])
row('S4', not any(o4.values()), 'seat free of every cockpit part (so it can leave)', overlaps={k: v for k, v in o4.items() if v}, min_gap_mm=round(g4 * 1000, 1))
o5 = {}
for n in CK_ + ['ejection_seat'] + CAN:
    pr = fig.overlap(bv([n]))
    if pr:
        c = [sum((FIG[i] for i in FT[a]), V()) / 3 for a, _ in pr]
        o5[n] = dict(pairs=len(pr), z=[round(min(p.z for p in c), 3), round(max(p.z for p in c), 3)], y=[round(min(p.y for p in c), 3), round(max(p.y for p in c), 3)])
num['figure_overlaps'] = o5
bad5 = [n for n in o5 if n not in ('ck_tub', 'ejection_seat')]
kn = [p for p in FIG if p.y > -0.30 and p.z > 0.05]
kp = min(bv(['ck_panel', 'ck_coaming', 'ck_bezel']).find_nearest(p)[3] for p in kn)
row('S5', not bad5, 'stock figure: hands, knees and arms free of panel, consoles, coaming, combiner, canopy (shins pass the floor as on every stock aircraft fitted here)', bad=bad5, knees_hands_to_panel_mm=round(kp * 1000, 1))

# ------------------------------------------------------------------ S6 ejection sweep
RAIL = V((-0.0244, 0.2303, 0.9728)).normalized()
grp = {'head and torso': [], 'arms': [], 'legs': []}
for t in FT:
    c = sum((FIG[i] for i in t), V()) / 3
    grp['legs' if (c.z < 0.30 and c.y > -0.38 and abs(c.x) < 0.25) or c.z < 0.10 else 'arms' if abs(c.x) > 0.25 or c.y > -0.36 else 'head and torso'].append(t)
SV, SF = vf(['ejection_seat'])
OB = {n: bv([n]) for n in ['canopy_windscreen', 'canopy_rear', 'root', 'ck_panel', 'ck_bezel', 'ck_coaming', 'ck_combiner', 'ck_combiner_glass', 'ck_consoles', 'ck_details']}
sweep, where = {}, {}
for tag, d in (('stock rail', RAIL), ('vertical', V((0, 0, 1)))):
    for who, (a, b) in [('seat', (SV, SF))] + [(g, (FIG, t)) for g, t in grp.items()]:
        first = {}
        for k in range(0, 76):
            s = 0.02 * k
            B = BVHTree.FromPolygons([p + d * s for p in a], b)
            for n, t in OB.items():
                if n not in first and B.overlap(t):
                    first[n] = round(s, 2)
                    h = B.overlap(t); q = [sum((a[i] for i in b[x]), V()) / len(b[x]) for x, _ in h]
                    where['%s / %s / %s' % (tag, who, n)] = [[round(min(c[k] for c in q), 3) for k in range(3)], [round(max(c[k] for c in q), 3) for k in range(3)]]
        sweep[tag + ' / ' + who] = first
num['ejection_sweep_first_contact_m'] = sweep; num['ejection_contact_start_position'] = where
print('where', {k: v for k, v in where.items() if 'legs' not in k})
row('S6', set(sweep['stock rail / seat']) <= {'canopy_rear'} and set(sweep['stock rail / head and torso']) <= {'canopy_rear'}, 'ejection along the stock rail, 1.5 m travel: seat, head and torso meet nothing but the rear glazing (which therefore leaves with the hood: canopy_rear_eject); first contact per part', **sweep)

# ------------------------------------------------------------------ C1 displays from the eye
SC = O['ck_screen']; Mw = SC.matrix_world
block = bv([n for n in CK_ if n not in ('ck_screen', 'ck_combiner_glass')])
extra = {}
for nm, mesh in (('ck_stick', 'fighter1_joystick'), ('ck_throttles', 'fighter1_throttle')):
    m = RS.read_mesh(os.path.join(RS.AR, 'Mesh', mesh + '.asset'))
    extra[nm] = (RS.u2b(m['pos']), [list(map(int, t)) for t in m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)])
c1 = {}
for tag, e in (('eye', EYE), ('eye 40 mm lower', EYE - V((0, 0, 0.04)))):
    for k, p in enumerate(SC.data.polygons):
        q = [Mw @ SC.data.vertices[i].co for i in p.vertices]; see = tot = 0
        facing = (Mw.to_3x3() @ p.normal).dot(q[0] - e) < 0
        for u in np.linspace(0.03, 0.97, 15):
            for v in np.linspace(0.03, 0.97, 15):
                t = q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v); d = t - e; tot += 1
                L_ = d.length - 0.002; d.normalize()
                hit_ = block.ray_cast(e, d, L_)[0] is not None
                for n, (P, T) in extra.items():
                    pass
                see += facing and not hit_
        c1['%s %s' % (tag, AC['r3']['log']['displays'][k]['name'])] = round(100.0 * see / tot, 1)
row('C1', min(c1.values()) >= 95, 'share of each display the pilot sees (%)', **c1)

# ------------------------------------------------------------------ C2 controls
res2 = {}
others = [n for n in CK_ if n != 'ck_throttle_arm'] + ['ejection_seat'] + CAN
TR = {n: bv([n]) for n in others}
for nm, (P, T) in extra.items():
    org = V(O[nm].matrix_world.translation)
    PV = [V(p) for p in P]
    poses = [(a, b) for a in (-9, 0, 9) for b in (-9, 0, 9)] if nm == 'ck_stick' else [(a, 0) for a in (0, -2, -4, -6.5)]
    worst_g, hits = 9.0, {}
    for a, b in poses:
        R = Matrix.Translation(org) @ Matrix.Rotation(math.radians(a), 4, 'X') @ Matrix.Rotation(math.radians(b), 4, 'Y')
        W = [R @ p for p in PV]; B = BVHTree.FromPolygons(W, T)
        for n, t in TR.items():
            h = B.overlap(t)
            if h:
                cc = [sum((W[i] for i in T[x]), V()) / 3 for x, _ in h]
                hits.setdefault(n, [0, 0, 0]); hits[n][0] += len(h); hits[n][1] = round(min(c.z for c in cc), 3); hits[n][2] = round(max(c.z for c in cc), 3)
        up = [w for w, p in zip(W, PV) if w.z > 0.30]
        for n in ('ejection_seat', 'ck_panel', 'ck_tub', 'ck_coaming', 'ck_bezel'):
            for w in up[::3]:
                worst_g = min(worst_g, TR[n].find_nearest(w)[3])
    res2[nm] = dict(hits=hits, grip_gap_mm=round(worst_g * 1000, 1))
num['controls'] = res2
row('C2', not any(res2[k]['hits'] for k in res2) and min(r['grip_gap_mm'] for r in res2.values()) >= 8, 'stick +-9 deg both axes with corners, throttle 0 .. 6.5 deg forward: no contact, grip gap to seat / panel / walls', **res2)
arm = O['ck_throttle_arm']; org = V(O['ck_throttles'].matrix_world.translation); ha = 0
for a in np.linspace(-6.5, 0, 7):
    M = Matrix.Translation(org) @ Matrix.Rotation(math.radians(a), 4, 'X') @ Matrix.Translation(-org)
    B = BVHTree.FromPolygons(*vf(['ck_throttle_arm'], M=M)); ha += sum(len(B.overlap(TR[n])) for n in ('ck_consoles', 'ck_details', 'ck_tub'))
row('C2b', ha == 0, 'throttle arm free in its console slot over the travel', overlaps=ha)

# ------------------------------------------------------------------ C3 inside hull / glass
root = O['root']
skin = [n for n in ('root', 'fus_nose', 'fus_rear') if n in O and O[n].type == 'MESH']
SK = bv(skin + CAN)
out3 = {}
for n in CK_ + ['ejection_seat']:
    c = 0; w3 = None
    for v in O[n].data.vertices:
        p = O[n].matrix_world @ v.co
        s_ = 1 if p.x >= 0 else -1
        if all(SK.ray_cast(p, V(d).normalized(), 4.0)[0] is None for d in ((s_, 0.02, 0.01), (0.001, 0.0, 1), (s_, 0.0, 1))):
            c += 1; w3 = [round(x, 3) for x in p]
    if c:
        out3[n] = [c, w3]
ovg = {}
for n in CK_:
    a_, b_ = vf([n]); h = BVHTree.FromPolygons(a_, b_).overlap(can)
    if h:
        c = [sum((a_[i] for i in b_[x]), V()) / len(b_[x]) for x, _ in h]
        ovg[n] = [len(h), [round(min(q[k] for q in c), 3) for k in range(3)], [round(max(q[k] for q in c), 3) for k in range(3)]]
row('C3', not out3 and not any(ovg.values()), 'every cockpit part inside the fuselage skin / under the glass, none cuts the canopy', outside=out3, cuts={k: v for k, v in ovg.items() if v})

# ------------------------------------------------------------------ C4 holes: rays from the eye below the sill, first face met must be front-facing
ALLN = [o.name for o in O if o.type == 'MESH' and o.name not in ('ejection_seat_col', 'stab_L', 'stab_R') and not o.name.endswith('_colmesh') and not o.hide_render]
Vs, Fs = [], []; own = []
for n in ALLN:
    a, b = vf([n], skip=('glass', 'sightglass')); off = len(Vs); Vs += a; Fs += [[i + off for i in f] for f in b]; own += [n] * len(b)
ALL = BVHTree.FromPolygons(Vs, Fs)
leak, back = [], {}
for az in range(-180, 180, 4):
    for el in range(-88, 8, 4):
        d = V((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        o_, tr, seen = EYE.copy(), 0, None
        while tr < 12:
            loc, nrm, i, dist = ALL.ray_cast(o_, d, 12.0)
            if loc is None:
                break
            if nrm.dot(d) < 0:
                seen = own[i]; break
            back[own[i]] = back.get(own[i], 0) + 1; o_ = loc + d * 1e-4; tr += 1
        if seen is None or seen.startswith(('well_', 'gear_', 'int_')):
            leak.append([az, el, seen])
sill = [l for l in leak if l[1] <= -30]
print('leaks', sill)
num['rays'] = dict(no_front_face=len(leak), below_30deg=sill[:20], back_faces_passed=back)
row('C4', not sill, 'no look-through from the eye down into the well, structure or outside (4 deg ray grid)', leaks_below_30=len(sill), back_faces=back)

# ------------------------------------------------------------------ C5 over-nose
op = [bv(['root']), bv(['fus_nose']), bv(['canopy_windscreen'], skip=('glass',)), bv(['ck_coaming', 'ck_panel', 'ck_bezel']), ]
a = 0.0
while a < 45 and not any(b.ray_cast(EYE + V((0, math.cos(math.radians(a)), -math.sin(math.radians(a)))) * 0.05, V((0, math.cos(math.radians(a)), -math.sin(math.radians(a)))), 8.0)[0] is not None for b in op):
    a += 0.1
row('C5', a - 0.1 >= 4.9, 'view over the nose, coaming included (accepted Me 262: 5.0 deg)', deg=round(a - 0.1, 1))

# ------------------------------------------------------------------ C6 / C7
sym = {}
for n in ('ck_tub', 'ck_panel', 'ck_coaming', 'ck_combiner', 'ejection_seat', 'ejection_seat_col', 'well_seat_tub'):
    P = np.array([O[n].matrix_world @ v.co for v in O[n].data.vertices])
    sym[n] = round(abs(P[:, 0].max() + P[:, 0].min()) * 1000, 2)
row('C6', max(sym.values()) <= 1.0, 'left / right extent symmetry (mm)', **sym)
per = [o.name for o in O if o.name.startswith(('gauge_', 'ck_revi', 'ck_armour', 'ck_seat')) or 'pedal' in o.name or o.name == 'tac_screen']
row('C7', not per, 'no period cockpit part and no pedal left', left=per)
tris = {n: sum(len(p.vertices) - 2 for p in O[n].data.polygons) for n in CK_ + ['ejection_seat', 'ejection_seat_col', 'well_seat_tub']}
num['tris'] = tris; open_ = {}
import bmesh  # noqa: E402
for n in CK_ + ['ejection_seat', 'ejection_seat_col', 'well_seat_tub']:
    if n == 'ck_screen':
        continue
    bm = bmesh.new(); bm.from_mesh(O[n].data); open_[n] = sum(1 for e in bm.edges if len(e.link_faces) == 1); bm.free()
row('C8', not any(open_.values()), 'every new part is a closed shell (no one-sided sheet)', open_edges={k: v for k, v in open_.items() if v}, tris=sum(tris.values()))

# ------------------------------------------------------------------ K canopy
if BEFORE:
    with bpy.data.libraries.load(BEFORE) as (src, dst):
        dst.objects = [n for n in src.objects if n in CAN]
    diff = {}
    for o in dst.objects:
        n = o.name.split('.')[0]
        a, b = O[n].data, o.data
        diff[n] = round(max((v.co - w_.co).length for v, w_ in zip(a.vertices, b.vertices)) * 1000, 4) if len(a.vertices) == len(b.vertices) else 'count'
    row('K1', all(v == 0 for v in diff.values()) and len(diff) == 3, 'canopy meshes identical to the round before (mm)', **diff)
par = {n: (O[n].parent.name if O[n].parent else None) for n in ('canopy_eject', 'hoodMount', 'hoodHinge', 'canopy_hood', 'canopy_rear_eject', 'canopy_rear', 'canopy_windscreen')}
rt = {n: round(math.degrees(O[n].matrix_world.to_euler().x) + math.degrees(O[n].matrix_world.to_euler().z), 3) for n in ('canopy_eject', 'canopy_rear_eject')}
row('K2', par['hoodMount'] == 'canopy_eject' and par['canopy_rear'] == 'canopy_rear_eject' and par['canopy_hood'] == 'hoodHinge' and not any(rt.values()), 'jettison frames over the hood and the rear glazing, identity axes', parents=par, turn_deg=rt)

# K3: every cord end sits at or in a bow, never in mid air (LF-40 review 1)
fr = bv(['canopy_hood'], skip=('glass',)); k3 = []
for a_, b_ in AC['r3']['log']['mdc']['ends']:
    for e_ in (a_, b_):
        k3.append(round(fr.find_nearest(V(e_))[3] * 1000, 2))
gl = bv(['canopy_hood'], mats=('glass',)); Mm = O['canopy_mdc'].matrix_world
gp = min(gl.find_nearest(Mm @ v.co)[3] for v in O['canopy_mdc'].data.vertices)
row('K3', max(k3) <= 6.0 and gp >= 0.0005 and O['canopy_mdc'].parent.name == 'canopy_hood', 'cord strips: all six ends at a bow frame face (mm), clear of the glass', ends_mm=k3, glass_gap_mm=round(gp * 1000, 2))

# ------------------------------------------------------------------ section for the sheet
secs = {}
bpy.context.view_layer.update()


def cut(P, T_, x):
    segs = []
    for f in T_:
        q = [P[i] for i in f]; pt = []
        for a_, b_ in zip(q, q[1:] + q[:1]):
            if (a_.x - x) * (b_.x - x) < 0:
                t = (x - a_.x) / (b_.x - a_.x); c = a_.lerp(b_, t); pt.append((c.y, c.z))
        if len(pt) >= 2:
            segs.append((*pt[0], *pt[1]))
    return np.array(segs) if segs else np.zeros((0, 4))


for x in (0.0005, 0.1255):
    for n in ALLN:
        a_, b_ = vf([n]); s_ = cut(a_, b_, x)
        if len(s_):
            secs['%s|%s' % (x, n)] = s_
    secs['%s|FIGURE' % x] = cut(FIG, FT, x)
np.savez(OUT + '.npz', **secs)
ok = all(r['ok'] for r in rows)
json.dump(dict(ok=ok, rows=rows, numbers=num), open(OUT, 'w'), indent=1, default=fl)
print('[fi44 r3]', 'ALL PASS' if ok else 'FAIL: ' + ','.join(r['id'] for r in rows if not r['ok']))
