"""LF-40 R4 model rows (docs/lf40_design.md 15 R4 gates (a)-(g), 3.6 R4 canopy rule, 4 cockpit checks, 16 lessons): run from
check_lf40_model.py inside Blender on the built blend.

  run(g) with g = the globals of the A6M2 check (R, world_tris, bvh_of, C). Returns the facts dict (lf40_check.json 'r4').

Every verdict is a pure function in lf40_gates.py (the stubs run them on stub numbers with failure paths); this file only measures. The
canopy pieces carry vertex groups from the generator (lf40_canopy.TAGS: bow_*, rail_*, pane_*, glass_*, ws_*, mdc, ck_sill), so every
measure names the bow / rail it is about. The A6M2 reference numbers are measured the SAME way on the A6M2 canopy built in memory by its
own generator (a6m2_canopy.build_canopy; read only) or taken from the R0 record (docs/lf40_r0_measure.json) where R0 measured them on the
shipped blend. Stock geometry (seat, figure, FS-12 stick / throttle) is read at run time from the R0 study npz and the user's export.
"""
import bpy, os, sys, json, math
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
NPZ = r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_geom.npz'
FACTS = r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_facts.json'
O = bpy.data.objects


# ---------------------------------------------------------------------------------------------- mesh helpers
def wverts(o):
    M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def groups_of(o):
    gi = {g.index: g.name for g in o.vertex_groups}
    out = {}
    for v in o.data.vertices:
        for g in v.groups:
            out.setdefault(gi[g.group], []).append(v.index)
    return out


def tree_of(objs, M_extra=None, faces_pred=None):
    """BVH of the objects' triangles (world, optionally moved by M_extra[name]); faces_pred(obj, poly) filters."""
    vs, ts = [], []
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        M = o.matrix_world
        if M_extra is not None and o.name in M_extra:
            M = M_extra[o.name] @ M
        b = len(vs)
        vs += [M @ v.co for v in me.vertices]
        for lt in me.loop_triangles:
            if faces_pred is not None and not faces_pred(o, me.polygons[lt.polygon_index]):
                continue
            ts.append(tuple(i + b for i in lt.vertices))
    return BVHTree.FromPolygons(vs, ts) if ts else None, vs, ts


def group_face_pred(o, names):
    """faces whose vertices are all in one of the named groups (prefix match allowed with a trailing *)."""
    g = groups_of(o)
    sel = set()
    for n, idx in g.items():
        if any((n == k) or (k.endswith('*') and n.startswith(k[:-1])) for k in names):
            sel |= set(idx)
    return lambda ob, p, sel=sel: all(i in sel for i in p.vertices)


def mat_name(o, p):
    return o.data.materials[p.material_index].name if o.data.materials else ''


def hinge(slide, hood):
    """LF40Build / A6M2Build hood motion: Canopy hinge = rotation about x through a point HINGE below the hood mesh bounds centre."""
    import lf40_spec as L
    vs = wverts(hood)
    lo = V([min(v[i] for v in vs) for i in range(3)]); hi = V([max(v[i] for v in vs) for i in range(3)])
    c = (lo + hi) / 2
    piv = c - V((0, 0, L.CAN_HINGE_DROP))
    return Matrix.Translation(piv) @ Matrix.Rotation(slide / L.CAN_HINGE_DROP, 4, 'X') @ Matrix.Translation(-piv)


def ring_centres(o, gname, ring=16):
    """the sweep path as the centroid of each consecutive ring of `ring` vertices of a generator group (the sweep writes ring by ring)."""
    idx = sorted(groups_of(o).get(gname, []))
    M = o.matrix_world
    vs = [M @ o.data.vertices[i].co for i in idx]
    n = len(vs) // ring
    return [sum(vs[k * ring:(k + 1) * ring], V()) / ring for k in range(n)]


def resample_y(P, step=0.002):
    """a rail polyline (ordered by y) resampled at constant y steps: list of (y, z, x)."""
    P = sorted(P, key=lambda p: -p.y)
    out = []
    y = P[0].y
    j = 0
    while y >= P[-1].y:
        while j < len(P) - 2 and P[j + 1].y > y:
            j += 1
        a, b = P[j], P[j + 1]
        f = (a.y - y) / max(a.y - b.y, 1e-9)
        q = a + (b - a) * min(max(f, 0.0), 1.0)
        out.append((y, q.z, q.x))
        y -= step
    return out


def turning_deg(P, chord=0.020):
    """max angle between consecutive chords of length `chord` along a 3D polyline (arc-length resampled)."""
    Lc = [0.0]
    for a, b in zip(P, P[1:]):
        Lc.append(Lc[-1] + (b - a).length)
    if Lc[-1] < 3 * chord:
        return 0.0, None
    pts = []
    t = 0.0
    j = 0
    while t <= Lc[-1]:
        while j < len(Lc) - 2 and Lc[j + 1] < t:
            j += 1
        f = (t - Lc[j]) / max(Lc[j + 1] - Lc[j], 1e-12)
        pts.append(P[j] + (P[j + 1] - P[j]) * f)
        t += chord
    worst, at = 0.0, None
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, w = (b - a), (c - b)
        if u.length < 1e-9 or w.length < 1e-9:
            continue
        ang = math.degrees(u.angle(w))
        if ang > worst:
            worst, at = ang, tuple(round(x, 3) for x in b)
    return worst, at


def plane_dev(pts):
    A = np.array([tuple(p) for p in pts])
    c = A.mean(0)
    _, s, vt = np.linalg.svd(A - c, full_matrices=False)
    n = vt[2]
    return float(np.abs((A - c) @ n).max()), n


