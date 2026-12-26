"""Me 262 cockpit rebuild (2026-12-24 user review: "looks like it is made of Lego"). Replaces me262_cockpit.r4_objects() when me262_spec.CK2.

Shapes, positions and sizes follow dimensions measured on the visual reference (study area, never shipped); every mesh here is generated from
these numbers, no reference mesh or texture is read. Pre-scale metres (x right, y nose, z up). Same object names, parents, pivots and gauge
movers as R4a, so Cockpit.Joystick / Throttle, the ME262Cockpit gauges and the sight hookups are untouched. New: ckcanopy_fixed /
ckcanopy_hood (windscreen armour frame, hood frames, sill rails), drawn on the cockpit layer only, as the A6M2 does.

Paint names 'k_*' are pseudo materials: me262_ck2_atlas.finish() turns them into one material 'ckatlas' plus a face attribute 'ck_paint' that
the texture bake reads. 'p_del' marks faces nobody can see (backs against the hull); finish() deletes them.
Left out on purpose: rudder pedals (standing project rule), the tactical map screen (not a 1944 part).
"""
import math
from mathutils import Vector as V
from me262_geom import MB
import me262_spec as S
import me262_ck_layout as L
import me262_ck_decals as DC

FLOOR = S.FLOOR_Z
Y_AFT, Y_FWD = -0.930, L.BULKHEAD_Y
WALL_X, TOP_Z, EDGE_X = 0.376, 0.238, 0.224
LEDGE_Z, LIP_X, LIP_R = 0.562, 0.268, 0.017
PLATE_Y, RAISE = L.PLATE_Y, L.PLATE_RAISE     # panel sheet face; the raised blind-flying plate stands RAISE proud of it
SEAM_T = 0.0024                        # thickness of the console top plates (their joints are real gaps)
PN, PU, RT = V((0, -1, 0)), V((0, 0, 1)), V((1, 0, 0))
UP, FWD = V((0, 0, 1)), V((0, 1, 0))
SCREWS = []                             # (point, normal, radius): painted fastener heads for the texture bake (far, flush ones only)
GLASS = []                              # (frame, radius): one pane per instrument, collected by well(), built by dial_glass()


PANE = []


def pane_x(y, z):
    """|x| of the flat side pane of the windscreen at (y, z), None off the pane. The body / canopy loft bulges up to 20 mm outside that flat
    glass, so the loft alone is no limit for what stands behind the pane."""
    import me262_fuselage as FU
    if not PANE:
        base, rear, _t = FU._ws_points(); ring = base[1:] + rear[1:]; PANE.extend((base[0], a, b) for a, b in zip(ring, ring[1:]))
    best = None                                             # the fan folds over itself along the concave foot line: the innermost sheet counts
    for a, b, c in PANE:
        d = (b[1] - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (b[2] - a[2])
        if abs(d) < 1e-9:
            continue
        u = ((y - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (z - a[2])) / d; v = ((b[1] - a[1]) * (z - a[2]) - (y - a[1]) * (b[2] - a[2])) / d
        if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
            x = a[0] + (b[0] - a[0]) * u + (c[0] - a[0]) * v; best = x if best is None else min(best, x)
    return best


def hw(y, z, m=0.010):
    import me262_fuselage as FU
    w = FU.inner_hw(y, z); g = pane_x(y, z)
    return max(0.02, (w if g is None else min(w, g - 0.006)) - m)


# ------------------------------------------------------------------------------------------------ primitives (each closed solid winds outward)
def _vol(mb):
    c = sum((V(p) for p in mb.v), V()) / max(1, len(mb.v)); s = 0.0
    for f in mb.f:
        a = V(mb.v[f[0]]) - c
        for i in range(1, len(f) - 1):
            s += a.dot((V(mb.v[f[i]]) - c).cross(V(mb.v[f[i + 1]]) - c))
    return s


def orient(t):
    """every solid of t: one consistent winding, outward (loft caps and the walls between them are built without a rule)."""
    import bmesh
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in t.v]; keep = {}
    for i, f in enumerate(t.f):
        try:
            keep[i] = bm.faces.new([vs[k] for k in f])
        except ValueError:
            pass
    bm.normal_update(); n0 = {i: f.normal.copy() for i, f in keep.items()}
    bmesh.ops.recalc_face_normals(bm, faces=list(keep.values()))
    for i, f in keep.items():
        if f.normal.dot(n0[i]) < 0:
            t.f[i] = tuple(reversed(t.f[i])); t.uv[i] = None if t.uv[i] is None else list(reversed(t.uv[i]))
    bm.free()


def tri(q):
    """split the quads of a sheet here, so that its other side (both) gets the same diagonals: a twisted quad split two ways crosses itself."""
    f, m = [], []
    for g, k in zip(q.f, q.m):
        if len(g) == 4:
            f += [(g[0], g[1], g[2]), (g[0], g[2], g[3])]; m += [k, k]
        else:
            f.append(g); m.append(k)
    q.f, q.m, q.uv = f, m, [None] * len(f)


def behind(q, d=0.0015):
    nn = [V() for _ in q.v]
    for f in q.f:
        p = [V(q.v[k]) for k in f]; c = V()
        for i in range(1, len(p) - 1):
            c += (p[i] - p[0]).cross(p[i + 1] - p[0])
        if c.length > 0:
            for k in f:
                nn[k] += c.normalized()
    return [tuple(V(v) - (n.normalized() * d if n.length > 0 else n)) for v, n in zip(q.v, nn)]


def both(q, m='k_dark'):
    """the same faces seen from behind (sheet metal that is also looked at from outside through the canopy)."""
    if all(u is None for u in q.uv):
        tri(q)
    n, k = len(q.f), len(q.v)
    q.v += behind(q)                                        # own vertices, 1.5 mm behind the front (coincident sheets shadow each other in the bake)
    for i in range(n):
        q.face(tuple(j + k for j in reversed(q.f[i])), m)


def emit(mb, t, closed=True):
    if closed:
        orient(t)
    if closed and _vol(t) < 0:
        t.f = [tuple(reversed(f)) for f in t.f]; t.uv = [None if u is None else list(reversed(u)) for u in t.uv]
    mb.extend(t)


def frame(c, n, up=UP):
    """(centre, right, up, normal) of a face seen from its +n side."""
    n = V(n).normalized(); up = V(up); up = up - n * up.dot(n)
    if up.length < 1e-6:
        up = FWD - n * FWD.dot(n)
    up.normalize()
    return V(c), up.cross(n).normalized(), up, n


def pt(fr, u, v, w=0.0):
    c, r, up, n = fr
    return c + r * u + up * v + n * w


def rnd(pts, r, seg=4):
    """2D polygon with rounded corners; r: one radius or a list per corner."""
    out, N = [], len(pts)
    for i in range(N):
        p = V((*pts[i], 0)); a = V((*pts[i - 1], 0)) - p; b = V((*pts[(i + 1) % N], 0)) - p
        ri = r[i] if isinstance(r, (list, tuple)) else r
        la, lb = a.length, b.length; a.normalize(); b.normalize()
        ang = a.angle(b)
        if ri < 1e-5 or abs(ang - math.pi) < 0.02:
            out.append((p.x, p.y)); continue
        d = min(ri / math.tan(ang / 2), la * 0.49, lb * 0.49); rr = d * math.tan(ang / 2)
        cen = p + (a + b).normalized() * (rr / math.sin(ang / 2))
        s, e = p + a * d - cen, p + b * d - cen
        tot = s.angle(e); ax = s.cross(e).z
        for k in range(seg + 1):
            t = tot * k / seg * (1 if ax > 0 else -1)
            out.append((cen.x + s.x * math.cos(t) - s.y * math.sin(t), cen.y + s.x * math.sin(t) + s.y * math.cos(t)))
    return out


def rect(w, h, r=0.0, seg=4):
    p = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return rnd(p, r, seg) if r else p


def inset(poly, d):
    """move every edge of a counter-clockwise polygon inward by d (small d)."""
    out, N = [], len(poly)
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(N))
    sg = 1 if area > 0 else -1
    for i in range(N):
        a, p, b = poly[i - 1], poly[i], poly[(i + 1) % N]
        e0 = V((p[0] - a[0], p[1] - a[1], 0)); e1 = V((b[0] - p[0], b[1] - p[1], 0))
        if e0.length < 1e-9 or e1.length < 1e-9:
            out.append(p); continue
        n0 = V((-e0.y, e0.x, 0)).normalized() * sg; n1 = V((-e1.y, e1.x, 0)).normalized() * sg
        m = n0 + n1; k = m.dot(n0)
        m = m / k if k > 0.3 else n0
        out.append((p[0] + m.x * d, p[1] + m.y * d))
    return out


def slab(mb, fr, poly, t, m, c=0.0012, back='p_del', side=None):
    """sheet or block: 2D polygon in the frame, thickness t toward +n from the frame plane, chamfer c on the visible edge."""
    q = MB()
    a = [pt(fr, x, y) for x, y in poly]; b = [pt(fr, x, y, t - c) for x, y in poly]; e = [pt(fr, x, y, t) for x, y in inset(poly, c)]
    ids = q.loft([a, b, e], side or m)
    n = len(poly)
    for i in range(n, 2 * n):
        q.m[i] = m
    q.face(list(reversed(ids[0])), back); q.face(ids[2], m)
    emit(mb, q)


def block(mb, lo, hi, m, c=0.0015, dele=''):
    """chamfered box on all 12 edges; dele: sides nobody sees, e.g. 'z-x+'."""
    lo, hi = V(lo), V(hi); q = MB(); idx = {}
    c = min(c, min(hi[i] - lo[i] for i in range(3)) * 0.3)
    for sx in (0, 1):
        for sy in (0, 1):
            for sz in (0, 1):
                s = (sx, sy, sz)
                for ax in range(3):
                    p = [0, 0, 0]
                    for i in range(3):
                        e = hi[i] if s[i] else lo[i]
                        p[i] = e if i == ax else e + (-c if s[i] else c)
                    idx[s, ax] = q.add_v(p)
    for ax in range(3):
        b, d = [i for i in range(3) if i != ax]
        for sd in (0, 1):
            def k(i, j):
                s = [0, 0, 0]; s[ax] = sd; s[b] = i; s[d] = j
                return tuple(s)
            q.face([idx[k(*ij), ax] for ij in ((0, 0), (1, 0), (1, 1), (0, 1))], 'p_del' if 'xyz'[ax] + '-+'[sd] in dele else m)
        for sb in (0, 1):
            for sdd in (0, 1):
                s0 = [0, 0, 0]; s0[b] = sb; s0[d] = sdd; s1 = list(s0); s1[ax] = 1
                q.face([idx[tuple(s0), b], idx[tuple(s1), b], idx[tuple(s1), d], idx[tuple(s0), d]], m)
    for s in {k_[0] for k_ in idx}:
        q.face([idx[s, 0], idx[s, 1], idx[s, 2]], m)
    G_fix(q); emit(mb, q)


def G_fix(q):
    """convex solid: every face outward."""
    c = sum((V(p) for p in q.v), V()) / len(q.v)
    for i, f in enumerate(q.f):
        p = [V(q.v[j]) for j in f]; n = V()
        for j in range(1, len(p) - 1):
            n += (p[j] - p[0]).cross(p[j + 1] - p[0])
        if n.dot(sum(p, V()) / len(p) - c) < 0:
            q.f[i] = tuple(reversed(f))


def lathe(mb, c, ax, prof, m, N=20, up=None, lobes=None, cap=True):
    """turned part: prof = [(radius, height along ax)], m = one paint or one per segment; lobes = (count, depth) for star knobs."""
    fr = frame(c, ax, up or (UP if abs(V(ax).normalized().z) < 0.9 else FWD)); q = MB(); rings = []
    for r, h in prof:
        if r < 1e-6:
            rings.append([q.add_v(pt(fr, 0, 0, h))]); continue
        ring = []
        for k in range(N):
            a = 2 * math.pi * k / N
            rr = r * (1 + (lobes[1] * math.cos(lobes[0] * a) if lobes else 0))
            ring.append(q.add_v(pt(fr, rr * math.cos(a), rr * math.sin(a), h)))
        rings.append(ring)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        mm = m if isinstance(m, str) else m[i]
        for k in range(N):
            j = (k + 1) % N
            if len(a) == 1 and len(b) == 1:
                break
            if len(a) == 1:
                q.face((a[0], b[k], b[j]), mm)
            elif len(b) == 1:
                q.face((a[k], a[j], b[0]), mm)
            else:
                q.face((a[k], a[j], b[j], b[k]), mm)
    if len(rings[0]) > 1:
        q.face(list(reversed(rings[0])), 'p_del')
    if len(rings[-1]) > 1 and cap:
        q.face(rings[-1], m if isinstance(m, str) else m[-1])
    emit(mb, q)


def ring2(r, N, x=0.0, y=0.0):
    return [(x + r * math.cos(2 * math.pi * k / N), y + r * math.sin(2 * math.pi * k / N)) for k in range(N)]


def _in(p, poly):
    c = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


