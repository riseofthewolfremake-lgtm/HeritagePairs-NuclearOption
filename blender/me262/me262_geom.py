"""Me 262 generator: geometry helpers (round R1). No reference data; pure construction on the me262_spec numbers.

Conventions: Blender frame x right, y nose, z up, metres. Builders work in PRE-SCALE numbers (me262_spec tables) and scale every vertex
by S.K when the mesh is made (P()), so all objects carry unit scale. Every shell is either a closed solid (caps / end points) or an open
surface that solidify() turns into a closed two-sided shell (outer skin + 4 mm inner skin + rim at the open ends; inner skin and rim take
the next material slot, the dark 'inner' paint). make_obj() fixes the winding so every closed shell has positive signed volume.
"""
import math
import bpy, bmesh
from mathutils import Vector as V, Matrix
import me262_spec as S

SKIN_T = 0.004
COLL = None


def P(p):
    return V((p[0] * S.K, p[1] * S.K, p[2] * S.K))


def coll():
    global COLL
    if COLL is None or COLL.name not in bpy.data.collections:
        COLL = bpy.data.collections.new('ME262')
        bpy.context.scene.collection.children.link(COLL)
    return COLL


# ----------------------------------------------------------------------------------------------------------------- materials
MAT_RGBA = {'me262_skin': (0.62, 0.64, 0.62, 1), 'inner': (0.20, 0.21, 0.21, 1), 'metal_dark': ((0.05, 0.05, 0.055, 1) if S.R3A_ART else (0.09, 0.09, 0.10, 1)),
            'interior': (0.24, 0.245, 0.245, 1), 'glass': (0.85, 0.92, 0.95, 0.15), 'tyre': (0.04, 0.04, 0.04, 1),
            'gear_metal': (0.45, 0.46, 0.46, 1), 'frame': (0.42, 0.43, 0.42, 1),
            # R3 (design 4.4 / 4.7): jet-pipe heat tint, period nav-light lenses (plain coloured lenses, no emissive / LED)
            'heat': (0.16, 0.12, 0.09, 1), 'lens_red': (0.55, 0.05, 0.04, 1), 'lens_green': (0.05, 0.40, 0.12, 1), 'lens_white': (0.85, 0.85, 0.80, 1),
            # R4 cockpit (design 5): black crinkle, aluminium seat, leather / rubber, dial atlas, Revi combiner + reticle, armoured glass,
            # gear-lamp glow (period lamps: red up, green down), red knob
            'ck_black': (0.030, 0.030, 0.032, 1), 'ck_alu': (0.55, 0.56, 0.57, 1), 'ck_leather': (0.09, 0.07, 0.05, 1),
            'gauges': (0.9, 0.9, 0.9, 1), 'revi_glass': (0.80, 0.90, 0.86, 0.18), 'reticle': (1.0, 0.45, 0.10, 1),
            'armour_glass': (0.70, 0.82, 0.78, 0.14), 'lamp_red_on': (1.0, 0.18, 0.08, 1), 'lamp_green_on': (0.25, 1.0, 0.30, 1),
            'lamp_red_knob': (0.45, 0.05, 0.04, 1),
            # R4 review: RLM 66 cockpit grey (~#3D3E3E sRGB) for the cockpit structure; the R1-R3 'interior' slot stays for the rest
            'ck_grey': (0.24, 0.245, 0.245, 1),
            # R4a: period handle paints (fuel-cock / throttle knobs yellow and blue, emergency handles red)
            'ck_yellow': (0.80, 0.60, 0.08, 1), 'ck_blue': (0.10, 0.22, 0.55, 1), 'ck_red': (0.62, 0.07, 0.04, 1),
            # R5 internals (design 11): RLM 02 grey-green primer on frames / ribs / spars / longerons, dark rubber-covered fuel cells
            'structure': (0.36, 0.37, 0.31, 1), 'tank': (0.30, 0.27, 0.20, 1)}   # r5r6a: was 0.11 / 0.095 / 0.08 (read as a black hole, art review r5r6 item 6)
if getattr(S, 'R4_EXTERIOR', False):       # R4 (r3_a defect 6): the heat tint read near-black in game; a lighter bronze reads as heat-blued steel
    MAT_RGBA['heat'] = (0.36, 0.25, 0.15, 1)


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = MAT_RGBA[name]
        m.use_backface_culling = False
    return m


