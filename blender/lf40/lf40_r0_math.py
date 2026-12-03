"""LF-40 round 0: the measurement maths, pure python + numpy (no bpy), so the stub tests can run it on synthetic cases.

Frames: our Blender frame (x right, y forward, z up), metres.

  rise_weight(y, prof)            apex-rise weight 0..1 along the canopy (smoothstep or trapstep ramps)
  rise_amounts(Y, dz, prof, apex) the apex rise per station: dz * w(y), or for a 'level' profile (attempt 3) the rise that brings the
                                  top line up to one level H = apex(y_ref) + dz, blended in / out by the trap weight
  clean_foot(...)                 the canopy foot table without outliers (foot near / above the apex), then max / mean smoothed
  open_gap(...) / pick_slide(...) the open hood's aft arch above the rear glazing at a slide, and the longest slide within a limit
  frame_overlaps(...) / free_rail_ends(...)  frame checks on a component table (attempt 3, review: doubled bows, orphaned rails)
  flare_theta(...)                the hood-extension flare by angle (R0 fix-up: more at the sides, where the slid hood passes closest)
  glass_bow_fails(rows, margin)   bows whose glass comes within `margin` of (or through) the bow's outer surface (R0 fix-up)
  bow_push(...)                   how far each bow vertex moves out so the bow's outer surface clears its glass by a target
  rail_step(a, b)                 step between two rail cross-sections (centre offset and size change), mm
  thicken_weight(r, r_in, r_out)  share of a bow's outward move a vertex takes (0 inner face, 1 outer face; R0 fix-up 2)
  follow_map(x, dz, th, rs, rd)   a point moved to the same angle and height over another glass (rail continuations, R0 fix-up 2)
  cover(r, b_in, b_out)           how far a rail end stands inboard / outboard of its bow's faces (R0 fix-up 2)
  top_line_slopes(...)            the raised top line's steepest rise / fall going aft (the "hump" check)
  raise_points(P, dz, prof, ...)  the canopy-raise deformation: height above the sill plane scaled so the apex rises by dz * w(y)
  min_rise(clear_fn, need, ...)   bisection for the smallest dz with clear_fn(dz) >= need (None if not reachable)
  ground_plane(main_pts, tail_pts)  3-point ground line (y, z) tangent to the lowest wheel points
  height_above(p, plane)          signed height of points above that ground line
  disc_depth_fraction(...)        fraction of the prop disc seen from a camera beyond the near-clip depth
  row_gap(aft_y_by_r, fwd_y_by_r) min fore-aft gap between two blade rows binned by radius
  max_core_radius(...)            largest twin-core radius at +-x0 that keeps a clearance to a cowl inner radius and to each other
"""
import math
import numpy as np


def smoothstep(a, b, t):
    if b == a:
        return 1.0 if t >= b else 0.0
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def trapstep(a, b, t, e=0.2):
    """C1 ramp 0 -> 1 from a to b with a trapezoidal slope: the slope rises linearly over the first e of the span, is constant, and
    falls to 0 over the last e. Peak slope = 1 / (1 - e) of the mean (smoothstep: 1.5), so the same rise over the same span has
    the gentlest steepest part a C1 ramp can have for that easing length."""
    if b == a:
        return 1.0 if t >= b else 0.0
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    v = 1.0 / (1.0 - e)
    if u < e:
        return v * u * u / (2 * e)
    if u <= 1 - e:
        return v * (u - e / 2)
    q = 1 - u
    return 1.0 - v * q * q / (2 * e)


def rise_weight(y, prof):
    """prof = (y_front0, y_front1, y_rear1, y_rear0[, shape]) with y_front0 > y_front1 >= y_rear1 > y_rear0 (y forward positive):
    0 forward of y_front0, ramps to 1 by y_front1, 1 down to y_rear1, ramps to 0 by y_rear0. shape 'smooth' (default, smoothstep)
    or 'trap' (trapstep, the gentler C1 ramp)."""
    f0, f1, r1, r0 = prof[:4]
    step = trapstep if (len(prof) > 4 and prof[4] in ('trap', 'level')) else smoothstep
    if y >= f0 or y <= r0:
        return 0.0
    if y > f1:
        return step(f0, f1, y) if f0 != f1 else 1.0
    if y >= r1:
        return 1.0
    return 1.0 - step(r1, r0, y)


