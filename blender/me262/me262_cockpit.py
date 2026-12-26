"""Me 262 generator: R1 cockpit box (outline only; the period cockpit is R4). Floor, side walls, rear bulkhead, instrument panel with
a coaming, seat (pan + armoured back + head plate) on the centreline (design C8), stick column, two throttle levers on the left console.
No pedals, no ejection seat. Empties for the stock pilot figure: pilot_eye (spec EYE) and pilot_seat (seat pan, centreline).
All closed boxes / cylinders (two-sided by construction). Pre-scale.
"""
from me262_geom import MB, box, cylinder
import me262_spec as S

FLOOR = S.FLOOR_Z
TUB_Y = (-0.95, 0.30)
TUB_X = 0.36
SEAT_PAN_Z = 0.040
SEAT_Y = (-0.84, -0.47)


def tub():
    mb = MB()
    t = 0.006
    box(mb, (-TUB_X, TUB_Y[0], FLOOR - t), (TUB_X, TUB_Y[1], FLOOR), 'interior')                 # floor
    for s in (-1, 1):
        x0, x1 = sorted((s * TUB_X, s * (TUB_X + t)))
        box(mb, (x0, TUB_Y[0], FLOOR - t), (x1, TUB_Y[1], 0.40), 'interior')                    # side walls
    if S.R3A_ART:                                                                                # R3a: follow the hull section
        contour_slab(mb, TUB_Y[0] - t, TUB_Y[0], FLOOR - t, 0.52, TUB_X, 'interior')              # rear bulkhead
        contour_slab(mb, S.PANEL_Y, S.PANEL_Y + 0.012, 0.16, S.PANEL_Z[1], S.PANEL_HALF_WIDTH, 'interior')        # instrument panel
        contour_slab(mb, S.PANEL_Y, S.PANEL_Y + 0.16, S.PANEL_Z[1], S.PANEL_Z[1] + 0.03, S.PANEL_HALF_WIDTH + 0.01, 'interior')   # coaming
    else:
        box(mb, (-TUB_X, TUB_Y[0] - t, FLOOR - t), (TUB_X, TUB_Y[0], 0.52), 'interior')              # rear bulkhead
        # instrument panel (face at PANEL_Y) + coaming
        box(mb, (-S.PANEL_HALF_WIDTH, S.PANEL_Y, 0.16), (S.PANEL_HALF_WIDTH, S.PANEL_Y + 0.012, S.PANEL_Z[1]), 'interior')
        box(mb, (-S.PANEL_HALF_WIDTH - 0.01, S.PANEL_Y, S.PANEL_Z[1]), (S.PANEL_HALF_WIDTH + 0.01, S.PANEL_Y + 0.16, S.PANEL_Z[1] + 0.03), 'interior')
    box(mb, (-0.12, S.PANEL_Y + 0.006, FLOOR), (0.12, S.PANEL_Y + 0.02, 0.16), 'interior')       # sub-panel
    # consoles
    box(mb, (-TUB_X, -0.60, 0.12), (-0.26, 0.10, 0.20), 'interior')
    box(mb, (0.26, -0.60, 0.12), (TUB_X, 0.10, 0.20), 'interior')
    return mb


def contour_slab(mb, y0, y1, z0, z1, hw_max, m, margin=0.022, n=10):
    """closed slab y0..y1, z0..z1 whose half-width at each height is min(hw_max, hull inside width - margin) over the slab's y range
    (R3a: nothing of the cockpit pokes through the skin or the glass)."""
    import me262_fuselage as FU
    zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
    hw = [max(0.02, min(hw_max, min(FU.inner_hw(y, z) for y in (y0, (y0 + y1) / 2, y1)) - margin)) for z in zs]
    sec = [(w, z) for w, z in zip(hw, zs)] + [(-w, z) for w, z in reversed(list(zip(hw, zs)))]
    mb.loft([[(x, y1, z) for x, z in sec], [(x, y0, z) for x, z in sec]], m, cap0='ngon', cap1='ngon')


def seat():
    mb = MB()
    box(mb, (-0.20, SEAT_Y[0], SEAT_PAN_Z - 0.03), (0.20, SEAT_Y[1], SEAT_PAN_Z), 'interior')             # pan
    box(mb, (-0.21, SEAT_Y[0] - 0.03, SEAT_PAN_Z - 0.03), (0.21, SEAT_Y[0], 0.62), 'interior')            # armoured back
    box(mb, (-0.13, SEAT_Y[0] - 0.045, 0.60), (0.13, SEAT_Y[0] - 0.015, 0.80), 'interior')               # head armour
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.20, s * 0.215))
        box(mb, (x0, SEAT_Y[0], SEAT_PAN_Z - 0.03), (x1, SEAT_Y[1], SEAT_PAN_Z + 0.12), 'interior')     # bucket sides
    box(mb, (-0.12, SEAT_Y[0] + 0.05, FLOOR), (0.12, SEAT_Y[0] + 0.20, SEAT_PAN_Z - 0.03), 'interior')    # pedestal on the floor
    return mb


def stick():
    mb = MB()
    b = S.STICK_BASE
    box(mb, (b[0] - 0.05, b[1] - 0.05, FLOOR), (b[0] + 0.05, b[1] + 0.05, FLOOR + 0.03), 'interior')
    cylinder(mb, (b[0], b[1], FLOOR + 0.03), (b[0], b[1] - 0.06, FLOOR + 0.55), 0.014, 'metal_dark', 10)
    cylinder(mb, (b[0], b[1] - 0.06, FLOOR + 0.55), (b[0], b[1] - 0.07, FLOOR + 0.66), 0.022, 'metal_dark', 10)
    return mb


def throttles():
    mb = MB()
    x0, x1 = S.THROTTLES['x']; y0, y1 = S.THROTTLES['y']; z0, z1 = S.THROTTLES['z']
    box(mb, (x0 - 0.01, y0, 0.20), (x1 + 0.01, y1, 0.215), 'interior')                    # quadrant on the console
    for x in (x0 + 0.02, x1 - 0.02):
        cylinder(mb, (x, (y0 + y1) / 2, 0.215), (x, (y0 + y1) / 2 + 0.03, z1), 0.008, 'metal_dark', 8)
        box(mb, (x - 0.012, (y0 + y1) / 2 + 0.015, z1 - 0.01), (x + 0.012, (y0 + y1) / 2 + 0.045, z1 + 0.02), 'metal_dark')
    return mb


def revi():
    """reflector-sight body placeholder on its mount (right of centre, spec C8 note), glass not modelled in R1."""
    mb = MB()
    c = S.REVI['centre']
    box(mb, (c[0] - 0.035, c[1] - 0.06, S.PANEL_Z[1] + 0.03), (c[0] + 0.035, c[1] + 0.085, c[2] - 0.04), 'metal_dark')
    return mb


# ============================================================================================================ R4: the period cockpit
# design 5 (layout and rules), me262_ck_layout (numbers shared with the dial atlas and the plugin stub). Every piece is a closed solid.
# r4_objects() returns the objects for build_me262 in creation order (parents first):
#   dict(name, mb, mats, parent, origin (pre-scale point or None = bbox centre), rot ('panel' = local X toward the pilot, Z up; None =
#   identity), info, fix_winding)
import math as _m
from mathutils import Vector as _V
import me262_ck_layout as L

