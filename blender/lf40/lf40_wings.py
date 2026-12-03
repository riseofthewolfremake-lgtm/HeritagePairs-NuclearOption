"""LF-40 Zero round R3 (wings / gear / stores) builders (docs/lf40_design.md 3.5, 6, 11, 15 R3): what changes on the A6M2 wing, gear and tips
IN MEMORY (blender/lf40/build_lf40.py swaps them in; the A6M2 files are never edited, hash lock tools/lf40_a6m2_lock.json).

Swapped before the A6M2 exterior is built (module attributes of the imported a6m2_parts):
  a6m2_parts.build_gear   -> build_gear_lf40   the A6M2 gear (same layout, axle, track, wells, 85 deg inward retraction, same leg cover
                                               and door, same tyres) with the slider / fork / axle radii x GEAR_SCALES (the oleo,
                                               bands and torque link pass the leg slot with 0.5 mm to spare: A6M2 radii) and a brake
                                               line down the leg; the cover's paint faces are the A6M2's (same livery islands)
  a6m2_parts.nav_lamp     -> tip_rwr           no period teardrop lamp: forward / aft RWR dielectric windows on the tip (in the wing_fold
                                               mesh, no paint face); the flush LED lens is its own object (made after the pack)
  a6m2_parts.build_details -> build_details_lf40  the A6M2 details with the Type 99 muzzle / flash empties moved to the 30 mm muzzle
Made AFTER the livery pack (so every A6M2 island keeps its place; paint faces borrow the packed livery UV of the skin under them):
  gun30_L/R        the 30 mm barrel 0.35 m proud of the LE, a muzzle device with port rings, a heavier blast fairing (paint)
  gun30_bay_L/R    receiver on the barrel line + the inner barrel, a rounded 120-round belt box outboard of it in the same rib bay, feed
                   chute (internals: no paint); the rib at |x| 2.1 and the front-spar web segments the receiver crosses are taken out of
                   the wing_inner mesh (internal faces only, nothing of the skin moves)
  pylon_centre, pylon_inner_L/R, pylon_outer_L/R  faired pylons (flat bottom = the hardpoint, stock mount convention), not in any
                   collider; hp_centre / hp_inner_* / hp_outer_* empties on their bottom faces
  slimelight_*     11 green gear-down strips (stock light_green_off), each its own object on the part it sits on
  navlight_L/R     flush LED lenses on the tip edge (stock NavLights)
The period Type 99 barrels (cannon_L/R) stay in the pack and are deleted after the objects (as the mast).
Every number in BUILT metres.
"""
import math
from mathutils import Vector as V, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri, barycentric_transform
import a6m2_spec as S
import a6m2_parts as AP
import a6m2_internals as AI
from b25h_geom import MeshBuf, loft, fan_cap, oriented_quad, cylinder, circle_pts, box
from b25h_parts import Part
import lf40_spec as L

K = S.K
LOG = {}                 # build facts for the contract / checks
LENS = {}                # side -> MeshBuf of the LED lens (built in tip_rwr, made an object after the pack)
LEG = {}                 # side -> leg frame (top, e, fwd, side_v, r_oleo, Lk) of the strengthened leg (leg strips)
_ORIG_GEAR = AP.build_gear
_ORIG_DETAILS = AP.build_details


def sd(L_):
    return 1 if L_ == 'R' else -1


# =============================================================================================== strengthened main gear (design 3.5)
def strut_mesh(side):
    """the A6M2 main leg (a6m2_parts.build_gear, r1b / r5 shape), strengthened where the retraction leaves room (R3 finding: the shipped A6M2
    oleo, gland bands and torque link pass the leg slot in the lower skin with 0.5 mm to spare, so they keep their radii; the chromed
    slider, fork head / arm and stub axle, which stow in the round well, grow x GEAR_SCALES), plus a brake line on the side of the leg that
    faces the upper skin when stowed; then the A6M2 leg cover rotated into the down pose, unchanged (paint)."""
    gs = L.GEAR_SCALES
    piv, ax, ang = AP.retract_axis(side)
    wc = AP.P((side * S.MAIN_WHEEL_DOWN[0], S.MAIN_WHEEL_DOWN[1], S.MAIN_WHEEL_DOWN[2]), plug=False)
    W = S.WHEEL_W * K
    mb = MeshBuf()
    fork_x = wc.x + side * (W / 2 + 0.035)
    top = piv + V((0, 0, -0.02))
    knee = V((fork_x, wc.y, wc.z + 0.12))
    e = (knee - top).normalized()
    Lk = (knee - top).length
    fwd = V((0, 1, 0)) - e * e.y
    fwd.normalize()
    p_oleo = top + e * (Lk * 0.55)
    go, gsl, gf, gl = gs['oleo'], gs['slider'], gs['fork'], gs['link']
    r_ol = 0.076 * go
    cylinder(mb, top - e * 0.02, p_oleo, 0.076 * go, 0.072 * go, N=20, mat='metal_dark')         # oleo cylinder
    for t_, r_, l_ in ((0.06, 0.082, 0.025), (0.20, 0.079, 0.014), (0.34, 0.079, 0.014), (Lk * 0.55 - 0.025, 0.080, 0.022)):
        c0 = top + e * t_
        cylinder(mb, c0, c0 + e * l_, r_ * go, N=20, mat='alu')                                  # bands / gland nut
    cylinder(mb, p_oleo - e * 0.03, knee, 0.052 * gsl, 0.052 * gsl, N=18, mat='chrome')          # chromed slider (strengthened)
    cylinder(mb, knee - e * 0.01, knee + e * 0.05, 0.062 * gf, 0.058 * gf, N=16, mat='metal_dark')   # fork head
    cylinder(mb, knee + e * 0.03, V((fork_x, wc.y, wc.z)), 0.036 * gf, 0.032 * gf, N=12, mat='gear')  # fork arm to the axle
    cylinder(mb, V((fork_x, wc.y, wc.z)) + V((side * 0.014, 0, 0)), V((wc.x + side * 0.02, wc.y, wc.z)), 0.024 * gf, N=12, mat='gear')   # stub axle
    cylinder(mb, V((fork_x, wc.y, wc.z)) + V((side * 0.010, 0, 0)), V((fork_x, wc.y, wc.z)) + V((side * 0.026, 0, 0)), 0.030 * gf, N=6, mat='metal_dark')
    cylinder(mb, piv - ax * 0.14, piv + ax * 0.14, 0.035, N=12, mat='gear')                         # trunnion (inside the wing)
    box(mb, top, (0.075, 0.075, 0.06), 'gear', rot=AP.frame_x(ax, e))                               # trunnion head
    side_v = e.cross(fwd).normalized()
    q = Quaternion(ax, math.radians(ang))
    bs_up = side_v if (q @ side_v).z > 0 else -side_v       # the face of the leg that faces the upper wing skin when stowed
    # R3: the torque link swung GEAR_LINK_ROT from the A6M2's forward plane toward that face: the A6M2 link (straight ahead) passes the
    # leg slot's front edge at 77.6 / 81.2 deg (measured on the shipped A6M2 r8o: 44 / 42 triangle pairs; its 10 deg check never sampled them)
    lr = math.radians(L.GEAR_LINK_ROT)
    ld = (fwd * math.cos(lr) + bs_up * math.sin(lr)).normalized()
    lu = top + e * (Lk * 0.42) + ld * 0.085
    ll = knee + e * 0.02 + ld * 0.070
    km = (lu + ll) / 2 + ld * 0.080
    lsv = e.cross(ld).normalized()
    for a_, b_ in ((lu, km), (km, ll)):
        AP.bar(mb, a_, b_, 0.012 * gl, 0.030 * gl, lsv, 'gear')
    for p_ in (lu, km, ll):
        cylinder(mb, p_ - lsv * 0.018 * gl, p_ + lsv * 0.018 * gl, 0.008 * gl, N=8, mat='metal_dark')
    AP.bar(mb, top + e * (Lk * 0.42), lu, 0.02 * gl, 0.02 * gl, lsv, 'gear')
    AP.bar(mb, knee + e * 0.02, ll, 0.02 * gl, 0.02 * gl, lsv, 'gear')
    # brake line: on the side of the leg that faces the upper wing skin when stowed (room there; fore / aft is the slot width)
    bs = (bs_up * math.cos(math.radians(35)) - fwd * math.sin(math.radians(35))).normalized()   # 35 deg aft of that face
    pts = [top + e * 0.30 + bs * (r_ol + 0.012), p_oleo + bs * (0.072 * go + 0.012), knee - e * 0.04 + bs * (0.052 * gsl + 0.010),
           knee + e * 0.05 + bs * (0.062 * gf + 0.006)]
    for a_, b_ in zip(pts, pts[1:]):
        cylinder(mb, a_, b_, 0.0055, N=8, mat='metal_dark')
    for p_ in pts[1:-1]:                                                                            # clips
        cylinder(mb, p_ - e * 0.012, p_ + e * 0.012, 0.0085, N=8, mat='gear')
    for p_ in pts[:2]:                                                                              # clip arms to the oleo
        AP.bar(mb, p_, p_ - bs * 0.013, 0.008, 0.012, e, 'gear')
    cover = AP.leg_cover_up(side)                                                                   # the A6M2 cover, unchanged
    cv = MeshBuf()
    for f in cover.faces:
        cv.face([cv.v(AP.rot_about(cover.verts[i], piv, ax, -ang)) for i in f['idx']], f['mat'], f['uv'], f['smooth'])
    mb.extend(cv)
    sf = (bs_up * math.cos(math.radians(30)) + fwd * math.sin(math.radians(30))).normalized()   # leg strip: 30 deg forward of the stowed-up face
    LEG[side] = dict(top=top, e=e, fwd=fwd, side_v=side_v, r_oleo=r_ol, Lk=Lk, knee=knee, strip_dir=sf)
    return mb


