"""Me 262 generator: tricycle gear (round R1, outline). Main legs fold INWARD about the spec hinge (79 deg), the nose leg swings AFT
(108 deg); the retraction sign is chosen from the geometry (main wheel must end inboard, nose wheel aft), never assumed. Wheel radii
are the flight-model radii (spec r_fm, 0.385 / 0.303 pre-scale): with the larger mesh radius the two stowed main wheels would overlap
at the centreline by ~2 cm in each well. Wells: cutter solids (closed) for the belly cut-outs + open-bottom liner cups.
"""
import math
from mathutils import Vector as V, Quaternion
from me262_geom import MB, cylinder, wheel, box
import me262_spec as S

MAIN_W, NOSE_W = 0.160, 0.120            # tyre widths (Inference)
LEG_R, NOSE_LEG_R = 0.055, 0.050


def rot_about(p, c, axis, deg):
    q = Quaternion(V(axis).normalized(), math.radians(deg))
    return V(c) + q @ (V(p) - V(c))


def main_geom(side):
    """pre-scale: hinge point, axis, angle (signed so the wheel ends inboard), wheel centre down, knee."""
    h = S.MAIN_HINGE
    pivot = V((side * h['point'][0], h['point'][1], h['point'][2]))
    ax = V(h['axis_left'])
    if side > 0:
        ax = V((-ax.x, ax.y, ax.z))
    wc = V((side * S.MAIN_WHEEL['down'][0], S.MAIN_WHEEL['down'][1], S.MAIN_WHEEL['down'][2]))
    best = None
    for sg in (1, -1):
        up = rot_about(wc, pivot, ax, sg * h['angle_deg'])
        if best is None or abs(up.x) < abs(best[1].x):
            best = (sg, up)
    return dict(pivot=pivot, axis=ax, deg=best[0] * h['angle_deg'], wheel_down=wc, wheel_up=best[1],
                knee=V((side * 1.360, wc.y - 0.003, wc.z)), r=S.MAIN_WHEEL['r_fm'])


def nose_geom():
    h = S.NOSE_HINGE
    pivot = V(h['point']); ax = V(h['axis'])
    wc = V(S.NOSE_WHEEL['down'])
    best = None
    for sg in (1, -1):
        up = rot_about(wc, pivot, ax, sg * h['angle_deg'])
        if best is None or up.y < best[1].y:
            best = (sg, up)
    return dict(pivot=pivot, axis=ax, deg=best[0] * h['angle_deg'], wheel_down=wc, wheel_up=best[1], r=S.NOSE_WHEEL['r_fm'])


TRUNNION = dict(r=0.040, half=0.125, bracket_dy=0.115)


def main_leg(side):
    g = main_geom(side)
    mb = MB()
    ax = g['axis'].normalized()
    cylinder(mb, g['pivot'] - ax * TRUNNION['half'], g['pivot'] + ax * TRUNNION['half'], TRUNNION['r'], 'gear_metal', 14)  # trunnion on the hinge axis
    top = g['pivot'] + V((0, 0, 0.0))
    cylinder(mb, top, g['knee'] + V((0, 0, 0.05)), LEG_R, 'gear_metal', 14)                  # oleo
    cylinder(mb, g['knee'] + V((0, 0, 0.05)), g['knee'] - V((0, 0, 0.06)), LEG_R * 1.25, 'gear_metal', 14)   # axle boss
    axle_in = V((g['wheel_down'].x + side * MAIN_W * 0.30, g['knee'].y, g['knee'].z))
    cylinder(mb, g['knee'], axle_in, 0.035, 'gear_metal', 12)                                 # axle stub (into the hub)
    return mb, g


def main_wheel(side):
    g = main_geom(side)
    mb = MB()
    wheel(mb, g['wheel_down'], (1, 0, 0), g['r'], MAIN_W, 'tyre', 'gear_metal')
    return mb


