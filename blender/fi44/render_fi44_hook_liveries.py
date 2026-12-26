"""FI-44 R4 + R6: belly / hook close-ups of every livery on the R4 model (study only, written outside the repo; the .blend is not saved).

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/render_fi44_hook_liveries.py --
          --tex <dir> --out <dir> [--keys k,k] [--res 900x600]

Lights, sky and view transform from render_fi44_liveries.py (setup_scene, textured, game_colour_space: the plain materials in Unity's colour
space). The hook arm (tailhook) and the recess (hook_bay) keep their own plain materials in every row (fi44_liv.UNPAINTED_HOOK_PARTS: no livery
on them). Per row: belly 3/4 hook stowed, belly 3/4 hook down, belly from below (recess + the aft belly dielectric panel), into the bay
looking aft with the hook down. With --finish-compare (one row): the same hook-down shot with the arm in fi44_liv.HOOK_FINISH (the LF-40
finish, satin dark grey arm, bare steel point) for the side-by-side; the model keeps its own materials.
Writes hook_<key>_<shot>.png.
"""
import bpy, sys, os, math, json
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fi44_liv as LV
_saved = sys.argv
_a = sys.argv[sys.argv.index('--') + 1:]
sys.argv = [sys.argv[0], '--', '--out', _a[_a.index('--out') + 1], '--tex', _a[_a.index('--tex') + 1]]   # its import-time argv; main() not run
import importlib.util
spec = importlib.util.spec_from_file_location('rfl', os.path.join(HERE, 'render_fi44_liveries.py'))
src = open(os.path.join(HERE, 'render_fi44_liveries.py'), encoding='utf-8').read().replace('\nmain()\n', '\n')
RFL = importlib.util.module_from_spec(spec)
exec(compile(src, spec.origin, 'exec'), RFL.__dict__)
sys.argv = _saved
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
TEX = os.path.abspath(argv[argv.index('--tex') + 1])
KEYS = argv[argv.index('--keys') + 1].split(',') if '--keys' in argv else None
RESX, RESY = (int(v) for v in (argv[argv.index('--res') + 1].split('x') if '--res' in argv else ('900', '600')))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
O = bpy.data.objects
ART = os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r1.json')
TH = json.load(open(ART, encoding='utf-8'))['tailhook']
SWING = TH['stowed_up_deg'] - TH['deployed_deg']
# Unity PlainMats (FI44Build.cs) for the hook / bay slots: colour (sRGB numbers), metallic, smoothness
PLAIN = {'inner': ((0.20, 0.21, 0.21), 0.1, 0.30), 'structure': ((0.36, 0.37, 0.31), 0.10, 0.30), 'gear_metal': ((0.45, 0.46, 0.46), 0.6, 0.45),
         'gun_steel': ((0.16, 0.16, 0.17), 0.75, 0.45), 'metal_dark': ((0.05, 0.05, 0.055), 0.5, 0.40),
         'hook': LV.HOOK_FINISH['arm'], 'hook_tip': LV.HOOK_FINISH['tip']}     # review fix 2026-12-18: the arm's own slots (= FI44Build PlainMats)


def set_plain(m, rgb, met, sm):
    b = RFL.bsdf_of(m)
    b.inputs['Base Color'].default_value = [RFL.srgb2lin(c) for c in rgb] + [1]
    b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = 1.0 - sm


def aim(cam, loc, tgt, lens=None, ortho=None):
    cam.location = V(loc)
    cam.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    else:
        cam.data.type = 'PERSP'; cam.data.lens = lens


