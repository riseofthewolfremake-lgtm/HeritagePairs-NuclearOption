"""LF-40 Zero round R2 (nose) builders (docs/lf40_design.md 3.3, 3.4, 15 R2): what replaces the A6M2's period nose IN MEMORY.

blender/lf40/build_lf40.py swaps these into the imported a6m2_parts / a6m2_internals modules before the A6M2 exterior is built (the
A6M2 files are never edited; hash lock tools/lf40_a6m2_lock.json):
  a6m2_parts.engine_front      -> intake_front      annular intake: gearbox nose case to the spinner back, splitter, two compressor
                                                    faces with inlet guide vanes (no Sakae cylinders)
  a6m2_parts.exhausts          -> exhausts_lf40     flattened ejector slots at the old outlets (+-0.29, 1.062, -0.59) with an ejector
                                                    shroud (cool-air annulus), fed by a jet pipe from each core (no round collector stubs)
  a6m2_parts.gun_troughs       -> gun_troughs_lf40  nothing: the Type 97 barrels / jackets are gone (the troughs hold the sensor fairings)
  a6m2_parts.build_prop        -> build_prop_lf40   two contra rows on two prop parts, split spinner (aft piece on prop_hub, front cone
                                                    on prop_hub_fwd), a dark drum on the aft piece closing the split, convex hub
                                                    collider meshes per row (prop_aft_colmesh / prop_fwd_colmesh)
  a6m2_internals.firewall      -> turbines          no full-section firewall: two turbine cores in open dark fire cans, mount pads
  a6m2_internals.engine_mount_truss -> mount_truss_lf40  bearers + top / bottom diagonals only (the side diagonals crossed the cans)
Sensor fairings (sensor_fairings) are built AFTER the livery pack and take their livery UV from the trough floor under them, so the
A6M2 atlas stays unchanged until R6 re-bakes it (memory geometry-change-rebakes-skin).
Every number in BUILT metres unless it goes through P() (pre-scale A6M2 frame, as a6m2_spec).
"""
import math
from mathutils import Vector as V, Matrix
from mathutils.geometry import closest_point_on_tri, barycentric_transform
import a6m2_spec as S
import a6m2_parts as AP
from b25h_geom import MeshBuf, loft, fan_cap, annulus, oriented_quad, cylinder, circle_pts
from b25h_parts import Part
import lf40_spec as L

K = S.K
ZC = -0.005 * K                      # the A6M2 cowl / duct axis height (cowl_lip zc); the prop axis is z 0


def P(p):
    return V(S.pre(p, False))


