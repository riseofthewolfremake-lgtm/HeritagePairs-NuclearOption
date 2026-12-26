"""Me 262 generator: fuselage, cockpit opening, canopy (round R1). Pre-scale numbers from me262_spec.BODY plus the canopy outline below.

Ring layout (fixed vertex count, so a cockpit opening and the canopy base share vertices): right side point (hw, zw), upper-right arc
to x = +w_open, top arc to x = -w_open, upper-left arc down to (-hw, zw), lower half back round to the start. Inside the canopy span
w_open = the canopy base half-width, so the canopy base line lies exactly on the ring vertices; elsewhere it is a fixed fraction of hw.
The top of the fuselage drops in a vertical step just ahead of the rudder hinge (the rudder sits on the tail cone).
"""
import math
from me262_geom import MB, superellipse_pt
import me262_spec as S

N_S, N_T, N_LOW = 8, 10, 26
BREAKS = {'nose_root': 1.45, 'root_rear': -2.0, 'rear_tail': -4.4}
OPEN_Y = (-0.80, 0.45)                  # cockpit opening (y range) under the hood and the rear of the windscreen
# canopy outline: me262_spec.CANOPY_OUTLINE (y, w_base, z_top, z_shoulder, w_shoulder) + CANOPY_ARCH (R1 fix: reference tent section)
CANOPY = S.CANOPY_OUTLINE
WS_Y, HOOD_Y, REAR_Y = (0.160, 0.600), (-0.752, 0.160), (-1.390, -0.752)
RUD_STEP_Y = S.RUDDER_HINGE_Y + (0.080 if S.R3_COVES else 0.005)   # top step just ahead of the rudder hinge (R3: ahead of the rounded rudder nose, r <= 0.057, + gap)
TAIL_CONE_ZT = 0.33
N_C = 2 * len(S.CANOPY_ARCH)             # canopy section segments: base + arch per half, crown shared


def body_row(y):
    r = {c: S.lin(S.BODY, y, i) for i, c in enumerate(S.BODY_COLS) if i}
    if y < RUD_STEP_Y - 0.002:
        r['zt'] = min(r['zt'], TAIL_CONE_ZT)
        r['nt'] = max(r['nt'], 2.2)
    return r


def canopy_w(y):
    if REAR_Y[0] - 1e-9 <= y <= WS_Y[1] + 1e-9:
        return S.lin(CANOPY, y, 1)
    return None


def w_open(y, r):
    w = canopy_w(y)
    if w is None:
        w = 0.38 * r['hw']
    return min(w, 0.9 * r['hw'])


def upper_z(r, x):
    h = r['zt'] - r['zw']
    q = min(abs(x) / r['hw'], 1.0)
    return r['zw'] + h * (1 - q ** r['nt']) ** (1 / r['nt'])


def ring(y):
    r = body_row(y)
    hw, zw, nt, nb = r['hw'], r['zw'], r['nt'], r['nb']
    hu, hl = r['zt'] - zw, zw - r['zb']
    w = w_open(y, r)
    a_open = math.acos(min((w / hw) ** (nt / 2.0), 1.0))
    pts = []

    def up(a):
        c, s = math.cos(a), math.sin(a)
        x = hw * math.copysign(abs(c) ** (2.0 / nt), c)
        z = zw + hu * abs(s) ** (2.0 / nt)
        return (x, y, z)
    for i in range(N_S):
        pts.append(up(a_open * i / N_S))
    for i in range(N_T):
        pts.append(up(a_open + (math.pi - 2 * a_open) * i / N_T))
    for i in range(N_S):
        pts.append(up(math.pi - a_open + a_open * i / N_S))
    for i in range(N_LOW):
        a = math.pi + math.pi * i / N_LOW
        c, s = math.cos(a), math.sin(a)
        x = hw * math.copysign(abs(c) ** (2.0 / nb), c)
        z = zw - hl * abs(s) ** (2.0 / nb)
        pts.append((x, y, z))
    return pts


