"""LF-40 round R6 livery renders, game-like materials, headless Blender (design 15 R6: six-camera compares vs stock textures on stock
aircraft; side and 3/4-below views; seam close-ups in PALA Matte Black and BDF Navy Hex; demarcation close-ups of the changed zones).

  LF-40:  blender --background assets/model_lf40/lf40.blend --python blender/lf40/render_liveries_lf40.py -- --out <dir> --tex assets/textures_lf40
  stock:  blender --background --factory-startup --python blender/lf40/render_liveries_lf40.py -- --out <dir> --stock

Cameras (each fitted to the aircraft's own bounding box, the same framing rule and light for every aircraft): front, rear, left, right,
top (orthographic), q34 (front-left three-quarter, perspective) + side_low (left, slightly below) and q34below (rear-left from below).
LF-40: the paint faces show the livery on the 'livery' UV with the LF-40 skin normal map, roughness from the scheme's gloss; every other
material keeps its own colour; tinted glass; the exterior canopy layer only (the game never draws both); stores hidden. Writes
lf40_<key>_<cam>.png, close-ups lf40_<key>_cu_<zone>.png. Stock: the stock prefab meshes read at run time from the user's AssetRipper
export (lf40/r0_stock.py; nothing copied into the repo), the stock livery texture (1024 dump) on UV0 of every *_skin material submesh with
that aircraft's stock skin normal map; writes stock_<key>_<cam>.png. compose_r6_lf40.py builds the sheets.
"""
import bpy, sys, os, math, json, re
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE]
import lf40_liv as LV
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
STOCK = '--stock' in argv
TEX = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else os.path.join(ROOT, 'assets', 'textures_lf40')
KEYS = argv[argv.index('--keys') + 1].split(',') if '--keys' in argv else list(LV.ORDER)
RESX, RESY = (int(v) for v in (argv[argv.index('--res') + 1].split('x') if '--res' in argv else ('900', '600')))
STOCK_DUMP = r'C:\Users\User\nuclearoption-ref\study\a6m2\cockpit_liveries_work\stock_liveries'
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene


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


