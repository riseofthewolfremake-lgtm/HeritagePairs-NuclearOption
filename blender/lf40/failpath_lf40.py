"""LF-40 failure paths: break the BUILT blend in memory in one named way, then run the full model check on it (the blend is never saved).

  blender --background assets/model_lf40/lf40.blend --python-exit-code 0 --python blender/lf40/failpath_lf40.py -- --mutate NAME --out X.json

A failure path proves a row can fail: the stubs (tools/stub_tests_lf40_r4.py) require the named row(s) to FAIL in X.json and to PASS in
the real lf40_check.json. Mutations (each one deliberate defect, nothing else touched):
  pylon_lowered       R4 step 0: pylon_inner_L moved 20 mm down (its top 5 mm BELOW the wing skin behind the rake)
  pylon_shallow       pylon_inner_L moved 12 mm down (top ~2.5 mm inside the skin: fails the bury cast; the wall-step rays fail too, 6.4 mm)
  rail_step           R4 (a): the hood's exterior mid rails lifted 6 mm over the last 0.10 m before the hood aft bow
  rail_out            R4 (b): one rear-glazing mid-rail end pushed 8 mm out past the rear front bow's outer surface
  rail_droop          R4 (c): the hood's exterior mid rails dipped 5 mm in a bump between the split and the aft bow
  sill_lift           R4 (d): the hood's exterior sill rails lifted 25 mm (their buried lower edge comes up out of the skin)
  bow_lean            R4 (e): the rear glazing's end bow leaned 12 deg aft about its foot line
  glass_out           R4 (g): a band of hood glass pushed 6 mm outward under the split bow
  hood_tight          R4 (f): the hood (both layers) shrunk 3 % about its centre (its front bow into the windscreen bow, aft bow into the rear glazing)
  ws_warp             R4 (g): one windscreen front-pane vertex pushed 3 mm off the pane plane
  pane_through        R4 cockpit: the centre display moved 6 mm into the panel face (z-fight / through)
  ws_notch            R4 attempt 2: every exterior frame face within 35 mm of the right front-pane corner B deleted (a gap at the joint)
  ws_proud            R4 attempt 2: a 6 mm plate on the loop's top bar 10..30 mm from B (a proud bar end, a 6 mm edge on the joint line)
  tub_up              R4 attempt 2: the cockpit tub raised 30 mm (kept as a record: it does NOT fail the foot row - the raised walls stay
                      under the canopy glass and the skin)
  coaming_wide        R4 attempt 2: the coaming widened x 1.20 (its lip corners stand beside the glazing: foot-wedge gate)
  art_toggles_180     R4 attempt 3: the toggles plate's UVs turned 180 deg (attempt 2's upside-down CONTRAST / BRIGHT plate)
  art_fuel_90         R4 attempt 3: the fuel plates' UVs turned a quarter (attempt 2's sideways FUEL plate)
  art_placard_90      R4 attempt 3: the placard plates' UVs turned a quarter the other way (attempt 2's sideways placard)
  art_master_mirror   R4 attempt 3: the master-caution plates' UVs mirrored left-right (upright but back-to-front lettering)
  r5_float            R5: the avionics rails deleted (the three units float over the beams)              -> 'LF-40 R5 joined'
  r5_cut              R5: the starter-generators pushed 50 mm outboard (into the fire cans)               -> 'LF-40 R5 no interpenetration'
  r5_seat             R5: the armour plate moved 200 mm forward (into the stock seat back)                -> 'LF-40 R5 armour plate behind'
  r5_gear             R5: gear_main_L_strut parented to the root (it would stay when wing_inner_L goes)   -> 'LF-40 R5 gear goes with'
  r5_hole             R5: the front cone's aft-facing base faces deleted (hole when the row is shot off)  -> 'LF-40 R5 detached parts closed'
  r5_bolts_plane      R5: the fus_rear front bolt ring moved 40 mm toward its break (off its frame)       -> 'LF-40 R5 inside the airframe'
  r5_noback           R5: fairing_back_L deleted (the R2 trough see-through returns)                      -> 'LF-40 R5 objects present'
  R5 attempt 2 (visual review of e134eb1); r5_float now deletes the tray and the beams (attempt 2 has no rails):
  r5_unit_lift        the rightmost avionics unit lifted 12 mm off the tray (an air gap under it)        -> 'LF-40 R5 avionics units seated'
  r5_unit_hidden      the leftmost unit moved straight behind the longest unit (attempt 1's hidden unit) -> 'LF-40 R5 avionics units seen'
  r5_unit_pillow      the largest unit replaced by the attempt-1 superellipsoid (n 5) of the same size  -> 'LF-40 R5 avionics units hard-edged'
  r5_nohead           the head plate, its brackets and braces deleted (attempt 1: seat bucket only)     -> 'LF-40 R5 armour covers'
  r5_armour_glass     the head plate group widened x 1.15 about the centreline (edges into the glazing) -> 'LF-40 R5 armour clear of the glazing'
  r5_armour_hidden    the head plate group narrowed x 0.55 (hidden behind the stock headrest)           -> 'LF-40 R5 armour seen'
  r5_gen_mirror       the right starter-generator replaced by a mirror of the left one                  -> 'LF-40 R5 starter-generators not a mirrored'
"""
import bpy, sys, os, math, runpy
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MUT = argv[argv.index('--mutate') + 1]
OUT = os.path.abspath(argv[argv.index('--out') + 1])
O = bpy.data.objects


