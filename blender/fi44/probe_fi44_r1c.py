"""FI-44 R1c art probe (read only): measures the R1c items on the built blend and writes a JSON.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/probe_fi44_r1c.py -- --out <json>

Rows: airbrake panels (present, parented to their hinge, livery UVs inside 0..1, free-edge travel at 55 deg, clear of gear / flaps / rack),
lights (present, parents, materials, period lenses gone), port sleeves (no dark material visible from the front of the port), fan tips inside
the duct, internals not visible from outside, fin serial box above the stab-root fairing.
"""
import bpy, sys, json, math, hashlib
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out_path = argv[argv.index('--out') + 1]
O = bpy.data.objects
R = {}


def world_tris(o, mats=None):
    me = o.data; M = o.matrix_world; names = [m.name if m else '' for m in me.materials]
    vs = [M @ v.co for v in me.vertices]
    fs = [list(p.vertices) for p in me.polygons if mats is None or names[p.material_index] in mats]
    return vs, fs


def bvh(objs, mats=None, skip=()):
    VV, FF = [], []
    for o in objs:
        if o.type != 'MESH' or o.name in skip:
            continue
        vs, fs = world_tris(o, mats); b = len(VV); VV += vs; FF += [[b + k for k in f] for f in fs]
    return BVHTree.FromPolygons(VV, FF) if FF else None


vis = [o for o in O if o.type == 'MESH' and not o.hide_render and not o.name.startswith('int_')]

# ---- airbrakes
ab = {}
for L in ('L', 'R'):
    h, p, t = O.get('airbrake_%s_hinge' % L), O.get('airbrake_%s' % L), O.get('airbrake_tray_%s' % L)
    row = dict(hinge=h is not None, panel=p is not None, tray=t is not None)
    if p is not None and h is not None:
        row['panel_parent'] = p.parent.name if p.parent else None
        uv = p.data.uv_layers.active
        us = [d.uv for d in uv.data] if uv else []
        row['uv_in_0_1'] = bool(us) and all(0 <= u.x <= 1 and 0 <= u.y <= 1 for u in us)
        row['mats'] = sorted({m.name for m in p.data.materials if m})
        # free edge travel: aft-most panel vertex, closed vs rotated 55 deg about hinge local x (negative = aft edge out, Blender frame)
        Mh = h.matrix_world
        vs_c = [p.matrix_world @ v.co for v in p.data.vertices]
        rot = Mh @ Matrix.Rotation(math.radians(-55), 4, 'X') @ Mh.inverted()
        aft = min(vs_c, key=lambda q: q.y)
        row['free_edge_move_m'] = round(((rot @ aft) - aft).length, 3)
        row['aft_edge_outward_m'] = round(abs((rot @ aft).x) - abs(aft.x), 3)
        # clearance of the open panel vs gear, flaps, rack, wing (other visible meshes except fuselage parts and its own tray)
        others = [o for o in vis if o.name not in (p.name, t.name if t else '', 'fus_rear', 'fus_tail', 'root', 'fus_nose')
                  and not o.name.startswith('airbrake_')]
        B = bvh(others)
        pts = [rot @ q for q in vs_c]
        dmin = min(B.find_nearest(q)[3] for q in pts)
        row['open_min_clearance_m'] = round(dmin, 3)
        row['open_nearest_part'] = None
    ab[L] = row
R['airbrake'] = ab

# ---- lights
names = ['nav_led_L', 'nav_led_R', 'tail_led', 'beacon_top', 'beacon_bottom'] + \
        ['slimelight_%s_%s' % (k, s) for k in ('leg', 'fus', 'root', 'fin') for s in ('L', 'R')] + ['slimelight_spine']
R['lights'] = {n: (dict(parent=O[n].parent.name if O[n].parent else None, mats=sorted({m.name for m in O[n].data.materials if m}))
                   if n in O else None) for n in names}
R['lights_missing'] = [n for n in names if n not in O]
R['period_lenses_left'] = [n for n in ('nav_light_L', 'nav_light_R', 'tail_light') if n in O]

