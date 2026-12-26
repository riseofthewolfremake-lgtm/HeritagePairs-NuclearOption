"""FI-44 R1b art probe (offline, geometry only): the three in-game visual defects of the R1 test, measured by rays on a built blend.

  blender --background <fi44_r1.blend> --python-exit-code 1 --python blender/fi44/probe_fi44_r1b.py -- --out <json> [--tag r1b]

Rows (numbers only; the stub file judges them):
  root_backface   rays from 24 viewpoints round each stab root (above / ahead / behind, both sides) into the root area: first hits on a
                  stab_boss_* face seen from its BACK (back-face culled in game = see-through = the R1 'hole'); count per side
  ports_dark      rays from outside onto each gun-port trough (4 ports x 25 rays, along the skin normal): first hits on the fus_nose dark
                  trough faces (with the empty-slot plugs present); count
  lathe_outward   side faces of the lathed parts (port caps, 57 mm exit fairing, 30 mm barrels): share whose normal points away from the
                  part axis (1.0 = all outward)
  smooth          share of smooth-shaded faces on stab_X_visible
  collar_slot0    first material slot of pack57_collar (must be the airframe paint: ColorableMount skins slot 0 == paint)
"""
import bpy, bmesh, sys, os, json, math, hashlib
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
TAG = argv[argv.index('--tag') + 1] if '--tag' in argv else 'r1b'
O = bpy.data.objects
HIDE = {'stab_L', 'stab_R', 'pack30_barrels'}          # collider sources (no renderer in Unity) and the 30 mm pack (plugs hide with it)


def world_bvh(objs):
    bm = bmesh.new(); owner = []
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        mats = [m.name if m else '' for m in o.data.materials]
        for f in t.faces:
            owner.append((o.name, mats[f.material_index] if mats else ''))
        me = bpy.data.meshes.new('tmp'); t.to_mesh(me); bm.from_mesh(me); bpy.data.meshes.remove(me); t.free()
    bm.faces.ensure_lookup_table()
    return BVHTree.FromBMesh(bm), bm, owner


objs = [o for o in O if o.type == 'MESH' and o.name not in HIDE and not o.hide_render]
B, BM, OWN = world_bvh(objs)
res = dict(tag=TAG, blend=os.path.basename(bpy.data.filepath), blend_sha256=hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest())

# ---------------------------------------------------------------- root back faces
rb = {}
for L, side in (('L', -1), ('R', 1)):
    piv = O['stab_%s_visible' % L].matrix_world.translation
    n = 0; tot = 0
    for az in range(0, 360, 30):
        for el in (15, 40, 70):
            a, e = math.radians(az), math.radians(el)
            cam = piv + V((side * (0.4 + 0.8 * abs(math.cos(a))) * math.cos(e), math.sin(a) * math.cos(e) * 1.4, math.sin(e) * 1.0))
            for dy in np.linspace(-0.55, 0.75, 14):
                for dz in np.linspace(-0.25, 0.35, 7):
                    tgt = V((side * 0.04, piv.y + dy, piv.z + dz))
                    d = (tgt - cam).normalized()
                    h = B.ray_cast(cam, d, 4.0)
                    if h[0] is None:
                        continue
                    tot += 1
                    on, mn = OWN[h[2]]
                    if on.startswith('stab_boss_') and BM.faces[h[2]].normal.dot(d) > 0:
                        n += 1
    rb[L] = dict(backface_hits=n, rays_hit=tot)
res['root_backface'] = rb

# ---------------------------------------------------------------- dark trough seen from outside (empty slot: plugs on)
pd = {}
nose = O['fus_nose']
for k in ('UL', 'UR', 'LL', 'LR'):
    m = O['muzzle_' + k].matrix_world.translation
    n = 0; tot = 0
    for dy in np.linspace(-0.01, 0.30, 25):
        p = V((m.x, m.y + dy, m.z))
        out = V((m.x, 0, m.z - (m.z - 0.10))).normalized()           # roughly the skin normal (from a point inside the nose)
        for tilt in (-0.25, 0.0, 0.25):
            d = -(out + V((0, tilt, 0))).normalized()
            h = B.ray_cast(p - d * 0.5, d, 1.0)
            if h[0] is None:
                continue
            tot += 1
            on, mn = OWN[h[2]]
            if on == 'fus_nose' and mn == 'metal_dark':
                n += 1
    pd[k] = dict(dark_hits=n, rays_hit=tot)
res['ports_dark'] = pd

# ---------------------------------------------------------------- lathe winding (side faces of the lathed parts point away from the axis)
lo = {}
MZ = [O['muzzle_' + k].matrix_world.translation for k in ('UL', 'UR', 'LL', 'LR')]
# (axis points, outer-skin radius band, y window about the axis point): only the outer skin of each lathe is judged (bores face inward)
axes = {'port_plugs': (MZ, (0.012, 0.040), 0.040), 'pack30_barrels': (MZ, (0.0185, 0.030), 0.20),
        'pack57_collar': ([O['pack57_collar'].matrix_world.translation], (0.064, 0.090), 0.30)}
for nm, (pts, band, yw) in axes.items():
    o = O[nm]; Mw = o.matrix_world; N3 = Mw.to_3x3().inverted().transposed()
    good = tot = 0
    for p in o.data.polygons:
        c = Mw @ p.center
        ax = min(pts, key=lambda q: (q.x - c.x) ** 2 + (q.z - c.z) ** 2)
        rad = V((c.x - ax.x, 0, c.z - ax.z))
        if not (band[0] < rad.length < band[1]) or abs(c.y - ax.y) > yw:
            continue
        nw = (N3 @ p.normal).normalized()
        if abs(nw.dot(rad.normalized())) < 0.5:                       # end discs / steps: not judged here
            continue
        tot += 1; good += nw.dot(rad) > 0
    lo[nm] = dict(outward=good, judged=tot, share=round(good / max(tot, 1), 4))
res['lathe_outward'] = lo

# ---------------------------------------------------------------- smoothing + collar slot
res['smooth'] = {n: round(sum(p.use_smooth for p in O[n].data.polygons) / len(O[n].data.polygons), 4) for n in ('stab_L_visible', 'stab_R_visible', 'stab_boss_L')}
res['collar_slot0'] = O['pack57_collar'].data.materials[0].name
res['plugs_mats'] = sorted({m.name for m in O['port_plugs'].data.materials})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, 'w'), indent=1)
print('[fi44 probe]', json.dumps(res))
