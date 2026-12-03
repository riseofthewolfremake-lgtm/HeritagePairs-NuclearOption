"""LF-40 round 0 (offline measure): run every R0 measurement and write the numbers the design uses.

  python blender/lf40/run_lf40_r0.py [--out <study dir>] [--no-renders]

1. tools/lf40_r0_stock_facts.py    stock figure / seat / ejection rail / target camera / FS-12 + FS-20 cockpits / store mounts (user's export)
2. measure_seat_lf40.py (Blender)   seat + figure vs the A6M2 canopy: no-rise clearances, minimum apex rise grid, top-line slope of
                                    every profile, over-nose view, ejection path and hood extension, FS-12 / FS-20 benchmark
3. measure_nose_stores_lf40.py      twin-core fit, blade rows / spinner split / triggers, target camera vs blur discs, store checks and
                                    the centre / inner hardpoint moves
3b. render_r0_lf40.py (Blender)     every R0 image (attempt 3 + fix-ups; again with LF40_R0_VARIANT=b916652 / ef797df / 4b0ff2a
                                    'measure' into <out>_<tag> for the failure paths; render_stock_canopy_ref_lf40.py: the stock
                                    two-piece canopies beside the bow pair): the A6M2 r8o vs the LF-40 R0 canopy proxy (A6M2 frames reused, one hood
                                    aft bow + one rear front bow, scaled hood extension, level top, picked slide and 0.50 m), cockpit POV,
                                    store proxies; the proxy's frame table, open-hood gap / side clearance, seam step, seat clearance
4. the A6M2 lock (tools/lf40_a6m2_lock.json) is checked before and after: the A6M2 blend is only read
5. docs/lf40_r0_measure.json: the derived numbers (no game geometry) that docs/lf40_design.md quotes; stub-tested against the doc.
Study outputs (json, npz with the user's stock geometry, renders) stay in the study folder outside the repo.
"""
import hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BLENDER = r"C:\Users\User\Mod Tools for Total War Also Blender\tools\blender-5.2.2-stage\blender-5.2.2-windows-x64\blender.exe"
BLEND = os.path.join(REPO, 'assets', 'model_a6m2', 'a6m2.blend')
argv = sys.argv[1:]
OUT = argv[argv.index('--out') + 1] if '--out' in argv else r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6'     # fix-up 3 (attempt 1: r0, 2: r0_t2, 3: r0_t3, fix-up 1: r0_t4, 2: r0_t5)
RENDERS = '--no-renders' not in argv


def lock_ok():
    L = json.load(open(os.path.join(REPO, 'tools', 'lf40_a6m2_lock.json')))
    bad = [f for f, h in L['files'].items() if hashlib.sha256(open(os.path.join(REPO, f), 'rb').read()).hexdigest() != h]
    return not bad, bad


def blender(script, out=None, extra=(), env=None):
    a = [BLENDER, '--background', BLEND, '--python-exit-code', '1', '--python', os.path.join(HERE, script), '--', out or OUT, *extra]
    p = subprocess.run(a, capture_output=True, text=True, env=None if env is None else {**os.environ, **env})
    if p.returncode:
        print(p.stdout[-3000:], p.stderr[-3000:])
        raise SystemExit(f'{script} failed')


def rc_trim(rows):
    """the rail-end rows the stubs read (the split bows and the hood aft bows), compact: the record stays < 100 kB."""
    return [{k: r[k] for k in ('rail', 'end', 'bow', 'layer', 'stick_in_mm', 'stick_out_mm')} for r in rows or []
            if 'hood_3_bow' in r['bow'] or r['bow'].endswith('_hoodaft')]


def rs_trim(rows):
    """the rail profile rows the stubs read (the split bow and hood aft bow windows; the whole-rail rows dropped), compact."""
    return [{k: r[k] for k in ('rail', 'bow', 'd2_top_mm', 'd2_out_mm', 'breaks_top')} for r in rows or []
            if r['bow'] != '(whole)' and ('hood_3_bow' in r['bow'] or '_hoodaft' in r['bow'])]


