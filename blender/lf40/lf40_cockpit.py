"""LF-40 R4 glass cockpit (docs/lf40_design.md 4, 15 R4; memory kitbash-stock-parts): our own tub, panel, coaming, consoles and display
bezel in the A6M2-width fuselage, kitbashed in Unity with single stock parts - the stock ejection seat on the stock pilot figure, the FS-12
fighter1_joystick side stick on the right console, the FS-12 fighter1_throttle on the left console, the stock tacScreenDisplay on our
display quad, the stock HUD (COIN_HUDExtras) + HMD. Every period part of the A6M2 cockpit (dials, gauge movers, Type 98 sight, ring
sight, breeches, bucket seat, head pad, stick + base, throttle quadrant, green walls / consoles, coaming) is gone: this module REPLACES
a6m2_cockpit.build_cockpit in memory (build_lf40). No pedals.

Placement (built metres, Blender frame): eye (0, -0.85, 0.74) (R0); the stock stick / throttle pivots at the FS-12 offsets from the eye
(stock prefab, read at R4 run time: stick (+0.398, up -0.542, fwd +0.429), throttle (-0.382, up -1.527, fwd +0.496)) with x pulled in to
the A6M2-width tub (+-0.31, design 4); consoles under them touch wall and floor; the throttle grip moves 0.11 m forward over a slot in the
left console top (Cockpit.Throttle rotation 6.5 deg about a pivot 1.0 m below the grip); the stick boot is fixed, the grip moves.

Pieces (Parts; Unity copies every cockpit_* mesh onto the cockpit layer):
  cockpit_tub        side walls (floor -> sill, 2 mm inside the A6M2 inner skin) + the sill caps, modern dark grey
  cockpit_floor      floor plate over the A6M2 floor box and stringers (stock aircraft_structure in Unity)
  cockpit_panel      main panel (face y -0.300, x +-0.297, z 0.24 -> 0.62) with a 0.27 x 0.20 m display opening, 3 mm pocket, back plate
  cockpit_bezel      2 mm lip round the display (ck_black)
  cockpit_screen_c   the display quad (material 'screen', UV 0-1; Unity: stock tacScreenDisplay, Cockpit.tacScreenRender = TargetCam.targetScreenRenderer)
  cockpit_coaming    anti-glare coaming over the panel, from the panel lip (z 0.65) to the deck inner skin at the cockpit opening's front edge
  cockpit_combiner   HUD combiner: a base on the coaming, two posts and a faint pane (centreline)
  cockpit_consoles   left / right consoles (floor -> z 0.20, |x| 0.275 -> wall), a throttle slot (left), the fixed stick boot (right)
  cockpit_stick      EMPTY: Cockpit.Joystick transform (Unity puts the stock fighter1_joystick mesh on it; range 9)
  cockpit_throttle   EMPTY: Cockpit.Throttle transform (stock fighter1_throttle; rotation, range 6.5)
"""
import math
from mathutils import Vector as V
import a6m2_spec as S
import lf40_spec as L
import lf40_gates as GT
from b25h_geom import MeshBuf, box, oriented_quad, fan_cap, planar_uv, annulus
from b25h_parts import Part

K = S.K
LOG = {}
# stock FS-12 offsets from the helmetCamPoint (Unity x, up, fwd), read R4 from Fighter1.prefab (study r4 stock_cockpits.json)
STICK_FS12 = (0.3982, -0.5424, 0.4290)
THROTTLE_FS12 = (-0.382, -1.5265, 0.4959)
STICK_X, THROTTLE_X = 0.335, -0.310         # design 4: right / left console x ~ +-0.31 (the FS-12 tub is wider); the stick 25 mm further out so
                                            # its 90 mm stock base and the 110 mm well under it stay outboard of the stock seat (+-0.269)
STICK_FWD, THROTTLE_FWD = 0.390, 0.400      # pivot ahead of the eye (FS-12 0.429 / 0.496): moved aft so the grip clears the panel face at
                                            # full forward stick (+9 deg) and full throttle (+6.5 deg about a pivot 1.03 m below the grip)
CONSOLE_TOP = 0.195                         # left console: just under the throttle grip foot
CONSOLE_TOP_R = 0.165                       # right console 30 mm lower: the stock figure's right forearm rests at z 0.18-0.20 there (visible clip at 0.195)
CONSOLE_IN = 0.275                          # inboard face |x| (the stock seat is +-0.269 wide)
CONSOLE_Y = (-0.300, -0.820)
STICK_WELL = 0.055                          # half size of the square well under the stick base (base radius 45 mm, +-9 deg tilt)
BOOT = (0.058, 0.070, 0.007)                # rubber boot ring round the well: inner / outer radius, height (7 mm: the stock figure's right hand rests 11 mm over the console)
SLOT_W, SLOT_Y = 0.026, (0.0695, -0.1015)   # throttle slot width; front / aft end from the throttle pivot y (0.11 m travel + margins)
THROTTLE_ARM_X, THROTTLE_ARM_Y = -0.032, -0.0735   # our lever arm under the stock grip's foot (grip mesh foot x -0.034..-0.030, y -0.089..-0.058)
PANEL_Y, PANEL_T = -0.300, 0.030
PANEL_HALF, PANEL_Z = 0.297, (0.240, 0.620)
DISPLAY = dict(recess=0.003, lip=0.004, lip_w=0.008) if L.R4B else dict(recess=0.003, lip=0.002, lip_w=0.012)
# R4B (visual review of 5c6a53b: "a flat dark slab with four plain cyan quads ... 14 identical cube buttons"): stock FS-12 panel art on our
# own plates. Material 'ck_art' = the stock fighter1_cockpit_interior material in Unity (referenced, never copied: LF40Build R4bStockArt), its
# UV0 = these pixel rectangles of the stock base map (2048 x 1024, measured on the user's export: study/lf40/r4b/f1_*.png). rot 90: the
# stock art's lettering runs down the texture (a side-console panel); the plate's right edge then maps to the texture's -y.
ART_PX = (2048.0, 1024.0)
# R4C (visual review of 27752a9): a SIGNED rotation per region, set from the atlas (study/lf40/r4c/atlas/*_ccw_cw.png): 90 = shown turned a
# quarter clockwise (the atlas lettering's tops face image -x: antiskid, gear), -90 = a quarter counter-clockwise (tops face image +x:
# toggles, placard), 0 = upright in the atlas (master, fuel). Attempt 2 had toggles 90 (upside down), fuel 90 / placard 0 / gear 0 (sideways).
# The model check proves each plate against lf40_gates.ART_UP_PX (measured separately), not against these numbers.
ART = {'antiskid': ((730, 524, 897, 676), 90), 'toggles': ((902, 526, 1072, 676), -90), 'gear': ((1080, 524, 1265, 669), 90),
       'master': ((1462, 345, 1527, 483), 0), 'fuel': ((1584, 807, 1720, 1000), 0), 'placard': ((1272, 578, 1338, 678), -90)}
