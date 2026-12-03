"""LF-40 HUD weapon icon (round R3, design 6.2: own icon drawn from OUR gun model, never a recycled stock icon): 512 x 256 white-on-black
line drawing in the stock format (muzzle to the LEFT, a gun ~0.93 of the width), the method of blender/a6m2/make_weapon_icons_a6m2.py
(orthographic side render, silhouette + shading creases, 4x max-pool); the drawing code is repeated here so the A6M2 script (which writes
the A6M2 icons when run) is never executed.
  30mm   the LF-40 30 mm cannon: the barrel / muzzle device / blast-fairing proportions of lf40_spec (GUN_*), the receiver of the gun bay
         (GUN_RX_*), a belt feed on the receiver side

  blender --background --factory-startup --python blender/lf40/make_weapon_icons_lf40.py -- --out assets/ui
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'v2')]
from b25h_geom import V, MeshBuf, cylinder, box   # noqa: E402
import lf40_spec as L                              # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(HERE, '..', '..', 'assets', 'ui')
os.makedirs(OUT, exist_ok=True)
TMP = os.path.join(os.environ.get('TEMP', OUT), 'lf40_icon_tmp')
os.makedirs(TMP, exist_ok=True)


def gun30():
    """side-view model, muzzle +y: receiver (GUN_RX), barrel from the receiver front to the muzzle device, the device with its port rings,
    a belt feed chute on the receiver, a recoil buffer at the back."""
    mb = MeshBuf()
    y0, y1 = L.GUN_RX_Y
    hx, hz = L.GUN_RX_HALF
    rl = y0 - y1
    box(mb, (0, -rl / 2, 0), (2 * hx, rl, 2 * hz), 'metal_dark')                          # receiver
    box(mb, (0, -rl * 0.40, hz + 0.02), (hx, rl * 0.45, 0.04), 'metal_dark')                 # feed cover
    box(mb, (0, -rl * 0.45, hz + 0.065), (0.06, 0.10, 0.07), 'metal_dark')                   # belt feed chute
    blen = 0.36 + L.GUN_PROUD                                                               # inner barrel to the LE (0.36 m) + the proud part
    rb, rm = L.GUN_BARREL_R
    br, bl, nports = L.GUN_BRAKE
    cylinder(mb, V((0, 0.0, 0)), V((0, blen - bl, 0)), rb, rm, N=20)                        # barrel
    cylinder(mb, V((0, 0.0, 0)), V((0, 0.14, 0)), rb * 1.6, rb * 1.4, N=20)                 # barrel collar / recoil sleeve
    cylinder(mb, V((0, blen - bl, 0)), V((0, blen, 0)), br, N=20)                           # muzzle device
    for k in range(nports):
        y = blen - bl + bl * (0.15 + 0.70 * k / max(nports - 1, 1))
        cylinder(mb, V((0, y - 0.006, 0)), V((0, y + 0.006, 0)), br + 0.006, N=20)          # port rings (icon lines)
    cylinder(mb, V((0, -rl, 0)), V((0, -rl - 0.07, 0)), hz * 0.55, N=16)                   # buffer
    return mb


def to_object(name, mb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in mb.verts], [], [tuple(f['idx']) for f in mb.faces]); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = False
    return ob, np.array([tuple(v) for v in mb.verts])


def render_side(P, frac, path, res=(2048, 1024)):
    sc = bpy.context.scene
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    Ln = hi[1] - lo[1]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = Ln / frac
    cam.location = Vector((c[0] + 5.0, c[1], c[2]))
    cam.rotation_euler = Euler((math.radians(90), 0, math.radians(90)))
    sc.camera = cam
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.8, 0.8, 0.8); sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_object_outline = False
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def lines(src, dst, mirror):
    img = bpy.data.images.load(src)
    w, h = img.size
    a = np.array(img.pixels[:]).reshape(h, w, 4)[::-1]
    if mirror:
        a = a[:, ::-1]
    al = a[..., 3] > 0.5
    lum = (a[..., 0] + a[..., 1] + a[..., 2]) / 3 * al
    edge = al ^ (np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    gx = np.abs(np.roll(lum, 1, 1) - np.roll(lum, -1, 1)); gy = np.abs(np.roll(lum, 1, 0) - np.roll(lum, -1, 0))
    edge |= (np.maximum(gx, gy) > 0.22) & al
    ink = edge.astype(np.float32)
    ink = ink.reshape(h // 4, 4, w // 4, 4).max(axis=(1, 3))
    ink = np.maximum(ink, 0.55 * np.maximum(np.roll(ink, 1, 1), np.roll(ink, 1, 0)))
    rgba = np.zeros((h // 4, w // 4, 4), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = np.clip(ink, 0, 1); rgba[..., 3] = 1.0
    out = bpy.data.images.new('icon', w // 4, h // 4, alpha=True)
    out.pixels[:] = rgba[::-1].ravel()
    out.filepath_raw = dst; out.file_format = 'PNG'; out.save()
    print('[icon]', dst, f'{w // 4}x{h // 4}, ink px {int((ink > 0.5).sum())}')


ob, P = to_object('lf40_30mm', gun30())
tmp = os.path.join(TMP, 'lf40_30mm.png')
render_side(P, 0.93, tmp)
lines(tmp, os.path.join(OUT, 'lf40_icon_30mm.png'), mirror=True)