def hexa(mb, c8, mat):
    """closed hexahedron from 8 corners ordered (a0 a1 a2 a3 | b0 b1 b2 b3), faces outward."""
    cen = sum(c8, V()) / 8
    a, b = c8[:4], c8[4:]
    quads = [a, b] + [[a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for i in range(4)]
    for q in quads:
        oriented_quad(mb, q, mat, sum(q, V()) / 4 - cen)


def open_tube(mb, p0, p1, r_out, r_in, N=40, mat='metal_dark', ref=None):
    """thin-walled open tube (both ends open, the wall closed by its two end annuli)."""
    ax = V(p1) - V(p0)
    o0, o1 = circle_pts(p0, ax, r_out, N, ref), circle_pts(p1, ax, r_out, N, ref)
    i0, i1 = circle_pts(p0, ax, r_in, N, ref), circle_pts(p1, ax, r_in, N, ref)
    loft(mb, [o0, o1], mat, closed=True, outward=True)
    loft(mb, [i0, i1], mat, closed=True, outward=False)
    annulus(mb, o1, i1, mat, ax)
    annulus(mb, o0, i0, mat, -ax)


# =============================================================================================== intake (replaces engine_front)
def intake_front(mb):
    """design 3.3: dark annular duct (the A6M2 cowl_lip duct, kept) round the spinner; central gearbox nose case from the duct back wall
    to 4 mm inside the spinner back plate (as the A6M2 reduction housing: no gap to see through); a splitter (top and bottom plates)
    dividing the annulus into two inlets; one compressor face per core (x +-CORE_X) with a hub bullet and inlet guide vanes, mounted on
    the duct back wall. No Sakae cylinders, no crankcase."""
    yw = S.ENGINE_FACE_Y * K - 0.06                   # the cowl_lip duct back wall (fan cap, faces forward)
    yface = yw + L.FACE_STANDOFF
    ysp = S.SPINNER[0][0] * K                         # spinner back plate
    cylinder(mb, V((0, yw + 0.002, ZC)), V((0, ysp + 0.004, ZC)), L.NOSECASE_R, L.NOSECASE_R * 0.985, N=40, mat='engine')     # gearbox nose case
    cylinder(mb, V((0, yw + 0.002, ZC)), V((0, yw + 0.10, ZC)), L.NOSECASE_R + 0.022, L.NOSECASE_R + 0.004, N=40, mat='engine')  # gearbox flange
    # closures seen from the aft break now that the A6M2 firewall is gone (the see-through check views each part alone): an aft face on
    # the duct back wall, an outward duct shell, and a dark backing ring behind the lip between the duct and the cowl skin
    rin = S.COWL_LIP_IN_R * K
    duct = [(S.COWL_LIP_IN_Y * K - 0.02, rin + 0.003), (S.ENGINE_FACE_Y * K + 0.05, rin + 0.023), (yw, rin + 0.023)]
    dr = [circle_pts(V((0, y, ZC)), V((0, 1, 0)), r, 48, ref=V((0, 0, 1))) for y, r in duct]
    loft(mb, dr, 'metal_dark', closed=True, outward=True)
    back = circle_pts(V((0, yw - 0.002, ZC)), V((0, 1, 0)), rin + 0.023, 48, ref=V((0, 0, 1)))
    fan_cap(mb, back, V((0, yw - 0.002, ZC)), 'metal_dark', V((0, -1, 0)))
    yb_ = S.COWL_LIP_Y * K - L.LIP_BACKING_IN
    zw = AP.body_params(yb_)[3]
    sk = [p - V((p.x, 0, p.z - zw)).normalized() * 0.003 for p in AP.body_ring(yb_)]
    inn = AP.circle_ring(rin + 0.002, ZC, yb_, sk)
    annulus(mb, sk, inn, 'metal_dark', V((0, -1, 0)))
    for sz in (1, -1):                                # splitter plates (top, bottom): from the nose case to the duct wall, swept LE
        r0, r1 = L.NOSECASE_R - 0.004, L.SPLIT_R_OUT
        y0, y1a, y1b = yw + 0.002, yw + L.SPLIT_LEN, yw + L.SPLIT_LEN - 0.05
        c = []
        for yy, rr in ((y0, r0), (y0, r1), (y1b, r1), (y1a, r0)):
            c.append(V((-L.SPLIT_T / 2, yy, ZC + sz * rr)))
        c += [V((L.SPLIT_T / 2, q.y, q.z)) for q in c]
        hexa(mb, c, 'metal_dark')
    for sx in (1, -1):
        fc = V((sx * L.CORE_X, yface, ZC))
        cylinder(mb, fc - V((0, L.FACE_STANDOFF - 0.001, 0)), fc, L.FACE_R, N=40, mat='metal_dark')            # compressor face disc
        cylinder(mb, fc, fc + V((0, 0.044, 0)), L.FACE_HUB_R, 0.004, N=20, mat='engine')                      # hub bullet
        n_v = L.IGV_N
        for k in range(n_v):
            a = 2 * math.pi * (k + 0.5) / n_v
            d = V((math.cos(a), 0, math.sin(a)))
            mid = fc + d * (0.5 * (L.FACE_HUB_R + L.FACE_R))
            if math.hypot(mid.x, mid.z - ZC) < L.NOSECASE_R + 0.01:       # inside the nose case: hidden, not built
                continue
            t = V((-d.z, 0, d.x))
            ch = (V((0, 1, 0)) * math.cos(math.radians(L.IGV_TWIST)) + t * math.sin(math.radians(L.IGV_TWIST))).normalized()
            n_ = d.cross(ch).normalized()
            c = []
            for r in (L.FACE_HUB_R - 0.004, L.FACE_R - 0.004):
                base = fc + d * r + V((0, 0.002, 0))
                for s in (0.0, 1.0):
                    for w in (-1, 1):
                        c.append(base + ch * (L.IGV_CHORD * s) + n_ * (w * 0.0013))
            # corners: (r0 s0 w-, r0 s0 w+, r0 s1 w-, r0 s1 w+, r1 ...) -> hexa order a0..a3 (r0 ring), b0..b3 (r1 ring)
            a4 = [c[0], c[1], c[3], c[2]]
            b4 = [c[4], c[5], c[7], c[6]]
            hexa(mb, a4 + b4, 'engine')


# =============================================================================================== skin helpers (exact A6M2 skin)
_DENSE = [round(1.0 - 0.025 * k, 4) for k in range(25)] + [round(-1.50 - 0.05 * k, 4) for k in range(18)]


def skin_ys(part):
    """the skin stations of a6m2_parts.body_section for fus_engine / the root part (same calls as build_fuselage), front to aft."""
    if part == 'fus_engine':
        return AP.body_ys(S.COWL_LIP_Y * K, S.ENGINE_AFT_Y * K, extra=[S.TROUGH_Y[0] * K, S.TROUGH_Y[0] * K + 0.03] + [d * K for d in _DENSE])
    return AP.body_ys(S.ENGINE_AFT_Y * K, S.REAR_FWD_Y * K, extra=[-0.25 * K, -1.30 * K, -0.264 * K] + [d * K for d in _DENSE])


_RING_CACHE = {}


def _ring(y, trough=True):
    k = (round(y, 9), trough)
    if k not in _RING_CACHE:
        _RING_CACHE[k] = AP.body_ring(y, trough=trough)
    return _RING_CACHE[k]


def skin_ring(y, trough=True):
    """the skin ring at built y as built (linear between the part's own stations; fus_engine at / ahead of ENGINE_AFT_Y)."""
    ys = sorted(skin_ys('fus_engine' if y >= S.ENGINE_AFT_Y * K - 1e-9 else 'root'))
    for ya, yb in zip(ys, ys[1:]):
        if ya - 1e-9 <= y <= yb + 1e-9:
            if abs(y - ya) < 1e-9:
                return _ring(ya, trough)
            if abs(y - yb) < 1e-9:
                return _ring(yb, trough)
            t = (y - ya) / (yb - ya)
            return [p + (q - p) * t for p, q in zip(_ring(ya, trough), _ring(yb, trough))]
    return AP.body_ring(y, trough=trough)


def radial(p):
    zw = AP.body_params(p.y)[3]
    return V((p.x, 0, p.z - zw)).normalized()


def skin_depth(p, trough=False):
    """how far p lies INSIDE the built cowl skin (m; negative = outside), on the ray from the body axis (0, y, zw) through p, against
    the skin polyline at p.y (the faceted skin as built, not the analytic section)."""
    p = V(p)
    zw = AP.body_params(p.y)[3]
    ring = skin_ring(p.y, trough)
    d = V((p.x, p.z - zw))
    rp = d.length
    if rp < 1e-9:
        return 1.0
    d /= rp
    best = None
    for k in range(len(ring)):
        a = V((ring[k].x, ring[k].z - zw))
        b = V((ring[(k + 1) % len(ring)].x, ring[(k + 1) % len(ring)].z - zw))
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-12:
            continue
        t = (a.x * e.y - a.y * e.x) / den
        u = (a.x * d.y - a.y * d.x) / den
        if t > 0 and -1e-9 <= u <= 1 + 1e-9:
            best = t if best is None else min(best, t)
    return (best - rp) if best is not None else 1.0


def _inner_off(y, p):
    """the A6M2 inner-skin offset (a6m2_parts.body_section inner_of)."""
    zw = AP.body_params(y)[3]
    wl = AP.INNER_ROOT_INSET * AP._sstep(0.30 * K, 0.40 * K, y) * (1.0 - AP._sstep(1.00 * K, 1.08 * K, y))
    return 0.006 + (wl if p.z < zw else 0.0)


def _sect(c, wv, hv, a, b, n=4.0, N=32):
    out = []
    for j in range(N):
        ph = 2 * math.pi * j / N
        cs, sn = math.cos(ph), math.sin(ph)
        x = math.copysign(abs(cs) ** (2 / n), cs) * a
        y = math.copysign(abs(sn) ** (2 / n), sn) * b
        out.append(c + wv * x + hv * y)
    return out


def zip_loops(mb, outer, inner, mat, toward, centre, u, v, scale=(1.0, 1.0)):
    """triangulate the planar ring between two closed loops, each star-shaped about centre; angles in the u / v plane measured after
    dividing by scale (the inner slot's half axes: the slot becomes round, so a long slot is not crossed by a triangle)."""
    def ordered(loop):
        an = [math.atan2((q - centre).dot(v) / scale[1], (q - centre).dot(u) / scale[0]) % (2 * math.pi) for q in loop]
        idx = sorted(range(len(loop)), key=lambda i: an[i])
        return [loop[i] for i in idx], [an[i] for i in idx]
    o, ao = ordered(outer)
    n_, an_ = ordered(inner)
    o, ao = o + [o[0]], ao + [ao[0] + 2 * math.pi]
    n_, an_ = n_ + [n_[0]], an_ + [an_[0] + 2 * math.pi]
    i = j = 0
    while i < len(o) - 1 or j < len(n_) - 1:
        if j >= len(n_) - 1 or (i < len(o) - 1 and ao[i + 1] <= an_[j + 1]):
            tri = [o[i], o[i + 1], n_[j]]; i += 1
        else:
            tri = [o[i], n_[j + 1], n_[j]]; j += 1
        if ((tri[1] - tri[0]).cross(tri[2] - tri[0])).length > 1e-12:
            oriented_quad(mb, tri, mat, toward)


# =============================================================================================== exhausts (R2 attempt 2)
def exhausts_lf40(mb):
    """kept as the swap target of a6m2_parts.exhausts: NOTHING is built here any more (no stub). The exhaust is built after the livery
    pack by exhaust_slots(), because its recess cuts whole skin quads out of fus_engine (removing paint faces before the pack would move
    every livery island)."""
    return None


_LAY = {}


def exhaust_layout(side):
    """the recess of one side: skin rows (stations ya .. yw), ring columns, the front-wall plane yw and the slot frame at the mouth."""
    if side in _LAY:
        return _LAY[side]
    ys = sorted(skin_ys('fus_engine'))
    ya = min(y for y in ys if y >= L.EXH_REC_Y[0] - 1e-9)
    yw = min(y for y in ys if y >= L.EXH_REC_Y[1] - 1e-9)
    st = [y for y in ys if ya - 1e-9 <= y <= yw + 1e-9]
    ring = AP.body_ring(yw, trough=False)
    zw = AP.body_params(yw)[3]
    tgt = P((side * abs(S.EXHAUSTS[0][0]), S.EXHAUSTS[0][1], S.EXHAUSTS[0][2]))      # the A6M2 outlet line (design 3.3)
    at = math.atan2(tgt.x, tgt.z - zw)
    ang = [math.atan2(q.x, q.z - zw) for q in ring]
    jc = min((j for j in range(len(ring)) if ring[j].x * side > 0), key=lambda j: abs(ang[j] - at))

    def arc(j0, step):                       # walk the ring from the target column until EXH_REC_HALF of arc (snapped out)
        s_, j = 0.0, j0
        while True:
            jn = (j + step) % len(ring)
            s_ += (ring[jn] - ring[j]).length
            j = jn
            if s_ >= L.EXH_REC_HALF:
                return j
    j_a, j_b = arc(jc, -1), arc(jc, 1)
    cols = list(range(min(j_a, j_b), max(j_a, j_b) + 1))
    top = [ring[j] for j in cols]
    ch = top[-1] - top[0]
    ch.y = 0
    wv = ch.normalized()
    nc = radial((top[0] + top[-1]) / 2)
    hv = V((0, 1, 0)).cross(wv).normalized()
    if hv.dot(nc) < 0:
        hv = -hv
    c_sk = sum(top, V()) / len(top)
    c_sk = c_sk + hv * max((q - c_sk).dot(hv) for q in top)          # level of the highest skin point of the wall's top edge
    M = c_sk - hv * L.EXH_MOUTH_DEPTH
    M.y = yw
    _LAY[side] = dict(side=side, ya=ya, yw=yw, stations=st, cols=cols, M=M, wv=wv, hv=hv, target=tgt)
    return _LAY[side]


def exhaust_mouth(side):
    return exhaust_layout(side)['M'].copy()


def empty_pos(name, p_pre):
    """built position of an LF-40 empty: the exhaust IR points sit at their slot's mouth centre (R2 attempt 2), the rest as in the spec."""
    if name in ('exhaust_point_L', 'exhaust_point_R'):
        return exhaust_mouth(-1 if name.endswith('_L') else 1)
    return V(S.pre(p_pre, False))


def _rows(lay, per=4, cols=None):
    """recess rows (y, skin points over the columns): every skin station, each gap split into `per` (linear: on the skin quad edges)."""
    out = []
    st = lay['stations']
    cols = lay['cols'] if cols is None else cols
    for ya, yb in zip(st, st[1:]):
        ra, rb = _ring(ya), _ring(yb)
        for k in range(per):
            t = k / per
            out.append((ya + (yb - ya) * t, [ra[j] + (rb[j] - ra[j]) * t for j in cols]))
    out.append((st[-1], [_ring(st[-1])[j] for j in cols]))
    return out


def _depth(lay, y):
    s_ = (y - lay['ya']) / (lay['yw'] - lay['ya'])
    s_ = min(max(s_, 0.0), 1.0)
    return L.EXH_DEPTH * s_ * s_ * (3 - 2 * s_)


def can_axis(side):
    return V((side * L.CORE_X, 0, ZC))


def _to_can(q, t0, cx):
    """move q along t0 (no y part) onto the fire can's outer surface + 0.5 mm."""
    rc = L.CAN_R + 0.0005
    d = V((q.x - cx.x, q.z - cx.z))
    u = V((t0.x, t0.z))
    du = d.dot(u)
    lam = -du + math.sqrt(max(du * du - d.dot(d) + rc * rc, 0.0))
    return q + t0 * lam


def exhaust_path(side):
    """jet pipe centre line from the fire can wall (S0, leaving along the can's radial) down and aft into the slot mouth M (arriving
    along -y), as (points, tangents, arc s, layout). First 20 mm straight (flange), last EXH_STRAIGHT straight (wall sandwich)."""
    lay = exhaust_layout(side)
    M = lay['M']
    cx = can_axis(side)
    d = V((M.x - cx.x, 0, M.z - cx.z)).normalized()
    S0 = V((cx.x, M.y + L.EXH_START_DY, cx.z)) + d * (L.CAN_R + 0.0005)
    S1 = S0 + d * 0.020
    E = M + V((0, L.EXH_STRAIGHT, 0))
    span = (E - S1).length
    c1, c2 = S1 + d * (0.55 * span), E + V((0, 1, 0)) * (0.55 * span)
    pts = [S0, S0 + d * 0.006, S0 + d * L.EXH_FLANGE[1], S1]
    for k in range(1, L.EXH_N + 1):
        t = k / L.EXH_N
        pts.append(S1 * (1 - t) ** 3 + c1 * 3 * t * (1 - t) ** 2 + c2 * 3 * t * t * (1 - t) + E * t ** 3)
    for k in (1, 2, 3):
        pts.append(E + (M - E) * (k / 3))
    tg = []
    for k in range(len(pts)):
        if k <= 3:
            tg.append(d.copy())
        elif k >= len(pts) - 4:
            tg.append(V((0, -1, 0)))
        else:
            tg.append((pts[k + 1] - pts[k - 1]).normalized())
    s_ = [0.0]
    for a, b in zip(pts, pts[1:]):
        s_.append(s_[-1] + (b - a).length)
    return pts, tg, s_, lay


def _frames(pts, tg, wv_end, hv_end):
    """rotation-minimising frames (double reflection) propagated from the mouth back to the can: the slot sits exactly on the skin
    frame; the round start does not care about twist."""
    n = len(pts)
    r = [None] * n
    r[-1] = wv_end.copy()
    for k in range(n - 2, -1, -1):
        v1 = pts[k] - pts[k + 1]
        c1 = v1.dot(v1)
        if c1 < 1e-14:
            r[k] = r[k + 1].copy()
            continue
        rL = r[k + 1] - v1 * (2 / c1 * v1.dot(r[k + 1]))
        tL = tg[k + 1] - v1 * (2 / c1 * v1.dot(tg[k + 1]))
        v2 = tg[k] - tL
        c2 = v2.dot(v2)
        r[k] = (rL - v2 * (2 / c2 * v2.dot(rL))) if c2 > 1e-14 else rL
        r[k] = (r[k] - tg[k] * r[k].dot(tg[k])).normalized()
    sgn = 1.0 if tg[-1].cross(wv_end).dot(hv_end) >= 0 else -1.0
    return [(r[k], (tg[k].cross(r[k]) * sgn).normalized()) for k in range(n)]


def _pipe_sections(side):
    pts, tg, s_, lay = exhaust_path(side)
    fr = _frames(pts, tg, lay['wv'], lay['hv'])
    tot = s_[-1]
    secs = []
    for k, c in enumerate(pts):
        u = s_[k] / tot
        f = min(max((u - 0.30) / 0.50, 0.0), 1.0)
        f = f * f * (3 - 2 * f)
        a = L.EXH_R0 + (L.EXH_HALF_W - L.EXH_R0) * f
        b = L.EXH_R0 + (L.EXH_HALF_H - L.EXH_R0) * f
        secs.append((c, tg[k], fr[k][0], fr[k][1], a, b, 2.0 + 2.0 * f))
    return secs, lay


def bend_ratio(side):
    """min over the path of (radius of curvature) / (section half size in the bend plane): >= 1.3 means the inner side never folds."""
    secs, lay = _pipe_sections(side)
    worst = 9.0
    for k in range(1, len(secs) - 1):
        a, b, c = secs[k - 1][0], secs[k][0], secs[k + 1][0]
        ab, bc, ca = (b - a).length, (c - b).length, (a - c).length
        ar = ((b - a).cross(c - a)).length / 2
        if ar < 1e-12:
            continue
        R_ = ab * bc * ca / (4 * ar)
        nrm = ((b - a).cross(c - b)).normalized()
        inplane = nrm.cross(secs[k][1]).normalized()                 # bend-plane direction across the pipe
        _, _, wv, hv, sa, sb, _ = secs[k]
        half = math.hypot(sa * inplane.dot(wv), sb * inplane.dot(hv))
        worst = min(worst, R_ / max(half, 1e-6))
    return worst


def exhaust_geometry(side):
    """MeshBufs (fus_engine frame = world) of one side's exhaust: pipe (outer metal_dark, inner sooty 'exhaust'), flange, slot lip + cool-air
    gap, the recess (visible walls / floor, metal_dark) and its back layer ('interior', seen from inside the cowl)."""
    secs, lay = _pipe_sections(side)
    cx = can_axis(side)
    t0 = secs[0][1]
    N = 32
    W = L.EXH_WALL
    pipe, flange, lip, rec, back = MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf(), MeshBuf()
    ro = [_sect(c, wv, hv, a, b, n, N) for c, t, wv, hv, a, b, n in secs]
    ri = [_sect(c, wv, hv, a - W, b - W, n, N) for c, t, wv, hv, a, b, n in secs]
    ro[0] = [_to_can(q, t0, cx) for q in ro[0]]
    ri[0] = [_to_can(q, t0, cx) for q in ri[0]]
    loft(pipe, ro, 'metal_dark', closed=True, outward=True)
    loft(pipe, ri, 'exhaust', closed=True, outward=False)
    annulus(pipe, ro[-1], ri[-1], 'metal_dark', V((0, -1, 0)))                       # pipe end in the wall plane
    fan_cap(pipe, ri[0], secs[0][0] + t0 * 0.001, 'exhaust', t0)                      # sooty bottom at the can (seen down the slot)
    # flange collar where the pipe leaves the can wall (pipe ring 2 sits EXH_FLANGE[1] out)
    c2, wv2, hv2 = secs[2][0], secs[2][2], secs[2][3]
    rf_ = L.EXH_R0 + L.EXH_FLANGE[0]
    f_out = _sect(c2, wv2, hv2, rf_, rf_, 2.0, N)
    f_base = [_to_can(q, t0, cx) for q in _sect(secs[0][0], wv2, hv2, rf_, rf_, 2.0, N)]
    loft(flange, [f_base, f_out], 'metal_dark', closed=True, outward=True)
    annulus(flange, f_out, ro[2], 'metal_dark', t0)
    # slot lip (ejector shroud lip) and cool-air gap in the front-wall plane yw
    M, wv, hv = lay['M'], lay['wv'], lay['hv']
    a, b = L.EXH_HALF_W, L.EXH_HALF_H
    g, l_, pr = L.EXH_GAP, L.EXH_LIP, L.EXH_LIP_PROUD

    def Mf(dy):
        return M + V((0, dy, 0))
    G_face, G_bot = _sect(Mf(-pr), wv, hv, a + g, b + g, 4.0, N), _sect(Mf(L.EXH_GAP_DEPTH), wv, hv, a + g, b + g, 4.0, N)
    Lo_face, Lo_wall = _sect(Mf(-pr), wv, hv, a + g + l_, b + g + l_, 4.0, N), _sect(Mf(0.0), wv, hv, a + g + l_, b + g + l_, 4.0, N)
    P_bot = _sect(Mf(L.EXH_GAP_DEPTH), wv, hv, a, b, 4.0, N)
    annulus(lip, Lo_face, G_face, 'metal_dark', V((0, -1, 0)))
    loft(lip, [Lo_face, Lo_wall], 'metal_dark', closed=True, outward=True)
    loft(lip, [G_face, G_bot], 'metal_dark', closed=True, outward=False)
    annulus(lip, G_bot, P_bot, 'exhaust', V((0, -1, 0)))
    # recess: the floor ramps from the skin (aft station ya) to EXH_DEPTH at the front wall (yw) over rows = every skin station, each gap
    # split in four. Every edge that meets the skin uses the skin's own vertices only (no T-junction on the rim: no crack in game); the
    # front wall's sides and bottom are split (SUB points) and the floor / side-wall polygons along them carry the same points, so the
    # wall can be triangulated round the slot without a triangle crossing it
    SUB = 4
    rows = _rows(lay)
    st_idx = [i for i, (y, _) in enumerate(rows) if any(abs(y - y_) < 1e-9 for y_ in lay['stations'])]
    F, Sk, Nn = [], [], []
    for y, pts_ in rows:
        D = _depth(lay, y)
        ns = [radial(q) for q in pts_]
        Sk.append(pts_)
        Nn.append(ns)
        F.append([q - n_ * D for q, n_ in zip(pts_, ns)])
    nr, nc = len(rows), len(lay['cols'])

    def mids(p, q):
        return [p + (q - p) * (k / SUB) for k in range(1, SUB)]

    def build_tub(mb, top, bot, nrm, mat, sgn, fwd_top=None):
        """floor (bot rows), side walls (rim points fanned to the floor edge), the front wall's neighbours; sgn +1 = visible (faces
        the recess), -1 = back layer (faces into the cowl; fwd_top: its strip forward of the hole to the back wall)."""
        n_rows, ncl = len(bot), len(bot[0])
        vis = fwd_top is None
        for i in range(n_rows - 1):
            for c in range(ncl - 1):
                q = [bot[i][c], bot[i][c + 1], bot[i + 1][c + 1]] + (list(reversed(mids(bot[i + 1][c], bot[i + 1][c + 1]))) if i == n_rows - 2 and vis else []) + [bot[i + 1][c]]
                oriented_quad(mb, q, mat, nrm[i][c] * sgn)
        for c, inn in ((0, 1), (ncl - 1, ncl - 2)):
            tw = (top[-1][inn] - top[-1][c]) * sgn
            for a_, b_ in zip(st_idx, st_idx[1:]):
                ta, tb = top[a_][c], top[b_][c]
                mid = (a_ + b_) // 2
                for k in range(a_, b_):
                    t_ = ta if k < mid else tb
                    poly = [t_, bot[k][c], bot[k + 1][c]]
                    if vis and k == b_ - 1 and b_ == st_idx[-1]:
                        poly += list(reversed(mids(tb, bot[k + 1][c])))          # the front wall's side edge, split
                    if ((poly[1] - poly[0]).cross(poly[2] - poly[0])).length > 1e-12:
                        oriented_quad(mb, poly, mat, tw)
                tri = [ta, tb, bot[mid][c]]
                if ((tri[1] - tri[0]).cross(tri[2] - tri[0])).length > 1e-12:
                    oriented_quad(mb, tri, mat, tw)
        if vis:
            return None
        ff = [q + V((0, L.EXH_BACK_FWD, 0)) for q in bot[-1]]
        for c in range(ncl - 1):
            oriented_quad(mb, [bot[-1][c], bot[-1][c + 1], ff[c + 1]] + list(reversed(mids(ff[c], ff[c + 1]))) + [ff[c]], mat, nrm[-1][c] * sgn)
        for c, inn in ((0, 1), (ncl - 1, ncl - 2)):
            oriented_quad(mb, [top[-1][c], fwd_top[c]] + mids(fwd_top[c], ff[c]) + [ff[c], bot[-1][c]], mat, (top[-1][inn] - top[-1][c]) * sgn)
        return ff

    def wall_loop(top_row, bot_row, split_top):
        loop = []
        n_ = len(top_row)
        for c in range(n_):
            loop.append(top_row[c])
            if split_top and c < n_ - 1:
                loop += mids(top_row[c], top_row[c + 1])
        loop += mids(top_row[-1], bot_row[-1])
        for c in range(n_ - 1, -1, -1):
            loop.append(bot_row[c])
            if c > 0:
                loop += mids(bot_row[c], bot_row[c - 1])
        loop += mids(bot_row[0], top_row[0])
        return loop
    build_tub(rec, Sk, F, Nn, 'metal_dark', 1)
    zip_loops(rec, wall_loop(Sk[-1], F[-1], False), Lo_wall, 'metal_dark', V((0, -1, 0)), M, wv, hv, (a, b))
    # back layer ('interior', faces into the cowl): the inner skin is cut one column wider each side (back_cols); from that inner rim the
    # back tub runs one skin thickness under the visible floor and EXH_BACK_FWD forward to its front wall under the intact inner skin
    fb_ = L.EXH_BACK_FWD
    bcols = back_cols(lay)
    Fb, Tb, Nb = [], [], []
    for (y, pts_) in _rows(lay, cols=bcols):
        D = _depth(lay, y)
        ns = [radial(q) for q in pts_]
        Tb.append([q - n_ * _inner_off(y, q) for q, n_ in zip(pts_, ns)])
        Fb.append([q - n_ * (D + _inner_off(y, q)) for q, n_ in zip(pts_, ns)])
        Nb.append(ns)
    yb2 = lay['yw'] + fb_
    rr = skin_ring(yb2)
    Tf = [rr[j] - radial(rr[j]) * _inner_off(yb2, rr[j]) for j in bcols]
    Ff = build_tub(back, Tb, Fb, Nb, 'interior', -1, fwd_top=Tf)
    Mb = M + V((0, fb_, 0))
    zip_loops(back, wall_loop(Tf, Ff, True), _sect(Mb, wv, hv, a + 0.0005, b + 0.0005, 4.0, N), 'interior', V((0, 1, 0)), Mb, wv, hv, (a, b))   # 0.5 mm round the pipe
    return dict(pipe=pipe, flange=flange, lip=lip, recess=rec, back=back, layout=lay)


def back_cols(lay):
    """the inner-skin cut is one ring column wider each side than the outer one: the back layer's side walls hang from the inner skin a
    column away from the visible walls (no back face touching a visible one)."""
    return [lay['cols'][0] - 1] + lay['cols'] + [lay['cols'][-1] + 1]


def hole_points(side):
    """outer skin points (stations ya..yw x columns) and inner skin points (stations x back_cols) of the quads cut out for one recess."""
    lay = exhaust_layout(side)
    out = []
    for y in lay['stations']:
        ring = _ring(y)
        for j in back_cols(lay):
            q = ring[j]
            if j in lay['cols']:
                out.append(q)
            out.append(q - radial(q) * _inner_off(y, q))
    return out


def in_exhaust_cut(p, margin=0.07):
    """True for a point inside (or within `margin` of) either recess (y range and angular range): opens the engine end frame there."""
    for side in (1, -1):
        lay = exhaust_layout(side)
        if not (lay['ya'] - margin <= p.y <= lay['yw'] + margin) or p.x * side <= 0:
            continue
        zw = AP.body_params(p.y)[3]
        ring = _ring(lay['yw'], False)
        a0 = math.atan2(ring[lay['cols'][0]].x, ring[lay['cols'][0]].z - zw)
        a1 = math.atan2(ring[lay['cols'][-1]].x, ring[lay['cols'][-1]].z - zw)
        a = math.atan2(p.x, p.z - zw)
        if min(a0, a1) - margin / 0.55 <= a <= max(a0, a1) + margin / 0.55:
            return True
    return False


def exhaust_slots(eng_part):
    """after the livery pack: cut each recess's skin quads (outer paint + inner interior) out of fus_engine and add the exhaust
    geometry. Returns the number of faces removed."""
    from mathutils.kdtree import KDTree
    m = eng_part.mesh
    pts = [q for side in (1, -1) for q in hole_points(side)]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    hit = [kd.find(v)[2] <= 2e-5 for v in m.verts]
    keep = [f for f in m.faces if not all(hit[i] for i in f['idx'])]
    removed = len(m.faces) - len(keep)
    used = sorted({i for f in keep for i in f['idx']})
    remap = {o: n for n, o in enumerate(used)}
    m.verts = [m.verts[i] for i in used]
    for f in keep:
        f['idx'] = [remap[i] for i in f['idx']]
    m.faces = keep
    for side in (1, -1):
        g_ = exhaust_geometry(side)
        for k in ('pipe', 'flange', 'lip', 'recess', 'back'):
            m.extend(g_[k])
    return removed


def gun_troughs_lf40(mb):
    """design 3.3 / R1 visual review: no Type 97 barrels, jackets or muzzles in the troughs (the troughs hold the sensor fairings)."""
    return None


# =============================================================================================== turbines (replace the firewall)
def turbines(AP_, mb, y):
    """design 3.3 / 11: no full-section firewall plate. Two turbine cores (x +-CORE_X, z ZC, r CORE_R) in open dark fire cans (CAN_R,
    20 mm inside the cowl skin, R0 measure), y CORE_Y; banded core body, aft turbine cone. The A6M2 firewall station y is ignored."""
    y0, y1 = L.CORE_Y
    for sx in (1, -1):
        c0, c1 = V((sx * L.CORE_X, y0, ZC)), V((sx * L.CORE_X, y1, ZC))
        cylinder(mb, c0 + V((0, 0.03, 0)), c1 - V((0, 0.012, 0)), L.CORE_R, N=36, mat='engine')
        for yb in (y0 + 0.12, y0 + 0.24, y0 + 0.34):
            cylinder(mb, V((sx * L.CORE_X, yb, ZC)), V((sx * L.CORE_X, yb + 0.014, ZC)), L.CORE_R + 0.010, N=36, mat='engine')
        cylinder(mb, c0 + V((0, 0.03, 0)), c0 - V((0, 0.02, 0)), 0.10, 0.03, N=24, mat='metal_dark')         # turbine exit cone (aft)
        open_tube(mb, c0 - V((0, 0.005, 0)), c1, L.CAN_R, L.CAN_R - 0.006, N=48, mat='metal_dark')      # fire can (front open to the face)
        can_cap(mb, sx)


def can_cap(mb, sx, N=48):
    """R2 attempt 2: each fire can is closed aft by a shallow dome (the exhaust leaves through the can WALL, exhaust_path), so the aft
    break shows a closed can, not the core's bullet with a jet pipe running across the open can and through its rim."""
    y0 = L.CORE_Y[0] - 0.005
    ax = V((sx * L.CORE_X, y0, ZC))
    rings = []
    for k in range(7):
        th = math.radians(90 * k / 7)
        rings.append(circle_pts(ax - V((0, L.CAN_CAP * math.sin(th), 0)), V((0, 1, 0)), L.CAN_R * math.cos(th), N, ref=V((0, 0, 1))))
    loft(mb, rings, 'metal_dark', closed=True, outward=True)
    fan_cap(mb, rings[-1], ax - V((0, L.CAN_CAP, 0)), 'metal_dark', V((0, -1, 0)))


def mount_truss_lf40(AP_, mb, y_fw, y_frame):
    """the A6M2 engine-mount truss (four bearers from the old firewall pick-ups to the aft open end frame) with only the top
    diagonal (its side diagonals crossed the fire cans, its bottom one the jet pipes) and a short pad from each pick-up into its fire can (the cans carry the mount)."""
    import a6m2_internals as AI
    yb = y_frame - 0.015
    zw = AP_.body_params(yb)[3]
    ring = AP_.body_ring(yb, inset=AI.INSET + 0.020, trough=False)

    def at_frame(x, z):
        a = math.atan2(x, z - zw)
        return min(ring, key=lambda p: abs(math.atan2(p.x, p.z - zw) - a))
    fw = [V((x, y_fw - 0.002, ZC + z)) for x, z in AI.MOUNT_PTS]
    fr = [at_frame(p.x, p.z) for p in fw]
    for k in range(4):
        cylinder(mb, fw[k], fr[k], AI.MOUNT_R, N=10, mat='gear')
    cylinder(mb, fw[0], fr[1], AI.MOUNT_R, N=10, mat='gear')           # top diagonal
    # R2 attempt 2: no bottom diagonal (it crossed under the cans where the jet pipes now run down to the slots)
    for p in fw:
        cc = V((math.copysign(L.CORE_X, p.x), p.y, ZC))
        dd = (cc - p); dd.y = 0
        dd.normalize()
        q = cc - dd * (L.CAN_R - 0.004)
        cylinder(mb, p, q, AI.MOUNT_R + 0.004, N=10, mat='gear')            # pad into the can wall
    return fw, fr


# =============================================================================================== props + split spinner
def spinner_r(y):
    """LF-40 aft spinner radius at built y: the A6M2 spinner moved PROP_SHIFT forward with its cylindrical back section lengthened by the
    same amount (the back plate stays on the nose case at the A6M2 station)."""
    tab = [(yy * K + L.PROP_SHIFT, r * K) for yy, r in S.SPINNER]
    for (ya, ra), (yb, rb) in zip(tab, tab[1:]):
        if ya <= y <= yb:
            return ra + (rb - ra) * (y - ya) / (yb - ya)
    return tab[-1][1] if y > tab[-1][0] else tab[0][1]


def aft_spinner_profile():
    ys = S.SPINNER[0][0] * K                       # back plate: the A6M2 station (on the nose case)
    yf = L.SPLIT_Y - L.SPLIT_GAP / 2
    prof = [(ys, S.SPINNER[0][1] * K)] + [(y * K + L.PROP_SHIFT, r * K) for y, r in S.SPINNER if ys + 1e-4 < y * K + L.PROP_SHIFT < yf - 0.002]
    prof.append((yf, spinner_r(yf)))
    return prof


def fwd_cone_profile():
    yb = L.SPLIT_Y + L.SPLIT_GAP / 2
    rs = spinner_r(L.SPLIT_Y)
    return [(yb, rs)] + [(yb + dy, rs * f) for dy, f in L.FWD_CONE[1:]]


def _lathe(mb, prof, mat, N=40, close_front=True, front_mat=None):
    rings = [circle_pts(V((0, y, 0)), V((0, 1, 0)), r, N, ref=V((0, 0, 1))) for y, r in prof if r > 1e-6]
    loft(mb, rings, mat, closed=True, outward=True)
    return rings


def _blades(hub, hand):
    """the A6M2 blade loft (a6m2_parts.build_prop numbers, S.BLADE), hand +1 = the A6M2 row (turnDirection +1), -1 = its x-mirror image
    (handed for turnDirection -1: twist and camber mirror). Returns (MeshBuf, frame quaternion) per blade."""
    from b25h_geom import Station
    out = []
    fwd = V((0, 1, 0))
    for k in range(3):
        a = math.pi + 2 * math.pi * k / 3
        rad_a = V((math.sin(a), 0, math.cos(a)))
        tang_a = fwd.cross(rad_a).normalized()
        bm = MeshBuf()
        rings = []
        for r, chord, tc, beta in S.BLADE:
            rb, ch = r * K, chord * K
            th = math.radians(beta)
            cdir = (tang_a * math.cos(th) - fwd * math.sin(th)).normalized()
            up = cdir.cross(rad_a).normalized()
            if up.dot(fwd) < 0:
                up = -up
            c0 = V((0, hub.y, hub.z)) + rad_a * rb - cdir * ch * 0.35
            st = Station(rb, c0, cdir, up, max(ch, 0.004), min(tc, 0.4), m=0.03)
            ss = [0.5 * (1 - math.cos(math.pi * j / 10)) for j in range(11)]
            rings.append([st.point(s, True) for s in reversed(ss)] + [st.point(s, False) for s in ss[1:-1]])
        loft(bm, rings, 'prop', closed=True, outward=True)
        fan_cap(bm, rings[0], sum(rings[0], V()) / len(rings[0]), 'prop', -rad_a)
        fan_cap(bm, rings[-1], sum(rings[-1], V()) / len(rings[-1]), 'prop', rad_a)
        if hand < 0:
            m = MeshBuf()
            m.verts = [V((-v.x, v.y, v.z)) for v in bm.verts]
            for f in bm.faces:
                m.faces.append(dict(idx=list(reversed(f['idx'])), mat=f['mat'], uv=list(reversed(f['uv'])) if f['uv'] else None, smooth=f['smooth']))
            bm = m
            rad = V((-rad_a.x, 0, rad_a.z))
        else:
            rad = rad_a
        tang = fwd.cross(rad).normalized()
        out.append((bm, AP.frame_x(tang, rad)))
    return out


def colmesh(prof, N=24):
    """convex hub collider shape (lathe of the profile, closed both ends) in 'metal_dark' (Unity turns it into the part's convex
    MeshCollider and drops its renderer)."""
    mb = MeshBuf()
    rings = [circle_pts(V((0, y, 0)), V((0, 1, 0)), r, N, ref=V((0, 0, 1))) for y, r in prof if r > 1e-6]
    loft(mb, rings, 'metal_dark', closed=True, outward=True)
    fan_cap(mb, rings[0], V((0, prof[0][0], 0)), 'metal_dark', V((0, -1, 0)))
    if prof[-1][1] > 1e-6:
        fan_cap(mb, rings[-1], V((0, prof[-1][0], 0)), 'metal_dark', V((0, 1, 0)))
    else:
        fan_cap(mb, rings[-1], V((0, prof[-1][0], 0)), 'metal_dark', V((0, 1, 0)))
    return mb


def build_prop_lf40():
    """design 3.4 (two prop parts, split spinner, R2): aft row = the A6M2 row moved PROP_SHIFT forward (blade-lip >= 2.5 mm, R0
    correction) on prop_hub (renamed prop_hub_aft) whose mesh is the A6M2 spinner cut at the split; front row = the mirror-handed blades
    ROW_GAP ahead on prop_hub_fwd, whose mesh is the front cone (back face a socket round the aft piece's dark drum, SPLIT_GAP axial gap,
    radii matched). Returns the prop parts in A6M2-pipeline names (prop / prop_hub / prop_blade_k; prop_fwd / prop_hub_fwd /
    prop_blade_fwd_k) plus the two collider meshes (children of the PART, not of the spinning hub)."""
    parts = []
    hub_a = V((0, S.PROP_PLANE_Y * K + L.PROP_SHIFT, 0))
    hub_f = hub_a + V((0, L.ROW_GAP, 0))
    # ---- aft spinner piece
    mb = MeshBuf()
    pa = aft_spinner_profile()
    rings = _lathe(mb, pa, 'spinner')
    fan_cap(mb, rings[0], V((0, pa[0][0], 0)), 'metal_dark', V((0, -1, 0)))          # back plate (on the nose case, as the A6M2)
    fan_cap(mb, rings[-1], V((0, pa[-1][0], 0)), 'metal_dark', V((0, 1, 0)))         # split face (dark; seen only through the gap)
    ydr0, ydr1 = pa[-1][0] - 0.004, L.SPLIT_Y + L.SPLIT_GAP / 2 + L.DRUM_INTO
    cylinder(mb, V((0, ydr0, 0)), V((0, ydr1, 0)), L.DRUM_R, N=40, mat='metal_dark')    # drum closing the split (inside the socket)
    parts.append(Part('prop_hub', 'prop', hub_a, mb, info=dict(kind='prop_hub', note='spin axis = Unity +Z; aft spinner piece + split drum (R2)')))
    for k, (bm, fr) in enumerate(_blades(hub_a, 1)):
        parts.append(Part(f'prop_blade_{k}', 'prop_hub', hub_a, bm, frame=fr, info=dict(kind='prop_blade', note='ONE renderer, material prop; aft row (turnDirection +1)')))
    # ---- front row part + cone
    parts.append(Part('prop_fwd', 'fus_engine', tuple(hub_f), None, info=dict(kind='prop_part', note='front contra row (R2, design 3.4)')))
    mf = MeshBuf()
    pf = fwd_cone_profile()
    rings = _lathe(mf, pf, 'spinner')
    tip = V((0, pf[-1][0], 0))
    if pf[-1][1] <= 1e-6:
        fan_cap(mf, rings[-1], tip, 'spinner', V((0, 1, 0)))
    # back face = socket: annulus from the cone radius in to SOCKET_R, a short inner tube forward, closed by a disc
    yb = pf[0][0]
    sock_o = circle_pts(V((0, yb, 0)), V((0, 1, 0)), L.SOCKET_R, 40, ref=V((0, 0, 1)))
    annulus(mf, rings[0], sock_o, 'metal_dark', V((0, -1, 0)))
    sock_e = circle_pts(V((0, yb + L.SOCKET_DEPTH, 0)), V((0, 1, 0)), L.SOCKET_R, 40, ref=V((0, 0, 1)))
    loft(mf, [sock_o, sock_e], 'metal_dark', closed=True, outward=False)
    fan_cap(mf, sock_e, V((0, yb + L.SOCKET_DEPTH, 0)), 'metal_dark', V((0, -1, 0)))
    parts.append(Part('prop_hub_fwd', 'prop_fwd', tuple(hub_f), mf, info=dict(kind='prop_hub', note='spin axis = Unity +Z; front spinner cone (R2)')))
    for k, (bm, fr) in enumerate(_blades(hub_f, -1)):
        parts.append(Part(f'prop_blade_fwd_{k}', 'prop_hub_fwd', tuple(hub_f), bm, frame=fr,
                          info=dict(kind='prop_blade', note='ONE renderer, material prop; front row, mirror-handed (turnDirection -1)')))
    # ---- hub colliders (convex, per row): aft = the aft piece AHEAD of the cowl lip (the part behind it lies inside fus_engine's convex
    # collider; jointed bodies do not collide, AeroPart.cs:366, but the gate wants them apart), front = the cone; never a blade or disc
    ca = [(y, r) for y, r in pa if y >= L.COL_AFT_Y0]
    ca = [(L.COL_AFT_Y0, spinner_r(L.COL_AFT_Y0))] + [q for q in ca if q[0] > L.COL_AFT_Y0 + 1e-4]
    parts.append(Part('prop_aft_colmesh', 'prop', hub_a, colmesh(ca), info=dict(kind='colmesh', note='convex hub collider of prop_aft (Unity: MeshCollider, renderer removed)')))
    parts.append(Part('prop_fwd_colmesh', 'prop_fwd', tuple(hub_f), colmesh(pf), info=dict(kind='colmesh', note='convex hub collider of prop_fwd (Unity: MeshCollider, renderer removed)')))
    return parts


# =============================================================================================== sensor fairings (after the pack)
def fairing_rows():
    """the fairing's rows: every skin station (root part aft of ENGINE_AFT_Y, fus_engine ahead) from the last flush station before the
    groove starts to FAIR_Y1, plus FAIR_Y1 (the window face)."""
    y1 = L.FAIR_Y1 * K
    yt = S.TROUGH_Y[0] * K - 0.001
    root = [y for y in skin_ys('root') if y < S.ENGINE_AFT_Y * K - 1e-9]
    y0 = max(y for y in root if y <= yt)
    ys = sorted({round(y, 9) for y in root if y0 - 1e-9 <= y} | {round(y, 9) for y in skin_ys('fus_engine') if y < y1 - 1e-6} | {round(y1, 9)})
    return [y for y in ys if y0 - 1e-9 <= y <= y1 + 1e-9]


def fairing_grid(side):
    """(rows, columns, top points, raised flags, troughed skin rows): top = the flush cowl surface over the groove, FAIR_LIFT above it
    where the skin lies >= FAIR_MIN_DIP below flush at that row, and exactly ON the skin vertex elsewhere (the edges: no sheet edge, no
    step). A triangle made only of skin vertices is the skin itself and is not built (no coplanar copy: no z-fight)."""
    ys = fairing_rows()
    rt_ = [skin_ring(y, True) for y in ys]
    rf_ = [skin_ring(y, False) for y in ys]
    groove = [{j for j, (a, b) in enumerate(zip(rt, rf)) if (a - b).length > 1e-7 and a.x * side > 0} for rt, rf in zip(rt_, rf_)]
    allj = set().union(*groove)
    cols0 = list(range(min(allj) - 1, max(allj) + 2))
    # no sliver columns: an inner column whose flush point lies within FAIR_MIN_COL of the kept neighbour (the cos^0.6 groove puts a
    # ring point just inside each lip) is dropped, so no fairing triangle is a near-coplanar sliver beside the flush skin
    def gap(j, k):
        return min((rf[j] - rf[k]).length for rf in rf_)
    cols = [cols0[0]]
    for j in cols0[1:-1]:
        if gap(j, cols[-1]) >= L.FAIR_MIN_COL and gap(j, cols0[-1]) >= L.FAIR_MIN_COL:
            cols.append(j)
    cols.append(cols0[-1])
    top, up = [], []
    for i, y in enumerate(ys):
        row, fl = [], []
        for j in cols:
            q = rf_[i][j]
            r_ = j in groove[i] and (rf_[i][j] - rt_[i][j]).length >= L.FAIR_MIN_DIP
            row.append(q + radial(q) * L.FAIR_LIFT if r_ else rt_[i][j].copy())     # shallow skin points: the skin point itself
            fl.append(r_)
        top.append(row)
        up.append(fl)
    return ys, cols, top, up, rt_, groove


def _incircle(face, fn, wv, n=70):
    """centre (on the face plane) and radius of the largest circle inside the window face polygon (grid search)."""
    e_ = fn.cross(wv).normalized()
    o = sum(face, V()) / len(face)
    p2 = [((q - o).dot(wv), (q - o).dot(e_)) for q in face]
    xs, ys_ = [p[0] for p in p2], [p[1] for p in p2]

    def inside(x, y):
        c = False
        for (x1, y1), (x2, y2) in zip(p2, p2[1:] + p2[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
        return c

    def dist(x, y):
        best = 9.0
        for (x1, y1), (x2, y2) in zip(p2, p2[1:] + p2[:1]):
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / max(dx * dx + dy * dy, 1e-18)))
            best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
        return best
    best = (0.0, 0.0, 0.0)
    for i in range(n + 1):
        for j in range(n + 1):
            x = min(xs) + (max(xs) - min(xs)) * i / n
            y = min(ys_) + (max(ys_) - min(ys_)) * j / n
            if inside(x, y):
                d = dist(x, y)
                if d > best[0]:
                    best = (d, x, y)
    pc = o + wv * best[1] + e_ * best[2]
    pc = pc - fn * (pc - face[0]).dot(fn)
    return pc, best[0]


def sensor_fairings(eng_part, root_part=None):
    """design 3.3: fairings in the two cowl troughs from where the groove starts to FAIR_Y1, with a forward-looking window face. R2
    attempt 2: the top is the cowl's own flush surface (FAIR_LIFT over the groove, ON the skin at the edges), triangulated so that no
    triangle lies flat on the skin (each holds a raised corner); the window face is a painted panel holding round tinted panes in dark ring frames.
    Left: faceted IRST dome pane (sensor_irst); right: camera + laser panes (sensor_cam / sensor_laser). Paint faces take the livery UV of the
    nearest skin point (not packed: the atlas stays the A6M2's until R6)."""
    out = []
    for side, name in ((-1, 'sensor_fairing_L'), (1, 'sensor_fairing_R')):
        mb = MeshBuf()
        ys, cols, top, up, rt_, groove = fairing_grid(side)
        nr, nc = len(ys), len(cols)
        for i in range(nr - 1):
            for c in range(nc - 1):
                q = [top[i][c], top[i][c + 1], top[i + 1][c + 1], top[i + 1][c]]
                f = [up[i][c], up[i][c + 1], up[i + 1][c + 1], up[i + 1][c]]
                if not any(f):
                    continue                                            # flush quad: the skin itself
                n_ = radial(sum(q, V()) / 4)
                if f[0] or f[2]:
                    tris = [(0, 1, 2), (0, 2, 3)]
                else:
                    tris = [(1, 2, 3), (1, 3, 0)]
                for t in tris:                                          # both triangles share the raised diagonal corner
                    oriented_quad(mb, [q[k] for k in t], 'paint', n_)
        # window face at FAIR_Y1: from the top row down to the groove floor, its bottom WIN_RAKE ahead of its top (looks forward, up)
        gj = [c for c in range(nc) if cols[c] in groove[-1]]
        ft = top[-1]
        fb = [rt_[-1][cols[c]] + radial(rt_[-1][cols[c]]) * 0.001 for c in gj]
        dep = [(ft[c] - b_).length for c, b_ in zip(gj, fb)]
        fb = [b_ + V((0, L.WIN_RAKE * d_ / max(dep), 0)) for b_, d_ in zip(fb, dep)]
        face = list(ft) + list(reversed(fb))
        fc = sum(face, V()) / len(face)
        wv = (ft[-1] - ft[0]).normalized()
        fn = wv.cross(fb[len(fb) // 2] - (ft[0] + ft[-1]) / 2).normalized()
        if fn.y < 0:
            fn = -fn
        # the face = a painted panel holding round windows: a dark ring frame round a tinted pane (never a dark hole)
        fan_cap(mb, face, fc, 'paint', fn)
        pc, r_in = _incircle(face, fn, wv)
        if side < 0:                                                           # IRST: faceted dome pane (8 facets) in a ring frame
            rp = L.WIN_INSET * r_in
            cylinder(mb, pc - fn * 0.0006, pc + fn * 0.0018, rp + 0.003, N=24, mat='metal_dark')
            e_ = fn.cross(wv).normalized()
            rings = []
            for k, ph in enumerate((0.0, 35.0, 65.0)):
                rr = rp * math.cos(math.radians(ph))
                h_ = 0.0018 + L.WIN_FACET * math.sin(math.radians(ph))
                rings.append([pc + fn * h_ + (wv * math.cos(2 * math.pi * (j + 0.5) / 8) + e_ * math.sin(2 * math.pi * (j + 0.5) / 8)) * rr for j in range(8)])
            loft(mb, rings, 'sensor_glass', closed=True, outward=True, smooth=False)
            fan_cap(mb, rings[-1], pc + fn * (0.0018 + L.WIN_FACET), 'sensor_glass', fn)
        else:                                                                  # camera + laser: two round panes in ringed frames
            for off, r_ in ((-L.CAM_OFF, L.CAM_R), (L.LASER_OFF, L.LASER_R)):
                c = pc + wv * off
                cylinder(mb, c - fn * 0.0006, c + fn * 0.0016, r_ + 0.0028, N=20, mat='metal_dark')
                cylinder(mb, c - fn * 0.0004, c + fn * 0.0028, r_, N=20, mat='sensor_glass')
        out.append(Part(name, 'fus_engine', fc, mb, info=dict(kind='sensor_fairing', note='design 3.3: flush trough fairing (R2 attempt 2); livery UV from the skin under it')))
    borrow_uvs(out, [eng_part] + ([root_part] if root_part is not None else []))
    return out


def borrow_uvs(fairings, skin_parts):
    """give each paint face of the fairings the packed livery UV of the nearest point on the skin parts' paint faces (barycentric)."""
    if not isinstance(skin_parts, (list, tuple)):
        skin_parts = [skin_parts]
    tris = []
    for sp in skin_parts:
        m = sp.mesh
        for f in m.faces:
            if f['mat'] != 'paint' or 'uv_packed' not in f:
                continue
            pts = [m.verts[i] for i in f['idx']]
            c = sum(pts, V()) / len(pts)
            if c.z < 0.25 or abs(abs(c.x) - S.TROUGH_X * K) > 0.12 or not (0.80 < c.y < 1.45):
                continue
            uv = f['uv_packed']
            for k in range(1, len(pts) - 1):
                tris.append((pts[0], pts[k], pts[k + 1], uv[0], uv[k], uv[k + 1]))
    worst = 0.0
    for p in fairings:
        for f in p.mesh.faces:
            if f['mat'] != 'paint':
                continue
            uvs = []
            for i in f['idx']:
                q = p.mesh.verts[i]
                best = None
                for a, b, c, ua, ub, uc in tris:
                    cp = closest_point_on_tri(q, a, b, c)
                    d = (cp - q).length
                    if best is None or d < best[0]:
                        best = (d, cp, a, b, c, ua, ub, uc)
                d, cp, a, b, c, ua, ub, uc = best
                worst = max(worst, d)
                w = barycentric_transform(cp, a, b, c, V((ua[0], ua[1], 0)), V((ub[0], ub[1], 0)), V((uc[0], uc[1], 0)))
                uvs.append((w.x, w.y))
            f['uv_packed'] = uvs
    return worst
