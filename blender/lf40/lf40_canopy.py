"""LF-40 R4 canopy: NEW geometry generated around the R0 measured stations (docs/lf40_design.md 3.6, 15 R4, 20; orchestrator decision
2026-11-28: the R0 proxy - the A6M2 canopy warped by the lift law - is a measuring tool, never the shipped canopy).

ONE station table drives every piece of both layers, so bows, rails, sills and glass come from the SAME section curves (nothing is
pushed, clamped or swept after the fact):

  * section(y, layer)       the A6M2 glass section family (a6m2_canopy's CK_U shape on the A6M2 CANOPY table, here interpolated with a
                            monotone cubic instead of piecewise-linear, so rails along y have no kinks at the table rows) LIFTED to the
                            L4 level top: the apex rises to one level H = 1.135 (y -0.35..-1.12; ramped in from the windscreen foot +0.20
                            and faired out by -1.98, R0 profile L4), and each point rises by r(y) * g(h), g a C2 smootherstep over the
                            lowest LIFT_BAND of glass above the foot (the R0 lift law used 0.07 m: its bow bent sharply where the band
                            ended, R4 leftover (a)); the sill / foot keeps its A6M2 height and width in both layers.
  * hood_section(y, layer)  the section offset HOOD_LIFT outward along its own normal and RE-SEATED on the fuselage skin (exterior: the
                            foot runs down its own tangent to the skin, so the hood sill lies on the skin outboard of the fixed sill; R4
                            gate (d)); the hood slides over the fixed glazing with HOOD_LIFT minus the frame depths to spare.
  * bows                    A6M2 bow section (a6m2_canopy's flat strip with rounded edges, FW x FH / FI; cockpit view 30 x 3 / 8) swept
                            around a station's own glass section (legs 12 mm below the foot into the skin / sill); exactly one hood aft
                            bow (-1.358..-1.398) and one rear front bow (-1.404..-1.444) with a 6 mm gap.
  * rails                   swept along y through points ON their glass (sill = the glass foot; mid rail = a height share of the section;
                            spine on the hood crown), INSET 2 mm from both bow faces so a rail always runs inside every bow it crosses and
                            ends inside the bow it meets (gates (b), (a)); the rear mid rail starts at the hood mid rail's height and slope
                            (no step across the bow pair) and eases to the A6M2 rear-rail end.
  * windscreen              flat front armour pane + two flat quarter panes (A, B, D, C coplanar by construction: D is where the pane
                            plane meets the arch), a ruled top transparency, a heavier armoured frame (40 x 14 mm), a thick flat inner
                            armour pane 35 mm behind the front pane in a closed tunnel, sill fairings under the straight pane bottoms.
  * MDC                     a thin dark cord on the inside of the hood glass (centre line + one loop each side), on the hood.

Parts keep the A6M2 names (canopy_windscreen / canopy_hood / canopy_rear exterior; ckcanopy_fixed / ckcanopy_hood cockpit view) so the
Unity layer split (exteriorRenderers / cockpitRenderers) and the hood Canopy are unchanged. Built metres, Blender frame (x right, y
forward, z up). TAGS records the vertex range of every bow / rail / pane per part (build_lf40 turns them into vertex groups for the
checks and the failure paths).
"""
import math
from mathutils import Vector as V
import a6m2_spec as S
import a6m2_canopy as AC
import lf40_spec as L
import lf40_r0_math as M
from b25h_geom import MeshBuf, fan_cap, planar_uv
from b25h_parts import Part

K = S.K
TAGS = {}           # part name -> [(tag, first vertex, end vertex)] in that part's MeshBuf
LOG = {}


def _AP():
    import a6m2_parts as AP
    return AP


# ------------------------------------------------------------------------------------------------ smooth station table
def _pchip(xs, ys, x):
    """monotone cubic (Fritsch-Carlson) through (xs ascending, ys) at x, clamped."""
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (3 * (h[i - 1] + h[i])) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i]) for i in range(1, n - 1)] + [d[-1]]
    i = max(j for j in range(n - 1) if xs[j] <= x)
    t = (x - xs[i]) / h[i]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


_TAB = sorted(S.CANOPY, key=lambda r: r[0])


def tab(yb, col):
    return _pchip([r[0] for r in _TAB], [r[col] for r in _TAB], yb / K)


# ------------------------------------------------------------------------------------------------ section family
def base_half(yb, layer, m=None):
    """right half of the A6M2 glass section (a6m2_canopy._ck_profile's CK_U shape and smoothing) on the smooth table: foot -> apex."""
    m = m or L.CAN_HALF_N
    xs = tab(yb, 1) * K
    zt = tab(yb, 2) * K
    zb = _AP().body_z_at(xs, yb) if layer == 'ext' else AC.CK_ZB * K
    poly = [V((f * xs, yb, zb + u * (zt - zb))) for u, f in AC.CK_U]
    dense = []
    for a_, b_ in zip(poly, poly[1:]):
        for k in range(8):
            dense.append(a_ + (b_ - a_) * (k / 8))
    dense.append(poly[-1])
    for _ in range(12):
        dense = [dense[0]] + [(dense[i - 1] + dense[i] * 2 + dense[i + 1]) / 4 for i in range(1, len(dense) - 1)] + [V((0.0, yb, (dense[-1].z + dense[-2].z) / 2))]
    return resample(dense, m)


def resample(poly, m):
    Lc = [0.0]
    for a_, b_ in zip(poly, poly[1:]):
        Lc.append(Lc[-1] + (b_ - a_).length)
    out = []
    j = 0
    for k in range(m + 1):
        t = Lc[-1] * k / m
        while j < len(Lc) - 2 and Lc[j + 1] < t:
            j += 1
        f = (t - Lc[j]) / max(Lc[j + 1] - Lc[j], 1e-12)
        out.append(poly[j] + (poly[j + 1] - poly[j]) * min(max(f, 0.0), 1.0))
    return out


def apex_a6m2(yb):
    return base_half(yb, 'ext', 32)[-1].z


def rise(yb):
    """the L4 level-top rise at y (built): one level H over the plateau, trap-ramped in / out (lf40_r0_math.rise_amounts law)."""
    w = M.rise_weight(yb, L.CAN_PROFILE)
    return max(L.CAN_LEVEL_H - apex_a6m2(yb), 0.0) * w


