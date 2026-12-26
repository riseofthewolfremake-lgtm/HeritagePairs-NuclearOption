"""Me 262 generator: R3 exterior detail (design 4.4-4.7, 14 R3). Pre-scale numbers; no reference file is read.

Every piece is a closed solid that overlaps or touches its carrier (connectivity row <= 10 mm), period parts only (no LED strips):
  nacelle   first compressor stage (hub ring + 14 blades) in front of the dark compressor face, oil-tank ring behind the intake lip,
            Riedel starter pull handle + recess at the bullet nose; the jet pipe / turbine cap / exhaust cone take the 'heat' tint
  nose      MK 108 blast tubes (annular tube, dark bore plug), case + link ejection chutes (raised rim, dark plate) under the nose
  antennas  FuG 16 mast behind the canopy with its wire to the fin, FuG 25a rod under the rear fuselage
  lights    nav-light lenses (red left tip, green right tip, white on the rudder trailing edge), nose-leg landing light (lamp + lens)
  gear      main-leg covers (flush in the belly slot when stowed), well roof ribs, main well doors (two, centreline hinge) and nose bay
            doors (two, bay edges); doors are modelled CLOSED (flush) with their hinge line / axis / open angle in the contract
  pitot     left wing leading edge (outer panel)
"""
import math
from mathutils import Vector as V, Quaternion
from me262_geom import MB, box, cylinder
import me262_spec as S
import me262_fuselage as FU
import me262_nacelle as NA
import me262_gear as GR
from me262_wing import wing_sec, wing_lower_upper, fin_sec, yt

NPHI = NA.NPHI


# ----------------------------------------------------------------------------------------------------------------- helpers
def ring_band(mb, centre_fn, y0, y1, d_in, d_out, m, n=32):
    """closed band round a loft whose section at y is centre_fn(y, k, n) -> (point, outward unit (x, z)) ; d_in < 0 < d_out."""
    rings = []
    for k in range(n):
        prof = []
        for y, d in ((y0, d_in), (y0, d_out), (y1, d_out), (y1, d_in)):
            p, (nx, nz) = centre_fn(y, k, n)
            prof.append((p[0] + nx * d, y, p[2] + nz * d))
        rings.append(prof)
    mb.loft(rings, m, closed=True, wrap=True)


def tube(mb, a, b, r_in, r_out, m, n=16):
    """closed annular tube from a to b (axis), inner radius r_in, outer r_out (pre-scale)."""
    a = V(a); b = V(b); d = (b - a).normalized()
    ref = V((1, 0, 0)) if abs(d.x) < 0.9 else V((0, 0, 1))
    t = (ref - d * ref.dot(d)).normalized(); u = d.cross(t)
    rings = []
    for k in range(n):
        c, s = math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)
        rr = t * c + u * s
        rings.append([tuple(a + rr * r_in), tuple(a + rr * r_out), tuple(b + rr * r_out), tuple(b + rr * r_in)])
    mb.loft(rings, m, closed=True, wrap=True)


def ellipsoid(mb, c, rx, ry, rz, m, nu=12, nv=8):
    c = V(c)
    rings = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rings.append([(c.x + rx * math.sin(th) * math.cos(2 * math.pi * k / nu), c.y + ry * math.cos(th),
                       c.z + rz * math.sin(th) * math.sin(2 * math.pi * k / nu)) for k in range(nu)])
    ids = mb.loft(rings, m)
    top = mb.add_v((c.x, c.y + ry, c.z)); bot = mb.add_v((c.x, c.y - ry, c.z))
    for j in range(nu):
        k = (j + 1) % nu
        mb.face((ids[0][j], ids[0][k], top), m)
        mb.face((ids[-1][k], ids[-1][j], bot), m)


def taper_blade(mb, base, tip, chord_b, chord_t, th, m, fwd=V((0, 1, 0))):
    """closed streamlined blade (lens section) from base to tip; chord along fwd."""
    base = V(base); tip = V(tip); f = V(fwd).normalized()
    up = (tip - base).normalized()
    side = up.cross(f).normalized()
    rings = []
    for p, ch in ((base, chord_b), (tip, chord_t)):
        sec = []
        for k in range(10):
            a = 2 * math.pi * k / 10
            sec.append(tuple(p + f * (ch / 2 * math.cos(a)) + side * (th / 2 * math.sin(a) * (0.35 + 0.65 * abs(math.cos(a / 2))))))
        rings.append(sec)
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