_PN = _V((0, -1, 0))        # panel normal, toward the pilot
_PU = _V((0, 0, 1))
_RT = _V((1, 0, 0))


def _t(p):
    return tuple(p)


def prism(mb, pts, n, t, mat, uvf=None):
    """closed plate: polygon pts (fan-able from its centroid) extruded by t along n; uvf(point) gives the dial-atlas UV of a corner."""
    pts = [_V(p) for p in pts]
    n = _V(n)
    c = sum(pts, _V()) / len(pts)
    front = [p + n * t for p in pts]
    ib = [mb.add_v(_t(p)) for p in pts]; jf = [mb.add_v(_t(p)) for p in front]
    cb = mb.add_v(_t(c)); cf = mb.add_v(_t(c + n * t))
    N = len(pts)
    U = (lambda *q: [uvf(x) for x in q]) if uvf else (lambda *q: None)
    for j in range(N):
        k = (j + 1) % N
        mb.face((cf, jf[j], jf[k]), mat, U(c + n * t, front[j], front[k]))
        mb.face((cb, ib[k], ib[j]), mat, U(c, pts[k], pts[j]))
        mb.face((ib[j], ib[k], jf[k], jf[j]), mat, U(pts[j], pts[k], front[k], front[j]))


def circle(c, n, up, r, N=32, phase=0.0):
    n = _V(n).normalized(); up = _V(up)
    up = (up - n * up.dot(n)).normalized()
    rt = up.cross(n).normalized()
    return [_V(c) + (up * _m.cos(phase + 2 * _m.pi * k / N) + rt * _m.sin(phase + 2 * _m.pi * k / N)) * r for k in range(N)], up, rt


def disc(mb, c, n, up, r, t, mat, region=None, N=32):
    """closed disc of thickness t; the face (+n side) maps the dial-atlas region (pilot's right = +u, up = +v)."""
    pts, up_, rt = circle(c, n, up, r, N)
    c = _V(c)
    uvf = (lambda q: L.gauge_uv(region, max(-1.0, min(1.0, (q - c).dot(rt) / r)), max(-1.0, min(1.0, (q - c).dot(up_) / r)))) if region else None
    prism(mb, pts, n, t, mat, uvf)


def ring(mb, c, n, r_out, r_in, t, mat, N=32):
    """closed annulus (bezel) of depth t along n."""
    c = _V(c); n = _V(n).normalized()
    o0, _, _ = circle(c, n, _PU if abs(n.z) < 0.9 else _RT, r_out, N)
    i0, _, _ = circle(c, n, _PU if abs(n.z) < 0.9 else _RT, r_in, N)
    rings = [[_t(p) for p in i0], [_t(p) for p in o0], [_t(p + n * t) for p in o0], [_t(p + n * t) for p in i0]]
    mb.loft(rings, mat, wrap=True)


def tube(mb, a, b, r, mat, n=10, r_b=None):
    cylinder(mb, _t(a), _t(b), r, mat, n, r_b=r_b)


def hull_hw(y, z, margin):
    import me262_fuselage as FU
    return max(0.02, FU.inner_hw(y, z) - margin)


def contour_slab_full(mb, y0, y1, z0, z1, m, margin=0.006, n=16, hw_max=2.0):
    """closed slab y0..y1, z0..z1 out to the hull (inner_hw - margin at the narrower of its two faces): the R4 closure pieces."""
    contour_slab(mb, y0, y1, z0, z1, hw_max, m, margin=margin, n=n)


def sill_z(y):
    import me262_fuselage as FU
    w = FU.canopy_w(y)
    if w is None:
        r = FU.body_row(y); w = FU.w_open(y, r)
    return FU.upper_z(FU.body_row(y), w), w


def lining(side):
    """R4 closed side lining of the tub: from the floor up the tub wall (|x| = TUB_X) to the shelf at z 0.40, out along the shelf to the
    hull, and up the hull contour to the canopy sill. One closed loft over the tub length (6 mm thick)."""
    import me262_fuselage as FU
    ys = [TUB_Y[0] + (L.BULKHEAD_Y - TUB_Y[0]) * i / 14 for i in range(15)]
    rings = []
    th = 0.006
    for y in ys:
        zs = min(sill_z(y + dy)[0] for dy in (-0.04, 0.0, 0.04))      # the sill dips at the tub ends: stay under its lowest point nearby
        zsh = min(0.40, zs - 0.05)
        prof = [(TUB_X, FLOOR - 0.006), (TUB_X, zsh)]
        x_sh = hull_hw(y, zsh, 0.022)
        prof.append((max(TUB_X + 0.01, x_sh), zsh))
        nz = 6
        for i in range(1, nz + 1):
            z = zsh + (zs - 0.060 - zsh) * i / nz
            prof.append((max(TUB_X + 0.01, min(hull_hw(y, z, 0.022), x_sh)), z))
        outer = [(x + th, z) for x, z in prof]       # toward the hull
        ring_ = [(side * x, y, z) for x, z in prof] + [(side * x, y, z) for x, z in reversed(outer)]
        rings.append(ring_)
    mb2 = MB()
    mb2.loft(rings, 'ck_grey', cap0='ngon', cap1='ngon')
    for yf in (-0.80, -0.56, 0.05):                         # fuselage frames standing 12 mm off the lining (detail, period)
        zs, ws = sill_z(yf)
        zsh = min(0.40, zs - 0.03)
        box(mb2, (side * TUB_X - (0.012 if side > 0 else 0), yf - 0.010, FLOOR + 0.10), (side * TUB_X + (0 if side > 0 else 0.012), yf + 0.010, zsh), 'ck_grey')
    return mb2


def gauge_face(mb, d, region, title_i):
    """dial face (gauges atlas), black bezel ring, title plate under the dial (labels strip)."""
    c = _V((d['x'], L.PANEL_Y, d['z']))
    disc(mb, c + _PN * 0.0005, _PN, _PU, d['r'], 0.004, 'gauges', region)                  # face 4.5 mm proud of the panel
    rm = d.get('ring', 'ck_black')                                                          # R4a: coloured rings mark the engine groups
    ring(mb, c, _PN, d['r'] + (0.006 if rm == 'ck_black' else 0.0065), d['r'] - 0.0015, 0.009, rm)   # bezel, 6 mm rim, 9 mm deep
    if title_i is not None:
        w, h = max(0.040, d['r'] * 1.5), 0.0075
        z = d['z'] - d['r'] - 0.0115
        p0 = [_V((d['x'] - w / 2, L.PANEL_Y, z - h / 2)), _V((d['x'] + w / 2, L.PANEL_Y, z - h / 2)), _V((d['x'] + w / 2, L.PANEL_Y, z + h / 2)),
              _V((d['x'] - w / 2, L.PANEL_Y, z + h / 2))]
        x0 = d['x'] - w / 2
        prism(mb, p0, _PN, 0.0015, 'gauges', lambda q: L.title_uv(title_i, max(0.0, min(1.0, (q.x - x0) / w)), max(0.0, min(1.0, (q.z - (z - h / 2)) / h))))