def tri_holes(outer, holes):
    """index triangles over outer + holes (concatenated 2D rings), holes left open."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    P = [Vector(p) for r in [outer] + holes for p in r]; E = []; b = 0
    for r in [outer] + holes:
        E += [(b + i, b + (i + 1) % len(r)) for i in range(len(r))]; b += len(r)
    vs, _e, fs, ov, _oe, _of = delaunay_2d_cdt(P, E, [], 0, 1e-7)
    out = []
    for f in fs:
        c = (sum(vs[i].x for i in f) / 3, sum(vs[i].y for i in f) / 3)
        if _in(c, outer) and not any(_in(c, h) for h in holes):
            assert all(ov[i] for i in f), 'tri_holes: rings cross'
            out.append(tuple(ov[i][0] for i in f))
    return out


def holed(mb, fr, poly, holes, t, m, c=0.0012, wall=None, back='p_del', side=None, uvf=None, face_m=None, ch=0.0004):
    """slab() with real openings: chamfered outer edge, each hole a wall of its own paint; uvf(x, y): texture coordinates of the front face."""
    q = MB(); wall = wall or m; o2 = inset(poly, c); big = [inset(h, -ch) for h in holes]
    A = [[q.add_v(pt(fr, x, y, w)) for x, y in r] for r, w in ((poly, 0.0), (poly, t - c), (o2, t))]
    H = [[[q.add_v(pt(fr, x, y, w)) for x, y in r] for r, w in ((h, 0.0), (h, t - ch), (g, t))] for h, g in zip(holes, big)]
    def band_(a, b, mm):
        for k in range(len(a)):
            j = (k + 1) % len(a); q.face((a[k], a[j], b[j], b[k]), mm)
    band_(A[0], A[1], side or m); band_(A[1], A[2], m)
    for h in H:
        band_(h[1], h[0], wall); band_(h[2], h[1], m)
    top = A[2] + [i for h in H for i in h[2]]; bot = A[0] + [i for h in H for i in h[0]]; xy = [*o2, *(p for g in big for p in g)]
    for f in tri_holes(o2, big):
        q.face([top[i] for i in f], face_m or m, [uvf(*xy[i]) for i in f] if uvf else None); q.face([bot[i] for i in reversed(f)], back)
    emit(mb, q)


def turned(mb, c, ax, prof, m, N=40, lobes=None):
    """open turned skin (no caps), seen from outside where the profile climbs and from inside where it goes down: bezels and instrument wells.
    m: paint, or one per segment; a segment (region, rho0, rho1) is drawn from the dial sheet: ring rho0 .. rho1 of that cell, same angle as the part
    (the cell carries the light from above, so bevel and well wall stay crisp: the 1 mm texels of the cockpit atlas cannot hold them)."""
    fr = frame(c, ax, UP if abs(V(ax).normalized().z) < 0.9 else FWD); q = MB(); rows = []
    for r, h in prof:
        rows.append([q.add_v(pt(fr, r * (1 + (lobes[1] * math.cos(lobes[0] * 2 * math.pi * k / N) if lobes and h > 0.002 and r > prof[-1][0] + 0.002 else 0)) * math.cos(2 * math.pi * k / N),
                                r * (1 + (lobes[1] * math.cos(lobes[0] * 2 * math.pi * k / N) if lobes and h > 0.002 and r > prof[-1][0] + 0.002 else 0)) * math.sin(2 * math.pi * k / N), h)) for k in range(N)])
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(N):
            j = (k + 1) % N; g = m if isinstance(m, str) else m[i]
            if isinstance(g, tuple):
                U_ = lambda i_, rho: L.gauge_uv(g[0], rho * math.cos(2 * math.pi * i_ / N), rho * math.sin(2 * math.pi * i_ / N))
                q.face((a[k], a[j], b[j], b[k]), 'gauges', [U_(k, g[1]), U_(k + 1, g[1]), U_(k + 1, g[2]), U_(k, g[2])])
            else:
                q.face((a[k], a[j], b[j], b[k]), g)
    p = [V(q.v[i]) for i in q.f[0]]; n = (p[1] - p[0]).cross(p[2] - p[0]); d = p[0] - fr[0]; d -= fr[3] * d.dot(fr[3])
    if (n.dot(d) if prof[1][1] > prof[0][1] else n.dot(fr[3])) < 0:
        q.f = [tuple(reversed(f)) for f in q.f]; q.uv = [None if u is None else list(reversed(u)) for u in q.uv]
    mb.extend(q)


def dome(mb, p, n, r=0.0024, h=0.0012, m='k_grey', N=8):
    """raised rivet head."""
    lathe(mb, p, n, [(r, 0), (r * 0.90, h * 0.55), (r * 0.52, h * 0.92), (0.0, h)], m, N=N)


def cr(points, k=6):
    """Catmull-Rom curve through the points."""
    P = [V(p) for p in points]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for j in range(k):
            t = j / k
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def sweep(mb, path, sec, m, up=UP, closed=True, caps=True, r=None):
    """profile [(across, along-up)] carried along a path; up: vector or f(i) giving the profile's second axis. r: circle radius (list or number)
    instead of a profile (12 sides)."""
    P = [V(p) for p in path]; q = MB(); rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = V(up(i)) if callable(up) else V(up)
        if r is not None and i:
            u = last
        s = t.cross(u)
        if s.length < 1e-6:
            s = t.cross(FWD if abs(t.y) < 0.9 else RT)
        s.normalize(); u = s.cross(t).normalized(); last = u
        if r is not None:
            ri = r[i] if isinstance(r, (list, tuple)) else r
            n = 8 if ri < 0.004 else 12
            rings.append([p + s * ri * math.cos(2 * math.pi * k / n) + u * ri * math.sin(2 * math.pi * k / n) for k in range(n)])
        else:
            sc = sec(i) if callable(sec) else sec
            rings.append([p + s * a + u * b for a, b in sc])
    if callable(m) and closed:
        ids = [[q.add_v(p) for p in rg] for rg in rings]; n = len(rings[0])
        for a, b in zip(ids, ids[1:]):
            for j in range(n):
                k = (j + 1) % n
                q.face((a[j], a[k], b[k], b[j]), m(j))
        if caps:
            q.face(list(reversed(ids[0])), m(0)); q.face(ids[-1], m(0))
    else:
        q.loft(rings, m, closed=closed, cap0='ngon' if caps and closed else None, cap1='ngon' if caps and closed else None)
    emit(mb, q, closed)


def rod(mb, a, b, r, m, r_b=None):
    sweep(mb, [a, b], None, m, r=[r, r if r_b is None else r_b])


def decal(mb, c, n, name, up=UP, k=1.0, w=0.0007, plate=None):
    """placard: one face w metres off the surface point c, facing n (labels become plates of their own, see placard())."""
    d = DC.DECALS[name]
    if plate is None and d['style'] in PLATED:
        return placard(mb, c, n, name, up, k)
    fr = frame(c, n, up); q = MB(); hx, hy = d['w'] * k / 2, d['h'] * k / 2
    q.face([q.add_v(pt(fr, x, y, w)) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))], 'ck_decals', [DC.uv(name, *uv_) for uv_ in ((0, 0), (1, 0), (1, 1), (0, 1))])
    mb.extend(q)


PLATED = ('tag', 'tag2', 'tag_v', 'red', 'redbox', 'table', 'white', 'bare')


def placard(mb, c, n, name, up=UP, k=1.0, t=0.0013):
    """engraved plate: thin sheet with its own bevelled edge, standing t off the surface, held by round-head pins where there is room."""
    d = DC.DECALS[name]; fr = frame(c, n, up); w, h = d['w'] * k, d['h'] * k
    small = max(w, h) < 0.030; e = 0.0009 if small else 0.0019 if min(w, h) > 0.012 else 0.0030; ex, ey = (e, e) if small or min(w, h) > 0.012 else (e, 0.0009) if w > h else (0.0009, e)
    slab(mb, fr, rect(w + 2 * ex, h + 2 * ey, 0.0011, 2), t, 'k_plate', c=0.00045)
    decal(mb, c, n, name, up, k, w=t + 0.0003, plate=False)
    if small:
        return
    P_ = [(sx * (w / 2 + ex * 0.42), sy * (h / 2 + ey * 0.42)) for sx in (-1, 1) for sy in (-1, 1)] if min(w, h) > 0.012 else [(sx * (w / 2 + ex * 0.45), 0.0) for sx in (-1, 1)] if w > h else [(0.0, sy * (h / 2 + ey * 0.45)) for sy in (-1, 1)]
    for x, y in P_:
        dome(mb, pt(fr, x, y, t), fr[3], 0.0011, 0.0008, 'k_steel', N=6)


def facing(mb, pts, n, m, uvf=None, two=False):
    q = MB(); P = [V(p) for p in pts]
    nn = V()
    for j in range(1, len(P) - 1):
        nn += (P[j] - P[0]).cross(P[j + 1] - P[0])
    if nn.dot(V(n)) < 0:
        P.reverse()
    q.face([q.add_v(p) for p in P], m, [uvf(p) for p in P] if uvf else None)
    if two:
        both(q)
    mb.extend(q)


def screw(mb, p, n, r=0.0028, kind='screw', h=0.0012, a=0.6):
    """domed slotted screw head / hexagon bolt: painted top, metal rim."""
    fr0 = frame(p, n); ca, sa = math.cos(a), math.sin(a); N = 6 if kind == 'hex' else 8
    u = fr0[1] * ca + fr0[2] * sa; fr = (fr0[0], u, fr0[3].cross(u), fr0[3])
    q = MB(); lo = []; hi = []
    if kind == 'hex':
        lathe(mb, p, n, [(r * 1.55, 0), (r * 1.55, h * 0.4), (r * 1.2, h * 0.4)], 'k_steel', N=12)
    for k in range(N):
        t = 2 * math.pi * k / N
        lo.append(q.add_v(pt(fr, r * math.cos(t), r * math.sin(t), 0))); hi.append(q.add_v(pt(fr, r * 0.86 * math.cos(t), r * 0.86 * math.sin(t), h)))
    for k in range(N):
        j = (k + 1) % N; q.face((lo[k], lo[j], hi[j], hi[k]), 'k_steel')
    q.face(hi, 'ck_decals', [DC.uv(kind, 0.5 + 0.42 * math.cos(2 * math.pi * k / N), 0.5 + 0.42 * math.sin(2 * math.pi * k / N)) for k in range(N)])
    mb.extend(q)


def region_face(mb, fr, r, region, w, N=40):
    q = MB(); c = q.add_v(pt(fr, 0, 0, w)); ring = [(math.cos(2 * math.pi * k / N), math.sin(2 * math.pi * k / N)) for k in range(N)]
    ids = [q.add_v(pt(fr, r * a, r * b, w)) for a, b in ring]
    for k in range(N):
        j = (k + 1) % N
        q.face((c, ids[k], ids[j]), 'gauges', [L.gauge_uv(region, 0, 0), L.gauge_uv(region, *ring[k]), L.gauge_uv(region, *ring[j])])
    mb.extend(q)


def toggle(mb, p, n, up=UP, tilt=1, paint='k_steel', L_=0.017):
    fr = frame(p, n, up)
    lathe(mb, p, n, [(0.0052, 0), (0.0052, 0.0022), (0.0036, 0.0030), (0.0034, 0.0055), (0.0, 0.0065)], 'k_steel', N=10)
    a = pt(fr, 0, 0, 0.004); d = (fr[3] * 0.88 + fr[2] * 0.47 * tilt).normalized()
    sweep(mb, [a, a + d * L_ * 0.5, a + d * L_ * 0.86, a + d * L_], None, paint, r=[0.0015, 0.0019, 0.0027, 0.0014])


def lamp(mb, p, n, m, r=0.0062):
    lathe(mb, p, n, [(r + 0.0022, 0), (r + 0.0022, 0.0020), (r + 0.0008, 0.0030)], 'k_black', N=16)
    lathe(mb, V(p) + V(n).normalized() * 0.0026, n, [(r, 0), (r * 0.92, 0.0022), (r * 0.62, 0.0042), (0.0, 0.0050)], m, N=16)


# ------------------------------------------------------------------------------------------------ the tub
def _ledge_out(y):
    return min(0.318, hw(y, LEDGE_Z, 0.010 if y < 0.28 else 0.016))


def deck_top(y, x, z):
    """z, kept under the fixed rear deck skin (starts at y -0.80)."""
    if y > -0.78:
        return z
    import me262_fuselage as FU
    return min(z, FU.upper_z(FU.body_row(y), x) - 0.012)


def lip_x(y):
    return min(LIP_X, _ledge_out(y) - 0.024)


def wall_pts(y):
    """right-hand section from the floor centre up to the underside of the sill ledge."""
    t = max(0.0, min(1.0, (y + 0.05) / 0.22))
    xe, xl, zl, xf = EDGE_X + 0.040 * t, 0.189 + 0.043 * t, -0.008 + 0.030 * t, 0.112 - 0.006 * t
    zs = 0.478
    din = 0.018 * max(0.0, min(1.0, (y - 0.20) / 0.05))     # the forward end tucks in behind the side deck of the coaming
    xs = min(0.326, hw(y, zs, 0.015), hw(y, zs + 0.03, 0.011)) - din
    return [(0.0, FLOOR), (xf, FLOOR), (xl, zl), (xe, TOP_Z - 0.009), (xe + 0.005, TOP_Z - SEAM_T), (WALL_X - 0.008, TOP_Z - SEAM_T), (WALL_X, TOP_Z + 0.006),
            (WALL_X, 0.385), (WALL_X - 0.008, 0.402), (xs, deck_top(y, xs, zs)), (_ledge_out(y) - din, deck_top(y, _ledge_out(y), LEDGE_Z - 0.004))]


def xe_(y):
    return EDGE_X + 0.040 * max(0.0, min(1.0, (y + 0.05) / 0.22))


def console_plates(mb, s):
    """console top: separate 2.4 mm plates with open joints and a rolled edge that hangs over the console side, each held by raised screws."""
    y1 = 0.1265 if s < 0 else Y_FWD - 0.002
    cuts = [Y_AFT + 0.002, -0.700, -0.497, -0.1375 if s > 0 else -0.140, y1]
    if s > 0:
        cuts = [Y_AFT + 0.002, -0.700, -0.476, -0.186, 0.140, y1]
    for a, b in zip(cuts, cuts[1:]):
        a, b = a + 0.0008, b - 0.0008; ys = [a] + [y for y in (-0.05, 0.02, 0.09, 0.17) if a + 0.004 < y < b - 0.004] + [b]
        poly = [(s * (xe_(y) - 0.0022), y) for y in ys] + [(s * (WALL_X - 0.0085), y) for y in reversed(ys)]
        poly = poly if s < 0 else list(reversed(poly))
        fr = (V((0, 0, TOP_Z - SEAM_T)), RT, FWD, UP); slab(mb, fr, poly if s < 0 else poly, SEAM_T, 'k_grey', c=0.0010, back='k_grey')
        sweep(mb, [(s * (xe_(y) - 0.0012), y, TOP_Z - SEAM_T - 0.0035) for y in ys], [(-0.0010, 0.0), (0.0010, 0.0), (0.0010, 0.0042), (-0.0010, 0.0042)], 'k_grey')          # turned-down edge of the plate
        for y in (a + 0.010, b - 0.010):
            for x in (xe_(y) + 0.0065, WALL_X - 0.0155):
                if not (s > 0 and y > -0.08 and x > 0.29) and not (s < 0 and x > 0.33 and y > -0.02):
                    screw(mb, (s * x, y, TOP_Z), UP, 0.0024, h=0.0010, a=y * 60)


def wall_panels(mb, s):
    """riveted skin panels on the console sides and the side walls: every joint is a step of 1.5 mm, every rivet a raised head."""
    p0, p1 = V((s * 0.189, 0, -0.008)), V((s * EDGE_X, 0, TOP_Z - 0.009)); u = (p1 - p0).normalized(); H = (p1 - p0).length; n = V((-s * u.z, 0, abs(u.x) * 1.0)).normalized()
    n = n if n.x * s < 0 else -n
    for a, b in ((-0.905, -0.632), (-0.622, -0.412), (-0.402, -0.060)):
        fr = frame((p0 + p1) / 2 + V((0, (a + b) / 2, 0)) + u * 0.001, n, u); w, h = b - a, H - 0.026
        slab(mb, fr, rect(w, h, 0.012, 3), 0.0016, 'k_grey', c=0.0007)
        nx = max(2, int(w / 0.055)); 
        for v in (-1, 1):
            for k in range(nx + 1):
                dome(mb, pt(fr, (k / nx - 0.5) * (w - 0.018), v * (h / 2 - 0.0085), 0.0016), n, 0.0023, 0.0011)
        for k in (-1, 1):
            for v in (-0.17, 0.17):
                dome(mb, pt(fr, k * (w / 2 - 0.009), v * h, 0.0016), n, 0.0023, 0.0011)
    seg = ((-0.905, -0.626), (-0.584, -0.406), (-0.364, -0.212), (-0.204, 0.012), (0.020, 0.121)) if s < 0 else ((-0.905, -0.626), (-0.584, -0.406), (-0.364, -0.212), (-0.204, -0.084))
    for a, b in seg:
        fr = frame((s * WALL_X, (a + b) / 2, 0.3155), (-s, 0, 0)); w, h = b - a, 0.1290
        slab(mb, fr, rect(w, h, 0.008, 3), WALL_T, 'k_grey', c=0.0007); nx = max(2, int(w / 0.045))
        for v in (-1, 1):
            for k in range(nx + 1):
                dome(mb, pt(fr, (k / nx - 0.5) * (w - 0.014), v * (h / 2 - 0.0065), WALL_T), fr[3], 0.0021, 0.0010)


WALL_T = 0.0016


def sill_straps(mb):
    """joint covers of the rolled sill sheet: a strap that follows the roll, two rows of rivets."""
    for s in (1, -1):
        for y in (-0.300, -0.560, 0.105):
            rows = []
            for k, yy in enumerate((y - 0.0125, y - 0.0118, y + 0.0118, y + 0.0125)):
                t = 0.0004 if k in (0, 3) else 0.0015; x = lip_x(yy); R_ = LIP_R + t; c = V((x + LIP_R, yy, LEDGE_Z - LIP_R)); xo = min(x + 0.045, _ledge_out(yy) - 0.004)
                prof = [(xo, LEDGE_Z + t)] + [(c.x - R_ * math.sin(a_), c.z + R_ * math.cos(a_)) for a_ in (0.0, 0.4, 0.8, 1.2, math.pi / 2)] + [(x - t, LEDGE_Z - 0.050)]
                rows.append([(s * a, yy, b) for a, b in prof])
            q = MB(); q.loft(rows, 'k_grey', closed=False); p = [V(q.v[i]) for i in q.f[len(rows[0]) - 1]]
            if (p[1] - p[0]).cross(p[2] - p[0]).z < 0:
                q.f = [tuple(reversed(f)) for f in q.f]
            mb.extend(q)
            for yy in (y - 0.0065, y + 0.0065):
                for z in (0.014, 0.027, 0.040):
                    dome(mb, (s * (lip_x(yy) - 0.0013), yy, LEDGE_Z - 0.006 - z), (-s, 0, 0), 0.0017, 0.0009)
                for dx in (0.022, 0.036):
                    if lip_x(yy) + dx < _ledge_out(yy) - 0.006:
                        dome(mb, (s * (lip_x(yy) + dx), yy, LEDGE_Z + 0.0014), UP, 0.0017, 0.0009)


def tub_shell(mb):
    ys = [Y_AFT, -0.80, -0.65, -0.50, -0.35, -0.20, -0.05, 0.02, 0.09, 0.17, 0.25, Y_FWD]
    for s in (1, -1):
        q = MB(); rows = [[q.add_v((s * x, y, z)) for x, z in wall_pts(y)] for y in ys]
        for a, b in zip(rows, rows[1:]):
            for j in range(len(a) - 1):
                f = (a[j], b[j], b[j + 1], a[j + 1])
                q.face(f if s < 0 else tuple(reversed(f)), 'k_grey')
        for i, f in enumerate(q.f):                         # facing inward (toward the pilot)
            p = [V(q.v[k]) for k in f]; n = (p[1] - p[0]).cross(p[2] - p[0]); c = sum(p, V()) / 4
            if n.dot(V((0, c.y, 0.33)) - c) < 0:
                q.f[i] = tuple(reversed(f))
        tri(q); up_ = MB(); up_.v = behind(q)
        for f in q.f:
            if min(q.v[k][2] for k in f) > 0.39:
                up_.face(tuple(reversed(f)), 'k_dark')
        mb.extend(q); mb.extend(up_)
        console_plates(mb, s); wall_panels(mb, s)
        for y in (-0.605, -0.385):                          # wall frames (bent angle section)
            pl = [(WALL_X - 0.0005, TOP_Z + 0.004), (WALL_X - 0.0005, 0.386), (WALL_X - 0.0085, 0.401), (min(0.326, hw(y, .478, .022)), 0.476), (_ledge_out(y) - 0.012, 0.540)]
            path = [(s * x, y, z) for x, z in pl]
            sweep(mb, path, lambda i: [(-0.011, -0.003), (0.011, -0.003), (0.011, 0.0025), (-0.0065, 0.0025), (-0.0075, 0.010), (-0.011, 0.010)], 'k_grey', up=(-s, 0, 0.001))
    for y, d, col in ((Y_AFT, 1, 'k_grey'), (Y_FWD, -1, 'k_dark')):       # bulkheads
        w = wall_pts(y); poly = [(x, y, z) for x, z in w] + [(-x, y, z) for x, z in reversed(w[1:])]
        if d < 0:
            poly = [p for p in poly if p[2] < 0.55]
            w2 = [(min(hw(y, z, 0.0240), 0.300 if z < 0.52 else 0.274), z) for z in (0.50, 0.55, 0.585)]; wt = min(0.255, hw(y, 0.612, 0.0270))
            facing(mb, [(x, y, z) for x, z in w2] + [(wt * (1 - k / 6), y, coaming_z(wt * (1 - k / 6), y) - 0.006) for k in range(13)] + [(-x, y, z) for x, z in reversed(w2)], (0, d, 0), 'k_void', two=True)
        facing(mb, poly, (0, d, 0), col, two=d < 0)
    # ---- rear bulkhead stiffeners and 
    for x in (-0.16, 0.16):
        block(mb, (x - 0.012, Y_AFT, -0.02), (x + 0.012, Y_AFT + 0.010, 0.52), 'k_grey', dele='y-')
    sill(mb, False)


def sill(mb, rear):
    """sill ledge: one rolled sheet round both sides and the rear; the rear band belongs to the cockpit-view canopy (ck_fixed)."""
    path = []
    yf = [0.265, 0.20, 0.12, 0.04, -0.08, -0.22, -0.36, -0.50, -0.64, -0.76]
    R, yr = 0.075, -0.868
    right = [(lip_x(y), y) for y in yf]
    x0 = lip_x(yr + R)
    arc = [(x0 - R + R * math.cos(a), yr + R - R * math.sin(a)) for a in (math.pi / 8 * k for k in range(0, 5))]
    half = right + arc + [(0.10, yr)]
    outer = [(_ledge_out(y), y) for y in yf] + [(_ledge_out(yr + R), yr + R - 0.01), (_ledge_out(yr), yr - 0.01), (_ledge_out(Y_AFT), Y_AFT + 0.002), (0.27, Y_AFT), (0.21, Y_AFT), (0.10, Y_AFT)]
    inn = half + [(0.0, yr)] + [(-x, y) for x, y in reversed(half)]
    out = outer + [(0.0, Y_AFT)] + [(-x, y) for x, y in reversed(outer)]
    q = MB(); rows = []
    for i, (p, o) in enumerate(zip(inn, out)):
        a, b = inn[max(i - 1, 0)], inn[min(i + 1, len(inn) - 1)]
        t = V((b[0] - a[0], b[1] - a[1], 0)).normalized(); n = V((t.y, -t.x, 0))
        if n.dot(V((o[0] - p[0], o[1] - p[1], 0))) < 0:
            n = -n                                          # n: toward the hull
        c = V((p[0], p[1], LEDGE_Z - LIP_R)) + n * LIP_R
        rg = [V((o[0], o[1], LEDGE_Z + 0.002)), V((p[0], p[1], LEDGE_Z)) + n * (LIP_R + 0.004)]
        rg += [c - n * LIP_R * math.sin(a_) + UP * LIP_R * math.cos(a_) for a_ in (0.0, 0.4, 0.8, 1.2, math.pi / 2)]
        rg += [V((p[0], p[1], LEDGE_Z - 0.052)), V((p[0], p[1], LEDGE_Z - 0.0535)) + n * 0.004, V((p[0], p[1], LEDGE_Z - 0.0535)) + n * 0.012]
        rows.append([q.add_v(v) for v in rg])
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1):
            q.face((a[j], a[j + 1], b[j + 1], b[j]), 'k_grey')
    q.f = [f for f in q.f if (max(q.v[k][1] for k in f) <= -0.759) == rear]; q.m = q.m[:len(q.f)]; q.uv = q.uv[:len(q.f)]
    p = [V(q.v[k]) for k in q.f[0]]
    if (p[1] - p[0]).cross(p[2] - p[0]).z < 0:
        q.f = [tuple(reversed(f)) for f in q.f]
    if not rear:
        both(q)
    mb.extend(q)
    if rear:
        return
    y = 0.22
    while y > -0.75:
        for s in (1, -1):
            if min(abs(y - k) for k in (-0.300, -0.560, 0.105)) > 0.014 and (abs(y + 0.055) > 0.026 or s < 0):
                dome(mb, (s * lip_x(y), y, LEDGE_Z - 0.036), (-s, 0, 0), 0.0022, 0.0011); dome(mb, (s * (lip_x(y) + 0.028), y, LEDGE_Z), (0, 0, 1), 0.0020, 0.0010)
        y -= 0.0315
    sill_straps(mb)


def floor_parts(mb):
    for s in (-1, 1):                                       # seat-rail / control-run channels
        sweep(mb, [(s * 0.098, -0.34, FLOOR), (s * 0.098, 0.28, FLOOR)], [(-0.012, 0), (0.012, 0), (0.012, 0.016), (0.008, 0.019), (-0.008, 0.019), (-0.012, 0.016)], 'k_grey')
        fr = frame((s * 0.112, 0.105, FLOOR + 0.034), (0, -0.42, 0.91), FWD)       # raised foot boards, two per side, stepping up toward the nose
        slab(mb, fr, rect(0.140, 0.150, 0.006), 0.004, 'k_grey', back='k_grey')
        for u in (-0.045, 0.0, 0.045):
            sweep(mb, [pt(fr, u, -0.066, 0.004), pt(fr, u, 0.066, 0.004)], [(-0.004, 0), (0.004, 0), (0.0025, 0.0035), (-0.0025, 0.0035)], 'k_grey')
        for y in (0.050, 0.160):
            block(mb, (s * 0.112 - 0.055, y - 0.005, FLOOR), (s * 0.112 + 0.055, y + 0.005, FLOOR + 0.035 + (y - 0.105) * 0.46), 'k_grey', dele='z-')
        fr = frame((s * 0.112, 0.232, 0.052), (0, -0.62, 0.78), FWD)
        slab(mb, fr, rect(0.140, 0.120, 0.006), 0.004, 'k_grey', back='k_grey')
        block(mb, (s * 0.112 - 0.050, 0.225, FLOOR), (s * 0.112 + 0.050, 0.235, 0.050), 'k_dark', dele='z-')
        rod(mb, (s * 0.050, 0.262, FLOOR), (s * 0.044, 0.262, 0.16), 0.007, 'k_grey')            # pedestal legs
        rod(mb, (s * 0.050, 0.255, 0.000), (s * 0.180, 0.200, 0.020), 0.006, 'k_grey')
    yb = Y_FWD                                              # forward bulkhead: stiffeners, cross angle, conduits, struts
    for x in (-0.262, -0.165, 0.165, 0.262):
        sweep(mb, [(x, yb, 0.02 if abs(x) < 0.2 else 0.26), (x, yb, 0.47)], [(-0.011, 0), (0.011, 0), (0.011, 0.003), (-0.006, 0.003), (-0.0075, 0.013), (-0.011, 0.013)], 'k_grey', up=PN)
    for z in (0.120, 0.255):
        w_ = 0.196 if z < 0.2 else 0.300
        sweep(mb, [(-w_, yb, z), (w_, yb, z)], [(-0.010, 0), (0.010, 0), (0.010, 0.004), (-0.004, 0.004), (-0.006, 0.016), (-0.010, 0.016)], 'k_grey', up=PN)
        for k in range(9):
            SCREWS.append(((w_ * (k - 4) / 4.4, yb - 0.004, z + 0.004), (0, -1, 0), 0.0026))
    for i, (x0, x1, m) in enumerate(((-0.235, -0.130, 'k_rubber'), (-0.222, -0.118, 'k_steelp'), (-0.209, -0.106, 'k_leathb'), (0.120, 0.205, 'k_rubber'), (0.131, 0.217, 'k_leathb'))):
        r_ = 0.0052 if m != 'k_steelp' else 0.0036; y = yb - 0.020
        sweep(mb, cr([(x0, y, 0.470), (x0, y, 0.330), (x0 * 0.6 + x1 * 0.4, y - 0.004, 0.225), (x1, y, 0.140), (x1, y, -0.030)], 6), None, m, r=r_)
    for x, z in ((-0.222, 0.360), (-0.118, 0.075), (0.211, 0.360), (0.126, 0.075)):
        block(mb, (x - 0.026, yb - 0.028, z - 0.006), (x + 0.026, yb, z + 0.006), 'k_steel', dele='y+')
    slab(mb, ((V((0, -0.016, FLOOR))), RT, FWD, UP), rect(0.150, 0.190, 0.02), 0.004, 'k_grey')
    for x in (-0.062, 0.062):
        for y in (-0.095, -0.016, 0.063):
            screw(mb, (x, y, FLOOR + 0.004), UP, 0.0035, 'hex', 0.003)


# ------------------------------------------------------------------------------------------------ instrument panel
def well(mb, fr, r, region, lip, depth, flange='k_black', a=None, cut=0.0065, t=0.0035, N=40, bezel='k_bezel', lobes=None, glass=True, sc=0.0021, cs=None, up_=None):
    """one instrument: screwed flange with an opening, turned bezel (step, chamfer, lip), matt well down to the painted face, glass under the lip."""
    a = a or r + 0.0032; ro = r + 0.0034; ri = r + 0.0014
    W3 = [('spare_a', 0.95, 0.84), ('spare_a', 0.84, 0.80), ('spare_a', 0.80, 0.36)]      # well wall, lit from above (dial sheet)
    hi_ = lambda p_, q_: ('spare_b', p_, q_) if bezel == 'k_bezel' else bezel              # bright bevel of the turned ring
    holed(mb, fr, rect(2 * a, 2 * a, cut), [ring2(r + 0.0010, 28)], t, flange, wall='k_well')
    if lobes:                                               # horizon-size case: scalloped adjusting ring
        ro = a + 0.0035
        turned(mb, fr[0], fr[3], [(ro, t), (ro + 0.0004, t + 0.0010), (ro + 0.0004, lip - 0.0040), (ro - 0.0014, lip - 0.0024), (r + 0.0046, lip - 0.0018), (r + 0.0036, lip), (ri + 0.0004, lip), (ri, lip - 0.0005), (ri - 0.0004, lip - 0.0040), (r - 0.0002, lip - 0.0044), (r - 0.0004, lip - depth)],
               ['k_black', 'k_black', bezel, 'k_black', hi_(0.95, 0.80), hi_(0.80, 0.66), hi_(0.66, 0.60)] + W3, N=126, lobes=lobes)
    else:
        turned(mb, fr[0], fr[3], [(r + 0.0022, t), (ro, t + 0.0008), (ro, lip - 0.0020), (ri + 0.0003, lip), (ri, lip - 0.0004), (ri - 0.0003, lip - 0.0036), (r, lip - 0.0040), (r - 0.0004, lip - depth)],
               ['k_black' if flange == 'k_black' else flange, bezel, hi_(0.95, 0.66), hi_(0.66, 0.60)] + W3, N=N)
    region_face(mb, fr, r - 0.0002, region, lip - depth + 0.0001, N=N)
    if glass:
        GLASS.append(((pt(fr, 0, 0, lip - 0.0022), fr[1], fr[2], fr[3]), ri - 0.0001))
    cs = cs or a - (0.0052 if r > 0.03 else 0.0040)
    for i, (u, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        screw(mb, pt(fr, u * cs, v * cs, t), fr[3], sc, h=0.0012, a=0.5 + 1.3 * i + fr[0].x * 40)


def dial(mb, gid, d):
    """square four-screw flange, turned bezel, the painted face at the bottom of a 10.5 - 14 mm well (me262_ck_layout.dial_form)."""
    region = gid.rsplit('_', 1)[0] if gid.split('_')[-1] in ('L', 'R') else gid
    region = {'fuel_front': 'fuel', 'fuel_rear': 'fuel', 'compass': 'compass_face'}.get(gid, region)
    r = d['r']; big = r > 0.03; fm = L.dial_form(gid); fr = frame(V((d['x'], fm['y0'], d['z'])), PN); face = fm['lip'] - fm['depth']
    if gid == 'turn':
        well(mb, fr, r, region, fm['lip'], fm['depth'], a=r + 0.0052, cut=0.012, t=0.004, lobes=(18, 0.016), sc=0.0026, cs=r + 0.0002)
        arc_ = [(140 + 80 * k / 12) for k in range(13)]; P2 = lambda rr, a_: (rr * r * math.sin(math.radians(a_)), rr * r * math.cos(math.radians(a_)))      # slip tube: raised rim, two wires over the ball
        path = [P2(0.735, a_) for a_ in arc_] + [P2(0.62 + 0.115 * math.cos(t_), 220 + 10.5 * math.sin(t_)) for t_ in (0.8, 1.57, 2.34)] + [P2(0.505, a_) for a_ in reversed(arc_)] + [P2(0.62 - 0.115 * math.cos(t_), 140 - 10.5 * math.sin(t_)) for t_ in (0.8, 1.57, 2.34)]
        path += path[:2]; sweep(mb, [pt(fr, x, y, face + 0.0006) for x, y in path], None, 'k_bezel', r=0.0010)
        for a_ in (171, 189):
            q0, q1 = P2(0.515, a_), P2(0.725, a_); rod(mb, pt(fr, *q0, face + 0.0040), pt(fr, *q1, face + 0.0040), 0.0004, 'k_steel')
    else:
        well(mb, fr, r, region, fm['lip'], fm['depth'], cut=0.010 if big else 0.0065, N=52 if big else 40, sc=0.0026 if big else 0.0021)
    if big:                                                 # instrument case behind the panel (seen over the panel edge)
        lathe(mb, (d['x'], fm['y0'] + 0.0035, d['z']), FWD, [(r + 0.0026, 0), (r + 0.0026, 0.034), (r - 0.004, 0.038)], 'k_black', N=28)


def _const(q, region):
    q.uv = [[L.gauge_uv(region, 0.0, 0.0)] * len(f) for f in q.f]


SOFT = 0.0030                            # half-width of the soft edge of a hand's contact shadow


def shade_uv(a, b):
    """dial-glass sheet, right half: a 0..1 across the shadow (0.5 = middle), b 0..1 along it (fades out at 1)."""
    return (0.52 + 0.46 * a, 0.03 + 0.94 * b)


def hand_shadow(mb, fr, st, w, z, rh):
    """soft contact shadow of a hand: a clear sheet just above the painted face that turns with the hand. The hand stands 3 - 4 mm above it, so from the seat
    the two part: the cue that the hand is in the air. st: (along, width factor) of the hand."""
    q = MB(); R_ = []
    st = ((st[0][0] - SOFT, st[0][1], 0.97), *((v, k, 0.0) for v, k in st), (st[-1][0] + SOFT, st[-1][1], 0.97))
    for v, k, b in st:
        h_ = w * k + SOFT; R_.append([(q.add_v(pt(fr, x * h_, v, z)), shade_uv(a_, b)) for x, a_ in ((-1, 0.0), (0, 0.5), (1, 1.0))])
    for a, b in zip(R_, R_[1:]):
        for j in (0, 1):
            c = (a[j], a[j + 1], b[j + 1], b[j]); q.face([p for p, _u in c], 'dial_shadow', [u for _p, u in c])
    h_ = rh * 1.15 + SOFT; c = q.add_v(pt(fr, 0, 0, z + 0.0001)); ids = [q.add_v(pt(fr, x, y, z + 0.0001)) for x, y in ring2(h_, 16)]
    for k in range(16):
        q.face((c, ids[k], ids[(k + 1) % 16]), 'dial_shadow', [shade_uv(0.5, 0.0), shade_uv(1.0, 0.0), shade_uv(1.0, 0.0)])
    p = [V(q.v[i]) for i in q.f[0]]
    if (p[1] - p[0]).cross(p[2] - p[0]).dot(fr[3]) < 0:
        q.f = [tuple(reversed(f)) for f in q.f]; q.uv = [list(reversed(u)) for u in q.uv]
    n_ = 2 * (len(st) - 1); p = [V(q.v[i]) for i in q.f[n_]]
    if (p[1] - p[0]).cross(p[2] - p[0]).dot(fr[3]) < 0:
        q.f[n_:] = [tuple(reversed(f)) for f in q.f[n_:]]; q.uv[n_:] = [list(reversed(u)) for u in q.uv[n_:]]
    mb.extend(q)


def hand(gid, d, kind):
    """live hand (own object, origin on the panel plane as before): ridged blade with a counterweight, clear of the face, on a turned hub with a spindle."""
    fm = L.dial_form(gid); r = d['r']; mb = MB(); c = V((d['x'], L.PANEL_Y, d['z'])); a = math.radians(d['zero']); up = UP * math.cos(a) + RT * math.sin(a)
    fr = frame(c, PN, up); w0 = L.PANEL_Y - fm['needle_y']; wf = L.PANEL_Y - fm['face_y']                  # heights above the pivot plane, toward the pilot
    if kind == 'ball':
        q = MB(); lathe(q, pt(fr, 0, -r * 0.62, 0), PN, [(0, wf + 0.0004), (r * 0.085, wf + 0.0004), (r * 0.115, wf + 0.0014), (r * 0.085, wf + 0.0027), (0, wf + 0.0032)], 'gauges', N=14); _const(q, 'ball'); mb.extend(q)
        return mb
    if kind == 'card':
        import me262_cockpit as CK
        wc = wf + 0.0032; CK.disc(mb, c + PN * wc, PN, UP, r * 0.955, 0.0010, 'gauges', 'compass_card', N=44)
        al = [(0, .44), (.035, .38), (.045, .14), (.42, .05), (.42, -.04), (.045, -.06), (.03, -.30), (.15, -.37), (.15, -.43), (0, -.42)]      # the aeroplane of the card, 1.1 mm proud of it
        poly = [(x * r * 0.955, y * r * 0.955) for x, y in al + [(-x, y) for x, y in reversed(al[1:-1])]]; q = MB()
        for f in tri_holes(poly, []):
            pass
        T_ = tri_holes(poly, []); lo = [q.add_v(pt(fr, x, y, wc + 0.0008)) for x, y in poly]; hi = [q.add_v(pt(fr, x, y, wc + 0.0021)) for x, y in poly]
        for f in T_:
            q.face([hi[i] for i in f], 'gauges'); q.face([lo[i] for i in reversed(f)], 'gauges')
        for k in range(len(poly)):
            j = (k + 1) % len(poly); q.face((lo[k], lo[j], hi[j], hi[k]), 'gauges')
        orient(q); _const(q, 'needle'); mb.extend(q)
        return mb
    long_ = kind == 'needle'; Lh = r * (0.86 if long_ else 0.58); w = r * (0.055 if long_ else 0.080); tail = r * 0.24; w1 = w0 if long_ else w0 - 0.0017; h = 0.0011 if long_ else 0.0009
    st = ((-tail, 1.30), (-tail * 0.62, 1.45), (-tail * 0.30, 0.90), (0.0, 1.0), (0.60 * Lh, 0.98), (0.82 * Lh, 0.72), (Lh, 0.10)); q = MB(); R_ = []
    for v, k in st:
        R_.append([pt(fr, x, v, z) for x, z in ((-w * k, w1), (w * k, w1), (w * k, w1 + h * 0.35), (0.0, w1 + h), (-w * k, w1 + h * 0.35))])
    q.loft(R_, 'gauges', cap0='ngon', cap1='ngon'); orient(q); _const(q, 'needle' if long_ else 'needle_short'); mb.extend(q)
    q = MB(); rh = r * 0.10
    lathe(q, c, PN, [(0, wf + 0.0002), (rh * 0.45, wf + 0.0002), (rh * 0.45, w1 - 0.0004), (rh * 1.15, w1 - 0.0004), (rh * 1.15, w1 + h + 0.0004), (rh * 0.80, w1 + h + 0.0011), (rh * 0.45, w1 + h + 0.0011), (rh * 0.40, w1 + h + 0.0017), (0, w1 + h + 0.0018)], 'gauges', N=16)
    _const(q, 'hub'); mb.extend(q); hand_shadow(mb, fr, st, w, wf + (0.00055 if long_ else 0.00030), rh)
    return mb


def dial_glass():
    """one flat pane under every bezel lip (own object, own transparent material: ME262Cockpit2.cs draws it before the canopy glass)."""
    mb = MB()
    for fr, r in GLASS:
        N = 32; P2 = ring2(r, N); c = mb.add_v(pt(fr, 0, 0)); ids = [mb.add_v(pt(fr, x, y)) for x, y in P2]; uv_ = lambda p: (0.25 + p[0] / r * 0.245, 0.5 + p[1] / r * 0.49)
        for k in range(N):
            j = (k + 1) % N; mb.face((c, ids[k], ids[j]), 'dial_glass', [(0.25, 0.5), uv_(P2[k]), uv_(P2[j])])
    p = [V(mb.v[i]) for i in mb.f[0]]
    if (p[1] - p[0]).cross(p[2] - p[0]).dot(GLASS[0][0][3]) < 0:
        mb.f = [tuple(reversed(f)) for f in mb.f]; mb.uv = [list(reversed(u)) for u in mb.uv]
    return mb


PANEL_MAIN = [(-0.288, 0.283), (0.274, 0.283), (0.285, 0.485), (0.250, 0.497), (0.247, 0.575), (0.068, 0.575), (0.050, 0.600), (-0.100, 0.612), (-0.232, 0.600), (-0.240, 0.492), (-0.288, 0.486)]
PANEL_FLIGHT = [(-0.208, 0.412), (0.030, 0.412), (0.043, 0.440), (0.060, 0.565), (0.034, 0.602), (-0.085, 0.6225), (-0.215, 0.604), (-0.236, 0.570), (-0.232, 0.500)]


def panel(mb):
    fr = (V((0, PLATE_Y + 0.004, 0)), RT, UP, PN)
    hole = lambda k: ring2(L.DIALS[k]['r'] + 0.0021, 24, L.DIALS[k]['x'], L.DIALS[k]['z'])
    holed(mb, fr, rnd(PANEL_MAIN, [0.010, 0.012, 0.012, 0.004, 0.014, 0.010, 0.02, 0.05, 0.016, 0.004, 0.010]), [hole(k) for k in L.DIALS], 0.004, 'k_panel', back='k_void', wall='k_void')
    fr2 = (V((0, PLATE_Y, 0)), RT, UP, PN)
    holed(mb, fr2, rnd(PANEL_FLIGHT, [0.014, 0.012, 0.0, 0.028, 0.03, 0.06, 0.030, 0.02, 0.0], 6), [hole(k) for k in L.FLIGHT], RAISE, 'k_panel', c=0.0009, wall='k_void')
    for x, z in ((-0.224, 0.588), (-0.140, 0.6085), (-0.035, 0.6035), (0.048, 0.570), (-0.202, 0.421), (0.028, 0.421), (-0.118, 0.408)):
        if z > 0.41:
            screw(mb, (x, PLATE_Y - RAISE, z), PN, 0.0030, a=x * 50)
    for x, z in ((-0.281, 0.480), (-0.281, 0.290), (0.267, 0.290), (0.277, 0.478), (0.241, 0.568), (0.075, 0.568), (0.241, 0.500), (0.277, 0.420), (0.040, 0.300), (0.040, 0.390)):
        screw(mb, (x, PLATE_Y, z), PN, 0.0028, a=z * 70)
    for gid, d in L.DIALS.items():
        dial(mb, gid, d)
    cd = L.DIALS['compass']; yb = L.dial_form('compass')['face_y'] - 0.0062
    slab(mb, (V((cd['x'], yb, cd['z'] + cd['r'] * 0.86)), RT, UP, PN), [(-0.0009, -0.004), (0.0009, -0.004), (0.0013, 0.0068), (-0.0013, 0.0068)], 0.0010, 'k_cream', c=0.0002, back='k_black')   # lubber line, bottom edge at the bezel
    # labels
    for n, xs, dz in (('gasdruck', (0.0710, 0.2396), 0.449), ('gastemp', (0.1272, 0.1834), 0.449), ('schmier', (0.0710, 0.2396), 0.386), ('einspritz', (0.1272, 0.1834), 0.386)):
        for x in xs:
            decal(mb, (x, PLATE_Y, dz - 0.0312), PN, n)
    decal(mb, (0.1240, PLATE_Y, 0.2908), PN, 'vorn', k=0.95); decal(mb, (0.1870, PLATE_Y, 0.2908), PN, 'hinten', k=0.95)
    decal(mb, (-0.180, PLATE_Y, 0.3035), PN, 'fahrt_ab', k=0.75)
    # warning lamps
    for x, z in ((-0.252, 0.4955 - 0.012), (-0.1590, 0.3935), (0.0905, 0.3390), (0.2330, 0.3390)):
        lamp(mb, (x, PLATE_Y, z), PN, 'k_lred')
    for x, m in ((-0.1215, 'k_lred'), (-0.1010, 'k_lgreen'), (-0.0800, 'k_lred'), (-0.0590, 'k_lgreen')):
        lamp(mb, (x, PLATE_Y, 0.3035), PN, m, 0.0058)
    # blank instrument covers
    for x, z, w, h in ((-0.2535, 0.4460, 0.050, 0.050), (-0.2535, 0.3910, 0.050, 0.046)):
        f = frame((x, PLATE_Y, z), PN); slab(mb, f, rect(w, h, 0.006), 0.0035, 'k_black')
        turned(mb, pt(f, 0, 0, 0.0035), PN, [(0.0196, 0), (0.0196, 0.0034), (0.0184, 0.0046), (0.0172, 0.0044), (0.0166, 0.0012), (0.0120, 0.0010), (0.0100, 0.0022), (0.0030, 0.0028), (0.0001, 0.0028)], ['k_black', 'k_bezel', 'k_bezel', 'k_well', 'k_black', 'k_black', 'k_black', 'k_black'], N=36)      # pressed blanking cap in its ring
        for i, (u, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            screw(mb, pt(f, u * (w / 2 - 0.005), v * (h / 2 - 0.005), 0.0035), PN, 0.0022, a=i * 1.1)
    # MK 108 round counters: a cast box with two slots; the ivory drums turn behind them
    f = frame((-0.0900, PLATE_Y, 0.3640), PN); W_, H_, T_ = 0.068, 0.092, 0.0085; du = lambda x, y: DC.uv('counter', x / 0.066 + 0.5, y / 0.090 + 0.5)
    slab(mb, f, rect(W_ + 0.0030, H_ + 0.0030, 0.004), 0.0018, 'k_plate', c=0.0006)
    slot = [rnd([(x - 0.0050, -0.0268), (x + 0.0050, -0.0268), (x + 0.0050, 0.0268), (x - 0.0050, 0.0268)], 0.0016, 3) for x in (-0.021, 0.021)]
    holed(mb, f, rect(0.066, 0.090, 0.003), slot, T_, 'k_black', c=0.0010, wall='k_well', uvf=du, face_m='ck_decals')
    for x, lv in ((-0.021, 0.0), (0.021, 0.0)):
        drum = [(x + 0.0052 * math.cos(a_), 0.0014 + 0.0042 * math.sin(a_)) for a_ in (math.pi * k / 8 for k in range(9))]
        q = MB(); q.loft([[pt(f, u, v, w_) for u, w_ in drum] for v in (-0.0275, 0.0275)], 'k_well', closed=False); p_ = [V(q.v[i]) for i in q.f[4]]
        if (p_[1] - p_[0]).cross(p_[2] - p_[0]).dot(PN) < 0:
            q.f = [tuple(reversed(g)) for g in q.f]
        mb.extend(q)
        sweep(mb, [pt(f, x, -0.0262, 0.0054), pt(f, x, 0.0225 + lv, 0.0054)], [(-0.0029, 0), (0.0029, 0), (0.0024, 0.0009), (-0.0024, 0.0009)], 'k_cream', up=PN)
        for v in (-0.013, 0.0, 0.013):
            sweep(mb, [pt(f, x - 0.0045, v, 0.0064), pt(f, x + 0.0045, v, 0.0064)], [(-0.0002, 0), (0.0002, 0), (0.0002, 0.0003), (-0.0002, 0.0003)], 'k_black', up=PN)
        turned(mb, pt(f, x, 0.0347, T_), PN, [(0.0086, 0), (0.0086, 0.0014), (0.0078, 0.0020), (0.0074, 0.0016), (0.0072, 0.0001)], 'k_bezel', N=22)          # rim of the running mark
        lathe(mb, pt(f, x, -0.0350, T_), PN, [(0.0062, 0), (0.0062, 0.0050), (0.0050, 0.0062), (0, 0.0062)], 'k_black', N=16, lobes=(8, 0.05))
    holed(mb, (pt(f, 0, 0, T_), f[1], f[2], f[3]), rect(0.0150, 0.0340, 0.003), [rnd([(-0.0046, -0.0125), (0.0046, -0.0125), (0.0046, 0.0125), (-0.0046, 0.0125)], 0.001, 2)], 0.0022, 'k_bezel', c=0.0006, wall='k_well')
    slab(mb, frame(pt(f, 0, 0.0035, T_), (0, -0.94, 0.34)), rect(0.0080, 0.0170, 0.002), 0.0062, 'k_black', c=0.0016)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        screw(mb, pt(f, u * 0.0305, v * 0.0425, T_), PN, 0.0017)
    decal(mb, (-0.044, PLATE_Y, 0.3940), PN, 'ein'); decal(mb, (-0.044, PLATE_Y, 0.3410), PN, 'aus')
    # cabin heating: wooden T handle on a white boss
    h = V((0.222, PLATE_Y, 0.3055)); lathe(mb, h, PN, [(0.0120, 0), (0.0115, 0.008), (0.0070, 0.014), (0.0065, 0.026)], 'k_cream', N=18)
    a = math.radians(-22); f = (h + PN * 0.024, RT * math.cos(a) + UP * math.sin(a), UP * math.cos(a) - RT * math.sin(a), PN)
    f = (f[0] + f[1] * 0.016, f[1], f[2], f[3])
    slab(mb, f, rect(0.066, 0.017, 0.008, 6), 0.010, 'k_wood', c=0.003, back='k_wood'); decal(mb, pt(f, 0.002, 0, 0.010), PN, 'kabine', up=f[2], k=0.92)
    for u in (-0.027, 0.028):
        screw(mb, pt(f, u, 0, 0.010), PN, 0.0024)
    decal(mb, (0.258, PLATE_Y, 0.3340), PN, 'zu', k=0.85); decal(mb, (0.262, PLATE_Y, 0.2915), PN, 'auf', k=0.8)


def weapons(mb):
    """centre plate ("Scharf" / "Dauerfeuer") and the SWA 10 fuse box in front of it."""
    y = 0.2440
    poly = [(-0.058, 0.072), (0.095, 0.072), (0.095, 0.248), (0.078, 0.272), (0.073, 0.347), (-0.034, 0.347), (-0.038, 0.272), (-0.058, 0.248)]
    f = (V((0, y + 0.010, 0)), RT, UP, PN)
    slab(mb, f, rnd(poly, [0.004, 0.004, 0.010, 0.012, 0.010, 0.010, 0.012, 0.010]), 0.010, 'k_panel', c=0.0018, back='k_void')
    for x, z in ((0.0195, 0.318), (0.0195, 0.266), (-0.050, 0.085), (0.087, 0.085)):
        screw(mb, (x, y, z), PN, 0.0048 if z > 0.2 else 0.003, a=x * 30 + 0.4)
    decal(mb, (-0.030, y, 0.2620), PN, 'scharf'); decal(mb, (0.0640, y, 0.2620), PN, 'dauer')
    for x in (-0.0410, 0.0770):
        slab(mb, frame((x, y, 0.2320), PN), rect(0.016, 0.034, 0.002), 0.002, 'k_black'); toggle(mb, (x, y - 0.002, 0.2320), PN, tilt=-1)
        for z in (0.2470, 0.2170):
            screw(mb, (x, y - 0.002, z), PN, 0.0018)
    x0, x1, yb, z0, z1 = -0.023, 0.058, 0.180, 0.065, 0.227
    block(mb, (x0, yb, z0), (x1, y, z1), 'k_gun', 0.0035, dele='y+'); xm = (x0 + x1) / 2
    block(mb, (x0 - 0.004, yb + 0.022, z0 - 0.004), (x1 + 0.004, yb + 0.028, z1 + 0.004), 'k_black', dele='')
    lathe(mb, (xm + 0.008, yb, 0.196), PN, [(0.013, 0), (0.013, 0.003), (0.010, 0.004), (0.0095, 0.011), (0.008, 0.012)], 'k_black', N=24, lobes=(8, 0.05))
    slab(mb, frame((xm + 0.008, yb - 0.012, 0.196), PN, (0.4, 0, 1)), rect(0.005, 0.020, 0.002), 0.004, 'k_black', c=0.001)
    lathe(mb, (xm - 0.022, yb, 0.190), PN, [(0.0068, 0), (0.0068, 0.002), (0.005, 0.003), (0.005, 0.001), (0, 0.001)], ['k_steel', 'k_steel', 'k_steel', 'k_red'], N=16)
    for x, z in ((xm - 0.030, 0.215), (xm + 0.030, 0.215), (xm + 0.030, 0.178), (xm - 0.012, 0.212), (xm + 0.028, 0.196), (xm - 0.030, 0.075), (xm + 0.030, 0.075)):
        screw(mb, (x, yb, z), PN, 0.0028, a=x * 80)
    decal(mb, (xm, yb, 0.1640), PN, 'swa_red'); decal(mb, (xm, yb, 0.1250), PN, 'swa')


def wires(mb):
    """thin muted loom in the gap over the engine panel: out from under the coaming, one slack loop, down behind the panel edge."""
    src = [0.002, 0.012, 0.024, 0.070, 0.082, 0.112, 0.122]; end = [0.112, 0.119, 0.126, 0.133, 0.176, 0.183, 0.190]
    cols = ['k_wred', 'k_wgreen', 'k_wdark', 'k_wochre', 'k_wdark', 'k_wgreen', 'k_wred']
    for i, (a, c, m) in enumerate(zip(src, end, cols)):
        y = 0.270 + 0.003 * (i % 3); sag = 0.606 - 0.004 * ((i * 3) % 4)
        path = [(a, y + 0.012, 0.650), (a + (c - a) * 0.16, y + 0.002, 0.628), (a + (c - a) * 0.48, y - 0.002, sag), (a + (c - a) * 0.82, y - 0.002, sag - 0.006), (c, y, 0.584), (c + 0.001, y + 0.002, 0.560)]
        sweep(mb, cr(path, 7), None, m, r=0.0011)


def coaming_z(x, y=0.26):
    """hood over the panel: arched across, rising a little toward the windscreen."""
    q = min(1.0, abs(x) / 0.262)
    return 0.660 + (0.612 - 0.660) * q ** 2.6 + max(0.0, y - 0.26) * 0.035


def coaming_w(y):
    """half-width: out to the hull, drawn in behind the corners of the windscreen's front pane."""
    w = 0.262
    for _ in range(6):
        w = min(0.300, hw(y, coaming_z(w, max(y, 0.262)), 0.0145))
    return min(w, 0.215) if y > 0.45 else w