def skin_out(x, y):
    """outer lower-skin z at (x, y) (pre-scale)."""
    return GR.skin_bottom(x, y) - 0.008


def curved_plate(mb, boundary, z_top, t, m, n_in=3):
    """closed plate over a convex boundary polygon (x, y); its top follows z_top(x, y), thickness t below the top... i.e. the plate spans
    z_top - t .. z_top (pre-scale)."""
    cx = sum(p[0] for p in boundary) / len(boundary); cy = sum(p[1] for p in boundary) / len(boundary)
    ks = [0.04] + [k / n_in for k in range(1, n_in + 1)]
    top = [[(cx + (x - cx) * k, cy + (y - cy) * k, z_top(cx + (x - cx) * k, cy + (y - cy) * k)) for x, y in boundary] for k in ks]
    bot = [[(x, y, z - t) for x, y, z in r] for r in top]
    mb.loft(top + list(reversed(bot)), m, cap0='fan', cap1='fan')


# ----------------------------------------------------------------------------------------------------------------- nacelle
def compressor(side=-1):
    """first compressor stage: 14 blades on a hub ring just ahead of the dark compressor face (y 1.60), root inside the starter bullet
    tail, tip 5 mm inside the duct (r 0.200)."""
    cx = side * S.NACELLE_X
    mb = MB()
    y0, y1 = 1.612, 1.660
    zc = NA.axis_z((y0 + y1) / 2)
    tube(mb, (cx, y0, zc), (cx, y1, zc), 0.098, 0.122, 'metal_dark', 20)            # hub ring round the bullet tail
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        ca, sa = math.cos(a), math.sin(a)
        rings = []
        for r in (0.112, 0.196):
            tw = math.radians(35 if r < 0.15 else 50)                               # blade twist
            pts = []
            for j, (dc, dt) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1))):
                along = dc * 0.020; thick = dt * 0.0025
                # chord in the (tangent, y) plane, rotated by the twist
                tang = along * math.cos(tw) - thick * math.sin(tw)
                yy = along * math.sin(tw) + thick * math.cos(tw)
                pts.append((cx + r * ca - tang * sa, (y0 + y1) / 2 + yy, zc + r * sa + tang * ca))
            rings.append(pts)
        mb.loft(rings, 'metal_dark' if S.R3A_ART else 'gear_metal', cap0='ngon', cap1='ngon')   # R3a: dark stage (no bright fan face)
    return mb


def oil_ring(side=-1):
    """oil-tank ring: a 3 mm proud band round the cowl 0.25-0.29 m behind the intake lip (the annular tank in the intake cowl)."""
    def sec(y, k, n):
        r, hw = NA.row(y)
        hu = NA.top_h(y, r)
        p = NA.nring(y, r, hw, hu, side)
        j = k * NPHI // n
        q = p[j]
        cx, zc = side * S.NACELLE_X, NA.axis_z(y)
        dx, dz = q[0] - cx, q[2] - zc
        L = math.hypot(dx, dz) or 1e-9
        return q, (dx / L, dz / L)
    mb = MB()
    ring_band(mb, sec, S.INTAKE_LIP_Y - 0.29, S.INTAKE_LIP_Y - 0.25, -0.004, 0.003, 'me262_skin', NPHI)
    return mb