# (art, centre x, centre z, width, height) on the panel face; (art, side, y fwd end, y aft end) on the console tops. R4C: the art's own aspect
# after the turn - the portrait fuel panel moves to the narrow slot right of the top display (attempt 2: the portrait placard), the landscape
# placard to the lower right; the gear plate turns portrait (lever vertical, GEAR under it, as in the FS-12)
PANEL_ART = [('antiskid', -0.175, 0.560, 0.100, 0.110), ('toggles', 0.175, 0.560, 0.100, 0.112),
             ('gear', -0.215, 0.276, 0.053, 0.068), ('placard', 0.215, 0.276, 0.083, 0.055),
             ('master', -0.0865, 0.556, 0.046, 0.098), ('fuel', 0.0865, 0.556, 0.046, 0.065)]   # beside the attitude display
CONSOLE_ART = [('master', -1, -0.318, -0.418, 0.400), ('fuel', -1, -0.558, -0.606, 0.362), ('placard', 1, -0.318, -0.356, 0.335)]   # |x| centre:
# the left plates clear the throttle slot (x -0.355..-0.329, y -0.381..-0.552), the right one ends ahead of the stick boot (y -0.39)
GLARE_ROLL = dict(r=0.011, y=-0.309, dz=-0.003, n=12)   # padded roll along the coaming lip (stock FS-12 / KR-67 panel-top frame)
COAMING_LIP_Z = 0.650
FLOOR_Y = (-0.262, -1.400)
TUB_Y = (-0.290, -1.372)     # R4B: the tub walls end behind the windscreen arch foot and ahead of the hood-aft / rear-front bow gap (their
                             # end corners showed through both open slots: the exterior escape rays, foot-wedge gate)


def _AP():
    import a6m2_parts as AP
    return AP


def eye():
    return V(L.EYE_R4)


def stock_pos(off, x_override=None, fwd=None, z=None):
    e = eye()
    x = off[0] if x_override is None else x_override
    return V((x, e.y + (off[2] if fwd is None else fwd), e.z + off[1] if z is None else z))


def stick_pos():
    return stock_pos(STICK_FS12, STICK_X, STICK_FWD, CONSOLE_TOP_R)          # the stock base sits in the console well, its pivot at the console top


def wall_x(y, z):
    """inner face of our tub wall: 2 mm inside the A6M2 cockpit inner wall (a6m2_cockpit.wall_half: 30 mm inside the skin ring)."""
    return _AP().body_ring_x(y, z) - 0.032


def foot_x(y):
    """outer x of the exterior glazing foot at y (R4B foot-wedge fix): aft of the windscreen arch the canopy section foot, ahead of it the
    straight quarter-pane foot line from the arch foot C to the front-pane bottom corner A (half width CAN_WS_HALF_BOT at ws_front)."""
    import lf40_canopy as LC
    ya, yf = L.CAN_Y['arch'], L.CAN_Y['ws_front']
    if y <= ya:
        return LC.section_half(y, 'ext', 8)[0].x
    xc = LC.section_half(ya, 'ext', 8)[0].x
    f = min(max((y - ya) / (yf - ya), 0.0), 1.0)
    return xc + (L.CAN_WS_HALF_BOT - xc) * f


def under_skin_outside(p, margin=0.004, inset=0.008):
    """R4B: a cockpit point outboard of the glazing foot (less `inset`) is pulled down to `margin` under the fuselage skin, so nothing of the
    cockpit stands out beside the canopy (the dark wedges at the windscreen foot in the attempt-1 head-on view were the coaming and the
    tub sill caps)."""
    if not L.R4B:
        return p
    ax = abs(p.x)
    if ax < foot_x(p.y) - inset:
        return p
    zs = _AP().body_z_at(ax, p.y) - margin
    return V((p.x, p.y, min(p.z, zs)))


def sill_z(y):
    """top of the tub wall: 8 mm under the fuselage opening edge (cockpit_open: |x| < xs - 0.025 at the deck)."""
    AP = _AP()
    xs = S.lin(S.CANOPY, y / K, 1) * K - 0.025
    return AP.body_z_at(xs, y) - 0.008


def slab(mb, pts_a, pts_b, mat):
    """closed solid between two equal closed loops (a = front, b = back), quads round the side, fan caps at both ends."""
    n = len(pts_a)
    ca, cb = sum(pts_a, V()) / n, sum(pts_b, V()) / n
    for i in range(n):
        j = (i + 1) % n
        q = [pts_a[i], pts_a[j], pts_b[j], pts_b[i]]
        c = sum(q, V()) / 4
        oriented_quad(mb, q, mat, c - (ca + cb) / 2)
    fan_cap(mb, pts_a, ca, mat, ca - cb)
    fan_cap(mb, pts_b, cb, mat, cb - ca)


def plate_y(mb, x0, x1, z0, z1, y_face, t, mat):
    """axis-aligned plate: face at y_face (toward -y), thickness t forward (+y)."""
    a = [V((x0, y_face, z0)), V((x1, y_face, z0)), V((x1, y_face, z1)), V((x0, y_face, z1))]
    b = [p + V((0, t, 0)) for p in a]
    slab(mb, a, b, mat)


def ribbon_solid(mb, it, ot, ib, ob, mat, sgn):
    """closed solid between two polylines along y (inner / outer edge, top and bottom): top, bottom, inner and outer strips + end quads."""
    n = len(it)
    for i in range(n - 1):
        oriented_quad(mb, [it[i], it[i + 1], ot[i + 1], ot[i]], mat, V((0, 0, 1)))
        oriented_quad(mb, [ib[i], ib[i + 1], ob[i + 1], ob[i]], mat, V((0, 0, -1)))
        oriented_quad(mb, [it[i], it[i + 1], ib[i + 1], ib[i]], mat, V((-sgn, 0, 0)))
        oriented_quad(mb, [ot[i], ot[i + 1], ob[i + 1], ob[i]], mat, V((sgn, 0, 0)))
    for i, tw in ((0, 1), (n - 1, -1)):
        oriented_quad(mb, [it[i], ot[i], ob[i], ib[i]], mat, V((0, tw, 0)))


