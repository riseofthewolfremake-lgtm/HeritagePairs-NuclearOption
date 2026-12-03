"""LF-40 R5 (internals / damage) review renders: every breakaway part DETACHED (the part and its own children alone, as the game drops it)
on the LF-40, on the shipped A6M2 r8o and on the nearest stock part (FS-12 Revoker jet; the prop rows beside the stock CI-22 hub, no stock
jet has a propeller), game-like: EEVEE, sky-grey world, four suns + a camera-side sun, the livery on the livery UV, BACKFACE CULLING ON
(as Unity), so a hole shows as a hole. Read only (the .blend is never saved; stock meshes are read at run time from the user's export).

  blender --background <lf40.blend | a6m2.blend> --python blender/lf40/render_r5_lf40.py -- --out <dir> --tag lf40|a6m2
  blender --background --factory-startup --python blender/lf40/render_r5_lf40.py -- --out <dir> --tag stock

Two views per part: 'break' = looking into its main break end (where it tears off), 'q34' = a 3/4 view of the whole detached part.
Extra LF-40 shots: the internals in place (fus_rear avionics bay from its front break, the armour plate from the cockpit side, the
starter-generators from the fus_engine aft break) and a cut-away of the whole aircraft with the skin hidden.
"""
import bpy, sys, os, math, re
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]); TAG = argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
if TAG == 'stock':
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 900, 700
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.64, 0.66, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
SUNS = []
for nm, rot, e in (('key', (50, 0, 40), 3.0), ('fill', (60, 0, -130), 1.2), ('rim', (-60, 0, 180), 1.2), ('under', (180, 0, 0), 0.5), ('camsun', (0, 0, 0), 1.6)):
    l = bpy.data.lights.new(nm, 'SUN'); l.energy = e
    for a_, v_ in (('shadow_maximum_resolution', 0.0005), ('angle', math.radians(1.5))):
        if hasattr(l, a_):
            setattr(l, a_, v_)
    if hasattr(l, 'use_shadow'):
        l.use_shadow = nm != 'camsun'
    lo = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo); lo.rotation_euler = [math.radians(a) for a in rot]
    SUNS.append(lo)
CAMSUN = SUNS[-1]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.005; cam.data.clip_end = 200

if TAG in ('lf40', 'a6m2'):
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
    for m in bpy.data.materials:
        m.use_backface_culling = True                    # Unity culls back faces: a missing face shows as a hole
        if 'glass' in m.name:
            m.use_nodes = True
            b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
            if b:
                b[0].inputs['Alpha'].default_value = 0.25
            try:
                m.surface_render_method = 'BLENDED'
            except Exception:
                pass

PARTS = ['fus_center', 'fus_engine', 'prop', 'prop_aft', 'prop_fwd', 'fus_rear', 'fus_tail', 'fin', 'rudder'] + [f'{p}_{s}' for s in 'LR' for p in (
    'wing_inner', 'wing_mid', 'wing_tip', 'wing_fold', 'aileron', 'flap', 'stab', 'elevator')]
SKIP = re.compile(r'_colmesh$|^ckcanopy|^store_|^cockpit_eye')


def part_of(o):
    x = o
    while x is not None:
        if x.name in PARTS:
            return x.name
        x = x.parent
    return None


def group(part):
    return [o for o in bpy.data.objects if o.type == 'MESH' and part_of(o) == part and not SKIP.search(o.name)]


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def shot_at(fname, objs, pos, target, lens=24, clip=0.005):
    """R5 attempt 2: a perspective shot from a given point (cockpit POV, through the canopy, bay height); clip = near clip distance."""
    vis = set(objs)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in vis
    d = (Vector(pos) - Vector(target)).normalized()
    CAMSUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.data.clip_start = clip
    cam.location = Vector(pos)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, fname + '.png')
    bpy.ops.render.render(write_still=True)
    cam.data.clip_start = 0.005
    print('[render r5]', fname)


def highlight(names, on):
    """section shots: the R5 objects in an orange highlight (the reviewer's magenta-highlight method), restored after."""
    hl = bpy.data.materials.get('r5_hl')
    if hl is None:
        hl = bpy.data.materials.new('r5_hl'); hl.use_nodes = True; hl.use_backface_culling = False   # a cut solid shows its inside
        [n for n in hl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0].inputs['Base Color'].default_value = (0.95, 0.35, 0.05, 1)
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None:
            continue
        if on:
            o['r5_mats'] = [m.name for m in o.data.materials]
            for i in range(len(o.data.materials)):
                o.data.materials[i] = hl
        elif 'r5_mats' in o:
            for i, mn in enumerate(o['r5_mats']):
                o.data.materials[i] = bpy.data.materials[mn]


