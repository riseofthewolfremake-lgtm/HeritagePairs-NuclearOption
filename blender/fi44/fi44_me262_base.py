"""The Me 262 inputs the FI-44 art is built from, pinned at the accepted r8h state (commit 9560d2d; 2026-12-24: the Me 262 cockpit is being
rebuilt, the FI-44 has its own glass cockpit and must not follow it). base(name) returns the working-tree file while its git blob id is the
pinned one, else a copy of the pinned blob taken from git into the study folder (outside the repo). Plain Python, also inside Blender."""
import os, hashlib, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
COMMIT = '9560d2d'
CACHE = os.environ.get('FI44_ME262_BASE', r'C:\Users\User\nuclearoption-ref\study\fi44\me262_base_9560d2d')


def _blob(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def base(name):
    """name: a file of assets/model_me262, e.g. 'me262.blend', 'me262_contract.json'"""
    rel = 'assets/model_me262/' + name
    want = subprocess.run(['git', '-C', ROOT, 'rev-parse', f'{COMMIT}:{rel}'], capture_output=True, text=True, check=True).stdout.strip()
    here = os.path.join(ROOT, *rel.split('/'))
    if os.path.exists(here):
        d = open(here, 'rb').read()
        if want in (_blob(d), _blob(d.replace(b'\r\n', b'\n'))):
            return here
    out = os.path.join(CACHE, name)
    if not (os.path.exists(out) and _blob(open(out, 'rb').read()) == want):
        os.makedirs(CACHE, exist_ok=True)
        d = subprocess.run(['git', '-C', ROOT, 'cat-file', 'blob', want], capture_output=True, check=True).stdout
        assert _blob(d) == want
        open(out, 'wb').write(d)
    print('[fi44 base]', name, 'pinned copy', out)
    return out
