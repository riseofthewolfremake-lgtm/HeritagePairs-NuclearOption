"""Build the LF-40 Zero model (rounds R1 skeleton + R2 nose + R3 wings / gear / stores) from the A6M2 r8o generator by IMPORT, never by edit (docs/lf40_design.md 0.1 #1, 3.1).

  blender --background --factory-startup --python-exit-code 1 --python blender/lf40/build_lf40.py -- --out assets/model_lf40/lf40.blend

Order (design 3.1, the "LF-40 trap": build_a6m2 pops a6m2_spec / a6m2_parts at import):
  1. import build_a6m2 (fresh a6m2_spec + a6m2_parts), then lf40_spec.apply(sys.modules['a6m2_spec']) patches the spec in memory;
  2. the A6M2 exterior (a6m2_parts.build_exterior) with the R2 nose builders swapped in memory (blender/lf40/lf40_parts.py: annular
     intake + compressor faces, ejector exhaust slots, no Type 97 barrels, two contra rows on two prop parts with a split spinner and
     convex hub collider meshes, turbine cores in fire cans instead of the firewall) - none of them adds a paint face, so the livery
     atlas stays the A6M2's - + the turbine / exhaust / sensor empties appended AFTER it; the sensor fairings are made after the pack
     and borrow the trough floor's livery UV;
  3. the same main() steps as build_a6m2 (CoM by the Unity check rule on the LF-40 masses, livery pack, objects, unified root, open
     breaks, well detail, weld, prop tip UVs, skin normals, cockpit atlas);
  4. mast removal AFTER the livery pack (and, after the contract, the Type 97 muzzle / flash empties) (the mast's paint faces stay in the pack, so every other island keeps its A6M2 place; the mast
     object and its two attachment rows are then deleted: design 3.5);
  5. rename pass (A6M2_root -> LF40_root, prop -> prop_aft, prop_hub -> prop_hub_aft, blades -> prop_blade_aft_*; collections), the MSB-17
     rename_key199 precedent; the root PART keeps its Blender mesh name fus_center (Unity names the root GameObject LF40);
  6. lf40_contract.json (the A6M2 contract builder, then the LF-40 identity, two prop rows and the new empties).
Nothing under blender/a6m2 or assets/model_a6m2 is written (the A6M2 lock stub checks the hashes before and after).
"""
import bpy, sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
A6 = os.path.abspath(os.path.join(HERE, '..', 'a6m2'))
V2 = os.path.abspath(os.path.join(HERE, '..', 'v2'))
for p in (HERE, A6, V2):
    if p not in sys.path:
        sys.path.insert(0, p)
import build_a6m2 as BA          # pops + imports a6m2_spec / a6m2_parts
import lf40_spec as L
from mathutils import Vector as V
from b25h_parts import Part
from b25h_geom import MeshBuf, cylinder

S = L.apply(sys.modules['a6m2_spec'])
AP = BA.AP
B = BA.B
BA.MESH_OF = L.MESH_OF
BA.FUEL_PARTS = L.FUEL_PARTS
import lf40_parts as LP          # after build_a6m2: binds the fresh a6m2_parts / a6m2_spec
import a6m2_internals as AI
# R2 nose (design 3.3 / 3.4): the period nose builders swapped IN MEMORY (module attributes; the A6M2 files are never edited)
AP.engine_front = LP.intake_front
AP.exhausts = LP.exhausts_lf40
AP.gun_troughs = LP.gun_troughs_lf40
AP.build_prop = LP.build_prop_lf40
AI.firewall = LP.turbines
AI.engine_mount_truss = LP.mount_truss_lf40
# R3 wings / gear / stores (design 3.5, 6): strengthened gear, RWR tip windows instead of the period lamp, the 30 mm muzzle empties
import lf40_wings as LW          # after build_a6m2: binds the fresh a6m2_parts / a6m2_internals
AP.build_gear = LW.build_gear_lf40
AP.nav_lamp = LW.tip_rwr
AP.build_details = LW.build_details_lf40
# R4 cockpit + canopy (design 3.6, 4, 15 R4): the period cockpit is REPLACED by our glass cockpit in memory (a6m2_cockpit has no paint
# face, so the livery pack is unchanged); the canopy is NEW geometry (lf40_canopy) that replaces the A6M2 canopy meshes AFTER the pack
# (the A6M2 canopy parts keep their pack places, like the mast; the new exterior frames borrow their livery UV from them)
import lf40_hook as LH          # R8: the arrestor hook that reaches the wires, and its slot
AP.build_hook = LH.build_hook_lf40
import lf40_cockpit as LK
import lf40_canopy as LC
import lf40_liv as LV           # R6 liveries + hook finish (numbers only)
import lf40_damage as LD         # R5 internals (design 11): avionics bay, armour plate, starter-generators, bolted end frames
if L.R4:
    import a6m2_cockpit as ACK
    ACK.build_cockpit = LK.build_cockpit_lf40