# ---------------------------------------------------------------------------------------------- the rows
def run(g):
    import lf40_spec as L
    import lf40_gates as GT
    R, C = g['R'], g['C']
    res = {}
    GATE = L.CAN_GATES
    Y = L.CAN_Y
    layers = {'ext': ('canopy_windscreen', 'canopy_hood', 'canopy_rear'), 'ck': ('ckcanopy_fixed', 'ckcanopy_hood', 'ckcanopy_fixed')}
    missing = [n for n in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood') if n not in O or not O[n].vertex_groups]
    R('LF-40 R4 canopy pieces: the five canopy objects carry the generator groups (new geometry, lf40_canopy.py; not the A6M2 canopy)', not missing, missing)
    if missing:
        return res

    # ---------------- (a) mid-rail height step across the hood-aft / rear-front bow pair
    ym = 0.5 * (L.CAN_HOOD_AFT_SPAN[1] + L.CAN_REAR_FRONT_SPAN[0])
    steps = {}
    for lay, (ws, hood, rear) in layers.items():
        for s_ in 'LR':
            h = sorted(ring_centres(O[hood], f'rail_mid_{s_}'), key=lambda p: -p.y)
            r = sorted(ring_centres(O[rear], f'rail_mid_{s_}'), key=lambda p: -p.y)
            he = [p for p in h if p.y <= h[-1].y + 0.030]
            rs = [p for p in r if p.y >= r[0].y - 0.030]

            def fit(pts, y):
                ys = np.array([p.y for p in pts]); zs = np.array([p.z for p in pts]); xs = np.array([p.x for p in pts])
                kz = np.polyfit(ys, zs, 1); kx = np.polyfit(ys, xs, 1)
                return float(np.polyval(kz, y)), float(np.polyval(kx, y))
            zh, xh = fit(he, ym); zr, xr = fit(rs, ym)
            steps[f'{lay}_{s_}'] = dict(step_mm=round(abs(zh - zr) * 1000, 2), plan_jog_mm=round(abs(xh - xr) * 1000, 2),
                                         hood_end_y=round(h[-1].y, 4), rear_start_y=round(r[0].y, 4))
    res['rail_step'] = steps
    R(f'LF-40 R4 (a) mid-rail height step across the hood-aft / rear-front bow pair <= {GATE["rail_step_mm"]} mm, left and right, exterior and cockpit view '
      '(each rail line fitted over its last / first 30 mm, compared at the pair centre line)', GT.rail_step_ok(steps, GATE['rail_step_mm']), steps)

    # ---------------- (b) no rail vertex outside a bow's outer surface; rail ends inside the bow they end on
    cover = {}
    for oname in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood'):
        o = O[oname]
        grp = groups_of(o)
        M = o.matrix_world
        bows = {n: idx for n, idx in grp.items() if n.startswith(('bow_', 'ws_loop', 'ws_post'))}
        rails = {n: idx for n, idx in grp.items() if n.startswith('rail_')}
        out_v, tab, free, detail = 0, 0, [], {}
        for bn, bidx in bows.items():
            bv = [M @ o.data.vertices[i].co for i in bidx]
            y0, y1 = min(v.y for v in bv), max(v.y for v in bv)
            bt, _, _ = tree_of([o], faces_pred=group_face_pred(o, [bn]))
            for rn, ridx in rails.items():
                rv = [M @ o.data.vertices[i].co for i in ridx]
                inside = [v for v in rv if y0 - 1e-4 <= v.y <= y1 + 1e-4]
                for v in inside:
                    d = V((v.x, 0, v.z - 0.40))
                    if d.length < 1e-6:
                        continue
                    d.normalize()
                    start = v + d * 0.25
                    hit = bt.ray_cast(start, -d, 0.5)
                    if hit[0] is None:
                        continue
                    if (hit[0] - start).length > (v - start).length + 1e-5:     # the rail vertex is nearer the outside than the bow surface
                        out_v += 1
                        k_ = f'{rn}|{bn}'
                        dd_ = ((hit[0] - start).length - (v - start).length) * 1000
                        detail[k_] = (detail.get(k_, (0, 0.0))[0] + 1, round(max(detail.get(k_, (0, 0.0))[1], dd_), 2))
        # rail ends: each rail's first and last ring centre inside the y span of a bow of this object (no free end), and no rail vertex
        # past the far face of the bow it ends in (no tab)
        spans = []
        for bn, bidx in bows.items():
            bv = [M @ o.data.vertices[i].co for i in bidx]
            spans.append((bn, min(v.y for v in bv), max(v.y for v in bv)))
        for rn in rails:
            rc = ring_centres(o, rn)
            if len(rc) < 2:
                continue
            rv = [M @ o.data.vertices[i].co for i in rails[rn]]
            lo_r, hi_r = min(v.y for v in rv), max(v.y for v in rv)
            ends = sorted((rc[0], rc[-1]), key=lambda p: p.y)               # aft end, front end
            for which, end in zip(('aft', 'front'), ends):
                hit = [s_ for s_ in spans if s_[1] - 1e-4 <= end.y <= s_[2] + 1e-4]
                if not hit:
                    free.append((rn, which, round(end.y, 4)))
                    continue
                a = min(s_[1] for s_ in hit); b = max(s_[2] for s_ in hit)     # the frames the end lies in, together
                if (which == 'aft' and lo_r < a - 0.0005) or (which == 'front' and hi_r > b + 0.0005):
                    tab += 1                                                 # a rail tab out past the far face of the frame it ends in
        cover[oname] = dict(rail_vertices_outside_bow=out_v, rail_tabs=tab, free_rail_ends=free, bows=len(bows), rails=len(rails), detail=detail)
    res['rail_cover'] = cover
    R('LF-40 R4 (b) no rail vertex outside a bow\'s outer surface (radial casts through every rail vertex inside each bow\'s span, both layers), '
      'no free rail end (every rail end inside a bow of its own part), no rail tab past a bow\'s far face; slide-invariant (rails and bows of one part move together)',
      GT.rail_cover_ok(cover), cover)

    # ---------------- (c) hood mid rail faired between the split bow and the hood aft bow
    import a6m2_canopy as AC
    import a6m2_spec as S
    fair = {}

    def second_diff(z):
        return max(abs(z[i + 1] - 2 * z[i] + z[i - 1]) for i in range(1, len(z) - 1)) if len(z) > 2 else 0.0
    # A6M2 reference: its own hood side bar measured the same way (the a6m2_canopy glasshouse bar path: |x| side_bar_x on the hood, lifted)
    st = AC.EXT
    h0, h1 = st['hood'][0] * S.K, st['hood'][1] * S.K
    nseg = max(4, int(abs(h0 - h1) / 0.05))
    AC.CUR['shape'] = 'ext'
    bar = []
    for k in range(nseg + 1):
        y = h0 + (h1 - h0) * k / nseg
        xb = st['side_bar_x'] * S.K
        p = V((xb, y, AC.sec_z(xb, y)))
        bar.append(p + AC.out_normal(p) * AC.HOOD_LIFT)
    a6 = resample_y(bar)
    a6_sd = second_diff([q[1] for q in a6])
    for lay in ('ext', 'ck'):
        hood = layers[lay][1]
        o = O[hood]
        glass_t, _, _ = tree_of([o], faces_pred=group_face_pred(o, ['glass_hood']))
        for s_ in 'LR':
            rc = [p for p in ring_centres(o, f'rail_mid_{s_}') if Y['hood_aft'] - 0.0005 <= p.y <= Y['split'] + 0.0005]
            rs = resample_y(rc)
            sd = second_diff([q[1] for q in rs])
            hov = []
            for p in rc:
                loc = glass_t.find_nearest(p)[0]
                hov.append((p - loc).length)
            fair[f'{lay}_{s_}'] = dict(second_diff_mm=round(sd * 1000, 4), over_glass_mm=[round(min(hov) * 1000, 2), round(max(hov) * 1000, 2)], n=len(rc))
    res['rail_fair'] = dict(a6m2_second_diff_mm=round(a6_sd * 1000, 4), rails=fair)
    R('LF-40 R4 (c) hood mid rail faired between the split bow and the hood aft bow: its 2nd difference per 2 mm no worse than the A6M2\'s own hood '
      'side bar measured the same way (generator path), and no droop (the rail stands at a constant height over its glass, spread <= 0.5 mm), both layers',
      GT.rail_fair_ok(fair, a6_sd * 1000), res['rail_fair'])

    # ---------------- (d) hood sill flush on the fuselage skin (exterior)
    fus = O['fus_center']
    skin_t, _, _ = tree_of([fus], faces_pred=lambda ob, p: mat_name(ob, p) == 'paint')

    def skin_z(x, y):
        h = skin_t.ray_cast(V((x, y, 2.0)), V((0, 0, -1)), 3.0)
        return None if h[0] is None else h[0].z
    sill = {}
    hood = O['canopy_hood']
    ext_all, _, _ = tree_of([o for o in O if o.type == 'MESH' and not o.hide_render and not o.name.startswith(('ckcanopy_', 'store_', 'pilot')) and not o.name.endswith('_colmesh')])
    Mh = hood.matrix_world
    grp = groups_of(hood)
    for s_ in 'LR':
        idx = grp.get(f'rail_sill_{s_}', [])
        vs = [Mh @ hood.data.vertices[i].co for i in idx]
        # exposed underside: faces of the sill rail facing down (n.z < -0.3) whose centre stands above the skin
        exp = 0
        me = hood.data
        sel = set(idx)
        for p in me.polygons:
            if not all(i in sel for i in p.vertices):
                continue
            n = (Mh.to_3x3() @ p.normal).normalized()
            c = Mh @ p.center
            zs = skin_z(c.x, c.y)
            if n.z < -0.3 and zs is not None and c.z > zs + 0.0005:
                # exposed = seen from outside: its own normal ray leaves the aircraft (an inner face looks into the cockpit and hits it)
                if ext_all.ray_cast(c + n * 1e-4, n, 5.0)[0] is None:
                    exp += 1
        rc = ring_centres(hood, f'rail_sill_{s_}')
        kink, at = turning_deg(sorted(rc, key=lambda p: -p.y))
        # gap: per ring, the lowest ring vertex above the skin under it (buried = 0)
        gaps = []
        ring = 16
        idx_s = sorted(idx)
        for k in range(len(idx_s) // ring):
            rv = [Mh @ me.vertices[i].co for i in idx_s[k * ring:(k + 1) * ring]]
            low = min(rv, key=lambda v: v.z)
            zs = skin_z(low.x, low.y)
            if zs is not None:
                gaps.append(max(0.0, low.z - zs))
        # notch at the bow-pair foot: the sill top edge near its end (last 60 mm) never dips > notch_mm below the line of the 100 mm before it
        tops = []
        for k in range(len(idx_s) // ring):
            rv = [Mh @ me.vertices[i].co for i in idx_s[k * ring:(k + 1) * ring]]
            t_ = max(rv, key=lambda v: v.z)
            tops.append((t_.y, t_.z))
        tops.sort(key=lambda t: -t[0])
        ye = tops[-1][0]
        ref = [t for t in tops if ye + 0.06 < t[0] <= ye + 0.16]
        end = [t for t in tops if t[0] <= ye + 0.06]
        dip = 0.0
        if len(ref) >= 3 and end:
            k_ = np.polyfit([t[0] for t in ref], [t[1] for t in ref], 1)
            dip = max(0.0, max(float(np.polyval(k_, t[0])) - t[1] for t in end))
        near = [ (p, ) for p in rc if abs(p.y + 1.14) < 0.08]
        k114, _ = turning_deg(sorted([p for p in rc if abs(p.y + 1.14) < 0.10], key=lambda p: -p.y)) if len(near) > 4 else (0.0, None)
        sill[s_] = dict(exposed_underside_faces=exp, kink_deg=round(kink, 2), kink_at=at, kink_near_114_deg=round(k114, 2),
                        gap_max_mm=round(max(gaps) * 1000, 2) if gaps else None, rings=len(gaps), end_dip_mm=round(dip * 1000, 2))
    res['hood_sill'] = sill
    R(f'LF-40 R4 (d) hood sill flush on the fuselage skin (exterior): no exposed underside (0 down-facing sill faces above the skin), no S-kink '
      f'(sill centre line <= {GATE["sill_kink_deg"]} deg per 20 mm chord, incl. near y -1.14), no notch at the bow-pair foot (top edge dip <= {GATE["notch_mm"]} mm '
      f'over the last 60 mm), sill-to-skin gap <= {GATE["sill_gap_mm"]} mm on every ring (the sill buried in the skin)', GT.sill_ok(sill, GATE), sill)

    # ---------------- (e) end bow rises in line; (g) no kink > 10 deg in any bow centre line
    bows = {}
    for oname in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood'):
        o = O[oname]
        for bn in sorted(n for n in groups_of(o) if n.startswith('bow_')):
            rc = ring_centres(o, bn)
            dev, n = plane_dev(rc)
            lean = math.degrees(math.acos(min(1.0, abs(float(n[1])))))
            kink, at = turning_deg(rc, 0.005)
            bows[f'{oname}:{bn}'] = dict(lean_deg=round(lean, 2), plane_dev_mm=round(dev * 1000, 2), kink_deg=round(kink, 2), kink_at=at)
    res['bows'] = bows
    R('LF-40 R4 (e) end bow rises in line: each layer\'s rear end bow lies in the same family of planes as the other bows (lean from the station plane '
      '<= the largest of the others + 1 deg)', GT.end_bow_ok(bows), {k: v['lean_deg'] for k, v in bows.items()})
    R(f'LF-40 R4 (g) no kink > {GATE["bow_kink_deg"]} deg in any bow centre line (5 mm chords; the R0 lift-law bend of the cockpit-view split bow), both layers',
      GT.bow_kink_ok(bows, GATE['bow_kink_deg']), {k: v['kink_deg'] for k, v in bows.items()})

    # ---------------- (g) glass >= 1.5 mm inside every bow of its own piece (both layers)
    gvb = {}
    pieces = [('canopy_windscreen', ['bow_ws_arch'], ['pane_*']), ('canopy_hood', ['bow_hood_*'], ['glass_hood']), ('canopy_rear', ['bow_rear_*'], ['glass_rear']),
              ('ckcanopy_fixed', ['bow_ws_arch'], ['pane_*']), ('ckcanopy_fixed', ['bow_rear_*'], ['glass_rear']), ('ckcanopy_hood', ['bow_hood_*'], ['glass_hood'])]
    for oname, bpat, gpat in pieces:
        o = O[oname]
        M = o.matrix_world
        grp = groups_of(o)
        gt, _, _ = tree_of([o], faces_pred=group_face_pred(o, gpat))
        for bn in [n for n in grp if any((n == k) or (k.endswith('*') and n.startswith(k[:-1])) for k in bpat)]:
            bt, _, _ = tree_of([o], faces_pred=group_face_pred(o, [bn]))
            bv = [M @ o.data.vertices[i].co for i in grp[bn]]
            y0, y1 = min(v.y for v in bv), max(v.y for v in bv)
            worst, n = 9.0, 0
            for yy in (y0 + 0.002, 0.5 * (y0 + y1), y1 - 0.002):
                for a in range(-88, 89, 2):
                    d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
                    org = V((0, yy, 0.40))
                    far = org + d * 1.5
                    hb = bt.ray_cast(far, -d, 1.5)
                    hg = gt.ray_cast(far, -d, 1.5)
                    if hb[0] is None or hg[0] is None:
                        continue
                    # only where the glass lies under this bow (the glass hit within the bow's y span)
                    margin = (hg[0] - far).length - (hb[0] - far).length
                    n += 1
                    worst = min(worst, margin)
            gvb[f'{oname}:{bn}'] = dict(min_margin_mm=round(worst * 1000, 2) if n else None, rays=n)
    res['glass_vs_bows'] = gvb
    R(f'LF-40 R4 (g) glass stays >= {GATE["glass_in_bow_mm"]} mm inside the outer surface of every bow of its own piece (radial rays at both faces and the '
      'centre of each bow, every 2 deg round the arch; incl. the cockpit-view windscreen arch, R0 leftover ckcanopy_fixed_8), both layers',
      GT.glass_in_bows_ok(gvb, GATE['glass_in_bow_mm']), {k: v['min_margin_mm'] for k, v in gvb.items()})

    # ---------------- (g) flat windscreen panes
    flat = {}
    for oname in ('canopy_windscreen', 'ckcanopy_fixed'):
        o = O[oname]
        M = o.matrix_world
        grp = groups_of(o)
        for pn in ('pane_front', 'pane_quarter_R', 'pane_quarter_L', 'pane_armour'):
            dev, _ = plane_dev([M @ o.data.vertices[i].co for i in grp[pn]])
            flat[f'{oname}:{pn}'] = round(dev * 1000, 3)
        # the top transparency is RULED (deviation, design 3.6 asked for flat panes): every ruling straight
        tv = [M @ o.data.vertices[i].co for i in grp['pane_top']]
        flat[f'{oname}:pane_top(ruled, plane dev)'] = round(plane_dev(tv)[0] * 1000, 1)
    res['panes'] = flat
    R(f'LF-40 R4 (g) flat windscreen panes: the front armour pane, both quarter panes and the inner armour pane each within {GATE["pane_flat_mm"]} mm of one plane, '
      'both layers (the top transparency is a ruled surface: stated in the report)', GT.panes_flat_ok(flat, GATE['pane_flat_mm']), flat)

    # ---------------- R4 attempt 2: the windscreen frame is ONE joined frame (visual review of 5c6a53b: the front-pane loop's top bar stood
    # proud of the quarter-pane top member with a lit notch between, and nothing gated it). Lines across each joint - from 40 mm along the
    # loop's top bar through the corner B and 60 mm up the post; from 60 mm down the post through D 30 mm along the arch - at the centre
    # and +-30 % of the frame width, every 1 mm: a ray down the local outer normal must meet the frame (no gap) and the outer surface height
    # may step <= CAN_JOINT_STEP_MM between samples.
    res['ws_joints'] = ws_joint_rows(C, L)
    R(f'LF-40 R4 windscreen frame joined: at the front-pane corners B and where the quarter-pane top members meet the arch (D), both sides and layers, '
      f'every line across the joint is met by the frame (0 misses) and its outer surface steps <= {L.CAN_JOINT_STEP_MM} mm (no notch, gap, proud bar or end face)',
      GT.ws_joint_ok(res['ws_joints'], L.CAN_JOINT_STEP_MM), {k: (v['misses'], v['max_step_mm']) for k, v in res['ws_joints'].items()})

    # ---------------- (f) open hood: nothing through at any slide, >= 5 mm once moved 2 cm; front (hood front bow vs windscreen bows) separately
    sl = {}
    for lay, fixed_names, hood_name in (('ext', ('canopy_windscreen', 'canopy_rear'), 'canopy_hood'), ('ck', ('ckcanopy_fixed',), 'ckcanopy_hood')):
        hood = O[hood_name]
        ft, fvs, _ = tree_of([O[n] for n in fixed_names])
        hv0 = wverts(hood)
        worst_after, worst_any, through, front_min = 9.0, 9.0, 0, 9.0
        ws_arch = None
        if lay == 'ext':
            ws_arch, _, _ = tree_of([O['canopy_windscreen']], faces_pred=group_face_pred(O['canopy_windscreen'], ['bow_ws_arch', 'ws_*', 'rail_ws_*']))
        else:
            ws_arch, _, _ = tree_of([O['ckcanopy_fixed']], faces_pred=group_face_pred(O['ckcanopy_fixed'], ['bow_ws_arch', 'ws_*', 'rail_ws_*']))
        front_grp = groups_of(hood).get('bow_hood_front', [])
        rows_ = []
        where = []
        where_min = None
        Mh0 = hinge(0.0, O['canopy_hood'])
        for k in range(24):
            s = L.CAN_SLIDE * k / 23
            Mk = hinge(s, O['canopy_hood'])
            ht, hvs, hts = tree_of([hood], M_extra={hood.name: Mk})
            prs = ht.overlap(ft)
            ov = len(prs)
            if prs and len(where) < 12:
                where += [(round(s, 3),) + tuple(round(c, 3) for c in sum((hvs[q] for q in hts[a_]), V()) / 3) for a_, b_ in prs[:3]]
            dmin = 9.0
            for v in hv0[::2]:
                q = Mk @ v
                h = ft.find_nearest(q)
                if h[0] is not None and h[3] < dmin:
                    dmin = h[3]
                    if s >= 0.02 and dmin < worst_after:
                        where_min = (round(s, 3), tuple(round(c, 3) for c in q))
            for v in fvs[::2]:
                h = ht.find_nearest(v)
                if h[0] is not None:
                    dmin = min(dmin, h[3])
            fm = 9.0
            M_ = hood.matrix_world
            for i in front_grp[::2]:
                q = Mk @ (M_ @ hood.data.vertices[i].co)
                h = ws_arch.find_nearest(q)
                if h[0] is not None:
                    fm = min(fm, h[3])
            through += ov
            worst_any = min(worst_any, dmin)
            if s >= 0.02:
                worst_after = min(worst_after, dmin)
            front_min = min(front_min, fm)
            rows_.append((round(s, 4), ov, round(dmin * 1000, 2), round(fm * 1000, 2)))
        sl[lay] = dict(overlapping_pairs=through, min_clear_mm=round(worst_any * 1000, 2), min_clear_after_20mm=round(worst_after * 1000, 2),
                       front_bow_vs_windscreen_min_mm=round(front_min * 1000, 2), steps=rows_, overlap_at=where, min_after_20mm_at=where_min)
    res['slide'] = sl
    R(f'LF-40 R4 (f) open hood 0 -> {L.CAN_SLIDE} m in 24 steps on the LF40Build hinge arc, each layer against its own fixed pieces: 0 overlapping triangles at '
      f'every slide, clearance >= {GATE["slide_clear_mm"]} mm once the hood has moved 2 cm (all hood pieces both ways), incl. the hood front bow against the '
      'windscreen bows (the A6M2 meets its windscreen bow in the first 2 cm)', GT.slide_ok(sl, GATE['slide_clear_mm']), {k: {kk: vv for kk, vv in v.items() if kk != 'steps'} for k, v in sl.items()})

    # ---------------- R0 rows on the built mesh: frame pair gap, open gap, top line, front step, seat clearance, ejection, POV
    hood, rear, wsx = O['canopy_hood'], O['canopy_rear'], O['canopy_windscreen']
    ga = groups_of(hood)['bow_hood_aft']; gr = groups_of(rear)['bow_rear_front']
    ya_lo = min((hood.matrix_world @ hood.data.vertices[i].co).y for i in ga)
    yr_hi = max((rear.matrix_world @ rear.data.vertices[i].co).y for i in gr)
    pair = dict(hood_aft_bow_y=[round(ya_lo, 4), round(max((hood.matrix_world @ hood.data.vertices[i].co).y for i in ga), 4)],
                rear_front_bow_y=[round(min((rear.matrix_world @ rear.data.vertices[i].co).y for i in gr), 4), round(yr_hi, 4)], gap_mm=round((ya_lo - yr_hi) * 1000, 2))
    res['bow_pair'] = pair
    R('LF-40 R4 one hood aft bow + one rear front bow at the R0 stations (-1.358..-1.398 / -1.404..-1.444, +-2 mm), a clear gap 3-10 mm (no doubled bows)',
      GT.bow_pair_ok(pair), pair)
    # open gap: the hood's aft arch top above the rear glazing at the R0 slide (A6M2 limit: its open end + 15 mm, R0 record)
    R0 = json.load(open(os.path.join(REPO, 'docs', 'lf40_r0_measure.json')))
    a6_gap = R0['seat']['a6m2_open_gap_m']
    Mk = hinge(L.CAN_SLIDE, hood)
    av = [Mk @ (hood.matrix_world @ hood.data.vertices[i].co) for i in ga]
    top = max(av, key=lambda v: v.z)
    rg, _, _ = tree_of([rear], faces_pred=group_face_pred(rear, ['glass_rear']))
    hit = rg.ray_cast(V((0, top.y, 3.0)), V((0, 0, -1)), 5.0)
    gap = top.z - hit[0].z if hit[0] is not None else None
    res['open_gap'] = dict(slide=L.CAN_SLIDE, gap_m=round(gap, 4) if gap is not None else None, a6m2_m=a6_gap, limit_m=round(a6_gap + GATE['open_gap_extra_m'], 4))
    R('LF-40 R4 open-hood gap at the R0 slide 0.225 m: the hood aft arch top stands <= the A6M2 open end + 15 mm above the rear glazing',
      gap is not None and gap <= a6_gap + GATE['open_gap_extra_m'], res['open_gap'])
    # top line (exterior glass + frames apex by centreline ray) vs the A6M2 apex line; front step vs the A6M2 (R0 record)
    ext_t, _, _ = tree_of([wsx, hood, rear], faces_pred=lambda ob, p: mat_name(ob, p) == 'glass')
    ys_ = [round(-0.30 - 0.025 * k, 4) for k in range(67)]
    top_line = []
    import lf40_canopy as LC
    for y in ys_:
        h_ = ext_t.ray_cast(V((0, y, 3.0)), V((0, 0, -1)), 5.0)
        if h_[0] is not None:
            top_line.append((y, h_[0].z, LC.apex_a6m2(y)))
    rise, added, fall = GT.top_line(top_line, 0.10)
    allt, _, _ = tree_of([wsx, hood, rear])
    ws_top = max(v.z for v in wverts(wsx))
    hood_top = max(v.z for v in wverts(hood))
    fstep = (hood_top - ws_top) * 1000
    res['top_line'] = dict(rise_deg=round(rise, 2), added_deg=round(added, 2), fall_deg=round(fall, 2), front_step_mm=round(fstep, 1),
                           a6m2_front_step_mm=R0['seat']['a6m2_front_step_mm'], level_top_z=round(max(t[1] for t in top_line), 4))
    R(f'LF-40 R4 L4 top line on the built mesh: rising <= {GATE["top_rise_deg"]} deg and <= {GATE["top_added_deg"]} deg over the A6M2 line where it rises '
      f'(0.10 m chords, y -0.30..-1.95); front view: hood top <= the A6M2 step + {GATE["front_step_extra_mm"]} mm above the windscreen top',
      rise <= GATE['top_rise_deg'] and added <= GATE['top_added_deg'] and fstep <= R0['seat']['a6m2_front_step_mm'] + GATE['front_step_extra_mm'], res['top_line'])
    # seat / head clearance (stock seat + posed figure at the eye, R0 method: nearest distance to glass + frames of both layers, inside)
    G = np.load(NPZ)
    eye = V(L.EYE_R4)
    seat = np.asarray(G['seat'], float) + np.array(eye)
    fig = np.asarray(G['fig'], float) + np.array(eye)
    head = fig[fig[:, 2] > eye.z - 0.20]
    box_ = seat[seat[:, 2] > eye.z - 0.20]
    can_t, _, _ = tree_of([O[n] for n in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood')])

    def clear(pts):
        w_ = 9.0
        for p in pts:
            if p[2] < 0.60:
                continue
            h_ = can_t.find_nearest(V(p))
            if h_[0] is not None:
                w_ = min(w_, h_[3])
        return w_
    hc, sc_ = clear(head), clear(box_)
    res['seat_clear'] = dict(head_mm=round(hc * 1000, 1), headbox_mm=round(sc_ * 1000, 1), r0_proxy=R0['canopy_proxy']['proxy_clearance_mm'])
    R(f'LF-40 R4 seat fit on the built canopy: the stock seat headbox and the helmet >= {GATE["seat_clear_mm"]} mm from every glass / frame of both layers',
      hc * 1000 >= GATE['seat_clear_mm'] and sc_ * 1000 >= GATE['seat_clear_mm'], res['seat_clear'])
    # ejection path: rays up the rail from the head / headbox / lower seat; first hit per ray
    fc = json.load(open(FACTS))['ejection']
    rail = V(fc['rail_dir_blender']).normalized()
    trees = {n: tree_of([O[n]])[0] for n in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood', 'fus_center')}
    ej = {}
    for gname, pts in (('head', head), ('headbox', box_), ('seat_low', seat[seat[:, 2] <= eye.z - 0.20])):
        hits = {}
        for p in pts:
            best = None
            for nm, t in trees.items():
                h_ = t.ray_cast(V(p), rail, fc['rail_len'])
                if h_[0] is not None and (best is None or h_[3] < best[1]):
                    best = (nm, h_[3])
            if best:
                hits[best[0]] = hits.get(best[0], 0) + 1
        ej[gname] = dict(points=len(pts), first_hits=hits)
    res['ejection'] = ej
    fixed_hits = sum(v for gname in ('head', 'headbox') for k, v in ej[gname]['first_hits'].items() if k not in ('canopy_hood', 'ckcanopy_hood'))
    R('LF-40 R4 ejection path: every head and headbox ray up the stock rail (13.3 deg, 1.5 m) meets the jettisoned hood (either layer) first, never a fixed '
      'frame; the lower-seat rays are reported (R0: 77 met the windscreen, 545 the cockpit rim; the seat collider is off on the rail, EjectionSeat.cs:85)',
      fixed_hits == 0, ej)
    # POV side view from the eye: nothing opaque above the A6M2 sill line except bows / rails / sills (cockpit-view layer)
    ck_objs = [o for o in O if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('ckcanopy_', 'cockpit_')) or o.name == 'fus_center')]
    pov_t, pvs, pts_ = tree_of(ck_objs)
    owner = []
    for o in ck_objs:
        me = o.data
        me.calc_loop_triangles()
        g_ = groups_of(o) if o.vertex_groups else {}
        vg = {}
        for n_, idx in g_.items():
            for i in idx:
                vg[i] = n_
        for lt in me.loop_triangles:
            owner.append((o.name, mat_name(o, me.polygons[lt.polygon_index]), vg.get(lt.vertices[0], '')))
    sill_line = 0.6235
    bad, nr = [], 0
    for side in (-1, 1):
        for az in range(60, 121, 3):
            for el in range(-30, 31, 3):
                a, e = math.radians(az), math.radians(el)
                d = V((side * math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
                org = V(tuple(eye))
                for _ in range(6):
                    h_ = pov_t.ray_cast(org, d, 3.0)
                    if h_[0] is None:
                        break
                    ow = owner[h_[2]]
                    if ow[1] in ('glass', 'sightglass'):
                        org = h_[0] + d * 0.0005
                        continue
                    nr += 1
                    if h_[0].z > sill_line + 0.005 and not (ow[0].startswith('ckcanopy_') and (ow[2].startswith(('bow_', 'rail_', 'ws_', 'ck_sill', 'mdc', 'armour')))):
                        bad.append((ow[0], ow[2] or ow[1], round(h_[0].z, 3)))
                    break
    res['pov_side'] = dict(rays=nr, opaque_above_sill=len(bad), samples=bad[:8])
    R('LF-40 R4 POV side view from the eye (left and right, 60-120 deg, -30..+30 deg): nothing opaque above the A6M2 sill line (z 0.6235) except the '
      'cockpit-view bows, rails, sills and the MDC cord', len(bad) == 0, res['pov_side'])
    # opaque frame area in the band 0-0.20 m above the sill, y -0.25..-1.40, side projection, vs the A6M2 canopy built the same way
    def band_area(meshes):
        a_ = 0.0
        for verts, faces in meshes:
            for f in faces:
                if f['mat'] == 'glass':
                    continue
                pts = [verts[i] for i in f['idx']]
                c = sum(pts, V()) / len(pts)
                if not (-1.40 <= c.y <= -0.25 and sill_line - 0.10 <= c.z <= sill_line + 0.20) or c.x < 0:
                    continue
                n = V((0, 0, 0))
                for k in range(1, len(pts) - 1):
                    n += (pts[k] - pts[0]).cross(pts[k + 1] - pts[0]) / 2
                if n.x > 0:
                    a_ += n.x
        return a_
    lf = []
    for nm in ('ckcanopy_fixed', 'ckcanopy_hood'):
        o = O[nm]
        M = o.matrix_world
        vs = [M @ v.co for v in o.data.vertices]
        lf.append((vs, [dict(idx=list(p.vertices), mat=mat_name(o, p)) for p in o.data.polygons]))
    a6p = AC.build_canopy()
    a6 = [(p.mesh.verts, p.mesh.faces) for p in a6p if p.name.startswith('ckcanopy_')]
    res['opaque_band_m2'] = dict(lf40=round(band_area(lf), 4), a6m2=round(band_area(a6), 4))
    R('LF-40 R4 opaque frame area in the band up to 0.20 m above the A6M2 sill line (y -0.25..-1.40, right side, cockpit view) not larger than the A6M2\'s '
      '(its canopy built the same way by its own generator)', res['opaque_band_m2']['lf40'] <= res['opaque_band_m2']['a6m2'] * 1.0001, res['opaque_band_m2'])
    # closed shells: every bow / rail / frame piece has no open boundary edge after the weld
    import bmesh
    opn = {}
    for nm in ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood'):
        o = O[nm]
        bm = bmesh.new(); bm.from_mesh(o.data)
        mats = [m.name for m in o.data.materials]
        gl_ = groups_of(o)
        frame_v = set()
        for n_, idx in gl_.items():
            if n_.startswith(('bow_', 'rail_', 'ws_loop', 'ws_post', 'mdc')):
                frame_v |= set(idx)
        bm.verts.ensure_lookup_table()
        nb = sum(1 for e in bm.edges if e.is_boundary and all(v.index in frame_v for v in e.verts))
        opn[nm] = nb
        bm.free()
    res['open_frame_edges'] = opn
    R('LF-40 R4 every canopy frame (bows, rails, the windscreen loop and posts, the MDC cord) is a closed shell: 0 open boundary edges (the fairings, cockpit-view sill panels and armour tunnel are two-sided sheets, as the A6M2 ck_sill)', all(v == 0 for v in opn.values()), opn)
    res['cockpit'] = cockpit_rows(R, L, GT, G, C)
    return res


def arch_walk(arch, D, s):
    """the point s along the arch centre line from its point nearest D towards the apex (+ tangent and the outward section normal)."""
    i0 = min(range(len(arch)), key=lambda i: (arch[i] - D).length)
    step = 1 if (i0 + 1 < len(arch) and arch[i0 + 1].z > arch[i0].z) else -1
    p, i, left = arch[i0].copy(), i0, s
    while 0 <= i + step < len(arch):
        seg = arch[i + step] - p
        if seg.length >= left:
            p = p + seg.normalized() * left
            break
        left -= seg.length; p = arch[i + step].copy(); i += step
    t_ = (arch[min(max(i + step, 0), len(arch) - 1)] - arch[i]).normalized()
    n_ = V((p.x, 0.0, p.z - 0.40)).normalized()
    n_ = (n_ - t_ * n_.dot(t_)).normalized()
    return p, t_, n_


def ws_joint_rows(C, L):
    out = {}
    for lay, oname in (('ext', 'canopy_windscreen'), ('ck', 'ckcanopy_fixed')):
        o = O[oname]
        w = C['r4']['canopy']['windscreen'][lay]
        fw = L.CAN_FRAME[lay]['ws'][0]
        pred = group_face_pred(o, ['ws_*', 'bow_ws_arch', 'rail_ws_*'])
        T, _, _ = tree_of([o], faces_pred=lambda ob, p_, pr=pred: pr(ob, p_) and mat_name(ob, p_) != 'glass')
        A_, B_, C0, D_ = (V(w[k]) for k in ('A', 'B', 'C', 'D'))
        arch = ring_centres(o, 'bow_ws_arch', ring=16)          # the arch's own centre line (sweep rings of 16 points)
        nq_r = V(w['n_q']) if 'n_q' in w else None
        npf = V(w['npf']) if 'npf' in w else V((0, 0.7, 0.7)).normalized()
        D2 = V(w['D2'])
        for s_ in 'RL':
            m = (lambda p_: V((p_.x, p_.y, p_.z))) if s_ == 'R' else (lambda p_: V((-p_.x, p_.y, p_.z)))
            B, D, Dn = m(B_), m(D_), m(D2)
            BL = V((-B.x, B.y, B.z))
            nq = (m(nq_r) if nq_r is not None else (D - B).cross(V((0, 1, 0))).normalized())
            if nq.z < 0:
                nq = -nq
            # B: bar (normal npf) -> post (normal nq); D: post (nq) -> arch (towards D2, nq as the arch starts in the quarter-pane plane)
            for j, (P0, ua, na, ub, nb, la, lb) in (('B', (B, (BL - B).normalized(), npf, (D - B).normalized(), nq, 0.040, 0.060)),
                                                    ('D', (D, (B - D).normalized(), nq, (Dn - D).normalized(), nq, 0.060, 0.030))):
                lines, samples, misses, worst, where = 0, 0, 0, 0.0, None
                for frac in (-0.3, 0.0, 0.3):
                    hs = []
                    for k in range(-int(la * 1000), int(lb * 1000) + 1):
                        s = k / 1000.0
                        if s < 0:
                            p_, t_ = P0 + ua * (-s), -ua
                        elif j == 'D':                        # beyond D: walk the arch's own centre line towards the apex
                            p_, t_, na_ = arch_walk(arch, D, s)
                            fa = L.CAN_FRAME[lay]['arch']
                            p_ = p_ + na_ * ((fa[2] - fa[1]) / 2)     # ring centroid -> the arch's own path (profile fh out, fi in)
                        else:
                            p_, t_ = P0 + ub * s, ub
                        bl = min(max((s + fw) / (2 * fw), 0.0), 1.0) if j == 'B' else 0.0
                        n_ = (na * (1 - bl) + nb * bl).normalized()     # D: one direction (the post's normal) across the butt joint
                        lat = t_.cross(n_).normalized()
                        q = p_ + lat * (frac * (fw if j == 'B' else L.CAN_POST_END[lay][0])) + n_ * 0.05   # D: the tapered post's end width
                        h = T.ray_cast(q, -n_, 0.08)
                        samples += 1
                        if h[0] is None:
                            misses += 1; hs.append(None); continue
                        hs.append(0.05 - h[3])
                    lines += 1
                    for i_, (a_, b_) in enumerate(zip(hs, hs[1:])):
                        if a_ is not None and b_ is not None and abs(b_ - a_) > worst:
                            worst = abs(b_ - a_)
                            where = dict(frac=frac, s_mm=i_ + 1 - int(la * 1000), h_mm=[None if h is None else round(h * 1000, 2) for h in hs[max(0, i_ - 4):i_ + 6]],
                                         line_mm=[None if h is None else round(h * 1000, 1) for h in hs[::3]])
                out[f'{lay}_{j}_{s_}'] = dict(lines=lines, samples=samples, misses=misses, max_step_mm=round(worst * 1000, 2), worst_at=where)
    return out


# ---------------------------------------------------------------------------------------------- cockpit
def stock_mesh(name):
    sys.path.insert(0, HERE)
    import r0_stock as RS
    m = RS.read_mesh(os.path.join(RS.AR, 'Mesh', name + '.asset'))
    V_ = RS.u2b(m['pos'])
    T = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)
    return V_, T


def unity_euler_blender(ex, ez):
    """Blender rotation matrix of a Unity localEulerAngles (ex, 0, ez) (Unity order Z, X, Y; left-handed; axes x, up = Blender z, fwd = Blender y)."""
    return Matrix.Rotation(math.radians(-ex), 4, 'X') @ Matrix.Rotation(math.radians(-ez), 4, 'Y')


def cockpit_rows(R, L, GT, G, C_):
    import lf40_cockpit as LK
    out = {}
    period = [o.name for o in O if o.name.startswith(('gauge_', 'cockpit_sight', 'cockpit_ringsight', 'cockpit_breech', 'cockpit_seat', 'cockpit_stick_base',
                                                       'cockpit_headpad', 'cockpit_walls'))]
    pmats = sorted({m.name for o in O if o.type == 'MESH' and o.name.startswith('cockpit_') for m in o.data.materials if m and m.name in ('gauges', 'reticle', 'ck_wood', 'ck_leather', 'ck_blue', 'ck_white', 'ck_gun')})
    pedals = [o.name for o in O if 'pedal' in o.name.lower()]
    out['period'] = dict(objects=period, materials=pmats, pedals=pedals)
    R('LF-40 R4 cockpit: every period part gone (no gauge_*, Type 98 / ring sight, breeches, bucket seat, stick base, head pad, green walls; no period '
      'materials gauges / reticle / wood / leather / blue / white / gun on cockpit_*), no pedals', not period and not pmats and not pedals, out['period'])
    need = ['cockpit_tub', 'cockpit_floor', 'cockpit_panel', 'cockpit_bezel', 'cockpit_screen_c', 'cockpit_coaming', 'cockpit_combiner', 'cockpit_combiner_glass',
            'cockpit_consoles', 'cockpit_details', 'cockpit_throttle_arm', 'cockpit_stick', 'cockpit_throttle']
    miss = [n for n in need if n not in O]
    emp = [n for n in ('cockpit_stick', 'cockpit_throttle') if n in O and O[n].type != 'EMPTY']
    R('LF-40 R4 cockpit pieces present; cockpit_stick / cockpit_throttle are EMPTIES (Unity fits the stock FS-12 fighter1_joystick / fighter1_throttle on them)',
      not miss and not emp, dict(missing=miss, not_empty=emp))
    if miss:
        return out
    # every cockpit piece symmetric on x 0 (except the stick / throttle side placement and the throttle slot / stick boot on the consoles)
    asym = {}
    for nm in ('cockpit_tub', 'cockpit_floor', 'cockpit_panel', 'cockpit_bezel', 'cockpit_coaming', 'cockpit_combiner', 'cockpit_combiner_glass'):
        vs = wverts(O[nm])
        kd = KDTree(len(vs))
        for i, v in enumerate(vs):
            kd.insert(v, i)
        kd.balance()
        asym[nm] = round(max(kd.find(V((-v.x, v.y, v.z)))[2] for v in vs) * 1000, 2)
    out['symmetry_mm'] = asym
    R('LF-40 R4 cockpit symmetric on x 0 (tub, floor, panel with its display openings, bezels, coaming, combiner: every vertex mirrored meets a vertex within 1 mm; '
      'not mirrored by design: the display content quads (different stock pages) and the consoles / their switch panels (stick well right, throttle slot left, right top 30 mm lower))',
      all(v <= 1.0 for v in asym.values()), asym)
    eye = V(L.EYE_R4)
    ce = O['cockpit_eye'].matrix_world.translation
    out['eye'] = [round(c, 4) for c in ce]
    R('LF-40 R4 eye at the R0 pick (0, -0.85, 0.74) on the centreline (cockpit_eye; Unity puts the stock helmetCamPoint there)', (ce - eye).length < 1e-4, out['eye'])
    # scene for the sweeps: every visible cockpit mesh, the stock seat, fus_center
    obst = [O[n] for n in ('cockpit_tub', 'cockpit_floor', 'cockpit_panel', 'cockpit_bezel', 'cockpit_screen_c', 'cockpit_coaming', 'cockpit_combiner',
                           'cockpit_consoles', 'cockpit_details', 'fus_center')]
    seat = np.asarray(G['seat'], float) + np.array(eye)
    seat_t = BVHTree.FromPolygons([V(p) for p in seat], [tuple(int(i) for i in t) for t in G['seat_tris']])
    # ---- stick sweep: the stock fighter1_joystick at the Cockpit.Joystick rotation (pitch, roll) x range 9 on a 17 x 17 grid
    sv, stt = stock_mesh('fighter1_joystick')
    sp = O['cockpit_stick'].matrix_world.translation.copy()
    boot_r = 0.036
    cons_t, _, _ = tree_of([O['cockpit_consoles']])
    others_t, _, _ = tree_of([o for o in obst if o.name != 'cockpit_consoles'])
    worst = dict(hits_other=0, hits_console_outside_boot=0, hits_seat=0, min_panel_mm=9e3)
    panel_t, _, _ = tree_of([O['cockpit_panel'], O['cockpit_bezel'], O['cockpit_screen_c']])
    n = 0
    for i in range(17):
        for j in range(17):
            pt, rl = -1 + 2 * i / 16, -1 + 2 * j / 16
            Mr = Matrix.Translation(sp) @ unity_euler_blender(pt * 9.0, -rl * 9.0)
            vs = [Mr @ V(tuple(v)) for v in sv]
            t_ = BVHTree.FromPolygons(vs, [tuple(int(k) for k in t) for t in stt])
            n += 1
            worst['hits_other'] += len(t_.overlap(others_t))
            worst['hits_seat'] += len(t_.overlap(seat_t))
            worst['hits_console_outside_boot'] += len(t_.overlap(cons_t))      # R4: the base tilts inside the console well: NO contact allowed
            for v in vs[::3]:
                h_ = panel_t.find_nearest(v)
                if h_[0] is not None:
                    worst['min_panel_mm'] = min(worst['min_panel_mm'], h_[3] * 1000)
    worst['poses'] = n
    worst['min_panel_mm'] = round(worst['min_panel_mm'], 1)
    out['stick_sweep'] = worst
    R('LF-40 R4 stick sweep: the stock FS-12 fighter1_joystick on cockpit_stick at the Cockpit.Joystick rotation (pitch / roll x range 9 deg, 17 x 17 poses incl. '
      'corners and diagonals) touches nothing (tub, floor, panel, displays, coaming, combiner, fus_center, the stock seat, the console with its well and boot), '
      'grip >= 15 mm off the panel', GT.stick_ok(worst), worst)
    # ---- throttle sweep: the stock fighter1_throttle on cockpit_throttle at Cockpit.Throttle rotation x 0..6.5 deg
    tv, tt = stock_mesh('fighter1_throttle')
    tp = O['cockpit_throttle'].matrix_world.translation.copy()
    th = dict(hits=0, hits_seat=0, arm_hits=0, min_console_mm=9e3, min_panel_mm=9e3, grip_travel_m=None)
    arm = O.get('cockpit_throttle_arm')
    arm_vs = [arm.matrix_world @ v.co for v in arm.data.vertices] if arm else []
    arm.data.calc_loop_triangles() if arm else None
    arm_ts = [tuple(lt.vertices) for lt in arm.data.loop_triangles] if arm else []
    all_t, _, _ = tree_of(obst)
    g0 = None
    for k in range(14):
        a = 6.5 * k / 13
        Mr = Matrix.Translation(tp) @ unity_euler_blender(a, 0.0)
        vs = [Mr @ V(tuple(v)) for v in tv]
        t_ = BVHTree.FromPolygons(vs, [tuple(int(q) for q in t) for t in tt])
        th['hits'] += len(t_.overlap(all_t))
        if arm_vs:                                                          # our lever arm turns with the grip about the same pivot
            Ma = Matrix.Translation(tp) @ unity_euler_blender(a, 0.0) @ Matrix.Translation(-tp)
            at_ = BVHTree.FromPolygons([Ma @ v for v in arm_vs], arm_ts)
            th['arm_hits'] += len(at_.overlap(all_t))
        th['hits_seat'] += len(t_.overlap(seat_t))
        for v in vs[::2]:
            h_ = cons_t.find_nearest(v)
            if h_[0] is not None:
                th['min_console_mm'] = min(th['min_console_mm'], h_[3] * 1000)
            h_ = panel_t.find_nearest(v)
            if h_[0] is not None:
                th['min_panel_mm'] = min(th['min_panel_mm'], h_[3] * 1000)
        top = max(vs, key=lambda v: v.z)
        if g0 is None:
            g0 = top
        th['grip_travel_m'] = round((top - g0).length, 3)
    th['min_console_mm'] = round(th['min_console_mm'], 1); th['min_panel_mm'] = round(th['min_panel_mm'], 1)
    # the console under the grip: it touches the wall and the floor (no floating lever)
    cv = wverts(O['cockpit_consoles'])
    zf = min(v.z for v in cv)
    import a6m2_parts as AP
    th['console_floor_gap_mm'] = round((zf - (AP.cockpit_floor_z() + 0.026 + 0.006)) * 1000, 1)
    out['throttle_sweep'] = th
    R('LF-40 R4 throttle at 0 .. 100 % (the stock fighter1_throttle + our lever arm through the console slot, rotation 0 .. 6.5 deg about the pivot 1.0 m below the grip, 14 steps): no contact with '
      'anything (cockpit, fus_center, the stock seat), >= 3 mm over the console top, >= 15 mm off the panel; the console stands on the floor plate (no floating lever)',
      GT.throttle_ok(th), th)
    # ---- displays: >= 95 % of each display visible from the eye and from an eye 4 cm lower / 3 cm forward
    sc = O['cockpit_screen_c']
    vis_objs = [o for o in O if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('cockpit_', 'ckcanopy_')) or o.name == 'fus_center')
                and o.name != 'cockpit_combiner_glass']
    vt, vvs, vts = tree_of(vis_objs)
    owner = []
    for o in vis_objs:
        o.data.calc_loop_triangles()
        owner += [(o.name, mat_name(o, o.data.polygons[lt.polygon_index])) for lt in o.data.loop_triangles]
    disp = {}
    for d in C_['r4']['cockpit'].get('displays', []):
        cx, cy, cz = d['centre']
        seen = {}
        for en, e_ in (('eye', eye), ('eye_low_fwd', eye + V((0, 0.03, -0.04)))):
            ok_, tot = 0, 0
            for i in range(9):
                for j in range(7):
                    p = V((cx - d['w'] / 2 + d['w'] * (i + 0.5) / 9, cy - 0.0002, cz - d['h'] / 2 + d['h'] * (j + 0.5) / 7))
                    dv = p - e_
                    L_ = dv.length
                    org = e_
                    hit_ok = False
                    for _ in range(4):
                        h_ = vt.ray_cast(org, dv.normalized(), L_ + 0.01)
                        if h_[0] is None:
                            break
                        if owner[h_[2]][1] in ('glass', 'sightglass'):
                            org = h_[0] + dv.normalized() * 0.0005
                            continue
                        hit_ok = owner[h_[2]][0] == 'cockpit_screen_c' and (h_[0] - p).length < 0.004
                        break
                    tot += 1; ok_ += hit_ok
            seen[en] = round(ok_ / tot, 3)
        disp[d['name']] = seen
    out['display_visibility'] = disp
    R('LF-40 R4 displays: each display >= 95 % visible from the eye and from an eye 4 cm lower / 3 cm forward (rays to a 9 x 7 grid on each quad)',
      all(v >= 0.95 for s in disp.values() for v in s.values()), disp)
    # ---- z-fight: coplanar / near-coplanar overlapping faces between displays, back plates, bezels, panel = 0 (< 0.5 mm, < 1 deg)
    zf_ = GT.zfight_pairs(face_list([O[n] for n in ('cockpit_panel', 'cockpit_bezel', 'cockpit_screen_c', 'cockpit_coaming', 'cockpit_consoles', 'cockpit_floor', 'cockpit_tub', 'cockpit_details')]))
    out['zfight_pairs'] = len(zf_)
    R('LF-40 R4 z-fight: 0 coplanar or near-coplanar (< 0.5 mm, < 1 deg) overlapping faces between the displays, back plates, bezels, panel, coaming, consoles, '
      'floor plate and tub (GA-25X 1 / B-17G 2 method)', len(zf_) == 0, zf_[:6])
    # ---- canopy escape rays: dense rays from the eye above the sill: every ray meets glass / frame / structure of the cockpit-view layer
    esc, nr, esc_at = 0, 0, []
    _et, _ev, _ets = tree_of([o for o in O if o.type == 'MESH' and not o.hide_render and not o.name.startswith(('canopy_', 'store_', 'pilot')) and not o.name.endswith('_colmesh')])
    _b0 = len(_ev)                                                   # + the stock seat: the cockpit view draws it (only the figure is hidden)
    esc_t = BVHTree.FromPolygons(list(_ev) + [V(tuple(p)) for p in seat], list(_ets) + [tuple(int(i) + _b0 for i in t) for t in G['seat_tris']])
    for el in range(-20, 90, 3):
        for az in range(0, 360, 3):
            a, e_ = math.radians(az), math.radians(el)
            d = V((math.sin(a) * math.cos(e_), math.cos(a) * math.cos(e_), math.sin(e_)))
            nr += 1
            if esc_t.ray_cast(eye, d, 8.0)[0] is None:
                esc += 1
                if len(esc_at) < 8:
                    esc_at.append((az, el))
    out['escape_rays'] = dict(rays=nr, escapes=esc, at_az_el=esc_at)
    R('LF-40 R4 canopy closed from the eye: 0 of ~4,400 rays (every 3 deg, -20..+87 deg elevation) leave the aircraft as the cockpit view draws it (cockpit-view '
      'canopy, cockpit, the stock seat, airframe) without meeting glass, a frame or structure', esc == 0, out['escape_rays'])
    # ---- R4 attempt 2: stock-art plates (material ck_art = the stock fighter1_cockpit_interior in Unity): UVs inside their stock rectangles,
    # the art's own aspect, nothing over the throttle slot or the stick boot
    ck4 = C_['r4']['cockpit']
    od = O['cockpit_details']; me = od.data
    mats_ = [m.name for m in me.materials]
    lay_ = me.uv_layers.get('livery')
    uv_out, nplates = 0, len(ck4.get('stock_art', []))
    rects = [(r[0][0] / LK.ART_PX[0], 1 - r[0][3] / LK.ART_PX[1], r[0][2] / LK.ART_PX[0], 1 - r[0][1] / LK.ART_PX[1]) for r in LK.ART.values()]
    if 'ck_art' in mats_ and lay_ is not None:
        ia = mats_.index('ck_art')
        for p_ in me.polygons:
            if p_.material_index != ia:
                continue
            uvs = [lay_.data[li].uv for li in p_.loop_indices]
            if not any(all(r[0] - 1e-4 <= u.x <= r[2] + 1e-4 and r[1] - 1e-4 <= u.y <= r[3] + 1e-4 for u in uvs) for r in rects):
                uv_out += 1
    asp = max((abs((pl['w'] / pl['h']) / LK.art_aspect(pl['name']) - 1.0) for pl in ck4.get('stock_art', [])), default=9)
    cons = ck4.get('consoles', {})
    sl_ = cons.get('throttle_slot'); sw_ = cons.get('stick_well'); bt = cons.get('boot', [0, 0.07, 0])
    over_slot, over_boot = [], []
    for pl in ck4.get('stock_art', []):
        if abs(pl['normal'][2]) < 0.9:
            continue
        cx, cy = pl['centre'][0], pl['centre'][1]
        x0_, x1_, y0_, y1_ = cx - pl['w'] / 2, cx + pl['w'] / 2, cy - pl['h'] / 2, cy + pl['h'] / 2
        if sl_ and x0_ < max(sl_[0], sl_[1]) and x1_ > min(sl_[0], sl_[1]) and y0_ < max(sl_[2], sl_[3]) and y1_ > min(sl_[2], sl_[3]):
            over_slot.append(pl['name'])
        if sw_:
            sx_, sy_ = 0.5 * (sw_[0] + sw_[1]), 0.5 * (sw_[2] + sw_[3])
            qx, qy = min(max(sx_, x0_), x1_), min(max(sy_, y0_), y1_)
            if math.hypot(qx - sx_, qy - sy_) < bt[1]:
                over_boot.append(pl['name'])
    out['stock_art'] = dict(plates=nplates, uv_outside=uv_out, worst_aspect_err=round(asp, 3), over_slot=over_slot, over_boot=over_boot)
    R('LF-40 R4 stock-art plates (stock FS-12 panel art on our own plates, material ck_art = the stock fighter1_cockpit_interior in Unity): >= 6 plates, '
      'every ck_art UV inside its stock rectangle, the art own aspect within 15 %, none over the throttle slot or the stick boot', GT.art_ok(out['stock_art']), out['stock_art'])
    # ---- R4 attempt 3 (visual review of 27752a9: toggles upside down, fuel / placard / gear sideways, all inside the bounds gate): every ck_art
    # face's world 'up' (+z on an upright face, +y = forward on a console top) carried through the face's own UVs into atlas pixels must point
    # the way the region's lettering faces in the atlas (GT.ART_UP_PX, measured on the atlas, independent of the generator's ART rotations)
    upr = dict(faces=0, unassigned=0, wrong=[], per_face=[])
    if 'ck_art' in mats_ and lay_ is not None:
        ia = mats_.index('ck_art')
        names_ = list(LK.ART.keys())
        boxes_ = [LK.ART[n][0] for n in names_]
        Mw = od.matrix_world
        for p_ in me.polygons:
            if p_.material_index != ia:
                continue
            lis = list(p_.loop_indices)
            P = [Mw @ me.vertices[me.loops[li].vertex_index].co for li in lis]
            U = [V((lay_.data[li].uv.x * LK.ART_PX[0], (1.0 - lay_.data[li].uv.y) * LK.ART_PX[1], 0.0)) for li in lis]   # atlas pixels, y down
            cu = sum(U, V()) / len(U)
            reg = [n for n, b in zip(names_, boxes_) if b[0] - 0.5 <= cu.x <= b[2] + 0.5 and b[1] - 0.5 <= cu.y <= b[3] + 0.5]
            nrm = (Mw.to_3x3() @ p_.normal).normalized()
            up_w = V((0, 1, 0)) if abs(nrm.z) >= 0.9 else V((0, 0, 1))
            e1, e2 = P[1] - P[0], P[len(P) - 1] - P[0]
            d1, d2 = U[1] - U[0], U[len(U) - 1] - U[0]
            g11, g12, g22 = e1.dot(e1), e1.dot(e2), e2.dot(e2)
            det = g11 * g22 - g12 * g12
            upr['faces'] += 1
            if not reg or abs(det) < 1e-14:
                upr['unassigned'] += 1
                continue
            def to_px(w_):
                b1, b2 = w_.dot(e1), w_.dot(e2)
                a_ = (g22 * b1 - g12 * b2) / det
                c_ = (g11 * b2 - g12 * b1) / det
                t_ = d1 * a_ + d2 * c_
                return t_.normalized() if t_.length > 1e-9 else t_
            t = to_px(up_w)
            tr = to_px(up_w.cross(nrm))                          # the face's right as the pilot sees it (panel: +x; console top: +x)
            ux, uy = GT.ART_UP_PX[reg[0]]
            dot = t.dot(V((ux, uy, 0.0)))
            dotr = tr.dot(V((-uy, ux, 0.0)))                     # the atlas 'right' of that lettering (a quarter clockwise from up, y down): no mirror
            upr['per_face'].append(dict(region=reg[0], centre=[round(v, 3) for v in sum(P, V()) / len(P)], up_px=[round(t.x, 3), round(t.y, 3)],
                                        dot=round(dot, 3), right_dot=round(dotr, 3)))
            if dot < 0.9 or dotr < 0.9:
                upr['wrong'].append(reg[0])
    out['stock_art_upright'] = upr
    R('LF-40 R4 stock-art lettering upright: on every ck_art face the face\'s up (+z on the panel, forward on a console top) maps through its UVs '
      'to the way that region\'s lettering faces in the stock atlas (measured, lf40_gates.ART_UP_PX; dot >= 0.9) and its right to the lettering\'s right '
      '(no mirror), every face in a region, >= 6 faces',
      GT.art_up_ok(upr), dict(faces=upr['faces'], unassigned=upr['unassigned'], wrong=upr['wrong']))
    # ---- R4 attempt 2: nothing of the cockpit stands out beside the glazing (the attempt-1 dark wedges at the windscreen foot: the coaming /
    # panel corners and the tub ends showed in the open slots beside the arch foot and the bow pair)
    ext_t, _, _ = tree_of([o for o in O if o.type == 'MESH' and o.name.startswith(('fus_', 'canopy_', 'wing_')) and not o.name.endswith('_colmesh')])
    nv, expo, at = 0, 0, []
    for o in O:
        if o.type != 'MESH' or not o.name.startswith('cockpit_'):
            continue
        for w_ in wverts(o):
            nv += 1
            for d in (V((0, 0, 1)), V((0.5 if w_.x > 0 else -0.5, 0, 0.866)), V((0, 0.5, 0.866))):
                d = d.normalized()
                if ext_t.ray_cast(w_ + d * 1e-4, d, 5.0)[0] is None:
                    expo += 1
                    if len(at) < 8:
                        at.append((o.name, tuple(round(c, 3) for c in w_)))
                    break
    out['foot_exposure'] = dict(vertices=nv, exposed=expo, at=at)
    R('LF-40 R4 nothing of the cockpit stands out beside the glazing: 0 cockpit vertices from which a ray up, out-and-up or forward-and-up leaves the '
      'aircraft past the fuselage, wings and exterior canopy (the attempt-1 wedges at the windscreen foot)', GT.foot_ok(out['foot_exposure']), out['foot_exposure'])
    # ---- the stock figure: clipping vs the cockpit pieces, split by what can be seen
    fig = np.asarray(G['fig'], float) + np.array(eye)
    ck_t, _, _ = tree_of([O[n] for n in ('cockpit_panel', 'cockpit_coaming', 'cockpit_consoles', 'cockpit_tub', 'cockpit_combiner', 'cockpit_details')])
    skin_t, _, _ = tree_of([O['fus_center']], faces_pred=lambda ob, p: mat_name(ob, p) == 'paint')
    inside_ck = sum(1 for p in fig if inside_solid(ck_t, V(tuple(p))))
    floor_z = AP.cockpit_floor_z() + 0.032
    below = int((fig[:, 2] < floor_z).sum())
    # visible clipping: a figure vertex inside a cockpit solid whose nearest cockpit surface point can be seen from outside through the
    # exterior canopy glass (cameras above, 3/4 left and right, as the chase views) -> the limb entering that surface is on show
    cams = [V((0.0, -0.6, 2.6)), V((-1.6, -0.3, 1.7)), V((1.6, -0.3, 1.7)), V((-1.4, -1.6, 1.8)), V((1.4, -1.6, 1.8))]
    ext_objs = [o for o in O if o.type == 'MESH' and not o.hide_render and not o.name.startswith(('ckcanopy_', 'store_', 'pilot')) and not o.name.endswith('_colmesh')]
    ex_t0, exv, ext_ = tree_of(ext_objs)
    b0 = len(exv)
    exv = list(exv) + [V(tuple(p)) for p in fig]
    ext_ = list(ext_) + [tuple(int(i) + b0 for i in t) for t in G['fig_tris']]
    ex_t = BVHTree.FromPolygons(exv, ext_)
    ex_owner = []
    for o in ext_objs:
        o.data.calc_loop_triangles()
        ex_owner += [(o.name, mat_name(o, o.data.polygons[lt.polygon_index])) for lt in o.data.loop_triangles]
    ex_owner += [('pilot_figure', 'figure')] * len(G['fig_tris'])
    vis_clip = []
    for p in fig:
        v = V(tuple(p))
        if not inside_solid(ck_t, v):
            continue
        q = ck_t.find_nearest(v)[0]
        for c in cams:
            d = q - c
            Ld = d.length
            org, seen = c, False
            for _ in range(6):
                h_ = ex_t.ray_cast(org, d.normalized(), Ld + 0.01 - (org - c).length)
                if h_[0] is None:
                    break
                if ex_owner[h_[2]][1] in ('glass', 'sightglass'):
                    org = h_[0] + d.normalized() * 0.0005
                    continue
                seen = (h_[0] - q).length < 0.003
                break
            if seen:
                vis_clip.append(tuple(round(x, 3) for x in v))
                break
    outside = 0
    side_t, _, _ = tree_of([o for o in ext_objs if o.name.startswith(('fus_', 'wing_', 'canopy_'))])
    for p in fig[::3]:
        v = V(tuple(p))
        if side_t.ray_cast(v, V((1, 0, 0)), 3.0)[0] is None or side_t.ray_cast(v, V((-1, 0, 0)), 3.0)[0] is None or side_t.ray_cast(v, V((0, 0, -1)), 3.0)[0] is None:
            outside += 1
    out['figure'] = dict(vertices=len(fig), inside_cockpit_solids=inside_ck, visible_clipping=len(vis_clip), visible_samples=vis_clip[:6], below_floor_plate=below, outside_airframe_sampled=outside,
                         note='the figure is hidden in the cockpit view (Pilot.TogglePilotVisibility(false), CameraCockpitState.cs:66); legs below the floor are under the opaque floor plate from outside')
    R('LF-40 R4 stock pilot figure (posed COIN figure at the eye): 0 VISIBLE clipping (no figure vertex inside the panel / coaming / consoles / tub / combiner whose '
      'entry surface can be seen through the canopy from the chase cameras), 0 vertices outside the airframe (B-17G 2 lesson); hidden clipping (legs under the '
      'floor plate and through the kick panel) is reported: the cockpit view hides the figure (CameraCockpitState.cs:66)',
      GT.figure_ok(out['figure']), out['figure'])
    return out


def inside_solid(t, v):
    """inside a closed cockpit solid: an odd number of upward crossings AND the nearest face looking away from the point (either test alone
    misreads: parity on welded multi-cell plates, the nearest normal at an edge or corner)."""
    cnt, org = 0, v
    for _ in range(16):
        h_ = t.ray_cast(org, V((0, 0, 1)), 2.0)
        if h_[0] is None:
            break
        cnt += 1
        org = h_[0] + V((0, 0, 1e-5))
    if cnt % 2 == 0:
        return False
    q, nq, _, _ = t.find_nearest(v)
    return q is not None and (v - q).dot(nq) < 0


def face_list(objs):
    out = []
    for o in objs:
        M = o.matrix_world
        for p in o.data.polygons:
            out.append((o.name, [tuple(M @ o.data.vertices[i].co) for i in p.vertices]))
    return out
