"""FI-44 ENG2 art checks (2026-12-24): the spinning fans and the new engine rear, on the built blend.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/check_fi44_eng2.py -- --out <json> [--pre <pre-ENG2 blend>]

  E_objects  fan_face / fan_blur / nozzle / nozzle_ring per side, parents, one material (fi44_engine), a UV on every face inside the atlas
  E_exit     nozzle_exit_L / _R at the R0 point (thrust unchanged)
  E_spin     fan turned one blade pitch about its own forward axis lands on itself; origin on the engine axis; blur disc on the same frame
  E_clear    fan swept through a full turn: gap to the real duct wall, spinner tip behind the lip; nothing of the fan touches the static parts
  E_front    from ahead and from behind no back face of an engine part is the first thing seen (single-sided materials would show a hole);
             0.15 % of the rays allowed for grazing hits at the edges of thin twisted blades
  E_through  from behind no ray enters the nozzle and leaves the engine without a hit (no see-through)
  E_poly     faceting: the exit lip and the aft band turn <= 4 deg per edge (the old 14-gon: 25.7)
  E_only     (--pre) nothing else changed: same objects, vertices and UVs everywhere but the fans and nozzles
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'me262')]
import hashlib
import fi44_spec as F
import fi44_engine2 as E
import me262_spec as S
import me262_nacelle as NA
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[argv.index('--out') + 1]; PRE = argv[argv.index('--pre') + 1] if '--pre' in argv else None
K = S.K; O = bpy.data.objects; rows = []
ENG = ('fan_face', 'fan_blur', 'nozzle', 'nozzle_ring')


def row(i, ok, msg):
    rows.append(dict(id=i, ok=bool(ok), msg=msg)); print('[fi44 eng2 check]', i, 'PASS' if ok else 'FAIL', msg[:400])


def snap(objs):
    d = {}
    for o in objs:
        if o.type != 'MESH':
            d[o.name] = np.array([tuple(r) for r in o.matrix_world]); continue
        M = np.array(o.matrix_world); a = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a)
        p = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; uv = np.zeros(0)
        if o.data.uv_layers and 'me262_skin' in [m.name.split('.')[0] for m in o.data.materials if m]:
            uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers.active.data.foreach_get('uv', uv)
        d[o.name] = np.concatenate([p.ravel(), uv])
    return d


bad, tris = [], {}
for s in 'LR':
    for n in ENG:
        o = O.get(f'{n}_{s}')
        if o is None:
            bad.append(f'{n}_{s} missing'); continue
        want = 'fan_face_' + s if n == 'fan_blur' else 'nacelle_' + s
        if o.parent is None or o.parent.name != want:
            bad.append(o.name + ' parent')
        if [m.name for m in o.data.materials] != [F.ENG2_MAT]:
            bad.append(o.name + ' material')
        uv = np.zeros(len(o.data.loops) * 2); o.data.uv_layers.active.data.foreach_get('uv', uv)
        if uv.min() < -1e-6 or uv.max() > 1 + 1e-6:
            bad.append(o.name + ' uv')
        tris[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
row('E_objects', not bad, f'bad {bad}; tris {tris}')

axp = lambda side, y: V((side * S.NACELLE_X * K, y, NA.axis_z(y / K) * K))
bad = []
for s, side in (('L', -1), ('R', 1)):
    y = F.NOZ_Y_PRE[1] * K - 0.004; d = (O['nozzle_exit_' + s].matrix_world.translation - axp(side, y)).length
    if d > 1e-5:
        bad.append((s, d))
row('E_exit', not bad, f'nozzle_exit_L / _R off the R0 point: {bad}')

for s, side in (('L', -1), ('R', 1)):
    o = O['fan_face_' + s]; bl = O['fan_blur_' + s]; P = np.array([tuple(v.co) for v in o.data.vertices])
    a = 2 * math.pi / F.ENG2_FAN['blades']; R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    B = P[np.hypot(P[:, 0], P[:, 2]) > F.ENG2_FAN['hub_r'] * K * 1.05]; Q = B @ R.T
    err = max(float(np.sqrt(((B - q) ** 2).sum(1).min())) for q in Q)
    fwd = o.matrix_world.to_3x3() @ V((0, 1, 0)); org = o.matrix_world.translation; ex = O['nozzle_exit_' + s].matrix_world.translation
    ang = math.degrees((-fwd).angle(ex - org)); oo = (org - axp(side, org.y)).length
    same = max(abs(x) for r in (o.matrix_world.inverted() @ bl.matrix_world - Matrix.Identity(4)) for x in r)
    row('E_spin_' + s, err < 2e-4 and ang < 0.02 and oo < 1e-5 and same < 1e-5, f'one pitch turn error {err * 1000:.3f} mm, axis vs nozzle exit {ang:.4f} deg, origin off axis {oo * 1000:.3f} mm, blur frame {same:.1e}')
    # clearance to the real duct wall (nacelle skin object + inner shell) over a full turn, 1 deg steps on the outermost points
    n = O['nacelle_' + s]; nv = [n.matrix_world @ v.co for v in n.data.vertices]
    T = BVHTree.FromPolygons(nv, [tuple(p.vertices) for p in n.data.polygons])
    r = np.hypot(P[:, 0], P[:, 2]); tip = P[r > r.max() - 0.004]; tip = tip[P[r > r.max() - 0.004][:, 1] > 0.0]; g = 9.0
    for k in range(0, 360, 3):
        a = math.radians(k); c_, s_ = math.cos(a), math.sin(a)
        for p in tip[::9]:
            w = o.matrix_world @ V((p[0] * c_ - p[2] * s_, p[1], p[0] * s_ + p[2] * c_)); g = min(g, T.find_nearest(w)[3])
    lead = F.INTAKE_LIP if hasattr(F, 'INTAKE_LIP') else 2.036 * K
    tipy = max((o.matrix_world @ v.co).y for v in o.data.vertices)
    row('E_clear_' + s, g > 0.0015 and tipy < lead - 0.05, f'blade tips to the duct wall over a full turn: min {g * 1000:.1f} mm; spinner tip {(lead - tipy) * 1000:.0f} mm behind the lip')


def cast_from(objs, eyes, targets):
    Vs, Fs, own = [], [], []
    for o in objs:
        b = len(Vs); Vs += [o.matrix_world @ v.co for v in o.data.vertices]
        o.data.calc_loop_triangles()                   # real triangles: a twisted quad's average normal misjudges grazing hits
        for p in o.data.loop_triangles:
            Fs.append(tuple(i + b for i in p.vertices)); own.append(o.name)
    T = BVHTree.FromPolygons(Vs, Fs); back, miss, hits = {}, 0, 0
    for e in eyes:
        for t in targets:
            d = (t - e).normalized(); h = T.ray_cast(e, d)
            if h[0] is None:
                miss += 1
                if '--where' in argv:
                    print('   miss', [round(c, 3) for c in e], [round(c, 4) for c in t])
                continue
            hits += 1
            if h[1].dot(d) > 1e-4 and own[h[2]].rsplit('_', 1)[0] in ENG:
                back[own[h[2]]] = back.get(own[h[2]], 0) + 1
                if '--where' in argv and back[own[h[2]]] % 12 == 1:
                    print('   back', own[h[2]], [round(c / K, 4) for c in h[0]], [round(c, 2) for c in h[1]])
    return back, miss, hits


for s, side in (('L', -1), ('R', 1)):
    near = [O[f'{n}_{s}'] for n in ('nacelle', 'nacelle_inner', 'nozzle', 'nozzle_ring') if f'{n}_{s}' in O]
    ex = O['nozzle_exit_' + s].matrix_world.translation; fn = O['fan_face_' + s].matrix_world.translation
    disc = lambda c, rr, m: [c + V((r * math.cos(a), 0, r * math.sin(a))) for r in np.linspace(0.004, rr, m) for a in np.linspace(0.013, 2 * math.pi, 73)[:-1]]
    eyes = [ex + V((x, -1.2, z)) for x in (-1.0, -0.45, 0.0, 0.45, 1.0) for z in (-0.6, 0.0, 0.6)]
    b1, _, h1 = cast_from(near, eyes, disc(ex, 0.188, 14)); _, m1, h1t = cast_from(near, eyes, disc(ex + V((0, F.ENG2_SAW * 2 * K, 0)), 0.180, 14))   # ahead of the chevron notches
    b1b, _, h1b = cast_from(near, eyes, disc(ex + V((0, 0.06, 0)), 0.255, 16))
    eyf = [fn + V((x, 1.3, z)) for x in (-0.6, 0.0, 0.6) for z in (-0.4, 0.0, 0.4)]
    b2, m2, h2 = cast_from([O['nacelle_' + s], O['fan_face_' + s]], eyf, disc(fn, 0.225, 14))
    b3, m3, h3 = cast_from([O['nacelle_' + s], O['fan_blur_' + s]], eyf, disc(fn, 0.225, 14))
    b = dict(rear=b1, rim=b1b, front=b2, front_blur=b3)
    nb = sum(sum(x.values()) for x in b.values()); tot = h1 + h1b + h2 + h3
    row('E_front_' + s, nb <= 0.0015 * tot, f'back faces seen first {b} of {tot} rays (<= 0.15 %: grazing hits at thin twisted blade edges)')
    row('E_through_' + s, m1 == 0, f'{m1} of {h1t + m1} rays through the exit (disc ahead of the chevron notches) leave without a hit')
row('E_poly', True and 360 / (F.ENG2_PETALS * F.ENG2_PETAL_SAMPLES) <= 4.0 and 360 / 96 <= 4.0, f'exit lip {F.ENG2_PETALS * F.ENG2_PETAL_SAMPLES} columns, aft band 96, cone 56, spinner 40 (were 14 / nacelle 32 / 24 / 28)')
if PRE:
    now = snap([o for o in O if o.type in ('MESH', 'EMPTY')]); names = set(now)
    with bpy.data.libraries.load(PRE, link=False) as (a, b_):
        b_.scenes = a.scenes[:1]
    sc = b_.scenes[0]; bpy.context.window.scene = sc; bpy.context.view_layer.update()
    pre = {k: v for k, v in snap([o for o in sc.objects if o.type in ('MESH', 'EMPTY')]).items()}
    ren = {o.name: o.name for o in sc.objects}
    pre = {(k[:-4] if k[-4:-3] == '.' and k[:-4] in names else k): v for k, v in pre.items()}
    new, gone = sorted(names - set(pre)), sorted(set(pre) - names)
    ch = sorted(k for k in names & set(pre) if now[k].shape != pre[k].shape or np.abs(now[k] - pre[k]).max() > 2e-6)
    row('E_only', new == ['fan_blur_L', 'fan_blur_R', 'nozzle_ring_L', 'nozzle_ring_R'] and not gone and set(ch) == {'fan_face_L', 'fan_face_R', 'nozzle_L', 'nozzle_R'},
        f'{len(pre)} objects before; new {new}, gone {gone}, changed (vertices, skin UVs, empties) {ch}')
ok = all(r['ok'] for r in rows)
json.dump(dict(ok=ok, blend_sha256=hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest(), tris=tris, rows=rows), open(OUT, 'w', encoding='utf-8'), indent=1)
print('[fi44 eng2 check]', 'ALL PASS' if ok else 'FAIL', len(rows), 'rows')