_FEF = AI.fus_end_frame


def _fus_end_frame_lf40(AP_, mb, y_end, toward, seed, skip=None, **kw):
    """R2 attempt 2: the engine part's aft end frame opens where the exhaust recesses cut the skin (as it opens at the gun troughs)."""
    if kw.get('part') == 'fus_engine':
        sk0 = skip
        skip = lambda p: (sk0 is not None and sk0(p)) or LP.in_exhaust_cut(p)
    return _FEF(AP_, mb, y_end, toward, seed, skip=skip, **kw)


AI.fus_end_frame = _fus_end_frame_lf40


def log(*a):
    print('[lf40]', *a)


def empties():
    return [Part(n, parent, tuple(LP.empty_pos(n, p)), None, info=dict(kind='empty', note=note)) for n, parent, p, note in L.EMPTIES]   # exhaust IR points at the slot mouths (R2 attempt 2)


def rename_pass():
    n = 0
    for a, b in L.RENAME.items():
        ob = bpy.data.objects.get(a)
        if ob is not None:
            ob.name = b
            if ob.data is not None and hasattr(ob.data, 'name'):
                ob.data.name = b
            n += 1
    for a, b in L.RENAME_COLLECTIONS.items():
        c = bpy.data.collections.get(a)
        if c is not None:
            c.name = b
    return n


def remove_mast(objs):
    gone = []
    for n in L.REMOVE_OBJECTS:
        ob = bpy.data.objects.get(n)
        if ob is None:
            continue
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        objs.pop(n, None)
        gone.append(n)
    return gone


def hook_finish(mats):
    """R6 (USER 2026-11-29): the A6M2 hook's yellow tip faces take the bare-steel 'hook_tip' material; the arm keeps 'hook' (now the
    satin dark grey of lf40_liv.HOOK_ARM). Material slots only: no vertex moves, the livery atlas is untouched."""
    ob = bpy.data.objects.get('tailhook')
    if ob is None:
        return 'no tailhook object'
    n = 0
    for sl in ob.material_slots:
        if sl.material is not None and sl.material.name == 'hookyellow':
            sl.material = mats['hook_tip']
            n += 1
    if n == 0:
        ob.data.materials.append(mats['hook_tip'])
    left = [sl.material.name for sl in ob.material_slots if sl.material]
    return dict(slots_swapped=n, materials=left)


def remove_empties(objs):
    gone = []
    for n in L.REMOVE_EMPTIES:
        ob = bpy.data.objects.get(n)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
            objs.pop(n, None)
            gone.append(n)
    return gone