def move_obj(name, d):
    o = O[name]
    o.matrix_world = Matrix.Translation(V(d)) @ o.matrix_world


def edit_verts(name, fn):
    o = O[name]
    Mw, Mi = o.matrix_world, o.matrix_world.inverted()
    n = 0
    for v in o.data.vertices:
        w = Mw @ v.co
        w2 = fn(w)
        if w2 is not None:
            v.co = Mi @ w2; n += 1
    o.data.update()
    return n


def rail_verts(name, pred):
    """vertices of the generator-tagged rail pieces (vertex group 'rail_*') that pass pred(world point, group name)."""
    o = O[name]
    gi = {g.index: g.name for g in o.vertex_groups}
    out = []
    for v in o.data.vertices:
        for g in v.groups:
            nm = gi.get(g.group, '')
            if nm.startswith('rail_') and pred(o.matrix_world @ v.co, nm):
                out.append(v.index); break
    return out


def shift_group(name, pred, delta_fn):
    o = O[name]
    Mw, Mi = o.matrix_world, o.matrix_world.inverted()
    idx = set(rail_verts(name, pred))
    for i in idx:
        w = Mw @ o.data.vertices[i].co
        o.data.vertices[i].co = Mi @ (w + delta_fn(w))
    o.data.update()
    return len(idx)


import json
C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'lf40_contract.json')))
R4 = C.get('r4', {}).get('canopy', {})
done = None
if MUT == 'pylon_lowered':
    move_obj('pylon_inner_L', (0, 0, -0.020)); done = 'pylon_inner_L -20 mm'
elif MUT == 'pylon_shallow':
    move_obj('pylon_inner_L', (0, 0, -0.012)); done = 'pylon_inner_L -12 mm'
elif MUT == 'rail_step':
    ya = R4['hood_aft_bow'][1]
    n = shift_group('canopy_hood', lambda w, g: g.startswith('rail_mid') and ya < w.y < ya + 0.10, lambda w: V((0, 0, 0.006 * min(1.0, (ya + 0.10 - w.y) / 0.05))))
    done = f'{n} hood mid-rail vertices lifted'
elif MUT == 'rail_out':
    yb = R4['rear_front_bow'][0]
    n = shift_group('canopy_rear', lambda w, g: g.startswith('rail_mid') and w.x > 0 and w.y > yb - 0.03, lambda w: V((0.008, 0, 0.004)))
    done = f'{n} rear mid-rail end vertices pushed out'