def starter_handle(side=-1):
    """Riedel starter pull handle: dark recess disc in the bullet nose + a T-bar handle 6 mm proud."""
    cx = side * S.NACELLE_X
    mb = MB()
    if S.R3A_ART:
        # R3a: a recess, not a protrusion: a dark shell 0.6 mm proud of the bullet tip out to r 0.040 (reads as the dark handle recess
        # in the point of the cone), no T-bar
        prof = [(y, r) for y, r in NA.BULLET_R3A if r <= 0.0401]
        rings = []
        for i, (y, r) in enumerate(prof):
            ny = 0.0006 if i == 0 else 0.0
            rr = r + 0.0006
            zc = NA.axis_z(y)
            rings.append([(cx + rr * math.cos(2 * math.pi * k / 32), y + ny, zc + rr * math.sin(2 * math.pi * k / 32)) for k in range(32)])
        rings.append([(cx + 0.036 * math.cos(2 * math.pi * k / 32), prof[-1][0] - 0.004, NA.axis_z(prof[-1][0]) + 0.036 * math.sin(2 * math.pi * k / 32))
                      for k in range(32)])
        mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
        return mb
    y = S.INTAKE_LIP_Y - 0.015
    zc = NA.axis_z(y)
    cylinder(mb, (cx, y - 0.030, zc), (cx, y + 0.002, zc), 0.022, 'metal_dark', 16)
    box(mb, (cx - 0.004, y - 0.004, zc - 0.004), (cx + 0.004, y + 0.010, zc + 0.004), 'frame')
    box(mb, (cx - 0.026, y + 0.006, zc - 0.005), (cx + 0.026, y + 0.012, zc + 0.005), 'frame')
    return mb


# ----------------------------------------------------------------------------------------------------------------- nose
def blast_tubes():
    """MK 108 blast tubes: annular tube round each muzzle (bore 24 mm, wall to 36 mm) from 90 mm behind to 10 mm behind the muzzle
    plane, with a dark plug at its back (no see-through into the nose)."""
    mb = MB()
    for k, (x, y, z) in S.MK108_MUZZLES.items():
        tube(mb, (x, y - 0.095, z), (x, y - 0.010, z), 0.024, 0.037, 'metal_dark', 16)
        cylinder(mb, (x, y - 0.096, z), (x, y - 0.080, z), 0.0255, 'metal_dark', 16)
    return mb


def _nose_frame(x, y):
    """point on the LOWER nose skin at station y nearest |x| (ring point) and its outward normal (x, z)."""
    pts = FU.ring(y)
    zw = FU.body_row(y)['zw']
    cand = [i for i in range(len(pts)) if pts[i][2] < zw]
    best = min(cand, key=lambda i: abs(pts[i][0] - x))
    a = pts[best - 1]; b = pts[(best + 1) % len(pts)]
    tx, tz = b[0] - a[0], b[2] - a[2]
    L = math.hypot(tx, tz) or 1e-9
    nx, nz = tz / L, -tx / L
    if (pts[best][0] * nx + (pts[best][2] - zw) * nz) < 0:
        nx, nz = -nx, -nz
    return pts[best], (nx, nz)


def chutes():
    """case + link ejection chutes under the nose: per side a case slot (160 x 50 mm) at the spec chute point and a link slot
    (100 x 34 mm) 80 mm inboard; each a 5 mm raised rim on the skin with a dark plate 1 mm under the skin surface."""
    mb = MB()
    for (cx_, cy, cz) in S.CASE_CHUTES:
        s = 1 if cx_ > 0 else -1
        for dx, L_, W_ in ((0.0, 0.160, 0.050), (-0.080, 0.100, 0.034)):
            x = cx_ + s * dx
            p, (nx, nz) = _nose_frame(x, cy)
            tx, tz = -nz, nx                                   # across the slot, in the section plane
            def P(u, v, d):
                return (p[0] + tx * u + nx * d, cy + v, p[2] + tz * u + nz * d)
            rim_o, rim_i = (W_ / 2 + 0.008, L_ / 2 + 0.008), (W_ / 2, L_ / 2)
            n = 12
            rings = []
            for k in range(n):
                a = 2 * math.pi * k / n
                ca, sa = math.cos(a), math.sin(a)
                def rr(hw, hl):
                    return (hw * math.copysign(abs(ca) ** 0.4, ca), hl * math.copysign(abs(sa) ** 0.4, sa))
                (uo, vo), (ui, vi) = rr(*rim_o), rr(*rim_i)
                rings.append([P(ui, vi, -0.004), P(uo, vo, -0.004), P(uo, vo, 0.005), P(ui, vi, 0.005)])
            mb.loft(rings, 'frame', closed=True, wrap=True)
            plate = []
            for d in (-0.002, -0.0005):
                ring_ = []
                for k in range(n):
                    a = 2 * math.pi * k / n
                    ca, sa = math.cos(a), math.sin(a)
                    ring_.append(P(rim_i[0] * 1.02 * math.copysign(abs(ca) ** 0.4, ca), rim_i[1] * 1.02 * math.copysign(abs(sa) ** 0.4, sa), d))
                plate.append(ring_)
            mb.loft(plate, 'metal_dark', cap0='ngon', cap1='ngon')
    return mb


