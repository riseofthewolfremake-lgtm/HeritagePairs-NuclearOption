"""1.9.17 checks of the LF-40 airbrake add-on against the SHIPPED model (read only). The FD-32 1.9.12 check rows, on the LF-40.

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/check_airbrake_lf40.py -- <lf40_airbrake.json> <lf40_airbrake.fbx> <out check.json>

The panels are rebuilt in memory from the open model (lf40_airbrake.build_objects) and compared with the JSON and the FBX that were written;
every clearance is measured on the model's real objects (strips, hook stowed and lowered, avionics bay, tailplane, fin, wings) and on the
fuselage emblem's drawn extent (lf40_paint.mark_layers, the texture builder's own function). Exit code 1 when a row fails.
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'blender', 'v2', 'textures'))
sys.path.insert(0, os.path.join(ROOT, 'blender', 'fd32', 'textures'))
import lf40_airbrake as AB

argv = sys.argv[sys.argv.index('--') + 1:]
jpath, fbx, outp = [os.path.abspath(a) for a in argv[:3]]
rows = []


def R(name, ok, detail):
    rows.append(dict(name=name, ok=bool(ok), detail=str(detail)))
    print('[check]', 'PASS' if ok else 'FAIL', name, '|', detail)


O = bpy.data.objects
base_objects = {o.name for o in O}
objs, rep = AB.build_objects()
bpy.context.view_layer.update()
want = json.load(open(jpath))
site = AB.SITE
y0, y1, z0, z1 = site['y_hinge'], site['y_aft'], site['z_lo'], site['z_hi']
names = sorted(objs)


def world_tris(ob, mat_names=None, M=None):
    me = ob.data
    M = M or ob.matrix_world
    ok = None if mat_names is None else {i for i, m in enumerate(me.materials) if m is not None and m.name in mat_names}
    vs = [M @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if ok is None or p.material_index in ok]
    return vs, polys


def bvh(ob, mat_names=None, M=None):
    vs, polys = world_tris(ob, mat_names, M)
    return BVHTree.FromPolygons(vs, polys) if polys else None


def min_dist(points, tree, cap=5.0):
    d = cap
    for p in points:
        r = tree.find_nearest(p, d)
        if r[0] is not None:
            d = min(d, r[3])
    return d


def panel_points(ob, M=None, step=0.03):
    M = M or ob.matrix_world
    me = ob.data
    pts = [M @ v.co for v in me.vertices]
    for e in me.edges:
        a, b = M @ me.vertices[e.vertices[0]].co, M @ me.vertices[e.vertices[1]].co
        n = int((a - b).length / step)
        for k in range(1, n + 1):
            pts.append(a.lerp(b, k / (n + 1)))
    return pts


# ------------------------------------------------------------------ 1. the files are what this model gives
same = all(json.dumps(rep['sides'][s], sort_keys=True) == json.dumps(want['sides'][s], sort_keys=True) for s in 'LR') and rep['site'] == want['site']
R('lf40_airbrake.json == the panels rebuilt from the model now (site, frames, counts, numbers)', same, f"site {rep['site']}")
okobj = True; det = []
for s in 'LR':
    h, p, t = objs[f'airbrake_{s}_hinge'], objs[f'airbrake_{s}'], objs[f'airbrake_tray_{s}']
    pm = [m.name for m in p.data.materials]; tm = [m.name for m in t.data.materials]
    okobj &= h.type == 'EMPTY' and h.parent.name == 'fus_rear' and p.parent == h and t.parent.name == 'fus_rear'
    okobj &= pm[0] == 'paint' and set(pm) == {'paint', 'dielectric', 'structure', 'metal_dark'} and 'paint' not in tm and set(tm) == {'well', 'structure'}
    okobj &= [u.name for u in p.data.uv_layers] == ['livery', 'detail']
    det.append(f'{s}: panel {pm}, well {tm}')
R('six objects: per side a hinge empty under fus_rear, one panel mesh under the hinge (paint = slot 0, dielectric seam / rim / knuckles, structure, metal_dark; UV livery + detail), one fixed well under fus_rear (well floor + structure stringers, no paint)',
  okobj, '; '.join(det))
tris = {n: sum(len(p.vertices) - 2 for p in objs[n].data.polygons) for n in names if objs[n].type == 'MESH'}
R('triangles: each panel <= 700, each well <= 250 (the LF-40 skin is denser than the FD-32 one: the panel follows its faces)', all(v <= (700 if 'tray' not in k else 250) for k, v in tris.items()), tris)

# ------------------------------------------------------------------ 2. paint = the skin's texels
fus = O['fus_rear']
me = fus.data
pi = [m.name for m in me.materials].index('paint')
uvl = me.uv_layers['livery'].data
svs = [fus.matrix_world @ v.co for v in me.vertices]
spolys = [p for p in me.polygons if p.material_index == pi]
stree = BVHTree.FromPolygons(svs, [tuple(p.vertices) for p in spolys])
TEX = 2048


def skin_uv_at(pt):
    loc, nrm, idx, dist = stree.find_nearest(pt)
    p = spolys[idx]
    vs = [svs[i] for i in p.vertices]; us = [Vector(uvl[li].uv) for li in p.loop_indices]
    best = None
    for k in range(1, len(vs) - 1):
        a, b, c = vs[0], vs[k], vs[k + 1]
        v0, v1, v2 = b - a, c - a, loc - a
        d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01
        if abs(den) < 1e-18:
            continue
        w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
        err = max(0, -w0) + max(0, -w1) + max(0, -w2)
        if best is None or err < best[0]:
            best = (err, us[0] * w0 + us[k] * w1 + us[k + 1] * w2)
    return best[1], dist, nrm


n_p = 0; dmin, dmax, uverr = 9.0, 0.0, 0.0
for s in 'LR':
    p = objs[f'airbrake_{s}']
    pm = p.data; ppi = [m.name for m in pm.materials].index('paint'); puv = pm.uv_layers['livery'].data
    for poly in pm.polygons:
        if poly.material_index != ppi:
            continue
        for li in poly.loop_indices:
            w = p.matrix_world @ pm.vertices[pm.loops[li].vertex_index].co
            uv, d, _ = skin_uv_at(w)
            n_p += 1; dmin = min(dmin, d); dmax = max(dmax, d)
            uverr = max(uverr, (Vector(puv[li].uv) - uv).length)
R('paint texels: every panel paint corner has the atlas UV of the fus_rear skin point under it (within 0.25 texel of the 2048 atlas) and lies 3.0 - 4.4 mm above the skin',
  n_p > 0 and 0.0030 <= dmin and dmax <= 0.0044 and uverr * TEX < 0.25, f'{n_p} corners, {dmin * 1000:.2f}..{dmax * 1000:.2f} mm above the skin, worst UV error {uverr * TEX:.3f} texel')

poke = 0.0
for s in 'LR':
    p = objs[f'airbrake_{s}']; pm = p.data
    inner = {i for i, m in enumerate(pm.materials) if m.name == 'structure'}
    for poly in pm.polygons:
        if poly.material_index in inner:
            for vi in poly.vertices:
                w = p.matrix_world @ pm.vertices[vi].co
                loc, nrm, idx, dist = stree.find_nearest(w)
                poke = max(poke, (w - loc).dot(nrm))
R('shut panel: every vertex of the inner body (structure faces) is below the skin surface (nothing pokes through the shut panel)', poke <= 0.0, f'highest inner-body vertex {poke * 1000:.2f} mm relative to the skin surface')

# visible from outside: rays from 1 m outboard towards every paint corner of the shut panel meet the panel first (nothing of the model
# in front of it), and the paint faces face outboard
blockers = {}
for o in O:
    if o.type == 'MESH' and o.name in base_objects and o.name not in ('fus_rear',) and not o.hide_render:
        t = bvh(o)
        if t is not None:
            blockers[o.name] = t
vis_bad, vis_n, out_bad = [], 0, 0
for s, sx in (('L', -1.0), ('R', 1.0)):
    p = objs[f'airbrake_{s}']; pm = p.data; ppi = [m.name for m in pm.materials].index('paint')
    ptree = bvh(p)
    for poly in pm.polygons:
        if poly.material_index != ppi:
            continue
        nw = (p.matrix_world.to_3x3() @ poly.normal).normalized()
        if nw.x * sx < 0.5:
            out_bad += 1
        c = p.matrix_world @ poly.center
        org = c + Vector((sx, 0.0, 0.0)); dv = (c - org).normalized()
        hp = ptree.ray_cast(org, dv, 1.2)
        vis_n += 1
        for n, t in blockers.items():
            hb = t.ray_cast(org, dv, 1.2)
            if hb[0] is not None and (hp[0] is None or hb[3] < hp[3] - 1e-4):
                vis_bad.append(n); break
R('seen from outside: every paint face of the shut panels faces outboard, and a side-view ray to its centre meets the panel before any other object of the model',
  vis_n > 0 and not vis_bad and out_bad == 0, f'{vis_n} faces, {out_bad} not facing outboard, blocked by {sorted(set(vis_bad))[:6] or "nothing"}')

# ------------------------------------------------------------------ 3. shut: clear of everything round it
shut_pts = {s: panel_points(objs[f'airbrake_{s}']) + panel_points(objs[f'airbrake_tray_{s}']) for s in 'LR'}
allp = shut_pts['L'] + shut_pts['R']
ob_d = {}
for o in O:
    if o.type != 'MESH' or o.name in set(names) | {'fus_rear'} or o.name not in base_objects:
        continue
    t = bvh(o)
    if t is None:
        continue
    ob_d[o.name] = min_dist(allp, t, 0.6)
near = sorted((d, n) for n, d in ob_d.items() if d < 0.6)
need = {'slimelight_spine': 0.30, 'tailhook': 0.15, 'avionics_rear': 0.03, 'bolts_fus_rear_fwd': 0.03}
okc = all(ob_d.get(k, 9) >= v for k, v in need.items()) and all(d >= 0.03 for d, n in near)
R('shut panel + well: >= 0.30 m from the spine strip, >= 0.15 m from the hook, >= 30 mm from the avionics bay and every other object of the model',
  okc, ', '.join(f'{n} {d * 1000:.0f} mm' for d, n in near[:8]) or 'nothing within 0.6 m')
stab_le = max((O[n].matrix_world @ v.co).y for n in ('stab_L', 'stab_R') for v in O[n].data.vertices)
fus_tail_fwd = max((O['fus_tail'].matrix_world @ v.co).y for v in O['fus_tail'].data.vertices)
fus_rear_fwd = max((O['fus_rear'].matrix_world @ v.co).y for v in O['fus_rear'].data.vertices)
C = O['LF40_root'].matrix_world.translation
flare_z = -0.45 + C.z
R('outline: >= 50 mm ahead of the fus_rear | fus_tail break, >= 0.3 m from the flare ejectors (LF40Build: Unity y -0.45), on fus_rear only',
  y1 - fus_tail_fwd >= 0.05 and z0 - flare_z >= 0.3 and y0 < fus_rear_fwd - 0.5,
  f'outline y {y0} .. {y1}, z {z0} .. {z1}; fus_tail from y {fus_tail_fwd:.3f}, fus_rear from y {fus_rear_fwd:.3f}, flare ejector z {flare_z:.3f}, tailplane LE y {stab_le:.3f}')

# the fuselage emblem's drawn extent (both factions), measured with the texture builder's own mark function
ext = {}
try:
    sys.path.insert(0, os.path.join(ROOT, 'blender', 'a6m2', 'textures'))
    import lf40_paint as LP
    import lf40_liv as LV
    g = np.linspace(-0.6, 0.6, 481, dtype=np.float32)
    pu, pv = np.meshgrid(g, g)
    for kind in ('BDF', 'PALA'):
        cov = np.zeros(pu.shape, np.float32)
        for c, rgb in LP.mark_layers(kind, pu.ravel(), pv.ravel(), LV.EMBLEM_FUS['width'], 0.004):
            cov = np.maximum(cov, np.asarray(c, np.float32).reshape(pu.shape))
        m = cov > 0.02
        ext[kind] = (float(pu[m].min()), float(pu[m].max()), float(pv[m].min()), float(pv[m].max()))
    mark_aft = LV.EMBLEM_FUS['y'] - max(max(abs(e[0]), abs(e[1])) for e in ext.values())
    src = open(os.path.join(HERE, 'lf40_paint.py'), encoding='utf-8').read()
    have_site = "yb, wf = LV.EMBLEM_FUS['y'], LV.EMBLEM_FUS['width']" in src and "pu = np.where(P[m, 0] < 0, -(P[m, 1] - yb), (P[m, 1] - yb))" in src
    R('markings: the outline starts >= 40 mm aft of the fuselage emblem of both factions (drawn extent from lf40_paint.mark_layers at the builder\'s site lf40_liv.EMBLEM_FUS)',
      have_site and mark_aft - y0 >= 0.04, f'emblem aft end y {mark_aft:.3f} (BDF half length {max(abs(ext["BDF"][0]), abs(ext["BDF"][1])):.3f}, PALA {max(abs(ext["PALA"][0]), abs(ext["PALA"][1])):.3f}), outline from y {y0}; builder site lines found: {have_site}')
except Exception as e:  # noqa: BLE001
    R('markings: the outline starts >= 40 mm aft of the fuselage emblem of both factions', False, f'could not evaluate the mark: {e!r}')

tray_d = [stree.find_nearest(p)[3] for s in 'LR' for p in [objs[f'airbrake_tray_{s}'].matrix_world @ v.co for v in objs[f'airbrake_tray_{s}'].data.vertices]]
R('stacking: well floor / stringers 1.6 - 3.4 mm above the skin, panel face >= 0.8 mm above the stringers', min(tray_d) >= 0.0016 and max(tray_d) <= 0.0034 and dmin - max(tray_d) >= 0.0008,
  f'well {min(tray_d) * 1000:.2f}..{max(tray_d) * 1000:.2f} mm, panel face {dmin * 1000:.2f}..{dmax * 1000:.2f} mm above the skin')

# ------------------------------------------------------------------ 4. opening
gain = {s: rep['sides'][s]['free_edge_gain_abs_x_m'] for s in 'LR'}
fu = {s: rep['sides'][s]['free_edge_open_local_unity_xyz'] for s in 'LR'}
fl = {s: rep['sides'][s]['free_edge_open_local'] for s in 'LR'}
agree = all(abs(fu[s][1] - fl[s][2]) < 1e-4 and abs(fu[s][2] - fl[s][1]) < 1e-4 for s in 'LR')
R(f'opening sense: the stock rotation (+{AB.MAX_ANGLE:.0f} deg about the hinge local X, Unity left-handed) moves the free edge outward >= {AB.MIN_FREE_EDGE_OUT} m, left = right; the Unity-way and the Blender-way rotation give the same point',
  all(v >= AB.MIN_FREE_EDGE_OUT for v in gain.values()) and abs(gain['L'] - gain['R']) < 0.005 and agree, f"|x| gain L {gain['L']} R {gain['R']} m; open free edge (Blender) L {rep['sides']['L']['free_edge_open_blender']} R {rep['sides']['R']['free_edge_open_blender']}")
hl, hr = rep['sides']['L']['hinge_unity'], rep['sides']['R']['hinge_unity']
R('hinges: mirror images within 1 mm, hinge line vertical (Unity local X = +-Y)',
  abs(hl[0] + hr[0]) < 0.001 and abs(hl[1] - hr[1]) < 0.001 and abs(hl[2] - hr[2]) < 0.001 and abs(rep['sides']['L']['hinge_x_unity'][1]) == 1.0 and abs(rep['sides']['R']['hinge_x_unity'][1]) == 1.0,
  f'L {hl} R {hr}, X L {rep["sides"]["L"]["hinge_x_unity"]} R {rep["sides"]["R"]["hinge_x_unity"]}')

others = {n: t for n, t in blockers.items()}
con = json.load(open(os.path.join(ROOT, 'assets', 'model_lf40', 'lf40_contract.json')))
hk = O['tailhook']
piv = Vector((con['tailhook']['pivot'][0], con['tailhook']['pivot'][2], con['tailhook']['pivot'][1])) + C
for dname, ddeg in (('tailhook_down', con['tailhook']['deployed_deg']), ('tailhook_down_neg', -con['tailhook']['deployed_deg'])):
    Mh = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(ddeg), 4, 'X') @ Matrix.Translation(-piv) @ hk.matrix_world
    others[dname] = bvh(hk, None, Mh)
skin_tree = bvh(fus)
hits, worst_skin, min_other = [], 0.0, (9.0, '')
for deg in range(0, 56, 5):
    AB.pose(float(deg))
    for s in 'LR':
        p = objs[f'airbrake_{s}']
        pts = panel_points(p, step=0.02)
        vs, polys = world_tris(p)
        pt = BVHTree.FromPolygons(vs, polys)
        for n, t in others.items():
            if pt.overlap(t):
                hits.append(f'{deg} deg {p.name} x {n}')
            d = min_dist(pts, t, min_other[0])
            if d < min_other[0]:
                min_other = (d, f'{n} at {deg} deg')
        if deg == 55:
            M0 = AB._HINGES[f'airbrake_{s}_hinge'].inverted()
            for w in pts:
                loc, nrm, idx, dist = skin_tree.find_nearest(w)
                if (w - loc).dot(nrm) < -0.0005:
                    worst_skin = max(worst_skin, -(M0 @ w).y)
AB.pose(0.0)
R('opening sweep 0 - 55 deg in 5 deg steps: the panels touch no object of the model (strips, hook stowed and lowered, tailplane, fin, wings, canopy); fully open, only the panel root next to the hinge line is still inside the uncut skin (within 80 mm of the hinge line: the panel is 0.5 m long on a 0.38 m fuselage radius)',
  not hits and worst_skin <= 0.08 and min_other[0] >= 0.03, f'{len(hits)} contacts {hits[:4]}, nearest other object {min_other[0] * 1000:.0f} mm ({min_other[1]}), buried points up to {worst_skin * 1000:.1f} mm aft of the hinge line')
ob = [rep['sides'][s]['free_edge_open_blender'] for s in 'LR']
R('open panels: free edges 0.6 - 0.9 m from the centre line (tailplane tip 2.3 m) and >= 0.25 m ahead of the tailplane leading edge',
  all(0.6 <= abs(q[0]) <= 0.9 and q[1] - stab_le >= 0.25 for q in ob), f'{ob}, tailplane LE y {stab_le:.3f}')

# ------------------------------------------------------------------ 5. the FBX is the same geometry
for o in list(O):
    if o.name in names:
        o.name = 'mem_' + o.name
before = set(O.keys())
bpy.ops.import_scene.fbx(filepath=fbx)
imp = [o for o in O if o.name not in before]
got = {o.name.split('.')[0]: o for o in imp}
ferr = []
Cc = Vector(C)
for n in names:
    a = O.get('mem_' + n); b = got.get(n)
    if b is None:
        ferr.append('missing ' + n); continue
    if a.type != 'MESH':
        continue
    if len(a.data.polygons) != len(b.data.polygons):
        ferr.append(f'{n}: {len(a.data.polygons)} polygons in memory, {len(b.data.polygons)} in the FBX'); continue
    A = sorted((round((a.matrix_world @ v.co - Cc).x, 4), round((a.matrix_world @ v.co - Cc).y, 4), round((a.matrix_world @ v.co - Cc).z, 4)) for v in a.data.vertices)
    Bq = [b.matrix_world @ v.co for v in b.data.vertices]
    cands = []
    for f in (lambda q: (q.x, q.y, q.z), lambda q: (-q.x, q.z, q.y), lambda q: (-q.x, -q.z, q.y), lambda q: (q.x, -q.z, q.y), lambda q: (-q.x, -q.y, q.z)):
        Bs = sorted(tuple(round(c, 4) for c in f(q)) for q in Bq)
        if len(set(Bs)) != len(set(A)):
            cands.append(9.0); continue
        cands.append(max(max(abs(x - y) for x, y in zip(p, q)) for p, q in zip(sorted(set(A)), sorted(set(Bs)))))
    if min(cands) > 0.0005:
        ferr.append(f'{n}: FBX vertices differ from the model by {min(cands):.4f} m (best axis map)')
    am = [m.name for m in a.data.materials]; bm = [m.name.split('.')[0] for m in b.data.materials]
    if am != bm:
        ferr.append(f'{n}: materials {am} / FBX {bm}')
    if n.startswith('airbrake_') and 'tray' not in n:
        ua = sorted((round(d.uv[0], 5), round(d.uv[1], 5)) for d in a.data.uv_layers['livery'].data)
        ub = sorted((round(d.uv[0], 5), round(d.uv[1], 5)) for d in b.data.uv_layers[0].data)
        if len(ua) != len(ub) or max(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p, q in zip(ua, ub)) > 2e-5:
            ferr.append(n + ': livery UVs differ in the FBX')
R('lf40_airbrake.fbx re-imported: the six objects, same polygon counts, vertices (0.5 mm), material order and livery UVs as built', not ferr and len(got) >= 6, ferr or f'{sorted(got)}')

allok = all(r['ok'] for r in rows)
json.dump(dict(ok=allok, rows=rows, site=site, nearest_objects_shut_mm={n: round(d * 1000, 1) for d, n in near[:12]}, mark_extent=ext), open(outp, 'w'), indent=1)
print('[check]', 'ALL PASS' if allok else 'FAILED', f"({sum(r['ok'] for r in rows)}/{len(rows)})")
if not allok:
    sys.exit(1)