def stations():
    st = [round(4.0 - 0.125 * i, 4) for i in range(int((4.0 + 6.4) / 0.125) + 1)]
    st += [1.45, -2.0, -4.4, RUD_STEP_Y, RUD_STEP_Y - 0.004] + [c[0] for c in CANOPY] + list(OPEN_Y)
    st = sorted({round(s, 4) for s in st if -6.4 - 1e-9 <= s <= 4.0 + 1e-9}, reverse=True)
    return st


def fus_segment(y0, y1, opening=False):
    """open loft between y0 > y1 (break ends open); nose tip / tail tip closed when the segment reaches them."""
    st = [s for s in stations() if y1 - 1e-9 <= s <= y0 + 1e-9]
    rings = [ring(s) for s in st]
    mb = MB()
    ids = mb.loft(rings, 'me262_skin')
    n = len(rings[0])
    if y0 >= 4.0 - 1e-9:                                  # nose tip
        tip = mb.add_v((0.0, S.NOSE_Y, -0.020))
        a = ids[0]
        for j in range(n):
            mb.face((a[(j + 1) % n], a[j], tip), 'me262_skin')
    if y1 <= -6.4 + 1e-9:                                 # tail tip
        tip = mb.add_v((0.0, S.TAIL_Y, 0.255))
        a = ids[-1]
        for j in range(n):
            mb.face((a[j], a[(j + 1) % n], tip), 'me262_skin')
    if opening:                                           # drop the top-arc faces inside the opening
        keep_f, keep_m = [], []
        top = set(range(N_S, N_S + N_T))
        for f, m in zip(mb.f, mb.m):
            if len(f) == 4:
                ys = [mb.v[i][1] for i in f]
                xs = [mb.v[i][0] for i in f]
                # loft quad (a[j], a[k], b[k], b[j]): identify the ring slot by vertex order within the ring
                j = None
                for ri, rid in enumerate(ids):
                    if f[0] in rid:
                        j = rid.index(f[0]); break
                if j in top and OPEN_Y[0] - 1e-9 <= min(ys) and max(ys) <= OPEN_Y[1] + 1e-9:
                    continue
            keep_f.append(f); keep_m.append(m)
        mb.f, mb.m = keep_f, keep_m
    return mb


# ----------------------------------------------------------------------------------------------------------------- canopy
def canopy_section(y, inset=0.0):
    """section from the right base (+w_base on the body) up a straight wall to the shoulder, over the CANOPY_ARCH crown and down to
    the left base; base points lie on the fuselage ring (shared with the cockpit opening). N_C + 1 points."""
    r = body_row(y)
    w = canopy_w(y)
    zb = upper_z(r, w)
    zc = S.lin(CANOPY, y, 2)
    zs, ws = shoulder(y, w, zb, zc)
    half = [(w, zb)]
    for s_, q in S.CANOPY_ARCH:
        half.append((ws * q, zs + (zc - zs) * s_))
    pts = [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half[:-1])]
    if inset:
        pts = [(x * (1 - inset / max(w, 1e-6)), yy, zb + (z - zb) * (1 - inset / max(zc - zb, 1e-6))) for x, yy, z in pts]
    return pts


def shoulder(y, w, zb, zc):
    """(z, half-width) of the glass shoulder at station y: the reference sill, kept at least 15 % of the section height above our base
    and no wider than the base (stations without reference glass: 30 % up, 90 % of the base)."""
    rows = sorted(CANOPY, key=lambda c: c[0])
    known = [c for c in rows if c[3] is not None]
    if any(c[3] is None and abs(c[0] - y) < 1e-6 for c in rows) or y > max(c[0] for c in known):
        zs, ws = zb + 0.30 * (zc - zb), 0.90 * w
    else:
        zs = S.lin([(c[0], c[3]) for c in known], y, 1)
        ws = S.lin([(c[0], c[4]) for c in known], y, 1)
    if y > max(c[0] for c in known):                     # blend from the generated front shoulder to the first measured one
        c0 = max(known, key=lambda c: c[0]); f = (y - c0[0]) / max(max(c[0] for c in rows) - c0[0], 1e-6)
        zs = (1 - f) * c0[3] + f * zs; ws = (1 - f) * c0[4] + f * ws
    zs = min(max(zs, zb + 0.15 * (zc - zb)), zb + 0.85 * (zc - zb))
    ws = min(ws, w)
    return zs, ws


