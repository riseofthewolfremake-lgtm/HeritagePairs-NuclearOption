"""LF-40 model pipeline (rounds R1 / R2 / R3): build (.blend + contract) -> FBX (+ parts table) -> placeholder liveries + atlas manifest -> model checks
-> outline regression dumps vs the A6M2 r8o [-> review renders + side-by-side sheets].

  python blender/lf40/run_lf40.py [--renders] [--refs]

R3 (wings / gear / stores): study/lf40/r3 (outline dumps + the R3 rules, the gear-slot measure on the A6M2 and the LF-40; renders =
render_r3_lf40.py; --refs = render_refs_r3_lf40.py sheets in study/lf40/refs_r3). R2 (nose): the study folder was study/lf40/r2 (outline dumps + the R2 regression rules; renders = render_r2_lf40.py nose shots; --refs =
the reference side-by-side panels and sheets in study/lf40/refs).

Outputs: assets/model_lf40/ (lf40.blend, lf40.fbx, lf40_contract.json, lf40_parts.json / .md, lf40_check.json), assets/textures_lf40/
(R1 placeholder liveries + manifest); study (outside the repo): nuclearoption-ref/study/lf40/r1/outline (geometry dumps, silhouettes,
outline.json), .../r1/renders (cmp_*.png). The A6M2 files are only read (tools/lf40_a6m2_lock.json is checked before and after).
Then the Unity side: copy unity/Editor/LF40Build.cs + FamilyBuild.cs to the Blueprinter project and run FamilyBuild.BuildAll with HP_DEV=1
(design 15; LF40Build.cs header).
"""
import os, sys, subprocess, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BLENDER = r"C:\Users\User\Mod Tools for Total War Also Blender\tools\blender-5.2.2-stage\blender-5.2.2-windows-x64\blender.exe"
MODEL = os.path.join(ROOT, 'assets', 'model_lf40')
BLEND = os.path.join(MODEL, 'lf40.blend')
A6_BLEND = os.path.join(ROOT, 'assets', 'model_a6m2', 'a6m2.blend')
TEX = os.path.join(ROOT, 'assets', 'textures_lf40')
STUDY = r'C:\Users\User\nuclearoption-ref\study\lf40\r6c'    # R6 attempt 3 (attempt 2: study\lf40\r6b, attempt 1: study\lf40\r6) (R5 attempt 2: study\lf40\r5b, attempt 1: r5; R4: r4c / r4b / r4)
REFS = r'C:\Users\User\nuclearoption-ref\study\lf40\refs_r3'
ROUND = 'R6'
OUTLINE_ROUND = 'R5'   # R6 changes no geometry (hook / bay / inner-skin / spinner material colours only): the outline regression keeps the R5 rules


def lock_ok():
    L = json.load(open(os.path.join(ROOT, 'tools', 'lf40_a6m2_lock.json')))
    bad = [f for f, h in L['files'].items() if hashlib.sha256(open(os.path.join(ROOT, f), 'rb').read()).hexdigest() != h]
    if bad:
        sys.exit(f'A6M2 lock broken: {bad}')


def run(args):
    print('>>', ' '.join(os.path.basename(a) if os.path.isabs(a) else a for a in args[:8]))
    r = subprocess.run(args, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in ('[lf40', '[gearslot]', '[export]', '[check] ALL', '[check] LF-40', '[check] FAIL', '[outline]', '[render]', '[render r5]', '[compose]', '[compose r5]', '[compose r6]', '[compose r6fix]', '[r5]', '[lf40tex]', '[lf40ui]', '[r6]', '[r6fix]', '[liv]', '[refs]', 'Error', 'Traceback')):
            print('   ', line[:300])
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-4000:]); sys.exit(r.returncode)