def tub():
    """side walls from the floor to under the sill, both sides, and a cap strip over the wall top meeting the fuselage opening."""
    AP = _AP()
    zf = AP.cockpit_floor_z()
    mb = MeshBuf()
    y0_, y1_ = TUB_Y if L.R4B else FLOOR_Y
    ys = [y0_ + (y1_ - y0_) * k / 46 for k in range(47)]
    nz = 10
    for sgn in (1, -1):
        inner, outer = [], []
        for y in ys:
            zt = sill_z(y)
            col_i, col_o = [], []
            for k in range(nz + 1):
                z = zf + (zt - zf) * k / nz
                xi = wall_x(y, z)
                col_i.append(V((sgn * xi, y, z)))
                col_o.append(V((sgn * (xi + 0.006), y, z)))
            inner.append(col_i); outer.append(col_o)
        for i in range(len(ys) - 1):
            for k in range(nz):
                for grid, toward in ((inner, V((-sgn, 0, 0))), (outer, V((sgn, 0, 0)))):
                    q = [grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]]
                    oriented_quad(mb, q, 'ck_grey', toward, smooth=True)
            for k in (0, nz):                               # bottom and top edges closed
                q = [inner[i][k], inner[i + 1][k], outer[i + 1][k], outer[i][k]]
                oriented_quad(mb, q, 'ck_grey', V((0, 0, 1 if k else -1)))
        for i in (0, len(ys) - 1):                          # end edges
            for k in range(nz):
                q = [inner[i][k], inner[i][k + 1], outer[i][k + 1], outer[i][k]]
                oriented_quad(mb, q, 'ck_grey', V((0, 1 if i == 0 else -1, 0)))
    # sill caps: from the wall top out to the canopy base half width xs (the glass foot / the cockpit-view sill panel), over the cut edge
    # of the fuselage opening; one closed ribbon per side, 0.5 mm above the wall top (no overlap with the wall shell)
    for sgn in (1, -1):
        it, ot = [], []
        for y in ys:
            zt = sill_z(y)
            xi = wall_x(y, zt)
            xs = S.lin(S.CANOPY, y / K, 1) * K + 0.004
            if L.R4B:
                xs = min(xs, foot_x(y) - 0.004)            # never outboard of the glazing foot (attempt 1: 4 mm outside it ahead of the arch)
            zo = _AP().body_z_at(xs - 0.004, y) + 0.003
            it.append(V((sgn * (xi + 0.001), y, zt + 0.0045))); ot.append(V((sgn * xs, y, max(zo, zt + 0.0045))))
        ib = [p - V((0, 0, 0.004)) for p in it]; ob = [p - V((0, 0, 0.004)) for p in ot]
        ribbon_solid(mb, it, ot, ib, ob, 'ck_grey', sgn)
    LOG['tub'] = dict(floor_z=round(zf, 4), sill_z_at_eye=round(sill_z(eye().y), 4), wall_x_at_eye_z0=round(wall_x(eye().y, 0.0), 4))
    return mb


def floor_plate():
    AP = _AP()
    zf = AP.cockpit_floor_z() + 0.026                       # over the A6M2 floor box (top zf + 0.006) and its stringers (+0.024)
    mb = MeshBuf()
    y0, y1 = FLOOR_Y
    xw = min(wall_x(y, zf + 0.003) for y in (y0, (y0 + y1) / 2, y1)) - 0.001
    box(mb, (0.0, (y0 + y1) / 2, zf + 0.003), (2 * xw, abs(y1 - y0), 0.006), 'ck_console')   # dark floor (the A6M2 r8o rule keeps aircraft_structure to thin members)
    LOG['floor_plate_z'] = round(zf + 0.006, 4)
    return mb


# displays on the panel: the stock tacScreenDisplay render texture (1024 x 512) holds the map in u 0-0.79 and three stock pages rotated
# +90 deg in u 0.79-1 (LF40Build.TacScreenMesh / the GA-25X 1.1.1 RT dump): prop / fuel (v 0.718-0.979), engines (v 0.390-0.697),
# attitude (v 0.025-0.341). Every display is LIVE stock UI on ONE renderer (Cockpit.tacScreenRender = TargetCam.targetScreenRenderer; the
# map turns into the target camera on a lock), no plugin: centre = map, left wing = prop / fuel, right wing = engines, top centre (under
# the HUD) = attitude (design 4 layout; the power / capacitor page of the design is not a stock page: the fuel page stands in).
RT_MAP = (0.001, 0.791, 0.0, 1.0)
RT_PAGES = {'fuel': (0.802, 0.983, 0.718, 0.979), 'engines': (0.801, 0.985, 0.390, 0.697), 'attitude': (0.789, 0.983, 0.025, 0.341)}


def page_aspect(r):
    """width / height of a rotated page on screen (screen right = +v, screen up = -u; RT 1024 x 512)."""
    return ((r[3] - r[2]) * 512.0) / ((r[1] - r[0]) * 1024.0)


def displays():
    w_c = 0.272
    h_c = w_c / (0.79 * 1024 / 512)                     # the map's own aspect (no stretch)
    out = [dict(name='map', x=0.0, z=0.405, w=w_c, h=h_c, ow=w_c, oh=h_c, rt=RT_MAP, rot=False)]
    side_w = 0.150 * max(page_aspect(RT_PAGES['fuel']), page_aspect(RT_PAGES['engines']))      # one opening size both sides (symmetric panel)
    for nm, x, z, h, ow in (('fuel', -0.215, 0.410, 0.150, side_w), ('engines', 0.215, 0.410, 0.150, side_w), ('attitude', 0.0, 0.555, 0.098, None)):
        r = RT_PAGES[nm]
        w = h * page_aspect(r)
        out.append(dict(name=nm, x=x, z=z, w=w, h=h, ow=ow or w, oh=h, rt=r, rot=True))
    return out


def _grid_plates(mb, x_edges, z_edges, holes, y, t, mat):
    """the panel face as grid cells between all hole edges, skipping the cells inside a hole (holes = (x0, x1, z0, z1))."""
    xs = sorted(set(round(v, 6) for v in x_edges)); zs = sorted(set(round(v, 6) for v in z_edges))
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (zs[j] + zs[j + 1])
            if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes):
                continue
            plate_y(mb, xs[i], xs[i + 1], zs[j], zs[j + 1], y, t, mat)


