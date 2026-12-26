"""FI-44 R4 belly / hook close-up sheet of all eight liveries (plain Python + PIL; study only).

  python blender/fi44/compose_fi44_hook_liveries.py --renders <dir> --out <sheet.png> [--cell 300]
Rows = fi44_liv.BUILT (4 PALA then 4 BDF), columns = the render_fi44_hook_liveries.py shots; a last row shows the current hook finish next
to the LF-40 finish (fi44_liv.HOOK_FINISH) on the first row when those renders exist.
"""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fi44_liv as LV

a = sys.argv
R = a[a.index('--renders') + 1]
OUT = a[a.index('--out') + 1]
CW = int(a[a.index('--cell') + 1]) if '--cell' in a else 300
CH = CW * 2 // 3
SHOTS = [('belly34_stowed', 'belly 3/4, hook stowed'), ('belly_below', 'from below (recess + aft dielectric)'),
         ('belly34_down', 'belly 3/4, hook down'), ('bay_look_aft_down', 'into the bay, hook down')]
LW = 170
keys = list(LV.BUILT)
k0 = keys[0]
extra = [(f'hook_{k0}_head_current', 'arm + head (model)'), (f'hook_{k0}_head_finishLF40', 'LF-40 finish (reference)'),
         (f'hook_{k0}_belly34_down', 'hook down (model)'), (f'hook_{k0}_belly34_down_finishLF40', 'hook down, LF-40 finish')]
has_extra = os.path.exists(os.path.join(R, extra[1][0] + '.png'))
rows = len(keys) + (1 if has_extra else 0)
img = Image.new('RGB', (LW + CW * len(SHOTS), 40 + (CH + 4) * rows), (36, 36, 36))
dr = ImageDraw.Draw(img)
dr.text((6, 4), 'FI-44 R4 hook + belly, all eight liveries (offline Blender renders, Unity plain colours; arm and recess carry no livery)',
        fill=(240, 240, 240))
for j, (s, lab) in enumerate(SHOTS):
    dr.text((LW + j * CW + 6, 22), lab, fill=(220, 220, 220))


def cell(path, x, y):
    if os.path.exists(path):
        img.paste(Image.open(path).convert('RGB').resize((CW, CH), Image.LANCZOS), (x, y))
    else:
        dr.text((x + 6, y + 6), 'missing ' + os.path.basename(path), fill=(255, 80, 80))


for i, k in enumerate(keys):
    y = 40 + i * (CH + 4)
    sc = LV.SCHEMES[k]
    dr.multiline_text((6, y + 8), f'{i + 1}. {sc["name"]}\n{sc.get("faction", "")}', fill=(230, 230, 230))
    for j, (s, _) in enumerate(SHOTS):
        cell(os.path.join(R, f'hook_{k}_{s}.png'), LW + j * CW, y)
if has_extra:
    y = 40 + len(keys) * (CH + 4)
    dr.multiline_text((6, y + 8), 'hook finish\nnow vs LF-40\n(render only)', fill=(255, 220, 140))
    for j, (s, lab) in enumerate(extra):
        cell(os.path.join(R, s + '.png'), LW + j * CW, y)
        dr.text((LW + j * CW + 6, y + CH - 16), lab, fill=(255, 255, 255))
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
img.save(OUT)
print('[sheet] hook liveries', OUT, rows, 'rows')
