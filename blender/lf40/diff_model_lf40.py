"""Which objects of two LF-40 .blend files differ (R7b scope proof: geometry, winding, materials, UVs, transforms; nothing is saved).

  blender --background --factory-startup --python blender/lf40/diff_model_lf40.py -- --old OLD.blend --new NEW.blend --out diff.json
"""
import bpy, sys, json, hashlib
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
OLD, NEW, OUT = (argv[argv.index(k) + 1] for k in ('--old', '--new', '--out'))


def mesh_hash(o):
    me, H = o.data, hashlib.sha256()
    for coll, attr, n, t in ((me.vertices, 'co', 3, np.float32), (me.loops, 'vertex_index', 1, np.int32), (me.polygons, 'loop_start', 1, np.int32),
                             (me.polygons, 'material_index', 1, np.int32)):
        a = np.empty(len(coll) * n, t); coll.foreach_get(attr, a)
        H.update((np.round(a, 6) if t is np.float32 else a).tobytes())
    for u in me.uv_layers:
        a = np.empty(len(me.loops) * 2, np.float32); u.data.foreach_get('uv', a)
        H.update(u.name.encode() + np.round(a, 6).tobytes())
    H.update('|'.join(m.name if m else '' for m in me.materials).encode())
    return H.hexdigest()


def scan(p):
    bpy.ops.wm.open_mainfile(filepath=p)
    out = {}
    for o in bpy.data.objects:
        x = [[round(v, 6) for v in r] for r in o.matrix_world]
        out[o.name] = dict(mesh=mesh_hash(o), faces=len(o.data.polygons), x=x) if o.type == 'MESH' else dict(mesh=None, faces=0, x=x)
    return out


a, b = scan(OLD), scan(NEW)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
res = dict(old_sha=sha(OLD), new_sha=sha(NEW), objects=len(b), only_old=sorted(set(a) - set(b)), only_new=sorted(set(b) - set(a)),
           differ={k: dict(old_faces=a[k]['faces'], new_faces=b[k]['faces'], moved=a[k]['x'] != b[k]['x']) for k in sorted(set(a) & set(b)) if a[k] != b[k]})
json.dump(res, open(OUT, 'w'), indent=1)
print('[diff]', json.dumps(res))
