"""Me 262 generator: lifting surfaces (round R1). Wing (root stub, inner, outer, tip), tailplane, fin and their control surfaces.

Airfoil: NACA 00xx thickness law with a closed trailing edge on the spec chord line (LE / TE y and z per station, so incidence and
dihedral come from the table). A control surface cut-out is made by CLAMPING the section at the hinge fraction (all points aft of the
hinge collapse onto the hinge line) between two stations; a doubled station (full + clamped at the same span position) makes the
cut-out's side wall. Control surfaces are separate closed lofts from hinge + gap to the TE. All numbers pre-scale (me262_spec).
Deviations from design 4.3 (R1, documented in the report): flap_in starts at the root break (|x| 0.92, not 0.834) and stops at the
nacelle (1.75, not 1.859); flap_out starts outboard of the inner / outer break (2.67, not 2.473); the tip break is at |x| 5.90
(design 5.2) so no control surface spans a break line (the aileron would hang across a 5.2 break).
"""
import math
from mathutils import Vector as V
import me262_spec as S
from me262_geom import MB

NF = 12                        # points per airfoil side
GAP = 0.009 if S.R3_COVES else 0.005      # span-end gap of the control surfaces (pre-scale m; R3: 9 mm, R1 5 mm)
F_LIST = [(1 - math.cos(math.pi * i / NF)) / 2 for i in range(NF + 1)]      # 0 (LE) .. 1 (TE)

# wing break lines (|x|, pre-scale) and control cut-outs: (name, part, x0, x1, hinge fraction)
X_STUB_IN, X_ROOT, X_IO, X_TIP = 0.45, 0.90, 2.65, 5.90
CONTROLS = [('flap_in', 'wing_inner', 0.92, 1.71 if S.R3_COVES else 1.75, 0.72),   # R3: 40 mm off the nacelle (37 deg flap TE cleared it by < 0)
             ('flap_out', 'wing_outer', 2.67, 3.77, 0.75),
            ('aileron', 'wing_outer', 3.79, 5.88, 0.75)]
STAB_X_IN, ELEV = 0.10, (0.18, 1.75)
R8H = getattr(S, 'R8H_TIPS', False)
if R8H:                        # r8h (me262_spec R8H_TIPS): elevator ends at the reference 1.669, 15 cm fixed rounded tip outboard of it
    ELEV = (0.18, S.STAB_TIP_FIXED_X)
STAB_TIP_XS = [r[0] for r in S.STAB if r[0] > 1.700] if R8H else [1.8, 1.823]     # tip stations outboard of the 1.70 row
FIN_TOP_ZS = [r[0] for r in S.FIN if r[0] > 2.000] if R8H else []
R8H_FIX = R8H and getattr(S, 'R8H_TIP_FIX', False)       # r8h review fix (me262_spec R8H_TIP_FIX): 5 mm outer end gap + dark web, fuller tip law
GAP_OUT = S.ELEV_GAP_OUT if R8H_FIX else GAP              # elevator outer-end gap
TIP_LAW = S.STAB_TIP_LAW if R8H_FIX else None
FIN_NOSE_TOP_Z = 2.111         # r8h: the fin nose (ahead of the rudder hinge) closes here; the rudder rings run on to the 2.114 rim
FIN_ROWS = [(0.30, -4.300, -6.400, 0.200)] + list(S.FIN)
RUDDER_Z = (max(S.RUDDER_Z[0], 0.34), 2.095)   # R1 fix: full height (reference 0.321 .. 2.113); bottom clears the tail cone
                                               # (z 0.33), top stops just under the fin tip point (2.114)


def yt(f, t):
    f = min(max(f, 0.0), 1.0)
    return 5 * t * (0.2969 * math.sqrt(f) - 0.1260 * f - 0.3516 * f ** 2 + 0.2843 * f ** 3 - 0.1036 * f ** 4)


def tip_w(ax):
    """r8h review fix: weight of the fuller aft law on the fixed stab tip (0 at and inboard of the elevator's outer wall, 1 from x1)."""
    if TIP_LAW is None or ax <= ELEV[1] + 1e-9:
        return 0.0
    return min(max((ax - ELEV[1]) / (TIP_LAW[3] - ELEV[1]), 0.0), 1.0)


