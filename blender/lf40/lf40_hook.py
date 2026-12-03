"""LF-40 R8 arrestor hook (user test of r7b: 3 of 3 landings missed; docs/lf40_design.md R8). The stock TailHook stays; only our geometry changes:
the arm is L.HOOK['length'] long, hinged in fus_rear, 70 deg down, so its tip passes below the wire colliders at every touchdown pitch from 0 deg up
(tools/flightmodel/lf40_hook.py). The A6M2 belly slot is lengthened forward on the BUILT fus_rear / fus_tail objects, after the livery pack and the weld:
faces are cut exactly on the slot edges with their UVs interpolated, so no livery island moves."""
import math
import bmesh
import bpy
from mathutils import Vector as V, Quaternion
import a6m2_spec as S
import a6m2_parts as AP
import lf40_spec as L
from b25h_geom import MeshBuf, cylinder
from b25h_parts import Part

K = S.K


def build_hook_lf40():
    H = L.HOOK
    piv, Ln = V(H['pivot']), H['length']
    dd = Quaternion(V((1, 0, 0)), math.radians(-H['stow'])) @ V((0, -1, 0))
    tip = piv + dd * Ln
    mb = MeshBuf()
    for s_ in (1, -1):
        cylinder(mb, piv + V((s_ * 0.042, 0, 0)), tip + V((s_ * 0.008, 0, 0.004)), 0.015, 0.011, N=8, mat='hook')
    for t, r in ((0.30, 0.009), (0.60, 0.008)):              # two spreaders between the legs
        c = piv + dd * (Ln * t)
        w = 0.042 + (0.008 - 0.042) * t
        cylinder(mb, c - V((w, 0, 0)), c + V((w, 0, 0)), r, N=8, mat='hook')
    cylinder(mb, piv - V((0.06, 0, 0)), piv + V((0.06, 0, 0)), 0.016, N=8, mat='hook')
    cylinder(mb, tip, tip + dd * 0.05 + V((0, 0, -0.035)), 0.018, 0.013, N=8, mat='hookyellow')      # hook_finish makes it bare steel
    AP.attach('tailhook', piv + V((0.06, 0, 0)), ['fus_rear', 'fus_tail'])
    return [Part('tailhook', 'fus_rear', piv, mb, info=dict(kind='tailhook', length=Ln, stowed_up_deg=H['stow'], deployed_deg=H['dep'])),
            Part('hp_tailhook', 'fus_rear', piv, None, info=dict(kind='hardpoint'))]


def zbelly(x, y):
    zt, zb, hw, zw, nt, nb = AP.body_params(y)
    return zw - (zw - zb) * (1 - min(abs(x) / hw, 0.999) ** nb) ** (1.0 / nb)


