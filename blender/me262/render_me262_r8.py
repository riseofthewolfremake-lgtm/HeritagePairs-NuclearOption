"""Me 262 R8 review renders (study only, written outside the repo): every loadout on the aircraft from four angles, and close-ups of each new
store. Runs on the stores .blend that build_me262_stores.py --blend saves (airframe + the R8 store objects at the origin); nothing is saved.

  blender --background <study>/me262_r8_stores.blend --python-exit-code 1 --python blender/me262/render_me262_r8.py -- --out <dir>
          [--livery <key of assets/textures_me262/me262_liveries.json>] [--kinds pb2,sc250] [--views side,below,closeup,store]

Placement mirrors ME262Build: R4M / PB racks = the C# board + hanger blocks (R4MRackMesh numbers, me262_stores_spec.RACK: board from
rail_z - aft to rail_z + fore) at the r4m hardpoints, 12 rails across 0.78 m (PB 2 on rails 0, 2, 4, 7, 9, 11, PB2_RAIL_SHIFT further
forward); bombs = that bomb's faired pylon at the JSON stations, the bomb's lug lug_below under the pylon top.
--livery puts that livery texture on the airframe skin (r8a review fix 10: the all-grey airframe hid the colour clash); plain colours are
sRGB in the spec and converted to linear here (Unity reads them as sRGB). Wing dihedral / toe of the rack are left out (render only).
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import me262_stores_spec as SS   # noqa: E402
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
LIVERY = argv[argv.index('--livery') + 1] if '--livery' in argv else None
KINDS = argv[argv.index('--kinds') + 1].split(',') if '--kinds' in argv else ['r4m', 'pb2', 'pb3', 'sc250', 'sd250']
VIEWS = argv[argv.index('--views') + 1].split(',') if '--views' in argv else ['front34_below', 'side', 'below', 'rear34_above', 'closeup', 'closeup_side', 'store']
C = json.load(open(os.path.join(REPO, 'assets', 'model_me262', 'me262_contract.json')))
ST = json.load(open(os.path.join(REPO, 'assets', 'model_me262', 'me262_stores.json')))
RK = SS.RACK
RAIL_SPAN, RAIL_Z, HANGER, RACK_BOTTOM, RACK_TOP, RACK_FORE, RACK_AFT = RK['rail_span'], RK['rail_z'], RK['hanger'], RK['bottom'], RK['top'], RK['fore'], RK['aft']


def setup_render(w=960, h=600):
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = 'AgX'
    wd = bpy.data.worlds.new('w'); sc.world = wd
    wd.use_nodes = True
    wd.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.62, 0.62, 1)
    for name, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.5), ('under', (180, 0, 0), 0.9)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e
        # r8e-art: the straight-up 'under' fill casts no shadow (it threw the brace root fittings' shadows UP onto the pylon fillet, dark
        # blobs no game sun can make; the art review of r8e read them as shading faults)
        l.use_shadow = name != 'under'
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.rotation_euler = [math.radians(a) for a in rot]


def gear_down():
    for n, di in C.get('r3', {}).get('doors', {}).items():
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        piv = Vector(di['hinge_p0']); ax = Vector(di['hinge_axis_world']).normalized()
        o.matrix_world = Matrix.Translation(piv) @ Quaternion(ax, math.radians(di['open_deg'])).to_matrix().to_4x4() @ Matrix.Translation(-piv) @ o.matrix_world
    bpy.context.view_layer.update()


def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*SS.srgb_to_linear(rgb), 1)
    return m


STORES = {n: bpy.data.objects[n] for n in ('ME262_pb2_folded', 'ME262_pb3_folded', 'ME262_r4m_folded', 'ME262_pb2_open', 'ME262_pb3_open', 'ME262_r4m_open',
                                           'ME262_sc250', 'ME262_sd250', 'ME262_bomb_pylon_sc250', 'ME262_bomb_pylon_sd250')}
for o in STORES.values():
    o.hide_render = True; o.hide_viewport = True
coll = bpy.data.collections.new('r8_loadout'); sc.collection.children.link(coll)


def place(src, loc):
    o = bpy.data.objects.new(src.name + '_inst', src.data); coll.objects.link(o)
    o.matrix_world = Matrix.Translation(loc)
    return o


def _box(name, lo, hi, m, at):
    me = bpy.data.meshes.new(name)
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.materials.append(m)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.matrix_world = Matrix.Translation(at)
    return o


def board(hp):
    """the C# R4MRackMesh: board (hx = span / 2 + 0.06) + 12 hanger blocks reaching down to the motor top"""
    w = mat('r8_rack_wood', (0.40, 0.29, 0.17))
    hx = RAIL_SPAN / 2 + 0.06
    _box('rack', (-hx, RAIL_Z - RACK_AFT, RACK_BOTTOM), (hx, RAIL_Z + RACK_FORE, RACK_TOP), w, hp)
    axis = RACK_BOTTOM - HANGER - SS.MOTOR['dia'] / 2
    for i in range(12):
        x = -RAIL_SPAN / 2 + RAIL_SPAN * i / 11
        _box('hanger', (x - 0.01, RAIL_Z - RK['strip_half'], axis + SS.MOTOR['dia'] / 2 - 0.002), (x + 0.01, RAIL_Z + RK['strip_half'], RACK_BOTTOM), w, hp)


