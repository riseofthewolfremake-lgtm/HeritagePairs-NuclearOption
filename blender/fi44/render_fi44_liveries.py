"""FI-44 round R6 livery renders (study only, written outside the repo; the .blend is not saved). docs/fi44_design.md 9, 13 R6.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/render_fi44_liveries.py -- --tex <dir> --out <dir>
          [--keys k,k] [--res 900x600] [--no-closeups]

Same cameras, light and view transform as blender/lf40/render_liveries_lf40.py (whose --stock mode renders the stock aircraft for the
side-by-sides: stock_<key>_<cam>.png): front, rear, left, right, top (orthographic, fitted to the aircraft's own box), q34 (front-left
three-quarter), side_low, q34below. Game-like materials: the paint material shows the livery on the active UV with the FI-44 skin normal map,
flat materials in Unity's colour space (sRGB numbers linearised), tinted glass; the stab collider sources and the seat collider are hidden.
Writes fi44_<key>_<cam>.png and the check close-ups fi44_<key>_cu_<zone>.png (emblems vs hinges, fin serial, RESCUE, intake chevrons,
nozzle heat tint, rack, root fairing, demarcation at the canopy / tail).
"""
import bpy, sys, os, math, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fi44_liv as LV
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
TEX = os.path.abspath(argv[argv.index('--tex') + 1])
KEYS = argv[argv.index('--keys') + 1].split(',') if '--keys' in argv else None
RESX, RESY = (int(v) for v in (argv[argv.index('--res') + 1].split('x') if '--res' in argv else ('900', '600')))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
K = 1.017


def setup_scene():
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = RESX, RESY
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.eevee.taa_render_samples = 24
    except Exception:
        pass
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        o.hide_render = True
    for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.6)):
        l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
        for a_, v_ in (('shadow_maximum_resolution', 0.001), ('angle', math.radians(1.5))):
            if hasattr(l, a_):
                setattr(l, a_, v_)
        lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.clip_start = 0.02; cd.clip_end = 400
    return cam


def bsdf_of(m):
    m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if not b:
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); b = [nt.nodes.new('ShaderNodeBsdfPrincipled')]
        nt.links.new(b[0].outputs['BSDF'], out.inputs['Surface'])
    return b[0]


