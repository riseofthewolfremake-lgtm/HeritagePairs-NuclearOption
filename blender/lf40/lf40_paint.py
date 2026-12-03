"""LF-40 round R6: the livery painter (numpy only; runs in Blender's Python and in plain Python for the stubs / checks).

Every colour is a function of a surface point's WORLD position P, smooth normal N and part name, never of its UV, so the paint is
continuous across UV seams and part breaks by construction (the A6M2 / Nimrod method, design 9). The bake (build_textures_lf40.py)
calls colour() on every texel of the livery atlas; the R6 display check (check_r6_lf40.py) calls the same function on surface samples
and compares it with what the baked texture shows there.

  tables(P, N, names, extra)          geometry tables read from the texels (wing LE / TE, stab / fin LE, rudder hinge, tips, cowl lip,
                                      exhaust slots, fin strip line, flap centres, fin serial box), JSON-safe
  colour(key, P, N, names, TB, aa)    final RGB (0-1) of scheme `key` at the points: pattern, lower colour + demarcation, panels,
                                      common markings, faction marks, weathering, panel-line darkening
  heights(P, N, names, TB)            panel-line / rivet height field (normal map), zero under the markings
  marking_mask(...)                   where any marking is painted (for the strip keep-out row)
"""
import math, os, sys, types
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p in (HERE, os.path.join(ROOT, 'blender', 'v2', 'textures')):
    if p not in sys.path:
        sys.path.insert(0, p)
if 'bpy' not in sys.modules:                     # tex_lib imports bpy for its image io only; the maths below never touch it
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.modules['bpy'] = types.ModuleType('bpy')
import tex_lib as T                              # noqa: E402
import faction_marks as FM                       # noqa: E402
import lf40_liv as LV                            # noqa: E402

F32 = np.float32


def hexc(h):
    return np.array(LV.hexc(h), F32)


def put(col, cov, rgb):
    cov = np.broadcast_to(np.clip(np.asarray(cov, F32), 0, 1), (len(col),))[:, None]
    return col * (1 - cov) + np.asarray(rgb, F32)[None, :] * cov


# ============================================================================================ groups
GROUP_PREFIX = dict(
    wing=('wing_inner', 'wing_mid', 'wing_tip', 'wing_fold', 'wing_C', 'aileron_', 'flap_'),
    wingskin=('wing_inner', 'wing_mid', 'wing_tip', 'wing_fold', 'wing_C'),
    fold=('wing_fold',), aileron=('aileron_',), flap=('flap_',), gun=('gun30_',),
    fus=('fus_', 'fillet_', 'canopy_', 'sensor_fairing_'), fillet=('fillet_',), canopy=('canopy_',), engine=('fus_engine', 'sensor_fairing_'),
    sensor=('sensor_fairing_',), vtail=('fin', 'rudder'), fin=('fin',), rudder=('rudder',), htail=('stab_', 'elevator_'), stab=('stab_',),
    gear=('gear_',), pylon=('pylon_',))


def groups(names):
    """names: array of part / group names per point -> dict of boolean masks."""
    names = np.asarray(names)
    uniq, inv = np.unique(names, return_inverse=True)
    G = {}
    for g, pre in GROUP_PREFIX.items():
        hit = np.array([any(str(u) == q or str(u).startswith(q) for q in pre) for u in uniq], bool)
        G[g] = hit[inv]
    G['fin'] = G['fin'] & ~G['rudder'] & ~np.isin(names, [n for n in uniq if str(n).startswith('fin') and str(n) != 'fin'])
    return G


# ============================================================================================ tables (from the texels; JSON-safe)
def _binned(v, key, lo, hi, step, fn):
    xs = np.arange(lo, hi + 1e-9, step)
    out = []
    for x in xs:
        m = np.abs(v - x) < step * 0.75
        out.append(float(fn(key[m])) if m.any() else float('nan'))
    out = np.array(out)
    ok = ~np.isnan(out)
    if ok.sum() >= 2:
        out = np.interp(xs, xs[ok], out[ok])
    return xs.round(4).tolist(), out.round(5).tolist()


def tables(P, N, names, extra=None):
    """geometry read from the texel population (built metres). extra: dict(strips={name: (k, 3) points}, exhaust=[(x, y, z), ...])."""
    G = groups(names)
    b = np.abs(P[:, 0])
    TB = {}
    w = G['wing'] | G['gun']
    TB['wx'], TB['le'] = _binned(b[G['wingskin']], P[G['wingskin'], 1], 0.0, 6.0, 0.05, np.max)
    _, TB['te'] = _binned(b[w & ~G['gun']], P[w & ~G['gun'], 1], 0.0, 6.0, 0.05, np.min)
    TB['fold_x'] = float(b[G['fold']].min()) if G['fold'].any() else 4.85
    TB['tip_x'] = float(b[G['fold']].max()) if G['fold'].any() else 6.0
    TB['sx'], TB['stab_le'] = _binned(b[G['stab']], P[G['stab'], 1], 0.0, 2.4, 0.04, np.max)
    TB['fz'], TB['fin_le'] = _binned(P[G['fin'], 2], P[G['fin'], 1], 0.25, 1.70, 0.03, np.max)
    _, TB['hinge'] = _binned(P[G['rudder'], 2], P[G['rudder'], 1], 0.25, 1.70, 0.03, np.max)
    _, TB['fin_te'] = _binned(P[G['vtail'], 2], P[G['vtail'], 1], 0.25, 1.70, 0.03, np.min)
    TB['fin_top'] = float(P[G['vtail'], 2].max()) if G['vtail'].any() else 1.6
    TB['cowl_front'] = float(P[G['engine'] & ~G['sensor'], 1].max()) if G['engine'].any() else 1.97
    fl = {}
    for s, sg in (('L', -1), ('R', 1)):
        m = G['flap'] & (np.sign(P[:, 0]) == sg) & (N[:, 2] > 0.5)
        fl[s] = P[m].mean(0).round(4).tolist() if m.any() else None
    TB['flap_c'] = fl
    ex = (extra or {}).get('exhaust') or []
    TB['exhaust'] = [list(map(float, e)) for e in ex]
    st = {}
    for nm, pts in ((extra or {}).get('strips') or {}).items():
        pts = np.asarray(pts, F32)
        if len(pts) < 2:
            continue
        c = pts.mean(0); u, s_, vt = np.linalg.svd(pts - c, full_matrices=False)
        d = vt[0]; t = (pts - c) @ d
        st[nm] = [(c + t.min() * d).round(4).tolist(), (c + t.max() * d).round(4).tolist()]
    TB['strips'] = st
    TB['serial'] = serial_box(TB)
    yb = LV.EMBLEM_FUS['y']                                      # fuselage emblem height: the middle of the side-facing band at its y
    ms = G['fus'] & ~G['wing'] & (np.abs(P[:, 1] - yb) < 0.02) & (np.abs(N[:, 0]) > 0.85)
    TB['emblem_fus_z'] = round(float(np.median(P[ms, 2])), 4) if ms.sum() > 20 else 0.05
    return TB


def _interp(TB, xk, yk, v):
    return np.interp(v, np.array(TB[xk], F32), np.array(TB[yk], F32)).astype(F32)


def strip_dist(TB, P):
    """distance (m) from each point to the nearest gear-down strip segment (inf without strips)."""
    d = np.full(len(P), np.inf, F32)
    for a, b in TB.get('strips', {}).values():
        a = np.array(a, F32); b = np.array(b, F32); ab = b - a; L2 = float(ab @ ab)
        t = np.clip(((P - a) @ ab) / max(L2, 1e-9), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a + t[:, None] * ab), axis=1))
    return d


def serial_box(TB):
    """the largest 4-digit fin serial (box included) that fits on the fin between its LE / the rudder hinge, clear of the fin's green
    strip by SERIAL_MARGIN + the strip keep-out, height <= SERIAL_H. Returns dict(yc, zc, h) in built metres (right side, x > 0)."""
    zs = np.array(TB['fz'], F32); le = np.array(TB['fin_le'], F32); hg = np.array(TB['hinge'], F32)
    strip = TB['strips'].get('slimelight_fin_R')
    _, w1 = T.glyph_segments('0000', 1.0)                      # text width per metre of height
    best = None
    mg = LV.SERIAL_MARGIN
    for h in np.arange(LV.SERIAL_H, 0.07, -0.005):
        bw, bh = w1 * h + 0.5 * h, 1.5 * h                      # box (pad 0.25 h each side)
        for zc in np.arange(zs.min() + 0.10, zs.max() - 0.10, 0.01):
            zz = np.linspace(zc - bh / 2 - mg, zc + bh / 2 + mg, 9)
            fr = np.interp(zz, zs, le).min() - mg                # front limit: the LE
            bk = np.interp(zz, zs, hg).max() + mg                # aft limit: the hinge (y decreases aft)
            segs = [(fr, bk)]
            if strip is not None:                               # the strip is a line in (y, z): split the span at it
                (_, ya, za), (_, yb, zb) = [tuple(p) for p in strip]
                if abs(zb - za) > 1e-6:
                    ys_ = [ya + (yb - ya) * (z_ - za) / (zb - za) for z_ in zz if min(za, zb) - 0.05 <= z_ <= max(za, zb) + 0.05]
                    if ys_:
                        sy0, sy1 = min(ys_) - LV.STRIP_KEEP_OUT - mg, max(ys_) + LV.STRIP_KEEP_OUT + mg
                        segs = [(fr, sy1), (sy0, bk)]
            for f_, k_ in segs:
                if f_ - k_ >= bw:
                    yc = (f_ + k_) / 2
                    cand = dict(yc=round(float(yc), 4), zc=round(float(zc), 4), h=round(float(h), 4), w=round(float(bw), 4))
                    if best is None or abs(zc - 0.85) < abs(best['zc'] - 0.85):      # the fitting box nearest mid-fin
                        best = cand
        if best:
            break
    return best


