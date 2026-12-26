"""Me 262 round R8: our own models of the new stores (two anti-tank rockets, two 250 kg bombs, the nose bomb pylon) -> one JSON mesh file
that ME262Build.cs turns into Unity meshes, plus the measured bomb stations. Numbers: me262_stores_spec.py. History: docs/me262_r8_history.md.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/build_me262_stores.py -- \
      --out assets/model_me262/me262_stores.json [--blend <stores .blend for renders>]

The airframe .blend is opened READ-ONLY (it is never saved): it is only ray-cast to put the pylon top on the skin under the forward fuselage
and to find the part that carries the pylon. The stores are NOT part of the airframe model (no atlas re-pack, no livery re-bake).

Every store: a smooth body of revolution (shared ring vertices, sharp edges only at profile corners > 35 deg), thin fins / struts / pylon
parts as closed shells; a Bevel modifier (angle-limited) rounds the hard edges; the evaluated mesh is triangulated and written in the Unity
frame (x right, y up, z forward: Blender (x, y, z) -> (x, z, y), winding reversed for the handedness change) with per-corner normals and UVs.
Bomb UVs follow textures/make_store_art_me262.py (u = angle from the top toward +x, v = along the length); rockets use plain colours.
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_stores_spec as SS   # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
BLEND_OUT = os.path.abspath(argv[argv.index('--blend') + 1]) if '--blend' in argv else None
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
TEXDIR = os.path.join(REPO, 'assets', 'textures_me262')
N_ROCKET, N_BOMB = 20, 48            # r8a review fix 6: 32 -> 48 round the bombs
SHARP = math.radians(35.0)
log = []


def L(s):
    log.append(s); print('[me262 stores]', s)


# ------------------------------------------------------------------ materials
AIRFRAME_PAINT = 'me262_skin'          # the airframe's paint material in me262.blend (livery atlas on UVMap)


def material(name):
    if SS.MATERIALS.get(name, {}).get('airframe_paint'):
        return bpy.data.materials[AIRFRAME_PAINT]   # r8c review fix 4: the pylon fairing is drawn with the airframe paint (renders follow the livery)
    if name in bpy.data.materials and bpy.data.materials[name].get('r8'):
        return bpy.data.materials[name]
    spec = SS.MATERIALS[name]
    m = bpy.data.materials.new(name); m['r8'] = 1
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = tuple(SS.srgb_to_linear(spec['rgb'])) + (1.0,)   # spec rgb is sRGB (as Unity reads it)
    bsdf.inputs['Metallic'].default_value = spec['metal']
    bsdf.inputs['Roughness'].default_value = 1.0 - spec['smooth']
    if spec.get('texture'):
        tn = m.node_tree.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(os.path.join(TEXDIR, spec['texture'] + '.png'), check_existing=True)
        m.node_tree.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    return m


# ------------------------------------------------------------------ mesh builder (local frame: x right, y nose, z up)
class Builder:
    def __init__(self, name, mats):
        self.name = name
        self.mats = list(mats)
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.closed = []          # faces of closed shells (boxes, plates, rods, pylon): their normals are recalculated outward

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _face(self, vs, uvs, mat, smooth=True, closed=False):
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(mat); f.smooth = smooth
        if closed:
            self.closed.append(f)
        for l, uv in zip(f.loops, uvs):
            l[self.uv].uv = uv
        return f

    def revolve(self, prof, n, mat_of, v_of=None, u0=0.0):
        """prof: [(y, r)] from the nose (+y) backwards given as distance-from-nose d (y = -d + offset applied by caller).
        mat_of(k): material of segment k (between prof[k] and prof[k+1]). Shared ring vertices (smooth); a ring of radius 0 is one vertex."""
        rings = []
        for (y, r) in prof:
            if r < 1e-6:
                rings.append([self.bm.verts.new((0.0, y, 0.0))])
            else:
                rings.append([self.bm.verts.new((r * math.sin(2 * math.pi * j / n + u0), y, r * math.cos(2 * math.pi * j / n + u0))) for j in range(n)])
        for k in range(len(prof) - 1):
            a, b = rings[k], rings[k + 1]
            if len(a) == 1 and len(b) == 1:
                continue
            if abs(prof[k][0] - prof[k + 1][0]) < 1e-9 and abs(prof[k][1] - prof[k + 1][1]) < 1e-9:
                continue
            va = v_of(prof[k][0]) if v_of else 0.0; vb = v_of(prof[k + 1][0]) if v_of else 0.0
            for j in range(n):
                j1 = (j + 1) % n
                u_a, u_b = j / n, (j + 1) / n
                # outward winding: the ring runs from +z toward +x, the profile from the nose (+y) back (checked: n = e1 x e2 points out)
                if len(a) == 1:
                    self._face([a[0], b[j], b[j1]], [((u_a + u_b) / 2, va), (u_a, vb), (u_b, vb)], mat_of(k))
                elif len(b) == 1:
                    self._face([a[j1], a[j], b[0]], [(u_b, va), (u_a, va), ((u_a + u_b) / 2, vb)], mat_of(k))
                else:
                    self._face([a[j], b[j], b[j1], a[j1]], [(u_a, va), (u_a, vb), (u_b, vb), (u_b, va)], mat_of(k))
        return rings

    def box(self, corners, mat, uv=(0.25, 0.96)):
        """closed hexahedron from 8 corners in the order (x0y0z0, x1y0z0, x1y1z0, x0y1z0, x0y0z1, x1y0z1, x1y1z1, x0y1z1) of a local box."""
        v = [self.bm.verts.new(c) for c in corners]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)):
            self._face([v[i] for i in q], [uv] * 4, mat, smooth=False, closed=True)

    def plate(self, outline, normal_axis, thick, mat, uv=(0.25, 0.96)):
        """a flat plate (closed) from a planar outline (list of 3D points) extruded +-thick/2 along normal_axis."""
        nrm = Vector(normal_axis).normalized() * (thick / 2)
        top = [self.bm.verts.new(Vector(p) + nrm) for p in outline]
        bot = [self.bm.verts.new(Vector(p) - nrm) for p in outline]
        n = len(outline)
        self._face(top, [uv] * n, mat, smooth=False, closed=True)
        self._face(list(reversed(bot)), [uv] * n, mat, smooth=False, closed=True)
        for i in range(n):
            j = (i + 1) % n
            self._face([top[i], bot[i], bot[j], top[j]], [uv] * 4, mat, smooth=False, closed=True)

    def sheet(self, outline, normal_axis, thick, mat, uv=(0.25, 0.96), k=6):
        """r8c review fix 6: a sheet-metal plate (closed) from a convex planar outline, thick, with a ROLLED (half-round) rim of radius
        thick / 2 all round (k segments, smooth: 180 / k < the 35 deg sharp limit); flat faces are flat-shaded."""
        pts = [Vector(p) for p in outline]; n = Vector(normal_axis).normalized(); r = thick / 2.0; N = len(pts)
        c = sum(pts, Vector()) / N
        eo = []
        for i in range(N):
            e = (pts[(i + 1) % N] - pts[i]).normalized(); o = n.cross(e)
            if o.dot((pts[i] + pts[(i + 1) % N]) / 2 - c) < 0:
                o = -o
            eo.append(o)
        vo = []
        for i in range(N):
            v = eo[i - 1] + eo[i]; v = v / max(v.dot(eo[i]), 1e-6); vo.append(v)
        q = [pts[i] - vo[i] * r for i in range(N)]
        rings = []
        for j in range(k + 1):
            ph = math.pi / 2 - math.pi * j / k
            rings.append([self.bm.verts.new(q[i] + vo[i] * (r * math.cos(ph)) + n * (r * math.sin(ph))) for i in range(N)])
        self._face(rings[0], [uv] * N, mat, smooth=False, closed=True)
        self._face(list(reversed(rings[-1])), [uv] * N, mat, smooth=False, closed=True)
        for j in range(k):
            for i in range(N):
                i1 = (i + 1) % N
                self._face([rings[j][i], rings[j + 1][i], rings[j + 1][i1], rings[j][i1]], [uv] * 4, mat, smooth=True, closed=True)

    def rod(self, p0, p1, r, n, mat, uv=(0.25, 0.96)):
        p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized()
        t = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized(); s = ax.cross(t)
        ra = [self.bm.verts.new(p0 + (t * math.cos(2 * math.pi * j / n) + s * math.sin(2 * math.pi * j / n)) * r) for j in range(n)]
        rb = [self.bm.verts.new(p1 + (t * math.cos(2 * math.pi * j / n) + s * math.sin(2 * math.pi * j / n)) * r) for j in range(n)]
        for j in range(n):
            j1 = (j + 1) % n
            self._face([ra[j], rb[j], rb[j1], ra[j1]], [uv] * 4, mat, closed=True)
        self._face(list(reversed(ra)), [uv] * n, mat, smooth=False, closed=True); self._face(rb, [uv] * n, mat, smooth=False, closed=True)

    def dome(self, p, n, r, h, mat, k=8, sunk=0.001, uv=(0.25, 0.96)):
        """r8e: a low closed cone (screw head) on a surface: base ring 'sunk' below p, apex h above p along n; flat enough that the bevel
        modifier's 40 deg angle limit leaves its sides alone (a hex rod head cost ~80 triangles after the bevel)"""
        p, n = Vector(p), Vector(n).normalized()
        t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized(); s = n.cross(t)
        base = [self.bm.verts.new(p - n * sunk + (t * math.cos(2 * math.pi * j / k) + s * math.sin(2 * math.pi * j / k)) * r) for j in range(k)]
        ap = self.bm.verts.new(p + n * h)
        for j in range(k):
            self._face([base[j], base[(j + 1) % k], ap], [uv] * 3, mat, smooth=True, closed=True)
        self._face(list(reversed(base)), [uv] * k, mat, smooth=False, closed=True)

    def finish(self, bevel=0.0, segs=2, weighted=False):
        """weighted (r8e-art fix 1, the pylon): edges between two materials are sharp too (the paint / steel bands get their own normals) and
        a Weighted Normal modifier (face area, keep sharp) after the bevel sets the normals, so long thin flank quads next to small ones no
        longer pull the vertex normals into blotches"""
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in self.closed if f.is_valid])
        bm.verts.index_update()
        force = {frozenset((a.index, b.index)) for a, b in getattr(self, 'sharp', [])}     # r8e: forced sharp lines (the pylon chine)
        self.n_sharp_forced = 0
        for e in bm.edges:
            if len(e.link_faces) != 2:
                continue
            mat_edge = weighted and e.link_faces[0].material_index != e.link_faces[1].material_index
            if e.calc_face_angle(0.0) > SHARP or frozenset((e.verts[0].index, e.verts[1].index)) in force or mat_edge:
                e.smooth = False
                self.n_sharp_forced += 1
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        for m in self.mats:
            me.materials.append(material(m))
        if bevel > 0:
            bv = ob.modifiers.new('bevel', 'BEVEL')
            bv.width = bevel; bv.segments = segs; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40.0)
            bv.harden_normals = False
        if weighted:
            wn = ob.modifiers.new('weighted', 'WEIGHTED_NORMAL')
            wn.mode = 'FACE_AREA'; wn.weight = 50; wn.keep_sharp = True; wn.thresh = 0.01
        return ob


