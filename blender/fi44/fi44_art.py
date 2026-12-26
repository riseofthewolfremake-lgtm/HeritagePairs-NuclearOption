"""FI-44 art builders (round R0 art start). Run inside Blender on the Me 262 r8h blend (build_fi44.py). Every builder works in WORLD
coordinates of that blend (Blender x right, y nose, z up) and reads the Me 262 generator modules read-only (me262_spec, me262_nacelle:
the nacelle axis law; me262_geom: mirror / parent helpers). Numbers: fi44_spec.
"""
import math, os, json
import bpy, bmesh
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import fi44_spec as F
import me262_spec as S
import me262_nacelle as NA
import me262_geom as G

K = S.K
O = bpy.data.objects
MATS = {'fan_blade': (0.50, 0.51, 0.52, 1), 'fan_hub': (0.10, 0.10, 0.11, 1), 'vane': (0.16, 0.16, 0.17, 1),
        'nozzle_metal': (0.26, 0.24, 0.23, 1), 'sensor_glass': (0.07, 0.065, 0.045, 1), 'rack_grey': (0.32, 0.33, 0.34, 1),
        'gun_steel': (0.16, 0.16, 0.17, 1), 'fi44_grey': (0.55, 0.57, 0.58, 1), 'stab_rib': (0.12, 0.12, 0.13, 1), 'fi44_engine': (0.42, 0.40, 0.38, 1)}


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        if name in MATS:
            m = bpy.data.materials.new(name)
            m.diffuse_color = MATS[name]
            m.use_backface_culling = False
        else:
            m = G.mat(name)
    return m


def mk(name, verts, faces, fmats, parent=None, origin=None, kind='detail'):
    """mesh object from world-space verts; faces with a material name each; origin (world) or the bbox centre; parent keeps world."""
    if getattr(F, 'R1', False):                       # R1: the R0 flat greys become the airframe paint (livery atlas UVs, re-baked liveries)
        fmats = ['me262_skin' if n in F.R1_SKIN else n for n in fmats]
    names = list(dict.fromkeys(fmats))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    for n in names:
        me.materials.append(mat(n))
    for p, n in zip(me.polygons, fmats):
        p.material_index = names.index(n)
    me.validate(); me.update()
    o = bpy.data.objects.new(name, me)
    G.coll().objects.link(o)
    if origin is None:
        a = np.array(verts)
        origin = V(tuple((a.min(0) + a.max(0)) / 2))
    G.set_origin(o, V(origin))
    if parent is not None:
        G.set_parent(o, parent)
    o['fi44_kind'] = kind
    o['fi44_new'] = 1
    return o


def empty(name, loc, parent, info=None):
    e = G.empty(name, V(loc), parent=parent, size=0.04, info=info)
    e['fi44_kind'] = 'empty'
    e['fi44_new'] = 1
    return e


def remove(name):
    """delete an object and its children; returns the names removed (children first)."""
    o = O.get(name)
    if o is None:
        return []
    gone = []
    for c in list(o.children):
        gone += remove(c.name)
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and isinstance(me, bpy.types.Mesh) and me.users == 0:
        bpy.data.meshes.remove(me)
    return gone + [name]


def world_pts(o):
    Mw = o.matrix_world
    return np.array([tuple(Mw @ v.co) for v in o.data.vertices])


def bvh_world(objs, M=None):
    Vs, Fs, off = [], [], 0
    for o in objs:
        Mw = (M or Matrix.Identity(4)) @ o.matrix_world
        Vs += [Mw @ v.co for v in o.data.vertices]
        Fs += [[i + off for i in p.vertices] for p in o.data.polygons]
        off += len(o.data.vertices)
    return BVHTree.FromPolygons(Vs, Fs)


def ring(c, e1, e2, r, n, a0=0.0):
    return [c + (e1 * math.cos(a0 + 2 * math.pi * k / n) + e2 * math.sin(a0 + 2 * math.pi * k / n)) * r for k in range(n)]


def lathe(verts, faces, fm, prof, axis_pt, n, m, cap_back=True):
    """prof: list of (y_world, r); axis_pt(y) -> world centre. Appends a closed lathe (tip r = 0 collapses to one vertex)."""
    rings = []
    f0 = len(faces)
    for y, r in prof:
        c = axis_pt(y)
        if r <= 1e-6:
            verts.append(c); rings.append([len(verts) - 1])
        else:
            b = len(verts)
            verts += ring(c, V((1, 0, 0)), V((0, 0, 1)), r, n)
            rings.append(list(range(b, b + n)))
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            if len(b) == 1:
                faces.append((a[j], a[k], b[0])); fm.append(m)
            elif len(a) == 1:
                faces.append((a[0], b[k], b[j])); fm.append(m)
            else:
                faces.append((a[j], a[k], b[k], b[j])); fm.append(m)
    if cap_back and len(rings[0]) > 1:
        faces.append(tuple(reversed(rings[0]))); fm.append(m)
    if getattr(F, 'R1B', False):
        # R1b: the faces above point outward only when the (y, r) outline (profile closed along the axis) runs counter-clockwise; every profile
        # that runs toward +y (30 mm barrels, port caps, spinner, 57 mm collar) came out inside-out, so with back-face culling in game the
        # outer skin vanished and the dark inside showed (the 'dark caps'). Reverse the winding of this call's faces for clockwise outlines.
        P = [(prof[0][0], 0.0)] + list(prof) + [(prof[-1][0], 0.0)]
        area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
        if area < 0:
            for i in range(f0, len(faces)):
                faces[i] = tuple(reversed(faces[i]))


# ================================================================================================= nacelles
def axis_pt_fn(side):
    cx = side * S.NACELLE_X * K
    return lambda y: V((cx, y, NA.axis_z(y / K) * K))


def reshape_nacelle_front(side):
    """thin modern lip + shorter duct to a fan face: moves the first four Me 262 front rings (vertex index blocks 0-127, me262_nacelle
    segs 0-3) of the nacelle skin and the same indices of its inner shell (same topology, offset kept). Cowl outline untouched."""
    L = 'L' if side < 0 else 'R'
    nac, inn = O['nacelle_' + L], O['nacelle_inner_' + L]
    ax = axis_pt_fn(side)
    Mn, Mi = nac.matrix_world, inn.matrix_world
    Mni, Mii = Mn.inverted(), Mi.inverted()
    moved = []
    order = {1.600: 0, 1.950: 1, 2.024: 2, 2.040: 3}         # block index of each ring (checked below against the vertex y)
    for y0, (y1, r1) in F.NAC_FRONT_PRE.items():
        b = order[y0] * 32
        for i in range(b, b + 32):
            w = Mn @ nac.data.vertices[i].co
            assert abs(w.y / K - y0) < 2e-3, (L, i, w.y / K, y0)
            c0 = ax(w.y)
            d = V((w.x - c0.x, 0.0, w.z - c0.z))
            d.normalize()
            new = ax(y1 * K) + d * (r1 * K)
            wi = Mi @ inn.data.vertices[i].co
            off = wi - w
            nac.data.vertices[i].co = Mni @ new
            inn.data.vertices[i].co = Mii @ (new + off)
            moved.append(i)
    nac.data.update(); inn.data.update()
    duct = 0
    if getattr(F, 'R1C', False):
        # R1c: the duct wall between the lip and the fan (rings 0-1, 1-2: Me 262 metal_dark) read in game as a jagged near-black ring with the
        # light fan-blade tips cut into it. Modern intake ducts are painted light: these quads take the light-grey 'frame' slot (FI44Build
        # PlainMats 'frame' 0.42 grey, matte); the fan-face cap disc behind the blades stays dark.
        me_ = nac.data
        names = [m_.name if m_ else '' for m_ in me_.materials]
        if F.DUCT_MAT not in names:
            me_.materials.append(mat(F.DUCT_MAT)); names.append(F.DUCT_MAT)
        md, mf = names.index('metal_dark'), names.index(F.DUCT_MAT)
        for p_ in me_.polygons:
            if p_.material_index == md and len(p_.vertices) == 4 and max(p_.vertices) < 3 * 32:
                p_.material_index = mf; duct += 1
        me_.update()
    return dict(object=nac.name, inner=inn.name, vertices_moved=len(moved), rings={str(k): v for k, v in F.NAC_FRONT_PRE.items()}, duct_faces_light=duct)


log_fan = {}


def fan_face(side):
    L = 'L' if side < 0 else 'R'
    if getattr(F, 'ENG2', False):                     # 2026-12-24 user review: fan that can spin (fi44_engine2.py)
        import fi44_engine2 as E2
        return E2.fan(L, O['nacelle_' + L], axis_pt_fn(side))[0], None
    ax = axis_pt_fn(side)
    verts, faces, fm = [], [], []
    yf = F.FAN_Y_PRE * K
    hub, tip = F.FAN_HUB_R_PRE * K, F.FAN_TIP_R_PRE * K
    # spinner (cap at the back = the fan-face disc behind the blades is the nacelle cap, dark)
    prof = [(yf - 0.006, hub), (yf + 0.03, hub * 0.98), (yf + 0.065, hub * 0.80), (yf + 0.095, hub * 0.50), (F.FAN_SPINNER_TIP_Y_PRE * K, 0.0)]
    lathe(verts, faces, fm, prof, ax, 28, 'fan_hub')
    nspin = len(verts)
    # blades: thin twisted plates, stagger 32 deg (hub) -> 58 deg (tip) from the axis, chord 70 mm, 3 mm thick
    for bi in range(F.FAN_BLADES):
        a = 2 * math.pi * bi / F.FAN_BLADES
        er = V((math.cos(a), 0, math.sin(a))); et = V((-math.sin(a), 0, math.cos(a))) * (-side)
        rows = []
        for t in (0.0, 0.33, 0.66, 1.0):
            r = hub * 0.97 + (tip - hub * 0.97) * t
            beta = math.radians(32 + 26 * t)
            cd = (V((0, 1, 0)) * math.cos(beta) + et * math.sin(beta)) * (0.088 * K * (1.0 + 0.30 * t))   # wide-chord: blades overlap at the tip
            nrm = cd.normalized().cross(er) * 0.0015
            c = ax(yf + 0.020) + er * r
            le, te = c + cd * 0.5, c - cd * 0.5
            b = len(verts)
            verts += [le + nrm, te + nrm, te - nrm, le - nrm]
            rows.append(b)
        for p, q in zip(rows, rows[1:]):
            for j in range(4):
                k = (j + 1) % 4
                faces.append((p + j, p + k, q + k, q + j)); fm.append('fan_blade')
        faces.append((rows[0] + 3, rows[0] + 2, rows[0] + 1, rows[0])); fm.append('fan_blade')
        faces.append((rows[-1], rows[-1] + 1, rows[-1] + 2, rows[-1] + 3)); fm.append('fan_blade')
    if getattr(F, 'R1C', False):
        # R1c: the wide-chord blade tips (chord x 1.3 at the tip, 58 deg stagger) reached past the duct wall (r up to ~0.240 at a 0.236-0.240
        # duct): their corners cut through the dark duct ring = the jagged ring at the intake lip in game. Blade vertices (after the spinner)
        # are pulled radially inside the duct polygon (32-gon: r cos(pi/32)) minus FAN_TIP_CLEAR.
        rings_ = sorted((y * K, r * K) for y, r in F.NAC_FRONT_PRE.values())
        nb = 0
        for i in range(nspin, len(verts)):
            q = verts[i]; c0 = ax(q.y); d = V((q.x - c0.x, 0.0, q.z - c0.z))
            rmax = float(np.interp(q.y, [a for a, _ in rings_], [b for _, b in rings_])) * math.cos(math.pi / 32) - F.FAN_TIP_CLEAR
            if d.length > rmax:
                verts[i] = c0 + d * (rmax / d.length) + V((0, 0, 0)); nb += 1
        log_fan[L] = nb
    fan = mk('fan_face_' + L, verts, faces, fm, parent=O['nacelle_' + L], origin=ax(yf))
    if not F.VANES_ON:
        return fan, None
    # static radar-blocker vanes from the duct wall inward (cantilevered, 15 deg camber): their own object (design 3: cut if the fan reads better)
    verts, faces, fm = [], [], []
    ya, yb = F.VANE_Y_PRE[0] * K, F.VANE_Y_PRE[1] * K
    rw = F.NAC_FRONT_PRE[1.950][1] * K
    for vi in range(F.VANES):
        a = 2 * math.pi * (vi + 0.5) / F.VANES
        er = V((math.cos(a), 0, math.sin(a))); et = V((-math.sin(a), 0, math.cos(a)))
        rows = []
        for r in (0.095 * K, rw + 0.004):
            c0 = ax(ya) + er * r
            c1 = ax(yb) + er * r + et * ((yb - ya) * math.tan(math.radians(15)))
            n = (c1 - c0).normalized().cross(er) * 0.0012
            b = len(verts)
            verts += [c0 + n, c1 + n, c1 - n, c0 - n]
            rows.append(b)
        p, q = rows
        for j in range(4):
            k = (j + 1) % 4
            faces.append((p + j, p + k, q + k, q + j)); fm.append('vane')
        faces.append((p + 3, p + 2, p + 1, p)); fm.append('vane')
        faces.append((q, q + 1, q + 2, q + 3)); fm.append('vane')
    vanes = mk('intake_vanes_' + L, verts, faces, fm, parent=O['nacelle_' + L], origin=ax(ya))
    return fan, vanes