# ============================================================================================ patterns
_REF = None


def _ref_cloud():
    global _REF
    if _REF is None:
        rng = np.random.default_rng(1940)
        _REF = (rng.random((240000, 3)).astype(F32) * np.array([12.0, 10.0, 3.0], F32) + np.array([-6.0, -7.0, -1.2], F32))
    return _REF


def _thr(fn, q):
    """quantile thresholds of a noise function measured on a fixed point cloud (independent of the point set being painted)."""
    v = fn(_ref_cloud())
    return [float(np.quantile(v, x)) for x in np.atleast_1d(q)]


def vor_centre(P, cell, seed, stretch=(1, 1, 1), rot_deg=0.0):
    """jittered-grid Voronoi in a rotated / stretched frame: (cell id, cell centre in world metres)."""
    a = math.radians(rot_deg)
    R = np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]], F32)
    S = np.array(stretch, F32) * cell
    Q = (P @ R.T) / S
    base = np.floor(Q).astype(np.int64)
    best = np.full(len(P), 1e9, F32); bid = np.zeros(len(P), np.int64); bc = np.zeros((len(P), 3), F32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cc = base + np.array([dx, dy, dz])
                h = (cc[:, 0] * 73856093) ^ (cc[:, 1] * 19349663) ^ (cc[:, 2] * 83492791) ^ seed
                jit = np.stack([((h >> s) & 1023) / 1023.0 for s in (3, 13, 23)], -1).astype(F32)
                fp = cc + 0.15 + 0.7 * jit
                d = np.sum((Q - fp) ** 2, -1)
                upd = d < best
                best[upd] = d[upd]; bid[upd] = (h[upd] & 0x7FFFFFFF); bc[upd] = fp[upd]
    centre = (bc * S) @ R                                       # back to world
    return bid, centre


SPLINTER_DIRS = [(1.0, 0.42, 0.30), (-0.55, 0.85, -0.35), (0.25, -0.55, 0.95), (0.70, 0.70, -0.20)]
SPLINTER_DIRS_B = [(0.9, -0.5, 0.2), (0.4, 0.9, 0.5), (-0.3, 0.2, 1.0)]


def slab_cells(P, dirs, widths, seed):
    """a value in [0, 1) per convex cell of three slab families (planes normal to dirs, spacing widths, each slab offset at random)."""
    h = np.full(len(P), seed, np.int64)
    for k, (d, w) in enumerate(zip(dirs, widths)):
        n = np.array(d, F32); n /= np.linalg.norm(n)
        t = (P @ n) / w
        t = t + 0.38 * np.sin(1.9 * t + 1.7 * k + seed % 7) + 0.22 * np.sin(4.3 * t + 0.9 * k)     # irregular slab widths (no lattice)
        i = np.floor(t).astype(np.int64)
        h = h * 1000003 ^ (i + 7919 * (k + 1))
    h = (h ^ (h >> 17)) * 0x45D9F3B & 0x7FFFFFFF
    h = (h ^ (h >> 15)) & 0x7FFFFFFF
    return ((h % 10007) / 10007.0).astype(F32)


_M32 = np.int64(0xFFFFFFFF)


def _mix(h):
    h = h & _M32
    h = ((h ^ (h >> 16)) * 0x45D9F3B) & _M32
    h = ((h ^ (h >> 16)) * 0x45D9F3B) & _M32
    return h ^ (h >> 16)


def _rnd(h, k):
    """k-th uniform [0, 1) of a cell hash."""
    return (_mix(h + np.int64(k) * 0x9E3779B1) & 0xFFFFFF).astype(F32) / F32(16777216.0)


SHARD_DEPTH = 0.45          # a shard paints the surface within +- 0.45 r of its plane (a thin triangular prism, axis = the shard normal)


def shard_index(P, sc, seed):
    """R6 attempt 3 (visual review of c819053: the slab cells read as a quilt of even quadrilaterals): overlapping random TRIANGLES in mixed
    sizes, painted big to small (painter's algorithm), as the stock FS-20 desert (SmallFighter1_skin_PALA_desert_b). Each shard is a triangle
    in its own random plane (centre jittered in a 3D cell grid of its band size r, vertices at irregular angles and radii 0.30-1.0 r, so
    some are pointy splinters) and paints the surface points whose orthogonal projection onto that plane falls inside it, within
    +- SHARD_DEPTH r of the plane: a function of the world position only (continuous across UV seams and part breaks, like every pattern
    here). Later bands (smaller shards) and, within a band, higher-priority shards overwrite. Returns the palette index per point
    (0 = sc['shards'][0], the base colour)."""
    n = len(P)
    idx = np.zeros(n, np.int64)
    ncol = len(sc['shards'])
    for b, (r, present, probs) in enumerate(sc['shard_bands']):
        cum = np.cumsum(np.asarray(probs, np.float64) / float(np.sum(probs)))[:-1]
        Q = P / F32(r)
        base = np.floor(Q).astype(np.int64)
        best = np.full(n, -1.0, F32); bcol = np.zeros(n, np.int64)
        sb = np.int64(seed * 1009 + b * 7919)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    cc = base + np.array([dx, dy, dz], np.int64)
                    h = _mix((cc[:, 0] * 73856093) ^ (cc[:, 1] * 19349663) ^ (cc[:, 2] * 83492791) ^ sb)
                    on = _rnd(h, 0) < present
                    if not on.any():
                        continue
                    c = (cc.astype(F32) + 0.5 + 0.8 * (np.stack([_rnd(h, 1), _rnd(h, 2), _rnd(h, 3)], -1) - 0.5)) * F32(r)
                    z = 2 * _rnd(h, 4) - 1; ph = 2 * np.pi * _rnd(h, 5); s_ = np.sqrt(np.maximum(1 - z * z, 0))
                    m = np.stack([s_ * np.cos(ph), s_ * np.sin(ph), z], -1).astype(F32)
                    ref = np.where((np.abs(m[:, 0]) < 0.9)[:, None], np.array([1, 0, 0], F32), np.array([0, 1, 0], F32))
                    e1 = np.cross(m, ref); e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(m, e1)
                    d = P - c
                    dep = (d * m).sum(1)
                    x = (d * e1).sum(1); y = (d * e2).sum(1)
                    a0 = 2 * np.pi * _rnd(h, 6)
                    vx, vy = [], []
                    for i in range(3):
                        a = a0 + 2.0943951 * i + 0.95 * (_rnd(h, 7 + i) - 0.5)
                        rr = F32(r) * (0.30 + 0.70 * _rnd(h, 10 + i))
                        vx.append(rr * np.cos(a)); vy.append(rr * np.sin(a))
                    ins = np.ones(n, bool)
                    for i in range(3):                           # counter-clockwise triangle: inside = left of every edge
                        j = (i + 1) % 3
                        ins &= (vx[j] - vx[i]) * (y - vy[i]) - (vy[j] - vy[i]) * (x - vx[i]) >= 0
                    pri = _rnd(h, 13)
                    upd = on & ins & (np.abs(dep) < SHARD_DEPTH * r) & (pri > best)
                    best[upd] = pri[upd]
                    bcol[upd] = np.searchsorted(cum, _rnd(h, 14)[upd], side='right')
        hit = best >= 0
        idx[hit] = np.minimum(bcol[hit], ncol - 1)
    return idx


# ============================================================================================ R6fix: hexagon lattice (BDF Navy Hex)
# The FD-32 1.9.12 "BDF Navy Hex" method (blender/fd32/textures/naval1912_fd32.py round 3, accepted): a 2D pointy-top hexagon grid laid on
# the surface in one pattern FIELD per part kind, whole cells (a cell's tone is decided at its centre), cube rounding = every point belongs
# to the nearest centre. Fields: wings / tail planes / their fittings = the plan view (y, x), upper and lower apart; fin + rudder = the side
# view (y, z), left and right apart (so the lattice runs across the rudder hinge); fuselage (fus_, fillets, sensor fairings) = ONE
# cylindrical unwrap (y, arc length round the axis z = HEX_FUS_ZC from the top centreline), seam on the belly centreline (under the lower
# grey); fuselage faces looking fore / aft (|N.y| >= 0.8: cowl front, tail cone end) = the front view (x, z). Function of world position,
# smooth normal and part kind only (no UV): continuous across every UV seam and across the breaks of one field (wing_inner | wing_mid |
# wing_tip | wing_fold, fus_engine | fus_center | fus_rear | fus_tail, fin | rudder, stab | elevator). The view changes only between part
# kinds (wing root, fin root), where the stock FS-20 skin changes UV island too.
HEX_FUS_ZC = 0.05            # fuselage axis height (m): middle of the fuselage z range per 0.4 m station, y -6.2 .. -1.8 (0.046-0.075)
HEX_FRONT_NY = 0.80
HEX_FIELDS = 7               # 0 plan (upper and lower), 2 side (both fin faces), 4 fuselage unwrap, 5 front +y, 6 front -y (1, 3 unused)


def hex_cell(u, v, flat):
    """pointy-top hexagon grid, `flat` across flats -> (q, r) axial cell, (cu, cv) cell centre (naval1912_fd32.hex_cell)."""
    u = np.asarray(u, np.float64); v = np.asarray(v, np.float64)
    s = flat / np.sqrt(3.0)
    qf = (np.sqrt(3.0) / 3.0 * u - v / 3.0) / s
    rf = (2.0 / 3.0 * v) / s
    xf, zf = qf, rf; yf = -xf - zf
    rx, ry, rz = np.round(xf), np.round(yf), np.round(zf)
    dx, dy, dz = np.abs(rx - xf), np.abs(ry - yf), np.abs(rz - zf)
    fix_x = (dx > dy) & (dx > dz); fix_y = ~fix_x & (dy > dz)
    rx = np.where(fix_x, -ry - rz, rx)
    rz = np.where(~fix_x & ~fix_y, -rx - ry, rz)
    q = rx.astype(np.int64); r = rz.astype(np.int64)
    return q, r, s * np.sqrt(3.0) * (q + r / 2.0), s * 1.5 * r


def hex_field(P, N, G):
    """(field, u, v) per point: its pattern field (HEX_FIELDS) and coordinates (m) in it; u runs along the aircraft (y) in every field."""
    P = np.asarray(P, np.float64); N = np.asarray(N, np.float64)
    fus = G['fus'] & ~G['wing']
    side = G['vtail']
    plan = ~fus & ~side
    front = fus & (np.abs(N[:, 1]) >= HEX_FRONT_NY)
    # one plan field for upper AND lower faces, one side field for both fin faces (R6fix check, first bake: a field chosen by the sign of
    # N.z / N.x switched lattice texel by texel on the stab / elevator tip and end faces, 4 of 10 seam pairs jumped at elevator_L | stab_L;
    # the lower surfaces are the plain grey anyway)
    f = np.zeros(len(P), np.int64)
    f = np.where(side, 2, f)
    f = np.where(fus, 4, f)
    f = np.where(front, np.where(N[:, 1] >= 0, 5, 6), f)
    u = P[:, 1].copy(); v = P[:, 0].copy()
    m = (f == 2) | (f == 3)
    v[m] = P[m, 2]
    m = f == 4
    dz = P[m, 2] - HEX_FUS_ZC
    v[m] = np.arctan2(P[m, 0], dz) * np.hypot(P[m, 0], dz)           # arc length from the top centreline (+ right), seam on the belly
    m = f >= 5
    u[m] = P[m, 0]; v[m] = P[m, 2]
    return f.astype(np.int64), u, v


def _hex_noises(f, q, r, cu, cv, sc):
    """per cell: n1 = navy / pale field at the centre (+ a per-cell term: ragged hexagon fringes, single cells), n2 = near-black clusters
    (smooth + per-cell: clusters of 2-20 cells and single cells, as the stock). Own field per pattern field (z offset of the 3D noise)."""
    C = np.stack([cu, cv, f * 37.0 + 3.0], -1).astype(F32)
    h1 = T._hash(q, r, f, 611)
    h2 = T._hash(q, r, f, 947)
    n1 = (1 - sc['fringe']) * T.fbm(C, 1.0 / sc['blob_m'], 3, seed=73) + sc['fringe'] * h1
    n2 = (1 - sc['black_cell']) * T.fbm(C, 1.0 / sc['black_m'], 2, seed=131) + sc['black_cell'] * h2
    return n1, n2


_HEXT = {}


def _hex_thresholds(sc):
    """thresholds of n1 / n2 for the wanted tone AREA shares, as quantiles over the cells of a fixed 24 x 24 m patch in every field (equal-
    area cells: cell quantile = area share); n2 is thresholded over all cells (near-black over navy and pale alike)."""
    k = (sc['hex_w'], sc['blob_m'], sc['black_m'], sc['fringe'], sc['black_cell'], tuple(s for _, s in sc['tones']))
    if k not in _HEXT:
        a = np.arange(-12.0, 12.0, sc['hex_w'] * 0.5)
        U, V = np.meshgrid(a, a)
        qs, rs, cus, cvs, fs = [], [], [], [], []
        for f in range(HEX_FIELDS):
            q, r, cu, cv = hex_cell(U.ravel(), V.ravel(), sc['hex_w'])
            key = np.unique(np.stack([q, r], -1), axis=0)
            q, r = key[:, 0], key[:, 1]
            s_ = sc['hex_w'] / np.sqrt(3.0)
            qs.append(q); rs.append(r); cus.append(s_ * np.sqrt(3.0) * (q + r / 2.0)); cvs.append(s_ * 1.5 * r); fs.append(np.full(len(q), f))
        n1, n2 = _hex_noises(*(np.concatenate(x) for x in (fs, qs, rs, cus, cvs)), sc)
        sh = [s for _, s in sc['tones']]
        t2 = float(np.quantile(n2, 1.0 - sh[2]))
        t1 = float(np.quantile(n1[n2 <= t2], sh[0] / (sh[0] + sh[1])))     # navy below t1, pale above (of the non-black cells)
        _HEXT[k] = (t1, t2)
    return _HEXT[k]


def hex_thresholds_aircraft(P, N, G, sc):
    """R6fix (the FD-32 round-2 lesson: thresholds from one plane's field gave the aircraft 80 / 14 / 6 %): the n1 / n2 thresholds for the
    wanted tone shares as quantiles over the aircraft's OWN camo surface (points = the camo texels of the bake, i.e. area at the atlas
    density), each texel carrying the noise of its cell. -> (t1, t2), stored in the scheme row as 'thresholds'."""
    f, u, v = hex_field(P, N, G)
    q, r, cu, cv = hex_cell(u, v, sc['hex_w'])
    n1, n2 = _hex_noises(f, q, r, cu, cv, sc)
    sh = [s for _, s in sc['tones']]
    t2 = float(np.quantile(n2, 1.0 - sh[2]))
    t1 = float(np.quantile(n1[n2 <= t2], sh[0] / (sh[0] + sh[1])))
    return round(t1, 6), round(t2, 6)


def hexlat_index(P, N, G, sc):
    """tone index per point (0 navy, 1 pale, 2 near-black) of the hexagon lattice: whole cells, decided at the cell centre."""
    f, u, v = hex_field(P, N, G)
    q, r, cu, cv = hex_cell(u, v, sc['hex_w'])
    n1, n2 = _hex_noises(f, q, r, cu, cv, sc)
    t1, t2 = sc['thresholds'] if 'thresholds' in sc else _hex_thresholds(sc)
    return np.where(n2 > t2, 2, np.where(n1 > t1, 1, 0)).astype(np.int64)


def pick_q(v, palette, thr):
    """palette [(hex, share)] by thresholds thr (len(palette) - 1) on v."""
    out = np.tile(hexc(palette[-1][0]), (len(v), 1))
    for i in range(len(palette) - 2, -1, -1):
        out[v < thr[i]] = hexc(palette[i][0])
    return out


def pattern(key, P, N, G):
    sc = LV.SCHEMES[key]
    n = len(P)
    pt = sc['pattern']
    if pt == 'pixel':
        pm = sc['pixel_m']
        Pc = (np.floor(P / pm) + 0.5).astype(F32) * pm
        fn = (lambda X: T.fbm(X.astype(F32), 1.0 / sc['cluster_m'], 3, seed=4271))
        cum = np.cumsum([s for _, s in sc['pixels']])[:-1]
        return pick_q(fn(Pc), sc['pixels'], _thr(fn, cum))
    if pt == 'panels':
        col = np.tile(hexc(sc['base']), (n, 1))
        s = 1.972 - P[:, 1]
        # panel index: stations along the body, spans across; the height bands only on the fuselage (R6 attempt 2: on the dihedral wing
        # a height band drew an oval round the outer-wing emblems)
        zb = np.where(G['fus'] & ~G['wing'], np.floor((P[:, 2] + 2) / 0.5), 0.0)
        pid = (np.floor(s / 0.42) * 131 + np.floor(np.abs(P[:, 0]) / 0.55) * 71 + zb * 17) % 9
        if 'panel_tone' in sc:                                   # +- panel_tone tones (Matte Black 4 %, Matte Gray 1.5 %)
            col = col * (1 - sc['panel_tone'] + 2 * sc['panel_tone'] * (pid / 8.0))[:, None]
        elif 'alt' in sc:                                        # R6 attempt 1 BDF matte gray (failure path only): a third in a second grey
            col[pid % 3 == 0] = hexc(sc['alt'])
        return col
    if pt == 'blotch':
        fn = (lambda X: T.fbm(X.astype(F32), 0.95, 3, seed=31))
        thr = _thr(fn, 1 - sc['cover'])[0]
        cm = T.smoothstep(thr - 0.010, thr + 0.010, fn(P))
        return put(np.tile(hexc(sc['base']), (n, 1)), cm, hexc(sc['camo']))
    if pt == 'hex':
        _, cen = vor_centre(P, sc['hex_m'], 7311)
        fb = (lambda X: T.fbm(X.astype(F32), 1.0 / 0.30, 3, seed=55))
        thr = _thr(fb, 1 - sc['cover'])[0]
        fa = (lambda X: T.fbm(X.astype(F32), 1.0 / 0.9, 2, seed=91))
        t2 = _thr(fa, 0.5)[0]
        col = np.where((fa(cen) < t2)[:, None], hexc(sc['base'])[None, :], hexc(sc.get('alt', sc['base']))[None, :]).astype(F32)
        col[fb(cen) > thr] = hexc(sc['patch'])
        return col
    if pt == 'hexlat':
        pal = np.stack([hexc(h) for h, _ in sc['tones']])
        return pal[hexlat_index(P, N, G, sc)]
    if pt == 'splinter':
        # three oblique slab families cut space into convex cells: on the skin they read as hard-edged triangles / rhombs (the stock FS-20
        # desert and EW-25 navy splinter language; the A6M2's jittered Voronoi read as rounded boxes)
        u = slab_cells(P, SPLINTER_DIRS, sc['splinter_w'], 1940 if key == 'pala_desertsplinter' else 4511)
        cum = list(np.cumsum([s for _, s in sc['shards']])[:-1])
        col = pick_q(u, sc['shards'], cum)
        if 'accent' in sc:                                       # small crisp dark triangles over the shards (stock FS-20 accents)
            ua = slab_cells(P, SPLINTER_DIRS_B, (0.17, 0.21, 0.19), 2207)
            col[ua < sc['accent_share']] = hexc(sc['accent'])
        return col
    if pt == 'shards':
        pal = np.stack([hexc(h) for h, _ in sc['shards']])
        return pal[shard_index(P, sc, 1940 if key == 'pala_desertsplinter' else 4511)]
    raise ValueError(pt)


# R6 attempt 3 (visual review of c819053: 'every shard edge is a hard staircase of texels'): the hard-edged patterns are supersampled over
# the texel footprint (four taps in the surface's tangent plane, the corners of a regular tetrahedron projected, radius AA_RHO * aa, aa =
# 0.7 texel) and averaged, so a camo edge crossing a texel gets the covered share of each colour (the stock textures' soft edges).
AA_PATTERNS = ('splinter', 'shards', 'hex', 'pixel', 'hexlat')
AA_RHO = 0.90
_TETRA = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], F32) / F32(math.sqrt(3.0))


