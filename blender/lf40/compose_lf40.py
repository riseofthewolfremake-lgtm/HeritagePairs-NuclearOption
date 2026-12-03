"""LF-40 R1: side-by-side sheets of the render_lf40.py images (shipped A6M2 r8o left, LF-40 R1 right, same camera), plain python + PIL.

  python blender/lf40/compose_lf40.py <dir> [--label "<right-hand caption>"]   -> <dir>/cmp_<shot>.png (+ cmp_all.png contact sheet)
"""
import os, sys
from PIL import Image, ImageDraw

d = sys.argv[1]
LABEL = sys.argv[sys.argv.index('--label') + 1] if '--label' in sys.argv else 'LF-40 R1 skeleton (canopy / cockpit / livery = R1 placeholders; front prop row = R2 placeholder)'
shots = sorted({f[5:-4] for f in os.listdir(d) if f.startswith('lf40_') and f.endswith('.png')})
made = []
for s in shots:
    a, b = os.path.join(d, f'a6m2_{s}.png'), os.path.join(d, f'lf40_{s}.png')
    if not (os.path.exists(a) and os.path.exists(b)):
        continue
    A, Bm = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
    W, H = A.size
    out = Image.new('RGB', (2 * W + 10, H + 40), (30, 30, 30))
    out.paste(A, (0, 40)); out.paste(Bm, (W + 10, 40))
    dr = ImageDraw.Draw(out)
    dr.text((10, 12), f'A6M2 r8o (shipped 1.9.15) - {s}', fill=(235, 235, 235))
    dr.text((W + 20, 12), f'{LABEL} - {s}', fill=(235, 235, 235))
    p = os.path.join(d, f'cmp_{s}.png'); out.save(p); made.append(p)
if made:
    th = [Image.open(p).convert('RGB') for p in made]
    tw = 900; rows = [t.resize((tw, int(t.size[1] * tw / t.size[0]))) for t in th]
    sheet = Image.new('RGB', (tw * 2, sum(r.size[1] for r in rows[::2]) + 10), (20, 20, 20))
    y = 0
    for i in range(0, len(rows), 2):
        sheet.paste(rows[i], (0, y))
        if i + 1 < len(rows):
            sheet.paste(rows[i + 1], (tw, y))
        y += rows[i].size[1]
    sheet.save(os.path.join(d, 'cmp_all.png'))
print('[compose]', len(made), 'sheets in', d)
