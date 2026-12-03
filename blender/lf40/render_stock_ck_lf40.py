"""LF-40 R4: stock modern cockpit references for the side-by-sides (design 4: compare with the stock FS-12 / KR-67 / CI-22 cockpits from the
eye). Reads every enabled mesh under each prefab's cockpit object from the user's AssetRipper export at RUN TIME (blender/lf40/r0_stock.py)
with its stock base texture (material _BaseMap -> Texture2D png) and renders the same POV cameras as render_r4_lf40.py from the stock
helmetCamPoint. Nothing stock is written into the repo; the pictures stay in the study folder.

  blender --background --factory-startup --python blender/lf40/render_stock_ck_lf40.py -- --out <dir>   -> <dir>/<fs12|kr67|ci22>_<pov>.png
"""
import bpy, sys, os, math, re
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r0_stock as RS  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
AR = RS.AR
_MAT = {}
for f in os.listdir(os.path.join(AR, 'Material')):
    if f.endswith('.mat.meta'):
        g = re.search(r'guid: (\w+)', open(os.path.join(AR, 'Material', f), encoding='utf-8', errors='ignore').read())
        if g:
            _MAT[g.group(1)] = os.path.join(AR, 'Material', f[:-5])
_TEX = {}
for f in os.listdir(os.path.join(AR, 'Texture2D')):
    if f.endswith('.meta'):
        g = re.search(r'guid: (\w+)', open(os.path.join(AR, 'Texture2D', f), encoding='utf-8', errors='ignore').read())
        if g:
            _TEX[g.group(1)] = os.path.join(AR, 'Texture2D', f[:-5])
_BMAT = {}


def bmat(mat_guid):
    if mat_guid in _BMAT:
        return _BMAT[mat_guid]
    path = _MAT.get(mat_guid)
    name = os.path.basename(path)[:-4] if path else 'stock'
    m = bpy.data.materials.new('stock_' + name); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Roughness'].default_value = 0.6
    txt = open(path, encoding='utf-8', errors='ignore').read() if path else ''
    tg = re.search(r'_BaseMap:\s*\n\s*m_Texture: \{fileID: \d+, guid: (\w+)', txt)
    col = re.search(r'_BaseColor: \{r: ([\d.]+), g: ([\d.]+), b: ([\d.]+), a: ([\d.]+)\}', txt)
    if col:
        b.inputs['Base Color'].default_value = tuple(float(c) for c in col.groups())
    if tg and tg.group(1) in _TEX and _TEX[tg.group(1)].endswith('.png'):
        tn = m.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(_TEX[tg.group(1)], check_existing=True)
        m.node_tree.links.new(tn.outputs['Color'], b.inputs['Base Color'])
    if 'glass' in name.lower() or 'canopy' in name.lower():
        b.inputs['Alpha'].default_value = 0.15
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    if 'screen' in name.lower() or 'tacScreen' in name:
        b.inputs['Base Color'].default_value = (0.02, 0.03, 0.03, 1)
        b.inputs['Emission Color'].default_value = (0.10, 0.22, 0.20, 1); b.inputs['Emission Strength'].default_value = 1.5
    _BMAT[mat_guid] = m
    return m


CASES = {'fs12': ('Fighter1', 'FS-12 Revoker'), 'kr67': ('Multirole1', 'KR-67 Ifrit'), 'ci22': ('COIN', 'CI-22 Cricket')}
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.005


def shot(name, loc, tgt, lens):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'PERSP'; cam.data.lens = lens
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)


for key, (pf, label) in CASES.items():
    P = RS.Prefab(os.path.join(AR, 'GameObject', pf + '.prefab'))
    eye_g = P.find('helmetCamPoint')[0]
    E = RS.u2b(P.world(eye_g)[:3, 3])
    roots = [g for g, n in P.name.items() if n.lower().startswith('cockpit')]      # cockpit / cockpit_F / cockpit_F_interior ...
    made = []
    for g in P.name:
        if not any(P.under(g, r) for r in roots):
            continue
        path, en = P.mesh_of(g)
        if not path:
            continue                                       # stock cockpit-layer renderers start DISABLED (the cockpit view enables them): no enabled filter
        nm = os.path.basename(path)[:-6]
        if re.search(r'(?i)lod1|_simple|exterior|_ext$|colmesh', nm) or not re.search(r'(?i)interior|_int$|_int_|joystick|throttle|seat|screen|hotas|hud|gauge|instrument|panel|slimelight', nm):
            continue                                       # the cockpit view draws the interior set only (Aircraft.SetCockpitRenderers)
        m = RS.read_mesh(path)
        Vb = RS.u2b(RS.apply(P.world(g), m['pos'])) - E
        mr = P.comp(g, 23)
        guids = re.findall(r'guid: (\w+)', P.body(mr[0])) if mr else []
        me = bpy.data.meshes.new(nm)
        subs = m.get('submeshes') or [(0, len(m['idx']))]
        faces, fmat = [], []
        for si, sm in enumerate(subs):
            st, cnt = (sm[0], sm[1]) if isinstance(sm, (tuple, list)) else (sm['first'], sm['count'])
            tri = m['idx'][st:st + cnt].reshape(-1, 3)[:, ::-1]
            faces += [tuple(int(i) for i in t) for t in tri]
            fmat += [si] * len(tri)
        me.from_pydata([tuple(map(float, v)) for v in Vb], [], faces)
        if m.get('uv') is not None:
            uvl = me.uv_layers.new(name='uv')
            for poly in me.polygons:
                for li in poly.loop_indices:
                    vi = me.loops[li].vertex_index
                    uvl.data[li].uv = (float(m['uv'][vi][0]), float(m['uv'][vi][1]))
        for si in range(len(subs)):
            me.materials.append(bmat(guids[si] if si < len(guids) else (guids[-1] if guids else 'none')))
        for poly, mi in zip(me.polygons, fmat):
            poly.material_index = mi; poly.use_smooth = True
        ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
        made.append(ob)
    e = Vector((0, 0, 0))
    for nm, d, lens in (('pov_wide_fwd', (0, 1, -0.25), 12), ('pov_fwd', (0, 1, -0.12), 16), ('pov_down', (0, 1, -0.75), 18), ('pov_left', (-1, 0.05, -0.15), 18), ('pov_right', (1, 0.05, -0.15), 18),
                        ('pov_side_L_up30', (-1, 0, 0.58), 18), ('pov_side_R_up30', (1, 0, 0.58), 18)):
        shot(f'{key}_{nm}', tuple(e), tuple(e + Vector(d)), lens)
    print('[stockck]', key, label, len(made), 'meshes', [o.name for o in made][:12])
    for o in made:
        bpy.data.objects.remove(o)