def needle_mb(c, r, kind, zero_deg):
    """needle in its rest pose pointing at the scale's first value (A6M2 r8 shape: sword with a counterweight tail), 1 mm thick."""
    n = _PN
    a = _m.radians(zero_deg)
    up = _PU * _m.cos(a) + _RT * _m.sin(a)
    rt = _RT * _m.cos(a) - _PU * _m.sin(a)
    nm = MB()
    if kind == 'ball':
        disc(nm, c - _PU * (r * 0.62) + n * 0.003, n, _PU, r * 0.11, 0.002, 'gauges', 'ball', N=12)
        return nm
    if kind == 'card':
        disc(nm, c + n * 0.0047, n, _PU, r * 0.92, 0.0010, 'gauges', 'compass_card', N=40)
        return nm
    Lh = r * (0.86 if kind == 'needle' else 0.58)
    w = r * (0.055 if kind == 'needle' else 0.085)
    tail = r * 0.24
    o = n * (0.0045 if kind == 'needle' else 0.0038)
    pts = [c - up * tail - rt * w * 1.4, c - up * tail + rt * w * 1.4, c + rt * w, c + up * (0.80 * Lh) + rt * w * 0.7, c + up * Lh,
           c + up * (0.80 * Lh) - rt * w * 0.7, c - rt * w]
    pts = [p + o for p in pts]
    region = 'needle' if kind == 'needle' else 'needle_short'
    prism(nm, pts, n, 0.0009, 'gauges', lambda q: L.gauge_uv(region, 0.0, max(-0.9, min(0.9, (q - c - o).dot(up) / max(Lh, 1e-6)))))
    disc(nm, c + o + n * 0.0009, n, _PU, r * 0.085, 0.0012, 'gauges', 'hub', N=12)
    return nm


def panel_and_shell():
    """ck_tub (R4): floor, lined side walls, rear bulkhead, the full forward bulkhead, main + lower panel, coaming to the skin, consoles,
    quadrant, trim wheel, selectors, right console boxes, dial faces / bezels / titles, lamp lenses, tac screen bezel, Revi column foot."""
    mb = MB()
    t = 0.006
    # floor (between the tub walls) and the R4 closure: linings, forward bulkhead (keel .. coaming), rear bulkhead
    box(mb, (-TUB_X - t, TUB_Y[0], FLOOR - t), (TUB_X + t, L.BULKHEAD_Y, FLOOR), 'ck_grey')
    for s in (-1, 1):
        mb.extend(lining(s))
    contour_slab(mb, L.BULKHEAD_Y, L.BULKHEAD_Y + 0.008, FLOOR - 0.006, L.COAMING['z'] + 0.004, 2.0, 'ck_grey', margin=0.026, n=18)
    if getattr(S, 'R5_INTERNALS', False):   # R5: decking ahead of the forward bulkhead just under the windscreen side glass (lower edge z 0.50-0.58);
        contour_slab(mb, L.BULKHEAD_Y + 0.008, 0.59, 0.488, 0.494, 2.0, 'ck_grey', margin=0.010, n=4)   # the void below showed the front tank
    contour_slab(mb, TUB_Y[0] - t, TUB_Y[0], FLOOR - t, 0.47, 2.0, 'ck_grey', margin=0.024, n=12)
    # main panel (black crinkle), lower panel, coaming (to the skin, 6 mm margin)
    contour_slab(mb, L.PANEL_Y, L.PANEL_Y + L.PANEL_T, L.PANEL_Z[0], L.PANEL_Z[1], S.PANEL_HALF_WIDTH, 'ck_black', margin=0.024)
    box(mb, (-L.SUB['half'], L.SUB['y'], L.SUB['z0']), (L.SUB['half'], L.SUB['y'] + 0.010, L.SUB['z1']), 'ck_black')
    for s in (-1, 1):                                                                       # side cheeks: lower panel to the bulkhead
        x0, x1 = sorted((s * L.SUB['half'], s * (L.SUB['half'] + 0.008)))
        box(mb, (x0, L.SUB['y'], L.SUB['z0']), (x1, L.BULKHEAD_Y, L.SUB['z1']), 'ck_grey')
    c = L.COAMING
    contour_slab(mb, c['y0'], c['y1'], c['z'], c['z'] + c['t'], 2.0, 'ck_black', margin=0.006, n=8)
    hw = hull_hw(c['y0'], c['z'] + c['t'] / 2, 0.012)
    tube(mb, (-hw, c['y0'], c['z'] + c['t'] / 2), (hw, c['y0'], c['z'] + c['t'] / 2), c['lip'], 'ck_black', 12)      # padded roll
    # consoles (RLM 66), quadrant (black), trim wheel, selectors
    for cs in (L.CONSOLE_L, L.CONSOLE_R):
        box(mb, (cs['x0'], cs['y'][0], 0.080), (cs['x1'], cs['y'][1], cs['z']), 'ck_grey')
    q = L.QUAD
    box(mb, (q['x'][0], q['y'][0], q['z'][0]), (q['x'][1], q['y'][1], q['z'][1]), 'ck_black')
    for x in L.THROT['x']:                                                                  # lever slots (dark strips) and the travel marks
        box(mb, (x - 0.006, -0.335, q['z'][1]), (x + 0.006, -0.165, q['z'][1] + 0.0015), 'metal_dark')
    for yy in (-0.315, -0.240, -0.180):
        box(mb, (q['x'][0] + 0.003, yy - 0.002, q['z'][1]), (q['x'][0] + 0.014, yy + 0.002, q['z'][1] + 0.002), 'lens_white')
    tr = L.TRIM
    if L.R4A:
        hand_wheel(mb, (tr['x'] - tr['w'] / 2, tr['y'], tr['z']), tr['r'], tr['w'])           # R4a review item 8: a hand wheel, not a comb
    else:
        disc(mb, (tr['x'] - tr['w'] / 2, tr['y'], tr['z']), (1, 0, 0), (0, 0, 1), tr['r'], tr['w'], 'ck_black', N=36)
        for k in range(12):                                                                     # grip notches on the rim
            a = 2 * _m.pi * k / 12
            p = _V((tr['x'] - tr['w'] / 2 - 0.002, tr['y'] + _m.sin(a) * tr['r'], tr['z'] + _m.cos(a) * tr['r']))
            if p.z > CONSOLE_TOP + 0.01:
                box(mb, (p.x, p.y - 0.004, p.z - 0.004), (p.x + tr['w'] + 0.004, p.y + 0.004, p.z + 0.004), 'frame')
    for nm, (x, y) in L.SELECTORS.items():
        box(mb, (x - 0.025, y - 0.030, L.CONSOLE_L['z']), (x + 0.025, y + 0.030, L.CONSOLE_L['z'] + 0.008), 'ck_black')   # selector plate
        tube(mb, (x, y, L.CONSOLE_L['z'] + 0.008), (x, y + 0.010, L.CONSOLE_L['z'] + 0.070), 0.0045, 'frame', 8)
        disc(mb, (x, y + 0.010, L.CONSOLE_L['z'] + 0.070), (0, 0, 1), (0, 1, 0), 0.012 if nm == 'gear' else 0.010, 0.018,
             'lamp_red_knob' if nm == 'gear' else 'ck_black', N=12)
    # right console: FuG 16ZY control box (face from the atlas), oxygen regulator on the wall, electrics panel with toggles
    r = L.RADIO
    box(mb, (r['x'][0], r['y'][0], r['z'][0]), (r['x'][1], r['y'][1], r['z'][1]), 'ck_black')
    pts = [_V((r['x'][0] + 0.006, r['y'][0] + 0.006, r['z'][1])), _V((r['x'][1] - 0.006, r['y'][0] + 0.006, r['z'][1])),
           _V((r['x'][1] - 0.006, r['y'][1] - 0.006, r['z'][1])), _V((r['x'][0] + 0.006, r['y'][1] - 0.006, r['z'][1]))]
    rw, rl = r['x'][1] - r['x'][0] - 0.012, r['y'][1] - r['y'][0] - 0.012
    prism(mb, pts, (0, 0, 1), 0.0015, 'gauges', lambda q_: L.gauge_uv('radio', max(-1, min(1, -(((q_.y - r['y'][0] - 0.006) / rl) * 2 - 1))),
                                                                     max(-1, min(1, ((q_.x - r['x'][0] - 0.006) / rw) * 2 - 1))))
    if L.R4A:
        r4a_consoles(mb)
    else:
        o = L.OXYGEN
        disc(mb, (o['x'], o['y'], CONSOLE_TOP), (0, 0, 1), (0, 1, 0), o['r'], 0.020, 'ck_black', 'black', N=20)
        e = L.ELECTRICS
        box(mb, (e['x'][0], e['y'][0], e['z'][0]), (e['x'][1], e['y'][1], e['z'][1]), 'ck_black')
        for i in range(5):
            yy = e['y'][0] + 0.03 + i * 0.04
            tube(mb, (0.310, yy, e['z'][1]), (0.310, yy + 0.006, e['z'][1] + 0.022), 0.003, 'frame', 6)
    # dials: faces, bezels, titles; the compass and lamp block
    for i, (gid, d) in enumerate(L.DIALS.items()):
        region = gid.rsplit('_', 1)[0] if gid.split('_')[-1] in ('L', 'R') else gid
        region = {'fuel_front': 'fuel', 'fuel_rear': 'fuel', 'compass': 'compass_face'}.get(gid, region)
        gauge_face(mb, d, region, i)
    cd = L.DIALS['compass']                                                                     # lubber line over the card
    box(mb, (cd['x'] - 0.0015, L.PANEL_Y - 0.0085, cd['z'] + cd['r'] * 0.70), (cd['x'] + 0.0015, L.PANEL_Y - 0.0065, cd['z'] + cd['r'] * 0.98), 'lens_white')
    lp = L.LAMPS
    box(mb, (lp['x0'] - 0.016, lp['y'] - 0.004, lp['z'] - lp['dz'] / 2 - 0.016), (lp['x0'] + 2 * lp['dx'] + 0.016, lp['y'], lp['z'] + lp['dz'] / 2 + 0.016), 'ck_black')
    for i, leg in enumerate(L.LAMP_IDS):
        for j, col in enumerate(L.LAMP_COLOURS):
            cc = _V((lp['x0'] + i * lp['dx'], lp['y'] - 0.004, lp['z'] + (0.5 - j) * lp['dz']))
            ring(mb, cc, _PN, lp['r'] + 0.003, lp['r'] - 0.0005, 0.005, 'frame', N=16)
            disc(mb, cc - _PN * 0.0005, _PN, _PU, lp['r'], 0.0025, 'gauges', 'lamp_' + col, N=16)
    # tac screen bezel (the screen quad itself is made by ME262Build on the tac_screen empty; design 5: ~120 x 80 mm, low right)
    tc = L.TAC
    x0, x1, z0, z1 = tc['x'] - tc['w'] / 2, tc['x'] + tc['w'] / 2, tc['z'] - tc['h'] / 2, tc['z'] + tc['h'] / 2
    for a, b in (((x0 - 0.010, z0 - 0.010), (x1 + 0.010, z0)), ((x0 - 0.010, z1), (x1 + 0.010, z1 + 0.010)),
                 ((x0 - 0.010, z0), (x0, z1)), ((x1, z0), (x1 + 0.010, z1))):
        box(mb, (a[0], L.SUB['y'] - 0.012, a[1]), (b[0], L.SUB['y'], b[1]), 'ck_black')
    box(mb, (x0, L.SUB['y'] - 0.003, z0), (x1, L.SUB['y'], z1), 'ck_black')                  # screen backing
    # Revi foot on the coaming (the column is part of ck_revi)
    rv = L.REVI
    disc(mb, (rv['x'], rv['column_y'], L.COAMING['z'] + L.COAMING['t'] - 0.002), (0, 0, 1), (0, 1, 0), 0.030, 0.010, 'metal_dark', N=16)
    return mb



