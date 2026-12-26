"""FI-44 round R6: THE one command that (re-)bakes every FI-44 livery on the current FI-44 blend, renders the compares and installs the set.
docs/fi44_design.md 9 ("re-bake and compare all eight after any geometry change"), 13 R6.

  python blender/fi44/run_fi44_r6.py [--maps] [--install] [--no-render] [--stock] [--blend <fi44_rN.blend>] [--only k,k]

  --maps      re-bake the skin maps (normal, AO, line mask) on the blend first (blender/me262/bake_me262_maps.py through
              bake_alias_fi44.py, read only) and the R1 BDF placeholder row while fi44_liv.PLACEHOLDER is not empty. REQUIRED after any
              geometry change (R4 hook recess, R5 if it touches the skin): a re-packed atlas makes the old maps stale, and the bake aborts
              on a stale line mask.
  (always)    every ready row of fi44_liv.SCHEMES (build_textures_fi44.py): liveries, fi44_skin_m, table, atlas manifest, report.
  --install   copy the set into assets/textures_fi44 (the build reads it from there).
  hook        (R4 model) render_fi44_hook_liveries.py + compose_fi44_hook_liveries.py: belly / hook close-ups of all rows -> study\fi44\r4\hook_liveries_r4.png
  renders     render_fi44_liveries.py (FI-44, eight cameras + close-ups) and, with --stock or when missing, the stock aircraft through
              render_stock_fi44.py (blender/lf40/render_liveries_lf40.py --stock read only + fi44_liv.STOCK_REF; same cameras); compose_fi44_liveries.py sheets.
Study output (outside the repo): FI44_STUDY, default C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r6 (tex\\, renders\\, sheets\\).
Blender: env FI44_BLENDER, else nuclearoption-ref\\tools_ext\\blender-5.2.2\\blender.exe. The Me 262 / LF-40 files are only read: hashed
before and after (exit 1 if one moved).
"""
import os, sys, subprocess, json, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import fi44_liv as LV
BLENDER = os.environ.get('FI44_BLENDER', r'C:\Users\User\nuclearoption-ref\tools_ext\blender-5.2.2\blender.exe')
STUDY = os.environ.get('FI44_STUDY', r'C:\Users\User\nuclearoption-ref\study\fi44\r6')
TEX, REN, SHEETS = (os.path.join(STUDY, d) for d in ('tex', 'renders', 'sheets'))
DST = os.path.join(ROOT, 'assets', 'textures_fi44')
a = sys.argv
BLEND = os.path.abspath(a[a.index('--blend') + 1]) if '--blend' in a else os.path.join(ROOT, 'assets', 'model_fi44', 'fi44_r1.blend')
MAPS = ('fi44_skin_n.png', 'fi44_skin_ao.png', 'fi44_skin_lines.png')


def lock():
    h = {}
    for d in ('blender/me262', 'assets/model_me262', 'assets/textures_me262', 'blender/lf40', 'assets/textures_lf40'):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            if '__pycache__' in dp:
                continue
            for f in fs:
                p = os.path.join(dp, f)
                h[os.path.relpath(p, ROOT)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return h


def run(args, keys=('[fi44', '[bake]', '[me262 liv]', '[liv]', '[sheet]', 'Error', 'Traceback')):
    r = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL, encoding='utf-8', errors='replace')
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in keys):
            print('   ', line[:300], flush=True)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-4000:]); sys.exit(r.returncode)
    return r.stdout


def blender(blend, script, *extra):
    args = [BLENDER, '--background'] + ([blend] if blend else ['--factory-startup']) + ['--python-exit-code', '1', '--python', script, '--'] + list(extra)
    return run(args)


