"""LF-40 R5 internals / damage objects (docs/lf40_design.md 11, 15 R5): what section 11 lists behind the holes that the inherited A6M2 r8o
damage scheme (open break faces with set-back frames, lined wing cavities, rounded tank cells, checks_r8 C1-C11) does not already give the
LF-40. Built AFTER the livery pack as separate child objects with no paint face, so the livery atlas, the part meshes and every A6M2 row
are unchanged.

  avionics_rear      fus_rear: the avionics bay (design 3.2 "fus_rear (avionics bay)", 11 "fus_rear avionics as dark units, not a
                     section plate"): two cross beams on the faces of the frames at y ~-3.18 / -3.53, one tray over both, three hard-edged
                     LRU boxes (flight computer, jammer, datalink) side by side flat on the tray with hold-down clamps, connector blocks,
                     cables into a harness along the forward beam (R5 attempt 2; attempt 1: rails, rounded units, three-plug faces)
  armour_seat        fus_center: armour behind the seat (design 11; R5 attempt 2): a 12 mm back plate on four stand-off pads on the
                     cockpit rear bulkhead (y ~-1.416), cut to the bay up to under the deck, and a 12 mm head / shoulder plate standing
                     on the deck behind the headrest up to z 0.90, inside the glazing, on two angle brackets and two braces
  engine_accessories fus_engine: the two starter-generators of design 3.3 on the aft face of the duct back wall / gearbox (below the
                     cores, between the cans and above the jet pipes), each with a mounting flange and a terminal box; each side placed
                     on its own (attempt 2: no mirrored pair)
  bolts_<part>_<end> the bolted-ring look of design 11 (the root 0.95..-2.70 "gets a bolt-flange frame look"): hex bolt heads on the
                     set-back end frames at both root joints (fus_center front / aft) and on the mating frames (fus_engine aft, fus_rear
                     front)

Every object is placed by ray / nearest queries on its part's own BUILT mesh buffer (no hand coordinates for contact points): each piece
rests 0.3-0.5 mm off the face it mounts on (joined, never interpenetrating; check_r5_lf40 measures touch <= 3 mm and 0 triangle overlaps).
"""
import math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import a6m2_spec as S
import a6m2_parts as AP
import a6m2_internals as AI
from b25h_geom import MeshBuf, cylinder, box, circle_pts, loft, fan_cap
from b25h_parts import Part
import lf40_spec as L

K = S.K
LOG = {}
GAP = 0.0004                  # every mounted piece stands this far off its mounting face (no coplanar / overlapping faces)


def part_tree(mb):
    """BVH of a MeshBuf (world) + the material of each polygon."""
    tris, mats = [], []
    for f in mb.faces:
        tris.append(f['idx']); mats.append(f['mat'])
    return BVHTree.FromPolygons([V(v) for v in mb.verts], tris), mats


def face_info(mb):
    out = []
    for f in mb.faces:
        pts = [mb.verts[i] for i in f['idx']]
        n = V()
        for k in range(1, len(pts) - 1):
            n += (pts[k] - pts[0]).cross(pts[k + 1] - pts[0])
        a = n.length / 2
        if a < 1e-9:
            continue
        out.append(dict(c=sum(pts, V()) / len(pts), n=n.normalized(), a=a, mat=f['mat'], pts=pts))
    return out


def rcell(mb, c, half, n=5.0, mat='metal_dark'):
    return AI.rcell(mb, c, half, axis='y', n=n, N=24, M=12, mat=mat)


def hexbolt(mb, p, n, r=0.0055, h=0.004, mat='gear'):
    cylinder(mb, p + n * GAP, p + n * (GAP + h), r, N=6, mat=mat, smooth=False)


# ---------------------------------------------------------------------------------------------- shared shapes (R5 attempt 2)
def bevel_box(mb, c, half, b, mat):
    """hard-edged box (the stock FS-12 internals / LRU look, R5 attempt 2): centre c, half sizes, every edge chamfered b, flat shaded.
    Four 8-point rings lofted + two fan caps; closed, outward."""
    c = V(c)
    hx, hy, hz = half

    def ring(z, ax, ay, k):
        return [c + V(p) for p in ((ax, ay - k, z), (ax - k, ay, z), (-ax + k, ay, z), (-ax, ay - k, z),
                                   (-ax, -ay + k, z), (-ax + k, -ay, z), (ax - k, -ay, z), (ax, -ay + k, z))]
    rings = [ring(-hz, hx - b, hy - b, 0.5 * b), ring(-hz + b, hx, hy, b), ring(hz - b, hx, hy, b), ring(hz, hx - b, hy - b, 0.5 * b)]
    loft(mb, rings, mat, closed=True, outward=True, smooth=False)
    fan_cap(mb, rings[0], c - V((0, 0, hz)), mat, V((0, 0, -1)))
    fan_cap(mb, rings[-1], c + V((0, 0, hz)), mat, V((0, 0, 1)))


