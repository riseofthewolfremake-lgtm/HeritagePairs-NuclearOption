"""Me 262 R5 review renders: break-up (exploded parts, gear with its wing, seam bands, internals at every break end), break-end close-ups
with the neighbour part hidden, and x-ray views (skin + inner skin translucent) of the internals. The .blend is not saved.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/render_me262_r5.py -- --out <dir> [--only a,b]

Coordinates are ours (x right, y nose, z up, pre-scale x S.K in the blend). Output is review material only (outside the repo).
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
sc = bpy.context.scene
C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'me262_contract.json')))
PARENTS = C['parents']
PARTS = list(C['aeroparts'])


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


REST = {o.name: o.matrix_world.copy() for o in bpy.data.objects}


def restore():
    for o in bpy.data.objects:
        o.hide_render = False
    order = sorted(bpy.data.objects, key=lambda o: len(list(iter_parents(o))))
    for o in order:
        if o.name in REST:
            o.matrix_world = REST[o.name]
            bpy.context.view_layer.update()


def iter_parents(o):
    p = o.parent
    while p is not None:
        yield p
        p = p.parent


def depth(n):
    d = 0
    while n in PARENTS and PARENTS[n] in PARENTS:
        n = PARENTS[n]; d += 1
    return d


def explode(k=1.0):
    off = {'fus_nose': (0, 1.0, 0), 'fus_rear': (0, -1.0, 0), 'fus_tail': (0, -0.9, 0.05), 'rudder': (0, -0.35, 0.15),
           'wing_inner': (1.1, 0, 0), 'nacelle': (0, 0.0, -0.75), 'wing_outer': (1.0, 0, 0), 'wing_tip': (0.7, 0, 0), 'aileron': (0.0, -0.35, 0.0),
           'flap_in': (0.0, -0.4, -0.1), 'flap_out': (0.0, -0.4, -0.1), 'stab': (0.6, 0, 0), 'elevator': (0, -0.35, 0)}
    for n in sorted(PARTS, key=depth):
        if n == 'root':
            continue
        base = n[:-2] if n.endswith(('_L', '_R')) else n
        if base not in off:
            continue
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        v = Vector(off[base]) * k * S.K
        if n.endswith('_L'):
            v.x = -v.x
        o.matrix_world = Matrix.Translation(v) @ o.matrix_world
        bpy.context.view_layer.update()


def hide_part(n):
    """hide one part with everything it owns, but not the parts parented under it (they stay, as after a break)."""
    o = bpy.data.objects.get(n)
    if o is None:
        return
    stack = [o]
    while stack:
        q = stack.pop()
        q.hide_render = True
        stack += [c for c in q.children if c.name not in PARTS]


def plain_colours():
    """render look only (not saved): materials whose node colour was never set (R5 structure / tank) take their viewport colour, as Unity's
    PlainMats do in the game."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name not in ('structure', 'tank'):
            continue
        b = next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
        if b is not None and not b.inputs['Base Color'].links:
            c = m.diffuse_color
            b.inputs['Base Color'].default_value = tuple(((q / 12.92) if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4) for q in c[:3]) + (1,)
            b.inputs['Roughness'].default_value = 0.7


XRAY = {}


