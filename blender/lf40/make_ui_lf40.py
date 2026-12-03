"""LF-40 round R6 UI art (design 10): the map / selection icon and the status display (damage diagram), from the built model.

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/make_ui_lf40.py -- [--out assets/ui_lf40]

Top view (orthographic, nose up), Workbench flat renders with one colour per UnitPart (the Unity part list of LF40Build: LF40 = the
root fus_center with everything under it that is not a part of its own, prop_aft / prop_fwd = hub + blades, ...):
  lf40_map_icon.png                 256 px white silhouette, wings spread, props left out, glazing at half alpha (the stock CAS1_icon
                                    language); LF40Build imports it as the map icon (mapIconSize 0.85, mapOrient true)
  lf40_status/lf40_status.png       512 px line art (silhouette + part boundaries, white on transparent: the stock CAS1_status language)
  lf40_status/<part>.png            one light-grey filled sprite per UnitPart, cropped to the part (stock CAS1_status_<part> language)
  lf40_status_layout.json           root sprite, per part: sprite, sizeDelta / anchoredPosition in the stock 300 x 300 frame (sprite names
                                    = UnitPart names), failure indicators named after the engines' failureMessage strings (LEFT / RIGHT
                                    ENGINE FAILURE: StatusDisplay lights an indicator whose GameObject name equals the message)
"""
import bpy, os, sys, json, math
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'ui_lf40')   # LF40Build.RepoUI
SD = os.path.join(OUT, 'lf40_status')
os.makedirs(SD, exist_ok=True)
BIG = 1024
FRAME = 300.0                                   # the stock status display root (CAS1_statusDisplay: 300 x 300)
PARTS = ['LF40', 'fus_engine', 'prop_aft', 'prop_fwd', 'fus_rear', 'fus_tail', 'fin', 'rudder'] + \
        [f'{p}_{s}' for s in 'LR' for p in ('wing_inner', 'wing_mid', 'wing_tip', 'wing_fold', 'aileron', 'flap', 'stab', 'elevator')]
BLENDER_OF = {'LF40': 'fus_center'}             # Unity part -> the Blender object that carries it
FAILURES = {'LEFT ENGINE FAILURE': -1, 'RIGHT ENGINE FAILURE': 1}   # LF40Build Engine(): TurbineEngine.failureMessage per side
SKIP = ('store_', 'ckcanopy_', 'pilot', 'col_', 'tailhook')   # R8: the hook lies under the tail but belongs to fus_rear


def part_of(o):
    names = {BLENDER_OF.get(p, p): p for p in PARTS}
    while o is not None:
        if o.name in names:
            return names[o.name]
        o = o.parent
    return None


def visible_meshes():
    out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(SKIP) or o.name.endswith(('_colmesh', '_hullsrc')):
            continue
        if part_of(o) is None:
            continue
        out.append(o)
    return out


def setup(objs):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'
    sc.display.shading.color_type = 'OBJECT'
    sc.display.render_aa = 'OFF'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.dither_intensity = 0.0                 # no dither noise in the id colours
    sc.render.resolution_x = sc.render.resolution_y = BIG
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts); y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    S = max(x1 - x0, y1 - y0) * 1.04
    C = ((x0 + x1) / 2, (y0 + y1) / 2)
    cd = bpy.data.cameras.new('uicam'); cd.type = 'ORTHO'; cd.ortho_scale = S; cd.clip_start = 0.1; cd.clip_end = 100
    cam = bpy.data.objects.new('uicam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (C[0], C[1], 30.0); cam.rotation_euler = (0, 0, 0)            # looking down -Z, image up = +y (nose up)
    return S, C


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path, check_existing=False)
    a = np.array(im.pixels[:], np.float32).reshape(BIG, BIG, 4)[::-1]          # rows top-down
    bpy.data.images.remove(im)
    return a


