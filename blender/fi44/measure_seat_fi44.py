"""FI-44 round 0 (offline, decision D3): the stock ejection seat + stock pilot figure under the ACCEPTED Me 262 r8h hood, on the real meshes.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/fi44/measure_seat_fi44.py -- <r0 dir>

Inputs: the Me 262 r8h blend (read only, never saved; run_fi44.py checks its hash before and after) and the stock seat / figure geometry
relative to the helmetCamPoint from the LF-40 R0 extract (study\\lf40\\r0\\stock_geom.npz + stock_facts.json, made by
tools/lf40_r0_stock_facts.py from the user's install; the builds put helmetCamPoint on the cockpit eye, A6M2Build.cs:1238-1241).

For the Me 262 eye and the eye lowered by 0 .. 100 mm (D3 allows 30-60 mm; seat, figure and eye move together, canopy outline fixed):
  1. canopy clearance of the head and of the seat headbox: nearest distance to the hood / windscreen / rear glazing (glass + frames);
     negative = the point is above the glazing (through it). A point counts as under the glazing when a ray straight up meets it;
  2. the floor: seat points inside the main-wheel well (a ray up meets the well roof well_main) and seat points below the fuselage
     skin (a ray down does not meet the root skin); clearance of the seat bottom to the well roof;
  3. the ejection path (rail = stock nozzle.up, 1.5 m, EjectionSeat.cs:7, 88-102): first FIXED object (windscreen, rear glazing,
     fuselage root) any seat / head vertex meets; the hood is jettisoned first so it does not count, but its hit is reported;
  4. the over-nose angle (opaque fuselage / windscreen frame ahead of the eye, |x| < 0.12 m) against the Me 262 eye.
Writes <r0 dir>/seat.json. Me 262 cockpit parts (ck_*) are NOT obstacles: the FI-44 replaces that cockpit (design 6.2).
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
R0 = os.path.abspath(argv[0]) if argv else r'C:\Users\User\nuclearoption-ref\study\fi44\r0'
LF40_R0 = r'C:\Users\User\nuclearoption-ref\study\lf40\r0'
G = np.load(os.path.join(LF40_R0, 'stock_geom.npz'))
FACTS = json.load(open(os.path.join(LF40_R0, 'stock_facts.json')))
O = bpy.data.objects
NEED = 0.015                       # design 6.1: >= 15 mm head and headbox clearance to the closed hood
EYE0 = Vector(O['pilot_eye'].matrix_world.translation)
RAIL = Vector(FACTS['ejection']['rail_dir_blender']).normalized()
RAIL_LEN = FACTS['ejection']['rail_len']
CANOPY = ['canopy_hood', 'canopy_windscreen', 'canopy_rear']
FIXED = ['canopy_windscreen', 'canopy_rear', 'root']
DROPS = [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10]


def bvh_of(names, glass_only=False):
    Vs, Fs, off = [], [], 0
    for n in names:
        o = O[n]
        me = o.data
        Mw = o.matrix_world
        Vs += [Mw @ v.co for v in me.vertices]
        for p in me.polygons:
            if glass_only and me.materials[p.material_index].name != 'glass':
                continue
            Fs.append([i + off for i in p.vertices])
        off += len(me.vertices)
    return BVHTree.FromPolygons(Vs, Fs)


BV = {n: bvh_of([n]) for n in CANOPY + ['root', 'well_main', 'fus_nose']}
CAN = bvh_of(CANOPY)
SEAT0 = np.asarray(G['seat'], float)
FIG0 = np.asarray(G['fig'], float)
HEAD_MIN_Z = FACTS['figure']['head_top_above_eye'] - 0.30      # head / helmet points: within 0.30 m of the head top
FB = FACTS['figure']


def pts(arr, eye):
    return [Vector(eye) + Vector(p) for p in arr]


def canopy_clear(P):
    """min signed clearance to the canopy (glass + frames); through points negative. Only points above the sill (z > 0.45)."""
    worst, worst_p, n_through = 9.0, None, 0
    for v in P:
        if v.z < 0.45:
            continue
        loc, nrm, i, d = CAN.find_nearest(v)
        if loc is None:
            continue
        under = CAN.ray_cast(v, Vector((0, 0, 1)), 3.0)[0] is not None
        s = d if under else -d
        if not under:
            n_through += 1
        if s < worst:
            worst, worst_p = s, v
    return worst, worst_p, n_through


def floor(P):
    in_well, below_skin, d_well = 0, 0, 9.0
    for v in P:
        h = BV['well_main'].ray_cast(v, Vector((0, 0, 1)), 0.6)
        if h[0] is not None and h[3] < 0.6 and v.z < -0.05:
            in_well += 1
        dn = BV['root'].ray_cast(v, Vector((0, 0, -1)), 3.0)
        if dn[0] is None:
            below_skin += 1
        loc, nrm, i, d = BV['well_main'].find_nearest(v)
        if loc is not None and v.z > loc.z:
            d_well = min(d_well, d)
    return in_well, below_skin, d_well


def ejection(P):
    """vertices above the sill that start under the glazing; first hit along the rail per object (contacts < 2 mm = start contacts,
    reported as 'start_contacts')."""
    first, start = {}, {}
    for v in P:
        if v.z < 0.45 or CAN.ray_cast(v, Vector((0, 0, 1)), 3.0)[0] is None:
            continue
        for n in CANOPY + ['root']:
            h = BV[n].ray_cast(v, RAIL, RAIL_LEN)
            if h[0] is not None:
                if h[3] < 0.002:
                    start[n] = start.get(n, 0) + 1
                else:
                    first[n] = min(first.get(n, 9.0), h[3])
    fixed = {n: round(d, 3) for n, d in first.items() if n in FIXED}
    return dict(hits_m=[(n, round(d, 3)) for n, d in sorted(first.items(), key=lambda kv: kv[1])], fixed_hits=fixed, start_contacts=start, clear=not fixed)


def overnose(eye):
    """largest depression angle (deg below the horizon) of a clear straight-ahead ray from the eye in the x = eye.x plane: rays through
    glass are clear; the first ray that meets opaque fuselage / nose skin or a windscreen frame face ends the scan."""
    opaque = [bvh_of(['root']), bvh_of(['fus_nose'])]
    o = O['canopy_windscreen']; me = o.data; Mw = o.matrix_world
    fr = BVHTree.FromPolygons([Mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons if me.materials[p.material_index].name != 'glass'])
    opaque.append(fr)
    a = 0.0
    while a < 45.0:
        d = Vector((0, math.cos(math.radians(a)), -math.sin(math.radians(a))))
        if any(b.ray_cast(eye + d * 0.05, d, 8.0)[0] is not None for b in opaque):
            return round(a - 0.1, 1)
        a += 0.1
    return 45.0


rows = []
for dz in DROPS:
    eye = EYE0 - Vector((0, 0, dz))
    seat = pts(SEAT0, eye)
    head = [v for v, p in zip(pts(FIG0, eye), FIG0) if p[2] > HEAD_MIN_Z]
    fig_all = pts(FIG0, eye)
    hs, hp, hn = canopy_clear(head)
    ss, sp, sn = canopy_clear(seat)
    iw, bs, dw = floor(seat)
    iwf, bsf, _ = floor(fig_all)
    ej = ejection(seat + head)
    r = dict(drop_mm=round(dz * 1000), eye=[round(c, 4) for c in eye], head_clear_mm=round(hs * 1000, 1), head_worst=[round(c, 3) for c in hp] if hp else None,
             head_through_pts=hn, headbox_clear_mm=round(ss * 1000, 1), headbox_worst=[round(c, 3) for c in sp] if sp else None, headbox_through_pts=sn,
             seat_pts_in_main_well=iw, seat_pts_below_skin=bs, seat_to_well_roof_mm=round(dw * 1000, 1), figure_pts_in_main_well=iwf,
             ejection=ej, overnose_deg=overnose(eye),
             canopy_ok=hs >= NEED and ss >= NEED)
    rows.append(r)
    print('[fi44 seat]', json.dumps({k: r[k] for k in ('drop_mm', 'head_clear_mm', 'headbox_clear_mm', 'headbox_worst', 'seat_pts_in_main_well', 'seat_to_well_roof_mm', 'overnose_deg', 'canopy_ok')}), 'eject', ej['hits_m'][:3])

grid = []
for dy in (0.0, 0.05, 0.10, 0.15, 0.20):
    for dz in (0.0, 0.03, 0.06, 0.09, 0.12):
        eye = EYE0 + Vector((0, dy, -dz))
        hs, _, _ = canopy_clear([v for v, p in zip(pts(FIG0, eye), FIG0) if p[2] > HEAD_MIN_Z])
        ss, sp, _ = canopy_clear(pts(SEAT0, eye))
        iw, bs, dw = floor(pts(SEAT0, eye))
        grid.append(dict(fwd_mm=round(dy * 1000), drop_mm=round(dz * 1000), head_clear_mm=round(hs * 1000, 1), headbox_clear_mm=round(ss * 1000, 1),
                         headbox_worst=[round(c, 3) for c in sp] if sp else None, seat_pts_in_main_well=iw, overnose_deg=overnose(eye)))
        print('[fi44 seat grid]', json.dumps(grid[-1]))

seat_lo = (SEAT0 + np.array(EYE0)).min(0)
res = dict(
    method=__doc__.strip().splitlines()[0], me262_eye=[round(c, 4) for c in EYE0], need_mm=NEED * 1000, rail_dir=list(RAIL), rail_len=RAIL_LEN,
    stock=dict(headbox_top_above_eye=FB['seat_top_above_eye'], head_top_above_eye=FB['head_top_above_eye'], seat_bounds_rel_eye=FB['seat_bounds_rel_eye'],
               seat_bottom_z_at_me262_eye=round(float(seat_lo[2]), 4)),
    canopy_crown_z=round(max((O['canopy_hood'].matrix_world @ v.co).z for v in O['canopy_hood'].data.vertices), 4),
    well_roof_z=round(max((O['well_main'].matrix_world @ v.co).z for v in O['well_main'].data.vertices), 4),
    rows=rows, grid_fwd_x_drop=grid)
ok = [r for r in rows if r['canopy_ok']]
res['smallest_drop_canopy_ok_mm'] = ok[0]['drop_mm'] if ok else None
res['d3_choice'] = next((r['drop_mm'] for r in rows if 30 <= r['drop_mm'] <= 60 and r['canopy_ok']), None)
os.makedirs(R0, exist_ok=True)
json.dump(res, open(os.path.join(R0, 'seat.json'), 'w'), indent=1)
print('[fi44 seat] smallest drop with >= 15 mm:', res['smallest_drop_canopy_ok_mm'], 'mm; D3 choice', res['d3_choice'])
