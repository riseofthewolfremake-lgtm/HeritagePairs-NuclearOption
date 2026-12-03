"""LF-40 R8 model rows (user test of r7b): the hook in its lengthened slot, the MDC cords run into the bows, the exterior sheets have both faces.
Called by check_lf40_model.py; alone (failure path on the r7b model):

  blender --background r7b.blend --python blender/lf40/check_r8_lf40.py -- --alone --out r8_rows.json
"""
import bpy, sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.abspath(os.path.join(HERE, '..', 'a6m2')), os.path.abspath(os.path.join(HERE, '..', 'v2'))):
    if p not in sys.path:
        sys.path.insert(0, p)
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree


def tris(o, mats=None, group=None, xf=None, loose=False):
    """world triangles of an object: (verts, [(i, j, k)])."""
    me, Mw = o.data, (xf or Matrix()) @ o.matrix_world
    gi = None
    if group is not None:
        g = o.vertex_groups.get(group)
        if g is None:
            return [], []
        gi = {v.index for v in me.vertices if any(x.group == g.index for x in v.groups)}
    vs = [Mw @ v.co for v in me.vertices]
    out = []
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        if mats is not None and me.materials[t.material_index].name not in mats:
            continue
        if gi is not None and not (any if loose else all)(i in gi for i in t.vertices):
            continue
        out.append(tuple(t.vertices))
    return vs, out


def soup(objs, skip=()):
    vs, ts, who = [], [], []
    for o in objs:
        v, t = tris(o, [m.name for m in o.data.materials if m and m.name not in skip])
        b = len(vs)
        vs += v
        ts += [tuple(i + b for i in x) for x in t]
    return vs, ts, BVHTree.FromPolygons(vs, ts)


def hook_rows(R, C):
    import lf40_spec as L
    import a6m2_spec as S
    import a6m2_parts as AP
    import lf40_hook as LH
    O = bpy.data.objects
    h = C['tailhook']
    hk, fus = O['tailhook'], [O['fus_rear'], O['fus_tail']]
    piv = hk.matrix_world.translation.copy()
    y0, y1 = h.get('slot_y0'), S.HOOK_SLOT[1] * S.K
    pv, pt = tris(hk)
    low = min((p.z - LH.zbelly(p.x, p.y), p) for p in pv)
    R('R8 hook stowed flush: no vertex of the hook below the belly line of the fuselage (2 mm), from the hinge to the point; FAILURE PATH: the r7b hook stands proud',
      low[0] > -0.002, f'lowest {low[0] * 1000:+.1f} mm at y {low[1].y:.2f}')
    _, _, T = soup(fus)
    hits = []
    for k in range(0, 15):
        a = math.radians((h['stowed_up_deg'] - h['deployed_deg']) * k / 14)
        Rm = Matrix.Translation(piv) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-piv)
        v_, t_ = tris(hk, xf=Rm)
        t_ = [t for t in t_ if min((v_[i] - piv).length for i in t) > 0.075]      # the axle and its root end sit in the slot walls by design
        n_ = len(BVHTree.FromPolygons(v_, t_).overlap(T))
        if n_:
            hits.append((k, n_))
    R('R8 hook sweep: the arm from stowed to fully down (15 steps) never touches the slot, the skin or the structure of fus_rear / fus_tail', not hits, hits)
    tw = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('gear_tail')]
    _, _, TW = soup(tw)
    d = min((TW.find_nearest(p)[3] for p in pv), default=9)
    R('R8 hook clear of the tail wheel and its leg (gear down, hook stowed: > 30 mm; the arm only moves away from it)', d > 0.03, f'{d * 1000:.0f} mm')
    if y0 is None:
        R('R8 slot: lengthened forward of the A6M2 slot in fus_rear + fus_tail', False, 'no slot_y0 in the contract')
    else:
        y0b = y0 + C['cg_blender'][1]
        vs, ts, TF = soup([o for o in fus])
        bad, n, worst = [], 0, 0
        for i in range(9):
            x = -0.0585 + 0.117 * i / 8
            y = y0b - 0.004
            while y > y1 + 0.004:
                for dx, dy in ((0, 0), (0.35, 0), (-0.35, 0), (0, 0.45), (0, -0.45)):
                    d_ = V((dx, dy, 1)).normalized()
                    o_ = V((x, y, LH.zbelly(x, y) + 0.004))
                    loc, nrm, idx, dist = TF.ray_cast(o_, d_, 1.2)
                    n += 1
                    if loc is None or nrm.dot(d_) > 0:
                        bad.append((round(x, 3), round(y, 3), dx, dy, None if loc is None else round(dist, 3)))
                y -= 0.020
        R('R8 slot closed: looking up into it from below (%d rays, 5 directions) every ray meets a wall / roof face turned to the eye' % n, not bad, (len(bad), bad[:6]))
        # from inside the fuselage: the channel has backs
        bad2, n2 = [], 0
        for k in range(40):
            y = y0b + 0.01 - (y0b - y1) * k / 39
            for x0 in (-0.16, 0.0, 0.16):
                o_ = V((x0, y, -0.06))
                for tx in (-0.04, 0.0, 0.04):
                    d_ = (V((tx, y, L.HOOK['roof'] if y > S.HOOK_SLOT[0] * S.K else S.HOOK_SLOT[3] * S.K)) - o_)
                    if d_.length < 0.02 or (k == 0):
                        continue
                    d_.normalize()
                    loc, nrm, idx, dist = TF.ray_cast(o_, d_, 0.5)
                    n2 += 1
                    if loc is not None and nrm.dot(d_) > 0 and loc.z < -0.07 and abs(loc.x) < 0.07:
                        bad2.append((round(x0, 2), round(y, 2), [round(c, 3) for c in loc]))
        R('R8 slot backs: from inside the fuselage (open breaks, %d rays) no slot face is seen from behind' % n2, not bad2, (len(bad2), bad2[:5]))


