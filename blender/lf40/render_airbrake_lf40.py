"""1.9.17 review renders of the LF-40 airbrake panels on the shipped model: every livery, panels shut / open, and the 1.9.16 model without
panels (--no-panels, state 'stock') from the same cameras. The FD-32 1.9.12 render script (render_airbrake1912_fd32.py), on the LF-40.

  blender --background assets/model_lf40/lf40.blend --python blender/lf40/render_airbrake_lf40.py -- <textures_dir> <out_dir>
          [--only key,key] [--no-panels] [--res 900] [--views left,right,...]

The panels are rebuilt in memory from the model (lf40_airbrake.build_objects); nothing is saved. Workbench, backface culling on as in Unity,
texture colour on the `livery` UVs. The untextured add-on materials are shown in the colour Unity gives them (LF40Build.cs BuildMaterials:
LF40_dielectric (0.10, 0.105, 0.11); ModernFinishes well (0.70, 0.71, 0.72)), converted sRGB -> linear.
  lit  = studio light (every view)
  flat = no shading, texture colour only (the two close-ups): <livery>_flat_shut_closeX vs <livery>_flat_stock_closeX is the livery
         compare (same texels on the panel as on the skin under it)
Writes <out>/<livery>_<lit|flat>_<shut|open|stock>_<view>.png and tiles.json (the runner makes the contact sheets).
"""
import bpy, sys, os, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lf40_airbrake as AB

argv = sys.argv[sys.argv.index('--') + 1:]
tdir, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
panels = '--no-panels' not in argv
res = int(argv[argv.index('--res') + 1]) if '--res' in argv else 900
os.makedirs(out, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.color_type = 'TEXTURE'
sh.show_backface_culling = True
sh.background_type = 'VIEWPORT'
sh.background_color = (0.55, 0.6, 0.65)
sh.show_cavity = False
scene.render.resolution_x, scene.render.resolution_y = res, int(res * 2 / 3)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
scene.collection.objects.link(cam)
scene.camera = cam
O = bpy.data.objects
for o in O:
    if o.users_collection and o.users_collection[0].name == 'LF40_extras':
        o.hide_render = True
if panels:
    objs, rep = AB.build_objects()
mat = bpy.data.materials['paint']
mat.use_nodes = True
nt = mat.node_tree
img_node = nt.nodes.new('ShaderNodeTexImage')
nt.nodes.active = img_node
bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
nt.links.new(img_node.outputs['Color'], bs.inputs['Base Color'])


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def unity_colour(name, srgb):
    m = bpy.data.materials.get(name)
    if m:
        m.diffuse_color = tuple(lin(c) for c in srgb) + (1.0,)


unity_colour('dielectric', (0.10, 0.105, 0.11))
unity_colour('well', (0.70, 0.71, 0.72))
s = AB.SITE
yc, zc = 0.5 * (s['y_hinge'] + s['y_aft']), 0.5 * (s['z_lo'] + s['z_hi'])
VIEWS = (('left', (-13.5, -1.9, 0.5), (0.0, -1.9, 0.2), 50),
         ('right', (13.5, -1.9, 0.5), (0.0, -1.9, 0.2), 50),
         ('top', (0.0, -1.9, 16.0), (0.0, -1.9, 0.0), 50),
         ('behind', (0.0, -16.0, 1.4), (0.0, -2.5, 0.2), 60),
         ('rearR', (6.0, -10.0, 2.8), (0.0, -2.8, 0.1), 45),
         ('frontL', (-7.0, 6.0, 2.4), (0.0, -2.0, 0.0), 42),
         ('closeL', (-2.4, yc - 1.6, 0.55), (-0.37, yc + 0.05, zc), 50),
         ('closeR', (2.6, yc + 1.4, 0.45), (0.37, yc - 0.05, zc), 50))
FLAT_VIEWS = ('closeL', 'closeR')
if '--views' in argv:
    keep = argv[argv.index('--views') + 1].split(',')
    VIEWS = tuple(v for v in VIEWS if v[0] in keep)


def look(loc, target, lens):
    cam.location = Vector(loc)
    cam.rotation_mode = 'XYZ'
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.05


meta = json.load(open(os.path.join(tdir, 'lf40_liveries.json')))
files = {}
for key, e in meta.items():
    if only and key not in only:
        continue
    img_node.image = bpy.data.images.load(os.path.join(tdir, e['texture']), check_existing=True)
    for light in ('lit', 'flat'):
        sh.light = 'STUDIO' if light == 'lit' else 'FLAT'
        for state, deg in ((('shut', 0.0), ('open', AB.MAX_ANGLE)) if panels else (('stock', 0.0),)):
            if light == 'flat' and state == 'open':
                continue
            if panels:
                AB.pose(deg)
            for name, loc, tgt, lens in VIEWS:
                if light == 'flat' and name not in FLAT_VIEWS:
                    continue
                look(loc, tgt, lens)
                fp = os.path.join(out, f'{key}_{light}_{state}_{name}.png')
                scene.render.filepath = fp
                bpy.ops.render.render(write_still=True)
                files.setdefault(f'{key}_{light}_{state}', []).append(fp)
    print('[render]', key, flush=True)
if panels:
    AB.pose(0.0)
tj = os.path.join(out, 'tiles.json')
old = json.load(open(tj)) if os.path.exists(tj) else {}
for k, v in files.items():
    old[k] = [f for f in old.get(k, []) if f not in v] + v
json.dump(old, open(tj, 'w'), indent=1)