def canopy_glass(y0, y1, step=0.1):
    """glass loft between y0 > y1 (open surface; solidified by the builder)."""
    n = max(2, int(math.ceil((y0 - y1) / step)) + 1)
    ys = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    ys = sorted(set(ys) | {c[0] for c in CANOPY if y1 < c[0] < y0}, reverse=True)
    mb = MB()
    mb.loft([canopy_section(y) for y in ys], 'glass', closed=False)
    return mb


def bow(y, half=0.015, depth=0.014):
    """canopy frame bow: one continuous closed tube over the arch at station y (pre-scale)."""
    arch = canopy_section(y)
    r = body_row(y)
    w = canopy_w(y)
    zb = upper_z(r, w)
    cz = zb
    rings = []
    for (x, yy, z) in arch:
        dx, dz = x, (z - cz)
        L = math.hypot(dx, dz) or 1e-6
        ox, oz = dx / L * depth, dz / L * depth
        rings.append([(x - ox * 0.3, y + half, z - oz * 0.3), (x + ox, y + half, z + oz), (x + ox, y - half, z + oz),
                      (x - ox * 0.3, y - half, z - oz * 0.3)])
    mb = MB()
    mb.loft(rings, 'frame', cap0='ngon', cap1='ngon')
    return mb


def sill_rail(y0, y1, side, half=0.012):
    """hood base rail along x = +-w (closed box tube)."""
    ys = [y0 + (y1 - y0) * i / 8 for i in range(9)]
    rings = []
    for y in ys:
        r = body_row(y)
        w = canopy_w(y)
        z = upper_z(r, w)
        x = side * w
        rings.append([(x - half, y, z - 0.004), (x + half, y, z - 0.004), (x + half, y, z + 0.022), (x - half, y, z + 0.022)])
    mb = MB()
    mb.loft(rings, 'frame', cap0='ngon', cap1='ngon')
    return mb