def nozzle(side):
    L = 'L' if side < 0 else 'R'
    ax = axis_pt_fn(side)
    y1 = F.NOZ_Y_PRE[1] * K
    if getattr(F, 'ENG2', False):                     # 2026-12-24 user review: new engine rear; the exit empty stays at the R0 point
        import fi44_engine2 as E2
        o = E2.nozzle(L, O['nacelle_' + L], ax); E2.ring_band(L, O['nacelle_' + L], ax)
        return o, empty('nozzle_exit_' + L, ax(y1 - 0.004), O['nacelle_' + L], info=dict(note='FI-44 nozzle exit plane centre (JetNozzle / exhaust FX)'))
    verts, faces, fm = [], [], []
    n = F.NOZ_PETALS
    y0 = F.NOZ_Y_PRE[0] * K
    r0, r1, t, saw = F.NOZ_R_PRE[0] * K, F.NOZ_R_PRE[1] * K, F.NOZ_T_PRE * K, F.NOZ_SAW_PRE * K
    e1, e2 = V((1, 0, 0)), V((0, 0, 1))
    a0 = math.pi / n
    ye = [y1 - (saw if k % 2 == 0 else 0.0) for k in range(n)]      # sawtooth trailing edge (chevrons)
    i0 = len(verts); verts += ring(ax(y0), e1, e2, r0, n, a0)
    o0 = len(verts); verts += ring(ax(y0), e1, e2, r0 + t, n, a0)
    i1 = len(verts); verts += [ax(ye[k]) + (e1 * math.cos(a0 + 2 * math.pi * k / n) + e2 * math.sin(a0 + 2 * math.pi * k / n)) * r1 for k in range(n)]
    o1 = len(verts); verts += [ax(ye[k]) + (e1 * math.cos(a0 + 2 * math.pi * k / n) + e2 * math.sin(a0 + 2 * math.pi * k / n)) * (r1 + t) for k in range(n)]
    for j in range(n):
        k = (j + 1) % n
        faces.append((o0 + j, o1 + j, o1 + k, o0 + k)); fm.append('nozzle_metal')
        faces.append((i0 + k, i1 + k, i1 + j, i0 + j)); fm.append('heat')
        faces.append((i1 + j, i1 + k, o1 + k, o1 + j)); fm.append('heat')
        faces.append((o0 + j, o0 + k, i0 + k, i0 + j)); fm.append('heat')
    c0 = ax(0.0)
    for i in range(len(verts)):                     # the Jumo jet pipe is elliptical (half-width 0.212 / height 0.228 at the lip): petals follow it
        verts[i] = V((c0.x + (verts[i].x - c0.x) * F.NOZ_X_SCALE, verts[i].y, verts[i].z))
    lathe(verts, faces, fm, [(y * K, r * K) for y, r in F.PLUG_PRE], ax, 24, 'heat')
    o = mk('nozzle_' + L, verts, faces, fm, parent=O['nacelle_' + L], origin=ax(y1))
    e = empty('nozzle_exit_' + L, ax(y1 - 0.004), O['nacelle_' + L], info=dict(note='FI-44 nozzle exit plane centre (JetNozzle / exhaust FX)'))
    return o, e


# ================================================================================================= nose sensor window
def sensor_window():
    nose = O['fus_nose']
    B = bvh_world([nose])
    d = V(F.SENSOR_DIR).normalized()
    aim = V((0.0, 3.90, -0.05))
    hit = B.ray_cast(aim + d * 1.0, -d, 2.0)
    assert hit[0] is not None, 'sensor ray missed the nose'
    C = hit[0]
    e1 = V((1, 0, 0)); e2 = d.cross(e1).normalized()
    verts, faces, fm = [], [], []
    n = F.SENSOR_FACETS
    a0 = math.pi / n
    front = C + d * F.SENSOR_PROUD_FRONT
    verts.append(front + d * 0.002)                                                    # 0: shallow facet apex
    verts += ring(front, e1, e2, F.SENSOR_R, n, a0)                                    # 1..n: glass rim
    verts += ring(front - d * 0.004, e1, e2, F.SENSOR_R * 1.10, n, a0)                 # frame lip
    verts += ring(C - d * F.SENSOR_SKIRT, e1, e2, F.SENSOR_R * 1.32, n, a0)            # skirt foot, buried in the skin
    for j in range(n):
        k = (j + 1) % n
        faces.append((0, 1 + j, 1 + k)); fm.append('sensor_glass')
        faces.append((1 + j, 1 + n + j, 1 + n + k, 1 + k)); fm.append('metal_dark')
        faces.append((1 + n + j, 1 + 2 * n + j, 1 + 2 * n + k, 1 + n + k)); fm.append('fi44_grey')
    o = mk('sensor_window', verts, faces, fm, parent=nose, origin=C)
    cam = C + d * (F.SENSOR_PROUD_FRONT + 0.002 + F.SENSOR_CAM_AHEAD)
    em = [empty('sensor_tip', C - d * 0.02, nose, info=dict(note='TargetDetector scanner (inside the window)')),
          empty('sensor_cam', cam, nose, info=dict(note='TargetCam: window centre, 6 mm outside the glass; identity = looks forward')),
          empty('sensor_laser', cam - V((0, 0, 0.012)), nose, info=dict(note='LaserDesignator origin'))]
    return o, em, dict(centre=list(C), normal=list(hit[1]), window_dir=list(d))


# ================================================================================================= all-moving tailplane
def _section_pts(o, xcut, side):
    """points where the edges of o (world) cross the plane x = side * xcut."""
    Mw = o.matrix_world
    W = [Mw @ v.co for v in o.data.vertices]
    X = side * xcut
    out = []
    for e in o.data.edges:
        a, b = W[e.vertices[0]], W[e.vertices[1]]
        if (a.x - X) * (b.x - X) < 0:
            t = (X - a.x) / (b.x - a.x)
            out.append(a + (b - a) * t)
    return out


def _rot_about_x(p, piv, deg):
    R = Matrix.Rotation(math.radians(deg), 4, 'X')
    return Matrix.Translation(piv) @ R @ Matrix.Translation(-piv) @ p


def _half_width(B_list, y, z, side):
    """largest |x| of the fuselage / fin / rudder at (y, z), cast from outside toward the centreline."""
    best = 0.0
    for B in B_list:
        h = B.ray_cast(V((side * 1.5, y, z)), V((-side, 0, 0)), 1.5)
        if h[0] is not None:
            best = max(best, abs(h[0].x))
    return best


def _hull2(pts):
    pts = sorted(set((round(p[0], 6), round(p[1], 6)) for p in pts))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _rudder_bvhs(deg_list):
    rud = O['rudder']
    piv = rud.matrix_world.translation.copy()
    out = []
    for dg in deg_list:
        M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(dg), 4, 'Z') @ Matrix.Translation(-piv)
        out.append(bvh_world([rud], M))
    return out