def section_x(fname, objs, x_cut, focus_lo, focus_hi, side=1):
    """R5 attempt 2: an orthographic section: the camera looks along -x (side=1) and its near clip plane cuts the model at x = x_cut."""
    vis = set(objs)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in vis
    lo, hi = Vector(focus_lo), Vector(focus_hi)
    c = (lo + hi) / 2
    d = Vector((side, 0, 0))
    CAMSUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(hi.y - lo.y, hi.z - lo.z) * 1.05
    cam.location = Vector((x_cut + side * 3.0, c.y, c.z)); cam.data.clip_start = 3.0
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, fname + '.png')
    bpy.ops.render.render(write_still=True)
    cam.data.clip_start = 0.005
    print('[render r5]', fname)


def stock_seat_objects():
    """the stock seat and the posed figure at the LF-40 eye (R0 geometry from the user's export, read now) for the cockpit POV shots."""
    import numpy as np
    G = np.load(r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_geom.npz')
    import lf40_spec as LS
    eye = np.array(LS.EYE_R4)
    out = []
    mat = bpy.data.materials.new('stock_seat_grey'); mat.use_nodes = True; mat.use_backface_culling = True      # the POV camera sits in the figure's head: its inside is culled
    [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0].inputs['Base Color'].default_value = (0.16, 0.17, 0.18, 1)
    for key in ('seat', 'fig'):
        P = np.asarray(G[key], float) + eye
        me = bpy.data.meshes.new('stock_' + key)
        me.from_pydata([tuple(map(float, v)) for v in P], [], [tuple(int(i) for i in t) for t in G[key + '_tris']])
        me.materials.append(mat); me.validate()
        ob = bpy.data.objects.new('stock_' + key, me); sc.collection.objects.link(ob)
        out.append(ob)
    return out


def shot(fname, objs, view, focus=None, scale=None, persp=False):
    vis = set(objs)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o not in vis
    lo, hi = focus if focus else bbox(objs)
    c = (lo + hi) / 2
    size = max((hi - lo).length, 0.2)
    d = Vector(view).normalized()
    CAMSUN.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    if persp:
        cam.data.type = 'PERSP'; cam.data.lens = 35
        cam.location = c + d * size * 0.9
    else:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale if scale else size * 1.05
        cam.location = c + d * (size * 3 + 2)
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, fname + '.png')
    bpy.ops.render.render(write_still=True)
    print('[render r5]', fname)


# per breakaway part: the view INTO its main break end (direction from the part toward the camera) and a 3/4 view; L side at -x
VIEWS = {
    'fus_engine': ((0.30, -1.0, 0.30), (-1.0, 0.8, 0.5)), 'prop_aft': ((0.35, -1.0, 0.30), (-1.0, 0.6, 0.4)), 'prop_fwd': ((0.35, -1.0, 0.30), (-1.0, 0.6, 0.4)),
    'fus_center': ((0.30, 1.0, 0.35), (-1.0, -0.7, 0.6)), 'fus_rear': ((0.30, 1.0, 0.30), (-1.0, -0.5, 0.5)), 'fus_tail': ((0.30, 1.0, 0.30), (-1.0, 0.4, 0.5)),
    'fin': ((0.30, 0.3, -1.0), (-1.0, 0.3, 0.3)), 'rudder': ((0.6, 1.0, 0.2), (-1.0, 0.2, 0.3)),
    'wing_inner_L': ((1.0, 0.30, 0.35), (-0.6, 0.6, 0.8)), 'wing_mid_L': ((1.0, 0.30, 0.35), (-0.6, 0.6, 0.8)), 'wing_tip_L': ((1.0, 0.30, 0.35), (-0.6, 0.6, 0.8)),
    'wing_fold_L': ((1.0, 0.30, 0.35), (-0.6, 0.6, 0.8)), 'aileron_L': ((1.0, 0.40, 0.35), (-0.6, -0.6, 0.8)), 'flap_L': ((1.0, 0.40, 0.35), (-0.6, -0.6, 0.8)),
    'stab_L': ((1.0, 0.30, 0.35), (-0.6, -0.6, 0.8)), 'elevator_L': ((1.0, 0.40, 0.35), (-0.6, -0.6, 0.8)),
}
for k in list(VIEWS):
    if k.endswith('_L'):
        b, q = VIEWS[k]
        VIEWS[k[:-2] + '_R'] = ((-b[0], b[1], b[2]), (-q[0], q[1], q[2]))