def canopy_rows(R):
    O = bpy.data.objects
    res = {}
    for nm, fr, af in (('canopy_hood', 'bow_hood_front', 'bow_hood_aft'), ('ckcanopy_hood', 'bow_hood_front', 'bow_hood_aft')):
        o = O[nm]
        vs, ts = tris(o, group='mdc')
        comp = {}
        par = {}
        def find(a):
            while par[a] != a:
                a = par[a]
            return a
        for t in ts:
            for i in t:
                par.setdefault(i, i)
            for i in t[1:]:
                a, b = find(t[0]), find(i)
                if a != b:
                    par[a] = b
        for i in par:
            comp.setdefault(find(i), []).append(vs[i])
        bows = {}
        for b in (fr, af):
            bv, bt = tris(o, group=b)
            bows[b] = (BVHTree.FromPolygons(bv, bt), min(p.y for p in (bv[i] for t in bt for i in t)), max(p.y for p in (bv[i] for t in bt for i in t)))
        gv, gt = tris(o, mats=('glass', 'canopy_glass'))
        G = BVHTree.FromPolygons(gv, gt) if gt else None
        ends, gap = [], 9
        for pts in comp.values():
            for b, sgn in ((fr, 1), (af, -1)):
                ye = max(sgn * p.y for p in pts) * sgn
                c = [p for p in pts if abs(p.y - ye) < 0.004]
                c = sum(c, V()) / len(c)
                T, lo, hi = bows[b]
                loc, nrm, _, dist = T.find_nearest(c)
                ends.append((b, round((1 if (c - loc).dot(nrm) < 0 else -1) * dist * 1000, 2)))      # + = inside the bow
        res[nm] = dict(cords=len(comp), ends=ends)
        R(f'R8 MDC cords, {nm}: three cords, both ends of each INSIDE the hood front / aft bow (they meet the frame); FAILURE PATH: r7b ends in mid air',
          len(comp) == 3 and all(e[1] > 0.2 for e in ends), ends)
        if G is not None:
            gap = min(G.find_nearest(p)[3] for pts in comp.values() for p in pts)
        R(f'R8 MDC cords, {nm}: clear of the glass they lie under (>= 0.5 mm)', G is not None and gap >= 0.0005, f'{gap * 1000:.2f} mm, glass triangles {len(gt)}')
    for nm, grp in (('canopy_rear', 'rear_end_cap'), ('canopy_windscreen', 'ws_fairing'), ('canopy_windscreen', 'armour_tunnel')):
        o = O[nm]
        # loose: the weld gives a sheet's edge vertices to the pane they touch (they lose the group); glass is not a sheet
        vs, ts = tris(o, [m.name for m in o.data.materials if 'glass' not in m.name], group=grp, loose=True)
        T = BVHTree.FromPolygons(vs, ts) if ts else None
        bad = n = 0
        for t in ts:
            a, b, c = (vs[i] for i in t)
            nn = (b - a).cross(c - a)
            if nn.length < 2e-6 or nn.length / max((b - a).length, (c - b).length, (a - c).length) < 0.0022:      # slivers and the 1.4 mm rims
                continue
            nn.normalize()
            cen = (a + b + c) / 3
            for s in (1, -1):
                loc, nrm, _, _ = T.ray_cast(cen + nn * s * 0.004, -nn * s, 0.0039 + 0.004)
                n += 1
                if loc is None or nrm.dot(-nn * s) > 0:
                    bad += 1
        R(f'R8 {nm} / {grp}: seen from either side the first face met is turned to the eye (both faces drawn); FAILURE PATH: r7b has one face', n > 0 and bad == 0, f'{bad} of {n}')
    return res


def run(ctx):
    R = ctx['R']
    hook_rows(R, ctx['C'])
    return canopy_rows(R)


if __name__ == '__main__' and '--alone' in sys.argv:
    argv = sys.argv[sys.argv.index('--') + 1:]
    import a6m2_spec as S
    import lf40_spec as L
    L.apply(S)
    rows = []

    def R(n, ok, d=''):
        rows.append(dict(name=n, ok=bool(ok), detail=str(d)[:600]))
        print('[r8]', 'PASS' if ok else 'FAIL', n, '|', str(d)[:400])
    cj = os.path.join(os.path.dirname(bpy.data.filepath), argv[argv.index('--contract') + 1] if '--contract' in argv else 'lf40_contract.json')
    run(dict(R=R, C=json.load(open(cj))))
    print('[r8]', sum(r['ok'] for r in rows), '/', len(rows))
    if '--out' in argv:
        json.dump(dict(ok=all(r['ok'] for r in rows), rows=rows), open(argv[argv.index('--out') + 1], 'w'), indent=1)