def stab_all_moving(side):
    L = 'L' if side < 0 else 'R'
    stab, elev = O['stab_' + L], O['elevator_' + L]
    if getattr(F, 'R1', False) and F.R1_STAB_LOFT:
        # R1: one loft of FULL stab sections (the Me 262 generator's own stab_ring with no hinge clamp, the accepted r8h tip law), built the
        # way build_me262.py builds the stab (two-sided skin): no stab / elevator split, so no hinge gap line on the moving tail
        import me262_wing as W
        xs = sorted(set([W.STAB_X_IN, 0.18, 0.5, 0.8, 1.1, 1.4, 1.6, W.ELEV[1]] + ([1.70] if W.R8H else []) + list(W.STAB_TIP_XS)))
        mb = G.MB(); mb.loft([W.stab_ring(x, side, None) for x in xs], 'me262_skin')
        lo = G.make_obj('tmp_stab_loft_' + L, mb, ['me262_skin', 'inner'], solid=True, thin=W.R8H)
        me = lo.data.copy(); me.transform(lo.matrix_world)
        bpy.data.objects.remove(lo, do_unlink=True)
        bm = bmesh.new(); bm.from_mesh(me)
    else:
        # R0: merged copy (stab + elevator at 0 deg), world space
        me = stab.data.copy(); me.transform(stab.matrix_world)
        me2 = elev.data.copy(); me2.transform(elev.matrix_world)
        bm = bmesh.new(); bm.from_mesh(me)
        off_m = len(me.materials)
        for m_ in me2.materials:
            if m_.name not in [x.name for x in me.materials]:
                me.materials.append(m_)
        names = [x.name for x in me.materials]
        bm2 = bmesh.new(); bm2.from_mesh(me2)
        tmp = bpy.data.meshes.new('tmp_el'); bm2.to_mesh(tmp)
        for p in tmp.polygons:
            p.material_index = names.index(me2.materials[p.material_index].name)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp); bm2.free()
    # planform: chord(|x|) from the outer vertices -> MAC and its 25 % point
    P = np.array([tuple(v.co) for v in bm.verts])
    ax_ = np.abs(P[:, 0])
    xs = np.linspace(ax_.min() + 0.01, ax_.max() - 0.01, 60)
    ch, le, xk = [], [], []
    for x in xs:
        s = np.abs(ax_ - x) < 0.03
        if s.sum() >= 4:
            ch.append(P[s, 1].max() - P[s, 1].min()); le.append(P[s, 1].max()); xk.append(x)
    ch, le, xs = np.array(ch), np.array(le), np.array(xk)
    Sarea = np.trapezoid(ch, xs)
    mac = np.trapezoid(ch ** 2, xs) / Sarea
    xm = np.trapezoid(ch * xs, xs) / Sarea
    le_m = np.interp(xm, xs, le)
    y_piv = float(le_m - F.STAB_PIVOT_MAC_FRAC * mac)
    z_piv = float(np.median(P[:, 2]))
    # root cut x: iterate the swept root section against the fuselage / fin / rudder (0 and +-RUDDER_CHECK_DEG)
    tail = O['fus_tail']
    Bs = [bvh_world([tail])] + _rudder_bvhs([0.0, F.RUDDER_CHECK_DEG, -F.RUDDER_CHECK_DEG])
    tmpo = bpy.data.objects.new('tmp_merge', bpy.data.meshes.new('tmp_merge')); G.coll().objects.link(tmpo)
    bm.to_mesh(tmpo.data)
    xr = 0.13
    for _ in range(3):
        sec = _section_pts(tmpo, xr, side)
        piv = V((side * xr, y_piv, z_piv))
        swept = []
        for dg in np.arange(-F.STAB_THROW_DEG, F.STAB_THROW_DEG + 0.01, 1.0):
            swept += [_rot_about_x(p, piv, dg) for p in sec]
        hw = max(_half_width(Bs, p.y, p.z, side) for p in swept)
        xr_new = hw + 0.001 + F.STAB_GAP
        if abs(xr_new - xr) < 5e-4:
            xr = xr_new
            break
        xr = xr_new
    xb = xr - F.STAB_GAP
    # trim the merged mesh at |x| = xr (keep the outboard part), cap the root (two loops: outer + inner skin)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=V((side * xr, 0, 0)), plane_no=V((side, 0, 0)), clear_inner=True)
    cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    nf = len(bm.faces)
    bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    rib_i = len(me.materials)
    capped = len(bm.faces) - nf
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        if abs(f.calc_center_median().x - side * xr) < 1e-4 and abs(f.normal.x) > 0.9:
            f.material_index = rib_i
    me.materials.append(mat('stab_rib'))
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    bpy.data.objects.remove(tmpo, do_unlink=True)
    vis = bpy.data.objects.new('stab_%s_visible' % L, me); me.name = 'stab_%s_visible' % L
    G.coll().objects.link(vis)
    piv = V((side * xr, y_piv, z_piv))
    G.set_origin(vis, piv)
    G.set_parent(vis, stab)
    vis['fi44_kind'] = 'stab_visible'
    vis['fi44_new'] = 1
    vis['b25_info'] = '{"kind": "stab_visible", "pivot_axis_world": [1, 0, 0], "throw_deg": %.1f}' % F.STAB_THROW_DEG
    # the AeroPart keeps its object; its mesh becomes the same trimmed shape (collider source, renderer off in Unity)
    old = stab.data
    col = me.copy(); col.name = 'stab_%s' % L
    # 2026-12-13 R1 fix: 'me' is pivot-relative after G.set_origin (the R0 code moved it by the stab's inverse only, so the R0 collider source
    # sat ~0.85 m off the visible stab; R0 never used it). World first (vis frame = translation to the pivot), then into the stab's frame.
    col.transform(Matrix.Translation(piv))
    col.transform(stab.matrix_world.inverted())
    if getattr(F, 'R1', False):                       # R1: collider source only (Unity removes its renderer): one plain slot, no atlas space
        col.materials.clear(); col.materials.append(mat(F.STAB_COLLIDER_MAT))
        for p_ in col.polygons:
            p_.material_index = 0
    stab.data = col
    if old.users == 0:
        bpy.data.meshes.remove(old)
    # internals move with the visible tail; trim their root end at the rib
    it = O.get('int_stab_' + L)
    if it is not None:
        G.set_parent(it, vis)
        bmi = bmesh.new(); bmi.from_mesh(it.data)
        bmi.transform(it.matrix_world)
        bmesh.ops.bisect_plane(bmi, geom=bmi.verts[:] + bmi.edges[:] + bmi.faces[:], dist=1e-6, plane_co=V((side * (xr + 0.004), 0, 0)),
                               plane_no=V((side, 0, 0)), clear_inner=True)
        bmi.transform(it.matrix_world.inverted())
        bmi.to_mesh(it.data); bmi.free()
    # boss: convex outline of the swept root section + margin, extruded from inside the fuselage to the boss face |x| = xb
    sec = _section_pts(vis, xr + 1e-4, side)
    sw2 = []
    for dg in np.arange(-F.STAB_THROW_DEG, F.STAB_THROW_DEG + 0.01, 1.0):
        for p in sec:
            q = _rot_about_x(p, piv, dg)
            for k in range(12):
                a = 2 * math.pi * k / 12
                sw2.append((q.y + F.STAB_BOSS_MARGIN * math.cos(a), q.z + F.STAB_BOSS_MARGIN * math.sin(a)))
    hull = _hull2(sw2)
    if getattr(F, 'R1', False):
        boss = _root_fairing(L, side, hull, xb, tail, y_piv, z_piv)
        return vis, boss, dict(pivot=[round(c, 4) for c in piv], y_piv=round(y_piv, 4), z_piv=round(z_piv, 4), mac=round(float(mac), 4),
                               mac_x=round(float(xm), 4), area_half=round(float(Sarea), 4), root_cut_abs_x=round(xr, 4), boss_face_abs_x=round(xb, 4),
                               root_section_pts=len(sec), cap_faces=capped, fairing=dict(edge_r=F.FAIR_EDGE_R, foot=F.FAIR_FOOT, outline_pts=int(boss['outline']),
                                                                                   **({'pulled_pts': int(boss['pulled']), 'hw_min': F.FAIR_HW_MIN, 'foot_depth': F.FAIR_FOOT_DEPTH} if 'pulled' in boss.keys() else {})))
    verts, faces, fm = [], [], []
    n = len(hull)
    verts += [V((side * 0.03, y, z)) for y, z in hull]
    verts += [V((side * xb, y, z)) for y, z in hull]
    for j in range(n):
        k = (j + 1) % n
        faces.append((j, k, n + k, n + j)); fm.append('fi44_grey')
    faces.append(tuple(range(n, 2 * n))); fm.append('fi44_grey')
    faces.append(tuple(reversed(range(n)))); fm.append('fi44_grey')
    boss = mk('stab_boss_' + L, verts, faces, fm, parent=tail, origin=V((side * xb, y_piv, z_piv)))
    return vis, boss, dict(pivot=[round(c, 4) for c in piv], y_piv=round(y_piv, 4), z_piv=round(z_piv, 4), mac=round(float(mac), 4),
                           mac_x=round(float(xm), 4), area_half=round(float(Sarea), 4), root_cut_abs_x=round(xr, 4), boss_face_abs_x=round(xb, 4),
                           root_section_pts=len(sec), cap_faces=capped)


def _chaikin(pts, n):
    for _ in range(n):
        out = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = out
    return pts


def _resample(pts, n):
    """closed outline resampled to n points evenly spaced along its perimeter."""
    seg = [math.hypot(pts[(i + 1) % len(pts)][0] - pts[i][0], pts[(i + 1) % len(pts)][1] - pts[i][1]) for i in range(len(pts))]
    tot = sum(seg); out = []; i = 0; acc = 0.0
    for k in range(n):
        t = tot * k / n
        while acc + seg[i] < t:
            acc += seg[i]; i += 1
        f = (t - acc) / max(seg[i], 1e-12)
        a, b = pts[i], pts[(i + 1) % len(pts)]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def _offset(pts, d):
    """convex outline (y, z) offset by d along the outward vertex normals (d < 0 = inset)."""
    cy = sum(p[0] for p in pts) / len(pts); cz = sum(p[1] for p in pts) / len(pts)
    out = []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        ty, tz = b[0] - a[0], b[1] - a[1]
        L_ = math.hypot(ty, tz) or 1.0
        ny, nz = tz / L_, -ty / L_
        if ny * (p[0] - cy) + nz * (p[1] - cz) < 0:
            ny, nz = -ny, -nz
        out.append((p[0] + ny * d, p[1] + nz * d))
    return out


def _root_fairing(L, side, hull, xb, tail, y_piv, z_piv):
    """R1 (the R0 'pale box'): the stab root fairing on the fuselage side. Oval outline (the swept root section +-13 deg + margin, Chaikin
    smoothed, so the moving root rib always faces it), a rounded outer edge (radius FAIR_EDGE_R), a foot buried in the skin grown by
    FAIR_FOOT, painted with the airframe paint (livery atlas) instead of the flat grey."""
    # aft end stops ahead of the rudder hinge (the swept rudder reaches |x| 0.118 there: fixed fairing walls behind the hinge would cut it)
    y_h = S.RUDDER_HINGE_Y * K + F.FAIR_RUDDER_GAP + F.FAIR_FILLET + F.FAIR_FOOT
    hull = _hull2([(max(y, y_h), z) for y, z in hull])
    base = _chaikin(_resample(hull, F.FAIR_PTS), F.FAIR_SMOOTH)
    R_ = F.FAIR_EDGE_R
    n = len(base)
    # fillet skirt: from the fuselage skin (outline grown by FAIR_FILLET) up to the face edge on a concave curve, so the fairing blends
    # into the fuselage side instead of standing on it as a box
    B = bvh_world([tail])
    grown = _offset(base, F.FAIR_FILLET)
    if getattr(F, 'R1B', False):
        # R1b (game test R1: hole ahead of the stab root on top): every fillet / foot point must lie over fuselage skin at least FAIR_HW_MIN
        # wide, else it is pulled back toward its face-outline point; the foot ring sits FAIR_FOOT_DEPTH inside the LOCAL skin, not at a fixed
        # |x| 0.03 (which stood in the air over the thin fin leading edge / spine, its inner side read as a hole in game)
        def hw(y, z):
            h = B.ray_cast(V((side * 1.5, y, z)), V((-side, 0, 0)), 1.5)
            return abs(h[0].x) if h[0] is not None else 0.0

        def pull(b, g):
            if hw(*g) >= F.FAIR_HW_MIN:
                return g
            lo, hi = 0.0, 1.0
            for _ in range(12):
                s = (lo + hi) / 2
                if hw(b[0] + (g[0] - b[0]) * s, b[1] + (g[1] - b[1]) * s) >= F.FAIR_HW_MIN:
                    lo = s
                else:
                    hi = s
            return (b[0] + (g[0] - b[0]) * lo, b[1] + (g[1] - b[1]) * lo)
        foot = [pull(b, g) for b, g in zip(base, _offset(base, F.FAIR_FILLET + F.FAIR_FOOT))]
        grown = [pull(b, g) for b, g in zip(base, grown)]
        xs = [min(hw(y, z) or (xb - R_ - 0.004), xb - R_ - 0.004) for y, z in grown]
        x0 = [min(0.03, max(0.003, hw(y, z) - F.FAIR_FOOT_DEPTH)) for y, z in foot]
        lerp = lambda s: [(b[0] + (g[0] - b[0]) * s, b[1] + (g[1] - b[1]) * s) for b, g in zip(base, grown)]
        rings_xd = [(x0, foot), ([x - 0.002 for x in xs], grown)]
        for t in (0.25, 0.5, 0.75):
            rings_xd.append(([x + (xb - R_ - x) * t for x in xs], lerp((1 - t) ** 2)))
        rings_xd.append(([xb - R_] * n, base))
        _pulled = sum(1 for g, g0 in zip(grown, _offset(base, F.FAIR_FILLET)) if abs(g[0] - g0[0]) + abs(g[1] - g0[1]) > 1e-6)
    else:
        xs = []
        for y, z in grown:
            h = B.ray_cast(V((side * 1.5, y, z)), V((-side, 0, 0)), 1.5)
            xs.append(min(abs(h[0].x) if h[0] is not None else xb - R_ - 0.004, xb - R_ - 0.004))
        rings_xd = [([0.03] * n, F.FAIR_FILLET + F.FAIR_FOOT), ([x - 0.002 for x in xs], F.FAIR_FILLET)]
        for t in (0.25, 0.5, 0.75):
            rings_xd.append(([x + (xb - R_ - x) * t for x in xs], F.FAIR_FILLET * (1 - t) ** 2))
        rings_xd.append(([xb - R_] * n, 0.0))
        _pulled = None
    for a in (30, 60, 90):
        rings_xd.append(([xb - R_ + R_ * math.sin(math.radians(a))] * n, -R_ * (1 - math.cos(math.radians(a)))))
    verts, faces, fm, rings = [], [], [], []
    for xl, d in rings_xd:
        b = len(verts)
        verts += [V((side * x, y, z)) for x, (y, z) in zip(xl, d if isinstance(d, list) else _offset(base, d))]
        rings.append(b)
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            f = (a + j, a + k, b + k, b + j)
            faces.append(f if side > 0 else tuple(reversed(f))); fm.append('me262_skin')
    c = len(verts); verts.append(V((side * xb, sum(p[0] for p in base) / n, sum(p[1] for p in base) / n)))
    for j in range(n):
        k = (j + 1) % n
        f = (rings[-1] + j, rings[-1] + k, c)
        faces.append(f if side > 0 else tuple(reversed(f))); fm.append('me262_skin')
    o = mk('stab_boss_' + L, verts, faces, fm, parent=tail, origin=V((side * xb, y_piv, z_piv)))
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o['fi44_kind'] = 'fairing'
    o['outline'] = len(base)
    if _pulled is not None:
        o['pulled'] = _pulled                        # R1b: fillet outline points pulled back over skin >= FAIR_HW_MIN wide
    return o