def textured(m, uvname, base_img, nrm_img=None, rough=0.6, metal=0.15, nstrength=1.0):
    nt = m.node_tree if m.use_nodes else None
    b = bsdf_of(m); nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ('TEX_IMAGE', 'UVMAP', 'NORMAL_MAP')]:
        nt.nodes.remove(n)
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = uvname
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = base_img; tn.interpolation = 'Linear'
    nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.links.new(tn.outputs['Color'], b.inputs['Base Color'])
    if nrm_img is not None:
        nn = nt.nodes.new('ShaderNodeTexImage'); nn.image = nrm_img
        nrm_img.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = uvname; nm.inputs['Strength'].default_value = nstrength
        nt.links.new(uvn.outputs['UV'], nn.inputs['Vector']); nt.links.new(nn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return tn


def transparent(m, rgba, alpha, rough=0.05):
    b = bsdf_of(m)
    b.inputs['Alpha'].default_value = alpha; b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        m.blend_method = 'BLEND'


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


CAMS = [   # name, direction from the target to the camera (x right, y forward, z up), ortho?
    ('front', (0, 1, 0.05), True), ('rear', (0, -1, 0.05), True), ('left', (-1, 0, 0.02), True), ('right', (1, 0, 0.02), True),
    ('top', (0, -0.0001, 1), True), ('q34', (-1.0, 0.95, 0.45), False), ('side_low', (-1, 0.0, -0.22), True), ('q34below', (-0.9, -0.8, -0.45), False)]


def shoot(cam, objs, prefix):
    lo, hi = bbox(objs)
    C = (lo + hi) / 2; D = hi - lo
    for name, d, ortho in CAMS:
        d = Vector(d).normalized()
        cam.data.type = 'ORTHO' if ortho else 'PERSP'
        if ortho:
            # the extent seen across the view: project the box onto the view plane
            up = Vector((0, 1, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))
            rt = d.cross(up).normalized(); up2 = rt.cross(d).normalized()
            corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
            w_ = max(abs((c - C).dot(rt)) for c in corners) * 2; h_ = max(abs((c - C).dot(up2)) for c in corners) * 2
            cam.data.ortho_scale = max(w_, h_ * RESX / RESY) * 1.06
            cam.location = C + d * (D.length * 2)
            cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
            if name == 'top':                                   # straight down, nose up (the track quaternion's roll is ambiguous here)
                cam.rotation_euler = (0.0, 0.0, 0.0)
        else:
            cam.data.lens = 40
            cam.location = C + d * (D.length * 0.95)
            cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{prefix}_{name}.png')
        bpy.ops.render.render(write_still=True)
    print('[liv]', prefix, 'done')


# R6 attempt 2: the finishes the visual review of 80b5f2b found period (gear-door insides / wheel wells, hook slot, spinners) + the emblems,
# for every livery (camera, target, lens; the reviewer's framings)
FINISH_CU = [('gear_bay_l', (-2.8, 2.0, -0.8), (-1.3, 0.3, -0.9), 40), ('belly_wells', (0.8, 0.0, -4.0), (0, -1.0, -0.4), 30),
             ('hook_slot', (-1.5, -3.0, -1.8), (0, -4.5, -0.2), 40), ('spinner_front', (0.0, 5.0, 0.5), (0, 1.0, 0.0), 40),
             ('spinner_l', (-3.0, 2.5, 0.3), (0, 1.3, 0.0), 40), ('wing_l_top', (-3.5, 0.5, 3.5), (-3.0, -0.3, 0.0), 35),
             ('tail_l', (-3.0, -4.0, 1.0), (0, -5.3, 0.6), 40), ('top_wings', (0.0, -1.0, 9.0), (0, -1.0, 0.0), 24),
             # R6 attempt 3: the stowed hook from below and from behind (tailhook y -5.53 .. -4.55, z -0.29 .. -0.23)
             ('hook_under', (-0.7, -4.6, -1.5), (0, -5.0, -0.27), 50), ('hook_rear', (-0.45, -6.9, -0.75), (0, -5.0, -0.27), 45)]
MEASURE_CU = ('spinner_front', 'spinner_l', 'hook_under', 'hook_rear', 'gear_bay_l', 'belly_wells')
ID_CLASSES = {'paint': (1, 1, 1), 'spinner': (1, 0, 0), 'prop': (0, 0, 1), 'hook': (0, 1, 0), 'hook_tip': (1, 1, 0), 'well': (1, 0, 1),
              'well_dark': (0, 1, 1)}      # material -> flat ID colour of the measurement pass


def closeups(cam, prefix):
    """seam / demarcation close-ups of the changed zones and the part breaks (camera, target, lens)."""
    CU = [('canopy_side', (-4.0, -0.8, 0.9), (0, -0.9, 0.55), 50), ('nose_34', (-2.6, 4.2, 0.6), (0, 1.4, 0.0), 45),
          ('nose_below', (-1.8, 3.0, -1.6), (0, 1.2, -0.3), 45), ('wingroot_top', (-2.8, 0.6, 2.4), (-1.2, -0.6, 0.0), 45),
          ('wingfold_top', (-5.0, 1.4, 2.0), (-4.85, -0.2, 0.1), 45), ('tail_34', (-3.0, -3.0, 1.4), (0, -5.2, 0.6), 45),
          ('tail_below', (-2.2, -3.6, -1.4), (0, -4.9, -0.1), 40), ('fusbreaks_side', (-5.5, -3.0, 0.2), (0, -3.2, 0.1), 45),
          ('belly_pylons', (-2.5, 1.8, -3.0), (-1.2, -0.2, -0.5), 40), ('spine_dielectric', (-1.6, -3.4, 1.7), (0, -2.25, 0.62), 45)]
    CU += FINISH_CU
    cam.data.type = 'PERSP'
    for name, loc, tgt, lens in CU:
        cam.location = Vector(loc); cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{prefix}_cu_{name}.png')
        bpy.ops.render.render(write_still=True)


def closeups_finish(cam, prefix):
    cam.data.type = 'PERSP'
    for name, loc, tgt, lens in FINISH_CU:
        cam.location = Vector(loc); cam.data.lens = lens
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, f'{prefix}_cu_{name}.png')
        bpy.ops.render.render(write_still=True)