# ------------------------------------------------------------------ rockets
def rocket(key, fins_open, name):
    r = SS.ROCKETS[key]; Lr = r['length']; mo = SS.MOTOR
    b = Builder(name, [])
    half = Lr / 2.0
    for seg, prof in SS.PROFILES[key]:
        pts = [(half - d, rr) for d, rr in prof]
        mat = SS.SEG_MAT[(key, seg)]
        b.revolve(pts, N_ROCKET, lambda k, m=mat: m)
    rr = mo['dia'] / 2.0; span = mo['fin_span'] / 2.0; chord = mo['fin_chord']; t = 0.0022
    for f in range(mo['fins']):
        a = math.pi / 8 + f * math.pi / 4
        d = Vector((math.sin(a), 0.0, math.cos(a))); nrm = Vector((math.cos(a), 0.0, -math.sin(a)))
        zt = -half
        if fins_open:   # the C# R4M outline: root chord at the body, swept tip at the tail
            out = [d * (rr - 0.002) + Vector((0, zt + chord, 0)), d * span + Vector((0, zt + 0.02, 0)), d * span + Vector((0, zt - 0.01, 0)),
                   d * (rr - 0.002) + Vector((0, zt, 0))]
            b.plate(out, nrm, t, 'r8_fin')
        else:           # folded flat along the motor, tips forward
            Lf = span - rr
            out = [d * (rr + 0.0005) + Vector((0, zt, 0)), d * (rr + 0.0005) + Vector((0, zt + Lf, 0)), d * (rr + 0.0005) + nrm * 0.006 + Vector((0, zt + Lf, 0)),
                   d * (rr + 0.0005) + nrm * 0.006 + Vector((0, zt, 0))]
            b.plate(out, d, t, 'r8_fin')
    return b.finish(bevel=0.0006, segs=1)


# ------------------------------------------------------------------ bombs
def strip(b, p0, p1, outn, width, thick, mat, uv, overlap=0.004):
    """a flat sheet strip (closed) from p0 to p1 (extended 'overlap' into what it joins), 'width' along the bomb axis (y), its flat side
    facing outn"""
    p0, p1 = Vector(p0), Vector(p1); a = (p1 - p0).normalized()
    p0 = p0 - a * overlap; p1 = p1 + a * overlap
    w = Vector((0, width / 2.0, 0))
    b.sheet([p0 - w, p1 - w, p1 + w, p0 + w], outn, thick, mat, uv=uv)      # r8c review fix 6: rolled edges