def yt_tip(f, t, w):
    """half-thickness / chord: NACA 00xx, blended (weight w) toward t/2 (1 - u^p)^q aft of fm (u = 0 at fm, 1 at the TE)."""
    n = yt(f, t)
    if w <= 0.0 or TIP_LAW is None:
        return n
    p, q, fm, _ = TIP_LAW
    f = min(max(f, 0.0), 1.0)
    if f <= fm:
        return n
    u = min((f - fm) / (1.0 - fm), 1.0)
    return (1.0 - w) * n + w * max(0.5 * t * (1.0 - u ** p) ** q, n)


def wing_sec(ax):
    """(y_LE, y_TE, z_LE, z_TE, t/c) at |x| = ax. r8h: the mesh follows WING_GEOM (measured rounded tip; aero table WING unchanged)."""
    return tuple(S.lin(getattr(S, 'WING_GEOM', S.WING), ax, c) for c in (1, 2, 3, 4, 5))


def chord_pt(le, te, f, thick, side):
    """le / te = (u, z) in the section plane (u = chordwise coordinate), thick = absolute half-thickness at f."""
    du, dz = te[0] - le[0], te[1] - le[1]
    L = math.hypot(du, dz) or 1e-9
    nu, nz = -dz / L, du / L                       # normal of the chord, +z-ish
    if nz < 0:
        nu, nz = -nu, -nz
    u = le[0] + du * f + side * thick * nu
    z = le[1] + dz * f + side * thick * nz
    return u, z


def cove_wall(L, tc, h):
    """R3: chord fraction of the wing's cove wall ahead of a hinge at fraction h (chord length L): the control surface's rounded nose
    (radius = its half-thickness at the hinge) plus the GAP_R3 gap sit between the wall and the hinge line."""
    return h - (yt(h, tc) * L + S.GAP_R3) / max(L, 1e-6)


NOSE_ARC = 7                   # interior points of the R3 rounded control-surface nose (constant ring size along the span)
NOSE_R = 0.94                  # nose radius / half-thickness at the hinge (a small step to the skin keeps the swept nose inside the shroud)


def section_uz(le, te, tc, h=None, f0=None, hinge=None, w=0.0):
    """closed ring in the (u, z) plane: TE upper -> LE -> TE lower. h: clamp at hinge fraction (R3: at the cove wall ahead of it).
    f0: control surface from f0 to TE (R1 flat nose). hinge (R3_COVES): control surface with a rounded nose centred on the hinge line.
    w (r8h review fix, full sections only): weight of the fuller aft tip law (yt_tip)."""
    L = math.hypot(te[0] - le[0], te[1] - le[1])
    pts = []
    if f0 is None and hinge is None:
        hc = h
        if h is not None and S.R3_COVES:
            hc = cove_wall(L, tc, h)
        ww = w if h is None else 0.0
        for f in reversed(F_LIST):
            ff = min(f, hc) if hc is not None else f
            pts.append(chord_pt(le, te, ff, yt_tip(ff, tc, ww) * L, +1))
        for f in F_LIST[1:]:
            ff = min(f, hc) if hc is not None else f
            pts.append(chord_pt(le, te, ff, yt_tip(ff, tc, ww) * L, -1))
        return pts
    if hinge is not None and S.R3_COVES:
        fs = [hinge + (1 - hinge) * (1 - math.cos(math.pi * i / 8)) / 2 for i in range(9)]       # hinge .. 1
        for f in reversed(fs):
            pts.append(chord_pt(le, te, f, yt(f, tc) * L, +1))
        du, dz = (te[0] - le[0]) / L, (te[1] - le[1]) / L
        nu, nz = -dz, du
        if nz < 0:
            nu, nz = -nu, -nz
        cu, cz = le[0] + du * hinge * L, le[1] + dz * hinge * L
        r = NOSE_R * yt(hinge, tc) * L
        for i in range(NOSE_ARC + 2):
            a = math.pi * i / (NOSE_ARC + 1)                     # 0 = top (+normal), pi/2 = forward (-chord), pi = bottom
            pts.append((cu + r * (math.cos(a) * nu - math.sin(a) * du), cz + r * (math.cos(a) * nz - math.sin(a) * dz)))
        for f in fs[:-1]:
            pts.append(chord_pt(le, te, f, yt(f, tc) * L, -1))
        return pts
    if f0 is None:
        f0 = hinge
    fs = [f0 + (1 - f0) * (1 - math.cos(math.pi * i / 8)) / 2 for i in range(9)]       # f0 .. 1
    for f in reversed(fs):
        pts.append(chord_pt(le, te, f, yt(f, tc) * L, +1))
    for f in fs[:-1]:
        pts.append(chord_pt(le, te, f, yt(f, tc) * L, -1))
    return pts