def nose_leg():
    g = nose_geom()
    mb = MB()
    wc = g['wheel_down']
    crown = V((0, wc.y - 0.05, wc.z + g['r'] + 0.07))
    cylinder(mb, g['pivot'] - V((TRUNNION['half'], 0, 0)), g['pivot'] + V((TRUNNION['half'], 0, 0)), TRUNNION['r'], 'gear_metal', 14)
    cylinder(mb, g['pivot'], crown + V((0, 0, 0.02)), NOSE_LEG_R, 'gear_metal', 14)
    box(mb, (-NOSE_W / 2 - 0.035, crown.y - 0.045, crown.z - 0.015), (NOSE_W / 2 + 0.035, crown.y + 0.045, crown.z + 0.035), 'gear_metal')
    for s in (-1, 1):                                                         # fork blades down to the axle
        x = s * (NOSE_W / 2 + 0.02)
        box(mb, (x - 0.012, crown.y - 0.03, wc.z - 0.02), (x + 0.012, crown.y + 0.03, crown.z), 'gear_metal')
        box(mb, (x - 0.012, min(crown.y, wc.y) - 0.03, wc.z - 0.03), (x + 0.012, max(crown.y, wc.y) + 0.03, wc.z + 0.03), 'gear_metal')
    cylinder(mb, (-(NOSE_W / 2 + 0.035), wc.y, wc.z), ((NOSE_W / 2 + 0.035), wc.y, wc.z), 0.02, 'gear_metal', 10)
    return mb, g


def nose_wheel():
    g = nose_geom()
    mb = MB()
    wheel(mb, g['wheel_down'], (1, 0, 0), g['r'], NOSE_W, 'tyre', 'gear_metal')
    return mb


# ----------------------------------------------------------------------------------------------------------------- wells (pre-scale)
MAIN_WELL_R = 0.405
MAIN_WELL_TOP = -0.05 if S.R3_DETAIL else -0.13      # R3: the stowed wheel (lying almost flat, top z -0.096) cleared the R1 roof only through it
if S.R3A_ART:
    MAIN_WELL_TOP = -0.072       # R3a: the R3 roof (-0.05) lay ABOVE the cockpit floor (-0.061 .. -0.055), so the floor showed in the well
SLOT = dict(x=(0.70, 1.60), dy=0.075, top=-0.245)
NOSE_BAY = dict(x=0.118 if S.R3_DOORS else 0.095, y=(1.67, 3.37), top=0.22)   # R3: widened so the fork (+-0.107) clears the bay edges and the open doors


def main_well_centre(side):
    g = main_geom(side)
    return V((g['wheel_up'].x, g['wheel_up'].y, 0.0))


def disc_prism(mb, cx, cy, r, z0, z1, m, n=28):
    rings = []
    for z in (z0, z1):
        rings.append([(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)])
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


def stadium(r, n=14):
    """one shared belly well for both stowed main wheels (the two wheel circles almost meet at the centreline, so no keel is
    left between them): two half circles joined by straight sides, CCW, pre-scale."""
    c = main_well_centre(1)
    pts = []
    for k in range(n + 1):                       # right half circle, from -90 to +90 deg
        a = -math.pi / 2 + math.pi * k / n
        pts.append((c.x + r * math.cos(a), c.y + r * math.sin(a)))
    for k in range(n + 1):                       # left half circle, from +90 to 270 deg
        a = math.pi / 2 + math.pi * k / n
        pts.append((-c.x + r * math.cos(a), c.y + r * math.sin(a)))
    return pts


def main_cutter():
    mb = MB()
    pts = stadium(MAIN_WELL_R)
    mb.loft([[(x, y, -1.0) for x, y in pts], [(x, y, MAIN_WELL_TOP) for x, y in pts]], 'metal_dark', cap0='ngon', cap1='ngon')
    return mb


SLOT_HW = 0.085


def slot_path(side, n=10):
    """(x, y, z_top) along the stowed leg from just outboard of the pivot to the well (pre-scale); the projection of the swing on the
    xy plane stays on this line (the 4 deg axis toe moves y in proportion to x)."""
    g = main_geom(side)
    knee = g['knee'] + V((0, 0, 0.05))
    out = []
    for i in range(n + 1):
        s_ = -0.10 + 1.10 * i / n
        p = g['pivot'] + (knee - g['pivot']) * s_
        q = rot_about(p, g['pivot'], g['axis'], g['deg'])
        out.append((q.x, q.y, q.z + 0.075))
    return out


def slot_cutter(side):
    mb = MB()
    rings = [[(x, y - SLOT_HW, -1.0), (x, y + SLOT_HW, -1.0), (x, y + SLOT_HW, zt), (x, y - SLOT_HW, zt)] for x, y, zt in slot_path(side)]
    mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
    return mb


def trough_cutter():
    """gun troughs: one cylinder per MK 108 line from just behind the port forward past the nose (the skin ahead of each muzzle)."""
    import me262_spec as S
    mb = MB()
    for k, (x, y, z) in S.MK108_MUZZLES.items():
        cylinder(mb, (x, y - 0.03, z), (x, S.NOSE_Y + 0.3, z), 0.042, 'metal_dark', 16)
    return mb


