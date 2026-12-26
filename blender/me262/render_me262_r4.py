"""Me 262 R4 cockpit review renders: the four cockpit camera rules of the reference set (pilot eye forward 16 mm, pilot eye panel 20 mm,
left / right console 18 mm; 1600 x 1000, 36 mm sensor; numbers only, no reference file is opened) plus R4 close-ups with the movers posed:
stick at full travel (forward, back, and the four diagonals), throttles at 0 and 100 %, the Revi, the slats out, the gear lamps.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/render_me262_r4.py -- --out <dir> [--only a,b]

Poses use the Unity rules converted to Blender (right-handed): a Unity +deg about local X is a Blender -deg about the same axis
(Cockpit.Throttle localEulerAngles.x = throttle x 40, Cockpit.Joystick (pitch x 14, 0, -roll x 14), slats: plugin pose). The .blend is
not saved.
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
SUFFIX = argv[argv.index('--suffix') + 1] if '--suffix' in argv else ''          # R4a: '_fix' render set beside the R4 one
sc = bpy.context.scene
C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'me262_contract.json')))
EYE_REF = (S.EYE[1], -S.EYE[0], S.EYE[2])          # ours -> reference frame (x fwd, y left, z up), pre-scale
if '--refcam' in argv:
    # R4a: the reference cockpit renders stand at the reference's own head position, 74 mm RIGHT of the centreline (its y -0.074); our eye is
    # on the centreline (design C8). --refcam moves only the CAMERA there, so a side-by-side compares like with like (the sight then reads
    # where the reference shows it). Numbers only; no reference file is opened.
    EYE_REF = (S.EYE[1], -S.EYE[0] - 0.074, S.EYE[2])


def ref_pt(off):
    return Vector(S.wt_to_ours(tuple(EYE_REF[i] + off[i] for i in range(3))))


def setup():
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.66, 0.72, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.4
    for name, rot, e in (('key', (35, 0, 160), 3.0), ('fill', (60, 0, -30), 1.0)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.rotation_euler = [math.radians(a) for a in rot]


def look_rot(view, up=Vector((0, 0, 1))):
    z = -Vector(view).normalized()
    y = (up - z * up.dot(z)).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_euler()


def camera(loc, tgt, lens):
    cam = bpy.data.objects.get('rcam') or bpy.data.objects.new('rcam', bpy.data.cameras.new('rcam'))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO' if lens < 0 else 'PERSP'          # R4a: lens < 0 = orthographic, scale -lens (m, pre-scale x K)
    if lens < 0:
        cam.data.ortho_scale = -lens * S.K
    else:
        cam.data.lens = lens
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start, cam.data.clip_end = 0.01, 200
    cam.location = loc; cam.rotation_euler = look_rot(tgt - loc)
    sc.camera = cam


REST = {}


def pose(name, M_local):
    """set object `name` to rest x M_local (rotation in its own local frame about its origin)."""
    o = bpy.data.objects[name]
    if name not in REST:
        REST[name] = o.matrix_local.copy()
    o.matrix_local = REST[name] @ M_local


def reset():
    for n, m in REST.items():
        bpy.data.objects[n].matrix_local = m


def unity_euler(x, y, z):
    """Unity localEulerAngles (deg) -> Blender local rotation matrix: Unity (x right, y up, z fwd; left-handed) = Blender (x, z, y);
    a Unity +deg about an axis = Blender -deg about the same physical axis. Unity order Z, X, Y (applied z first)."""
    Rx = Matrix.Rotation(math.radians(-x), 4, 'X')
    Ry = Matrix.Rotation(math.radians(-y), 4, 'Z')
    Rz = Matrix.Rotation(math.radians(-z), 4, 'Y')
    return Ry @ Rx @ Rz


def stick(pitch, roll):
    pose('ck_stick', unity_euler(pitch * 14.0, 0.0, -roll * 14.0))


def throttle(t):
    pose('ck_throttles', unity_euler(t * 40.0, 0.0, 0.0))


def slats(k):
    for n, info in C.get('r4', {}).get('slats', {}).items():
        d = math.radians(info['dip_deg'])
        # Unity local (0, -sin d, cos d) = Blender local (0, cos d, -sin d)
        T = Matrix.Translation(Vector((0, math.cos(d), -math.sin(d))) * info['travel'] * k)
        pose(n, T @ Matrix.Rotation(math.radians(-info['deg'] * k), 4, 'X'))


def lamps(on):
    for o in bpy.data.objects:
        if o.name.startswith('gauge_lamp_') and o.name.endswith('_on'):
            o.hide_render = not on(o.name)


VIEWS = [
    # name, camera (ref offsets from the eye: loc, target), lens, setup
    ('cockpit_pilot_eye_forward', ((0, 0, 0), (1, 0, -0.18)), 16, None),
    ('cockpit_pilot_eye_panel', ((0, 0, 0), (1, 0, -0.55)), 20, None),
    ('cockpit_left_console', ((0.05, 0.02, -0.02), (0.35, 0.6, -0.55)), 18, None),
    ('cockpit_right_console', ((0.05, -0.02, -0.02), (0.35, -0.6, -0.55)), 18, None),
    ('r4_stick_full_fwd', ((0.05, -0.24, -0.12), (0.45, 0.02, -0.58)), 18, lambda: stick(1, 0)),
    ('r4_stick_full_back', ((0.05, -0.24, -0.12), (0.45, 0.02, -0.58)), 18, lambda: stick(-1, 0)),
    ('r4_stick_diag_fwd_left', ((0.0, 0.0, 0.05), (0.5, 0.0, -0.6)), 20, lambda: stick(0.7071, -0.7071)),
    ('r4_stick_diag_back_right', ((0.0, 0.0, 0.05), (0.5, 0.0, -0.6)), 20, lambda: stick(-0.7071, 0.7071)),
    ('r4_throttle_0', ((0.10, -0.10, -0.15), (0.25, 0.33, -0.55)), 24, lambda: throttle(0.0)),
    ('r4_throttle_100', ((0.10, -0.10, -0.15), (0.25, 0.33, -0.55)), 24, lambda: throttle(1.0)),
    ('r4_revi', ((0.30, 0.10, 0.02), (0.68, -0.073, -0.0)), 35, None),
    ('r4_revi_side', ((0.55, 0.30, 0.05), (0.68, -0.073, -0.04)), 30, None),
    ('r4_lamps_down', ((0.35, 0.05, -0.30), (0.75, 0.15, -0.58)), 30, lambda: lamps(lambda n: n.endswith('green_on'))),
    ('r4_tac_and_lower_panel', ((0.25, -0.02, -0.25), (0.75, -0.08, -0.62)), 28, None),
    # R4a (review items 3 / 11): side views of the stick at full forward and the forward diagonals (camera low on the right, looking across
    # the cockpit at the panel face), the seat from the front-above and from the side
    ('r4a_stick_side_fwd', ((0.30, -0.33, -0.40), (0.50, 0.30, -0.45)), 16, lambda: stick(1, 0)),
    ('r4a_stick_side_fwd_left', ((0.30, -0.33, -0.40), (0.50, 0.30, -0.45)), 16, lambda: stick(0.7071, -0.7071)),
    ('r4a_stick_side_fwd_right', ((0.30, -0.33, -0.40), (0.50, 0.30, -0.45)), 16, lambda: stick(0.7071, 0.7071)),
    # true side profile (orthographic, camera inside the right console line looking left): grip vs panel face at full forward / diagonals
    ('r4a_stick_profile_fwd', ((0.48, -0.25, -0.42), (0.48, 0.75, -0.42)), -0.95, lambda: stick(1, 0)),
    ('r4a_stick_profile_fwd_left', ((0.48, -0.25, -0.42), (0.48, 0.75, -0.42)), -0.95, lambda: stick(0.7071, -0.7071)),
    ('r4a_stick_profile_fwd_right', ((0.48, -0.25, -0.42), (0.48, 0.75, -0.42)), -0.95, lambda: stick(0.7071, 0.7071)),
    ('r4a_seat_front', ((0.55, 0.0, 0.05), (-0.30, 0.0, -0.45)), 18, None),
    ('r4a_seat_side', ((0.05, -0.30, -0.02), (-0.35, 0.10, -0.50)), 16, None),
    ('r4a_weapons_box', ((0.35, 0.0, -0.30), (0.75, 0.01, -0.68)), 30, None),
    ('r4a_gear_group', ((0.25, 0.10, -0.25), (0.50, 0.30, -0.50)), 30, lambda: lamps(lambda n: n.endswith('green_on'))),
    ('r4a_fuse_strips', ((0.20, 0.0, -0.25), (0.55, -0.35, -0.50)), 24, None),
]
EXT = [
    ('r4_slats_out_34', (1.0, 0.95, 0.45), lambda: slats(1.0)),
    ('r4_slats_in_34', (1.0, 0.95, 0.45), lambda: slats(0.0)),
    ('r4_slat_left_close', (0.9, 0.6, 0.25), lambda: slats(1.0)),
]

setup()
for name, (lo, tg), lens, fn in VIEWS:
    if only and name not in only:
        continue
    reset(); lamps(lambda n: n.endswith('red_on') and False)
    if fn:
        fn()
    bpy.context.view_layer.update()
    camera(ref_pt(lo), ref_pt(tg), lens)
    sc.render.filepath = os.path.join(OUT, name + SUFFIX + '.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', name)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for name, d, fn in EXT:
    if only and name not in only:
        continue
    reset(); fn(); bpy.context.view_layer.update()
    if 'close' in name:
        c = bpy.data.objects['slat_out1_L'].matrix_world.translation
        dv = Vector((-d[1], d[0], d[2])).normalized()
        camera(c + dv * 3.2, c, 50)
    else:
        dv = Vector((-d[1], d[0], d[2])).normalized()
        camera(dv * 17.0, Vector((0, 0.5, 0)), 50)
    sc.render.filepath = os.path.join(OUT, name + SUFFIX + '.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', name)