def smootherstep(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def section_half(yb, layer, m=None):
    """the LF-40 fixed glass half section at y: the A6M2 half lifted to the level top (rise r(y) * g(h above the foot))."""
    m = m or L.CAN_HALF_N
    b = base_half(yb, layer, 96)
    r = rise(yb)
    z0 = b[0].z
    out = [V((p.x, p.y, p.z + r * smootherstep((p.z - z0) / L.CAN_LIFT_BAND))) for p in b]
    return resample(out, m)


def normals2d(half):
    """outward unit normals (x-z plane) of a half section foot -> apex; the apex normal is straight up."""
    n = []
    for i in range(len(half)):
        a = half[max(i - 1, 0)]
        b = half[min(i + 1, len(half) - 1)]
        t = (b - a)
        nn = V((t.z, 0.0, -t.x))
        if nn.x < 0 and i < len(half) - 1:
            nn = -nn
        if nn.length < 1e-9:
            nn = V((0, 0, 1))
        n.append(nn.normalized())
    n[-1] = V((0, 0, 1))
    return n


def offset_half(half, d):
    ns = normals2d(half)
    out = [p + nn * d for p, nn in zip(half, ns)]
    out[-1] = V((0.0, out[-1].y, out[-1].z))
    return out


def reseat_foot(half, yb, layer, depth=0.0):
    """extend the half's foot down its own tangent until it meets the fuselage skin (exterior) or the A6M2 cockpit sill height (cockpit
    view); returns the half with that point replacing / preceding the first point."""
    p0, p1 = half[0], half[1]
    t = (p0 - p1).normalized()                        # downward along the glass
    if layer == 'ext':
        f = lambda q: q.z - _AP().body_z_at(q.x, yb) - depth
    else:
        f = lambda q: q.z - AC.CK_ZB * K - depth
    if f(p0) <= 0:                                     # already at / under the skin: walk up to the crossing
        lo, hi = 0.0, 0.0
        q = p0
        for k in range(1, 200):
            q = p0 + (p1 - p0) * (k / 50.0)
            if f(q) > 0:
                break
        a, b = p0, q
    else:
        a, b = p0 + t * 0.20, p0
    for _ in range(50):
        mid = (a + b) / 2
        if f(mid) > 0:
            b = mid
        else:
            a = mid
    foot = (a + b) / 2
    rest = [p for p in half if f(p) > 0.0005]
    return [foot] + rest


def hood_half(yb, layer, m=None):
    m = m or L.CAN_HALF_N
    h = offset_half(section_half(yb, layer, m), L.CAN_HOOD_LIFT)
    return resample(reseat_foot(h, yb, layer, depth=(-L.CAN_CK_HOOD_DROP if layer == 'ck' else 0.0)), m)


def full(half):
    return half + [V((-p.x, p.y, p.z)) for p in reversed(half[:-1])]


def full_normals(half):
    n = normals2d(half)
    return n + [V((-q.x, q.y, q.z)) for q in reversed(n[:-1])]


def z_at_share(half, q):
    return half[0].z + q * (half[-1].z - half[0].z)


def point_at_z(half, z):
    """outer-side point (x > 0) of a half section at height z (the half rises monotonically foot -> apex), with its normal."""
    ns = normals2d(half)
    for i in range(len(half) - 1):
        a, b = half[i], half[i + 1]
        if (a.z - z) * (b.z - z) <= 0 and abs(b.z - a.z) > 1e-12:
            f = (z - a.z) / (b.z - a.z)
            return a + (b - a) * f, (ns[i] + (ns[i + 1] - ns[i]) * f).normalized()
    return (half[0], ns[0]) if z < half[0].z else (half[-1], ns[-1])


# ------------------------------------------------------------------------------------------------ frame profile + mitred sweep
def profile(fw, fh, fi, fc, mats):
    """a6m2_canopy's bow section (flat strip with rounded edges, 3 points per 90 deg corner + the end points): outer face fh proud of
    the path, inner face fi under it; mats = (outer, inner)."""
    w = fw / 2
    pts, mm = [], []
    corners = [((w - fc, fh - fc), 0), ((-w + fc, fh - fc), 90), ((-w + fc, -fi + fc), 180), ((w - fc, -fi + fc), 270)]
    for (cx, cy), a0 in corners:
        for k in range(4):
            a = math.radians(a0 + 30 * k)
            pts.append((cx + fc * math.cos(a), cy + fc * math.sin(a)))
    for i in range(len(pts)):
        ym = (pts[i][1] + pts[(i + 1) % len(pts)][1]) / 2
        mm.append(mats[0] if ym >= 0 else mats[1])
    return pts, mm


def sweep(mb, path, normals, prof, closed=False, cap_mat=None, profs=None):
    """bevelled bar along path with outward normals (a6m2_canopy.sweep: mitred joints, side offset along the bisector / cos); profs = one
    profile point list per path point (same count, R4B tapered posts), else prof everywhere."""
    P = [V(p) for p in path]
    N = [V(n).normalized() for n in normals]
    n = len(P)
    pr, pm = prof
    profs = profs or [pr] * n
    rings = []
    for i in range(n):
        if closed:
            a, b = P[i - 1], P[(i + 1) % n]
            t0, t1 = (P[i] - a).normalized(), (b - P[i]).normalized()
        else:
            t0 = (P[i] - P[i - 1]).normalized() if i > 0 else (P[1] - P[0]).normalized()
            t1 = (P[i + 1] - P[i]).normalized() if i < n - 1 else t0
        Ni = N[i]
        s0, s1 = t0.cross(Ni).normalized(), t1.cross(Ni).normalized()
        sm = s0 + s1
        if sm.length < 1e-6:
            sm = s0
        sm.normalize()
        k = 1.0 / max(sm.dot(s0), 0.35)
        rings.append([P[i] + sm * (sx * k) + Ni * sn for sx, sn in profs[i]])
    m = len(pr)
    idx = [[mb.v(p) for p in r] for r in rings]
    for i in range(n if closed else n - 1):
        r0, r1 = idx[i], idx[(i + 1) % n]
        for j in range(m):
            j1 = (j + 1) % m
            q = [r0[j], r1[j], r1[j1], r0[j1]]
            pts = [mb.verts[x] for x in q]
            c = sum(pts, V()) / 4
            ctr = (P[i] + P[(i + 1) % n]) / 2
            nrm = (pts[1] - pts[0]).cross(pts[3] - pts[0])
            if nrm.dot(c - ctr) < 0:
                q = [q[0], q[3], q[2], q[1]]
            mb.face(q, pm[j], None, True)
    if not closed:
        cm = cap_mat or pm[0]
        for r, tw in ((rings[0], P[0] - P[1]), (rings[-1], P[-1] - P[-2])):
            fan_cap(mb, r, sum(r, V()) / m, cm, tw, uvfunc=(lambda p, t=tw: planar_uv(p, t)) if cm == 'paint' else None)
    return mb


def prof_of(layer, kind):
    fw, fh, fi, fc = L.CAN_FRAME[layer][kind]
    mats = ('paint', 'ck_frame') if layer == 'ext' else ('ck_frame', 'ck_frame')
    return profile(fw, fh, fi, fc, mats)


# ------------------------------------------------------------------------------------------------ glass
def glass_strip(mb, A, B, toward=None):
    """two-sided glass between two polylines of equal length (each quad twice, opposite windings)."""
    for i in range(len(A) - 1):
        q = [A[i], A[i + 1], B[i + 1], B[i]]
        for sgn in (1, -1):
            qq = q if sgn > 0 else [q[0], q[3], q[2], q[1]]
            mb.poly(qq, 'glass', None, False)


R8 = True                                                 # user test of r7b: cords into the bows, the exterior sheets get both faces; False = r7b
R7B = True                                                # cockpit view (first game test); False = the R4-R6 canopy
CK_SKIRT_Y = -1.640                                        # R7b: end of the cockpit-view hood glass over the fixed rear glazing
LIP_Y0 = -1.362                                           # R7b rear lip: its front edge, at the hood aft bow's front edge
# R7b (first game test: the left cockpit wall was see-through): the two coincident windings of an opaque sheet share their vertices after the
# 10 um weld (build_lf40 remove_doubles), and a mesh cannot hold two faces on one vertex set: only the FIRST winding survived, so the sheets of the
# mirrored side faced away from the pilot and Unity culled them. In the cockpit view a sheet is ONE face, wound to the side the pilot sees.
# (glass keeps the old form: the cockpit-view glass material draws both faces, _Cull 0.) The exterior layer is unchanged.
def facing(q, toward):
    nn = (q[1] - q[0]).cross(q[3] - q[0])
    if nn.length < 1e-14:
        nn = (q[2] - q[0]).cross(q[3] - q[1])
    return list(q) if nn.dot(toward) >= 0 else [q[0], q[3], q[2], q[1]]


def glass_rings(mb, rings):
    for a, b in zip(rings, rings[1:]):
        glass_strip(mb, a, b)


def ys_between(y0, y1, step):
    n = max(2, int(math.ceil(abs(y0 - y1) / step)))
    return [y0 + (y1 - y0) * k / n for k in range(n + 1)]


class Piece:
    """a part's MeshBuf + its tag ranges."""

    def __init__(self, name):
        self.name, self.mb, self.tags = name, MeshBuf(), []

    def add(self, tag, sub):
        i0 = len(self.mb.verts)
        self.mb.extend(sub)
        self.tags.append((tag, i0, len(self.mb.verts)))


# ------------------------------------------------------------------------------------------------ bows and rails
def bow(half, layer, kind='bow', leg=0.012):
    """bow swept round a station's full section (both feet extended `leg` down their own tangent)."""
    P = full(half)
    N = full_normals(half)
    t0 = (P[0] - P[1]).normalized()
    t1 = (P[-1] - P[-2]).normalized()
    P = [P[0] + t0 * leg] + P + [P[-1] + t1 * leg]
    N = [N[0]] + N + [N[-1]]
    mb = MeshBuf()
    sweep(mb, P, N, prof_of(layer, kind))
    return mb, P


def rail(pts, nrms, layer, kind='rail'):
    mb = MeshBuf()
    sweep(mb, pts, nrms, prof_of(layer, kind))
    return mb


def rail_path(stations, fn):
    """points + normals of a rail: fn(y) -> (point on the glass, normal)."""
    P, N = [], []
    for y in stations:
        p, n_ = fn(y)
        P.append(p); N.append(n_)
    return P, N


def mirror_pts(P):
    return [V((-p.x, p.y, p.z)) for p in P]


def mirror_n(N):
    return [V((-n.x, n.y, n.z)) for n in N]


def hermite(y, y0, z0, s0, y1, z1, s1):
    """cubic Hermite z(y) between (y0, z0, dz/dy s0) and (y1, z1, s1)."""
    h = y1 - y0
    t = (y - y0) / h
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * z0 + h10 * h * s0 + h01 * z1 + h11 * h * s1


# ------------------------------------------------------------------------------------------------ conformal frames (R4 attempt 1, build 3)
# A bow or rail swept with ONE constant section stands on its glass only along its centre line: where the glass slopes across the frame's
# width (the rear glazing falls 37 deg, the hood ramp rises) the glass came out through the frame's front half (built check: up to 8.7 mm
# through; the R0 proxy's "glass outside the bow" again). So every frame point is placed ON its own glass section: a bow point at
# (station y + along-y offset, arch parameter tau) and a rail point at (station y, arc length s + across offset) take the glass section at
# THAT y, then its normal offset. Bows stand FH over the glass everywhere and rails 2 mm under the bows' outer faces everywhere.
_SEC_CACHE = {}


def _sec(kind, layer, y, n):
    key = (kind, layer, round(y, 5), n)
    if key not in _SEC_CACHE:
        h = hood_half(y, layer, n) if kind == 'hood' else section_half(y, layer, n)
        _SEC_CACHE[key] = (h, normals2d(h))
    return _SEC_CACHE[key]


def _arc(h):
    Lc = [0.0]
    for a_, b_ in zip(h, h[1:]):
        Lc.append(Lc[-1] + (b_ - a_).length)
    return Lc


def half_at_s(h, ns, s):
    """point + normal on a half section at arc length s from the foot (s < 0: extended down the foot tangent; s > length: the mirror side)."""
    Lc = _arc(h)
    if s <= 0:
        t = (h[0] - h[1]).normalized()
        return h[0] + t * (-s), ns[0]
    if s >= Lc[-1] - 1e-12:
        if s <= Lc[-1] + 1e-12:
            return h[-1], ns[-1]
    if s > Lc[-1]:                                      # over the apex onto the left half (mirror)
        q, nq = half_at_s(h, ns, 2 * Lc[-1] - s)
        return V((-q.x, q.y, q.z)), V((-nq.x, nq.y, nq.z))
    j = max(i for i in range(len(Lc) - 1) if Lc[i] <= s)
    f = (s - Lc[j]) / max(Lc[j + 1] - Lc[j], 1e-12)
    n_ = (ns[j] + (ns[j + 1] - ns[j]) * f)
    if n_.length < 1e-9:
        n_ = ns[j]
    return h[j] + (h[j + 1] - h[j]) * f, n_.normalized()


def s_at_z(h, z):
    """arc length from the foot of the point at height z (the half rises monotonically)."""
    Lc = _arc(h)
    for i in range(len(h) - 1):
        a, b = h[i], h[i + 1]
        if (a.z - z) * (b.z - z) <= 0 and abs(b.z - a.z) > 1e-12:
            return Lc[i] + (Lc[i + 1] - Lc[i]) * (z - a.z) / (b.z - a.z)
    return 0.0 if z < h[0].z else Lc[-1]


def _loft_rings(mb, rings, pm, closed_ring=True, caps=True, cap_mat=None):
    """quads between consecutive rings (each ring = the profile points in order), faces oriented away from the ring centre; fan caps."""
    m = len(rings[0])
    idx = [[mb.v(p) for p in r] for r in rings]
    for i in range(len(rings) - 1):
        c0 = sum(rings[i], V()) / m
        c1 = sum(rings[i + 1], V()) / m
        ctr = (c0 + c1) / 2
        for j in range(m):
            j1 = (j + 1) % m
            q = [idx[i][j], idx[i + 1][j], idx[i + 1][j1], idx[i][j1]]
            pts = [mb.verts[x] for x in q]
            c = sum(pts, V()) / 4
            nrm = (pts[1] - pts[0]).cross(pts[3] - pts[0])
            if nrm.length < 1e-14:
                nrm = (pts[2] - pts[0]).cross(pts[3] - pts[1])
            if nrm.dot(c - ctr) < 0:
                q = [q[0], q[3], q[2], q[1]]
            mb.face(q, pm[j], None, True)
    if caps:
        for r, nb in ((rings[0], rings[1]), (rings[-1], rings[-2])):
            c = sum(r, V()) / m
            tw = c - sum(nb, V()) / m
            cm = cap_mat or pm[0]
            fan_cap(mb, r, c, cm, tw, uvfunc=(lambda p, t=tw: planar_uv(p, t)) if cm == 'paint' else None)


def bow_conformal(kind, layer, yc, prof_kind='bow', leg=None, n=None):
    """a bow round the arch at station yc whose every point sits on its own glass section: profile point (px along y, py along the normal)
    at arch parameter tau in [-1 - leg, 1 + leg] (tau = signed arc share from the apex; the legs run on down the foot tangent)."""
    n = n or L.CAN_BOW_N
    leg = L.CAN_LEG if leg is None else leg
    pr, pm = prof_of(layer, prof_kind)
    rings = []
    taus = [-1.0 + 2.0 * k / (2 * n) for k in range(2 * n + 1)]
    for tau in taus:
        ring = []
        for px, py in pr:
            h, ns = _sec(kind, layer, yc + px, n)
            Lh = _arc(h)[-1]
            s = Lh * (1.0 - abs(tau))                  # arc length from the foot on the side tau points to
            q, nq = half_at_s(h, ns, s)
            if tau < 0:
                q, nq = V((-q.x, q.y, q.z)), V((-nq.x, nq.y, nq.z))
            ring.append(q + nq * py)
        rings.append(ring)
    # legs: continue each end ring down its own foot tangent
    for end in (0, -1):
        r0, r1 = rings[end], rings[1 if end == 0 else -2]
        ext = [p + (p - q).normalized() * leg for p, q in zip(r0, r1)]
        if end == 0:
            rings.insert(0, ext)
        else:
            rings.append(ext)
    mb = MeshBuf()
    _loft_rings(mb, rings, pm)
    return mb


def rail_conformal(kind, layer, ys, s_fn, prof_kind='rail', side=1, across=None):
    """a rail along y: at each station the profile point (px across the rail = along the section arc, py along the normal) sits at arc
    length s_fn(y) + px (+ across offset) on that station's own glass section; side -1 mirrors it."""
    pr, pm = prof_of(layer, prof_kind)
    rings = []
    for y in ys:
        h, ns = _sec(kind, layer, y, L.CAN_GLASS_N)
        sc = s_fn(y, h)
        ring = []
        for px, py in pr:
            q, nq = half_at_s(h, ns, sc + px + (across or 0.0))
            if side < 0:
                q, nq = V((-q.x, q.y, q.z)), V((-nq.x, nq.y, nq.z))
            ring.append(q + nq * py)
        rings.append(ring)
    mb = MeshBuf()
    _loft_rings(mb, rings, pm)
    return mb


# ------------------------------------------------------------------------------------------------ windscreen
def knuckle(sources, layer, axis_z=0.40):
    """R4B joined windscreen frame: the convex hull of the rings that meet at a frame corner (sources = [(MeshBuf, centre, radius)]: every
    vertex of that member within radius of the corner), so the front-pane loop corner and the quarter-pane member leaving it are ONE solid
    with no notch, gap or exposed end face (visual review of 5c6a53b: the loop's top bar stood proud of the post, with a lit gap between).
    Faces looking away from the canopy axis are the outer frame colour ('paint' exterior), the rest the inner frame colour."""
    import bmesh
    pts, seen = [], set()
    for mb_, c, r in sources:
        for p in mb_.verts:
            k = tuple(round(x, 7) for x in p)
            if (V(p) - c).length <= r and k not in seen:
                seen.add(k); pts.append(V(p))
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=list(bm.verts))
    drop = list({g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if drop:
        bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    out = MeshBuf()
    vi = {}
    for v in bm.verts:
        vi[v.index] = out.v(v.co.copy())
    for f in bm.faces:
        c = f.calc_center_median()
        away = V((c.x, 0.0, c.z - axis_z))
        mat = ('paint' if f.normal.dot(away.normalized()) > 0.25 else 'ck_frame') if layer == 'ext' else 'ck_frame'
        out.face([vi[v.index] for v in f.verts], mat, None, False)
    bm.free()
    return out


def plane_of(a, b, c):
    n = (b - a).cross(c - a).normalized()
    return n, n.dot(a)


def windscreen(layer, piece):
    """flat front pane + flat quarter panes + ruled top transparency + armour pane in a tunnel + frames + sill fairings."""
    AP = _AP()
    ya, yt, yf = L.CAN_Y['arch'], L.CAN_Y['ws_top'], L.CAN_Y['ws_front']
    arch = section_half(ya, layer, L.CAN_BOW_N)
    C = arch[0]
    ht = L.CAN_WS_HALF_TOP
    zB = AC.EXT['fp_top_z'] * K + rise(yt)            # the A6M2 pane top raised by the L4 law (R0: windscreen +94 mm)
    B = V((ht, yt, zB))
    zA = max(AP.body_z_at(x, yf) for x in (0.0, 0.04, 0.08, 0.12, 0.16)) + 0.002 if layer == 'ext' else max(AP.body_z_at(0.0, yf) + 0.002, AC.CK_ZB * K)
    # D (the quarter pane's aft top corner on the arch) is chosen so the pane plane through B, C, D meets the front-pane foot line at the
    # A6M2 front-pane bottom half width: A, B, D, C are then coplanar by construction (one flat quarter pane per side)
    best = None
    for iD in range(2, len(arch) - 4):
        n_q, d_q = plane_of(C, arch[iD], B)
        if n_q.x < 0:
            n_q, d_q = -n_q, -d_q
        if abs(n_q.x) < 1e-6:
            continue
        xA = (d_q - n_q.y * yf - n_q.z * zA) / n_q.x
        if xA > 0.02 and (best is None or abs(xA - L.CAN_WS_HALF_BOT) < abs(best[1] - L.CAN_WS_HALF_BOT)):
            best = (iD, xA, n_q, d_q)
    iD, xA, n_q, d_q = best
    D = arch[iD]
    A = V((xA, yf, zA))
    LOG.setdefault('windscreen', {})[layer] = dict(A=[round(c, 4) for c in A], B=[round(c, 4) for c in B], C=[round(c, 4) for c in C], D=[round(c, 4) for c in D])
    AL, BL, CL, DL = [V((-p.x, p.y, p.z)) for p in (A, B, C, D)]
    g = MeshBuf()
    # front pane (planar: symmetric trapezoid)
    nb = 8
    rows = [[AL + (A - AL) * (k / nb) + ((BL + (B - BL) * (k / nb)) - (AL + (A - AL) * (k / nb))) * (j / 6) for k in range(nb + 1)] for j in range(7)]
    gp = MeshBuf(); glass_rings(gp, rows); piece.add('pane_front', gp)
    # quarter panes (A, B, D, C coplanar): bilinear between the post A-B and the arch chord C-D
    for s_, (a, b, c, d) in (('R', (A, B, C, D)), ('L', (AL, BL, CL, DL))):
        rows = [[a + (b - a) * (j / 6), c + (d - c) * (j / 6)] for j in range(7)]
        rows2 = [[r[0] + (r[1] - r[0]) * (k / 8) for k in range(9)] for r in rows]
        gq = MeshBuf(); glass_rings(gq, rows2); piece.add(f'pane_quarter_{s_}', gq)
    # the arch eases from the quarter pane's straight aft edge (C -> D) onto the section: a quadratic blend from D (tangent = the chord)
    # to D2, CAN_WS_FILLET further up the arch (tangent = the section's): no corner in the arch bow (kink gate), the quarter pane stays flat
    Lc_ = _arc(arch)
    s2 = Lc_[iD] + L.CAN_WS_FILLET
    i2 = min(range(len(arch)), key=lambda i: abs(Lc_[i] - s2))
    D2 = arch[i2]
    cd = (D - C).normalized()
    t2 = (arch[min(i2 + 1, len(arch) - 1)] - arch[i2 - 1]).normalized()
    # control point: where the chord line meets the section tangent line at D2 (2D, x-z plane), else the chord extended by half the gap
    den = cd.x * t2.z - cd.z * t2.x
    if abs(den) > 1e-6:
        u = ((D2.x - D.x) * t2.z - (D2.z - D.z) * t2.x) / den
        Pc = D + cd * max(0.0, min(u, (D2 - D).length))
    else:
        Pc = D + cd * ((D2 - D).length * 0.5)
    fil = [D * ((1 - t) ** 2) + Pc * (2 * t * (1 - t)) + D2 * (t * t) for t in [k / 10 for k in range(11)]]
    archU = fil + arch[i2 + 1:]                              # D -> fillet -> D2 -> apex (right half of the arch above the quarter pane)
    LOG['windscreen'][layer].update(D2=[round(c, 4) for c in D2], fillet_arc_m=L.CAN_WS_FILLET)
    # top transparency: ruled from the top bar B_R -> B_L to the arch D_R -> fillet -> apex -> D_L
    top = archU
    topF = top + [V((-p.x, p.y, p.z)) for p in reversed(top[:-1])]
    nT = len(topF)
    front = [B + (BL - B) * (k / (nT - 1)) for k in range(nT)]
    rows = [[front[k] + (topF[k] - front[k]) * (j / 6) for k in range(nT)] for j in range(7)]
    gt = MeshBuf(); glass_rings(gt, rows); piece.add('pane_top', gt)
    # armour pane (design 3.6): a flat pane parallel to the front pane, CAN_ARMOUR_BACK behind it, inset by half a frame width, in a
    # closed tunnel from the front-pane loop's inner edge (opaque frame colour)
    npf = (A - AL).cross(BL - AL).normalized()
    if npf.y < 0:
        npf = -npf
    inset = L.CAN_FRAME[layer]['ws'][0] * 0.5
    def shrink(p, c, d):
        return p + (c - p).normalized() * d
    cen = (A + AL + B + BL) / 4
    loop = [AL, A, B, BL]
    inner = [shrink(p, cen, inset * L.CAN_ARMOUR_INSET) for p in loop]
    back = [p - npf * L.CAN_ARMOUR_BACK for p in inner]
    ga = MeshBuf()
    rows = [[back[0] + (back[1] - back[0]) * (k / 4) + ((back[3] + (back[2] - back[3]) * (k / 4)) - (back[0] + (back[1] - back[0]) * (k / 4))) * (j / 4) for k in range(5)] for j in range(5)]
    glass_rings(ga, rows)
    piece.add('pane_armour', ga)
    tun = MeshBuf()
    for i in range(4):
        a, b = inner[i], inner[(i + 1) % 4]
        q = [a - npf * 0.002, b - npf * 0.002, b - npf * (L.CAN_ARMOUR_BACK + 0.004), a - npf * (L.CAN_ARMOUR_BACK + 0.004)]
        if R8 or (R7B and layer == 'ck'):                  # seen from the seat through the pane: it faces the pane's middle
            cen_ = (inner[0] + inner[1] + inner[2] + inner[3]) / 4
            grow = lambda p: p + (p - cen_ - npf * (p - cen_).dot(npf)).normalized() * 0.0014
            mid_ = cen_ - (a + b) / 2
            o_ = [grow(p) for p in q]                        # its outer side, ~1 mm off, mitred at the corners (seen over the pane's top edge), rims closed
            tun.poly(facing(q, mid_), 'ck_frame', None, True)
            tun.poly(facing(o_, -mid_), 'ck_frame', None, True)
            tun.poly(facing([q[0], q[1], o_[1], o_[0]], npf), 'ck_frame', None, True)
            tun.poly(facing([q[3], q[2], o_[2], o_[3]], -npf), 'ck_frame', None, True)
            continue
        for sgn in (1, -1):
            qq = q if sgn > 0 else [q[0], q[3], q[2], q[1]]
            tun.poly(qq, 'ck_frame', None, True)
    piece.add('armour_tunnel', tun)
    # frames: front pane loop (heavy), posts B -> D, base rails A -> C (straight), the arch (chord C -> D, then the section over the top)
    f = MeshBuf()
    if L.R4B:
        # R4B: the loop's side bars are the corner posts between the front and quarter panes: they face the bisector of the two pane normals
        # (attempt 1 / build t3 faced them with the front pane, so seen from the quarter pane the corner stood 9 mm proud of the top member);
        # the top and bottom bars keep the front-pane normal and turn to the bisector within one frame width of each corner
        e = L.CAN_FRAME[layer]['ws'][0]
        nR = n_q if n_q.x > 0 else V((-n_q.x, n_q.y, n_q.z))
        nL = V((-nR.x, nR.y, nR.z))
        bR, bL_ = (npf + nR).normalized(), (npf + nL).normalized()
        P_, N_ = [], []
        for c_, prev, nxt, nb in ((AL, BL, A, bL_), (A, AL, B, bR), (B, A, BL, bR), (BL, B, AL, bL_)):
            P_ += [c_ + (prev - c_).normalized() * e, c_, c_ + (nxt - c_).normalized() * e]
            side_prev = (c_ in (A, B) and prev in (A, B)) or (c_ in (AL, BL) and prev in (AL, BL))
            side_next = (c_ in (A, B) and nxt in (A, B)) or (c_ in (AL, BL) and nxt in (AL, BL))
            N_ += [nb if side_prev else npf, nb, nb if side_next else npf]
        sweep(f, P_, N_, prof_of(layer, 'ws'), closed=True)
    else:
        sweep(f, [AL, A, B, BL], [npf] * 4, prof_of(layer, 'ws'), closed=True)
    piece.add('ws_loop', f)
    posts, bases = {}, {}
    for s_, (b, d) in (('R', (B, D)), ('L', (BL, DL))):
        nq = n_q if s_ == 'R' else V((-n_q.x, n_q.y, n_q.z))
        fd = MeshBuf()
        if L.R4B:
            # R4B: the post starts AT the loop corner B (the knuckle joins them) and runs into the arch to 4 mm short of its centre line,
            # tapering from the loop section to CAN_POST_END (0.5 mm over the arch face) so its top meets the arch without a step
            d2 = d - (d - b).normalized() * 0.004
            b1 = b + (d - b).normalized() * L.CAN_KNUCKLE_RUN * L.CAN_FRAME[layer]['ws'][0]   # the knuckle fairs the loop corner down to here
            n_ = 4
            path = [b1 + (d2 - b1) * (k / n_) for k in range(n_ + 1)]
            w0, w1 = L.CAN_FRAME[layer]['post'], L.CAN_POST_END[layer]
            mats_ = prof_of(layer, 'post')[1]
            profs = [profile(*[a0 + (a1 - a0) * (k / n_) for a0, a1 in zip(w0, w1)], mats_)[0] for k in range(n_ + 1)]
            sweep(fd, path, [nq] * len(path), prof_of(layer, 'post'), profs=profs)
        else:
            b2 = b + (d - b).normalized() * (L.CAN_FRAME[layer]['ws'][0] * 0.5)
            d2 = d - (d - b).normalized() * 0.010                  # the post ends 10 mm short of the arch centre line, inside the arch, 0.5 mm under its face
            sweep(fd, [b2, d2], [nq, nq], prof_of(layer, 'post'))
        posts[s_] = fd
        piece.add(f'ws_post_{s_}', fd)
    for s_, (a, c) in (('R', (A, C)), ('L', (AL, CL))):
        nq = n_q if s_ == 'R' else V((-n_q.x, n_q.y, n_q.z))
        fr = MeshBuf()
        a2 = a + (c - a).normalized() * (L.CAN_KNUCKLE_RUN * L.CAN_FRAME[layer]['ws'][0] if L.R4B else 0.012)   # R4B: the knuckle fairs the loop corner down to it
        sweep(fr, [a2, c], [nq, nq], prof_of(layer, 'rail'))
        bases[s_] = fr
        piece.add(f'rail_ws_base_{s_}', fr)
    if L.R4B:
        rk = L.CAN_FRAME[layer]['ws'][0] * L.CAN_KNUCKLE_R
        for s_, (a, b) in (('R', (A, B)), ('L', (AL, BL))):
            # the member's FIRST ring (it starts CAN_KNUCKLE_RUN loop widths from the corner): the hull is a fairing from the loop corner down
            # onto the member (attempt 2 build t1 joined them AT the corner: the loop corner still stood 5-9 mm over the post with a cliff)
            rm = 0.026
            run_ = L.CAN_KNUCKLE_RUN * L.CAN_FRAME[layer]['ws'][0]
            b1 = b + ((D if s_ == "R" else DL) - b).normalized() * run_
            a1 = a + ((C if s_ == 'R' else CL) - a).normalized() * run_
            # + a phantom ring of the member AT the corner (not part of its mesh): the hull keeps the member's full width from the corner to its
            # first ring (build t2: the hull of the loop ring and the far ring alone pinched to one side, a 11 mm dip on the joint line)
            nq_ = n_q if s_ == 'R' else V((-n_q.x, n_q.y, n_q.z))
            ph_b, ph_a = MeshBuf(), MeshBuf()
            w0 = L.CAN_FRAME[layer]['post']
            sweep(ph_b, [b, b1], [nq_, nq_], prof_of(layer, 'post'))
            sweep(ph_a, [a, a1], [nq_, nq_], prof_of(layer, 'rail'))
            piece.add(f'ws_knuckle_B_{s_}', knuckle([(f, b, rk), (posts[s_], b1, rm), (ph_b, b, rm)], layer))
            piece.add(f'ws_knuckle_A_{s_}', knuckle([(f, a, rk), (bases[s_], a1, rm), (ph_a, a, rm)], layer))
        LOG['windscreen'][layer].update(n_q=[round(c, 5) for c in n_q], npf=[round(c, 5) for c in npf], knuckle_r_m=round(rk, 4),
                                        post_end=list(L.CAN_POST_END[layer]), ws_section=list(L.CAN_FRAME[layer]['ws']))
    # the arch: C -> D straight (in the quarter pane plane), then the section from D over the apex to D_L, then D_L -> C_L
    ns_top = normals2d(arch)
    nfil = []
    for k, p_ in enumerate(fil):                            # fillet normals: blend the pane normal into the section normal at D2
        f_ = k / (len(fil) - 1)
        nfil.append((n_q * (1 - f_) + ns_top[i2] * f_).normalized())
    archP = [C + (D - C) * (k / 6) for k in range(6)] + archU
    archN = [n_q] * 6 + nfil + ns_top[i2 + 1:]
    archP = archP + [V((-p.x, p.y, p.z)) for p in reversed(archP[:-1])]
    archN = archN + [V((-q.x, q.y, q.z)) for q in reversed(archN[:-1])]
    t0 = (archP[0] - archP[1]).normalized()
    archP = [archP[0] + t0 * L.CAN_LEG] + archP + [archP[-1] + V((-t0.x, t0.y, t0.z)) * L.CAN_LEG]
    archN = [archN[0]] + archN + [archN[-1]]
    fa = MeshBuf()
    sweep(fa, archP, archN, prof_of(layer, 'arch'))
    piece.add('bow_ws_arch', fa)
    # sill fairings: under the straight pane bottoms (front A_L -> A_R, quarter A -> C) down 12 mm into the skin (exterior: paint)
    fm = MeshBuf()
    mat = 'paint' if layer == 'ext' else 'ck_grey'
    for a, c in ((AL, A), (A, C), (CL, AL)):
        top_, bot = [], []
        for k in range(17):
            p = a + (c - a) * (k / 16)
            zd = AP.body_z_at(abs(p.x), p.y)
            top_.append(p)
            bot.append(V((p.x, p.y, min(zd, p.z) - 0.012)))
        for i in range(16):
            if top_[i].z < AP.body_z_at(abs(top_[i].x), top_[i].y) + 0.001 and top_[i + 1].z < AP.body_z_at(abs(top_[i + 1].x), top_[i + 1].y) + 0.001:
                continue                                   # the pane line is at / under the deck here: nothing to fair
            q = [bot[i], bot[i + 1], top_[i + 1], top_[i]]
            if R7B and layer == 'ck':
                fm.poly(facing(q, V(L.EYE_R4) - sum(q, V()) / 4), mat, None, True)
                continue
            if R8:                                          # exterior: the painted face out, a back 1 mm inside (two coincident windings collapse at the weld)
                out_ = V((0, 1, 0)) if abs((c - a).x) > 0.9 * (c - a).length else V((1 if (a + c).x > 0 else -1, 0, 0))
                o_ = facing(q, out_)
                fm.poly(o_, mat, None, True)
                fm.poly([p - out_ * 0.001 for p in reversed(o_)], 'ck_frame', None, True)
                continue
            for sgn in (1, -1):
                qq = q if sgn > 0 else [q[0], q[3], q[2], q[1]]
                fm.poly(qq, mat, None, True)
    piece.add('ws_fairing', fm)
    return dict(A=A, B=B, C=C, D=D, D2=D2, arch=arch, iD=iD, n_q=n_q, npf=npf, arch_path=archP[1:-1], arch_normals=archN[1:-1])


# ------------------------------------------------------------------------------------------------ the canopy
def build(layer):
    """exterior ('ext') or cockpit-view ('ck') pieces: (fixed windscreen piece, hood piece, rear piece) as Piece objects."""
    Y = L.CAN_Y
    ext = layer == 'ext'
    ws = Piece('canopy_windscreen' if ext else 'ckcanopy_fixed')
    hd = Piece('canopy_hood' if ext else 'ckcanopy_hood')
    rr = Piece('canopy_rear' if ext else 'ckcanopy_fixed')
    wsd = windscreen(layer, ws)
    step = L.CAN_STEP
    # ---- hood glass: from the arch (the hood front bow centre) to inside the hood aft bow
    h_ys = ys_between(Y['arch'], Y['hood_glass_end'], step)
    g_ys = h_ys + (ys_between(Y['hood_glass_end'], CK_SKIRT_Y, step)[1:] if R7B and not ext else [])   # R7b: the cockpit-view hood glass overlaps the fixed rear (22 mm over it)
    rings = [full(hood_half(y, layer, L.CAN_GLASS_N)) for y in g_ys]
    gh = MeshBuf(); glass_rings(gh, rings); hd.add('glass_hood', gh)
    # ---- rear glass: from inside the rear front bow to the end bow
    r_ys = ys_between(Y['rear_glass_start'], Y['rear_end'], step)
    rings = [full(section_half(y, layer, L.CAN_GLASS_N)) for y in r_ys]
    gr = MeshBuf(); glass_rings(gr, rings); rr.add('glass_rear', gr)
    # ---- bows
    for tag, y in (('bow_hood_front', Y['arch']), ('bow_hood_frame', Y['hood_frame']), ('bow_hood_split', Y['split']), ('bow_hood_aft', Y['hood_aft'])):
        hd.add(tag, bow_conformal('hood', layer, y))
    for tag, y in (('bow_rear_front', Y['rear_front']), ('bow_rear_frame', Y['rear_frame']), ('bow_rear_end', Y['rear_end'])):
        rr.add(tag, bow_conformal('fixed', layer, y))
    # ---- rails: stations every CAN_RAIL_STEP between the bow centres they join (ends inside those bows)
    rs = L.CAN_RAIL_STEP
    hy = [y for y in h_ys if y > Y['hood_aft']] + [Y['hood_aft']]                      # the glass stations, ending in the hood aft bow
    ry = [Y['rear_front']] + [y for y in r_ys if y < Y['rear_front']]                    # starting in the rear front bow
    q = L.CAN_MID_SHARE[layer]

    sill_c = L.CAN_SILL_CENTRE                              # the sill strip centre: arc length above the glass foot (it reaches CAN_SILL_BURY under it)

    def hood_mid_z(y):
        h, _ = _sec('hood', layer, y, L.CAN_GLASS_N)
        return z_at_share(h, q)
    # rear mid rail: starts at the hood mid rail's height and slope at the pair (extrapolated), eases to the A6M2 rear-rail end height
    ym = 0.5 * (Y['hood_aft'] + Y['rear_front'])
    dy = 0.01
    zh0, zh1 = hood_mid_z(Y['hood_aft'] + dy), hood_mid_z(Y['hood_aft'])
    slope = (zh0 - zh1) / dy                               # dz / dy
    z_pair = zh1 + slope * (ym - Y['hood_aft'])
    z_rs = z_pair + slope * (Y['rear_front'] - ym)
    end_half = section_half(Y['rear_end'], layer)
    z_end = point_at_z(end_half, end_half[0].z + L.CAN_REAR_END_SHARE[layer] * (end_half[-1].z - end_half[0].z))[0].z
    LOG.setdefault('rails', {})[layer] = dict(mid_share=q, pair_y=round(ym, 4), z_pair=round(z_pair, 4), slope=round(slope, 4), z_end=round(z_end, 4),
                                              sill_centre=sill_c)
    fns = (('rail_sill', 'hood', hy, hd, lambda y, h: sill_c), ('rail_mid', 'hood', hy, hd, lambda y, h: s_at_z(h, z_at_share(h, q))),
           ('rail_sill', 'fixed', ry, rr, lambda y, h: sill_c),
           ('rail_mid', 'fixed', ry, rr, lambda y, h: s_at_z(h, hermite(y, Y['rear_front'], z_rs, slope, Y['rear_end'], z_end, 0.0))))
    for tag, kind, ys_, pc, sfn in fns:
        pc.add(f'{tag}_R', rail_conformal(kind, layer, ys_, sfn, side=1))
        pc.add(f'{tag}_L', rail_conformal(kind, layer, ys_, sfn, side=-1))
    if ext:                                                # spine on the hood crown, front bow -> split bow (A6M2 HOOD_SPINE)
        sy = [y for y in h_ys if y > Y['split']] + [Y['split']]
        hd.add('rail_spine', rail_conformal('hood', layer, sy, lambda y, h: _arc(h)[-1], side=1))
    # ---- hood front seal: a 2 mm plate on the hood just aft of the windscreen arch, from 3 mm inside the arch path (the windscreen
    # glass edge: chord / fillet / section) out into the hood front bow. Between the arch (on the windscreen glass, inside the section where the
    # quarter pane is flat) and the lifted hood front bow lay a radial slot up to ~35 mm deep that the eye saw out through (A6M2 tub-ray row,
    # 12 rays at 24-26 deg az); the seal closes it from inside and moves aft with the hood, away from the arch (it never passes over it)
    fw = L.CAN_FRAME[layer]['arch'][0]
    ys_ = Y['arch'] - fw / 2 - 0.004                       # 4 mm aft of the arch's aft face (its mitred chord / fillet corners bulge ~2 mm)
    hh = offset_half(hood_half(ys_, layer, L.CAN_BOW_N), -(L.CAN_FRAME[layer]['bow'][2] - 0.001))   # 1 mm into the hood front bow's inner face
    hf = full(hh)
    inner, outer = [], []
    for p_, n_ in zip(wsd['arch_path'], wsd['arch_normals']):
        if p_.z < L.CAN_SEAL_ZMIN[layer]:
            continue
        q = V((p_.x, ys_, p_.z)) - V((n_.x, 0, n_.z)) * 0.003
        d = V((q.x, 0, q.z - 0.40)).normalized()
        best = None                                          # the radial line from the axis through q meets the hood curve
        for a_, b_ in zip(hf, hf[1:]):
            ex, ez = b_.x - a_.x, b_.z - a_.z
            den = d.x * ez - d.z * ex
            if abs(den) < 1e-12:
                continue
            t_ = ((a_.x - q.x) * ez - (a_.z - q.z) * ex) / den
            u_ = ((a_.x - q.x) * d.z - (a_.z - q.z) * d.x) / den
            if 0 <= u_ <= 1 and t_ > 0 and (best is None or t_ < best):
                best = t_
        if best is None:
            continue
        inner.append(q); outer.append(q + V((d.x, 0, d.z)) * best)
    seal = MeshBuf()
    if len(inner) > 2:
        it = inner; ot = outer
        ib = [p - V((0, 0.002, 0)) for p in it]; ob = [p - V((0, 0.002, 0)) for p in ot]
        for i in range(len(it) - 1):
            ci = (it[i] + it[i + 1]) / 2
            co = (ot[i] + ot[i + 1]) / 2
            for quad, tw in (([it[i], it[i + 1], ot[i + 1], ot[i]], V((0, 1, 0))), ([ib[i], ib[i + 1], ob[i + 1], ob[i]], V((0, -1, 0))),
                             ([it[i], it[i + 1], ib[i + 1], ib[i]], -V((ci.x, 0, ci.z - 0.40))), ([ot[i], ot[i + 1], ob[i + 1], ob[i]], V((co.x, 0, co.z - 0.40)))):
                nn = (quad[1] - quad[0]).cross(quad[3] - quad[0])
                seal.poly(quad if nn.dot(tw) >= 0 else [quad[0], quad[3], quad[2], quad[1]], 'ck_frame', None, True)
        for i, tw in ((0, None), (len(it) - 1, None)):
            quad = [it[i], ot[i], ob[i], ib[i]]
            c_ = sum(quad, V()) / 4
            nb = it[1] if i == 0 else it[-2]
            tw = c_ - nb
            nn = (quad[1] - quad[0]).cross(quad[3] - quad[0])
            seal.poly(quad if nn.dot(tw) >= 0 else [quad[0], quad[3], quad[2], quad[1]], 'ck_frame', None, True)
        LOG.setdefault('seal', {})[layer] = dict(y=round(ys_, 4), points=len(inner), depth_mm_max=round(max((o - i).length for i, o in zip(inner, outer)) * 1000, 1),
                                                 z_min=L.CAN_SEAL_ZMIN[layer])
    hd.add('hood_front_seal', seal)
    # ---- rear end cap: a flat panel 4 mm inside the end bow filling its arch from the deck skin up (the glazing ended open over the turtle
    # deck: cockpit-view rays left through it), painted outside, cockpit grey inside
    ye = Y['rear_end'] + 0.004
    eh = section_half(ye, layer, L.CAN_GLASS_N)
    capm = MeshBuf()
    xs_ = [p.x for p in eh]
    for sgn in (1, -1):
        for i in range(len(eh) - 1):
            a_, b_ = eh[i], eh[i + 1]
            za, zb = _AP().body_z_at(a_.x, ye) - 0.010, _AP().body_z_at(b_.x, ye) - 0.010
            q = [V((sgn * a_.x, ye, za)), V((sgn * b_.x, ye, zb)), V((sgn * b_.x, ye, b_.z)), V((sgn * a_.x, ye, a_.z))]
            if abs(q[3].z - q[0].z) < 1e-6 and abs(q[2].z - q[1].z) < 1e-6:
                continue
            if R7B and not ext:                              # cockpit view: faces the pilot (forward)
                capm.poly(facing(q, V((0, 1, 0))), 'ck_grey', None, True)
                continue
            if R8 and ext:                                   # painted aft face; its grey forward face 1 mm in front (see R7B: one face per vertex set)
                capm.poly(facing(q, V((0, -1, 0))), 'paint', None, True)
                capm.poly(facing([p + V((0, 0.001, 0)) for p in q], V((0, 1, 0))), 'ck_grey', None, True)
                continue
            for s2_ in (1, -1):
                qq = q if s2_ > 0 else [q[0], q[3], q[2], q[1]]
                nn = (qq[1] - qq[0]).cross(qq[3] - qq[0])
                capm.poly(qq, ('paint' if ext else 'ck_grey') if nn.y < 0 else ('ck_grey'), None, True)
    rr.add('rear_end_cap', capm)
    # ---- R7b, cockpit view only: the 16 mm slit between the hood aft bow and the rear front bow let the eye out to the sky (rays at 152-180 deg
    # az over the whole arch; the R4 escape row counted the fin behind it as 'structure'). A 1.5 mm lip on the FIXED piece runs forward from
    # inside the rear front bow under the hood aft bow, on the fixed glass line: the hood bow's inner face passes 13 mm over it.
    if R7B and not ext:
        lip = MeshBuf()
        rings_ = []
        for tau in [-1.0 + k / L.CAN_GLASS_N for k in range(2 * L.CAN_GLASS_N + 1)]:
            ring = []
            for yl, d_ in ((Y['rear_front'], 0.0), (LIP_Y0, 0.0), (LIP_Y0, -0.0015), (Y['rear_front'], -0.0015)):
                h, ns = _sec('fixed', layer, yl, L.CAN_GLASS_N)
                q_, nq = half_at_s(h, ns, _arc(h)[-1] * (1.0 - abs(tau)))
                if tau < 0:
                    q_, nq = V((-q_.x, q_.y, q_.z)), V((-nq.x, nq.y, nq.z))
                ring.append(q_ + nq * d_)
            rings_.append(ring)
        for e_, n_ in ((0, 1), (-1, -2)):
            leg_ = [p + (p - q_).normalized() * L.CAN_LEG for p, q_ in zip(rings_[e_], rings_[n_])]
            rings_.insert(0, leg_) if e_ == 0 else rings_.append(leg_)
        _loft_rings(lip, rings_, ['ck_frame'] * 4)
        rr.add('rear_lip', lip)
    # ---- MDC cord inside the hood glass (dark, 1.5 mm inside, 5 mm wide): centre line + one line each side at 0.80 of the height
    md = MeshBuf()
    my = ys_between(Y['arch'], Y['hood_aft'], rs) if R8 else ys_between(Y['arch'] - 0.03, Y['hood_aft'] + 0.03, rs)   # R8: into both bows, to their centre line (r7b ended in mid air)
    for share, sgn in ((1.0, 0), (L.CAN_MDC_SHARE, 1), (L.CAN_MDC_SHARE, -1)):
        P, N = [], []
        for y in my:
            h = hood_half(y, layer)
            p, n_ = (h[-1], V((0, 0, 1))) if share >= 1.0 else point_at_z(h, z_at_share(h, share))
            if sgn < 0:
                p, n_ = V((-p.x, p.y, p.z)), V((-n_.x, n_.y, n_.z))
            P.append(p - n_ * L.CAN_MDC_IN); N.append(n_)
        sweep(md, P, N, profile(L.CAN_MDC_W, 0.0006, 0.0006, 0.0003, ('mdc', 'mdc')))
    hd.add('mdc', md)
    # ---- cockpit view: opaque sill panels from the cockpit-view glass foot down into the deck (A6M2 ck_sill height kept)
    if not ext:
        sp = MeshBuf()
        ys_ = ys_between(Y['arch'], Y['rear_end'], 0.025)
        for sgn in (1, -1):
            top_, bot = [], []
            for y in ys_:
                h = section_half(y, layer)
                p = h[0]
                top_.append(V((sgn * (p.x - 0.002), y, p.z + 0.002)))
                bot.append(V((sgn * (p.x - 0.002), y, _AP().body_z_at(p.x, y) - 0.012)))
            for i in range(len(ys_) - 1):
                q4 = [bot[i], bot[i + 1], top_[i + 1], top_[i]]
                if R7B:
                    sp.poly(facing(q4, V((-sgn, 0, 0))), 'ck_grey', None, True)
                    continue
                for s2 in (1, -1):
                    qq = q4 if s2 > 0 else [q4[0], q4[3], q4[2], q4[1]]
                    sp.poly(qq, 'ck_grey', None, True)
        if R7B:
            # R7b: the eye leans 0.2 m sideways when it looks back (CameraCockpitState num2): it looked down between the sill panel's top edge and the
            # hood glass foot (22 mm outboard, 10 mm lower) onto the wing. A ledge under the foot, running 34-114 mm past it, closes the slot; hidden behind
            # the sill panel from the centred eye, the hood's foot passes over it (R4 row (f)).
            ly = ys_between(Y['arch'], CK_SKIRT_Y - 0.22, 0.025)  # on past the slit's foot (y -1.39 .. -1.41) and the skirt's
            for sgn in (1, -1):
                pts = []
                for y in ly:
                    hf_ = hood_half(y, layer)[0]
                    # 16 mm under the foot; from y -0.95 aft it falls to 36 mm: the hood turns about a hinge 8 m below its centre, so its aft bow
                    # (legs 9 mm under the foot) comes down 19 mm by the end of the 0.225 m slide
                    f_ = min(max((-0.95 - y) / 0.46, 0.0), 1.0)
                    zl = hf_.z - 0.016 - 0.020 * f_
                    pts.append((V((sgn * (section_half(y, layer)[0].x - 0.0015), y, zl)), V((sgn * (hf_.x + 0.034 + 0.080 * f_), y, zl))))
                for (a_, b_), (c_, d_) in zip(pts, pts[1:]):
                    sp.poly(facing([a_, b_, d_, c_], V((0, 0, 1))), 'ck_grey', None, True)
        ws.add('ck_sill', sp)
    return ws, hd, rr, wsd


def build_canopy_lf40():
    """{part name: Piece} for both layers (ckcanopy_fixed = the cockpit-view windscreen + rear, one part as on the A6M2)."""
    TAGS.clear(); LOG.clear(); _SEC_CACHE.clear()
    out = {}
    for layer in ('ext', 'ck'):
        ws, hd, rr, _ = build(layer)
        if layer == 'ext':
            out[ws.name] = ws; out[hd.name] = hd; out[rr.name] = rr
        else:
            fx = Piece('ckcanopy_fixed')
            for pc in (ws, rr):
                off = len(fx.mb.verts)
                fx.mb.extend(pc.mb)
                fx.tags += [(t, a + off, b + off) for t, a, b in pc.tags]
            out[fx.name] = fx; out[hd.name] = hd
    for n, pc in out.items():
        TAGS[n] = list(pc.tags)
    LOG['stations'] = {k: round(v, 4) for k, v in L.CAN_Y.items()}
    return out