# ------------------------------------------------------------------------------------------------ R4a detail helpers (review items 1, 2, 8)
def uv_plate(mb, c, n, up, w, h, t, mat, uvfn=None):
    """closed plate w x h (pre-scale) centred on c, face toward n (extruded t along n from c); uvfn(u, v) with u, v in 0..1 (u = the
    viewer's right, v = up) gives the atlas UV of a corner."""
    n = _V(n).normalized(); up = _V(up); up = (up - n * up.dot(n)).normalized(); rt = up.cross(n).normalized(); c = _V(c)
    pts = [c - rt * w / 2 - up * h / 2, c + rt * w / 2 - up * h / 2, c + rt * w / 2 + up * h / 2, c - rt * w / 2 + up * h / 2]
    f = (lambda q: uvfn(max(0.0, min(1.0, (q - c).dot(rt) / w + 0.5)), max(0.0, min(1.0, (q - c).dot(up) / h + 0.5)))) if uvfn else None
    prism(mb, pts, n, t, mat, f)


def region_uv(region):
    return lambda u, v: L.gauge_uv(region, 2 * u - 1, 2 * v - 1)


def title_plate(mb, c, n, up, w, h, name):
    i = L.extra_title(name) if name in L.EXTRA_TITLES else L.TITLES.index(name)
    uv_plate(mb, c, n, up, w, h, 0.0015, 'gauges', lambda u, v: L.title_uv(i, u, v))


def toggle(mb, p, n, up, lever='ck_alu', plate=True):
    """period toggle switch: square EIN / AUS plate (atlas), hex nut, lever tilted up, ball tip."""
    p = _V(p); n = _V(n).normalized(); up = _V(up)
    if plate:
        uv_plate(mb, p, n, up, 0.018, 0.024, 0.0012, 'gauges', region_uv('switchplate'))
    disc(mb, p + n * 0.0012, n, up, 0.0045, 0.004, 'metal_dark', N=6)
    a = p + n * 0.005; b = a + (n * 0.95 + _V(up) * 0.31).normalized() * 0.020
    tube(mb, a, b, 0.0018, lever, 6)
    disc(mb, b - n * 0.002, n, up, 0.0032, 0.004, lever, N=8)


def lens(mb, p, n, up, r, mat):
    ring(mb, _V(p), _V(n), r + 0.0025, r - 0.0005, 0.004, 'frame', N=14)
    disc(mb, _V(p), _V(n), _V(up), r, 0.003, mat, N=14)


def hand_wheel(mb, c, r, w, ax=(1, 0, 0)):
    """period hand wheel (trim): rim, hub and four spokes in black, axis along ax, a white index mark on the rim."""
    c = _V(c); ax = _V(ax).normalized()
    ring(mb, c, ax, r, r - 0.011, w, 'ck_black', N=36)
    disc(mb, c - ax * 0.003, ax, (0, 0, 1), 0.017, w + 0.006, 'ck_black', N=16)
    up = _V((0, 0, 1)); rt = up.cross(ax).normalized()
    for k in range(4):
        a = _m.pi / 4 + k * _m.pi / 2
        d = up * _m.cos(a) + rt * _m.sin(a)
        tube(mb, c + ax * (w / 2) + d * 0.014, c + ax * (w / 2) + d * (r - 0.008), 0.0042, 'ck_black', 6)
    m = c + up * (r - 0.0055)
    box(mb, (m.x - 0.0005 if ax.x else m.x - 0.004, m.y - 0.004, m.z - 0.004), (m.x + w + 0.001 if ax.x else m.x + 0.004, m.y + 0.004, m.z + 0.004), 'lens_white')