def slab_with_holes(mb, x_edges, z_edges, holes, y, t, mat):
    """one closed solid: a y-facing plate (face y, thickness t forward) over the grid of all edges, with rectangular through-holes: front
    and back cells skip the holes, the outer rim and every hole get side walls (shared grid vertices: a manifold shell)."""
    xs = sorted(set(round(v, 6) for v in x_edges)); zs = sorted(set(round(v, 6) for v in z_edges))

    def solid(i, j):
        if i < 0 or j < 0 or i >= len(xs) - 1 or j >= len(zs) - 1:
            return False
        cx, cz = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (zs[j] + zs[j + 1])
        return not any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes)
    P = {}

    def vtx(i, j, back):
        k = (i, j, back)
        if k not in P:
            P[k] = mb.v(V((xs[i], y + (t if back else 0.0), zs[j])))
        return P[k]
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if not solid(i, j):
                continue
            mb.face([*reversed([vtx(i, j, 0), vtx(i, j + 1, 0), vtx(i + 1, j + 1, 0), vtx(i + 1, j, 0)])], mat, None, False)      # front, facing -y
            mb.face([*reversed([vtx(i, j, 1), vtx(i + 1, j, 1), vtx(i + 1, j + 1, 1), vtx(i, j + 1, 1)])], mat, None, False)      # back, facing +y
            if not solid(i - 1, j):
                mb.face([*reversed([vtx(i, j, 0), vtx(i, j, 1), vtx(i, j + 1, 1), vtx(i, j + 1, 0)])], mat, None, False)          # -x wall
            if not solid(i + 1, j):
                mb.face([*reversed([vtx(i + 1, j, 0), vtx(i + 1, j + 1, 0), vtx(i + 1, j + 1, 1), vtx(i + 1, j, 1)])], mat, None, False)
            if not solid(i, j - 1):
                mb.face([*reversed([vtx(i, j, 0), vtx(i + 1, j, 0), vtx(i + 1, j, 1), vtx(i, j, 1)])], mat, None, False)          # -z wall
            if not solid(i, j + 1):
                mb.face([*reversed([vtx(i, j + 1, 0), vtx(i, j + 1, 1), vtx(i + 1, j + 1, 1), vtx(i + 1, j + 1, 0)])], mat, None, False)


def panel():
    """main panel (face y PANEL_Y, x +-PANEL_HALF) with four display openings, a 3 mm pocket and a black back plate behind each, the
    panel wings out to the tub walls and a lower kick panel down to the floor (closes the tub front: no view of the A6M2 bulkhead);
    the display quads (one object, stock RT regions) and their bezels separately."""
    AP = _AP()
    mb = MeshBuf()
    D = DISPLAY
    y = PANEL_Y
    z0, z1 = PANEL_Z
    ds = displays()
    holes = [(d['x'] - d['ow'] / 2, d['x'] + d['ow'] / 2, d['z'] - d['oh'] / 2, d['z'] + d['oh'] / 2) for d in ds]
    xe = [-PANEL_HALF, PANEL_HALF] + [h[0] for h in holes] + [h[1] for h in holes]
    ze = [z0, z1] + [h[2] for h in holes] + [h[3] for h in holes]
    slab_with_holes(mb, xe, ze, holes, y, PANEL_T, 'ck_panel')
    for h in holes:
        plate_y(mb, h[0] - 0.002, h[1] + 0.002, h[2] - 0.002, h[3] + 0.002, y + D['recess'] + 0.001, PANEL_T - D['recess'] - 0.001, 'ck_black')
    # wings: from 0.5 mm outboard of the panel's side face out to 3 mm inside the tub wall, ONE closed slab per side (outline = the panel
    # edge + the wall curve; separate rows welded into T-junctions read as inverted area in the A6M2 orientation row)
    zf = AP.cockpit_floor_z()
    for sgn in (1, -1):
        rows = 12
        outer = [V((sgn * (wall_x(y, z0 + (z1 - z0) * k / rows) + 0.003), y, z0 + (z1 - z0) * k / rows)) for k in range(rows + 1)]
        loop = [V((sgn * (PANEL_HALF + 0.0005), y, z0))] + outer + [V((sgn * (PANEL_HALF + 0.0005), y, z1))]
        if sgn < 0:
            loop = list(reversed(loop))
        slab(mb, loop, [p + V((0, PANEL_T, 0)) for p in loop], 'ck_panel')
    # lower kick panel: floor plate top -> panel bottom, wall to wall (the stock figure's legs pass under the panel: hidden in the cockpit
    # view, Pilot.TogglePilotVisibility(false) from CameraCockpitState.cs:66)
    zk0 = zf + 0.029                                         # 3 mm into the floor plate (no coplanar face)
    rows = 8
    yk = y + 0.032
    left = [V((-(wall_x(yk, zk0 + (z0 - zk0) * k / rows) + 0.003), yk, zk0 + (z0 - zk0) * k / rows)) for k in range(rows + 1)]
    loop = [V((-p.x, p.y, p.z)) for p in left] + list(reversed(left))            # right wall bottom -> top, then left wall top -> bottom
    slab(mb, loop, [p + V((0, 0.010, 0)) for p in loop], 'ck_console')
    bz = MeshBuf()                                           # bezel lips: frames 2 mm proud of the panel face round every opening
    w = D['lip_w']
    for h in holes:
        dx0, dx1, dz0, dz1 = h
        dx0, dx1, dz0, dz1 = dx0 + 0.001, dx1 - 0.001, dz0 + 0.001, dz1 - 0.001      # the lip overhangs the opening by 1 mm (no face flush with its wall)
        for (a0, a1, b0, b1) in ((dx0 - w, dx1 + w, dz0 - w, dz0), (dx0 - w, dx1 + w, dz1, dz1 + w), (dx0 - w, dx0, dz0, dz1), (dx1, dx1 + w, dz0, dz1)):
            plate_y(bz, a0, a1, b0, b1, y - D['lip'], D['lip'] + 0.002, 'ck_black')
    sc = MeshBuf()                                           # the displays: quads facing the pilot, UVs = the stock RT regions
    ys = y + D['recess']
    for d in ds:
        dx0, dx1, dz0, dz1 = d['x'] - d['w'] / 2, d['x'] + d['w'] / 2, d['z'] - d['h'] / 2, d['z'] + d['h'] / 2
        q = [V((dx0, ys, dz0)), V((dx1, ys, dz0)), V((dx1, ys, dz1)), V((dx0, ys, dz1))]
        u0, u1, v0, v1 = d['rt']
        if d['rot']:       # screen right -> +v, screen up -> -u: corners (x0,z0),(x1,z0),(x1,z1),(x0,z1) -> (u1,v0),(u1,v1),(u0,v1),(u0,v0)
            uv = [(u1, v0), (u1, v1), (u0, v1), (u0, v0)]
        else:
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        # R7b: wound x then z = normal -y, towards the pilot (R4-R6 had z then x = +y, away from him: Unity culled the displays, black in game)
        sc.face([sc.v(p) for p in q], 'screen', list(uv), False)
    LOG['displays'] = [dict(name=d['name'], centre=[d['x'], round(ys, 4), d['z']], w=round(d['w'], 4), h=round(d['h'], 4), rt=list(d['rt'])) for d in ds]
    LOG['display_recess_mm'], LOG['display_lip_mm'] = D['recess'] * 1000, D['lip'] * 1000
    return mb, bz, sc