# ============================================================================================ R6 attempt 3: the game's colour space
def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def game_colour_space():
    """Unity (linear project) reads a material colour given to SetColor(Color) as sRGB and linearises it; Blender's Base Color is linear.
    lf40_liv / LF40Build put the same numbers in both, so the renders showed every flat material lighter than the game draws it (visual
    review of c819053: the 0.10 spinner rendered at sRGB 85-96, in Unity ~25). Every material whose Base Color is a plain value (not a
    texture) gets the linear equivalent of its number; textures are sRGB images and stay as they are. Glass keeps its render tint."""
    done = []
    for m in bpy.data.materials:
        if not m.use_nodes or m.name in ('glass', 'sightglass'):
            continue
        for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
            inp = b.inputs['Base Color']
            if inp.is_linked:
                continue
            v = list(inp.default_value)
            inp.default_value = [srgb2lin(x) for x in v[:3]] + [v[3]]
            done.append((m.name, [round(x, 3) for x in v[:3]], [round(x, 4) for x in inp.default_value[:3]]))
    print('[liv] game colour space: %d flat materials sRGB -> linear, e.g. %s' % (
        len(done), [d for d in done if d[0] in ('spinner', 'hook', 'hook_tip', 'well', 'well_dark', 'interior', 'ck_dark')]))
    return done


def _cam_to(cam, loc, tgt, lens):
    cam.data.type = 'PERSP'
    cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


def _pixels(path):
    import numpy as np
    im = bpy.data.images.load(path, check_existing=False)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], im.channels)[..., :3]
    bpy.data.images.remove(im)
    return a                                                    # the PNG's stored (sRGB-encoded) values, 0-1, rows bottom-up


def measure_finishes(cam, key):
    """for MEASURE_CU: re-render each camera as a flat ID pass (Workbench, material colours = ID_CLASSES, no AA, Standard view) and take
    the median displayed sRGB (0-255) of the beauty render per class over the class pixels 2 px inside its mask."""
    import numpy as np
    eng, vt = sc.render.engine, sc.view_settings.view_transform
    saved = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    for m in bpy.data.materials:
        c = ID_CLASSES.get(m.name, (0, 0, 0)); m.diffuse_color = (c[0], c[1], c[2], 1)
    out = {}
    try:
        for name, loc, tgt, lens in [c for c in FINISH_CU if c[0] in MEASURE_CU]:
            beauty = os.path.join(OUT, f'lf40_{key}_cu_{name}.png')
            if not os.path.exists(beauty):
                continue
            sc.render.engine = 'BLENDER_WORKBENCH'
            sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'MATERIAL'
            sc.display.render_aa = 'OFF'; sc.view_settings.view_transform = 'Standard'
            _cam_to(cam, loc, tgt, lens)
            idp = os.path.join(OUT, f'id_{key}_{name}.png')
            sc.render.filepath = idp
            bpy.ops.render.render(write_still=True)
            ida = _pixels(idp); bea = _pixels(beauty)
            row = {}
            for cn, c in ID_CLASSES.items():
                mk = (np.abs(ida - np.array(c, np.float32)).max(-1) < 0.1)
                for _ in range(2):                              # erode 2 px
                    mk = mk & np.roll(mk, 1, 0) & np.roll(mk, -1, 0) & np.roll(mk, 1, 1) & np.roll(mk, -1, 1)
                if mk.sum() >= 30:
                    px = bea[mk] * 255.0
                    row[cn] = dict(px=int(mk.sum()), median_rgb=[round(float(v), 1) for v in np.median(px, 0)],
                                   median_lum=round(float(np.median(px.mean(1))), 1))
            out[name] = row
    finally:
        sc.render.engine = eng; sc.view_settings.view_transform = vt
        for m in bpy.data.materials:
            if m.name in saved:
                m.diffuse_color = saved[m.name]
    json.dump(out, open(os.path.join(OUT, f'measure_{key}.json'), 'w'), indent=1)
    print('[liv] measured', key, {n: {c: v['median_lum'] for c, v in r.items()} for n, r in out.items()})