def shroud_uz(le, te, tc, h):
    """R3 hinge shroud in the (u, z) plane: a 3 mm strip on the lower side from just inside the cove wall to the hinge line, its top
    0.5 mm inside the wing's lower skin at the wall (the rounded nose, radius NOSE_R x the half-thickness at the hinge, sweeps above it).
    Looking down through the gap one sees the shroud, never the sky."""
    L = math.hypot(te[0] - le[0], te[1] - le[1])
    hw = cove_wall(L, tc, h)
    tw = yt(hw, tc) * L
    du, dz = (te[0] - le[0]) / L, (te[1] - le[1]) / L
    nu, nz = -dz, du
    if nz < 0:
        nu, nz = -nu, -nz
    out = []
    he = h - 0.7 * yt(h, tc)                       # ends 0.7 half-thicknesses ahead of the hinge: the skin aft of the hinge swings forward-
                                                   # down over it at full throw (37 deg flap) and must stay clear
    for f, off in ((hw - 0.006 / L, -(tw - 0.0005)), (he, -(tw - 0.0005)), (he, -(tw + 0.0025)), (hw - 0.006 / L, -(tw + 0.0025))):
        u = le[0] + du * f * L + nu * off; z = le[1] + dz * f * L + nz * off
        out.append((u, z))
    return out


def wing_ring(ax, side, h=None, f0=None, hinge=None):
    yle, yte, zle, zte, tc = wing_sec(ax)
    return [(side * ax, u, z) for u, z in section_uz((yle, zle), (yte, zte), tc, h, f0, hinge)]


def hinge_frac(ax, name):
    for n, part, a, b, h in CONTROLS:
        if n == name:
            return h
    return None


def clamp_at(ax):
    for n, part, a, b, h in CONTROLS:
        if a - 1e-9 <= ax <= b + 1e-9:
            return h
    return None


def wing_stations(x0, x1):
    base = [0.45, 0.6, 0.75, 0.9, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.3, 2.5, 2.65, 2.8, 3.0, 3.25, 3.5, 3.75, 4.0, 4.25, 4.5,
            4.75, 5.0, 5.25, 5.5, 5.7, 5.8, 5.9, 5.95, 6.0, 6.05, 6.1, 6.139]
    if R8H:                                        # r8h: every measured tip row is a station (rounded cap down to the rim)
        base = sorted(set(base) | {r[0] for r in S.WING_GEOM if r[0] > 6.0})
    cuts = {v for n, p, a, b, hh in CONTROLS for v in (a, b)}
    st = sorted({x for x in base if x0 - 1e-9 <= x <= x1 + 1e-9} | {x0, x1} | {x for x in cuts if x0 < x < x1})
    if S.R3_COVES:                                 # no plain station inside a slid end-rib wall (it would fold the skin)
        drop = set()
        for n, p, a, b, hh in CONTROLS:
            ea, eb = end_extent(n, 'a'), end_extent(n, 'b')
            drop |= {x for x in st if x not in cuts and x not in (x0, x1) and (a < x < a + ea + 0.03 or b - eb - 0.03 < x < b)}
        st = [x for x in st if x not in drop]
    out = []                                       # (ax, h)
    for x in st:
        h = clamp_at(x)
        edges = [(a, b, hh) for n, p, a, b, hh in CONTROLS]
        starts = [hh for a, b, hh in edges if abs(x - a) < 1e-9]
        ends = [hh for a, b, hh in edges if abs(x - b) < 1e-9]
        if starts and x > x0 + 1e-9:
            out += [(x, None), (x, starts[0])]
        elif ends and x < x1 - 1e-9:
            out += [(x, ends[0]), (x, None)]
        else:
            out.append((x, h))
    return out