def r4a_consoles(mb):
    """R4a review items 1 / 2 / 10: the consoles, walls and pedestal after the reference layout (period parts only)."""
    UP = (0, 0, 1)
    # ---- left: gear / flap group box with the gear lamps (face at y 0.0 toward the pilot), title, two toggles, fuel-cock T-handles on top
    g = L.GEARBOX
    box(mb, (g['x'][0], g['y'][0], g['z'][0]), (g['x'][1], g['y'][1], g['z'][1]), 'ck_grey')
    box(mb, (g['x'][0] + 0.006, g['y'][0] - 0.003, g['z'][0] + 0.012), (g['x'][1] - 0.006, g['y'][0], g['z'][1] - 0.006), 'ck_black')   # face plate
    xm = (g['x'][0] + g['x'][1]) / 2
    title_plate(mb, (xm, g['y'][0] - 0.003, g['z'][1] - 0.018), _PN, UP, 0.070, 0.010, 'FAHRWERK')
    for x in (g['x'][0] + 0.030, g['x'][0] + 0.062, g['x'][0] + 0.094):
        toggle(mb, (x, g['y'][0] - 0.003, g['z'][0] + 0.060), _PN, UP)
    lens(mb, (g['x'][1] - 0.020, g['y'][0] - 0.003, g['z'][0] + 0.105), _PN, UP, 0.006, 'lens_white')
    for x, y, mt in L.FUELCOCKS:
        tube(mb, (x, y, g['z'][1]), (x, y, g['z'][1] + 0.040), 0.005, 'metal_dark', 8)
        cylinder(mb, (x, y - 0.024, g['z'][1] + 0.046), (x, y + 0.024, g['z'][1] + 0.046), 0.0085, mt, 12)
    # ---- left wall: ignition / fuel-pump switch panel, two warning lenses; canopy-jettison T-handle; rudder trim wheel; placard
    sw = L.SWITCH_L
    yc, zc = (sw['y'][0] + sw['y'][1]) / 2, (sw['z'][0] + sw['z'][1]) / 2
    uv_plate(mb, (sw['x'], yc, zc), (1, 0, 0), UP, sw['y'][1] - sw['y'][0], sw['z'][1] - sw['z'][0], 0.006, 'ck_black')
    title_plate(mb, (sw['x'] + 0.006, yc, sw['z'][1] - 0.012), (1, 0, 0), UP, 0.060, 0.010, 'ZÜNDUNG')
    for k in range(4):
        toggle(mb, (sw['x'] + 0.006, sw['y'][0] + 0.020 + k * 0.028, zc + 0.008), (1, 0, 0), UP)
    for k, mt in enumerate(('lens_red', 'lens_green')):
        lens(mb, (sw['x'] + 0.006, sw['y'][0] + 0.034 + k * 0.056, sw['z'][0] + 0.020), (1, 0, 0), UP, 0.0055, mt)
    h = L.HANDLE_L
    uv_plate(mb, (h['x'], h['y'], h['z']), (1, 0, 0), UP, 0.050, 0.034, 0.004, 'ck_black')
    tube(mb, (h['x'] + 0.004, h['y'], h['z']), (h['x'] + 0.040, h['y'], h['z']), 0.0045, 'metal_dark', 8)
    cylinder(mb, (h['x'] + 0.040, h['y'] - 0.032, h['z']), (h['x'] + 0.040, h['y'] + 0.032, h['z']), 0.0085, 'ck_red', 12)
    t2 = L.TRIM2
    tube(mb, (t2['x'] - 0.011, t2['y'], t2['z']), (t2['x'] + 0.004, t2['y'], t2['z']), 0.006, 'metal_dark', 8)
    hand_wheel(mb, (t2['x'], t2['y'], t2['z']), t2['r'], t2['w'])
    uv_plate(mb, (-0.360, -0.400, 0.290), (1, 0, 0), UP, 0.055, 0.034, 0.0015, 'gauges', region_uv('placard'))
    # ---- right: fuse strips on the wall (14 caps each), red emergency lever, oxygen regulator, electrics, placards
    f = L.FUSES
    for z in f['z']:                                       # cream ceramic fuse strip on a black rail, small black fuse caps (reference)
        box(mb, (f['x'] - 0.004, f['y'][0] - 0.006, z - 0.016), (f['x'], f['y'][1] + 0.006, z + 0.016), 'ck_black')
        box(mb, (f['x'] - 0.008, f['y'][0], z - 0.012), (f['x'] - 0.004, f['y'][1], z + 0.012), 'lens_white')
        for k in range(f['n']):
            y = f['y'][0] + 0.012 + k * (f['y'][1] - f['y'][0] - 0.024) / (f['n'] - 1)
            box(mb, (f['x'] - 0.0115, y - 0.0040, z - 0.004), (f['x'] - 0.008, y + 0.0040, z + 0.006), 'ck_black')
    e = L.EMERG_R
    box(mb, (e['x'] - 0.016, e['y'][0], e['z']), (e['x'] + 0.016, e['y'][1], e['z'] + 0.016), 'metal_dark')
    a = _V((e['x'], (e['y'][0] + e['y'][1]) / 2, e['z'] + 0.016)); b = a + _V((0, 0.085, 0.110))
    tube(mb, a, b, 0.0055, 'ck_red', 8)
    cylinder(mb, _t(b - _V((0.012, 0, 0))), _t(b + _V((0.012, 0, 0))), 0.0095, 'ck_red', 12)
    o = L.OXYGEN
    box(mb, (o['x'][0], o['y'][0], o['z'][0]), (o['x'][1], o['y'][1], o['z'][1]), 'ck_black')
    oc = _V(((o['x'][0] + o['x'][1]) / 2, (o['y'][0] + o['y'][1]) / 2 + 0.012, o['z'][1]))
    ring(mb, oc, (0, 0, 1), o['knob_r'] + 0.004, o['knob_r'] - 0.001, 0.004, 'frame', N=20)
    disc(mb, oc, (0, 0, 1), (0, 1, 0), o['knob_r'], 0.018, 'ck_black', N=20)
    disc(mb, oc + _V((0, 0, 0.018)), (0, 0, 1), (0, 1, 0), 0.010, 0.006, 'metal_dark', N=12)
    lens(mb, (oc.x, o['y'][0] + 0.016, o['z'][1]), (0, 0, 1), (0, 1, 0), 0.007, 'lens_white')          # flow blinker window
    uv_plate(mb, (o['x'][0], (o['y'][0] + o['y'][1]) / 2, (o['z'][0] + o['z'][1]) / 2 + 0.004), (-1, 0, 0), UP, 0.070, 0.040, 0.0015, 'gauges', region_uv('placard'))
    el = L.ELECTRICS
    box(mb, (el['x'][0], el['y'][0], el['z'][0]), (el['x'][1], el['y'][1], el['z'][1]), 'ck_black')
    for k in range(3):
        toggle(mb, (el['x'][0] + 0.018 + k * 0.027, (el['y'][0] + el['y'][1]) / 2, el['z'][1]), (0, 0, 1), (0, 1, 0))
    for y, z in L.PLACARDS_R:
        uv_plate(mb, (0.360, y, z), (-1, 0, 0), UP, 0.060, 0.038, 0.0015, 'gauges', region_uv('placard'))
    # ---- centre: weapons box on the lower panel ("Scharf" / "Dauerfeuer"), guarded toggles, ready lenses
    w = L.WEAPONS
    box(mb, (w['x'][0], w['y'], w['z'][0]), (w['x'][1], L.SUB['y'], w['z'][1]), 'ck_black')
    box(mb, (w['x'][0] - 0.004, w['y'] + 0.004, w['z'][0] - 0.004), (w['x'][1] + 0.004, L.SUB['y'], w['z'][0]), 'metal_dark')   # mounting rail
    for k, nm in enumerate(('SCHARF', 'DAUERFEUER')):
        x = w['x'][0] + (w['x'][1] - w['x'][0]) * (0.27 + 0.46 * k)
        title_plate(mb, (x, w['y'], w['z'][1] - 0.016), _PN, UP, 0.054, 0.010, nm)
        toggle(mb, (x, w['y'], w['z'][1] - 0.052), _PN, UP)
        box(mb, (x - 0.011, w['y'] - 0.026, w['z'][1] - 0.034), (x + 0.011, w['y'] - 0.002, w['z'][1] - 0.031), 'ck_red')   # raised guard
        lens(mb, (x, w['y'], w['z'][0] + 0.030), _PN, UP, 0.0065, 'lens_red' if k == 0 else 'lens_green')
    # ---- main panel: switch strip with the selector lamps under the blind-flying group
    st = L.STRIP
    zc = (st['z'][0] + st['z'][1]) / 2
    box(mb, (st['x'][0], L.PANEL_Y - 0.004, st['z'][0]), (st['x'][1], L.PANEL_Y, st['z'][1]), 'ck_grey')
    for k, mt in enumerate(('lens_red', 'lens_green', 'lens_white', 'lens_green')):
        lens(mb, (st['x'][0] + 0.016 + k * 0.020, L.PANEL_Y - 0.004, zc), _PN, UP, 0.0055, mt)
    for k in range(2):
        toggle(mb, (st['x'][1] - 0.040 + k * 0.022, L.PANEL_Y - 0.004, zc), _PN, UP, plate=False)


