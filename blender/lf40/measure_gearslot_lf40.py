"""LF-40 R3 measurement (offline, read only): the main leg against the leg slot / well of a model, 24-step retraction sweep.

  blender --background <a6m2.blend | lf40.blend> --python blender/lf40/measure_gearslot_lf40.py -- --out <json>

Per material of the main leg (oleo metal_dark, bands alu, slider chrome, fork / link gear) the smallest gap to the skin (paint / structure /
interior of fus_center + wing_inner, outside the 0.25 m hinge region, the A6M2 check's rule) over 0..retract in 5 deg steps, and the
triangle pairs of the leg family (strut + its children) that cut the paint skin at each of 25 steps (0..retract / 24). Run on the shipped
A6M2 r8o it is the R3 finding (design 3.5: the oleo / bands / link have ~0.5 mm in the slot, and the A6M2 torque link cuts the slot's front
edge at 77.6 / 81.2 deg, which the A6M2 10-deg check never sampled); run on the LF-40 it shows the R3 leg clear. The blend is never saved.
"""
import bpy, sys, os, json, math
from mathutils import Vector as V, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
O = bpy.data.objects


def wt(o, mats=None, M=None):
    me = o.data; me.calc_loop_triangles(); Mw = o.matrix_world
    vs = [Mw @ v.co for v in me.vertices]
    if M is not None:
        vs = [M @ v for v in vs]
    ts = [(tuple(t.vertices), me.materials[t.material_index].name if me.materials else '') for t in me.loop_triangles]
    if mats:
        ts = [t for t in ts if t[1] in mats]
    return vs, ts


res = {}
for side in ('R', 'L'):
    SV, ST = [], []
    for n in ('fus_center', f'wing_inner_{side}'):
        vs, ts = wt(O[n], {'paint', 'structure', 'interior'}); b = len(SV); SV += vs; ST += [tuple(i + b for i in t) for t, _ in ts]
    sk_all = BVHTree.FromPolygons(SV, ST)
    PV, PT = [], []
    for n in ('fus_center', 'fus_engine', 'wing_inner_L', 'wing_inner_R', 'fus_rear'):
        vs, ts = wt(O[n], {'paint'}); b = len(PV); PV += vs; PT += [tuple(i + b for i in t) for t, _ in ts]
    sk = BVHTree.FromPolygons(PV, PT)
    st = O[f'gear_main_{side}_strut']
    inf = json.loads(st['b25_info']); piv = V(inf['pivot']); ax = V(inf['retract_axis_world'])
    gaps = {}
    vs0, ts0 = wt(st)
    vmat = {}
    for t, m in ts0:
        for i in t:
            vmat[i] = m
    for deg in list(range(0, int(inf['retract_deg']) + 1, 5)) + [inf['retract_deg']]:
        q = Quaternion(ax, math.radians(deg))
        for i, m in vmat.items():
            if m not in ('metal_dark', 'alu', 'chrome', 'gear'):
                continue
            v = piv + q @ (vs0[i] - piv)
            if (V((v.x, v.y, 0)) - V((piv.x, piv.y, 0))).length < 0.25:
                continue
            d = sk_all.find_nearest(v)[3]
            if d is not None and (m not in gaps or d < gaps[m]['gap_m']):
                gaps[m] = dict(gap_m=round(d, 4), deg=round(deg, 1), at=[round(x, 3) for x in v])
    fam = [st] + [c for c in st.children_recursive if c.type == 'MESH']
    steps = {}
    for k in range(25):
        a = inf['retract_deg'] * k / 24
        M = Matrix.Translation(piv) @ Quaternion(ax, math.radians(a)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
        n = 0
        for o in fam:
            vs, ts = wt(o, None, M)
            t = BVHTree.FromPolygons(vs, [x for x, _ in ts])
            n += sum(1 for i, j in t.overlap(sk) if (V((PV[PT[j][0]].x, PV[PT[j][0]].y, 0)) - V((piv.x, piv.y, 0))).length > 0.25)
        if n:
            steps[f'{a:.1f}'] = n
    res[side] = dict(min_gap_by_material=gaps, skin_cut_pairs_by_step=steps)
    print('[gearslot]', side, gaps, steps)
res['blend'] = os.path.basename(bpy.data.filepath)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, 'w'), indent=1)
print('[gearslot] ->', OUT)
