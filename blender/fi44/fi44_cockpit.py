"""FI-44 R3 (2026-12-13): custom fitted ejection seat, glass cockpit, canopy jettison frames (docs/fi44_design.md 6, review D3 follow-up).

Runs inside build_fi44.py (Blender, FI-44 blend in memory) with fi44_spec.R3. Every number here is WORLD metres of the blend (x right, y nose,
z up); WMB turns it into the pre-scale numbers me262_geom.make_obj expects. Me 262 modules are imported read-only (hull width law, closed
side lining); their files are never written.

Replaces the whole Me 262 period cockpit (ck_*, gauge_*, tac_screen): no dial, no reflector sight, no armour block, no bucket seat, no pedals.
Stock parts (referenced by the Unity build, never copied here): fighter1_joystick on the ck_stick empty, fighter1_throttle on ck_throttles,
tacScreenDisplay on ck_screen, the fighter1_cockpit_interior material on the 'ck_art' plates, the stock Seats material on 'ck_seat_stock'
faces of our own seat mesh, Trainer_HUDExtras. UV rectangles below point into the stock textures; no stock pixel or vertex is stored.

Objects (parent): ck_tub (root) closed shell + floor with the seat recess; ck_panel, ck_bezel, ck_screen, ck_coaming, ck_combiner,
ck_combiner_glass, ck_consoles, ck_details (ck_tub); ck_stick, ck_throttles EMPTIES (ck_tub), ck_throttle_arm (ck_throttles);
ejection_seat + ejection_seat_col (root, origin = the frame of the stock EjectionSeat child); well_seat_tub (well_main);
canopy_eject / canopy_rear_eject empties (root) over hoodMount / canopy_rear; canopy_mdc (canopy_hood) = thin cord strips, a separate object so
the accepted canopy meshes keep every vertex.
"""
import math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import fi44_spec as F
import me262_spec as S
import me262_geom as G
import me262_cockpit as CK
import me262_ck_layout as CL

K = S.K
O = bpy.data.objects
LOG = {}
EYE = V((0.0, -0.5085, 0.82072))                 # contract eye (Me 262, unchanged; D3 follow-up)
# stock EjectionSeat child frame relative to the stock helmetCamPoint (COIN.prefab, Unity (0, -0.6929, 0.0241)) -> Blender
SEAT_ORG = EYE + V((0.0, 0.0241, -0.6929))
NEW_MATS = {'ck_panel': (0.060, 0.062, 0.064, 1), 'ck_console': (0.075, 0.078, 0.082, 1), 'screen': (0.02, 0.03, 0.03, 1), 'ck_art': (0.20, 0.20, 0.20, 1),
            'sightglass': (0.70, 0.90, 0.80, 0.14), 'ck_seat_stock': (0.12, 0.13, 0.12, 1)}
G.MAT_RGBA.update(NEW_MATS)

# ------------------------------------------------------------------------------------------------ layout
TUB_HALF = 0.420                                 # side wall |x| (Me 262 0.366): the FI-44 hull is 0.48+ wide here, room for the stock controls
FLOOR = S.FLOOR_Z * K                            # -0.056
RECESS = dict(x=0.246, y=(-0.656, -0.034), z=-0.132)     # seat recess in the floor (inner faces)
PANEL_Y, PANEL_T, PANEL_Z = 0.190, 0.012, (0.268, 0.662)
KICK_Y = 0.214
COAM = dict(y=(0.176, 0.427), z=(0.660, 0.690), r=0.015)
STICK = V((0.335, EYE.y + 0.429, 0.215))         # stock FS-12 pivot fwd of the eye 0.429; x pulled in, height = right console top
THROT = V((-0.345, EYE.y + 0.450, EYE.z - 1.5265))
TOP_R, TOP_L = 0.215, 0.276                      # console tops (right lower: the stock figure's forearm reaches z 0.228)
CON_IN, CON_Y = 0.275, (-0.500, 0.200)
STICK_WELL = 0.055
ARM_X, ARM_Y, SLOT_W, SLOT_Y = -0.032, -0.0735, 0.026, (0.0695, -0.1015)      # LF-40 R4: lever arm under the stock grip, slot for its 6.5 deg
# stock tac screen render texture (1024 x 512): the map and three stock pages turned 90 deg (LF-40 R4, same rectangles)
RT_MAP = (0.001, 0.791, 0.0, 1.0)
RT = {'fuel': (0.802, 0.983, 0.718, 0.979), 'engines': (0.801, 0.985, 0.390, 0.697), 'attitude': (0.789, 0.983, 0.025, 0.341)}
MAP_W, MAP_Z, PAGE_H, PAGE_Z = 0.352, 0.5375, 0.112, 0.342
PAGES = (('fuel', -0.126), ('attitude', 0.0), ('engines', 0.126))
BEZ_W, BEZ_T, SCR_T = 0.013, 0.009, 0.0065
# stock FS-12 cockpit texture rectangles (2048 x 1024 px, signed turn), measured for the LF-40 (blender/lf40/lf40_cockpit.py ART)
ART = {'antiskid': ((730, 524, 897, 676), 90), 'toggles': ((902, 526, 1072, 676), -90), 'gear': ((1080, 524, 1265, 669), 90),
       'master': ((1462, 345, 1527, 483), 0), 'fuel': ((1584, 807, 1720, 1000), 0), 'placard': ((1272, 578, 1338, 678), -90)}
# rectangles of the stock Seats texture (1024 px, y down)
SEAT_UV = {'green_seat': (345, 470, 508, 560), 'green_back': (757, 530, 836, 740), 'green_dark': (245, 285, 385, 365), 'plate': (432, 588, 582, 668),
           'dark': (708, 938, 770, 1008), 'stripe': (22, 74, 86, 92), 'metal': (850, 420, 892, 560), 'label': (940, 81, 963, 96),
           'white': (944, 69, 965, 73), 'bottle': (790, 92, 815, 146)}


class WMB(G.MB):
    """mesh builder taking world points"""
    def add_v(self, p):
        return super().add_v((p[0] / K, p[1] / K, p[2] / K))


