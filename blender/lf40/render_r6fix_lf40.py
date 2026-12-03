"""LF-40 round R6fix (BDF Navy Hex only): the visual reviewer's cameras (study/lf40/review_vis_R6_t3/rv.py: 14 close-up / exterior cameras
+ the four break-face cameras) rendered with the NEW Navy Hex texture and with the f79ada6 one (before), same scene / light / materials as
render_liveries_lf40.py (its functions, game colour space), so each pair differs only in the texture.

  blender --background assets/model_lf40/lf40.blend --python blender/lf40/render_r6fix_lf40.py -- --out <dir> --tex assets/textures_lf40 \
      --before <f79ada6 lf40_livery_bdf_navyhex.png>

Writes <out>/rv_after_<cam>.png, rv_before_<cam>.png; compose_r6fix_lf40.py builds the before / after sheet.
"""
import bpy, sys, os, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'render_liveries_lf40.py')
argv = sys.argv[sys.argv.index('--') + 1:]
BEFORE = os.path.abspath(argv[argv.index('--before') + 1])
code = open(SRC, encoding='utf-8').read().rsplit('\nif STOCK:', 1)[0]
g = {'__file__': SRC, '__name__': 'r6fix_render'}
exec(compile(code, SRC, 'exec'), g)
sc = bpy.context.scene
OUT, TEX = g['OUT'], g['TEX']
KEY = 'bdf_navyhex'
# the reviewer's cameras (name, location, target, lens), copied from study/lf40/review_vis_R6_t3/rv.py
CU = [
    ('ext_q34_front_r', (6.5, 7.5, 2.5), (0, 0, 0), 35),
    ('ext_q34_rear_r', (7, -9, 3), (0, -1, 0), 35),
    ('ext_below_front', (-3, 6, -5), (0, 0, -0.3), 30),
    ('ext_topdown', (0, -0.5, 18), (0, -0.4, 0), 30),
    ('cu_wing_1m', (-3.6, -0.1, 1.2), (-3.6, -0.2, 0.0), 35),
    ('cu_nose_side_close', (-2.0, 1.4, 0.4), (0, 1.2, 0.0), 40),
    ('cu_canopy_top', (-1.2, -0.6, 2.2), (0, -0.8, 0.8), 40),
    ('cu_spinner_34', (-1.5, 3.8, 0.4), (0, 2.3, 0.0), 45),
    ('cu_hook_side_low', (-1.6, -5.0, -0.7), (0, -5.0, -0.25), 45),
    ('cu_wingfold_under', (-5.0, 0.5, -1.4), (-5.3, -0.2, 0.05), 45),
    ('cu_tail_fin', (-2.5, -5.2, 1.3), (0, -5.2, 0.9), 40),
    ('cu_wingroot_under', (-2.2, 0.8, -1.8), (-1.0, 0, -0.4), 40),
    ('cu_dielectric_tip', (-6.6, 1.2, 0.8), (-5.6, -0.2, 0.1), 45),
    ('in_cockpit', (0, -1.05, 0.95), (0, 0.3, 0.45), 22),
]
O = bpy.data.objects
BREAKS = [
    ('brk_inner_L_end', ['wing_mid_L', 'wing_tip_L', 'wing_fold_L', 'aileron_L', 'pylon_outer_L'], (-4.4, 0.6, 0.6), (-2.72, -0.4, -0.25), 35),
    ('brk_mid_L_end', ['wing_tip_L', 'wing_fold_L'], (-6.2, 0.8, 0.5), (-4.86, -0.2, -0.05), 40),
    ('brk_tip_L_fold', ['wing_fold_L'], (-6.4, 0.8, 0.5), (-5.34, -0.2, 0.06), 45),
    ('brk_fus_center_aft', ['fus_rear', 'fus_tail', 'fin', 'rudder', 'stab_L', 'stab_R', 'elevator_L', 'elevator_R', 'tailhook', 'gear_tail_strut',
                            'gear_tail_wheel', 'avionics_rear', 'bolts_fus_rear_fwd', 'slimelight_spine'], (-1.6, -5.2, 0.6), (0, -2.7, 0.0), 35),
]


def shot(cam, name, loc, tgt, lens, tag):
    cam.data.type = 'PERSP'; cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'rv_{tag}_{name}.png'); bpy.ops.render.render(write_still=True)


def main():
    sc.render.resolution_x, sc.render.resolution_y = 1000, 700
    cam = g['setup_scene']()
    sc.render.resolution_x, sc.render.resolution_y = 1000, 700
    for o in O:
        if o.name.startswith(('store_', 'ckcanopy_', 'pilot')) or o.name.endswith(('_colmesh', '_hullsrc')):
            o.hide_render = True
    for nm_, rgba, a in (('glass', (0.55, 0.70, 0.80, 1), 0.22), ('sightglass', (0.70, 0.90, 0.80, 1), 0.18)):
        if bpy.data.materials.get(nm_):
            g['transparent'](bpy.data.materials[nm_], rgba, a)
    pt = bpy.data.images.load(os.path.join(TEX, 'lf40_prop_tips.png'), check_existing=True)
    g['textured'](bpy.data.materials['prop'], 'livery', pt, None, rough=0.7, metal=0.0)
    g['game_colour_space']()
    pm = bpy.data.materials['paint']
    nimg = bpy.data.images.load(os.path.join(TEX, 'lf40_skin_n.png'), check_existing=True)
    table = json.load(open(os.path.join(TEX, 'lf40_liveries.json')))
    for tag, path in (('after', os.path.join(TEX, table[KEY]['texture'])), ('before', BEFORE)):
        img = bpy.data.images.load(path, check_existing=False)
        g['textured'](pm, 'livery', img, nimg, rough=0.62 - 0.6 * float(table[KEY]['glossiness']), metal=0.12)
        for c in CU:
            shot(cam, *c, tag)
        for name, hide, loc, tgt, lens in BREAKS:
            hid = [O[n] for n in hide if n in O]
            for o in hid:
                o.hide_render = True
            shot(cam, name, loc, tgt, lens, tag)
            for o in hid:
                o.hide_render = False
    print('[r6fix] rendered', 2 * (len(CU) + len(BREAKS)), 'views into', OUT)


main()