# ----------------------------------------------------------------------------------------------------------------- mesh building
class MB:
    """mesh builder: vertices (pre-scale tuples) + faces with a material name."""
    def __init__(self):
        self.v, self.f, self.m = [], [], []
        self.uv = []          # R4: per face None or a list of (u, v) per corner (cockpit dial atlas); written to 'UVMap' by make_obj

    def add_v(self, p):
        self.v.append(tuple(p))
        return len(self.v) - 1

    def face(self, idx, m, uv=None):
        self.f.append(tuple(idx)); self.m.append(m); self.uv.append(None if uv is None else [tuple(q) for q in uv])

    def loft(self, rings, m, closed=True, cap0=None, cap1=None, wrap=False):
        """rings: list of equal-length point lists. closed = rings are loops. cap0/cap1: None (open), 'fan' (to the centroid),
        'ngon'. Returns the ring index lists."""
        ids = [[self.add_v(p) for p in r] for r in rings]
        n = len(rings[0])
        pairs = list(zip(ids, ids[1:])) + ([(ids[-1], ids[0])] if wrap else [])
        for a, b in pairs:
            for j in range(n if closed else n - 1):
                k = (j + 1) % n
                self.face((a[j], a[k], b[k], b[j]), m)
        for ring, cap, rev in ((ids[0], cap0, True), (ids[-1], cap1, False)):
            if cap == 'fan':
                pts = [self.v[i] for i in ring]
                c = self.add_v(tuple(sum(p[i] for p in pts) / len(pts) for i in range(3)))
                for j in range(n):
                    k = (j + 1) % n
                    self.face((ring[k], ring[j], c) if not rev else (ring[j], ring[k], c), m)
            elif cap == 'ngon':
                self.face(list(reversed(ring)) if not rev else list(ring), m)
        return ids

    def extend(self, other):
        b = len(self.v)
        self.v += other.v
        self.f += [tuple(i + b for i in f) for f in other.f]
        self.m += other.m
        self.uv = (self.uv + [None] * len(self.f))[:len(self.f) - len(other.f)]
        ou = list(getattr(other, 'uv', None) or [])
        self.uv += (ou + [None] * len(other.f))[:len(other.f)]


def signed_volume(me):
    me.calc_loop_triangles()
    vol = 0.0
    for t in me.loop_triangles:
        a, b, c = (me.vertices[i].co for i in t.vertices)
        vol += a.dot(b.cross(c))
    return vol / 6.0


def _component_fix(bm):
    """per connected component: closed shells with negative signed volume get flipped."""
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        comp, stack = [], [f0]
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); stack.append(g)
        vol = 0.0
        for f in comp:
            vs = [l.vert.co for l in f.loops]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1]))
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=comp)


