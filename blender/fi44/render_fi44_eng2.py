"""FI-44 ENG2 engine close-ups (2026-12-24 user review: static fans, poor engine rear). Study renders only, written outside the repo; the .blend is not saved.

  blender --background <fi44 blend> --python-exit-code 1 --python blender/fi44/render_fi44_eng2.py -- --out <dir> --tag before|after
          [--tex assets/textures_fi44] [--livery bdf_mattegray] [--fast]        (--fast: the blurred fan instead of the blades)
  blender --background --factory-startup --python-exit-code 1 --python blender/fi44/render_fi44_eng2.py -- --out <dir> --stock
          stock 0.35 quality bar: CargoJet1 (the stock Turbofan with a spinning fan) and the T/A-30 trainer (our Turbojet donor), read at run
          time from the user's 0.35 AssetRipper export (nothing copied into the repo).

Same light, lens and framing for ours and stock: every camera sits at multiples of the exit / fan radius from the engine, so the engines fill the
frame alike. Flat slots use the Unity colour numbers of FI44Build.PlainMats, the engine atlas its real maps, both with a neutral sky.
"""
import bpy, sys, os, re, math
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:]
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
OUT = os.path.abspath(opt('--out')); os.makedirs(OUT, exist_ok=True)
TAG = opt('--tag', 'after')
TEX = os.path.abspath(opt('--tex', os.path.join(REPO, 'assets', 'textures_fi44')))
sc = bpy.context.scene
s2l = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def setup():
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1100, 800
    sc.view_settings.view_transform = 'Standard'
    sc.eevee.taa_render_samples = 32
    for k, v in (('use_raytracing', True), ('use_shadows', True)):
        if hasattr(sc.eevee, k):
            setattr(sc.eevee, k, v)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.42, 0.47, 0.53, 1); bg.inputs[1].default_value = 0.75
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
        o.hide_render = True
    for rot, e in (((50, 0, 35), 2.6), ((65, 0, 160), 1.6), ((120, 0, -100), 0.5)):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = math.radians(2)
        lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.clip_start = 0.01; cd.clip_end = 300
    return cam


def bsdf(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0])
    m.use_backface_culling = True                      # as the game: single-sided faces, so an inside-out face shows as a hole
    return b


def flat(m, col, met, sm):
    b = bsdf(m); b.inputs['Base Color'].default_value = [s2l(c) for c in col] + [1]
    b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = max(0.05, 1 - sm)


def img(m, path, colour=True, uv=None):
    nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    if not colour:
        t.image.colorspace_settings.name = 'Non-Color'
    if uv:
        u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = uv; nt.links.new(u.outputs[0], t.inputs[0])
    return t


def lit(m, base, nrm=None, mg=None, ao=None, uv=None, rough=0.6, metal=0.12):
    """URP Lit: base x AO (AO only darkens ambient in the game; here it multiplies at half strength), metallic = R, smoothness = alpha"""
    b = bsdf(m); nt = m.node_tree
    t = img(m, base, True, uv); col = t.outputs[0]
    if ao:
        a = img(m, ao, False, uv); mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.6
        nt.links.new(col, mx.inputs[1]); nt.links.new(a.outputs[0], mx.inputs[2]); col = mx.outputs[0]
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if mg:
        g = img(m, mg, False, uv); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(g.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], b.inputs['Metallic'])
        iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; nt.links.new(g.outputs[1], iv.inputs[1]); nt.links.new(iv.outputs[0], b.inputs['Roughness'])
    if nrm:
        n = img(m, nrm, False, uv); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])