# ----------------------------------------------------------------------------------------------------------------- antennas, pitot, lights
MAST_Y = -1.56


def fug16_mast():
    """FuG 16 mast on the turtle deck behind the rear glazing: a raked streamlined blade 0.24 m tall (pre-scale)."""
    r = FU.body_row(MAST_Y)
    zt = FU.upper_z(r, 0.0)
    mb = MB()
    taper_blade(mb, (0.0, MAST_Y, zt - 0.02), (0.0, MAST_Y - 0.07, zt + 0.24), 0.085, 0.030, 0.014, 'frame')
    return mb


def mast_top():
    r = FU.body_row(MAST_Y)
    return V((0.0, MAST_Y - 0.07 + 0.008, FU.upper_z(r, 0.0) + 0.228))


def fin_le_point(z):
    yle, yte, th = fin_sec(z)
    return V((0.0, yle - 0.006, z))


def fug16_wire():
    """wire from the mast top to the fin leading edge at z 1.80 (3 mm, built), ends sunk 6 mm into the mast and the fin."""
    a = mast_top(); b = fin_le_point(2.02 if S.R3A_ART else 1.80)          # R3a: to the fin top (reference), was mid fin
    d = (b - a).normalized()
    mb = MB()
    cylinder(mb, a - d * 0.006, b + d * 0.006, 0.0015, 'metal_dark', 6)
    return mb


def fug25_rod():
    """FuG 25a IFF rod under the rear fuselage (y -3.0): 0.28 m, raked 15 deg aft, 7 mm."""
    y = -3.0
    zb = FU.body_row(y)['zb']
    mb = MB()
    base = V((0.0, y, zb + 0.015)); tip = V((0.0, y - 0.28 * math.sin(math.radians(15)), zb - 0.28 * math.cos(math.radians(15))))
    cylinder(mb, base, tip, 0.0035, 'frame', 8)
    cylinder(mb, (0.0, y, zb + 0.015), (0.0, y, zb - 0.012), 0.014, 'frame', 12)          # base boss
    return mb


PITOT_X = 4.70


def pitot():
    """pitot head on the left wing leading edge (|x| 4.70): 0.36 m tube ahead of the LE on a short fairing, 2 deg nose-down."""
    x = -PITOT_X
    yle, yte, zle, zte, tc = wing_sec(PITOT_X)
    z = zle + (zte - zle) * 0.04 - 0.01
    mb = MB()
    cylinder(mb, (x, yle - 0.10, z), (x, yle + 0.06, z), 0.016, 'frame', 12, r_b=0.012)    # fairing, sunk 0.10 into the LE
    cylinder(mb, (x, yle + 0.05, z), (x, yle + 0.36, z - 0.01), 0.008, 'gear_metal', 10, r_b=0.006)
    return mb


def nav_lens(side):
    """wing-tip nav-light lens (period teardrop, half sunk into the tip)."""
    ax, fc = 6.035, 0.16
    if getattr(S, 'R8H_TIPS', False):   # r8h: the measured rounded tip is 59 mm thick at 6.035 and buried the lens; the lens now sits on
        ax, fc = 6.105, 0.10            # the forward tip edge (reference glass |x| 6.086-6.133, 0.67-0.86 m behind the nose datum)
    x = side * ax
    yle, yte, zle, zte, tc = wing_sec(ax)
    yc = yle - fc * (yle - yte)
    zc = zle + (zte - zle) * fc
    mb = MB()
    ellipsoid(mb, (x, yc, zc), 0.022, 0.050, 0.018, 'lens_red' if side < 0 else 'lens_green')
    return mb


