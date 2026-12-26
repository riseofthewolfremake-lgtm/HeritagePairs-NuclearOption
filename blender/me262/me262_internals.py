"""Me 262 generator: R1 internals (simple, behind every split) and the store / weapon markers. Pre-scale. Design 4.1 / 11 (the full
internals - Jumo cores, ammo feeds, cans - are R5). Every internal solid touches its part (cradles, frames on the inner skin): nothing
floats (connectivity row). Frames and ribs are set back 30-50 mm behind every break plane (no disc in a break plane, A6M2 r8n).
"""
import math
from me262_geom import MB, box, cylinder, dedupe
import me262_spec as S
import me262_fuselage as FU
from me262_wing import wing_ring, wing_sec, wing_lower_upper, clamp_at, X_ROOT, X_IO, X_TIP
from me262_gear import skin_bottom

INSET_OUT, INSET_IN = 0.008, 0.055


def _inset(pts, c, d):
    out = []
    for p in pts:
        dx, dz = p[0] - c[0], p[2] - c[1]
        L = math.hypot(dx, dz) or 1e-9
        k = max(L - d, 0.0) / L
        out.append((c[0] + dx * k, p[1], c[1] + dz * k))
    return out


def fus_frame(mb, y_a, y_b, m='metal_dark'):
    """closed annular frame on the inner skin between stations y_a, y_b (sweep of a rectangle round the section)."""
    r = FU.body_row((y_a + y_b) / 2)
    c = (0.0, r['zw'])
    base = dedupe(FU.ring((y_a + y_b) / 2))
    o = _inset(base, c, INSET_OUT); i = _inset(base, c, INSET_IN)
    rings = []
    for po, pi in zip(o, i):
        rings.append([(po[0], y_a, po[2]), (pi[0], y_a, pi[2]), (pi[0], y_b, pi[2]), (po[0], y_b, po[2])])
    mb.loft(rings, m, wrap=True)


def fus_bulkhead(mb, y_a, y_b, m='metal_dark'):
    r = FU.body_row((y_a + y_b) / 2)
    base = _inset(FU.ring((y_a + y_b) / 2), (0.0, r['zw']), INSET_OUT)
    mb.loft([[(p[0], y_a, p[2]) for p in base], [(p[0], y_b, p[2]) for p in base]], m, cap0='ngon', cap1='ngon')


def wing_rib(mb, x_a, x_b, side=-1, m='metal_dark'):
    """closed rib frame (airfoil annulus) between |x| x_a and x_b."""
    xm = (x_a + x_b) / 2
    yle, yte, zle, zte, tc = wing_sec(xm)
    c = ((yle + yte) / 2, (zle + zte) / 2)
    base = dedupe(wing_ring(xm, side, clamp_at(xm)))
    def ins(pts, d):
        out = []
        for p in pts:
            dy, dz = p[1] - c[0], p[2] - c[1]
            L = math.hypot(dy, dz) or 1e-9
            k = max(L - d, 0.0) / L
            out.append((c[0] + dy * k, c[1] + dz * k))
        return out
    o = ins(base, INSET_OUT * 0.75); i = ins(base, 0.035)
    rings = []
    for po, pi in zip(o, i):
        rings.append([(side * x_a, po[0], po[1]), (side * x_a, pi[0], pi[1]), (side * x_b, pi[0], pi[1]), (side * x_b, po[0], po[1])])
    mb.loft(rings, m, wrap=True)


def wing_spar(mb, x_a, x_b, f, side=-1, m='metal_dark', t=0.012):
    xs = [x_a + (x_b - x_a) * k / 4 for k in range(5)]
    rings = []
    for x in xs:
        yle, yte, zle, zte, tc = wing_sec(x)
        y = yle + (yte - yle) * f
        lo, up = wing_lower_upper(x, y)
        lo += 0.006; up -= 0.006
        rings.append([(side * x, y + t / 2, lo), (side * x, y - t / 2, lo), (side * x, y - t / 2, up), (side * x, y + t / 2, up)])
    mb.loft(rings, m, cap0='ngon', cap1='ngon')


def wing_break(mb, xb, inner_side, side=-1):
    """rib + two spar stubs on one side of a wing break at |x| xb; inner_side True = the part inboard of the break."""
    s = -1 if inner_side else 1
    wing_rib(mb, xb + s * 0.03, xb + s * 0.045, side)
    for f in (0.18, 0.62):
        a, b = sorted((xb + s * 0.006, xb + s * 0.30))
        wing_spar(mb, a, b, f, side)


