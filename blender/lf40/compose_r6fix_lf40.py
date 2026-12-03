"""LF-40 round R6fix: the before (f79ada6) / after Navy Hex sheet of the reviewer's cameras (render_r6fix_lf40.py output), plus a flat
same-scale swatch sheet: our pattern on a flat wing patch beside crops of the stock FS-20 Navy Hex dump at its own scale (14.9 mm per texel).

  python blender/lf40/compose_r6fix_lf40.py <render dir>
"""
import os, sys, glob
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lf40_liv as LV
import lf40_paint as LP

RD = os.path.abspath(sys.argv[1])
STOCK = os.path.join(r'C:\Users\User\nuclearoption-ref\study\a6m2\cockpit_liveries_work\stock_liveries', LV.STOCK_REF['bdf_navyhex'][1])
CW, CH = 500, 350
after = sorted(glob.glob(os.path.join(RD, 'rv_after_*.png')))
W = 2 * CW; H = 30 + len(after) * (CH + 22)
im = Image.new('RGB', (W, H), (235, 235, 235)); d = ImageDraw.Draw(im)
d.text((8, 8), 'R6fix BDF Navy Hex: the visual reviewer\'s cameras, f79ada6 texture (left) | R6fix texture (right), same scene and light', fill=(0, 0, 0))
y = 30
for p in after:
    nm = os.path.basename(p)[len('rv_after_'):-4]
    d.text((8, y + 4), nm, fill=(0, 0, 0))
    b = os.path.join(RD, f'rv_before_{nm}.png')
    for i, q in enumerate((b, p)):
        if os.path.exists(q):
            im.paste(Image.open(q).convert('RGB').resize((CW, CH), Image.LANCZOS), (i * CW, y + 20))
    y += CH + 22
im.save(os.path.join(RD, 'r6fix_review_cams.png'))
# flat swatches at one scale: 1.5 m squares; ours (antialiased as baked) and the attempt-3 row, the stock dump crops at 14.9 mm per texel
S = 1.5
px = 0.0025
n = int(S / px)
sd = np.asarray(Image.open(STOCK).convert('RGB'))
crops = [(736, 704), (480, 560), (16, 912)]                     # camo regions of the dump (x0, y0 from the top), 100 texels = 1.49 m
tiles = []
for x0, y0 in crops:
    c = Image.fromarray(sd[y0:y0 + 100, x0:x0 + 100]).resize((n, n), Image.BILINEAR)
    tiles.append(('stock FS-20 dump crop (%d, %d)' % (x0, y0), c))
for lab, row in (('LF-40 R6fix', None), ('LF-40 f79ada6 (attempt 3)', LV.ATTEMPT3['bdf_navyhex'])):
    for cx in (3.0, -2.2):
        if row is None:
            col = LP.plane_rgb('bdf_navyhex', S, px, 0.0041, centre=(cx, -0.3))
        else:
            with LP.with_scheme('bdf_navyhex', row):
                col = LP.plane_rgb('bdf_navyhex', S, px, 0.0041, centre=(cx, -0.3))
        tiles.append((f'{lab} flat wing patch x {cx}', Image.fromarray((np.clip(col[::-1], 0, 1) * 255).astype(np.uint8))))
cols = 3
rows = (len(tiles) + cols - 1) // cols
sw = Image.new('RGB', (cols * n, 30 + rows * (n + 22)), (235, 235, 235)); d = ImageDraw.Draw(sw)
d.text((8, 8), 'R6fix same-scale swatches, 1.5 m squares (2.5 mm per pixel): stock FS-20 Navy Hex dump crops vs the LF-40 pattern (flat, no light)', fill=(0, 0, 0))
for i, (lab, t) in enumerate(tiles):
    x, y = (i % cols) * n, 30 + (i // cols) * (n + 22)
    d.text((x + 6, y + 4), lab, fill=(0, 0, 0))
    sw.paste(t, (x, y + 20))
sw.save(os.path.join(RD, 'r6fix_swatches.png'))
print('[compose r6fix] r6fix_review_cams.png', len(after), 'cameras; r6fix_swatches.png', len(tiles), 'tiles')
