"""Me 262 R1 review renders at the reference camera rules (same direction / ortho / lens / margin / fit-to-model rule, 1600 x 1000), so
our images line up with the reference renders of the same file name. The .blend is not saved.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/render_me262.py -- --out <dir> [--only a,b]

Directions are given in the reference axis convention (x nose, y left, z up) and converted here with ref_dir(); closeup boxes are given in
the same convention, pre-scale, and converted with me262_spec.wt_to_ours (numbers only; no file of the reference is opened).
Gear 'up' = legs rotated by their contract retraction about their pivot; hood 'open' = hoodHinge +90 deg about its local X.
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene


def ref_dir(d):
    return Vector((-d[1], d[0], d[2]))


def ref_box(lo, hi):
    a = Vector(S.wt_to_ours(lo)); b = Vector(S.wt_to_ours(hi))
    return [Vector((x, y, z)) for x in (a.x, b.x) for y in (a.y, b.y) for z in (a.z, b.z)]


# (file, ref direction, ortho, lens, margin, up (ref), gear, hood, fit: None = whole model or a ref box (lo, hi))
VIEWS = [
    ('ext_front_gear_down_clean', (1, 0, 0), True, 50, 1.03, None, 'down', 'closed', None),
    ('ext_side_left_gear_down_clean', (0, 1, 0), True, 50, 1.04, None, 'down', 'closed', None),
    ('ext_side_left_stored_clean', (0, 1, 0), True, 50, 1.04, None, 'up', 'closed', None),
    ('ext_top_clean', (0, 0, 1), True, 50, 1.03, (1, 0, 0), 'up', 'closed', None),
    ('ext_bottom_gear_down_r4m24', (0, 0, -1), True, 50, 1.03, (1, 0, 0), 'down', 'closed', None),
    ('ext_34_front_left_gear_down_r4m24', (1.0, 0.95, 0.45), False, 50, 1.08, None, 'down', 'closed', None),
    ('ext_34_rear_right_stored_clean', (-1.0, -0.95, 0.5), False, 50, 1.08, None, 'up', 'closed', None),
    ('ext_34_front_right_canopy_open', (0.9, -1.0, 0.6), False, 50, 1.08, None, 'down', 'open', None),
    ('closeup_main_gear_left', (0.9, 0.9, -0.12), False, 50, 1.1, None, 'down', 'closed', ((-1.3, 0.0, -1.85), (0.7, 1.9, 0.0))),
    ('closeup_nose_gear', (0.6, 1.0, -0.1), False, 50, 1.1, None, 'down', 'closed', ((2.0, -0.4, -1.85), (4.2, 0.4, -0.1))),
    ('closeup_nacelle_left', (1.0, 0.8, 0.2), False, 50, 1.05, None, 'up', 'closed', ((-2.2, 1.5, -1.3), (1.8, 2.9, 0.1))),
    ('closeup_nose_gun_ports_front', (1, 0, 0.05), False, 50, 1.1, None, 'up', 'closed', ((2.9, -0.6, -0.45), (3.6, 0.6, 0.6))),
    ('extra_gear_up_bottom', (0, 0, -1), True, 50, 1.03, (1, 0, 0), 'up', 'closed', None),
    ('extra_gear_half_34', (0.9, 0.9, -0.3), False, 50, 1.1, None, 'half', 'closed', ((-1.3, -1.9, -1.85), (4.2, 1.9, 0.0))),
    # R3: the remaining reference angles (same camera rules) + R3 close-ups
    ('ext_34_front_left_landing_config', (0.8, 1.0, 0.25), False, 50, 1.08, None, 'landing', 'closed', None),
    ('closeup_nose_gun_ports', (1.0, 0.55, 0.25), False, 50, 1.05, None, 'up', 'closed', ((1.7, -0.55, -0.35), (3.6, 0.55, 0.65))),
    ('closeup_r4m_rack24_left', (0.8, 0.6, -0.5), False, 50, 1.1, None, 'up', 'closed', ((-1.3, 3.2, -0.6), (0.6, 4.8, 0.1))),
    ('closeup_r4m_rack24_left_front', (1.0, 0.35, -0.3), False, 50, 1.15, None, 'up', 'closed', ((-1.0, 2.6, -0.5), (0.6, 3.9, 0.1))),
    ('cockpit_model_34_view', 'look', ((3.0, 3.2, 2.2), (-0.6, 0, 0.3)), 30, None, None, 'up', 'closed', None),
    ('cockpit_top_down_no_canopy', 'look', ((-0.3, 0, 3.407), (-0.3, 0, 0)), 30, None, (1, 0, 0), 'up', 'open', None),
    ('r3_nacelle_intake_close', (1.0, 0.25, 0.05), False, 50, 1.1, None, 'up', 'closed', ((1.2, 1.8, -1.1), (1.75, 2.6, -0.35))),
    ('r3_nacelle_exhaust_close', (-1.0, 0.35, 0.1), False, 50, 1.1, None, 'up', 'closed', ((-2.3, 1.85, -1.0), (-1.5, 2.55, -0.4))),
    ('r3_flaps_down_rear', (-1.0, 0.6, 0.35), False, 50, 1.05, None, 'landing', 'closed', ((-1.8, 0.4, -0.9), (0.0, 4.5, 0.0))),
    ('r3_main_well_doors_open', (0.2, 0.6, -1.0), False, 50, 1.1, None, 'down', 'closed', ((-1.0, -1.0, -1.0), (0.6, 1.0, -0.3))),
    ('r3_tail_controls', (-1.0, 0.8, 0.4), False, 50, 1.08, None, 'up', 'closed', ((-5.5, -1.9, -0.2), (-3.9, 1.9, 2.0))),
    # R3a review views: windscreen / canopy side + front, open hood from the front, nose bay door from the left, intake head-on, wells from below
    ('r3a_canopy_side', (0, 1, 0.05), False, 50, 1.1, None, 'up', 'closed', ((-1.6, -0.5, 0.3), (0.9, 0.5, 1.2))),
    ('r3a_canopy_front_34', (1.0, 0.6, 0.35), False, 50, 1.1, None, 'up', 'closed', ((-1.6, -0.5, 0.3), (0.9, 0.5, 1.2))),
    ('r3a_canopy_open_front', (1, 0, 0.1), False, 50, 1.1, None, 'up', 'open', ((-1.6, -1.6, -0.2), (0.9, 1.0, 1.4))),
    ('r3a_nose_door_left', (0.0, 1.0, -0.15), False, 50, 1.1, None, 'down', 'closed', ((1.4, -0.4, -1.85), (4.2, 0.4, 0.0))),
    ('r3a_intake_front', (1.0, 0.0, 0.0), False, 50, 1.15, None, 'up', 'closed', ((1.9, 1.7, -1.1), (2.1, 2.7, -0.35))),
    ('r3a_main_wells_below', (0.0, 0.0, -1.0), False, 50, 1.1, (1, 0, 0), 'down', 'closed', ((-1.0, -1.4, -1.0), (0.6, 1.4, -0.3))),
]


def setup_render():
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.62, 0.62, 1)
    for name, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.5), ('under', (180, 0, 0), 0.6)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.rotation_euler = [math.radians(a) for a in rot]


REST = {}


def remember(o):
    if o.name not in REST:
        REST[o.name] = o.matrix_world.copy()


C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'me262_contract.json')))


def rot_about(piv, ax, deg):
    return Matrix.Translation(piv) @ Quaternion(Vector(ax).normalized(), math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-piv)


def set_state(gear, hood):
    flaps = gear == 'landing'
    gear = 'down' if flaps else gear
    for n, ci in C['controls'].items():                       # flaps 37 deg TE down (ME262Build FlapVisualDeg) in the landing pose
        if not n.startswith('flap_'):
            continue
        o = bpy.data.objects[n]; remember(o)
        p0, p1 = Vector(ci['hinge_p0']), Vector(ci['hinge_p1']); ax = (p1 - p0).normalized()
        cen = REST[n] @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices))
        a = 37.0 if (rot_about(p0, ax, 37.0) @ cen).z < (rot_about(p0, ax, -37.0) @ cen).z else -37.0
        o.matrix_world = (rot_about(p0, ax, a) if flaps else Matrix.Identity(4)) @ REST[n]
    f = {'down': 0.0, 'up': 1.0, 'half': 0.5}[gear]
    for n, di in C.get('r3', {}).get('doors', {}).items():   # doors open while the gear is out (stock: open first, close after)
        o = bpy.data.objects[n]; remember(o)
        o.matrix_world = rot_about(Vector(di['hinge_p0']), di['hinge_axis_world'], di['open_deg'] * (1.0 if f < 1.0 else 0.0)) @ REST[n]
    for n in ('gear_main_L_leg', 'gear_main_R_leg', 'gear_nose_leg'):
        o = bpy.data.objects[n]; remember(o)
        info = json.loads(o['b25_info'])
        piv = Vector(info['pivot']); ax = Vector(info['retract_axis_world']).normalized()
        R = Matrix.Translation(piv) @ Quaternion(ax, math.radians(info['retract_deg'] * f)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
        o.matrix_world = R @ REST[n]
    h = bpy.data.objects['hoodHinge']; remember(h)
    a = math.radians(90.0 if hood == 'open' else 0.0)
    h.matrix_world = REST['hoodHinge'] @ Matrix.Rotation(a, 4, 'X')
    bpy.context.view_layer.update()


def look_rot(view, up):
    z = -Vector(view).normalized()
    y = Vector(up); y = (y - z * y.dot(z)).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_euler()


def world_pts(objs):
    pts = []
    for o in objs:
        if o.type != 'MESH' or o.hide_render:
            continue
        pts += [o.matrix_world @ v.co for v in list(o.data.vertices)[::3]]
    return pts


def fit(cam, direction, pts, margin, up_hint):
    d = Vector(direction).normalized(); v = -d
    eul = look_rot(v, up_hint or Vector((0, 0, 1)))
    R = eul.to_matrix(); ax, ay = R.col[0], R.col[1]
    c = sum(pts, Vector()) / len(pts)
    w, h = sc.render.resolution_x, sc.render.resolution_y
    xs = [(p - c).dot(ax) for p in pts]; ys = [(p - c).dot(ay) for p in pts]
    c = c + ax * (max(xs) + min(xs)) / 2 + ay * (max(ys) + min(ys)) / 2
    cam.rotation_euler = eul
    if cam.data.type == 'ORTHO':
        cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * w / h) * margin
        cam.location = c + d * 40
        return
    th = math.tan(cam.data.angle_x / 2) / margin; tv = th * h / w
    D = 0.0
    for p in pts:
        r = p - c; f = r.dot(v)
        D = max(D, abs(r.dot(ax)) / th - f, abs(r.dot(ay)) / tv - f)
    cam.location = c - v * D
    tan_h = math.tan(cam.data.angle_x / 2); tan_v = tan_h * h / w
    for _ in range(8):
        Minv = (Matrix.Translation(cam.location) @ R.to_4x4()).inverted()
        X, Y = [], []
        for p in pts:
            q = Minv @ p
            X.append(q.x / -q.z / (2 * tan_h) + 0.5); Y.append(q.y / -q.z / (2 * tan_v) + 0.5)
        dist = (c - cam.location).dot(v)
        dx, dy = (min(X) + max(X)) / 2 - 0.5, (min(Y) + max(Y)) / 2 - 0.5
        size = max(max(X) - min(X), max(Y) - min(Y))
        cam.location = cam.location + ax * dx * 2 * dist * tan_h + ay * dy * 2 * dist * tan_v
        cam.location = cam.location + v * dist * (1 - size * margin)


def camera(ortho, lens):
    cam = bpy.data.objects.get('rcam')
    if cam is None:
        cam = bpy.data.objects.new('rcam', bpy.data.cameras.new('rcam')); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start, cam.data.clip_end = 0.02, 200
    sc.camera = cam
    return cam


setup_render()
only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
for name, d, ortho, lens, margin, up, gear, hood, box in VIEWS:
    if only and name not in only:
        continue
    set_state(gear, hood)
    if d == 'look':                                           # explicit camera (cockpit views): ortho = (location, target) in the ref frame
        cam = camera(False, lens)
        loc, tgt = Vector(S.wt_to_ours(ortho[0])), Vector(S.wt_to_ours(ortho[1]))
        cam.location = loc
        cam.rotation_euler = look_rot(tgt - loc, ref_dir(up) if up else Vector((0, 0, 1)))
    else:
        cam = camera(ortho, lens)
        pts = ref_box(*box) if box else world_pts(meshes)
        fit(cam, ref_dir(d), pts, margin, ref_dir(up) if up else None)
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', name)
set_state('down', 'closed')