# ----------------------------------------------------------------------------------------------------------------- R3a: hull inside width, windscreen
def outer_profile(y):
    """right half of the outer section at y, bottom -> top: body ring (lower half, side, upper arc to the canopy base) then the canopy
    section up to the crown where the canopy covers y (else the body's top arc). [(x, z)], z rising (pre-scale)."""
    pts = ring(y)
    low = pts[N_S + N_T + N_S:]
    right_low = [p for p in low if p[0] >= -1e-9]
    prof = [(abs(p[0]), p[2]) for p in sorted(right_low, key=lambda p: p[2])]
    prof += [(p[0], p[2]) for p in pts[0:N_S + 1]]
    if canopy_w(y) is not None:
        sec = canopy_section(y)
        prof += [(p[0], p[2]) for p in sec[1:len(S.CANOPY_ARCH) + 1]]
    else:
        prof += [(p[0], p[2]) for p in pts[N_S + 1:N_S + N_T // 2 + 1]] + [(0.0, body_row(y)['zt'])]
    return prof


def inner_hw(y, z):
    """half-width of the hull (body + canopy glass) at station y and height z (pre-scale); 0 above the crown / below the keel."""
    prof = outer_profile(y)
    best = 0.0
    for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
        if min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9:
            x = x0 if abs(z1 - z0) < 1e-9 else x0 + (x1 - x0) * (z - z0) / (z1 - z0)
            best = max(best, x)
    return best


WS_FRONT, WS_REAR = 0.597, 0.175       # windscreen base front station / rear (hood) station
WS_TOP_Q = 0.36                        # flat front panel top corners: the hood arch point at |x| / w_shoulder = 0.36 (s 0.96)


def _ws_points():
    """corner points of the windscreen (design 4.6: flat armoured front panel + two flat side panes), pre-scale:
    A = front panel lower corners on the body at WS_FRONT, B = upper corners on the hood arch at WS_REAR, base = body line under the
    side pane from WS_FRONT to WS_REAR, rear = the arch at WS_REAR from the base up to B (right side; mirror for the left)."""
    ys = [WS_FRONT] + [y for y in sorted({c[0] for c in CANOPY} | {0.55, 0.50, 0.45, 0.40, 0.35, 0.30, 0.25, 0.20}, reverse=True)
                       if WS_REAR < y < WS_FRONT] + [WS_REAR]
    base = [(canopy_w(y), y, upper_z(body_row(y), canopy_w(y))) for y in ys]
    sec = canopy_section(WS_REAR)
    half = sec[:len(S.CANOPY_ARCH) + 1]                 # right base .. crown
    k = [i for i, (s_, q) in enumerate(S.CANOPY_ARCH) if q <= WS_TOP_Q + 1e-9][0] + 1
    rear = half[:k + 1]                                 # base .. B
    top = half[k:]                                      # B .. crown
    return base, rear, top


def windscreen_glass():
    """open sheet (solidified by the builder): flat front panel (planar: the straight lower edge at the corner height, sunk into the
    body top towards the centreline, and the straight top edge B_L-B_R) + two side panes (fan from the front lower corner A over the body line and the rear arch up to B)."""
    base, rear, top = _ws_points()
    A = base[0]; B = rear[-1]
    mb = MB()
    n = 8
    lower = [(A[0] * (1 - 2 * i / n), A[1], A[2] - 0.004) for i in range(n + 1)]      # straight lower edge (flat panel), sunk into the body
    upper = [(B[0] * (1 - 2 * i / n), B[1], B[2]) for i in range(n + 1)]
    lo = [mb.add_v(p) for p in lower]; up = [mb.add_v(p) for p in upper]
    for i in range(n):
        mb.face((lo[i], lo[i + 1], up[i + 1], up[i]), 'glass')
    for side in (1, -1):
        ia = lo[0] if side > 0 else lo[-1]
        ib = up[0] if side > 0 else up[-1]
        ring_ = [(side * x, y, z) for x, y, z in base[1:]] + [(side * x, y, z) for x, y, z in rear[1:-1]]
        ids = [mb.add_v(p) for p in ring_] + [ib]
        for i in range(len(ids) - 1):
            f = (ia, ids[i], ids[i + 1])
            mb.face(f if side < 0 else tuple(reversed(f)), 'glass')
    return mb


def windscreen_frame():
    """windscreen frame (one closed solid per piece): the two sloping corner posts A-B, the lower front sill on the body, and the top
    frame at WS_REAR filling the arch above the straight top edge (so the crown meets the hood with no gap)."""
    from me262_geom import cylinder
    base, rear, top = _ws_points()
    A = base[0]; B = rear[-1]
    mb = MB()
    for s in (1, -1):
        cylinder(mb, (s * A[0], A[1] + 0.006, A[2] - 0.012), (s * B[0], B[1] - 0.004, B[2] + 0.004), 0.013, 'frame', 10)
    cylinder(mb, (-A[0] - 0.01, A[1], A[2] - 0.004), (A[0] + 0.01, A[1], A[2] - 0.004), 0.012, 'frame', 10)
    poly = [(x, z) for x, y, z in top] + [(-x, z) for x, y, z in reversed(top[:-1])]
    poly = [(x, z + 0.006) for x, z in poly]
    zb = B[2] - 0.022
    poly = poly + [(-B[0] - 0.012, zb), (B[0] + 0.012, zb)]
    y0, y1 = WS_REAR - 0.008, WS_REAR + 0.030
    rings = [[(x, y1, z) for x, z in poly], [(x, y0, z) for x, z in poly]]
    mb.loft(rings, 'frame', cap0='ngon', cap1='ngon')
    return mb
