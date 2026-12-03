"""LF-40 R2: signed blade-to-cowl clearance of a prop row swept a full turn (read only; any of the A6M2 / LF-40 blends).

  blender --background <blend> --python blender/lf40/measure_bladelip_lf40.py -- --out <json> [--hub prop_hub|prop_hub_aft] [--blades prop_blade_|prop_blade_aft_]

For every blade vertex inside r 0.75 at 72 positions (5 deg) about the hub axis: if the vertex lies BEHIND the first fus_engine surface on
its own fore-aft line (a ray from ahead along -y), the clearance is minus that depth (the blade is through the cowl); otherwise it is the
nearest distance to fus_engine. Also the per-radius table (cowl front y vs blade swept min y). The R0 study used the unsigned nearest
distance, which reads a blade through the lip as ~0 mm; this is the measure the R2 gate uses (check_lf40_model.py, same rule).
"""
import bpy, sys, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[argv.index('--out') + 1]
HUB = argv[argv.index('--hub') + 1] if '--hub' in argv else ('prop_hub_aft' if 'prop_hub_aft' in bpy.data.objects else 'prop_hub')
BL = argv[argv.index('--blades') + 1] if '--blades' in argv else ('prop_blade_aft_' if 'prop_blade_aft_0' in bpy.data.objects else 'prop_blade_')
O = bpy.data.objects
e = O['fus_engine']; e.data.calc_loop_triangles()
EB = BVHTree.FromPolygons([e.matrix_world @ v.co for v in e.data.vertices], [tuple(t.vertices) for t in e.data.loop_triangles])
hub = O[HUB].matrix_world.translation.copy()
best, at, worst_pen = 9.0, None, 0.0
rows = {}
for k in range(3):
    b = O[f'{BL}{k}']
    vs = [b.matrix_world @ v.co for v in b.data.vertices]
    vs = [v for v in vs if math.hypot(v.x - hub.x, v.z - hub.z) < 0.75]
    for s in range(72):
        Rm = Matrix.Translation(hub) @ Matrix.Rotation(math.radians(5 * s), 4, 'Y') @ Matrix.Translation(-hub)
        for v in vs:
            q = Rm @ v
            h = EB.ray_cast(Vector((q.x, 3.5, q.z)), Vector((0, -1, 0)), 4.0)
            d = -(h[0].y - q.y) if (h[0] is not None and h[0].y > q.y) else EB.find_nearest(q)[3]
            r = round(math.hypot(q.x - hub.x, q.z - hub.z), 2)
            rows[r] = min(rows.get(r, 9.0), d)
            if d < best:
                best, at = d, dict(blade=b.name, turn_deg=5 * s, r=round(r, 3), y=round(q.y, 4))
res = dict(blend=bpy.data.filepath, hub=HUB, hub_y=round(hub.y, 4), min_clearance_mm=round(best * 1000, 2), at=at,
           per_radius_mm={f'{r:.2f}': round(d * 1000, 1) for r, d in sorted(rows.items()) if d < 0.05})
json.dump(res, open(OUT, 'w'), indent=1)
print('[bladelip]', json.dumps(res)[:600])
