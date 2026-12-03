"""LF-40 R3 model rows (docs/lf40_design.md 15 R3 + 16 lessons that touch R3): run from check_lf40_model.py inside Blender on the built blend.

  run(g) with g = the globals of the A6M2 check (R, world_tris, bvh_of, inside, BY, C, ...). Returns the facts dict (lf40_check.json 'r3').

Rows: 30 mm guns (barrel proud, muzzle / flash empties at the muzzle device, bore line clear 60 m, outside the prop discs + 0.3 m), gun bay
(receiver + belt box inside the wing skin, nothing of the wing_inner mesh through them, belt-box volume for 120 rounds), pylons (five, on
their parts, flat bottom on the hardpoint, not in any collider mesh list, clear of flaps +-60 / flaperons +-30 / doors / the gear sweep),
store boxes (the stock store meshes of every option list at the built hardpoints: contacts, ground, prop discs, barrels, fold hinge),
the 24-step gear sweep (legs + wheels + leg strips vs skins, gun bays and pylons), the strengthened gear (radius ratio), well detail,
11 gear-down strips (names, parents, material, on their surface, parent chain), tip LED lenses + RWR windows + the fold sweep.
The stock store meshes come from the R0 study (stock_geom.npz, read from the user's AssetRipper export by tools/lf40_r0_stock_facts.py);
nothing stock is in the repo.
"""
import bpy, os, sys, json, math
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
STOCK = r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6\stock_geom.npz'


