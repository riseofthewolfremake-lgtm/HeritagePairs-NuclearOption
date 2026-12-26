"""FI-44 R4 arrestor hook (docs/fi44_design.md 2.4, 13 R4; blender/lf40/lf40_hook.py pattern). Run inside Blender from build_fi44.py.

What it builds (Blender world frame of the FI-44 blend: x right, y nose, z up; numbers in fi44_spec.HOOK_BAY / HOOK_ARM):
  - `hook_bay` (child of fus_rear): a closed belly recess under fus_rear. Side walls, front / aft end walls and an inclined roof, each with a back
    face (two-sided liner), two roof stringers, four transverse roof ribs, the two pivot lugs with their pin and an aft up-lock block (the
    hook-beam structure seen through the opening). Material 'inner' (liner), 'structure' (ribs, stringers, lugs, up-lock), 'gear_metal' (pin).
  - `tailhook` (child of fus_rear, origin = the pivot, axes = the aircraft axes, modelled STOWED): one mesh = pivot boss + tapered tube
    ('hook': satin dark grey) + a curved claw head with a throat that opens forward ('hook_tip': bare steel). The LF-40 finish (lf40_liv
    HOOK_ARM, accepted 2026-11-29) = fi44_liv.HOOK_FINISH = the FI44Build PlainMats "hook" / "hook_tip" (review fix 2026-12-18: the first
    build had a light gear_metal arm and a near-black gun_steel head, the reverse). Unity turns it about its local X (the LF-40
    BuildTailHookObject pattern: stowed angle = the arm's real angle above the aft horizontal, deployed angle negative = down).
  - empties: `hp_tailhook` (hardpoint, at the pivot, fus_rear), `tailhook_end` (the TailHook.hookEnd point = arm axis end, child of tailhook),
    `tailhook_cast` (the TailHook.hinge linecast origin, 40 mm above the pivot inside the recess, fus_rear).
  - internals: int_fus_rear faces inside the recess volume are cut back to its walls (bisected on the wall planes), so no frame stands
    through the liner.
cut_skin() runs AFTER fi44_art.atlas_repack: the fus_rear skin (paint + its inner shell) is bisected exactly on the opening edges and the
faces inside are deleted. bmesh interpolates the UVs on the cut edges, so no atlas island moves (the LF-40 R8 method).
"""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
import fi44_spec as F
import fi44_art as A

O = bpy.data.objects
B, H = F.HOOK_BAY, F.HOOK_ARM
ARM_MAT, TIP_MAT = 'hook', 'hook_tip'               # FI44Build PlainMats (unity/gen_fi44_r4.py adds both); blend display colours below
A.MATS.setdefault(ARM_MAT, (0.29, 0.30, 0.31, 1))
A.MATS.setdefault(TIP_MAT, (0.56, 0.57, 0.58, 1))


# ------------------------------------------------------------------ skin queries
def skin_bvh(name='fus_rear', mats=('me262_skin',)):
    o = O[name]
    me = o.data
    Mw = o.matrix_world
    names = [m.name if m else '' for m in me.materials]
    vs = [Mw @ v.co for v in me.vertices]
    fs = [list(p.vertices) for p in me.polygons if names[p.material_index] in mats]
    return BVHTree.FromPolygons(vs, fs)


def belly_z(bvh, x, y):
    hit = bvh.ray_cast(V((x, y, -3.0)), V((0, 0, 1)))
    if hit[0] is None:
        raise SystemExit(f'[fi44 hook] no belly skin under fus_rear at x {x:.3f} y {y:.3f}')
    return hit[0].z


_GEO = {}