def tank(mb, y0, y1, r, zc, m='metal_dark'):
    cylinder(mb, (0, y0, zc), (0, y1, zc), r, m, 24)
    zb = max(skin_bottom(0.12, y0), skin_bottom(0.12, y1))
    box(mb, (-0.12, y1 + 0.04, zb), (0.12, y0 - 0.04, zc - r + 0.03), m)            # cradle down to the belly skin


# ----------------------------------------------------------------------------------------------------------------- per part
def int_fus_nose():
    mb = MB()
    fus_frame(mb, 1.45 + 0.03, 1.45 + 0.05)
    for k, (x, y, z) in S.MK108_MUZZLES.items():                    # MK 108 barrels + bodies
        cylinder(mb, (x, y - 0.06, z), (x, 2.30, z), 0.022, 'metal_dark', 12)
        cylinder(mb, (x, 2.30, z), (x, 1.95, z), 0.060, 'metal_dark', 14)
    for s in (-1, 1):                                               # ammo boxes (bottom on the skin)
        x0, x1 = sorted((s * 0.13, s * 0.42))
        zb = skin_bottom(0.42, 1.75) - 0.002
        box(mb, (x0, 1.53, zb), (x1, 1.92, 0.33), 'metal_dark')
    return mb


def int_root():
    mb = MB()
    fus_frame(mb, 1.45 - 0.05, 1.45 - 0.03)
    fus_frame(mb, -2.0 + 0.03, -2.0 + 0.05)
    tank(mb, 1.38, 0.62, 0.40, 0.00)                                 # front main 900 L
    tank(mb, -1.00, -1.50, 0.38, 0.05)                               # rear main 900 L
    for side in (-1, 1):
        wing_break(mb, X_ROOT, True, side)
    return mb


def int_fus_rear():
    mb = MB()
    fus_frame(mb, -2.0 - 0.05, -2.0 - 0.03)
    fus_frame(mb, -4.4 + 0.03, -4.4 + 0.05)
    tank(mb, -2.08, -2.55, 0.36, 0.08)                               # rear auxiliary 600 L
    zb = skin_bottom(0.15, -3.15)
    box(mb, (-0.15, -3.30, zb - 0.002), (0.15, -3.00, zb + 0.20), 'metal_dark')     # battery on the belly
    return mb


def int_fus_tail():
    mb = MB()
    fus_frame(mb, -4.4 - 0.05, -4.4 - 0.03)
    fus_bulkhead(mb, -4.75, -4.77)
    return mb


def int_wing(part, side=-1):
    mb = MB()
    if part == 'wing_inner':
        wing_break(mb, X_ROOT, False, side); wing_break(mb, X_IO, True, side)
        from me262_gear import main_geom, TRUNNION
        g = main_geom(side)
        p = g['pivot']
        for dy in (-TRUNNION['bracket_dy'], TRUNNION['bracket_dy']):       # trunnion brackets, skin to skin
            xs = [abs(p.x) - 0.08, abs(p.x) + 0.08]
            rings = []
            for x in xs:
                lo, up = wing_lower_upper(x, p.y + dy)
                rings.append([(side * x, p.y + dy - 0.006, lo + 0.005), (side * x, p.y + dy + 0.006, lo + 0.005),
                              (side * x, p.y + dy + 0.006, up - 0.005), (side * x, p.y + dy - 0.006, up - 0.005)])
            mb.loft(rings, 'metal_dark', cap0='ngon', cap1='ngon')
    elif part == 'wing_outer':
        wing_break(mb, X_IO, False, side); wing_break(mb, X_TIP, True, side)
    elif part == 'wing_tip':
        wing_rib(mb, X_TIP + 0.03, X_TIP + 0.045, side)
    return mb


def gun_ports():
    mb = MB()
    for k, (x, y, z) in S.MK108_MUZZLES.items():
        cylinder(mb, (x, y - 0.09, z), (x, y + 0.012, z), 0.032, 'metal_dark', 16)
    return mb


def r4m_points(side):
    """hardpoint (rack top centre on the wing lower skin) and the 12 rail launch points (pre-scale)."""
    rk = S.R4M_RACK
    cx = side * (rk['x'][0] + rk['x'][1]) / 2
    cy = (rk['y'][0] + rk['y'][1]) / 2
    lo, up = wing_lower_upper(abs(cx), cy)
    hp = (cx, cy, lo)
    a, b = S.R4M_RAIL_FIRST, S.R4M_RAIL_LAST
    rails = []
    for i in range(rk['rails']):
        t = i / (rk['rails'] - 1)
        rails.append((side * (a[0] + (b[0] - a[0]) * t), a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t))
    return hp, rails