def coaming():
    """anti-glare coaming: from the panel top lip (z COAMING_LIP_Z, y PANEL_Y) forward and up to the deck inner skin at the cockpit
    opening's front edge (y -0.2514), across the tub; closed shell 8 mm thick (dark matt)."""
    AP = _AP()
    mb = MeshBuf()
    y_lip, y_f = PANEL_Y - 0.004, -0.25 * K + 0.004
    nx = 24
    top, bot = [], []
    for k in range(nx + 1):
        x = -(PANEL_HALF + 0.003) + 2 * (PANEL_HALF + 0.003) * k / nx
        zd = AP.body_z_at(abs(x), y_f) - 0.004
        zl = COAMING_LIP_Z - 0.04 * (abs(x) / PANEL_HALF) ** 2
        row_t = [V((x, y_lip, zl)), V((x, y_f, max(zd, zl)))]
        if L.R4B:
            row_t = [under_skin_outside(q, 0.012, inset=0.030) for q in row_t]   # 12 mm: the 8 mm shell's underside stays under the skin too
        top.append(row_t)
        bot.append([p - V((0, 0, 0.008)) for p in row_t])
    for k in range(nx):
        for grid, toward in ((top, V((0, 0, 1))), (bot, V((0, 0, -1)))):
            q = [grid[k][0], grid[k + 1][0], grid[k + 1][1], grid[k][1]]
            oriented_quad(mb, q, 'ck_console', toward, smooth=True)
        for j, toward in ((0, V((0, -1, 0))), (1, V((0, 1, 0)))):
            q = [top[k][j], top[k + 1][j], bot[k + 1][j], bot[k][j]]
            oriented_quad(mb, q, 'ck_console', toward)
    for k, toward in ((0, V((-1, 0, 0))), (nx, V((1, 0, 0)))):
        q = [top[k][0], top[k][1], bot[k][1], bot[k][0]]
        oriented_quad(mb, q, 'ck_console', toward)
    # the lip face down to the panel top (closes the gap between the coaming and the panel)
    q = [V((-PANEL_HALF, y_lip, PANEL_Z[1] - 0.004)), V((PANEL_HALF, y_lip, PANEL_Z[1] - 0.004)), V((PANEL_HALF, y_lip + 0.008, COAMING_LIP_Z - 0.04 - 0.008)),
         V((-PANEL_HALF, y_lip + 0.008, COAMING_LIP_Z - 0.04 - 0.008))]
    xl = min(PANEL_HALF + 0.003, foot_x(y_lip) - 0.045) if L.R4B else PANEL_HALF + 0.003     # R4B: its ends stood beside the glazing
    plate_y(mb, -xl, xl, PANEL_Z[1] - 0.004, COAMING_LIP_Z - 0.006, y_lip, 0.008, 'ck_console')
    # anti-glare deck cover: from the coaming front forward to the windscreen foot, between the windscreen's straight sill lines (A6M2
    # front-pane foot half width 0.105 at y +0.20 -> the canopy foot at the arch), 1-4 mm over the deck skin (the eye saw the livery deck
    # under the windscreen over the lowered coaming: the A6M2 tub-ray row)
    import a6m2_canopy as AC
    y_a, y_w = -0.264 * K, 0.200 * K
    xa_, xw_ = S.lin(S.CANOPY, y_a / K, 1) * K, 0.105 * K
    ny, nx2 = 16, 16
    grid_t, grid_b = [], []
    for i in range(ny + 1):
        yy = y_f + (y_w - 0.004 - y_f) * i / ny
        t_ = (yy - y_a) / (y_w - y_a)
        xe = (xa_ + (xw_ - xa_) * max(0.0, min(1.0, t_))) - 0.014
        if yy < y_a:
            xe = xa_ - 0.014
        rt, rb = [], []
        for k in range(nx2 + 1):
            x = -xe + 2 * xe * k / nx2
            zs = AP.body_z_at(abs(x), yy)
            rt.append(V((x, yy, zs + 0.004))); rb.append(V((x, yy, zs + 0.001)))
        grid_t.append(rt); grid_b.append(rb)
    for i in range(ny):
        for k in range(nx2):
            oriented_quad(mb, [grid_t[i][k], grid_t[i][k + 1], grid_t[i + 1][k + 1], grid_t[i + 1][k]], 'ck_console', V((0, 0, 1)), smooth=True)
            oriented_quad(mb, [grid_b[i][k], grid_b[i][k + 1], grid_b[i + 1][k + 1], grid_b[i + 1][k]], 'ck_console', V((0, 0, -1)), smooth=True)
        for k, tw in ((0, -1), (nx2, 1)):
            oriented_quad(mb, [grid_t[i][k], grid_t[i + 1][k], grid_b[i + 1][k], grid_b[i][k]], 'ck_console', V((tw, 0, 0)))
    for i, tw in ((0, -1), (ny, 1)):
        for k in range(nx2):
            oriented_quad(mb, [grid_t[i][k], grid_t[i][k + 1], grid_b[i][k + 1], grid_b[i][k]], 'ck_console', V((0, tw, 0)))
    if L.R4B:
        glare_roll(mb)
    return mb


def glare_roll(mb):
    """R4B: a padded roll along the coaming lip over the panel top, its ends faired into the walls (the stock FS-12 / KR-67 panels carry a
    tubular frame there; attempt 1's coaming ended in a flat edge)."""
    g = GLARE_ROLL
    xe = min(PANEL_HALF - 0.001, foot_x(g['y']) - 0.030 - g['r'])       # its ends stay inside the glazing (foot-wedge gate)
    xs = [-xe + 2 * xe * k / 30 for k in range(31)]
    rings = []
    for x in xs:
        zc = COAMING_LIP_Z - 0.04 * (abs(x) / PANEL_HALF) ** 2 + g['dz']
        rings.append([V((x, g['y'] + g['r'] * math.cos(2 * math.pi * q / g['n']), zc + g['r'] * math.sin(2 * math.pi * q / g['n']))) for q in range(g['n'])])
    idx = [[mb.v(p) for p in r] for r in rings]
    for a in range(len(rings) - 1):
        ca = sum(rings[a], V()) / g['n']
        for q in range(g['n']):
            q1 = (q + 1) % g['n']
            quad = [rings[a][q], rings[a + 1][q], rings[a + 1][q1], rings[a][q1]]
            c = sum(quad, V()) / 4
            oriented_quad(mb, quad, 'ck_console', c - V((c.x, ca.y, ca.z)), smooth=True)
    for r, tw in ((rings[0], V((-1, 0, 0))), (rings[-1], V((1, 0, 0)))):
        fan_cap(mb, r, sum(r, V()) / g['n'], 'ck_console', tw)
    LOG['glare_roll'] = dict(r=g['r'], y=g['y'], x=[round(xs[0], 4), round(xs[-1], 4)])