def load(kind):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if kind in ('r4m', 'pb2', 'pb3'):
        zs = SS.PB2_RAIL_SHIFT if kind == 'pb2' else 0.0
        dia = SS.MOTOR['dia']
        for side in ('L', 'R'):
            hp = bpy.data.objects['r4m_hardpoint_' + side].matrix_world.translation.copy()
            board(hp)
            for i in SS.rail_indices(kind):
                x = -RAIL_SPAN / 2 + RAIL_SPAN * i / 11
                place(STORES[f'ME262_{kind}_folded'], hp + Vector((x, RAIL_Z + zs, RACK_BOTTOM - HANGER - dia / 2)))
    elif kind in ('sc250', 'sd250'):
        for side in ('L', 'R'):
            p = Vector(ST['stations']['bomb_' + side]['blender'])
            place(STORES['ME262_bomb_pylon_' + kind], p)
            place(STORES['ME262_' + kind], p + Vector((0, 0, -ST['hang'][kind]['lug_below'])))
    bpy.context.view_layer.update()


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


def fit(cam, direction, pts, margin, up=Vector((0, 0, 1))):
    d = Vector(direction).normalized(); v = -d
    R = look_rot(v, up).to_matrix(); ax, ay = R.col[0], R.col[1]
    cam.rotation_euler = R.to_euler()
    c = sum(pts, Vector()) / len(pts)
    xs = [(p - c).dot(ax) for p in pts]; ys = [(p - c).dot(ay) for p in pts]
    c = c + ax * (max(xs) + min(xs)) / 2 + ay * (max(ys) + min(ys)) / 2
    w, h = sc.render.resolution_x, sc.render.resolution_y
    if cam.data.type == 'ORTHO':
        cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * w / h) * margin
        cam.location = c + d * 40
        return
    th = math.tan(cam.data.angle_x / 2) / margin; tv = th * h / w
    D = max(max(abs((p - c).dot(ax)) / th - (p - c).dot(v), abs((p - c).dot(ay)) / tv - (p - c).dot(v)) for p in pts)
    cam.location = c - v * D


def pts_of(objs):
    out = []
    for o in objs:
        if o.type == 'MESH' and not o.hide_render:
            out += [o.matrix_world @ vv.co for vv in list(o.data.vertices)[::5]]
    return out


def livery():
    """put a livery texture on the airframe skin material (as render_me262_liveries.py does)"""
    tex = os.path.join(REPO, 'assets', 'textures_me262')
    e = json.load(open(os.path.join(tex, 'me262_liveries.json')))[LIVERY]
    pm = bpy.data.materials['me262_skin']; pm.use_nodes = True; nt = pm.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(os.path.join(tex, e['texture']), check_existing=True)
    nt.links.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 1.0 - 0.5 * float(e.get('glossiness', 0))
    print('[render] livery', LIVERY, e['texture'])


setup_render()
gear_down()
if LIVERY:
    livery()