def smooth_r1b():
    """R1b: smooth-by-angle normals (SMOOTH_DEG, as build_me262.py R3a) on the new FI-44 skin meshes, which were all flat faces in R1 (the stab
    showed facet lines along the span, one at the old elevator hinge chord); the stab leading edge (12-point nose, ~60-90 deg between faces)
    shaded smooth over the whole span as the r8h stab fix. Normals only."""
    out = {}
    for n in ('stab_L_visible', 'stab_R_visible', 'stab_boss_L', 'stab_boss_R', 'port_plugs', 'pack57_collar'):
        o = O.get(n)
        if o is None:
            continue
        me = o.data
        me.set_sharp_from_angle(angle=math.radians(F.SMOOTH_DEG))
        n_le = 0
        if n.startswith('stab_') and n.endswith('_visible'):
            sh = me.attributes.get('sharp_edge')
            si = [x.name if x else '' for x in me.materials].index('me262_skin')
            Mw = o.matrix_world
            W_ = np.array([tuple(Mw @ v.co) for v in me.vertices])
            skin_v = set()
            for p in me.polygons:
                if p.material_index == si:
                    skin_v.update(p.vertices)
            sv = np.array(sorted(skin_v))
            ef = {}
            for p in me.polygons:
                for ek in p.edge_keys:
                    ef.setdefault(ek, []).append(p.material_index)
            for e in me.edges:
                if sh is None or not sh.data[e.index].value or any(mm != si for mm in ef.get(tuple(sorted(e.vertices)), [])):
                    continue
                a_, b_ = W_[e.vertices[0]], W_[e.vertices[1]]
                d = b_ - a_
                if abs(d[0]) < 0.7 * np.linalg.norm(d):
                    continue
                def at_le(q):
                    st = W_[sv][np.abs(W_[sv][:, 0] - q[0]) < 0.004]     # the loft station (ring) of this vertex
                    return len(st) > 0 and q[1] > st[:, 1].max() - 0.03
                if at_le(a_) and at_le(b_):
                    sh.data[e.index].value = False; n_le += 1
        sharp = me.attributes.get('sharp_edge')
        out[n] = dict(smooth_faces=sum(1 for p in me.polygons if p.use_smooth), faces=len(me.polygons),
                      sharp_edges=int(sum(1 for x in sharp.data if x.value)) if sharp else 0, le_smoothed=n_le)
    return out


def atlas_repack():
    """R1: the livery atlas re-packed over every skin face of the FI-44 (build_me262.py's own UV step and settings): the new / changed skin
    parts get atlas islands; every skin map is then re-baked on this atlas (bake_me262_maps.py, me262_liveries.py run on this .blend)."""
    skin = [o for o in bpy.data.objects if o.type == 'MESH' and 'me262_skin' in [m.name for m in o.data.materials if m]]
    for o in bpy.data.objects:
        o.select_set(False)
        if o.type == 'MESH' and not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
    for o in skin:
        si = [m.name if m else '' for m in o.data.materials].index('me262_skin')
        for p in o.data.polygons:
            p.select = (p.material_index == si)
        for v in o.data.vertices:
            v.select = False
        for e in o.data.edges:
            e.select = False
        for p in o.data.polygons:
            if p.select:
                for vi in p.vertices:
                    o.data.vertices[vi].select = True
        o.select_set(True)
    bpy.context.view_layer.objects.active = skin[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.data.objects:
        o.select_set(False)
    # coverage / texel density (UV area per m^2 of skin)
    ua = wa = 0.0
    for o in skin:
        me = o.data; si = [m.name if m else '' for m in me.materials].index('me262_skin'); uv = me.uv_layers.active.data; Mw = o.matrix_world
        for p in me.polygons:
            if p.material_index != si:
                continue
            li = list(p.loop_indices)
            for k in range(1, len(li) - 1):
                a, b, c = (uv[li[0]].uv, uv[li[k]].uv, uv[li[k + 1]].uv)
                ua += abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2
                A, B_, C = (Mw @ me.vertices[me.loops[li[0]].vertex_index].co, Mw @ me.vertices[me.loops[li[k]].vertex_index].co, Mw @ me.vertices[me.loops[li[k + 1]].vertex_index].co)
                wa += ((B_ - A).cross(C - A)).length / 2
    return dict(objects=len(skin), uv_area=round(ua, 4), skin_m2=round(wa, 3), mm_per_texel=round(1000 * math.sqrt(wa / max(ua, 1e-9)) / 2048, 2))


# ================================================================================================= 12-rail IRM-S1 rack
def _wing_low(wing, x, ys):
    B = bvh_world([wing])
    zs = []
    for y in ys:
        h = B.ray_cast(V((x, y, -2.0)), V((0, 0, 1)), 3.0)
        if h[0] is not None:
            zs.append(h[0].z)
    return min(zs) if zs else None


def irm_rack(side):
    L = 'L' if side < 0 else 'R'
    wing = O['wing_outer_' + L]
    hp = O['wing_hardpoint_' + L]
    xc = abs(hp.matrix_world.translation.x)
    yo = F.RACK_TAIL_Y - F.IRMS1_Y[0]                          # missile own-frame origin y (tail on RACK_TAIL_Y)
    cols = [xc + (j - (F.RACK_COLS - 1) / 2) * F.RACK_PITCH_X for j in range(F.RACK_COLS)]
    yb0, yb1 = F.RACK_BEAM_Y                                     # beam / shoe extent (y): behind the wing leading edge at every column
    ys = list(np.linspace(-0.45, 0.10, 12))
    xa, xb_ = cols[0] - 0.10, cols[-1] + 0.10
    za, zb = _wing_low(wing, side * xa, ys), _wing_low(wing, side * xb_, ys)
    slope = (zb - za) / (xb_ - xa)
    zlow = lambda ax_: za + slope * (ax_ - xa)                   # local wing lower surface (dihedral-parallel line), |x| -> z
    if getattr(F, 'R1', False):
        return _irm_rack_rolled(side, L, wing, hp, xc, yo, slope, zlow(xc), za, zb)
    verts, faces, fm = [], [], []

    def box(x0, x1, y0, y1, zt0, zt1, zb0, zb1, m, nose=0.0):
        """slanted box: |x| from x0 to x1; top z zt0 (at x0) .. zt1 (x1), bottom zb0 .. zb1; front edge pulled down/back by `nose`."""
        b = len(verts)
        P = [(x0, y0, zb0), (x1, y0, zb1), (x1, y1, zb1), (x0, y1, zb0), (x0, y0, zt0), (x1, y0, zt1), (x1, y1 + nose, zt1), (x0, y1 + nose, zt0)]
        verts.extend(V((side * p[0], p[1], p[2])) for p in P)
        quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for q in quads:
            f = tuple(b + i for i in q)
            faces.append(f if side > 0 else tuple(reversed(f))); fm.append(m)

    # upper beam (pylon plate) under the wing: top 10 mm into the skin, bottom = upper shoe roots
    zu = lambda ax_: zlow(ax_) - F.RACK_UPPER_DROP              # upper tier axis
    zl = lambda ax_: zu(ax_) - F.RACK_PITCH_Z                    # lower tier axis
    sh = F.RAIL_SHOE
    ub_bot = lambda ax_: zu(ax_) + F.IRMS1_BODY_R + sh['h']
    box(xa + 0.03, xb_ - 0.03, yb0, yb1, zlow(xa + 0.03) + 0.010, zlow(xb_ - 0.03) + 0.010, ub_bot(xa + 0.03), ub_bot(xb_ - 0.03), 'rack_grey', nose=0.05)
    # lower beam between the tiers
    lb_top = lambda ax_: zu(ax_) - F.IRMS1_FIN_R * 0.7071 - 0.017
    lb_bot = lambda ax_: lb_top(ax_) - F.BEAM_T
    box(xa + 0.03, xb_ - 0.03, yb0, yb1, lb_top(xa + 0.03), lb_top(xb_ - 0.03), lb_bot(xa + 0.03), lb_bot(xb_ - 0.03), 'rack_grey', nose=0.03)
    # struts: two end plates + one centre plate (between columns 3 and 4: 34 mm fin-tip gap, plate 14 mm)
    for x0, x1 in ((xa + 0.03, xa + 0.05), (xb_ - 0.05, xb_ - 0.03), (xc - 0.007, xc + 0.007)):
        box(x0, x1, yb0 + 0.06, yb1 - 0.06, ub_bot(x0) + 0.002, ub_bot(x1) + 0.002, lb_bot(x0), lb_bot(x1), 'rack_grey')
    # rail shoes + mount points
    rails = []
    for tier, zf, top in (('upper', zu, ub_bot), ('lower', zl, lb_bot)):
        for j, ax_ in enumerate(sorted(cols, reverse=True)):         # outboard -> inboard
            z = zf(ax_)
            box(ax_ - sh['w'] / 2, ax_ + sh['w'] / 2, F.RACK_SHOE_Y[0], F.RACK_SHOE_Y[1], top(ax_) + 0.003, top(ax_) + 0.003, z + F.IRMS1_BODY_R - 0.004, z + F.IRMS1_BODY_R - 0.004, 'rack_grey')
            rails.append((tier, V((side * ax_, yo, z))))
    rack = mk('irm_rack_' + L, verts, faces, fm, parent=wing, origin=hp.matrix_world.translation.copy())
    rack['fi44_kind'] = 'store_mesh'
    em = []
    for i, (tier, p) in enumerate(rails):
        em.append(empty('irm_rail_%s_%02d' % (L, i + 1), p, wing, info=dict(note=f'IRM-S1 own-frame origin ({tier} tier); missile axis along +y, unrolled')))
    hpw = hp.matrix_world.translation
    return rack, em, dict(columns_abs_x=[round(c, 4) for c in cols], missile_origin_y=round(yo, 4), tail_y=F.RACK_TAIL_Y,
                          nose_y=round(yo + F.IRMS1_Y[1], 4), wing_low_fit=dict(z_at_inner=round(za, 4), z_at_outer=round(zb, 4), slope_per_m=round(slope, 4)),
                          upper_axis_z=[round(zu(c), 4) for c in cols], lower_axis_z=[round(zl(c), 4) for c in cols],
                          rails_world=[[round(c, 4) for c in p] for _, p in rails],
                          rails_hp_local_blender=[[round(c, 4) for c in (p - hpw)] for _, p in rails])


def _irm_rack_rolled(side, L, wing, hp, xc, yo, slope, z_wing_c, za, zb):
    """R1: the same rack, built LEVEL in the hardpoint frame rolled to the wing underside (u along the underside line, w normal to it), so it is
    mirror-symmetric about its hardpoint: one Unity mount prefab (SpawnMount does not mirror) is then correct on both wings. The R0 rack was
    sheared in world z (tiers stacked vertically), which is not symmetric in the rolled frame (Unity R1 build: 27 mm, rail sum x 0.35 m)."""
    th = math.atan(slope); c, s_ = math.cos(th), math.sin(th)
    hpw = hp.matrix_world.translation.copy()
    U, Wv = V((side * c, 0, s_)), V((-side * s_, 0, c))
    o = V((hpw.x, 0, hpw.z))
    P_ = lambda u, y, w: o + U * u + Wv * w + V((0, y, 0))
    ww = (z_wing_c - hpw.z) * c                                   # the wing underside line, level in this frame
    cols = [(j - (F.RACK_COLS - 1) / 2) * F.RACK_PITCH_X for j in range(F.RACK_COLS)]
    yb0, yb1 = F.RACK_BEAM_Y
    ua, ub = cols[0] - 0.10, cols[-1] + 0.10
    verts, faces, fm = [], [], []

    def box(u0, u1, y0, y1, wt, wb, m, nose=0.0):
        b = len(verts)
        Q = [(u0, y0, wb), (u1, y0, wb), (u1, y1, wb), (u0, y1, wb), (u0, y0, wt), (u1, y0, wt), (u1, y1 + nose, wt), (u0, y1 + nose, wt)]
        verts.extend(P_(*q) for q in Q)
        for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            f = tuple(b + i for i in q)
            faces.append(f if side > 0 else tuple(reversed(f))); fm.append('rack_grey')

    sh = F.RAIL_SHOE
    zu = ww - F.RACK_UPPER_DROP
    zl = zu - F.RACK_PITCH_Z
    ub_bot = zu + F.IRMS1_BODY_R + sh['h']
    lb_top = zu - F.IRMS1_FIN_R * 0.7071 - 0.017
    lb_bot = lb_top - F.BEAM_T
    box(ua + 0.03, ub - 0.03, yb0, yb1, ww + 0.010, ub_bot, 'rack_grey', nose=0.05)
    box(ua + 0.03, ub - 0.03, yb0, yb1, lb_top, lb_bot, 'rack_grey', nose=0.03)
    for u0, u1 in ((ua + 0.03, ua + 0.05), (ub - 0.05, ub - 0.03), (-0.007, 0.007)):
        box(u0, u1, yb0 + 0.06, yb1 - 0.06, ub_bot + 0.002, lb_bot, 'rack_grey')
    rails = []
    for tier, z, top in (('upper', zu, ub_bot), ('lower', zl, lb_bot)):
        for u in sorted(cols, reverse=True):                     # outboard -> inboard
            box(u - sh['w'] / 2, u + sh['w'] / 2, F.RACK_SHOE_Y[0], F.RACK_SHOE_Y[1], top + 0.003, z + F.IRMS1_BODY_R - 0.004, 'rack_grey')
            rails.append((tier, P_(u, yo, z), (u, z)))
    rack = mk('irm_rack_' + L, verts, faces, fm, parent=wing, origin=hpw)
    rack['fi44_kind'] = 'store_mesh'
    em = [empty('irm_rail_%s_%02d' % (L, i + 1), p, wing, info=dict(note=f'IRM-S1 own-frame origin ({tier} tier); missile axis along +y, rolled with the hardpoint'))
          for i, (tier, p, _) in enumerate(rails)]
    return rack, em, dict(columns_abs_x=[round(xc + side * 0 + u * c, 4) for u in cols], frame='rolled', roll_deg=round(math.degrees(th), 3),
                          missile_origin_y=round(yo, 4), tail_y=F.RACK_TAIL_Y, nose_y=round(yo + F.IRMS1_Y[1], 4),
                          wing_low_fit=dict(z_at_inner=round(za, 4), z_at_outer=round(zb, 4), slope_per_m=round(slope, 4)),
                          wing_line_w=round(ww, 4), upper_axis_w=round(zu, 4), lower_axis_w=round(zl, 4),
                          rails_world=[[round(c_, 4) for c_ in p] for _, p, _ in rails],
                          rails_hp_rolled=[[round(u, 4), round(yo - hpw.y, 4), round(w, 4)] for _, _, (u, w) in rails])


# ================================================================================================= gun packs
def _port_radius(gp, m):
    P = world_pts(gp)
    s = np.abs(P[:, 1] - m.y) < 0.12
    r = np.hypot(P[s, 0] - m.x, P[s, 2] - m.z)
    r = r[r < 0.06]
    return float(r.max()) if len(r) else 0.037 * K


def _port_patch(k, m, verts, faces, fm):
    """R1b: skin patch over the opening of gun port k in the fus_nose skin (port mouth + the dark trough ahead of it). The opening is FOUND by
    rays from the nose-section centre (0, y, zc) through the airframe-paint skin only: per 4 mm station along y, the run of angles where the
    ray finds no paint skin, tracked from the muzzle forward. Over that run (+ PLUG_OVERLAP each side) the patch radius is a quadratic fitted
    to the skin hits on both sides, PLUG_PROUD outside; the patch edge is folded PLUG_SKIRT inward. Returns its numbers for the contract."""
    nose = O['fus_nose']; me = nose.data; Mw = nose.matrix_world
    mi = [x.name if x else '' for x in me.materials]
    sk = mi.index('me262_skin')
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(Mw)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != sk], context='FACES')
    SV = np.array([tuple(v.co) for v in bm.verts if v.link_faces])
    Bs = BVHTree.FromBMesh(bm); bm.free()
    bd = bmesh.new(); bd.from_mesh(me); bd.transform(Mw)                 # the dark trough faces + the port tubes
    bmesh.ops.delete(bd, geom=[f for f in bd.faces if mi[f.material_index] != 'metal_dark'], context='FACES')
    tmp = bpy.data.meshes.new('tmp_gp'); bg = bmesh.new(); bg.from_mesh(O['gun_ports'].data); bg.transform(O['gun_ports'].matrix_world); bg.to_mesh(tmp); bg.free()
    bd.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    Bd = BVHTree.FromBMesh(bd); bd.free()

    def zc(y):
        # ray origin height: a fixed point 0.10 m below the muzzle line, inside the nose for the whole trough (the centre-line top / bottom
        # rays do not give the section centre here: the nose-gear well opening lets the bottom ray through)
        return float(m.z) - 0.10

    def ray(y, c, a):
        # skin radius along this ray, or None where the ray leaves through the port opening (no paint skin, or dark trough / tube first)
        o_, d_ = V((0, y, c)), V((math.cos(a), 0, math.sin(a)))
        h = Bs.ray_cast(o_, d_, 2.0)
        hd = Bd.ray_cast(o_, d_, 2.0)
        if h[0] is None or (hd[0] is not None and hd[3] < h[3] + 0.002):
            return None
        return h[3]
    step = 0.004
    span = 0.45                                                  # search +-0.45 rad about the track
    na_s = 360
    rows_open = []                                               # (y, c, lo, hi, hits_a, hits_r)
    c0 = zc(m.y)
    track = math.atan2(m.z - c0, m.x)
    y = m.y - 0.12
    started = False
    while y < m.y + 0.60:
        c = zc(y)
        A = [track + span * (2 * i / (na_s - 1) - 1) for i in range(na_s)]
        R = [ray(y, c, a) for a in A]
        runs, cur = [], None
        for i, r in enumerate(R):
            if r is None:
                cur = [i, i] if cur is None else [cur[0], i]
            elif cur is not None:
                runs.append(cur); cur = None
        if cur is not None:
            runs.append(cur)
        runs = [r_ for r_ in runs if r_[0] > 0 and r_[1] < na_s - 1]       # a run touching the search edge is not this port
        if runs:
            best = min(runs, key=lambda r_: abs((A[r_[0]] + A[r_[1]]) / 2 - track))
            if abs((A[best[0]] + A[best[1]]) / 2 - track) < 0.15:
                lo, hi = A[best[0]], A[best[1]]
                ha = [a for a, r in zip(A, R) if r is not None and (lo - 0.12 < a < lo or hi < a < hi + 0.12)]
                hr = [r for a, r in zip(A, R) if r is not None and (lo - 0.12 < a < lo or hi < a < hi + 0.12)]
                rows_open.append((y, c, lo, hi, ha, hr))
                track = (lo + hi) / 2
                started = True
            elif started:
                break
        elif started:
            break
        y += step
    if not rows_open:
        return dict(found=False)
    # one overlap station before and after the opening, with the envelope of its neighbour
    rows = [(rows_open[0][0] - F.PLUG_OVERLAP,) + rows_open[0][1:]] + rows_open + [(rows_open[-1][0] + F.PLUG_OVERLAP,) + rows_open[-1][1:]]
    # smooth the envelope: running min / max over +-2 stations (no zig-zag edge)
    los = [r_[2] for r_ in rows]; his = [r_[3] for r_ in rows]
    los = [min(los[max(0, i - 2):i + 3]) for i in range(len(rows))]
    his = [max(his[max(0, i - 2):i + 3]) for i in range(len(rows))]
    na = 12
    grid = []
    for (yy, c, _, _, ha, hr), lo, hi in zip(rows, los, his):
        c = zc(yy)
        rr = math.hypot(m.x, m.z - c)
        pad = F.PLUG_OVERLAP / max(rr, 0.05)
        lo_, hi_ = lo - pad, hi + pad
        # the skin hits at this station on both sides (recast at the patch station so the overlap rows fit their own skin)
        ha2, hr2 = [], []
        for a in list(np.linspace(lo_ - 0.10, lo_, 6)) + list(np.linspace(hi_, hi_ + 0.10, 6)):
            r = ray(yy, c, a)
            if r is not None:
                ha2.append(a); hr2.append(r)
        cf = np.polyfit(ha2, hr2, 2) if len(ha2) >= 4 else ([np.mean(hr2)] if hr2 else [rr])
        row = []
        for j in range(na + 1):
            a = lo_ + (hi_ - lo_) * j / na
            r = float(np.polyval(cf, a))
            r = r + F.PLUG_PROUD
            row.append(V((r * math.cos(a), yy, c + r * math.sin(a))))
        grid.append(row)
    ny = len(grid) - 1
    b0 = len(verts)
    W = na + 1
    for row in grid:
        verts += row
    vi = lambda i, j: b0 + i * W + j
    g0 = len(faces)
    for i in range(ny):
        for j in range(na):
            faces.append((vi(i, j), vi(i + 1, j), vi(i + 1, j + 1), vi(i, j + 1))); fm.append('me262_skin')
    rim = [vi(0, j) for j in range(W)] + [vi(i, na) for i in range(1, ny + 1)] + [vi(ny, j) for j in range(na - 1, -1, -1)] + [vi(i, 0) for i in range(ny - 1, 0, -1)]
    sb = len(verts)
    for r_ in rim:
        p = verts[r_]; cc = V((0, p.y, zc(p.y)))
        verts.append(p - (p - cc).normalized() * F.PLUG_SKIRT)
    nr = len(rim)
    for t in range(nr):
        u = (t + 1) % nr
        faces.append((rim[t], rim[u], sb + u, sb + t)); fm.append('me262_skin')
    a_, b_, c_ = (verts[i] for i in faces[g0][:3])
    if (b_ - a_).cross(c_ - a_).dot(a_ - V((0, a_.y, zc(a_.y)))) < 0:
        for t in range(g0, len(faces)):
            faces[t] = tuple(reversed(faces[t]))
    return dict(found=True, y=[round(rows[0][0], 4), round(rows[-1][0], 4)], stations=len(rows), open_deg_max=round(math.degrees(max(h - l for l, h in zip(los, his))), 2))


