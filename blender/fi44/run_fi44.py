"""FI-44 R0 art pipeline (offline): stock facts -> seat measure (D3) -> build fi44_r0.blend + fi44_art_r0.json -> art checks -> review renders
-> comparison sheet. The Me 262 files are only read: every file under blender/me262 and assets/model_me262 is hashed before and after.

  python blender/fi44/run_fi44.py            (Blender: env FI44_BLENDER, else nuclearoption-ref\\tools_ext\\blender-5.2.2\\blender.exe)
Study outputs (outside the repo): C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r0 (stock_fi44.*, seat.json, fi44_art_r0_check.json,
renders\\, art_r0.png). Exit 1 if a step fails, a check row fails or the Me 262 lock moved.
"""
import os, sys, subprocess, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BLENDER = os.environ.get('FI44_BLENDER', r'C:\Users\User\nuclearoption-ref\tools_ext\blender-5.2.2\blender.exe')
R0 = r'C:\Users\User\nuclearoption-ref\study\fi44\r0'
ME_BLEND = os.path.join(ROOT, 'assets', 'model_me262', 'me262.blend')
OUT = os.path.join(ROOT, 'assets', 'model_fi44', 'fi44_r0.blend')


def lock():
    h = {}
    for d in ('blender/me262', 'assets/model_me262'):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            if '__pycache__' in dp:
                continue
            for f in fs:
                p = os.path.join(dp, f)
                h[os.path.relpath(p, ROOT)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return h


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in ('[fi44', 'Error', 'Traceback')):
            print('   ', line[:300])
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-3000:]); sys.exit(r.returncode)


def blender(blend, script, *extra):
    run([BLENDER, '--background', blend, '--python-exit-code', '1', '--python', os.path.join(HERE, script), '--'] + list(extra))


if __name__ == '__main__':
    before = lock()
    run([sys.executable, os.path.join(HERE, 'fi44_stock_facts.py'), R0])
    blender(ME_BLEND, 'measure_seat_fi44.py', R0)
    blender(ME_BLEND, 'build_fi44.py', '--out', OUT)
    blender(OUT, 'check_fi44_art.py', '--out', os.path.join(R0, 'fi44_art_r0_check.json'))
    rd = os.path.join(R0, 'renders')
    blender(ME_BLEND, 'render_fi44_r0.py', '--tag', 'me262', '--out', rd)
    blender(OUT, 'render_fi44_r0.py', '--tag', 'fi44', '--out', rd)
    run([sys.executable, os.path.join(HERE, 'compose_fi44_r0.py'), rd, os.path.join(R0, 'art_r0.png'), os.path.join(R0, 'seat.json')])
    moved = [f for f, v in lock().items() if before.get(f) != v] + [f for f in before if f not in lock()]
    ok = json.load(open(os.path.join(R0, 'fi44_art_r0_check.json')))['ok']
    print('FI44 ART CHECK', 'ALL PASS' if ok else 'FAIL', '| Me 262 lock', 'intact' if not moved else f'MOVED {moved}')
    sys.exit(0 if ok and not moved else 1)
