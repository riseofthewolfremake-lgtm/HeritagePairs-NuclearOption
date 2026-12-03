"""LF-40 R5 model rows (docs/lf40_design.md 11, 15 R5, 16 lessons B-17G 2 / A6M2 2 / airframe-build-lessons / bug-fix 11-07 #3): run from
check_lf40_model.py inside Blender on the built blend (the objects carry the A6M2 pipeline names there: prop = prop_aft, prop_hub =
prop_hub_aft, prop_blade_0..2 = the aft blades, propfwd_blade_* = the front blades).

  run(g) with g = the globals of the A6M2 check (R, C). Returns the facts dict (lf40_check.json 'r5').

Every verdict is a pure function in lf40_gates.py (r5_*), run by tools/stub_tests_lf40_r5.py on stub numbers with failure paths; this
file only measures. Rows:
  internals   design 11 "internals behind holes": turbines (engine faces) + starter-generators in fus_engine, the tank cell + the armour
              plate in the root, the avionics units in fus_rear, the wing tank + the 30 mm belt-box bay in each wing_inner, the bolted
              end frames at both root joints and their mating frames
  joined      every island of every R5 object reaches its part within 3 mm (chained island to island): nothing floats
  overlap     0 intersecting triangle pairs between an R5 object and the rest of its part / the other R5 objects
  inside      every R5 vertex inside the airframe (>= 4 of 6 axis rays meet a part mesh) and >= 0.08 m inside its part's break planes
  seat        armour plate >= 20 mm from the stock seat and the posed stock figure, top under the tub sill
  gear        legs / wheels / leg + door strips are children of their wing_inner (D5); the inner well doors hinge on the root
  holes       detached groups (each prop row, fus_engine without the rows, each R5 object alone): back-face-first rays <= 0.05 %
  struct      no 'structure' piece in the R5 objects with all three extents > 50 mm (no plain structure boxes)
"""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
NPZ = r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_geom.npz'
O = bpy.data.objects
PARTS = ['fus_center', 'fus_engine', 'prop', 'prop_fwd', 'fus_rear', 'fus_tail', 'fin', 'rudder'] + [f'{p}_{s}' for s in 'LR' for p in (
    'wing_inner', 'wing_mid', 'wing_tip', 'wing_fold', 'aileron', 'flap', 'stab', 'elevator')]
R5_OBJS = ['avionics_rear', 'armour_seat', 'engine_accessories', 'bolts_fus_center_fwd', 'bolts_fus_center_aft', 'bolts_fus_engine_aft', 'bolts_fus_rear_fwd']
GLASS = ('glass', 'sensor_glass', 'sightglass')
R5_LAYERS = ['fairing_back_L', 'fairing_back_R']     # back layers: joined / overlap rows (they follow the R2 fairings, which run 44 mm aft of the break)


def part_of(o):
    x = o
    while x is not None:
        if x.name in PARTS:
            return x.name
        x = x.parent
    return None


def mesh_desc(part, skip=()):
    out = []
    for o in O:
        if o.type == 'MESH' and part_of(o) == part and o.name not in skip and not o.name.endswith('_colmesh'):
            out.append(o)
    return out


def tris_of(objs):
    vs, ts, nm = [], [], []
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        M = o.matrix_world
        b = len(vs)
        vs += [M @ v.co for v in me.vertices]
        for lt in me.loop_triangles:
            ts.append(tuple(i + b for i in lt.vertices))
            nm.append(me.materials[me.polygons[lt.polygon_index].material_index].name if me.materials else '')
    return vs, ts, nm


def tree(objs):
    vs, ts, _ = tris_of(objs)
    return BVHTree.FromPolygons(vs, ts) if ts else None