def bomb(key):
    """one smooth shell (SS.bomb_profile: elliptical nose, cylinder, boat-tail, seam step, cone), four fins, the strut strips (body
    colour), the suspension lug (it goes up into the pylon keel slot) and the transverse fuze pocket caps"""
    bb = SS.BOMBS[key]; Lb = bb['length']; lug = bb['lug']; mat = 'r8_' + key
    b = Builder('ME262_' + key, [mat])
    # y local (lug = 0, nose = +lug) -> v (tail end 0, nose body_v); kept >= 0.004 so the tail cap never samples the v > 0.92 patches
    # across the repeat seam (r8b renders: a red disc on the SD 250 tail end)
    vmap = lambda y: max(0.004, SS.TEX['body_v'] * (1.0 - (lug - y) / Lb))
    shell = [(lug - d, r) for d, r in SS.bomb_profile(key)]
    b.revolve(shell, N_BOMB, lambda k: mat, vmap)
    fs = SS.FINS[key]; tip_r = bb['tail_span'] / 2.0
    BODY = (0.25, 0.96)                                            # plain body-colour patch of the texture
    fin_dirs = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        dvec = Vector((math.sin(a), 0.0, math.cos(a))); nrm = Vector((math.cos(a), 0.0, -math.sin(a)))
        fin_dirs.append(dvec)
        (r0, r1), (t0, t1) = fs['root'], fs['tip']
        out = [dvec * (SS.bomb_radius_at(key, r0) - 0.004) + Vector((0, lug - r0, 0)), dvec * tip_r + Vector((0, lug - t0, 0)),
               dvec * tip_r + Vector((0, lug - t1, 0)), dvec * (SS.bomb_radius_at(key, r1 - 0.001) - 0.004) + Vector((0, lug - r1, 0))]
        b.sheet(out, nrm, fs['thick'], mat, uv=BODY)                          # r8c review fix 6: sheet thickness + rolled edge
    # strut strips between each pair of fins (r8a review fixes 3 + 5): flat sheet, body colour, ends sunk into the fins
    st = SS.STRUTS[key]; y = lug - st['d']; rad = st['rad'] * tip_r - (0.004 if st['rad'] >= 1.0 else 0.0)
    for k in range(4):
        p0 = fin_dirs[k] * rad + Vector((0, y, 0)); p1 = fin_dirs[(k + 1) % 4] * rad + Vector((0, y, 0))
        mid = (p0 + p1) / 2; outn = mid.copy(); outn.y = 0; outn.normalize()
        strip(b, p0, p1, outn, st.get('w', SS.STRUT_W), SS.STRUT_T, mat, SS.STRUT_UV if st.get('tone') else BODY)   # r8e: SD 250 40 mm; r8e-art: darker tone
    # suspension lug on top at the origin, transverse fuze pocket caps
    r = bb['dia'] / 2.0
    b.box([(-0.014, -0.025, r - 0.004), (0.014, -0.025, r - 0.004), (0.014, 0.025, r - 0.004), (-0.014, 0.025, r - 0.004),
           (-0.014, -0.025, r + 0.026), (0.014, -0.025, r + 0.026), (0.014, 0.025, r + 0.026), (-0.014, 0.025, r + 0.026)], mat, uv=BODY)
    fy = lug - SS.FUZE[key]
    rf = SS.bomb_radius_at(key, SS.FUZE[key])
    for s_ in (-1, 1):
        b.rod((s_ * (rf - 0.004), fy, 0), (s_ * (rf + 0.006), fy, 0), 0.026, 16, mat, uv=BODY)
    return b.finish(bevel=0.0015, segs=2)