def lf40_contract(c, parts, root_c):
    by = {p.name: p for p in parts}

    def U(v):
        dd = V(v) - root_c
        return [round(dd.x, 4), round(dd.z, 4), round(dd.y, 4)]
    c['meta'] = dict(generator='blender/lf40/build_lf40.py (imports blender/a6m2/build_a6m2.py r8o, never edits it)', aircraft='LF-40 Zero',
                     jsonKey=L.KEY, round='R4' if L.R4 else 'R3', base='A6M2 r8o', frame='Unity: x right, y up, z forward; origin = LF40_root = CoM at combat trim (fuel 70 %)',
                     placeholders=(('none: R6 bakes the eight liveries (build_textures_lf40.py)' if LV.R6 else 'livery (R6)') if L.R4 else 'canopy (A6M2, R4), cockpit (A6M2, R4), livery (R6)'))
    c['mass_rows'] = [[L.RENAME.get(r[0], 'LF40' if r[0] == L.ROOT_BUILD else r[0])] + list(r[1:]) for r in c['mass_rows']]
    c['attach'] = [a for a in c['attach'] if a['obj'] not in L.REMOVE_ATTACH]
    prop = c.pop('prop')
    c['props'] = dict(aft=dict(part='prop_aft', hub='prop_hub_aft', plane=U(by['prop'].pivot), blades=['prop_blade_aft_%d' % k for k in range(3)], turn=1),
                      fwd=dict(part='prop_fwd', hub='prop_hub_fwd', plane=U(by['prop_fwd'].pivot), blades=['prop_blade_fwd_%d' % k for k in range(3)], turn=-1),
                      tip_radius=prop['tip_radius'], spinner_back_y=prop['spinner_back_y'], row_gap=L.ROW_GAP)
    c['empties'] = {n: U(by[n].pivot) for n, *_ in L.EMPTIES}
    c['removed'] = list(L.REMOVE_OBJECTS)
    c['removed_empties'] = list(L.REMOVE_EMPTIES)
    if 'guns' in c:
        c['guns'].pop('type97', None)
    c['nose'] = dict(round='R2', prop_shift=L.PROP_SHIFT, split_y=L.SPLIT_Y, split_gap=L.SPLIT_GAP, cone_tip_y=round(L.SPLIT_Y + L.SPLIT_GAP / 2 + L.FWD_CONE[-1][0], 4),
                     colliders=dict(aft='prop_aft_colmesh', fwd='prop_fwd_colmesh'), sensor_fairings=['sensor_fairing_L', 'sensor_fairing_R'],
                     cores=dict(x=L.CORE_X, y=list(L.CORE_Y), r=L.CORE_R, can_r=L.CAN_R))
    c['hook'] = 'kept (decision 0, user 2026-11-28); R8: our own longer arm hinged in fus_rear, the A6M2 slot lengthened forward, stock TailHook in LF40Build'
    c['tailhook']['cast'] = U(L.HOOK['cast'])
    c['tailhook']['slot_y0'] = U((0, L.HOOK['slot_y0'], 0))[2]
    return c


def lf40_r3_contract(parts, root_c, facts, wd):
    by = {p.name: p for p in parts}

    def U(v):
        dd = V(v) - root_c
        return [round(dd.x, 4), round(dd.z, 4), round(dd.y, 4)]
    hp = {n: U(by[n].pivot) for n in facts['hardpoints']}
    return dict(round='R3', hardpoints=hp, pylons={n: dict(part=by[n].parent, hardpoint=by[n].info['hardpoint']) for n in by if n.startswith('pylon_')},
                options=L.PYLON_STOCK_OPTIONS, guns=dict(barrels=['gun30_L', 'gun30_R'], bays=['gun30_bay_L', 'gun30_bay_R'],
                muzzle=dict(L=U(by['muzzle_cannon_L'].pivot), R=U(by['muzzle_cannon_R'].pivot)), flash=dict(L=U(by['flash_cannon_L'].pivot), R=U(by['flash_cannon_R'].pivot)),
                bay=facts.get('gun_bay'), cleared=facts.get('gun_bay_cleared')),
                strips={n: by[n].parent for n in L.STRIP_NAMES}, gear=facts.get('gear'), tips=facts.get('tips'), fus_strip=facts.get('fus_strip'), well_detail=wd,
                borrow_worst_mm=facts.get('borrow_worst_mm'))


CANOPY_PARTS = ('canopy_windscreen', 'canopy_hood', 'canopy_rear', 'ckcanopy_fixed', 'ckcanopy_hood')