def ctrl_hinge(name, side=-1):
    """hinge line of a wing control surface (pre-scale): point at its inner end and unit axis (as control_surface)."""
    for n, part, a, b, h in CONTROLS:
        if n == name:
            break
    pts = []
    for x in (a + GAP, b - GAP):
        yle, yte, zle, zte, _ = wing_sec(x)
        pts.append(V((side * x, yle + (yte - yle) * h, zle + (zte - zle) * h)))
    return pts[0], (pts[1] - pts[0]).normalized()


def _plane_x(anchor, ax, y, z):
    return anchor.x - (ax.y * (y - anchor.y) + ax.z * (z - anchor.z)) / ax.x


def end_plane(name, end, side=-1):
    """R3: the plane of a control surface's end rib (normal = hinge axis): through the hinge point at the end station, then slid along
    x so the whole end rib stays inside the cut-out span (inner end: no point inboard of a + GAP; outer end: none outboard of b - GAP).
    Returns (anchor, axis, slide extent) pre-scale; the surface's end rib and the wing's cut-out wall (GAP further out) use it."""
    for n, part, a, b, h in CONTROLS:
        if n == name:
            break
    p0, ax = ctrl_hinge(name, side)
    xe = a + GAP if end == 'a' else b - GAP
    t = (side * xe - p0.x) / ax.x
    q = p0 + ax * t
    ring = wing_ring(xe, side, None, h + GAP / max(wing_sec(xe)[0] - wing_sec(xe)[1], 0.1), h)
    xs = [side * _plane_x(q, ax, y, z) for x_, y, z in ring]
    slide = (xe - min(xs)) if end == 'a' else (xe - max(xs))       # |x| units
    q = V((q.x + side * slide, q.y, q.z))
    xs = [side * _plane_x(q, ax, y, z) for x_, y, z in ring]
    return q, ax, max(xs) - min(xs)


def hinge_plane(ring, x, name, side=-1, end='a', wall=False):
    """R3: put a ring into its end-rib plane (normal to the hinge axis, which carries the 6 deg dihedral and the hinge-line sweep), so
    the surface turns about the hinge without its end ribs leaving their planes (no end clipping at full throw). wall=True: the wing's
    cut-out wall, GAP outside the surface's end; only the part aft of the cove wall moves fully, ramped to zero 0.12 chord ahead of it."""
    if not S.R3_COVES:
        return ring
    q, ax, ext = end_plane(name, end, side)
    if not wall:
        return [(_plane_x(q, ax, y, z), y, z) for x_, y, z in ring]
    q = V((q.x - side * GAP if end == 'a' else q.x + side * GAP, q.y, q.z))
    for n, part, a, b, h in CONTROLS:
        if n == name:
            break
    yle, yte, zle, zte, tc = wing_sec(x)
    Lc = math.hypot(yle - yte, zle - zte)
    hw = cove_wall(Lc, tc, h)
    out = []
    for x_, y, z in ring:
        f = (yle - y) / max(yle - yte, 1e-6)
        w = min(max((f - (hw - 0.12)) / 0.12, 0.0), 1.0)
        out.append((x_ + w * (_plane_x(q, ax, y, z) - x_), y, z))
    return out


def end_extent(name, end, side=-1):
    return end_plane(name, end, side)[2] if S.R3_COVES else 0.0


def cut_name(x):
    for n, part, a, b, h in CONTROLS:
        if abs(x - a) < 1e-9 or abs(x - b) < 1e-9:
            return n
    return None


def wing_panel(x0, x1, side=-1):
    """one wing panel (pre-scale) as an open loft (both span ends open unless the ring collapses at the tip)."""
    mb = MB()
    rings = []
    for ax, h in wing_stations(x0, x1):
        rg = wing_ring(ax, side, h)
        cn = cut_name(ax)
        if cn and x0 + 1e-9 < ax < x1 - 1e-9:
            end = 'a' if any(n == cn and abs(ax - a) < 1e-9 for n, p, a, b, hh in CONTROLS) else 'b'
            rg = hinge_plane(rg, ax, cn, side, end, wall=True)
        rings.append(rg)
    mb.loft(rings, 'me262_skin')
    return mb


