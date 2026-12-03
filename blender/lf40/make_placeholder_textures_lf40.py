"""LF-40 R1 PLACEHOLDER livery (docs/lf40_design.md 15 R1 "placeholder livery"; the eight real liveries are R6, section 9).

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/make_placeholder_textures_lf40.py -- --out assets/textures_lf40

Writes two flat modern placeholder liveries on the livery atlas (BDF matte grey #7C7B7B, the FS-12 hue of design 9 row 2; PALA sand
#9B8B7C, the FS-20 desert base of row 5), lf40_skin_b.png (= the BDF placeholder, the material default), lf40_liveries.json (one row
per faction, none shared) and lf40_atlas_manifest.json (blender/atlas_guard.py, the 1.8.16 guard: the hash of THIS model's atlas).
The LF-40 reuses the A6M2 r8o livery atlas unchanged (tools/lf40_outline_regression.py 'atlas' row), so LF40Build reads the A6M2's
normal / metallic / AO / damage skin maps read-only in R1; R6 bakes the LF-40's own maps (geometry-change-rebakes-skin).
"""
import bpy, os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'blender', 'v2', 'textures'), os.path.join(ROOT, 'blender')]
import tex_lib as T
import atlas_guard as AG
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'textures_lf40')
RES = 2048
ROWS = [('placeholder_bdf', 'LF-40 Placeholder Grey (R1)', 'BDF', '#7C7B7B'),
        ('placeholder_pala', 'LF-40 Placeholder Sand (R1)', 'PALA', '#9B8B7C')]
if os.path.normcase(OUT).endswith(os.path.normcase(os.path.join('assets', 'textures_a6m2'))):
    raise SystemExit('refusing to write into assets/textures_a6m2')
os.makedirs(OUT, exist_ok=True)


def rgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


table = {}
written = []
for key, name, fac, hexc in ROWS:
    arr = np.ones((RES, RES, 3), np.float32) * np.array(rgb(hexc), np.float32)
    p = os.path.join(OUT, f'lf40_livery_{key}.png')
    T.save_png(arr, p)
    written.append(p)
    table[key] = dict(texture=os.path.basename(p), name=name, label=name, faction=fac, both=False, glossiness=0.3,
                      colors=[dict(color=hexc.upper() + 'FF', count=RES * RES)], note='R1 placeholder (flat); R6 paints the eight liveries')
skin = os.path.join(OUT, 'lf40_skin_b.png')
T.save_png(np.ones((RES, RES, 3), np.float32) * np.array(rgb(ROWS[0][3]), np.float32), skin)
written.append(skin)
json.dump(table, open(os.path.join(OUT, 'lf40_liveries.json'), 'w'), indent=1)
man = os.path.join(OUT, 'lf40_atlas_manifest.json')
if os.path.exists(man):
    os.remove(man)
m = AG.write_manifest(man, 'LF40', AG.scene_parts(), bpy.data.filepath, sorted(written), written_by='blender/lf40/make_placeholder_textures_lf40.py',
                      note='R1 placeholder liveries; normal / metallic / AO / damage maps: the A6M2 r8o set (same atlas), read only')
print('[lf40tex] wrote', len(written), 'textures, manifest', m['atlas_hash'])