def cs(mb, y0, y1, z0, z1, hw, m, margin, n=10):
    """hull-following slab of me262_cockpit in world numbers"""
    t = G.MB()
    CK.contour_slab(t, y0 / K, y1 / K, z0 / K, z1 / K, hw / K, m, margin=margin / K, n=n)
    mb.extend(t)


def tube(mb, pts, r, m, n=10):
    """closed tube through pts (parallel-transported rings)"""
    P = [V(p) for p in pts]
    rings = []
    t0 = (P[1] - P[0]).normalized()
    ref = V((1, 0, 0)) if abs(t0.x) < 0.8 else V((0, 0, 1))
    a = (ref - t0 * ref.dot(t0)).normalized()
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = (a - t * a.dot(t)).normalized(); b = t.cross(a)
        rings.append([tuple(p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r) for k in range(n)])
    mb.loft(rings, m, cap0='fan', cap1='fan')


def round_path(pts, r=0.012, n=4):
    """polyline with its inner corners rounded"""
    P = [V(p) for p in pts]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b), (c - b)
        d = min(r, u.length * 0.45, v.length * 0.45)
        p0, p1 = b + u.normalized() * d, b + v.normalized() * d
        for k in range(n + 1):
            t = k / n
            out.append(p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p1 * t ** 2)
    return out + [P[-1]]


# ================================================================================================ cockpit
def shell():
    """closed tub: side linings, floor with the seat recess, forward and rear bulkheads, decking"""
    mb = WMB()
    old = CK.TUB_X
    CK.TUB_X = TUB_HALF / K
    try:
        for s in (-1, 1):
            mb.extend(CK.lining(s))
    finally:
        CK.TUB_X = old
    for i, p in enumerate(mb.v):                                  # the hull narrows ahead of y 0.2: keep the widened wall's top edge 4 mm inside it
        x_, y_, z_ = p
        if z_ * K > 0.43 and abs(x_) * K > 0.415:
            lim = CK.hull_hw(y_, z_, 0.004 / K) * K - max(0.0, TUB_HALF + 0.016 - abs(x_) * K)
            if abs(x_) * K > lim:
                mb.v[i] = (math.copysign(lim / K, x_), y_, z_)
    t, xw = 0.006, TUB_HALF + 0.006
    y0, y1 = CK.TUB_Y[0] * K, CL.BULKHEAD_Y * K
    R = RECESS
    x, (ya, yb) = R['x'], R['y']
    for lo, hi in (((-xw, y0, FLOOR - t), (xw, ya, FLOOR)), ((-xw, yb, FLOOR - t), (xw, y1, FLOOR)), ((-xw, ya, FLOOR - t), (-x, yb, FLOOR)), ((x, ya, FLOOR - t), (xw, yb, FLOOR))):
        G.box(mb, lo, hi, 'ck_console')
    w = 0.003                                                     # recess walls and bottom
    z = R['z']
    G.box(mb, (-x - w, ya - w, z - w), (x + w, yb + w, z), 'ck_grey')
    for lo, hi in (((-x - w, ya - w, z), (-x, yb + w, FLOOR - t)), ((x, ya - w, z), (x + w, yb + w, FLOOR - t)), ((-x, ya - w, z), (x, ya, FLOOR - t)), ((-x, yb, z), (x, yb + w, FLOOR - t))):
        G.box(mb, lo, hi, 'ck_grey')
    cs(mb, y1, y1 + 0.008, FLOOR - t, COAM['z'][0] + 0.004, 2.0, 'ck_grey', 0.026, 18)
    cs(mb, y1 + 0.008, 0.600, 0.496, 0.502, 2.0, 'ck_grey', 0.010, 4)        # decking under the windscreen sides (R5 of the Me 262)
    cs(mb, y0 - t, y0, FLOOR - t, 0.478, 2.0, 'ck_grey', 0.024, 12)
    for s in (-1, 1):                                             # stiffener rail along each side wall
        a, b = sorted((s * TUB_HALF, s * (TUB_HALF - 0.008)))
        G.box(mb, (a, -0.90, 0.330), (b, 0.200, 0.346), 'ck_console')
    return mb


def page_aspect(r):
    return ((r[3] - r[2]) * 512.0) / ((r[1] - r[0]) * 1024.0)


def displays():
    mh = MAP_W / (0.79 * 2.0)
    out = [dict(name='map', x=0.0, z=MAP_Z, w=MAP_W, h=mh, rt=RT_MAP, rot=False)]
    for nm, x in PAGES:
        out.append(dict(name=nm, x=x, z=PAGE_Z, w=PAGE_H * page_aspect(RT[nm]), h=PAGE_H, rt=RT[nm], rot=True))
    return out


