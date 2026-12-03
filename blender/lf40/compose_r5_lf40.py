"""LF-40 R5 sheets (plain python + PIL): one sheet per breakaway part, rows = into the break end / 3-4, columns = LF-40 R5 | A6M2 r8o
(shipped) | the stock part (render_r5_lf40.py), plus one sheet of the LF-40 internals shots.

  python blender/lf40/compose_r5_lf40.py <renders dir>   -> <renders>/r5_<part>.png, <renders>/r5_internals.png
"""
import os, sys
from PIL import Image, ImageDraw

rd = sys.argv[1]
W = 600
STOCK_NAME = {'elevator': 'stock CI-22 elevator (the FS-12 has none)', 'prop_fwd': 'stock CI-22 hub + blades - SAME image as prop_aft (one stock prop row)',
              'prop': 'stock CI-22 hub + blades (no stock jet has a prop)', 'stab': 'stock FS-12 canard (no tailplane)',
              'wing_fold': 'stock FS-12 wingtip - SAME part as the wing_tip pane (no stock folding wing)'}


def stock_label(p):
    for k, v in STOCK_NAME.items():
        if p.startswith(k):
            return v
    return 'stock FS-12 Revoker part'


def sheet(cells, cols, title, out):
    ims = [(t, Image.open(p).convert('RGB')) for t, p in cells if p and os.path.exists(p)]
    if not ims:
        return False
    H = int(ims[0][1].size[1] * W / ims[0][1].size[0])
    rows = (len(cells) + cols - 1) // cols
    img = Image.new('RGB', (cols * W + (cols - 1) * 6, 34 + rows * (H + 26)), (25, 25, 25))
    dr = ImageDraw.Draw(img)
    dr.text((8, 10), title, fill=(255, 255, 255))
    for k, (t, p) in enumerate(cells):
        x, y = (k % cols) * (W + 6), 34 + (k // cols) * (H + 26)
        dr.text((x + 6, y + 6), t, fill=(230, 230, 230))
        if p and os.path.exists(p):
            img.paste(Image.open(p).convert('RGB').resize((W, H)), (x, y + 26))
        else:
            dr.text((x + 20, y + 60), '(no such part)', fill=(160, 160, 160))
    img.save(out)
    return True


parts = sorted({f[5:-10] for f in os.listdir(rd) if f.startswith('lf40_') and f.endswith('_break.png')})
made = 0
for p in parts:
    cells = []
    for v, vn in (('break', 'into the break end'), ('q34', '3/4')):
        a6 = 'prop' if p == 'prop_aft' else p
        cells += [(f'LF-40 R5 {p} detached - {vn}', os.path.join(rd, f'lf40_{p}_{v}.png')),
                  (f'A6M2 r8o (shipped) {a6} - {vn}', os.path.join(rd, f'a6m2_{p}_{v}.png') if p != 'prop_fwd' else None),
                  (f'{stock_label(p)} - {vn}', os.path.join(rd, f'stock_{p if not p.endswith("_R") else p[:-2] + "_L"}_{v}.png'))]
    made += sheet(cells, 3, f'{p}: detached part, backface culling ON (as Unity); placeholder livery (R6)', os.path.join(rd, f'r5_{p}.png'))
xs = sorted(f for f in os.listdir(rd) if f.startswith('lf40_x_'))
sheet([(f[7:-4], os.path.join(rd, f)) for f in xs], 3, 'LF-40 R5 internals in place (parts alone, as detached) and the skinless cut-away', os.path.join(rd, 'r5_internals.png'))
print('[compose r5]', made, 'part sheets + r5_internals.png in', rd)