def chaikin(poly, it=2):
    for _ in range(it):
        out = []
        n = len(poly)
        for i in range(n):
            a, b_ = poly[i], poly[(i + 1) % n]
            out += [(0.75 * a[0] + 0.25 * b_[0], 0.75 * a[1] + 0.25 * b_[1]), (0.25 * a[0] + 0.75 * b_[0], 0.25 * a[1] + 0.75 * b_[1])]
        poly = out
    return poly


def region_outline(inside, centre, n=72, rmax=0.8, tol=0.0002):
    """star-shaped outline (x, z) of the region inside(x, z) seen from centre: per angle, the boundary radius by bisection."""
    cx, cz = centre
    out = []
    for k in range(n):
        th = 2 * math.pi * (k + 0.5) / n
        dx, dz = math.cos(th), math.sin(th)
        lo, hi = 0.0, rmax
        if not inside(cx, cz):
            raise SystemExit('lf40_damage.region_outline: centre outside the region')
        while hi - lo > tol:
            m = (lo + hi) / 2
            if inside(cx + dx * m, cz + dz * m):
                lo = m
            else:
                hi = m
        out.append((cx + dx * lo, cz + dz * lo))
    return out


def outline_plate(mb, poly, y_back, t, ch, mat):
    """a plate of thickness t from y_back forward (+y) on a star-shaped (x, z) outline, the front edge chamfered ch; closed, flat shaded."""
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)

    def ring(y, d):
        r = []
        for x, z in poly:
            v = V((cx - x, 0, cz - z))
            r.append(V((x, y, z)) + (v.normalized() * d if v.length > 1e-9 else V()))
        return r
    rings = [ring(y_back, 0.0), ring(y_back + t - ch, 0.0), ring(y_back + t, ch)]
    loft(mb, rings, mat, closed=True, outward=True, smooth=False)
    fan_cap(mb, rings[0], V((cx, y_back, cz)), mat, V((0, -1, 0)))
    fan_cap(mb, rings[-1], V((cx, y_back + t, cz)), mat, V((0, 1, 0)))
    return (cx, cz)


def bezier(p0, p1, p2, p3, n=18):
    out = []
    for i in range(n + 1):
        u = i / n
        out.append(p0 * (1 - u) ** 3 + p1 * 3 * u * (1 - u) ** 2 + p2 * 3 * u * u * (1 - u) + p3 * u ** 3)
    return out


