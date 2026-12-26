"""Me 262 generator: R5 internals and damage (docs/me262_design.md 11, 14 R5; flag me262_spec.R5_INTERNALS). Pre-scale numbers, own geometry.

Rules carried over from the earlier aircraft (memory airframe-build-lessons / multipart-wing-joint-solver; A6M2 r8o open break ends):
  - nothing in a break plane: end frames / end ribs stand R5_SETBACK / R5_RIB_SETBACK inside the plane and are OPEN (no disc, no cap);
    spars and longerons end R5_STUB short of the plane (blender/breakface_r8o_checks C1 / C6 / C10 / C11 hold on every end)
  - seam backing (C8): inner-skin faces within 25 mm of a break plane turn metal_dark, and a dark band 4.6-5.4 mm under the outer skin
    runs from 0.5 to 25 mm inside every break end; each half belongs to its own part, so it leaves with that part
  - every internal touches its part (frames / cradles / straps / mounts reach the inner skin): nothing floats
  - the livery atlas is untouched: no new face carries the skin material (the R4b skin hash is checked)
Geometry pieces return MB builders; the bpy helpers (darken_inner, seam_band, inner_shell) work on built objects in world space.
"""
import math
from me262_geom import MB, box, cylinder, dedupe
from me262_details import tube
import me262_spec as S
import me262_fuselage as FU
import me262_nacelle as NA
import me262_wing as W
from me262_wing import wing_ring, wing_sec, wing_lower_upper, clamp_at, X_ROOT, X_IO, X_TIP
from me262_gear import skin_bottom
import me262_internals as IN

ST, TK = 'structure', 'tank'
SB, RSB, STUB = S.R5_SETBACK, S.R5_RIB_SETBACK, S.R5_STUB
X_TIP_END = 6.139
TANKS = []          # (name, part, y0, y1, litres) of every cell (contract r5.tanks)


def mats_of(mb, first=None):
    out = [] if first is None else [first]
    for m in mb.m:
        if m not in out:
            out.append(m)
    return out


# ================================================================================================= fuselage structure
def frame(mb, y, depth=0.030, w=0.016, m=ST, off=0.008):
    """open fuselage frame (annulus following the skin section) centred on y: no disc in any plane."""
    r = FU.body_row(y)
    c = (0.0, r['zw'])
    base = dedupe(FU.ring(y))
    o = IN._inset(base, c, off); i = IN._inset(base, c, off + depth)
    rings = [[(po[0], y + w / 2, po[2]), (pi[0], y + w / 2, pi[2]), (pi[0], y - w / 2, pi[2]), (po[0], y - w / 2, po[2])] for po, pi in zip(o, i)]
    mb.loft(rings, m, wrap=True)


def longeron(mb, y0, y1, j, m=ST, s=0.016, off=0.008, step=0.125):
    """square-section longeron on the inner skin along ring point j (52-point FU.ring: 0 right, 13 top, 26 left, 39 bottom), y0 > y1."""
    ys = [y0] + [y for y in [round(y0 - step * k, 4) for k in range(1, 200)] if y > y1 + 0.02] + [y1]
    rings = []
    for y in ys:
        r = FU.body_row(y)
        c = (0.0, r['zw'])
        p = FU.ring(y)[j]
        dx, dz = p[0] - c[0], p[2] - c[1]
        L = math.hypot(dx, dz) or 1e-9
        ux, uz = dx / L, dz / L
        tx, tz = -uz, ux
        po = (p[0] - ux * off, p[2] - uz * off); pi = (p[0] - ux * (off + s), p[2] - uz * (off + s))
        rings.append([(po[0] + tx * s / 2, y, po[1] + tz * s / 2), (pi[0] + tx * s / 2, y, pi[1] + tz * s / 2),
                      (pi[0] - tx * s / 2, y, pi[1] - tz * s / 2), (po[0] - tx * s / 2, y, po[1] - tz * s / 2)])
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


XLOW, ZLOW = 0.42, -0.22    # below ZLOW the cells stay between the wing stubs (|x| < X_STUB_IN 0.45 pre-scale): no cell inside the stub


def _cell_ring(y, d, ztop, zbot, xmax):
    r = FU.body_row(y)
    base = dedupe(FU.ring(y))
    pts = IN._inset(base, (0.0, r['zw']), d)
    out = []
    for p in pts:
        z = max(zbot, min(ztop, p[2]))
        xm = xmax if z >= ZLOW else XLOW
        x = max(-xm, min(xm, p[0]))
        out.append((x, y, z))
    return out