elif MUT == 'rail_droop':
    ys, ya = R4['split_y'], R4['hood_aft_bow'][0]
    yc = 0.5 * (ys + ya)
    n = shift_group('canopy_hood', lambda w, g: g.startswith('rail_mid') and abs(w.y - yc) < 0.05,
                    lambda w: V((0, 0, -0.005 * math.cos(math.pi * (w.y - yc) / 0.10) ** 2)))
    done = f'{n} hood mid-rail vertices dipped'
elif MUT == 'sill_lift':
    n = shift_group('canopy_hood', lambda w, g: g.startswith('rail_sill'), lambda w: V((0, 0, 0.025)))
    done = f'{n} hood sill vertices lifted 25 mm'
elif MUT == 'bow_lean':
    o = O['canopy_rear']
    gi = {g.index: g.name for g in o.vertex_groups}
    end = 'bow_rear_end'
    Mw, Mi = o.matrix_world, o.matrix_world.inverted()
    zf = R4['foot_z']
    a = math.radians(12)
    k = 0
    for v in o.data.vertices:
        if any(gi.get(g.group) == end for g in v.groups):
            w = Mw @ v.co
            h = w.z - zf
            v.co = Mi @ V((w.x, w.y - h * math.sin(a), zf + h * math.cos(a))); k += 1
    o.data.update(); done = f'{end} leaned 12 deg aft about the foot line ({k} vertices)'
elif MUT == 'glass_out':
    ys = R4['split_y']
    o = O['canopy_hood']
    mats = [m.name for m in o.data.materials]
    Mw, Mi = o.matrix_world, o.matrix_world.inverted()
    vs = set()
    for p in o.data.polygons:
        if mats[p.material_index] == 'glass':
            vs |= set(p.vertices)
    k = 0
    for i in vs:
        w = Mw @ o.data.vertices[i].co
        if abs(w.y - ys) < 0.03 and w.z > R4['foot_z'] + 0.10:
            nrm = V((w.x, 0, w.z - 0.40)).normalized()
            o.data.vertices[i].co = Mi @ (w + nrm * 0.006); k += 1
    o.data.update(); done = f'{k} hood glass vertices pushed out under the split bow'
elif MUT == 'hood_tight':
    for nm in ('canopy_hood', 'ckcanopy_hood'):
        o = O[nm]
        c = sum((o.matrix_world @ v.co for v in o.data.vertices), V()) / len(o.data.vertices)
        edit_verts(nm, lambda w, c=c: c + (w - c) * 0.97)
    done = 'hood x 0.97'