# ============================================================================================ R6 attempt 3: same-scale compares
SS_WHOLE_M = 30.0          # the ortho window (m) for the whole-aircraft top / left views of BOTH aircraft (stock and LF-40 at one scale)
SS_WING_M = (2.5, 0.6)     # wing-top windows (m): the shard scale, and the texel edges
if '--ss-wing' in argv:     # R6fix: more windows (the Navy Hex review compared 2.5 m and 1 m)
    SS_WING_M = tuple(float(v) for v in argv[argv.index('--ss-wing') + 1].split(','))


def wing_point(objs):
    """a point on the left wing's upper surface at half the semi-span, mid-chord: rays straight down along y."""
    lo, hi = bbox(objs)
    x = 0.5 * lo.x
    dg = bpy.context.evaluated_depsgraph_get()
    hits = []
    y = hi.y
    while y > lo.y:
        r = sc.ray_cast(dg, Vector((x, y, hi.z + 1.0)), Vector((0, 0, -1)))
        if r[0] and r[4] in objs:
            hits.append((y, r[1].z))
        y -= 0.02
    if not hits:
        return Vector((x, (lo.y + hi.y) / 2, 0)), hi.z
    runs, cur = [], [hits[0]]
    for h_ in hits[1:]:
        if abs(h_[0] - cur[-1][0]) < 0.05:
            cur.append(h_)
        else:
            runs.append(cur); cur = [h_]
    runs.append(cur)
    best = max(runs, key=len)
    mid = best[len(best) // 2]
    return Vector((x, mid[0], mid[1])), hi.z


def samescale(cam, objs, prefix):
    """top + left of the whole aircraft in one fixed ortho window (SS_WHOLE_M), and the left wing top at half semi-span in SS_WING_M
    windows: the LF-40 and the stock aircraft at the same metres per pixel."""
    lo, hi = bbox(objs)
    C = (lo + hi) / 2
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = SS_WHOLE_M
    cam.location = Vector((C.x, C.y, hi.z + 20)); cam.rotation_euler = (0.0, 0.0, 0.0)
    sc.render.filepath = os.path.join(OUT, f'{prefix}_ss_top.png'); bpy.ops.render.render(write_still=True)
    cam.location = Vector((lo.x - 20, C.y, C.z)); cam.rotation_euler = (Vector((1, 0, 0))).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{prefix}_ss_left.png'); bpy.ops.render.render(write_still=True)
    wp, ztop = wing_point(objs)
    for w in SS_WING_M:
        cam.data.ortho_scale = w
        cam.location = Vector((wp.x, wp.y, ztop + 5)); cam.rotation_euler = (0.0, 0.0, 0.0)
        sc.render.filepath = os.path.join(OUT, f'{prefix}_ss_wing_{int(round(w * 100))}cm.png'); bpy.ops.render.render(write_still=True)
    print('[liv] same-scale', prefix, 'wing point', [round(v, 3) for v in wp])


WELL_CU = [('well_edge', (-1.6, 1.2, -1.4), (-1.0, 0.4, -0.5), 45), ('well_floor', (-0.9, 0.0, -1.6), (-1.0, 0.3, -0.3), 30)]


def well_probe(cam, key):
    """the visual review's main-well edge camera: what the large grey face at the well edge is (rays through a pixel grid: object,
    material, face normal), written to well_probe.json with the door objects' transforms; plus the well-floor close-up."""
    import numpy as np
    rep = {}
    for name, loc, tgt, lens in WELL_CU:
        _cam_to(cam, loc, tgt, lens)
        sc.render.filepath = os.path.join(OUT, f'lf40_{key}_cu_{name}.png'); bpy.ops.render.render(write_still=True)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        fr = cam.data.view_frame(scene=sc)                     # top-right, bottom-right, bottom-left, top-left (camera space)
        M = cam.matrix_world
        cnt = {}
        for u in np.linspace(0.05, 0.95, 19):
            for v in np.linspace(0.05, 0.95, 13):
                b_ = fr[2].lerp(fr[1], float(u)); t_ = fr[3].lerp(fr[0], float(u))
                d = (M @ b_.lerp(t_, float(v)) - M.translation).normalized()
                r = sc.ray_cast(dg, M.translation, d)
                if r[0]:
                    ob = r[4]
                    mat = '?'
                    if ob.type == 'MESH' and ob.material_slots and r[3] < len(ob.data.polygons):
                        sl = ob.material_slots[ob.data.polygons[r[3]].material_index]
                        mat = sl.material.name if sl.material else '?'
                    e = cnt.setdefault(f'{ob.name}|{mat}', dict(rays=0, normals=[], uv=[]))
                    e['rays'] += 1
                    if len(e['normals']) < 3:
                        e['normals'].append([round(x, 2) for x in r[2]]); e['uv'].append([round(float(u), 2), round(float(v), 2)])
        rep[name] = dict(sorted(cnt.items(), key=lambda kv: -kv[1]['rays']))
    for o in bpy.data.objects:
        if o.name.startswith(('gear_door_', 'gear_main_')):
            rep.setdefault('doors', {})[o.name] = dict(rot_deg=[round(math.degrees(a), 2) for a in o.rotation_euler],
                                                       loc=[round(x, 3) for x in o.location], parent=o.parent.name if o.parent else None)
    json.dump(rep, open(os.path.join(OUT, 'well_probe.json'), 'w'), indent=1)
    print('[liv] well probe', {k: list(v)[:4] for k, v in rep.items() if k != 'doors'})


# ============================================================================================ LF-40
def lf40():
    cam = setup_scene()
    for o in bpy.data.objects:
        if o.name.startswith(('store_', 'ckcanopy_', 'pilot')) or o.name.endswith(('_colmesh', '_hullsrc')):
            o.hide_render = True
    for nm_, rgba, a in (('glass', (0.55, 0.70, 0.80, 1), 0.22), ('sightglass', (0.70, 0.90, 0.80, 1), 0.18)):
        if bpy.data.materials.get(nm_):
            transparent(bpy.data.materials[nm_], rgba, a)
    if bpy.data.materials.get('prop') is not None:              # the blades as in Unity: the R6 tip texture (dark composite + stock tip band)
        pt = bpy.data.images.load(os.path.join(TEX, 'lf40_prop_tips.png'), check_existing=True)
        textured(bpy.data.materials['prop'], 'livery', pt, None, rough=0.7, metal=0.0)
    game_colour_space()                                          # R6 attempt 3: flat colours as Unity's SetColor (sRGB) draws them
    pm = bpy.data.materials['paint']
    nimg = bpy.data.images.load(os.path.join(TEX, 'lf40_skin_n.png'), check_existing=True)
    table = json.load(open(os.path.join(TEX, 'lf40_liveries.json')))
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.visible_get()]
    for key in KEYS:
        img = bpy.data.images.load(os.path.join(TEX, table[key]['texture']), check_existing=True)
        textured(pm, 'livery', img, nimg, rough=0.62 - 0.6 * float(table[key]['glossiness']), metal=0.12)
        shoot(cam, objs, f'lf40_{key}')
        if key in ('pala_matteblack', 'bdf_navyhex', 'pala_desertsplinter', 'pala_desertdigital') or '--closeups-all' in argv:
            closeups(cam, f'lf40_{key}')
        else:
            closeups_finish(cam, f'lf40_{key}')
        measure_finishes(cam, key)
        samescale(cam, objs, f'lf40_{key}')
        if key == 'bdf_mattegray':
            well_probe(cam, key)


