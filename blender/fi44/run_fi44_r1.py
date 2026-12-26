"""FI-44 R1 art pipeline (offline; art into the build, docs/fi44_design.md 13 R1):
build fi44_r1.blend (fi44_spec.R1: one-loft stab, root fairing, painted rack / plugs, re-packed atlas) -> skin maps re-baked on that atlas
(blender/me262/bake_me262_maps.py, read only, run on the FI-44 blend) -> liveries re-baked (blender/me262/me262_liveries.py, same) ->
the FI-44 placeholder set copied to assets/textures_fi44 as fi44_* -> FBX + parts table + fi44_contract.json (export_fi44.py) ->
livery compare renders (render_fi44_r1.py). The Me 262 files are only read: blender/me262 + assets/model_me262 + assets/textures_me262 hashed
before and after.

  python blender/fi44/run_fi44_r1.py [--model-only] [--no-render]     (--model-only from R4 on: no bake, assets/textures_fi44 untouched; Blender: env FI44_BLENDER, else nuclearoption-ref\\tools_ext\\blender-5.2.2\\blender.exe)
Study outputs (outside the repo): C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r1 (tex\\ = the full re-bake, renders\\). Exit 1 on any failure.
Only the two placeholder rows of design 13 R0 are copied (PALA Desert, BDF Matte Gray); the Me 262's period row is never copied.
"""
import os, sys, subprocess, json, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
BLENDER = os.environ.get('FI44_BLENDER', r'C:\Users\User\nuclearoption-ref\tools_ext\blender-5.2.2\blender.exe')
R1 = os.environ.get('FI44_STUDY', r'C:\Users\User\nuclearoption-ref\study\fi44\r1')   # R1b run: FI44_STUDY=...\study\fi44\r1b (R1c: ...\r1c)
TEX = os.path.join(R1, 'tex')
sys.path.insert(0, HERE)
import fi44_me262_base
ME_BLEND = fi44_me262_base.base('me262.blend')          # the pinned r8h blend (2026-12-24: the Me 262 cockpit is rebuilt in parallel)
OUT = os.path.join(ROOT, 'assets', 'model_fi44', 'fi44_r1.blend')
MODEL = os.path.join(ROOT, 'assets', 'model_fi44')
DST = os.path.join(ROOT, 'assets', 'textures_fi44')
COPY = {'me262_skin_n.png': 'fi44_skin_n.png', 'me262_skin_ao.png': 'fi44_skin_ao.png', 'me262_skin_lines.png': 'fi44_skin_lines.png',
        'me262_livery_pala_desert.png': 'fi44_livery_pala_desert.png', 'me262_livery_bdf_mattegrey.png': 'fi44_livery_bdf_mattegrey.png'}
ROWS = ('pala_desert', 'bdf_mattegrey')
MODEL_ONLY = '--model-only' in sys.argv           # R4+: build, check, export only (textures are run_fi44_r6.py's)


def lock():
    h = {}
    for d in ('blender/me262', 'assets/model_me262', 'assets/textures_me262'):
        for dp, _, fs in os.walk(os.path.join(ROOT, d)):
            if '__pycache__' in dp:
                continue
            for f in fs:
                p = os.path.join(dp, f)
                h[os.path.relpath(p, ROOT)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return h


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    for line in (r.stdout + r.stderr).splitlines():
        if any(k in line for k in ('[fi44', '[export', '[bake]', '[me262 liv]', 'Error', 'Traceback')):   # '[fi44' also matches '[fi44 alias]'
            print('   ', line[:260])
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-3000:]); sys.exit(r.returncode)


def blender(blend, script, *extra):
    run([BLENDER, '--background', blend, '--python-exit-code', '1', '--python', script, '--'] + list(extra))