def tail_lens():
    """white tail light on the rudder trailing edge (z 1.00)."""
    z = 1.00
    yle, yte, th = fin_sec(z)
    mb = MB()
    if getattr(S, 'R4_EXTERIOR', False):     # R4 (r3_a defect 8: read as a white ball on the fin): a small lens sunk into the trailing edge
        ellipsoid(mb, (0.0, yte + 0.004, z), 0.006, 0.012, 0.018, 'lens_white')
    else:
        ellipsoid(mb, (0.0, yte + 0.012, z), 0.010, 0.022, 0.030, 'lens_white')
    return mb


# ----------------------------------------------------------------------------------------------------------------- gear
def landing_light(g):
    """nose-leg landing light: a 100 mm lamp on a bracket on the front of the leg, 0.16 m above the fork crown, facing forward."""
    wc = g['wheel_down']
    crown = V((0, wc.y - 0.05, wc.z + g['r'] + 0.07))
    piv = g['pivot']
    k = 0.30
    p = crown + (piv - crown) * k                                                # on the leg axis
    mb = MB()
    if S.R3A_ART:                                                                # R3a: visible mount: clamp collar on the leg + a stout arm
        ax_ = (piv - crown).normalized()
        cylinder(mb, p - ax_ * 0.035, p + ax_ * 0.035, GR.NOSE_LEG_R + 0.012, 'gear_metal', 16)
        box(mb, (p.x - 0.020, p.y + GR.NOSE_LEG_R, p.z - 0.022), (p.x + 0.020, p.y + 0.080, p.z + 0.022), 'gear_metal')
    else:
        box(mb, (p.x - 0.012, p.y - 0.01, p.z - 0.012), (p.x + 0.012, p.y + 0.075, p.z + 0.012), 'gear_metal')     # bracket
    c0 = V((p.x, p.y + 0.070, p.z)); c1 = V((p.x, p.y + 0.130, p.z))
    cylinder(mb, c0, c1, 0.050, 'metal_dark', 16, r_b=0.052)                     # lamp body
    cylinder(mb, c1 - V((0, 0.004, 0)), c1 + V((0, 0.010, 0)), 0.046, 'lens_white' if getattr(S, 'R4_EXTERIOR', False) else 'glass', 16)   # lens (R4: period clear lamp glass, not the teal canopy glass)
    return mb


def leg_cover(side):
    """main-leg cover plate: in the STOWED pose it lies flush in the belly slot (6 mm plate, top 1-7 mm inside the outer skin, 4 mm
    narrower than the slot each side), carried on two brackets from the leg; returned in the DOWN pose (rotated back about the hinge)."""
    g = GR.main_geom(side)
    piv, ax, deg = g['pivot'], g['axis'], g['deg']
    sp = GR.slot_path(side)
    hw = GR.SLOT_HW - 0.006
    c = GR.main_well_centre(1)
    def in_well(x, y):                                                          # under the main door: the door closes it there
        return math.hypot(abs(x) - c.x, y - c.y) < GR.MAIN_WELL_R + 0.012 or (abs(x) < c.x and abs(y - c.y) < GR.MAIN_WELL_R + 0.012)
    # R4 exterior (r3_a defect 5): the R3 plate stopped one slot step short of the outboard end (a dark hole with the gear up); from R4 it
    # runs to the slot's outboard end (it turns about the pivot with the leg, the gear-travel row keeps it clear)
    pts = [p for p in (sp[:-1] if getattr(S, 'R4_EXTERIOR', False) else sp[1:-1]) if not in_well(p[0], p[1])]
    rings = []
    for x, y, zt in pts:
        zs = skin_out(x, y)
        rings.append([(x, y - hw, zs + 0.001), (x, y + hw, zs + 0.001), (x, y + hw, zs + 0.007), (x, y - hw, zs + 0.007)])
    mb = MB()
    mb.loft(rings, 'me262_skin', cap0='ngon', cap1='ngon')
    knee = g['knee'] + V((0, 0, 0.05))
    for s_ in (0.30, 0.55):                                                     # brackets: leg axis (stowed) -> plate
        q = GR.rot_about(piv + (knee - piv) * s_, piv, ax, deg)
        zs = skin_out(q.x, q.y)
        box(mb, (q.x - 0.015, q.y - 0.015, min(q.z, zs + 0.004)), (q.x + 0.015, q.y + 0.015, max(q.z, zs + 0.004)), 'gear_metal')
    # back to the down pose
    out = MB()
    for v in mb.v:
        p = GR.rot_about(V(v), piv, ax, -deg)
        out.add_v(tuple(p))
    out.f, out.m = mb.f, mb.m
    return out