# ---- port sleeves: rays from in front of each 30 mm port toward the port axis; the first hit must not be a dark material
pp = O['port_plugs']
dark = {'metal_dark', 'inner', 'gun_steel'}   # gun_steel = the old dark port tube wall / trough
Bv = {}
VV, FF, FM = [], [], []
for o in vis:
    me = o.data; M = o.matrix_world; nm = [m.name if m else '' for m in me.materials]; b = len(VV)
    VV += [M @ v.co for v in me.vertices]
    for poly in me.polygons:
        FF.append([b + k for k in poly.vertices]); FM.append((o.name, nm[poly.material_index]))
BALL = BVHTree.FromPolygons(VV, FF)
# sample a ring of rays around each sleeve (sleeve info from the art json)
try:
    art = json.load(open(bpy.path.abspath('//fi44_art_r1.json')))
except Exception:
    art = {}


def find(d, key):
    if isinstance(d, dict):
        for kk, v in d.items():
            if kk == key:
                return v
            r = find(v, key)
            if r is not None:
                return r
    elif isinstance(d, list):
        for v in d:
            r = find(v, key)
            if r is not None:
                return r
    return None


dark_hits = 0; total = 0; per = {}
for k in ('UL', 'UR', 'LL', 'LR'):
    s = find(art, 'sleeve_' + k) or dict(sleeve_r=0.0391, tube_front_y=3.0235)   # before R1c: same rays round the same port tube
    c = O['muzzle_' + k].matrix_world.translation.copy(); r = s['sleeve_r']; yf = s['tube_front_y']
    hits = 0; n = 0
    # oblique look at the tube / sleeve wall (the R1b dark gap showed from the side, not head on): targets on a ring at the sleeve radius,
    # 0..80 mm behind the tube front; each ray comes from 0.5 m out radially and 0.3 m ahead
    for j in range(48):
        a = 2 * math.pi * j / 48
        rad = V((math.cos(a), 0, math.sin(a)))
        for dy in (0.0, 0.02, 0.04, 0.06, 0.08):
            tgt = V((c.x, yf - dy, c.z)) + rad * r
            o_ = tgt + rad * 0.5 + V((0, 0.3, 0))
            d_ = (tgt - o_).normalized()
            h = BALL.ray_cast(o_, d_, 1.0)
            if h[0] is None or (h[0] - tgt).length > 0.03:
                continue                                  # blocked by other skin first: not this port
            n += 1
            if FM[h[2]][1] in dark:
                hits += 1
    per[k] = dict(rays=n, dark_first_hits=hits); dark_hits += hits; total += n
R['ports'] = dict(per_port=per, dark_first_hits=dark_hits, rays=total, sleeve_info_found=find(art, 'sleeve_UL') is not None)

# ---- fan tips inside the duct
fan = {}
for L in ('L', 'R'):
    f = O.get('fan_face_%s' % L)
    if f is None:
        continue
    vs = [f.matrix_world @ v.co for v in f.data.vertices]
    cx = sum(q.x for q in vs) / len(vs); cz = sum(q.z for q in vs) / len(vs)
    fan[L] = round(max(math.hypot(q.x - cx, q.z - cz) for q in vs), 4)
R['fan_max_radius_m'] = fan

# ---- internals visible from outside (sky along any of 26 directions)
dirs = [V((a, b, c)).normalized() for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
intv = {}
for n in ('int_fus_rear', 'int_fus_tail'):
    o = O[n]; M = o.matrix_world; W = [M @ v.co for v in o.data.vertices]; cnt = 0
    for poly in o.data.polygons:
        pts = [W[k] for k in poly.vertices]; c = sum(pts, V((0, 0, 0))) / len(pts)
        if any(BALL.ray_cast(c + d * 1e-4, d, 20.0)[0] is None for d in dirs):
            cnt += 1
    intv[n] = cnt
R['internals_faces_seen_from_outside'] = intv

# (fin serial: checked in the fin_L / fin_R close-ups of the R1c sheet; the box position comes from F.FIN_SERIAL via fi44_schemes.json)
R['blend_sha1'] = hashlib.sha1(open(bpy.data.filepath, 'rb').read()).hexdigest()[:16]
json.dump(R, open(out_path, 'w'), indent=1)
print('[probe r1c]', json.dumps(R)[:3000])