def top_line_slopes(ys, apex, dz, prof, y_from, y_to, base=0.10):
    """the canopy top line (apex z per station, ys descending = nose first) raised by dz * w(y), between y_from and y_to (y_from >
    y_to). Slope going aft, in degrees, measured over a `base`-metre chord (so 25 mm station noise does not read as a kink).
    Returns (max rising slope deg, its y, max falling slope deg (negative), its y, max slope added to the unraised line deg, over the
    chords where the raised line rises; 0 if it never rises)."""
    ys = np.asarray(ys, float)
    z0 = np.asarray(apex, float)
    z = z0 + rise_amounts(ys, dz, prof, (ys, z0))
    yy = np.arange(y_from, y_to - 1e-9, -0.025)
    zz = interp_desc(yy, ys, z)
    zo = interp_desc(yy, ys, z0)
    best_up, best_dn, added = (-90.0, None), (90.0, None), 0.0
    n = max(1, int(round(base / 0.025)))
    for i in range(len(yy) - n):
        a = math.degrees(math.atan2(zz[i + n] - zz[i], yy[i] - yy[i + n]))
        ao = math.degrees(math.atan2(zo[i + n] - zo[i], yy[i] - yy[i + n]))
        ym = 0.5 * (yy[i] + yy[i + n])
        if a > 0.0:
            added = max(added, a - ao)        # attempt 3: a hump is the raised line RISING; flattening an A6M2 dip (a level top) is not
        if a > best_up[0]:
            best_up = (a, ym)
        if a < best_dn[0]:
            best_dn = (a, ym)
    return round(best_up[0], 2), round(float(best_up[1]), 3), round(best_dn[0], 2), round(float(best_dn[1]), 3), round(added, 2)


def rise_weights(Y, prof):
    return np.array([rise_weight(float(y), prof) for y in np.asarray(Y, float)])


def is_level(prof):
    return len(prof) > 4 and prof[4] == 'level'


def rise_amounts(Y, dz, prof, apex_tab=None, level_h=None):
    """apex rise per station y. Plain profiles: dz * w(y). 'level' profiles (f0, f1, r1, r0, 'level', y_ref): the raised top line is
    the blend T = A + (H - A) w with H = A(y_ref) + dz, i.e. one level top over the plateau (the A6M2 crown at -0.65 is raised only
    up to that level, not by the full dz), ramped in / out by the trap weight. dz is the rise at y_ref either way. level_h overrides
    H (a piece whose own apex differs from the table, e.g. the scaled hood extension, still reaches the same level)."""
    Y = np.asarray(Y, float)
    w = rise_weights(Y, prof)
    if not is_level(prof):
        return dz * w
    if apex_tab is None:
        raise ValueError('a level profile needs the apex table')
    A = interp_desc(Y, *apex_tab)
    H = float(interp_desc(np.array([prof[5]]), *apex_tab)[0]) + dz if level_h is None else level_h
    return np.maximum(H - A, 0.0) * w


def interp_desc(y, tab_y, tab_v):
    """np.interp for a table given with y descending (nose first), clamped at the ends."""
    ty = np.asarray(tab_y, float)[::-1]
    tv = np.asarray(tab_v, float)[::-1]
    return np.interp(y, ty, tv)


LIFT_BAND = 0.07       # attempt 3: the lift law stretches only the lowest 0.07 m of glass above the foot; everything above moves up whole
                       # (attempt 2 stretched the lowest 35 % of the section, 0.11-0.14 m, which bent the mid-height rails with the
                       # level profile: the A6M2 rails then rose going aft and stepped at the hood aft bow)