def control_surface(name, side=-1):
    for n, part, a, b, h in CONTROLS:
        if n == name:
            break
    xs = [a + GAP, b - GAP]
    lo, hi = xs[0] + end_extent(name, 'a', side) + 0.015, xs[1] - end_extent(name, 'b', side) - 0.015
    xs = [xs[0]] + [x for x in (0.9, 1.1, 1.3, 1.5, 2.8, 3.0, 3.25, 3.5, 4.0, 4.5, 5.0, 5.5, 5.8) if lo < x < hi] + [xs[1]]
    rings = [wing_ring(x, side, None, h + GAP / max(wing_sec(x)[0] - wing_sec(x)[1], 0.1), h) for x in xs]
    rings[0] = hinge_plane(rings[0], xs[0], name, side, 'a'); rings[-1] = hinge_plane(rings[-1], xs[-1], name, side, 'b')
    mb = MB()
    mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon')
    yle0, yte0, zle0, zte0, _ = wing_sec(xs[0]); yle1, yte1, zle1, zte1, _ = wing_sec(xs[1])
    p0 = V((side * xs[0], yle0 + (yte0 - yle0) * h, zle0 + (zte0 - zle0) * h))
    p1 = V((side * xs[1], yle1 + (yte1 - yle1) * h, zle1 + (zte1 - zle1) * h))
    return mb, p0, p1, part


# ----------------------------------------------------------------------------------------------------------------- tailplane
def stab_sec(ax):
    yle = S.lin(S.STAB, ax, 1); yte = S.lin(S.STAB, ax, 2); th = S.lin(S.STAB, ax, 3)
    return yle, yte, th


def stab_ring(ax, side, h=None, f0=None, hinge=None):
    yle, yte, th = stab_sec(ax)
    c = max(yle - yte, 1e-6)
    tc = th / c
    w = tip_w(ax) if (h is None and f0 is None and hinge is None) else 0.0
    return [(side * ax, u, z) for u, z in section_uz((yle, S.STAB_Z), (yte, S.STAB_Z), tc, h, f0, hinge, w)]


def stab_half(ax, f):
    """half-thickness (pre-scale m) of the stab skin at |x| = ax, chord fraction f (the law stab_ring uses for full sections)."""
    yle, yte, th = stab_sec(ax)
    c = max(yle - yte, 1e-6)
    return yt_tip(f, th / c, tip_w(ax)) * c


def elev_h(ax):
    yle, yte, th = stab_sec(ax)
    return min(max((yle - S.ELEVATOR_HINGE_Y) / max(yle - yte, 1e-6), 0.05), 0.95)


def stab_panel(side=-1):
    xs = [STAB_X_IN, 0.18, 0.18, 0.5, 0.8, 1.1, 1.4, 1.6, ELEV[1], ELEV[1]] + ([1.70] if R8H else []) + STAB_TIP_XS
    hs = [None, None, 'c', 'c', 'c', 'c', 'c', 'c', 'c'] + [None] * (len(xs) - 9)
    rings = [stab_ring(x, side, elev_h(x) if h == 'c' else None) for x, h in zip(xs, hs)]
    mb = MB(); mb.loft(rings, 'me262_skin')
    return mb


def elevator(side=-1):
    xs = [ELEV[0] + GAP, 0.5, 0.8, 1.1, 1.4, 1.6, ELEV[1] - GAP_OUT]
    rings = []
    for x in xs:
        yle, yte, th = stab_sec(x)
        rings.append(stab_ring(x, side, None, elev_h(x) + GAP / max(yle - yte, 0.1), elev_h(x)))
    mb = MB(); mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon')
    p0 = V((side * xs[0], S.ELEVATOR_HINGE_Y, S.STAB_Z)); p1 = V((side * xs[-1], S.ELEVATOR_HINGE_Y, S.STAB_Z))
    return mb, p0, p1