def cell(mb, name, part, y0, y1, litres, d=0.040, ztop=0.40, zbot=-9.0, xmax=0.80, n=2.6, N=18, m=TK):
    """rounded conformal fuel cell between y0 > y1: the skin section inset d (clamped under the cockpit / to xmax), scaled toward its centre
    by a superellipse end profile (exponent n: rounded ends, no flat face toward a break); two straps and two bearers to the belly."""
    TANKS.append((name, part, y0, y1, litres))
    ym = (y0 + y1) / 2
    mid = _cell_ring(ym, d, ztop, zbot, xmax)
    zc = (max(p[2] for p in mid) + min(p[2] for p in mid)) / 2
    rings = []
    for k in range(1, N):
        ph = math.pi * k / N
        c_, s_ = math.cos(ph), math.sin(ph)
        t = math.copysign(abs(c_) ** (2.0 / n), c_)
        s = abs(s_) ** (2.0 / n)
        y = ym + t * (y0 - y1) / 2
        rg = _cell_ring(y, d, ztop, zbot, xmax)
        rings.append([(p[0] * s, y, zc + (p[2] - zc) * s) for p in rg])
    mb.loft(rings, m, cap0='fan', cap1='fan')
    for f in (0.30, 0.70):                                         # straps 3 mm proud of the cell surface
        yy = y0 + (y1 - y0) * f
        t = 2 * (yy - ym) / (y0 - y1)                                # end-profile scale at the strap (inverse of the ring parameter)
        ph = math.acos(math.copysign(abs(t) ** (n / 2.0), t))
        s = abs(math.sin(ph)) ** (2.0 / n)
        prof = []
        for dy, push in ((-0.012, -0.004), (-0.012, 0.003), (0.012, 0.003), (0.012, -0.004)):
            rg = _cell_ring(yy + dy, d, ztop, zbot, xmax)
            row = []
            for p in rg:
                vx, vz = p[0] * s, zc + (p[2] - zc) * s
                L = math.hypot(vx, vz - zc) or 1e-9
                row.append((vx + vx / L * push, yy + dy, vz + (vz - zc) / L * push))
            prof.append(row)
        strap_rings = [[prof[q][k] for q in range(4)] for k in range(len(prof[0]))]
        mb.loft(strap_rings, ST, wrap=True)
    for sx in (-1, 1):                                             # bearers: cell bottom -> belly skin
        ya, yb = y0 - 0.25 * (y0 - y1), y1 + 0.25 * (y0 - y1)
        zb = max(skin_bottom(0.16, ya), skin_bottom(0.16, yb)) - 0.002
        bot = min(p[2] for p in mid if abs(p[0]) < 0.22)
        x0, x1 = sorted((sx * 0.13, sx * 0.19))
        box(mb, (x0, yb, zb), (x1, ya, zc - (zc - bot) * 0.97 + 0.012), ST)


def int_fus_nose():
    mb = MB()
    yf = FU.BREAKS['nose_root'] + SB
    frame(mb, yf)
    for k, (x, y, z) in S.MK108_MUZZLES.items():                    # MK 108: barrel, body, receiver
        cylinder(mb, (x, y - 0.06, z), (x, 2.30, z), 0.022, 'metal_dark', 12)
        cylinder(mb, (x, 2.30, z), (x, 1.97, z), 0.060, 'metal_dark', 14)
        box(mb, (x - 0.055, 1.97, z - 0.075), (x + 0.055, 2.17, z + 0.050), 'gear_metal')
    for s, y0 in ((-1, 1.62), (1, 1.62)):                          # ammo boxes with lids
        x0, x1 = sorted((s * 0.13, s * 0.42))
        zb = max(skin_bottom(0.42, yy) for yy in (y0, 1.80, 1.955)) + 0.008   # flat floor above the highest belly point under the box
        box(mb, (x0, y0, zb), (x1, 1.955, 0.300), ST)
        box(mb, (x0 - 0.004, y0 - 0.004, 0.300), (x1 + 0.004, 1.959, 0.318), 'metal_dark')
        for gx, gz, zlo in ((0.33, 0.18, 0.105), (0.164, 0.34, 0.265)):  # feed chutes: box front -> receiver underside
            cx = s * gx
            box(mb, (cx - 0.035, 1.950, zlo - 0.10 if gz < 0.3 else 0.30), (cx + 0.035, 1.985, zlo), 'metal_dark')
    return mb