def well_ribs():
    """main well roof: two transverse ribs + a centre keel beam, 18 mm deep, on the liner roof plate (inside, below the roof)."""
    mb = MB()
    c = GR.main_well_centre(1)
    zr = GR.MAIN_WELL_TOP + 0.001
    rd = 0.012 if S.R3A_ART else 0.018                                          # R3a: roof lowered, ribs 12 mm deep keep the stowed wheel clear
    for dy in (-0.20, 0.20):
        box(mb, (-(c.x + 0.30), c.y + dy - 0.012, zr - rd), (c.x + 0.30, c.y + dy + 0.012, zr + 0.002), 'metal_dark')
    if S.R3A_ART:
        # R3a: full-depth centre keel (two round wells, as the reference) from 35 mm above the door hinges to the roof; 5 mm half-width
        # keeps it clear of the stowed wheels (20 mm apart) and of the doors' hinge edges (|x| 8 mm)
        zk = GR.skin_bottom(0.0, c.y) - 0.008 + 0.035
        box(mb, (-0.005, c.y - GR.MAIN_WELL_R, zk), (0.005, c.y + GR.MAIN_WELL_R, zr + 0.002), 'metal_dark')
    else:
        box(mb, (-0.012, c.y - 0.36, zr - 0.018), (0.012, c.y + 0.36, zr + 0.002), 'metal_dark')
    return mb


def wheel_cover(side):
    """R3a main-leg wheel cover (reference: a large cover on the leg that hides the outboard lower half of the wheel): a 6 mm D plate
    in the wheel plane 22 mm outboard of the tyre, top edge 50 mm above the axle, lower arc r 0.33 (55 mm inside the tyre, ground
    clear); the axle stub passes through it. Gear-DOWN pose (it is part of the leg mesh)."""
    g = GR.main_geom(side)
    wc = g['wheel_down']
    x = wc.x + side * (GR.MAIN_W / 2 + 0.022)
    R_ = 0.33
    pts = [(wc.y + R_, wc.z + 0.05)] + [(wc.y + R_ * math.cos(a), wc.z + R_ * math.sin(a))
                                        for a in [-math.pi * k / 16 for k in range(17)]] + [(wc.y - R_, wc.z + 0.05)]
    mb = MB()
    mb.loft([[(x - 0.003, y, z) for y, z in pts], [(x + 0.003, y, z) for y, z in pts]], 'me262_skin', cap0='ngon', cap1='ngon')
    return mb


def nose_ribs():
    mb = MB()
    x, (y0, y1), top = GR.NOSE_BAY['x'], GR.NOSE_BAY['y'], GR.NOSE_BAY['top']
    for y in (y0 + 0.45, y0 + 0.90, y0 + 1.35):
        box(mb, (-x, y - 0.010, top - 0.016), (x, y + 0.010, top + 0.002), 'metal_dark')
    return mb


# ----------------------------------------------------------------------------------------------------------------- doors (closed, flush)
DOOR_T = 0.006


def main_door(side):
    """main well door (one per side, hinge on the centreline at the belly; spec MAIN_DOOR_INNER): the half stadium |x| >= 4 mm of the
    shared well (6 mm inside its edge), top 1 mm inside the outer belly skin, 6 mm thick. Returns (mb, hinge p0, hinge p1)."""
    c = GR.main_well_centre(1)
    r = GR.MAIN_WELL_R - 0.006
    xi = 0.008                                                                   # inner edge / hinge line, 16 mm between the doors
    bnd = [(side * xi, c.y + r)] + _half_circle(side) + [(side * xi, c.y - r)]
    mb = MB()
    curved_plate(mb, bnd, lambda x, y: skin_out(x, y) + 0.001 + DOOR_T, DOOR_T, 'me262_skin')
    zt = lambda y: skin_out(xi, y) + 0.001 + DOOR_T                              # hinge on the door's top (inner) face, both ends
    p0 = V((side * xi, c.y + r, zt(c.y + r))); p1 = V((side * xi, c.y - r, zt(c.y - r)))
    return mb, p0, p1