def coaming_top(x, y):
    """coaming surface; ahead of the windscreen's side panes it dips under the nose skin and the glass foot (nothing below is seen)."""
    z = coaming_z(x, y)
    if y > 0.44:
        import me262_fuselage as FU
        z = min(z, FU.upper_z(FU.body_row(y), x) - 0.012, 0.711 - 0.867 * (y - 0.445)) - (max(0.0, abs(x) - 0.17) * 0.32 if y > 0.47 else 0.0)      # under the skin and behind the buried foot of the front pane
    return z


def coaming(mb):
    q = MB(); ys = [0.262, 0.28, 0.30, 0.33, 0.36, 0.39, 0.42, 0.445, 0.48, 0.52]; N = 24; rows = []
    fs = [-1 + 2 * k / N for k in range(N + 1)]
    for y in ys:
        w = coaming_w(y)
        rows.append([q.add_v((f * w, y, coaming_top(f * w, y))) for f in fs])
    for a, b in zip(rows, rows[1:]):
        for j in range(N):
            q.face((a[j], a[j + 1], b[j + 1], b[j]), 'k_grey')
    both(q, 'k_void'); mb.extend(q)
    path = [(f * w, 0.262, coaming_z(f * w) - 0.0116) for f in fs]
    q = MB(); rings = []                                    # rolled front edge
    for p in path:
        rings.append([V(p) + V((0, -0.0115 * math.sin(a), 0.0115 * math.cos(a))) for a in (math.pi * k / 8 for k in range(0, 11))])
    q.loft(rings, 'k_grey', closed=False)
    f = q.f[0]; pp = [V(q.v[i]) for i in f]
    if (pp[1] - pp[0]).cross(pp[2] - pp[0]).z < 0:
        q.f = [tuple(reversed(f)) for f in q.f]
    both(q); mb.extend(q)
    for k in range(-5, 6):                                  # clinch nuts of the padded edge
        x = k * 0.0455; dome(mb, (x, 0.2735, coaming_z(x, 0.2735)), (0, 0, 1), 0.0024, 0.0013)
    for x0 in (-0.128,):                                    # sheet joint left of the sight
        rows = [[(x0 + dx, y, coaming_z(x0 + dx, y) + h) for y in (0.264, 0.29, 0.32, 0.35, 0.38)] for dx, h in ((-0.009, 0.0002), (-0.0084, 0.0013), (0.0084, 0.0013), (0.009, 0.0002))]
        q = MB(); q.loft(rows, 'k_grey', closed=False); p_ = [V(q.v[i]) for i in q.f[0]]
        if (p_[1] - p_[0]).cross(p_[2] - p_[0]).z < 0:
            q.f = [tuple(reversed(g)) for g in q.f]
        mb.extend(q)
        for y in (0.285, 0.310, 0.335, 0.360):
            for dx in (-0.0045, 0.0045):
                dome(mb, (x0 + dx, y, coaming_z(x0 + dx, y) + 0.0012), UP, 0.0015, 0.0008)
    for s in (-1, 1):                                       # side deck: one clean sheet from the coaming edge down the hull and back to the sill end; closes the cockpit under the low glass edge
        q = MB(); R_ = []                                   # (skirt, cheek plate and sill end crossed here: torn-looking pieces through the quarter windows)
        for y, up_ in ((0.2655, 0), (0.2660, 1), (0.28, 1), (0.30, 1), (0.33, 1), (0.36, 1), (0.39, 1), (0.42, 1), (0.445, 1), (0.48, 1), (0.52, 1)):
            w_ = coaming_w(max(y, 0.262)); zt = coaming_top(w_, max(y, 0.262)) + 0.0004 if up_ else LEDGE_Z + 0.0025; row = []
            for j, z in enumerate([0.40, 0.44, 0.48] + [0.505 + (max(zt, 0.507) - 0.505) * k / 6 for k in range(7)]):
                x = hw(y, z, 0.0185) if y < 0.45 else min(hw(y, z, 0.0185), w_)
                row.append(q.add_v((s * (w_ if up_ and j == 9 else x), y, z)))
            R_.append(row)
        for a_, b_ in zip(R_, R_[1:]):
            for j in range(9):
                q.face((a_[j], b_[j], b_[j + 1], a_[j + 1]), 'k_grey')
        v_ = [V(q.v[k]) for k in q.f[9 * 3]]
        if (v_[1] - v_[0]).cross(v_[2] - v_[0]).x * s < 0:
            q.f = [tuple(reversed(f)) for f in q.f]
        both(q, 'k_dark'); mb.extend(q)
        for y in (0.30, 0.35, 0.40):
            z = coaming_top(coaming_w(y), y) - 0.016; dome(mb, (s * hw(y, z, 0.0185), y, z), (s, 0, 0.45), 0.0026, 0.0012)
    for s in (-1, 1):                                       # cheek plates closing the panel sides to the wall / sill
        zz = [0.485, 0.53, 0.575, 0.608]; o = [min(hw(0.262, z, 0.0215), 0.345) for z in zz]
        facing(mb, [(s * 0.225, 0.262, 0.485)] + [(s * w_, 0.262, z) for w_, z in zip(o, zz)] + [(s * 0.225, 0.262, 0.622)], PN, 'k_dark', two=True)
        for z in (0.52, 0.545, 0.57):
            screw(mb, (s * 0.268, 0.262, z), PN, 0.0028, 'hex', 0.003)