def int_root():
    mb = MB()
    yf, ya = FU.BREAKS['nose_root'] - SB, FU.BREAKS['root_rear'] + SB
    frame(mb, yf); frame(mb, ya)
    cell(mb, 'tank_front', 'ME262', yf - 0.05, 0.86, 900, ztop=0.36)                    # front main 900 L ahead of the cockpit (aft end / top clear of the view past the panel)
    cell(mb, 'tank_rear', 'ME262', -1.00, ya + 0.06, 900, ztop=0.45)                     # rear main 900 L behind the seat
    for side in (-1, 1):                                                                 # wing stub: spar stubs inside the root end (no rib: the
        for f in (0.18, 0.62):                                                           # main wheel swings through the stub at |x| 0.7-0.8)
            spar(mb, 0.62, X_ROOT - STUB, f, side)
    return mb


def int_fus_rear():
    mb = MB()
    yf, ya = FU.BREAKS['root_rear'] - SB, FU.BREAKS['rear_tail'] + SB
    for y in (yf, -3.05, -3.60, ya):
        frame(mb, y)
    for j in (0, 13, 26, 39):
        longeron(mb, FU.BREAKS['root_rear'] - STUB, FU.BREAKS['rear_tail'] + STUB, j)
    cell(mb, 'tank_aux', 'fus_rear', yf - 0.06, -2.95, 600, ztop=0.40)                  # rear auxiliary 600 L
    zb = max(skin_bottom(0.15, yy) for yy in (-3.42, -3.30, -3.18)) + 0.008               # battery on the belly, two terminals
    box(mb, (-0.15, -3.42, zb - 0.002), (0.15, -3.18, zb + 0.20), 'metal_dark')
    for sx in (-0.07, 0.07):
        cylinder(mb, (sx, -3.30, zb + 0.198), (sx, -3.30, zb + 0.235), 0.018, 'gear_metal', 10)
    return mb


def radio():
    """FuG 16ZY rack on a shelf on the right side of fus_rear (off-centre by design: its own object, model check symmetry exemption)."""
    mb = MB()
    r = FU.body_row(-3.80)
    hw = r['hw']
    z0 = r['zw'] - 0.04
    box(mb, (0.06, -3.95, z0), (0.34, -3.66, z0 + 0.24), 'metal_dark')
    hw = min(hw, FU.body_row(-3.97)['hw'], FU.body_row(-3.64)['hw'])                       # the shelf edge clears the tapering side skin
    box(mb, (0.04, -3.96, z0 - 0.014), (hw - 0.030, -3.64, z0), ST)         # 30 mm in: the side skin curves in below the widest line
    for k in range(3):                                                                    # front-panel knobs
        cylinder(mb, (0.11 + 0.08 * k, -3.66, z0 + 0.16), (0.11 + 0.08 * k, -3.63, z0 + 0.16), 0.014, 'gear_metal', 10)
    return mb


def int_fus_tail():
    mb = MB()
    yf = FU.BREAKS['rear_tail'] - SB
    frame(mb, yf)
    frame(mb, -5.00, depth=0.026)                                   # R5: open frame instead of the R1 solid tail bulkhead (a disc, C11)
    for j in (0, 13, 26, 39):
        longeron(mb, FU.BREAKS['rear_tail'] - STUB, -5.00, j)
    return mb


# ================================================================================================= wing / stab structure
def spar(mb, x_a, x_b, f, side=-1, m=ST, t=0.012, n=6):
    xs = [x_a + (x_b - x_a) * k / n for k in range(n + 1)]
    rings = []
    for x in xs:
        yle, yte, zle, zte, tc = wing_sec(x)
        y = yle + (yte - yle) * f
        lo, up = wing_lower_upper(x, y)
        lo += 0.007; up -= 0.007
        rings.append([(side * x, y + t / 2, lo), (side * x, y - t / 2, lo), (side * x, y - t / 2, up), (side * x, y + t / 2, up)])
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


def rib(mb, x, side=-1, depth=0.022, w=0.010, m=ST):
    """open wing rib (aerofoil annulus) centred on |x|."""
    yle, yte, zle, zte, tc = wing_sec(x)
    c = ((yle + yte) / 2, (zle + zte) / 2)
    base = dedupe(wing_ring(x, side, (clamp_at(x) or 0.86) - 0.04))     # closed 4 % chord ahead of the hinge / thin trailing edge (hidden from the cove gap)

    def ins(pts, d):
        out = []
        for p in pts:
            dy, dz = p[1] - c[0], p[2] - c[1]
            L = math.hypot(dy, dz) or 1e-9
            k = max(L - d, 0.0) / L
            out.append((c[0] + dy * k, c[1] + dz * k))
        return out
    o = ins(base, 0.006); i = ins(base, 0.006 + depth)
    rings = [[(side * (x - w / 2), po[0], po[1]), (side * (x - w / 2), pi[0], pi[1]), (side * (x + w / 2), pi[0], pi[1]),
              (side * (x + w / 2), po[0], po[1])] for po, pi in zip(o, i)]
    mb.loft(rings, m, wrap=True)


