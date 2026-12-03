"""LF-40 R1 outline regression, Blender side: dump the geometry of a model and render its fixed-camera silhouettes (read only).

  blender --background <blend> --python blender/lf40/outline_lf40.py -- --out <dir> --tag a6m2|lf40

Writes <dir>/geom_<tag>.npz (per mesh object, by its A6M2-pipeline name: world-space vertices, the livery UVs of its paint loops) and
<dir>/sil_<view>_<tag>.png for the three render_a6m2 silhouette cameras (side / top / front, orthographic, flat white on black,
gear down as built). LF-40 object names are mapped back to the A6M2 pipeline names (lf40_spec.RENAME) so the two dumps line up.
The .blend is never saved. The study folder is outside the repo (the A6M2 geometry is ours, but the dumps are bulky and derived).
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_spec as L
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
TAG = argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
BACK = {b: a for a, b in L.RENAME.items()}
SIL = {'side': (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -2.10, 0.0)), 10.0),       # == blender/a6m2/render_a6m2.SIL
       'top': (Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((0, -2.10, 0.0)), 13.0),
       'front': (Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -0.10)), 13.0)}

dump = {}
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    n = BACK.get(o.name, o.name)
    me = o.data
    M = o.matrix_world
    vs = np.array([tuple(M @ v.co) for v in me.vertices], dtype=np.float64).reshape(-1, 3)
    dump['v:' + n] = vs
    liv = me.uv_layers.get('livery')
    if liv is not None and me.materials:
        uv = [tuple(liv.data[li].uv) for p in me.polygons if me.materials[p.material_index] and me.materials[p.material_index].name == 'paint'
              for li in p.loop_indices]
        dump['uv:' + n] = np.array(sorted(set((round(u, 6), round(v, 6)) for u, v in uv)), dtype=np.float64).reshape(-1, 2)
    dump['p:' + n] = np.array(tuple(M.translation), dtype=np.float64)
for o in bpy.data.objects:
    if o.type == 'EMPTY':
        dump['e:' + BACK.get(o.name, o.name)] = np.array(tuple(o.matrix_world.translation), dtype=np.float64)
np.savez_compressed(os.path.join(OUT, f'geom_{TAG}.npz'), **dump)
print('[outline] dumped', len(dump), 'arrays ->', os.path.join(OUT, f'geom_{TAG}.npz'))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 2000, 1250
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (1, 1, 1)
sc.display.shading.background_type = 'VIEWPORT'; sc.display.shading.background_color = (0, 0, 0)
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0, 0, 0)
cd = bpy.data.cameras.new('silcam'); cd.type = 'ORTHO'
cam = bpy.data.objects.new('silcam', cd); sc.collection.objects.link(cam); sc.camera = cam
for k, (vd, up, c, s) in SIL.items():
    z = -vd.normalized(); x = up.cross(z).normalized(); y = z.cross(x)
    from mathutils import Matrix
    cam.matrix_world = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))
    cam.location = c - vd * 40
    cd.ortho_scale = s; cd.clip_end = 200
    sc.render.filepath = os.path.join(OUT, f'sil_{k}_{TAG}.png')
    bpy.ops.render.render(write_still=True)
print('[outline] silhouettes', TAG, OUT)