def art_uv(name):
    """UVs (bottom-left, bottom-right, top-right, top-left of the plate) of a stock-art rectangle (ART: pixel box + signed rotation 0 / 90 /
    -90 / 180, lf40_gates.art_corners_px)."""
    box_, rot = ART[name]
    W, H = ART_PX
    return [(a / W, 1.0 - b / H) for a, b in GT.art_corners_px(box_, rot)]


def art_aspect(name):
    """width / height of a stock-art rectangle as the plate shows it."""
    (x0, y0, x1, y1), rot = ART[name]
    return (x1 - x0) / (y1 - y0) if rot in (0, 180) else (y1 - y0) / (x1 - x0)


def art_plate(mb, name, centre, right, up, w, h, out=0.003, back=0.0015):
    """a stock-art plate: front face (normal right x up) `out` proud of centre with the stock art UVs, `back` into the surface it sits on;
    the edges and back in ck_black."""
    right, up = V(right).normalized(), V(up).normalized()
    n = right.cross(up)
    c = V(centre)
    corners = [c - right * (w / 2) - up * (h / 2), c + right * (w / 2) - up * (h / 2), c + right * (w / 2) + up * (h / 2), c - right * (w / 2) + up * (h / 2)]
    fr = [p + n * out for p in corners]
    bk = [p - n * back for p in corners]
    oriented_quad(mb, fr, 'ck_art', n, uv=art_uv(name))
    oriented_quad(mb, bk, 'ck_black', -n)
    for k in range(4):
        a, b = k, (k + 1) % 4
        q = [fr[a], fr[b], bk[b], bk[a]]
        mid = sum(q, V()) / 4
        oriented_quad(mb, q, 'ck_black', mid - c)
    return dict(name=name, centre=[round(v, 4) for v in c], w=round(w, 4), h=round(h, 4), normal=[round(v, 3) for v in n])


def stock_art():
    """R4B: the stock FS-12 panel-art plates on the panel face and the console tops (cockpit_details)."""
    mb = MeshBuf()
    rec = []
    for nm, x, z, w, h in PANEL_ART:
        rec.append(art_plate(mb, nm, (x, PANEL_Y, z), (1, 0, 0), (0, 0, 1), w, h))
    for nm, sgn, ya, yb, xc in CONSOLE_ART:
        top = CONSOLE_TOP_R if sgn > 0 else CONSOLE_TOP
        xi = CONSOLE_IN + 0.010
        xo = min(wall_x(ya, top), wall_x(yb, top)) - 0.008
        h = abs(ya - yb)
        w = min(h * art_aspect(nm), xo - xi)                  # the art's own aspect (build t5 stretched it 2.3 x across the console)
        rec.append(art_plate(mb, nm, (sgn * xc, 0.5 * (ya + yb), top), (1, 0, 0), (0, 1, 0), w, h, out=0.0025, back=0.0015))
    LOG['stock_art'] = rec
    return mb


def combiner():
    """HUD combiner on the coaming (design 4): a base block, two posts and a faint pane leaning back 30 deg, on the centreline."""
    mb = MeshBuf()
    gl = MeshBuf()
    yb = PANEL_Y + 0.010
    zb = COAMING_LIP_Z
    box(mb, (0.0, yb + 0.02, zb + 0.012), (0.12, 0.05, 0.024), 'ck_black')
    lean = math.radians(30)
    up = V((0, -math.sin(lean), math.cos(lean)))
    h = 0.095
    for sx in (() if L.R4B else (-0.052, 0.052)):            # R4B: no posts (they stood in the middle of the forward view; stock HUDs have none)
        a = V((sx, yb + 0.02, zb + 0.020))
        b = a + up * h
        n_ = 6
        ring_a = [a + V((0.006 * math.cos(2 * math.pi * k / n_), 0.006 * math.sin(2 * math.pi * k / n_), 0)) for k in range(n_)]
        ring_b = [b + V((0.006 * math.cos(2 * math.pi * k / n_), 0.006 * math.sin(2 * math.pi * k / n_), 0)) for k in range(n_)]
        slab(mb, ring_a, ring_b, 'ck_black')
    c0 = V((0.0, yb + 0.02, zb + 0.020)) + up * 0.020
    c1 = c0 + up * (h - 0.012)
    pane = [c0 + V((-0.046, 0, 0)), c0 + V((0.046, 0, 0)), c1 + V((0.046, 0, 0)), c1 + V((-0.046, 0, 0))]
    for sgn in (1, -1):
        gl.poly(pane if sgn > 0 else [pane[0], pane[3], pane[2], pane[1]], 'sightglass', None, False)
    LOG['combiner'] = dict(base=[0.0, round(yb + 0.02, 4), round(zb, 4)], top_z=round((c1).z, 4), lean_deg=30)
    return mb, gl