NAC_X = (S.NACELLE_X - 0.44, S.NACELLE_X + 0.44)      # no wing rib inside the nacelle span (the cowl top rises into the wing there)


def int_wing(part, side=-1):
    mb = MB()
    if part == 'wing_inner':
        a, b = X_ROOT, X_IO
        ribs = [a + RSB, 1.45, b - RSB]
    elif part == 'wing_outer':
        a, b = X_IO, X_TIP
        ribs = [a + RSB, 3.30, 3.80, 4.30, 4.80, 5.30, b - RSB]
    else:
        spar(mb, X_TIP + STUB, 6.05, 0.20, side, n=2)
        return mb
    for f in (0.18, 0.62):
        spar(mb, a + STUB, b - STUB, f, side)
    for x in ribs:
        if not (NAC_X[0] < x < NAC_X[1]):
            rib(mb, x, side)
    if part == 'wing_inner':                                                  # main-leg trunnion brackets (R1), skin to skin
        from me262_gear import main_geom, TRUNNION
        g = main_geom(side)
        p = g['pivot']
        for dy in (-TRUNNION['bracket_dy'], TRUNNION['bracket_dy']):
            rings = []
            for x in (abs(p.x) - 0.08, abs(p.x) + 0.08):
                lo, up = wing_lower_upper(x, p.y + dy)
                rings.append([(side * x, p.y + dy - 0.006, lo + 0.005), (side * x, p.y + dy + 0.006, lo + 0.005),
                              (side * x, p.y + dy + 0.006, up - 0.005), (side * x, p.y + dy - 0.006, up - 0.005)])
            mb.loft(rings, ST, cap0='ngon', cap1='ngon')
    return mb


def int_stab(side=-1):
    """stab spar (30 % chord) and three open ribs; the root end of the stab sits inside the tail cone (its own break end)."""
    mb = MB()
    a, b = W.STAB_X_IN + STUB, 1.74

    def zs(x, f):
        yle, yte, th = W.stab_sec(x)
        c = yle - yte
        t = W.yt(f, th / c) * c
        return yle - f * c, S.STAB_Z - t + 0.006, S.STAB_Z + t - 0.006
    while b > a + 0.2 and zs(b, 0.30)[0] - 0.005 < S.ELEVATOR_HINGE_Y + 0.06:     # the spar ends where the tapering tip brings it near the hinge gap
        b -= 0.02
    rings = []
    for k in range(5):
        x = a + (b - a) * k / 4
        y, lo, up = zs(x, 0.30)
        rings.append([(side * x, y + 0.005, lo), (side * x, y - 0.005, lo), (side * x, y - 0.005, up), (side * x, y + 0.005, up)])
    mb.loft(rings, ST, cap0='ngon', cap1='ngon')
    for x in (W.STAB_X_IN + RSB, 0.80, 1.30):          # outer rib inboard of the elevator horn cut-out
        yle, yte, th = W.stab_sec(x)
        c = (yle + yte) / 2
        base = dedupe(W.stab_ring(x, side, (W.elev_h(x) if x > 0.18 else 0.86) - 0.04))
        d = min(0.016, 0.25 * th)

        def ins(pts, dd):
            out = []
            for p in pts:
                dy, dz = p[1] - c, p[2] - S.STAB_Z
                L = math.hypot(dy, dz) or 1e-9
                k = max(L - dd, 0.0) / L
                out.append((c + dy * k, S.STAB_Z + dz * k))
            return out
        o = ins(base, 0.005); i = ins(base, 0.005 + d)
        mb.loft([[(side * (x - 0.004), po[0], po[1]), (side * (x - 0.004), pi[0], pi[1]), (side * (x + 0.004), pi[0], pi[1]),
                  (side * (x + 0.004), po[0], po[1])] for po, pi in zip(o, i)], ST, wrap=True)
    return mb