def shots(cam, pre, rear, r_exit, front, r_fan, side):
    """rear / front: engine points (exit centre, fan centre); side = -1 left engine (camera outboard)"""
    A = [('rear', rear, (0.12 * side, -1, 0.10), 5.6, r_exit), ('rear34', rear, (0.75 * side, -1, 0.35), 6.6, r_exit), ('rear34_in', rear, (0.45 * side, -1, 0.12), 3.9, r_exit),
         ('rear_side', rear + V((0, 1.6 * r_exit, 0)), (1.0 * side, -0.28, 0.1), 7.5, r_exit), ('front', front, (0.10 * side, 1, 0.05), 5.6, r_fan),
         ('front34', front, (0.55 * side, 1, 0.22), 6.4, r_fan), ('nac34', (rear + front) / 2, (1.0 * side, -0.9, 0.25), 22, max(r_exit, r_fan))]
    for n, tgt, d, k, r in A:
        d = V(d).normalized(); cam.location = tgt + d * k * r; cam.data.lens = 50
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{pre}_{n}.png'); bpy.ops.render.render(write_still=True)
        print('[fi44 eng2 render]', pre, n)


def ours():
    cam = setup(); O = bpy.data.objects
    for o in O:
        if o.type == 'EMPTY' or o.name in ('stab_L', 'stab_R', 'ejection_seat_col') or o.name.startswith('cut_') or o.name.endswith(('_colmesh', '_hullsrc')):
            o.hide_render = True
        if o.name.startswith('fan_blur_'):
            o.hide_render = '--fast' not in argv
        if o.name.startswith('fan_face_') and '--fast' in argv and 'fan_blur_L' in O:
            o.hide_render = True
    src = open(os.path.join(REPO, 'unity', 'Editor', 'FI44Build.cs'), encoding='utf-8').read()
    pm = {k: tuple(float(x) for x in v) for k, *v in re.findall(r'\{ "(\w+)", \((?:R\w+ \? \()?new Color\(([\d.]+)f, ([\d.]+)f, ([\d.]+)f\), ([\d.]+)f, ([\d.]+)f\)', src)}
    for m in bpy.data.materials:
        if m.name == 'me262_skin':
            lit(m, os.path.join(TEX, 'fi44_livery_%s.png' % opt('--livery', 'bdf_mattegray')), os.path.join(TEX, 'fi44_skin_n.png'), ao=os.path.join(TEX, 'fi44_skin_ao.png'))
        elif m.name == 'fi44_engine':
            p = lambda s: os.path.join(TEX, f'fi44_engine_{s}.png')
            lit(m, p('b'), p('n'), p('m'), p('ao'))
        elif m.name in pm:
            v = pm[m.name]; flat(m, v[:3], v[3], v[4])
    ex = O['nozzle_exit_L'].matrix_world.translation.copy(); fn = O['fan_face_L'].matrix_world.translation.copy()
    shots(cam, TAG + ('_fast' if '--fast' in argv else ''), ex, 0.20, fn, 0.233, -1)


