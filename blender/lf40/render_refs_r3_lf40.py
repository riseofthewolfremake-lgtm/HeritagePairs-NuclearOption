"""LF-40 R3 reference side-by-side panels (design 15 "Reference side-by-sides", lessons FD-32 1 / B-17G 2 / Nimrod 2): the new R3 exterior
parts beside the shipped A6M2 part they replace and the nearest stock modern parts, same view directions, one plain clay look (shape only):
  pylon   LF-40 inner / outer / centre pylons | stock FS-20 (SmallFighter1) wing pylons | stock A-19 (CAS1) pylon | stock CI-22 (COIN) pylon
  muzzle  LF-40 30 mm barrel + muzzle device + blast fairing | A6M2 Type 99 barrel | stock FS-12 (Fighter1) gun | stock CI-22 gun mount
  gear    LF-40 main leg (+ wheel) | A6M2 main leg | stock FS-12 / FS-20 main leg | stock A-19 main leg
  strip   LF-40 gear-down strip (fin) | stock FS-12 tail slime lights | stock A-19 slime light

  blender --background --factory-startup --python blender/lf40/render_refs_r3_lf40.py -- --out <dir> --lf40 <lf40.blend>

Stock meshes are read at run time from the user's AssetRipper export (blender/lf40/r0_stock.py); nothing stock is written into the repo,
only the renders go to the study folder. The blends are appended read only. compose_refs_lf40.py makes one sheet per part.
"""
import bpy, sys, os, math, re
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import r0_stock as RS  # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
LF40 = os.path.abspath(argv[argv.index('--lf40') + 1]) if '--lf40' in argv else os.path.join(ROOT, 'assets', 'model_lf40', 'lf40.blend')
A6M2 = os.path.join(ROOT, 'assets', 'model_a6m2', 'a6m2.blend')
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
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.8)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    for a_, v_ in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
        if hasattr(l, a_):
            setattr(l, a_, v_)
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]


def mat(name, rgba, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = 3.0
    return m


CLAY = mat('ref_clay', (0.50, 0.51, 0.52, 1), 0.55)
DARK = mat('ref_dark', (0.035, 0.037, 0.04, 1), 0.3, 0.5)
GREEN = mat('ref_green', (0.10, 0.35, 0.15, 1), 0.4, 0.0, (0.25, 1.0, 0.45, 1))
DARK_RE = re.compile(r'(?i)glass|metal_dark|rubber|gunmetal|lens')
GREEN_RE = re.compile(r'(?i)light_off|slime')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.005; cam.data.clip_end = 200


def clay(objs):
    for o in objs:
        if o.type != 'MESH':
            continue
        names = [m.name if m else '' for m in o.data.materials]
        if not names:
            o.data.materials.append(GREEN if GREEN_RE.search(o.name) else CLAY)
            continue
        for i, n in enumerate(names):
            o.data.materials[i] = GREEN if GREEN_RE.search(n) else DARK if DARK_RE.search(n) else CLAY


def append(path, names):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    clay(objs)
    return objs


def stock(prefab, mesh_names, only_names=None):
    P = RS.Prefab(os.path.join(RS.AR, 'GameObject', prefab + '.prefab'))
    objs = []
    for g in P.name:
        path, en = P.mesh_of(g)
        if not path or not P.visible(g):
            continue
        mn = os.path.basename(path)[:-6]
        if mn not in mesh_names or (only_names and P.name[g] not in only_names):
            continue
        m = RS.read_mesh(path)
        Vv = RS.u2b(RS.apply(P.world(g), m['pos']))
        T = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)[:, ::-1]
        me = bpy.data.meshes.new(mn)
        me.from_pydata([tuple(map(float, v)) for v in Vv], [], [tuple(int(i) for i in t) for t in T])
        me.validate()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(mn + '_' + P.name[g], me); sc.collection.objects.link(ob)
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


V_SIDE, V_34, V_FRONT = (-1, 0, 0), (-1, 1.1, -0.6), (0, 1, -0.05)
# ------------------------------------------------------------------ 1. pylons (each alone, same views; scale = its own size)
for nm in ('pylon_inner_L', 'pylon_outer_L', 'pylon_centre'):
    o = append(LF40, [nm])
    for v, d in (('side', V_SIDE), ('34', V_34), ('front', V_FRONT)):
        shot(f'panel_pylon_1lf40{nm.split("_")[1]}_{v}', o, d)
    clear(o)
