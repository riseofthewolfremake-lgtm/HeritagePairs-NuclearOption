"""FI-44 R1 review sheet (study only): the Unity renders of the BUILT prefab and mount prefabs (FI44Build.ShotsR1, graphics-mode Unity run)
composed into one labelled sheet. Plain Python + Pillow.

  python blender/fi44/compose_fi44_r1.py [--in <dir>] [--out <png>]
defaults: C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r1\\unity -> C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r1\\art_r1.png
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
IN = argv[argv.index('--in') + 1] if '--in' in argv else r'C:\Users\User\nuclearoption-ref\study\fi44\r1\unity'
OUT = argv[argv.index('--out') + 1] if '--out' in argv else r'C:\Users\User\nuclearoption-ref\study\fi44\r1\art_r1.png'
CELLS = [('u_tail34', 'all-moving stab + root fairing (no elevator line)'), ('u_tail_side_up13', 'stab -13 deg (TE up) on its hinge'),
         ('u_tail_side_dn13', 'stab +13 deg (TE down)'), ('u_nose_empty', 'pack slot empty: port plugs (Hardpoint.Plug)'),
         ('u_nose_30mm', '30 mm pack: barrels in the ports'), ('u_nose_57mm', '57 mm pack: stock barrel, collar, plugs'),
         ('u_nose_57mm_side', '57 mm pack, side'), ('u_nose_sensor', 'nose sensor window (detector / camera / laser points)'),
         ('u_intake', 'fan face in the intake'), ('u_nozzle', 'petal nozzle (thrust point = its exit)'),
         ('u_rack34', 'IRM-S1 x12 rack: stock missiles, no launcher mesh'), ('u_front', 'front: both racks (one prefab, rolled hardpoints)'),
         ('u_pala_side34', 'PALA placeholder, re-baked on the FI-44 atlas'), ('u_pala_rear34', 'PALA placeholder, rear'),
         ('u_bdf_side34', 'BDF placeholder, re-baked'), ('u_bdf_rear34', 'BDF placeholder, rear')]
W, H, COLS = 600, 380, 4
rows = (len(CELLS) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * W, rows * (H + 26) + 40), (235, 236, 238))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('arial.ttf', 17); big = ImageFont.truetype('arialbd.ttf', 22)
except OSError:
    font = big = ImageFont.load_default()
d.text((10, 8), 'FI-44 R1 art in the build: Unity renders of the built FI44.prefab + mount prefabs (dev pack fi44_r1, ship-gated)', fill=(20, 20, 20), font=big)
for i, (n, label) in enumerate(CELLS):
    x, y = (i % COLS) * W, 40 + (i // COLS) * (H + 26)
    p = os.path.join(IN, n + '.png')
    if os.path.exists(p):
        sheet.paste(Image.open(p).convert('RGB').resize((W - 4, H)), (x + 2, y))
    else:
        d.rectangle([x + 2, y, x + W - 2, y + H], outline=(200, 0, 0)); d.text((x + 10, y + 10), 'MISSING ' + n, fill=(200, 0, 0), font=font)
    d.text((x + 6, y + H + 3), label, fill=(20, 20, 20), font=font)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT)
print('[fi44 r1 sheet]', OUT, sheet.size)