# the stock part shown beside each (FS-12 Revoker = Fighter1 prefab; CI-22 Cricket = COIN for the props and the elevator: the FS-12 has none)
STOCK = {'fus_engine': ('Fighter1', ['fighter1_nose']), 'fus_center': ('Fighter1', ['fighter1_fuselage']), 'fus_rear': ('Fighter1', ['fighter1_engine']),
         'fus_tail': ('Fighter1', ['fighter1_tail']), 'fin': ('Fighter1', ['fighter1_vstab1']), 'rudder': ('Fighter1', ['fighter1_rudder']),
         'wing_inner_L': ('Fighter1', ['fighter1_wing1a_L']), 'wing_mid_L': ('Fighter1', ['fighter1_wing2_L']), 'wing_tip_L': ('Fighter1', ['fighter1_wingtip_L']),
         'wing_fold_L': ('Fighter1', ['fighter1_wingtip_L']), 'aileron_L': ('Fighter1', ['fighter1_aileron_L']), 'flap_L': ('Fighter1', ['fighter1_flap_L']),
         'stab_L': ('Fighter1', ['fighter1_canard_L']), 'elevator_L': ('COIN', ['COIN_elevator_LOD0']), 'prop_aft': ('COIN', ['COIN_propHub_LOD0', 'COIN_blade']),
         'prop_fwd': ('COIN', ['COIN_propHub_LOD0', 'COIN_blade'])}

if TAG in ('lf40', 'a6m2'):
    names = [p for p in VIEWS if p in bpy.data.objects or (p == 'prop_aft' and 'prop' in bpy.data.objects)]
    for p in ([] if "--only-x" in argv else names):          # --only-x: the internals shots only (iteration)
        src = 'prop' if (p == 'prop_aft' and p not in bpy.data.objects) else p
        objs = group(src)
        if not objs:
            continue
        b, q = VIEWS[p]
        shot(f'{TAG}_{p}_break', objs, b)
        shot(f'{TAG}_{p}_q34', objs, q)
    if TAG == 'lf40':
        O = bpy.data.objects
        # the internals in place, looking in through the break ends (part alone, as detached)
        shot('lf40_x_avionics_bay', group('fus_rear'), (0.15, 1.0, 0.25), persp=True)
        shot('lf40_x_engine_aft', group('fus_engine'), (0.20, -1.0, 0.15), persp=True)
        shot('lf40_x_root_front', group('fus_center'), (0.15, 1.0, 0.15), persp=True)
        shot('lf40_x_root_aft', group('fus_center'), (0.15, -1.0, 0.2), persp=True)
        a = O['armour_seat']
        lo, hi = bbox([a])
        shot('lf40_x_armour_plate', [o for o in group('fus_center') if not o.name.startswith('canopy')], (0.5, 1.0, 0.6), focus=(lo - Vector((0.3, 0.3, 0.3)), hi + Vector((0.3, 0.6, 0.3))))
        # R5 attempt 2 (visual review): the armour seen from the cockpit (eye turned back over each shoulder, past the stock seat and figure),
        # through the canopy from outside, and in a clipped section; the avionics bay at bay height from both breaks, from below-front and in a
        # section; the starter-generators from below the aft break
        seat = stock_seat_objects()
        ckv = [o for o in group('fus_center')] + [o for o in O if o.type == 'MESH' and o.name.startswith('ckcanopy')]
        for tag, sx in (('L', -1), ('R', 1)):
            shot_at(f'lf40_x_armour_pov_{tag}', ckv + seat[:1], (sx * 0.22, -0.95, 0.82), (sx * 0.20, -1.40, 0.72), lens=18, clip=0.02)   # seat only: the own figure is not drawn in the cockpit view
            shot_at(f'lf40_x_armour_canopy_{tag}', group('fus_center') + seat, (sx * 2.2, -0.55, 1.25), (0.0, -1.38, 0.76), lens=50)
            shot_at(f'lf40_x_armour_canopy_aft_{tag}', group('fus_center') + seat, (sx * 1.9, -2.6, 1.30), (0.0, -1.40, 0.76), lens=50)
        highlight(['armour_seat'], True)
        for tag, sx in (('L', -1), ('R', 1)):
            shot_at(f'lf40_x_armour_pov_hl_{tag}', ckv + seat[:1], (sx * 0.22, -0.95, 0.82), (sx * 0.20, -1.40, 0.72), lens=18, clip=0.02)
        section_x('lf40_x_armour_section', ckv + seat, 0.0, (0, -1.95, -0.10), (0, -0.75, 1.15))
        section_x('lf40_x_armour_section_side', ckv + seat, 0.12, (0, -1.95, -0.10), (0, -0.75, 1.15))
        highlight(['armour_seat'], False)
        rg = group('fus_rear')
        shot_at('lf40_x_avionics_fwd_bayheight', rg, (0.02, -2.62, -0.13), (0.0, -3.36, -0.15), lens=28)
        shot_at('lf40_x_avionics_aft_bayheight', rg, (-0.02, -4.20, -0.12), (0.0, -3.36, -0.15), lens=28)
        shot_at('lf40_x_avionics_below_front', rg, (0.10, -2.75, -0.30), (0.0, -3.32, -0.17), lens=28)
        section_x('lf40_x_avionics_section', rg, 0.0, (0, -3.60, -0.30), (0, -3.10, 0.05))
        section_x('lf40_x_avionics_section_side', rg, 0.33, (0, -3.60, -0.30), (0, -3.10, 0.05))
        section_x('lf40_x_avionics_section_low', rg, 0.33, (0, -3.56, -0.24), (0, -3.16, -0.04))
        shot_at('lf40_x_gen_below_aft', group('fus_engine'), (0.0, 0.70, -0.45), (0.0, 1.42, -0.29), lens=30)
        for o in seat:
            bpy.data.objects.remove(o, do_unlink=True)
        # cut-away: every part with its skin faces hidden (the internals, frames, tanks, gear, cockpit, as the stock VT-7 cutaway)
        skins = [O[p] for p in PARTS if p in O and O[p].type == 'MESH']
        import bmesh
        for o in skins:
            me = o.data
            pidx = [i for i, m in enumerate(me.materials) if m and m.name in ('paint', 'interior')]
            bm = bmesh.new(); bm.from_mesh(me)
            gone = [f for f in bm.faces if f.material_index in pidx]
            bmesh.ops.delete(bm, geom=gone, context='FACES')
            bm.to_mesh(me); bm.free()
        everything = [o for o in O if o.type == 'MESH' and part_of(o) is not None and not SKIP.search(o.name) and not o.name.startswith(('canopy', 'pylon', 'gear_door', 'flap', 'aileron', 'elevator', 'rudder', 'wing_fold'))]
        shot('lf40_x_cutaway_side', everything, (-1, 0.0, 0.25))
        shot('lf40_x_cutaway_q34', everything, (-1, 0.9, 0.7))
        shot('lf40_x_cutaway_top', everything, (0.0, -0.05, 1))