def build_gear_lf40():
    parts = _ORIG_GEAR()
    for p in parts:
        if p.name in ('gear_main_L_strut', 'gear_main_R_strut'):
            p.mesh = strut_mesh(1 if p.name == 'gear_main_R_strut' else -1)
            p.info['note'] = 'LF-40 R3: strengthened leg (%s, brake line); the A6M2 cover' % L.GEAR_SCALES
    LOG['gear'] = dict(scales=dict(L.GEAR_SCALES), slider_r=round(0.052 * L.GEAR_SCALES['slider'], 4), a6m2_slider_r=0.052,
                       note='oleo, bands and torque link keep the A6M2 radii: they pass the leg slot with 0.5 mm to spare (R3 measure on the A6M2 r8o)')
    return parts


# =============================================================================================== details: 30 mm muzzle empties
def le_point(side):
    """the barrel's leading-edge station (the A6M2 Type 99 muzzle, 'flush with the LE')."""
    return AP.P((side * S.TYPE99_MUZZLE[0], S.TYPE99_MUZZLE[1], S.TYPE99_MUZZLE[2]), plug=False)


def muzzle_points(side):
    m = le_point(side)
    tip = m + V((0, L.GUN_PROUD, 0))
    return tip, tip + V((0, L.GUN_BULLET_AHEAD, 0))


def build_details_lf40():
    parts = _ORIG_DETAILS()
    for p in parts:
        for L_ in 'LR':
            tip, bullet = muzzle_points(sd(L_))
            if p.name == f'muzzle_cannon_{L_}':
                p.pivot = bullet
            elif p.name == f'flash_cannon_{L_}':
                p.pivot = tip
    return parts


# =============================================================================================== wing tips: RWR windows (+ LED lens mesh)
def _tree(mb):
    return BVHTree.FromPolygons([V(v) for v in mb.verts], [f['idx'] for f in mb.faces])


def _shell(mb, grid_top, grid_bot, mat):
    """closed shell between two point grids (rows x cols, same shape): top, bottom, the four walls; faces outward."""
    nr, nc = len(grid_top), len(grid_top[0])
    cen = sum((p for r in grid_top + grid_bot for p in r), V()) / (2 * nr * nc)
    def quad(q):
        n_ = (q[1] - q[0]).cross(q[3] - q[0])
        mid = sum(q, V()) / 4
        oriented_quad(mb, q, mat, mid - cen if n_.length > 1e-14 else mid - cen)
    for i in range(nr - 1):
        for j in range(nc - 1):
            t = [grid_top[i][j], grid_top[i][j + 1], grid_top[i + 1][j + 1], grid_top[i + 1][j]]
            b = [grid_bot[i][j], grid_bot[i][j + 1], grid_bot[i + 1][j + 1], grid_bot[i + 1][j]]
            nt = (t[1] - t[0]).cross(t[3] - t[0]); nb = (b[1] - b[0]).cross(b[3] - b[0])
            up = sum(t, V()) / 4 - sum(b, V()) / 4
            oriented_quad(mb, t, mat, up)
            oriented_quad(mb, b, mat, -up)
    for i in range(nr - 1):
        for j in (0, nc - 1):
            q = [grid_top[i][j], grid_top[i + 1][j], grid_bot[i + 1][j], grid_bot[i][j]]
            out = (grid_top[i][j] - grid_top[i][nc - 1 - j]) if nc > 1 else V((1, 0, 0))
            oriented_quad(mb, q, mat, out)
    for i in (0, nr - 1):
        for j in range(nc - 1):
            q = [grid_top[i][j], grid_top[i][j + 1], grid_bot[i][j + 1], grid_bot[i][j]]
            out = (grid_top[i][j] - grid_top[nr - 1 - i][j]) if nr > 1 else V((0, 1, 0))
            oriented_quad(mb, q, mat, out)


def _paint_tree(mb):
    """BVH of the paint (outer skin) faces of a MeshBuf."""
    return BVHTree.FromPolygons([V(v) for v in mb.verts], [f['idx'] for f in mb.faces if f['mat'] == 'paint'])


