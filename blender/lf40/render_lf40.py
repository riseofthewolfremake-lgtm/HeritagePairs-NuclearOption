"""LF-40 R1 review renders: the same cameras on the shipped A6M2 r8o and on the LF-40 R1 model, game-like materials (read only).

  blender --background <a6m2.blend | lf40.blend> --python blender/lf40/render_lf40.py -- --out <dir> --tag a6m2|lf40

EEVEE, sky-grey world + four suns (high-resolution shadows: the R0 fix-up 3 lesson, the default shadow map stair-steps thin gaps), the
shipped livery on the livery UV (A6M2: BDF Matte Gray; LF-40: the R1 flat placeholder), tinted glass, the exterior canopy layer only
(Aircraft.SetCockpitRenderers: the game never draws both layers), stores hidden. Every image is <tag>_<shot>.png; compose_lf40.py puts
the pairs side by side. The .blend is never saved. What R1 changed: no mast + wire, the front prop row placeholder, the CoM root;
the canopy, cockpit and livery are R1 placeholders (judged in R4 / R6).
"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]); TAG = argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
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
TEX = os.path.join(ROOT, 'assets', 'textures_a6m2', 'a6m2_livery_bdf_mattegrey.png') if TAG == 'a6m2' else \
    os.path.join(ROOT, 'assets', 'textures_lf40', 'lf40_livery_placeholder_bdf.png')
img = bpy.data.images.load(TEX, check_existing=True)
pm = bpy.data.materials.get('paint')
if pm is not None:
    pm.use_nodes = True
    nt = pm.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'livery'
    nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
gm = bpy.data.materials.get('glass')
if gm is not None and gm.use_nodes:
    b = [n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if b:
        b[0].inputs['Alpha'].default_value = 0.20; b[0].inputs['Base Color'].default_value = (0.55, 0.70, 0.80, 1); b[0].inputs['Roughness'].default_value = 0.05
    try:
        gm.surface_render_method = 'BLENDED'
    except Exception:
        gm.blend_method = 'BLEND'
for o in bpy.data.objects:
    if o.name.startswith(('store_', 'ckcanopy_')):
        o.hide_render = True
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.02; cd.clip_end = 300
SH = [   # name, camera, target, ortho scale or None, lens
    ('side', (-12.0, -1.6, 0.6), (0, -1.6, 0.6), 10.5, 50),
    ('front', (0.0, 14.0, 0.5), (0, 0, 0.5), 12.8, 50),
    ('top', (0.0, -1.6, 14.0), (0, -1.599, 0), 12.8, 50),
    ('34front', (-6.5, 6.5, 3.2), (0, -0.8, 0.4), None, 40),
    ('34rear_high', (-6.0, -9.5, 4.5), (0, -1.8, 0.5), None, 40),
    ('nose_34', (-2.6, 4.2, 1.1), (0, 1.9, 0.1), None, 50),
    ('nose_side', (-5.0, 1.8, 0.1), (0, 1.8, 0.1), 2.6, 50),
    ('spine_mast', (-2.6, -1.9, 1.9), (0, -2.4, 0.95), None, 50),
    ('tail_hook_below', (-2.5, -6.0, -1.0), (0, -4.5, 0.2), None, 40),
    ('tail_side', (-9.0, -4.2, 0.4), (0, -4.2, 0.4), 4.5, 50),
]
for name, loc, tgt, ortho, lens in SH:
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cd.ortho_scale = ortho
    cd.lens = lens
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', TAG, name)
