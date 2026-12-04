"""1.9.17: build, export and check the LF-40 airbrake add-on from the SHIPPED model (which is only read). The FD-32 1.9.12 runner, on the LF-40.

  python blender/lf40/run_airbrake_lf40.py [--out <dir>] [--renders [<render dir>]]

Steps
  1. lf40_airbrake.py on assets/model_lf40/lf40.blend              -> <out>/lf40_airbrake.blend + lf40_airbrake.json
  2. export_lf40.py (the LF-40's own FBX exporter) on that .blend   -> <out>/lf40_airbrake.fbx + lf40_airbrake_parts.md / .json
  3. check_airbrake_lf40.py on the shipped model                    -> <out>/lf40_airbrake_check.json (exit 1 on a failed row)
  4. --renders: every livery, panels shut / open and the 1.9.16 model without panels, same cameras (render_airbrake_lf40.py), contact
     sheets. Default render dir: nuclearoption-ref/study/v1917/lf40_airbrake (review material, not in git).
Default <out> = assets/model_lf40. lf40.blend / lf40.fbx and every texture in assets/textures_lf40 are not written; their hashes are compared
before and after (no re-pack of the livery atlas, so no re-bake).
"""
import os, sys, subprocess, hashlib, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from run_lf40 import BLENDER

MODEL = os.path.join(ROOT, 'assets', 'model_lf40')
TEX = os.path.join(ROOT, 'assets', 'textures_lf40')
RENDERS = r"C:\Users\User\nuclearoption-ref\study\v1917\lf40_airbrake"


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12]


def bl(args, keys=('[lf40-airbrake]', '[export]', '[check]', '[render]', 'Error', 'Traceback')):
    print('>>', ' '.join(os.path.basename(a) for a in args[:4]), '...', flush=True)
    r = subprocess.run([BLENDER, '--background', '--python-exit-code', '1'] + args, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in keys):
            print('   ', line[:600])
    if r.returncode:
        print((r.stdout + r.stderr)[-3000:])
        sys.exit(f'step failed: {os.path.basename(args[2]) if len(args) > 2 else args}')


def sheets(rdir):
    from PIL import Image
    tiles = json.load(open(os.path.join(rdir, 'tiles.json')))
    for k, fs in sorted(tiles.items()):
        ims = [Image.open(f).convert('RGB') for f in fs if os.path.exists(f)]
        if not ims:
            continue
        w, h = ims[0].size
        n = 3
        sheet = Image.new('RGB', (w * n, h * ((len(ims) + n - 1) // n)))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % n) * w, (i // n) * h))
        sheet.save(os.path.join(rdir, f'sheet_{k}.jpg'), quality=88)
    print('[airbrake] contact sheets', len(tiles), 'in', rdir)


def main():
    a = sys.argv[1:]
    out = os.path.abspath(a[a.index('--out') + 1]) if '--out' in a else MODEL
    os.makedirs(out, exist_ok=True)
    blend, fbx = os.path.join(MODEL, 'lf40.blend'), os.path.join(MODEL, 'lf40.fbx')
    texs = {f: sha(os.path.join(TEX, f)) for f in sorted(os.listdir(TEX)) if f.endswith(('.png', '.json'))}
    before = (sha(blend), sha(fbx))
    bl([blend, '--python', os.path.join(HERE, 'lf40_airbrake.py'), '--', '--out', out])
    ab = os.path.join(out, 'lf40_airbrake.blend')
    bl([ab, '--python', os.path.join(HERE, 'export_lf40.py'), '--', '--fbx', os.path.join(out, 'lf40_airbrake.fbx'), '--table', os.path.join(out, 'lf40_airbrake_parts')])
    bl([blend, '--python', os.path.join(HERE, 'check_airbrake_lf40.py'), '--', os.path.join(out, 'lf40_airbrake.json'), os.path.join(out, 'lf40_airbrake.fbx'),
        os.path.join(out, 'lf40_airbrake_check.json')])
    if (sha(blend), sha(fbx)) != before:
        sys.exit('the main model files changed during the run')
    changed = [f for f, h in texs.items() if sha(os.path.join(TEX, f)) != h]
    if changed:
        sys.exit(f'textures changed during the run: {changed}')
    print('[airbrake] main model untouched: lf40.blend', before[0], 'lf40.fbx', before[1], f'; {len(texs)} files in assets/textures_lf40 unchanged')
    for f in ('lf40_airbrake.fbx', 'lf40_airbrake.json', 'lf40_airbrake.blend'):
        print('[airbrake]', f, sha(os.path.join(out, f)), os.path.getsize(os.path.join(out, f)), 'bytes')
    if '--renders' in a:
        i = a.index('--renders')
        rdir = os.path.abspath(a[i + 1]) if len(a) > i + 1 and not a[i + 1].startswith('--') else RENDERS
        tj = os.path.join(rdir, 'tiles.json')
        if os.path.exists(tj):
            os.remove(tj)
        bl([blend, '--python', os.path.join(HERE, 'render_airbrake_lf40.py'), '--', TEX, rdir])
        bl([blend, '--python', os.path.join(HERE, 'render_airbrake_lf40.py'), '--', TEX, rdir, '--no-panels'])
        sheets(rdir)


if __name__ == '__main__':
    main()
