"""Me 262 model pipeline (round R1 skeleton): build (.blend + contract) -> FBX + parts table -> model checks [-> review renders].

  python blender/me262/run_me262.py [--renders <out dir>] [--cockpit-only]

The review side-by-side sheet is made separately (it shows the reference, so it never lives in the repo):
  python blender/me262/compose_me262.py --ours <renders dir> --ref <reference renders dir> --out <dir> --sheet <png>
Exit code 1 if any step fails or any check row fails.
"""
import os, sys, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BLENDER = r"C:\Users\User\Mod Tools for Total War Also Blender\tools\blender-5.2.2-stage\blender-5.2.2-windows-x64\blender.exe"
if os.environ.get('ME262_BLENDER') or not os.path.exists(BLENDER):     # r8h (2026-12-12): that copy is gone; point ME262_BLENDER at the
    BLENDER = os.environ.get('ME262_BLENDER', 'blender')                # Blender 5.2.2 build to use (the R8 rounds' read-only copy)
MODEL = os.path.join(ROOT, 'assets', 'model_me262')
BLEND = os.path.join(MODEL, 'me262.blend')


def run(args):
    print('>>', ' '.join(os.path.basename(a) if os.path.isabs(a) else a for a in args[:7]), '...')
    r = subprocess.run(args, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in ('[me262 art]', '[me262]', '[export]', '[render]', '[check]', 'Error', 'Traceback')):
            print('   ', line[:300])
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-4000:])
        sys.exit(r.returncode)


def blender(script, blend=None, *extra):
    run([BLENDER, '--background', blend if blend else '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, script), '--']
        + list(extra))


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    import me262_spec as S
    CK2 = getattr(S, 'CK2', False)                                # 2026-12-24 user review: cockpit rebuild
    run([sys.executable, os.path.join(HERE, 'textures', 'make_cockpit_art_ck2.py' if CK2 else 'make_cockpit_art_me262.py')])   # R4: dial atlas (plain Python, before the build)
    keep = os.path.join(ROOT, 'assets', 'textures_me262', 'me262_skin_placeholder.png'); old = None
    if CK2 and '--cockpit-only' in sys.argv and os.path.exists(keep):
        old = open(keep, 'rb').read()                                # the build writes a bare placeholder that the skin bake then replaces
    blender('build_me262.py', None, '--out', BLEND)
    if old is not None:
        open(keep, 'wb').write(old)
    if CK2:
        blender(os.path.join('textures', 'bake_ck_atlas_me262.py'), BLEND)      # cockpit atlas (own material and maps; the skin atlas is untouched)
    if not (CK2 and '--cockpit-only' in sys.argv):               # --cockpit-only: skin maps and liveries stay (the build prints the skin atlas hash)
        blender('bake_me262_maps.py', BLEND)                         # R3: panel lines / fasteners -> lines, n, ao, placeholder
        blender('me262_liveries.py', BLEND)                          # R6: the seven liveries + skin b / m / dmg + atlas manifest (after the line mask)
    blender('export_me262.py', BLEND, '--fbx', os.path.join(MODEL, 'me262.fbx'), '--table', os.path.join(MODEL, 'me262_parts'))
    blender('check_me262_model.py', BLEND, '--out', os.path.join(MODEL, 'me262_check.json'))
    if '--renders' in sys.argv:
        blender('render_me262.py', BLEND, '--out', sys.argv[sys.argv.index('--renders') + 1])
    ok = json.load(open(os.path.join(MODEL, 'me262_check.json')))['ok']
    print('CHECK', 'ALL PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)