def sweep_tube(mb, path, r, N=10, mat='metal_dark'):
    """closed round tube along a point path (parallel-transport frames), both ends capped."""
    path = [V(p) for p in path]
    n = len(path)
    T = [(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized() for i in range(n)]
    u = T[0].orthogonal().normalized()
    rings = []
    for i in range(n):
        if i:
            u = T[i - 1].rotation_difference(T[i]) @ u
            u = (u - T[i] * u.dot(T[i])).normalized()
        w = T[i].cross(u)
        rings.append([path[i] + (u * math.cos(2 * math.pi * k / N) + w * math.sin(2 * math.pi * k / N)) * r for k in range(N)])
    loft(mb, rings, mat, closed=True, outward=True, smooth=True)
    fan_cap(mb, rings[0], path[0], mat, -T[0])
    fan_cap(mb, rings[-1], path[-1], mat, T[-1])


# ---------------------------------------------------------------------------------------------- avionics bay (fus_rear)
def frame_faces(fi, y_target, facing, win=0.05):
    """structure faces of a fuselage frame near y_target whose normal is +-y (facing = +1 / -1)."""
    return [f for f in fi if f['mat'] == 'structure' and f['n'].y * facing > 0.95 and abs(f['c'].y - y_target) < win]


def avionics(byn):
    """R5 attempt 2: two cross beams on the bay frames (as attempt 1), ONE 4 mm tray over both beams, three hard-edged LRU boxes side by side
    across it (each flat on the tray, 0.4 mm above it over its whole footprint), two front hold-down clamps per unit, a connector block + round
    connector + data plate on each front face, a cable from each connector into a harness that lies on the tray along the forward beam, held by
    three collar clamps. Side by side, so every unit faces both breaks (attempt 1 hid the flight computer behind the datalink)."""
    mb_r = byn['fus_rear'].mesh
    T, mats = part_tree(mb_r)
    fi = face_info(mb_r)
    y1, y2 = L.AVI_FRAMES
    f1 = frame_faces(fi, y1, -1)            # frame 1: its AFT face (the bay side)
    f2 = frame_faces(fi, y2, +1)            # frame 2: its FORWARD face
    if not f1 or not f2:
        raise SystemExit(f'lf40_damage.avionics: frame faces not found near {y1} / {y2}')
    ya = min(f['c'].y for f in f1)          # bay forward boundary (aft face of frame 1)
    yb = max(f['c'].y for f in f2)          # bay aft boundary (forward face of frame 2)
    zt = L.AVI_TRAY_Z
    mb = MeshBuf()
    bw, bh = L.AVI_BEAM
    beams = []
    for yf, sg in ((ya, -1), (yb, +1)):     # the beam sits against the frame face, on the bay side
        yc = yf + sg * (GAP + bw / 2)
        xs = []
        for sx in (1, -1):                  # every long edge of the beam ends GAP short of the first face (frame / skin) it meets
            for dy in (-bw / 2, bw / 2):
                for dz in (-bh, 0.0):
                    h = T.ray_cast(V((0, yc + dy * 0.999, zt + dz * 0.999)), V((sx, 0, 0)), 1.0)
                    if h[0] is None:
                        raise SystemExit('lf40_damage.avionics: no side wall for the beam')
                    xs.append(abs(h[0].x) - GAP)
        xe = min(xs)
        box(mb, (0, yc, zt - bh / 2), (2 * xe, bw, bh), 'structure')
        beams.append(dict(y=round(yc, 4), half_x=round(xe, 4), frame_face_y=round(yf, 4)))
    # the tray: one plate over both beams, frame face to frame face (GAP off each), inside the shorter beam end
    tt = L.AVI_TRAY_T
    txe = min(b_['half_x'] for b_ in beams) - L.AVI_TRAY_IN
    ty0, ty1 = ya - GAP, yb + GAP
    box(mb, (0, (ty0 + ty1) / 2, zt + GAP + tt / 2), (2 * txe, abs(ty0 - ty1), tt), 'structure')
    ztop = zt + GAP + tt                                     # tray top
    # harness: on the tray, along the forward beam, 3 mm aft of the frame face
    rh = L.AVI_HARNESS_R
    yh, zh = ya - GAP - 0.003 - rh, ztop + GAP + rh
    W = sum(2 * u[1][0] for u in L.AVI_UNITS) + L.AVI_UNIT_GAP_X * (len(L.AVI_UNITS) - 1)
    x0 = -W / 2
    yfront0 = ya - GAP - bw - L.AVI_UNIT_FRONT
    units, cables_x = [], []
    for k, (nm, half) in enumerate(L.AVI_UNITS):
        hx, hy, hz = half
        xc = x0 + hx
        x0 += 2 * hx + L.AVI_UNIT_GAP_X
        yf = yfront0 - L.AVI_UNIT_STAGGER[k]                 # unit front face
        c = V((xc, yf - hy, ztop + GAP + hz))                 # flat on the tray: its bottom face GAP above the tray top
        bevel_box(mb, c, half, L.AVI_BEVEL, 'metal_dark')
        zb = ztop + GAP                                       # unit bottom
        # two front hold-down clamps: base plate on the tray, upright against the front face, knurled knob
        for su in (-1, 1):
            xk = xc + su * (hx - 0.020)
            box(mb, (xk, yf + GAP + 0.015, ztop + GAP + 0.0015), (0.026, 0.030, 0.003), 'gear')
            box(mb, (xk, yf + GAP + 0.0015, ztop + GAP + 0.012), (0.026, 0.003, 0.024), 'gear')
            cylinder(mb, V((xk, yf + GAP + 0.002, zb + 0.013)), V((xk, yf + GAP + 0.016, zb + 0.013)), 0.0070, N=10, mat='metal_dark', smooth=False)
        # connector block (lower left of the face) with one round connector, a data plate (upper right)
        xcn, zcn = xc - 0.25 * hx, zb + 0.55 * 2 * hz
        box(mb, (xcn, yf + 0.006, zcn), (0.050, 0.016, 0.026), 'gear')
        xs_ = xcn + 0.008
        cylinder(mb, V((xs_, yf + 0.013, zcn)), V((xs_, yf + 0.024, zcn)), 0.0095, N=14, mat='gear')
        box(mb, (xc + 0.45 * hx, yf + GAP + 0.00075, zb + 0.80 * 2 * hz), (0.040, 0.0015, 0.020), 'structure')
        # the cable: out of the connector forward, down into the harness
        p0, p3 = V((xs_, yf + 0.020, zcn)), V((xs_, yh, zh + 0.002))
        dy, dz = p3.y - p0.y, p0.z - p3.z
        sweep_tube(mb, bezier(p0, p0 + V((0, 0.55 * dy, 0)), p3 + V((0, 0, 0.55 * dz)), p3), L.AVI_CABLE_R, N=10, mat='metal_dark')
        cables_x.append(xs_)
        units.append(dict(name=nm, c=[round(q, 4) for q in c], half=list(half), front_y=round(yf, 4), bottom_z=round(zb, 4)))
    hx0, hx1 = min(cables_x) - 0.05, max(cables_x) + 0.05
    cylinder(mb, V((hx0, yh, zh)), V((hx1, yh, zh)), rh, N=14, mat='metal_dark')
    for xq in (hx0 + 0.03, (hx0 + hx1) / 2, hx1 - 0.03):     # collar clamps, sunk 2 mm into the tray
        cylinder(mb, V((xq - 0.006, yh, zh)), V((xq + 0.006, yh, zh)), rh + 0.0025, N=14, mat='gear', smooth=False)
    LOG['avionics'] = dict(bay_y=[round(ya, 4), round(yb, 4)], tray_z=zt, tray=dict(half_x=round(txe, 4), y=[round(ty0, 4), round(ty1, 4)], top_z=round(ztop, 4)),
                           beams=beams, harness=dict(y=round(yh, 4), z=round(zh, 4), x=[round(hx0, 4), round(hx1, 4)], r=rh), units=units)
    pivot = V((0, (ya + yb) / 2, zt))
    att = (V((beams[0]['half_x'], beams[0]['y'], zt - bh / 2)), ['fus_rear'])
    return Part('avionics_rear', 'fus_rear', pivot, mb, info=dict(kind='internals', note='LF-40 R5 avionics bay (flight computer, jammer, datalink)')), att


# ---------------------------------------------------------------------------------------------- armour behind the seat (root)
def armour(byn):
    """R5 attempt 2 (visual review: the attempt-1 plate covered the seat bucket only and could not be seen):
      back plate  12 mm, on four stand-off pads on the cockpit rear bulkhead's forward face, cut to the bay: sides ARM_SIDE_IN inside the
                  side walls (at most ARM_BACK_HALF), top ARM_TOP_IN under the deck / bulkhead top (the outline found by rays, star-shaped, corners rounded)
      head plate  12 mm, standing ON the deck behind the headrest (front face ARM_HEAD_FRONT), its foot following the deck curve GAP above
                  it, up to ARM_HEAD_TOP, its sides ARM_HEAD_GLASS inside the hood / rear glazing inner surfaces (frames included); two
                  angle brackets on the deck and two braces aft to the deck, bolt heads on the front face
    The stock seat moves UP and FORWARD on its rail (13.3 deg forward of vertical, R0 stock facts), so nothing aft of its back is in its path."""
    import lf40_cockpit as LK
    mb_c = byn['fus_center'].mesh
    T, mats = part_tree(mb_c)
    hits = []
    for z in (0.10, 0.25, 0.40):            # the bulkhead's forward face: first hit going aft from inside the cockpit
        h = T.ray_cast(V((0, L.ARM_PROBE_Y, z)), V((0, -1, 0)), 0.5)
        if h[0] is None:
            raise SystemExit('lf40_damage.armour: no rear bulkhead')
        hits.append((h[0].y, mats[h[2]]))
    yw = max(y for y, m in hits)
    t = L.ARM_T
    yb = yw + GAP + L.ARM_PAD                 # back plate back face
    zf = max(AP.cockpit_floor_z() + 0.04, L.ARM_Z0)
    ys_b = (yw + 0.002, yb + t / 2, yb + t + 0.003)

    def side_x(z, ys, tree, up=1.0):
        xs = []
        for y in ys:
            h = tree.ray_cast(V((0, y, z)), V((1, 0, 0)), up)
            if h[0] is not None:
                xs.append(h[0].x)
        return min(xs) if xs else None

    def top_b(x):
        zs = []
        for y in ys_b:
            h = T.ray_cast(V((x, y, zf + 0.05)), V((0, 0, 1)), 1.0)
            if h[0] is not None:
                zs.append(h[0].z)
        return min(zs) if zs else -9.0

    def in_back(x, z):
        if z < zf or z > top_b(abs(x)) - L.ARM_TOP_IN:
            return False
        w = side_x(z, ys_b, T)
        return w is not None and abs(x) <= min(w - L.ARM_SIDE_IN, L.ARM_BACK_HALF)
    zc_b = (zf + top_b(0.0) - L.ARM_TOP_IN) / 2
    poly_b = chaikin(region_outline(in_back, (0.0, zc_b), n=72), 2)
    mb = MeshBuf()
    outline_plate(mb, poly_b, yb, t, 0.003, 'metal_dark')
    pads, bolts = [], []
    for zq in (zf + 0.045, top_b(0.0) - L.ARM_TOP_IN - 0.050):
        lo, hi = 0.0, 0.6                                       # the widest x on the outline at this height, less 40 mm
        while hi - lo > 0.0005:
            m = (lo + hi) / 2
            lo, hi = (m, hi) if in_back(m, zq) else (lo, m)
        for sx in (1, -1):
            p = V((sx * (lo - 0.040), 0, zq))
            h = T.ray_cast(V((p.x, yb, p.z)), V((0, -1, 0)), 0.05)       # the pad must land on the bulkhead face
            if h[0] is None or abs(h[0].y - yw) > 0.002:
                raise SystemExit(f'lf40_damage.armour: no bulkhead face behind the pad at {p.x:.3f} {p.z:.3f}')
            cylinder(mb, V((p.x, yw + GAP, p.z)), V((p.x, yb + 0.002, p.z)), 0.012, N=12, mat='gear')
            hexbolt(mb, V((p.x, yb + t, p.z)), V((0, 1, 0)), r=0.007, h=0.005)
            pads.append([round(p.x, 4), round(p.z, 4)])
    # ---------------- head plate on the deck
    yhf = L.ARM_HEAD_FRONT
    yhb = yhf - t
    can = MeshBuf()
    for nm in ('canopy_hood', 'ckcanopy_hood', 'canopy_rear', 'ckcanopy_fixed'):
        if nm in byn and byn[nm].mesh is not None:
            can.extend(byn[nm].mesh)
    CT, _ = part_tree(can)
    ys_h = (yhf + 0.004, (yhf + yhb) / 2, yhb - 0.004)

    def deck(x, y):
        h = T.ray_cast(V((x, y, 1.4)), V((0, 0, -1)), 1.2)
        return (h[0].z, h[1]) if h[0] is not None else (None, None)

    ys_d = [yhb - 0.006 + 0.002 * k for k in range(int(round((t + 0.012) / 0.002)) + 1)]

    def deck_top(x):
        # the highest deck point under the plate's footprint (every 2 mm across the thickness +- 6 mm, x +- 3 mm): the foot never dips into it
        zs = [deck(xx, y)[0] for y in ys_d for xx in (x - 0.003, x, x + 0.003)]
        return max(zs) if all(z is not None for z in zs) else 9.0

    def in_head(x, z):
        if z > L.ARM_HEAD_TOP or z < deck_top(abs(x)) + GAP:
            return False
        w = side_x(z, ys_h, CT)
        if w is None or abs(x) > w:
            return False
        # 3D clearance to every canopy surface (frames incl.) on both plate faces: a side ray misses a bow's rounded corner
        return all(CT.find_nearest(V((x, y, z)))[3] >= L.ARM_HEAD_GLASS for y in (yhf, yhb))
    zd0 = deck_top(0.0)
    poly_h = chaikin(region_outline(in_head, (0.0, (zd0 + L.ARM_HEAD_TOP) / 2), n=96), 2)
    outline_plate(mb, poly_h, yhb, t, 0.003, 'metal_dark')
    xb = L.ARM_HEAD_BRACKET_X
    brackets = []
    for sx in (1, -1):
        x = sx * xb
        # angle bracket: an upright on the plate's back face, a foot on the deck (turned to the deck normal there)
        yfoot = yhb - GAP - 0.0175
        zd, nd = deck(x, yfoot)
        nd = V(nd).normalized()
        rot = V((0, 0, 1)).rotation_difference(nd)
        box(mb, V((x, yfoot, zd)) + nd * (GAP + 0.0015), (0.030, 0.035, 0.003), 'gear', rot=rot)
        zfoot = max(deck_top(abs(x) - 0.015), deck_top(abs(x) + 0.015)) + GAP      # the upright's whole width clears the sloping deck
        box(mb, (x, yhb - GAP - 0.0015, zfoot + 0.022), (0.030, 0.003, 0.044), 'gear')
        # brace: from the plate back at z 0.80 down aft to a pad on the deck
        zp, np_ = deck(x, L.ARM_HEAD_BRACE_Y)
        np_ = V(np_).normalized()
        pc = V((x, L.ARM_HEAD_BRACE_Y, zp)) + np_ * (GAP + 0.002)
        box(mb, pc, (0.030, 0.040, 0.004), 'gear', rot=V((0, 0, 1)).rotation_difference(np_))
        ptop = V((x, yhb + 0.004, 0.800))
        cylinder(mb, ptop, pc + np_ * 0.004, 0.007, N=12, mat='gear')
        # bolt heads on the front face: one at the bracket, one at the brace
        for zq in (zfoot + 0.024, 0.800):
            hexbolt(mb, V((x, yhf, zq)), V((0, 1, 0)), r=0.007, h=0.005)
        brackets.append(dict(x=round(x, 3), deck_z=round(zd, 4), brace_deck_z=round(zp, 4)))
    hz_ = [p[1] for p in poly_h]
    LOG['armour'] = dict(bulkhead_y=round(yw, 4), bulkhead_mat=hits[0][1],
                         back=dict(y=[round(yb, 4), round(yb + t, 4)], z=[round(min(p[1] for p in poly_b), 4), round(max(p[1] for p in poly_b), 4)],
                                   half_x=round(max(abs(p[0]) for p in poly_b), 4), pads=pads),
                         head=dict(y=[round(yhb, 4), round(yhf, 4)], z=[round(min(hz_), 4), round(max(hz_), 4)], deck_z0=round(zd0, 4),
                                   half_x=round(max(abs(p[0]) for p in poly_h), 4), brackets=brackets))
    c = V((0, yb + t / 2, zc_b))
    return Part('armour_seat', 'fus_center', c, mb, info=dict(kind='internals', note='LF-40 R5 back + head armour plates behind the seat')), \
        (V((pads[0][0], yw, pads[0][1])), ['fus_center'])


# ---------------------------------------------------------------------------------------------- starter-generators (fus_engine)
def generators(byn):
    """R5 attempt 2 (visual review: the mirrored pair read as a face from below): each side placed by its own search with its own target and
    length, each with a terminal box at its own clock angle; every surface point >= GEN_CLEAR from the rest of fus_engine (the flange
    excepted), inside the cowl."""
    mb_e = byn['fus_engine'].mesh
    T, mats = part_tree(mb_e)
    r = L.GEN_R
    from mathutils import Euler
    mb = MeshBuf()
    facts = {}
    first = None
    for side, sx in (('L', -1), ('R', 1)):
        cfg = L.GEN_SIDES[side]
        ln = cfg['length']
        td = V((sx * cfg['term'][0], 0, cfg['term'][1])).normalized()        # terminal box direction (x-z)
        best = None
        for ix in range(16):
            ax = r + L.GEN_FLANGE + 0.012 + 0.010 * ix
            x = sx * ax
            for iz in range(41):
                z = L.GEN_Z_RANGE[0] + (L.GEN_Z_RANGE[1] - L.GEN_Z_RANGE[0]) * iz / 40
                h = T.ray_cast(V((x, L.GEN_PROBE_Y, z)), V((0, 1, 0)), 0.5)       # the mounting face ahead (duct back wall / gearbox)
                if h[0] is None or h[1].y > -0.9:
                    continue
                yf = h[0].y - GAP
                ok, dmin = True, 9.0
                pts = []
                for k in range(9):
                    yy = yf - 0.0015 - (ln - 0.003) * k / 8
                    pts += [(k == 0, p) for p in circle_pts(V((x, yy, z)), V((0, 1, 0)), r + L.GEN_FLANGE * (k == 0), 16, ref=V((0, 0, 1)))]
                tc = V((x, yf - ln / 2, z)) + td * (r + 0.008)
                for a_ in (-1, 1):
                    for b_ in (-1, 1):
                        for c_ in (-1, 1):
                            pts.append((False, tc + td * (0.012 * a_) + V((0, 0.0225 * b_, 0)) + td.cross(V((0, 1, 0))) * (0.016 * c_)))
                for front, p in pts:
                    loc, nn, ti, d = T.find_nearest(p)
                    if loc is None:
                        continue
                    if front and loc.y > yf - 0.002:          # the front ring is ON the mounting face: not a clearance point
                        continue
                    dmin = min(dmin, d)
                    if d < L.GEN_CLEAR:
                        ok = False
                        break
                if ok and T.ray_cast(V((x, yf - ln / 2, z)), V((x, 0, z)).normalized(), 1.0)[0] is None:      # inside the cowl
                    ok = False
                score = math.hypot(ax - cfg['target'][0], z - cfg['target'][1])
                if ok and (best is None or score < best[4]):
                    best = (dmin, x, z, yf, score)
        if best is None:
            raise SystemExit(f'lf40_damage.generators: no clear place for the {side} starter-generator')
        dmin, x, z, yf, _ = best
        cylinder(mb, V((x, yf, z)), V((x, yf - 0.012, z)), r + L.GEN_FLANGE, N=24, mat='engine')          # mounting flange on the face
        cylinder(mb, V((x, yf - 0.012, z)), V((x, yf - ln, z)), r, r * 0.92, N=24, mat='engine')            # generator body
        for yb_ in (yf - 0.05, yf - 0.10)[:1 if ln < 0.14 else 2]:
            rl = r * (1 - 0.08 * (yf - 0.012 - yb_) / (ln - 0.012))
            cylinder(mb, V((x, yb_, z)), V((x, yb_ - 0.008, z)), rl + 0.003, N=24, mat='metal_dark')          # cooling bands
        cylinder(mb, V((x, yf - ln, z)), V((x, yf - ln - 0.025, z)), 0.022, 0.016, N=12, mat='metal_dark')    # aft vent cap
        th = math.atan2(-td.z, td.x)
        tc = V((x, yf - ln / 2, z)) + td * (r + 0.008)
        box(mb, tc, (0.024, 0.045, 0.032), 'gear', rot=Euler((0, th, 0)).to_quaternion())                    # terminal box, sunk 4 mm into the body
        facts[side] = dict(x=round(x, 4), z=round(z, 4), face_y=round(yf, 4), length=ln, terminal_dir=[round(td.x, 3), round(td.z, 3)], clearance_mm=round(dmin * 1000, 1))
        if first is None:
            first = (x, yf, z)
    LOG['generators'] = dict(r=r, sides=facts, clearance_mm=min(v['clearance_mm'] for v in facts.values()))
    x, yf, z = first
    return Part('engine_accessories', 'fus_engine', V((0, yf - 0.07, z)), mb, info=dict(kind='internals', note='LF-40 R5 two starter-generators')), (V((x, yf + GAP, z)), ['fus_engine'])


# ---------------------------------------------------------------------------------------------- bolted end frames (design 11)
def bolt_rings(byn):
    ye, yr = S.ENGINE_AFT_Y * K, S.REAR_FWD_Y * K
    out, att, facts = [], [], {}
    for part, yb, sg, tag in (('fus_center', ye, 1, 'fwd'), ('fus_center', yr, -1, 'aft'), ('fus_engine', ye, -1, 'aft'), ('fus_rear', yr, 1, 'fwd')):
        mb_p = byn[part].mesh
        fi = face_info(mb_p)
        tb_ = MeshBuf()
        for q in [part] + (['wing_C', 'fillet_L', 'fillet_R'] if part == 'fus_center' else []):      # unify_root merges these into the root
            if q in byn and byn[q].mesh is not None:
                tb_.extend(byn[q].mesh)
        T, _ = part_tree(tb_)
        yf = yb - sg * AI.END_FRAME_SETBACK
        cand = [f for f in fi if f['mat'] == 'structure' and f['n'].y * sg > 0.95 and abs(f['c'].y - yf) < 0.03
                and min((f['c'] - q).length for q in f['pts']) > 0.008]
        if not cand:
            raise SystemExit(f'lf40_damage.bolt_rings: no frame face on {part} {tag}')
        zc = sum(f['c'].z for f in cand) / len(cand)
        cand.sort(key=lambda f: math.atan2(f['c'].x, f['c'].z - zc))
        mb = MeshBuf()
        kept = []
        skipped = 0
        for f in cand:
            if all((f['c'] - q).length >= L.BOLT_PITCH for q in kept):
                tb = MeshBuf()
                hexbolt(tb, f['c'], f['n'])
                bt = BVHTree.FromPolygons([V(v) for v in tb.verts], [q['idx'] for q in tb.faces])
                if bt.overlap(T):               # a bolt that would cut a stringer stub / frame flange is left out
                    skipped += 1
                    continue
                mb.extend(tb)
                kept.append(f['c'])
        name = f'bolts_{part}_{tag}'
        out.append(Part(name, part, V((0, yf, zc)), mb, info=dict(kind='internals', note='LF-40 R5 bolted end-frame flange')))
        att.append((name, kept[0], [part]))
        facts[name] = dict(frame_y=round(yf, 4), bolts=len(kept), candidates=len(cand), skipped_overlap=skipped)
    LOG['bolts'] = facts
    return out, att


# ---------------------------------------------------------------------------------------------- sensor fairing back layers (fus_engine)
def fairing_backs(byn):
    """R5 finding: with fus_engine detached (or looking into its open aft break) a ray running forward along a cowl gun trough, under the
    sensor fairing, met the BACK of the fairing's window face / top (20 of 14,912 rays, 0.13 %: a see-through hole with culling ON). Each
    fairing gets a back layer: every painted sheet face copied, reversed, 'interior' (dark), offset FAIR_BACK inward along the vertex normal (the
    R2 fairing object is not touched, so its flush / open-edge rows are unchanged)."""
    out, att = [], []
    for nm in ('sensor_fairing_L', 'sensor_fairing_R'):
        src = byn[nm].mesh
        nrm = [V() for _ in src.verts]
        for f in src.faces:
            if f['mat'] != 'paint':                                # vertex normals from the painted sheet only (not the ring frames / panes)
                continue
            pts = [src.verts[i] for i in f['idx']]
            n = V()
            for k in range(1, len(pts) - 1):
                n += (pts[k] - pts[0]).cross(pts[k + 1] - pts[0])
            for i in f['idx']:
                nrm[i] += n
        mb = MeshBuf()
        base = [mb.v(v - (n.normalized() if n.length > 1e-12 else V()) * L.FAIR_BACK) for v, n in zip(src.verts, nrm)]
        from mathutils.kdtree import KDTree
        win = [src.verts[i] for f in src.faces if f['mat'] != 'paint' for i in f['idx']]
        kd = KDTree(max(1, len(win)))
        for k, v in enumerate(win):
            kd.insert(v, k)
        kd.balance()
        skipped = 0
        for f in src.faces:
            if f['mat'] != 'paint':                            # the painted sheet only (the ring frames are closed solids; a pane seen from inside is a window)
                continue
            if win and any(kd.find(src.verts[i])[2] < L.FAIR_BACK_WIN for i in f['idx']):
                skipped += 1                                   # not under the window panel round the panes: a crack at a ring frame would show it
                continue
            mb.face([base[i] for i in reversed(f['idx'])], 'interior', smooth=False)
        c = sum(src.verts, V()) / len(src.verts)
        bn = nm.replace('sensor_fairing', 'fairing_back')
        out.append(Part(bn, 'fus_engine', c, mb, info=dict(kind='internals', note='LF-40 R5 back layer of ' + nm)))
        LOG.setdefault('fairing_back_faces', {})[bn] = dict(faces=len(mb.faces), skipped_near_panes=skipped)
        att.append((bn, mb.verts[0], [nm]))                     # the layer hangs on its fairing
    LOG['fairing_backs'] = dict(offset_mm=L.FAIR_BACK * 1000, objects=[p.name for p in out])
    return out, att


def prune_bolts(objs):
    """after the root is unified, the root breaks opened and the wells detailed (the after-pack mesh buffers do not have those faces):
    every bolt head that cuts a face of the BUILT part mesh is deleted (bmesh), so no bolt pokes through the well lining."""
    import bmesh
    from mathutils.bvhtree import BVHTree as BT
    out = {}
    for name, ob in objs.items():
        if not name.startswith('bolts_') or ob.type != 'MESH':
            continue
        part = ob.parent
        while part is not None and part.name not in ('fus_center', 'fus_engine', 'fus_rear'):
            part = part.parent
        pm = part.data
        pm.calc_loop_triangles()
        Mp = part.matrix_world
        tp = BT.FromPolygons([Mp @ v.co for v in pm.vertices], [tuple(t.vertices) for t in pm.loop_triangles])
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bm.verts.ensure_lookup_table()
        M = ob.matrix_world
        seen, drop = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            isl, stack = [], [v]
            while stack:                                # one bolt = one connected island
                q = stack.pop()
                if q.index in seen:
                    continue
                seen.add(q.index); isl.append(q)
                stack += [e.other_vert(q) for e in q.link_edges]
            fs = {f for q in isl for f in q.link_faces}
            tb = BT.FromPolygons([M @ q.co for q in isl], [[isl.index(q) for q in f.verts] for f in fs])
            if tb.overlap(tp):
                drop += isl
        bmesh.ops.delete(bm, geom=drop, context='VERTS')
        bm.to_mesh(ob.data); bm.free()
        out[name] = len(drop)
    LOG.setdefault('bolts_pruned_verts', {}).update(out)
    return out


def after_pack(byn):
    """the R5 objects (built after the livery pack, no paint faces); returns (parts, facts)."""
    LOG.clear()
    out, att = [], []
    for fn in (avionics, armour, generators):
        p, a = fn(byn)
        out.append(p); att.append((p.name, a[0], a[1]))
    b, ba = bolt_rings(byn)
    out += b; att += ba
    fb, fa = fairing_backs(byn)
    out += fb; att += fa
    for o, p, t in att:
        AP.attach(o, p, t)
    return out, dict(LOG)
