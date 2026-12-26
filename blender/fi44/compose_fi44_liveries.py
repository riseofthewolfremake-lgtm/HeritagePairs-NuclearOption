"""FI-44 round R6 livery sheets (plain Python + PIL; study only). For every key: the FI-44 six-camera row over the stock aircraft whose palette
the row copies (same cameras, light and view transform: render_fi44_liveries.py / render_liveries_lf40.py --stock), and a close-up sheet.

  python blender/fi44/compose_fi44_liveries.py --renders <dir> --out <dir> [--keys k,k] [--cell 300]
Writes sheet_<key>.png (FI-44 vs stock) and cu_<key>.png (check close-ups), and sheet_all.png (every key: left + q34 + top, FI-44 only).
With all eight rows (BDF step 2026-12-18) also, in the folder above --out: liveries_r6.png (the eight liveries, one camera, labelled, 4 PALA
then 4 BDF) and stock_compare_r6.png (each row: FI-44 left + q34 next to the stock aircraft it copies, same cameras).
"""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fi44_liv as LV

a = sys.argv
R = a[a.index('--renders') + 1]
OUT = a[a.index('--out') + 1]
KEYS = a[a.index('--keys') + 1].split(',') if '--keys' in a else LV.BUILT
CW = int(a[a.index('--cell') + 1]) if '--cell' in a else 300
CH = CW * 2 // 3
CAMS = ['left', 'right', 'top', 'q34', 'q34below', 'front', 'rear', 'side_low']
CUS = ['wing_l_top', 'wing_r_top', 'wing_l_under', 'fin_l', 'fin_r', 'rescue_l', 'rescue_r', 'fus_emblem_l', 'intake_l', 'nozzle_l',
       'rack_l', 'root_top', 'tail_34', 'nose_below', 'belly', 'spine']
LW = 150
os.makedirs(OUT, exist_ok=True)


def cell(img, dr, path, x, y, w, h):
    if os.path.exists(path):
        img.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y))
    else:
        dr.text((x + 6, y + 6), 'missing ' + os.path.basename(path), fill=(255, 80, 80))


for key in KEYS:
    sc = LV.SCHEMES[key]
    img = Image.new('RGB', (LW + CW * len(CAMS), 22 + CH * 2), (36, 36, 36))
    dr = ImageDraw.Draw(img)
    for j, c in enumerate(CAMS):
        dr.text((LW + j * CW + 6, 5), c, fill=(230, 230, 230))
    prefab, tex, label = LV.STOCK_REF[key]
    for i, (pre, lab) in enumerate(((f'fi44_{key}', f'FI-44\n{sc["name"]}'), (f'stock_{key}', f'STOCK {prefab}\n{label}'))):
        y = 22 + i * CH
        dr.multiline_text((6, y + 8), lab, fill=(230, 230, 230))
        for j, c in enumerate(CAMS):
            cell(img, dr, os.path.join(R, f'{pre}_{c}.png'), LW + j * CW, y, CW, CH)
    img.save(os.path.join(OUT, f'sheet_{key}.png'))
    n = 4
    cu = Image.new('RGB', (CW * n, (CH + 16) * ((len(CUS) + n - 1) // n)), (36, 36, 36))
    dc = ImageDraw.Draw(cu)
    for i, z in enumerate(CUS):
        x, y = (i % n) * CW, (i // n) * (CH + 16)
        dc.text((x + 4, y + 2), z, fill=(230, 230, 230))
        cell(cu, dc, os.path.join(R, f'fi44_{key}_cu_{z}.png'), x, y + 16, CW, CH)
    cu.save(os.path.join(OUT, f'cu_{key}.png'))
    print('[sheet]', key)
cols = ['left', 'q34', 'top', 'q34below']
img = Image.new('RGB', (LW + CW * len(cols), 22 + CH * len(KEYS)), (36, 36, 36))
dr = ImageDraw.Draw(img)
for j, c in enumerate(cols):
    dr.text((LW + j * CW + 6, 5), c, fill=(230, 230, 230))
for i, key in enumerate(KEYS):
    y = 22 + i * CH
    dr.multiline_text((6, y + 8), f'{i}  {LV.SCHEMES[key]["faction"]}\n{LV.SCHEMES[key]["name"]}', fill=(230, 230, 230))
    for j, c in enumerate(cols):
        cell(img, dr, os.path.join(R, f'fi44_{key}_{c}.png'), LW + j * CW, y, CW, CH)
img.save(os.path.join(OUT, 'sheet_all.png'))
print('[sheet] all', OUT)

if set(LV.ORDER) <= set(KEYS):
    up = os.path.dirname(os.path.abspath(OUT))
    W, H = 600, 400
    img = Image.new('RGB', (W * 4, 30 + (H + 26) * 2), (36, 36, 36))
    dr = ImageDraw.Draw(img)
    dr.text((8, 8), 'FI-44 Schwalbe: the eight liveries (q34 camera; menu order, PALA Desert Splinter = the default)', fill=(240, 240, 240))
    for i, key in enumerate(LV.ORDER):
        x, y = (i % 4) * W, 30 + (i // 4) * (H + 26)
        dr.text((x + 6, y + 6), f'{i}  {LV.SCHEMES[key]["name"]}' + ('  (default)' if key == LV.SKIN_DEFAULT else ''), fill=(240, 240, 240))
        cell(img, dr, os.path.join(R, f'fi44_{key}_q34.png'), x, y + 24, W, H)
    img.save(os.path.join(up, 'liveries_r6.png'))
    cams = ['left', 'q34', 'top']
    cw, ch = 330, 220
    img = Image.new('RGB', (LW + cw * len(cams) * 2 + 12, 24 + ch * len(LV.ORDER)), (36, 36, 36))
    dr = ImageDraw.Draw(img)
    for j, c in enumerate(cams):
        dr.text((LW + j * cw + 6, 6), 'FI-44 ' + c, fill=(230, 230, 230))
        dr.text((LW + (len(cams) + j) * cw + 18, 6), 'stock ' + c, fill=(230, 230, 230))
    for i, key in enumerate(LV.ORDER):
        y = 24 + i * ch
        prefab, _, label = LV.STOCK_REF[key]
        dr.multiline_text((6, y + 8), f'{i} {LV.SCHEMES[key]["name"]}\nvs stock {prefab}\n{label}', fill=(230, 230, 230))
        for j, c in enumerate(cams):
            cell(img, dr, os.path.join(R, f'fi44_{key}_{c}.png'), LW + j * cw, y, cw, ch)
            cell(img, dr, os.path.join(R, f'stock_{key}_{c}.png'), LW + (len(cams) + j) * cw + 12, y, cw, ch)
    img.save(os.path.join(up, 'stock_compare_r6.png'))
    print('[sheet] liveries_r6.png + stock_compare_r6.png', up)