for pf, mn, tag in (('SmallFighter1', 'smallFighter1_pylon_L', '2fs20in'), ('SmallFighter1', 'smallFighter1_pylon_LL', '3fs20out'),
                    ('CAS1', 'CAS1_pylon2', '4a19'), ('COIN', 'COIN_pylon_L_LOD0', '5ci22py')):
    o = stock(pf, [mn])
    if o:
        o = o[:1]
        for v, d in (('side', V_SIDE), ('34', V_34), ('front', V_FRONT)):
            shot(f'panel_pylon_{tag}_{v}', o, d)
    clear(stock_left := [x for x in bpy.data.objects if x.type == 'MESH'])
# ------------------------------------------------------------------ 1b. pylons at TRUE common scale (R3 attempt 2, visual review: per-part scaling hid the
# proportions). Every pylon (ours + the stock ones read at run time) rendered alone, centred on its own box, with ONE ortho width per view
# for all (SCALE), so the panels compare at true scale. The measured sizes go to pylon_dims.json.
import json as _json
subj = []
for nm in ('pylon_inner_L', 'pylon_outer_L', 'pylon_centre'):
    subj.append(('LF-40 ' + nm.replace('pylon_', '').replace('_L', ''), append(LF40, [nm])))
for pf, mn, tag in (('SmallFighter1', 'smallFighter1_pylon_L', 'FS-20 inner'), ('SmallFighter1', 'smallFighter1_pylon_LL', 'FS-20 outer'),
                    ('CAS1', 'CAS1_pylon2', 'A-19'), ('COIN', 'COIN_pylon_L_LOD0', 'CI-22')):
    o = stock(pf, [mn])
    if o:
        subj.append((tag, o[:1]))
        for x in o[1:]:
            bpy.data.objects.remove(x, do_unlink=True)
dims = {}
for tag, objs in subj:
    lo, hi = bbox(objs)
    dims[tag] = dict(width_m=round(hi.x - lo.x, 3), length_m=round(hi.y - lo.y, 3), height_m=round(hi.z - lo.z, 3))
_json.dump(dims, open(os.path.join(OUT, 'pylon_dims.json'), 'w'), indent=1)
print('[refs] pylon dims', dims)
SCALE = {'side': 2.2, 'below': 2.2, 'front': 0.8}       # metres across EVERY panel of that view (true common scale)
for k, (tag, objs) in enumerate(subj):
    lo, hi = bbox(objs)
    c = (lo + hi) / 2
    key = f'{k + 1}' + re.sub(r'[^a-z0-9]', '', tag.lower())
    for v, d in (('side', V_SIDE), ('below', (0, 0, -1)), ('front', (0, 1, 0))):
        shot(f'panel_pylonscale_{key}_{v}', objs, d, focus=(c, c), scale=SCALE[v])
everything = [o for _, objs in subj for o in objs]
clear(everything)
# ------------------------------------------------------------------ 1c. pylons ON THEIR WING at true common scale (R3 attempt 3, visual review of
# f26e51a: the alone panels show the part buried in the skin as a "bright rim"; the reviewer could not settle a lip / gap). Each pylon with
# the skin it hangs from (ours: its parent part; stock: every prefab mesh over its footprint), the skin in a darker clay, the same
# ortho widths as 1b.
SKIN = mat('ref_skin', (0.30, 0.32, 0.35, 1), 0.6)


def skin_clay(objs):
    for o in objs:
        if o.type == 'MESH':
            for i in range(len(o.data.materials)):
                o.data.materials[i] = SKIN
            if not o.data.materials:
                o.data.materials.append(SKIN)


def stock_over(prefab, pylon_mesh):
    """the stock pylon + every visible prefab mesh above its footprint (the wing it hangs from)."""
    P = RS.Prefab(os.path.join(RS.AR, 'GameObject', prefab + '.prefab'))
    names = []
    for g in P.name:
        path, en = P.mesh_of(g)
        if path and P.visible(g):
            names.append(os.path.basename(path)[:-6])
    objs = stock(prefab, [n for n in names if not re.search(r'(?i)colmesh|lod1|store|gear|wheel|pylon', n)] + [pylon_mesh])
    py = [o for o in objs if pylon_mesh in o.name][:1]
    if not py:
        clear(objs); return None, []
    lo, hi = bbox(py)
    keep = []
    for o in objs:
        if o in py:
            continue
        a, b = bbox([o])
        if a.x < hi.x and b.x > lo.x and a.y < hi.y and b.y > lo.y and b.z > hi.z - 0.05 and a.z > lo.z - 0.05 and o not in keep:
            keep.append(o)
    clear([o for o in objs if o not in py and o not in keep])
    skin_clay(keep)
    return py, keep


subj2 = []
for nm, parents in (('pylon_inner_L', ['wing_inner_L']), ('pylon_outer_L', ['wing_mid_L']), ('pylon_centre', ['fus_center', 'wing_C'])):
    objs = append(LF40, [nm] + parents)
    py = [o for o in objs if o.name == nm]
    skin_clay([o for o in objs if o.name != nm])
    subj2.append(('lf40' + nm.split('_')[1], py, objs))