def pattern_aa(key, P, N, G, aa):
    sc = LV.SCHEMES[key]
    if sc['pattern'] not in AA_PATTERNS or not aa:
        return pattern(key, P, N, G)
    rho = F32(AA_RHO * aa)
    acc = np.zeros((len(P), 3), F32)
    for t in _TETRA:
        tt = t[None, :] - (N @ t)[:, None] * N                    # in the tangent plane
        acc += pattern(key, P + rho * tt, N, G)
    return acc / F32(len(_TETRA))


# ============================================================================================ shape statistics (R6 attempt 3 gates)
def plane_index(key, size_m=4.0, px_m=0.01, z=0.137, centre=(1.3, -0.4)):
    """the scheme's hard pattern on a flat horizontal patch (size_m square, px_m per pixel) as palette indices (pattern() colours mapped to
    the nearest palette colour)."""
    sc = LV.SCHEMES[key]
    n = int(round(size_m / px_m))
    xs = centre[0] + (np.arange(n) + 0.5) * px_m - size_m / 2
    ys = centre[1] + (np.arange(n) + 0.5) * px_m - size_m / 2
    X, Y = np.meshgrid(xs, ys)
    P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, z)], -1).astype(F32)
    N = np.tile(np.array([[0, 0, 1]], F32), (len(P), 1))
    col = pattern(key, P, N, groups(np.array(['wing_mid_R'] * len(P))))
    pal = np.stack([hexc(h) for h, _ in (sc.get('shards') or sc.get('pixels'))])
    return np.argmin(((col[:, None, :] - pal[None]) ** 2).sum(-1), 1).reshape(n, n)


