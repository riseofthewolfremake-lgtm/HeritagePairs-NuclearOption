"""LF-40 R3 (wings / gear / stores) review renders: the same cameras on the shipped A6M2 r8o and on the LF-40 R3 model, game-like materials
(read only; the .blend is never saved).

  blender --background <a6m2.blend | lf40.blend> --python blender/lf40/render_r3_lf40.py -- --out <dir> --tag a6m2|lf40

The render_r2_lf40.py look (EEVEE, sky-grey world, four suns with high-resolution shadows, the livery on the livery UV: A6M2 BDF Matte Gray,
LF-40 the flat R1 placeholder; the exterior canopy layer only; stores and hub collider meshes hidden). Shots: pylons from below / front /
side, the 30 mm muzzle and blast fairing, the gun bay with the wing_inner skin hidden, the strengthened gear from front / side / 3-4,
the gear retracted from below, the tip LED lens and RWR windows, and the eleven gear-down strips unlit and LIT (the unlit stock
light_green_off look and the lit slimelight look: emission green, as NavLights swaps the renderer to slimelight_on with the gear down).
compose_lf40.py puts the pairs side by side.
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]); TAG = argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    for a_, v_ in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
        if hasattr(l, a_):
            setattr(l, a_, v_)
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
TEX = os.path.join(ROOT, 'assets', 'textures_a6m2', 'a6m2_livery_bdf_mattegrey.png') if TAG == 'a6m2' else \
    os.path.join(ROOT, 'assets', 'textures_lf40', 'lf40_livery_placeholder_bdf.png')
img = bpy.data.images.load(TEX, check_existing=True)
pm = bpy.data.materials.get('paint')
if pm is not None:
    pm.use_nodes = True
    nt = pm.node_tree
    bsdf = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'livery'
    nt.links.new(uvn.outputs['UV'], tn.inputs['Vector']); nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
gm = bpy.data.materials.get('glass')
if gm is not None and gm.use_nodes:
    b = [n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    if b:
        b[0].inputs['Alpha'].default_value = 0.20; b[0].inputs['Base Color'].default_value = (0.55, 0.70, 0.80, 1); b[0].inputs['Roughness'].default_value = 0.05
    try:
        gm.surface_render_method = 'BLENDED'
    except Exception:
        gm.blend_method = 'BLEND'
for o in bpy.data.objects:
    if o.name.startswith(('store_', 'ckcanopy_')) or o.name.endswith('_colmesh'):
        o.hide_render = True


def lit(on):
    """the strips / LED lenses lit (emission) or unlit (their Blender base material)."""
    for mn, col in (('light_off', (0.25, 1.0, 0.45, 1)), ('navgreen', (0.2, 1.0, 0.5, 1)), ('navred', (1.0, 0.15, 0.1, 1))):
        m = bpy.data.materials.get(mn)
        if m is None or not m.use_nodes:
            continue
        b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        b.inputs['Emission Color'].default_value = col
        b.inputs['Emission Strength'].default_value = 6.0 if on else 0.0


cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.005; cd.clip_end = 300
SH = [   # name, camera, target, ortho scale or None, lens, flags
    ('under_34', (-3.8, 2.8, -2.6), (-1.6, -0.2, -0.5), None, 40, ''),
    ('under_ortho', (0.0, -0.1, -8.0), (0, -0.0999, 0), 9.0, 50, ''),
    ('front_low', (0.0, 9.0, -0.9), (0, 0, -0.5), 8.5, 50, ''),
    ('pylon_inner_side', (-4.6, -0.1, -0.55), (-2.38, -0.05, -0.50), 1.8, 50, ''),
    ('pylon_inner_34', (-3.4, 1.6, -1.25), (-2.38, 0.0, -0.48), None, 45, ''),
    ('pylon_outer_34', (-4.5, 1.3, -1.1), (-3.40, -0.2, -0.33), None, 45, ''),
    ('pylon_centre_side', (-2.6, -0.05, -0.80), (0.0, -0.05, -0.72), 1.9, 50, ''),
    ('pylon_centre_34', (-1.3, 1.5, -1.6), (0.0, -0.05, -0.72), None, 45, ''),
    ('gun_muzzle', (-2.55, 1.85, -0.05), (-1.93, 0.85, -0.27), None, 55, ''),
    ('gun_side', (-3.2, 0.75, -0.27), (-1.93, 0.80, -0.27), 1.2, 50, ''),
    ('gun_front', (-1.93, 4.0, -0.20), (-1.93, 0.8, -0.27), 0.9, 50, ''),
    ('gun_bay_top', (-2.05, -0.15, 1.8), (-2.05, -0.1499, -0.25), 1.7, 50, 'bay'),
    ('gun_bay_34', (-2.9, 1.3, 0.7), (-2.0, -0.1, -0.27), None, 40, 'bay'),
    ('gear_front_L', (-1.75, 3.4, -0.95), (-1.75, 0.55, -1.0), 1.9, 50, ''),
    ('gear_side_L', (-4.6, 0.55, -1.0), (-1.75, 0.55, -1.0), 1.9, 50, ''),
    ('gear_34_L', (-3.0, 2.2, -0.6), (-1.75, 0.55, -1.05), None, 45, ''),
    ('gear_up_under', (-1.2, 0.4, -3.5), (-1.1, 0.40, -0.5), 3.2, 50, 'gearup'),
    ('tip_front_L', (-6.7, 1.1, 0.35), (-5.85, -0.15, 0.11), None, 55, ''),
    ('tip_rear_L', (-6.7, -1.5, 0.35), (-5.85, -0.45, 0.10), None, 55, ''),
    ('tip_top_L', (-5.6, -0.2, 3.0), (-5.6, -0.1999, 0.1), 1.6, 50, ''),
    ('strips_side_lit', (-11.0, -1.6, 0.2), (0, -1.6, 0.0), 10.5, 50, 'lit'),
    ('strips_front_lit', (0.0, 11.0, 0.3), (0, 0, -0.1), 12.8, 50, 'lit'),
    ('strips_34_lit', (-6.5, 5.0, 2.6), (0, -1.2, -0.2), None, 40, 'lit'),
    ('strips_34_unlit', (-6.5, 5.0, 2.6), (0, -1.2, -0.2), None, 40, ''),
    ('strips_top_lit', (0.0, -1.5, 12.0), (0, -1.4999, 0), 12.8, 50, 'lit'),
    ('strip_fin_lit', (-2.0, -4.2, 1.2), (0, -5.0, 0.9), None, 45, 'lit'),
    ('strip_gear_lit', (-2.9, 2.0, -0.9), (-1.75, 0.55, -0.85), None, 45, 'lit'),
    ('strip_fus_lit', (-2.6, 0.6, 0.6), (-0.45, -0.5, 0.3), None, 45, 'lit'),
    # R3 attempt 2 (visual review of 1c4a0bb): the reviewer's close views of the rebuilt tip lens / RWR windows, pylons and strips
    ('tip_lens_macro', (-6.25, 0.05, 0.22), (-5.99, -0.2, 0.12), None, 85, ''),
    ('tip_led_close_lit', (-6.4, 0.2, 0.35), (-5.98, -0.2, 0.12), None, 70, 'lit'),
    ('tip_led_close_unlit', (-6.4, 0.2, 0.35), (-5.98, -0.2, 0.12), None, 70, ''),
    ('tip_rwr_fwd_macro', (-6.25, 0.25, 0.20), (-5.99, -0.095, 0.13), None, 85, ''),
    ('tip_rwr_aft_macro', (-6.25, -0.65, 0.20), (-5.99, -0.29, 0.13), None, 85, ''),
    ('tip_outboard', (-7.5, -0.2, 0.15), (-5.9, -0.2, 0.1), 0.7, 50, ''),
    ('tip_R_led_lit', (6.4, -0.8, 0.35), (5.98, -0.2, 0.12), None, 70, 'lit'),
    ('pyl_inner_close', (-2.9, 0.9, -0.75), (-2.38, 0.0, -0.40), None, 60, ''),
    ('pyl_inner_rear_low', (-2.0, -1.6, -1.0), (-2.38, 0.0, -0.40), None, 50, ''),
    ('pyl_outer_front_low', (-3.0, 1.6, -0.75), (-3.40, -0.2, -0.28), None, 60, ''),
    ('pyl_outer_below', (-3.40, -0.2, -2.0), (-3.3999, -0.2, -0.3), 1.4, 50, ''),
    ('pyl_centre_front', (0.4, 2.6, -1.1), (0.0, 0.0, -0.68), None, 55, ''),
    ('pyl_centre_rear', (0.5, -2.5, -1.0), (0.0, -0.2, -0.68), None, 55, ''),
    ('under_full_ortho', (0, -0.5, -8), (0, -0.4999, 0), 13.0, 50, ''),
    ('fus_strip_glance_lit', (-0.9, 0.6, 0.35), (-0.44, -0.5, 0.30), None, 60, 'lit'),
    ('fus_strip_glance_unlit', (-0.9, 0.6, 0.35), (-0.44, -0.5, 0.30), None, 60, ''),
    ('fus_strip_side', (-3.5, -0.75, 0.45), (-0.3, -0.75, 0.45), 1.6, 50, 'lit'),
    ('gear_close_strip_lit', (-2.4, 1.2, -0.7), (-1.75, 0.5, -0.65), None, 60, 'lit'),
    # R3 attempt 3 (visual review of f26e51a): every pylon in front / side / below ORTHO on its own part only (solo= hides the rest, so
    # no other wing piece or pylon sits in the line of sight), same scale per view as refs_r3 ref_pylonwing.png; plus straight-ahead
    # perspective views at the reviewer's angles on the whole aircraft
    ('pyl3_inner_front', (-2.383, 6.0, -0.42), (-2.383, 0.0, -0.42), 0.8, 50, 'solo=pylon_inner_L+wing_inner_L'),
    ('pyl3_inner_side', (-8.0, 0.0, -0.42), (0.0, 0.0, -0.42), 2.2, 50, 'solo=pylon_inner_L+wing_inner_L'),
    ('pyl3_inner_below', (-2.383, 0.0, -6.0), (-2.383, 0.0001, 0.0), 2.2, 50, 'solo=pylon_inner_L+wing_inner_L'),
    ('pyl3_outer_front', (-3.4, 6.0, -0.30), (-3.4, 0.0, -0.30), 0.8, 50, 'solo=pylon_outer_L+wing_mid_L'),
    ('pyl3_outer_side', (-8.0, -0.2, -0.30), (0.0, -0.2, -0.30), 2.2, 50, 'solo=pylon_outer_L+wing_mid_L'),
    ('pyl3_outer_below', (-3.4, -0.2, -6.0), (-3.4, -0.1999, 0.0), 2.2, 50, 'solo=pylon_outer_L+wing_mid_L'),
    ('pyl3_centre_front', (0.0, 6.0, -0.68), (0.0, 0.0, -0.68), 0.8, 50, 'solo=pylon_centre+fus_center+wing_C'),
    ('pyl3_centre_side', (-8.0, -0.15, -0.68), (0.0, -0.15, -0.68), 2.2, 50, 'solo=pylon_centre+fus_center+wing_C'),
    ('pyl3_centre_below', (0.0, -0.15, -6.0), (0.0, -0.1499, 0.0), 2.2, 50, 'solo=pylon_centre+fus_center+wing_C'),
    ('pyl3_inner_front_persp', (-2.383, 2.4, -0.62), (-2.383, 0.0, -0.44), None, 55, ''),
    ('pyl3_outer_front_persp', (-3.4, 2.4, -0.48), (-3.4, -0.2, -0.30), None, 55, ''),
    ('pyl3_centre_front_persp', (0.55, 1.5, -1.20), (0.0, -0.05, -0.70), None, 50, ''),
    ('pyl3_inner_34_low', (-3.7, 1.7, -1.35), (-2.38, -0.05, -0.45), None, 50, ''),
    ('pyl3_centre_34_low', (-1.3, -1.7, -1.35), (0.0, -0.1, -0.72), None, 50, ''),
]
SOLO_HIDDEN = {}
bay_hide = [o for o in bpy.data.objects if o.name in ('wing_inner_L',)]
info = {}


def gear_pose(up):
    for L in 'LR':
        st = bpy.data.objects.get(f'gear_main_{L}_strut')
        if st is None or 'b25_info' not in st:
            continue
        inf = json.loads(st['b25_info'])
        if '_rest' not in st:
            st['_rest'] = [list(r) for r in st.matrix_world]
        rest = Matrix(st['_rest'])
        if up:
            piv = Vector(inf['pivot']); ax = Vector(inf['retract_axis_world'])
            st.matrix_world = Matrix.Translation(piv) @ Quaternion(ax, math.radians(inf['retract_deg'])).to_matrix().to_4x4() @ Matrix.Translation(-piv) @ rest
        else:
            st.matrix_world = rest
        d = bpy.data.objects.get(f'gear_door_{L}')
        if d is not None:
            d.hide_render = up             # the inner doors close after the retraction (not posed here)
    bpy.context.view_layer.update()


for name, loc, tgt, ortho, lens, fl in SH:
    solo = fl.split('solo=')[1].split()[0].split('+') if 'solo=' in fl else None
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if solo is not None and o.name not in solo and not o.hide_render:
            o.hide_render = True; SOLO_HIDDEN[o.name] = o
        elif (solo is None or o.name in solo) and o.name in SOLO_HIDDEN:
            o.hide_render = False; SOLO_HIDDEN.pop(o.name)
    lit('lit' in fl)
    for o in bay_hide:
        o.hide_render = 'bay' in fl
    gear_pose('gearup' in fl)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cd.ortho_scale = ortho
    cd.lens = lens
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png')
    bpy.ops.render.render(write_still=True)
    print('[render]', TAG, name)
