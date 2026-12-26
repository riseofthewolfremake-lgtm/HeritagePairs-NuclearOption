"""Dump the world-space vertices of every mesh object of a FI-44 blend (read only) for the R4 outline regression (check_fi44_r4.py --pre).

  blender --background <fi44 blend> --python blender/fi44/dump_fi44_geom.py -- --out <file.npz>
"""
import bpy, sys
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
out = argv[argv.index('--out') + 1]
d = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and len(o.data.vertices):
        M = o.matrix_world
        d['v:' + o.name] = np.array([tuple(M @ v.co) for v in o.data.vertices], dtype=np.float64)
np.savez_compressed(out, **d)
print('[fi44 dump]', len(d), 'mesh objects ->', out)