def label(idx):
    """4-connected components of equal values -> label image (min linear index of the component)."""
    h, w = idx.shape
    lab = np.arange(h * w, dtype=np.int64).reshape(h, w)
    while True:
        old = lab
        nl = lab.copy()
        for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            nb = np.roll(lab, sh, ax); same = np.roll(idx, sh, ax) == idx
            if ax == 0:
                same[0 if sh == 1 else -1, :] = False
            else:
                same[:, 0 if sh == 1 else -1] = False
            nl = np.where(same, np.minimum(nl, nb), nl)
        flat = nl.ravel()
        flat = flat[flat]                                          # pointer jumping
        lab = flat.reshape(h, w)
        if np.array_equal(lab, old):
            return lab


def _hull(pts):
    pts = np.unique(pts, axis=0)
    if len(pts) < 3:
        return pts
    pts = pts[np.lexsort((pts[:, 1], pts[:, 0]))]

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lo = half(pts); hi = half(pts[::-1])
    return np.array(lo[:-1] + hi[:-1], np.float64)


def _area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def triangularity(hull):
    """area of the largest triangle on the hull's vertices / the hull's area: 1 for a triangle, 0.5 for any parallelogram, 0.41 for a disc."""
    if len(hull) < 3:
        return 0.0
    if len(hull) > 48:
        hull = hull[np.linspace(0, len(hull) - 1, 48).round().astype(int)]
    A = _area(hull)
    if A <= 0:
        return 0.0
    i, j, k = np.meshgrid(*[np.arange(len(hull))] * 3, indexing='ij')
    a, b, c = hull[i], hull[j], hull[k]
    t = 0.5 * np.abs((b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0]))
    return float(t.max() / A)


def shape_stats(idx, px_m, min_px=30):
    """components of a palette-index image (not touching the border, >= min_px pixels): count, area p10 / p50 / p90 (m2), share of
    triangular components (triangularity >= 0.75), median triangularity, median solidity (area / hull area)."""
    lab = label(idx)
    h, w = idx.shape
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    ids, cnt = np.unique(lab, return_counts=True)
    areas, tri, sol = [], [], []
    yy, xx = np.indices(idx.shape)
    order = np.argsort(lab.ravel())
    labs = lab.ravel()[order]
    starts = np.searchsorted(labs, ids)
    for k, (i_, c_) in enumerate(zip(ids, cnt)):
        if c_ < min_px or int(i_) in border:
            continue
        sel = order[starts[k]:starts[k] + c_]
        py, px = yy.ravel()[sel], xx.ravel()[sel]
        corners = np.concatenate([np.stack([px + dx, py + dy], -1) for dx in (0, 1) for dy in (0, 1)]).astype(np.float64)
        hl = _hull(corners)
        ha = _area(hl)
        areas.append(c_ * px_m * px_m); tri.append(triangularity(hl)); sol.append(c_ / max(ha, 1e-9))
    areas = np.array(areas); tri = np.array(tri); sol = np.array(sol)
    if not len(areas):
        return dict(count=0)
    return dict(count=int(len(areas)), area_p10=float(np.percentile(areas, 10)), area_p50=float(np.median(areas)),
                area_p90=float(np.percentile(areas, 90)), size_spread=float(np.percentile(areas, 90) / max(np.percentile(areas, 10), 1e-12)),
                tri_share=float((tri >= 0.75).mean()), tri_median=float(np.median(tri)), solidity_median=float(np.median(sol)))


def edge_orientation_top4(idx, bins=18):
    """share of the camo-edge length in the 4 most common of `bins` edge directions (mod 180 deg; gradients of each colour's 5x5-blurred
    indicator): a lattice of a few slab families (the attempt-2 quilt) puts most of its edges into a few directions, random shards spread
    them (uniform: 4 / 18 = 0.22)."""
    k = int(idx.max()) + 1
    hist = np.zeros(bins)
    for c in range(k):
        f = (idx == c).astype(np.float64)
        b = sum(np.roll(np.roll(f, i, 0), j, 1) for i in range(-2, 3) for j in range(-2, 3)) / 25.0
        gx = (np.roll(b, -1, 1) - np.roll(b, 1, 1)) / 2; gy = (np.roll(b, -1, 0) - np.roll(b, 1, 0)) / 2
        g = np.hypot(gx, gy); g[:3] = g[-3:] = 0; g[:, :3] = g[:, -3:] = 0
        m = g > 0.05
        a = np.mod(np.arctan2(gy[m], gx[m]), np.pi)
        hist += np.histogram(a, bins=bins, range=(0, np.pi), weights=g[m])[0]
    hist /= max(hist.sum(), 1e-12)
    return float(np.sort(hist)[-4:].sum())


def edge_mixed_share(img, pal, tol=0.04, mask=None):
    """camo edges: 4-neighbour texel pairs whose nearest palette colours differ; returns (share of those pairs in which at least one texel
    is a blend (no palette colour within tol), pair count). A hard texel staircase gives ~0, edges antialiased over the texel ~1."""
    d = np.abs(img[:, :, None, :] - pal[None, None]).max(-1)
    pure = d.min(-1) <= tol
    near = np.argmin(d, -1)
    tot, mixed = 0, 0
    for ax in (0, 1):
        a_n, b_n = (near[:-1], near[1:]) if ax == 0 else (near[:, :-1], near[:, 1:])
        a_p, b_p = (pure[:-1], pure[1:]) if ax == 0 else (pure[:, :-1], pure[:, 1:])
        e = a_n != b_n
        if mask is not None:
            e &= (mask[:-1] & mask[1:]) if ax == 0 else (mask[:, :-1] & mask[:, 1:])
        tot += int(e.sum()); mixed += int((e & ~(a_p & b_p)).sum())
    return (mixed / tot if tot else 0.0), tot