SUF = f'_{LIVERY}' if LIVERY else ''
airframe = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.name not in STORES]
ANGLES = [('front34_below', (-1.0, 1.0, -0.35), False), ('side', (-1.0, 0.0, -0.3), True), ('below', (0.0, 0.0, -1.0), True), ('rear34_above', (1.0, -1.0, 0.55), False)]
# directions are camera position from the model (Blender: +y nose, +x right wing, +z up); 'side' = the left side from 17 deg below
for kind in KINDS:
    load(kind)
    for an, d, ortho in ANGLES:
        if an not in VIEWS:
            continue
        cam = camera(ortho, 50)
        fit(cam, Vector(d), pts_of(airframe + list(coll.objects)), 1.05, Vector((0, 1, 0)) if an == 'below' else Vector((0, 0, 1)))
        sc.render.filepath = os.path.join(OUT, f'loadout_{kind}_{an}{SUF}.png')
        bpy.ops.render.render(write_still=True)
        print('[render]', kind, an)
    cl = [o for o in coll.objects if (o.matrix_world.translation.x < 0)]
    if 'closeup' in VIEWS:     # the store under the left wing / nose, from the front-left below
        cam = camera(False, 50)
        fit(cam, Vector((-1.0, 1.3, -0.5)), pts_of(cl), 1.25)
        sc.render.filepath = os.path.join(OUT, f'closeup_{kind}{SUF}.png')
        bpy.ops.render.render(write_still=True)
    if 'closeup_side' in VIEWS:   # level from the left, perspective, the store + its pylon / rack filling the frame; the near clip plane
        cam = camera(False, 50)   # starts 0.5 m before the store, so the engine nacelle / gear between camera and store is cut away
        pc = pts_of(cl)
        fit(cam, Vector((-1.0, 0.0, -0.06)), pc, 1.35)
        cam.data.clip_start = max(0.02, min((p - cam.location).length for p in pc) - 0.5)
        sc.render.filepath = os.path.join(OUT, f'closeupside_{kind}{SUF}.png')
        bpy.ops.render.render(write_still=True)
        cam.data.clip_start = 0.02
    if 'under90' in VIEWS and kind in ('pb2', 'pb3', 'r4m'):   # r8a review fix 8: straight from the side at 90 deg, ortho, the left rack only
        cam = camera(True, 50)
        pts = pts_of(cl)
        fit(cam, Vector((-1.0, 0.0, 0.0)), pts, 1.1)
        sc.render.filepath = os.path.join(OUT, f'rack90_{kind}{SUF}.png')
        bpy.ops.render.render(write_still=True)
if 'store' in VIEWS:
    # the stores alone on a plain background (sheet 1): side views at one scale per kind (rockets 1.1 m, bombs + pylon 1.8 m across), and a 3/4 view
    for o in airframe:
        o.hide_render = True
    load('none')
    sc.render.resolution_x, sc.render.resolution_y = 1200, 400
    for n in ('ME262_r4m_open', 'ME262_pb2_open', 'ME262_pb3_open', 'ME262_sc250', 'ME262_sd250', 'ME262_bomb_pylon_sc250'):
        o = place(STORES[n], Vector((0, 0, 0)))
        objs = [o]
        if n in ('ME262_sc250', 'ME262_sd250'):        # the bomb on its pylon, as it hangs
            objs.append(place(STORES['ME262_bomb_pylon_' + n[6:]], Vector((0, 0, ST['hang'][n[6:]]['lug_below']))))
        for side, d in (('side', Vector((-1.0, 0.0, 0.0))), ('34', Vector((-1.0, 0.8, 0.45))), ('34b', Vector((-1.0, -0.9, -0.35)))):
            if side == '34b' and len(objs) == 1:
                continue
            cam = camera(side == 'side', 50)
            pts = pts_of(objs)
            if side == 'side':
                cam.rotation_euler = look_rot(-d, Vector((0, 0, 1)))
                cam.data.ortho_scale = 2.1 if 'sc250' in n or 'sd250' in n or 'pylon' in n else 1.1
                c = Vector([(max(p[i] for p in pts) + min(p[i] for p in pts)) / 2 for i in range(3)]); cam.location = c + d * 20
            else:
                fit(cam, d, pts, 1.15)
            sc.render.filepath = os.path.join(OUT, f'store_{n[6:]}_{side}.png')
            bpy.ops.render.render(write_still=True)
        for x in objs:
            bpy.data.objects.remove(x, do_unlink=True)
print('[render] done')