else:
    import r0_stock as RS
    import bmesh

    def stock(prefab, mesh_names):
        P = RS.Prefab(os.path.join(RS.AR, 'GameObject', prefab + '.prefab'))
        objs = []
        paint = bpy.data.materials.get('stock_paint') or bpy.data.materials.new('stock_paint')
        struct = bpy.data.materials.get('stock_struct') or bpy.data.materials.new('stock_struct')
        for m_, rgba in ((paint, (0.42, 0.44, 0.45, 1)), (struct, (0.20, 0.21, 0.22, 1))):
            m_.use_nodes = True; m_.use_backface_culling = True
            [n for n in m_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0].inputs['Base Color'].default_value = rgba
        for g in P.name:
            path, en = P.mesh_of(g)
            if not path or not P.visible(g):
                continue
            mn = os.path.basename(path)[:-6]
            if mn not in mesh_names:
                continue
            m = RS.read_mesh(path)
            Vv = RS.u2b(RS.apply(P.world(g), m['pos']))
            me = bpy.data.meshes.new(mn)
            faces, mats = [], []
            for k, (f0, cnt) in enumerate(m['submeshes']):
                T = m['idx'][f0:f0 + cnt].reshape(-1, 3)[:, ::-1]
                faces += [tuple(int(i) for i in t) for t in T]
                mats += [0 if k == 0 else 1] * len(T)
            me.from_pydata([tuple(map(float, v)) for v in Vv], [], faces)
            me.materials.append(paint); me.materials.append(struct)
            for poly, mi in zip(me.polygons, mats):
                poly.material_index = mi
            me.validate()
            ob = bpy.data.objects.new(mn + '_' + P.name[g], me); sc.collection.objects.link(ob)
            objs.append(ob)
        bpy.context.view_layer.update()
        return objs
    done = {}
    for p, (pf, meshes) in STOCK.items():
        key = (pf, tuple(meshes))
        if key not in done:
            done[key] = stock(pf, meshes)
        objs = done[key]
        if not objs:
            continue
        b, q = VIEWS[p]
        shot(f'stock_{p}_break', objs, b)
        shot(f'stock_{p}_q34', objs, q)