def plane_rgb(key, size_m, px_m, aa=None, z=0.137, centre=(1.3, -0.4)):
    """the scheme's pattern (no markings / weathering) on a flat horizontal patch at px_m per pixel, antialiased with pattern_aa when aa."""
    n = int(round(size_m / px_m))
    xs = centre[0] + (np.arange(n) + 0.5) * px_m - size_m / 2
    ys = centre[1] + (np.arange(n) + 0.5) * px_m - size_m / 2
    X, Y = np.meshgrid(xs, ys)
    P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, z)], -1).astype(F32)
    N = np.tile(np.array([[0, 0, 1]], F32), (len(P), 1))
    G = groups(np.array(['wing_mid_R'] * len(P)))
    col = pattern_aa(key, P, N, G, aa) if aa else pattern(key, P, N, G)
    return col.reshape(n, n, 3)


class with_scheme:
    """temporarily replace a scheme row (the attempt-1 rows of lf40_liv.ATTEMPT1 for the failure paths)."""
    def __init__(self, key, row):
        self.key, self.row = key, row

    def __enter__(self):
        self.old = LV.SCHEMES[self.key]; LV.SCHEMES[self.key] = self.row
        return self

    def __exit__(self, *a):
        LV.SCHEMES[self.key] = self.old


def lum(c):
    return np.asarray(c, F32)[..., :3].mean(-1)


def pattern_spread(key, P, N, G, q=(5, 95)):
    """luminance spread (p95 - p5) of the scheme's pattern over the points (no markings / weathering / panel lines)."""
    L_ = lum(pattern(key, P, N, G))
    return float(np.percentile(L_, q[1]) - np.percentile(L_, q[0]))


def dark_share(key, P, N, G, thr=0.16):
    """share of the points whose pattern colour is near-black (luminance < thr)."""
    return float((lum(pattern(key, P, N, G)) < thr).mean())


def pala_gap_dark(blocks):
    """mean black coverage of the PALA mark inside its three ring gaps (between the red ring's radii, the sector middle): 0 without the
    ring blocks (the paint shows), ~1 with them (attempt 1: dark decal boxes)."""
    vals = []
    for k in range(3):
        a = math.radians(90.0 - 120.0 * k)
        for rr in np.linspace(FM.R_RED_I + 8, FM.R_RED_O - 8, 5):
            for da in np.radians(np.linspace(-FM.BLOCK_HALF_DEG * 0.5, FM.BLOCK_HALF_DEG * 0.5, 5)):
                x = FM.PALA_C[0] + rr * math.cos(a + da); y = FM.PALA_C[1] - rr * math.sin(a + da)
                vals.append((x, y))
    x0, y0, x1, y1 = FM.EXTENT['PALA']
    s_ = (x1 - x0) / 1.0
    xy = np.array(vals, F32)
    pu = (xy[:, 0] - (x0 + x1) / 2) / s_; pv = ((y0 + y1) / 2 - xy[:, 1]) / s_
    L = pala_layers(pu, pv, 1.0, 0.0005, blocks=blocks)
    black = L[0][0] * (1 - L[1][0]) * (1 - L[2][0])
    return float(black.mean())


def frame_colour(key):
    sc = LV.SCHEMES[key]
    if 'base' in sc:
        return hexc(sc['base'])
    pal = sc.get('pixels') or sc.get('shards')
    return hexc(pal[1][0]) if sc['faction'] == 'PALA' and 'under' in sc else hexc(pal[0][0])


# ============================================================================================ masks
def under_cov(P, N, G, aa):
    """coverage of the lower-surface colour (desert schemes). Fuselage: below the smooth line DEMARC(y), never on up-facing fillet /
    deck faces; wings / tail / gun fairings: the lower surface by the smooth normal; gear, doors, pylons: all."""
    z_d = demarc_vec(P[:, 1])
    fus = G['fus'] & ~G['wing']
    c_f = T.smoothstep(z_d + aa, z_d - aa, P[:, 2]) * (1 - T.smoothstep(LV.FILLET_UP_NZ - 0.04, LV.FILLET_UP_NZ + 0.04, N[:, 2]))
    c_w = T.smoothstep(LV.UNDER_NZ + 0.04, LV.UNDER_NZ - 0.04, N[:, 2])
    cov = np.where(fus, c_f, np.where(G['wing'] | G['htail'] | G['gun'], c_w, 0.0)).astype(F32)
    cov[G['gear'] | G['pylon']] = 1.0
    return cov


_DZ = None


def demarc_vec(y):
    global _DZ
    if _DZ is None:
        ys = np.arange(-7.0, 3.0001, 0.002)
        _DZ = (ys, np.array([LV.demarc_z(float(v)) for v in ys], F32))
    return np.interp(y, _DZ[0], _DZ[1]).astype(F32)


def le_band(P, G, TB):
    b = np.abs(P[:, 0])
    W = LV.LE_BAND_W
    m = np.zeros(len(P), bool)
    w = (G['wingskin'] | G['gun'])
    m |= w & ((_interp(TB, 'wx', 'le', b) - P[:, 1]) < W)
    m |= G['stab'] & ((_interp(TB, 'sx', 'stab_le', b) - P[:, 1]) < W)
    m |= G['fin'] & ((_interp(TB, 'fz', 'fin_le', P[:, 2]) - P[:, 1]) < W)
    m |= (G['engine'] & ~G['sensor']) & (P[:, 1] > TB['cowl_front'] - W)
    return m


def dielectric(P, N, G, TB):
    sp, be = LV.SPINE_PANEL, LV.BELLY_PANEL
    m = np.zeros(len(P), bool)
    m |= (G['fus'] & ~G['canopy']) & (N[:, 2] > 0.55) & (P[:, 1] > sp['y'][0]) & (P[:, 1] < sp['y'][1]) & (np.abs(P[:, 0]) < sp['half_w'])
    m |= (G['fus'] & ~G['wing']) & (N[:, 2] < -0.55) & (P[:, 1] > be['y'][0]) & (P[:, 1] < be['y'][1]) & (np.abs(P[:, 0]) < be['half_w'])
    m |= G['vtail'] & (P[:, 2] > TB['fin_top'] - LV.FIN_CAP_H)
    m |= G['fold'] & (np.abs(P[:, 0]) > TB['tip_x'] - LV.TIP_CAP_W)
    return m


def _inside(d, aa):
    """coverage of a region whose signed distance (m, < 0 inside) is d, blended over +- aa."""
    return T.smoothstep(aa, -aa, d).astype(F32)


def le_band_cov(P, G, TB, aa):
    """le_band() with an antialiased aft edge (the band's own extent along the chord)."""
    b = np.abs(P[:, 0])
    W = LV.LE_BAND_W
    c = np.zeros(len(P), F32)
    w = (G['wingskin'] | G['gun'])
    c = np.where(w, np.maximum(c, _inside((_interp(TB, 'wx', 'le', b) - P[:, 1]) - W, aa)), c)
    c = np.where(G['stab'], np.maximum(c, _inside((_interp(TB, 'sx', 'stab_le', b) - P[:, 1]) - W, aa)), c)
    c = np.where(G['fin'], np.maximum(c, _inside((_interp(TB, 'fz', 'fin_le', P[:, 2]) - P[:, 1]) - W, aa)), c)
    c = np.where(G['engine'] & ~G['sensor'], np.maximum(c, _inside((TB['cowl_front'] - W) - P[:, 1], aa)), c)
    return c


def _box_cov(P, y, half_w, aa):
    return np.minimum(_inside(np.maximum(y[0] - P[:, 1], P[:, 1] - y[1]), aa), _inside(np.abs(P[:, 0]) - half_w, aa))


def dielectric_cov(P, N, G, TB, aa):
    sp, be = LV.SPINE_PANEL, LV.BELLY_PANEL
    c = np.zeros(len(P), F32)
    c = np.where((G['fus'] & ~G['canopy']) & (N[:, 2] > 0.55), np.maximum(c, _box_cov(P, sp['y'], sp['half_w'], aa)), c)
    c = np.where((G['fus'] & ~G['wing']) & (N[:, 2] < -0.55), np.maximum(c, _box_cov(P, be['y'], be['half_w'], aa)), c)
    c = np.where(G['vtail'], np.maximum(c, _inside((TB['fin_top'] - LV.FIN_CAP_H) - P[:, 2], aa)), c)
    c = np.where(G['fold'], np.maximum(c, _inside((TB['tip_x'] - LV.TIP_CAP_W) - np.abs(P[:, 0]), aa)), c)
    return c


def antiglare_cov(P, N, G, aa):
    a = LV.ANTIGLARE
    m = (G['fus'] & ~G['canopy'] & ~G['sensor']) & (N[:, 2] > 0.35)
    return np.where(m, _box_cov(P, a['y'], a['half_w'], aa), 0.0).astype(F32)


def antiglare(P, N, G):
    a = LV.ANTIGLARE
    return (G['fus'] & ~G['canopy'] & ~G['sensor']) & (P[:, 1] > a['y'][0]) & (P[:, 1] < a['y'][1]) & (np.abs(P[:, 0]) < a['half_w']) & (N[:, 2] > 0.35)


# ============================================================================================ markings
PALA_BLOCKS = False      # R6 attempt 2 (visual review of 80b5f2b): the PALA mark's three black ring blocks behind the small point triangles read as
                         # dark decal boxes cutting the red ring (worst on Matte Black); False = the ring gaps show the paint under the mark