def textured(m, base_img, nrm_img=None, rough=0.6, metal=0.15):
    b = bsdf_of(m); nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ('TEX_IMAGE', 'UVMAP', 'NORMAL_MAP')]:
        nt.nodes.remove(n)
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = base_img; tn.interpolation = 'Linear'
    nt.links.new(tn.outputs['Color'], b.inputs['Base Color'])
    if nrm_img is not None:
        nn = nt.nodes.new('ShaderNodeTexImage'); nn.image = nrm_img
        nrm_img.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(nn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal


def transparent(m, rgba, alpha, rough=0.05):
    b = bsdf_of(m)
    b.inputs['Alpha'].default_value = alpha; b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def game_colour_space():
    """as render_liveries_lf40.game_colour_space: plain Base Color numbers are what Unity's SetColor takes as sRGB"""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name in ('glass', 'sightglass', 'sensor_glass', 'me262_skin'):
            continue
        for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
            inp = b.inputs['Base Color']
            if not inp.is_linked:
                v = list(inp.default_value)
                inp.default_value = [srgb2lin(x) for x in v[:3]] + [v[3]]


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


CAMS = [('front', (0, 1, 0.05), True), ('rear', (0, -1, 0.05), True), ('left', (-1, 0, 0.02), True), ('right', (1, 0, 0.02), True),
        ('top', (0, -0.0001, 1), True), ('q34', (-1.0, 0.95, 0.45), False), ('side_low', (-1, 0.0, -0.22), True), ('q34below', (-0.9, -0.8, -0.45), False)]


def shoot(cam, objs, prefix):
    lo, hi = bbox(objs)
    C = (lo + hi) / 2; D = hi - lo
    for name, d, ortho in CAMS:
        d = Vector(d).normalized()
        cam.data.type = 'ORTHO' if ortho else 'PERSP'
        if ortho:
            up = Vector((0, 1, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))
            rt = d.cross(up).normalized(); up2 = rt.cross(d).normalized()
            corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
            w_ = max(abs((c - C).dot(rt)) for c in corners) * 2; h_ = max(abs((c - C).dot(up2)) for c in corners) * 2
            cam.data.ortho_scale = max(w_, h_ * RESX / RESY) * 1.06
            cam.location = C + d * (D.length * 2)
            cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            if name == 'top':
                cam.rotation_euler = (0.0, 0.0, 0.0)
        else:
            cam.data.lens = 40
            cam.location = C + d * (D.length * 0.95)
            cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{prefix}_{name}.png')
        bpy.ops.render.render(write_still=True)


def P_(x, y, z):
    """pre-scale -> built"""
    return (x * K, y * K, z * K)


# check close-ups (camera, target, lens), built metres
CU = [('wing_l_top', P_(-4.3, -0.3, 2.6), P_(-4.3, -0.56, 0.05), 40), ('wing_l_under', P_(-4.6, 0.6, -2.2), P_(-4.0, -0.5, -0.1), 40),
      ('wing_r_top', P_(4.3, -0.3, 2.6), P_(4.3, -0.56, 0.05), 40),
      ('fin_l', P_(-3.2, -5.3, 1.35), P_(0.0, -5.35, 1.30), 50), ('fin_r', P_(3.2, -5.3, 1.35), P_(0.0, -5.35, 1.30), 50),
      ('rescue_l', P_(-2.2, 0.9, 0.55), P_(-0.6, 0.5, 0.33), 45), ('rescue_r', P_(2.2, 0.9, 0.55), P_(0.6, 0.5, 0.33), 45),
      ('intake_l', P_(-3.6, 3.6, -0.3), P_(-2.17, 1.9, -0.72), 45), ('nozzle_l', P_(-3.6, -3.6, -0.5), P_(-2.17, -1.5, -0.72), 45),
      ('rack_l', P_(-5.4, 2.6, -1.6), P_(-3.2, 0.0, -0.4), 40), ('root_top', P_(-2.6, 1.6, 2.0), P_(-1.0, -0.4, -0.1), 40),
      ('fus_emblem_l', P_(-3.0, -2.3, 0.4), P_(0.0, -2.6, 0.1), 45), ('tail_34', P_(-3.0, -3.2, 1.6), P_(0.0, -5.2, 0.6), 40),
      ('nose_below', P_(-1.8, 3.2, -1.7), P_(0.0, 1.6, -0.3), 40), ('belly', P_(-1.4, -1.6, -3.4), P_(0.0, -2.0, -0.3), 35),
      ('spine', P_(-1.5, -0.8, 2.0), P_(0.0, -1.8, 0.6), 40)]


def closeups(cam, prefix):
    cam.data.type = 'PERSP'
    for name, loc, tgt, lens in CU:
        cam.location = Vector(loc); cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{prefix}_cu_{name}.png')
        bpy.ops.render.render(write_still=True)


def main():
    cam = setup_scene()
    for o in bpy.data.objects:
        if o.type == 'EMPTY' or o.name in ('stab_L', 'stab_R', 'ejection_seat_col') or o.name.startswith('cut_') or o.name.endswith(('_colmesh', '_hullsrc')):
            o.hide_render = True
    for nm_, rgba, a in (('glass', (0.55, 0.70, 0.80, 1), 0.22), ('sightglass', (0.70, 0.90, 0.80, 1), 0.18)):
        if bpy.data.materials.get(nm_):
            transparent(bpy.data.materials[nm_], rgba, a)
    game_colour_space()
    pm = bpy.data.materials['me262_skin']
    nimg = bpy.data.images.load(os.path.join(TEX, 'fi44_skin_n.png'), check_existing=True)
    table = json.load(open(os.path.join(TEX, 'fi44_liveries.json'), encoding='utf-8'))
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.visible_get()]
    for key in (KEYS or list(table)):
        img = bpy.data.images.load(os.path.join(TEX, table[key]['texture']), check_existing=True)
        textured(pm, img, nimg, rough=0.62 - 0.6 * float(table[key]['glossiness']), metal=0.12)
        shoot(cam, objs, f'fi44_{key}')
        if '--no-closeups' not in argv:
            closeups(cam, f'fi44_{key}')
        print('[fi44 liv render]', key, 'done', flush=True)


main()