def panel():
    pm, bz, sc = WMB(), WMB(), WMB()
    cs(pm, PANEL_Y, PANEL_Y + PANEL_T, PANEL_Z[0], PANEL_Z[1], 0.40, 'ck_panel', 0.022, 14)
    cs(pm, KICK_Y, KICK_Y + 0.008, FLOOR - 0.003, PANEL_Z[0] + 0.004, 0.50, 'ck_console', 0.030, 12)
    G.box(pm, (-0.36, PANEL_Y + PANEL_T - 0.001, PANEL_Z[0]), (0.36, KICK_Y + 0.001, PANEL_Z[0] + 0.006), 'ck_console')      # lower lip back to the kick panel
    uni = max(PAGE_H * page_aspect(RT[n]) for n, _ in PAGES)
    buttons = 0
    for d in displays():
        hw = (d['w'] if d['name'] == 'map' else uni) / 2
        x0, x1, z0, z1 = d['x'] - hw, d['x'] + hw, d['z'] - d['h'] / 2, d['z'] + d['h'] / 2
        yf, w = PANEL_Y - BEZ_T, BEZ_W
        G.box(bz, (x0 - 0.002, PANEL_Y - 0.004, z0 - 0.002), (x1 + 0.002, PANEL_Y + 0.001, z1 + 0.002), 'ck_black')            # backing
        for lo, hi in (((x0 - w, yf, z0 - w), (x1 + w, PANEL_Y + 0.001, z0)), ((x0 - w, yf, z1), (x1 + w, PANEL_Y + 0.001, z1 + w)),
                       ((x0 - w, yf, z0), (x0, PANEL_Y + 0.001, z1)), ((x1, yf, z0), (x1 + w, PANEL_Y + 0.001, z1))):
            G.box(bz, lo, hi, 'ck_black')
        nb = 9 if d['name'] == 'map' else 4                                                                                    # bezel push buttons
        for zc in ((z0 - w / 2,) if d['name'] != 'map' else (z0 - w / 2, z1 + w / 2)):
            for k in range(nb):
                xc = x0 + (x1 - x0) * (k + 0.5) / nb
                G.box(bz, (xc - 0.0055, yf - 0.0025, zc - 0.004), (xc + 0.0055, yf + 0.001, zc + 0.004), 'ck_grey'); buttons += 1
        ys = PANEL_Y - SCR_T
        dx = d['w'] / 2
        q = [(d['x'] - dx, ys, z0), (d['x'] + dx, ys, z0), (d['x'] + dx, ys, z1), (d['x'] - dx, ys, z1)]
        u0, u1, v0, v1 = d['rt']
        uv = [(u1, v0), (u1, v1), (u0, v1), (u0, v0)] if d['rot'] else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        sc.face([sc.add_v(p) for p in q], 'screen', uv)                                                                        # wound toward the pilot (-y)
    LOG['displays'] = [dict(name=d['name'], centre=[d['x'], round(PANEL_Y - SCR_T, 4), round(d['z'], 4)], w=round(d['w'], 4), h=round(d['h'], 4), rt=list(d['rt'])) for d in displays()]
    LOG['bezel_buttons'] = buttons
    return pm, bz, sc


def coaming():
    mb = WMB()
    (y0, y1), (z0, z1) = COAM['y'], COAM['z']
    cs(mb, y0, y1, z0, z1, 2.0, 'ck_console', 0.006, 8)
    cs(mb, PANEL_Y + PANEL_T - 0.001, CL.BULKHEAD_Y * K + 0.001, 0.440, z0 + 0.002, 2.0, 'ck_console', 0.030, 8)                 # solid body under the top
    cs(mb, CL.BULKHEAD_Y * K + 0.007, y1 - 0.004, 0.499, z0 + 0.002, 2.0, 'ck_console', 0.030, 8)

    def ring(y, zt):
        zs = [0.499 + (zt - 0.499) * k / 4 for k in range(5)]
        h = [CK.hull_hw(y / K, z / K, 0.030 + (0.022 if y > y1 else 0.0)) * K for z in zs]
        return [(-a, y, z) for a, z in zip(h, zs)] + [(a, y, z) for a, z in reversed(list(zip(h, zs)))]
    mb.loft([ring(y1 - 0.006, z1 - 0.004), ring(0.462, 0.630), ring(0.508, 0.512)], 'ck_console', cap0='ngon', cap1='ngon')       # front slope to the decking
    hw = CK.hull_hw(y0 / K, (z0 + z1) / 2 / K, 0.012) * K - COAM['r']
    tube(mb, [(-hw, y0, (z0 + z1) / 2), (0, y0, (z0 + z1) / 2), (hw, y0, (z0 + z1) / 2)], COAM['r'], 'ck_console', 14)          # padded lip
    return mb


def combiner():
    """HUD combiner on a housing that stands on the coaming: pane with clipped top corners, a dark edge frame and two side brackets"""
    mb, gl = WMB(), WMB()
    z0 = COAM['z'][1] - 0.002
    a = [(-0.085, 0.222, z0), (0.085, 0.222, z0), (0.085, 0.330, z0), (-0.085, 0.330, z0)]
    b = [(-0.066, 0.232, z0 + 0.026), (0.066, 0.232, z0 + 0.026), (0.066, 0.318, z0 + 0.018), (-0.066, 0.318, z0 + 0.018)]
    mb.loft([a, b], 'ck_console', cap0='ngon', cap1='ngon')
    G.box(mb, (-0.045, 0.270, z0 + 0.016), (0.045, 0.308, z0 + 0.0255), 'ck_black')                                            # projector window
    lean = math.radians(24)
    up = V((0, -math.sin(lean), math.cos(lean))); n = V((0, -math.cos(lean), -math.sin(lean)))
    o = V((0, 0.262, z0 + 0.020))
    h, w, c = 0.190, 0.082, 0.020
    out = [(-w, 0), (w, 0), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]

    def at(x, t, d=0.0):
        return tuple(o + V((x, 0, 0)) + up * t + n * d)
    CK.prism(gl, [at(x, t, -0.001) for x, t in out], n, 0.002, 'sightglass')
    path = [(-w, -0.004), (-w, h - c), (-w + c, h), (w - c, h), (w, h - c), (w, -0.004)]
    tube(mb, [at(x, t) for x, t in path], 0.0028, 'ck_black', 6)                                                                # edge frame
    for s in (-1, 1):                                                                                                          # side brackets down to the housing
        q = [V(at(s * (w + 0.001), 0.052)), V(at(s * (w + 0.001), -0.004)), V((s * (w + 0.001), 0.312, z0 + 0.004)), V((s * (w + 0.001), 0.300, z0 + 0.022))]
        CK.prism(mb, q, (1 if s > 0 else -1, 0, 0), 0.004, 'ck_black')
    LOG['combiner'] = dict(bottom=[round(v, 4) for v in o], top=[round(v, 4) for v in at(0, h)], half_width=w, lean_deg=24)
    return mb, gl


