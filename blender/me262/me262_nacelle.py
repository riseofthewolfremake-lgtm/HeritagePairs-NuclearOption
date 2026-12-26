"""Me 262 generator: Jumo 004B nacelles (round R1, outline). One closed lathe-like loft per side: compressor face (dark cap) -> intake
duct -> rolled intake lip -> outer cowl (lower half = the spec radius, upper half rising into the wing between the LE and TE so the
nacelle hangs from the wing with no gap) -> nozzle lip -> jet pipe -> dark turbine cap. Starter bullet ('Riedel' cone) and exhaust
cone ('Zwiebel') are their own closed children. Pre-scale numbers from me262_spec.NACELLE*.
"""
import math
from me262_geom import MB
import me262_spec as S
from me262_wing import wing_sec, wing_lower_upper

NPHI = 32
HEAT = 'heat' if S.R3_DETAIL else 'metal_dark'     # R3: jet pipe, turbine cap and exhaust cone take the dark heat tint


def axis_z(y):
    (y0, z0), (y1, z1) = S.NACELLE_AXIS
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def row(y):
    return S.lin(S.NACELLE, y, 1), S.lin(S.NACELLE, y, 2)


def top_h(y, r, ax=S.NACELLE_X):
    """upper half height of the cowl above the axis at y (rises into the wing between the LE and TE)."""
    yle, yte, zle, zte, tc = wing_sec(ax)
    zc = axis_z(y)
    if yte <= y <= yle:
        lo, up = wing_lower_upper(ax, y)
        return max(r, lo + 0.55 * (up - lo) - zc)
    if y > yle:
        hu_le = max(r, zle - zc)
        f = min((y - yle) / 0.6, 1.0)
        return hu_le + (r - hu_le) * f
    lo, up = wing_lower_upper(ax, yte + 1e-6)
    hu_te = max(r, lo + 0.55 * (up - lo) - zc)
    f = min((yte - y) / 0.55, 1.0)
    return hu_te + (r - hu_te) * f


def nring(y, r, hw, hu, side):
    cx = side * S.NACELLE_X
    zc = axis_z(y)
    pts = []
    for k in range(NPHI):
        a = 2 * math.pi * k / NPHI
        c, s = math.cos(a), math.sin(a)
        pts.append((cx + hw * c, y, zc + (hu if s > 0 else r) * s))
    return pts


def nacelle(side=-1):
    lip = S.INTAKE_LIP_Y
    segs = []                                               # (y, r, hw, hu, material of the faces from the previous ring)
    segs.append((1.60, 0.200, 0.200, 0.200, None))          # compressor face
    segs.append((1.95, 0.200, 0.200, 0.200, 'metal_dark'))
    segs.append((lip - 0.004, 0.212, 0.212, 0.212, 'metal_dark'))
    segs.append((lip + 0.012, 0.232, 0.232, 0.232, 'me262_skin'))
    ys = [lip] + [round(lip - 0.125 * i, 4) for i in range(1, 40) if lip - 0.125 * i > -1.761 + 0.02] + [-1.761]
    for y in ys:
        r, hw = row(y)
        segs.append((y, r, hw, top_h(y, r), 'me262_skin'))
    segs.append((-1.755, 0.228, 0.212, 0.228, 'me262_skin'))
    segs.append((-1.30, 0.220, 0.205, 0.220, HEAT))
    mb = MB()
    rings = [nring(y, r, hw, hu, side) for y, r, hw, hu, m in segs]
    ids = [[mb.add_v(p) for p in rg] for rg in rings]
    n = NPHI
    for i in range(1, len(ids)):
        m = segs[i][4]
        a, b = ids[i - 1], ids[i]
        for j in range(n):
            k = (j + 1) % n
            mb.face((a[j], a[k], b[k], b[j]), m)
    mb.face(list(ids[0]), 'metal_dark')                     # compressor face cap
    mb.face(list(reversed(ids[-1])), HEAT)                  # turbine cap
    return mb


def starter_bullet(side=-1):
    cx = side * S.NACELLE_X
    if S.R3A_ART:                                       # R3a: large pointed Riedel bullet, forward at the lip (~40 % of the intake area)
        prof = BULLET_R3A
        n = 32
    else:
        prof = [(S.INTAKE_LIP_Y - 0.015, 0.0), (S.INTAKE_LIP_Y - 0.03, 0.045), (S.INTAKE_LIP_Y - 0.08, 0.085), (1.85, 0.108), (1.585, 0.115)]
        n = 20
    mb = MB()
    rings = []
    for y, r in prof:
        zc = axis_z(y)
        rings.append([(cx + r * math.cos(2 * math.pi * k / n), y, zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)])
    mb.loft(rings, 'frame', cap1='ngon')
    return mb


# R3a bullet profile (y, r), pre-scale: tip 8 mm behind the lip, r 0.130 max (intake duct r 0.200-0.212)
BULLET_R3A = [(S.INTAKE_LIP_Y - 0.008, 0.0), (S.INTAKE_LIP_Y - 0.016, 0.012), (S.INTAKE_LIP_Y - 0.035, 0.040), (S.INTAKE_LIP_Y - 0.065, 0.072),
              (S.INTAKE_LIP_Y - 0.105, 0.100), (S.INTAKE_LIP_Y - 0.160, 0.120), (1.78, 0.130), (1.68, 0.129), (1.585, 0.124)]


def exhaust_cone(side=-1):
    cx = side * S.NACELLE_X
    prof = [(-1.34, 0.150), (-1.50, 0.160), (-1.68, 0.150), (-1.78, 0.105), (-1.83, 0.055), (S.EXHAUST_CONE_TIP_Y, 0.0)]
    mb = MB()
    rings = []
    for y, r in prof:
        zc = axis_z(y)
        rings.append([(cx + r * math.cos(2 * math.pi * k / 20), y, zc + r * math.sin(2 * math.pi * k / 20)) for k in range(20)])
    mb.loft(rings, HEAT, cap0='ngon')
    for k in range(3):                                      # three struts to the jet pipe (the cone does not float)
        a = math.pi / 2 + 2 * math.pi * k / 3
        zc = axis_z(-1.45)
        p0 = (cx + 0.13 * math.cos(a), -1.45, zc + 0.13 * math.sin(a))
        p1 = (cx + 0.235 * math.cos(a), -1.45, zc + 0.235 * math.sin(a))
        from me262_geom import cylinder
        cylinder(mb, p0, p1, 0.010, HEAT, 8)
    return mb