def summary():
    S = json.load(open(os.path.join(OUT, 'seat.json')))
    N = json.load(open(os.path.join(OUT, 'nose_stores.json')))
    F = json.load(open(os.path.join(OUT, 'stock_facts.json')))
    pick = S['pick']
    grid = {(r['mode'], r['profile'][:2], tuple(r['eye'])): r['rise_m'] for r in S['rise_grid']}
    on = S['overnose_deg_below_horizon']
    out = dict(
        note='LF-40 round 0 measurements (derived numbers only; the stock geometry stays in the study folder). Written by '
             'blender/lf40/run_lf40_r0.py; quoted in docs/lf40_design.md 3.3 / 3.4 / 3.6 / 4 / 6.1.',
        seat=dict(figure_head_top_above_eye=F['figure']['head_top_above_eye'], seat_top_above_eye=F['figure']['seat_top_above_eye'],
                  seat_half_width=max(-F['figure']['seat_bounds_rel_eye'][0][0], F['figure']['seat_bounds_rel_eye'][1][0]),
                  no_rise_a6m2_eye_seat_mm=S['no_rise']['a6m2_eye']['seat_mm'], no_rise_design_eye_seat_mm=S['no_rise']['design_eye']['seat_mm'],
                  no_rise_design_eye_head_mm=S['no_rise']['design_eye']['head_mm'],
                  rise_scale_design_eye=grid.get(('scale', 'P2', (0.0, -0.85, 0.74))), rise_lift_design_eye=grid.get(('lift', 'P2', (0.0, -0.85, 0.74))),
                  rise_lift_eye_071=grid.get(('lift', 'P2', (0.0, -0.85, 0.71))), rise_lift_eye_077=grid.get(('lift', 'P2', (0.0, -0.85, 0.77))),
                  pick_eye=pick['eye'], pick_rise_m=pick['rise_m'], pick_mode=pick['mode'], pick_profile=pick['profile'],
                  pick_limiting=pick['limiting'], pick_rule=S['pick_rule'],
                  pick_top_rise_deg=pick['top_rise_deg'], pick_top_added_deg=pick['top_added_deg'], pick_top_fall_deg=pick['top_fall_deg'],
                  pick_windscreen_top_raise_mm=pick['windscreen_top_raise_mm'], top_line_max_added_deg=S['top_line']['max_deg'],
                  top_line_max_abs_deg=S['top_line']['max_abs_deg'], a6m2_top_rise_deg=S['top_line']['a6m2']['rise_deg'],
                  a6m2_top_fall_deg=S['top_line']['a6m2']['fall_deg'],
                  profiles={r['profile'][:2]: dict(rise_m=r['rise_m'], top_rise_deg=r['top_rise_deg'], top_added_deg=r['top_added_deg'],
                                                   top_fall_deg=r['top_fall_deg'], windscreen_top_raise_mm=r['windscreen_top_raise_mm'],
                                                   front_step_mm=r['front_step_mm'], open_slide_m=r['open_slide_m'],
                                                   open_gap_m=r['open_gap_m'], open_gap_at_050_m=r['open_gap_at_050_m'])
                            for r in S['rise_grid'] if r['mode'] == 'lift' and r['rise_m'] is not None and r['eye'] == pick['eye']},
                  pick_front_step_mm=pick['front_step_mm'], a6m2_front_step_mm=S['front']['a6m2_step_mm'], front_limit_mm=S['front']['limit_mm'],
                  pick_ws_pane_deg=pick['ws_pane_deg'], a6m2_ws_pane_deg=S['front']['a6m2_ws_pane_deg'],
                  pick_open_slide_m=pick['open_slide_m'], pick_open_gap_m=pick['open_gap_m'], pick_open_gap_050_m=pick['open_gap_at_050_m'],
                  a6m2_open_gap_m=S['open']['a6m2_gap_m'], open_gap_limit_m=S['open']['limit_m'], junction_k=S['open']['junction_k'],
                  hood_aft_bow=S['ejection']['hood_aft_bow'], foot_outliers=S['foot_outliers'], rise_tol_m=0.005,
                  seat_low_windscreen_rays_after_extension=S['ejection']['extended_hood']['seat_low']['first_hits'].get('canopy_windscreen', 0), hand_reach_ahead_of_eye=S['hand_reach_ahead_of_eye'], pick_seat_mm=pick['seat_mm'], pick_head_mm=pick['head_mm'],
                  overnose_a6m2=on['a6m2_eye (A6M2 coaming)'], overnose_pick=on[f"eye y {pick['eye'][1]:+.2f} z {pick['eye'][2]:.2f} (LF-40 coaming 0.65)"],
                  overnose_eye_071=on['eye y -0.85 z 0.71 (LF-40 coaming 0.65)'],
                  hood_aft_edge_a6m2=S['ejection']['a6m2_hood_aft_edge_y'], hood_aft_edge_needed=S['ejection']['hood_aft_edge_needed_y'],
                  head_headbox_fixed_hits_after_extension=S['ejection']['head_and_headbox_fixed_hits_after_extension'],
                  rail_deg_fwd=F['ejection']['rail_deg_fwd_of_vertical'], rail_len=F['ejection']['rail_len'],
                  benchmark_fs12_seat_mm=S['benchmark']['FS-12']['seat_min_dist_mm'], benchmark_fs20_seat_mm=S['benchmark']['FS-20']['seat_min_dist_mm'],
                  benchmark_fs12_head_mm=S['benchmark']['FS-12']['head_min_dist_mm'], benchmark_fs20_head_mm=S['benchmark']['FS-20']['head_min_dist_mm']),
        nose=dict(core_r_design=N['turbines']['design_max_core_radius'], core_best=N['turbines']['best'],
                  cowl_inner_r_min=min(r['r_min'] for r in N['turbines']['cowl_inner_radius_min']),
                  row_gap_min_m=N['rows']['row_to_row_min_gap_m'], blade_tip_r=N['rows']['blade_tip_r'],
                  blade_lip_static_mm=N['rows']['aft_blade_to_cowl_min_mm'], blade_lip_swept_mm=N['rows']['aft_blade_to_cowl_swept']['mm'],
                  blade_lip_r=N['rows']['aft_blade_to_cowl_swept']['r'],
                  aft_root_to_split_mm=N['rows']['aft_root_to_split_mm'], fwd_root_to_split_mm=N['rows']['fwd_root_to_split_mm'],
                  trig_aft_to_fwd_hubcol_mm=N['rows']['trigger_aft_to_fwd_hubcollider_mm'], trig_fwd_to_aft_hubcol_mm=N['rows']['trigger_fwd_to_aft_hubcollider_mm'],
                  length_growth_m=N['rows']['length_growth_m']),
        camera={k: dict(max_depth_60=v['cone_60deg']['max_depth_m'], drawn_from_deg=v['min_off_axis_deg_disc_drawn']) for k, v in N['target_cam']['rows'].items()},
        camera_near_clip=N['target_cam']['near_clip_target_mode'], camera_layers=N['target_cam']['culling_layers'],
        bezel=dict(fs12_separable=F['stock_cockpits']['FS-12']['separable_bezel'], fs20_separable=F['stock_cockpits']['FS-20']['separable_bezel'],
                   fs12_screen=F['stock_cockpits']['FS-12']['screens'][0]['size_m'] if F['stock_cockpits']['FS-12']['screens'] else None,
                   fs20_screen=F['stock_cockpits']['FS-20']['screens'][0]['size_m'] if F['stock_cockpits']['FS-20']['screens'] else None),
        stores=dict(half_widths=N['store_half_widths'], ground=N['ground'],
                    at_a6m2_hangs={k: dict(ground_3pt=v['ground_3pt_min_m'], contacts=v['airframe_contacts'], x=v['x_range']) for k, v in N['stores'].items()},
                    outer_hp=N['outer_hardpoint'], gaps=N['store_gaps'],
                    centre_move=N['centre_relocation']['result'] and {k: N['centre_relocation']['result'][k] for k in ('dy', 'dz', 'hp')},
                    inner_move=N['inner_relocation']['result'] and {k: N['inner_relocation']['result'][k] for k in ('dx', 'dy', 'hp')},
                    centre_after={k: v['ground_3pt_min_m'] for k, v in (N['centre_relocation']['result'] or {}).get('rows', {}).items()}),
    )
    rp = os.path.join(OUT, 'render.json')
    if os.path.exists(rp):
        RJ = json.load(open(rp))
        if 'frames' in RJ:          # attempt 3: the built proxy's checks (frame table, open hood, seam, clearance)
            out['canopy_proxy'] = dict(
                hood_aft_bow_centre=RJ['hood_aft_bow_centre'], rear_front_bow_centre=RJ['rear_front_bow_centre'], cut_hood=RJ['cut_hood'],
                cut_fixed=RJ['cut_fixed'], slide_m=RJ['slide_m'], extension_scale=RJ['extension_scale'], dropped=RJ['dropped'],
                frames=[{k: f[k] for k in ('layer', 'group', 'kind', 'y0', 'y1')} for f in RJ['frames'] if f['kind'] in ('bow', 'rail')],
                frame_overlaps_aft_edge=RJ['frame_overlaps_aft_edge'], free_rail_ends=RJ['free_rail_ends'],
                free_rail_ends_a6m2=RJ['free_rail_ends_a6m2'], open_gap_mesh=RJ['open_gap_mesh'], open_gap_mesh_limit_m=RJ['open_gap_limit_m'],
                open_side_clearance=RJ['open_side_clearance'], open_side_clearance_a6m2_050=RJ['open_side_clearance_a6m2_050'],
                proxy_clearance_mm={k: v[0] for k, v in RJ['proxy_clearance_mm'].items()}, split_seam=RJ['split_seam'],
                opaque_band_m2=RJ['opaque_band_m2'],
                # R0 fix-up (review of b916652): glass vs frame, bow pushes, rail joins, and the same checks on the b916652 proxy
                variant=RJ.get('variant'), glass_margin_m=RJ.get('glass_margin_m'),
                glass_vs_bows=[{k: r[k] for k in ('name', 'layer', 'group', 'y0', 'y1', 'min_clear_rays_m', 'min_clear_verts_m', 'n_rays', 'n_verts', 'ok', 'ws')}
                               for r in RJ.get('glass_vs_bows', [])],
                glass_vs_bows_a6m2=[{k: r[k] for k in ('name', 'min_clear_rays_m', 'min_clear_verts_m', 'ok')} for r in RJ.get('glass_vs_bows_a6m2', [])],
                bow_push_mm=RJ.get('bow_push_mm'), rail_steps=RJ.get('rail_steps'), rail_step_control=RJ.get('rail_step_control'),
                fix_shots_a6m2_cam_dz=RJ.get('fix_shots_a6m2_cam_dz'),
                # R0 fix-up 2 (review of ef797df): thickened bows, swept continuations, rail ends vs bows, open hood both layers, the hook
                push_target_m=RJ.get('push_target_m'), bow_push_mode=RJ.get('bow_push_mode'), thicken_log_mm=RJ.get('thicken_log_mm'),
                conts=RJ.get('conts'), rail_cover=rc_trim(RJ.get('rail_cover')), open_clear=RJ.get('open_clear'), open_clear_aft_y=RJ.get('open_clear_aft_y'),
                open_clear_whole=RJ.get('open_clear_whole'), open_clear_a6m2=RJ.get('open_clear_a6m2'),
                layer_nesting=RJ.get('layer_nesting'), layer_nesting_a6m2=RJ.get('layer_nesting_a6m2'), layer_nesting_conts=RJ.get('layer_nesting_conts'),
                hook_drawn_on_lf40=RJ.get('hook_drawn_on_lf40'))
            # R0 fix-up 3 (review of 4b0ff2a): glass tuck at the bow feet, section-wise rail fit, rail profiles, bow mirror symmetry
            out['canopy_proxy'].update(
                glass_tuck_mm=RJ.get('glass_tuck_mm'), band_fit_mm=RJ.get('band_fit_mm'), foot_fade_deg=RJ.get('foot_fade_deg'),
                split_join_in_m=RJ.get('split_join_in_m'), end_ramp_m=RJ.get('end_ramp_m'), band_margin_m=RJ.get('band_margin_m'),
                rail_smooth=rs_trim(RJ.get('rail_smooth')), rail_smooth_a6m2=rs_trim(RJ.get('rail_smooth_a6m2')),
                bow_mirror_mm=RJ.get('bow_mirror_mm'), bow_mirror_mm_a6m2=RJ.get('bow_mirror_mm_a6m2'),
                rail_cover_split_a6m2=[r for r in rc_trim(RJ.get('rail_cover_a6m2')) if 'hood_3_bow' in r['bow']],
                shadow=RJ.get('shadow'), bow_foot_move_mm=RJ.get('bow_foot_move_mm'))
            for tag in ('b916652', 'ef797df', '4b0ff2a'):
                ob = os.path.join(OUT + '_' + tag, 'render.json')
                if os.path.exists(ob):
                    RB = json.load(open(ob))
                    # the failure-path variants keep only what the stubs read (the record stays < 100 kB)
                    gv = [{k: r[k] for k in ('name', 'min_clear_rays_m', 'min_clear_verts_m', 'n_rays', 'ok', 'ws')} for r in RB.get('glass_vs_bows', [])]
                    rsj = [{k: r[k] for k in ('rail', 'layer', 'next', 'centre_mm', 'size_mm')} for r in RB.get('rail_steps') or []]
                    ent = dict(variant=RB.get('variant'), glass_vs_bows=gv, rail_steps=rsj)
                    if tag == 'b916652':
                        ent.update(open_side_clearance={k: v[:2] for k, v in RB['open_side_clearance'].items()})
                    if tag == 'ef797df':
                        ent.update(rail_cover=rc_trim(RB.get('rail_cover')))
                    if tag == '4b0ff2a':
                        ent.update(rail_smooth=rs_trim(RB.get('rail_smooth')), bow_mirror_mm=RB.get('bow_mirror_mm'),
                                   bow_foot_move_mm=RB.get('bow_foot_move_mm'), rail_cover=rc_trim(RB.get('rail_cover')))
                    out['canopy_proxy'][tag] = ent
    json.dump(out, open(os.path.join(REPO, 'docs', 'lf40_r0_measure.json'), 'w'), indent=1)
    return out