elif MUT == 'ws_warp':
    o = O['canopy_windscreen']
    gi = {g.name: g.index for g in o.vertex_groups}
    gid = gi['pane_front']
    vi = [v.index for v in o.data.vertices if any(g.group == gid for g in v.groups)]
    v = o.data.vertices[vi[len(vi) // 2]]
    v.co = v.co + (o.matrix_world.inverted().to_3x3() @ V((0, 0.003, 0)))
    o.data.update(); done = 'front pane vertex 3 mm off its plane'
elif MUT == 'pane_through':
    move_obj('cockpit_screen_c', (0, 0.006, 0)); done = 'centre display 6 mm forward'
elif MUT == 'ws_notch':
    # the frame faces within 35 mm of the right front-pane corner B deleted (glass kept): the loop corner, the knuckle and the post start
    # gone - a gap at the joint as attempt 1 had between its loop and post (the knuckle shares welded vertices, so moving its group is no defect)
    import bmesh
    o = O['canopy_windscreen']
    B = V(R4['windscreen']['ext']['B'])
    mats = [m.name for m in o.data.materials]
    bm = bmesh.new(); bm.from_mesh(o.data)
    Mw = o.matrix_world
    dead = [f for f in bm.faces if mats[f.material_index] != 'glass' and ((Mw @ f.calc_center_median()) - B).length < 0.035]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    done = f'{len(dead)} frame faces within 35 mm of B_R deleted'
elif MUT == 'ws_proud':
    # a 6 mm plate on the loop's top bar 10..30 mm from B_R (group ws_loop): a proud bar end with a 6 mm edge at the joint line
    import bmesh
    o = O['canopy_windscreen']
    w = R4['windscreen']['ext']
    B, npf = V(w['B']), V(w['npf'])
    ub = (V((-B.x, B.y, B.z)) - B).normalized()
    side = ub.cross(npf).normalized()
    Mi = o.matrix_world.inverted()
    c = B + ub * 0.020 + npf * 0.008
    pts = [c + ub * a + side * b + npf * h for h in (-0.003, 0.003) for a in (-0.010, 0.010) for b in (-0.014, 0.014)]
    bm = bmesh.new(); bm.from_mesh(o.data)
    vs = [bm.verts.new(Mi @ p) for p in pts]
    mi = [m.name for m in o.data.materials].index('paint')     # frame material (index 0 is the glass: the gate skips glass faces)
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[k] for k in q]).material_index = mi
    bm.to_mesh(o.data); bm.free()
    g = o.vertex_groups['ws_loop']
    n0 = len(o.data.vertices)
    g.add(list(range(n0 - 8, n0)), 1.0, 'REPLACE')
    o.data.update(); done = 'a 6 mm plate on the top bar 10..30 mm from B_R'
elif MUT == 'coaming_wide':
    o = O['cockpit_coaming']
    edit_verts('cockpit_coaming', lambda w_: V((w_.x * 1.20, w_.y, w_.z)))
    done = 'cockpit_coaming x 1.20 (its lip corners beside the glazing)'
elif MUT == 'tub_up':
    move_obj('cockpit_tub', (0, 0, 0.030)); done = 'cockpit_tub +30 mm'
elif MUT in ('art_toggles_180', 'art_fuel_90', 'art_placard_90', 'art_master_mirror'):
    for p__ in (HERE, os.path.abspath(os.path.join(HERE, '..', 'a6m2')), os.path.abspath(os.path.join(HERE, '..', 'v2'))):
        if p__ not in sys.path:
            sys.path.insert(0, p__)
    import lf40_cockpit as LK_
    reg, k = {'art_toggles_180': ('toggles', 2), 'art_fuel_90': ('fuel', 1), 'art_placard_90': ('placard', 3), 'art_master_mirror': ('master', 0)}[MUT]
    me = O['cockpit_details'].data
    lay = me.uv_layers['livery']
    ia = [m.name for m in me.materials].index('ck_art')
    (bx0, by0, bx1, by1), _ = LK_.ART[reg]
    n = 0
    for p_ in me.polygons:
        if p_.material_index != ia:
            continue
        lis = list(p_.loop_indices)
        uv = [lay.data[li].uv.copy() for li in lis]
        cx = sum(u.x for u in uv) / len(uv) * LK_.ART_PX[0]
        cy = (1.0 - sum(u.y for u in uv) / len(uv)) * LK_.ART_PX[1]
        if not (bx0 <= cx <= bx1 and by0 <= cy <= by1):
            continue
        for j, li in enumerate(lis):
            if MUT == 'art_master_mirror':
                lay.data[li].uv = (( bx0 + bx1) / LK_.ART_PX[0] - uv[j].x, uv[j].y)
            else:
                lay.data[li].uv = uv[(j + k) % len(uv)]
        n += 1
    me.update(); done = f'{reg} plate UVs ' + ('mirrored' if MUT == 'art_master_mirror' else f'cycled {k} corners') + f' on {n} faces'