def nose_cutter():
    mb = MB()
    box(mb, (-NOSE_BAY['x'], NOSE_BAY['y'][0], -1.0), (NOSE_BAY['x'], NOSE_BAY['y'][1], NOSE_BAY['top']), 'metal_dark')
    return mb


def skin_bottom(x, y):
    """z of the outermost lower skin (body or wing) at (x, y), pre-scale, + 8 mm inside."""
    import me262_fuselage as FU
    from me262_wing import wing_lower_upper, X_STUB_IN
    r = FU.body_row(y)
    zs = []
    if abs(x) < r['hw']:
        q = min(abs(x) / r['hw'], 1.0)
        zs.append(r['zw'] - (r['zw'] - r['zb']) * (1 - q ** r['nb']) ** (1 / r['nb']))
    if abs(x) >= X_STUB_IN:
        lu = wing_lower_upper(abs(x), y)
        if lu:
            zs.append(lu[0])
    return (min(zs) if zs else -0.5) + 0.008


def wall(mb, path, top, t, m, closed=False):
    """thin closed wall along a polyline in xy (pre-scale): bottom follows the lower skin, top flat (number) or per point (list)."""
    n = len(path)
    rings = []
    for i, (x, y) in enumerate(path):
        a = path[i - 1] if (i > 0 or closed) else path[i]
        b = path[(i + 1) % n] if (i < n - 1 or closed) else path[i]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-9
        nx, ny = -dy / L * t / 2, dx / L * t / 2
        zb = skin_bottom(x, y)
        zt = top[i] if isinstance(top, (list, tuple)) else top
        rings.append([(x - nx, y - ny, zb), (x + nx, y + ny, zb), (x + nx, y + ny, zt), (x - nx, y - ny, zt)])
    if closed:
        mb.loft(rings, m, wrap=True)
    else:
        mb.loft(rings, m, cap0='ngon', cap1='ngon')


def plate(mb, path, z, t, m):
    """closed flat plate over a convex footprint."""
    rings = [[(x, y, z) for x, y in path], [(x, y, z + t) for x, y in path]]
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


def main_liner(t=0.004):
    mb = MB()
    wall(mb, stadium(MAIN_WELL_R + 0.002 + t / 2), MAIN_WELL_TOP + 0.002, t, 'metal_dark', closed=True)
    plate(mb, stadium(MAIN_WELL_R + 0.002 + t), MAIN_WELL_TOP + 0.001, t, 'metal_dark')
    return mb


def slot_liner(side, t=0.004):
    """two side walls + a sloped roof along the slot path + an outboard end wall (pre-scale)."""
    sp = slot_path(side)
    mb = MB()
    d = SLOT_HW + 0.002 + t / 2
    for s_ in (-1, 1):
        wall(mb, [(x, y + s_ * d) for x, y, z in sp], [z + 0.002 for x, y, z in sp], t, 'metal_dark')
    x0, y0, z0 = sp[0]
    wall(mb, [(x0, y0 - d + 2 * d * i / 4) for i in range(5)], z0 + 0.002, t, 'metal_dark')
    rings = [[(x, y - d - t, z + 0.001), (x, y + d + t, z + 0.001), (x, y + d + t, z + 0.001 + t), (x, y - d - t, z + 0.001 + t)] for x, y, z in sp]
    mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
    return mb


def nose_liner(t=0.004):
    x, (y0, y1), top = NOSE_BAY['x'] + 0.002 + t / 2, NOSE_BAY['y'], NOSE_BAY['top'] + 0.002
    y0 -= 0.002 + t / 2; y1 += 0.002 + t / 2
    mb = MB()
    path = [(x, y0), (x, (y0 + y1) / 2), (x, y1), (0, y1), (-x, y1), (-x, (y0 + y1) / 2), (-x, y0), (0, y0)]
    fine = []
    for i in range(len(path)):
        a, b = path[i], path[(i + 1) % len(path)]
        for k in range(4):
            fine.append((a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4))
    wall(mb, fine, top + t, t, 'metal_dark', closed=True)
    plate(mb, [(-x - t, y0 - t), (x + t, y0 - t), (x + t, y1 + t), (-x - t, y1 + t)], top - 0.001, t, 'metal_dark')
    return mb