def gun_packs():
    nose = O['fus_nose']
    gp = O['gun_ports']
    out = {}
    hp = empty('gunpack_hardpoint', F.PACK_HP, nose, info=dict(note='gun-pack hardpoint (fus_nose): both pack mounts hang here'))
    # 30 mm x 4: barrels in the four Me 262 port tubes
    verts, faces, fm, tips, plugs_v, plugs_f, plugs_m = [], [], [], {}, [], [], []
    sleeve_faces = []                                   # R1c: port_plugs faces that are the port sleeves (face attribute fi44_bake_part = 1)
    e1, e2 = V((1, 0, 0)), V((0, 0, 1))
    for k in ('UL', 'UR', 'LL', 'LR'):
        m = O['muzzle_' + k].matrix_world.translation.copy()
        pr = _port_radius(gp, m)
        tip = m + V((0, F.B30_STICKOUT, 0))
        lathe(verts, faces, fm, [(m.y - 0.076, F.B30_R), (tip.y - 0.045, F.B30_R), (tip.y - 0.045, F.B30_R * 1.28), (tip.y, F.B30_R * 1.28), (tip.y, F.B30_R * 0.62),
                                 (tip.y - 0.03, F.B30_R * 0.62), (tip.y - 0.03, 0.0)], lambda y, m=m: V((m.x, y, m.z)), 16, 'gun_steel')
        tips[k] = tip
        if getattr(F, 'R1B', False):
            # R1b: a skin patch over the whole dark trough + port mouth (the R1 cap sat at the back of the trough: in game the plugged ports
            # still read as dark ovals); airframe paint, livery UVs from atlas_repack
            out['plug_' + k] = _port_patch(k, m, plugs_v, plugs_f, plugs_m)
            # + the R1 cap in the port-tube mouth (the tube lip stands ~28 mm out of the skin, so the patch cannot hide it): airframe paint,
            # wound outward now (the lathe winding fix); R1 had it inside-out, culled in game, so the dark tube inside showed
            if getattr(F, 'R1C', False):
                # R1c: the R1b cap sat in the tube mouth (radius = port radius, 35 mm deep): in game each port still showed the dark tube wall
                # beside the cap where the tube stands out of the skin (up to ~0.1 m on the inboard side). Now a painted sleeve over the WHOLE
                # protruding tube (tube outer radius + PORT_SLEEVE_PAD, from PORT_SLEEVE_BACK behind the tube front, inside the skin on every
                # side) closed by a blunt rounded front flush with the tube mouth: the plugged port reads as one airframe-colour stub.
                gpP = world_pts(gp)
                sel = (np.hypot(gpP[:, 0] - m.x, gpP[:, 2] - m.z) < 0.06) & (np.abs(gpP[:, 1] - m.y) < 0.15)
                r_out = float(np.hypot(gpP[sel, 0] - m.x, gpP[sel, 2] - m.z).max()); y_fr = float(gpP[sel, 1].max())
                rs = r_out + F.PORT_SLEEVE_PAD
                _f0 = len(plugs_f)
                lathe(plugs_v, plugs_f, plugs_m, [(y_fr - F.PORT_SLEEVE_BACK, rs), (y_fr - 0.002, rs), (y_fr + 0.002, rs * 0.94), (y_fr + 0.005, rs * 0.78),
                                                  (y_fr + 0.0068, rs * 0.45), (y_fr + 0.0074, 0.0)], lambda y, m=m: V((m.x, y, m.z)), 24, 'me262_skin')
                sleeve_faces += list(range(_f0, len(plugs_f)))
                out['sleeve_' + k] = dict(tube_r=round(r_out, 4), tube_front_y=round(y_fr, 4), sleeve_r=round(rs, 4), back_y=round(y_fr - F.PORT_SLEEVE_BACK, 4))
            else:
                lathe(plugs_v, plugs_f, plugs_m, [(m.y - 0.035, pr * 0.97), (m.y - 0.008, pr * 0.97), (m.y + 0.002, pr * 0.70), (m.y + 0.006, 0.0)],
                      lambda y, m=m: V((m.x, y, m.z)), 16, 'me262_skin')
        else:
            # faired plug in the port mouth (Hardpoint plug renderer + the 57 mm pack): a shallow cap
            lathe(plugs_v, plugs_f, plugs_m, [(m.y - 0.035, pr * 0.97), (m.y - 0.008, pr * 0.97), (m.y + 0.002, pr * 0.70), (m.y + 0.006, 0.0)],
                  lambda y, m=m: V((m.x, y, m.z)), 16, 'fi44_grey')
        out['port_' + k] = dict(muzzle=[round(c, 4) for c in m], port_radius=round(pr, 4))
    b30 = mk('pack30_barrels', verts, faces, fm, parent=nose, origin=V(F.PACK_HP)); b30['fi44_kind'] = 'store_mesh'
    plugs = mk('port_plugs', plugs_v, plugs_f, plugs_m, parent=nose, origin=V(F.PACK_HP)); plugs['fi44_kind'] = 'plug_mesh'
    if sleeve_faces:
        # bake_alias_fi44.py splits these faces off in memory for the bakes: the trough patches are painted as the fus_nose skin (soot, panel
        # lines), the sleeves as plain airframe paint (the MK 108 soot law peaks right on the port axis and turned the R1c sleeves dark)
        at = plugs.data.attributes.new('fi44_bake_part', 'INT', 'FACE')
        sf = set(sleeve_faces)
        for p_ in plugs.data.polygons:
            at.data[p_.index].value = 1 if p_.index in sf else 0
        out['sleeve_faces'] = len(sf)
    em = [empty('muzzle30_' + k, tips[k] + V((0, 0.005, 0)), nose) for k in ('UL', 'UR', 'LL', 'LR')]
    # 57 mm: the stock barrel on x = 0 above the nose-well roof. The placement is SEARCHED on the stock barrel mesh from the user's install
    # (study stock_fi44.npz, read at build time, never stored): for each barrel-axis height the skin exit, then the most-aft slide
    # where every vertex ahead of the exit is clear of the skin (>= 8 mm) and below the pilot's over-nose line, every vertex behind it
    # is inside the nose and >= 20 mm above the well roof; the height with the least muzzle stick-out wins.
    B = bvh_world([nose])
    roof = max((O['well_nose'].matrix_world @ v.co).z for v in O['well_nose'].data.vertices)
    eye = O['pilot_eye'].matrix_world.translation
    tip_y = max((nose.matrix_world @ v.co).y for v in nose.data.vertices)
    sight = lambda y: eye.z - (y - eye.y) * math.tan(math.radians(F.OVERNOSE_DEG))
    BV = None
    try:
        BV = np.load(os.path.join(F.STOCK_DIR, 'stock_fi44.npz'))['b57_barrel']
    except OSError:
        pass
    best = None
    if BV is not None:
        sub = BV[::3]
        for za in np.arange(0.28, 0.4201, 0.01):
            h = B.ray_cast(V((0, 5.0, za)), V((0, -1, 0)), 3.0)
            if h[0] is None:
                continue
            ye = h[0].y
            for o_ in np.arange(2.70, 1.50, -0.02):
                R = V((0, ye - o_, za - F.B57_AXIS_POD_Z))
                ok = True
                for p in sub:
                    w = R + V(tuple(p))
                    if p[1] > o_ + 0.03:
                        if B.ray_cast(w, V((0, 0, 1)), 2.0)[0] is not None or B.find_nearest(w)[3] < 0.008 or w.z > sight(w.y):
                            ok = False; break
                    elif p[1] < o_ - 0.05:
                        if B.ray_cast(w, V((0, 0, 1)), 2.0)[0] is None or w.z < roof + 0.020:
                            ok = False; break
                if ok:
                    stick = R.y + F.B57_MUZZLE_POD[1] - tip_y
                    if best is None or stick < best['stick']:
                        best = dict(za=float(za), ye=ye, o=float(o_), R=R, stick=stick)
                    break
    if best is None:                                   # no stock data: the spec placement (unchecked)
        za = F.B57_AXIS_Z
        ye = B.ray_cast(V((0, 5.0, za)), V((0, -1, 0)), 3.0)[0].y
        best = dict(za=za, ye=ye, o=F.B57_EXIT_POD_Y, R=V((0, ye - F.B57_EXIT_POD_Y, za - F.B57_AXIS_POD_Z)), stick=None)
    z, yx, rec = best['za'], best['ye'], best['R']
    verts, faces, fm = [], [], []
    ax = lambda y: V((0, y, z))
    R_ = F.B57_COLLAR_R
    if getattr(F, 'R1B', False):
        # R1b: painted teardrop exit fairing (slot 0 = airframe paint, so ColorableMount skins it) + a gun-steel bore lip; the R1 gun-steel drum
        # stood half out of the nose top and read as a dark half ring
        # one closed outline: teardrop (tail on the axis, inside the nose) -> front lip -> bore wall back 50 mm -> bore floor on the axis
        y_f = yx + F.COLLAR57[-1][0]
        prof = [(yx + dy, r) for dy, r in F.COLLAR57] + [(y_f, F.COLLAR57_BORE), (y_f - 0.05, F.COLLAR57_BORE), (y_f - 0.05, 0.0)]
        lathe(verts, faces, fm, prof, ax, 32, 'me262_skin', cap_back=False)
        for i in range(len(faces) - 2 * 32, len(faces)):        # bore wall + bore floor: gun steel
            fm[i] = 'gun_steel'
    else:
        lathe(verts, faces, fm, [(yx - 0.10, R_), (yx + 0.03, R_), (yx + 0.03, 0.062), (yx - 0.02, 0.062), (yx - 0.02, 0.0)], ax, 24, 'gun_steel')
    col = mk('pack57_collar', verts, faces, fm, parent=nose, origin=ax(yx)); col['fi44_kind'] = 'store_mesh'
    em.append(empty('pack57_recoil', rec, nose, info=dict(note='origin for the stock 57 mm barrel (gun_57mm_pod recoil child, identity rotation)')))
    mz = rec + V(F.B57_MUZZLE_POD)
    em.append(empty('muzzle57', mz, nose, info=dict(note='stock gun_57mm_pod muzzle point carried over')))
    out['p57'] = dict(axis_z=round(z, 4), skin_exit_y=round(yx, 4), exit_pod_y=round(best['o'], 3), recoil_origin=[round(c, 4) for c in rec], muzzle=[round(c, 4) for c in mz],
                      muzzle_ahead_of_nose_tip=None if best['stick'] is None else round(best['stick'], 3), searched=BV is not None)
    hpw = V(F.PACK_HP)
    out['hp_local'] = {e.name: [round(c, 4) for c in (e.matrix_world.translation - hpw)] for e in em}
    return [b30, plugs, col], em + [hp], out