def maps():
    """skin maps + the R1 placeholder row re-baked on BLEND (the run_fi44_r1.py R1c path, Me 262 scripts read only)"""
    mt = os.path.join(STUDY, 'maps'); os.makedirs(mt, exist_ok=True)
    alias = os.path.join(HERE, 'bake_alias_fi44.py')
    blender(BLEND, alias, '--script', os.path.join(ROOT, 'blender', 'me262', 'bake_me262_maps.py'), '--tex', mt)
    for m in MAPS:
        shutil.copyfile(os.path.join(mt, m.replace('fi44_', 'me262_')), os.path.join(TEX, m))
    if LV.PLACEHOLDER:
        import fi44_spec as F
        D = json.load(open(os.path.join(ROOT, 'blender', 'me262', 'textures', 'liveries', 'me262_schemes.json'), encoding='utf-8'))
        D['marks']['fin_serial'].update(F.FIN_SERIAL)
        data = os.path.join(mt, 'fi44_schemes_placeholder.json')
        json.dump(D, open(data, 'w', encoding='utf-8'), indent=1)
        blender(BLEND, alias, '--script', os.path.join(ROOT, 'blender', 'me262', 'me262_liveries.py'), '--tex', mt, '--no-dmg', '--data', data)
        tab = json.load(open(os.path.join(mt, 'me262_liveries.json'), encoding='utf-8'))
        cur = json.load(open(os.path.join(TEX, 'fi44_liveries.json'), encoding='utf-8')) if os.path.exists(os.path.join(TEX, 'fi44_liveries.json')) else {}
        for k, ph in LV.PLACEHOLDER.items():
            shutil.copyfile(os.path.join(mt, f'me262_livery_{k}.png'), os.path.join(TEX, ph['texture']))
            cur[k] = dict(tab[k], texture=ph['texture'])
        json.dump(cur, open(os.path.join(TEX, 'fi44_liveries.json'), 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__':
    before = lock()
    for d in (TEX, REN, SHEETS):
        os.makedirs(d, exist_ok=True)
    print('[fi44 r6] blend', BLEND, 'study', STUDY, flush=True)
    if '--maps' in a:
        maps()
    else:                                                    # skin maps of the current atlas + the placeholder row from the repo
        for f in MAPS + tuple(ph['texture'] for ph in LV.PLACEHOLDER.values()):
            shutil.copyfile(os.path.join(DST, f), os.path.join(TEX, f))
        if not os.path.exists(os.path.join(TEX, 'fi44_liveries.json')):
            shutil.copyfile(os.path.join(DST, 'fi44_liveries.json'), os.path.join(TEX, 'fi44_liveries.json'))
    extra = ['--only', a[a.index('--only') + 1]] if '--only' in a else []
    hook_sheet = False
    blender(BLEND, os.path.join(HERE, 'build_textures_fi44.py'), '--tex', TEX, *extra)
    if '--no-render' not in a:
        keys = a[a.index('--only') + 1] if '--only' in a else ','.join(LV.BUILT)
        blender(BLEND, os.path.join(HERE, 'render_fi44_liveries.py'), '--tex', TEX, '--out', REN, '--keys', keys)
        need = [k for k in keys.split(',') if '--stock' in a or not os.path.exists(os.path.join(REN, f'stock_{k}_left.png'))]
        if need:
            blender(None, os.path.join(HERE, 'render_stock_fi44.py'), '--out', REN, '--stock', '--keys', ','.join(need))
        run([sys.executable, os.path.join(HERE, 'compose_fi44_liveries.py'), '--renders', REN, '--out', SHEETS, '--keys', keys])
        # R4 (2026-12-18): belly / hook close-ups of every row on the hook model + the sheet next to the R4 study (study\fi44\r4)
        if '--only' not in a and json.load(open(os.path.join(os.path.dirname(BLEND), 'fi44_art_r1.json'), encoding='utf-8')).get('tailhook'):
            blender(BLEND, os.path.join(HERE, 'render_fi44_hook_liveries.py'), '--tex', TEX, '--out', REN, '--finish-compare')
            hook_sheet = True
    if '--install' in a:
        files = [f'fi44_livery_{k}.png' for k in LV.BUILT] + [ph['texture'] for ph in LV.PLACEHOLDER.values()] + \
                ['fi44_skin_m.png', 'fi44_liveries.json', 'fi44_atlas_manifest.json', 'fi44_liveries_report.json'] + (list(MAPS) if '--maps' in a else [])
        for f in files:
            shutil.copyfile(os.path.join(TEX, f), os.path.join(DST, f))
        print('[fi44 r6] installed', len(files), 'files into', DST)
        for f in sorted(os.listdir(DST)):           # a livery row that left the table (R6: the R1 'pala_desert' placeholder) leaves the build too
            if f.startswith('fi44_livery_') and f.endswith('.png') and f not in files:
                os.remove(os.path.join(DST, f)); print('[fi44 r6] removed the old row', f)
    if hook_sheet:      # composed AFTER the install (2026-12-18): the R6 stub row wants the sheet newer than the installed liveries it shows
        run([sys.executable, os.path.join(HERE, 'compose_fi44_hook_liveries.py'), '--renders', REN,
             '--out', os.path.join(os.path.dirname(STUDY), 'r4', 'hook_liveries_r4.png')])
    after = lock()
    moved = [f for f in set(before) | set(after) if before.get(f) != after.get(f)]
    print('FI44 R6 LIVERIES', 'DONE' if not moved else 'FAIL', '| Me 262 / LF-40 lock', 'intact' if not moved else f'MOVED {moved[:5]}')
    sys.exit(0 if not moved else 1)