def pala_layers(pu, pv, width, aa_m, blocks=PALA_BLOCKS):
    """faction_marks._pala with the ring blocks optional (faction_marks.py itself is shared with the released aircraft and is not edited):
    without them the red ring keeps its gaps at the three points and the paint shows there; the point triangles keep their black edge."""
    x, y, s_ = FM.to_canvas('PALA', np.asarray(pu, F32), np.asarray(pv, F32), width)
    aa = max(aa_m * s_, 1.0)
    L = FM._pala(x, y, aa)
    if blocks:
        return L
    cx, cy = FM.PALA_C
    dx, dy = x - cx, cy - y
    r = np.sqrt(dx * dx + dy * dy)
    pt_black = np.full(x.shape, 1e9, F32)
    sec = np.full(x.shape, 1e9, F32)
    for k in range(3):
        a = math.radians(-120.0 * k)
        ux = dx * math.cos(a) - dy * math.sin(a); uy = dx * math.sin(a) + dy * math.cos(a)
        pt_black = np.minimum(pt_black, FM.sd_poly(ux, uy, [(0, 558), (81, 418), (-81, 418)]))
        sec = np.minimum(sec, (np.abs(np.degrees(np.arctan2(ux, uy))) - FM.BLOCK_HALF_DEG) * math.radians(1) * r)   # < 0 inside a gap sector
    # the black ring outline follows the red ring segments and caps their ends (17 design units, the outline width); the gaps show the paint
    ring_black = np.maximum(np.maximum(FM.R_IN - r, r - FM.R_OUT), -(sec + (FM.R_RED_I - FM.R_IN)))
    tri_black = FM.sd_poly(x, y, FM.PALA_RED_TRI) - 29.0
    black = np.minimum(np.minimum(ring_black, tri_black), pt_black)
    return [(FM.cover(black, aa), FM.MARK_BLACK), L[1], L[2]]


def mark_layers(kind, pu, pv, width, aa_m):
    return pala_layers(pu, pv, width, aa_m) if kind == 'PALA' else FM.layers(kind, pu, pv, width, aa_m)


def _ink(key):
    sc = LV.SCHEMES[key]
    base = hexc(sc.get('base') or (sc.get('pixels') or sc.get('shards'))[0][0])
    return hexc(sc.get('stencil', '#8F8986')) if base.mean() < 0.25 else hexc('#161616')


def markings(key, P, N, G, TB, aa, col, H=None):
    """paints the common markings + faction marks into col (in place); returns the union coverage mask (bool) of every marking."""
    sc = LV.SCHEMES[key]
    n = len(P)
    any_m = np.zeros(n, bool)
    keep = strip_dist(TB, P) >= LV.STRIP_KEEP_OUT
    ink = _ink(key)
    b = np.abs(P[:, 0])

    def paint(m, cov, rgb):
        m = m & keep
        if m.any():
            c = np.clip(np.asarray(cov, F32)[m] if np.ndim(cov) else np.full(m.sum(), cov, F32), 0, 1)
            col[m] = put(col[m], c, rgb)
            any_m[m] |= c > 0.02

    # --- faction emblems: upper and lower outer wings inboard of the fold (top toward the nose, never mirrored), fuselage sides
    bx = LV.EMBLEM_WING_X
    le = float(np.interp(bx, TB['wx'], TB['le'])); te = float(np.interp(bx, TB['wx'], TB['te']))
    ew = min(LV.EMBLEM_WING_CHORD * (le - te), 2 * (TB['fold_x'] - bx - LV.EMBLEM_FOLD_CLEAR))
    yw = le - 0.45 * (le - te)
    for sgn in (1, -1):
        m = G['wing'] & (np.sign(P[:, 0]) == sgn) & (np.abs(b - bx) < ew * 0.8) & (np.abs(P[:, 1] - yw) < ew * 0.8)
        if m.any():
            tp = N[m, 2] > 0
            pu = np.where(tp, P[m, 0] - sgn * bx, -(P[m, 0] - sgn * bx)); pv = P[m, 1] - yw
            for cov, rgb in mark_layers(sc['mark'], pu, pv, ew, aa):
                cc = np.zeros(n, F32); cc[m] = cov; paint(m, cc, rgb)
    yb, wf = LV.EMBLEM_FUS['y'], LV.EMBLEM_FUS['width']
    zc = TB['emblem_fus_z']
    m = G['fus'] & ~G['wing'] & (np.abs(N[:, 0]) > 0.3) & (np.abs(P[:, 1] - yb) < wf * 0.8) & (np.abs(P[:, 2] - zc) < wf * 0.8)
    if m.any():
        pu = np.where(P[m, 0] < 0, -(P[m, 1] - yb), (P[m, 1] - yb))
        for cov, rgb in mark_layers(sc['mark'], pu, P[m, 2] - zc, wf, aa):
            cc = np.zeros(n, F32); cc[m] = cov; paint(m, cc, rgb)
    # --- boxed fin serial (both sides, reading forward-to-aft on each side as seen)
    sb = TB.get('serial')
    if sb:
        fin = G['fin'] & (np.abs(N[:, 0]) > 0.5)
        h = sb['h']
        pu = np.where(P[:, 0] < 0, -(P[:, 1] - sb['yc']), (P[:, 1] - sb['yc'])); pv = P[:, 2] - sb['zc']
        cov = np.zeros(n, F32)
        cov[fin] = T.text_mask(pu[fin], pv[fin], [sc['serial']], h, 0.13 * h)
        bw, bh, lw = sb['w'] / 2, 0.75 * h, 0.07 * h
        dbox = np.maximum(np.abs(pu) - bw, np.abs(pv) - bh)
        cov[fin] = np.maximum(cov[fin], T.smoothstep(aa, -aa, np.abs(dbox[fin] + lw / 2) - lw / 2))
        paint(fin, cov, ink)
    # --- NO STEP on each flap's upper surface
    for s, sg in (('L', -1), ('R', 1)):
        c_ = TB['flap_c'].get(s)
        if c_ is None:
            continue
        m = G['flap'] & (np.sign(P[:, 0]) == sg) & (N[:, 2] > 0.5)
        cov = np.zeros(n, F32)
        cov[m] = T.text_mask(P[m, 0] - c_[0], P[m, 1] - c_[1], [LV.NOSTEP['text']], LV.NOSTEP['h'], LV.NOSTEP['stroke'])
        paint(m, cov, ink)
    # --- walkways: a rectangle outline on each inner wing root, aft of the root strip
    wk = LV.WALKWAY
    m = G['wingskin'] & (N[:, 2] > 0.5) & (b > wk['x'][0] - 0.05) & (b < wk['x'][1] + 0.05)
    if m.any():
        dx_ = np.maximum(wk['x'][0] - b[m], b[m] - wk['x'][1]); dy_ = np.maximum(wk['y'][0] - P[m, 1], P[m, 1] - wk['y'][1])
        d = np.maximum(dx_, dy_)
        cov = np.zeros(n, F32); cov[m] = T.smoothstep(aa, -aa, np.abs(d + wk['line'] / 2) - wk['line'] / 2)
        paint(m, cov, ink)
    # --- ejection-seat warning triangle + RESCUE + arrow under the canopy sill (both sides, ahead of the fuselage strip)
    rs = LV.RESCUE
    m = G['fus'] & ~G['canopy'] & (np.abs(N[:, 0]) > 0.5) & (np.abs(P[:, 1] - rs['y']) < 0.20) & (np.abs(P[:, 2] - rs['z']) < 0.20)
    if m.any():
        pu = np.where(P[m, 0] < 0, -(P[m, 1] - rs['y']), (P[m, 1] - rs['y'])); pv = P[m, 2] - rs['z']
        t = rs['tri']
        verts = [(0.0, t * 0.55), (-t * 0.5, -t * 0.32), (t * 0.5, -t * 0.32)]
        sd = FM.sd_poly(pu, pv, verts)
        if True:
            cc = np.zeros(n, F32); cc[m] = FM.cover(sd, aa); paint(m, cc, hexc(LV.RED))
            cc = np.zeros(n, F32); cc[m] = FM.cover(sd + 0.012, aa); paint(m, cc, hexc(LV.WARN_YELLOW))
            ex = T.seg_dist(pu, pv, [(0.0, t * 0.27, 0.0, -t * 0.05)])                     # the '!' stroke and dot
            dot = np.hypot(pu, pv + t * 0.16)
            cc = np.zeros(n, F32); cc[m] = np.maximum(T.smoothstep(0.0075 + aa, 0.0075 - aa, ex), T.smoothstep(0.009 + aa, 0.009 - aa, dot))
            paint(m, cc, hexc('#141414'))
        tx = T.text_mask(pu, pv + t * 0.62, ['RESCUE'], rs['text_h'], 0.15 * rs['text_h'])
        # arrow aft (toward the canopy release under the sill): shaft + head, on the side the viewer reads as "aft"
        ar = T.seg_dist(-pu, pv + t * 0.62, [(0.075, 0.0, 0.15, 0.0), (0.15, 0.0, 0.125, 0.016), (0.15, 0.0, 0.125, -0.016)])
        cc = np.zeros(n, F32); cc[m] = np.maximum(tx, T.smoothstep(0.004 + aa, 0.004 - aa, ar)); paint(m, cc, hexc(LV.RED))
    # --- intake danger chevron (pointing at the intake) + the red prop warning line on both cowl sides
    ic = LV.INTAKE_CHEVRON
    m = (G['engine'] & ~G['sensor']) & (np.abs(N[:, 0]) > 0.4) & (np.abs(P[:, 1] - ic['y']) < ic['w']) & (np.abs(P[:, 2]) < ic['w'])
    if m.any():
        w_ = ic['w']
        d = T.seg_dist(P[m, 1] - ic['y'], P[m, 2], [(w_ / 2, 0.0, -w_ / 2, w_ / 2), (w_ / 2, 0.0, -w_ / 2, -w_ / 2)])
        cc = np.zeros(n, F32); cc[m] = T.smoothstep(0.016 + aa, 0.016 - aa, d); paint(m, cc, hexc(LV.RED))
    pl = LV.PROP_LINE
    m = (G['engine'] & ~G['sensor']) & (np.abs(N[:, 0]) > 0.3) & (P[:, 2] > pl['z'][0]) & (P[:, 2] < pl['z'][1])
    if m.any():
        cc = np.zeros(n, F32); cc[m] = T.smoothstep(pl['w'] / 2 + aa, pl['w'] / 2 - aa, np.abs(P[m, 1] - pl['y'])); paint(m, cc, hexc(LV.RED))
    return any_m


