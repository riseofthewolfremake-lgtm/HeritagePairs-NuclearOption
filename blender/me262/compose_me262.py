"""Me 262 review sheets: our render next to the reference render of the same file name (same camera rule), plus one overview sheet.
  python blender/me262/compose_me262.py --ours <dir> --ref <reference renders dir> --out <dir> --sheet <png> [--label "R1 skeleton"]
The reference directory is passed on the command line only (no reference path in this file); the sheets are review material that shows
the reference, so they are written outside the repo and never committed.
"""
import os, sys
from PIL import Image, ImageDraw
a = sys.argv
ours, ref, out, sheet = (a[a.index(k) + 1] for k in ('--ours', '--ref', '--out', '--sheet'))
label = a[a.index('--label') + 1] if '--label' in a else 'R1 skeleton'
os.makedirs(out, exist_ok=True)
pairs = []
for f in sorted(os.listdir(ours)):
    if not f.endswith('.png'):
        continue
    A = Image.open(os.path.join(ours, f)).convert('RGB')
    rp = os.path.join(ref, f)
    B = Image.open(rp).convert('RGB').resize(A.size) if os.path.exists(rp) else None
    s = Image.new('RGB', (A.width * 2 + 10, A.height), (0, 0, 0))
    s.paste(A, (0, 0))
    if B is not None:
        s.paste(B, (A.width + 10, 0))
    d = ImageDraw.Draw(s)
    d.rectangle((0, 0, 560, 26), fill=(30, 30, 30)); d.text((8, 7), f'OURS {label}: {f[:-4]}', fill=(255, 255, 0))
    d.rectangle((A.width + 10, 0, A.width + 470, 26), fill=(30, 30, 30))
    d.text((A.width + 18, 7), 'REFERENCE (visual only, never shipped)' if B is not None else 'no reference render at this angle', fill=(255, 255, 0))
    s.save(os.path.join(out, 'sbs_' + f))
    pairs.append(s)
W = 1300
rows = [p.resize((W, int(p.height * W / p.width))) for p in pairs]
H = sum(r.height for r in rows) + 40
S = Image.new('RGB', (W, H), (40, 40, 40))
d = ImageDraw.Draw(S)
d.text((10, 12), f'Me 262 A-1a {label}: ours (left, placeholder grey) vs reference (right, visual only). Same camera rule per pair.', fill=(255, 255, 255))
y = 40
for r in rows:
    S.paste(r, (0, y)); y += r.height
S.save(sheet)
print('pairs', len(pairs), 'sheet', sheet, S.size)