def xray(on, alpha=0.10):
    for mn in ('me262_skin', 'inner'):
        m = bpy.data.materials.get(mn)
        if m is None or not m.use_nodes:
            continue
        p = next((nd for nd in m.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
        if p is None:
            continue
        if mn not in XRAY:
            XRAY[mn] = (p.inputs['Alpha'].default_value, getattr(m, 'surface_render_method', None), getattr(m, 'blend_method', None))
        p.inputs['Alpha'].default_value = alpha if on else XRAY[mn][0]
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'BLENDED' if on else XRAY[mn][1]
        elif hasattr(m, 'blend_method'):
            m.blend_method = 'BLEND' if on else XRAY[mn][2]
        if hasattr(m, 'use_transparency_overlap'):
            m.use_transparency_overlap = True


def look_rot(view, up):
    z = -Vector(view).normalized()
    y = Vector(up); y = (y - z * y.dot(z)).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_euler()


def camera(ortho, lens=50):
    cam = bpy.data.objects.get('rcam')
    if cam is None:
        cam = bpy.data.objects.new('rcam', bpy.data.cameras.new('rcam')); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    cam.data.lens = lens; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36
    cam.data.clip_start, cam.data.clip_end = 0.02, 200
    sc.camera = cam
    return cam


def fit(cam, d, pts, margin=1.08, up=(0, 0, 1)):
    d = Vector(d).normalized(); v = -d
    eul = look_rot(v, Vector(up))
    R = eul.to_matrix(); ax, ay = R.col[0], R.col[1]
    c = sum(pts, Vector()) / len(pts)
    w, h = sc.render.resolution_x, sc.render.resolution_y
    xs = [(p - c).dot(ax) for p in pts]; ys = [(p - c).dot(ay) for p in pts]
    c = c + ax * (max(xs) + min(xs)) / 2 + ay * (max(ys) + min(ys)) / 2
    cam.rotation_euler = eul
    span = max(max(xs) - min(xs), (max(ys) - min(ys)) * w / h) * margin
    if cam.data.type == 'ORTHO':
        cam.data.ortho_scale = span
        cam.location = c + d * 40
    else:
        dist = span / 2 / math.tan(cam.data.angle_x / 2) + max((p - c).dot(d) for p in pts)
        cam.location = c + d * dist


def pts_of(objs):
    out = []
    for o in objs:
        if o.type == 'MESH' and not o.hide_render:
            out += [o.matrix_world @ v.co for v in list(o.data.vertices)[::5]]
    return out


def box(lo, hi):
    k = S.K
    return [Vector((x * k, y * k, z * k)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


# (name, setup, camera dir (ours, target -> camera), ortho, fit: None = all visible / box (lo, hi) pre-scale, up)
VIEWS = [
    ('r5_breakup_34_front_left', dict(explode=1.0), (-1.0, 1.0, 0.7), False, None, (0, 0, 1)),
    ('r5_breakup_34_rear_right', dict(explode=1.0), (1.0, -1.0, 0.6), False, None, (0, 0, 1)),
    ('r5_breakup_below_34', dict(explode=1.0), (-0.8, 0.6, -0.7), False, None, (0, 0, 1)),
    ('r5_breakup_top', dict(explode=1.0), (0, 0, 1), True, None, (0, 1, 0)),
    ('r5_xray_side_left', dict(xray=True), (-1, 0, 0), True, None, (0, 0, 1)),
    ('r5_xray_top', dict(xray=True), (0, 0, 1), True, None, (0, 1, 0)),
    ('r5_xray_34_front_left', dict(xray=True), (-1.0, 0.9, 0.6), False, None, (0, 0, 1)),
    ('r5_xray_nacelle_left', dict(xray=True), (-1.0, 0.5, 0.35), False, ((-2.8, -1.6, -1.15), (-1.5, 1.7, 0.05)), (0, 0, 1)),
    ('r5_break_root_front_end', dict(hide=['fus_nose']), (-0.45, 1.0, 0.35), False, ((-0.75, 0.6, -0.65), (0.75, 1.6, 0.8)), (0, 0, 1)),
    ('r5_break_nose_aft_end', dict(hide=['root']), (0.5, -1.0, 0.3), False, ((-0.6, 1.3, -0.6), (0.6, 2.4, 0.6)), (0, 0, 1)),
    ('r5_break_root_wing_end_left', dict(hide=['wing_inner_L']), (-1.0, 0.35, 0.2), False, ((-1.2, -1.3, -0.65), (-0.6, 1.0, 0.5)), (0, 0, 1)),
    ('r5_break_wing_inner_root_end_left', dict(hide=['root']), (1.0, 0.3, 0.25), False, ((-1.2, -1.3, -0.7), (-0.7, 1.0, 0.3)), (0, 0, 1)),
    ('r5_break_wing_inner_out_end_left', dict(hide=['wing_outer_L']), (-1.0, 0.4, 0.3), False, ((-3.0, -1.4, -1.3), (-2.4, 0.9, 0.3)), (0, 0, 1)),
    ('r5_break_wing_outer_root_end_left', dict(hide=['wing_inner_L']), (1.0, 0.4, 0.3), False, ((-3.0, -1.5, -0.3), (-2.5, 0.4, 0.2)), (0, 0, 1)),
    ('r5_break_rear_aft_end', dict(hide=['fus_tail']), (0.4, -1.0, 0.3), False, ((-0.5, -4.6, -0.5), (0.5, -3.8, 0.6)), (0, 0, 1)),
    ('r5_break_root_aft_end', dict(hide=['fus_rear']), (0.45, -1.0, 0.35), False, ((-0.6, -2.4, -0.6), (0.6, -1.4, 0.8)), (0, 0, 1)),
    ('r5_break_tail_front_end', dict(hide=['fus_rear', 'root']), (0.4, 1.0, 0.3), False, ((-0.5, -4.8, -0.3), (0.5, -4.1, 0.9)), (0, 0, 1)),
]

setup_render()
plain_colours()
for name, setup, d, ortho, fitbox, up in VIEWS:
    if only and name not in only:
        continue
    restore(); xray(False)
    if setup.get('explode'):
        explode(setup['explode'])
    for n in setup.get('hide', []):
        hide_part(n)
    if setup.get('xray'):
        xray(True)
    cam = camera(ortho, 50)
    pts = box(*fitbox) if fitbox else pts_of([o for o in bpy.data.objects if o.type == 'MESH'])
    fit(cam, d, pts, 1.08 if fitbox is None else 1.02, up)
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', name)
restore(); xray(False)