def geo():
    """the fitted belly line z = a + b y (x = 0, over the recess), the roof, the arm axis and the pivot (MEASURED on the built skin)."""
    if _GEO:
        return _GEO
    bvh = skin_bvh()
    ys = np.linspace(B['y_aft'], B['y_front'], 40)
    zs = np.array([belly_z(bvh, 0.0, y) for y in ys])
    b, a = np.polyfit(ys, zs, 1)
    dev = zs - (a + b * ys)
    d = V((0.0, -1.0, -b)).normalized()                  # aft along the belly line (z rises aft: b < 0)
    nrm = V((0.0, -d.z, d.y))                            # perpendicular, pointing down (toward the opening)
    zax = lambda y: a + b * y + H['axis_up']
    piv = V((0.0, H['pivot_y'], zax(H['pivot_y'])))
    _GEO.update(a=float(a), b=float(b), d=d, n=nrm, pivot=piv, bvh=bvh, fit_dev=(float(dev.min()), float(dev.max())),
                stow_deg=math.degrees(math.atan2(d.z, -d.y)), roof=lambda y: a + b * y + B['depth'])
    return _GEO


# ------------------------------------------------------------------ mesh helpers (world coordinates; faces carry a material name each)
class Buf:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, pts, mat, toward=None):
        """one face; if toward is given the face normal is flipped to point along it."""
        pts = [V(p) for p in pts]
        if toward is not None:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if len(pts) > 3:
                n = n + (pts[2] - pts[0]).cross(pts[3] - pts[0])
            if n.dot(V(toward)) < 0:
                pts = pts[::-1]
        i0 = len(self.v)
        self.v += pts
        self.f.append(list(range(i0, i0 + len(pts))))
        self.m.append(mat)

    def two_sided(self, pts, mat, toward, back_off, back_mat=None):
        """front face toward `toward`, back face offset by back_off (vector) facing the other way."""
        self.add(pts, mat, toward)
        self.add([V(p) + V(back_off) for p in pts], back_mat or mat, -V(toward))

    def box(self, c, ex, ey, ez, mat):
        """box centred c with half-extent vectors ex, ey, ez (closed, outward normals)."""
        c = V(c)
        P = [c + ex * sx + ey * sy + ez * sz for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            pts = [P[k] for k in q]
            ctr = sum(pts, V()) / 4
            self.add(pts, mat, ctr - c)

    def tube(self, a, b, ra, rb, n, mat, e1, e2, caps=True):
        """closed tapered tube from a to b, cross-section axes e1, e2."""
        a, b = V(a), V(b)
        ra_ = [a + (e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * ra for k in range(n)]
        rb_ = [b + (e1 * math.cos(2 * math.pi * k / n) + e2 * math.sin(2 * math.pi * k / n)) * rb for k in range(n)]
        for k in range(n):
            q = [ra_[k], ra_[(k + 1) % n], rb_[(k + 1) % n], rb_[k]]
            qc, ax = sum(q, V()) / 4, (b - a).normalized()
            self.add(q, mat, qc - (a + ax * (qc - a).dot(ax)))
        if caps:
            self.add(ra_, mat, a - b)
            self.add(rb_, mat, b - a)

    def prism(self, poly2, fn, half, mat):
        """concave polygon poly2 [(u, v)] -> world by fn(u, v, x), extruded over x in [-half, half]; closed."""
        tris = tessellate_polygon([[V((u, v, 0)) for u, v in poly2]])
        for s in (-1, 1):
            for t in tris:
                pts = [fn(*poly2[k], s * half) for k in t]
                self.add(pts, mat, V((s, 0, 0)))
        if poly_area_sign(poly2) < 0:                     # counter-clockwise: the outward edge normal is (dv, -du)
            poly2 = poly2[::-1]
        n = len(poly2)
        for k in range(n):
            u0, v0 = poly2[k]
            u1, v1 = poly2[(k + 1) % n]
            q = [fn(u0, v0, -half), fn(u1, v1, -half), fn(u1, v1, half), fn(u0, v0, half)]
            mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
            self.add(q, mat, fn(mu + (v1 - v0), mv - (u1 - u0), 0.0) - fn(mu, mv, 0.0))


def poly_area_sign(poly2):
    return sum(poly2[k][0] * poly2[(k + 1) % len(poly2)][1] - poly2[(k + 1) % len(poly2)][0] * poly2[k][1] for k in range(len(poly2)))


# ------------------------------------------------------------------ the hook arm (stowed)
def _arc(c, r, a0, a1, n):
    """points on a circle in the (u, n) plane: angle 0 = toward -n (up, stowed), 90 = aft (+u), 180 = toward +n (down, stowed)."""
    return [(c[0] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), c[1] - r * math.cos(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


# head side profile (u = s - L, n) in metres, n > 0 = toward the opening (down when stowed). Review fix 2026-12-18 (the first head was a block
# with a shallow notch): a curved claw. Socket over the tube end (n -0.040 .. +0.040), rounded nose (r 52 mm) round the aft end, a point
# that reaches FORWARD to u -0.112 under a throat (roof n 0.010, rounded root r 18 mm at u -0.045) that opens toward the pivot: the wire
# slides aft along the deployed arm into it, as on the stock and LF-40 hooks. Lowest point n 0.071 = 5 mm inside the belly line (axis_up
# 0.076); top n -0.040 = 6 mm under the up-lock (HOOK_ARM uplock_h); the claw is 0.111 m deep (stock 0.119 with its 67 mm shank).
HEAD = ([(-0.200, -0.040)] + _arc((-0.030, 0.012), 0.052, 0, 180, 12)                                # socket top -> rounded nose -> bottom
        + [(-0.060, 0.069), (-0.090, 0.071), (-0.112, 0.071), (-0.100, 0.060), (-0.075, 0.051), (-0.058, 0.046)]   # lip out to the point, back
        + _arc((-0.045, 0.028), 0.018, 180, 0, 6)                                                    # throat root: bottom -> aft -> top
        + [(-0.110, 0.010), (-0.128, 0.030), (-0.140, 0.040), (-0.200, 0.040)])                     # throat roof, upper jaw, socket bottom


def build_arm():
    g = geo()
    P, d, n = g['pivot'], g['d'], g['n']
    L = H['length']
    X = V((1, 0, 0))
    bf = Buf()
    bf.tube(P - X * H['boss_half'], P + X * H['boss_half'], H['boss_r'], H['boss_r'], 16, ARM_MAT, d, n)
    s0, s1 = H['boss_r'] * 0.6, L - H['head_len'] + 0.03
    bf.tube(P + d * s0, P + d * s1, H['tube_r'][0], H['tube_r'][1], 12, ARM_MAT, X, n)
    k = H.get('head_scale', 1.0)
    fn = lambda u, v, x: P + d * (L + u) + n * v + X * x
    bf.prism([(u, v * k) for u, v in HEAD], fn, H['head_half_w'], TIP_MAT)
    o = A.mk('tailhook', bf.v, bf.f, bf.m, parent=O['fus_rear'], origin=P, kind='tailhook')
    end = A.empty('tailhook_end', P + d * L, o)
    return o, end


# ------------------------------------------------------------------ the recess (closed, two-sided) + its structure
def build_bay():
    g = geo()
    bvh, roof = g['bvh'], g['roof']
    yf, ya, hw = B['y_front'], B['y_aft'], B['half_w']
    bk = B['liner_back']
    bf = Buf()
    ns = 24
    ys = [yf + (ya - yf) * k / ns for k in range(ns + 1)]
    lo = {}
    for s in (1, -1):                                       # side walls: skin edge -> roof
        for y in ys:
            lo[(s, y)] = belly_z(bvh, s * hw, y)
        for y0, y1 in zip(ys, ys[1:]):
            w = [V((s * hw, y0, lo[(s, y0)])), V((s * hw, y1, lo[(s, y1)])), V((s * hw, y1, roof(y1))), V((s * hw, y0, roof(y0)))]
            bf.add(w, 'inner', V((-s, 0, 0)))
            bf.add([p + V((s * bk, 0, 0.004 if i < 2 else bk)) for i, p in enumerate(w)], 'inner', V((s, 0, 0)))
    for y0, y1 in zip(ys, ys[1:]):                          # roof
        r = [V((-hw, y0, roof(y0))), V((hw, y0, roof(y0))), V((hw, y1, roof(y1))), V((-hw, y1, roof(y1)))]
        bf.add(r, 'inner', V((0, 0, -1)))
        bf.add([V((p.x + math.copysign(bk, p.x), p.y, p.z + bk)) for p in r], 'inner', V((0, 0, 1)))
    nx = 8
    xs = [-hw + 2 * hw * k / nx for k in range(nx + 1)]
    for y, inward in ((yf, -1), (ya, 1)):                   # end walls (front wall faces aft into the bay, aft wall faces forward)
        e = [V((x, y, belly_z(bvh, x, y))) for x in xs]
        for p0, p1 in zip(e, e[1:]):
            q = [p0, p1, V((p1.x, y, roof(y))), V((p0.x, y, roof(y)))]
            bf.add(q, 'inner', V((0, inward, 0)))
            bf.add([p + V((0, -inward * bk, 0.004 if i < 2 else bk)) for i, p in enumerate(q)], 'inner', V((0, -inward, 0)))
    # ---- structure seen through the opening
    st, ex = B['stringer'], V((1, 0, 0))
    up = V((0, -g['b'], 1)).normalized()                    # roof normal (up)
    along = V((0, 1, g['b'])).normalized()                  # along the roof (forward)
    for s in (1, -1):                                       # roof-corner stringers (inside the liner corners)
        c0 = V((s * (hw - st / 2), (yf + ya) / 2, roof((yf + ya) / 2))) - up * (st / 2)
        half_len = (yf - ya) / 2 / along.y - 0.002
        bf.box(c0, ex * (st / 2), along * half_len, up * (st / 2), 'structure')
    for y in B['rib_y']:                                    # transverse roof ribs
        c0 = V((0, y, roof(y))) - up * (B['rib_h'] / 2)
        bf.box(c0, ex * (hw - st - 0.001), along * (B['rib_t'] / 2), up * (B['rib_h'] / 2), 'structure')
    P = g['pivot']
    for s in (1, -1):                                       # pivot lugs: roof -> round bottom around the pin
        xc = s * H['lug_x']
        top_f, top_a, R = H['pivot_y'] + 0.06, H['pivot_y'] - 0.06, 0.045
        poly = [(top_a, roof(top_a) + 0.004), (top_f, roof(top_f) + 0.004)]
        poly += [(P.y + R * math.cos(math.pi * k / 12), P.z - R * math.sin(math.pi * k / 12)) for k in range(13)]   # under the pin, front -> aft
        bf.prism(poly, lambda u, v, x, xc=xc: V((xc + x, u, v)), H['lug_t'] / 2, 'structure')
    bf.tube(P - ex * (H['lug_x'] + H['lug_t'] / 2 + 0.006), P + ex * (H['lug_x'] + H['lug_t'] / 2 + 0.006), H['pin_r'], H['pin_r'], 10,
            'gear_metal', g['d'], g['n'])
    # aft up-lock block: hangs uplock_h from the roof over the stowed head (head top = axis - 0.040 since the review fix)
    yb = H['pivot_y'] - (H['length'] - 0.12) * (-g['d'].y)
    uh = H.get('uplock_h', 0.040) / 2
    c0 = V((0, yb, roof(yb))) - up * uh
    bf.box(c0, ex * 0.030, along * 0.050, up * uh, 'structure')
    o = A.mk('hook_bay', bf.v, bf.f, bf.m, parent=O['fus_rear'], kind='hook_bay')
    return o, lo


def _bisect_cut(ob, planes, inside, near):
    """bisect the faces of ob that are near(face, plane index) on each plane in order (world), then delete the faces whose centre is
    `inside`. Returns face counts and the faces cut per material."""
    me = ob.data
    mats = [m.name if m else '' for m in me.materials]
    Mw, Mi = ob.matrix_world.copy(), ob.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(Mw)
    n0 = len(bm.faces)
    for k, (co, no) in enumerate(planes):
        fs = [f for f in bm.faces if near(f, k)]
        if not fs:
            continue
        geom = list({e for f in fs for e in (*f.verts, *f.edges)}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no)
    kill = [f for f in bm.faces if inside(f.calc_center_median())]
    cut = {}
    for f in kill:
        cut[mats[f.material_index]] = cut.get(mats[f.material_index], 0) + 1
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.transform(Mi)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return dict(faces_before=n0, faces_after=len(me.polygons), cut=cut)


def cut_internals():
    """int_fus_rear (frames, tank, fittings) cut back to the recess walls: no structure stands through the liner."""
    g = geo()
    roof, b = g['roof'], g['b']
    yf, ya, hw, m = B['y_front'], B['y_aft'], B['half_w'], 0.002
    planes = [(V((hw + m, 0, 0)), V((1, 0, 0))), (V((-hw - m, 0, 0)), V((1, 0, 0))), (V((0, yf + m, 0)), V((0, 1, 0))),
              (V((0, ya - m, 0)), V((0, 1, 0))), (V((0, yf, roof(yf) + m)), V((0, -b, 1)))]

    def inside(c):
        return abs(c.x) < hw + m and ya - m < c.y < yf + m and c.z < roof(c.y) + m

    def near(f, k):
        xs, ys_, zs = zip(*(v.co for v in f.verts))
        return min(xs) < hw + 0.05 and max(xs) > -hw - 0.05 and min(ys_) < yf + 0.05 and max(ys_) > ya - 0.05 and min(zs) < roof(min(ys_)) + 0.05
    out = {'tank_notch': notch_tank()}
    for name in ('int_fus_rear',):
        out[name] = _bisect_cut(O[name], planes, inside, near)
    return out


def notch_tank():
    """the r8h rear fuel cell lies on the belly (bottom ~45 mm above the skin at y -2.5): its bottom is lifted over the hook bay roof with
    45 deg chamfers (a cell shaped round the hook beam), so the recess does not cut the cell. Vertices of tank faces only."""
    g = geo()
    roof = g['roof']
    yf, ya, hw, c = B['y_front'], B['y_aft'], B['half_w'], 0.010
    ob = O['int_fus_rear']
    me = ob.data
    names = [m.name if m else '' for m in me.materials]
    tank_v, other_v = set(), set()
    for p in me.polygons:
        (tank_v if names[p.material_index] == 'tank' else other_v).update(p.vertices)
    Mw, Mi = ob.matrix_world, ob.matrix_world.inverted()
    moved, worst = 0, 0.0
    for i in tank_v - other_v:
        w = Mw @ me.vertices[i].co
        yc = min(max(w.y, ya), yf)
        floor = roof(yc) + c - max(0.0, abs(w.x) - hw - c) - max(0.0, w.y - yf - c) - max(0.0, ya - c - w.y)
        if w.z < floor:
            worst = max(worst, floor - w.z)
            me.vertices[i].co = Mi @ V((w.x, w.y, floor))
            moved += 1
    me.update()
    return dict(vertices_lifted=moved, max_lift_mm=round(1000 * worst, 1), shared_vertices_skipped=len(tank_v & other_v))


def cut_skin():
    """AFTER the atlas pack: the fus_rear skin (paint, inner shell, dark trim) opened exactly on the recess outline. UVs interpolated on the cut."""
    g = geo()
    roof = g['roof']
    yf, ya, hw = B['y_front'], B['y_aft'], B['half_w']
    planes = [(V((0, yf, 0)), V((0, 1, 0))), (V((0, ya, 0)), V((0, 1, 0))), (V((hw, 0, 0)), V((1, 0, 0))), (V((-hw, 0, 0)), V((1, 0, 0)))]

    def near(f, k):
        xs, ys_, zs = zip(*(v.co for v in f.verts))
        if k >= 2:                                         # x planes: only faces inside the opening's length (y planes first), so nothing
            return min(xs) < hw + 0.05 and max(xs) > -hw - 0.05 and min(ys_) > ya - 1e-5 and max(ys_) < yf + 1e-5 and min(zs) < roof(max(ys_))
        return min(xs) < hw + 0.05 and max(xs) > -hw - 0.05 and min(ys_) < yf + 0.05 and max(ys_) > ya - 0.05 and min(zs) < roof(max(ys_))

    def inside(c):
        return abs(c.x) < hw - 1e-4 and ya + 1e-4 < c.y < yf - 1e-4 and c.z < roof(c.y)
    return _bisect_cut(O['fus_rear'], planes, inside, near)


def build():
    """arm + recess structure + empties + internals cut (BEFORE the atlas pack; none of it carries the livery). Returns the contract block."""
    g = geo()
    arm, end = build_arm()
    bay, lo = build_bay()
    P = g['pivot']
    hp = A.empty('hp_tailhook', P, O['fus_rear'])
    cast = A.empty('tailhook_cast', P + V((0, 0, 0.040)), O['fus_rear'])
    cuts = cut_internals()
    L = H['length']
    u = lambda v: [round(v[0], 4), round(v[2], 4), round(v[1], 4)]                       # Blender -> Unity axes (x, up, fwd), same origin
    C = O[F.ROOT_NAME].matrix_world.translation
    uc = lambda v: u(V(v) - C)                                                         # Unity frame relative to FI44_root (the CoM)
    dep = math.radians(H['deployed_deg'])
    tip_dep = P + V((0.0, -math.cos(dep), math.sin(dep))) * L                          # arm axis at the deployed angle (below the aft horizontal)
    return dict(generator='blender/fi44/fi44_hook.py', objects=dict(arm='tailhook', bay='hook_bay', hardpoint='hp_tailhook', end='tailhook_end', cast='tailhook_cast'),
                parent='fus_rear', length=L, stowed_up_deg=round(g['stow_deg'], 3), deployed_deg=H['deployed_deg'],
                pivot_blender=[round(c, 4) for c in P], end_stowed_blender=[round(c, 4) for c in P + g['d'] * L],
                end_deployed_blender=[round(c, 4) for c in tip_dep], cast_blender=[round(c, 4) for c in cast.matrix_world.translation],
                pivot_unity=uc(P), cast_unity=uc(cast.matrix_world.translation), end_stowed_unity=uc(P + g['d'] * L), end_deployed_unity=uc(tip_dep),
                axis='turn tailhook about its local X (= aircraft x); Unity hook.localEulerAngles.x = Lerp(stowed_up_deg, deployed_deg); hookEnd = (0, 0, -length) in the hook frame',
                bay=dict(y_front=B['y_front'], y_aft=B['y_aft'], half_w=B['half_w'], depth=B['depth'], belly_fit=dict(a=round(g['a'], 5), b=round(g['b'], 5),
                         dev_mm=[round(1000 * x, 1) for x in g['fit_dev']]), roof_front_z=round(g['roof'](B['y_front']), 4), roof_aft_z=round(g['roof'](B['y_aft']), 4)),
                internals_cut=cuts, mass_kg=F.HOOK_MASS_KG, joint_anchor_unity=uc(O['fus_rear'].matrix_world.translation),
                frame='*_blender: Blender world of the FI-44 blend; *_unity: Unity x right, y up, z forward relative to FI44_root (the CoM)')