# ============================================================================================ heights (normal map)
def heights(P, N, G, TB, mark_mask=None):
    b = np.abs(P[:, 0])
    H = np.zeros(len(P), F32)
    hw, dp = 0.0013, 0.0007
    s = TB['cowl_front'] - P[:, 1]
    f = (G['fus'] & ~G['canopy'] & ~G['sensor'] & ~G['wing'])
    d = np.minimum(T.periodic(s, 0.42, 1.40), np.minimum(np.abs(P[:, 2] - 0.30), np.abs(P[:, 2] + 0.18)))
    H[f] += T.groove(d[f], hw, dp)
    w = G['wingskin'] | G['aileron'] | G['flap']
    le = _interp(TB, 'wx', 'le', b); te = _interp(TB, 'wx', 'te', b)
    c = np.clip((le - P[:, 1]) / np.maximum(le - te, 0.05), 0, 1.2)
    ch = le - te
    d = np.minimum(T.periodic(b, 0.55, 0.30), np.minimum(np.abs(c - 0.12), np.abs(c - 0.62)) * ch)
    d = np.minimum(d, np.abs(b - TB['fold_x']))
    H[w] += T.groove(d[w], hw, dp)
    t = G['vtail'] | G['htail']
    d = np.minimum(T.periodic(P[:, 2], 0.30, 0.3), T.periodic(b, 0.30, 0.3))
    H[t] += T.groove(d[t], hw * 0.8, dp * 0.8)
    H[G['fillet']] = 0.0
    if mark_mask is not None:
        H[mark_mask] = 0.0
    return H, c


# ============================================================================================ the scheme
def colour(key, P, N, names, TB, aa, return_parts=False):
    P = np.asarray(P, F32); N = np.asarray(N, F32)
    G = groups(names)
    sc = LV.SCHEMES[key]
    col = pattern_aa(key, P, N, G, aa)                           # R6 attempt 3: hard pattern edges antialiased over the texel
    if 'under' in sc:
        col = put(col, under_cov(P, N, G, aa), hexc(sc['under']))
    # canopy frames: ONE frame colour per scheme (the new canopy borrows the A6M2 canopy's livery islands, which are smaller than the raised
    # canopy, so several frame faces share texels; a position-dependent camo there would show another place's pattern: check_r6 'display')
    col[G['canopy']] = frame_colour(key)
    # R6 attempt 3: the anti-glare panel, LE bands and dielectric panels get an antialiased edge (coverage over +- aa of their boundary)
    # instead of a hard texel staircase (the LE band's edge showed one in the well close-ups)
    col = put(col, antiglare_cov(P, N, G, aa), hexc(sc['glare']))
    col = put(col, le_band_cov(P, G, TB, aa), hexc(LV.LE_BAND))
    col = put(col, dielectric_cov(P, N, G, TB, aa), hexc(LV.DIELECTRIC))
    mk = markings(key, P, N, G, TB, aa, col)
    H, c = heights(P, N, G, TB, mk)
    # weathering (restrained, as the accepted A6M2 schemes): +0-3 % tone, light LE wear, heat tint aft of the exhaust recesses
    col = col * (1.0 + 0.03 * T.fbm(P, 0.8, 3, seed=7))[:, None]
    lead = (G['wingskin']) & (c < 0.020) & ~mk
    fch = T.fbm(P, 55.0, 2, seed=11)
    ch_ = lead & (fch > 0.68)
    col[ch_] = col[ch_] * 1.11                                  # light wear: the local colour 11 % lighter (point-local, no data mean)
    for ex in TB.get('exhaust', []):
        ey = LV.EXHAUST_TINT['y']
        m = (G['engine'] & ~G['sensor']) & (np.sign(P[:, 0]) == np.sign(ex[0])) & (P[:, 1] > ey[0]) & (P[:, 1] < ey[1])
        if m.any():
            dz = np.abs(P[m, 2] - ex[2]); dx = np.abs(P[m, 0] - ex[0])
            k = np.exp(-(np.hypot(dz, dx) / 0.07) ** 2) * T.smoothstep(ey[0], ey[1] - 0.04, P[m, 1])
            col[m] = put(col[m], 0.55 * k, hexc('#3B342F'))
    line = np.clip(-H / 0.0007, 0, 1)
    col = np.clip(col * (1 - 0.16 * line)[:, None], 0, 1)
    if return_parts:
        return col, dict(H=H, marks=mk, G=G)
    return col


STOCK_DESERT_CROPS = ((0, 640), (700, 640), (560, 160))     # SmallFighter1_skin_PALA_desert_b_1024 camo regions (x0, y0 from the top)
STOCK_DESERT_SEEDS = ('#C9AE91', '#9B8B7C', '#5D433A', '#1F1B1A')


def quantise(rgb, seeds, iters=15):
    X = rgb.reshape(-1, 3).astype(np.float64)
    C = np.stack([hexc(h) for h in seeds]).astype(np.float64)
    for _ in range(iters):
        lab = np.argmin(((X[:, None] - C[None]) ** 2).sum(-1), 1)
        C = np.array([X[lab == k].mean(0) if (lab == k).any() else C[k] for k in range(len(C))])
    return lab.reshape(rgb.shape[:2]), C


def stock_shard_stats(img_top_down, texel_m, size_m=4.0):
    """the same fragment statistics on the stock FS-20 desert texture (rows top-down, 0-1 RGB), at its own scale (texel_m per texel,
    measured from the SmallFighter1 skin mesh: 15.2 m per UV unit -> 14.9 mm per texel of the 1024 dump): one dict per crop."""
    n = int(round(size_m / texel_m))
    out = []
    for x0, y0 in STOCK_DESERT_CROPS:
        q, C = quantise(img_top_down[y0:y0 + n, x0:x0 + n, :3], STOCK_DESERT_SEEDS)
        st = shape_stats(q, texel_m)
        st['top4'] = edge_orientation_top4(q)
        st['crop'] = [x0, y0]
        out.append(st)
    return out


def shard_stats(key, size_m=4.0, px_m=0.01):
    idx = plane_index(key, size_m, px_m)
    st = shape_stats(idx, px_m)
    st['top4'] = edge_orientation_top4(idx)
    st['shares'] = (np.bincount(idx.ravel(), minlength=len(LV.SCHEMES[key]['shards'])) / idx.size).round(3).tolist()
    return st


# ============================================================================================ R6fix: hexagon statistics (Navy Hex gates)
# One pipeline for the stock dump, our pattern on a plane and our baked texture resampled on the wing: a tone-index image at 14.9 mm per
# pixel (-1 = not camo), upsampled x3 (bilinear one-hot, argmax), edges of the near-black clusters ('black') or of all tones ('all') from
# the structure tensor of the blurred one-hot images; per 0.95 m window the best fan of three edge directions 60 deg apart and, along each
# direction's normal, the coherence |mean exp(2 pi i s / p)| of the edge positions s over the half-pitch p (edges of a hexagon lattice sit
# on lines w / 2 apart, w = across flats; validated on synthetic lattices 7-14 texels across, rotated 0 / 17 / 57 deg: exact w, coherence
# 0.87-0.97); the window curves are averaged and the peak in HEX_W_RANGE gives the pitch w and the coherence score.
def _blur_sep(a, sig=1.0):
    r = int(3 * sig) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    a = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 1, a)


def _up3(P):
    """bilinear x3 upsampling of an (n, m, c) image"""
    def ax(n):
        x = (np.arange(n * 3) + 0.5) / 3 - 0.5
        x0 = np.clip(np.floor(x).astype(int), 0, n - 2)
        return x0, np.clip(x - x0, 0, 1)
    y0, fy = ax(P.shape[0]); x0, fx = ax(P.shape[1])
    A = P[y0] * (1 - fy)[:, None, None] + P[y0 + 1] * fy[:, None, None]
    return A[:, x0] * (1 - fx)[None, :, None] + A[:, x0 + 1] * fx[None, :, None]


def _edges(lab, valid, ntone):
    Jxx = np.zeros(lab.shape); Jyy = np.zeros(lab.shape); Jxy = np.zeros(lab.shape)
    for t in range(ntone):
        gy, gx = np.gradient(_blur_sep((lab == t).astype(float)))
        Jxx += gx * gx; Jyy += gy * gy; Jxy += gx * gy
    w = Jxx + Jyy
    th = (0.5 * np.degrees(np.arctan2(2 * Jxy, Jxx - Jyy))) % 180
    v = valid.copy()
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            v &= np.roll(np.roll(valid, dy, 0), dx, 1)
    v[:3] = v[-3:] = False; v[:, :3] = v[:, -3:] = False
    if not v.any() or w[v].max() <= 0:
        return np.zeros(0), np.zeros(0), np.zeros((0, 2))
    m = v & (w > 0.02 * w[v].max())
    return th[m], w[m], np.argwhere(m).astype(np.float64)


