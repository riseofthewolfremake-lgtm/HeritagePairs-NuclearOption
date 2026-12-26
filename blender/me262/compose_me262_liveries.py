"""Me 262 R6 livery contact sheet (plain Python + PIL): the 8 menu rows of <tex>/../me262_schemes order (BDF 0-3, PALA 4-7), each with the
side / top / 3-4 / underside renders of render_me262_liveries.py and the stock colour card rendered in the same light (JG 7: RLM chips).

  python blender/me262/compose_me262_liveries.py --renders <dir> --sheet <png> [--cell 360]
"""
import os, sys, json
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv
R = a[a.index('--renders') + 1]
SHEET = a[a.index('--sheet') + 1]
CW = int(a[a.index('--cell') + 1]) if '--cell' in a else 360
CH = CW * 750 // 1200
D = json.load(open(os.path.join(HERE, 'textures', 'liveries', 'me262_schemes.json'), encoding='utf-8'))
COLS = ['side', 'top', 'q34', 'under', 'stock']
LW = 190
img = Image.new('RGB', (LW + CW * len(COLS), 24 + CH * len(D['menu'])), (40, 40, 40))
dr = ImageDraw.Draw(img)
for j, c in enumerate(COLS):
    dr.text((LW + j * CW + 6, 6), c if c != 'stock' else 'stock source, same light', fill=(230, 230, 230))
for i, (fac, key) in enumerate(D['menu']):
    y = 24 + i * CH
    sc = D['schemes'][key]
    dr.text((6, y + 8), f'{i}  {fac}', fill=(230, 230, 230))
    dr.text((6, y + 26), sc['name'], fill=(230, 230, 230))
    dr.text((6, y + 44), key, fill=(170, 170, 170))
    for j, c in enumerate(COLS):
        p = os.path.join(R, f'stockcard_{key}.png' if c == 'stock' else f'{key}_{c}.png')
        if os.path.exists(p):
            img.paste(Image.open(p).convert('RGB').resize((CW, CH), Image.LANCZOS), (LW + j * CW, y))
        else:
            dr.text((LW + j * CW + 6, y + 6), 'missing', fill=(255, 80, 80))
img.save(SHEET)
print('[sheet]', SHEET, img.size)
