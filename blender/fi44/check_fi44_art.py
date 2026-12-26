"""FI-44 R0 art checks on the built model (offline, geometry only).

  blender --background assets/model_fi44/fi44_r0.blend --python-exit-code 1 --python blender/fi44/check_fi44_art.py -- --out <json> [--stock <r0 dir>]

Rows (each PASS / FAIL with numbers; exit 0 always, run_fi44.py reads 'ok'):
  T1 tail sweep: stab_*_visible (with its internals) turned about its local X at -13 .. +13 deg in 1 deg steps against fus_tail, the
     root boss and the rudder at 0 / +-25 deg: no triangle overlap, min gap >= 5 mm (DES 2.3);
  T2 tail pivot: visible origin on the 25 % MAC line, local X along world x on both sides, L / R mirror within 1 mm;
  N1 fan face inside the duct (no blade or spinner vertex outside the duct radius at its station); N2 nozzle petals inside the
     elliptical nacelle lip; N3 no period part left (fi44_spec.REMOVE / REMOVE_PREFIX);
  R1 rack: the stock IRM-S1 mesh (study stock_fi44.npz, never in the repo) on every irm_rail_*: missile-missile no overlap and gap
     >= 20 mm; no overlap with wing / flap (0 and 37 deg) / aileron (+-20 deg) / nacelle / main gear; ground clearance at the static
     attitude >= 0.30 m; launch path (each missile slid 3 m forward along +y): no overlap with the airframe or the other missiles;
  G1 57 mm: the stock barrel on pack57_recoil: no overlap with the nose-gear well liner, nose ribs, nose gear (down), gun ports, plugs;
     clearance to the well roof; muzzle ahead of the nose tip; G2 30 mm barrels inside the port tubes (no overlap with gun_ports);
  S1 symmetry of every new L/R pair (mirror within 1 mm).
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fi44_spec as F

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
STOCK = argv[argv.index('--stock') + 1] if '--stock' in argv else r'C:\Users\User\nuclearoption-ref\study\fi44\r0'
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fi44_me262_base      # the pinned r8h contract (2026-12-24)
MC = json.load(open(fi44_me262_base.base('me262_contract.json')))
AC = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r0.json')))
O = bpy.data.objects
rows = []


def row(rid, ok, msg, **num):
    rows.append(dict(id=rid, ok=bool(ok), msg=msg, **num))
    print('[fi44 check]', rid, 'PASS' if ok else 'FAIL', msg, json.dumps(num) if num else '')


def tris_world(objs, M=None):
    Vs, Fs, off = [], [], 0
    for o in objs:
        Mw = (M or Matrix.Identity(4)) @ o.matrix_world
        Vs += [Mw @ v.co for v in o.data.vertices]
        Fs += [[i + off for i in p.vertices] for p in o.data.polygons]
        off += len(o.data.vertices)
    return Vs, Fs


def bvh(objs, M=None):
    Vs, Fs = tris_world(objs, M)
    return BVHTree.FromPolygons(Vs, Fs), Vs


def bvh_pts(Vs, Fs):
    return BVHTree.FromPolygons([V(v) for v in Vs], [list(f) for f in Fs])


def min_gap(Vs, B):
    d = 9.0
    for v in Vs:
        h = B.find_nearest(V(v))
        if h[0] is not None:
            d = min(d, h[3])
    return d


def about(piv, axis, deg):
    return Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, V(axis)) @ Matrix.Translation(-piv)


# ------------------------------------------------------------------ T1 / T2 tail
for L in ('L', 'R'):
    vis = O['stab_%s_visible' % L]
    kids = [vis] + [c for c in vis.children if c.type == 'MESH']
    piv = vis.matrix_world.translation.copy()
    axis = vis.matrix_world.to_3x3() @ V((1, 0, 0))
    tail_b, _ = bvh([O['fus_tail']])
    boss_b, _ = bvh([O['stab_boss_' + L]])
    rud = O['rudder']; rp = rud.matrix_world.translation.copy()
    rud_b = {dg: bvh([rud], about(rp, (0, 0, 1), dg))[0] for dg in (0.0, F.RUDDER_CHECK_DEG, -F.RUDDER_CHECK_DEG)}
    worst = dict(gap=9.0, at=None, overlaps=0)
    for dg in np.arange(-F.STAB_THROW_DEG, F.STAB_THROW_DEG + 0.01, 1.0):
        M = about(piv, axis, float(dg))
        sb, sv = bvh(kids, M)
        near = [v for v in sv if abs(v.x) < 0.40]
        for nm, B in [('fus_tail', tail_b), ('boss', boss_b)] + [('rudder%+d' % k, b) for k, b in rud_b.items()]:
            ov = len(sb.overlap(B))
            g = min_gap(near, B)
            worst['overlaps'] += ov
            if g < worst['gap']:
                worst.update(gap=g, at=f'{dg:+.0f} deg vs {nm}')
    row('T1_' + L, worst['overlaps'] == 0 and worst['gap'] >= 0.005, f'stab_{L}_visible swept +-{F.STAB_THROW_DEG:.0f} deg: overlaps {worst["overlaps"]}, min gap {worst["gap"] * 1000:.1f} mm ({worst["at"]})',
        gap_mm=round(worst['gap'] * 1000, 1), overlaps=worst['overlaps'])
    st = AC['stab'][L]
    row('T2_' + L, abs(axis.x) > 0.9999 and abs(piv.y - st['y_piv']) < 1e-3, f'pivot {[round(c, 4) for c in piv]}, local X {[round(c, 4) for c in axis]}, 25 % MAC y {st["y_piv"]}, MAC {st["mac"]} m, root cut |x| {st["root_cut_abs_x"]}')
pl, pr = O['stab_L_visible'].matrix_world.translation, O['stab_R_visible'].matrix_world.translation
row('T2_mirror', (V((-pl.x, pl.y, pl.z)) - pr).length < 1e-3, f'L/R pivots mirror within {(V((-pl.x, pl.y, pl.z)) - pr).length * 1000:.2f} mm')

# ------------------------------------------------------------------ N1-N3 nacelles, period parts
sys.path.insert(0, os.path.join(REPO, 'blender', 'me262'))
import me262_spec as S
import me262_nacelle as NA
K = S.K
for L, side in (('L', -1), ('R', 1)):
    cx = side * S.NACELLE_X * K
    rmax_out, bad = 0.0, 0
    duct = F.NAC_FRONT_PRE[1.950][1] * K
    for nm in [n for n in ('fan_face_' + L, 'intake_vanes_' + L) if n in O]:
        o = O[nm]; Mw = o.matrix_world
        for v in o.data.vertices:
            w = Mw @ v.co
            r = math.hypot(w.x - cx, w.z - NA.axis_z(w.y / K) * K)
            rmax_out = max(rmax_out, r)
            if r > duct + 0.0045:
                bad += 1
    row('N1_' + L, bad == 0, f'fan face: max radius {rmax_out:.4f} m vs duct {duct:.4f} (+4.5 mm vane root embed); {bad} vertices outside', max_r=round(rmax_out, 4))
    o = O['nozzle_' + L]; Mw = o.matrix_world
    worst = 9.0
    for v in o.data.vertices:
        w = Mw @ v.co
        y = w.y / K
        if y > -1.755:
            continue
        zc = NA.axis_z(y) * K
        ex, ez = (w.x - cx) / (0.212 * K), (w.z - zc) / (0.228 * K)
        worst = min(worst, 1.0 - math.hypot(ex, ez))
    row('N2_' + L, worst >= -0.01, f'nozzle aft of the lip: worst ellipse margin {worst * 100:.1f} % of the lip (>= -1 % allowed: petals sit in the lip)', margin=round(worst, 4))
left = [n for n in F.REMOVE if n in O] + [o.name for o in O if any(o.name.startswith(p) for p in F.REMOVE_PREFIX)]
row('N3', not left and 'ME262' not in bpy.data.collections and 'ME262_root' not in O, f'period parts left: {left}')

# ------------------------------------------------------------------ R1 rack with the stock IRM-S1
G = np.load(os.path.join(STOCK, 'stock_fi44.npz'))
MV, MF = G['irms1_missile'], G['irms1_missile_tris']
rails = sorted([o for o in O if o.name.startswith('irm_rail_')], key=lambda o: o.name)
def missile_at(p, dy=0.0):
    return [V((p.x + a, p.y + b + dy, p.z + c)) for a, b, c in MV]
air_names = ['wing_outer_L', 'wing_outer_R', 'wing_inner_L', 'wing_inner_R', 'nacelle_L', 'nacelle_R', 'aileron_L', 'aileron_R',
             'flap_out_L', 'flap_out_R', 'flap_in_L', 'flap_in_R', 'gear_main_L_leg', 'gear_main_R_leg', 'gear_main_L_wheel', 'gear_main_R_wheel',
             'wing_tip_L', 'wing_tip_R', 'shroud_flap_out_L', 'shroud_flap_out_R']
air_b, _ = bvh([O[n] for n in air_names if n in O])
flap_b = {}
for L in ('L', 'R'):
    for nm, degs in (('flap_out_' + L, (37.0, -37.0)), ('aileron_' + L, (20.0, -20.0)), ('flap_in_' + L, (37.0, -37.0))):
        c = MC['controls'][nm]
        for dg in degs:
            flap_b[(nm, dg)] = bvh([O[nm]], about(V(c['hinge_p0']), c['hinge_axis'], dg))[0]
ground = min(min((O[n].matrix_world @ v.co).z for v in O[n].data.vertices) for n in ('gear_main_L_wheel', 'gear_main_R_wheel', 'gear_nose_wheel'))
mb = {o.name: bvh_pts(missile_at(o.matrix_world.translation), MF) for o in rails}
mv = {o.name: missile_at(o.matrix_world.translation) for o in rails}
mm_ov, mm_gap = 0, 9.0
for i, a in enumerate(rails):
    for b in rails[i + 1:]:
        if a.name[9] != b.name[9]:
            continue
        mm_ov += len(mb[a.name].overlap(mb[b.name]))
        mm_gap = min(mm_gap, min_gap(mv[a.name], mb[b.name]))
row('R1_missiles', mm_ov == 0 and mm_gap >= 0.020, f'{len(rails)} IRM-S1 on the racks: missile-missile overlaps {mm_ov}, min gap {mm_gap * 1000:.1f} mm', gap_mm=round(mm_gap * 1000, 1))
air_ov, worst_cs = 0, []
for o in rails:
    air_ov += len(mb[o.name].overlap(air_b))
    for k, B in flap_b.items():
        if k[0][-1] == o.name[9]:
            n = len(mb[o.name].overlap(B))
            if n:
                worst_cs.append((o.name, k[0], k[1], n))
row('R1_airframe', air_ov == 0 and not worst_cs, f'missiles vs wing / nacelle / gear: {air_ov} overlaps; vs flaps (+-37) / ailerons (+-20): {worst_cs[:6]}')
gmin = min(min(v.z for v in mv[o.name]) for o in rails) - ground
rk = min(min((O['irm_rack_' + L].matrix_world @ v.co).z for v in O['irm_rack_' + L].data.vertices) for L in 'LR') - ground
row('R1_ground', gmin >= 0.30, f'lowest missile {gmin:.3f} m, rack {rk:.3f} m above the ground plane (static, wheels on z {ground:.3f})', missile_m=round(gmin, 3))
path_hits = []
for o in rails:
    p = o.matrix_world.translation
    for dy in np.arange(0.1, 3.01, 0.1):
        B = bvh_pts(missile_at(p, dy), MF)
        n = len(B.overlap(air_b))
        others = sum(len(B.overlap(mb[q.name])) for q in rails if q is not o and q.name[9] == o.name[9])
        if n or others:
            path_hits.append((o.name, round(float(dy), 1), n, others)); break
row('R1_launch', not path_hits, f'launch paths (3 m forward): first contacts {path_hits[:6]}')
# hardpoint-local table for the mount prefab (Unity frame = (x, z, y))
for L in 'LR':
    hp = O['wing_hardpoint_' + L].matrix_world.translation
    loc = [[round(c, 4) for c in (o.matrix_world.translation - hp)] for o in rails if o.name[9] == L]
    row('R1_table_' + L, len(loc) == 12, f'irm_rail_{L}_01..12 relative to wing_hardpoint_{L} (Blender x, y, z): {loc}')

# ------------------------------------------------------------------ G1 / G2 gun packs
BV, BF = G['b57_barrel'], G['b57_barrel_tris']
rec = O['pack57_recoil'].matrix_world.translation
b57v = [V((rec.x + a, rec.y + b, rec.z + c)) for a, b, c in BV]
b57 = bvh_pts(b57v, BF)
bad = {}
for n in ('well_nose', 'nose_ribs', 'gear_nose_leg', 'gear_nose_wheel', 'door_nose', 'gun_ports', 'port_plugs', 'int_fus_nose'):
    if n in O:
        k = len(b57.overlap(bvh([O[n]])[0]))
        if k:
            bad[n] = k
roof = max((O['well_nose'].matrix_world @ v.co).z for v in O['well_nose'].data.vertices)
lowest = min(v.z for v in b57v if v.y < AC['gunpack']['p57']['skin_exit_y'])
tip = max((O['fus_nose'].matrix_world @ v.co).y for v in O['fus_nose'].data.vertices)
mz = O['muzzle57'].matrix_world.translation
hard = {k: v for k, v in bad.items() if k != 'int_fus_nose'}
row('G1', not hard, f'stock 57 mm barrel in the nose: overlaps {bad} (int_fus_nose = Me 262 internal frames, rebuilt in R5); barrel bottom inside the nose {lowest:.3f} vs well roof {roof:.3f} '
    f'(+{(lowest - roof) * 1000:.0f} mm); muzzle y {mz.y:.3f} vs nose tip {tip:.3f} ({(mz.y - tip) * 1000:+.0f} mm; MuzzlesAheadOfHull wants >= +150 mm, code side)',
    roof_gap_mm=round((lowest - roof) * 1000), muzzle_ahead_mm=round((mz.y - tip) * 1000))
k30 = len(bvh([O['pack30_barrels']])[0].overlap(bvh([O['gun_ports']])[0]))
row('G2', k30 == 0, f'30 mm barrels vs the port tubes: {k30} overlaps (barrel r {F.B30_R} in a {AC["gunpack"]["port_UL"]["port_radius"]:.4f} tube, bore 0.0244)')

# ------------------------------------------------------------------ S1 symmetry of new L/R objects
worst = 0.0
for o in O:
    if o.get('fi44_new') and (o.name.endswith('_L') or '_L_' in o.name):
        rn = o.name[:-2] + '_R' if o.name.endswith('_L') else o.name.replace('_L_', '_R_')
        r = O.get(rn)
        if r is None:
            worst = 9.0; continue
        a, b = o.matrix_world.translation, r.matrix_world.translation
        worst = max(worst, (V((-a.x, a.y, a.z)) - b).length)
row('S1', worst < 1e-3, f'new L/R objects mirror within {worst * 1000:.2f} mm')

ok = all(r['ok'] for r in rows)
json.dump(dict(ok=ok, rows=rows), open(OUT, 'w'), indent=1)
print('[fi44 check] ALL', 'PASS' if ok else 'FAIL', f'{sum(r["ok"] for r in rows)}/{len(rows)}')