# ----------------------------------------------------------------------------------------------------------------- fin + rudder
def fin_sec(z):
    return S.lin(FIN_ROWS, z, 1), S.lin(FIN_ROWS, z, 2), S.lin(FIN_ROWS, z, 3)


def fin_ring(z, h=None, f0=None, hinge=None):
    yle, yte, th = fin_sec(z)
    c = max(yle - yte, 1e-6)
    pts = section_uz((yle, 0.0), (yte, 0.0), th / c, h, f0, hinge)
    return [(-w, u, z) for u, w in pts]           # section plane (u = y, w = x): 'upper' side = -x (left)


def rud_h(z):
    yle, yte, th = fin_sec(z)
    return min(max((yle - S.RUDDER_HINGE_Y) / max(yle - yte, 1e-6), 0.05), 0.95)


def fin_body():
    # R1 fix: the rudder cut-out runs to the fin tip (no fixed fin cap above the rudder); the fin is clamped at the hinge up to the top
    zs = [0.30, RUDDER_Z[0], RUDDER_Z[0], 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.06, RUDDER_Z[1], 2.114]
    if R8H:                                        # r8h: measured rounded top; the fin nose (ahead of the hinge) closes at 2.111 with a
        zs = zs[:11] + [z for z in FIN_TOP_ZS if z <= FIN_NOSE_TOP_Z]      # small cap, the rudder carries the top to the 2.114 rim
    hs = [None, None] + ['c'] * (len(zs) - 2)
    rings = [fin_ring(z, rud_h(z) if h == 'c' else None) for z, h in zip(zs, hs)]
    mb = MB(); mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon' if R8H else None)
    return mb


def rudder():
    zs = [RUDDER_Z[0] + GAP, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.06, RUDDER_Z[1] - GAP]
    if R8H:
        zs = zs[:9] + FIN_TOP_ZS
    rings = []
    for z in zs:
        yle, yte, th = fin_sec(z)
        rings.append(fin_ring(z, None, rud_h(z) + GAP / max(yle - yte, 0.1), rud_h(z)))
    mb = MB(); mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon')
    return mb, V((0, S.RUDDER_HINGE_Y, zs[0])), V((0, S.RUDDER_HINGE_Y, zs[-1]))


def wing_lower_upper(ax, y):
    """z of the wing lower / upper surface at (|x|, y) (pre-scale); None outside the chord."""
    yle, yte, zle, zte, tc = wing_sec(ax)
    if not (yte <= y <= yle):
        return None
    f = (yle - y) / (yle - yte)
    L = math.hypot(yle - yte, zle - zte)
    zc = zle + (zte - zle) * f
    t = yt(f, tc) * L
    return zc - t, zc + t


# ----------------------------------------------------------------------------------------------------------------- R3 hinge shrouds
# R4 exterior (r3_a defect 7): the skin-painted shrouds read as a light tan line through the gaps; dark matt from R4 reads as a gap
SHROUD_MAT = 'metal_dark' if getattr(S, 'R4_EXTERIOR', False) else 'me262_skin'


def _shroud_loft(rings3d):
    mb = MB()
    mb.loft(rings3d, SHROUD_MAT, cap0='ngon', cap1='ngon')
    return mb


def shroud(name, side=-1):
    """R3 hinge shroud under a wing control surface (flap_in / flap_out / aileron), the surface's span (pre-scale)."""
    for n, part, a, b, h in CONTROLS:
        if n == name:
            break
    lo, hi = a + GAP + end_extent(name, 'a', side) + 0.015, b - GAP - end_extent(name, 'b', side) - 0.015
    xs = [a + GAP] + [x for x in (0.9, 1.1, 1.3, 1.5, 2.8, 3.0, 3.25, 3.5, 4.0, 4.5, 5.0, 5.5, 5.8, (a + b) / 2) if lo < x < hi] + [b - GAP]
    xs = sorted(set(xs))
    rings = []
    for x in xs:
        yle, yte, zle, zte, tc = wing_sec(x)
        rings.append([(side * x, u, z) for u, z in shroud_uz((yle, zle), (yte, zte), tc, h)])
    rings[0] = hinge_plane(rings[0], xs[0], name, side, 'a'); rings[-1] = hinge_plane(rings[-1], xs[-1], name, side, 'b')
    return _shroud_loft(rings), part


