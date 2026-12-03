"""LF-40 R2 reference side-by-side panels (design 15 "Reference side-by-sides", lessons FD-32 1 / B-17G 2 / Nimrod 2): each new R2 exterior
part beside the shipped A6M2 part it replaces, the in-project contra-prop precedent (MSB-17, shipped 1.9.x) and the nearest stock modern
part, from matching view directions, in one plain clay look so only shape is compared (dark: glass / sensor windows / dark metal).

  blender --background --factory-startup --python blender/lf40/render_refs_lf40.py -- --out <dir> --lf40 <lf40.blend>

Stock meshes are read at run time from the user's AssetRipper export (blender/lf40/r0_stock.py); nothing stock is written into the repo,
only these renders go to the study folder (outside the repo). The A6M2 / MSB-17 / LF-40 blends are appended read only (never saved).
Writes <dir>/panel_<sheet>_<subject>_<view>.png; compose_refs_lf40.py makes one sheet per part (design: study\\lf40\\refs).
"""
import bpy, sys, os, json, math, re
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import r0_stock as RS  # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
LF40 = os.path.abspath(argv[argv.index('--lf40') + 1]) if '--lf40' in argv else os.path.join(ROOT, 'assets', 'model_lf40', 'lf40.blend')
A6M2 = os.path.join(ROOT, 'assets', 'model_a6m2', 'a6m2.blend')
MSB = os.path.join(ROOT, 'assets', 'model_msb1780', 'msb1780.blend')
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 900, 700
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    for a_, v_ in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
        if hasattr(l, a_):
            setattr(l, a_, v_)
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]


def mat(name, rgba, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


CLAY = mat('ref_clay', (0.50, 0.51, 0.52, 1), 0.55)
DARK = mat('ref_dark', (0.035, 0.037, 0.04, 1), 0.3, 0.5)
DARK_RE = re.compile(r'(?i)glass|sensor|metal_dark|exhaust|engine|rubber|gunmetal|lens|camera')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.005; cam.data.clip_end = 200


def clay(objs):
    for o in objs:
        if o.type != 'MESH':
            continue
        names = [m.name if m else '' for m in o.data.materials]
        if not names:
            o.data.materials.append(CLAY)
            continue
        for i, n in enumerate(names):
            o.data.materials[i] = DARK if DARK_RE.search(n) else CLAY


def append(path, names):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    clay(objs)
    return objs


def stock(prefab, mesh_names):
    P = RS.Prefab(os.path.join(RS.AR, 'GameObject', prefab + '.prefab'))
    objs = []
    for g in P.name:
        path, en = P.mesh_of(g)
        if not path or not P.visible(g):
            continue
        mn = os.path.basename(path)[:-6]
        if mn not in mesh_names:
            continue
        m = RS.read_mesh(path)
        V = RS.u2b(RS.apply(P.world(g), m['pos']))
        T = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)[:, ::-1]
        me = bpy.data.meshes.new(mn)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in t) for t in T])
        me.validate()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)          # stock meshes: consistent outward normals for the clay look
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(mn, me); sc.collection.objects.link(ob)
        objs.append(ob)
    bpy.context.view_layer.update()
    clay(objs)
    return objs


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def shot(fname, objs, view, focus=None, scale=None):
    """view: camera direction FROM the target (Blender frame, +y = the subject's forward). Ortho, auto-fit to the bbox (or focus box)."""
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in objs
    lo, hi = focus if focus else bbox(objs)
    c = (lo + hi) / 2
    size = (hi - lo).length
    d = Vector(view).normalized()
    cam.location = c + d * (size * 3 + 2)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale if scale else size * 1.05
    sc.render.filepath = os.path.join(OUT, fname + '.png')
    bpy.ops.render.render(write_still=True)
    print('[refs]', fname)