def _gap(tree, q, n_out):
    """signed distance of q from the skin: + outside (along the local outward direction n_out), - inside."""
    loc, _, _, d = tree.find_nearest(q)
    if loc is None:
        return 9.0
    return d if (q - loc).dot(n_out) >= 0 else -d


def _offset(tree, p, n_, off, tries=6):
    """p (on the skin) moved to `off` OUTSIDE the skin along its outward normal n_: the true nearest-skin gap is measured and the point
    pushed out until it is >= 0.85 off (a faceted, curved skin: a plain normal offset can come out short)."""
    q = p + n_ * off
    for _ in range(tries):
        g = _gap(tree, q, n_)
        if g >= 0.85 * off:
            break
        q = q + n_ * (off - g)
    return q


def _skin_normal(skin, p, n_hint, r=0.004):
    """smoothed outward skin normal at p: the mean of the nearest-face normals at p and 6 points r around it (faceted skin)."""
    acc = V()
    ref = V((0, 0, 1)) if abs(n_hint.z) < 0.9 else V((1, 0, 0))
    u = (ref - n_hint * ref.dot(n_hint)).normalized(); w = n_hint.cross(u)
    for k in range(7):
        q = p if k == 0 else p + (u * math.cos(k * math.pi / 3) + w * math.sin(k * math.pi / 3)) * r
        loc, nn, _, _ = skin.find_nearest(q)
        if nn is not None:
            acc += nn if nn.dot(n_hint) > 0 else -nn
    return acc.normalized() if acc.length > 1e-9 else n_hint


def _tip_section(tree, side, y, xe, ze):
    """the tip skin's section in the plane y = const round the outboard edge point (xe, ze): rays from outside toward a centre 35 mm
    inboard of the edge, every 2 deg over +-84 deg; returns (centre, points ordered bottom -> top)."""
    c = V((xe - side * 0.035, y, ze))
    pts = []
    for k in range(-84, 85, 2):
        a = math.radians(k)
        d = V((side * math.cos(a), 0.0, math.sin(a)))
        h = tree.ray_cast(c + d * 0.40, -d, 0.45)
        if h[0] is not None:
            pts.append((h[0], h[1] if h[1].dot(d) > 0 else -h[1]))        # the hit face normal, turned toward the ray's (outside) origin
    return c, pts


def _on_section(c, pts, s_at):
    """point + outward normal at arc length s_at along the section polyline (normal = the hit normals interpolated: outward by
    construction, whatever the section's shape)."""
    acc = 0.0
    for i in range(len(pts) - 1):
        (a, na), (b, nb) = pts[i], pts[i + 1]
        l_ = (b - a).length
        if acc + l_ >= s_at or i == len(pts) - 2:
            t = min(max((s_at - acc) / max(l_, 1e-9), 0.0), 1.0)
            return a.lerp(b, t), na.lerp(nb, t).normalized()
        acc += l_
    raise SystemExit('tip LED: section too short')


def edge_lens(tree, side, ya, yb, H, offs):
    """a flush lens / window on the outboard tip EDGE (R3 attempt 2, visual review: the attempt-1 LED lens was a flat strip whose rows each
    moved along ONE normal, so the curved edge came through it, and the RWR domes skirted 3 mm into the skin): stadium-shaped (ya -> yb
    along the edge, 2 x H round it, round ends); every vertex is taken on the tip SECTION (plane y = const) at its arc length round the
    edge and moved out along its own smoothed skin normal to offs[0] (bottom) / offs[1] (top) OUTSIDE the skin (measured nearest-skin
    gap). 17 columns x 21 rows keep the chord sag on the ~10 mm edge radius below offs[0]. Returns (top grid, bottom grid, outboard x)."""
    xdir = V((side, 0, 0))
    span = abs(ya - yb)
    ends = [H * (1 - math.cos(math.radians(a))) for a in (14, 32, 50, 68)]
    along = ends + [H + (span - 2 * H) * k / 12 for k in range(13)] + [span - e for e in reversed(ends)]
    top, bot, nrm = [], [], []
    for e in along:
        y = ya - e if ya > yb else ya + e
        de = min(e, span - e)
        hh = H if de >= H else math.sqrt(max(H * H - (H - de) ** 2, 0.0))
        best = None
        for kz in range(61):                                     # the outboard-most edge point at this y
            z = 0.04 + 0.16 * kz / 60
            h = tree.ray_cast(V((side * 7.0, y, z)), -xdir, 3.0)
            if h[0] is not None and (best is None or side * h[0].x > side * best.x):
                best = h[0]
        if best is None:
            raise SystemExit(f'tip lens: no tip edge at y {y:.3f}')
        c, pts = _tip_section(tree, side, y, best.x, best.z)
        arc = [0.0]
        for (a, _), (b, _) in zip(pts, pts[1:]):
            arc.append(arc[-1] + (b - a).length)
        i0 = max(range(len(pts)), key=lambda i: side * pts[i][0].x)
        s0 = arc[i0]
        if s0 - hh < 0 or s0 + hh > arc[-1]:
            raise SystemExit('tip lens: the section does not reach round the lens')
        rt, rb, rn = [], [], []
        f_row = min(1.0, de / (0.35 * H)) if de < 0.35 * H else 1.0
        for u in [k / 8 - 1.0 for k in range(17)]:
            p, n_ = _on_section(c, pts, s0 + u * hh)
            n_ = _skin_normal(tree, p, n_)
            f_ = min(1.0, (1.0 - abs(u)) / 0.25) * f_row               # crowned: the top falls to the bottom at the rim (no wall to see)
            rt.append(_offset(tree, p, n_, offs[0] + 0.00005 + (offs[1] - offs[0] - 0.00005) * f_))
            rb.append(_offset(tree, p, n_, offs[0]))
            rn.append(n_)
        top.append(rt); bot.append(rb); nrm.append(rn)
    _clear_chords(tree, top, bot, nrm, 0.5 * offs[0])
    return top, bot, max(side * p.x for r in top for p in r)


def _smooth_push(top, bot, nrm, total, it=8):
    """the chord pushes are local (a dimple per pushed triangle): spread them so the lens top stays smooth. The extra push field is a
    blur of the needed one, never below it (so nothing goes back under the skin)."""
    nr, nc = len(total), len(total[0])
    P = [row[:] for row in total]
    for _ in range(it):
        Q = [row[:] for row in P]
        for r in range(nr):
            for k in range(nc):
                nb = [P[r2][k2] for r2, k2 in ((r - 1, k), (r + 1, k), (r, k - 1), (r, k + 1)) if 0 <= r2 < nr and 0 <= k2 < nc]
                Q[r][k] = max(total[r][k], 0.5 * P[r][k] + 0.5 * sum(nb) / len(nb))
        P = Q
    for r in range(nr):
        for k in range(nc):
            d = P[r][k] - total[r][k]
            if d > 0:
                bot[r][k] = bot[r][k] + nrm[r][k] * d
                top[r][k] = top[r][k] + nrm[r][k] * d