# ------------------------------------------------------------------ pylon ('Wikinger-Schiff' / ETC fairing + hook slot + screw sway braces), r8c / r8e
def pylon(skin2, key, skin_uv, station_xy, station_z=0.0):
    """r8e (spec PYLON): a boat-shaped fairing 1.30 m along the belly: one keel for both bombs (SS.pylon_keel) whose crutch line follows
    the bomb's top, a raked tapered bow and stern (profile SS.pylon_depth_frac, plan SS.pylon_plan_frac), slightly curved flanks; a dark
    seam band at the belly joint, a sharp chine (tone break), dark rounded crutch corners, a row of attach screws; hook slot; two pairs of
    square screw braces, each from a bolted root fitting (boss plate) on the flank to a square pad on the case.
    skin2(x, y): skin height above the hardpoint at local (x, y). skin_uv(X, Y): livery-atlas UV of the airframe paint at Blender (X, Y)
    (None if no paint there); station_xy: the right station (the one mesh serves both pylons; the atlas patch is the right one's)."""
    P = SS.PYLON; bb = SS.BOMBS[key]; lug = bb['lug']; lb = SS.lug_below(key); g = P['keel_gap']
    b = Builder('ME262_bomb_pylon_' + key, ['r8_pylon_skin', 'r8_steel'])
    core_f, core_a = SS.pylon_keel()

    def r_at(y):
        return SS.bomb_radius_at(key, lug - y)

    def bomb_top(y, x=0.0):
        r = r_at(y)
        return -lb + math.sqrt(max(r * r - x * x, 0.0))

    W, Wch, Wc, rc, F, Fh, sink = P['half_w'], P['chine_half_w'], P['crutch_half_w'], P['corner_r'], P['fillet_w'], P['fillet_h'], P['sink']
    H0 = sink + Fh + P['seam_band']                         # top of the flank (below the seam band)
    HCH = P['chine_h']

    def flank_x(h):
        s_ = min(max((h - H0) / (HCH - H0), 0.0), 1.0)
        return W + (Wch - W) * s_ + P['flank_bulge'] * math.sin(math.pi * s_ / 2), s_

    def section(y):
        """right half (x, h) from the buried top (h = depth below top; top = skin + sink) to the crutch centre at a keel station y, the
        material tag of each segment pts[i] -> pts[i + 1] ('p' paint, 's' steel) and the index of the chine point"""
        top = skin2(0.0, y) + sink
        hb = lambda x: top - (bomb_top(y, x) + g)          # crutch line: bomb surface + gap
        pts = [(W + F, 0.0)]; tg = ['p']
        for q in (0.0, 0.4, 1.0):                           # concave fillet flaring into the belly (from skin level down fillet_h)
            pts.append((W + F * (1.0 - q) ** 2, sink + Fh * q)); tg.append('p')
        tg[-1] = 's'
        pts.append((W - P['seam'], sink + Fh + 0.001)); tg.append('s')                    # the seam: a dark groove band = the belly attach line
        pts.append((W - P['seam'], H0 - 0.001)); tg.append('s')
        pts.append((W, H0)); tg.append('p')
        for s_ in (0.25, 0.5, 0.75, 1.0):                                                 # the curved flank down to the chine
            h = H0 + (HCH - H0) * s_
            pts.append((flank_x(h)[0], h)); tg.append('p')
        ichine = len(pts) - 1
        cx = Wc - rc
        side_end = hb(Wc) - rc
        tg[-1] = 'p'                                                                       # chamfer chine -> crutch corner (paint)
        for k in range(0, 6):                                # rounded crutch corner (quarter circle) = the dark crutch line
            a_ = math.pi / 2 * k / 5
            x = cx + rc * math.cos(a_); pts.append((x, min(hb(x), side_end + rc * math.sin(a_)))); tg.append('s')
        tg[-1] = 'p'
        for q in (0.66, 0.33, 0.0):
            x = cx * q; pts.append((x, hb(x))); tg.append('p')
        return top, pts, tg[:len(pts) - 1], ichine

    _, pts0, tags, ichine = section(0.0)
    n0 = len(pts0)
    full_tags = tags + [tags[n0 - 2 - m] for m in range(n0 - 1)]          # segments of the full ring (mirrored half reversed) + the buried top
    full_tags = full_tags[:2 * n0 - 2] + ['p']

    def station(y):
        """-> (reference keel y, plan fraction q, height map h -> h') of the ring at y"""
        if core_a <= y <= core_f:
            return y, 1.0, (lambda h: h)
        if y > core_f:
            t = (y - core_f) / P['bow_len']; aa = P['bow_a']; yref = core_f
        else:
            t = (core_a - y) / P['stern_len']; aa = P['stern_a']; yref = core_a
        t = min(t, 1.0)
        _, pr, _, _ = section(yref); Dc = pr[-1][1]
        dd = SS.pylon_depth_frac(t, aa) * Dc
        A = min(1.0, dd / (H0 + 0.025))

        def hm(h):
            return h * A if h <= H0 else H0 * A + (h - H0) * (dd - H0 * A) / (Dc - H0)
        return yref, SS.pylon_plan_frac(t), hm

    bow_t = [0.985, 0.96, 0.92, 0.87, 0.81, 0.74, 0.66, 0.57, 0.47, 0.36, 0.24, 0.12]
    ys = [core_f + P['bow_len'] * t for t in bow_t]
    ncore = max(8, int((core_f - core_a) / 0.05))
    ys += [core_f - (core_f - core_a) * i / ncore for i in range(ncore + 1)]
    ys += [core_a - P['stern_len'] * t for t in reversed(bow_t)]

    def place_pt(y, x, h, side=1):
        """section point (x, h) of the keel reference -> local (x, y, z) at ring y (plan taper, height map, top follows the skin)"""
        yref, q, hm = station(y)
        xs, hs = x * q, hm(h)
        top = skin2(0.0, y) + sink
        A = hm(sink + Fh) / (sink + Fh)
        wblend = 1.0 if hs <= (sink + Fh) * A + 1e-9 else max(0.0, 1.0 - (hs - (sink + Fh) * A) / 0.03)
        return Vector((side * xs, y, top - hs + (skin2(side * xs, y) - skin2(0.0, y)) * wblend))

    rings = []
    for y in ys:
        yref = station(y)[0]
        _, pts, _, _ = section(yref)
        full = pts + [(-x, h) for x, h in reversed(pts[:-1])]
        ring = [b.bm.verts.new(place_pt(y, abs(x), h, 1 if x >= 0 else -1)) for x, h in full]
        rings.append((ring, full, y))
    sharp = []
    for i in range(len(rings) - 1):                         # the chine (both sides) is forced sharp: the tone break between flank and chamfer
        for ci in (ichine, 2 * n0 - 2 - ichine):
            sharp.append((rings[i][0][ci], rings[i + 1][0][ci]))
    b.sharp = sharp
    uvmiss = [0]; uvclamp = [0]
    zhint = skin2(0.0, 0.0)
    # atlas texel density near the station (uv units per metre) -> the largest UV step a face may span (spread check below)
    _a = skin_uv(station_xy[0], station_xy[1]); _b = skin_uv(station_xy[0] + 0.05, station_xy[1])
    dens = (math.hypot(_a[0][0] - _b[0][0], _a[0][1] - _b[0][1]) / 0.05) if (_a and _b and _a[1] == _b[1]) else 0.5

    def unfold(x, y, z, side):
        top = skin2(0.0, y) + sink
        return station_xy[0] + side * (abs(x) + P['uv_unfold'] * max(0.0, top - z)), station_xy[1] + y

    clean = clean_point_uv(skin_uv, station_xy, (core_a, core_f)) if P.get('uv_mode') == 'clean_point' else None
    b.clean_uv = clean

    def face_uvs(vs, side):
        if clean is not None:                               # r8e-art fix 1: one clean texel of the belly paint (no smeared panel lines / AO)
            return [clean['uv']] * len(vs)
        """UVs of one fairing face: every corner from the SAME airframe object as the face centre; a corner further from the centre's UV
        than 4 x (density x unfolded face size) is clamped to the centre UV (no stripes across atlas islands)"""
        cx, cy = 0.0, 0.0
        pts = [unfold(v.co.x, v.co.y, v.co.z, side) for v in vs]
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        c = skin_uv(cx, cy)
        if c is None:
            uvmiss[0] += 1; return [(0.25, 0.96)] * len(vs)
        size = max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)
        lim = max(0.002, 4.0 * dens * size)
        out = []
        for X, Y in pts:
            u = skin_uv(X, Y, only=c[1], z_hint=zhint + station_z)
            if u is None or math.hypot(u[0][0] - c[0][0], u[0][1] - c[0][1]) > lim:
                uvclamp[0] += 1; out.append(c[0])
            else:
                out.append(u[0])
        return out
    nr = len(rings[0][0])
    assert nr == len(full_tags), (nr, len(full_tags))
    for i in range(len(rings) - 1):
        ra, rb_ = rings[i][0], rings[i + 1][0]
        for j in range(nr):
            j1 = (j + 1) % nr
            vs = [ra[j], ra[j1], rb_[j1], rb_[j]]
            side = 1 if sum(v.co.x for v in vs) >= 0 else -1
            if full_tags[j] == 's':                          # r8e: seam band / crutch corners in the dark steel (slot 1)
                b._face(vs, [(0.25, 0.96)] * 4, 'r8_steel', closed=True)
            else:
                b._face(vs, face_uvs(vs, side), 'r8_pylon_skin', closed=True)
    for ring, sgn in ((rings[0][0], 1), (rings[-1][0], -1)):
        vs = list(ring) if sgn > 0 else list(reversed(ring))
        c = (clean['uv'], None) if clean is not None else skin_uv(*unfold(0.0, vs[0].co.y, vs[0].co.z, 1))
        b._face(vs, [c[0] if c else (0.25, 0.96)] * len(vs), 'r8_pylon_skin', smooth=False, closed=True)
    # r8e review item 1: a row of attach screws (hex heads) just under the seam band on both flanks, at screw_pitch along the whole fairing
    # where it is deep enough (no screws in the last thin part of the bow / stern tips)
    hs0 = H0 + P['screw_below_seam']; xs0 = flank_x(hs0)[0]; nscrew = 0
    y_f, y_a = ys[0], ys[-1]
    ny = int((y_f - y_a) / P['screw_pitch'])
    for i in range(ny + 1):
        y = y_a + (y_f - y_a) * (i + 0.5) / (ny + 1)
        yref, q, hm = station(y)
        if q < 0.35 or hm(HCH) - hm(hs0) < 0.03:
            continue
        for s_ in (-1, 1):
            p = place_pt(y, xs0, hs0, s_)
            p2 = place_pt(y + 0.004, xs0, hs0, s_); dxy = (p2.x - p.x) / 0.004
            nn = (Vector((1.0, -dxy, 0.0)) * s_).normalized()                           # outward, square to the plan taper
            b.dome(p, nn, P['screw_r'], 0.0016, 'r8_steel'); nscrew += 1
    b.n_screws = nscrew
    # hook slot: a short dark plate at the contact line (proud by 'proud'), the bomb lug passes up through it
    sl = P['slot']; zc = bomb_top(0.0) + g
    x0, x1, y0, y1, z0, z1 = -sl['width'] / 2, sl['width'] / 2, -sl['len'] / 2, sl['len'] / 2, zc - sl['proud'], zc + sl['h']
    b.box([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 'r8_steel')
    # sway braces: square arm from a root fitting on the flank -> nut -> screw -> square pad ON the case at brace_deg from the top
    ang = math.radians(P['brace_deg']); contacts = []; braces = []
    for yb_ in SS.brace_ys(key):
        rb = r_at(yb_)
        for s_ in (-1, 1):
            n = Vector((s_ * math.sin(ang), 0.0, math.cos(ang)))
            Pc = Vector((0.0, yb_, -lb)) + n * rb
            e1 = Vector((0, 1, 0)); e2 = n.cross(e1).normalized(); hw = P['pad_w'] / 2
            ctr = Pc + n * (P['pad_t'] / 2 - 0.0005)
            b.plate([ctr - e1 * hw - e2 * hw, ctr + e1 * hw - e2 * hw, ctr + e1 * hw + e2 * hw, ctr - e1 * hw + e2 * hw], n, P['pad_t'], 'r8_steel')
            s0 = Pc + n * (P['pad_t'] - 0.001); s1 = s0 + n * 0.013
            b.rod(s0, s1, 0.0055, 8, 'r8_steel')                                   # screw
            nt = s1 + n * 0.010
            b.rod(s1, nt, P['nut_r'], 6, 'r8_steel')                               # lock nut
            # r8e review item 2: the arm starts in a root fitting bolted on the flank (boss plate + 2 bolts + round boss), brace_root_up
            # above the keel; the arm's end is buried in the boss / plate (r8c: the bar ran into the narrow crutch corner -> a pencil point)
            top_b = skin2(0.0, yb_) + sink
            hr = top_b - (bomb_top(yb_) + g + P['brace_root_up'])
            xr, sr = flank_x(hr)
            dxdh = ((Wch - W) + P['flank_bulge'] * math.pi / 2 * math.cos(math.pi * sr / 2)) / (HCH - H0)
            nf = Vector((s_ * 1.0, 0.0, dxdh)).normalized()                            # outward flank normal
            Pf = Vector((s_ * xr, yb_, top_b - hr))
            rp = P['root_plate']; e1 = Vector((0, 1, 0)); e2 = nf.cross(e1).normalized()
            pc = Pf + nf * (rp['t'] / 2 - 0.001)
            b.sheet([pc - e1 * rp['len'] / 2 - e2 * rp['h'] / 2, pc + e1 * rp['len'] / 2 - e2 * rp['h'] / 2, pc + e1 * rp['len'] / 2 + e2 * rp['h'] / 2,
                     pc - e1 * rp['len'] / 2 + e2 * rp['h'] / 2], nf, rp['t'], 'r8_steel')
            face = Pf + nf * (rp['t'] - 0.001)
            for by in (-1, 1):                                                           # two hex bolt heads fore and aft of the boss
                bp = face + e1 * (by * (rp['len'] / 2 - 0.008))
                b.rod(bp - nf * 0.001, bp + nf * 0.003, rp['bolt_r'], 6, 'r8_steel')
            b.rod(face - nf * 0.001, face + nf * rp['boss_h'], rp['boss_r'], 10, 'r8_steel')   # round boss
            root = Pf + nf * 0.003
            b.rod(root, nt - n * 0.003, P['brace_bar'] / math.sqrt(2), 4, 'r8_steel')   # square arm (4 sides = a 16 mm square bar)
            arm = nt - root
            braces.append(dict(y=yb_, arm_len=round(arm.length, 4), arm_deg_from_vertical=round(math.degrees(math.atan2(abs(arm.x), abs(arm.z))), 1),
                               root_to_pad=round((Pc - root).length, 4)))
            contacts.append((round(rb, 4), [round(c, 4) for c in Pc]))
    ob = b.finish(bevel=0.0012, segs=1, weighted=True)                  # r8e-art fix 1
    ob['sharp_edges'] = b.n_sharp_forced
    ob['clean_uv'] = json.dumps(b.clean_uv) if b.clean_uv else ''
    ob['contacts'] = json.dumps(contacts); ob['braces'] = json.dumps(braces); ob['uv_miss'] = uvmiss[0]; ob['uv_clamped'] = uvclamp[0]
    ob['screws'] = nscrew; ob['ys'] = json.dumps([round(ys[0], 4), round(ys[-1], 4)])
    return ob


# ------------------------------------------------------------------ r8e-art fix 1: one clean texel of the belly paint for the fairing
_TEXCACHE = {}


def _tex(name):
    """(W, H, numpy RGBA float array [H, W, 4]) of an atlas texture of the repo (bottom row first, as UV v)"""
    import numpy as np
    if name not in _TEXCACHE:
        im = bpy.data.images.load(os.path.join(TEXDIR, name), check_existing=False)   # a private copy: never remove the airframe's own image
        W, H = im.size; a = np.empty(W * H * 4, dtype=np.float32); im.pixels.foreach_get(a)
        _TEXCACHE[name] = (W, H, a.reshape(H, W, 4)); bpy.data.images.remove(im)
    return _TEXCACHE[name]


def clean_point_uv(skin_uv, station_xy, core):
    """the belly-paint UV under the pylon footprint whose uv_window-texel neighbourhood is the cleanest: score = panel-line map (bright lines on
    black) variation + brightness, normal-map tilt from flat, AO variation + occlusion, and the largest colour variation over the seven liveries. Every fairing
    face takes this one UV, so it shows a plain coat of the livery's underside colour, with no belly panel lines, fasteners or AO."""
    import numpy as np
    half = SS.PYLON['uv_window'] // 2
    livs = [e['texture'] for e in json.load(open(os.path.join(TEXDIR, 'me262_liveries.json'))).values()]
    maps = [('me262_skin_lines.png', 'lines'), ('me262_skin_n.png', 'normal'), ('me262_skin_ao.png', 'ao'),
            ('me262_skin_placeholder.png', 'livery')] + [(t, 'livery') for t in livs]
    cands = []
    for i in range(-3, 4):
        for j in range(int((core[1] - core[0]) / 0.01) + 1):
            X = station_xy[0] + 0.01 * i; Y = station_xy[1] + core[0] + 0.01 * j
            c = skin_uv(X, Y)
            if c is not None:
                cands.append((X, Y, c[0], c[1]))
    best = None
    for X, Y, uv, obj in cands:
        sc_ = 0.0; parts = {}
        for name, kind in maps:
            W, H, a = _tex(name)
            px, py = int(uv[0] * W), int(uv[1] * H)
            w = a[max(0, py - half):py + half + 1, max(0, px - half):px + half + 1, :3]
            if kind == 'lines':                                  # bright lines / fasteners on black
                v = float(w.std() + w.mean())
            elif kind == 'normal':
                v = float(np.abs(w - np.array([0.5, 0.5, 1.0], dtype=np.float32)).max())
            elif kind == 'ao':
                v = float(w.std() + (1.0 - w.mean()))
            else:
                v = float(w.std(axis=(0, 1)).max())
            parts[kind] = max(parts.get(kind, 0.0), v); sc_ += v
        if best is None or sc_ < best['score']:
            best = dict(uv=uv, obj=obj, X=round(X, 4), Y=round(Y, 4), score=round(sc_, 4), parts={k: round(v, 4) for k, v in parts.items()})
    best['candidates'] = len(cands)
    L(f'pylon clean paint texel: uv {best["uv"]} on {best["obj"]} at X {best["X"]} Y {best["Y"]} of {len(cands)} candidates, '
      f'window {SS.PYLON["uv_window"]} texels, score {best["score"]} {best["parts"]}')
    return best


# ------------------------------------------------------------------ stations: ray-cast the airframe skin (read-only)
def airframe_trees():
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.visible_get() or o.get('r8') or o.name.startswith('ME262_'):
            continue
        e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world
        vs = [mw @ v.co for v in m.vertices]; fs = [tuple(p.vertices) for p in m.polygons]
        if fs:
            out.append((o.name, BVHTree.FromPolygons(vs, fs)))
        e.to_mesh_clear()
    return out


def skin_below(trees, x, y, skip=('door_', 'gear_')):
    best = None
    for n, t in trees:
        if n.startswith(skip):
            continue
        h = t.ray_cast(Vector((x, y, -3.0)), Vector((0, 0, 1)), 5.0)
        if h[0] is not None and (best is None or h[0].z < best[0]):
            best = (h[0].z, n)
    return best


def paint_sampler(skip=('door_', 'gear_')):
    """r8c review fix 4: (X, Y) Blender -> the livery-atlas UV (UVMap = UV0 of the paint meshes, me262_atlas_manifest 'uv livery') of the
    LOWEST airframe-paint triangle above that point (triangles whose material is the airframe paint only; doors / gear skipped)."""
    from mathutils.geometry import barycentric_transform
    dg = bpy.context.evaluated_depsgraph_get(); data = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.visible_get() or o.get('r8') or o.name.startswith('ME262_') or o.name.startswith(skip):
            continue
        slots = [(sl.material.name if sl.material else '') for sl in o.material_slots]
        if AIRFRAME_PAINT not in slots:
            continue
        e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); mw = o.matrix_world
        if not m.uv_layers.active:
            e.to_mesh_clear(); continue
        uvl = m.uv_layers.active.data
        vs = [mw @ v.co for v in m.vertices]; tris, tuv = [], []
        for lt in m.loop_triangles:
            if lt.material_index < len(slots) and slots[lt.material_index] == AIRFRAME_PAINT:
                tris.append(tuple(lt.vertices)); tuv.append([Vector((uvl[li].uv[0], uvl[li].uv[1], 0.0)) for li in lt.loops])
        e.to_mesh_clear()
        if tris:
            data.append((o.name, BVHTree.FromPolygons(vs, tris), vs, tris, tuv))
    hits = {}

    def uv(X, Y, only=None, z_hint=None):
        """-> (uv, object) or None. only: sample that object's paint only (ray up; if it misses, the nearest point of that object to
        (X, Y, z_hint)) so one face never mixes two atlas islands (r8c: a face spanning root / fus_nose drew a stripe of other atlas content)"""
        best = None
        for name, t, vs, tris, tuv in data:
            if only is not None and name != only:
                continue
            h = t.ray_cast(Vector((X, Y, -3.0)), Vector((0, 0, 1)), 5.0)
            if h[0] is None and only is not None and z_hint is not None:
                h = t.find_nearest(Vector((X, Y, z_hint)))
            if h[0] is not None and (best is None or h[0].z < best[0].z):
                best = (h[0], name, h[2], vs, tris, tuv)
        if best is None:
            return None
        p, name, fi, vs, tris, tuv = best
        a, b_, c = (vs[i] for i in tris[fi])
        w = barycentric_transform(p, a, b_, c, tuv[fi][0], tuv[fi][1], tuv[fi][2])
        hits[name] = hits.get(name, 0) + 1
        return ((round(w.x, 5), round(w.y, 5)), name)
    uv.hits = hits
    return uv