def raise_points(P, dz, prof, base_tab, apex_tab, mode='scale', k=0.35, level_h=None, band=None):
    """P (N,3). base_tab / apex_tab = (ys descending, z) of the canopy base line (glazing foot on the body) and the apex line.
    The base line stays where it meets the body; points below it are unchanged; the apex rises by dz * w(y).
      mode 'scale': z' = base + (z - base) * (1 + dz w / (apex - base))  (section scaled vertically, same shape, narrower near the top
                    for the same height: the tumblehome grows with the rise)
      mode 'lift':  z' = z + dz w s(z), s = smoothstep from the base to base + k (apex - base) (or to base + band when band is
                    given): the lower band of the side glass stretches, the section above it moves up rigidly (same width at every
                    height above the band)."""
    P = np.array(P, float)
    out = P.copy()
    if dz == 0:
        return out
    y, z = P[:, 1], P[:, 2]
    base = interp_desc(y, *base_tab)
    apex = interp_desc(y, *apex_tab)
    r = rise_amounts(y, dz, prof, apex_tab, level_h)
    sel = (z > base) & (r > 0)
    h = np.maximum(apex - base, 1e-3)
    if mode == 'scale':
        out[sel, 2] = base[sel] + (z[sel] - base[sel]) * (1.0 + r[sel] / h[sel])
    elif mode == 'lift':
        u = np.clip((z[sel] - base[sel]) / (band if band else k * h[sel]), 0.0, 1.0)
        out[sel, 2] = z[sel] + r[sel] * u * u * (3 - 2 * u)
    else:
        raise ValueError(mode)
    return out


HOOD_FLARE = 0.025     # attempt 3: the hood extension flares out by up to 2.5 % at its aft bow, so the open hood passes over the fixed
                       # rear front bow and rails at every slide (with the plain junction scale they poke 3-8 mm through at 2-7 cm)


def flare(y, split_y, aft_y, f=HOOD_FLARE):
    """extra radial scale of the hood extension at station y: 1 at the A6M2 split (seamless with the hood), 1 + f at the aft bow."""
    t = np.clip((split_y - np.asarray(y, float)) / (split_y - aft_y), 0.0, 1.0)
    return 1.0 + f * t


HOOD_FLARE_SIDE = 0.045    # R0 fix-up: the flare at the sides (theta 0 / 180). The rear front bow now sits ON its glass (no 1.5 % inset,
                           # review of b916652), so the slid hood needs that much more room at the sides, where it passes closest; the
                           # top keeps 2.5 % (the hood top line and the open gap are unchanged)


def flare_theta(y, theta, split_y, aft_y, f_top=HOOD_FLARE, f_side=HOOD_FLARE_SIDE):
    """flare(y) with the amount blended by angle theta (rad, 0 = right, pi/2 = up): f_top at the top, f_side at the sides (cos^2)."""
    c2 = np.cos(np.asarray(theta, float)) ** 2
    return flare(y, split_y, aft_y, f=f_top + (f_side - f_top) * c2)


def glass_bow_fails(rows, margin):
    """rows: per bow {name, min_clear_rays_m, min_clear_verts_m, n_rays, n_verts} (clearance = bow outer surface radius - glass outer
    radius at the same station and angle, inside the bow's y span; None when that bow has no glass of its own layer / group in its
    span). Returns the names whose glass comes within `margin` of the bow's outer surface or breaks through it."""
    out = []
    for r in rows:
        for k in ('min_clear_rays_m', 'min_clear_verts_m'):
            v = r.get(k)
            if v is not None and v < margin:
                out.append(r['name'])
                break
    return out


def bow_push(r_bow, r_glass, target):
    """per vertex: the outward move (m, >= 0) that brings the bow's outer surface (r_bow, at the vertex's station and angle) to
    target above the highest glass in the bow's span at that angle (r_glass; nan = no glass there: no move)."""
    rb = np.asarray(r_bow, float)
    rg = np.asarray(r_glass, float)
    d = np.where(np.isnan(rg) | np.isnan(rb), 0.0, rg + target - rb)
    return np.maximum(d, 0.0)


def thicken_weight(r, r_in, r_out):
    """R0 fix-up 2 (review of ef797df: shifting a whole bow out moved its inner face off the rails that butt into it). How much of the
    bow's outward move a vertex at radius r takes: 0 on the inner face (r_in), 1 on the outer face (r_out), smooth between (the
    rounded edges stretch). A vertex whose rays miss the bow takes the full move only if it is on the outer face."""
    if r_in is None or r_out is None or r_out - r_in < 1e-6:
        return 1.0 if (r_out is not None and r >= r_out - 1e-3) else 0.0
    u = min(max((r - r_in) / (r_out - r_in), 0.0), 1.0)
    return u * u * (3 - 2 * u)