def consoles():
    mb = WMB()
    zf = FLOOR - 0.001
    (ya, yb), t = CON_Y, 0.006
    sx, sy, w = STICK.x, STICK.y, STICK_WELL
    ax, ty = THROT.x + ARM_X, THROT.y
    holes = {1: (sx - w, sx + w, sy - w, sy + w, 0.045), -1: (-ax - SLOT_W / 2, -ax + SLOT_W / 2, ty + SLOT_Y[1], ty + SLOT_Y[0], 0.050)}     # |x| range, y range, depth
    for s, top in ((1, TOP_R), (-1, TOP_L)):
        hx0, hx1, hy0, hy1, dep = holes[s]
        xo = TUB_HALF + 0.003

        def B(x0, x1, y0, y1, z0, z1, m):
            a, b = sorted((s * x0, s * x1))
            G.box(mb, (a, y0, z0), (b, y1, z1), m)
        B(CON_IN, CON_IN + t, ya, yb, zf, top - t, 'ck_grey')                        # inboard wall
        B(CON_IN + t, xo, ya, ya + t, zf, top - t, 'ck_grey')                        # aft wall
        for x0, x1, y0, y1 in ((CON_IN, xo, ya, hy0), (CON_IN, xo, hy1, yb), (CON_IN, hx0, hy0, hy1), (hx1, xo, hy0, hy1)):      # top round the hole
            B(x0, x1, y0, y1, top - t, top, 'ck_console')
        B(hx0 - 0.002, hx1 + 0.002, hy0 - 0.002, hy1 + 0.002, top - dep, top - dep + 0.002, 'ck_black')      # well bottom and walls
        for x0, x1, y0, y1 in ((hx0 - 0.002, hx0, hy0, hy1), (hx1, hx1 + 0.002, hy0, hy1), (hx0, hx1, hy0 - 0.002, hy0), (hx0, hx1, hy1, hy1 + 0.002)):
            B(x0, x1, y0, y1, top - dep, top - t, 'ck_black')
        tube(mb, [(s * (CON_IN + 0.004), ya + 0.01, top - 0.004), (s * (CON_IN + 0.004), yb - 0.004, top - 0.004)], 0.008, 'ck_console', 8)     # padded edge
    n = 28                                                                           # fixed rubber boot round the stick base

    def ring(r, z):
        return [(sx + r * math.cos(2 * math.pi * k / n), sy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
    mb.loft([ring(0.072, TOP_R - 0.001), ring(0.070, TOP_R + 0.005), ring(0.058, TOP_R + 0.008), ring(0.054, TOP_R - 0.001)], 'ck_black', wrap=True)
    LOG['consoles'] = dict(top_right=TOP_R, top_left=TOP_L, inboard=CON_IN, y=list(CON_Y), stick_well=[round(v, 4) for v in holes[1]], throttle_slot=[round(v, 4) for v in holes[-1]])
    return mb


def art_uv(name):
    (x0, y0, x1, y1), rot = ART[name]
    r = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    k = {0: 0, 90: 1, 180: 2, -90: 3}[rot]
    return [(a / 2048.0, 1.0 - b / 1024.0) for a, b in r[k:] + r[:k]]


def art_aspect(name):
    (x0, y0, x1, y1), rot = ART[name]
    return (x1 - x0) / (y1 - y0) if rot in (0, 180) else (y1 - y0) / (x1 - x0)


def art_plate(mb, name, c, right, up, h):
    """a stock-art plate 3 mm proud of the surface point c; aspect of the art kept"""
    right, up, c = V(right).normalized(), V(up).normalized(), V(c)
    n = right.cross(up)
    w = h * art_aspect(name)
    q = [c - right * w / 2 - up * h / 2, c + right * w / 2 - up * h / 2, c + right * w / 2 + up * h / 2, c - right * w / 2 + up * h / 2]
    i, j = [mb.add_v(p + n * 0.003) for p in q], [mb.add_v(p - n * 0.0015) for p in q]
    mb.face(i, 'ck_art', art_uv(name))
    mb.face(list(reversed(j)), 'ck_black')
    for k in range(4):
        m = (k + 1) % 4
        mb.face((i[k], j[k], j[m], i[m]), 'ck_black')
    LOG.setdefault('art_plates', []).append(dict(name=name, centre=[round(v, 4) for v in c], w=round(w, 4), h=round(h, 4)))


def details():
    mb = WMB()
    X, Z, Y = (1, 0, 0), (0, 0, 1), (0, 1, 0)
    for nm, x, z, h in (('antiskid', -0.2335, 0.566, 0.086), ('toggles', 0.2335, 0.566, 0.086), ('master', -0.222, 0.470, 0.080), ('fuel', 0.228, 0.470, 0.080),
                        ('gear', -0.238, 0.342, 0.100), ('toggles', 0.240, 0.342, 0.098)):
        art_plate(mb, nm, (x, PANEL_Y, z), X, Z, h)
    for nm, x, y, top, h in (('antiskid', -0.342, 0.112, TOP_L, 0.110), ('placard', 0.342, 0.130, TOP_R, 0.062), ('toggles', 0.342, 0.045, TOP_R, 0.080),
                             ('gear', -0.342, -0.235, TOP_L, 0.105), ('antiskid', -0.342, -0.365, TOP_L, 0.105), ('fuel', 0.342, -0.225, TOP_R, 0.120), ('antiskid', 0.342, -0.370, TOP_R, 0.110)):
        art_plate(mb, nm, (x, y, top), X, Y, h)
    # canopy-jettison handle (yellow loop on a dark plate) on the left wall, forward of the throttle, in reach of the left hand
    c = V((-TUB_HALF, 0.060, 0.330))
    G.box(mb, (c.x - 0.001, c.y - 0.034, c.z - 0.030), (c.x + 0.010, c.y + 0.034, c.z + 0.030), 'ck_black')
    tube(mb, round_path([(c.x + 0.008, c.y - 0.022, c.z - 0.010), (c.x + 0.034, c.y - 0.022, c.z - 0.004), (c.x + 0.034, c.y + 0.022, c.z - 0.004), (c.x + 0.008, c.y + 0.022, c.z - 0.010)]), 0.0042, 'ck_yellow', 8)
    return mb


def throttle_arm():
    mb = WMB()
    x, y = THROT.x + ARM_X, THROT.y + ARM_Y
    G.box(mb, (x - 0.005, y - 0.018, TOP_L - 0.030), (x + 0.005, y + 0.018, THROT.z + 1.010), 'ck_grey')
    return mb


# ================================================================================================ the seat
class SeatMB(WMB):
    """pieces with planar UVs fitted into a rectangle of the stock Seats texture"""
    def piece(self, fn, region, stretch=False):
        f0 = len(self.f)
        fn(self)
        faces = range(f0, len(self.f))
        pts = np.array([[c * K for c in self.v[i]] for f in faces for i in self.f[f]])
        lo, hi = pts.min(0), pts.max(0)
        x0, y0, x1, y1 = SEAT_UV[region]
        for f in faces:
            p = [V(self.v[i]) * K for i in self.f[f]]
            n = V((0, 0, 0))
            for a, b in zip(p, p[1:] + p[:1]):
                n += a.cross(b)
            ax = max(range(3), key=lambda k: abs(n[k]))
            u, v = [(1, 2), (0, 2), (0, 1)][ax]
            du, dv = max(hi[u] - lo[u], 1e-6), max(hi[v] - lo[v], 1e-6)
            if stretch:
                su, sv = (x1 - x0) / du, (y1 - y0) / dv
            else:
                su = sv = min((x1 - x0) / du, (y1 - y0) / dv)
            self.uv[f] = [((x0 + (q[u] - lo[u]) * su) / 1024.0, 1.0 - (y1 - (q[v] - lo[v]) * sv) / 1024.0) for q in p]


M_ = 'ck_seat_stock'


def extr(poly, x0, x1):
    """closed slab: (y, z) outline from x0 to x1"""
    def f(mb):
        mb.loft([[(x0, y, z) for y, z in poly], [(x1, y, z) for y, z in poly]], M_, cap0='ngon', cap1='ngon')
    return f


def bx(lo, hi):
    return lambda mb: G.box(mb, lo, hi, M_)


def tb(pts, r, n=10):
    return lambda mb: tube(mb, pts, r, M_, n)


def ribbon(pts, hw, t):
    """flat closed strap through (x, y, z) points, thickness t toward the pilot"""
    def f(m):
        rings = []
        for i, p in enumerate(pts):
            d = (V(pts[min(i + 1, len(pts) - 1)]) - V(pts[max(i - 1, 0)])).normalized()
            n = d.cross(V((1, 0, 0))).normalized()
            if n.y < 0:
                n = -n
            q = V(p)
            rings.append([tuple(q + V((-hw, 0, 0))), tuple(q + V((hw, 0, 0))), tuple(q + V((hw, 0, 0)) + n * t), tuple(q + V((-hw, 0, 0)) + n * t)])
        m.loft(rings, M_, cap0='ngon', cap1='ngon')
    return f


SIDE = [(-0.100, 0.075), (-0.100, -0.030), (-0.150, -0.030), (-0.190, -0.122), (-0.600, -0.122), (-0.645, -0.044), (-0.735, -0.044), (-0.797, 0.500), (-0.800, 0.592),
        (-0.742, 0.592), (-0.722, 0.440), (-0.668, 0.205), (-0.600, 0.060), (-0.500, 0.022), (-0.335, 0.022), (-0.290, 0.075)]
BACK_F = [(0.000, -0.586), (0.080, -0.592), (0.150, -0.598), (0.210, -0.614), (0.260, -0.640), (0.310, -0.670), (0.370, -0.692), (0.450, -0.708), (0.560, -0.718), (0.588, -0.726)]   # (z, y) cushion front = the figure's back
PAN_TOP = [(-0.596, -0.006), (-0.560, -0.026), (-0.500, -0.044), (-0.440, -0.054), (-0.380, -0.058), (-0.300, -0.052), (-0.220, -0.044), (-0.165, -0.046), (-0.140, -0.056)]
HEAD_TOP, HEADBOX_TOP = 0.938, 0.922


def seat():
    mb = SeatMB()
    for s in (-1, 1):
        a, b = sorted((s * 0.2270, s * 0.2340))
        mb.piece(extr(SIDE, a, b), 'dark')
        a, b = sorted((s * 0.2335, s * 0.2370))                                     # raised X-braced panels on the side plates
        mb.piece(extr([(-0.215, -0.108), (-0.585, -0.108), (-0.600, -0.020), (-0.500, 0.008), (-0.235, 0.008)], a, b), 'plate', True)
        mb.piece(extr([(-0.665, 0.075), (-0.742, 0.075), (-0.790, 0.500), (-0.792, 0.570), (-0.752, 0.570), (-0.734, 0.440), (-0.682, 0.205)], a, b), 'plate', True)
        a, b = sorted((s * 0.2335, s * 0.2352))
        mb.piece(extr([(-0.125, 0.030), (-0.185, 0.030), (-0.185, 0.060), (-0.125, 0.060)], a, b), 'label', True)
    # pan, seat cushion, back shell, back cushion
    mb.piece(bx((-0.2275, -0.640, -0.120), (0.2275, -0.165, -0.086)), 'dark')
    mb.piece(extr([(-0.165, -0.120), (-0.165, -0.086), (-0.118, -0.062), (-0.118, -0.028), (-0.130, -0.028), (-0.190, -0.120)], -0.2275, 0.2275), 'dark')

    def cushion(m):
        rings = []
        for i, (y, z) in enumerate(PAN_TOP):
            b = -0.0865 if y < -0.17 else -0.0865 + (y + 0.17) * 0.6
            h = 0.208 - (0.012 if i in (0, len(PAN_TOP) - 1) else 0.0)
            c = 0.004 if y > -0.25 else 0.0
            rings.append([(-h, y, b), (-h, y, z - 0.012), (-h + 0.014, y, z), (-0.05, y, z + c), (0.05, y, z + c), (h - 0.014, y, z), (h, y, z - 0.012), (h, y, b)])
        m.loft(rings, M_, cap0='ngon', cap1='ngon')
    mb.piece(cushion, 'green_seat')
    bk = [(y - 0.042, z) for z, y in BACK_F[:-1]] + [(-0.766, 0.588), (-0.777, 0.588), (-0.776, 0.450), (-0.758, 0.300), (-0.728, 0.000), (-0.700, -0.044), (-0.645, -0.044), (-0.632, -0.086)]
    mb.piece(extr(bk, -0.2275, 0.2275), 'dark')

    def back(m):
        rings = []
        for i, (z, y) in enumerate(BACK_F):
            h = float(np.interp(z, [0.0, 0.25, 0.45, 0.588], [0.200, 0.205, 0.190, 0.160])) - (0.012 if i in (0, len(BACK_F) - 1) else 0)
            b = y - 0.043
            rings.append([(-h, b, z), (-h, y - 0.014, z), (-h + 0.016, y, z), (h - 0.016, y, z), (h, y - 0.014, z), (h, b, z)])
        m.loft(rings, M_, cap0='ngon', cap1='ngon')
    mb.piece(back, 'green_back')
    # inertia reel between the cushion and the headbox, shoulder straps down the back cushion
    mb.piece(bx((-0.100, -0.800, 0.580), (0.100, -0.766, 0.672)), 'dark')
    mb.piece(bx((-0.052, -0.768, 0.606), (0.052, -0.757, 0.640)), 'metal')
    for s in (-1, 1):
        fr = [(s * 0.040, -0.759, 0.622), (s * 0.048, -0.745, 0.606), (s * 0.052, -0.7245, 0.5925)]
        fr += [(s * (0.054 + 0.05 * k), BACK_F[i][1] + 0.0005, BACK_F[i][0]) for k, i in ((0.1, 8), (0.3, 7), (0.6, 6), (0.9, 5), (1.1, 4))]
        mb.piece(ribbon(fr, 0.020, 0.0035), 'green_dark')
        mb.piece(bx((s * 0.075 - 0.024, -0.6985, 0.395), (s * 0.075 + 0.024, -0.6880, 0.425)), 'metal')          # strap adjuster buckle
    # main beams, guide rails (stock: grey tubes in dark clamps), headbox struts
    # the deck under the rear glazing starts at y -0.814 (z 0.60): everything below z 0.64 stays forward of -0.809, the headbox passes over it
    beam = [(-0.722, -0.044), (-0.765, 0.300), (-0.784, 0.580), (-0.808, 0.890), (-0.842, 0.890), (-0.836, 0.668), (-0.807, 0.612), (-0.800, 0.300), (-0.760, -0.044)]
    for s in (-1, 1):
        a, b = sorted((s * 0.030, s * 0.062))
        mb.piece(extr(beam, a, b), 'dark')
        mb.piece(tb([(s * 0.140, -0.748, -0.040), (s * 0.140, -0.780, 0.300), (s * 0.140, -0.791, 0.600)], 0.0155, 12), 'metal')
        for z, y in ((0.030, -0.756), (0.290, -0.780), (0.560, -0.788)):
            mb.piece(bx((s * 0.140 - 0.022, y - 0.020, z - 0.020), (s * 0.140 + 0.022, y + 0.022, z + 0.020)), 'dark')
        mb.piece(tb([(s * 0.100, -0.797, 0.585), (s * 0.100, -0.812, 0.800)], 0.009, 8), 'dark')
    mb.piece(bx((-0.032, -0.800, 0.100), (0.032, -0.755, 0.180)), 'dark')
    mb.piece(tb([(-0.190, -0.778, 0.220), (-0.190, -0.786, 0.400)], 0.020, 12), 'bottle')                             # oxygen bottle behind the left shoulder

    # headbox (parachute container), pad, two pad straps, side plates, canopy-breaker tubes
    def headbox(m):
        rings = []
        for z, yf, yb, h in ((0.668, -0.770, -0.806, 0.100), (0.690, -0.766, -0.812, 0.112), (0.890, -0.764, -0.822, 0.112), (HEADBOX_TOP, -0.770, -0.812, 0.102)):
            rings.append([(-h, yb, z), (-h, yf, z), (h, yf, z), (h, yb, z)])
        m.loft(rings, M_, cap0='ngon', cap1='ngon')
    mb.piece(headbox, 'dark')

    def pad(m):
        rings = []
        for z, yf, h in ((0.690, -0.748, 0.076), (0.702, -0.737, 0.088), (0.800, -0.734, 0.090), (0.892, -0.734, 0.088), (0.906, -0.748, 0.076)):
            rings.append([(-h, -0.768, z), (-h, yf - 0.012, z), (-h + 0.016, yf, z), (h - 0.016, yf, z), (h, yf - 0.012, z), (h, -0.768, z)])
        m.loft(rings, M_, cap0='ngon', cap1='ngon')
    mb.piece(pad, 'green_dark')
    ear = [(-0.826, 0.676), (-0.830, 0.880), (-0.812, 0.924), (-0.742, HEAD_TOP), (-0.712, 0.924), (-0.728, 0.830), (-0.760, 0.745), (-0.772, 0.676)]
    for s in (-1, 1):
        x = s * 0.052
        mb.piece(ribbon([(x, -0.747, 0.688), (x, -0.7366, 0.702), (x, -0.7336, 0.800), (x, -0.7336, 0.892), (x, -0.7476, 0.909), (x, -0.766, 0.912)], 0.011, 0.002), 'dark')
        a, b = sorted((s * 0.1225, s * 0.1290))
        mb.piece(extr(ear, a, b), 'dark')
        for z in (0.710, 0.870):
            a, b = sorted((s * 0.108, s * 0.124))
            mb.piece(bx((a, -0.806, z - 0.012), (b, -0.776, z + 0.012)), 'dark')
        a, b = sorted((s * 0.1285, s * 0.1302))
        mb.piece(bx((a, -0.812, 0.800), (b, -0.772, 0.828)), 'label', True)
        mb.piece(bx((a, -0.808, 0.840), (b, -0.776, 0.847)), 'white', True)
        mb.piece(bx((a, -0.806, 0.715), (b, -0.784, 0.765)), 'plate', True)
        g = [(s * 0.126, -0.792, 0.690), (s * 0.138, -0.760, 0.702), (s * 0.138, -0.712, 0.800), (s * 0.138, -0.692, 0.880), (s * 0.138, -0.704, 0.922), (s * 0.138, -0.752, 0.930), (s * 0.126, -0.800, 0.918)]
        mb.piece(tb(round_path(g, 0.022, 4), 0.0062, 8), 'dark')
        # side firing handles (stock place: on top of the pan's front corners)
        y0, y1, z0, z1, x = -0.275, -0.115, 0.066, 0.138, s * 0.2305
        mb.piece(tb(round_path([(x, y0, z0), (x, y0 + 0.022, z1 - 0.018), (x, y1 - 0.016, z1), (x, y1, z0)], 0.016, 4), 0.0075, 8), 'stripe', True)
    # centre firing handle on the pan's front lip
    mb.piece(tb(round_path([(-0.034, -0.124, -0.040), (-0.034, -0.112, 0.020), (0.034, -0.112, 0.020), (0.034, -0.124, -0.040)], 0.018, 4), 0.0070, 8), 'stripe', True)
    mb.piece(bx((-0.050, -0.132, -0.052), (0.050, -0.112, -0.026)), 'dark')
    return mb


def seat_collider():
    """convex, 18 vertices: for the EjectionSeat child's MeshCollider"""
    mb = WMB()
    out = [(-0.100, 0.075), (-0.150, -0.030), (-0.190, -0.122), (-0.600, -0.122), (-0.752, -0.050), (-0.830, 0.590), (-0.842, 0.880), (-0.742, 0.938), (-0.700, 0.924)]
    hw = [0.236, 0.236, 0.236, 0.236, 0.236, 0.236, 0.130, 0.130, 0.130]
    mb.loft([[(-h, y, z) for (y, z), h in zip(out, hw)], [(h, y, z) for (y, z), h in zip(out, hw)]], 'ck_black', cap0='fan', cap1='fan')
    return mb


# ================================================================================================ wheel-well roof, canopy
def cut_well():
    """open the main-well roof over the seat recess and close it again with a tub that hangs 8 mm below the cockpit recess"""
    o = O['well_main']
    Mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(Mw)
    R = RECESS
    x, (ya, yb) = R['x'] + 0.008, (R['y'][0] - 0.008, R['y'][1] + 0.008)

    def roof(f):
        return abs(f.normal.z) > 0.9 and f.calc_center_median().z > -0.080
    for co, no in (((-x, 0, 0), (1, 0, 0)), ((x, 0, 0), (1, 0, 0)), ((0, ya, 0), (0, 1, 0)), ((0, yb, 0), (0, 1, 0))):
        fs = [f for f in bm.faces if roof(f)]
        geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no)
    dele = [f for f in bm.faces if roof(f) and abs(f.calc_center_median().x) < x and ya < f.calc_center_median().y < yb]
    area = sum(f.calc_area() for f in dele)
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    bm.transform(Mw.inverted()); bm.to_mesh(o.data); bm.free(); o.data.update()
    # the well ribs stop at the recess tub (their ends butt 1 mm into its walls)
    rb = O['well_ribs']; Mr = rb.matrix_world
    bm = bmesh.new(); bm.from_mesh(rb.data); bm.transform(Mr)
    zc, xi, y0_, y1_ = R['z'] - 0.011 + 0.001, x - 0.001, ya + 0.001, yb - 0.001
    for co, no in (((-xi, 0, 0), (1, 0, 0)), ((xi, 0, 0), (1, 0, 0)), ((0, y0_, 0), (0, 1, 0)), ((0, y1_, 0), (0, 1, 0)), ((0, 0, zc), (0, 0, 1))):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6, plane_co=co, plane_no=no)
    cut_ = [f for f in bm.faces if abs(f.calc_center_median().x) < xi and y0_ < f.calc_center_median().y < y1_ and f.calc_center_median().z > zc]
    n_ribs = len(cut_)
    bmesh.ops.delete(bm, geom=cut_, context='FACES')
    bm.transform(Mr.inverted()); bm.to_mesh(rb.data); bm.free(); rb.data.update()
    mb = WMB()
    t, z = 0.003, R['z'] - 0.011
    m = 'metal_dark'
    G.box(mb, (-x, ya, z), (x, yb, z + t), m)
    zt = -0.0665
    for lo, hi in (((-x, ya, z + t), (-x + t, yb, zt)), ((x - t, ya, z + t), (x, yb, zt)), ((-x + t, ya, z + t), (x - t, ya + t, zt)), ((-x + t, yb - t, z + t), (x - t, yb, zt))):
        G.box(mb, lo, hi, m)
    f = 0.016                                                                       # flange under the roof sheet, closes the cut edge
    for lo, hi in (((-x - f, ya - f * 0.5, -0.0745), (-x + t, yb + f, -0.0705)), ((x - t, ya - f * 0.5, -0.0745), (x + f, yb + f, -0.0705)),
                   ((-x + t, yb - t, -0.0745), (x - t, yb + f, -0.0705)), ((-x + t, ya - f * 0.5, -0.0745), (x - t, ya + t, -0.0705))):
        G.box(mb, lo, hi, m)
    LOG['well'] = dict(rib_faces_removed=n_ribs, roof_faces_removed=len(dele), roof_area_removed_m2=round(area, 4), tub_bottom_z=round(z, 4), x=round(x, 4), y=[round(ya, 4), round(yb, 4)])
    return mb


