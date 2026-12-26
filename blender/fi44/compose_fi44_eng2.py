"""FI-44 ENG2 sheets: rows = render prefixes (before, after, stock_...), columns = views, from render_fi44_eng2.py output (study folder only).
  python blender/fi44/compose_fi44_eng2.py <renders dir> <out.png> <prefix,prefix> <view,view> [width of one cell]"""
import sys, os
from PIL import Image, ImageDraw
d, out, pre, views = sys.argv[1:5]
w = int(sys.argv[5]) if len(sys.argv) > 5 else 640
pre, views = pre.split(','), views.split(',')
h = w * 800 // 1100
sh = Image.new('RGB', (w * len(views), (h + 18) * len(pre)), 'white'); dr = ImageDraw.Draw(sh)
for i, p in enumerate(pre):
    for j, v in enumerate(views):
        f = os.path.join(d, f'{p}_{v}.png')
        if os.path.exists(f):
            sh.paste(Image.open(f).convert('RGB').resize((w, h), Image.LANCZOS), (j * w, i * (h + 18) + 18))
        dr.text((j * w + 4, i * (h + 18) + 3), f'{p}  {v}', fill='black')
sh.save(out); print('[sheet]', out)