def clear(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


VIEWS_HUB = {'side': (-1, 0, 0), '34': (-1, 1.1, 0.45)}
info = {}
# ------------------------------------------------------------------ 1. contra hub + split spinner
lf = ['prop_hub_aft', 'prop_hub_fwd'] + [f'prop_blade_aft_{k}' for k in range(3)] + [f'prop_blade_fwd_{k}' for k in range(3)]
o = append(LF40, lf)
hub = [x for x in o if x.name.startswith('prop_hub')]
for v, d in VIEWS_HUB.items():
    shot(f'panel_hub_1lf40_{v}', o, d)
    shot(f'panel_hub_1lf40spin_{v}', hub, d)
info['lf40_hub'] = [list(map(lambda q: round(q, 3), bbox(hub)[0])), list(map(lambda q: round(q, 3), bbox(hub)[1]))]
clear(o)
o = append(A6M2, ['prop_hub', 'prop_blade_0', 'prop_blade_1', 'prop_blade_2'])
for v, d in VIEWS_HUB.items():
    shot(f'panel_hub_2a6m2_{v}', o, d)
    shot(f'panel_hub_2a6m2spin_{v}', [x for x in o if x.name == 'prop_hub'], d)
clear(o)
msb_names = ['prop_hub_1', 'prop_hub_1_aft'] + [f'prop_hub_1_blade{k}' for k in range(1, 7)] + [f'prop_hub_1_aft_blade{k}' for k in range(1, 7)]
o = append(MSB, msb_names)
if o:
    lo, hi = bbox([x for x in o if x.name.startswith('prop_hub_1')])
    for v, d in VIEWS_HUB.items():
        shot(f'panel_hub_3msb17_{v}', o, d)
        shot(f'panel_hub_3msb17spin_{v}', [x for x in o if 'blade' not in x.name], d)
clear(o)
o = stock('COIN', ['COIN_propHub_LOD0', 'COIN_blade'])
for v, d in VIEWS_HUB.items():                       # CI-22 is a pusher: its spinner points aft (-y), so mirror the view
    dd = (d[0], -d[1], d[2])
    shot(f'panel_hub_4ci22_{v}', o, dd)
    shot(f'panel_hub_4ci22spin_{v}', [x for x in o if 'propHub' in x.name], dd)
clear(o)
# ------------------------------------------------------------------ 2. sensor windows
VIEW_S = (-0.8, 1.6, 0.9)
o = append(LF40, ['fus_engine', 'sensor_fairing_L', 'sensor_fairing_R'])
focus = (Vector((-0.40, 0.75, 0.30)), Vector((0.40, 1.50, 0.72)))
shot('panel_sensor_1lf40_34', o, VIEW_S, focus)
shot('panel_sensor_1lf40_front', o, (0, 1, 0.25), focus)
clear(o)
o = append(A6M2, ['fus_engine'])
shot('panel_sensor_2a6m2_34', o, VIEW_S, focus)
shot('panel_sensor_2a6m2_front', o, (0, 1, 0.25), focus)
clear(o)
o = stock('COIN', ['COIN_nose_LOD0', 'COIN_targetCam'])
shot('panel_sensor_3ci22_34', o, VIEW_S)
shot('panel_sensor_3ci22_front', o, (0, 1, 0.25))
clear(o)
o = stock('CAS1', ['CAS1_nose'])
shot('panel_sensor_4ta30_34', o, VIEW_S)
shot('panel_sensor_4ta30_front', o, (0, 1, 0.25))
clear(o)
# ------------------------------------------------------------------ 3. exhaust slots
VIEW_E = (-1.0, -1.1, -0.7)
o = append(LF40, ['fus_engine'])
fe = (Vector((-0.55, 0.80, -0.75)), Vector((-0.05, 1.35, -0.35)))
shot('panel_exhaust_1lf40_34rear', o, VIEW_E, fe)
shot('panel_exhaust_1lf40_side', o, (-1, 0, 0), fe)
clear(o)
o = append(A6M2, ['fus_engine'])
shot('panel_exhaust_2a6m2_34rear', o, VIEW_E, fe)
shot('panel_exhaust_2a6m2_side', o, (-1, 0, 0), fe)
clear(o)
o = stock('COIN', ['COIN_engine_LOD0'])
shot('panel_exhaust_3ci22_34rear', o, VIEW_E)
shot('panel_exhaust_3ci22_side', o, (-1, 0, 0))
clear(o)
# ------------------------------------------------------------------ 4. intake
o = append(LF40, ['fus_engine', 'prop_hub_aft', 'prop_hub_fwd'])
fi = (Vector((-0.56, 1.3, -0.56)), Vector((0.56, 2.7, 0.56)))
shot('panel_intake_1lf40_front', o, (0.0, 1, 0.0), fi, 1.25)
shot('panel_intake_1lf40_34', o, (-0.5, 1, 0.3), fi, 1.6)
clear(o)
o = append(A6M2, ['fus_engine', 'prop_hub'])
shot('panel_intake_2a6m2_front', o, (0.0, 1, 0.0), fi, 1.25)
shot('panel_intake_2a6m2_34', o, (-0.5, 1, 0.3), fi, 1.6)
clear(o)
o = stock('COIN', ['COIN_intake_LOD0'])
shot('panel_intake_3ci22_front', o, (0.0, 1, 0.0))
shot('panel_intake_3ci22_34', o, (-0.5, 1, 0.3))
clear(o)
json.dump(info, open(os.path.join(OUT, 'refs_info.json'), 'w'), indent=1)
print('[refs] done')