def mdc():
    """cord strips inside the hood glass (design 6.3): centre line + one a side, 4 mm wide, each end inside the front / rear bow"""
    h = O['canopy_hood']
    Mw = h.matrix_world
    vs = [Mw @ v.co for v in h.data.vertices]
    gi = [i for i, m in enumerate(h.data.materials) if m.name == 'glass'][0]
    T = BVHTree.FromPolygons(vs, [list(p.vertices) for p in h.data.polygons if p.material_index == gi])
    ya, yb = min(v.y for v in vs), max(v.y for v in vs)
    mb = WMB(); ends = []
    for ang in (-38.0, 0.0, 38.0):
        d = V((math.sin(math.radians(ang)), 0, math.cos(math.radians(ang))))
        pts = []
        for k in range(60):
            y = ya + 0.004 + (yb - ya - 0.008) * k / 59
            hit = T.ray_cast(V((0, y, 0.62)), d, 1.0)
            if hit[0] is not None:
                pts.append(hit[0] - d * 0.0026)
        rings = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            s = t.cross(d).normalized() * 0.0020
            rings.append([tuple(p - s), tuple(p + s), tuple(p + s - d * 0.0014), tuple(p - s - d * 0.0014)])
        mb.loft(rings, 'frame', cap0='ngon', cap1='ngon')
        ends.append([[round(c, 4) for c in pts[0]], [round(c, 4) for c in pts[-1]]])
    LOG['mdc'] = dict(lines=3, ends=ends, hood_y=[round(ya, 4), round(yb, 4)])
    return mb


