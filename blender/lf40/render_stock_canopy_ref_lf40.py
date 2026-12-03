"""LF-40 R0 fix-up 2: a stock reference for the doubled bow at the hood aft edge (review of ef797df, point 4).

  blender --background --factory-startup --python blender/lf40/render_stock_canopy_ref_lf40.py -- <out dir>

No stock aircraft slides its canopy: the game's Canopy component only has canopyHinges (COIN.prefab:15143-15148, every canopy is a
hinged one), so the nearest stock case of two canopy frames meeting bow to bow is a two-piece canopy whose front and rear frames
close against each other: the CI-22 (COIN: COIN_canopyframe_F / _R) and the KR-67 (Multirole1: multirole1_canopyFrame_F / _R). The
meshes are read from the user's AssetRipper export at run time (blender/lf40/r0_stock.py); nothing is written into the repo. Renders
the junction with the same close orthographic cameras as render_r0_lf40.py's f2_pair_* shots (side 0.42 m, 3/4 0.50 m, top 0.42 m),
with a plain paint grey and the tinted glass, into <out dir>/renders/ref_<aircraft>_<view>.png, and <out dir>/stock_canopy_ref.json
(the junction stations and the gap between the two frames).
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r0_stock as R  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t5'
RD = os.path.join(OUT, 'renders')
os.makedirs(RD, exist_ok=True)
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


def mat(name, rgba, alpha=1.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    return m


M_FRAME = mat('frame', (0.42, 0.45, 0.42, 1))
M_GLASS = mat('glass', (0.55, 0.70, 0.80, 1), 0.20, 0.05)
M_BODY = mat('body', (0.30, 0.31, 0.32, 1), 1.0, 0.7)
CASES = {
    'ci22': ('COIN', [r'(?i)^COIN_canopyframe_[FR]$', r'(?i)^COIN_canopyGlass_[FR]_exterior$'], 'CI-22 Cricket (COIN)'),
    'kr67': ('Multirole1', [r'(?i)^multirole1_canopyFrame_[FR]$', r'(?i)^multirole1_canopy_[FR]$'], 'KR-67 Ifrit (Multirole1)'),
}
import re  # noqa: E402
info = {}
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.02


def shot(name, loc, tgt, ortho):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    sc.render.filepath = os.path.join(RD, name + '.png')
    bpy.ops.render.render(write_still=True)


for key, (pf, pats, label) in CASES.items():
    P = R.Prefab(os.path.join(R.AR, 'GameObject', pf + '.prefab'))
    made, parts = [], {}
    for g in P.name:
        path, en = P.mesh_of(g)
        if not path or not P.visible(g):
            continue
        mname = os.path.basename(path)[:-6]
        if not any(re.search(p, mname) for p in pats):
            continue
        m = R.read_mesh(path)
        V = R.u2b(R.apply(P.world(g), m['pos']))
        T = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)[:, ::-1]      # winding flips with the Unity -> Blender axis swap
        me = bpy.data.meshes.new(mname)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in t) for t in T])
        glass = 'glass' in mname.lower() or re.search(r'(?i)_canopy_[FR]$', mname)
        me.materials.append(M_GLASS if glass else M_FRAME)
        ob = bpy.data.objects.new(mname, me); sc.collection.objects.link(ob)
        made.append(ob)
        parts[mname] = dict(glass=bool(glass), y=[round(float(V[:, 1].min()), 4), round(float(V[:, 1].max()), 4)],
                            z_max=round(float(V[:, 2].max()), 4), x_half=round(float(np.abs(V[:, 0]).max()), 4))
    fr = {n: v for n, v in parts.items() if not v['glass']}
    F = [v for n, v in fr.items() if n.lower().endswith('_f')]
    Rr = [v for n, v in fr.items() if n.lower().endswith('_r')]
    if not (F and Rr):
        info[key] = dict(label=label, parts=parts, note='frames not found')
        for o in made:
            bpy.data.objects.remove(o)
        continue
    # the junction: where the front frame's aft end meets the rear frame's front end
    yj = 0.5 * (F[0]['y'][0] + Rr[0]['y'][1])
    zt = max(v['z_max'] for v in fr.values())
    info[key] = dict(label=label, parts=parts, junction_y=round(yj, 4), frames_overlap_m=round(Rr[0]['y'][1] - F[0]['y'][0], 4), top_z=zt)
    zc = zt - 0.12
    shot(f'ref_{key}_pair_side_ortho', (-3.0, yj, zc), (0, yj, zc), 0.42)
    shot(f'ref_{key}_pair_top_ortho', (0.0, yj, zt + 2.0), (0, yj + 0.001, zt - 0.2), 0.42)
    shot(f'ref_{key}_pair_34_ortho', (-1.6, yj - 1.3, zc + 1.3), (0, yj, zc + 0.08), 0.50)
    for o in made:
        bpy.data.objects.remove(o)
json.dump(info, open(os.path.join(OUT, 'stock_canopy_ref.json'), 'w'), indent=1)
print('[stockref]', json.dumps(info)[:2000])