def stock():
    import numpy as np
    sys.path.insert(0, os.path.join(REPO, 'blender', 'lf40'))
    import r0_stock as RS
    A = RS.AR.replace('NUCLEAROPTIONEXPORTS', 'NUCLEAROPTIONEXPORTS_035'); RS.AR = A; RS.mesh_path.__defaults__ = (A,)
    guid = lambda d, ext: {re.search(r'guid: (\w+)', open(os.path.join(A, d, f), errors='ignore').read()).group(1): os.path.join(A, d, f[:-5])
                           for f in os.listdir(os.path.join(A, d)) if f.endswith(ext + '.meta')}
    gm, gt = guid('Material', '.mat'), guid('Texture2D', '.png')
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    cam = setup(); mats = {}

    def material(g):
        if g in mats:
            return mats[g]
        path = gm.get(g); m = bpy.data.materials.new(os.path.basename(path)[:-4] if path else 'none'); mats[g] = m
        t = open(path, errors='ignore').read() if path else ''
        tx = {k: gt.get(v) for k, v in re.findall(r'- (_\w+):\s*\n\s*m_Texture: \{fileID: \d+, guid: (\w+)', t)}
        b = tx.get('_Basecolor') or tx.get('_Livery') or tx.get('_BaseMap') or tx.get('_MainTex')
        c = re.search(r'- _BaseColor: \{r: ([\d.e-]+), g: ([\d.e-]+), b: ([\d.e-]+)', t)
        if b:
            lit(m, b, tx.get('_Normal') or tx.get('_BumpMap'))
        else:
            flat(m, [float(x) for x in c.groups()] if c else (0.3, 0.3, 0.3), 0.3, 0.4)
        return m
    for prefab, noz, fan, r_e, r_f in (('CargoJet1', 'nozzle1', 'fan', None, None), ('trainer', 'nozzle_L', None, None, None)):
        P = RS.Prefab(os.path.join(A, 'GameObject', prefab + '.prefab')); objs = []; info = {}
        for g in P.name:
            mr = P.comp(g, 23); path, en = P.mesh_of(g)
            if not mr or not path or not en or not P.visible(g) or 'colmesh' in path.lower() or 'afterburner' in path.lower() or 'glow' in path.lower():
                continue
            m = RS.read_mesh(path)
            if m['pos'] is None:
                continue
            ids = re.findall(r'- \{fileID: \d+, guid: (\w+)', P.body(mr[0]).split('m_Materials:')[1].split('m_StaticBatchInfo')[0])
            W = P.world(g); vv = RS.u2b(RS.apply(W, m['pos'])); me = bpy.data.meshes.new(P.name[g]); F_, K_ = [], []
            for k, (f0, cnt) in enumerate(m['submeshes']):
                T = np.asarray(m['idx'][f0:f0 + cnt]).reshape(-1, 3)[:, ::-1]
                F_ += [tuple(map(int, t)) for t in T]; K_ += [k] * len(T)
            me.from_pydata([tuple(map(float, v)) for v in vv], [], F_)
            for i in ids:
                me.materials.append(material(i))
            for p, k in zip(me.polygons, K_):
                p.material_index = min(k, max(0, len(ids) - 1)); p.use_smooth = True
            if m['uv'] is not None:
                uv = me.uv_layers.new(name='UV0')
                for l in me.loops:
                    uv.data[l.index].uv = tuple(map(float, m['uv'][l.vertex_index][:2]))
            if m.get('nrm') is not None and len(m['nrm']) == len(vv):
                R_ = np.linalg.inv(W[:3, :3]).T
                n_ = RS.u2b(np.asarray(m['nrm'])[:, :3] @ R_.T); n_ /= np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-9)
                me.normals_split_custom_set_from_vertices([tuple(map(float, x)) for x in n_])
            o = bpy.data.objects.new(P.name[g], me); sc.collection.objects.link(o); objs.append(o); info.setdefault(P.name[g], []).append((vv, os.path.basename(path)))
        names = {n: [(v.min(0).round(2).tolist(), v.max(0).round(2).tolist(), p) for v, p in x] for n, x in info.items() if any(k in n.lower() for k in ('engine', 'fan', 'nozz'))}
        for n, x in names.items():
            print('[stock]', prefab, n, x[:2])
        if prefab == 'CargoJet1':
            a = info['engine1_aft'][0][0]; f = info['fan'][0][0]
        else:
            a = info.get('nozzle_L', info.get('engine_L'))[0][0]; f = None
        c = (a.min(0) + a.max(0)) / 2
        ti = a[a[:, 1] < a[:, 1].min() + 0.25 * np.ptp(a[:, 1])]
        rear = V((float(c[0]), float(a[:, 1].min()), float((ti[:, 2].min() + ti[:, 2].max()) / 2))); re_ = float(np.ptp(ti[:, 0]) / 2)
        front = V(tuple(map(float, (f.min(0) + f.max(0)) / 2))) if f is not None else rear + V((0, 3, 0)); rf = float(np.ptp(f[:, 0]) / 2) if f is not None else re_
        shots(cam, 'stock_' + prefab, rear, re_, front, rf, -1 if rear.x < 0 else 1)
        for o in objs:
            bpy.data.objects.remove(o)


stock() if '--stock' in argv else ours()