# ================================================================================================ assembly
def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(F.SMOOTH_DEG))


def obj(name, mb, parent, origin=None, kind='cockpit', info=None, fix=True):
    mats = list(dict.fromkeys(mb.m))
    o = G.make_obj(name, mb, mats, origin=V(origin) if origin is not None else None, parent=O[parent] if isinstance(parent, str) else parent, fix_winding=fix, merge=1e-6)
    smooth(o)
    o['fi44_kind'] = kind; o['fi44_new'] = 1
    if info:
        o['b25_info'] = json.dumps(dict(info, kind=kind))
    return o


def emp(name, loc, parent, kind, info=None):
    e = G.empty(name, V(loc), parent=O[parent] if isinstance(parent, str) else parent, size=0.04, info=dict(info or {}, kind=kind))
    e['fi44_kind'] = kind; e['fi44_new'] = 1
    return e


def build(remove):
    """the R3 cockpit; `remove` = fi44_art.remove. Returns (removed names, contract)"""
    LOG.clear()
    gone = []
    names = [o.name for o in bpy.data.objects if o.name.startswith(('ck_', 'gauge_'))] + ['tac_screen']
    for n in names:
        if O.get(n) is not None:
            gone += remove(n)
    root = O['root']
    tubo = obj('ck_tub', shell(), root)
    pm, bz, sc = panel()
    obj('ck_panel', pm, tubo); obj('ck_bezel', bz, tubo)
    obj('ck_screen', sc, tubo, kind='mfd', info=dict(stock_material='tacScreenDisplay', drive='Cockpit.tacScreenRender = TargetCam.targetScreenRenderer'), fix=False)
    obj('ck_coaming', coaming(), tubo)
    cm, cg = combiner()
    obj('ck_combiner', cm, tubo); obj('ck_combiner_glass', cg, tubo, kind='cockpit_glass')
    obj('ck_consoles', consoles(), tubo); obj('ck_details', details(), tubo)
    emp('ck_stick', STICK, tubo, 'cockpit_stick', dict(drive='Cockpit.Joystick', stock_mesh='fighter1_joystick', stock_material='hotas', range=9))
    th = emp('ck_throttles', THROT, tubo, 'cockpit_throttle', dict(drive='Cockpit.Throttle', stock_mesh='fighter1_throttle', stock_material='hotas', rotation=True, range=6.5))
    obj('ck_throttle_arm', throttle_arm(), th)
    obj('ejection_seat', seat(), root, origin=SEAT_ORG, kind='ejection_seat', info=dict(stock_material='Seats', frame='stock EjectionSeat child (COIN pilot): put the mesh on it at identity'))
    obj('ejection_seat_col', seat_collider(), root, origin=SEAT_ORG, kind='collider')
    obj('well_seat_tub', cut_well(), 'well_main', kind='liner')
    obj('canopy_mdc', mdc(), 'canopy_hood')
    # jettison frames: the stock Canopy sequence detaches ejectionTransform and pushes it along its up axis; it moves the Canopy component's own
    # position, so the component belongs on these empties (LF-40 r7). Hood: canopy_eject > hoodMount > hoodHinge > canopy_hood (outline untouched).

    def centre(o):
        P = [o.matrix_world @ v.co for v in o.data.vertices]
        return V([(min(p[i] for p in P) + max(p[i] for p in P)) / 2 for i in range(3)])
    ce = emp('canopy_eject', centre(O['canopy_hood']), root, 'canopy_eject', dict(note='Canopy component + ejectionTransform for the hood'))
    G.set_parent(O['hoodMount'], ce)
    cr = emp('canopy_rear_eject', centre(O['canopy_rear']), root, 'canopy_eject', dict(note='second Canopy (no hinges): the rear glazing leaves with the hood'))
    G.set_parent(O['canopy_rear'], cr)
    bpy.context.view_layer.update()

    def r(v):
        return [round(c, 4) for c in v]
    con = dict(eye=r(EYE), seat=dict(mesh='ejection_seat', collider='ejection_seat_col', origin=r(SEAT_ORG), stock_material='Seats', slot=M_, headbox_top_z=HEADBOX_TOP, ear_top_z=HEAD_TOP),
               stick=r(STICK), throttle=r(THROT), screen='ck_screen', combiner=['ck_combiner', 'ck_combiner_glass'],
               cockpit=['ck_tub'] + sorted(o.name for o in tubo.children_recursive), glass=['ck_combiner_glass'],
               canopy=dict(eject='canopy_eject', mount='hoodMount', hinge='hoodHinge', hood='canopy_hood', mdc='canopy_mdc', rear_eject='canopy_rear_eject', rear='canopy_rear', fixed='canopy_windscreen'),
               stock=dict(stick='fighter1_joystick', throttle='fighter1_throttle', hotas='hotas', screen='tacScreenDisplay', panel_art='fighter1_cockpit_interior', seat='Seats', hud='Trainer_HUDExtras'),
               new_slots=sorted(NEW_MATS), log=dict(LOG))
    return gone, con
