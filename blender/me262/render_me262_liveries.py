"""Me 262 R6 livery review renders: every livery of <tex>/me262_liveries.json on the model (side, top, 3/4 front-left, underside), the
R4M racks as a simple render proxy (wood rack, dark rockets with a red band; the real racks are built in Unity), and optional stock
colour cards rendered in the SAME scene, lights and view transform (a flat card facing the side camera, textured with a stock livery
texture the caller passes from the user's own dump). The .blend is not saved.

  blender --background <me262.blend> --python-exit-code 1 --python blender/me262/render_me262_liveries.py -- --out <dir> [--tex <dir>]
          [--stock <dir with stock *_b_1024.png>] [--views side,top,q34,under,fin,q34r,q34fr,nose] [--only key,key] [--vt AgX|Standard]

Then: python blender/me262/compose_me262_liveries.py --renders <dir> --tex <dir> --sheet <png>
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
TEX = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures_me262')
STOCK = os.path.abspath(argv[argv.index('--stock') + 1]) if '--stock' in argv else None
VIEWS = argv[argv.index('--views') + 1].split(',') if '--views' in argv else ['side', 'top', 'q34', 'under']
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
VT = argv[argv.index('--vt') + 1] if '--vt' in argv else 'AgX'          # r5r6i: 'Standard' for photo comparison sheets
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
K = S.K
# stock texture per faction row (the source of each row's colours, design 7)
STOCK_SRC = {'bdf_temperate': 'CAS1_skin_BDF_temperate_camo_b_1024.png', 'bdf_mattegrey': 'CAS1_skin_BDF_matte_gray_b_1024.png',
             'bdf_navy': 'VTOLTrainer1_skin_navy_gray_b_1024.png', 'pala_desert': 'SmallFighter1_skin_PALA_desert_b_1024.png',
             'pala_matteblack': 'VTOLTrainer1_skin_matte_black_b_1024.png', 'pala_navy': 'FastBomber1_skin_navy_splinter_b_1024.png'}


def setup_render():
    eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in eng else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1200, 750
    sc.render.film_transparent = False
    sc.view_settings.view_transform = VT
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.62, 0.62, 1)
    for name, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.5), ('under', (180, 0, 0), 0.6)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.rotation_euler = [math.radians(a) for a in rot]


def mat(name, rgb, rough=0.7):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m


def box(name, lo, hi, m):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
    bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


def rack_proxy():
    """render proxy for the two R4M racks of 12 (design 6.2; built in Unity, not in the .blend)"""
    wood, rk, red = mat('proxy_wood', (0.42, 0.29, 0.16)), mat('proxy_rocket', (0.13, 0.14, 0.14), 0.5), mat('proxy_red', (0.45, 0.05, 0.04))
    r = S.R4M_RACK; a, b = S.R4M_RAIL_FIRST, S.R4M_RAIL_LAST
    L = S.R4M_ROCKET['length']; d = S.R4M_ROCKET['dia']
    for sgn in (-1, 1):
        x0, x1 = sorted((sgn * r['x'][0], sgn * r['x'][1]))
        for i in range(r['rails']):
            t = i / (r['rails'] - 1)
            p = [a[j] + (b[j] - a[j]) * t for j in range(3)]
            x, y, z = sgn * p[0] * K, p[1] * K, p[2] * K
            box(f'proxy_rail_{sgn}_{i}', (x - 0.012, y - L * 0.20, z + d / 2), (x + 0.012, y + L * 0.90, z + d / 2 + 0.03), wood)   # wooden rail
            box(f'proxy_r4m_{sgn}_{i}', (x - d / 2, y - L * 0.15, z - d / 2), (x + d / 2, y + L * 0.85, z + d / 2), rk)
            box(f'proxy_r4m_band_{sgn}_{i}', (x - d / 2 - 0.002, y + L * 0.70, z - d / 2 - 0.002), (x + d / 2 + 0.002, y + L * 0.76, z + d / 2 + 0.002), red)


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
    cam.data.clip_start, cam.data.clip_end = 0.02, 300
    sc.camera = cam
    return cam


def fit(cam, direction, pts, margin, up):
    d = Vector(direction).normalized(); v = -d
    eul = look_rot(v, up); R = eul.to_matrix(); ax, ay = R.col[0], R.col[1]
    c = sum(pts, Vector()) / len(pts)
    w, h = sc.render.resolution_x, sc.render.resolution_y
    xs = [(p - c).dot(ax) for p in pts]; ys = [(p - c).dot(ay) for p in pts]
    c = c + ax * (max(xs) + min(xs)) / 2 + ay * (max(ys) + min(ys)) / 2
    cam.rotation_euler = eul
    if cam.data.type == 'ORTHO':
        cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * w / h) * margin
        cam.location = c + d * 60
        return
    th = math.tan(cam.data.angle_x / 2) / margin; tv = th * h / w
    D = 0.0
    for p in pts:
        r = p - c; f = r.dot(v)
        D = max(D, abs(r.dot(ax)) / th - f, abs(r.dot(ay)) / tv - f)
    cam.location = c - v * D


VIEW_DEF = {'side': ((-1, 0, 0.0), True, (0, 0, 1)), 'top': ((0, 0, 1), True, (0, 1, 0)),
            'q34': ((-0.95, 1.0, 0.45), False, (0, 0, 1)), 'under': ((0, 0, -1), True, (0, 1, 0)), 'fin': ((-1, 0, 0.0), True, (0, 0, 1)),
            'q34r': ((-1.0, -0.9, 0.35), False, (0, 0, 1)),
            # r5r6i photo framings: right 3/4 front (museum floor height) and a left-side nose close-up
            'q34fr': ((0.95, 1.0, 0.25), False, (0, 0, 1)), 'nose': ((-1, 0, 0.0), True, (0, 0, 1)),
            # r5r6k: close-up of the left wing-root fillet from front-left-above (art review of r5r6j: pinholes / stepped fillet edge)
            'root': ((-0.75, 0.8, 0.75), True, (0, 0, 1))}


def main():
    setup_render()
    rack_proxy()
    table = json.load(open(os.path.join(TEX, 'me262_liveries.json')))
    pm = bpy.data.materials['me262_skin']
    pm.use_nodes = True
    nt = pm.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    img = nt.nodes.new('ShaderNodeTexImage')
    nt.links.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    pts = [o.matrix_world @ v.co for o in meshes for v in list(o.data.vertices)[::4]]
    for key, e in table.items():
        if ONLY and key not in ONLY:
            continue
        img.image = bpy.data.images.load(os.path.join(TEX, e['texture']), check_existing=True)
        bsdf.inputs['Roughness'].default_value = 1.0 - 0.5 * float(e.get('glossiness', 0))
        for vw in VIEWS:
            d, ortho, up = VIEW_DEF[vw]
            cam = camera(ortho)
            pv = pts
            if vw == 'fin':
                ymin = min(p.y for p in pts); ymax = max(p.y for p in pts)
                pv = [p for p in pts if p.y < ymin + 0.30 * (ymax - ymin)]
            if vw == 'nose':
                ymin = min(p.y for p in pts); ymax = max(p.y for p in pts)
                pv = [p for p in pts if p.y > ymax - 0.36 * (ymax - ymin) and abs(p.x) < 1.0 * K]
            if vw == 'root':
                pv = [p for p in pts if -1.25 * K < p.x < -0.25 * K and -1.7 * K < p.y < 1.3 * K and p.z > -0.25 * K]
            fit(cam, d, pv, 1.05, Vector(up))
            sc.render.filepath = os.path.join(OUT, f'{key}_{vw}.png')
            bpy.ops.render.render(write_still=True)
            print('[render]', key, vw)
    if STOCK:
        cards()


def cards():
    """stock colour cards (and the RLM chips for the JG 7 row) in the same light: a flat 2.4 x 1.5 m card facing -x like the fuselage
    side, the stock texture mapped once over it; the aircraft is hidden."""
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = True
    me = bpy.data.meshes.new('card')
    me.from_pydata([(0, -1.2, -0.75), (0, 1.2, -0.75), (0, 1.2, 0.75), (0, -1.2, 0.75)], [], [(0, 3, 2, 1)])
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li, (u, v) in zip(poly.loop_indices, [(0, 0), (0, 1), (1, 1), (1, 0)]):
            uvl.data[li].uv = (u, v)
    card = bpy.data.objects.new('card', me); sc.collection.objects.link(card)
    m = bpy.data.materials.new('card'); m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = 1.0
    ti = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.links.new(ti.outputs['Color'], b.inputs['Base Color'])
    me.materials.append(m)
    cam = camera(True); fit(cam, (-1, 0, 0), [Vector(c) for c in [(0, -1.2, -0.75), (0, 1.2, 0.75)]], 1.02, Vector((0, 0, 1)))
    for key, fn in STOCK_SRC.items():
        p = os.path.join(STOCK, fn)
        if not os.path.exists(p):
            print('[render] no stock texture', p); continue
        ti.image = bpy.data.images.load(p, check_existing=True)
        sc.render.filepath = os.path.join(OUT, f'stockcard_{key}.png')
        bpy.ops.render.render(write_still=True)
        print('[render] stock card', key, fn)
    # JG 7: the three RLM colours as chips (81 | 82 | 76) in the same light
    import numpy as np
    sch = json.load(open(os.path.join(HERE, 'textures', 'liveries', 'me262_schemes.json')))['schemes']['lw_jg7']
    im = bpy.data.images.new('rlm_chips', 300, 100)
    a = np.ones((100, 300, 4), np.float32)
    for i, k in enumerate(('rlm81', 'rlm82', 'rlm76')):
        h = sch[k].lstrip('#'); rgb = [int(h[j:j + 2], 16) / 255 for j in (0, 2, 4)]
        a[:, i * 100:(i + 1) * 100, :3] = rgb
    im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(a.ravel()); ti.image = im
    sc.render.filepath = os.path.join(OUT, 'stockcard_lw_jg7.png')
    bpy.ops.render.render(write_still=True)


main()