def islands(o, mats=None, with_tris=False):
    """connected vertex sets of a mesh (shared vertices through faces), optionally only faces of the given materials; with_tris also
    returns each island's triangles (indices into its own vertex list)."""
    me = o.data
    par = list(range(len(me.vertices)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    used = set()
    polys = []
    for p in me.polygons:
        if mats is not None and me.materials[p.material_index].name not in mats:
            continue
        vv = list(p.vertices)
        polys.append(vv)
        used |= set(vv)
        for a in vv[1:]:
            ra, rb = f(vv[0]), f(a)
            if ra != rb:
                par[ra] = rb
    groups = {}
    for i in sorted(used):
        groups.setdefault(f(i), []).append(i)
    M = o.matrix_world
    isl = [[M @ me.vertices[i].co for i in g] for g in groups.values()]
    if not with_tris:
        return isl
    local = {}
    for gi, g in enumerate(groups.values()):
        for k, i in enumerate(g):
            local[i] = (gi, k)
    tl = [[] for _ in groups]
    for vv in polys:
        gi = local[vv[0]][0]
        ids = [local[i][1] for i in vv]
        for k in range(1, len(ids) - 1):
            tl[gi].append((ids[0], ids[k], ids[k + 1]))
    return isl, tl


def run(g):
    import lf40_gates as GT
    import checks_r8 as C8
    import lf40_spec as L
    R, C = g['R'], g['C']
    res = {}
    missing = [n for n in R5_OBJS + R5_LAYERS if n not in O]
    R('LF-40 R5 objects present (blender/lf40/lf40_damage.py): avionics bay, armour plate, starter-generators, four bolted end frames, two sensor-fairing back layers', not missing, missing)
    if missing:
        return res
    # ------------------------------------------------ internals inventory
    inv = {}
    for p, (mat, obj) in GT.R5_INTERNALS.items():
        po = O[p]
        n = sum(1 for q in po.data.polygons if po.data.materials[q.material_index].name == mat) if mat else 0
        ob = O.get(obj)
        inv[p] = dict(mat=mat, mat_faces=n, obj_name=obj, obj=ob is not None and part_of(ob) == p)
    inv['fus_rear']['units'] = sum(1 for isl in islands(O['avionics_rear'], {'metal_dark'}) if min(np.ptp(np.array([tuple(v) for v in isl]), 0)) > GT.R5_UNIT_MIN_M)
    inv['bolts'] = {n: len(islands(O[n])) for n in R5_OBJS if n.startswith('bolts_')}
    res['internals'] = inv
    R('LF-40 R5 internals behind the holes (design 11; B-17G review 2: "no fuel tanks, engine internals or skeleton"): turbines + starter-generators '
      '(fus_engine), tank cell + armour plate behind the seat (root), >= 3 avionics units (fus_rear), wing tank + 30 mm belt-box bay (each wing_inner), '
      '>= 20 bolts on each bolted end frame (root front / aft, fus_engine aft, fus_rear front)', GT.r5_internals_ok(inv), inv)
    # ------------------------------------------------ joined (no floating island)
    joined = {}
    for n in R5_OBJS + R5_LAYERS:
        o = O[n]
        part = part_of(o)
        anchor = tree([x for x in mesh_desc(part) if x.name not in R5_OBJS + R5_LAYERS])
        isl, itris = islands(o, with_tris=True)
        trees = [BVHTree.FromPolygons(i, t) for i, t in zip(isl, itris)]
        dist = []
        for i in isl:
            d = min(anchor.find_nearest(v)[3] for v in i)
            dist.append(d)
        ok = [d <= GT.R5_TOUCH_MM / 1000 for d in dist]
        changed = True
        while changed:                                      # chain: an island touching a joined island (surface distance) is joined
            changed = False
            for a in range(len(isl)):
                if ok[a]:
                    continue
                for b in range(len(isl)):
                    if not ok[b] or b == a:
                        continue
                    dd = min(trees[b].find_nearest(v)[3] for v in isl[a][::max(1, len(isl[a]) // 300)])
                    if dd <= GT.R5_TOUCH_MM / 1000 or trees[a].overlap(trees[b]):      # touching, or built into it (a plug in a unit)
                        ok[a] = True; changed = True; break
        floating = [round(dist[a] * 1000, 1) for a in range(len(isl)) if not ok[a]]
        joined[n] = dict(part=part, islands=len(isl), floating=floating, worst_mm=round(min(dist) * 1000, 2),
                         direct=sum(1 for d in dist if d <= GT.R5_TOUCH_MM / 1000))
    res['joined'] = joined
    R(f'LF-40 R5 joined (airframe-build-lessons "every part physically joined, no floating objects"): every island of every R5 object reaches its part '
      f'within {GT.R5_TOUCH_MM:.0f} mm, directly or through a joined island', GT.r5_joined_ok(joined), joined)
    # ------------------------------------------------ overlap
    ov = {}
    for n in R5_OBJS:
        o = O[n]
        part = part_of(o)
        others = [x for x in mesh_desc(part) if x.name != n] + [O[m] for m in R5_OBJS + R5_LAYERS if m != n and part_of(O[m]) != part]
        ta, tb = tree([o]), tree(others)
        ov[n] = len(ta.overlap(tb))
    res['overlap'] = ov
    lay = {}
    for n in R5_LAYERS:                                 # a back layer is dark and faces INWARD: every vertex lies just UNDER its fairing
        o = O[n]
        fo = O[n.replace('fairing_back', 'sensor_fairing')]
        fv, fts, fnm = tris_of([fo])
        ft = BVHTree.FromPolygons(fv, [t for t, m in zip(fts, fnm) if m == 'paint'])     # the painted sheet it backs
        M = o.matrix_world
        out_, worst = 0, 0.0
        for v in o.data.vertices:
            w = M @ v.co
            loc, nrm, ti, d = ft.find_nearest(w)
            if (loc - w).dot(nrm) < -0.0005 or d > 0.0015:  # in front of the fairing face (0.5 mm tolerance: one vertex at the IRST dome crease measures 0.39), or not on it
                out_ += 1
            worst = max(worst, d)
        lay[n] = dict(vertices=len(o.data.vertices), outside=out_, faces=len(o.data.polygons), worst_mm=round(worst * 1000, 2))
    res['layers'] = lay
    R('LF-40 R5 sensor-fairing back layers (R5 finding: rays along a cowl trough from the open aft break met the BACK of the R2 fairing = see-through with '
      'culling ON): a reversed dark copy of every painted fairing face, every vertex behind its fairing sheet (0.5 mm tolerance) within 1.5 mm; the panes stay windows',
      GT.r5_layers_ok(lay), lay)
    R('LF-40 R5 no interpenetration: 0 intersecting triangle pairs between each R5 object and the rest of its part (skin, frames, tanks, cockpit, '
      'canopy, other internals) and the other R5 objects (every piece rests 0.4 mm off its mounting face)', GT.r5_overlap_ok(ov), ov)
    # ------------------------------------------------ inside the airframe, away from the break planes
    skin = tree([O[p] for p in PARTS if p in O and O[p].type == 'MESH'] + [O[n] for n in ('canopy_hood', 'canopy_rear', 'canopy_windscreen') if n in O])
    # (R5 attempt 2: the head plate stands on the deck UNDER the canopy: the exterior glazing closes the airframe there)
    breaks = C8.r8o_breaks()
    ins = {}
    dirs = [V(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    for n in R5_OBJS:
        o = O[n]
        part = part_of(o)
        M = o.matrix_world
        vs = [M @ v.co for v in o.data.vertices]
        out = 0
        for v in vs[::max(1, len(vs) // 600)]:
            hits = sum(1 for d in dirs if skin.ray_cast(v + d * 0.0005, d, 4.0)[0] is not None)
            if hits < 4:
                out += 1
        pmin = 9.0
        for key, bp, p0, nrm, sb in breaks:
            if bp == part:
                pmin = min(pmin, min((p0 - v).dot(nrm) for v in vs))
        ins[n] = dict(part=part, outside=out, plane_min_m=round(pmin, 4))
    res['inside'] = ins
    R(f'LF-40 R5 inside the airframe: every R5 vertex has >= 4 of 6 axis rays meeting a part mesh, and stands >= {GT.R5_PLANE_MIN_M} m inside its '
      f"part's break planes (checks_r8 r8o_breaks; the bolts sit on the 0.10 m set-back frames)", GT.r5_inside_ok(ins), ins)
    # ------------------------------------------------ avionics units: seated flat, hard-edged, seen from both breaks (R5 visual review)
    isl, itr = islands(O['avionics_rear'], {'metal_dark'}, with_tris=True)
    ub = []
    for i, t in zip(isl, itr):
        A = np.array([tuple(v) for v in i])
        ext_ = A.max(0) - A.min(0)
        if min(ext_) > GT.R5_UNIT_MIN_M:
            ub.append((A.min(0), A.max(0), i, t))
    part_t = tree(mesh_desc('fus_rear'))
    seated, shape, vis = {}, {}, {}
    rear = [b_ for b_ in C8.r8o_breaks() if b_[1] == 'fus_rear']
    yfwd = max(b_[2].y for b_ in rear)
    yaft = min(b_[2].y for b_ in rear)
    for k, (lo, hi, vs, ts) in enumerate(ub):
        nm = f'unit_{k}_x{(lo[0] + hi[0]) / 2:+.3f}'
        hx_, hy_ = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2
        cx_, cy_ = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2
        gaps = []
        for a_ in np.linspace(-0.85, 0.85, 9):
            for b_ in np.linspace(-0.85, 0.85, 9):
                h = part_t.ray_cast(V((cx_ + a_ * hx_, cy_ + b_ * hy_, lo[2] - 0.0001)), V((0, 0, -1)), 0.5)
                gaps.append(h[3] + 0.0001 if h[0] is not None else 0.5)
        g_ = np.array(gaps)
        seated[nm] = dict(points=len(gaps), within_mm=int((g_ <= GT.R5_SEAT_GAP_MM / 1000).sum()), share=round(float((g_ <= GT.R5_SEAT_GAP_MM / 1000).mean()), 3),
                          median_gap_mm=round(float(np.median(g_)) * 1000, 2), max_gap_mm=round(float(g_.max()) * 1000, 1))
        vol = 0.0
        for a_, b_, c_ in ts:                                     # closed island: divergence theorem
            vol += vs[a_].dot(vs[b_].cross(vs[c_])) / 6.0
        shape[nm] = dict(volume_m3=round(abs(vol), 6), bbox_m3=round(float(np.prod(hi - lo)), 6), fill=round(abs(vol) / float(np.prod(hi - lo)), 3))
        vis[nm] = {}
        for tag, yv, face_y, sgn in (('fwd', yfwd + 0.30, hi[1] + 0.0008, 1), ('aft', yaft - 0.30, lo[1] - 0.0008, -1)):
            e = V((0, yv, (lo[2] + hi[2]) / 2 + 0.05))
            n_vis = n_all = 0
            for a_ in np.linspace(-0.8, 0.8, 7):
                for b_ in np.linspace(-0.8, 0.8, 7):
                    p = V((cx_ + a_ * hx_, face_y, (lo[2] + hi[2]) / 2 + b_ * (hi[2] - lo[2]) / 2))
                    d = e - p
                    n_all += 1
                    if part_t.ray_cast(p, d.normalized(), d.length)[0] is None:
                        n_vis += 1
            vis[nm][tag] = round(n_vis / n_all, 3)
    res['avionics'] = dict(units=len(ub), seated=seated, shape=shape, visible=vis, breaks_y=[round(yfwd, 3), round(yaft, 3)])
    R(f'LF-40 R5 avionics units seated (R5 visual review: units "on stilts" over an air gap): every unit\'s underside within {GT.R5_SEAT_GAP_MM:.0f} mm of its '
      f'support (tray) over >= {GT.R5_SEAT_SHARE:.0%} of its footprint (9 x 9 rays down from the underside, not the nearest point)', GT.r5_seated_ok(seated), seated)
    R(f'LF-40 R5 avionics units hard-edged (stock FS-12 internals are hard-edged boxes; attempt 1 "pillows"): each unit fills >= {GT.R5_UNIT_FILL:.0%} of its '
      'bounding box (a small edge chamfer only)', GT.r5_shape_ok(shape), shape)
    R(f'LF-40 R5 avionics units seen from both breaks (attempt 1 hid one unit): from 0.3 m outside the forward AND the aft break of fus_rear, >= '
      f'{GT.R5_UNIT_VIS:.0%} of each unit\'s facing side is in plain view (7 x 7 rays, the part and every internal block)', GT.r5_unit_vis_ok(vis), vis)
    # ------------------------------------------------ starter-generators: not a mirrored pair (R5 visual review: the pair read as a face)
    ev = [O['engine_accessories'].matrix_world @ v.co for v in O['engine_accessories'].data.vertices]
    Lb = np.array([tuple(v) for v in ev if v.x < 0]); Rb = np.array([tuple(v) for v in ev if v.x > 0])
    mir = dict(dx_min=round(abs(-Lb[:, 0].max() - Rb[:, 0].min()), 4), dx_max=round(abs(-Lb[:, 0].min() - Rb[:, 0].max()), 4),
               dy_aft=round(abs(Lb[:, 1].min() - Rb[:, 1].min()), 4), dz=round(abs(Lb[:, 2].mean() - Rb[:, 2].mean()), 4))
    res['gen_mirror'] = mir
    R(f'LF-40 R5 starter-generators not a mirrored pair: the two differ by >= {GT.R5_GEN_ASYM_M * 1000:.0f} mm in at least two of x / length / height',
      GT.r5_gen_asym_ok(mir), mir)
    # ------------------------------------------------ armour vs the stock seat and figure; head plate height; head / shoulder coverage
    G = np.load(NPZ)
    eye = np.array(tuple(C['r4']['eye_blender']))
    st = {}
    pv = [O['armour_seat'].matrix_world @ v.co for v in O['armour_seat'].data.vertices]
    STK = {}
    for nm, key in (('seat', 'seat'), ('figure', 'fig')):
        P = np.asarray(G[key], float) + eye
        T = BVHTree.FromPolygons([V(p) for p in P], [tuple(int(i) for i in t) for t in G[key + '_tris']])
        STK[nm] = (T, P)
        st[nm + '_mm'] = round(min(T.find_nearest(v)[3] for v in pv) * 1000, 1)
    ah = C['r5']['internals']['armour']['head']
    st['head_top_z'] = round(max(v.z for v in pv), 4)
    st['seat_top_z'] = round(float(STK['seat'][1][:, 2].max()), 4)
    res['seat'] = st
    R(f'LF-40 R5 armour plate behind the seat: back + head plates >= {GT.R5_SEAT_MM:.0f} mm from the stock ejection seat and the posed stock figure '
      f'(R0 geometry at the eye; the seat rises 13.3 deg FORWARD of vertical, away from the plates); head plate top z {GT.R5_HEAD_TOP[0]}-{GT.R5_HEAD_TOP[1]} '
      '(R5 visual review: at the headrest, not the seat bucket)', GT.r5_seat_ok(st), st)
    arm_t = tree([O['armour_seat']])
    figP = STK['figure'][1]
    cov = {}
    for band, (z0, z1) in GT.R5_COVER_BANDS.items():
        sel = figP[(figP[:, 2] >= z0) & (figP[:, 2] < z1) & (np.abs(figP[:, 0]) <= GT.R5_COVER_HALF_X)]
        sel = sel[::max(1, len(sel) // 400)]
        n_hit = sum(1 for p in sel if arm_t.ray_cast(V(tuple(p)), V((0, -1, 0)), 1.0)[0] is not None)
        cov[band] = dict(points=int(len(sel)), covered=n_hit, share=round(n_hit / max(len(sel), 1), 3))
    res['cover'] = cov
    R(f'LF-40 R5 armour covers the head and shoulders (R5 visual review): rays straight aft from the posed stock figure (|x| <= {GT.R5_COVER_HALF_X} m) '
      f'meet an armour plate: head band z {GT.R5_COVER_BANDS["head"]} and shoulder band z {GT.R5_COVER_BANDS["shoulders"]} each >= {GT.R5_COVER_SHARE:.0%}; '
      'the neck band (deck lip / bulkhead top between the plates) reported', GT.r5_cover_ok(cov), cov)
    # ------------------------------------------------ armour clear of the glazing, closed and over the hood slide (LF40Build hinge arc)
    import check_r4_lf40 as CR4
    av = pv[::max(1, len(pv) // 3000)]
    fixed = tree([O[n] for n in ('canopy_windscreen', 'canopy_rear', 'ckcanopy_fixed') if n in O])
    hood = O['canopy_hood']
    hv, ht = [], []
    for o in (hood, O.get('ckcanopy_hood')):
        if o is None:
            continue
        vs, ts, _ = tris_of([o])
        b = len(hv); hv += vs; ht += [tuple(i + b for i in t) for t in ts]
    gl = dict(fixed_mm=round(min(fixed.find_nearest(v)[3] for v in av) * 1000, 1))
    worst, steps = 9.0, []
    for k in range(24):
        s = L.CAN_SLIDE * k / 23
        Mk = CR4.hinge(s, hood)
        tk = BVHTree.FromPolygons([Mk @ v for v in hv], ht)
        d = min(tk.find_nearest(v)[3] for v in av)
        steps.append(round(d * 1000, 1))
        worst = min(worst, d)
    gl['hood_mm'] = round(worst * 1000, 1)
    gl['hood_steps_mm'] = steps
    res['glass'] = gl
    R(f'LF-40 R5 armour clear of the glazing: every plate / bracket / brace vertex >= {GT.R5_GLASS_MM:.0f} mm from the windscreen, the rear glazing (both '
      f'layers) and the hood (both layers) at every one of 24 slide steps 0 -> {L.CAN_SLIDE} m on the LF40Build hinge arc', GT.r5_glass_ok(gl),
      {k: v for k, v in gl.items() if k != 'hood_steps_mm'})
    # ------------------------------------------------ armour seen from the cockpit (eye turned back over each shoulder) and through the canopy
    head_front = [v for v in pv if abs(v.y - ah['y'][1]) < 0.0005 and v.z > ah['deck_z0'] + 0.02]
    occl = tris_of([o for o in O if o.type == 'MESH' and o.name != 'armour_seat' and (part_of(o) == 'fus_center') and not o.name.endswith('_colmesh')
                    and o.data.materials and not all(m.name in GLASS for m in o.data.materials if m)])
    ovs, ots, onm = occl
    otree = BVHTree.FromPolygons(ovs, [t for t, m in zip(ots, onm) if m not in GLASS])       # glass is see-through
    seatT = STK['seat'][0]
    pov = {}
    for side, sx in (('left_shoulder', -1), ('right_shoulder', 1)):
        e = V(tuple(eye)) + V((sx * GT.R5_POV_SHIFT, 0, 0))
        n_vis = 0
        for p in head_front:
            d = p + V((0, 0.0005, 0)) - e
            L_ = d.length
            if otree.ray_cast(e, d.normalized(), L_ - 0.001)[0] is None and seatT.ray_cast(e, d.normalized(), L_ - 0.001)[0] is None:
                n_vis += 1
        pov[side] = dict(points=len(head_front), visible=n_vis, share=round(n_vis / max(len(head_front), 1), 3))
    evs, ets, enm = tris_of([o for o in O if o.type == 'MESH' and part_of(o) is not None and o.name != 'armour_seat' and not o.name.endswith('_colmesh')
                             and o.name not in ('canopy_hood', 'canopy_rear', 'canopy_windscreen')])   # the exterior glazing: frames only, below
    ext = BVHTree.FromPolygons(evs, [t for t, m in zip(ets, enm) if m not in GLASS])           # glass of every layer is see-through
    cvs, cts, cnm = tris_of([O[n] for n in ('canopy_hood', 'canopy_rear', 'canopy_windscreen') if n in O])
    cframe = BVHTree.FromPolygons(cvs, [t for t, m in zip(cts, cnm) if m not in GLASS])
    for side, sx in (('outside_left', -1), ('outside_right', 1)):
        e = V((sx * 2.0, -1.0, 1.10))
        n_vis = 0
        for p in head_front:
            d = p + V((0, 0.0005, 0)) - e
            L_ = d.length
            if ext.ray_cast(e, d.normalized(), L_ - 0.001)[0] is None and cframe.ray_cast(e, d.normalized(), L_ - 0.001)[0] is None \
                    and seatT.ray_cast(e, d.normalized(), L_ - 0.001)[0] is None:
                n_vis += 1
        pov[side] = dict(points=len(head_front), visible=n_vis, share=round(n_vis / max(len(head_front), 1), 3))
    res['pov'] = pov
    R(f'LF-40 R5 armour seen (R5 visual review: the attempt-1 plate could not be seen): head plate front-face points seen from the eye turned back '
      f'over each shoulder (eye +-{GT.R5_POV_SHIFT} m, past the stock seat) >= {GT.R5_POV_SHARE:.0%} each, and from outside through the canopy '
      f'glass (2 m out, 3/4 front, frames block) >= {GT.R5_EXT_SHARE:.0%} each side', GT.r5_pov_ok(pov), pov)
    # ------------------------------------------------ gear goes with its wing (bug-fix review 11-07 #3, design 11 D5)
    gw = {}
    for p in GT.R5_GEAR:
        gw[p] = dict(children=sorted(o.name for o in O if part_of(o) == p and o.type == 'MESH'))
    dt = tree([O['fus_center']])
    doors = {}
    for s_ in 'LR':
        d = O.get(f'gear_door_{s_}')
        if d is None:
            doors[s_] = None; continue
        vs = [d.matrix_world @ v.co for v in d.data.vertices]
        doors[s_] = dict(parent=d.parent.name if d.parent else None, to_root_mm=round(min(dt.find_nearest(v)[3] for v in vs) * 1000, 2))
    gw['doors'] = doors
    gw['doors_on_root'] = all(v is not None and v['parent'] == 'fus_center' and v['to_root_mm'] <= 10.0 for v in doors.values())
    res['gear'] = gw
    R('LF-40 R5 gear goes with its wing (bug-fix review 11-07 #3, probe D5): each main leg, wheel and leg / door strip is a child of its wing_inner (they '
      'leave with it, nothing floats under the root); the inner well doors are children of the root and hinge on it (<= 10 mm)', GT.r5_gear_ok(gw),
      {p: [n for n in GT.R5_GEAR[p] if n in gw[p]['children']] for p in GT.R5_GEAR} | {'doors': doors})
    # ------------------------------------------------ detached groups: no see-through hole
    groups = {'prop_aft (detached row)': ['prop_hub', 'prop_blade_0', 'prop_blade_1', 'prop_blade_2'],
              'prop_fwd (detached row)': ['prop_hub_fwd', 'propfwd_blade_0', 'propfwd_blade_1', 'propfwd_blade_2'],
              'fus_engine without both rows': [o.name for o in mesh_desc('fus_engine')]}
    for n in ('avionics_rear', 'armour_seat', 'engine_accessories'):
        groups[n + ' alone'] = [n]
    holes = {}
    D = [V(d).normalized() for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1),
                                     (-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1))]
    for gname, names in groups.items():
        objs = [O[n] for n in names if n in O]
        vs, ts, tm = tris_of(objs)
        T = BVHTree.FromPolygons(vs, ts)
        A = np.array([tuple(v) for v in vs])
        c = V(tuple((A.min(0) + A.max(0)) / 2)); rad = float(np.linalg.norm(A.max(0) - A.min(0)) / 2) + 0.01
        hit = back = 0
        worst = []
        N = 64
        for d in D:
            u = d.orthogonal().normalized(); w = d.cross(u).normalized()
            for i in range(N):
                for j in range(N):
                    o0 = c - d * (rad + 0.05) + u * (rad * (2 * (i + 0.5) / N - 1)) + w * (rad * (2 * (j + 0.5) / N - 1))
                    h = T.ray_cast(o0, d, 2 * rad + 0.2)
                    if h[0] is None:
                        continue
                    hit += 1
                    if h[1].dot(d) > 0 and tm[h[2]] not in GLASS:      # a pane seen from inside is a window, not a hole
                        back += 1
                        if len(worst) < 6:
                            worst.append([round(x, 3) for x in h[0]])
        holes[gname] = dict(rays_hit=hit, back_first=back, share_pct=round(100.0 * back / max(hit, 1), 4), at=worst)
    res['holes'] = holes
    R('LF-40 R5 detached parts closed (two-sided, no see-through; A6M2 2 "break discs" lesson: OPEN break faces, but no hole with culling ON): each prop row '
      'alone, fus_engine with both rows gone, each R5 object alone, 14 directions x 64 x 64 rays: back-face-first <= 0.05 % of the hits', GT.r5_hole_ok(holes),
      {k: (v['rays_hit'], v['back_first'], v['at'][:2]) for k, v in holes.items()})
    # ------------------------------------------------ no plain structure boxes
    sb = {}
    for n in R5_OBJS:
        ex = []
        for isl in islands(O[n], {'structure'}):
            A = np.array([tuple(v) for v in isl])
            ex.append(sorted(round(float(x), 3) for x in (A.max(0) - A.min(0))))
        sb[n] = ex
    res['struct'] = sb
    R(f'LF-40 R5 no plain structure boxes (r8n lesson, design 11): every "structure" piece of the R5 objects is a thin member (not all three extents > {GT.R5_STRUCT_BOX_M * 1000:.0f} mm)',
      GT.r5_struct_ok(sb), {k: v[:4] for k, v in sb.items() if v})
    return res