def shroud_elevator(side=-1):
    xs = [ELEV[0] + 0.001, 0.5, 0.8, 1.1, 1.4, 1.6, ELEV[1] - 0.001]
    rings = []
    for x in xs:
        yle, yte, th = stab_sec(x)
        c = max(yle - yte, 1e-6)
        rings.append([(side * x, u, z) for u, z in shroud_uz((yle, S.STAB_Z), (yte, S.STAB_Z), th / c, elev_h(x))])
    mb = _shroud_loft(rings)
    if R8H_FIX:
        mb.extend(elev_end_web(side))
    return mb


def elev_end_web(side=-1):
    """r8h review fix: dark web on the stab chord plane in the elevator's outer-end slot (|x| from 1.2 mm outboard of the elevator's end
    rib to 3 mm inside the fixed tip's wall), from 2 mm ahead of the cove wall to 1.5 mm short of the trailing edge; 2 mm thick, thinned
    to 60 % of the local skin thickness near the TE so it never stands proud of the surfaces. The hinge axis is pure x, so the end rib
    never leaves its plane and the web is clear at every deflection; from above / below the slot shows the web, never the sky."""
    x0, x1 = side * (ELEV[1] - GAP_OUT + 0.0012), side * (ELEV[1] + 0.003)
    yle, yte, th = stab_sec(ELEV[1])
    c = max(yle - yte, 1e-6)
    hw = cove_wall(c, th / c, elev_h(ELEV[1]))
    fa, fb = hw - 0.002 / c, 1.0 - 0.0015 / c
    rings = []
    for k in range(9):
        f = fa + (fb - fa) * (1 - math.cos(math.pi * k / 8)) / 2 if k else fa
        y = yle - f * c
        hz = min(0.001, 0.6 * yt(f, th / c) * c)
        rings.append([(x0, y, S.STAB_Z - hz), (x1, y, S.STAB_Z - hz), (x1, y, S.STAB_Z + hz), (x0, y, S.STAB_Z + hz)])
    mb = MB()
    mb.loft(rings, SHROUD_MAT, cap0='ngon', cap1='ngon')
    return mb


def shroud_rudder():
    """the rudder's shroud lies on the fin's RIGHT side (section 'lower' side = +x, fin_ring's mapping)."""
    zs = [RUDDER_Z[0] + 0.001, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, RUDDER_Z[1] - 0.03]
    rings = []
    for z in zs:
        yle, yte, th = fin_sec(z)
        c = max(yle - yte, 1e-6)
        rings.append([(-w, u, z) for u, w in shroud_uz((yle, 0.0), (yte, 0.0), th / c, rud_h(z))])
    mb = _shroud_loft(rings)
    mb.extend(_shroud_loft([[(-x, y, z) for x, y, z in reversed(r)] for r in rings]))        # both sides of the fin (symmetric)
    return mb


# ================================================================================================= R4 slats (design 3.2, 14 R4)
# Separate closed leading-edge shells over the baked slat seams (upper f 0.13, lower f 0.05): one inboard of the nacelle on wing_inner
# (0.93 .. 1.90; me262_spec.SLAT_IN starts at 0.773, the root part ends at 0.90, so the slat stays on one part) and the outboard slat in
# two sections on wing_outer (2.69 .. 5.86; SLAT_OUT 2.50 .. 6.065 crosses the inner / outer and tip breaks). Modelled RETRACTED (flush,
# 4 mm proud of the skin like a real slat seam). Object frame: local X along the leading edge with +x component (both sides), local Z
# up, local Y chordwise forward; origin at the slat's upper trailing edge, mid-span. The ME262Cockpit plugin moves them (Unity local):
# position += travel x (0, -sin dip, cos dip), rotation x AngleAxis(+deg, X) = nose down (design 3.2: ~0.11 m; 6 deg here, see below).
SLATS = [('slat_in', 'wing_inner', 0.93, 1.90), ('slat_out1', 'wing_outer', 2.69, 4.25), ('slat_out2', 'wing_outer', 4.29, 5.86)]
if getattr(S, 'R4A_ART', False):     # R4a review item 5: the 40 mm break between the outer sections read as a notch -> a 10 mm break
    SLATS = [('slat_in', 'wing_inner', 0.93, 1.90), ('slat_out1', 'wing_outer', 2.69, 4.265), ('slat_out2', 'wing_outer', 4.275, 5.86)]