def borrow_uvs_bvh(new_mb, old_mbs):
    """every paint face of new_mb takes the packed livery UV of the nearest point on the old meshes' paint faces (BVH nearest +
    barycentric): the atlas is not repacked; returns the worst distance (m)."""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform, closest_point_on_tri
    vs, tris, uvs = [], [], []
    for m in old_mbs:
        for f in m.faces:
            if f['mat'] != 'paint' or 'uv_packed' not in f:
                continue
            pts = [m.verts[i] for i in f['idx']]
            for k in range(1, len(pts) - 1):
                b = len(vs)
                vs += [pts[0], pts[k], pts[k + 1]]
                tris.append((b, b + 1, b + 2))
                uvs.append((f['uv_packed'][0], f['uv_packed'][k], f['uv_packed'][k + 1]))
    if not tris:
        raise SystemExit('borrow_uvs_bvh: no packed paint faces on the A6M2 canopy')
    T = BVHTree.FromPolygons(vs, tris)
    worst = 0.0
    for f in new_mb.faces:
        if f['mat'] != 'paint':
            continue
        # ONE old triangle per new face (the one nearest the face centre): every vertex maps by its projection onto that triangle,
        # clamped inside it, so a face never spans two atlas islands (per-vertex nearest points did: 'livery UV sanity', 1,155 faces)
        pts = [new_mb.verts[i] for i in f['idx']]
        cen = sum(pts, V()) / len(pts)
        loc, nrm, ti, d = T.find_nearest(cen)
        worst = max(worst, d)
        a, b_, c = (vs[j] for j in tris[ti])
        ua, ub, uc = uvs[ti]
        out = []
        for q in pts:
            pq = closest_point_on_tri(q, a, b_, c)
            w = barycentric_transform(pq, a, b_, c, V((ua[0], ua[1], 0)), V((ub[0], ub[1], 0)), V((uc[0], uc[1], 0)))
            out.append((w.x, w.y))
        f['uv_packed'] = out
    return worst


def replace_canopy(byn):
    """R4: the five A6M2 canopy parts keep their names, parents and pack places; their meshes become the new LF-40 canopy."""
    pieces = LC.build_canopy_lf40()
    old_ext = [byn[n].mesh for n in ('canopy_windscreen', 'canopy_hood', 'canopy_rear')]
    worst = {}
    for n in CANOPY_PARTS:
        p = byn[n]
        mb = pieces[n].mb
        if n.startswith('canopy_'):
            worst[n] = round(borrow_uvs_bvh(mb, old_ext) * 1000, 2)
        p.mesh = mb
        c = sum(mb.verts, V()) / len(mb.verts)
        p.pivot = V((0, c.y, 0.85))
        if n == 'canopy_hood':
            p.info['slide_m'] = L.CAN_SLIDE
    return dict(parts=list(CANOPY_PARTS), borrow_worst_mm=worst, log=LC.LOG, tags={n: [t[0] for t in LC.TAGS[n]] for n in CANOPY_PARTS})


def tag_groups(objs, byn):
    """vertex groups 'bow_*', 'rail_*', 'pane_*', 'glass_*' ... from lf40_canopy.TAGS (create_objects keeps the used vertices in order)."""
    n_ = 0
    for name, tags in LC.TAGS.items():
        ob = objs.get(name)
        mb = byn[name].mesh
        used = sorted({i for f in mb.faces for i in f['idx']})
        rm = {o: k for k, o in enumerate(used)}
        for tag, a, b in tags:
            vg = ob.vertex_groups.get(tag) or ob.vertex_groups.new(name=tag)
            idx = [rm[i] for i in range(a, b) if i in rm]
            vg.add(idx, 1.0, 'REPLACE')
            n_ += 1
    return n_


def ck_atlas_off(objs):
    import a6m2_ck_atlas as CA
    n = 0
    for ob in objs.values():
        if ob.type != 'MESH':
            continue
        me = ob.data
        lay = me.uv_layers.get('ckatlas') or me.uv_layers.new(name='ckatlas', do_init=False)
        for li in range(len(lay.data)):
            lay.data[li].uv = CA.OUTSIDE
        n += len(me.polygons)
        if 'livery' in me.uv_layers:
            me.uv_layers.active = me.uv_layers['livery']
    return n