def run(g):
    import lf40_spec as L
    import a6m2_spec as S
    import lf40_r0_math as M
    from lf40_gates import seal_ok
    R, world_tris, bvh_of, inside, C = g['R'], g['world_tris'], g['bvh_of'], g['inside'], g['C']
    O = bpy.data.objects
    res = {}

    def tris_world(o, extra=None, mats=None):
        vs, ts = world_tris(o, mats)
        if extra is not None:
            vs = [extra @ v for v in vs]
        return vs, ts

    def tree(objs, extra=None, mats=None):
        V_, F_ = [], []
        for o in objs:
            vs, ts = tris_world(o, extra.get(o.name) if isinstance(extra, dict) else extra, mats)
            b = len(V_); V_ += vs; F_ += [tuple(i + b for i in t) for t in ts]
        return BVHTree.FromPolygons(V_, F_) if F_ else None

    def family(o):
        return [o] + [c for c in o.children_recursive if c.type == 'MESH']

    # ------------------------------------------------------------------ 30 mm guns
    gun = {}
    allm = [o for o in O if o.type == 'MESH' and not o.hide_render and not o.name.endswith('_colmesh') and not o.name.startswith('ckcanopy_')]
    ALL = tree(allm)
    tip_r = S.PROP_TIP_R * S.K
    hub = O['prop_hub'].matrix_world.translation
    for L_ in 'LR':
        b = O.get(f'gun30_{L_}'); m = O.get(f'muzzle_cannon_{L_}'); f = O.get(f'flash_cannon_{L_}')
        if b is None or m is None or f is None:
            gun[L_] = 'missing'; continue
        vs = [b.matrix_world @ v.co for v in b.data.vertices]
        le_y = S.TYPE99_MUZZLE[1] * S.K
        tip_y = max(v.y for v in vs)
        mp, fp = m.matrix_world.translation, f.matrix_world.translation
        hit = ALL.ray_cast(mp + V((0, 0.001, 0)), V((0, 1, 0)), 60.0)
        gun[L_] = dict(parent=b.parent.name if b.parent else None, proud_m=round(tip_y - le_y, 3), muzzle_ahead_m=round(mp.y - tip_y, 3), flash_to_tip_mm=round(abs(fp.y - tip_y) * 1000, 1),
                       bore_hit=None if hit[0] is None else round((hit[0] - mp).length, 2), r_m=round(math.hypot(mp.x - hub.x, mp.z - hub.z), 3),
                       muzzle_inside_mesh=inside(ALL, mp), mats=sorted(mm.name for mm in b.data.materials))
    res['guns'] = gun
    R(f'LF-40 R3 30 mm guns (design 3.5 / 6.2): barrel {L.GUN_PROUD} m proud of the LE with a muzzle device and a blast fairing on wing_inner, bullet origin '
      f'{L.GUN_BULLET_AHEAD} m ahead of the device and flash at its exit, bore line clear of the whole aircraft for 60 m, origins > disc + 0.3 m',
      all(isinstance(v, dict) and v['parent'] == f'wing_inner_{k}' and abs(v['proud_m'] - L.GUN_PROUD) < 0.01 and 0.02 <= v['muzzle_ahead_m'] <= 0.05
          and v['flash_to_tip_mm'] < 2 and v['bore_hit'] is None and v['r_m'] > tip_r + 0.3 and not v['muzzle_inside_mesh'] and 'paint' in v['mats']
          for k, v in gun.items()), gun)

    # ------------------------------------------------------------------ gun bay
    bay = {}
    for L_ in 'LR':
        o = O.get(f'gun30_bay_{L_}'); w = O.get(f'wing_inner_{L_}')
        if o is None or w is None:
            bay[L_] = 'missing'; continue
        ws = tree([w], mats={'paint'})
        vs, ts = tris_world(o)
        # inside the skin: rays up / down / forward all meet the wing_inner paint (+-x leave through the open break ends, round 2; aft
        # through the open flap / flaperon coves, which belong to the flap / aileron parts)
        out_ = sum(1 for v in vs[::2] if any(ws.ray_cast(v, d_, 5.0)[0] is None for d_ in (V((0, 0, 1)), V((0, 0, -1)), V((0, 1, 0)))))
        bt = BVHTree.FromPolygons(vs, ts)
        wall = tree([w])
        ov = len(bt.overlap(wall))
        tk = [t for t in C.get('tanks', [])] if isinstance(C.get('tanks'), list) else []
        bc = C['r3']['guns']['bay'][L_]['belt']
        vol = 8 * bc['half'][0] * bc['half'][1] * bc['half'][2] * 0.85
        bay[L_] = dict(vertices_outside_skin=out_, overlap_with_wing_inner_tris=ov, belt_volume_m3=round(vol, 4), cleared=C['r3']['guns']['cleared'][L_])
    res['gun_bay'] = bay
    R('LF-40 R3 gun bay (design 3.5 / 11): receiver + belt box + chute inside the wing_inner skin, 0 triangle pairs with the wing_inner mesh (the bay rib and the front-spar '
      'web segments the receiver crosses are out), belt box >= 0.024 m^3 (120 x 30 mm rounds, ~0.2 L each with links)',
      all(isinstance(v, dict) and v['vertices_outside_skin'] == 0 and v['overlap_with_wing_inner_tris'] == 0 and v['belt_volume_m3'] >= 0.024 for v in bay.values()), bay)

    # ------------------------------------------------------------------ gear sweep (24 steps) + obstacles
    info = {L_: json.loads(O[f'gear_main_{L_}_strut']['b25_info']) for L_ in 'LR'}

    def sweep_mats(L_, k, n=24):
        inf = info[L_]
        a = inf['retract_deg'] * k / n
        piv = V(inf['pivot'])
        return Matrix.Translation(piv) @ Quaternion(V(inf['retract_axis_world']), math.radians(a)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
    skin_objs = [O[n] for n in ('fus_center', 'fus_engine', 'wing_inner_L', 'wing_inner_R', 'fus_rear') if n in O]
    SK = tree(skin_objs, mats={'paint'})
    extra_obst = {n: tree([O[n]]) for n in ('gun30_bay_L', 'gun30_bay_R', 'pylon_inner_L', 'pylon_inner_R', 'pylon_centre', 'gun30_L', 'gun30_R') if n in O}
    sweep_hits, obst_hits, buried = [], [], 0
    for k in range(25):
        trees = {}
        for L_ in 'LR':
            st = O[f'gear_main_{L_}_strut']
            Mk = sweep_mats(L_, k)
            fam = family(st)
            vs_all, ts_all = [], []
            for o in fam:
                vs, ts = tris_world(o, Mk)
                b = len(vs_all); vs_all += vs; ts_all += [tuple(i + b for i in t) for t in ts]
            t = BVHTree.FromPolygons(vs_all, ts_all)
            trees[L_] = (t, vs_all)
            piv = V(info[L_]['pivot'])
            ov = t.overlap(SK)
            far = [p for p in ov if (V((vs_all[ts_all[p[0]][0]].x, vs_all[ts_all[p[0]][0]].y, 0)) - V((piv.x, piv.y, 0))).length > 0.25]
            buried = max(buried, len(ov) - len(far))
            if far:
                sweep_hits.append(f'{L_} step {k}: {len(far)}')
            for n, ot in extra_obst.items():
                if ot is not None and t.overlap(ot):
                    obst_hits.append(f'{L_} step {k} vs {n}')
        if trees['L'][0].overlap(trees['R'][0]):
            sweep_hits.append(f'gear L/R touch at step {k}')
    res['gear_sweep'] = dict(steps=25, skin_hits=sweep_hits[:10], obstacle_hits=obst_hits[:10], hinge_region_pairs=buried)
    R('LF-40 R3 gear sweep, 24 steps (0 .. retract, design 15 R3): legs + wheels + their strips never cut the skins (outside the 0.25 m hinge region, A6M2 rule), never touch the '
      'gun bays, barrels or pylons, the two gears never touch', not sweep_hits and not obst_hits, res['gear_sweep'])
    gr = C['r3'].get('gear') or {}
    R(f'LF-40 R3 strengthened gear (design 3.5, R3 finding): slider / fork / axle radii +15..20 % ({L.GEAR_SCALES}); the oleo, bands and torque link keep the A6M2 radii '
      '(they pass the leg slot with 0.5 mm to spare); same pivot / axis / retract angle / wheel / cover',
      1.15 <= L.GEAR_SCALES['slider'] <= 1.20 and 1.15 <= L.GEAR_SCALES['fork'] <= 1.20 and abs(gr.get('slider_r', 0) / gr.get('a6m2_slider_r', 1) - L.GEAR_SCALES['slider']) < 1e-3, gr)
    wd = C['r3'].get('well_detail') or {}
    kept = sum((wd.get('kept') or {}).values()); dropped = sum((wd.get('dropped') or {}).values())
    R('LF-40 R3 well detail re-run with the strengthened legs (design 15 R3): >= 95 % of the well ribs kept (a rib the leg would touch is dropped, never cut)',
      kept > 0 and kept / max(kept + dropped, 1) >= 0.95, wd)

    # ------------------------------------------------------------------ pylons
    py = {}
    mesh_parts = {n for v in L.MESH_OF.values() for n in v}
    for name, hpn in C['r3']['pylons'].items():
        o = O.get(name); h = O.get(hpn['hardpoint'])
        if o is None or h is None:
            py[name] = 'missing'; continue
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        hp = h.matrix_world.translation
        zmin = min(v.z for v in vs)
        below = [v for v in vs if abs(v.z - zmin) < 0.001]
        foot = (min(v.y for v in below) < hp.y < max(v.y for v in below)) and (min(v.x for v in below) - 1e-4 <= hp.x <= max(v.x for v in below) + 1e-4)
        par = tree([O[hpn['part']]] + ([O['wing_C']] if 'wing_C' in O and name == 'pylon_centre' else []), mats={'paint'})
        top_in = sum(1 for v in vs if v.z > zmin + 0.02 and par.ray_cast(v, V((0, 0, -1)), 2.0)[0] is not None and not inside(par, v)) == 0
        py[name] = dict(parent=o.parent.name if o.parent else None, want=hpn['part'], bottom_on_hp_mm=round((zmin - hp.z) * 1000, 2), hp_under_foot=foot,
                        hp_parent=h.parent.name if h.parent else None, in_collider_list=name in mesh_parts, mats=sorted(m.name for m in o.data.materials), length=round(max(v.y for v in vs) - min(v.y for v in vs), 3))
    res['pylons'] = py
    R('LF-40 R3 pylons (design 3.5 / 6.1): pylon_centre (root), pylon_inner_L/R (wing_inner), pylon_outer_L/R (wing_mid) on their parts; flat bottom ON the hardpoint '
      '(<= 1 mm), hardpoint under the pylon foot and on the same part; separate objects, not in any collider (MESH_OF); paint (borrowed livery UV)',
      len(py) == 5 and all(isinstance(v, dict) and v['parent'] == v['want'] == v['hp_parent'] and abs(v['bottom_on_hp_mm']) <= 1.0 and v['hp_under_foot'] and not v['in_collider_list']
                           and v['mats'] == ['paint'] for v in py.values()), py)

    # obstacles (flaps / ailerons swung, doors, gear down + sweep)
    def swing(o, axis, deg):
        piv = o.matrix_world.translation
        return Matrix.Translation(piv) @ Quaternion(V(axis), math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
    obst = {}
    for L_ in 'LR':
        for nm, lim in ((f'flap_{L_}', 60.0), (f'aileron_{L_}', 30.0)):
            o = O[nm]; ha = json.loads(o['b25_info'])['hinge_axis']
            for d in (-lim, -lim / 2, lim / 2, lim):
                obst[f'{nm}_{d:+.0f}'] = [tree([o], {nm: swing(o, ha, d)})]
        obst[f'gear_door_{L_}_open'] = [tree([O[f'gear_door_{L_}']])]
        st = O[f'gear_main_{L_}_strut']
        obst[f'main_gear_{L_}_sweep'] = [tree(family(st), sweep_mats(L_, k)) for k in range(0, 25, 2)]
        for n in (f'wing_inner_{L_}', f'wing_mid_{L_}', f'gun30_{L_}', f'pylon_inner_{L_}', f'pylon_outer_{L_}'):
            obst[n] = [tree([O[n]])]
    obst['fus_center'] = [tree([O['fus_center']])]
    obst['pylon_centre'] = [tree([O['pylon_centre']])]
    pc = {}
    for name in C['r3']['pylons']:
        pt = tree([O[name]])
        own = {name, 'wing_inner_L', 'wing_inner_R', 'wing_mid_L', 'wing_mid_R', 'fus_center'}
        hits = [n for n, ts in obst.items() if n not in own and any(t is not None and t.overlap(pt) for t in ts)]
        pc[name] = hits
    res['pylon_contacts'] = pc
    R('LF-40 R3 pylons clear: no pylon touches a flap at +-60 deg, a flaperon at +-30 deg, an open door, the gear down or along its sweep, a barrel or another pylon',
      not any(pc.values()), pc)

    # ------------------------------------------------------------------ store boxes on the built hardpoints
    sto = {}
    if os.path.exists(STOCK):
        G = np.load(STOCK)
        MW = [O[n].matrix_world @ v.co for n in ('gear_main_L_wheel', 'gear_main_R_wheel') for v in O[n].data.vertices]
        TW = [O['gear_tail_wheel'].matrix_world @ v.co for v in O['gear_tail_wheel'].data.vertices]
        gp = M.ground_plane(np.array([tuple(v) for v in MW]), np.array([tuple(v) for v in TW]))
        hp_rows = {'Centreline': ['hp_centre'], 'Inner Pylons': ['hp_inner_L', 'hp_inner_R'], 'Outer Pylons': ['hp_outer_L', 'hp_outer_R']}
        own_py = {'hp_centre': 'pylon_centre', 'hp_inner_L': 'pylon_inner_L', 'hp_inner_R': 'pylon_inner_R', 'hp_outer_L': 'pylon_outer_L', 'hp_outer_R': 'pylon_outer_R'}
        bar = [tree([O[f'gun30_{L_}']]) for L_ in 'LR']
        fold_x = S.span_built(S.WING_BREAKS[3])
        R_OUT = tip_r
        for setn, keys in L.PYLON_STOCK_OPTIONS.items():
            for key in keys:
                if 'store_' + key not in G.files:
                    sto[f'{setn}:{key}'] = 'no stock mesh'; continue
                P = np.asarray(G['store_' + key], float); T = np.asarray(G['store_' + key + '_tris'])
                for hpn in hp_rows[setn]:
                    hp = O[hpn].matrix_world.translation
                    W = P + np.array(tuple(hp))
                    sb = BVHTree.FromPolygons([V(p) for p in W], [tuple(int(i) for i in t) for t in T])
                    near = {}
                    for n, ts in obst.items():
                        if n == own_py[hpn] or n.startswith(('wing_inner', 'wing_mid', 'fus_center')) and False:
                            continue
                        if n == own_py[hpn]:
                            continue
                        best, clash = 9.0, False
                        for t in ts:
                            if t is None:
                                continue
                            if sb.overlap(t):
                                clash = True
                            best = min(best, min((t.find_nearest(V(p))[3] or 9) for p in W[::max(1, len(W) // 600)]))
                        if clash or best < 0.03:
                            near[n] = dict(overlap=clash, min_dist_m=round(best, 3))
                    slab = [math.hypot(p[0] - hub.x, p[2] - hub.z) for p in W if hub.y - 0.15 <= p[1] <= hub.y + L.ROW_GAP + 0.10]
                    disc = round(min(slab) - R_OUT, 3) if slab else None
                    bmin = min(min(t.find_nearest(V(p))[3] or 9 for p in W[::max(1, len(W) // 600)]) for t in bar)
                    hz = M.height_above(W, gp)
                    sto[f'{setn}:{key}:{hpn}'] = dict(contacts=near, ground_3pt_m=round(float(hz.min()), 3), prop_disc_radial_m=disc, barrel_m=round(bmin, 3),
                                                      fold_margin_m=round(fold_x - float(np.abs(W[:, 0]).max()), 3))
    res['stores'] = sto
    bad = {k: v for k, v in sto.items() if not isinstance(v, dict) or v['contacts'] or v['fold_margin_m'] < 1.0 or (v['prop_disc_radial_m'] is not None and v['prop_disc_radial_m'] < 0.10)
           or v['barrel_m'] < 0.25 or v['ground_3pt_m'] < (0.14 if k.startswith('Centreline') else 0.30)}
    R('LF-40 R3 store boxes on the BUILT pylons (design 6.1, R0 rules): every option of every list at its hardpoint(s): no contact and >= 30 mm to flaps +-60, flaperons +-30, open doors, '
      'the gear down and its sweep, the wing, the fuselage, the barrels and the other pylons; 3-point ground >= 0.14 m centre (sag 0.09 + 0.05) / 0.30 m wing; '
      'prop disc radial >= 0.10 m; >= 0.25 m to the 30 mm barrels; >= 1.0 m inboard of the fold hinge',
      len(sto) == 1 + 2 * 5 + 2 * 1 + 2 and not bad, {k: v for k, v in list(bad.items())[:6]} if bad else {k: (v['ground_3pt_m'], v['barrel_m'], v['fold_margin_m']) for k, v in sto.items()})

    # ------------------------------------------------------------------ gear-down strips
    sr = {}
    for name, want in L.STRIPS:
        o = O.get(name)
        if o is None:
            sr[name] = 'missing'; continue
        chain, q = [], o.parent
        while q is not None:
            chain.append(q.name); q = q.parent
        par = O.get(want)
        pt = tree([par], mats={'paint'} if not want.startswith('gear_main') else None)
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        d = sorted(pt.find_nearest(v)[3] for v in vs)
        sr[name] = dict(parent=o.parent.name if o.parent else None, chain=chain[:4], mats=[m.name for m in o.data.materials], max_off_mm=round(d[-1] * 1000, 2),
                        length=round(max((a - b).length for a in vs[::4] for b in vs[::4]), 3))
    res['strips'] = sr
    wing_ok = all(isinstance(sr.get(n), dict) and f'wing_inner_{n[-1]}' in sr[n]['chain'] for n in ('slimelight_leg_L', 'slimelight_leg_R', 'slimelight_door_L', 'slimelight_door_R'))
    R('LF-40 R3 gear-down strips (design 3.5, bug-fix review 11-07 #8: "only one pair" rejected): 11 strips (legs, leg doors, fuselage sides under the cockpit, wing roots, spine, '
      'fin L/R), each its own object in light_off only, a child of the part it sits on (leg / door strips under wing_inner via the strut: they leave with the wing), '
      'on its surface (every vertex <= 6 mm from it), >= 0.30 m long',
      len(sr) == 11 and wing_ok and all(isinstance(v, dict) and v['mats'] == ['light_off'] and v['parent'] == w_ and v['max_off_mm'] <= 6.0 and v['length'] >= 0.30
                                        for (n, w_), v in zip(L.STRIPS, [sr[n] for n, _ in L.STRIPS])), sr)

    # ------------------------------------------------------------------ tips: LED lens + RWR windows + fold sweep
    tp = {}
    for L_ in 'LR':
        o = O.get(f'navlight_{L_}'); f = O[f'wing_fold_{L_}']
        fm = [m.name for m in f.data.materials]
        diel = sum(1 for p in f.data.polygons if fm[p.material_index] == 'dielectric')
        if o is None:
            tp[L_] = 'missing'; continue
        ft = tree([f], mats={'paint'})
        d = max(ft.find_nearest(o.matrix_world @ v.co)[3] for v in o.data.vertices)
        # fold sweep: wing_fold + its lens 0..90 deg about the contract hinge line vs wing_tip / wing_mid (away from the hinge line)
        j = C['wing_fold'][L_]
        rc = V(C['cg_blender'])
        a = rc + V((j['hinge_le'][0], j['hinge_le'][2], j['hinge_le'][1])); b = rc + V((j['hinge_te'][0], j['hinge_te'][2], j['hinge_te'][1]))
        ax = (b - a).normalized()
        sgn = 1.0
        fvs = list(f.data.vertices)[::50]
        fc = sum((f.matrix_world @ v.co for v in fvs), V()) / len(fvs)
        if (Quaternion(ax, math.radians(45)) @ (fc - a)).z < (fc - a).z:
            sgn = -1.0
        fixed = tree([O[f'wing_tip_{L_}'], O[f'wing_mid_{L_}']])
        clash = []
        for k in range(1, 10):                       # the R3 tip parts (LED lens, RWR windows) folded with the tip vs the fixed wing
            Mk = Matrix.Translation(a) @ Quaternion(ax, math.radians(sgn * 10 * k)).to_matrix().to_4x4() @ Matrix.Translation(-a)
            vs_all, ts_all = [], []
            for o2, mm in ((f, {'dielectric'}), (o, None)):
                vs, ts = tris_world(o2, Mk, mm)
                bb = len(vs_all); vs_all += vs; ts_all += [tuple(i + bb for i in t) for t in ts]
            if BVHTree.FromPolygons(vs_all, ts_all).overlap(fixed):
                clash.append(10 * k)
        tp[L_] = dict(lens_parent=o.parent.name if o.parent else None, lens_mats=[m.name for m in o.data.materials], lens_off_mm=round(d * 1000, 2), fold_mats=fm,
                      rwr_faces=diel, fold_clash_deg=clash)
    res['tips'] = tp
    R('LF-40 R3 tips (design 3.5): flush LED lens = its own object on wing_fold (navred L / navgreen R, <= 2.0 mm off the tip skin, for the stock NavLights), no period lamp '
      'left in the fold mesh, forward + aft RWR dielectric windows in it; folded with the tip 10..90 deg the lens and windows never touch wing_tip / wing_mid',
      all(isinstance(v, dict) and v['lens_parent'] == f'wing_fold_{k}' and v['lens_mats'] == [('navred' if k == 'L' else 'navgreen')] and v['lens_off_mm'] <= 2.0
          and not any(m in v['fold_mats'] for m in ('navred', 'navgreen')) and v['rwr_faces'] >= 40 and not v['fold_clash_deg'] for k, v in tp.items()), tp)

    # ------------------------------------------------------------------ R3 attempt 2 (visual review of 1c4a0bb): flush tip lens / RWR, pylon proportions, strips
    def tri_samples(vs, ts, n=4):
        out = []
        for t in ts:
            a, b, c = vs[t[0]], vs[t[1]], vs[t[2]]
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    u, v_ = i / n, j / n
                    out.append(a + (b - a) * u + (c - a) * v_)
        return out

    def signed_gaps(skin, pts):
        g_ = []
        for q in pts:
            loc, fn, _, d = skin.find_nearest(q)
            g_.append(d if (q - loc).dot(fn) >= 0 else -d)
        return g_

    fl = {}
    for L_ in 'LR':
        f = O[f'wing_fold_{L_}']; o = O.get(f'navlight_{L_}')
        skin = tree([f], mats={'paint'})
        lv, lt = tris_world(o)
        lg = signed_gaps(skin, tri_samples(lv, lt))
        lens_tree = BVHTree.FromPolygons(lv, lt)
        dv, dt = tris_world(f, None, {'dielectric'})
        dg = signed_gaps(skin, tri_samples(dv, dt))
        d_tree = BVHTree.FromPolygons(dv, dt)
        fl[L_] = dict(lens_min_gap_mm=round(min(lg) * 1000, 3), lens_max_gap_mm=round(max(lg) * 1000, 3), lens_skin_tri_pairs=len(lens_tree.overlap(skin)),
                      rwr_min_gap_mm=round(min(dg) * 1000, 3), rwr_max_gap_mm=round(max(dg) * 1000, 3), rwr_skin_tri_pairs=len(d_tree.overlap(skin)),
                      lens_tris=len(lt), rwr_tris=len(dt))
    res['tips_flush'] = fl
    R('LF-40 R3 tips flush (attempt 2, visual review "broken lens geometry"): sampled on every triangle (15 points each), the LED lens and the RWR windows are OUTSIDE '
      'the tip skin (min signed gap > 0) and no triangle of either intersects it (0 BVH overlap pairs); lens <= 2.0 mm, RWR <= 1.5 mm proud (no sliver standing up; nominal tops 1.2 / 0.8 mm, local chord pushes add the rest)',
      all(v['lens_min_gap_mm'] > 0 and v['rwr_min_gap_mm'] > 0 and v['lens_skin_tri_pairs'] == 0 and v['rwr_skin_tri_pairs'] == 0 and v['lens_max_gap_mm'] <= 2.0
          and v['rwr_max_gap_mm'] <= 1.5 for v in fl.values()), fl)

    # ------------------------------------------------------------------ R3 attempt 3 (visual review of f26e51a): pylons in the stock family, root sealed + symmetric
    pp, seal = {}, {}
    for name, hpn in C['r3']['pylons'].items():
        o = O[name]
        hp = O[hpn['hardpoint']].matrix_world.translation
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        pv, pt_ = tris_world(o)
        PT = BVHTree.FromPolygons(pv, pt_)
        skin = tree([O[hpn['part']]] + ([O['wing_C']] if 'wing_C' in O and name == 'pylon_centre' else []), mats={'paint'})

        def skin_z(x, y, skin=skin, hp=hp):
            h_ = skin.ray_cast(V((x, y, hp.z - 0.01)), V((0, 0, 1)), 1.0)
            return None if h_[0] is None else h_[0].z
        y_hi, y_lo = max(v.y for v in vs), min(v.y for v in vs)
        ln = y_hi - y_lo
        zmin = min(v.z for v in vs)

        def wid(pts):
            return (max(v.x for v in pts) - min(v.x for v in pts)) if pts else 0.0

        def hgt(pts):
            return (max(v.z for v in pts) - min(v.z for v in pts)) if pts else 0.0
        w_max = max(wid([v for v in vs if abs(v.y - (y_hi - k / 40 * ln)) < ln / 80]) for k in range(41))
        d_hp = skin_z(hp.x, hp.y) - hp.z                                  # visible depth at the hardpoint
        keel = [v for v in vs if v.z - zmin < 0.001]
        keel_frac = (max(v.y for v in keel) - min(v.y for v in keel)) / ln
        nose, tail = [v for v in vs if v.y >= y_hi - 0.001], [v for v in vs if v.y <= y_lo + 0.001]
        sk_n = skin_z(hp.x, y_hi - 0.002)
        nose_top = max(v.z for v in nose)
        # the raked nose top: its height above the hardpoint rises monotonically from the front (side view), first 30 % of the length
        tops = []
        for k in range(1, 25):                                             # the top over the centre line, from inside the pylon upward
            y = y_hi - k * 0.015 * ln
            ht = PT.ray_cast(V((hp.x, y, zmin + 0.004)), V((0, 0, 1)), 1.0)
            zs_ = skin_z(hp.x, y)
            if ht[0] is not None and zs_ is not None:
                tops.append((round(ht[0].z - hp.z, 4), round(zs_ - hp.z, 4)))
        exp_ = [t_ for t_ in tops if t_[0] < t_[1] - 0.001]               # the exposed (below-skin) part of the nose top
        rake_mono = len(exp_) >= 6 and all(b_[0] >= a_[0] - 0.0005 for a_, b_ in zip(exp_, exp_[1:]))
        # flat vertical sides in the middle: the wall x at 25 % and 75 % of the visible depth differ by <= 1.5 mm on each side
        wall = []
        for s_ in (0.4, 0.5, 0.6, 0.7):
            y = y_hi - s_ * ln
            for sg in (-1, 1):
                xs_ = []
                for f_ in (0.25, 0.75):
                    z = hp.z + f_ * d_hp
                    h_ = PT.ray_cast(V((hp.x + sg * 0.4, y, z)), V((-sg, 0, 0)), 0.5)
                    xs_.append(None if h_[0] is None else h_[0].x)
                wall.append(None if None in xs_ else abs(xs_[0] - xs_[1]))
        sides_flat = None not in wall and max(wall) <= 0.0015
        pp[name] = dict(width_m=round(w_max, 3), length_m=round(ln, 3), visible_depth_m=round(d_hp, 3), w_over_depth=round(w_max / d_hp, 3),
                        keel_frac=round(keel_frac, 3), nose_end_h_frac=round((nose_top - zmin) / d_hp, 3),
                        nose_below_skin_m=round(sk_n - nose_top, 3) if sk_n is not None else None,
                        nose_end_w=round(wid(nose) / w_max, 3), tail_end_w=round(wid(tail) / w_max, 3), tail_end_h_frac=round(hgt(tail) / d_hp, 3),
                        rake_monotonic=rake_mono, rake_profile=tops, wall_lean_mm=[None if x is None else round(x * 1000, 2) for x in wall], sides_flat=sides_flat)
        # root sealed: along the buried part (behind the rake, before the tail cut) the side wall crosses the skin line with no step or
        # gap: a horizontal ray 3 mm below and 3 mm above the skin line meets the pylon wall at the same x (+-1 mm) on both sides
        steps, misses = [], 0
        for k in range(20):
            s_ = L.PYLON_RAKE + 0.06 + (0.94 - L.PYLON_RAKE - 0.06) * k / 19
            y = y_hi - s_ * ln
            for sg in (-1, 1):
                h0 = PT.ray_cast(V((hp.x + sg * 0.4, y, hp.z + 0.5 * d_hp)), V((-sg, 0, 0)), 0.5)
                if h0[0] is None:
                    misses += 1; continue
                zs_ = skin_z(h0[0].x - sg * 0.0005, y)
                if zs_ is None:
                    misses += 1; continue
                hb = PT.ray_cast(V((hp.x + sg * 0.4, y, zs_ - 0.003)), V((-sg, 0, 0)), 0.5)
                ha = PT.ray_cast(V((hp.x + sg * 0.4, y, zs_ + 0.003)), V((-sg, 0, 0)), 0.5)
                if hb[0] is None or ha[0] is None:
                    misses += 1; continue
                steps.append(abs(hb[0].x - ha[0].x))
        # R4 step 0 (technical review of 0eeaf67: the row never cast against the skin; a pylon lowered below the skin still read as
        # "sealed" wherever both rays happened to meet a wall): BURY = the pylon's own top surface above the skin, cast upward from
        # inside the pylon (keel + 4 mm) at the centre line and at +-60 % of the local half width, behind the rake to the tail cut. The
        # top must stand >= SEAL_BURY_MIN inside the skin everywhere (built PYLON_BURY 15 mm); a top below the skin, or no top found, fails.
        bury = []
        for k in range(20):
            s_ = L.PYLON_RAKE + 0.06 + (0.94 - L.PYLON_RAKE - 0.06) * k / 19
            y = y_hi - s_ * ln
            hR = PT.ray_cast(V((hp.x + 0.4, y, hp.z + 0.5 * d_hp)), V((-1, 0, 0)), 0.5)
            hL = PT.ray_cast(V((hp.x - 0.4, y, hp.z + 0.5 * d_hp)), V((1, 0, 0)), 0.5)
            half_w = (hR[0].x - hL[0].x) / 2 if hR[0] is not None and hL[0] is not None else 0.0
            for f_ in (-0.6, 0.0, 0.6):
                x = hp.x + f_ * half_w
                zs_ = skin_z(x, y)
                top = PT.ray_cast(V((x, y, zmin + 0.004)), V((0, 0, 1)), 1.0)
                bury.append(None if (zs_ is None or top[0] is None) else round(top[0].z - zs_, 5))
        seal_bury = dict(samples=len(bury), missing=sum(1 for b_ in bury if b_ is None),
                         min_mm=None if all(b_ is None for b_ in bury) else round(min(b_ for b_ in bury if b_ is not None) * 1000, 2))
        # symmetric about the hardpoint plane x = hp.x: every vertex below the skin (exposed) mirrored lies on the pylon (<= 1 mm)
        # and the SHADING is symmetric too (the reported crease was one-sided shading): the smooth vertex normal of every exposed vertex,
        # mirrored, matches the normal of the vertex nearest its mirror image (<= 10 deg)
        from mathutils.kdtree import KDTree
        kd = KDTree(len(vs))
        for i, v in enumerate(vs):
            kd.insert(v, i)
        kd.balance()
        nw = [(o.matrix_world.to_3x3() @ v.normal).normalized() for v in o.data.vertices]
        asym, n_exp, nang = 0.0, 0, 0.0
        for i, v in enumerate(vs):
            zs_ = skin_z(v.x, v.y)
            if zs_ is None or v.z > zs_ - 0.001:
                continue
            n_exp += 1
            m_ = V((2 * hp.x - v.x, v.y, v.z))
            asym = max(asym, PT.find_nearest(m_)[3])
            _, j_, dj = kd.find(m_)
            if dj < 0.001:
                nm_ = V((-nw[i].x, nw[i].y, nw[i].z))
                nang = max(nang, math.degrees(nm_.angle(nw[j_], 0.0)))
        seal[name] = dict(wall_step_max_mm=round(max(steps) * 1000, 2) if steps else None, samples=len(steps), misses=misses,
                          exposed_vertices=n_exp, mirror_max_mm=round(asym * 1000, 3), normal_mirror_max_deg=round(nang, 2),
                          bury_samples=seal_bury['samples'], bury_missing=seal_bury['missing'], bury_min_mm=seal_bury['min_mm'])
    res['pylon_shape'] = pp
    res['pylon_seal'] = seal
    R('LF-40 R3 pylon form (attempt 3, visual review of f26e51a "blisters / soap bars, not the stock family"; stock FS-20 / A-19 sampled at run time): '
      'flat vertical sides (wall lean <= 1.5 mm over the middle), a flat keel over >= 85 % of the length, a raked nose (top rising monotonically '
      'from the front; nose end 0.30-0.55 of the depth and >= 40 mm below the skin), a squared full-height tail cut (>= 0.75 of the depth), '
      'both ends cut to 0.40-0.60 of the width in plan; the section taller than wide (width / visible depth 0.70-0.95, stock 0.76-0.80); '
      'centre >= inner >= outer width',
      all(v['sides_flat'] and v['keel_frac'] >= 0.85 and v['rake_monotonic'] and 0.30 <= v['nose_end_h_frac'] <= 0.55 and (v['nose_below_skin_m'] or 0) >= 0.04
          and v['tail_end_h_frac'] >= 0.75 and 0.40 <= v['nose_end_w'] <= 0.60 and 0.40 <= v['tail_end_w'] <= 0.60 and 0.70 <= v['w_over_depth'] <= 0.95
          for v in pp.values()) and pp['pylon_centre']['width_m'] >= pp['pylon_inner_L']['width_m'] >= pp['pylon_outer_L']['width_m'], pp)
    R('LF-40 R3 pylon root sealed + symmetric (attempt 3, visual review: "bright top rim", "creased, asymmetric inner nose"; R4 step 0: cast against the skin): '
      'behind the rake the pylon top stands >= 5 mm INSIDE the skin at the centre line and +-60 % of the half width (cast up from inside the pylon, every '
      'sample found), the side walls cross the skin line with no step or gap (rays 3 mm under / over the skin meet the wall within 1 mm, every sample hits), '
      'and every exposed vertex mirrored about the hardpoint plane lies on the pylon (<= 1 mm) and its mirrored shading normal matches the twin normal (<= 10 deg)',
      all(seal_ok(v) for v in seal.values()), seal)

    sa = {}
    fcs = tree([O['fus_center']], mats={'paint'})

    def sill_z(sg, y):
        def hit(z):
            h_ = fcs.ray_cast(V((sg * 3.0, y, z)), V((-sg, 0, 0)), 6.0)
            return h_[0] is not None and sg * h_[0].x > 0.2
        for j in range(400):
            z = 1.0 - 0.0025 * j
            if hit(z):
                lo, hi = z, z + 0.0025
                while hi - lo > 0.00005:
                    m_ = 0.5 * (lo + hi)
                    lo, hi = (m_, hi) if hit(m_) else (lo, m_)
                return lo
        return None
    for L_ in 'LR':
        sg = -1 if L_ == 'L' else 1
        o = O[f'slimelight_fus_{L_}']
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        ys = [v.y for v in vs]; zs = [v.z for v in vs]
        my, mz = sum(ys) / len(ys), sum(zs) / len(zs)
        slope = sum((y - my) * (z - mz) for y, z in zip(ys, zs)) / sum((y - my) ** 2 for y in ys)
        # the sill line fitted HERE on the built fus_center (17 stations over the strip's own y range; technical review: the attempt-2 row
        # read the builder's contract value)
        y0, y1 = min(ys), max(ys)
        sy = [y0 + (y1 - y0) * k / 16 for k in range(17)]
        sz = [sill_z(sg, y) for y in sy]
        if None in sz:
            sill = None
        else:
            a_, b_ = sum(sy) / 17, sum(sz) / 17
            sill = sum((y - a_) * (z - b_) for y, z in zip(sy, sz)) / sum((y - a_) ** 2 for y in sy)
        # leg-cover strip width measured on its mesh: the vertex spread across the strip (second principal axis)
        d = O[f'slimelight_door_{L_}']
        dv = np.array([tuple(d.matrix_world @ v.co) for v in d.data.vertices])
        cen = dv - dv.mean(0)
        _, _, vt = np.linalg.svd(cen, full_matrices=False)
        across = cen @ vt[1]
        dl = float((cen @ vt[0]).max() - (cen @ vt[0]).min())
        sa[L_] = dict(strip_slope=round(slope, 4), sill_slope=None if sill is None else round(sill, 4),
                      angle_deg=None if sill is None else round(abs(math.degrees(math.atan(slope) - math.atan(sill))), 3),
                      door_strip_w_mm=round(float(across.max() - across.min()) * 1000, 1), door_strip_len=round(dl, 3))
    res['strip_align'] = sa
    ok_sa = all(v['angle_deg'] is not None and v['angle_deg'] <= 1.0 and v['door_strip_w_mm'] <= 30 for v in sa.values())
    R('LF-40 R3 strips (attempt 3, technical review of f26e51a: both inputs measured here): the fuselage strips run parallel to the cockpit sill line '
      'fitted in this check on the built fus_center (<= 1 deg); the leg-cover strip <= 30 mm wide measured on its mesh (principal axes); L / R sill slopes agree within 0.001',
      ok_sa and abs(sa['L']['sill_slope'] - sa['R']['sill_slope']) <= 0.001, sa)

    # the lens / RWR shells ship as triangles (technical review of f26e51a: quads left the diagonal to the importer)
    quads = {}
    for L_ in 'LR':
        o = O.get(f'navlight_{L_}'); f = O[f'wing_fold_{L_}']
        fm = [m.name for m in f.data.materials]
        quads[L_] = dict(lens_ngons=sum(1 for p_ in o.data.polygons if len(p_.vertices) != 3),
                         rwr_ngons=sum(1 for p_ in f.data.polygons if fm[p_.material_index] == 'dielectric' and len(p_.vertices) != 3))
    res['tip_tris'] = quads
    R('LF-40 R3 tip shells triangulated (technical review of f26e51a): the LED lens and the RWR windows carry triangles only, so "tips flush" holds for the '
      'triangulation Unity imports', all(v['lens_ngons'] == 0 and v['rwr_ngons'] == 0 for v in quads.values()), quads)
    return res
