"""LF-40 round R6: compose the livery review sheets from render_liveries_lf40.py output (PIL).

  python blender/lf40/compose_r6_lf40.py <render dir>

  r6_cmp_<key>.png      two rows, same eight cameras: the LF-40 in <key> / the stock aircraft in the stock livery it is judged against
  r6_all_q34.png        all eight liveries, three-quarter front and three-quarter below, BDF row then PALA row
  r6_cu_<key>.png       the seam / demarcation close-ups (PALA Matte Black, BDF Navy Hex, both desert schemes)
"""
import os, sys, glob
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_liv as LV

RD = os.path.abspath(sys.argv[1])
KEYS = sys.argv[sys.argv.index('--keys') + 1].split(',') if '--keys' in sys.argv else list(LV.ORDER)     # R6fix: one livery's sheets
CAMS = ['front', 'rear', 'left', 'right', 'top', 'q34', 'side_low', 'q34below']
CW, CH = 450, 300


def cell(p, cw=CW, ch=CH):
    if not os.path.exists(p):
        im = Image.new('RGB', (cw, ch), (90, 0, 0))
        ImageDraw.Draw(im).text((8, 8), 'missing ' + os.path.basename(p), fill=(255, 255, 255))
        return im
    return Image.open(p).convert('RGB').resize((cw, ch), Image.LANCZOS)


def sheet(rows, title, out, cw=CW, ch=CH):
    CW, CH = cw, ch
    W = CW * max(len(r[1]) for r in rows); H = 30 + len(rows) * (CH + 22)
    im = Image.new('RGB', (W, H), (235, 235, 235)); d = ImageDraw.Draw(im)
    d.text((8, 8), title, fill=(0, 0, 0))
    y = 30
    for label, paths in rows:
        d.text((8, y + 4), label, fill=(0, 0, 0))
        for i, p in enumerate(paths):
            im.paste(cell(p, CW, CH), (i * CW, y + 20))
        y += CH + 22
    im.save(out)
    return out


made = []
for k in KEYS:
    sc = LV.SCHEMES[k]; pf, tx, lab = LV.STOCK_REF[k]
    made.append(sheet([(f'LF-40  {sc["name"]}  (cameras: ' + ', '.join(CAMS) + ')', [os.path.join(RD, f'lf40_{k}_{c}.png') for c in CAMS]),
                       (f'stock {pf}  {lab}  ({tx}), same cameras / light', [os.path.join(RD, f'stock_{k}_{c}.png') for c in CAMS])],
                      f'R6 livery compare: {sc["name"]} vs stock', os.path.join(RD, f'r6_cmp_{k}.png')))
rows = []
for fac in ('BDF', 'PALA'):
    ks = [k for k in LV.ORDER if LV.SCHEMES[k]['faction'] == fac]
    rows.append((f'{fac}: ' + ' | '.join(LV.SCHEMES[k]['name'] for k in ks) + '  (three-quarter front)', [os.path.join(RD, f'lf40_{k}_q34.png') for k in ks]))
    rows.append((f'{fac}: three-quarter below', [os.path.join(RD, f'lf40_{k}_q34below.png') for k in ks]))
if KEYS == list(LV.ORDER):
    made.append(sheet(rows, 'LF-40 R6: the eight liveries', os.path.join(RD, 'r6_all_q34.png')))
for k in KEYS:
    cu = sorted(glob.glob(os.path.join(RD, f'lf40_{k}_cu_*.png')))
    if cu:
        rows = [(', '.join(os.path.basename(p)[len(f'lf40_{k}_cu_'):-4] for p in cu[i:i + 5]), cu[i:i + 5]) for i in range(0, len(cu), 5)]
        made.append(sheet(rows, f'R6 close-ups (seams / demarcation): {LV.SCHEMES[k]["name"]}', os.path.join(RD, f'r6_cu_{k}.png')))
# R6 attempt 3: the LF-40 and the stock aircraft at ONE scale (render_liveries_lf40.samescale: whole aircraft in a 30 m window, the left
# wing top at half semi-span in 2.5 m and 0.6 m windows)
for k in KEYS:
    sc = LV.SCHEMES[k]; pf, tx, lab = LV.STOCK_REF[k]
    rows = [(f'{nm}: LF-40 {sc["name"]} (left) | stock {pf} {lab} (right), same metres per pixel',
             [os.path.join(RD, f'lf40_{k}_ss_{v}.png'), os.path.join(RD, f'stock_{k}_ss_{v}.png')])
            for nm, v in (('top, 30 m window', 'top'), ('left, 30 m window', 'left'), ('left wing top, 2.5 m window', 'wing_250cm'),
                          ('left wing top, 0.6 m window (texel edges)', 'wing_60cm'))]
    if os.path.exists(os.path.join(RD, f'lf40_{k}_ss_wing_100cm.png')):          # R6fix: the 1 m window of the Navy Hex review
        rows.insert(3, (f'left wing top, 1 m window: LF-40 {sc["name"]} (left) | stock {pf} {lab} (right), same metres per pixel',
                        [os.path.join(RD, f'lf40_{k}_ss_wing_100cm.png'), os.path.join(RD, f'stock_{k}_ss_wing_100cm.png')]))
    made.append(sheet(rows, f'R6 same-scale compare: {sc["name"]} vs stock', os.path.join(RD, f'r6_ss_{k}.png'), 900, 600))
print('[compose r6]', len(made), 'sheets')