def blender(script, blend=None, *extra):
    run([BLENDER, '--background', blend if blend else '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, script), '--'] + list(extra))


STUDY_FIX = r'C:\Users\User\nuclearoption-ref\study\lf40\r6fix'     # R6fix (BDF Navy Hex only)


def r6fix():
    """R6fix (visual review of f79ada6, BDF Navy Hex only): no model rebuild (the committed lf40.blend / FBX / atlas are used as they are),
    re-bake ONLY bdf_navyhex (its liveries.json row + the atlas manifest), the model rows (unchanged model, re-confirmed), the R6 rows on all
    eight textures with the R6fix Navy Hex rows (failure paths: the 80b5f2b and f79ada6 Navy Hex textures from git), Navy Hex renders beside
    the stock FS-20 (eight cameras, same-scale incl. a 1 m wing window) and the reviewer's cameras before / after."""
    lock_ok()
    bake = os.path.join(STUDY_FIX, 'bake')
    os.makedirs(bake, exist_ok=True)
    if '--no-bake' not in sys.argv:
        blender('build_textures_lf40.py', BLEND, '--out', TEX, '--cache', bake, '--only', 'bdf_navyhex')
    for tag, rev in (('a1', '80b5f2b'), ('a3', 'f79ada6')):
        with open(os.path.join(bake, f'{tag}_lf40_livery_bdf_navyhex.png'), 'wb') as f_:
            f_.write(subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:assets/textures_lf40/lf40_livery_bdf_navyhex.png'], capture_output=True, check=True).stdout)
    if '--no-checks' not in sys.argv:
        blender('check_lf40_model.py', BLEND, '--out', os.path.join(MODEL, 'lf40_check.json'))
        blender('check_r6_lf40.py', BLEND, '--tex', TEX, '--cache', bake, '--out', os.path.join(MODEL, 'lf40_check_r6.json'))
    if '--renders' in sys.argv:
        rd = os.path.join(STUDY_FIX, 'renders')
        blender('render_liveries_lf40.py', BLEND, '--out', rd, '--tex', TEX, '--keys', 'bdf_navyhex', '--ss-wing', '2.5,1.0,0.6')
        run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'render_liveries_lf40.py'), '--',
             '--out', rd, '--stock', '--keys', 'bdf_navyhex', '--ss-wing', '2.5,1.0,0.6'])
        run([sys.executable, os.path.join(HERE, 'compose_r6_lf40.py'), rd, '--keys', 'bdf_navyhex'])
        blender('render_r6fix_lf40.py', BLEND, '--out', os.path.join(STUDY_FIX, 'review_cams'), '--tex', TEX,
                '--before', os.path.join(bake, 'a3_lf40_livery_bdf_navyhex.png'))
        run([sys.executable, os.path.join(HERE, 'compose_r6fix_lf40.py'), os.path.join(STUDY_FIX, 'review_cams')])
    lock_ok()
    print('r6fix done; A6M2 lock intact')


if __name__ == '__main__' and '--r6fix' in sys.argv:
    r6fix()
    sys.exit(0)

if __name__ == '__main__':
    lock_ok()
    blender('build_lf40.py', None, '--out', BLEND)
    blender('export_lf40.py', BLEND, '--fbx', os.path.join(MODEL, 'lf40.fbx'), '--table', os.path.join(MODEL, 'lf40_parts'))
    # R6: the eight liveries + the LF-40 skin maps (make_placeholder_textures_lf40.py was R1-R5)
    blender('build_textures_lf40.py', BLEND, '--out', TEX, '--cache', os.path.join(STUDY, 'bake'))
    blender('make_ui_lf40.py', BLEND, '--out', os.path.join(ROOT, 'assets', 'ui_lf40'))      # R6: map icon + status display art / layout
    blender('check_lf40_model.py', BLEND, '--out', os.path.join(MODEL, 'lf40_check.json'))
    a1 = os.path.join(STUDY, 'bake', 'a1_lf40_livery_bdf_navyhex.png')     # R6 attempt 3: the attempt-1 Navy Hex texture (failure path)
    with open(a1, 'wb') as f_:
        f_.write(subprocess.run(['git', '-C', ROOT, 'show', '80b5f2b:assets/textures_lf40/lf40_livery_bdf_navyhex.png'], capture_output=True, check=True).stdout)
    blender('check_r6_lf40.py', BLEND, '--tex', TEX, '--cache', os.path.join(STUDY, 'bake'), '--out', os.path.join(MODEL, 'lf40_check_r6.json'))
    od = os.path.join(STUDY, 'outline')
    blender('outline_lf40.py', A6_BLEND, '--out', od, '--tag', 'a6m2')
    blender('outline_lf40.py', BLEND, '--out', od, '--tag', 'lf40')
    run([sys.executable, os.path.join(ROOT, 'tools', 'lf40_outline_regression.py'), od, '--round', OUTLINE_ROUND, '--json', os.path.join(od, 'outline.json')])
    blender('measure_gearslot_lf40.py', A6_BLEND, '--out', os.path.join(STUDY, 'gearslot_a6m2.json'))      # R3 finding: the A6M2 leg in its slot
    blender('measure_gearslot_lf40.py', BLEND, '--out', os.path.join(STUDY, 'gearslot_lf40.json'))
    if '--renders' in sys.argv:
        rd = os.path.join(STUDY, 'renders')                # R6: every livery from six cameras + side / 3/4 below, beside stock aircraft
        blender('render_liveries_lf40.py', BLEND, '--out', rd, '--tex', TEX)
        run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'render_liveries_lf40.py'), '--', '--out', rd, '--stock'])
        run([sys.executable, os.path.join(HERE, 'compose_r6_lf40.py'), rd])
    if '--refs' in sys.argv:
        run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'render_refs_r3_lf40.py'), '--', '--out', REFS, '--lf40', BLEND])
        run([sys.executable, os.path.join(HERE, 'compose_refs_lf40.py'), REFS])
    lock_ok()
    print('done; A6M2 lock intact')