def r4a_revi():
    """R4a review item 6: Revi 16B as an upright box body standing on the coaming (reflector glass on its two posts on top), rubber crash
    pad on the aft face, lamp housing at the front, dimmer knob on the right side. Glass + reticle stay separate objects."""
    rv = L.REVI
    mb = MB()
    x0, x1 = rv['x'] - 0.031, rv['x'] + 0.031
    y0, y1 = rv['glass_y'][0] - 0.006, L.COAMING['y0'] + 0.030
    z0, z1 = L.COAMING['z'] + L.COAMING['t'] - 0.004, rv['body_z'][1]
    box(mb, (x0, y0, z0 + 0.012), (x1, y1, z1), 'metal_dark')                                      # body
    box(mb, (x0 + 0.010, y0 + 0.030, z0), (x1 - 0.010, y1, z0 + 0.012), 'metal_dark')               # foot onto the coaming
    box(mb, (x0 + 0.004, y0 - 0.020, z0 + 0.030), (x1 - 0.004, y0, z1 - 0.014), 'ck_black')         # rubber crash pad
    cylinder(mb, (rv['x'], y1, z0 + 0.050), (rv['x'], y1 + 0.028, z0 + 0.050), 0.020, 'metal_dark', 16)   # lamp housing
    cylinder(mb, (x1, (y0 + y1) / 2, z1 - 0.030), (x1 + 0.014, (y0 + y1) / 2, z1 - 0.030), 0.009, 'ck_black', 10)   # dimmer knob
    box(mb, (x0 - 0.001, y0 + 0.010, z1 - 0.010), (x1 + 0.001, y1 - 0.010, z1 - 0.007), 'frame')    # seam line under the glass seat
    box(mb, (rv['x'] - rv['half'], rv['glass_y'][0] - 0.004, z1 - 0.004), (rv['x'] + rv['half'], rv['glass_y'][1] + 0.006, z1 + 0.002), 'metal_dark')  # glass seat
    for sgn in (-1, 1):
        x = rv['x'] + sgn * (rv['glass_half'] + 0.003)
        tube(mb, (x, rv['glass_y'][1], z1 - 0.002), (x, rv['glass_y'][0] + 0.002, rv['glass_z'][1]), rv['post_r'], 'metal_dark', 8)
    return mb


CONSOLE_TOP = 0.170


def r4_seat():
    """our aluminium bucket seat (curved pan / back, side walls, lightening holes as dark discs), armoured back + head plate, centreline."""
    st = L.SEAT
    mb = MB()
    yf, yb, z0, w = st['y_front'], st['y_back'], st['pan_z'], st['w'] / 2
    box(mb, (-w, yb, z0 - 0.025), (w, yf, z0), 'ck_alu')                                        # pan
    box(mb, (-w, yb - 0.030, z0 - 0.025), (w, yb, st['back_top']), 'ck_alu')                    # back
    for s in (-1, 1):
        x0, x1 = sorted((s * w, s * (w + 0.012)))
        box(mb, (x0, yb - 0.030, z0 - 0.025), (x1, yf, z0 + st['side_h']), 'ck_alu')           # bucket sides
        for k in range(3):
            disc(mb, (s * (w + 0.012), yf - 0.07 - k * 0.09, z0 + 0.055), (s, 0, 0), (0, 0, 1), 0.022, 0.001, 'ck_black', N=14)
    box(mb, (-w + 0.02, yb - 0.048, z0 + 0.06), (w - 0.02, yb - 0.030, st['back_top'] - 0.02), 'metal_dark')     # armour back plate
    h0, h1, hw = st['head']
    box(mb, (-hw, yb - 0.060, h0), (hw, yb - 0.035, h1), 'metal_dark')                         # head armour
    box(mb, (-0.04, yb - 0.050, st['back_top'] - 0.03), (0.04, yb - 0.035, h0 + 0.01), 'metal_dark')   # head-plate bracket
    box(mb, (-0.12, yb + 0.05, FLOOR), (0.12, yb + 0.20, z0 - 0.025), 'ck_grey')              # pedestal
    box(mb, (-w + 0.03, yf - 0.20, z0), (w - 0.03, yf - 0.02, z0 + 0.035), 'ck_leather')         # seat cushion (parachute pack)
    return mb


def r4_stick_base():
    p = _V(L.STICK['pivot'])
    mb = MB()
    disc(mb, (p.x, p.y, FLOOR), (0, 0, 1), (0, 1, 0), L.STICK['base_r'] + 0.012, 0.006, 'metal_dark', N=20)   # floor flange
    cylinder(mb, (p.x, p.y, FLOOR + 0.006), (p.x, p.y, p.z + L.STICK['boot_h']), L.STICK['base_r'], 'ck_leather', 16, r_b=0.026)  # boot
    return mb