def _console_shell(mb, sgn, zf, y0, y1, holes, top):
    """one console: inboard face at |x| CONSOLE_IN, outboard face 5 mm INTO the tub wall at every corner (follows the wall: no corner
    pokes through the fuselage skin), floor -> top; the top face is a grid of cells around the rectangular holes (x0, x1, y0, y1)."""
    xi = CONSOLE_IN

    def xo(y, z):
        return wall_x(y, z) + 0.005
    # sides (inboard, outboard), front, back, bottom as quads; top as cells
    ib = [V((sgn * xi, y0, zf)), V((sgn * xi, y1, zf)), V((sgn * xi, y1, top)), V((sgn * xi, y0, top))]
    ob = [V((sgn * xo(y0, zf), y0, zf)), V((sgn * xo(y1, zf), y1, zf)), V((sgn * xo(y1, top), y1, top)), V((sgn * xo(y0, top), y0, top))]
    oriented_quad(mb, ib, 'ck_console', V((-sgn, 0, 0)))
    oriented_quad(mb, ob, 'ck_console', V((sgn, 0, 0)))
    oriented_quad(mb, [ib[0], ob[0], ob[3], ib[3]], 'ck_console', V((0, 1, 0)))
    oriented_quad(mb, [ib[1], ob[1], ob[2], ib[2]], 'ck_console', V((0, -1, 0)))
    oriented_quad(mb, [ib[0], ib[1], ob[1], ob[0]], 'ck_console', V((0, 0, -1)))
    # top: cells between the hole edges (x across, y along), each cell clipped to the outboard edge at its y
    xs = sorted(set([xi, xi + 0.40] + [abs(h[0]) for h in holes] + [abs(h[1]) for h in holes]))
    ys = sorted(set([y0, y1] + [h[2] for h in holes] + [h[3] for h in holes]), reverse=True)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = 0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1])
            if any(min(abs(h[0]), abs(h[1])) < cx < max(abs(h[0]), abs(h[1])) and h[3] < cy < h[2] for h in holes):
                continue
            xa, xb = xs[i], xs[i + 1]
            q = []
            for (x, y) in ((xa, ys[j]), (xb, ys[j]), (xb, ys[j + 1]), (xa, ys[j + 1])):
                q.append(V((sgn * min(x, xo(y, top)), y, top)))
            if abs(q[1].x - q[0].x) < 1e-6 and abs(q[2].x - q[3].x) < 1e-6:
                continue
            oriented_quad(mb, q, 'ck_console', V((0, 0, 1)))
    # hole walls + a dark well under each hole (open top, closed bottom), so a stock part can tilt into it without touching
    for h in holes:
        xa, xb = sorted((abs(h[0]), abs(h[1])))
        ya, yb = h[3], h[2]
        d = h[4]
        c = [V((sgn * xa, ya, 0)), V((sgn * xb, ya, 0)), V((sgn * xb, yb, 0)), V((sgn * xa, yb, 0))]
        for k in range(4):
            a, b = c[k], c[(k + 1) % 4]
            q = [V((a.x, a.y, top)), V((b.x, b.y, top)), V((b.x, b.y, top - d)), V((a.x, a.y, top - d))]
            cen = V((sgn * 0.5 * (xa + xb), 0.5 * (ya + yb), top - d / 2))
            oriented_quad(mb, q, 'ck_black', cen - sum(q, V()) / 4)          # walls face into the well
        oriented_quad(mb, [V((p.x, p.y, top - d)) for p in c], 'ck_black', V((0, 0, 1)))


def consoles():
    """left / right consoles from the floor plate to CONSOLE_TOP, wall to |x| CONSOLE_IN. Right: a 120 mm square well under the stock
    stick (the FS-12 joystick mesh includes its own 90 mm base, which tilts +-9 deg with the stick: it sits in the well, ringed by a
    fixed rubber boot). Left: a 22 mm slot over the stock throttle's 0.11 m travel with a well under it for our lever arm."""
    AP = _AP()
    zf = AP.cockpit_floor_z() + 0.029                       # the console foot 3 mm into the floor plate (stands on it, no coplanar face)
    mb = MeshBuf()
    y0, y1 = CONSOLE_Y
    sp = stick_pos()
    th = stock_pos(THROTTLE_FS12, THROTTLE_X, THROTTLE_FWD)
    W = STICK_WELL
    stick_hole = (sp.x - W, sp.x + W, sp.y + W, sp.y - W, 0.045)
    ax = th.x + THROTTLE_ARM_X
    slot = (ax - SLOT_W / 2, ax + SLOT_W / 2, th.y + SLOT_Y[0], th.y + SLOT_Y[1], 0.050)
    _console_shell(mb, 1, zf, y0, y1, [stick_hole], CONSOLE_TOP_R)
    _console_shell(mb, -1, zf, y0, y1, [slot], CONSOLE_TOP)
    # stick boot: a fixed rubber ring round the well (the stick base tilts inside it)
    n_ = 24
    ring_o = [V((sp.x + BOOT[1] * math.cos(2 * math.pi * k / n_), sp.y + BOOT[1] * math.sin(2 * math.pi * k / n_), CONSOLE_TOP_R - 0.002)) for k in range(n_)]
    ring_i = [V((sp.x + BOOT[0] * math.cos(2 * math.pi * k / n_), sp.y + BOOT[0] * math.sin(2 * math.pi * k / n_), CONSOLE_TOP_R - 0.002)) for k in range(n_)]
    up = V((0, 0, BOOT[2] + 0.002))
    annulus(mb, [p + up for p in ring_o], [p + up for p in ring_i], 'rubber', V((0, 0, 1)))
    annulus(mb, ring_o, ring_i, 'rubber', V((0, 0, -1)))
    for ring, tw in ((ring_o, 1), (ring_i, -1)):
        for k in range(n_):
            a, b = ring[k], ring[(k + 1) % n_]
            q = [a, b, b + up, a + up]
            mid = (a + b) / 2
            oriented_quad(mb, q, 'rubber', (V((mid.x - sp.x, mid.y - sp.y, 0))) * tw)
    LOG['consoles'] = dict(top=CONSOLE_TOP, top_right=CONSOLE_TOP_R, inboard=CONSOLE_IN, y=list(CONSOLE_Y), stick_well=[round(v, 4) for v in stick_hole], throttle_slot=[round(v, 4) for v in slot],
                           boot=list(BOOT))
    return mb


def throttle_arm():
    """our lever arm under the stock throttle grip (the FS-12 mesh is the grip only): a 6 mm blade from inside the grip down through the
    console slot into its well, a child of cockpit_throttle so it turns with the grip (no floating lever, FD-32 lesson)."""
    th = stock_pos(THROTTLE_FS12, THROTTLE_X, THROTTLE_FWD)
    mb = MeshBuf()
    x = th.x + THROTTLE_ARM_X
    yc = th.y + THROTTLE_ARM_Y
    z_top = th.z + 1.010                                   # inside the grip's foot (the mesh starts 0.998 m above its pivot)
    z_bot = CONSOLE_TOP - 0.030
    box(mb, (x, yc, (z_top + z_bot) / 2), (0.010, 0.036, z_top - z_bot), 'ck_grey')     # 10 mm blade, grey: seen under the grip from the seat
    LOG['throttle_arm'] = dict(x=round(x, 4), y=round(yc, 4), z=[round(z_bot, 4), round(z_top, 4)])
    return mb