# ================================================================================================= Jumo 004B (nacelle internals)
def _cowl_r(y, a, inset):
    """distance from the engine axis to the cowl (ellipse hw / hu or r) at angle a (0 = outboard-right, pi/2 = up), less `inset`."""
    r, hw = NA.row(y)
    hu = NA.top_h(y, r)
    lo = wing_lower_upper(S.NACELLE_X, y)
    if lo is not None:
        hu = min(hu, lo[0] - NA.axis_z(y) - 0.012)                   # under the ceiling plate (the wing lower skin crosses the nacelle)
    c, s = math.cos(a), math.sin(a)
    rv = hu if s > 0 else r
    return 1.0 / math.sqrt((c / hw) ** 2 + (s / rv) ** 2) - inset


def jumo(side=-1):
    """Jumo 004B core inside the nacelle (y 1.60 compressor face .. -1.30 turbine cap): intake housing, compressor casing with 8 stage
    rings, accessory gearbox on top, six combustion cans round the shaft tunnel, turbine casing, jet pipe to the turbine cap, three mounts
    to the inner shell. Built for one side; mirrored."""
    cx = side * S.NACELLE_X
    ax = lambda y: (cx, y, NA.axis_z(y))
    mb = MB()
    cylinder(mb, ax(1.598), ax(1.47), 0.200, 'gear_metal', 32, r_b=0.255)            # intake housing (face r 0.200 -> casing)
    cylinder(mb, ax(1.47), ax(0.52), 0.255, 'gear_metal', 32)                         # compressor casing
    for k in range(8):                                                                # stage rings
        y = 1.40 - k * 0.11
        tube(mb, ax(y + 0.008), ax(y - 0.008), 0.250, 0.266, 'metal_dark', 32)
    zc = NA.axis_z(1.30)
    box(mb, (cx - 0.085, 1.16, zc + 0.240), (cx + 0.085, 1.44, zc + 0.330), 'gear_metal')   # accessory gearbox
    cylinder(mb, ax(0.53), ax(-0.38), 0.105, 'metal_dark', 20)                       # shaft tunnel
    for k in range(6):                                                                # combustion cans
        a = math.radians(30 + 60 * k)
        off = (0.200 * math.cos(a), 0.200 * math.sin(a))
        p0 = (cx + off[0], 0.52, NA.axis_z(0.52) + off[1]); p1 = (cx + off[0], -0.38, NA.axis_z(-0.38) + off[1])
        cylinder(mb, p0, p1, 0.072, 'heat', 18)
        q0 = (cx + off[0] * 0.70, 0.10, NA.axis_z(0.10) + off[1] * 0.70)              # cross-fire / support web to the shaft tunnel
        box(mb, (min(q0[0], cx) - 0.006, 0.08, min(q0[2], NA.axis_z(0.1)) - 0.006), (max(q0[0], cx) + 0.006, 0.12, max(q0[2], NA.axis_z(0.1)) + 0.006), 'metal_dark')
    cylinder(mb, ax(-0.36), ax(-0.56), 0.282, 'heat', 32)                            # turbine casing
    tube(mb, ax(-0.44), ax(-0.47), 0.278, 0.292, 'metal_dark', 32)
    cylinder(mb, ax(-0.55), ax(-1.296), 0.250, 'heat', 32, r_b=0.222)                # jet pipe to the turbine cap (r 0.220)
    for a_deg, y in ((50, 0.85), (130, 0.85), (270, 0.20)):                         # mounts: casing -> inner shell
        a = math.radians(a_deg)
        r0 = 0.24
        r1 = _cowl_r(y, a, 0.002)
        if a_deg != 270 and wing_lower_upper(S.NACELLE_X, y) is not None:
            r1 += 0.010
        p0 = (cx + r0 * math.cos(a), y, NA.axis_z(y) + r0 * math.sin(a))
        p1 = (cx + r1 * math.cos(a), y, NA.axis_z(y) + r1 * math.sin(a))
        cylinder(mb, p0, p1, 0.014, ST, 10)
    return mb