def stick_top():
    p = _V(L.STICK['pivot'])
    return p + _V((0, L.STICK['rake'], L.STICK['length']))


def r4_stick():
    """column from the pivot (inside the boot) to the KG 13-style grip: a waisted vertical grip, a forward-swept head with the trigger
    lever in front and the button hood on top."""
    p = _V(L.STICK['pivot'])
    top = stick_top()
    mb = MB()
    tube(mb, p, top - _V((0, 0, L.STICK['grip_h'])), 0.011, 'metal_dark', 12)        # R4 review: dark column (read as a white pole in 'frame')
    gb = top - _V((0, 0, L.STICK['grip_h']))
    rings = []
    for f, (hw, hd) in ((0.0, (0.017, 0.019)), (0.25, (0.015, 0.017)), (0.55, (0.017, 0.020)), (0.85, (0.019, 0.026)), (1.0, (0.017, 0.024))):
        cz = gb.z + f * L.STICK['grip_h']; cy = gb.y + f * 0.012
        rings.append([(gb.x + hw * _m.cos(2 * _m.pi * k / 12), cy + hd * _m.sin(2 * _m.pi * k / 12), cz) for k in range(12)])
    mb.loft(rings, 'ck_black', cap0='fan', cap1='fan')
    box(mb, (top.x - 0.009, top.y + 0.012, top.z - 0.060), (top.x + 0.009, top.y + 0.032, top.z - 0.030), 'frame')   # trigger lever
    box(mb, (top.x - 0.012, top.y - 0.010, top.z), (top.x + 0.012, top.y + 0.018, top.z + 0.012), 'ck_black')       # button hood
    disc(mb, (top.x, top.y + 0.004, top.z + 0.012), (0, 0, 1), (0, 1, 0), 0.006, 0.004, 'lamp_red_knob', N=10)       # bomb / rocket button
    return mb


def throttle_pivot():
    t = L.THROT
    return _V(((t['x'][0] + t['x'][1]) / 2, t['pivot_y'], t['pivot_z']))


def r4_throttles():
    """two levers on one shaft (move together; Cockpit.Throttle turns this object about its local X): modelled at IDLE (rest_deg)."""
    t = L.THROT
    pv = throttle_pivot()
    mb = MB()
    tube(mb, (t['x'][0] - 0.012, pv.y, pv.z), (t['x'][1] + 0.012, pv.y, pv.z), 0.012, 'frame', 12)          # shaft hub
    a = _m.radians(t['rest_deg'])
    d = _V((0, _m.sin(a), _m.cos(a)))
    for x in t['x']:
        b = _V((x, pv.y, pv.z))
        tip = b + d * t['length']
        sm = 'ck_alu' if L.R4A else 'frame'                              # R4a review item 9: bare metal levers
        tube(mb, b, b + d * 0.032, 0.0055, sm, 8)                        # root in the hub / quadrant slot
        tube(mb, b + d * 0.032, tip, 0.0055, sm, 8)
        if L.R4A:                                                         # coloured knob: yellow / blue / yellow bands (reference)
            for a_, b_, km in ((-0.011, -0.004, 'ck_yellow'), (-0.004, 0.004, 'ck_blue'), (0.004, 0.011, 'ck_yellow')):
                cylinder(mb, _t(tip + _V((a_, 0, 0))), _t(tip + _V((b_, 0, 0))), t['knob_r'], km, 14)
        else:
            cylinder(mb, _t(tip - _V((0.010, 0, 0))), _t(tip + _V((0.010, 0, 0))), t['knob_r'], 'ck_black', 14)   # knob (black), one per lever
    return mb


def r4_revi():
    """Revi 16B: column on the coaming foot, body (lamp housing, filter knob), two glass posts. Glass + reticle are separate objects."""
    rv = L.REVI
    mb = MB()
    if L.R4A:
        return r4a_revi()
    yc = (rv['body_y'][0] + rv['body_y'][1]) / 2
    tube(mb, (rv['x'], rv['column_y'], L.COAMING['z'] + L.COAMING['t'] - 0.002), (rv['x'], rv['column_y'], rv['body_z'][0] + 0.004), 0.014, 'metal_dark', 12)  # column on the coaming
    zc = (rv['body_z'][0] + rv['body_z'][1]) / 2
    rr = (rv['body_z'][1] - rv['body_z'][0]) / 2
    cylinder(mb, (rv['x'], rv['body_y'][0], zc), (rv['x'], rv['body_y'][1], zc), rr, 'metal_dark', 20)                       # round sight body
    box(mb, (rv['x'] - rv['half'], rv['glass_y'][0] - 0.004, rv['body_z'][1] - 0.012), (rv['x'] + rv['half'], rv['glass_y'][1] + 0.006, rv['body_z'][1]), 'metal_dark')   # glass seat
    cylinder(mb, (rv['x'], rv['body_y'][1], zc - 0.004), (rv['x'], rv['body_y'][1] + 0.040, zc - 0.004), rv['lamp_r'], 'metal_dark', 16)   # lamp housing
    cylinder(mb, (rv['x'] + rr, yc - 0.02, zc), (rv['x'] + rr + 0.016, yc - 0.02, zc), 0.009, 'ck_black', 10)                # filter / dimmer knob
    cylinder(mb, (rv['x'], rv['body_y'][0] - 0.022, zc), (rv['x'], rv['body_y'][0] + 0.002, zc), rr * 0.80, 'ck_black', 16)   # rubber crash pad
    for s in (-1, 1):                                                                           # glass posts from the body top to the glass top
        x = rv['x'] + s * (rv['glass_half'] + 0.003)
        tube(mb, (x, rv['glass_y'][1], rv['body_z'][1] - 0.004), (x, rv['glass_y'][0] + 0.002, rv['glass_z'][1]), rv['post_r'], 'metal_dark', 8)
    return mb


def revi_glass_pts():
    rv = L.REVI
    return [_V((rv['x'] - rv['glass_half'], rv['glass_y'][1], rv['glass_z'][0])), _V((rv['x'] + rv['glass_half'], rv['glass_y'][1], rv['glass_z'][0])),
            _V((rv['x'] + rv['glass_half'], rv['glass_y'][0], rv['glass_z'][1])), _V((rv['x'] - rv['glass_half'], rv['glass_y'][0], rv['glass_z'][1]))]


def r4_revi_glass():
    """combiner: one tilted plate (lower edge aft on the body, upper edge forward) between the posts, 3 mm, own see-through material."""
    p = revi_glass_pts()
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    if n.y > 0:
        n = -n
    mb = MB()
    prism(mb, p, n, 0.003, 'revi_glass')
    return mb


def r4_revi_reticle():
    """Revi reticle on the glass (aft face): ring + centre dot + four bars with a gap (emissive, period orange), 0.6 mm proud."""
    p = revi_glass_pts()
    c = sum(p, _V()) / 4
    ex = (p[1] - p[0]).normalized(); ey = (p[3] - p[0]).normalized()
    n = ex.cross(ey).normalized()
    if n.y > 0:
        n = -n
    o = c + n * 0.0036
    mb = MB()
    R, w = 0.0155, 0.0010
    N = 28
    inner = [o + (ex * _m.cos(2 * _m.pi * k / N) + ey * _m.sin(2 * _m.pi * k / N)) * (R - w) for k in range(N)]
    outer = [o + (ex * _m.cos(2 * _m.pi * k / N) + ey * _m.sin(2 * _m.pi * k / N)) * (R + w) for k in range(N)]
    rings = [[_t(q) for q in inner], [_t(q) for q in outer], [_t(q + n * 0.0006) for q in outer], [_t(q + n * 0.0006) for q in inner]]
    mb.loft(rings, 'reticle', wrap=True)
    for ax in (ex, -ex, ey, -ey):
        a = o + ax * 0.0050; b = o + ax * (R - 0.0015)
        side = ax.cross(n).normalized() * 0.0007
        prism(mb, [a - side, b - side, b + side, a + side], n, 0.0006, 'reticle')
    disc(mb, o, n, ey, 0.0012, 0.0006, 'reticle', N=10)
    return mb