def _half_circle(side, n=14):
    c = GR.main_well_centre(1)
    r = GR.MAIN_WELL_R - 0.006
    out = []
    for k in range(n + 1):
        a = math.pi / 2 - math.pi * k / n                                       # +90 (top) .. -90 (bottom) through the outer edge
        out.append((side * (c.x + r * math.cos(a)), c.y + r * math.sin(a)))
    return out


def nose_door(side):
    """nose bay door: from the centreline (4 mm gap) to the bay edge, the bay length, flush with the belly; hinge on the bay edge."""
    x0, (y0, y1) = GR.NOSE_BAY['x'], GR.NOSE_BAY['y']
    xi, xo = 0.003, x0 - 0.004
    ya, yb = y0 + 0.006, y1 - 0.006
    bnd = []
    for k in range(7):
        bnd.append((side * xo, ya + (yb - ya) * k / 6))
    for k in range(7):
        bnd.append((side * xi, yb - (yb - ya) * k / 6))
    if side < 0:
        bnd = list(reversed(bnd))
    mb = MB()
    curved_plate(mb, bnd, lambda x, y: skin_out(x, y) + 0.001 + DOOR_T, DOOR_T, 'me262_skin')
    p0 = V((side * xo, yb, skin_out(xo, yb) + 0.001 + DOOR_T / 2)); p1 = V((side * xo, ya, skin_out(xo, ya) + 0.001 + DOOR_T / 2))
    return mb, p0, p1


def nose_door_r3a(side=-1):
    """R3a nose-bay door (review: the two 0.11 m strips read as loose planks; the reference has one deep door hanging on the left):
    one door over the whole bay width (4 mm inside each bay edge), flush with the belly, 6 mm skin with a dark inner stiffener frame
    (20 mm deep edge ribs along both long edges + end ribs on its inner face, 1-13 mm inside the bay edges, clear of the stowed fork); hinge on the
    LEFT bay edge, on the door's top face. Returns (mb, hinge p0, hinge p1)."""
    x0, (y0, y1) = GR.NOSE_BAY['x'], GR.NOSE_BAY['y']
    xo = x0 - 0.004
    ya, yb = y0 + 0.006, y1 - 0.006
    bnd = [(-xo, ya + (yb - ya) * k / 6) for k in range(7)] + [(xo, yb - (yb - ya) * k / 6) for k in range(7)]
    bnd = list(reversed(bnd))
    mb = MB()
    top = lambda x, y: skin_out(x, y) + 0.001 + DOOR_T
    curved_plate(mb, bnd, top, DOOR_T, 'me262_skin')
    xi = xo - 0.007
    def rib(xa, ya_, xb, yb_, n=8, h=0.020):
        rings = []
        for k in range(n + 1):
            x = xa + (xb - xa) * k / n; y = ya_ + (yb_ - ya_) * k / n
            zt = top(x, y) - 0.002
            dx, dy = xb - xa, yb_ - ya_
            L = math.hypot(dx, dy) or 1e-9
            nx, ny = -dy / L * 0.006, dx / L * 0.006
            rings.append([(x - nx, y - ny, zt), (x + nx, y + ny, zt), (x + nx, y + ny, zt + h), (x - nx, y - ny, zt + h)])
        mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
    yi0, yi1 = ya + 0.012, yb - 0.15                         # front 0.15 m kept clear: the leg's trunnion lies there when stowed
    for x in (-xi, xi):
        rib(x, yi0, x, yi1, 16)
    rib(-xi + 0.006, yi0, xi - 0.006, yi0, 4)               # rear end rib only: the stowed leg / wheel lie along the bay ahead of it
    p0 = V((-xo, yb, top(-xo, yb))); p1 = V((-xo, ya, top(-xo, ya)))
    return mb, p0, p1