def nacelle_ceiling(side=-1):
    """dark plate under the wing lower skin inside the cowl: the wing paint crosses the nacelle interior (the cowl top rises into the wing),
    so from inside (through a damage hole) the ceiling reads dark, not as livery."""
    cx = side * S.NACELLE_X
    yle, yte, zle, zte, tc = wing_sec(S.NACELLE_X)
    ys = [yle - 0.02 - k * 0.10 for k in range(60) if yle - 0.02 - k * 0.10 > yte + 0.02] + [yte + 0.02]
    rings = []
    for y in ys:
        lo, up = wing_lower_upper(S.NACELLE_X, y)
        zc = NA.axis_z(y)
        r, hw = NA.row(y)
        hu = NA.top_h(y, r)
        h = lo - zc
        if h >= hu:
            continue
        half = hw * math.sqrt(max(1 - (h / hu) ** 2, 0.0)) - 0.010
        z0, z1 = lo - 0.012, lo - 0.006
        rings.append([(cx - half, y, z0), (cx + half, y, z0), (cx + half, y, z1), (cx - half, y, z1)])
    if len(rings) < 2:
        return None
    mb = MB()
    mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
    return mb


# ================================================================================================= bpy helpers (world space)
def darken_inner(o, planes, band=0.0255):
    """inner-skin faces (material 'inner') with at least three vertices within `band` inside one of `planes` -> metal_dark (rim faces in the plane
    included). planes: (axis 0/1/2, coordinate (world m), inward sign). Skin faces are never touched. Returns the count."""
    names = [m.name.split('.')[0] if m else '' for m in o.data.materials]
    if 'inner' not in names:
        return 0
    ii = names.index('inner')
    if 'metal_dark' not in names:
        import me262_geom as G
        o.data.materials.append(G.mat('metal_dark'))
        names.append('metal_dark')
    md = names.index('metal_dark')
    M = o.matrix_world
    wv = [M @ v.co for v in o.data.vertices]
    n = 0
    for p in o.data.polygons:
        if p.material_index != ii:
            continue
        for ax_, c, s in planes:
            ds = [(wv[i][ax_] - c) * s for i in p.vertices]
            if min(ds) >= -0.002 and sum(1 for d in ds if d <= band) >= 3:      # any triangle of the face inside the band (C8 reads triangles; solidify pushes some inner verts <= 1.3 mm past the plane)
                p.material_index = md
                n += 1
                break
    return n


def seam_band(o, name, ax_, plane, inward, xz_filter=False):
    """dark backing band under the outer skin of `o` from R5_SEAM[0] to [1] inside the break plane (axis ax_, world coordinate plane, inward
    sign), R5_SEAM[2]..[3] deep: the paint strip of that slab, moved in along its normals and solidified (closed, no skin material)."""
    import bpy, bmesh
    import me262_geom as G
    from mathutils import Vector
    a0, a1, d0, d1 = S.R5_SEAM
    names = [m.name.split('.')[0] if m else '' for m in o.data.materials]
    si = names.index('me262_skin')
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.normal_update()
    kill = [f for f in bm.faces if f.material_index != si or (xz_filter and abs(f.normal[0]) > 0.7)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    lo, hi = sorted((plane + inward * a0, plane + inward * a1))
    nrm = Vector((0, 0, 0)); nrm[ax_] = 1.0
    co = Vector((0, 0, 0)); co[ax_] = lo
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co, plane_no=nrm, clear_inner=True)
    co = Vector((0, 0, 0)); co[ax_] = hi
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=co, plane_no=nrm, clear_outer=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if not bm.faces:
        bm.free()
        return None
    bm.normal_update()
    for v in bm.verts:
        v.co -= v.normal * d0
    for f in bm.faces:
        f.material_index = 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(G.mat('metal_dark'))
    ob = bpy.data.objects.new(name, me)
    G.coll().objects.link(ob)
    mod = ob.modifiers.new('solid', 'SOLIDIFY')
    mod.thickness = d1 - d0; mod.offset = -1.0; mod.use_even_offset = True; mod.use_rim = True; mod.use_quality_normals = True
    G.apply_mods(ob)
    G.set_origin(ob, None)
    G.set_parent(ob, o)
    return ob


def inner_shell(o, name, depth=0.004, thin=False):
    """inward-facing copy of a closed one-sided skin (the nacelle) `depth` under it, material 'inner': a damage hole in the cowl shows the
    engine inside and the far inner shell (front-facing from inside), never the sky. Negative volume by design (model check R5 row)."""
    import bpy, bmesh
    import me262_geom as G
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bm.normal_update()
    ds = G.thin_depths(bm, depth) if thin else [depth] * len(bm.verts)      # r8h: never through the far skin of a thin tip
    for v, d in zip(list(bm.verts), ds):
        v.co -= v.normal * d
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.material_index = 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(G.mat('inner'))
    ob = bpy.data.objects.new(name, me)
    G.coll().objects.link(ob)
    G.set_origin(ob, None)
    G.set_parent(ob, o)
    return ob