def _clear_chords(tree, top, bot, nrm, floor, n=4, rounds=12):
    """the skin is faceted: a ridge between two lens vertices can rise above the chord between them. Sample every bottom triangle (15
    points) and push its three vertices (bottom and top together, along their normals) out by the worst shortfall below `floor`, until
    every sample is >= floor outside the skin."""
    nr, nc = len(bot), len(bot[0])
    total = [[0.0] * nc for _ in range(nr)]
    for _ in range(rounds):
        push = [[0.0] * nc for _ in range(nr)]
        for i in range(nr - 1):
            for j in range(nc - 1):
                for tri in (((i, j), (i, j + 1), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i + 1, j))):
                    a, b, c = (bot[r][k] for r, k in tri)
                    na = sum((nrm[r][k] for r, k in tri), V()).normalized()
                    worst = 0.0
                    for u in range(n + 1):
                        for v in range(n + 1 - u):
                            q = a + (b - a) * (u / n) + (c - a) * (v / n)
                            worst = max(worst, floor - _gap(tree, q, na))
                    if worst > 0:
                        for r, k in tri:
                            push[r][k] = max(push[r][k], worst + 0.00005)
        if not any(x > 0 for row in push for x in row):
            _smooth_push(top, bot, nrm, total)
            return
        for r in range(nr):
            for k in range(nc):
                if push[r][k] > 0:
                    total[r][k] += push[r][k]
                    if total[r][k] > 0.001:
                        raise SystemExit(f'tip lens: vertex ({r}, {k}) needed > 1 mm of push (the skin is not smooth there: move the lens)')
                    bot[r][k] = bot[r][k] + nrm[r][k] * push[r][k]
                    top[r][k] = top[r][k] + nrm[r][k] * push[r][k]
    bad = []
    for i in range(nr - 1):
        for j in range(nc - 1):
            for u in range(n + 1):
                for v in range(n + 1 - u):
                    a, b, c = bot[i][j], bot[i][j + 1], bot[i + 1][j + 1]
                    q = a + (b - a) * (u / n) + (c - a) * (v / n)
                    loc, fn, _, d = tree.find_nearest(q)
                    g_ = _gap(tree, q, nrm[i][j])
                    if g_ < floor:
                        bad.append((round(g_ * 1000, 3), i, j, tuple(round(x, 4) for x in q), tuple(round(x, 3) for x in fn), tuple(round(x, 3) for x in nrm[i][j])))
    bad.sort()
    raise SystemExit(f'tip lens: chords still below the skin after the push rounds ({len(bad)} samples, rows {nr} x {nc}): {bad[:6]}')


def _triangulate_from(mb, start):
    """split every quad face of mb from index `start` on along its 0-2 diagonal (the one _clear_chords samples), so the FBX carries
    triangles and the importer cannot pick the other diagonal (R3 technical review of f26e51a: with the other diagonal 14 lens / 4 RWR
    triangles dipped up to 0.044 mm into the skin)."""
    keep, out = mb.faces[:start], []
    for f in mb.faces[start:]:
        if len(f['idx']) == 4:
            i, uv = f['idx'], f['uv']
            out.append(dict(idx=[i[0], i[1], i[2]], mat=f['mat'], uv=None if uv is None else [uv[0], uv[1], uv[2]], smooth=f['smooth']))
            out.append(dict(idx=[i[0], i[2], i[3]], mat=f['mat'], uv=None if uv is None else [uv[0], uv[2], uv[3]], smooth=f['smooth']))
        else:
            out.append(f)
    mb.faces = keep + out


def tip_rwr(mb, side):
    """replaces a6m2_parts.nav_lamp(mb, side) (called by build_wings on the wing_fold mesh): no period lamp; forward / aft RWR dielectric
    windows on the tip edge IN the fold mesh (no paint face, so the livery pack is the A6M2's; flush, RWR_OFF outside the skin), and the
    flush LED nav lens mesh for its own object (LENS[side]). Both from edge_lens."""
    skin = _paint_tree(mb)
    got = {}
    for k, ((ya, yb), H) in L.RWR.items():
        top, bot, xe = edge_lens(skin, side, ya, yb, H, L.RWR_OFF)
        f0 = len(mb.faces)
        _shell(mb, top, bot, 'dielectric')
        _triangulate_from(mb, f0)
        got[k] = dict(y=[ya, yb], half_h=H, x_edge=round(xe, 4))
    top, bot, xe = edge_lens(skin, side, L.LED_Y[0], L.LED_Y[1], L.LED_HALF_H, L.LENS_OFF)
    lm = MeshBuf()
    _shell(lm, top, bot, 'navred' if side < 0 else 'navgreen')
    _triangulate_from(lm, 0)
    LENS[side] = lm
    got['led'] = dict(y=list(L.LED_Y), x_edge=round(xe, 4), off_mm=[round(x * 1000, 2) for x in L.LENS_OFF])
    LOG.setdefault('tips', {})['L' if side < 0 else 'R'] = got


# =============================================================================================== after the pack
def _bvh_part(part, mats=('paint',)):
    parts_ = part if isinstance(part, (list, tuple)) else [part]
    vs, fs = [], []
    for p_ in parts_:
        m = p_.mesh
        b = len(vs)
        vs += [V(v) for v in m.verts]
        fs += [[i + b for i in f['idx']] for f in m.faces if f['mat'] in mats]
    return BVHTree.FromPolygons(vs, fs) if fs else None


def borrow_uvs_box(new_parts, skin_parts, box_fn):
    """each paint face of new_parts takes the packed livery UV of the nearest point on the skin parts' paint faces whose centre passes
    box_fn (barycentric); the atlas is not repacked (the A6M2 islands stay; R6 re-bakes the LF-40's own atlas)."""
    tris = []
    for sp in skin_parts:
        m = sp.mesh
        for f in m.faces:
            if f['mat'] != 'paint' or 'uv_packed' not in f:
                continue
            pts = [m.verts[i] for i in f['idx']]
            if not box_fn(sum(pts, V()) / len(pts)):
                continue
            uv = f['uv_packed']
            for k in range(1, len(pts) - 1):
                tris.append((pts[0], pts[k], pts[k + 1], uv[0], uv[k], uv[k + 1]))
    if not tris:
        raise SystemExit(f'borrow_uvs_box: no skin faces in the box for {[p.name for p in new_parts]}')
    worst = 0.0
    for p in new_parts:
        for f in p.mesh.faces:
            if f['mat'] != 'paint':
                continue
            uvs = []
            for i in f['idx']:
                q = p.mesh.verts[i]
                best = None
                for a, b, c, ua, ub, uc in tris:
                    cp = closest_point_on_tri(q, a, b, c)
                    d = (cp - q).length
                    if best is None or d < best[0]:
                        best = (d, cp, a, b, c, ua, ub, uc)
                d, cp, a, b, c, ua, ub, uc = best
                worst = max(worst, d)
                w = barycentric_transform(cp, a, b, c, V((ua[0], ua[1], 0)), V((ub[0], ub[1], 0)), V((uc[0], uc[1], 0)))
                uvs.append((w.x, w.y))
            f['uv_packed'] = uvs
    return worst