# ================================================================================================= R1c (2026-12-13): airbrake, lights, leftovers
MATS.setdefault('light_off', (0.10, 0.22, 0.12, 1))      # green gear-down / formation strip, unlit (Unity: stock light_green_off -> slimelight_on)
MATS.setdefault('structure', (0.36, 0.37, 0.31, 1))


def _bvh_mats(objs, mats=('me262_skin',)):
    """world BVH of the faces of `objs` whose material is in `mats` (None = all) -> (BVHTree, owner list)."""
    bm = bmesh.new(); own = []
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        mi = [x.name if x else '' for x in o.data.materials]
        if mats is not None:
            bmesh.ops.delete(t, geom=[f for f in t.faces if (mi[f.material_index] if mi else '') not in mats], context='FACES')
        for f in t.faces:
            own.append((o.name, mi[f.material_index] if mi else ''))
        tmp = bpy.data.meshes.new('tmp_bvh'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    B = BVHTree.FromBMesh(bm); bm.free()
    return B, own


_EXT = {}


def _exterior():
    """BVH of everything visible from outside (no internals, inner shells, collider sources, packs) for the first-hit checks"""
    if 'B' not in _EXT:
        skip = ('int_', 'jumo_', 'nacelle_inner_', 'nacelle_ceiling_', 'fin_inner', 'radio_', 'ck_', 'gauge_')
        objs = [o for o in O if o.type == 'MESH' and o.name not in ('stab_L', 'stab_R', 'pack30_barrels') and not o.name.startswith(skip)]
        _EXT['B'], _EXT['own'] = _bvh_mats(objs, None)
    return _EXT['B'], _EXT['own']


def _first(o_, d_):
    B, own = _exterior()
    h = B.ray_cast(V(o_), V(d_), 20.0)
    return (None, None, None) if h[0] is None else (h[0], h[1], own[h[2]][0])


def _close_shell(verts, faces, f0):
    """faces[f0:] are one closed shell: wind them so the signed volume is positive (normals outward)"""
    vol = 0.0
    for f in faces[f0:]:
        a = verts[f[0]]
        for k in range(1, len(f) - 1):
            vol += a.dot(verts[f[k]].cross(verts[f[k + 1]])) / 6.0
    if vol < 0:
        for i in range(f0, len(faces)):
            faces[i] = tuple(reversed(faces[i]))
    return abs(vol)


def _grid_shell(verts, faces, fm, top, bot, mat):
    """closed shell from two grids (rows x cols) of the same shape: top sheet, bottom sheet, four side walls"""
    f0 = len(faces); R, C = len(top), len(top[0])
    bt = len(verts); verts += [p for r in top for p in r]
    bb = len(verts); verts += [p for r in bot for p in r]
    it = lambda i, j: bt + i * C + j
    ib = lambda i, j: bb + i * C + j
    for i in range(R - 1):
        for j in range(C - 1):
            faces.append((it(i, j), it(i + 1, j), it(i + 1, j + 1), it(i, j + 1)))
            faces.append((ib(i, j + 1), ib(i + 1, j + 1), ib(i + 1, j), ib(i, j)))
    rim = [(0, j) for j in range(C)] + [(i, C - 1) for i in range(1, R)] + [(R - 1, j) for j in range(C - 2, -1, -1)] + [(i, 0) for i in range(R - 2, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        faces.append((it(*a), ib(*a), ib(*b), it(*b)))
    fm += [mat] * (len(faces) - f0)
    return _close_shell(verts, faces, f0)


def _lathe_n(verts, faces, fm, prof, origin, axis, n):
    """closed lathe about `axis` through `origin`: prof [(h along axis, r, material of the band to the next ring)]; first ring capped,
    last r = 0 = the tip. Wound outward by signed volume."""
    axis = V(axis).normalized()
    e1 = axis.cross(V((0, 0, 1)) if abs(axis.z) < 0.9 else V((1, 0, 0))).normalized(); e2 = axis.cross(e1)
    f0 = len(faces); rings = []
    for h, r, _ in prof:
        c = V(origin) + axis * h
        if r <= 1e-7:
            verts.append(c); rings.append([len(verts) - 1])
        else:
            b = len(verts); verts += ring(c, e1, e2, r, n); rings.append(list(range(b, b + n)))
    for (a, b), (_, _, m) in zip(zip(rings, rings[1:]), prof):
        for j in range(n):
            k = (j + 1) % n
            if len(b) == 1:
                faces.append((a[j], a[k], b[0]))
            else:
                faces.append((a[j], a[k], b[k], b[j]))
            fm.append(m)
    faces.append(tuple(reversed(rings[0]))); fm.append(prof[0][2])
    return _close_shell(verts, faces, f0)


# ------------------------------------------------------------------------------------------------- airbrake panels
def airbrake_panels():
    """two flank panels on fus_rear (design 0.1 #4): the FD-32 core (blender/fd32/airbrake1912_fd32.py, imported read only; the LF-40 1.9.17
    add-on uses it unchanged) on the fus_rear me262_skin faces of THIS model, at fi44_spec.AB_SITE. Built into the main model (the atlas is
    re-packed in R1c anyway): the panel's paint faces are airframe paint (me262_skin) and get their own atlas islands, the liveries are baked
    on them in the shut pose, so the camouflage runs across the shut panel. Objects per side: airbrake_<S>_hinge (EMPTY, fus_rear, the FD frame:
    Unity X = hinge line, Y = outward, Z = forward), airbrake_<S> (MESH, child of the hinge), airbrake_tray_<S> (MESH, fus_rear, the fixed well)."""
    import sys as _s
    fdp = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fd32'))
    if fdp not in _s.path:
        _s.path.insert(0, fdp)
    import airbrake1912_fd32 as FD
    fus = O['fus_rear']; me = fus.data; Mw = fus.matrix_world; N3 = Mw.to_3x3().inverted().transposed()
    si = [x.name if x else '' for x in me.materials].index('me262_skin')
    site = dict(F.AB_SITE); y0, y1 = site['y_hinge'], site['y_aft']
    C = O[F.ROOT_NAME].matrix_world.translation
    rep = dict(generator='blender/fi44/fi44_art.py airbrake_panels (core blender/fd32/airbrake1912_fd32.py, read only)', site=site,
               proud=FD.PROUD, seam=FD.SEAM, depth=FD.DEPTH, max_angle=F.AB_MAX_ANGLE, open_speed=F.AB_OPEN_SPEED, owner='fus_rear',
               materials=dict(panel=F.AB_MATS, tray=F.AB_TRAY_MATS),
               frame='Unity x right, y up, z forward, relative to FI44_root (the CoM); hinge local: X = hinge line, Y = outward, Z = forward; '
                     'stock Airbrake Rotate(+maxAngle about local X) swings the aft (-Z) edge outward (+Y)', sides={})
    made = []
    for side in (-1, 1):
        L = 'L' if side < 0 else 'R'
        tris = []
        for p in me.polygons:
            if p.material_index != si:
                continue
            c = Mw @ p.center; n = (N3 @ p.normal).normalized()
            if not (y1 - 0.45 < c.y < y0 + 0.45) or n.x * side < 0.3 or c.x * side < 0.1:
                continue
            pts = [(tuple(Mw @ me.vertices[me.loops[li].vertex_index].co), (0.0, 0.0)) for li in p.loop_indices]
            for k in range(1, len(pts) - 1):
                tris.append((pts[0], pts[k], pts[k + 1]))
        r = FD.build_side(tris, side, site)
        o, x, t, nn = r['frame']
        R3 = Matrix(((x[0], t[0], nn[0]), (x[1], t[1], nn[1]), (x[2], t[2], nn[2])))
        hinge = G.empty('airbrake_%s_hinge' % L, V(o), parent=fus, rot=R3, size=0.1,
                        info=dict(kind='airbrake_hinge', note='FI-44 R1c: Unity local X = hinge line, Y = outward, Z = forward; the stock Airbrake '
                                  'rotates +maxAngle about local X (aft edge outward); max 55 deg, openSpeed 1'))
        hinge['fi44_kind'] = 'airbrake_hinge'; hinge['fi44_new'] = 1
        Mh = hinge.matrix_world.copy()

        def build(faces, mm, name, parent, kind, origin, rot):
            vs, fs, fms, keys = [], [], [], {}
            for f in faces:
                vl, _, m0 = f[0], f[1], f[2]
                mn = mm.get(m0, m0)
                idx = []
                for q in vl:
                    w = Mh @ V(q) if parent is hinge else V(q)
                    k = (round(w.x, 6), round(w.y, 6), round(w.z, 6)) if mn == 'me262_skin' else None
                    if k is not None and k in keys:
                        idx.append(keys[k])
                    else:
                        if k is not None:
                            keys[k] = len(vs)
                        idx.append(len(vs)); vs.append(w)
                fs.append(tuple(idx)); fms.append(mn)
            ob = mk(name, vs, fs, fms, parent=None, origin=origin, kind=kind)
            if rot is not None:
                G.set_origin(ob, V(origin), rot=rot)
            G.set_parent(ob, parent)
            sk = [x.name for x in ob.data.materials].index('me262_skin') if 'me262_skin' in [x.name for x in ob.data.materials] else -1
            for p in ob.data.polygons:
                p.use_smooth = p.material_index == sk
            return ob
        # panel faces come in hinge-local coordinates; the tray in world
        panel = build(r['panel'], F.AB_MATS, 'airbrake_' + L, hinge, 'airbrake_panel', V(o), R3)
        panel['b25_info'] = json.dumps(dict(kind='airbrake_panel', note='FI-44 R1c flank airbrake panel: slot me262_skin = airframe paint (livery atlas), '
                                            'metal_dark seam / rim / knuckles / arms, structure inner face; no collider, not a part'))
        # paint slot first (ColorableMount / skinnable renderers take slot 0 as the paint)
        _paint_first(panel)
        tray = build(r['tray'], F.AB_TRAY_MATS, 'airbrake_tray_' + L, fus, 'airbrake_tray', V(o), None) if r['tray'] else None
        if tray is not None:
            tray['b25_info'] = json.dumps(dict(kind='airbrake_tray', note='FI-44 R1c fixed well floor under the panel (child of fus_rear), seen only open'))
        st = dict(r['stats'])
        fr = r['frame']
        fc = FD.to_world(tuple(st['free_edge_local']), fr); fo = FD.to_world(tuple(st['free_edge_open_local']), fr)
        st.update(hinge_blender=[round(a, 5) for a in o], hinge_unity=[round(a, 5) for a in FD.unity(FD.sub(o, tuple(C)))],
                  hinge_x_unity=[round(a, 6) for a in FD.unity(x)], forward_unity=[round(a, 6) for a in FD.unity(t)],
                  outward_unity=[round(a, 6) for a in FD.unity(nn)],
                  free_edge_closed_unity=[round(a, 4) for a in FD.unity(FD.sub(fc, tuple(C)))],
                  free_edge_open_unity=[round(a, 4) for a in FD.unity(FD.sub(fo, tuple(C)))],
                  free_edge_gain_abs_x_m=round(abs(fo[0]) - abs(fc[0]), 4),
                  objects=dict(hinge=hinge.name, panel=panel.name, tray=tray.name if tray else None),
                  tris=dict(panel=sum(len(p.vertices) - 2 for p in panel.data.polygons), tray=sum(len(p.vertices) - 2 for p in tray.data.polygons) if tray else 0),
                  materials=dict(panel=[x.name for x in panel.data.materials], tray=[x.name for x in tray.data.materials] if tray else []))
        rep['sides'][L] = st
        made += [hinge.name, panel.name] + ([tray.name] if tray else [])
    rep['objects'] = made
    return rep


def _paint_first(ob):
    """reorder material slots so me262_skin is slot 0 (face indices remapped)"""
    me = ob.data; names = [x.name for x in me.materials]
    if not names or names[0] == 'me262_skin' or 'me262_skin' not in names:
        return
    new = ['me262_skin'] + [n for n in names if n != 'me262_skin']
    idx = [names[p.material_index] for p in me.polygons]
    me.materials.clear()
    for n in new:
        me.materials.append(bpy.data.materials[n])
    for p, n in zip(me.polygons, idx):
        p.material_index = new.index(n)


# ------------------------------------------------------------------------------------------------- lights
def _nav_led(side):
    L = 'L' if side < 0 else 'R'
    tip = O['wing_tip_' + L]
    B, _ = _bvh_mats([tip])
    ya, yb = F.NAV_LED_Y; H = F.NAV_LED_HALF_H; o0, o1 = F.NAV_LED_OFF
    span = ya - yb; NA, NC = 19, 9
    top, bot = [], []
    for i in range(NA):
        t = i / (NA - 1); y = ya - span * t
        e = min(t, 1 - t) * span
        hh = H if e >= H else max(math.sqrt(max(H * H - (H - e) ** 2, 0.0)), 0.30 * H)
        best = None
        for kz in range(121):
            z = 0.10 + 0.24 * kz / 120
            h = B.ray_cast(V((side * 7.0, y, z)), V((-side, 0, 0)), 3.0)
            if h[0] is not None and (best is None or side * h[0].x > side * best.x):
                best = h[0]
        if best is None:
            raise SystemExit('[fi44 art] nav LED: no tip edge at y %.3f' % y)
        rt, rb = [], []
        for j in range(NC):
            u = -1 + 2 * j / (NC - 1)
            h = B.ray_cast(V((side * 7.0, y, best.z + u * hh)), V((-side, 0, 0)), 3.0)
            if h[0] is None:
                raise SystemExit('[fi44 art] nav LED: ray missed the tip')
            n_ = h[1] if h[1].x * side > 0 else -h[1]
            cr = (1 - u * u) * min(1.0, e / (0.5 * H) + 0.2)
            rt.append(h[0] + n_ * (o0 + (o1 - o0) * cr)); rb.append(h[0] + n_ * o0)
        top.append(rt); bot.append(rb)
    verts, faces, fm = [], [], []
    _grid_shell(verts, faces, fm, top, bot, 'lens_red' if side < 0 else 'lens_green')
    c = top[NA // 2][NC // 2]
    o = mk('nav_led_' + L, verts, faces, fm, parent=tip, origin=c, kind='light')
    o['b25_info'] = json.dumps(dict(kind='light', light='nav', color='red' if side < 0 else 'green', note='FI-44 R1c flush LED nav lens on the tip edge'))
    return o, dict(y=list(F.NAV_LED_Y), centre=[round(a, 4) for a in c], half_h=H)


def _tail_led():
    rud = O['rudder']
    P = world_pts(rud)
    z0, z1 = F.TAIL_LED['z']; zm = 0.5 * (z0 + z1); r = F.TAIL_LED['r']
    s = np.abs(P[:, 2] - zm) < 0.04
    yte = float(P[s, 1].min())
    c = V((0.0, yte - r + F.TAIL_LED['sink'], zm))
    verts, faces, fm = [], [], []
    hl = 0.5 * (z1 - z0) - r
    prof = [(-hl - r, 0.0, 'lens_white')]
    for a in (75, 60, 40, 20):
        prof.append((-hl - r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), 'lens_white'))
    prof += [(-hl, r, 'lens_white'), (hl, r, 'lens_white')]
    for a in (20, 40, 60, 75):
        prof.append((hl + r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), 'lens_white'))
    prof.append((hl + r, 0.0, 'lens_white'))
    # _lathe_n caps the first ring; here the first ring is a point: build from the second point with the bottom tip appended manually
    axis = V((0, 0, 1)); e1 = V((1, 0, 0)); e2 = V((0, 1, 0)); n = 16
    f0 = len(faces); rings = []
    for h, rr, _ in prof:
        cc = c + axis * h
        if rr <= 1e-7:
            verts.append(cc); rings.append([len(verts) - 1])
        else:
            b = len(verts); verts += ring(cc, e1, e2, rr, n); rings.append(list(range(b, b + n)))
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            if len(a) == 1:
                faces.append((a[0], b[k], b[j]))
            elif len(b) == 1:
                faces.append((a[j], a[k], b[0]))
            else:
                faces.append((a[j], a[k], b[k], b[j]))
            fm.append('lens_white')
    _close_shell(verts, faces, f0)
    o = mk('tail_led', verts, faces, fm, parent=rud, origin=c, kind='light')
    o['b25_info'] = json.dumps(dict(kind='light', light='tail', color='white', note='FI-44 R1c LED pill on the rudder trailing edge'))
    return o, dict(centre=[round(a, 4) for a in c], te_y=round(yte, 4), r=r)


def _beacon(name, y, up):
    fus = O['fus_rear']
    B, _ = _bvh_mats([fus])
    d = V((0, 0, -1)) if up else V((0, 0, 1))
    h = B.ray_cast(V((0.0, y, 0.0)) - d * 3.0, d, 6.0)
    if h[0] is None:
        raise SystemExit('[fi44 art] beacon: no skin at y %.2f' % y)
    p = h[0]; n_ = (h[1] if h[1].dot(d) < 0 else -h[1])
    n_ = V((0.0, n_.y, n_.z)).normalized()                       # symmetric about x = 0
    bc = F.BEACON; rd_, sk = bc['r_dome'], bc['sink']
    prof = [(-sk, bc['r_base'], 'metal_dark'), (0.003, bc['r_base'], 'metal_dark'), (0.003, rd_, 'lens_red'), (0.009, rd_ * 0.94, 'lens_red'),
            (0.014, rd_ * 0.76, 'lens_red'), (0.018, rd_ * 0.46, 'lens_red'), (bc['h_dome'], 0.0, 'lens_red')]
    verts, faces, fm = [], [], []
    _lathe_n(verts, faces, fm, prof, p, n_, 28)
    o = mk(name, verts, faces, fm, parent=fus, origin=p, kind='light')
    o['b25_info'] = json.dumps(dict(kind='light', light='anticollision', color='red', note='FI-44 R1c red anti-collision dome (%s)' % ('spine' if up else 'belly')))
    return o, dict(base=[round(a, 4) for a in p], normal=[round(a, 4) for a in n_])


def _strip(name, parent, bvh_objs, path, nrm, across, check_dir=None):
    """green strip along path (surface points) on bvh_objs' faces: 5 columns across, each projected back onto the surface along its normal;
    top STRIP_PROUD above, bottom STRIP_DEPTH below (closed shell, light_off). check_dir: every path point must be the FIRST exterior hit
    from outside along -normal and belong to `parent` (no strip under a slat / door / another part)."""
    B, _ = _bvh_mats(bvh_objs, None)
    w = F.STRIP_W
    top, bot = [], []
    for p, n_, a in zip(path, nrm, across):
        rt, rb = [], []
        for cc in (-0.5, -0.25, 0.0, 0.25, 0.5):
            q0 = p + a * (cc * w)
            h = B.ray_cast(q0 + n_ * 0.06, -n_, 0.12)
            if h[0] is None:
                raise SystemExit('[fi44 art] strip %s: column ray missed' % name)
            nq = h[1] if h[1].dot(n_) > 0 else -h[1]
            rt.append(h[0] + nq * F.STRIP_PROUD); rb.append(h[0] - nq * F.STRIP_DEPTH)
        top.append(rt); bot.append(rb)
        hit, _, own = _first(p + n_ * 0.5, -n_)
        if own != parent.name or (hit - p).length > 0.003:
            raise SystemExit('[fi44 art] strip %s: point %s is not the first exterior hit on %s (got %s)' % (name, tuple(round(c_, 3) for c_ in p), parent.name, own))
    verts, faces, fm = [], [], []
    _grid_shell(verts, faces, fm, top, bot, 'light_off')
    c = path[len(path) // 2]
    o = mk(name, verts, faces, fm, parent=parent, origin=c, kind='gear_light')
    o['b25_info'] = json.dumps(dict(kind='gear_light', note='FI-44 R1c green gear-down / formation strip (stock light_green_off; slimelight_on with the gear down)'))
    return o, dict(parent=parent.name, centre=[round(a_, 4) for a_ in c], length=round((path[-1] - path[0]).length, 3))


def _line(objs, starts, d, mats=('me262_skin',)):
    B, _ = _bvh_mats(objs, mats)
    path, nrm = [], []
    for s_ in starts:
        h = B.ray_cast(V(s_), V(d), 8.0)
        if h[0] is None:
            raise SystemExit('[fi44 art] strip: no surface from %s' % (tuple(round(c, 3) for c in s_),))
        path.append(h[0]); nrm.append(h[1] if h[1].dot(V(d)) < 0 else -h[1])
    return path, nrm


def _across(path, nrm):
    return [n_.cross((path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()).normalized() for i, n_ in enumerate(nrm)]


def lights_r1c():
    """modern light set (design 0.1 #5): LED nav lenses on the tip edges, LED tail pill, two red anti-collision domes, nine green gear-down /
    formation strips (LF-40 R3 pattern), each its own object on the part it sits on. The period lenses are removed by build_fi44 (LIGHTS_REMOVE)."""
    out = dict(objects={}, removed=list(F.LIGHTS_REMOVE))
    for side in (-1, 1):
        o, i = _nav_led(side); out['objects'][o.name] = i
    o, i = _tail_led(); out['objects'][o.name] = i
    for nm_, y, up in (('beacon_top', F.BEACON['top_y'], True), ('beacon_bottom', F.BEACON['bot_y'], False)):
        o, i = _beacon(nm_, y, up); out['objects'][o.name] = i
    # strips
    for side in (-1, 1):
        L = 'L' if side < 0 else 'R'
        # main strut front face
        leg = O['gear_main_%s_leg' % L]
        gm = [x.name for x in leg.data.materials].index('gear_metal')
        P = np.array([tuple(leg.matrix_world @ leg.data.vertices[v].co) for p in leg.data.polygons if p.material_index == gm for v in p.vertices])
        cen = P.mean(0); _, _, vt = np.linalg.svd(P - cen); ax = vt[0] if vt[0][2] < 0 else -vt[0]
        zs = np.linspace(F.STRIP_LEG['z'][0], F.STRIP_LEG['z'][1], F.STRIP_N)
        starts = [(cen[0] + ax[0] / ax[2] * (z - cen[2]), 2.0, z) for z in zs]
        path, nrm = _line([leg], starts, (0, -1, 0), mats=('gear_metal',))
        acr = _across(path, nrm)
        o, i = _strip('slimelight_leg_' + L, leg, [leg], path, nrm, acr); out['objects'][o.name] = i
        # fuselage side under the cockpit (root)
        root = O['root']
        ys = np.linspace(F.STRIP_FUS['y'][0], F.STRIP_FUS['y'][1], F.STRIP_N)
        path, nrm = _line([root], [(side * 3.0, y, F.STRIP_FUS['z']) for y in ys], (-side, 0, 0))
        o, i = _strip('slimelight_fus_' + L, root, [root], path, nrm, _across(path, nrm)); out['objects'][o.name] = i
        # wing-root top, chordwise
        wi = O['wing_inner_' + L]
        ys = np.linspace(F.STRIP_ROOT['y'][0], F.STRIP_ROOT['y'][1], F.STRIP_N)
        path, nrm = _line([wi], [(side * F.STRIP_ROOT['x'], y, 2.0) for y in ys], (0, 0, -1))
        o, i = _strip('slimelight_root_' + L, wi, [wi], path, nrm, _across(path, nrm)); out['objects'][o.name] = i
        # fin side near the LE, above the serial
        ft = O['fus_tail']
        Bf, _ = _bvh_mats([ft])
        starts = []
        for z in np.linspace(F.STRIP_FIN['z'][0], F.STRIP_FIN['z'][1], F.STRIP_N):
            le = None
            for j in range(300):
                y = -4.9 - 0.004 * j
                h = Bf.ray_cast(V((side * 1.0, y, z)), V((-side, 0, 0)), 2.0)
                if h[0] is not None and abs(h[0].x) < 0.1:
                    le = y; break
            if le is None:
                raise SystemExit('[fi44 art] fin strip: no fin LE at z %.2f' % z)
            starts.append((side * 1.0, le - F.STRIP_FIN['behind_le'], z))
        path, nrm = _line([ft], starts, (-side, 0, 0))
        o, i = _strip('slimelight_fin_' + L, ft, [ft], path, nrm, _across(path, nrm)); out['objects'][o.name] = i
    fr = O['fus_rear']
    ys = np.linspace(F.STRIP_SPINE['y'][0], F.STRIP_SPINE['y'][1], F.STRIP_N)
    path, nrm = _line([fr], [(0.0, y, 2.0) for y in ys], (0, 0, -1))
    o, i = _strip('slimelight_spine', fr, [fr], path, nrm, _across(path, nrm)); out['objects'][o.name] = i
    out['strips'] = sorted(n for n in out['objects'] if n.startswith('slimelight_'))
    return out


# ------------------------------------------------------------------------------------------------- internals inside the skin
def internals_inside():
    """R1b game test: a green speck on the spine near the fin = the Me 262 r8h int_fus_rear spine stringer (and int_fus_tail frame corners)
    standing up to 28 mm OUTSIDE the skin: the spine top dips between y -3.5 and -4.3 and the fin-root fillet narrows, so straight members
    between inside vertices still cut the skin.
    1) vertices within 30 mm of the fuselage skin and less than 3 mm inside (normal oriented away from the fuselage axis: the skin is
       two-sided) move to INT_SKIN_CLEAR inside;
    2) a face is EXPOSED when a point on it (centre or halfway to a corner) sees open sky along any of 26 directions past every other
       visible mesh of the aircraft (int_* excluded). Exposed faces are deleted: a cut stringer end inside the airframe is invisible, a
       stringer through the spine is the speck. FI-44 copy only; the Me 262 file is not touched."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    S_, _ = _bvh_mats([O[n] for n in ('fus_rear', 'fus_tail', 'root', 'fus_nose')])
    vs, fs = [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('int_') or o.hide_render:
            continue
        b = len(vs); M = o.matrix_world
        vs += [M @ v.co for v in o.data.vertices]; fs += [list(p.vertices) for p in o.data.polygons]
        fs[len(fs) - len(o.data.polygons):] = [[b + k for k in f] for f in fs[len(fs) - len(o.data.polygons):]]
    ALL = BVHTree.FromPolygons(vs, fs)
    dirs = [V((a, b, c)).normalized() for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
    rep = {}
    for n in ('int_fus_rear', 'int_fus_tail'):
        o = O[n]; me = o.data; Mw = o.matrix_world; Mi = Mw.inverted()
        moved = 0; worst0 = -1.0
        for v in me.vertices:
            w = Mw @ v.co
            q, nn, _, d = S_.find_nearest(w)
            if q is None or d > 0.03:
                continue
            if nn.dot(V((q.x, 0.0, q.z - 0.15))) < 0:
                nn = -nn
            sd = (w - q).dot(nn); worst0 = max(worst0, sd)
            if sd > -0.003:
                v.co = Mi @ (w - nn * (sd + F.INT_SKIN_CLEAR)); moved += 1
        me.update()
        W = [Mw @ v.co for v in me.vertices]
        exposed = []
        for p_ in me.polygons:
            pts = [W[k] for k in p_.vertices]
            c = sum(pts, V((0, 0, 0))) / len(pts)
            hit_sky = False
            for q_ in [c] + [c.lerp(x, 0.5) for x in pts]:
                for dv in dirs:
                    if ALL.ray_cast(q_ + dv * 1e-4, dv, 20.0)[0] is None:
                        hit_sky = True; break
                if hit_sky:
                    break
            if hit_sky:
                exposed.append(p_.index)
        if exposed:
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            ex = set(exposed)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in ex], context='FACES')
            bm.to_mesh(me); bm.free(); me.update()
        rep[n] = dict(vertices_moved=moved, worst_outside_mm_before=round(worst0 * 1000, 1), exposed_faces_deleted=len(exposed),
                      faces_left=len(me.polygons))
    return rep