for pf, mn, tag in (('SmallFighter1', 'smallFighter1_pylon_L', 'fs20inner'), ('SmallFighter1', 'smallFighter1_pylon_LL', 'fs20outer'), ('CAS1', 'CAS1_pylon2', 'a19')):
    py, keep = stock_over(pf, mn)
    if py:
        subj2.append((tag, py, py + keep))
        print('[refs] on-wing', tag, [o.name for o in keep])
for k, (tag, py, objs) in enumerate(subj2):
    lo, hi = bbox(py)
    c = (lo + hi) / 2
    for v, d in (('side', V_SIDE), ('below', (0, 0, -1)), ('front', (0, 1, 0)), ('frontlow', (0, 1, -0.35))):
        shot(f'panel_pylonwing_{k + 1}{tag}_{v}', objs, d, focus=(c, c), scale=SCALE['front' if v.startswith('front') else v])
    clear(objs)
# ------------------------------------------------------------------ 2. muzzles (barrel + device + fairing)
o = append(LF40, ['gun30_L'])
for v, d in (('side', V_SIDE), ('34', (-1, 1.2, 0.4)), ('front', (0, 1, 0))):
    shot(f'panel_muzzle_1lf40r3_{v}', o, d)
clear(o)
o = append(A6M2, ['cannon_L'])
for v, d in (('side', V_SIDE), ('34', (-1, 1.2, 0.4)), ('front', (0, 1, 0))):
    shot(f'panel_muzzle_2a6m2_{v}', o, d)
clear(o)
for pf, mn, tag in (('Fighter1', 'fighter1_gun', '3fs12'), ('COIN', 'COIN_mg_LOD0', '4ci22gun'), ('Multirole1', 'multirole1_gun_muzzle', '5kr67')):
    o = stock(pf, [mn])
    if o:
        o = o[:1]
        for v, d in (('side', V_SIDE), ('34', (-1, 1.2, 0.4)), ('front', (0, 1, 0))):
            shot(f'panel_muzzle_{tag}_{v}', o, d)
    clear([x for x in bpy.data.objects if x.type == 'MESH'])
# ------------------------------------------------------------------ 3. main gear (leg + wheel)
LEGV = (('front', (0, 1, 0)), ('side', (-1, 0, 0)), ('34', (-1, 1.0, 0.25)))
o = append(LF40, ['gear_main_L_strut', 'gear_main_L_wheel', 'slimelight_leg_L', 'slimelight_door_L'])
for v, d in LEGV:
    shot(f'panel_gear_1lf40r3_{v}', o, d)
clear(o)
o = append(A6M2, ['gear_main_L_strut', 'gear_main_L_wheel'])
for v, d in LEGV:
    shot(f'panel_gear_2a6m2_{v}', o, d)
clear(o)
for pf, mns, tag in (('Fighter1', ['fighter1_gear_R_sprung', 'fighter1_gear_R_unsprung', 'fighter1_wheel_R', 'fighter1_gear_R_arm'], '3fs12'),
                     ('CAS1', ['CAS1_gear_L_sprung', 'CAS1_gear_L_unsprung', 'CAS1_wheel_L', 'multirole1_gear_arm_L'], '4a19')):
    o = stock(pf, mns)
    o = [x for x in o if x.name.endswith(('_L', 'gear_L_sprung', 'gear_L_unsprung', 'wheel_L', 'gear_L_arm'))] or o
    if o:
        side = [x for x in o if (x.matrix_world @ Vector(x.bound_box[0])).x < 0] or o
        for v, d in LEGV:
            shot(f'panel_gear_{tag}_{v}', side, d)
    clear([x for x in bpy.data.objects if x.type == 'MESH'])
# ------------------------------------------------------------------ 4. gear-down strips (lit look)
o = append(LF40, ['fin', 'slimelight_fin_L'])
shot('panel_strip_1lf40fin_side', o, (-1, 0, 0))
clear(o)
o = stock('Fighter1', ['fighter1_slimelights_R', 'fighter1_slimelights_F'])
if o:
    shot('panel_strip_2fs12_side', o, (-1, 0, 0))
clear([x for x in bpy.data.objects if x.type == 'MESH'])
o = stock('CAS1', ['CAS1_slimelight_L', 'CAS1_slimelight_R', 'CAS1_slimelights_F', 'CAS1_slimelight_RL', 'CAS1_slimelight_RR'])
if o:
    shot('panel_strip_3a19_top', o, (0, 0, 1))
clear([x for x in bpy.data.objects if x.type == 'MESH'])
print('[refs] done')