def details():
    """modern-cockpit detail, symmetric (stock FS-12 / KR-67 practice): display bezel push-buttons in rows under the map and the side
    displays; on each console a forward and an aft switch panel (dark plate 2.5 mm proud) with low knobs and toggle guards. Static
    controls, like the stock cockpits' switch panels (no dial or gauge: the dead-dial lesson is about instruments that must move).
    Kept clear of the stick well, the throttle slot, the stock seat and the stock figure's forearms (knobs <= 6 mm high)."""
    mb = MeshBuf()
    y = PANEL_Y
    ds = {d['name']: d for d in displays()}
    # bezel buttons: 9 x 9 mm, 3 mm proud of the panel face, 1 mm into it
    m = ds['map']
    zb = m['z'] - m['oh'] / 2 - DISPLAY['lip_w'] - 0.0105
    for k in range(6):
        x = -0.110 + 0.044 * k
        box(mb, (x, y - 0.001, zb), (0.009, 0.008, 0.009), 'ck_grey')
    for nm in (() if L.R4B else ('fuel', 'engines')):      # R4B: stock-art plates take the strip under the side displays
        d = ds[nm]
        zs = d['z'] - d['oh'] / 2 - DISPLAY['lip_w'] - 0.0105
        for k in range(4):
            x = abs(d['x']) - 0.045 + 0.030 * k
            for sgn in (1, -1):
                box(mb, (sgn * x, y - 0.001, zs), (0.009, 0.008, 0.009), 'ck_grey')
    # console switch panels (both sides mirrored): forward y -0.312..-0.372, aft y -0.620..-0.790
    for sgn in (1, -1):
        top = CONSOLE_TOP_R if sgn > 0 else CONSOLE_TOP
        for (ya, yb, nk) in (((-0.620, -0.790, 4),) if L.R4B else ((-0.312, -0.372, 2), (-0.620, -0.790, 4))):
            xi = CONSOLE_IN + 0.012
            xo = min(wall_x(ya, top), wall_x(yb, top)) - 0.010
            # plate top 2.5 mm over the console, its bottom 1.5 mm INSIDE it (attempt 1 had the bottom 0.5 mm in: the corrected z-fight
            # finder flagged it as coplanar with the console top on the left side)
            box(mb, (sgn * 0.5 * (xi + xo), 0.5 * (ya + yb), top + 0.0005), (xo - xi, abs(yb - ya), 0.004), 'ck_black')
            for k in range(nk):
                yk = ya - (abs(yb - ya)) * (k + 0.5) / nk
                for j, xf in enumerate((0.30, 0.70)):
                    xk = xi + (xo - xi) * xf
                    if j == 0:                                      # knob: an 8-sided cylinder 12 mm wide, 6 mm high
                        n_ = 8
                        r = 0.006
                        ra = [V((sgn * xk + r * math.cos(2 * math.pi * q / n_), yk + r * math.sin(2 * math.pi * q / n_), top + 0.0020)) for q in range(n_)]
                        rb = [p + V((0, 0, 0.0060)) for p in ra]
                        slab(mb, ra, rb, 'ck_grey')
                    else:                                           # toggle in its guard: a low U guard + a lever 5 mm high
                        box(mb, (sgn * xk, yk, top + 0.0045), (0.016, 0.003, 0.005), 'ck_grey')
                        box(mb, (sgn * xk, yk - 0.007, top + 0.0045), (0.016, 0.003, 0.005), 'ck_grey')
                        box(mb, (sgn * xk, yk - 0.0035, top + 0.0050), (0.004, 0.004, 0.006), 'ck_grey')
    if L.R4B:
        mb.extend(stock_art())
    LOG['details'] = dict(bezel_buttons=6 if L.R4B else 6 + 8, switch_panels=2 if L.R4B else 4, stock_art_plates=len(PANEL_ART) + len(CONSOLE_ART) if L.R4B else 0)
    return mb


def build_cockpit_lf40():
    LOG.clear()
    e = eye()
    parts = []
    parts.append(Part('cockpit_tub', 'fus_center', V((0, -0.85, 0.2)), tub(), info=dict(kind='cockpit')))
    parts.append(Part('cockpit_floor', 'fus_center', V((0, -0.85, 0.0)), floor_plate(), info=dict(kind='cockpit')))
    pm, bz, sc = panel()
    parts.append(Part('cockpit_panel', 'fus_center', V((0, PANEL_Y, 0.43)), pm, info=dict(kind='cockpit')))
    parts.append(Part('cockpit_bezel', 'fus_center', V((0, PANEL_Y, 0.43)), bz, info=dict(kind='cockpit')))
    parts.append(Part('cockpit_screen_c', 'fus_center', V((0, PANEL_Y + DISPLAY['recess'], 0.43)), sc, info=dict(kind='mfd', screen='tac (map + three stock pages)')))
    parts.append(Part('cockpit_coaming', 'fus_center', V((0, PANEL_Y, COAMING_LIP_Z)), coaming(), info=dict(kind='cockpit')))
    cm, cg = combiner()
    parts.append(Part('cockpit_combiner', 'fus_center', V((0, PANEL_Y, COAMING_LIP_Z)), cm, info=dict(kind='cockpit')))
    parts.append(Part('cockpit_combiner_glass', 'fus_center', V((0, PANEL_Y, COAMING_LIP_Z + 0.06)), cg, info=dict(kind='cockpit_glass')))
    parts.append(Part('cockpit_consoles', 'fus_center', V((0, -0.55, 0.1)), consoles(), info=dict(kind='cockpit')))
    parts.append(Part('cockpit_details', 'fus_center', V((0, -0.55, 0.2)), details(), info=dict(kind='cockpit', note='bezel buttons + console switch panels')))
    sp = stick_pos()
    tp = stock_pos(THROTTLE_FS12, THROTTLE_X, THROTTLE_FWD)
    parts.append(Part('cockpit_stick', 'fus_center', sp, None, info=dict(kind='cockpit_stick', drive='Cockpit.Joystick', stock_mesh='fighter1_joystick', range=9)))
    parts.append(Part('cockpit_throttle', 'fus_center', tp, None, info=dict(kind='cockpit_throttle', drive='Cockpit.Throttle', stock_mesh='fighter1_throttle', rotation=True, range=6.5)))
    parts.append(Part('cockpit_throttle_arm', 'cockpit_throttle', tp + V((THROTTLE_ARM_X, THROTTLE_ARM_Y, 1.0)), throttle_arm(), info=dict(kind='cockpit', note='turns with the stock throttle grip')))
    if L.R4B:                                                # nothing of the cockpit stands out beside the glazing (foot-wedge gate)
        moved = {}
        for p in parts:
            if p.mesh is None or p.name != 'cockpit_panel':          # (the coaming clamps its own rows: a whole-plate quad must not tilt)
                continue
            n0 = 0
            for i, v in enumerate(p.mesh.verts):
                w_ = under_skin_outside(v, 0.012, inset=0.030)   # their outer corners stood in the open slot beside the windscreen arch foot
                if (w_ - v).length > 1e-9:
                    p.mesh.verts[i] = w_; n0 += 1
            if n0:
                moved[p.name] = n0
        LOG['clamped_under_skin'] = moved
    LOG['stick'] = [round(c, 4) for c in sp]
    LOG['throttle'] = [round(c, 4) for c in tp]
    LOG['eye'] = [round(c, 4) for c in e]
    return parts