def r4_contract(rc, root_c, byn):
    def U(v):
        dd = V(v) - root_c
        return [round(dd.x, 4), round(dd.z, 4), round(dd.y, 4)]
    Y = L.CAN_Y
    ws = LC.LOG.get('windscreen', {})
    return dict(round='R4', eye_blender=list(L.EYE_R4), eye=U(L.EYE_R4),
                canopy=dict(level_h=L.CAN_LEVEL_H, profile=list(L.CAN_PROFILE), lift_band=L.CAN_LIFT_BAND, hood_lift=L.CAN_HOOD_LIFT,
                            slide_m=L.CAN_SLIDE, hinge_drop_m=L.CAN_HINGE_DROP, stations={k: round(v, 4) for k, v in Y.items()},
                            hood_aft_bow=list(L.CAN_HOOD_AFT_SPAN), rear_front_bow=list(L.CAN_REAR_FRONT_SPAN), split_y=round(Y['split'], 4),
                            foot_z=round(LC.section_half(Y['hood_aft'], 'ext')[0].z, 4), windscreen=ws, rails=LC.LOG.get('rails'),
                            borrow_worst_mm=rc['borrow_worst_mm'], tags=rc['tags']),
                cockpit=dict(LK.LOG, stock=dict(stick=dict(obj='cockpit_stick', mesh='fighter1_joystick', material='hotas', range=9),
                                                throttle=dict(obj='cockpit_throttle', mesh='fighter1_throttle', material='hotas', rotation=True, range=6.5),
                                                seat='ejectionSeat on the stock pilot figure (Pilot.ejectionSeat true)', screen='cockpit_screen_c = tacScreenDisplay')),
                removed_period_cockpit='a6m2_cockpit.build_cockpit replaced in memory (no dials, sight, breeches, period seat / stick / throttle / walls)')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.abspath(os.path.join(HERE, '..', '..', 'assets', 'model_lf40', 'lf40.blend'))
    if os.path.normcase(os.path.dirname(out)).endswith(os.path.normcase(os.path.join('assets', 'model_a6m2'))):
        raise SystemExit('refusing to write into assets/model_a6m2')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    B.MATERIALS = dict(BA.MATERIALS, sensor_glass=L.SENSOR_GLASS, light_off=L.LIGHT_OFF, dielectric=L.DIELECTRIC)
    if L.R4:
        B.MATERIALS.update(L.R4_MATERIALS)
    if LV.R6:                                     # R6 (USER 2026-11-29): the hook gets a modern finish, no yellow tip
        B.MATERIALS.update(hook=LV.HOOK_ARM, hook_tip=LV.HOOK_TIP)
    if LV.R6B:                                    # R6 attempt 2: modern bay / inner-skin / spinner finishes (no aotake, cockpit green, chrome)
        B.MATERIALS.update(LV.MODERN)
    mats = B.make_materials()
    parts = AP.build_exterior()                   # R2: the nose builders above + both prop rows (build_prop_lf40)
    for p in parts:                               # R2: the aft prop PART (an empty; Unity's prop_aft) sits at its shifted hub plane
        if p.name == 'prop':
            p.pivot = V((0, S.PROP_PLANE_Y * S.K + L.PROP_SHIFT, 0))
    parts += empties()                            # appended: the A6M2 paint faces keep their pack order
    for p in parts:
        p.uv_group = BA.uv_group(p.name)
    root_c, mass, rows = BA.com(parts)
    log(f'CoM {tuple(round(c, 4) for c in root_c)} parts+fuel {mass:.0f} kg')
    parts.insert(0, Part('A6M2_root', None, tuple(root_c), None, info=dict(note=f'CoM (fuel {BA.FUEL_FRACTION:.0%}), {mass:.0f} kg')))
    flipped = BA.flip_backside_uvs(parts)
    usage, m_per_uv = B.pack_livery(parts)
    byn = {p.name: p for p in parts}
    log('exhaust recesses: skin faces cut out of fus_engine after the pack', LP.exhaust_slots(byn['fus_engine']),
        'bend ratio L / R', round(LP.bend_ratio(-1), 2), round(LP.bend_ratio(1), 2))
    fair = LP.sensor_fairings(byn['fus_engine'], byn['fus_center'])    # AFTER the pack: livery UV borrowed from the skin under them
    for p in fair:
        p.uv_group = BA.uv_group(p.name)
    parts += fair
    log('sensor fairings', [p.name for p in fair])
    r4_canopy = None
    if L.R4:
        r4_canopy = replace_canopy(byn)
        log('R4 canopy (new geometry):', json.dumps({k: v for k, v in r4_canopy.items() if k in ('parts', 'borrow_worst_mm')}))
    r3, r3_facts = LW.after_pack(byn)               # R3: 30 mm guns + bays, pylons + hardpoints, 11 gear-down strips, LED lenses (after the pack)
    for p in r3:
        p.uv_group = BA.uv_group(p.name)
    parts += r3
    log('R3 objects', len(r3), json.dumps({k: v for k, v in r3_facts.items() if k in ('borrow_worst_mm', 'hardpoints')}))
    r5_facts = None
    if L.R5:                                        # R5 internals / damage (design 11): separate objects, no paint face (the pack is unchanged)
        r5, r5_facts = LD.after_pack(dict(byn, **{p.name: p for p in fair}))
        for p in r5:
            p.uv_group = BA.uv_group(p.name)
        parts += r5
        r5_facts['objects'] = [p.name for p in r5]
        log('R5 objects', json.dumps(r5_facts)[:600])
    coll = bpy.data.collections.new('A6M2')
    sc.collection.children.link(coll)
    objs = B.create_objects(parts, mats, coll)
    if L.R4:
        log('R4 vertex groups', tag_groups(objs, byn))
    log('unified root mesh', BA.unify_root(objs), 'faces')
    if AP.OPEN_BREAKS:
        log('open root breaks', BA.open_root_breaks(objs))
    wd = None
    if AP.WELL_DETAIL:
        wd = BA.well_detail(objs)
        log('well detail', wd)
    import bmesh
    welded = 0
    for ob in objs.values():
        if ob.type != 'MESH':
            continue
        bm = bmesh.new(); bm.from_mesh(ob.data)
        n0 = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        welded += n0 - len(bm.verts)
        bm.to_mesh(ob.data); bm.free()
        try:
            ob.data.set_sharp_from_angle(angle=math.radians(38))
        except Exception:
            pass
    BA.prop_tip_uvs(objs)
    log('R8 hook slot (faces cut / added):', LH.extend_slot(objs))
    log('unified skin normals on', BA.unify_skin_normals(objs), 'paint loops')
    if L.R4:
        log('R4: no A6M2 cockpit atlas (the cockpit changed; R6 bakes the LF-40 one): ckatlas set outside on', ck_atlas_off(objs), 'faces')
    else:
        log('cockpit atlas on', BA.pack_ck_atlas(objs), 'faces')
    r3_facts['gun_bay_cleared'] = {L_: LW.clear_gun_bay_obj(objs[f'wing_inner_{L_}'], r3_facts['bay_rx'][L_]) for L_ in 'LR'}   # R3: after every weld
    log('gun bay cleared (faces, pieces):', r3_facts['gun_bay_cleared'])
    if L.R5:
        pr = LD.prune_bolts(objs)                   # R5: bolt heads that cut the BUILT part (well lining, opened root breaks) are left out
        for k, v in pr.items():
            r5_facts['bolts'][k]['pruned_built'] = v // 14
            r5_facts['bolts'][k]['bolts'] -= v // 14
        log('R5 bolts pruned on the built parts (vertices):', pr)
    log('mast removed (design 3.5):', remove_mast(objs))
    if LV.R6:
        log('R6 hook finish (no yellow tip):', hook_finish(mats))
    contract = lf40_contract(BA.contract(parts, V(root_c), mass, rows), parts, V(root_c))
    contract['r3'] = lf40_r3_contract(parts, V(root_c), r3_facts, wd)
    contract['lights'] = dict(gear=list(L.STRIP_NAMES), nav=dict(L='navlight_L', R='navlight_R'))
    if L.R4:
        contract['r4'] = r4_contract(r4_canopy, V(root_c), byn)
    if L.R5:
        contract['r5'] = dict(round='R5', internals=r5_facts, damage='design 11: open break faces (A6M2 r8o, C1-C11) + the R5 internals; armour / joints / tanks in LF40Build (R5 block)')
    log('Type 97 empties removed (R2):', remove_empties(objs))
    log('renamed', rename_pass(), 'objects')
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    stats = dict(objects=len([o for o in bpy.data.objects]), tris=tris, welded=welded, livery_usage=round(usage, 4), metres_per_uv=round(m_per_uv, 3),
                 cg_blender=[round(x, 3) for x in root_c], mass=round(mass, 1), flipped=flipped)
    sc['b25_build_stats'] = json.dumps(stats)
    log(json.dumps(stats))
    with open(os.path.join(os.path.dirname(out), 'lf40_contract.json'), 'w') as f:
        json.dump(contract, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    log('saved', out)


if __name__ == '__main__':
    main()
