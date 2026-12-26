"""FI-44 R5 review sheet: the render_fi44_r5.py views of the Me 262 r8h (left) and the FI-44 R5 (right), one row per view.

  python blender/fi44/compose_fi44_r5.py --renders <dir with me262\\ and fi44\\> --out <sheet.png>
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
a = sys.argv
REN = a[a.index('--renders') + 1]
OUT = a[a.index('--out') + 1]
VIEWS = [('explode', 'break-up: every part moved out from the CoM'), ('nacelle', 'left nacelle, cowl + inner shell hidden: engine core'),
         ('nose', 'nose bay, fus_nose skin hidden'), ('belly', 'fus_rear skin hidden: fuel cell, battery, hook recess / beam'),
         ('tail', 'fus_tail skin + fin shell hidden: frames, stab pivot'), ('nose_end', 'fus_nose alone: open aft break end'),
         ('root_end', 'fus_rear alone: open front break end')]
W, H = 900, 600
try:
    font = ImageFont.truetype('arial.ttf', 22); small = ImageFont.truetype('arial.ttf', 17)
except OSError:
    font = small = ImageFont.load_default()
sheet = Image.new('RGB', (2 * W + 30, 60 + len(VIEWS) * (H + 40)), (235, 235, 235))
d = ImageDraw.Draw(sheet)
d.text((10, 10), 'Me 262 r8h (R5 internals, locked)', fill=(0, 0, 0), font=font)
d.text((W + 20, 10), 'FI-44 R5 (turbofan cores, gun-pack bay, sensor head, hook beam, battery, stab spigot)', fill=(0, 0, 0), font=font)
for i, (k, cap) in enumerate(VIEWS):
    y = 50 + i * (H + 40)
    d.text((10, y), f'{i + 1}. {k}: {cap}', fill=(30, 30, 30), font=small)
    for j, ac in enumerate(('me262', 'fi44')):
        p = os.path.join(REN, ac, k + '.png')
        if os.path.exists(p):
            im = Image.open(p).convert('RGB').resize((W, H))
            sheet.paste(im, (10 + j * (W + 10), y + 26))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT)
print('[sheet]', OUT, sheet.size)