def foot_fade(t, t_fade):
    """R0 fix-up 3 (review of 4b0ff2a: the thickened end bow stood out over the sill rail at its foot, a two-level foot, the rail no
    longer meeting it as on the A6M2). Share of a bow's outward thickening at arch angle t (rad, 0 = right foot, pi = left foot):
    0 at both feet, 1 from t_fade up, smoothstep between; mirror-symmetric (f(t) == f(pi - t))."""
    u = min(max(min(t, math.pi - t) / t_fade, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def sym_deficit(dfc):
    """R0 fix-up 3 (review: left / right asymmetry of the thickened bows): a per-angle deficit on a grid symmetric about 90 deg made
    mirror-symmetric by taking the larger of each angle and its mirror (the bow then moves the same on both sides)."""
    d = np.asarray(dfc, float)
    return np.maximum(d, d[::-1])


def band_map(r, r0, r1, lo, hi):
    """R0 fix-up 3 (review of 4b0ff2a: the per-vertex clamp crumpled the rail ends into the bow faces). The whole cross-section of a
    rail, radial extent r0..r1 on one ray, mapped affinely into the bow's band lo..hi: shifted in if it fits, shifted and compressed if
    it is thicker than the band. Returns the mapped radius (the section keeps its shape, no vertex is clamped on its own)."""
    w, wb = r1 - r0, hi - lo
    if wb <= 0 or w <= 0:
        return r
    if w <= wb:
        t0 = min(max(r0, lo), hi - w)
        return r - r0 + t0
    return lo + (r - r0) * wb / w


def second_diff_max(h, step):
    """largest |h(i+1) - 2 h(i) + h(i-1)| of a profile sampled every `step` (same units as h); nan samples skipped."""
    h = np.asarray(h, float)
    d = h[2:] - 2 * h[1:-1] + h[:-2]
    d = d[~np.isnan(d)]
    return float(np.abs(d).max()) if len(d) else 0.0


def monotone_breaks(h, tol):
    """how many sample steps run against the profile's overall direction by more than tol (a dip before a rise, a lump)."""
    h = np.asarray(h, float)
    h = h[~np.isnan(h)]
    if len(h) < 3:
        return 0
    dh = np.diff(h)
    sgn = np.sign(h[-1] - h[0]) or 1.0
    return int((dh * sgn < -tol).sum())


def follow_map(x, dz, th, r_src, r_dst):
    """R0 fix-up 2: a point at (x, dz) from a polar origin, sitting at height (r - r_src(theta)) over a glass of outer radius
    r_src(theta), moved to the same angle and the same height over another glass r_dst(theta) (th: the angle table, rad).
    Returns (x', dz')."""
    t = math.atan2(dz, x)
    r = math.hypot(x, dz)
    rs = float(np.interp(t, th, r_src))
    rd = float(np.interp(t, th, r_dst))
    r2 = rd + (r - rs)
    return r2 * math.cos(t), r2 * math.sin(t)


def cover(rail_r, bow_in, bow_out):
    """R0 fix-up 2: a rail end inside its bow, per sample (rail point radius, the bow's inner and outer radius on the same ray). Returns
    (stick_in_m, stick_out_m): how far the rail stands inboard of the bow's inner face (seen from the cockpit) and outboard of its
    outer face (seen from outside); <= 0 = covered. Samples whose ray misses the bow are skipped."""
    si, so = -9.0, -9.0
    for r, a, b in zip(rail_r, bow_in, bow_out):
        if a is None or b is None:
            continue
        si = max(si, a - r)
        so = max(so, r - b)
    return si, so


def rail_step(a, b):
    """a, b: cross-section points (n x 2: x, z) of two rails meeting end to end. Returns (centre offset mm, max size change mm) of
    their bounding boxes."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ca, cb = 0.5 * (a.min(0) + a.max(0)), 0.5 * (b.min(0) + b.max(0))
    sa, sb = a.max(0) - a.min(0), b.max(0) - b.min(0)
    return float(np.linalg.norm(ca - cb) * 1000), float(np.abs(sa - sb).max() * 1000)


def clean_foot(foot, apex, min_h=0.10, r_max=2, r_mean=2):
    """the canopy foot (lift-law base) per station, cleaned (attempt 3, review point 7 "windscreen rear bow kinked"): a station whose
    foot is within min_h of the apex (a sample that caught only a frame or the coaming) is an outlier, replaced by interpolation
    between good neighbours; then a running max over +-r_max stations (the sill band never thins at a bow) and a running mean over
    +-r_mean (r_mean <= r_max, so every value stays >= the cleaned raw foot: the sill bands are never stretched). Attempt 2 had the
    foot at 0.866, above the apex, at y 0.05..-0.05 and a 38 mm step under the windscreen rear bow (-0.249); the lift law then
    stretched that bow from its foot (the kink). Returns (foot, number of outlier stations)."""
    f = np.array(foot, float)
    a = np.array(apex, float)
    bad = f > a - min_h
    if bad.all():
        raise ValueError('no usable foot station')
    idx = np.arange(len(f))
    f = np.where(bad, np.interp(idx, idx[~bad], f[~bad]), f)
    mx = np.array([f[max(0, i - r_max):i + r_max + 1].max() for i in idx])
    out = np.array([mx[max(0, i - r_mean):i + r_mean + 1].mean() for i in idx])
    return out, int(bad.sum())


def open_gap(top_hood, top_rear, y_aft, slide):
    """the open hood's aft arch above the rear glazing (review point 5): top_hood(y) / top_rear(y) are callables (raised top lines of
    the hood shell and of the fixed rear glazing); the hood's aft arch at y_aft slides to y_aft - slide."""
    return float(top_hood(y_aft) - top_rear(y_aft - slide))


def pick_slide(gap_fn, limit, slides=tuple(round(0.50 - 0.025 * i, 3) for i in range(13))):
    """the longest slide (from the list) whose open gap <= limit; None if even the shortest is over the limit."""
    for s in sorted(slides, reverse=True):
        if gap_fn(s) <= limit + 1e-9:
            return s
    return None


def frame_overlaps(frames, y_lo, y_hi, min_gap=0.003):
    """frames: list of dicts {name, layer, group, kind, y0, y1} (y0 < y1). In the window y_lo..y_hi, per layer: the bows of the hood
    group and of the fixed group. Returns the problems: not exactly one hood bow and one fixed bow per layer, or two bows of a layer
    closer than min_gap in y (overlapping spans = doubled / clipping frames)."""
    out = []
    for layer in sorted({f['layer'] for f in frames}):
        bows = [f for f in frames if f['layer'] == layer and f['kind'] == 'bow' and f['y1'] >= y_lo and f['y0'] <= y_hi]
        nh = sum(f['group'] == 'hood' for f in bows)
        nf = sum(f['group'] == 'fixed' for f in bows)
        if nh != 1 or nf != 1:
            out.append((layer, 'count', nh, nf))
        for i in range(len(bows)):
            for j in range(i + 1, len(bows)):
                a, b = bows[i], bows[j]
                gap = max(a['y0'], b['y0']) - min(a['y1'], b['y1'])
                if gap < min_gap:
                    out.append((layer, 'overlap', a.get('name'), b.get('name'), round(gap * 1000, 1)))
    return out


def free_rail_ends(frames, tol=0.002):
    """every rail end (y0 and y1 of a 'rail') must lie inside the y span (+-tol) of a bow of the same layer AND group (a hood rail
    ends on a hood bow, a fixed rail on a fixed bow). Returns the free ends [(name, 'y0' | 'y1', y)]."""
    out = []
    for f in frames:
        if f['kind'] != 'rail':
            continue
        bows = [b for b in frames if b['kind'] == 'bow' and b['layer'] == f['layer'] and b['group'] == f['group']]
        for end in ('y0', 'y1'):
            y = f[end]
            if not any(b['y0'] - tol <= y <= b['y1'] + tol for b in bows):
                out.append((f.get('name'), end, round(y, 4)))
    return out


def min_rise(clear_fn, need, lo=0.0, hi=0.30, tol=0.001):
    """smallest dz in [lo, hi] with clear_fn(dz) >= need (clear_fn non-decreasing in dz); None if hi is not enough."""
    if clear_fn(lo) >= need:
        return lo
    if clear_fn(hi) < need:
        return None
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if clear_fn(mid) >= need:
            hi = mid
        else:
            lo = mid
    return hi


def ground_plane(main_pts, tail_pts):
    """main_pts / tail_pts: (N,3) points of the main wheels / tail wheel. Returns (a, b) of the ground line z = a + b * y in the
    3-point attitude: the line under all points touching the lowest points (support line of the (y, z) projection)."""
    M = np.asarray(main_pts, float)[:, 1:]
    T = np.asarray(tail_pts, float)[:, 1:]
    A = np.vstack([M, T])
    for (ym, zm) in M[np.argsort(M[:, 1])[:60]]:
        for (yt, zt) in T[np.argsort(T[:, 1])[:60]]:
            if abs(ym - yt) < 1e-6:
                continue
            b = (zm - zt) / (ym - yt)
            a = zm - b * ym
            if (A[:, 1] >= a + b * A[:, 0] - 1e-7).all():
                return (a, b)       # the common lower tangent (unique when the lowest points are in the candidate lists)
    raise ValueError('no support line')


def three_point_deg(plane):
    return math.degrees(math.atan(-plane[1]))


def height_above(P, plane):
    """signed height of points P (N,3) above the ground line, measured perpendicular to it."""
    a, b = plane
    P = np.asarray(P, float)
    return (P[:, 2] - (a + b * P[:, 1])) / math.sqrt(1 + b * b)


def disc_depth_fraction(cam, axis_c, plane_ys, r_in, r_out, near, view_dirs):
    """cam (3,), axis_c (x, z) of the prop axis (axis along +y), disc planes at plane_ys (one per row), annulus r_in..r_out.
    For every view direction (unit (N,3)) that hits a disc annulus, the depth along the ray to the nearest hit.
    Returns (n_hit, n_beyond_near, worst depth): n_beyond_near = rays whose first disc hit lies beyond the near plane
    (that part of the disc is drawn by the camera)."""
    cam = np.asarray(cam, float)
    D = np.asarray(view_dirs, float)
    n_hit = n_far = 0
    worst = 0.0
    for d in D:
        best = None
        for py in plane_ys:
            if d[1] <= 1e-9:
                continue
            t = (py - cam[1]) / d[1]
            if t <= 0:
                continue
            p = cam + t * d
            r = math.hypot(p[0] - axis_c[0], p[2] - axis_c[1])
            if r_in <= r <= r_out and (best is None or t < best):
                best = t
        if best is not None:
            n_hit += 1
            worst = max(worst, best)
            if best > near:
                n_far += 1
    return n_hit, n_far, worst


def cone_dirs(axis, half_deg, n=2000, seed=1):
    """n unit directions uniformly inside a cone of half angle half_deg about axis (deterministic)."""
    rng = np.random.default_rng(seed)
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    c = math.cos(math.radians(half_deg))
    z = rng.uniform(c, 1.0, n)
    phi = rng.uniform(0, 2 * math.pi, n)
    s = np.sqrt(1 - z * z)
    local = np.stack([s * np.cos(phi), s * np.sin(phi), z], 1)
    # rotate +z to axis
    zax = np.array([0, 0, 1.0])
    v = np.cross(zax, axis)
    sn, cs = np.linalg.norm(v), float(zax @ axis)
    if sn < 1e-12:
        return local if cs > 0 else -local
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    Rm = np.eye(3) + vx + vx @ vx * ((1 - cs) / sn ** 2)
    return local @ Rm.T


def row_gap(aft, fwd):
    """aft / fwd: dict radius_bin -> (y_min, y_max) of each blade row. Returns (min gap fwd.y_min - aft.y_max, bin)."""
    best = None
    for r in aft:
        if r in fwd:
            g = fwd[r][0] - aft[r][1]
            if best is None or g < best[0]:
                best = (g, r)
    return best


def max_core_radius(x0, r_cowl_in, clear_wall, clear_mid):
    """two cylinders at x = +-x0 on the cowl axis inside a cowl of inner radius r_cowl_in (concentric): largest r with
    x0 + r + clear_wall <= r_cowl_in and 2 (x0 - r) >= clear_mid."""
    return max(0.0, min(r_cowl_in - clear_wall - x0, x0 - clear_mid / 2))