def save(arr, path):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.clip(arr[::-1], 0, 1).astype(np.float32).ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def down(a, f):
    h, w = a.shape[:2]
    return a.reshape(h // f, f, w // f, f, *a.shape[2:]).mean(axis=(1, 3))


def main():
    objs = visible_meshes()
    S, C = setup(objs)
    tmp = os.path.join(bpy.app.tempdir or OUT, 'lf40_ui_tmp.png')
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in objs:
            o.hide_render = True
    # ---- part id render
    for o in objs:
        k = PARTS.index(part_of(o)) + 1
        o.color = (k / 64.0, (k * 7 % 64) / 64.0, 0.5, 1.0)
    a = render(tmp)
    alpha = a[..., 3] > 0.5
    key = np.round(a[..., 0] * 64).astype(int)
    ids = np.where(alpha, key, 0)
    # ---- glazing render (material colours: glass red, the rest white)
    sc = bpy.context.scene
    sc.display.shading.color_type = 'MATERIAL'
    keep = {}
    for m in bpy.data.materials:
        keep[m.name] = tuple(m.diffuse_color)
        m.diffuse_color = (1, 0, 0, 1) if m.name in ('glass', 'sightglass') else (1, 1, 1, 1)
    props = [o for o in objs if part_of(o) in ('prop_aft', 'prop_fwd')]
    for o in props:
        o.hide_render = True
    g = render(tmp)
    for n, c in keep.items():
        bpy.data.materials[n].diffuse_color = c
    icon_cov = g[..., 3] > 0.5
    glass = icon_cov & (g[..., 1] < 0.5)
    ia = np.where(glass, 0.5, icon_cov.astype(np.float32))
    icon = np.dstack([np.ones((BIG, BIG, 3), np.float32), ia])
    icon = down(icon, 4)
    save(icon, os.path.join(OUT, 'lf40_map_icon.png'))
    # ---- background line art: silhouette edge + part boundaries (2 px at 1024) -> 512
    e = np.zeros((BIG, BIG), bool)
    for d in (1, 2):
        for dy, dx in ((d, 0), (-d, 0), (0, d), (0, -d)):
            e |= (ids != np.roll(np.roll(ids, dy, 0), dx, 1)) & ((ids > 0) | (np.roll(np.roll(ids, dy, 0), dx, 1) > 0))
    bg = np.dstack([np.ones((BIG, BIG, 3), np.float32), e.astype(np.float32) * 0.95])
    save(down(bg, 2), os.path.join(SD, 'lf40_status.png'))
    # ---- per-part sprites + layout (pixels of the 1024 frame -> the 300 frame)
    px = FRAME / BIG
    layout = dict(root=dict(sprite='lf40_status/lf40_status.png'), redStatusThreshold=30, parts=[], failure_indicators=[],
                  note='generated by blender/lf40/make_ui_lf40.py from the built model (design 10); sprite names = UnitPart names')
    for k, p in enumerate(PARTS, start=1):
        m = ids == k
        if not m.any():                         # hidden from above: its full silhouette (render it alone)
            for o in objs:
                o.hide_render = part_of(o) != p
            sc.display.shading.color_type = 'OBJECT'
            m = render(tmp)[..., 3] > 0.5
            for o in objs:
                o.hide_render = o in props and False
        ys, xs = np.where(m)
        r0, r1, c0, c1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pad = 2
        r0, c0 = max(r0 - pad, 0), max(c0 - pad, 0); r1, c1 = min(r1 + pad, BIG), min(c1 + pad, BIG)
        # crop to a multiple of 2 and keep >= 4 px
        h, w = r1 - r0, c1 - c0
        sub = m[r0:r1, c0:c1].astype(np.float32)
        spr = np.dstack([np.full(sub.shape + (3,), 0.85, np.float32), sub])
        fn = f'lf40_status/{p}.png'
        save(spr, os.path.join(OUT, fn))
        cx, cy = (c0 + c1) / 2.0 - BIG / 2.0, BIG / 2.0 - (r0 + r1) / 2.0
        layout['parts'].append(dict(name=p, sprite=fn, anchor=[0.5, 0.5], pivot=[0.5, 0.5], sizeDelta=[round(w * px, 2), round(h * px, 2)],
                                    anchoredPosition=[round(cx * px, 2), round(cy * px, 2)], localScale=[1, 1, 1], pixels=int(m.sum())))
    # failure indicators at each engine (the turbine cans: x -+0.15, y 1.35 built; read from the model when the cores exist)
    cores = [o for o in bpy.data.objects if o.type == 'MESH' and ('turbine' in o.name or 'core' in o.name) and o.name.startswith(('turbine', 'engine_core', 'core'))]
    for nm, sgn in FAILURES.items():
        q = [o for o in cores if (o.matrix_world.translation.x * sgn) > 0]
        wy = q[0].matrix_world.translation.y if q else 1.35
        wx = 0.45 * sgn                              # beside the cowl (half width 0.59): the two lamps never overlap the nose sprite centre
        ax = (wx - C[0]) / S * FRAME; ay = (wy - C[1]) / S * FRAME
        layout['failure_indicators'].append(dict(name=nm, sizeDelta=[10, 18], anchoredPosition=[round(ax, 2), round(ay, 2)], localScale=[1, 1, 1]))
    layout['frame'] = dict(size_m=round(S, 3), centre=[round(C[0], 3), round(C[1], 3)])
    json.dump(layout, open(os.path.join(OUT, 'lf40_status_layout.json'), 'w'), indent=1)
    try:
        os.remove(tmp)
    except OSError:
        pass
    print('[lf40ui] map icon + status:', len(layout['parts']), 'part sprites, failure indicators', [f['name'] for f in layout['failure_indicators']],
          'frame', layout['frame'])


main()