# ------------------------------------------------------------------ export (Unity frame)
def export_mesh(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg); me = e.to_mesh()
    me.calc_loop_triangles()
    cn = me.corner_normals
    uvl = me.uv_layers.active.data if me.uv_layers.active else None
    verts, nrms, uvs, index = [], [], [], {}
    subs = [[] for _ in ob.data.materials]
    for lt in me.loop_triangles:
        ids = []
        for li in lt.loops:
            vi = me.loops[li].vertex_index
            p = me.vertices[vi].co; nv = cn[li].vector; uv = uvl[li].uv if uvl else (0.0, 0.0)
            key = (round(p.x, 5), round(p.y, 5), round(p.z, 5), round(nv.x, 3), round(nv.y, 3), round(nv.z, 3), round(uv[0], 4), round(uv[1], 4))
            if key not in index:
                index[key] = len(verts)
                verts.append((round(p.x, 5), round(p.z, 5), round(p.y, 5)))           # Unity (x, y up, z fwd)
                nrms.append((round(nv.x, 4), round(nv.z, 4), round(nv.y, 4)))
                uvs.append((round(uv[0], 4), round(uv[1], 4)))
            ids.append(index[key])
        subs[lt.material_index].extend([ids[0], ids[2], ids[1]])                      # winding reversed (handedness)
    xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
    tris = len(me.loop_triangles)
    e.to_mesh_clear()
    names = ['r8_pylon_skin' if m.name == AIRFRAME_PAINT else m.name for m in ob.data.materials]
    return dict(materials=names, v=[c for v in verts for c in v], n=[c for v in nrms for c in v],
                uv=[c for v in uvs for c in v], sub=subs, tris=tris, verts=len(verts),
                bounds=dict(min=[min(xs), min(ys), min(zs)], max=[max(xs), max(ys), max(zs)]))