# ---------------------------------------------------------------------------------------------- 30 mm guns
def gun_exterior(side):
    """barrel + muzzle device + heavier blast fairing (design 3.5), on the barrel line (muzzle station x / z), from inside the LE forward."""
    m = le_point(side)
    tip, _ = muzzle_points(side)
    ax = V((0, 1, 0))
    mb = MeshBuf()
    rf0, rf1, reach, bury = L.GUN_FAIR
    prof = [(-bury, rf0 * 0.98), (0.0, rf0), (reach * 0.45, rf0 * 0.93), (reach * 0.80, (rf0 + rf1) / 2), (reach, rf1)]
    rings = [circle_pts(m + ax * dy, ax, r_, 24, ref=V((0, 0, 1))) for dy, r_ in prof]
    loft(mb, rings, 'paint', closed=True, outward=True)
    fan_cap(mb, rings[0], m - ax * bury, 'paint', -ax)
    lip_in = circle_pts(m + ax * reach, ax, L.GUN_BARREL_R[0] + 0.004, 24, ref=V((0, 0, 1)))
    from b25h_geom import annulus
    annulus(mb, rings[-1], lip_in, 'paint', ax)                       # fairing front face round the barrel
    fan_cap(mb, lip_in, m + ax * (reach - 0.002), 'metal_dark', ax)  # recess behind the barrel root (dark)
    rb, rm = L.GUN_BARREL_R
    br, blen, nports = L.GUN_BRAKE
    b0 = m + ax * (reach - 0.03)
    b1 = tip - ax * blen
    cylinder(mb, b0, b1, rb, rm, N=16, mat='gunmetal', cap0=True, cap1=False)
    cylinder(mb, b1, tip, br, br, N=16, mat='gunmetal', cap0=True, cap1=False)
    for k in range(nports):                                           # port rings (dark slots between them read as the brake's ports)
        y0 = blen * (0.15 + 0.70 * k / max(nports - 1, 1))
        c0 = b1 + ax * (y0 - 0.006)
        cylinder(mb, c0, c0 + ax * 0.012, br + 0.0025, N=16, mat='metal_dark')
    # bore: a dark recess in the muzzle face
    ring_o = circle_pts(tip, ax, br, 16, ref=V((0, 0, 1)))
    ring_i = circle_pts(tip, ax, 0.0155, 16, ref=V((0, 0, 1)))
    annulus(mb, ring_o, ring_i, 'gunmetal', ax)
    ri2 = circle_pts(tip - ax * 0.05, ax, 0.0155, 16, ref=V((0, 0, 1)))
    loft(mb, [ring_i, ri2], 'metal_dark', closed=True, outward=False)
    fan_cap(mb, ri2, tip - ax * 0.05, 'metal_dark', ax)
    return mb


def spar_y(xb, frac):
    st = AP.wing_station(xb, 1)
    return st.le.y - frac * st.chord


def gun_bay(side):
    """receiver (rounded cell on the barrel line), inner barrel to the LE, mount lugs, a rounded 120-round belt box outboard of it between
    the spars, and a feed chute from the box to the receiver. Internals: no paint."""
    m = le_point(side)
    mb = MeshBuf()
    y0, y1 = L.GUN_RX_Y
    hx, hz = L.GUN_RX_HALF
    rc = V((m.x, (y0 + y1) / 2, m.z))
    AI.rcell(mb, rc, (hx, (y0 - y1) / 2, hz), axis='y', n=5.0, mat='gunmetal')
    cylinder(mb, V((m.x, y0 - 0.02, m.z)), m + V((0, -0.08, 0)), 0.034, 0.030, N=16, mat='gunmetal')     # barrel inside the wing (cradle)
    for yy in (y0 - 0.12, y1 + 0.14):                                                                    # mount lugs to the spar caps
        box(mb, (m.x, yy, m.z + hz + 0.012), (0.05, 0.05, 0.03), 'metal_dark')
        box(mb, (m.x, yy, m.z - hz - 0.012), (0.05, 0.05, 0.03), 'metal_dark')
    # belt box
    bx0, bx1 = L.BELT_X
    xb1 = S.span_built(S.WING_BREAKS[1])
    bx1 = min(bx1, xb1 - AP.wing_cavity(xb1, 1) - 0.020)       # inboard of the lined break cavity's bay-end wall (open break face, round 2)
    xm = (bx0 + bx1) / 2
    yf = min(spar_y(x_, 0.29) for x_ in (bx0, bx1)) - 0.003 - L.BELT_MARGIN
    yr = max(spar_y(x_, 0.65) for x_ in (bx0, bx1)) + 0.003 + L.BELT_MARGIN
    cs_ = [(xx, yy) for xx in (bx0, bx1) for yy in (yf, yr, (yf + yr) / 2)]
    zl = max(AP.lower_z(xx, yy) for xx, yy in cs_) + L.BELT_MARGIN
    zu = min(AP.upper_z(xx, yy) for xx, yy in cs_) - L.BELT_MARGIN
    bc = V((side * xm, (yf + yr) / 2, (zl + zu) / 2))
    bh = ((bx1 - bx0) / 2, (yf - yr) / 2, (zu - zl) / 2)
    AI.rcell(mb, bc, bh, axis='x', n=4.0, mat='gear')
    for yy in (bc.y - bh[1] * 0.55, bc.y + bh[1] * 0.55):                                                # straps
        box(mb, (bc.x, yy, bc.z), (bh[0] * 2 + 0.006, 0.02, bh[2] * 2 + 0.006), 'metal_dark')
    # feed chute: box inboard face -> receiver outboard face, at the receiver's mid length
    xa, xb_ = side * (bx0 + 0.01), side * (abs(m.x) + hx - 0.01)
    yc = min(max(rc.y, yr + 0.06), yf - 0.06)
    zc = max(min(m.z, bc.z + bh[2] - 0.03), bc.z - bh[2] + 0.03)
    box(mb, ((xa + xb_) / 2, yc, (zc + m.z) / 2), (abs(xa - xb_) + 0.004, 0.10, 0.030), 'metal_dark')
    LOG.setdefault('gun_bay', {})['L' if side < 0 else 'R'] = dict(receiver=dict(c=[round(x, 4) for x in rc], half=[hx, round((y0 - y1) / 2, 4), hz]),
                                                                    belt=dict(c=[round(x, 4) for x in bc], half=[round(h, 4) for h in bh]))
    return mb, (rc, (hx, (y0 - y1) / 2, hz)), (bc, bh)


def _components(mb, idxs):
    """connected components (by shared vertex positions, 1e-5 m) of the faces idxs."""
    key = {}
    parent = {}
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for fi in idxs:
        parent[fi] = fi
    for fi in idxs:
        for vi in mb.faces[fi]['idx']:
            p = mb.verts[vi]
            k = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
            if k in key:
                a, b = find(fi), find(key[k])
                if a != b:
                    parent[a] = b
            else:
                key[k] = fi
    comps = {}
    for fi in idxs:
        comps.setdefault(find(fi), []).append(fi)
    return list(comps.values())