if __name__ == '__main__':
    ok, bad = lock_ok()
    if not ok:
        raise SystemExit(f'A6M2 lock broken before the run: {bad}')
    subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'lf40_r0_stock_facts.py'), OUT], check=True)
    blender('measure_seat_lf40.py')
    blender('measure_nose_stores_lf40.py')
    ok, bad = lock_ok()
    if not ok:
        raise SystemExit(f'A6M2 lock broken by the run: {bad}')
    s = summary()
    if RENDERS:
        blender('render_r0_lf40.py')        # reads the study jsons
        # the b916652 proxy (attempt 3 as committed) and the ef797df proxy (fix-up 1), measured with the fix-up checks: the stubs'
        # failure paths
        for tag in ('b916652', 'ef797df', '4b0ff2a'):
            ob = OUT + '_' + tag
            os.makedirs(ob, exist_ok=True)
            for f in ('seat.json', 'nose_stores.json', 'stock_geom.npz'):
                shutil.copyfile(os.path.join(OUT, f), os.path.join(ob, f))
            blender('render_r0_lf40.py', ob, ('measure',), {'LF40_R0_VARIANT': tag})
        # the stock two-piece canopies beside the bow pair (fix-up 2, review point 4); a factory-startup scene, no A6M2 blend
        p = subprocess.run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python',
                            os.path.join(HERE, 'render_stock_canopy_ref_lf40.py'), '--', OUT], capture_output=True, text=True)
        if p.returncode:
            print(p.stdout[-3000:], p.stderr[-3000:])
            raise SystemExit('render_stock_canopy_ref_lf40.py failed')
        subprocess.run([sys.executable, os.path.join(HERE, 'compose_r0_lf40.py'), OUT], check=True)     # labelled side-by-sides (PIL)
        s = summary()                       # again, with the built proxy's checks from render.json
        ok, bad = lock_ok()
        if not ok:
            raise SystemExit(f'A6M2 lock broken by the renders: {bad}')
    print('R0 done: rise', s['seat']['pick_rise_m'], 'at eye', s['seat']['pick_eye'], '| hood aft edge', s['seat']['hood_aft_edge_needed'],
          '| core r', s['nose']['core_r_design'], '| row gap', s['nose']['row_gap_min_m'], '| centre move', s['stores']['centre_move'],
          '| inner move', s['stores']['inner_move'], '| A6M2 lock OK')