def r4_armour_glass():
    """90 mm-class armoured glass block behind the flat windscreen front panel: a thick plate parallel to it, inset from the posts, with a
    dark sealing frame round its edge (so it reads as a block from the seat)."""
    import me262_fuselage as FU
    base, rear, top = FU._ws_points()
    A = _V(base[0]); B = _V(rear[-1])
    a = L.ARMOUR
    # front panel plane: lower corners (+-A.x, A.y, A.z), upper corners (+-B.x, B.y, B.z)
    p = [_V((-A.x, A.y, A.z)), _V((A.x, A.y, A.z)), _V((B.x, B.y, B.z)), _V((-B.x, B.y, B.z))]
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    if n.y > 0:
        n = -n                                                         # toward the pilot (aft / down)
    cen = sum(p, _V()) / 4
    q = []
    for v in p:
        d = v - cen
        w = v - d.normalized() * a['inset'] * 1.4 + n * a['gap']
        q.append(_V((w.x * (0.74 if L.R4A else 0.82), w.y, w.z)))     # narrower than the pane: clear of the side posts and the hull (R4a: >= 5 mm)
    # keep the lower edge above the coaming and inside the hull: pull the lower corners up the panel by 38 %
    q[0] = q[0] + (q[3] - q[0]) * 0.38; q[1] = q[1] + (q[2] - q[1]) * 0.38
    q[3] = q[3] + (q[0] - q[3]) * 0.16; q[2] = q[2] + (q[1] - q[2]) * 0.16          # and the top edge down, under the crown
    mb = MB()
    prism(mb, q, n, a['t'], 'armour_glass')
    fr = MB()
    for i in range(4):
        u, v = q[i], q[(i + 1) % 4]
        e = (v - u).normalized(); s_ = e.cross(n).normalized() * a['frame']
        prism(fr, [u - s_ * 0.15, v - s_ * 0.15, v + s_ * 0.6, u + s_ * 0.6], n, a['t'] + 0.002, 'ck_grey' if getattr(S, 'R5R6C_FRAME_DARK', False) else 'frame')   # r5r6c: RLM 66 (was light grey)
    return mb, fr


def r4_objects():
    """the R4 cockpit objects for build_me262 (creation order: parents first)."""
    objs = []
    T = lambda **k: objs.append(k)
    T(name='ck_tub', mb=panel_and_shell(), mats=['ck_grey', 'ck_black', 'metal_dark', 'gauges', 'frame', 'lens_white', 'lamp_red_knob']
      + (['ck_alu', 'ck_red', 'ck_yellow', 'ck_blue', 'lens_red', 'lens_green'] if L.R4A else []),
      parent='root', origin=None, rot=None, info=dict(note='R4 period cockpit shell: lined tub, forward bulkhead, panel, coaming, consoles'))
    T(name='ck_seat', mb=r4_seat(), mats=['ck_alu', 'ck_black', 'metal_dark', 'ck_grey', 'ck_leather'], parent='ck_tub', origin=None, rot=None, info=None)
    T(name='ck_stick_base', mb=r4_stick_base(), mats=['metal_dark', 'ck_leather'], parent='ck_tub', origin=None, rot=None,
      info=dict(note='fixed floor mount + boot (A6M2 review 2: the base never moves)'))
    T(name='ck_stick', mb=r4_stick(), mats=['metal_dark', 'frame', 'ck_black', 'lamp_red_knob'], parent='ck_tub', origin=tuple(L.STICK['pivot']), rot=None,
      info=dict(note='Cockpit.Joystick: localEulerAngles = (pitch, 0, -roll) x 14 deg about the pivot', pivot=list(L.STICK['pivot']), range=L.JOY_RANGE))
    T(name='ck_throttles', mb=r4_throttles(), mats=['frame', 'ck_alu', 'ck_yellow', 'ck_blue'] if L.R4A else ['frame', 'ck_black'], parent='ck_tub', origin=tuple(throttle_pivot()), rot=None,
      info=dict(note='two levers on one shaft, modelled at idle; Cockpit.Throttle rotation 0..40 deg about local X (top forward)', range=L.THROT_RANGE))
    T(name='ck_revi', mb=r4_revi(), mats=['metal_dark', 'ck_black'] + (['frame'] if L.R4A else []), parent='ck_tub', origin=None, rot=None, info=None)
    T(name='ck_revi_glass', mb=r4_revi_glass(), mats=['revi_glass'], parent='ck_revi', origin=None, rot=None, info=dict(note='Revi 16B combiner, see-through'))
    T(name='ck_revi_reticle', mb=r4_revi_reticle(), mats=['reticle'], parent='ck_revi', origin=None, rot=None, info=None)
    ag, af = r4_armour_glass()
    T(name='ck_armour_glass', mb=ag, mats=['armour_glass'], parent='ck_tub', origin=None, rot=None, info=dict(note='armoured glass block behind the windscreen'))
    T(name='ck_armour_frame', mb=af, mats=['ck_grey' if getattr(S, 'R5R6C_FRAME_DARK', False) else 'frame'], parent='ck_tub', origin=None, rot=None, info=None)
    # movers
    for gid, d in L.DIALS.items():
        c = _V((d['x'], L.PANEL_Y, d['z']))
        for suf, kind in d['movers']:
            nm = f'gauge_{gid}_{suf}'
            T(name=nm, mb=needle_mb(c, d['r'], kind, d['zero']), mats=['gauges'], parent='ck_tub', origin=tuple(c), rot='panel',
              info=dict(kind='gauge_' + kind, zero_deg=d['zero'], scale=d['scale'], axis_local='+X (Unity) toward the pilot'))
    lp = L.LAMPS
    for i, leg in enumerate(L.LAMP_IDS):
        for j, col in enumerate(L.LAMP_COLOURS):
            cc = _V((lp['x0'] + i * lp['dx'], lp['y'] - 0.004, lp['z'] + (0.5 - j) * lp['dz']))
            m = MB()
            disc(m, cc + _PN * 0.0022, _PN, _PU, lp['r'] * 0.92, 0.0012, f'lamp_{col}_on', N=16)
            T(name=f'gauge_lamp_{leg}_{col}_on', mb=m, mats=[f'lamp_{col}_on'], parent='ck_tub', origin=tuple(cc), rot='panel',
              info=dict(kind='lamp', leg=leg, colour=col, note='localScale 1 = lit, 0 = dark (ME262Build hides, the plugin lights)'))
    return objs


def tac_screen_frame():
    """(centre, width, height) of the tac screen quad (pre-scale), facing the pilot."""
    tc = L.TAC
    return (tc['x'], L.SUB['y'] - 0.0045, tc['z']), tc['w'], tc['h']