def extend_slot(objs):
    """cut the belly open from L.HOOK['slot_y0'] back to the A6M2 slot, line it, join it to the old slot. Returns the face counts."""
    y_new, roof = L.HOOK['slot_y0'], L.HOOK['roof']
    y_old, _, hw, roof_old = (v * K for v in S.HOOK_SLOT)
    joint = S.TAIL_FWD_Y * K
    out = {}
    for name, ya, yb in (('fus_rear', y_new, joint), ('fus_tail', joint, y_old)):
        ob = objs[name]
        me = ob.data
        for m in ('well', 'interior'):
            if m not in [x.name for x in me.materials]:
                me.materials.append(bpy.data.materials[m])
        mats = [m.name for m in me.materials]
        Mw, Mi = ob.matrix_world.copy(), ob.matrix_world.inverted()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(Mw)
        n0 = len(bm.faces)
        lo, hi = yb - (0.0005 if name == 'fus_tail' else 0.02), ya + (0.02 if name == 'fus_tail' else 0.0)

        def near(f):
            xs, ys, zs = zip(*(v.co for v in f.verts))
            return min(xs) < hw - 1e-5 and max(xs) > -hw + 1e-5 and min(ys) < hi - 1e-5 and max(ys) > lo + 1e-5 and min(zs) < roof + 0.03
        # y first, so nothing outside the slot's length is split in x
        for co, no in ((V((0, hi, 0)), V((0, 1, 0))), (V((0, lo, 0)), V((0, 1, 0))), (V((hw, 0, 0)), V((1, 0, 0))), (V((-hw, 0, 0)), V((1, 0, 0)))):
            fs = [f for f in bm.faces if near(f)]
            geom = list({e for f in fs for e in (*f.verts, *f.edges)}) + fs
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no)
        kill = []
        for f in bm.faces:
            c = f.calc_center_median()
            if abs(c.x) < hw - 1e-4 and lo - 1e-4 < c.y < hi + 1e-4 and c.z < roof + 0.06 and not (c.y < y_old and abs(f.normal.z) > 0.9 and c.z > roof - 0.004):
                kill.append(f)
        cut = {}
        for f in kill:
            m = mats[f.material_index]
            cut[m] = cut.get(m, 0) + 1
        bmesh.ops.delete(bm, geom=kill, context='FACES')

        def quad(pts, mat, toward):
            n = (pts[1] - pts[0]).cross(pts[3] - pts[0])
            f = bm.faces.new([bm.verts.new(p) for p in (pts if n.dot(toward) > 0 else pts[::-1])])
            f.material_index = mats.index(mat)
            f.smooth = False
        n, bk = 8, 0.0012
        ys = [ya + (yb - ya) * k / n for k in range(n + 1)]
        for a, b in zip(ys, ys[1:]):
            for s in (1, -1):
                w = [V((s * hw, a, zbelly(hw, a))), V((s * hw, b, zbelly(hw, b))), V((s * hw, b, roof)), V((s * hw, a, roof))]
                quad(w, 'well', V((-s, 0, 0)))
                quad([p + V((s * bk, 0, 0.004 if i < 2 else bk)) for i, p in enumerate(w)], 'interior', V((s, 0, 0)))
            r = [V((-hw, a, roof)), V((hw, a, roof)), V((hw, b, roof)), V((-hw, b, roof))]
            quad(r, 'well', V((0, 0, -1)))
            quad([V((p.x + math.copysign(bk, p.x), p.y, p.z + bk)) for p in r], 'interior', V((0, 0, 1)))
        if name == 'fus_rear':                                # front end wall
            e = [V((x, ya, zbelly(x, ya))) for x in (-hw, 0.0, hw)]
            for a, b in zip(e, e[1:]):
                q = [a, b, V((b.x, ya, roof)), V((a.x, ya, roof))]
                quad(q, 'well', V((0, -1, 0)))
                quad([p + V((0, bk, 0.004 if i < 2 else bk)) for i, p in enumerate(q)], 'interior', V((0, 1, 0)))
        elif roof_old - roof > 0.001:                         # the step from the new roof up to the A6M2 slot's roof
            q = [V((-hw, yb, roof)), V((hw, yb, roof)), V((hw, yb, roof_old)), V((-hw, yb, roof_old))]
            quad(q, 'well', V((0, -1, 0)))
            quad([p + V((0, bk, 0)) for p in q], 'interior', V((0, 1, 0)))
        bm.transform(Mi)
        bm.to_mesh(me)
        bm.free()
        me.update()
        out[name] = dict(before=n0, after=len(me.polygons), cut=cut)
    # a fuselage frame stood through the A6M2 slot's side walls at its aft end (seen with the hook down): cut it back behind the walls
    ob = objs['fus_tail']
    me = ob.data
    si = [m.name for m in me.materials].index('structure')
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    x1, ye = hw + 0.0006, S.HOOK_SLOT[1] * K

    def inside_slot(f):
        xs, ys, zs = zip(*(v.co for v in f.verts))
        return f.material_index == si and min(xs) < x1 - 1e-5 and max(xs) > -x1 + 1e-5 and min(ys) < y_old and max(ys) > ye and min(zs) < roof_old
    for sgn in (1, -1):
        fs = [f for f in bm.faces if inside_slot(f)]
        bmesh.ops.bisect_plane(bm, geom=list({e for f in fs for e in (*f.verts, *f.edges)}) + fs, dist=1e-6, plane_co=V((sgn * x1, 0, 0)), plane_no=V((1, 0, 0)))
    kill = [f for f in bm.faces if inside_slot(f)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.transform(ob.matrix_world.inverted())
    bm.to_mesh(me)
    bm.free()
    me.update()
    out['frame_faces_out_of_the_slot'] = len(kill)
    return out