# ============================================================================================ stock
def stock():
    import numpy as np
    import r0_stock as RS
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    cam = setup_scene()
    md = os.path.join(RS.AR, 'Material'); td = os.path.join(RS.AR, 'Texture2D')
    gmat, gtex = {}, {}
    for f in os.listdir(md):
        if f.endswith('.meta'):
            g = re.search(r'guid: (\w+)', open(os.path.join(md, f), errors='ignore').read())
            if g:
                gmat[g.group(1)] = f[:-5]
    for f in os.listdir(td):
        if f.endswith('.png.meta'):
            g = re.search(r'guid: (\w+)', open(os.path.join(td, f), errors='ignore').read())
            if g:
                gtex[g.group(1)] = os.path.join(td, f[:-5])
    grey = bpy.data.materials.new('stock_grey'); bsdf_of(grey).inputs['Base Color'].default_value = (0.30, 0.31, 0.32, 1)
    dark = bpy.data.materials.new('stock_dark'); bsdf_of(dark).inputs['Base Color'].default_value = (0.05, 0.05, 0.05, 1)
    glass = bpy.data.materials.new('stock_glass'); transparent(glass, (0.55, 0.70, 0.80, 1), 0.22)
    built = {}

    def build(prefab):
        P = RS.Prefab(os.path.join(RS.AR, 'GameObject', prefab + '.prefab'))
        skin = bpy.data.materials.new(prefab + '_skin_r6')
        nrm_path = None
        objs = []
        for g in P.name:
            mr = P.comp(g, 23)
            if not mr:
                continue
            path, en = P.mesh_of(g)
            if not path or not P.visible(g) or not en:
                continue
            body = P.body(mr[0])
            mats = [gmat.get(x, '?') for x in re.findall(r'- \{fileID: \d+, guid: (\w+)', body.split('m_Materials:')[1].split('m_StaticBatchInfo')[0])]
            if not mats or mats[0] == 'LOD_0.mat' or 'colmesh' in path or any(k in m_ for m_ in mats for k in ('Afterburner', 'nozzle_glow', 'tacScreen')):
                continue
            m = RS.read_mesh(path)
            if m['uv'] is None or m['pos'] is None:
                continue
            Vv = RS.u2b(RS.apply(P.world(g), m['pos']))
            me = bpy.data.meshes.new(os.path.basename(path)[:-6])
            faces, fm = [], []
            for k, (f0, cnt) in enumerate(m['submeshes']):
                Tt = m['idx'][f0:f0 + cnt].reshape(-1, 3)[:, ::-1]
                faces += [tuple(int(i) for i in t) for t in Tt]
                fm += [min(k, len(mats) - 1)] * len(Tt)
            me.from_pydata([tuple(map(float, v)) for v in Vv], [], faces)
            slot = {}
            for k_, mn in enumerate(mats):
                if mn.endswith('_skin.mat'):
                    mt = skin
                    if nrm_path is None:
                        mtxt = open(os.path.join(md, mn), errors='ignore').read()
                        mm = re.search(r'_Normal:\s*\n\s*m_Texture: \{fileID: \d+, guid: (\w+)', mtxt)
                        nrm_path = gtex.get(mm.group(1)) if mm else None
                elif any(k in mn.lower() for k in ('glass', 'canopy')) and 'frame' not in mn.lower():
                    mt = glass
                elif any(k in mn.lower() for k in ('black', 'wheel', 'mechanical', 'structure', 'seat')):
                    mt = dark
                else:
                    mt = grey
                if mt.name not in slot:
                    me.materials.append(mt); slot[mt.name] = len(me.materials) - 1
                slot[k_] = slot[mt.name]
            uvl = me.uv_layers.new(name='UV0')
            uv = m['uv']
            for poly, mi in zip(me.polygons, fm):
                poly.material_index = slot.get(mi, 0)
            for l in me.loops:
                u_ = uv[l.vertex_index]; uvl.data[l.index].uv = (float(u_[0]), float(u_[1]))
            me.validate()
            ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob); objs.append(ob)
        bpy.context.view_layer.update()
        return objs, skin, nrm_path

    for key in KEYS:
        prefab, texf, label = LV.STOCK_REF[key]
        if prefab not in built:
            built[prefab] = build(prefab)
        objs, skin, nrm_path = built[prefab]
        for p_, (o_, _, _) in built.items():
            for o in o_:
                o.hide_render = p_ != prefab
        img = bpy.data.images.load(os.path.join(STOCK_DUMP, texf), check_existing=True)
        nimg = bpy.data.images.load(nrm_path, check_existing=True) if nrm_path else None
        textured(skin, 'UV0', img, nimg, rough=0.62, metal=0.12)
        shoot(cam, objs, f'stock_{key}')
        samescale(cam, objs, f'stock_{key}')
        print('[liv] stock', key, prefab, texf, 'normal', os.path.basename(nrm_path) if nrm_path else None)


if STOCK:
    stock()
else:
    lf40()