def main():
    sc = bpy.context.scene
    have_air = 'ME262_root' in bpy.data.objects
    if not have_air:
        raise SystemExit('open assets/model_me262/me262.blend (the stations are measured on its skin)')
    cg = Vector(json.load(open(os.path.join(REPO, 'assets', 'model_me262', 'me262_contract.json')))['cg_blender'])
    trees = airframe_trees()
    st = SS.STATIONS
    stations = {}
    for side, sx in (('L', -st['x']), ('R', st['x'])):
        hit = skin_below(trees, sx, st['y'])
        if hit is None:
            raise SystemExit(f'no skin above the bomb station {side}')
        z, part_obj = hit
        p = Vector((sx, st['y'], z))
        u = p - cg
        stations['bomb_' + side] = dict(blender=[round(c, 5) for c in p], unity=[round(u.x, 5), round(u.z, 5), round(u.y, 5)], hit_object=part_obj,
                                        part='ME262' if part_obj == 'root' else part_obj)
        L(f'station bomb_{side}: skin z {z:.4f} on {part_obj} at x {sx:+.3f} y {st["y"]:.3f} -> Unity {stations["bomb_" + side]["unity"]}')
    zR = stations['bomb_R']['blender'][2]
    # r8c: the skin over the whole pylon footprint (x across, y along), heights above the right hardpoint, bilinear
    GX = [-0.10 + 0.02 * i for i in range(11)]; GY = [-0.80 + 0.04 * i for i in range(41)]   # r8e: +-0.80 m (the 1.30 m boat pylon)
    grid = []
    for gy in GY:
        row = []
        for gx in GX:
            h = skin_below(trees, st['x'] + gx, st['y'] + gy)
            row.append((h[0] - zR) if h else None)
        grid.append(row)
    for row in grid:                                     # fill holes (no skin) from the row's nearest value
        for i, v in enumerate(row):
            if v is None:
                row[i] = next((row[j] for j in sorted(range(len(row)), key=lambda j: abs(j - i)) if row[j] is not None), 0.0)

    # r8e-art fix 1: a smooth least-squares surface through the grid (sum c_ij (x / 0.1)^i (y / 0.8)^j, degrees SS.PYLON['skin_fit']) instead
    # of the bilinear grid, whose kinks every 40 mm along / 20 mm across showed as shading bands and blobs on the flank and fillet
    import numpy as np
    dx_, dy_ = SS.PYLON['skin_fit']
    terms = [(i, j) for i in range(dx_ + 1) for j in range(dy_ + 1)]
    A_, b_v = [], []
    for jy, gy in enumerate(GY):
        for ix, gx in enumerate(GX):
            A_.append([(gx / 0.1) ** i * (gy / 0.8) ** j for i, j in terms]); b_v.append(grid[jy][ix])
    A_ = np.array(A_); b_v = np.array(b_v)
    coef = np.linalg.lstsq(A_, b_v, rcond=None)[0]
    res = A_ @ coef - b_v
    fit_rms, fit_max = float(np.sqrt(np.mean(res ** 2))), float(np.max(np.abs(res)))
    L(f'skin fit under the pylon (degrees {dx_} across / {dy_} along, {len(b_v)} samples): rms {fit_rms * 1000:.2f} mm, max {fit_max * 1000:.2f} mm')
    if fit_max > SS.PYLON['skin_fit_tol']:
        raise SystemExit(f'skin fit residual {fit_max * 1000:.1f} mm > {SS.PYLON["skin_fit_tol"] * 1000:.1f} mm: raise the degrees or check the grid')

    def skin2(x, y):
        x = min(max(x, GX[0]), GX[-1]); y = min(max(y, GY[0]), GY[-1])
        return float(sum(c * (x / 0.1) ** i * (y / 0.8) ** j for c, (i, j) in zip(coef, terms)))
    skin_dz = lambda y: skin2(0.0, y)
    L('skin under the pylon (dz from the hardpoint, fore end / lug / aft end): '
      f'{skin_dz(0.55):+.4f} / {skin_dz(0):+.4f} / {skin_dz(-0.5):+.4f} m; across the lug x -0.06 / +0.06: {skin2(-0.06, 0):+.4f} / {skin2(0.06, 0):+.4f}')
    skin_uv = paint_sampler()

    objs = {}
    for key in ('pb2', 'pb3', 'r4m'):
        objs[f'ME262_{key}_open'] = rocket(key, True, f'ME262_{key}_open')
        objs[f'ME262_{key}_folded'] = rocket(key, False, f'ME262_{key}_folded')
    for key in SS.BOMBS:
        objs['ME262_' + key] = bomb(key)
    for key in SS.BOMBS:
        objs['ME262_bomb_pylon_' + key] = pylon(skin2, key, skin_uv, (st['x'], st['y']), stations['bomb_R']['blender'][2])
    L(f'pylon livery UVs: atlas samples per airframe object {skin_uv.hits}')
    for ob in objs.values():
        ob['r8'] = 1

    meshes = {}
    for n, ob in objs.items():
        if n.startswith('ME262_r4m'):
            continue        # the R4M stays the C# mesh of ME262Build (made here only for the sheet)
        meshes[n] = export_mesh(ob)
        kind = 'rocket' if ('_open' in n or '_folded' in n) else 'pylon' if 'pylon' in n else 'bomb'
        L(f'mesh {n}: {meshes[n]["tris"]} tris, {meshes[n]["verts"]} verts, materials {meshes[n]["materials"]}, bounds {meshes[n]["bounds"]}')
        if meshes[n]['tris'] > SS.TRI_BUDGET[kind]:
            raise SystemExit(f'{n}: {meshes[n]["tris"]} triangles > budget {SS.TRI_BUDGET[kind]}')

    # hang: the bomb lug sits under the hardpoint by the pylon depth + the bomb radius (pylon keel on the bomb's top)
    hang = {k: dict(lug_below=SS.lug_below(k)) for k in SS.BOMBS}
    # pylon fit (r8c review fixes 1-3): the crutch line along the bomb (gap at every crutch-centre vertex over the core), lug through the
    # slot, pads on the case, brace lengths / angles, fairing width, UV misses
    pfit = {}
    for k in SS.BOMBS:
        po = objs['ME262_bomb_pylon_' + k]
        e = po.evaluated_get(bpy.context.evaluated_depsgraph_get()); mm = e.to_mesh()
        pmi = [i for i, m in enumerate(po.data.materials) if m.name == AIRFRAME_PAINT][0]
        vid = set()
        for poly in mm.polygons:
            if poly.material_index == pmi:
                vid.update(poly.vertices)
        cf, ca = SS.pylon_keel(); lugd = SS.BOMBS[k]['lug']; lb = hang[k]['lug_below']   # r8e: the one keel of the rack
        gaps = []
        for i in vid:
            co = mm.vertices[i].co
            if abs(co.x) < 0.0015 and ca - 1e-4 <= co.y <= cf + 1e-4 and co.z < -0.05:
                gaps.append((co.z - (-lb + SS.bomb_radius_at(k, lugd - co.y)), co.y))
        wmax = max(abs(mm.vertices[i].co.x) for i in vid if mm.vertices[i].co.z < skin_dz(mm.vertices[i].co.y) - 0.002)
        ylo = min(mm.vertices[i].co.y for i in vid); yhi = max(mm.vertices[i].co.y for i in vid)
        # r8e-art fix 2: the bow against BOTH bomb noses: how far the foremost pylon vertex (any material) is ahead of each nose tip, and from
        # below the most any pylon vertex ahead of the keel sticks out sideways past the bomb's own outline (> 0 = visible past the nose)
        yall = max(v.co.y for v in mm.vertices)
        bow = {}
        for kb in SS.BOMBS:
            lk = SS.BOMBS[kb]['lug']
            out_ = max((abs(v.co.x) - SS.bomb_radius_at(kb, lk - v.co.y) for v in mm.vertices if v.co.y > cf), default=-1.0)
            bow[kb] = dict(tip_ahead_of_nose=round(yall - lk, 4), plan_out_past_bomb=round(out_, 4))
        e.to_mesh_clear()
        bomb_top = -lb + SS.BOMBS[k]['dia'] / 2.0
        keel = -lb + SS.BOMBS[k]['dia'] / 2.0 + min(g for g, _ in gaps)
        pfit[k] = dict(keel_gap=round(min(g for g, _ in gaps), 4), crutch_gap_max=round(max(g for g, _ in gaps), 4), crutch_samples=len(gaps),
                       core=[cf, ca], extent=[round(yhi, 4), round(ylo, 4)], length=round(yhi - ylo, 4), max_visible_width=round(2 * wmax, 4),
                       lug_top_into_keel=round((bomb_top + 0.026) - keel, 4), contacts=json.loads(po['contacts']), braces=json.loads(po['braces']),
                       fairing_above_bomb_m=round(skin_dz(0.0) - bomb_top, 4), uv_miss=int(po['uv_miss']), uv_clamped=int(po['uv_clamped']),
                       screws=int(po['screws']), steel_tris=len(meshes['ME262_bomb_pylon_' + k]['sub'][1]) // 3,
                       sharp_edges=int(po['sharp_edges']), weighted_normals='weighted' in po.modifiers, bow=bow,
                       clean_uv=json.loads(po['clean_uv']) if po['clean_uv'] else None,
                       skin_fit_mm=[round(fit_rms * 1000, 2), round(fit_max * 1000, 2)])
        L(f'pylon fit {k}: crutch gap {pfit[k]["keel_gap"] * 1000:.1f}-{pfit[k]["crutch_gap_max"] * 1000:.1f} mm over {len(gaps)} samples along y {ca:+.3f}..{cf:+.3f}, '
          f'length {pfit[k]["length"]:.3f} m, widest below the skin {pfit[k]["max_visible_width"] * 1000:.0f} mm, lug {pfit[k]["lug_top_into_keel"] * 1000:.0f} mm up through the slot, '
          f'braces {pfit[k]["braces"]}, uv misses {pfit[k]["uv_miss"]}, corners clamped {pfit[k]["uv_clamped"]}; bow {bow}; sharp edges {pfit[k]["sharp_edges"]}')

    # clearance of the bombs on the stations vs the gear / doors in every pose of the gear cycle (and the skin)
    C = json.load(open(os.path.join(REPO, 'assets', 'model_me262', 'me262_contract.json')))
    moving = {}
    for n in ('gear_main_L_leg', 'gear_main_R_leg', 'gear_nose_leg'):
        o = bpy.data.objects[n]; info = json.loads(o['b25_info'])
        moving[n] = ('leg', Vector(info['pivot']), Vector(info['retract_axis_world']).normalized(), info['retract_deg'])
    for n, di in C['r3']['doors'].items():
        moving[n] = ('door', Vector(di['hinge_p0']), Vector(di['hinge_axis_world']).normalized(), di['open_deg'])
    dg = bpy.context.evaluated_depsgraph_get()

    def world_pts(o, extra=Matrix.Identity(4)):
        e = o.evaluated_get(dg); m = e.to_mesh(); mw = extra @ o.matrix_world
        pts = [mw @ v.co for v in m.vertices]; fs = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear()
        return pts, fs
    from mathutils import Quaternion
    clear = {}
    for key in SS.BOMBS:
        bo = objs['ME262_' + key]
        e = bo.evaluated_get(dg); m = e.to_mesh(); bpts0 = [v.co.copy() for v in m.vertices]; e.to_mesh_clear()
        # r8e: the 1.30 m pylon too (its points more than 3 mm below the skin; the top is sunk in the skin by design)
        po = objs['ME262_bomb_pylon_' + key]
        e = po.evaluated_get(dg); m = e.to_mesh(); ppts0 = [v.co.copy() for v in m.vertices if v.co.z < skin_dz(v.co.y) - 0.003]; e.to_mesh_clear()
        worst = (9.0, ''); worst_p = (9.0, '')
        for side in ('L', 'R'):
            hp = Vector(stations['bomb_' + side]['blender'])
            off = hp + Vector((0, 0, -hang[key]['lug_below']))
            bpts = [p + off for p in bpts0]
            ppts = [p + hp for p in ppts0]
            for n, (kind, piv, ax, deg) in moving.items():
                o = bpy.data.objects.get(n)
                if o is None:
                    continue
                kids = [o] + [c for c in o.children_recursive if c.type == 'MESH']
                for f in [i / 8 for i in range(9)]:
                    a = deg * f if kind == 'leg' else deg * (1.0 if f < 1.0 else 0.0) if f > 0 else deg
                    R = Matrix.Translation(piv) @ Quaternion(ax, math.radians(a)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
                    for kd in kids:
                        if kd.type != 'MESH':
                            continue
                        pts, fs = world_pts(kd, R)
                        if not fs:
                            continue
                        t = BVHTree.FromPolygons(pts, fs)
                        for p in bpts[::3]:
                            hit = t.find_nearest(p)
                            if hit[0] is not None and hit[3] < worst[0]:
                                worst = (hit[3], f'{side} {kd.name} at gear {f:.2f}')
                        for p in ppts[::2]:
                            hit = t.find_nearest(p)
                            if hit[0] is not None and hit[3] < worst_p[0]:
                                worst_p = (hit[3], f'{side} {kd.name} at gear {f:.2f}')
        clear[key] = dict(min_gap=round(worst[0], 4), where=worst[1], pylon_gap=round(worst_p[0], 4), pylon_where=worst_p[1])
        L(f'clearance {key}: min gap to gear / doors over the cycle {worst[0] * 1000:.0f} mm ({worst[1]}); pylon {worst_p[0] * 1000:.0f} mm ({worst_p[1]})')
    # ground clearance gear down (wheel bottoms)
    wb = []
    for n in ('gear_main_L_wheel', 'gear_nose_wheel'):
        pts, _ = world_pts(bpy.data.objects[n]); wb.append(min(p.z for p in pts))
    ground = min(wb)
    for key in SS.BOMBS:
        bo = objs['ME262_' + key]; e = bo.evaluated_get(dg); m = e.to_mesh(); low = min(v.co.z for v in m.vertices); e.to_mesh_clear()
        gz = stations['bomb_R']['blender'][2] - hang[key]['lug_below'] + low
        clear[key]['ground'] = round(gz - ground, 4)
        L(f'ground clearance {key}: lowest point {gz:.3f}, wheels {ground:.3f} -> {gz - ground:.3f} m (gear down, static, uncompressed)')

    doc = dict(meta=dict(generator='blender/me262/build_me262_stores.py', spec='blender/me262/me262_stores_spec.py', round='R8',
                         frame='Unity: x right, y up, z forward (Blender (x, y, z) -> (x, z, y)); triangles reversed for the handedness'),
               stations=stations, hang=hang, clearance=clear, pylon_fit=pfit,
               materials={k: dict(rgb=list(v['rgb']), metal=v['metal'], smooth=v['smooth'], texture=v.get('texture'), **({'airframe_paint': True} if v.get('airframe_paint') else {})) for k, v in SS.MATERIALS.items()},
               meshes=meshes, log=log)
    with open(OUT, 'w') as f:
        json.dump(doc, f, separators=(',', ':'))
    L(f'wrote {OUT} ({os.path.getsize(OUT)} bytes)')
    if BLEND_OUT:
        os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, copy=True)
        L(f'wrote {BLEND_OUT} (airframe + stores, for the review renders; outside the repo)')


main()