def make_obj(name, mb, mats, solid=False, origin=None, rot=None, parent=None, merge=1e-5, fix_winding=True, thin=False):
    """mb: MB (pre-scale). mats: ordered material names (slot order). solid: solidify the open surface (inner slot = next slot,
    i.e. mats must list the outer material directly followed by its inner material). origin: built-frame Vector for the object origin.
    rot: 3x3 world rotation of the object (local axes)."""
    bm = bmesh.new()
    vs = [bm.verts.new(P(p)) for p in mb.v]
    bm.verts.ensure_lookup_table()
    mi = {n: i for i, n in enumerate(mats)}
    uvs = (list(getattr(mb, 'uv', None) or []) + [None] * len(mb.f))[:len(mb.f)]
    uvl = bm.loops.layers.uv.new('UVMap') if any(u is not None for u in uvs) else None
    for f, m, fu in zip(mb.f, mb.m, uvs):
        idx, pos = [], []
        for k, i in enumerate(f):
            if not idx or idx[-1] != i:
                idx.append(i); pos.append(k)
        if len(idx) > 2 and idx[0] == idx[-1]:
            idx.pop(); pos.pop()
        if len(set(idx)) < 3:
            continue
        try:
            nf = bm.faces.new([vs[i] for i in idx])
            nf.material_index = mi[m]
            if uvl is not None and fu is not None:
                for lp, k in zip(nf.loops, pos):
                    lp[uvl].uv = fu[k]
        except ValueError:
            pass
    if merge:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=merge)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if fix_winding and not solid:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)      # consistent winding over every closed component (caps included)
        _component_fix(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for n in mats:
        me.materials.append(mat(n))
    o = bpy.data.objects.new(name, me)
    coll().objects.link(o)
    if solid:
        _orient_open(o)
        solidify(o, thin=thin)
    set_origin(o, origin, rot)
    if parent is not None:
        set_parent(o, parent)
    return o


def _orient_open(o):
    """open surface: orient so the faces point away from the local section centre (ring centroid ~ face centroid of its row); the
    rule used: sum over faces of n . (face centre - mesh centre along the shortest bbox axis plane)."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    # orient consistently first
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # decide inward/outward with rays: a face whose normal ray from just outside hits nothing of this mesh is outward
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(bm)
    score = 0
    fs = list(bm.faces)
    for f in fs[::max(1, len(fs) // 300)]:
        c = f.calc_center_median(); n = f.normal
        hit = tree.ray_cast(c + n * 1e-4, n, 30.0)
        hit_back = tree.ray_cast(c - n * 1e-4, -n, 30.0)
        score += (hit[0] is None) - (hit_back[0] is None)
    if score < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()


THIN_FRAC = 0.45               # r8h: an inner skin never goes deeper than this fraction of the local shell thickness


def thin_depths(bm, t, frac=THIN_FRAC, reach=0.2):
    """r8h: per-vertex inner-skin depth min(t, frac x local thickness) for a shell in bmesh `bm` (outward normals): the local thickness
    is the distance along -normal to the opposite skin. Where the shell is thinner than 2 t (rounded tips, trailing edges) a fixed t
    pushed the inner skin through the far outer skin and the dark inner paint showed on the outside (r8g stab / wing / fin tips)."""
    from mathutils.bvhtree import BVHTree
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    out = []
    for v in bm.verts:
        n = v.normal
        h = tree.ray_cast(v.co - n * 1e-5, -n, reach)
        d = h[3] if h[0] is not None else reach
        out.append(min(t, frac * d))
    return out


def solidify(o, t=SKIN_T, thin=False):
    mod = o.modifiers.new('solid', 'SOLIDIFY')
    mod.thickness = t; mod.offset = -1.0; mod.use_even_offset = False; mod.use_rim = True; mod.use_quality_normals = True
    mod.material_offset = 1; mod.material_offset_rim = 1
    if thin:                                       # r8h: thickness per vertex (vertex-group factor; 0 weight = 0 depth)
        bm = bmesh.new(); bm.from_mesh(o.data)
        ds = thin_depths(bm, t); bm.free()
        vg = o.vertex_groups.new(name='thin_t')
        for i, d in enumerate(ds):
            vg.add([i], d / t, 'REPLACE')
        mod.vertex_group = vg.name; mod.thickness_vertex_group = 0.0
    apply_mods(o)
    if thin:
        o.vertex_groups.clear()


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = o.data
    o.modifiers.clear()
    o.data = me
    me.name = o.name
    bpy.data.meshes.remove(old)


def boolean_cut(o, cutters):
    for c in cutters:
        mod = o.modifiers.new('cut', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'; mod.object = c
        apply_mods(o)


def set_origin(o, origin=None, rot=None):
    """move the object origin to `origin` (built frame; None = world bbox centre) with world rotation `rot` (3x3), mesh kept in place."""
    bpy.context.view_layer.update()
    me = o.data
    Mw = o.matrix_world.copy()
    if origin is None:
        if len(me.vertices):
            xs = [Mw @ v.co for v in me.vertices]
            origin = V(tuple((min(p[i] for p in xs) + max(p[i] for p in xs)) / 2 for i in range(3)))
        else:
            origin = Mw.translation.copy()
    R = (rot or Matrix.Identity(3)).to_4x4()
    W = Matrix.Translation(origin) @ R
    me.transform(W.inverted() @ Mw)
    o.matrix_world = W
    bpy.context.view_layer.update()


def set_parent(o, p):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = p
    o.matrix_parent_inverse = p.matrix_world.inverted()
    o.matrix_world = mw
    bpy.context.view_layer.update()


def empty(name, loc_built, parent=None, rot=None, size=0.05, info=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.empty_display_type = 'ARROWS'
    coll().objects.link(e)
    e.matrix_world = Matrix.Translation(V(loc_built)) @ (rot or Matrix.Identity(3)).to_4x4()
    if parent is not None:
        set_parent(e, parent)
    if info:
        import json
        e['b25_info'] = json.dumps(info)
    return e


def mirror_obj(src, name, parent=None):
    """exact mirror across x = 0 (mesh + origin), winding kept outward."""
    bpy.context.view_layer.update()
    me = src.data.copy(); me.name = name
    W = src.matrix_world.copy()
    Mx = Matrix.Scale(-1, 4, V((1, 0, 0)))
    # world mesh, mirrored
    me.transform(Mx @ W)
    me.flip_normals()
    o = bpy.data.objects.new(name, me)
    coll().objects.link(o)
    o.matrix_world = Matrix.Identity(4)
    # mirrored origin + rotation: mirror the frame, then fix handedness by negating the local x axis -> local x mirrored keeps pointing
    # along the mirrored hinge direction flipped back to +x world (rule: hinge local X points to +x world on both sides)
    R = W.to_3x3()
    Rm = Matrix.Scale(-1, 3, V((1, 0, 0))) @ R @ Matrix.Scale(-1, 3, V((1, 0, 0)))
    org = Mx @ W.translation
    set_origin(o, org, Rm)
    if src.get('b25_info'):
        import json
        info = json.loads(src['b25_info'])
        for kk, v in list(info.items()):
            if isinstance(v, list) and len(v) == 3 and all(isinstance(a, (int, float)) for a in v):
                info[kk] = [v[0], -v[1], -v[2]] if kk == 'hinge_axis' else [-v[0], v[1], v[2]]
        o['b25_info'] = json.dumps(info)
    if parent is not None:
        set_parent(o, parent)
    return o


# ----------------------------------------------------------------------------------------------------------------- shapes (pre-scale)
def box(mb, lo, hi, m):
    x0, y0, z0 = lo; x1, y1, z1 = hi
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    i = [mb.add_v(q) for q in p]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        mb.face([i[k] for k in f], m)


def cylinder(mb, a, b, r, m, n=16, r_b=None, caps=(True, True)):
    """closed cylinder / cone frustum from point a to b (pre-scale)."""
    a = V(a); b = V(b); d = (b - a).normalized()
    ref = V((1, 0, 0)) if abs(d.x) < 0.9 else V((0, 0, 1))      # mirror-symmetric ring phase about x = 0
    t = (ref - d * ref.dot(d)).normalized(); u = d.cross(t)
    rings = []
    for c, rr in ((a, r), (b, r if r_b is None else r_b)):
        rings.append([tuple(c + (t * math.cos(2 * math.pi * k / n) + u * math.sin(2 * math.pi * k / n)) * rr) for k in range(n)])
    mb.loft(rings, m, cap0='fan' if caps[0] else None, cap1='fan' if caps[1] else None)


def wheel(mb, c, axis, r, w, m_tyre, m_hub, n=24):
    """closed wheel: tyre (rounded section) + hub faces; c centre, axis unit (pre-scale)."""
    c = V(c); ax = V(axis).normalized()
    ref = V((0, 0, 1)) if abs(ax.z) < 0.9 else V((1, 0, 0))
    t = (ref - ax * ref.dot(ax)).normalized(); u = ax.cross(t)
    prof = [(-w / 2, 0.62), (-w / 2 * 0.92, 0.88), (-w / 2 * 0.55, 0.985), (0, 1.0), (w / 2 * 0.55, 0.985), (w / 2 * 0.92, 0.88), (w / 2, 0.62)]
    rings = []
    for off, rf in prof:
        rings.append([tuple(c + ax * off + (t * math.cos(2 * math.pi * k / n) + u * math.sin(2 * math.pi * k / n)) * r * rf) for k in range(n)])
    ids = mb.loft(rings, m_tyre)
    # hubs: recessed discs both sides
    for ring, s in ((ids[0], -1), (ids[-1], 1)):
        hub = mb.add_v(tuple(c + ax * (s * w * 0.32)))
        for j in range(n):
            k = (j + 1) % n
            mb.face((ring[k], ring[j], hub) if s < 0 else (ring[j], ring[k], hub), m_hub)


def superellipse_pt(hw, h, n, t):
    """t in [0, 1]: quarter from (hw, 0) to (0, h)."""
    a = t * math.pi / 2
    c, s = math.cos(a), math.sin(a)
    return hw * (c ** (2.0 / n) if c > 0 else 0.0), h * (s ** (2.0 / n) if s > 0 else 0.0)


def dedupe(pts, eps=1e-7):
    """drop consecutive duplicate points of a closed loop."""
    out = []
    for p in pts:
        if not out or sum((p[i] - out[-1][i]) ** 2 for i in range(3)) > eps:
            out.append(p)
    while len(out) > 1 and sum((out[0][i] - out[-1][i]) ** 2 for i in range(3)) <= eps:
        out.pop()
    return out