SLAT_F = (0.13, 0.05)
SLAT_OFF = 0.004
SLAT_TRAVEL, SLAT_DIP_DEG, SLAT_DEG = 0.11, 5.0, 6.0      # pre-scale m, travel direction below the chord (deg), nose-down rotation (deg)
# R4 decision (differs from design 3.2's 10-12 deg): our wing keeps its full leading edge under the slat (no recessed nose), so a 12 deg
# nose-down turn about the slat's upper trailing edge swings its lower arm into the skin (model check); 0.11 m along the chord 5 deg down
# + 6 deg nose down opens a visible slot all along and stays clear (check row 'R4 slats').


def slat_ring(ax, side, off_out=SLAT_OFF, off_in=0.0006, n=8):
    yle, yte, zle, zte, tc = wing_sec(ax)
    le, te = (yle, zle), (yte, zte)
    Lc = math.hypot(te[0] - le[0], te[1] - le[1])
    fu = [SLAT_F[0] * (1 - math.cos(math.pi / 2 * k / n)) for k in range(n, 0, -1)]
    fl = [SLAT_F[1] * (1 - math.cos(math.pi / 2 * k / n)) for k in range(1, n + 1)]

    def pt(f, off, s):
        return chord_pt(le, te, f, yt(f, tc) * Lc + off, s)
    outer = [pt(f, off_out, +1) for f in fu] + [chord_pt(le, te, -off_out / Lc, 0.0, +1)] + [pt(f, off_out, -1) for f in fl]
    inner = [pt(f, off_in, -1) for f in reversed(fl)] + [chord_pt(le, te, -off_in / Lc, 0.0, +1)] + [pt(f, off_in, +1) for f in reversed(fu)]
    return [(side * ax, u, z) for u, z in outer + inner]


def slat(name, side=-1, n_span=8):
    """(MB, origin pre-scale, (x, y, z) local axes as tuples) of slat `name` on `side`."""
    from mathutils import Vector as Vv
    a, b = [(x0, x1) for n, p, x0, x1 in SLATS if n == name][0]
    mb = MB()
    rings = [slat_ring(a + (b - a) * i / n_span, side) for i in range(n_span + 1)]
    if getattr(S, 'R4A_ART', False):
        # R4a review item 5: the slat section is a thin C-shaped crescent; its ngon end caps triangulated across the hollow (the hook-shaped
        # sliver at the break). Strip caps: quads between the outer arc and the inner arc (outer[i] faces inner[2n - i]).
        ids = mb.loft(rings, 'me262_skin')
        for ring_, rev in ((ids[0], True), (ids[-1], False)):
            m_ = len(ring_) // 2
            o_, in_ = ring_[:m_], ring_[m_:]
            for i in range(m_ - 1):
                q = (o_[i], o_[i + 1], in_[m_ - 2 - i], in_[m_ - 1 - i])
                mb.face(q if rev else tuple(reversed(q)), 'me262_skin')
    else:
        mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon')
    def le_pt(ax):
        yle, yte, zle, zte, tc = wing_sec(ax)
        return Vv((side * ax, yle, zle))
    X = (le_pt(b) - le_pt(a)).normalized()
    if X.x < 0:
        X = -X
    Z = Vv((0, 0, 1)); Z = (Z - X * Z.dot(X)).normalized()
    Y = Z.cross(X)
    am = (a + b) / 2
    yle, yte, zle, zte, tc = wing_sec(am)
    Lc = math.hypot(yte - yle, zte - zle)
    u, z = chord_pt((yle, zle), (yte, zte), SLAT_F[0], yt(SLAT_F[0], tc) * Lc + SLAT_OFF, +1)
    return mb, (side * am, u, z), (tuple(X), tuple(Y), tuple(Z))