# ------------------------------------------------------------------------------------------------ left side
def star_knob(mb, c, n, r, h, m, lobes=6):
    lathe(mb, c, n, [(r, 0), (r * 1.02, h * 0.25), (r, h * 0.75), (r * 0.80, h), (0, h * 1.02)], m, N=36, lobes=(lobes, 0.09))
    screw(mb, V(c) + V(n).normalized() * h * 1.01, n, r * 0.24)


def flat_lever(mb, pts, w, t, m, up):
    sweep(mb, pts, [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], m, up=up)


def press_hand(mb, f, r, w, deg=54.0):
    """fixed hand of a supply-pressure gauge."""
    a = math.radians(deg); d = f[2] * math.cos(a) + f[1] * math.sin(a); e = d.cross(f[3])
    q = MB(); q.loft([[V(f[0]) + d * (v * r) + e * (x * r) + f[3] * z for x, z in ((-k, w + 0.0026), (k, w + 0.0026), (0.0, w + 0.0036))] for v, k in ((-0.22, 0.075), (0.0, 0.055), (0.55, 0.050), (0.72, 0.006))], 'k_cream', cap0='ngon', cap1='ngon'); emit(mb, q)
    lathe(mb, V(f[0]) + f[3] * w, f[3], [(r * 0.05, 0), (r * 0.05, 0.0022), (r * 0.12, 0.0022), (r * 0.12, 0.0042), (r * 0.07, 0.0048), (0, 0.0048)], 'k_black', N=14)


PRESS = dict(u=0.0145, v=0.1965, r=0.0195)      # supply-pressure dial on the sloping block (across, up the slope, face radius)