def main():
    RFL.RESX, RFL.RESY = RESX, RESY
    cam = RFL.setup_scene()
    for o in O:
        if o.type == 'EMPTY' or o.name in ('stab_L', 'stab_R', 'ejection_seat_col') or o.name.startswith('cut_') or o.name.endswith(('_colmesh', '_hullsrc')):
            o.hide_render = True
    for nm_, rgba, a in (('glass', (0.55, 0.70, 0.80, 1), 0.22), ('sightglass', (0.70, 0.90, 0.80, 1), 0.18)):
        if bpy.data.materials.get(nm_):
            RFL.transparent(bpy.data.materials[nm_], rgba, a)
    for n, (rgb, met, sm) in PLAIN.items():                 # the hook / bay slots as Unity draws them (before the colour-space pass)
        if bpy.data.materials.get(n):
            set_plain(bpy.data.materials[n], rgb, met, sm)
    arm = O['tailhook']
    used = sorted({s.material.name for s in arm.material_slots if s.material})
    bay = sorted({s.material.name for s in O['hook_bay'].material_slots if s.material})
    print('[fi44 hook liv] arm materials', used, 'bay materials', bay, flush=True)
    pm = bpy.data.materials['me262_skin']
    nimg = bpy.data.images.load(os.path.join(TEX, 'fi44_skin_n.png'), check_existing=True)
    table = json.load(open(os.path.join(TEX, 'fi44_liveries.json'), encoding='utf-8'))
    P = V(TH['pivot_blender'])
    yf, ya = -2.44, -4.36
    yc = (yf + ya) / 2
    zb = P.z - 0.03

    def hook(deg):
        arm.rotation_euler = (math.radians(deg), 0, 0)
        bpy.context.view_layer.update()

    def shot(key, name):
        sc.render.filepath = os.path.join(OUT, f'hook_{key}_{name}.png')
        bpy.ops.render.render(write_still=True)

    for key in (KEYS or list(table)):
        img = bpy.data.images.load(os.path.join(TEX, table[key]['texture']), check_existing=True)
        RFL.textured(pm, img, nimg, rough=0.62 - 0.6 * float(table[key]['glossiness']), metal=0.12)
        hook(0)
        aim(cam, (-2.4, yc - 2.8, zb - 1.7), (0, yc, zb), 35); shot(key, 'belly34_stowed')
        aim(cam, (0, yc - 0.35, zb - 6), (0, yc - 0.3499, zb), ortho=3.6); shot(key, 'belly_below')
        hook(SWING)
        aim(cam, (-2.4, yc - 2.8, zb - 1.7), (0, yc, zb - 0.5), 30); shot(key, 'belly34_down')
        aim(cam, (0.8, yc + 2.4, zb - 1.0), (0, yc - 0.4, zb + 0.05), 35); shot(key, 'bay_look_aft_down')
        hook(0)
        print('[fi44 hook liv]', key, 'done', flush=True)
    if '--finish-compare' in argv:
        key = (KEYS or list(table))[0]
        img = bpy.data.images.load(os.path.join(TEX, table[key]['texture']), check_existing=True)
        RFL.textured(pm, img, nimg, rough=0.62 - 0.6 * float(table[key]['glossiness']), metal=0.12)
        E = V(TH['end_deployed_blender'])               # the hook end, hook down
        a_rgb, a_met, a_sm = LV.HOOK_FINISH['arm']; t_rgb, t_met, t_sm = LV.HOOK_FINISH['tip']
        ma = bpy.data.materials.new('hook_arm_proposed'); set_plain(ma, a_rgb, a_met, a_sm)
        mt = bpy.data.materials.new('hook_tip_proposed'); set_plain(mt, t_rgb, t_met, t_sm)
        hook(SWING)
        aim(cam, (E.x - 1.6, E.y - 0.9, E.z + 0.25), (E.x, E.y + 0.25, E.z + 0.35), 45); shot(key, 'head_current')
        for s in arm.material_slots:                    # render only: arm tube + boss -> arm finish, head (hook_tip / gun_steel) -> bare steel point
            if s.material and s.material.name in ('gun_steel', 'hook_tip'):
                s.material = mt
            elif s.material:
                s.material = ma
        hook(SWING)
        aim(cam, (-2.4, yc - 2.8, zb - 1.7), (0, yc, zb - 0.5), 30); shot(key, 'belly34_down_finishLF40')
        aim(cam, (E.x - 1.6, E.y - 0.9, E.z + 0.25), (E.x, E.y + 0.25, E.z + 0.35), 45); shot(key, 'head_finishLF40')
        hook(0)


main()