def _ang(th, a, tol):
    return np.abs(((th - a) + 90) % 180 - 90) <= tol


def edge_fans(th, w, tol=10.0):
    """best share of the edge weight within +- tol of three directions 60 deg apart (f60, its angle) and of two 90 deg apart (f90)."""
    if not len(th) or w.sum() <= 0:
        return 0.0, 0.0, 0.0
    b60, b90, t60 = 0.0, 0.0, 0.0
    for t0 in np.arange(0, 180, 1.0):
        f60 = float(w[_ang(th, t0, tol) | _ang(th, t0 + 60, tol) | _ang(th, t0 + 120, tol)].sum() / w.sum())
        f90 = float(w[_ang(th, t0, tol) | _ang(th, t0 + 90, tol)].sum() / w.sum())
        if f60 > b60:
            b60, t60 = f60, t0
        b90 = max(b90, f90)
    return b60, b90, t60


def _pitch_curve(th, w, yx, t0, ps, tol=10.0):
    best = np.zeros(len(ps))
    for dt in np.arange(-6.0, 6.01, 1.0):
        out = np.zeros(len(ps)); tot = 0.0
        for k in range(3):
            a = t0 + dt + 60 * k
            sel = _ang(th, a, tol)
            if sel.sum() < 5:
                continue
            n = np.array([math.sin(math.radians(a)), math.cos(math.radians(a))])
            sp = yx[sel] @ n; ww = w[sel]
            out += np.abs((ww[None, :] * np.exp(2j * np.pi * sp[None, :] / ps[:, None])).sum(1))
            tot += ww.sum()
        if tot > 0:
            best = np.maximum(best, out / tot)
    return best


def hex_stats(idx, px_m, mode='black', win_m=0.95, step_frac=0.25, max_windows=24):
    """idx: tone-index image (0 navy, 1 pale, 2 near-black, -1 not camo) at px_m per pixel. -> dict(w_m across flats, score, shares,
    windows, f60, f90). w_m None when no window qualifies (e.g. no near-black cluster)."""
    idx = np.asarray(idx)
    camo = idx >= 0
    tot = max(int(camo.sum()), 1)
    shares = [round(float((idx == t).sum()) / tot, 4) for t in range(3)]
    W = int(round(win_m / px_m)); st = max(1, int(W * step_frac))
    cand = []
    for y in range(0, idx.shape[0] - W + 1, st):
        for x in range(0, idx.shape[1] - W + 1, st):
            c = camo[y:y + W, x:x + W].mean()
            b = (idx[y:y + W, x:x + W] == 2).mean()
            if c >= 0.92 and (mode != 'black' or b > 0.06):
                cand.append((b if mode == 'black' else c, x, y))
    sel = []
    for _, x, y in sorted(cand, reverse=True):
        if all(abs(x - a) >= W or abs(y - b) >= W for a, b in sel):
            sel.append((x, y))
        if len(sel) >= max_windows:
            break
    ps = np.arange(LV.HEX_W_RANGE[0] / 2 / px_m * 3, LV.HEX_W_RANGE[1] / 2 / px_m * 3, 0.15)
    acc = np.zeros(len(ps)); n = 0; F60 = []; F90 = []
    for x, y in sel:
        sub = idx[y:y + W, x:x + W]; v = camo[y:y + W, x:x + W]
        if mode == 'black':
            b = (sub == 2).astype(float); Pm = np.stack([1 - b, b], -1); nt = 2
        else:
            Pm = np.stack([(sub == t).astype(float) for t in range(3)], -1); nt = 3
        Lu = np.argmax(_up3(Pm), -1)
        Vu = _up3(v[..., None].astype(float))[..., 0] > 0.99
        th, w, yx = _edges(Lu, Vu, nt)
        if len(th) < 50:
            continue
        f60, f90, t0 = edge_fans(th, w)
        F60.append(f60); F90.append(f90)
        acc += _pitch_curve(th, w, yx, t0, ps); n += 1
    if not n:
        return dict(w_m=None, score=0.0, shares=shares, windows=0, f60=None, f90=None)
    acc /= n
    i = int(np.argmax(acc))
    return dict(w_m=round(float(2 * ps[i] / 3 * px_m), 4), score=round(float(acc[i]), 3), shares=shares, windows=n,
                f60=round(float(np.median(F60)), 3), f90=round(float(np.median(F90)), 3))


def stock_hex_index(img_top_down):
    """the stock FS-20 Navy Hex dump (rows top-down, 0-1 RGB) -> tone-index image (0 navy, 1 pale, 2 near-black, -1 the rest: greys,
    markings, the lower / unpainted islands) by k-means from LV.STOCK_HEX_SEEDS; and the three tone medians (0-1 RGB)."""
    lab, C = quantise(img_top_down[..., :3], LV.STOCK_HEX_SEEDS, iters=10)
    idx = np.where(lab <= 2, lab, -1)
    med = [np.median(img_top_down[..., :3][lab == t], axis=0) for t in range(3)]
    return idx, med


HEX_TONE_SLOTS = ('#273947', '#526669', '#181718')     # the stock tone medians: classify any Navy Hex colour (attempt-3 row incl.) to a slot


def tone_index(col, tol=None):
    """RGB (..., 3) -> nearest stock-tone slot (0 navy, 1 pale, 2 near-black); -1 where no slot lies within tol (max channel)."""
    pal = np.stack([hexc(h) for h in HEX_TONE_SLOTS])
    d = np.abs(np.asarray(col, F32)[..., None, :] - pal).max(-1)
    i = np.argmin(d, -1)
    if tol is not None:
        i = np.where(d.min(-1) <= tol, i, -1)
    return i


HEX_GRID_ROT = 17.0     # deg: our patches are sampled on a pixel grid turned 17 deg to the aircraft axes. The stock islands lie at arbitrary
                        # angles; a lattice exactly on the pixel axes (0 / 90 deg) aliases the pitch fit (synthetic 8.05-texel lattice:
                        # 0.078 m at 0 and 90 deg, 0.1196 m at 17 and 30 deg)


def grid_points(size_m, px_m, centre, z, rot_deg=HEX_GRID_ROT):
    n = int(round(size_m / px_m))
    a = (np.arange(n) + 0.5) * px_m - size_m / 2
    X, Y = np.meshgrid(a, a)
    c, s_ = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    P = np.stack([centre[0] + c * X.ravel() - s_ * Y.ravel(), centre[1] + s_ * X.ravel() + c * Y.ravel(), np.full(X.size, z)], -1).astype(F32)
    return P, n


def plane_hex_index(key, size_m=6.0, px_m=LV.HEX_TEXEL_M, z=0.137, centre=(1.3, -0.4), aa=None, rot_deg=HEX_GRID_ROT):
    """the scheme's pattern on a flat horizontal wing patch at px_m per pixel (grid turned rot_deg) -> tone-index image (nearest
    stock-tone slot)."""
    P, n = grid_points(size_m, px_m, centre, z, rot_deg)
    N = np.tile(np.array([[0, 0, 1]], F32), (len(P), 1))
    G = groups(np.array(['wing_mid_R'] * len(P)))
    col = pattern_aa(key, P, N, G, aa) if aa else pattern(key, P, N, G)
    return tone_index(col.reshape(n, n, 3))


def hex_plane_dirs(key, size_m=3.0, px_m=0.005):
    """fine-scale edge directions of the scheme's pattern (all tones) on a flat wing patch at 5 mm per pixel: (f60, f90)."""
    idx = plane_hex_index(key, size_m, px_m)
    th, w, _ = _edges(idx, np.ones(idx.shape, bool), 3)
    f60, f90, _ = edge_fans(th, w)
    return f60, f90


def resample_plan(pos, col, keep, px_m=LV.HEX_TEXEL_M, size_m=(11.0, 3.2), centre=(0.0, -0.35), rot_deg=HEX_GRID_ROT, reach=0.010):
    """baked texels (world pos, colour, keep mask) -> a plan-view (x, y) image at px_m per pixel on a grid turned rot_deg: each pixel takes
    the colour of the kept texel nearest its centre within `reach` (m), NaN elsewhere (the wing tops are flat to the plan view within the
    dihedral: 5.9 mm texels under 14.9 mm pixels)."""
    nx, ny = int(round(size_m[0] / px_m)), int(round(size_m[1] / px_m))
    c, s_ = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    P = pos[keep]; C = col[keep]
    dx, dy = P[:, 0] - centre[0], P[:, 1] - centre[1]
    gx = (c * dx + s_ * dy) / px_m + nx / 2; gy = (-s_ * dx + c * dy) / px_m + ny / 2      # grid coordinates (pixels)
    ix, iy = np.floor(gx).astype(np.int64), np.floor(gy).astype(np.int64)
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
    d = np.hypot(gx - ix - 0.5, gy - iy - 0.5) * px_m
    ok &= d <= reach
    cell = iy[ok] * nx + ix[ok]
    o = np.lexsort((d[ok], cell))
    cs = cell[o]
    first = np.r_[True, cs[1:] != cs[:-1]]
    img = np.full((ny * nx, 3), np.nan, F32)
    img[cs[first]] = C[ok][o][first]
    return img.reshape(ny, nx, 3)