def left_side(mb):
    # ---- sloping block ahead of the console: pressure dial, O2 indicator, two flap handles, slide switch
    x0, x1 = -WALL_X - 0.0, -0.291
    a, b = V((0, 0.128, TOP_Z)), V((0, 0.250, 0.496))
    n = V((0, -(b.z - a.z), (b.y - a.y))).normalized(); up = (b - a).normalized()
    fr = (V(((x0 + x1) / 2, a.y, a.z)), RT, up, n); Lh = (b - a).length
    q = MB(); prof = [(a.y, a.z), (b.y, b.z), (0.299, b.z), (0.299, a.z)]
    xo = lambda y, z: max(x0 + 0.001, -min(hw(y, z, 0.014 + 0.011 * max(0.0, min(1.0, (y - 0.17) / 0.04))), hw(y, 0.45, 0.014) if z > 0.45 else 9.0))
    q.loft([[(xo(y, z), y, z) for y, z in prof], [(x1, y, z) for y, z in prof]], 'k_grey', cap0='ngon', cap1='ngon'); emit(mb, q)
    sweep(mb, [(x1, a.y - 0.001, a.z), (x1, b.y - 0.001, b.z)], [(-0.004, -0.002), (0.004, -0.002), (0.004, 0.002), (-0.004, 0.002)], 'k_grey', up=n)
    # sill part of the block's outer wall leans in with the hull: keep the fittings on the inboard half above z 0.42
    def small_dial(u, v, reg, flange, r=0.0208):
        f = (pt(fr, u, v), RT, up, n); well(mb, f, r, reg, 0.0110, 0.0085, flange=flange, a=r + 0.0042, t=0.0035, bezel='k_bezel' if flange == 'k_black' else flange, N=40, sc=0.0022, cs=r - 0.0001)
        if reg == 'press':
            press_hand(mb, f, r, 0.0026)
        else:                                               # flow vanes behind the window of the O2 indicator
            for k in range(4):
                y_ = r * (0.17 - 0.145 * k); h_ = r * (0.42 if k in (0, 3) else 0.52); sweep(mb, [pt(f, -h_, y_, 0.0026), pt(f, h_, y_, 0.0026)], [(-0.0008, 0), (0.0008, 0), (0.0008, 0.0010), (0.0002, 0.0022), (-0.0008, 0.0010)], 'k_cream', up=n)
    # game round 2: the pressure dial stood half behind the rolled sill edge. Both dials moved down the block and inboard; what is left at the top is a plain cover
    small_dial(PRESS['u'], PRESS['v'], 'press', 'k_black', PRESS['r']); small_dial(0.004, 0.1465, 'o2', 'k_o2')
    slab(mb, (pt(fr, 0.012, 0.243), RT, up, n), rect(0.050, 0.030, 0.004), 0.0018, 'k_grey', c=0.0007)
    for u in (-0.006, 0.030):
        screw(mb, pt(fr, u, 0.243, 0.0018), n, 0.0020)
    for v in (0.0960, 0.0440):
        c = pt(fr, -0.014, v); decal(mb, c, n, 'sector', up=up)
        lathe(mb, c, n, [(0.0085, 0), (0.0085, 0.006), (0.006, 0.007)], 'k_steel', N=16)
        ang = 0.5; d = up * math.cos(ang) - RT * math.sin(ang); f2 = (c + n * 0.007, d.cross(n), d, n)
        slab(mb, (c + n * 0.007 + d * 0.006, f2[1], d, n), rnd([(-0.009, -0.013), (0.009, -0.013), (0.0045, 0.019), (-0.0045, 0.019)], 0.004), 0.007, 'k_red', c=0.002, back='k_red')
        screw(mb, c + n * 0.014, n, 0.0028)
        decal(mb, pt(fr, -0.010, v - 0.026), n, 'landekl', up=up, k=0.80)
    f = (pt(fr, 0.030, 0.076), RT, up, n); slab(mb, f, rect(0.017, 0.064, 0.003), 0.0025, 'k_steel'); slab(mb, (pt(f, 0, 0, 0.0026), RT, up, n), rect(0.007, 0.040, 0.002), 0.0004, 'k_void', c=0.0001)
    slab(mb, (pt(f, 0, 0.006, 0.003), RT, up, n), rect(0.011, 0.013, 0.002), 0.008, 'k_black', c=0.002)
    for v in (-0.027, 0.027):
        screw(mb, pt(f, 0, v, 0.0025), n, 0.0022)
    for u, v in ((-0.036, 0.016), (0.036, 0.016), (0.036, 0.262), (-0.020, 0.262)):
        screw(mb, pt(fr, u, v), n, 0.0026)
    decal(mb, (-WALL_X + WALL_T, 0.060, 0.312), RT, 'zu', k=0.9); decal(mb, (-WALL_X + WALL_T, -0.024, 0.302), RT, 'redbox')
    # nose-wheel brake handle: black strap lever beside the panel edge
    slab(mb, frame((-0.279, 0.228, 0.3150), (0.10, -1, 0), (-0.10, 0, 1)), rect(0.017, 0.080, 0.006), 0.006, 'k_black', c=0.002, back='k_black')
    decal(mb, V((-0.279, 0.228, 0.3150)) + V((0.10, -1, 0)).normalized() * 0.006, (0.10, -1, 0), 'bugrad', up=(-0.10, 0, 1)); rod(mb, (-0.283, 0.231, 0.300), (-0.283, 0.262, 0.300), 0.006, 'k_steel')
    # ---- console top, front to back
    z = TOP_Z
    f = frame((-0.3485, 0.0800, z), UP, FWD); well(mb, f, 0.0180, 'press', 0.0090, 0.0058, a=0.0215, cut=0.006, t=0.003, N=36, sc=0.0019, cs=0.0178); press_hand(mb, f, 0.0180, 0.0033, 20.0)      # hydraulic pressure dial
    lp = L.LAMPS; f = frame((lp['x0'] + lp['dx'], lp['y'], z), UP, FWD)       # undercarriage indicator (live lamps gauge_lamp_*)
    slab(mb, f, rect(0.068, 0.054, 0.003), 0.003, 'k_black'); decal(mb, pt(f, 0, 0, 0.003), UP, 'lampplate', up=FWD)
    for leg in range(3):
        for j, col in enumerate(('lamp_red', 'lamp_green')):
            c = lamp_centre(leg, j); lathe(mb, (c.x, c.y, z + 0.003), UP, [(lp['r'] + 0.0018, 0), (lp['r'] + 0.0018, 0.0016), (lp['r'], 0.0022)], 'k_steel', N=16)
            region_face(mb, frame(c, UP, FWD), lp['r'], col, -0.0002, N=16)
    for k, (x, m) in enumerate(((-0.334, 'k_red'), (-0.318, 'k_red'), (-0.292, 'k_blue'), (-0.276, 'k_blue'))):   # buttons: flaps, undercarriage
        lathe(mb, (x, 0.018, z), UP, [(0.0072, 0), (0.0072, 0.010), (0.0062, 0.012), (0.0050, 0.012), (0.0046, 0.0105), (0, 0.0105)], ['k_cream', 'k_cream', 'k_cream', 'k_cream', m], N=18)
    for x, y, nm in ((-0.350, 0.026, 'ein'), (-0.350, 0.012, 'aus'), (-0.260, 0.026, 'ein'), (-0.260, 0.012, 'aus')):
        decal(mb, (x, y, z), UP, nm, up=FWD, k=0.8)
    decal(mb, (-0.284, 0.000, z), UP, 'fahrwerk', up=FWD, k=0.9); decal(mb, (-0.328, 0.000, z), UP, 'landekl', up=FWD, k=0.75)
    # fuel cocks: yellow / yellow / red selector levers in a dark gate
    slab(mb, frame((-0.273, -0.075, z), UP, FWD), rect(0.052, 0.110, 0.004), 0.002, 'k_black')
    for x in (-0.286, -0.268):
        slab(mb, frame((x, -0.075, z + 0.002), UP, FWD), rect(0.006, 0.084, 0.003), 0.0003, 'k_void', c=0.0001)
    for x, y0, y1, zt, m in ((-0.300, -0.090, -0.118, 0.302, 'k_yellow'), (-0.286, -0.060, -0.052, 0.312, 'k_red'), (-0.268, -0.075, -0.108, 0.300, 'k_yellow')):
        flat_lever(mb, cr([(x, y0, z - 0.01), (x, y0 * 0.6 + y1 * 0.4, z + 0.028), (x, y1, zt)], 5), 0.009, 0.0035, 'k_steel', (1, 0, 0))
        lathe(mb, (x - 0.007, y1, zt), RT, [(0.0145, 0), (0.0165, 0.0025), (0.0165, 0.0115), (0.0145, 0.014)], m, N=28); screw(mb, (x + 0.007, y1, zt), RT, 0.0038)
        lathe(mb, (x - 0.0072, y1, zt), -RT, [(0.0145, 0), (0.0040, 0.0008)], m, N=28)
    slab(mb, frame((-0.342, -0.062, z), UP, FWD), rect(0.030, 0.060, 0.004), 0.003, 'k_grey')
    for y in (-0.080, -0.048):
        lathe(mb, (-0.342, y, z + 0.003), UP, [(0.0065, 0), (0.0065, 0.006), (0.0045, 0.008), (0, 0.008)], ['k_black', 'k_black', 'k_red' if y < -0.06 else 'k_black'], N=14)
    # ---- throttle quadrant (fixed): two toothed quarter discs, slots, end stop loop
    t = L.THROT; xm = (t['x'][0] + t['x'][1]) / 2; pv = V((0, t['pivot_y'], t['pivot_z']))
    slab(mb, frame((xm, -0.255, z), UP, FWD), rect(0.074, 0.176, 0.010), 0.003, 'k_grey', c=0.001)
    for x in t['x']:
        slab(mb, frame((x, -0.255, z + 0.003), UP, FWD), rect(0.0075, 0.130, 0.003), 0.0004, 'k_void', c=0.0001)
    for x in (xm - 0.0095, xm + 0.0055):
        poly = [(-0.0655, z - pv.z)]
        for k in range(0, 121):                              # toothed detent rim (30 square teeth, 1.1 mm): a clean arc from the seat
            a = math.pi * k / 120; rr = 0.0655 + (0.0011 if (k // 2) % 2 else 0.0)
            zz = rr * math.sin(a)
            if zz > z - pv.z + 0.002:
                poly.append((-rr * math.cos(a), zz))
        poly.append((0.0655, z - pv.z))
        slab(mb, (V((x, pv.y, pv.z)), FWD, UP, RT), poly, 0.004, 'k_steelp', c=0.0004, back='k_steelp')
    rod(mb, (xm - 0.0135, pv.y, pv.z + 0.030), (xm + 0.0135, pv.y, pv.z + 0.030), 0.0075, 'k_steel'); screw(mb, (xm + 0.0135, pv.y, pv.z + 0.030), RT, 0.0045)
    loop = [(xm + 0.030, -0.345, z), (xm + 0.030, -0.345, z + 0.010), (xm + 0.030, -0.375, z + 0.014), (xm - 0.030, -0.375, z + 0.014), (xm - 0.030, -0.345, z + 0.010), (xm - 0.030, -0.345, z)]
    sweep(mb, cr(loop, 5), None, 'k_steel', r=0.0028)
    for x in (xm - 0.032, xm + 0.032):
        for y in (-0.176, -0.334):
            screw(mb, (x, y, z + 0.003), UP, 0.0030)
    decal(mb, (-0.262, -0.260, z), UP, 'hebel', up=RT * -1, k=1.0); decal(mb, (xm + 0.002, -0.390, z), UP, 'zu', up=FWD, k=0.9)
    # ---- rudder trim drum with crank pin and scale window
    c = V((-0.322, -0.452, z)); lathe(mb, c, UP, [(0.036, 0), (0.036, 0.004), (0.0335, 0.005), (0.0335, 0.020), (0.0315, 0.0225), (0.0060, 0.0225), (0.0055, 0.0245), (0, 0.0245)], 'k_black', N=40)
    lathe(mb, c + V((-0.018, -0.016, 0.0225)), UP, [(0.0055, 0), (0.0045, 0.004), (0.0060, 0.014), (0.0050, 0.019), (0, 0.0195)], 'k_gun', N=14)
    f = frame((-0.277, -0.428, z), UP, FWD); slab(mb, f, rect(0.046, 0.040, 0.004), 0.0035, 'k_black'); decal(mb, pt(f, 0, 0, 0.0035), UP, 'trimscale', up=FWD)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        screw(mb, pt(f, u * 0.020, v * 0.017, 0.0035), UP, 0.0024)
    decal(mb, (-0.262, -0.476, z), UP, 'trimm', up=(-0.25, 1, 0), k=0.95)
    # ---- oxygen regulator with hoses
    c = V((-0.316, -0.630, z)); lathe(mb, c, UP, [(0.046, 0), (0.046, 0.005), (0.042, 0.006), (0.042, 0.034), (0.044, 0.036), (0.044, 0.041), (0.034, 0.043), (0.034, 0.062), (0.032, 0.064), (0.030, 0.062), (0, 0.062)], 'k_black', N=44)
    slab(mb, frame(c + V((0, 0, 0.062)), UP, (0.4, 1, 0)), rect(0.012, 0.034, 0.005), 0.012, 'k_gun', c=0.003)
    decal(mb, c + V((0.0426, 0, 0.020)), RT, 'o2plate', k=0.72)
    for y0, yy in ((-0.565, -0.550), (-0.520, -0.470)):
        p = cr([(-0.300 if y0 < -0.54 else -0.288, -0.600 if y0 < -0.54 else -0.578, z + 0.016), (-0.318, y0 + 0.004, z + 0.012), (-0.352, yy, z + 0.030), (-WALL_X + 0.009, yy - 0.002, z + 0.080), (-WALL_X + 0.0095, yy - 0.012, 0.370), (-0.326, yy - 0.016, 0.440), (-min(0.316, hw(yy, 0.52, 0.030)), yy - 0.018, 0.515)], 6)
        sweep(mb, p, None, 'k_rubber', r=0.0068)
        for k in (12, 22):
            t_ = (p[k + 1] - p[k]).normalized(); rod(mb, p[k] - t_ * 0.004, p[k] + t_ * 0.004, 0.0082, 'k_steel')
    sweep(mb, cr([(-0.274, -0.632, z + 0.012), (-0.258, -0.600, z + 0.010), (-0.250, -0.52, z + 0.008), (-0.2535, -0.506, z + 0.0095), (-0.2560, -0.4985, z + 0.0085), (-0.2580, -0.4930, z + 0.0035)], 6), None, 'k_rubber', r=0.0055)
    slab(mb, frame((-0.2585, -0.4915, z), UP, FWD), rect(0.026, 0.020, 0.004), 0.0022, 'k_steelp', c=0.0007)                       # bulkhead union: the hose ends in a screwed elbow
    lathe(mb, (-0.2585, -0.4915, z + 0.0022), UP, [(0.0088, 0), (0.0088, 0.0045), (0.0078, 0.0055), (0.0078, 0.0110), (0.0050, 0.0135), (0, 0.0135)], 'k_steel', N=6)
    rod(mb, (-0.2548, -0.5035, z + 0.0092), (-0.2580, -0.4925, z + 0.0082), 0.0068, 'k_steel')
    for x_ in (-0.2690, -0.2480):
        screw(mb, (x_, -0.4915, z + 0.0022), UP, 0.0014)


def lamp_centre(i, j):
    lp = L.LAMPS
    return V((lp['x0'] + i * lp['dx'], lp['y'] + (0.5 - j) * lp['dy'], lp['z']))


# ------------------------------------------------------------------------------------------------ right side
def right_side(mb):
    # ---- stepped circuit-breaker cabinet
    y0, y1 = -0.076, 0.250
    prof = [(WALL_X - 0.001, TOP_Z), (0.296, TOP_Z), (0.2965, 0.246), (0.3130, 0.318), (0.3110, 0.324), (0.2990, 0.330), (0.2990, 0.336), (0.3130, 0.402), (0.3110, 0.408), (0.3010, 0.414), (0.3010, 0.420), (0.3140, 0.496), (min(hw(y_, 0.496, 0.016) for y_ in (-0.076, 0.0, 0.1, 0.25)), 0.496)]
    q = MB(); rings = [[(x + (0.004 if y in (y0, y1) and x < 0.33 else 0), y, z) for x, z in prof] for y in (y0, y0 + 0.004, y1 - 0.004, y1)]
    q.loft(rings, 'k_grey', cap0='ngon', cap1='ngon'); emit(mb, q)
    top_ = min(hw(y_, 0.496, 0.016) for y_ in (-0.076, 0.25)); ck_ = [(0.2925, TOP_Z), (0.2965, 0.410), (0.3095, 0.4985), (top_, 0.4985), (WALL_X - 0.001, 0.400), (WALL_X - 0.001, TOP_Z)]
    for y_ in (y0 - 0.0002, y1 + 0.0028):                   # end cheeks: one straight folded edge over the stepped rows
        slab(mb, (V((0, y_, 0)), RT, UP, PN), rnd(ck_, [0.0, 0.03, 0.004, 0.0, 0.0, 0.0], 5), 0.0026, 'k_grey', c=0.0008, back='k_grey')
    for zz in (0.262, 0.330, 0.402, 0.470):
        screw(mb, (0.314 + (zz - 0.262) * 0.03, y0 - 0.0028, zz), PN, 0.0024, a=zz * 40)
    for name, za, zb, xa, xb, t0 in (('fuses_b', 0.246, 0.318, 0.2965, 0.3130, 0.26), ('fuses_a', 0.336, 0.402, 0.2990, 0.3130, 0.26)):
        u = V((xb - xa, 0, zb - za)).normalized(); n = V((-(zb - za), 0, xb - xa)).normalized()
        o = V((xa, 0.087, za)); H = (V((xb, 0, zb)) - V((xa, 0, za))).length
        f = (o, FWD * -1, u, n)
        if f[1].cross(f[2]).dot(n) < 0:
            f = (o, FWD, u, n)
        slab(mb, (pt(f, 0, H * t0), f[1], u, n), rect(0.262, 0.0170, 0.002), 0.0022, 'k_black', c=0.0006); decal(mb, pt(f, 0, H * t0, 0.0022), n, name, up=u)
        for k in range(7):
            c = pt(f, -0.112 + 0.037 * k + (0.012 if name == 'fuses_a' else 0.0), H * 0.68)
            lathe(mb, c, n, [(0.0060, 0), (0.0060, 0.0015), (0.0046, 0.0020), (0.0044, 0.012), (0.0036, 0.013), (0.0015, 0.0126), (0, 0.0115)], ['k_steel', 'k_steel', 'k_black', 'k_black', 'k_black', 'k_steel'], N=16)
    for y in (y0 + 0.02, 0.087, y1 - 0.02):
        dome(mb, (0.3075, y, 0.460), (-0.98, 0, 0.17), 0.0026, 0.0012)
    # ---- console top, front to back
    z = TOP_Z
    slab(mb, frame((0.274, 0.196, z), UP, FWD), rect(0.034, 0.036, 0.003), 0.002, 'k_steel'); toggle(mb, (0.274, 0.196, z + 0.002), UP, FWD, L_=0.024, paint='k_black')
    decal(mb, (0.274, 0.223, z), UP, 'auf', up=FWD, k=0.75); decal(mb, (0.274, 0.169, z), UP, 'zu', up=FWD, k=0.75)
    slab(mb, frame((0.272, 0.102, z), UP, FWD), rect(0.030, 0.030, 0.003), 0.002, 'k_steel'); toggle(mb, (0.272, 0.102, z + 0.002), UP, FWD, tilt=-1, L_=0.024, paint='k_black')
    decal(mb, (0.248, 0.110, z), UP, 'auf', up=RT, k=0.75)
    f = frame((0.271, 0.022, z), UP, FWD * -1); slab(mb, (f[0], FWD, -RT, UP), rect(0.098, 0.032, 0.002), 0.004, 'k_steel'); decal(mb, (0.271, 0.022, z + 0.004), UP, 'strip_term', up=-RT)
    for y in (-0.010, 0.012, 0.034, 0.056):
        lathe(mb, (0.279, y, z + 0.004), UP, [(0.0034, 0), (0.0034, 0.002), (0, 0.0026)], 'k_copper', N=10)
    decal(mb, (0.238, 0.010, z), UP, 'm10', up=RT, k=0.9)
    f = frame((0.262, -0.118, z), UP, RT); slab(mb, f, rect(0.054, 0.054, 0.003), 0.004, 'k_bluep'); decal(mb, pt(f, 0, 0, 0.004), UP, 'knopf', up=RT)      # pull-knob box
    lathe(mb, pt(f, 0.006, -0.008, 0.004), UP, [(0.0115, 0), (0.0120, 0.004), (0.0100, 0.012), (0.0070, 0.014), (0, 0.014)], 'k_black', N=24, lobes=(3, 0.10))
    lathe(mb, pt(f, -0.014, 0.016, 0.004), UP, [(0.0060, 0), (0.0060, 0.003), (0.0045, 0.004), (0, 0.004)], ['k_steel', 'k_steel', 'k_black'], N=14)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        screw(mb, pt(f, u * 0.022, v * 0.022, 0.004), UP, 0.0022)
    f = frame((0.326, -0.126, z), UP, RT); slab(mb, f, rect(0.047, 0.047, 0.010), 0.003, 'k_black'); decal(mb, pt(f, 0, 0, 0.003), UP, 'selector', up=RT, k=0.95)       # rotary selector
    lathe(mb, pt(f, 0, 0, 0.003), UP, [(0.0125, 0), (0.0120, 0.006), (0.0105, 0.007)], 'k_black', N=24); slab(mb, (pt(f, 0, 0, 0.009), f[1], f[2], f[3]), rect(0.008, 0.030, 0.003), 0.010, 'k_black', c=0.0025)
    decal(mb, (0.326, -0.160, z), UP, 'm9', up=RT, k=0.9)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        screw(mb, pt(f, u * 0.0195, v * 0.0195, 0.003), UP, 0.0021)
    c = V((0.322, -0.232, z)); lathe(mb, c, UP, [(0.030, 0), (0.030, 0.004), (0.028, 0.0055), (0.020, 0.006)], 'k_black', N=36)            # frequency trimmer (star knob)
    star_knob(mb, c + V((0, 0, 0.006)), UP, 0.0205, 0.016, 'k_black', 7)
    decal(mb, (0.283, -0.232, z), UP, 'frequenz', up=RT, k=0.95); decal(mb, (0.322, -0.271, z), UP, 'm8', up=RT, k=0.9)
    f = frame((0.263, -0.318, z), UP, RT); slab(mb, f, rect(0.104, 0.060, 0.004), 0.004, 'k_black')                                            # homing control box
    decal(mb, pt(f, 0.022, 0, 0.0040), UP, 'freqdial', up=RT)
    lathe(mb, pt(f, 0.022, 0, 0.004), UP, [(0.0190, 0), (0.0190, 0.003), (0.0165, 0.004), (0.0165, 0.014), (0.0150, 0.0155), (0, 0.0155)], ['k_steel', 'k_steel', 'k_black', 'k_black', 'k_black'], N=40)
    slab(mb, (pt(f, 0.022, 0.0075, 0.0155), f[1], f[2], f[3]), rect(0.0022, 0.014), 0.0006, 'k_cream', c=0.0002)
    slab(mb, (pt(f, -0.028, 0.0, 0.004), f[1], f[2], f[3]), rect(0.026, 0.026, 0.002), 0.002, 'k_steel')
    lathe(mb, pt(f, -0.028, 0.0, 0.006), UP, [(0.0085, 0), (0.0085, 0.013), (0.0070, 0.015), (0, 0.015)], 'k_black', N=20); slab(mb, (pt(f, -0.028, 0.004, 0.015), f[1], f[2], f[3]), rect(0.005, 0.024, 0.002), 0.007, 'k_black', c=0.0015)
    decal(mb, pt(f, -0.028, 0.022, 0.004), UP, 'zu', up=RT, k=0.7)
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        screw(mb, pt(f, u * 0.046, v * 0.025, 0.004), UP, 0.0024)
    decal(mb, (0.330, -0.322, z), UP, 'achtung', up=RT, k=1.05)
    for y in (-0.392, -0.448):                                                      # starter pull handles: folded plates on two legs
        zt = z + 0.030
        slab(mb, frame((0.340, y, zt), (-0.45, 0, 0.90), (0.9, 0, 0.45)), rect(0.024, 0.042, 0.002), 0.0022, 'k_black', back='k_black', c=0.0005)
        decal(mb, V((0.340, y, zt)) + V((-0.45, 0, 0.90)).normalized() * 0.0022, (-0.45, 0, 0.90), 'starter', up=(0.9, 0, 0.45), k=1.05)
        slab(mb, frame((0.336, y - 0.010, z + 0.014), (0, -1, 0)), [(-0.012, -0.014), (0.004, -0.014), (0.020, 0.018), (-0.014, 0.010)], 0.002, 'k_black', back='k_black', c=0.0004)
    decal(mb, (0.297, -0.418, z), UP, 'tippen', up=RT, k=0.95); decal(mb, (0.257, -0.420, z), UP, 'drehzahl', up=RT, k=0.95)
    for y, nm in ((-0.392, 'm12'), (-0.448, 'm11')):
        lathe(mb, (0.258, y, z), UP, [(0.0115, 0), (0.0115, 0.006), (0.0090, 0.008), (0.0090, 0.012), (0.0085, 0.020), (0.0070, 0.021), (0, 0.021)], ['k_black', 'k_black', 'k_black', 'k_red', 'k_black', 'k_black'], N=24, lobes=(12, 0.03))
        decal(mb, (0.238, y, z), UP, nm, up=RT, k=0.85)
    for x in (0.288, 0.324):                                                        # oxygen fillers: grey domes with a yellow lead
        lathe(mb, (x, -0.512, z), UP, [(0.0170, 0), (0.0172, 0.007), (0.0140, 0.014), (0.0070, 0.0175), (0.0065, 0.024), (0.0055, 0.026), (0, 0.026)], 'k_lgrey', N=28)
    sweep(mb, cr([(0.288, -0.496, z + 0.006), (0.292, -0.484, z + 0.012), (0.306, -0.480, z + 0.014), (0.320, -0.484, z + 0.012), (0.324, -0.496, z + 0.006)], 5), None, 'k_yellow', r=0.0024)
    # ---- wall: red emergency crank, inspection lamp on a flexible stalk
    p, k = V((WALL_X - 0.001, -0.262, 0.312)), V((0.338, -0.162, 0.408))
    lathe(mb, p, -RT, [(0.017, 0), (0.016, 0.008), (0.010, 0.016), (0.0095, 0.022), (0, 0.023)], 'k_steel', N=20)
    a = V((0.354, -0.262, 0.312)); flat_lever(mb, cr([a, a + (k - a) * 0.45 + V((0.004, 0.006, -0.004)), k + V((0.006, -0.004, -0.004))], 5), 0.018, 0.005, 'k_red', (-1, 0, 0.1))
    lathe(mb, k + V((0.006, 0, 0)), (-1, 0, 0), [(0.0155, 0), (0.0170, 0.003), (0.0170, 0.016), (0.0150, 0.019), (0, 0.0192)], 'k_red', N=26); screw(mb, k + V((-0.0132, 0, 0)), (-1, 0, 0), 0.0042)
    base = V((0.356, -0.288, z)); top = V((0.345, -0.300, 0.300))
    lathe(mb, base, UP, [(0.010, 0), (0.010, 0.006), (0.006, 0.010), (0, 0.010)], 'k_black', N=16)
    sweep(mb, cr([base + V((0, 0, 0.006)), V((0.352, -0.284, 0.262)), V((0.350, -0.290, 0.284)), top], 6), None, 'k_rubber', r=0.0044)
    d = V((-0.05, -0.10, 1.0)).normalized(); lathe(mb, top, d, [(0.0060, -0.004), (0.0115, 0.002), (0.0125, 0.010), (0.0125, 0.050), (0.0150, 0.054), (0.0150, 0.066), (0.0125, 0.068), (0.0100, 0.062), (0, 0.062)], ['k_knurl', 'k_knurl', 'k_knurl', 'k_black', 'k_black', 'k_black', 'k_black', 'k_cream'], N=22)
    # ---- map case on the console side
    n = V((-0.98, 0, 0.17)).normalized()
    f = frame((0.246, 0.140, 0.140), n); slab(mb, f, rect(0.150, 0.135, 0.004), 0.016, 'k_grey', c=0.002)
    slab(mb, (pt(f, 0, 0.060, 0.016), f[1], f[2], f[3]), rect(0.156, 0.022, 0.004), 0.003, 'k_grey', c=0.001)
    for u in (-0.052, 0.052):
        c = pt(f, u, -0.060, 0.018); sweep(mb, cr([c - f[1] * 0.007, c - f[1] * 0.006 - f[2] * 0.012, c + f[1] * 0.006 - f[2] * 0.012, c + f[1] * 0.007], 4), None, 'k_steel', r=0.0014)
    for v in (-0.035, 0.0, 0.030):
        sweep(mb, [pt(f, -0.062, v, 0.016), pt(f, 0.062, v, 0.016)], [(-0.003, 0), (0.003, 0), (0.0018, 0.0018), (-0.0018, 0.0018)], 'k_grey', up=n)
    decal(mb, (0.189 + 0.035 * 0.86 - 0.0021, -0.200, -0.008 + 0.237 * 0.86), (-0.9893, 0, 0.146), 'kompass_l', k=0.9)


def hood_release(mb, x=0.262):
    """red / white hood release lever on the right sill (part of the fixed cockpit)."""
    a = V((x - 0.004, -0.055, 0.505)); b = V((x - 0.014, -0.040, 0.700))
    slab(mb, frame((lip_x(-0.055), -0.055, 0.532), (-1, 0, 0)), rect(0.030, 0.044, 0.004), 0.004, 'k_steel')
    pts = cr([a, V((x - 0.012, -0.058, 0.560)), V((x - 0.017, -0.046, 0.620)), b], 6); n = len(pts)
    sec = lambda i: [(-0.0075 + 0.003 * i / n, -0.0018), (0.0075 - 0.003 * i / n, -0.0018), (0.0075 - 0.003 * i / n, 0.0018), (-0.0075 + 0.003 * i / n, 0.0018)]
    cut = [0, n // 3, n - 4, n]
    for j, m in enumerate(('k_steelp', 'k_red', 'k_cream')):
        i0 = cut[j]; seg = pts[i0:cut[j + 1] + (1 if j < 2 else 0)]
        sweep(mb, seg, lambda i, i0=i0: sec(i + i0), m, up=(-1, 0, 0.05))
    screw(mb, a + V((-0.004, 0, 0.022)), (-1, 0, 0), 0.0042, 'hex', 0.004)


def tub():
    SCREWS.clear(); GLASS.clear()
    mb = MB()
    tub_shell(mb); floor_parts(mb); panel(mb); weapons(mb); wires(mb); coaming(mb); left_side(mb); right_side(mb); hood_release(mb)
    return mb


# ------------------------------------------------------------------------------------------------ seat, stick, throttles, sight
def seat():
    """one formed bucket: cross-sections carried down the back, round the corner and out to the front lip; rolled rim all round."""
    st = L.SEAT; mb = MB(); w = st['w'] / 2
    # centre line (y, z), side height, half-width
    cl = [(-0.818, 0.560, 0.004, 0.128), (-0.814, 0.545, 0.016, 0.146), (-0.806, 0.510, 0.026, 0.154), (-0.786, 0.420, 0.044, 0.158), (-0.764, 0.320, 0.062, 0.161), (-0.742, 0.220, 0.085, 0.163), (-0.722, 0.130, 0.120, 0.164),
          (-0.704, 0.085, 0.140, 0.165), (-0.676, 0.056, 0.150, 0.165), (-0.640, 0.045, 0.142, 0.166), (-0.560, 0.045, 0.116, 0.166), (-0.470, 0.053, 0.094, 0.166), (-0.390, 0.072, 0.070, 0.164), (-0.330, 0.095, 0.045, 0.160), (-0.304, 0.110, 0.022, 0.150), (-0.298, 0.114, 0.004, 0.136)]
    top = [(-0.814, 0.563), (-0.798, 0.549), (-0.782, 0.515), (-0.746, 0.430), (-0.708, 0.340), (-0.668, 0.268), (-0.630, 0.226), (-0.600, 0.206), (-0.572, 0.194), (-0.540, 0.184), (-0.490, 0.172), (-0.440, 0.160),
           (-0.378, 0.148), (-0.324, 0.142), (-0.302, 0.133), (-0.297, 0.119)]           # (y, z) of the side edge at each station
    N = len(cl); T = 0.0045; rows = []; back = []
    rim = {'L': [], 'R': []}
    for i, (y, z, h, hw_) in enumerate(cl):
        a, b = cl[max(i - 1, 0)], cl[min(i + 1, N - 1)]
        n = V((0, top[i][0] - y, top[i][1] - z)); h = n.length; n.normalize()             # into the bucket, toward the side edge
        r = min(0.030, h * 0.8 + 0.004); c = V((0, y, z)); row = []
        for s in (-1, 1):
            pts = [c + RT * (s * (hw_ - r) * f) for f in ((0.0,) if s > 0 else ()) + (0.5, 1.0)]
            pts += [c + RT * s * (hw_ - r + r * math.sin(q)) + n * (r - r * math.cos(q)) for q in (0.5, 1.0, 1.35)]
            pts += [c + RT * s * hw_ + n * max(h, r)]
            row = list(reversed(pts)) if s < 0 else row + pts
        rows.append(row); back.append((c, n))
        rim['L'].append(row[0]); rim['R'].append(row[-1])
    q = MB(); ids = [[q.add_v(p) for p in r] for r in rows]; M = len(rows[0])
    outs = []
    for r, (c, n) in zip(rows, back):                       # outer skin 4.5 mm outside
        o = []
        for j, p in enumerate(r):
            a, b = r[max(j - 1, 0)], r[min(j + 1, M - 1)]; e = (b - a).normalized(); t = n.cross(RT); m = e.cross(t).normalized()
            if m.dot(c + n * 0.10 - p) > 0:
                m = -m
            o.append(q.add_v(p + m * T))
        outs.append(o)
    for i in range(N - 1):
        for j in range(M - 1):
            q.face((ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]), 'k_grey'); q.face((outs[i][j], outs[i][j + 1], outs[i + 1][j + 1], outs[i + 1][j]), 'k_grey')
        for j in (0, M - 1):
            f = (ids[i][j], outs[i][j], outs[i + 1][j], ids[i + 1][j]); q.face(f if j == 0 else tuple(reversed(f)), 'k_grey')
    for i in (0, N - 1):
        for j in range(M - 1):
            f = (ids[i][j], ids[i][j + 1], outs[i][j + 1], outs[i][j]); q.face(f if i == 0 else tuple(reversed(f)), 'k_grey')
    emit(mb, q)
    loop = rim['L'] + rows[-1][1:-1] + list(reversed(rim['R'])) + list(reversed(rows[0][1:-1]))      # rolled rim
    loop = loop + [loop[0], loop[1]]
    sweep(mb, loop, None, 'k_grey', r=0.0058)
    for x in (-0.085, 0.0, 0.085):                          # pressed stiffening beads of the pan
        sweep(mb, [(x, y, z + 0.0002) for y, z in ((-0.600, 0.045), (-0.560, 0.045), (-0.500, 0.0502), (-0.440, 0.0610), (-0.385, 0.0735))], [(-0.0075, -0.001), (0.0075, -0.001), (0.0050, 0.0026), (0.0, 0.0036), (-0.0050, 0.0026)], 'k_grey')
    for i in range(3, 13):                                  # rivets below the rolled rim
        for s in (-1, 1):
            a_ = rows[i][1 if s < 0 else -2].lerp(rows[i][0 if s < 0 else -1], 0.72); dome(mb, a_ - RT * s * 0.0004, (-s, 0, 0.10), 0.0024, 0.0013)
    for s, ln in ((-1, 0.62), (1, 0.80)):                   # lap belt halves lying in the bucket
        P_ = cr([(s * 0.1610, -0.655, 0.150), (s * 0.1560, -0.640, 0.085), (s * 0.1340, -0.615, 0.0530), (s * 0.095, -0.575, 0.0500), (s * 0.050, -0.535, 0.0520)], 5)
        sweep(mb, P_, [(-0.0190, 0), (0.0190, 0), (0.0190, 0.0022), (-0.0190, 0.0022)], 'k_web', up=(-s * 0.7, 0, 1))
        c_ = P_[-1] + V((0, 0, 0.0015)); d_ = (P_[-1] - P_[-3]).normalized(); f_ = frame(c_ + d_ * 0.012, (0, 0, 1), d_)
        holed(mb, f_, rect(0.050, 0.040, 0.005, 3), [rect(0.040, 0.010, 0.002, 2)], 0.0035, 'k_steel', c=0.0010, back='k_steel')
        if s > 0:
            lathe(mb, pt(f_, 0, 0.010, 0.0035), UP, [(0.0120, 0), (0.0120, 0.004), (0.0095, 0.006), (0, 0.006)], 'k_steelp', N=20)
    # head armour plate with the leather pad
    f = frame((0, -0.836, 0.700), PN); hw_, h0, h1 = 0.152, -0.150, 0.148
    slab(mb, (V((0, -0.846, 0.700)), -RT, UP, FWD), rnd([(-hw_, h0), (hw_, h0), (hw_, h1), (-hw_, h1)], [0.012, 0.012, 0.045, 0.045], 6), 0.010, 'k_grey', c=0.002, back='k_grey')
    pad = rnd([(-0.134, -0.118), (0.134, -0.118), (0.134, 0.128), (-0.134, 0.128)], [0.02, 0.02, 0.035, 0.035], 6); q = MB(); fr = (V((0, -0.836, 0.700)), -RT, UP, FWD)
    q.loft([[pt(fr, x, y, h) for x, y in inset(pad, d)] for d, h in ((0.0, 0.0), (0.0, 0.010), (0.003, 0.019), (0.009, 0.025), (0.017, 0.0275))], 'k_leather', cap0='ngon', cap1='ngon'); emit(mb, q)
    for x in (-0.1425, 0.1425):
        for z in (0.565, 0.700, 0.800):
            screw(mb, (x, -0.836, z), FWD, 0.0036, 'hex', 0.003)
    for s in (-1, 1):                                       # carrier: two tubes from the floor rails to the armour plate
        sweep(mb, cr([(s * 0.098, -0.62, FLOOR + 0.011), (s * 0.110, -0.72, 0.030), (s * 0.118, -0.822, 0.20), (s * 0.118, -0.852, 0.50), (s * 0.118, -0.854, 0.60)], 5), None, 'k_grey', r=0.010)
        rod(mb, (s * 0.098, -0.42, FLOOR), (s * 0.098, -0.42, 0.058), 0.010, 'k_grey')
        rod(mb, (s * 0.098, -0.62, FLOOR), (s * 0.098, -0.62, 0.044), 0.010, 'k_grey')
    return mb


BALL = 0.0520                            # radius of the gaiter's ball round the stick pivot (turning it changes nothing at the fixed collar)


def stick_base():
    p = V(L.STICK['pivot']); mb = MB()
    zb = FLOOR + 0.004; rc, zc = BALL * math.sin(math.radians(62)) + 0.0016, p.z + BALL * math.cos(math.radians(62)) - zb          # collar: 1.6 mm outside the ball
    prof = [(0.0625, 0.0), (0.0625, 0.0045), (0.0610, 0.0055)]                    # clamp ring, then three fixed leather folds up to the collar
    for k in range(3):
        f = k / 3; h = 0.0055 + (zc - 0.0055) * f; dh = (zc - 0.0055) / 3; r = 0.0590 * (1 - f) + (rc + 0.0030) * f; ba = lambda w_: math.sqrt(max(0.0, BALL ** 2 - (zb + w_ - p.z) ** 2)) + 0.0016      # never inside the ball
        prof += [(max(r_, ba(w_)), w_) for r_, w_ in ((r - 0.0022, h + dh * 0.05), (r + 0.0016, h + dh * 0.45), (r + 0.0004, h + dh * 0.90))]
    prof += [(rc + 0.0022, zc + 0.0012), (rc, zc + 0.0008), (rc + 0.0006, zc - 0.0012)]
    turned(mb, (p.x, p.y, zb), UP, prof, ['k_steelp'] * 2 + ['k_leathb'] * (len(prof) - 3), N=36)
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3; screw(mb, (p.x + 0.0660 * math.cos(a), p.y + 0.0660 * math.sin(a), FLOOR + 0.008), UP, 0.0026)
    return mb


def stick():
    p = V(L.STICK['pivot']); top = p + V((0, L.STICK['rake'], L.STICK['length'])); mb = MB(); H = L.STICK['length']
    P = lambda f, dy=0.0: V((0, p.y + dy, p.z + H * f))
    # leather gaiter: the lower part is a ball round the pivot inside the fixed collar, the folds above it lean with the column (full travel 20 deg on the diagonals)
    th = [math.radians(100 - 58 * k / 9) for k in range(10)]; prof = [(BALL * math.sin(t_), BALL * math.cos(t_)) for t_ in th]; r0, h0 = prof[-1]
    for k in range(6):
        f = k / 6; f1 = (k + 1) / 6; r = r0 * (1 - f) + 0.0165 * f; h = h0 + (0.104 - h0) * f; dh = (0.104 - h0) / 6; prof += [(r + 0.0004, h + dh * 0.12), (r + 0.0017, h + dh * 0.55), (r - 0.0014, h + dh * 0.98)]
    prof += [(0.0168, 0.1045), (0.0172, 0.1095), (0.0140, 0.1115), (0.0100, 0.1118)]
    turned(mb, p, UP, prof, ['k_leathb'] * (len(prof) - 4) + ['k_leathb', 'k_steelp', 'k_steelp'], N=32)
    tube = cr([P(0.0), P(0.25), P(0.42, -0.010), P(0.56, -0.006), P(0.64)], 6)
    sweep(mb, tube, None, 'k_gun', r=[0.0125 - 0.0025 * i / len(tube) for i in range(len(tube))])
    lathe(mb, P(0.575, -0.004), UP, [(0.0135, 0), (0.0165, 0.003), (0.0165, 0.052), (0.0135, 0.055), (0.0125, 0.055)], 'k_black', N=20)        # clamp collar with the plate
    decal(mb, V((0, p.y - 0.004 - 0.0166, p.z + H * 0.575 + 0.028)), PN, 'stickplate', k=0.95)
    for s in (-1, 1):
        lathe(mb, V((s * 0.0155, p.y - 0.004, p.z + H * 0.575 + 0.028)), (s, 0, 0), [(0.0052, 0), (0.0052, 0.005), (0.0036, 0.006), (0, 0.006)], 'k_steel', N=12)
    zb = 0.690; N = 24; q = MB(); rings = []                                      # grip: oval, waisted, leaning 8 deg forward at the head
    for f, rx, ry, dy in ((0.0, 0.0150, 0.0160, 0.0), (0.02, 0.0172, 0.0182, 0.0), (0.12, 0.0166, 0.0178, 0.0), (0.45, 0.0158, 0.0180, 0.002), (0.75, 0.0165, 0.0192, 0.006), (0.82, 0.0168, 0.0200, 0.008)):
        c = P(zb + (1 - zb) * f, dy); rings.append([c + V((rx * math.cos(2 * math.pi * k / N), ry * math.sin(2 * math.pi * k / N), 0)) for k in range(N)])
    q.loft(rings, 'k_knurl', cap0='ngon', cap1='ngon'); emit(mb, q)
    q = MB(); rings = []
    for f, rx, ry, dy in ((0.82, 0.0160, 0.0195, 0.008), (0.83, 0.0178, 0.0230, 0.010), (0.90, 0.0180, 0.0260, 0.014), (0.97, 0.0170, 0.0250, 0.018), (1.0, 0.0130, 0.0200, 0.020)):
        c = P(zb + (1 - zb) * f, dy); rings.append([c + V((rx * math.cos(2 * math.pi * k / N), ry * math.sin(2 * math.pi * k / N), 0)) for k in range(N)])
    q.loft(rings, 'k_black', cap0='ngon', cap1='ngon'); emit(mb, q)
    c = P(0.955, 0.040); sweep(mb, cr([c + V((0, 0, 0.010)), c + V((0, 0.014, 0.002)), c + V((0, 0.016, -0.022)), c + V((0, 0.006, -0.040))], 5), [(-0.0065, -0.0018), (0.0065, -0.0018), (0.0065, 0.0018), (-0.0065, 0.0018)], 'k_steelp', up=(0, 1, 0.2))   # trigger flap
    lathe(mb, P(0.93, 0.028) - V((0.0130, 0, 0)), RT, [(0.004, 0), (0.0055, 0.001), (0.0055, 0.025), (0.004, 0.026)], 'k_steel', N=12)
    lathe(mb, P(1.0, 0.012) - V((0, 0, 0.001)), (0, -0.25, 1), [(0.0088, 0), (0.0088, 0.004), (0.0065, 0.005), (0.0062, 0.0085), (0, 0.0095)], ['k_steel', 'k_steel', 'k_red', 'k_red'], N=18)
    lathe(mb, P(0.93, -0.0085), PN, [(0.0062, 0), (0.0062, 0.003), (0.0046, 0.004), (0.0044, 0.007), (0, 0.0078)], ['k_steel', 'k_steel', 'k_black', 'k_black'], N=16)
    return mb


def throttles():
    """two flat levers with big blue / yellow barrel knobs; idle pose, origin on the shaft (Cockpit.Throttle turns the object)."""
    t = L.THROT; mb = MB(); a = math.radians(t['rest_deg']); d = V((0, math.sin(a), math.cos(a))); e = V((0, math.cos(a), -math.sin(a)))
    xm = (t['x'][0] + t['x'][1]) / 2; pv = V((0, t['pivot_y'], t['pivot_z']))
    rod(mb, (t['x'][0] - 0.004, pv.y, pv.z), (t['x'][1] + 0.004, pv.y, pv.z), 0.0070, 'k_steel')
    Lh = t['length']
    for x, s in zip(t['x'], (-1, 1)):
        b = pv + RT * x
        pts = [b, b + d * 0.016] + cr([b + d * 0.0335, b + d * 0.055 + e * 0.004, b + d * 0.100 - e * 0.004, b + d * (Lh - 0.004)], 5)
        n = len(pts); sweep(mb, pts, lambda i: [(-(0.0085 - 0.0030 * i / n), -0.0021), ((0.0085 - 0.0030 * i / n), -0.0021), ((0.0085 - 0.0030 * i / n), 0.0021), (-(0.0085 - 0.0030 * i / n), 0.0021)], 'k_steelp', up=RT)
        r = t['knob_r']; hw_ = 0.0172; c = b + d * Lh
        prof = [(0.0060, -hw_ - 0.004), (0.0060, -hw_), (r * 0.78, -hw_), (r * 0.93, -hw_ + 0.003), (r, -hw_ + 0.0085), (r + 0.0006, -0.0040), (r + 0.0006, 0.0040), (r, hw_ - 0.0085), (r * 0.93, hw_ - 0.003), (r * 0.78, hw_), (0.0060, hw_), (0.0055, hw_ + 0.0022), (0, hw_ + 0.0022)]
        lathe(mb, c, RT, prof, ['k_steel', 'k_blue', 'k_blue', 'k_blue', 'k_blue', 'k_yellow', 'k_blue', 'k_blue', 'k_blue', 'k_blue', 'k_steel', 'k_steel'], N=32)
    return mb


def throttle_pivot():
    t = L.THROT
    return V(((t['x'][0] + t['x'][1]) / 2, t['pivot_y'], t['pivot_z']))


def revi():
    """Revi 16B: 58 x 105 x 75 mm body on a small foot, brown pad, side arms carrying the combiner glass."""
    rv = L.REVI; mb = MB(); x = rv['x']; y0, y1, z0, z1 = 0.112, 0.222, 0.688, 0.7655
    q = MB(); poly = rnd([(-0.029, z0), (0.029, z0), (0.029, z1), (-0.029, z1)], 0.0045, 4); fr = lambda y: (V((x, y, 0)), RT, UP, PN)
    q.loft([[pt(fr(y), a, b) for a, b in inset(poly, d)] for y, d in ((y1, 0.002), (y1 - 0.002, 0.0), (y0 + 0.002, 0.0), (y0, 0.002))], 'k_gun', cap0='ngon', cap1='ngon'); emit(mb, q)
    sec = [(-0.0008, -0.0004), (0.0008, -0.0004), (0.0008, 0.0006), (-0.0008, 0.0006)]
    sweep(mb, [(x + 0.012, y0, z0 + 0.002), (x + 0.012, y0, z1 - 0.003)], [(-0.0008, 0), (0.0008, 0), (0.0008, 0.0008), (-0.0008, 0.0008)], 'k_black', up=PN)        # cover joint
    for u, v in ((-0.024, z1 - 0.007), (0.024, z1 - 0.007), (-0.024, z0 + 0.007), (0.024, z0 + 0.007)):
        screw(mb, (x + u, y0, v), PN, 0.0020)
    zc = coaming_z(x, 0.30)
    block(mb, (x - 0.020, 0.150, z0 - 0.012), (x + 0.020, 0.290, z0 + 0.002), 'k_black', 0.002); block(mb, (x - 0.026, 0.245, zc - 0.004), (x + 0.026, 0.330, z0 - 0.010), 'k_black', 0.002, dele='z-')
    for u in (-0.018, 0.018):
        screw(mb, (x + u, 0.320, z0 - 0.010), UP, 0.0034, 'hex', 0.003)
    # glass seat: brown pad, lens rim, side arms up to the glass edges
    slab(mb, (V((x, 0.140, z1)), RT, FWD, UP), rect(0.044, 0.030, 0.008), 0.0055, 'k_leather', c=0.002)
    lathe(mb, (x, 0.186, z1 - 0.001), UP, [(0.0215, 0), (0.0215, 0.0035), (0.0190, 0.0045), (0.0180, 0.0030), (0, 0.0030)], ['k_black', 'k_black', 'k_black', 'k_lens'], N=30)
    gh = rv['glass_half'] + 0.0025
    for s in (-1, 1):
        a = V((x + s * 0.0300, 0.196, z1 - 0.022)); lo = V((x + s * gh, rv['glass_y'][1], rv['glass_z'][0] - 0.001)); hi = V((x + s * gh, rv['glass_y'][0], rv['glass_z'][1] - 0.012))
        lathe(mb, V((x + s * 0.0285, 0.196, z1 - 0.022)), (s, 0, 0), [(0.0085, 0), (0.0085, 0.004), (0.0060, 0.0055), (0, 0.0055)], 'k_steel', N=16)
        flat_lever(mb, [a + V((s * 0.003, 0, 0)), V((x + s * (gh + 0.001), 0.206, z1 - 0.002)), lo, lo.lerp(hi, 0.55), hi], 0.0085, 0.0032, 'k_black', (s, 0, 0))
        screw(mb, V((x + s * (gh + 0.0016), *(lo.lerp(hi, 0.30)).yz)), (s, 0, 0), 0.0022)
    lathe(mb, (x, y1, 0.722), FWD, [(0.0200, 0), (0.0200, 0.018), (0.0170, 0.022), (0, 0.022)], 'k_gun', N=26)                                   # lamp housing
    lathe(mb, (x + 0.0285, 0.150, 0.712), RT, [(0.0085, 0), (0.0085, 0.010), (0.0070, 0.012), (0, 0.012)], 'k_black', N=20, lobes=(10, 0.05))      # dimmer
    sweep(mb, cr([(x - 0.012, y1 + 0.018, 0.716), (x - 0.020, y1 + 0.050, 0.704), (x - 0.050, y1 + 0.080, 0.676), (x - 0.060, y1 + 0.110, 0.655)], 5), None, 'k_rubber', r=0.0038)
    return mb


def revi_glass():
    """combiner plate between the arms, upper corners cut."""
    import me262_cockpit as CK
    p = CK.revi_glass_pts(); n = (p[1] - p[0]).cross(p[3] - p[0]).normalized(); n = -n if n.y > 0 else n; mb = MB()
    cut = 0.009; ex = (p[1] - p[0]).normalized(); ey = (p[3] - p[0]).normalized()
    CK.prism(mb, [p[0], p[1], p[2] - ey * cut, p[2] - ex * cut, p[3] + ex * cut, p[3] - ey * cut], n, 0.003, 'revi_glass')
    return mb


# ------------------------------------------------------------------------------------------------ cockpit-view canopy (cockpit layer only)
HOOP = dict(front=(-0.055, 0.082), rear=(-0.700, -0.800))          # (base y, crown y): the front frame leans forward onto the armoured pane, the rear one aft
FOOT_Y0 = 0.112                                                    # the foot rail climbs from here to the nose
FRONT_ARCH = [(0.309, 0.620), (0.296, 0.650), (0.283, 0.680), (0.258, 0.740), (0.234, 0.800), (0.209, 0.860), (0.184, 0.920), (0.171, 0.955),
              (0.156, 0.980), (0.134, 0.996), (0.105, 1.005), (0.055, 1.009), (0.0, 1.010)]     # flat-topped front frame (|x|, z), corners as measured


def arch(yb, yc, inset_=0.0):
    """right base .. crown .. left base on the canopy skin along a raked plane."""
    import me262_fuselage as FU
    out = []; n = len(FU.canopy_section(yb))
    if yc > yb:                                             # front frame
        half = [V((x, yb + (yc - yb) * (z - 0.585) / 0.425, z)) for x, z in FRONT_ARCH]; half.insert(0, V((hw(yb, 0.586, 0.0), yb, 0.586)))
        return [p for p in cr(half + [V((-p.x, p.y, p.z)) for p in reversed(half[:-1])], 4)]
    for i in range(n):
        y = yb
        for _ in range(8):
            s = FU.canopy_section(y); zb, zt = s[0][2], max(p[2] for p in s); y = yb + (yc - yb) * max(0.0, min(1.0, (s[i][2] - zb) / (zt - zb)))
        x, _y, z = s[i]
        out.append(V((x, y, z)))
    # rounded shoulders: resample a smooth curve through the section
    return [p for p in cr(out, 3) if p.z > 0.585]


def hoop(mb, yb, yc, sec, m='k_grey'):
    P = arch(yb, yc); cen = V((0, 0, 0.60))
    sweep(mb, P, sec, m, up=lambda i: (V((0, P[i].y, 0.60)) - P[i]))
    return P


def rail_pt(y, z, m):
    return hw(y, z, m)


def band(mb, side, ys, zlo, prof, m='k_grey'):
    """rail along the glass foot: prof = [(dz above zlo, inset from the glass)]."""
    rings = []
    for y in ys:
        z0 = zlo(y); rings.append([(side * hw(y, z0 + dz, max(0.002, d)), y, z0 + dz) for dz, d in (prof(y) if callable(prof) else prof)])
    q = MB(); q.loft(rings, m, cap0='ngon', cap1='ngon'); emit(mb, q)


def glass_sheet(mb, rows):
    q = MB(); ids = [[q.add_v(p) for p in r] for r in rows]
    for a, b in zip(ids, ids[1:]):
        for j in range(len(a) - 1):
            q.face((a[j], a[j + 1], b[j + 1], b[j]), 'glass')
    mb.extend(q)


RAIL = [(0.092, 0.004), (0.092, 0.013), (0.089, 0.016), (0.048, 0.017), (0.046, 0.026), (0.042, 0.029), (0.004, 0.030), (0.0, 0.026), (0.0, 0.004)]


def ck_hood():
    """hood as seen from the seat: raked front and rear frames, roof strip, two-step side rails with hexagon bolts, grab handle."""
    mb = MB(); f0, f1 = HOOP['front']; r0, r1 = HOOP['rear']
    sec = [(-0.018, 0.0), (-0.018, 0.014), (-0.015, 0.017), (0.004, 0.018), (0.006, 0.027), (0.009, 0.030), (0.016, 0.030), (0.019, 0.027), (0.019, 0.0)]
    sf = [(-0.015, 0.0), (-0.015, 0.012), (-0.012, 0.015), (0.002, 0.016), (0.004, 0.022), (0.007, 0.025), (0.013, 0.025), (0.015, 0.022), (0.015, 0.0)]      # slim front frame
    A = hoop(mb, f0 - 0.0145, f1 - 0.0145, sf); B = hoop(mb, r0 + 0.022, r1 + 0.022, [(-a, b) for a, b in reversed(sec)])
    ys = [f0 - 0.0005 + (r0 + 0.0025 - f0 + 0.0005) * k / 12 for k in range(13)]          # the rail runs under both frame feet
    rail = lambda y: [(dz - (0.012 * max(0.0, 1 - (f0 - y) / 0.16) if dz > 0.06 else 0.0), d) for dz, d in RAIL]      # comes down to the foot rail's height at the frame
    for s in (-1, 1):
        band(mb, s, ys, lambda y: 0.572, rail)
        y = f0 - 0.070
        while y > r0 + 0.05:
            x = hw(y, 0.594, 0.030); screw(mb, (s * x, y, 0.594), (-s, 0, 0.10), 0.0040, 'hex', 0.0045); y -= 0.063
        y = f0 - 0.095
        while y > r0 + 0.05:
            x = hw(y, 0.640, 0.0168); screw(mb, (s * x, y, 0.640), (-s, 0, 0.35), 0.0036, h=0.0010, a=y * 20); y -= 0.097
    import me262_fuselage as FU
    crown = lambda y: max(p[2] for p in FU.canopy_section(y))
    ys = [f1 - 0.0205 + (r1 + 0.030 - f1 + 0.0205) * k / 9 for k in range(10)]            # butts into the front frame (it stopped 16 mm short)
    sweep(mb, [(0, y, min(crown(y), 1.012 + max(0.0, 0.066 - y) * 0.5) - 0.002) for y in ys], [(-0.018, 0), (-0.018, 0.006), (-0.010, 0.007), (-0.0085, 0.017), (0.0085, 0.017), (0.010, 0.007), (0.018, 0.006), (0.018, 0)], 'k_grey', up=(0, 0, -1))
    ya = -0.085; zc = crown(ya) - 0.018
    sweep(mb, cr([(0, ya, zc + 0.004), (0, ya - 0.010, zc - 0.028), (0, ya - 0.045, zc - 0.036), (0, ya - 0.130, zc - 0.036), (0, ya - 0.165, zc - 0.028), (0, ya - 0.175, zc + 0.004)], 5), None, 'k_leathb', r=0.0065)
    n = 24; rows = []
    for k in range(9):
        t = k / 8; P0 = _even(A, n); P1 = _even(B, n); rows.append([P0[i].lerp(P1[i], t) for i in range(n + 1)])
    for k, r in enumerate(rows):                            # the glass leaves the flat-topped front frame and follows the skin section from there aft
        for i, p in enumerate(r):
            r[i] = p.lerp(_on_skin(p), min(1.0, k / 2))
    glass_sheet(mb, rows)
    return mb


def _even(P, n):
    L_ = [0.0]
    for a, b in zip(P, P[1:]):
        L_.append(L_[-1] + (b - a).length)
    out = []
    for k in range(n + 1):
        t = L_[-1] * k / n; i = max(0, min(len(P) - 2, next((j for j in range(len(P) - 1) if L_[j + 1] >= t - 1e-9), len(P) - 2)))
        out.append(P[i].lerp(P[i + 1], (t - L_[i]) / max(1e-9, L_[i + 1] - L_[i])))
    return out


def _on_skin(p, foot=False):
    """push a point along its ray from (0, y, 0.6) to the canopy skin; foot: a point below the narrowing canopy goes to the canopy's base line."""
    import me262_fuselage as FU
    s = FU.canopy_section(p.y); d = V((p.x, 0, p.z - 0.60)); best = None
    for a, b in zip(s, s[1:]):
        ax, az, bx, bz = a[0], a[2] - 0.60, b[0], b[2] - 0.60; den = d.x * (bz - az) - d.z * (bx - ax)
        if abs(den) < 1e-12:
            continue
        t = (ax * (bz - az) - az * (bx - ax)) / den; u = (ax * d.z - az * d.x) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6:
            best = t if best is None else max(best, t)
    if best is None and foot:
        e = max(s, key=lambda c: c[0] * (1 if p.x > 0 else -1)); return V((e[0], p.y, e[2]))
    return V((d.x * best, p.y, 0.60 + d.z * best)) if best else p


# armoured windscreen: outer frame plane through these two edges (|x|, y, z)
# set so that the pane clears the nose crown below and its top edge stands directly under the front hood frame (no opaque web between them)
WS = dict(lo=(0.158, 0.511, 0.711), hi=(0.146, 0.104, 0.994), depth=0.062, border=0.026)


def ws_frame():
    a, b = V((0, *WS['lo'][1:])), V((0, *WS['hi'][1:])); up = (b - a).normalized(); n = V((0, -up.z, up.y)); n = n if n.y < 0 and n.z < 0 else -n
    return ((a + b) / 2, RT, up, n), (b - a).length


def deck_z(x, y):
    """height of the sheet a pilot sees behind the seat at (x, y): the sill ledge, further aft the rear deck."""
    import me262_fuselage as FU
    z = FU.upper_z(FU.body_row(y), x) + 0.006 if y < -0.80 else 0.0
    return max(z, LEDGE_Z + (0.0042 if y < -0.86 else 0.0008))


def aft_corner(mb, r0):
    """game round 2: rolled corner coaming on both sides, one pressed sheet from the sill / rear deck up under the foot of the rear glazing, from the fixed
    hoop to the aft end. It replaces the flat gusset, which left a light triangle, a dark notch and the body skin open to a head leaning out (the stock
    look-back moves the eye 0.2 m to the side)."""
    ys = [-0.700, -0.720, -0.745, -0.770, -0.793, -0.806, -0.818, -0.829, -0.839, -0.848, -0.856, -0.875, -0.900, -0.930, -0.960, -0.995, -1.03, -1.07, -1.12, -1.18, -1.24, -1.30, -1.36]
    zf = lambda y: 0.572 + max(0.0, -0.74 - y) * 0.16
    for s in (-1, 1):
        q = MB(); rows = []; riv = []
        for y in ys:
            zb = zf(y) + 0.020; xb = hw(y, zb, 0.0105); w = 0.046; xa = xb - w; za = deck_z(xa, y)
            dy = max(0.0, -0.793 - y); lim = lip_x(max(y, -0.793)) - 0.075 + math.sqrt(max(0.0, 0.075 ** 2 - dy * dy)) + LIP_R - 0.003      # beside the opening the flange follows its rounded corner (sill(): R 75 mm), clear of the rolled edge
            xi = max(xa - 0.013, lim); xa = max(xa, xi + 0.009); fl = xa - xi; za = deck_z(xa, y); zi = deck_z(xi, y); P = [(xi - 0.0015, zi - 0.0060), (xi, zi + 0.0010), (xa, za + 0.0014)]          # flange lying on the deck, edge turned down into it
            C_ = (xb - 0.0035, za + 0.0014)
            for k in range(1, 7):
                t = k / 6; P.append(((1 - t) ** 2 * xa + 2 * t * (1 - t) * C_[0] + t * t * xb, (1 - t) ** 2 * (za + 0.0014) + 2 * t * (1 - t) * C_[1] + t * t * max(zb, za + 0.004)))
            if y > -0.71:                                    # front end pressed flat on the ledge under the hoop
                P = [(x, min(z, LEDGE_Z + 0.0012)) for x, z in P]
            rows.append([q.add_v((s * x, y, z)) for x, z in P]); riv.append((V((s * (xa - fl * 0.5), y, (zi + za) / 2 + 0.0012))))
        for a, b in zip(rows, rows[1:]):
            for j in range(len(a) - 1):
                q.face((a[j], a[j + 1], b[j + 1], b[j]), 'k_grey')
        fp = [V(q.v[i]) for i in q.f[2]]
        if (fp[1] - fp[0]).cross(fp[2] - fp[0]).z < 0:
            q.f = [tuple(reversed(v)) for v in q.f]
        both(q); mb.extend(q)
        for p in _even(riv[1:], 17)[1:-1]:
            dome(mb, p, UP, 0.0021, 0.0011)


def ck_fixed():
    """fixed part: heavy armoured-glass frame with laminated edge, side window frames, foot rails, the frame against the hood, rear hoop."""
    mb = MB(); fr, H = ws_frame(); wl, wh, dp, bd = WS['lo'][0], WS['hi'][0], WS['depth'], WS['border']
    outer = rnd([(-wl, -H / 2), (wl, -H / 2), (wh, H / 2), (-wh, H / 2)], 0.016, 5); hole = rnd([(-wl + bd, -H / 2 + bd * 1.3), (wl - bd, -H / 2 + bd * 1.3), (wh - bd, H / 2 - bd * 1.0), (-wh + bd, H / 2 - bd * 1.0)], 0.022, 5)
    q = MB(); N = len(outer)
    R = [[pt(fr, x, y, h) for x, y in p] for p, h in ((outer, 0.0), (outer, dp - 0.004), (inset(outer, 0.004), dp), (inset(hole, -0.004), dp), (hole, dp - 0.004), (hole, 0.0))]
    ids = q.loft(R, 'k_grey', wrap=True)
    for i, f in enumerate(q.f):
        if 4 * N <= i < 5 * N:
            q.m[i] = 'k_lam'
        elif i >= 5 * N:
            q.m[i] = 'k_black'
    emit(mb, q)
    q = MB(); gl = inset(hole, -0.003); facing(mb, [pt(fr, x, y, 0.004) for x, y in gl], -fr[3], 'glass')
    for u, v in ((-0.05, H / 2 - bd * 0.50), (0.05, H / 2 - bd * 0.50)):
        screw(mb, pt(fr, u, v, dp), fr[3], 0.0030)
    f0, f1 = HOOP['front']
    sec = [(-0.022, 0.0), (-0.022, 0.027), (-0.019, 0.031), (-0.008, 0.032), (-0.005, 0.022), (0.018, 0.019), (0.022, 0.015), (0.022, 0.0)]
    sf = [(-0.015, 0.0), (-0.015, 0.020), (-0.012, 0.023), (-0.004, 0.024), (-0.002, 0.017), (0.012, 0.015), (0.015, 0.012), (0.015, 0.0)]
    A = hoop(mb, f0 + 0.0150, f1 + 0.0150, [(-a, b) for a, b in reversed(sf)]); r0, r1 = HOOP['rear']; C = hoop(mb, r0 - 0.020, r1 - 0.020, sec)
    ys = [f0 + 0.0005 + (0.560 - f0 - 0.0005) * k / 14 for k in range(15)]; zlo = lambda y: 0.572 + max(0.0, y - FOOT_Y0) * 0.165
    def foot(y):
        k = max(0.0, min(1.0, (0.135 - y) / 0.19)); h = 0.056 + 0.024 * k
        return [(h, 0.003), (h, 0.013 + 0.001 * k), (h - 0.006 + 0.003 * k, 0.020 - 0.003 * k), (0.047, 0.0205), (0.043, 0.0215 + 0.0055 * k), (0.004, 0.024 + 0.006 * k), (0.0, 0.021 + 0.005 * k), (0.0, 0.003)]
    apex = V((wh + 0.004, WS['hi'][1] + 0.010, WS['hi'][2] - 0.012)); lowf = V((wl + 0.010, WS['lo'][1] + 0.004, WS['lo'][2] + 0.012))
    for s in (-1, 1):
        band(mb, s, ys, zlo, foot)
        for y in (0.010, 0.068, 0.127, 0.185, 0.250, 0.315, 0.380, 0.445, 0.505):
            z = zlo(y) + 0.026; screw(mb, (s * hw(y, z, 0.0225), y, z), (-s, 0, 0.12), 0.0040, 'hex', 0.0045)
        # side window: triangular pane frame between the armour frame, the hood frame and the foot rail
        yb = f0 + 0.050; T = [V((s * hw(yb, 0.625, 0.006), yb, 0.625)), V((s * hw(lowf.y, lowf.z - 0.004, 0.004), lowf.y, lowf.z - 0.004)), V((s * apex.x, apex.y, apex.z))]
        gap = [p for p in A if p.x * s > 0 and p.z < WS['hi'][2] - 0.045]; gap.sort(key=lambda p: p.z); gap = _even(gap, 10)      # pane between the hood hoop and the pane frame's aft member
        q = MB(); ga = [q.add_v(p + (V((0, p.y, 0.6)) - p).normalized() * 0.010) for p in gap]; gb = [q.add_v(T[0].lerp(T[2], k / 10) + (V((0, -0.1, 0.72)) - T[0]).normalized() * 0.006) for k in range(11)]
        for k in range(10):
            q.face((ga[k], ga[k + 1], gb[k + 1], gb[k]), 'glass')
        mb.extend(q)
        c = sum(T, V()) / 3; n = (T[1] - T[0]).cross(T[2] - T[0]).normalized(); n = n if n.dot(V((0, -0.1, 0.72)) - c) > 0 else -n
        f = frame(c, n); loc = [((p - c).dot(f[1]), (p - c).dot(f[2])) for p in T]
        ar = sum(loc[i - 1][0] * loc[i][1] - loc[i][0] * loc[i - 1][1] for i in range(3))
        loc = loc if ar > 0 else list(reversed(loc)); o = rnd(loc, 0.004, 5); hl = rnd(inset(loc, 0.027), 0.020, 5)
        q = MB(); R = [[pt(f, x, y, h) for x, y in p] for p, h in ((o, -0.004), (o, 0.012), (inset(o, 0.002), 0.014), (inset(hl, -0.003), 0.014), (hl, 0.011), (hl, -0.004))]
        q.loft(R, 'k_grey', wrap=True); emit(mb, q)
        facing(mb, [pt(f, x, y, 0.0) for x, y in hl], -n, 'glass')
        # fillet strip: armour frame side to the pane frame
        g = (V((s * (wl - 0.004), 0, 0)), None); a0, a1 = pt(fr, s * (wl - 0.002), -H / 2 + 0.01, dp - 0.012), pt(fr, s * (wh - 0.002), H / 2 - 0.008, dp - 0.012)
        b0, b1 = T[1] + n * 0.010, T[2] + n * 0.010
        q = MB(); lo, hi = [], []
        for k in range(7):
            t = k / 6; lo.append(q.add_v(a0.lerp(a1, t))); hi.append(q.add_v(b0.lerp(b1, t)))
        for k in range(6):
            q.face((lo[k], lo[k + 1], hi[k + 1], hi[k]), 'k_grey')
        fp = [V(q.v[i]) for i in q.f[0]]
        if (fp[1] - fp[0]).cross(fp[2] - fp[0]).dot(V((0, -0.5, 0.80)) - fp[0]) < 0:
            q.f = [tuple(reversed(v)) for v in q.f]
        mb.extend(q)
        facing(mb, [(s * x, 0.503, z) for x, z in ((0.140, 0.600), (0.215, 0.600), (0.208, 0.655), (0.150, 0.700))], PN, 'k_dark')      # corner under the armour frame
        # skirt between the glass-foot rails and the sill ledge / coaming edge (closes the shell all round)
        ysk = [-1.24, -1.0, -0.86, -0.76, -0.724, -0.70, -0.68, -0.66, -0.60, -0.40, -0.20, -0.05, 0.08, 0.16, 0.24, 0.30, 0.36, 0.44, 0.52, 0.560]; q = MB(); lo, hi = [], []
        for y in ysk:
            z1 = zlo(y) + 0.003 if y > f0 + 0.004 else 0.5705 if y > r0 else 0.575 + max(0.0, -0.76 - y) * 0.16      # under the open hood: below the landing strip
            z0 = 0.480 if y < -0.65 else LEDGE_Z - 0.010 if y < 0.262 else 0.540
            if y < -0.93:
                z0 = 0.500                                      # down behind the rear deck (it stopped above it: open wedge at both aft corners)
            hi.append(q.add_v((s * hw(y, z1, 0.012), y, z1))); lo.append(q.add_v((s * hw(y, z0, 0.012), y, z0)))
        for a_, b_, c_, d_ in zip(lo, lo[1:], hi[1:], hi):
            q.face((a_, b_, c_, d_) if s < 0 else (d_, c_, b_, a_), 'k_dark')
        for i, f_ in enumerate(q.f):
            v = [V(q.v[k]) for k in f_]
            if (v[1] - v[0]).cross(v[2] - v[0]).x * s > 0:
                q.f[i] = tuple(reversed(f_))
        mb.extend(q)
        # frame shoe on the sill under the fixed hoop and the joint: closes the corner behind the hood rail
        rows = [[(s * (hw(y, 0.572, 0.0) - a_), y, z) for a_, z in ((0.0150, 0.538), (0.0150, 0.590), (0.0120, 0.600), (0.0040, 0.600), (0.0040, 0.538))] for y in (r0 - 0.036, r0 - 0.030, r0 + 0.006)]
        q = MB(); q.loft(rows if s > 0 else [list(reversed(r)) for r in rows], 'k_grey', cap0='ngon', cap1='ngon'); orient(q); mb.extend(q)
        # cover strip between the lower member of the side pane frame and the foot rail (hairline of daylight at the lower corner)
        q = MB(); lo, hi = [], []
        for k in range(13):
            t = -0.02 + 1.02 * k / 12; p_ = T[0].lerp(T[1], t) + n * 0.0125; hi.append(q.add_v(p_ + (T[2] - (T[0] + T[1]) / 2).normalized() * 0.005)); zz = zlo(p_.y) + 0.0455; lo.append(q.add_v((s * hw(p_.y, zz, 0.0235), p_.y, zz)))
        for k in range(12):
            q.face((lo[k], lo[k + 1], hi[k + 1], hi[k]), 'k_grey')
        fp = [V(q.v[i]) for i in q.f[0]]
        if (fp[1] - fp[0]).cross(fp[2] - fp[0]).dot(V((0, -0.5, 0.80)) - fp[0]) < 0:
            q.f = [tuple(reversed(v)) for v in q.f]
        mb.extend(q)
        # landing strip of the hood on the sill (seen with the hood open: the sill used to end in a black slot), rubber seal
        q = MB(); rows = []
        for y in [f0 + 0.006 + (r0 - 0.030 - f0 - 0.006) * k / 14 for k in range(15)]:
            g_ = hw(y, 0.572, 0.0015); rows.append([q.add_v((s * x, y, z)) for x, z in ((_ledge_out(y) - 0.016, LEDGE_Z + 0.0020), (_ledge_out(y) - 0.004, LEDGE_Z + 0.0045), (max(g_ - 0.016, _ledge_out(y)), 0.5722), (g_, 0.5724))])
        for a_, b_ in zip(rows, rows[1:]):
            for j in range(3):
                q.face((a_[j], a_[j + 1], b_[j + 1], b_[j]), 'k_grey')
        fp = [V(q.v[i]) for i in q.f[0]]
        if (fp[1] - fp[0]).cross(fp[2] - fp[0]).z < 0:
            q.f = [tuple(reversed(v)) for v in q.f]
        both(q); mb.extend(q)
        sweep(mb, [(s * (_ledge_out(y) - 0.005), y, LEDGE_Z + 0.0050) for y in (f0 - 0.004, -0.20, -0.35, -0.50, r0 + 0.004)], None, 'k_rubber', r=0.0030)
    # joint cover on the fixed hoop: the hood's rear frame closes onto it
    hoop(mb, r0 + 0.004, r1 + 0.004, [(-0.012, 0.0005), (0.008, 0.0005), (0.008, 0.0025), (-0.012, 0.0025)])
    # apron: cockpit-view cover from the coaming over the crown of the nose skin to the foot of the armoured pane (the outside view keeps the skin)
    import me262_fuselage as FU_
    q = MB(); rows = []; M_ = 28; ya = [0.352, 0.380, 0.405, 0.430, 0.452, 0.475, 0.500, 0.530, 0.560]
    for y in ya:
        t = max(0.0, min(1.0, (y - 0.352) / 0.100)); t = t * t * (3 - 2 * t); r_ = FU_.body_row(y); w = min(hw(y, zlo(y) + 0.020, 0.012), 0.262); row = []
        for j in range(M_ + 1):
            x = w * (2 * j / M_ - 1); lo_ = coaming_z(x, y) + 0.0012; sk = FU_.upper_z(r_, 0.0) + 0.006 - 0.50 * (math.hypot(x, 0.10) - 0.10)      # rounded cover over the ridge of the nose skin
            row.append(q.add_v((x, y, max(lo_, lo_ + (sk - lo_) * t) if y < 0.452 else max(sk, lo_ - (y - 0.452) * 0.3))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(M_):
            q.face((a[j], a[j + 1], b[j + 1], b[j]), 'k_grey')
    v = [V(q.v[k]) for k in q.f[0]]
    if (v[1] - v[0]).cross(v[2] - v[0]).z < 0:
        q.f = [tuple(reversed(f)) for f in q.f]
    mb.extend(q)
    # closing strip between the armour frame top and the hood frame (they stand edge to edge)
    top = [p for p in A if p.z > WS['hi'][2] - 0.030]; n_ = 16; U = _even(top, n_); W = [pt(fr, (1 - 2 * k / n_) * (wh - 0.004), H / 2 - 0.010, dp - 0.012) for k in range(n_ + 1)]
    q = MB(); a = [q.add_v(p + (V((0, p.y, 0.6)) - p).normalized() * 0.014) for p in U]; b = [q.add_v(p) for p in W]
    for k in range(n_):
        q.face((a[k], a[k + 1], b[k + 1], b[k]), 'k_grey')
    fp = [V(q.v[i]) for i in q.f[n_ // 2]]
    if (fp[1] - fp[0]).cross(fp[2] - fp[0]).dot(V((0, -0.5, 0.80)) - fp[0]) < 0:
        q.f = [tuple(reversed(v)) for v in q.f]
    mb.extend(q)
    sill(mb, True)
    # rear glazing and its foot
    ys = [r0 - 0.02 + (-1.36 - r0 + 0.02) * k / 8 for k in range(9)]
    for s in (-1, 1):
        band(mb, s, ys, lambda y: 0.572 + max(0.0, -0.74 - y) * 0.16, [(0.040, 0.003), (0.038, 0.014), (0.002, 0.016), (0.0, 0.003)])
    import me262_fuselage as FU                             # rear deck: a painted sheet just above the body skin under the rear glazing
    q = MB(); rows = []; M_ = 10
    for y in (-0.791, -0.812, -0.850, -0.890, -0.94, -1.00, -1.06, -1.12, -1.18, -1.24, -1.30, -1.36):
        w = FU.canopy_w(y) - 0.003; r_ = FU.body_row(y)
        rows.append([q.add_v((w * (2 * j / M_ - 1), y, max(FU.upper_z(r_, abs(w * (2 * j / M_ - 1))) + 0.006, LEDGE_Z + 0.004 if y < -0.86 else 0.0))) for j in range(M_ + 1)])
    front = [q.add_v((q.v[i][0], -0.787, q.v[i][2] - 0.004)) for i in rows[0]]; low = [q.add_v((q.v[i][0], -0.787, q.v[i][2] - 0.020)) for i in rows[0]]; back = [q.add_v((q.v[i][0], -0.797, q.v[i][2] - 0.022)) for i in rows[0]]
    rows = [back, low, front] + rows
    for a, b in zip(rows, rows[1:]):
        for j in range(M_):
            q.face((b[j], b[j + 1], a[j + 1], a[j]), 'k_grey')
    v = [V(q.v[k]) for k in q.f[M_ * 6]]
    if (v[1] - v[0]).cross(v[2] - v[0]).z < 0:
        q.f = [tuple(reversed(f)) for f in q.f]
    mb.extend(q)
    aft_corner(mb, r0)
    rows = []; n = 20; P0 = _even(C, n)
    for k in range(7):
        t = k / 6; row = []
        for p in P0:
            y = p.y + (-1.36 - p.y) * t; row.append(_on_skin(V((p.x, y, p.z)), True))
        rows.append(row)
    glass_sheet(mb, rows)
    return mb


# ------------------------------------------------------------------------------------------------ object list for build_me262
def objects():
    import me262_cockpit as CK
    objs = []; T = lambda **k: objs.append(k)
    T(name='ck_tub', mb=tub(), parent='root', origin=None, rot=None, info=dict(note='CK2 cockpit shell: tub, sill, panel, consoles'))
    T(name='ck_dial_glass', mb=dial_glass(), parent='ck_tub', origin=None, rot=None, info=dict(note='instrument glasses, transparent (ME262_dial_glass), drawn before the canopy and the combiner'))
    T(name='ck_seat', mb=seat(), parent='ck_tub', origin=None, rot=None, info=None)
    T(name='ck_stick_base', mb=stick_base(), parent='ck_tub', origin=None, rot=None, info=dict(note='fixed floor mount + boot (A6M2 review 2: the base never moves)'))
    T(name='ck_stick', mb=stick(), parent='ck_tub', origin=tuple(L.STICK['pivot']), rot=None,
      info=dict(note='Cockpit.Joystick: localEulerAngles = (pitch, 0, -roll) x 14 deg about the pivot', pivot=list(L.STICK['pivot']), range=L.JOY_RANGE))
    T(name='ck_throttles', mb=throttles(), parent='ck_tub', origin=tuple(throttle_pivot()), rot=None,
      info=dict(note='two levers on one shaft, modelled at idle; Cockpit.Throttle rotation 0..40 deg about local X (top forward)', range=L.THROT_RANGE))
    T(name='ck_revi', mb=revi(), parent='ck_tub', origin=None, rot=None, info=None)
    T(name='ck_revi_glass', mb=revi_glass(), parent='ck_revi', origin=None, rot=None, info=dict(note='Revi 16B combiner, see-through'))
    T(name='ck_revi_reticle', mb=CK.r4_revi_reticle(), parent='ck_revi', origin=None, rot=None, info=None)
    ag, af = CK.r4_armour_glass(); af.m = ['ck_grey'] * len(af.m)
    T(name='ck_armour_glass', mb=ag, parent='ck_tub', origin=None, rot=None, info=dict(note='armoured glass block, exterior view only (the cockpit view has ckcanopy_fixed)'))
    T(name='ck_armour_frame', mb=af, parent='ck_tub', origin=None, rot=None, info=None)
    for gid, d in L.DIALS.items():
        c = V((d['x'], L.PANEL_Y, d['z']))
        for suf, kind in d['movers']:
            T(name=f'gauge_{gid}_{suf}', mb=hand(gid, d, kind), parent='ck_tub', origin=tuple(c), rot='panel',
              info=dict(kind='gauge_' + kind, zero_deg=d['zero'], scale=d['scale'], axis_local='+X (Unity) toward the pilot'))
    for i, leg in enumerate(L.LAMP_IDS):
        for j, col in enumerate(L.LAMP_COLOURS):
            cc = lamp_centre(i, j); m = MB(); CK.disc(m, cc + UP * 0.0004, UP, FWD, L.LAMPS['r'] * 0.94, 0.0014, f'lamp_{col}_on', N=16)
            T(name=f'gauge_lamp_{leg}_{col}_on', mb=m, parent='ck_tub', origin=tuple(cc), rot='panel',
              info=dict(kind='lamp', leg=leg, colour=col, note='localScale 1 = lit, 0 = dark (ME262Build hides, the plugin lights)'))
    T(name='ckcanopy_fixed', mb=ck_fixed(), parent='root', origin=None, rot=None, info=dict(kind='ck_canopy', layer='cockpit only'))
    T(name='ckcanopy_hood', mb=ck_hood(), parent='canopy_hood', origin='parent', rot='parent', info=dict(kind='ck_canopy', layer='cockpit only, opens with the hood'))
    return objs