if __name__ == '__main__':
    before = lock()
    os.makedirs(TEX, exist_ok=True); os.makedirs(DST, exist_ok=True)
    blender(ME_BLEND, os.path.join(HERE, 'build_fi44.py'), '--out', OUT)
    chk = os.path.join(R1, 'fi44_art_r1_check.json')
    blender(OUT, os.path.join(HERE, 'check_fi44_art.py'), '--out', chk)       # the R0 geometry rows (tail sweep, rack, packs, symmetry) on the R1 art
    ck = json.load(open(chk, encoding='utf-8'))
    for r in ck.get('rows', []):
        print('   ', r.get('id'), 'PASS' if r.get('ok') else 'FAIL', str(r.get('msg', ''))[:200])
    if not ck.get('ok'):
        print('FI44 R1 ART FAIL: art checks'); sys.exit(1)
    sys.path.insert(0, HERE)
    import fi44_spec as F
    if getattr(F, 'R3', False):                          # R3: seat / cockpit / jettison-frame rows (needs the stock figure extract of the study folder)
        chk3 = os.path.join(R1, 'fi44_r3_check.json')
        blender(OUT, os.path.join(HERE, 'check_fi44_r3.py'), '--out', chk3)
        if not json.load(open(chk3, encoding='utf-8')).get('ok'):
            print('FI44 R3 ART FAIL: seat / cockpit checks'); sys.exit(1)
    if getattr(F, 'R4', False):                          # R4: hook / recess rows (outline regression against the pre-R4 dump)
        pre = os.environ.get('FI44_R4_PRE', r'C:\Users\User\nuclearoption-ref\study\fi44\r4\geom_pre_r4.npz')
        chk4 = os.path.join(R1, 'fi44_r4_check.json')
        blender(OUT, os.path.join(HERE, 'check_fi44_r4.py'), '--out', chk4, *(['--pre', pre] if os.path.exists(pre) else []))
        c4 = json.load(open(chk4, encoding='utf-8'))
        for r in c4['rows']:
            print('   ', r['id'], 'PASS' if r['ok'] else 'FAIL', r['msg'][:200])
        if not c4.get('ok'):
            print('FI44 R4 ART FAIL: hook / recess checks'); sys.exit(1)
    if getattr(F, 'R5', False):                          # R5 (2026-12-20): damage internals rows (Me 262 R5 rows + FI-44 rows; outline vs the pre-R5 dump)
        r5d = os.environ.get('FI44_R5_STUDY', r'C:\Users\User\nuclearoption-ref\study\fi44\r5')
        pre5, base5 = os.path.join(r5d, 'geom_pre_r5.npz'), os.path.join(r5d, 'r5_check_base.json')
        chk5 = os.path.join(R1, 'fi44_r5_check.json')
        blender(OUT, os.path.join(HERE, 'check_fi44_r5.py'), '--out', chk5, *(['--pre', pre5] if os.path.exists(pre5) else []),
                *(['--base', base5] if os.path.exists(base5) else []))
        c5 = json.load(open(chk5, encoding='utf-8'))
        for r in c5['rows']:
            print('   ', r['id'], 'PASS' if r['ok'] else 'FAIL', str(r['msg'])[:200])
        shutil.copyfile(chk5, os.path.join(MODEL, 'fi44_r5_check.json'))      # the stub / Unity side read the repo copy
        if not c5.get('ok'):
            print('FI44 R5 ART FAIL: damage-internals checks'); sys.exit(1)
    if getattr(F, 'ENG2', False):                        # ENG2 (2026-12-24): fans + engine rear, nothing else changed vs the pre-ENG2 blend
        pre2 = os.environ.get('FI44_ENG2_PRE', r'C:\Users\User\nuclearoption-ref\study\fi44\eng2\fi44_before.blend')
        chk2 = os.path.join(R1, 'fi44_eng2_check.json')
        blender(OUT, os.path.join(HERE, 'check_fi44_eng2.py'), '--out', chk2, *(['--pre', pre2] if os.path.exists(pre2) else []))
        c2 = json.load(open(chk2, encoding='utf-8'))
        for r in c2['rows']:
            print('   ', r['id'], 'PASS' if r['ok'] else 'FAIL', str(r['msg'])[:260])
        shutil.copyfile(chk2, os.path.join(MODEL, 'fi44_eng2_check.json'))
        if not c2.get('ok'):
            print('FI44 ENG2 ART FAIL: engine checks'); sys.exit(1)
    if MODEL_ONLY:
        # R4 on: the textures belong to run_fi44_r6.py (eight liveries); this run must not put the R1 placeholder set back
        print('    --model-only: no skin-map / livery bake, assets/textures_fi44 untouched (re-bake: python blender/fi44/run_fi44_r6.py --maps --install)')
    elif getattr(F, 'R1C', False):
        # R1c: the bakes run through bake_alias_fi44.py (add-on skin objects painted as the fuselage part under them) and the liveries read
        # an FI-44 copy of the Me 262 scheme data with the fin serial moved above the stab root fairing (the Me 262 file is only read)
        D = json.load(open(os.path.join(ROOT, 'blender', 'me262', 'textures', 'liveries', 'me262_schemes.json'), encoding='utf-8'))
        D['marks']['fin_serial'].update(F.FIN_SERIAL)
        D['_fi44'] = 'FI-44 R1c copy of blender/me262/textures/liveries/me262_schemes.json: marks.fin_serial z / height = fi44_spec.FIN_SERIAL'
        data = os.path.join(TEX, 'fi44_schemes.json')
        json.dump(D, open(data, 'w', encoding='utf-8'), indent=1)
        alias = os.path.join(HERE, 'bake_alias_fi44.py')
        blender(OUT, alias, '--script', os.path.join(ROOT, 'blender', 'me262', 'bake_me262_maps.py'), '--tex', TEX)
        blender(OUT, alias, '--script', os.path.join(ROOT, 'blender', 'me262', 'me262_liveries.py'), '--tex', TEX, '--no-dmg', '--data', data)
    else:
        blender(OUT, os.path.join(ROOT, 'blender', 'me262', 'bake_me262_maps.py'), '--tex', TEX)
        blender(OUT, os.path.join(ROOT, 'blender', 'me262', 'me262_liveries.py'), '--tex', TEX, '--no-dmg')
    if not MODEL_ONLY:
        for a, b in COPY.items():
            shutil.copyfile(os.path.join(TEX, a), os.path.join(DST, b))
        tab = json.load(open(os.path.join(TEX, 'me262_liveries.json'), encoding='utf-8'))
        out = {}
        for k in ROWS:
            e = dict(tab[k]); e['texture'] = 'fi44_livery_' + k + '.png'
            out[k] = e
        json.dump(out, open(os.path.join(DST, 'fi44_liveries.json'), 'w', encoding='utf-8'), indent=1)
        man = json.load(open(os.path.join(TEX, 'me262_atlas_manifest.json'), encoding='utf-8'))
        json.dump(dict(note='FI-44 R1 atlas (fi44_r1.blend), baked by blender/me262 bake + livery scripts run on the FI-44 blend; copied rows only',
                       blend_sha256=hashlib.sha256(open(OUT, 'rb').read()).hexdigest(), copied={b: hashlib.sha256(open(os.path.join(DST, b), 'rb').read()).hexdigest()
                                                                                                 for b in COPY.values()},
                       atlas=man.get('atlas', man.get('hash'))), open(os.path.join(DST, 'fi44_atlas_r1.json'), 'w', encoding='utf-8'), indent=1)
    blender(OUT, os.path.join(HERE, 'export_fi44.py'), '--fbx', os.path.join(MODEL, 'fi44.fbx'), '--table', os.path.join(MODEL, 'fi44_parts'),
            '--art', os.path.join(MODEL, 'fi44_art_r1.json'))
    if getattr(F, 'R4', False):                          # R4 report: mesh-measured reach + the arrest stub (tools/flightmodel/fi44_hook.py)
        c4 = json.load(open(os.path.join(R1, 'fi44_r4_check.json'), encoding='utf-8'))
        rr = {r['id']: r for r in c4['rows']}
        rep_p = os.path.join(MODEL, 'fi44_hook_r4.json')
        mesh = dict(source='blender/fi44/check_fi44_r4.py on ' + os.path.basename(OUT), rows={k: dict(ok=v['ok'], msg=v['msg']) for k, v in rr.items()},
                    tail_strike_deg=rr['H_reach']['tail_strike_deg'], tail_strike_static_deg=rr['H_reach']['tail_strike_static_deg'],
                    worst_end_h=rr['H_reach']['worst_end_h'], worst_end_geom_h=rr['H_reach'].get('worst_end_geom_h'), min_behind_mains=rr['H_reach']['min_behind_mains'],
                    reach=c4['data']['reach']['rows'], atlas=c4['data']['atlas'], outline=c4['data'].get('outline'))
        # 2026-12-18 (review fix rebuild): 'atlas' keeps the FIRST R4 build's record (vs the pre-R4 manifest: fus_rear moved, re-bake needed);
        # a later rebuild checks against the re-baked manifest and goes to 'atlas_after_rebake'
        _prev = json.load(open(rep_p, encoding='utf-8')).get('mesh', {}) if os.path.exists(rep_p) else {}
        if _prev.get('atlas', {}).get('moved'):
            mesh['atlas'] = _prev['atlas']
            mesh['atlas_after_rebake'] = dict(c4['data']['atlas'], note='check_fi44_r4.py H_atlas of this build vs the installed (re-baked) manifest')
        json.dump(dict(note='FI-44 R4 hook numbers (offline; MEASURED on the built mesh / game-law stub, not flown)', mesh=mesh), open(rep_p, 'w', encoding='utf-8'), indent=1)
        mj = os.path.join(R1, 'fi44_hook_model.json')
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'flightmodel', 'fi44_hook.py'), os.path.join(MODEL, 'fi44_contract.json'), '--json', mj],
                       stdin=subprocess.DEVNULL)
        model = json.load(open(mj, encoding='utf-8'))
        model.pop('geometry', None)
        json.dump(dict(note='FI-44 R4 hook numbers (offline; MEASURED on the built mesh / game-law stub, not flown)', mesh=mesh, model=model),
                  open(rep_p, 'w', encoding='utf-8'), indent=1)
        print('    R4 report', rep_p, 'model ok', model['ok'], 'peak hook force', model['peak_hook_force_N'], 'N')
        if not model['ok']:
            print('FI44 R4 FAIL: hook model verdict'); sys.exit(1)
    if '--no-render' not in sys.argv:
        blender(OUT, os.path.join(HERE, 'render_fi44_r1.py'), '--tex', DST, '--out', os.path.join(R1, 'renders'))
    after = lock()
    moved = [f for f in set(before) | set(after) if before.get(f) != after.get(f)]
    print('FI44 R1 ART', 'DONE' if not moved else 'FAIL', '| Me 262 lock', 'intact' if not moved else f'MOVED {moved[:5]}')
    sys.exit(0 if not moved else 1)