elif MUT.startswith('r5_'):
    import bmesh

    def drop_islands(name, pred):
        """delete every connected island of an object whose world vertices pass pred(list of points)."""
        o = O[name]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        M = o.matrix_world; seen, gone = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            isl, st = [], [v]
            while st:
                q = st.pop()
                if q.index in seen:
                    continue
                seen.add(q.index); isl.append(q); st += [e.other_vert(q) for e in q.link_edges]
            if pred([M @ q.co for q in isl]):
                gone += isl
        bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()
        return len(gone)
    def bm_islands(name):
        """(object, bmesh, matrix, [island vertex lists])."""
        o = O[name]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        seen, out = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            isl, st = [], [v]
            while st:
                q = st.pop()
                if q.index in seen:
                    continue
                seen.add(q.index); isl.append(q); st += [e.other_vert(q) for e in q.link_edges]
            out.append(isl)
        return o, bm, o.matrix_world, out

    def ext(M, isl):
        P = [M @ q.co for q in isl]
        return V((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P))), V((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))

    def units(M, isls):
        """the avionics unit islands (all three extents > 60 mm), left to right."""
        u = [(ext(M, i), i) for i in isls]
        u = [x for x in u if min(x[0][1] - x[0][0]) > 0.06]
        return sorted(u, key=lambda x: x[0][0].x)
    if MUT == 'r5_float':          # attempt 2: the tray and both cross beams removed (the units, clamps and harness float)
        n = drop_islands('avionics_rear', lambda P: (max(p.x for p in P) - min(p.x for p in P)) > 0.6 and (max(p.z for p in P) - min(p.z for p in P)) < 0.03)
        done = f'avionics_rear tray + beams deleted ({n} vertices)'
    elif MUT in ('r5_unit_lift', 'r5_unit_hidden', 'r5_unit_pillow'):
        o, bm, M, isls = bm_islands('avionics_rear')
        Mi = M.inverted()
        us = units(M, isls)
        if MUT == 'r5_unit_lift':
            (lo, hi), isl = us[-1]
            for q in isl:
                q.co = Mi @ (M @ q.co + V((0, 0, 0.012)))
            done = f'rightmost unit (x {(lo.x + hi.x) / 2:+.3f}) lifted 12 mm'
        elif MUT == 'r5_unit_hidden':
            (lo, hi), isl = us[0]
            (lj, hj), _ = max(us, key=lambda x: (x[0][1] - x[0][0]).y)
            d = V(((lj.x + hj.x) / 2 - (lo.x + hi.x) / 2, (lj.y - 0.010) - hi.y, lj.z - lo.z))
            for q in isl:
                q.co = Mi @ (M @ q.co + d)
            done = f'leftmost unit moved {tuple(round(c, 3) for c in d)} (straight behind the longest unit)'
        else:
            (lo, hi), isl = max(us, key=lambda x: (x[0][1] - x[0][0]).length)
            bmesh.ops.delete(bm, geom=isl, context='VERTS')
            for p__ in (HERE, os.path.abspath(os.path.join(HERE, '..', 'a6m2')), os.path.abspath(os.path.join(HERE, '..', 'v2'))):
                if p__ not in sys.path:
                    sys.path.insert(0, p__)
            import a6m2_internals as AI_
            from b25h_geom import MeshBuf as MB_
            mb_ = MB_()
            AI_.rcell(mb_, (lo + hi) / 2, tuple((hi - lo) / 2), axis='y', n=5.0, N=24, M=12, mat='metal_dark')
            vv = [bm.verts.new(Mi @ V(p)) for p in mb_.verts]
            mi = [m.name for m in o.data.materials].index('metal_dark')
            for f_ in mb_.faces:
                try:
                    bm.faces.new([vv[i] for i in f_['idx']]).material_index = mi
                except ValueError:
                    pass
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            done = 'largest unit replaced by the attempt-1 superellipsoid (n 5)'
        bm.to_mesh(o.data); bm.free(); o.data.update()
    elif MUT in ('r5_nohead', 'r5_armour_glass', 'r5_armour_hidden'):
        o, bm, M, isls = bm_islands('armour_seat')
        Mi = M.inverted()
        head = [i for i in isls if ext(M, i)[0].z > 0.55]
        verts = [q for i in head for q in i]
        if MUT == 'r5_nohead':
            bmesh.ops.delete(bm, geom=verts, context='VERTS'); done = f'head plate + brackets + braces deleted ({len(head)} islands)'
        else:
            k = 1.15 if MUT == 'r5_armour_glass' else 0.55
            for q in verts:
                w = M @ q.co
                q.co = Mi @ V((w.x * k, w.y, w.z))
            done = f'head plate group x {k} in x ({len(head)} islands)'
        bm.to_mesh(o.data); bm.free(); o.data.update()
    elif MUT == 'r5_gen_mirror':
        o, bm, M, isls = bm_islands('engine_accessories')
        Mi = M.inverted()
        right = [q for i in isls if ext(M, i)[0].x > 0 for q in i]
        bmesh.ops.delete(bm, geom=right, context='VERTS')
        left_f = [f for f in bm.faces if all((M @ v.co).x < 0 for v in f.verts)]
        dup = bmesh.ops.duplicate(bm, geom=left_f)
        for q in [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]:
            w = M @ q.co
            q.co = Mi @ V((-w.x, w.y, w.z))
        bmesh.ops.reverse_faces(bm, faces=[g for g in dup['geom'] if isinstance(g, bmesh.types.BMFace)])
        bm.to_mesh(o.data); bm.free(); o.data.update(); done = 'right generator = mirror of the left'
    elif MUT == 'r5_cut':          # the starter-generators pushed 50 mm outboard into the fire cans
        edit_verts('engine_accessories', lambda w_: V((w_.x + math.copysign(0.05, w_.x), w_.y, w_.z))); done = 'engine_accessories +-50 mm in x'
    elif MUT == 'r5_seat':         # the armour plate moved 200 mm forward (into the stock seat back)
        move_obj('armour_seat', (0, 0.20, 0)); done = 'armour_seat +200 mm in y'
    elif MUT == 'r5_gear':         # the left main leg parented to the root (it would stay behind when wing_inner_L is shot off)
        o = O['gear_main_L_strut']; Mw = o.matrix_world.copy(); o.parent = O['fus_center']; o.matrix_world = Mw; done = 'gear_main_L_strut parent -> fus_center'
    elif MUT == 'r5_hole':         # the front cone's aft-facing base faces deleted (a hole when the front row is shot off)
        o = O['prop_hub_fwd']; bm = bmesh.new(); bm.from_mesh(o.data); M3 = o.matrix_world.to_3x3()
        gone = [f for f in bm.faces if (M3 @ f.normal).normalized().y < -0.9]
        bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update(); done = f'prop_hub_fwd {len(gone)} aft-facing faces deleted'
    elif MUT == 'r5_bolts_plane':  # the fus_rear front bolt ring pushed 40 mm toward its break plane (off its frame)
        move_obj('bolts_fus_rear_fwd', (0, 0.04, 0)); done = 'bolts_fus_rear_fwd +40 mm in y'
    elif MUT == 'r5_noback':       # the sensor fairing back layer removed (the R2 see-through returns)
        bpy.data.objects.remove(O['fairing_back_L'], do_unlink=True); done = 'fairing_back_L deleted'
    else:
        raise SystemExit('unknown mutation ' + MUT)
else:
    raise SystemExit('unknown mutation ' + MUT)
print('[failpath]', MUT, done)
sys.argv = [sys.argv[0], '--', '--out', OUT]
try:
    runpy.run_path(os.path.join(HERE, 'check_lf40_model.py'), run_name='__main__')
except SystemExit:
    pass
try:
    d = json.load(open(OUT))
    d['mutation'] = dict(name=MUT, done=done)
    json.dump(d, open(OUT, 'w'), indent=1, default=str)
except Exception as e:
    print('[failpath] no output', e)