def clear_gun_bay_obj(ob, rx):
    """take the rib at BAY_RIBS_OUT and the front-spar web segments the receiver crosses out of the BUILT wing_inner object (after the welds and
    every root-zone pass, so no kept vertex moves: deleting faces from the MeshBuf before create_objects changed which vertex the seam welds kept,
    up to 1 mm in the flap cove). Structure faces only, whole connected pieces (shared vertices), so nothing is left open. Returns
    (faces removed, pieces removed)."""
    import bmesh
    me = ob.data
    mats = [m.name if m else '' for m in me.materials]
    if 'structure' not in mats:
        return (0, 0)
    si = mats.index('structure')
    Mw = ob.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f.material_index == si]
    parent = {f.index: f.index for f in faces}
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    by_v = {}
    for f in faces:
        for v in f.verts:
            by_v.setdefault(v.index, []).append(f.index)
    for fl in by_v.values():
        for k in fl[1:]:
            a, b = find(fl[0]), find(k)
            if a != b:
                parent[a] = b
    comps = {}
    for f in faces:
        comps.setdefault(find(f.index), []).append(f)
    (rc, (hx, hy, hz)) = rx
    lo = V((abs(rc.x) - hx - 0.010, rc.y - hy - 0.010, rc.z - hz - 0.010)); hi = V((abs(rc.x) + hx + 0.010, rc.y + hy + 0.010, rc.z + hz + 0.010))
    drop = []; pieces = 0
    for comp in comps.values():
        pts = [Mw @ v.co for f in comp for v in f.verts]
        xs = [abs(p.x) for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        rib = max(xs) - min(xs) < 0.012 and any(abs((max(xs) + min(xs)) / 2 - xr) < 0.006 for xr in L.BAY_RIBS_OUT)
        hit_rx = max(xs) > lo.x and min(xs) < hi.x and max(ys) > lo.y and min(ys) < hi.y and max(zs) > lo.z and min(zs) < hi.z
        spar = hit_rx and max(ys) - min(ys) < 0.012 and max(xs) - min(xs) < 0.09
        if rib or spar:
            drop += comp; pieces += 1
        elif hit_rx:
            raise SystemExit(f'clear_gun_bay_obj: a structure piece other than a spar web segment meets the receiver ({min(xs):.3f}..{max(xs):.3f})')
    n = len(drop)
    bmesh.ops.delete(bm, geom=drop, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free()
    return (n, pieces)


# ---------------------------------------------------------------------------------------------- pylons
def _pylon_plan(s):
    """plan-view width fraction along the pylon (s = 0 nose .. 1 tail), R3 attempt 3 from the stock FS-20 pylons sampled at run time
    (width 0.50 / 0.71 / 0.87 / 0.97 of the full width at s 0 / 0.1 / 0.2 / 0.3, the same back to 0.50 over the last 20 %): a sine
    taper from PYLON_END_W to 1 over PYLON_PLAN_NOSE, full width, and back to PYLON_END_W over PYLON_PLAN_TAIL (both ends cut, not pointed)."""
    a, b, e = L.PYLON_PLAN_NOSE, L.PYLON_PLAN_TAIL, L.PYLON_END_W
    if s < a:
        return e + (1 - e) * math.sin(0.5 * math.pi * s / a)
    if s > 1.0 - b:
        return e + (1 - e) * math.sin(0.5 * math.pi * (1.0 - s) / b)
    return 1.0


def _pylon_keel(s, h):
    """keel chamfer rise (m) at s for a local height h: the flat keel (= the hardpoint face) runs the whole length except a short chamfer
    at each bottom end (stock FS-20 ends)."""
    fa, fb, r = L.PYLON_CHAMFER
    if s < fa:
        return r * h * (1.0 - s / fa)
    if s > 1.0 - fb:
        return r * h * (s - (1.0 - fb)) / fb
    return 0.0


def _arc(cx, cz, r, a0, a1, n=3):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def pylon_section(x0, y, t, ztr, ztl, zb, rb, rt):
    """one closed pylon section at y: flat vertical sides at x0 +- t, a flat keel at zb, a top line from (right, ztr) to (left, ztl);
    rounded corners rb (keel) / rt (top). Points run top-right -> right side -> keel -> left side -> top-left (16 points)."""
    pts = _arc(x0 + t - rt, ztr - rt, rt, 90, 0) + _arc(x0 + t - rb, zb + rb, rb, 0, -90) +         _arc(x0 - t + rb, zb + rb, rb, -90, -180) + _arc(x0 - t + rt, ztl - rt, rt, 180, 90)
    return [V((px, y, pz)) for px, pz in pts]


def pylon_mesh(hp, fwd, aft, half, skin_tree, n=40):
    """pylon in the stock family (R3 attempt 3, visual review of f26e51a: the round-bottomed boats read as blisters next to stock).
    Flat vertical sides, a flat keel = the hardpoint face (z = hp.z) over the whole length with short end chamfers, the plan width
    narrowing to PYLON_END_W at both cut ends; the nose top falls in a CONCAVE rake (z ~ (s / PYLON_RAKE)^PYLON_RAKE_POW, steepest
    where it meets the skin; not a straight line) from PYLON_BURY inside the skin at s = PYLON_RAKE to PYLON_NOSE_H
    of the hardpoint depth at the front, LEVEL across (symmetric left / right: no pinched peak where the skin slopes); aft of the rake
    the top is PYLON_BURY inside the skin above each side (the side walls pass through the skin: no lip, no gap). Flat end faces.
    Closed shell, paint. Returns the MeshBuf; the section facts go to LOG['pylon_sections']."""
    mb = MeshBuf()
    L_ = fwd + aft

    def skin_z(x, y):
        h = skin_tree.ray_cast(V((x, y, hp.z - 0.01)), V((0, 0, 1)), 1.0)
        if h[0] is None:
            raise SystemExit(f'pylon: no skin above ({x:.3f}, {y:.3f})')
        return h[0].z

    def y_at(s):
        return hp.y + fwd - s * L_
    d_hp = skin_z(hp.x, hp.y) - hp.z
    z_nose = hp.z + L.PYLON_NOSE_H * d_hp
    z_rake = skin_z(hp.x, y_at(L.PYLON_RAKE)) + L.PYLON_BURY            # the rake ends INSIDE the skin: it crosses it, never grazes under it
    ss = sorted(set([0.5 * (1 - math.cos(math.pi * k / n)) for k in range(n + 1)] + [L.PYLON_RAKE, L.PYLON_PLAN_NOSE, 1.0 - L.PYLON_PLAN_TAIL]))
    rings = []
    for s in ss:
        y = y_at(s)
        t = half * _pylon_plan(s)
        line = z_nose + (z_rake - z_nose) * (min(s, 1.0) / L.PYLON_RAKE) ** L.PYLON_RAKE_POW   # concave: steepest where it meets the skin
        zr, zl = skin_z(hp.x + t, y) + L.PYLON_BURY, skin_z(hp.x - t, y) + L.PYLON_BURY
        ztr, ztl = min(line, zr), min(line, zl)                      # raked nose: the level line where it is below the skin
        h = min(ztr, ztl) - hp.z
        zb = hp.z + _pylon_keel(s, h)
        rb, rt = min(L.PYLON_R_BOT, 0.25 * t), min(L.PYLON_R_TOP, 0.2 * t)
        rings.append(pylon_section(hp.x, y, t, ztr, ztl, zb, rb, rt))
    loft(mb, rings, 'paint', closed=True, outward=True)
    fan_cap(mb, rings[0], sum(rings[0], V()) / len(rings[0]), 'paint', V((0, 1, 0)))
    fan_cap(mb, rings[-1], sum(rings[-1], V()) / len(rings[-1]), 'paint', V((0, -1, 0)))
    LOG.setdefault('pylon_sections', {})[f'{hp.x:+.3f}'] = dict(depth_at_hp=round(d_hp, 4), nose_h=round(z_nose - hp.z, 4), rings=len(rings),
                                                                 rake_y=[round(y_at(0), 3), round(y_at(L.PYLON_RAKE), 3)])
    return mb


# ---------------------------------------------------------------------------------------------- gear-down strips
def strip_mesh(path, nrm, across, project, w=None):
    """green strip along `path` (surface points), 5 columns across `across` (unit vectors), each column point projected onto the surface by
    project(q, n) -> (point, normal); top STRIP_PROUD above the surface, bottom STRIP_DEPTH below (closed shell, light_off)."""
    w = L.STRIP_W if w is None else w
    top, bot = [], []
    for p, n_, a in zip(path, nrm, across):
        rt, rb = [], []
        for c in (-0.5, -0.25, 0.0, 0.25, 0.5):
            q, nq = project(p + a * (c * w), n_)
            rt.append(q + nq * L.STRIP_PROUD); rb.append(q - nq * L.STRIP_DEPTH)
        top.append(rt); bot.append(rb)
    mb = MeshBuf()
    _shell(mb, top, bot, 'light_off')
    return mb


def ray_project(tree, reach=0.08):
    def f(q, n_):
        h = tree.ray_cast(q + n_ * reach, -n_, 2 * reach)
        if h[0] is None:
            raise SystemExit(f'strip: ray missed the surface at {tuple(round(x, 3) for x in q)}')
        nn = h[1] if h[1].dot(n_) > 0 else -h[1]
        return h[0], nn
    return f


def _line_on(tree, starts, d):
    """surface points + normals hit by rays from starts along d."""
    path, nrm = [], []
    for s_ in starts:
        h = tree.ray_cast(s_, d, 6.0)
        if h[0] is None:
            raise SystemExit(f'strip: no surface from {tuple(round(x, 3) for x in s_)}')
        path.append(h[0]); nrm.append(h[1] if h[1].dot(d) < 0 else -h[1])
    return path, nrm


def _sill_z(fc, s_, y):
    """the cockpit sill height at y: the highest z whose side ray (from |x| 3 inward) hits the fus_center paint at |x| > 0.2; 2.5 mm
    steps then bisection to 0.05 mm (R3 technical review of f26e51a: the 2.5 mm steps alone gave L / R slopes 0.0196 / 0.0183)."""
    def hit(z):
        h = fc.ray_cast(V((s_ * 3.0, y, z)), V((-s_, 0, 0)), 6.0)
        return h[0] is not None and s_ * h[0].x > 0.2
    for j in range(400):
        z = 1.0 - 0.0025 * j
        if hit(z):
            lo, hi = z, z + 0.0025
            while hi - lo > 0.00005:
                m = 0.5 * (lo + hi)
                lo, hi = (m, hi) if hit(m) else (lo, m)
            return lo
    raise SystemExit(f'strip: no cockpit sill at y {y:.2f}')


def strips(byn):
    out = []
    att = []
    # 1-2 legs: on the oleo, inboard-forward face (above the torque link and the gear lamp; clear of the slot edges when stowed)
    for L_ in 'LR':
        s_ = sd(L_); g = LEG[s_]
        ts = [g['Lk'] * (0.10 + 0.27 * k / 6) for k in range(7)]
        sdir = g['strip_dir']                       # the inboard-forward face (faces the upper skin when stowed: the slot width is fore / aft)
        path = [g['top'] + g['e'] * t + sdir * g['r_oleo'] for t in ts]
        nrm = [sdir] * len(path)
        acr = [g['e'].cross(sdir).normalized()] * len(path)
        top_, e_ = g['top'], g['e']
        def proj(q, n_, top_=top_, e_=e_, r=g['r_oleo']):
            c = top_ + e_ * (q - top_).dot(e_)
            d = (q - c); d = d - e_ * d.dot(e_)
            d.normalize()
            return c + d * r, d
        out.append(Part(f'slimelight_leg_{L_}', f'gear_main_{L_}_strut', path[3], strip_mesh(path, nrm, acr, proj), info=dict(kind='gear_light', on='oleo front')))
        att.append((f'slimelight_leg_{L_}', path[3], [f'gear_main_{L_}_strut']))
    # 3-4 leg doors: down the outer face of the A6M2 leg cover (down pose)
    for L_ in 'LR':
        s_ = sd(L_)
        cov = _bvh_part(byn[f'gear_main_{L_}_strut'], ('paint',))
        starts = [V((s_ * 3.0, 0.43 + 0.10 * k / 6, -0.42 - 0.66 * k / 6)) for k in range(7)]      # down the leg-slot strip of the cover
        path, nrm = _line_on(cov, starts, V((-s_, 0, 0)))
        acr = [n_.cross((path[min(i + 1, 6)] - path[max(i - 1, 0)]).normalized()).normalized() for i, n_ in enumerate(nrm)]
        out.append(Part(f'slimelight_door_{L_}', f'gear_main_{L_}_strut', path[3], strip_mesh(path, nrm, acr, ray_project(cov), w=L.STRIP_W_DOOR), info=dict(kind='gear_light', on='leg cover')))
        att.append((f'slimelight_door_{L_}', path[3], [f'gear_main_{L_}_strut']))
    # 5-6 fuselage sides under the cockpit: parallel to the cockpit sill line (R3 attempt 2, visual review: the attempt-1 strip at a fixed
    # z with its ends square to y read as a tilted, stuck-on decal), FUS_STRIP_BELOW_SILL under it, ends square to the strip
    fc = _bvh_part(byn['fus_center'])
    for L_ in 'LR':
        s_ = sd(L_)
        y0, y1 = L.FUS_STRIP_Y
        ys = [y0 + (y1 - y0) * k / 8 for k in range(9)]
        sill = []
        for y in ys:
            sill.append(_sill_z(fc, s_, y))
        my, mz = sum(ys) / 9, sum(sill) / 9
        b_ = sum((y - my) * (z - mz) for y, z in zip(ys, sill)) / sum((y - my) ** 2 for y in ys)
        starts = [V((s_ * 3.0, y, mz + b_ * (y - my) - L.FUS_STRIP_BELOW_SILL)) for y in ys]
        path, nrm = _line_on(fc, starts, V((-s_, 0, 0)))
        acr = [n_.cross((path[min(i + 1, 8)] - path[max(i - 1, 0)]).normalized()).normalized() for i, n_ in enumerate(nrm)]
        LOG.setdefault('fus_strip', {})[L_] = dict(sill_slope=round(b_, 4), sill_z_mid=round(mz, 3))
        out.append(Part(f'slimelight_fus_{L_}', 'fus_center', path[4], strip_mesh(path, nrm, acr, ray_project(fc)), info=dict(kind='gear_light', on='fuselage side')))
        att.append((f'slimelight_fus_{L_}', path[4], ['fus_center']))
    # 7-8 wing roots: chordwise on top of wing_inner just outboard of the root break
    for L_ in 'LR':
        s_ = sd(L_)
        wt = _bvh_part(byn[f'wing_inner_{L_}'])
        starts = [V((s_ * 1.12, 0.28 - 0.72 * k / 8, 2.0)) for k in range(9)]
        path, nrm = _line_on(wt, starts, V((0, 0, -1)))
        acr = [n_.cross(V((0, 1, 0))).normalized() for n_ in nrm]
        out.append(Part(f'slimelight_root_{L_}', f'wing_inner_{L_}', path[4], strip_mesh(path, nrm, acr, ray_project(wt)), info=dict(kind='gear_light', on='wing root top')))
        att.append((f'slimelight_root_{L_}', path[4], [f'wing_inner_{L_}']))
    # 9 spine behind the canopy (fus_rear turtle deck)
    fr = _bvh_part(byn['fus_rear'])
    starts = [V((0.0, -2.86 - 0.80 * k / 8, 2.0)) for k in range(9)]
    path, nrm = _line_on(fr, starts, V((0, 0, -1)))
    acr = [(V((1, 0, 0)) - n_ * n_.x).normalized() for n_ in nrm]
    out.append(Part('slimelight_spine', 'fus_rear', path[4], strip_mesh(path, nrm, acr, ray_project(fr)), info=dict(kind='gear_light', on='spine')))
    att.append(('slimelight_spine', path[4], ['fus_rear']))
    # 10-11 fin sides: vertical, 0.22 m behind the fin LE
    ft = _bvh_part(byn['fin'])
    for L_ in 'LR':
        s_ = sd(L_)
        path, nrm = [], []
        for k in range(7):
            z = 0.55 + 0.65 * k / 6
            le = None
            for j in range(160):
                y = -4.10 - 0.01 * j
                if ft.ray_cast(V((s_ * 1.0, y, z)), V((-s_, 0, 0)), 2.0)[0] is not None:
                    le = y; break
            pa, na = _line_on(ft, [V((s_ * 1.0, le - 0.22, z))], V((-s_, 0, 0)))
            path += pa; nrm += na
        acr = [n_.cross((path[min(i + 1, 6)] - path[max(i - 1, 0)]).normalized()).normalized() for i, n_ in enumerate(nrm)]
        out.append(Part(f'slimelight_fin_{L_}', 'fin', path[3], strip_mesh(path, nrm, acr, ray_project(ft)), info=dict(kind='gear_light', on='fin side')))
        att.append((f'slimelight_fin_{L_}', path[3], ['fin']))
    return out, att


# ---------------------------------------------------------------------------------------------- the after-pack step
def after_pack(byn):
    """the R3 objects made after the livery pack; returns (parts, attach rows, facts)."""
    out, att = [], []
    facts = dict()
    for L_ in 'LR':
        s_ = sd(L_)
        g = Part(f'gun30_{L_}', f'wing_inner_{L_}', le_point(s_), gun_exterior(s_), info=dict(kind='gun_barrel', note='LF-40 R3 30 mm barrel'))
        bm, rx, bx = gun_bay(s_)
        bay = Part(f'gun30_bay_{L_}', f'wing_inner_{L_}', rx[0], bm, info=dict(kind='internals', note='LF-40 R3 30 mm receiver + belt box'))
        facts.setdefault('bay_rx', {})[L_] = rx              # the rib / spar pieces are taken out of the BUILT object (clear_gun_bay_obj)
        bw = borrow_uvs_box([g], [byn[f'wing_inner_{L_}']], lambda c, s_=s_: 1.70 < s_ * c.x < 2.15 and c.y > 0.35 and -0.45 < c.z < -0.10)
        facts.setdefault('borrow_worst_mm', {})[f'gun30_{L_}'] = round(bw * 1000, 2)
        out += [g, bay]
        att += [(g.name, le_point(s_) - V((0, 0.05, 0)), [f'wing_inner_{L_}']), (bay.name, rx[0], [f'wing_inner_{L_}'])]
    hps = {}
    for kind, (parent, hp, fwd, aft, half) in L.PYLONS.items():
        sides = (('', 1),) if kind == 'centre' else (('_L', -1), ('_R', 1))
        for suf, s_ in sides:
            pn = parent if kind == 'centre' else f'{parent}{suf}'
            h = V((s_ * hp[0], hp[1], hp[2]))
            skin = [byn[pn]] + ([byn['wing_C']] if kind == 'centre' else [])      # the belly under the centre section is wing_C
            tree = _bvh_part(skin)
            mb = pylon_mesh(h, fwd, aft, half, tree)
            p = Part(f'pylon_{kind}{suf}', pn, h + V((0, 0, 0.05)), mb, info=dict(kind='pylon', hardpoint=f'hp_{kind}{suf}', note='LF-40 R3 pylon; not in any collider'))
            bw = borrow_uvs_box([p], skin, lambda c, h=h: abs(c.x - h.x) < 0.30 and abs(c.y - h.y) < 0.80 and c.z < h.z + 0.30)
            facts.setdefault('borrow_worst_mm', {})[p.name] = round(bw * 1000, 2)
            out.append(p)
            out.append(Part(f'hp_{kind}{suf}', pn, h, None, info=dict(kind='hardpoint', note='pylon bottom face (stock mount convention)')))
            hs = tree.ray_cast(V((h.x, h.y, h.z - 0.01)), V((0, 0, 1)), 1.0)[0]
            att.append((p.name, hs + V((0, 0, 0.002)), [pn]))                           # the pylon root on the skin
            hps[f'hp_{kind}{suf}'] = [round(x, 4) for x in h]
    facts['hardpoints'] = hps
    st, sa = strips(byn)
    out += st; att += sa
    for s_, lm in LENS.items():
        L_ = 'L' if s_ < 0 else 'R'
        c = sum(lm.verts, V()) / len(lm.verts)
        out.append(Part(f'navlight_{L_}', f'wing_fold_{L_}', c, lm, info=dict(kind='nav_light', note='LF-40 R3 flush LED lens (stock NavLights)')))
        att.append((f'navlight_{L_}', c, [f'wing_fold_{L_}']))
    for o, p, t in att:
        AP.attach(o, p, t)
    facts['strips'] = [p.name for p in st]
    facts.update(LOG)
    return out, facts
