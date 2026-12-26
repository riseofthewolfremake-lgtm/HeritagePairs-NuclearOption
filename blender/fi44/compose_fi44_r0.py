"""FI-44 R0 art comparison sheet: Me 262 r8h (left) vs FI-44 R0 (right) per view, plus the seat sections (study only).

  python blender/fi44/compose_fi44_r0.py <renders dir> <sheet png> [<seat.json>]
"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont

RD, OUT = sys.argv[1], sys.argv[2]
SEAT = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
ROWS = [('intake34', 'Intake 3/4: rolled lip + starter bullet -> thin lip, fan face (spinner + 18 wide-chord blades; vane ring cut)'),
        ('intake_front', 'Intake head-on (same scale)'),
        ('nozzle34', 'Nozzle: Zwiebel exhaust cone -> fixed 14-petal convergent nozzle, sawtooth edge, recessed plug'),
        ('nose34', 'Nose 3/4: sensor / laser window on the tip below the gun line; 4 x 30 mm barrels in the ports'),
        ('nose_front', 'Nose head-on (same scale)'),
        ('gun57', 'FI-44: 57 mm pack (stock 57 mm barrel on the centreline above the nose well, skin collar, 4 ports plugged)'),
        ('tail34', 'Tail 3/4: fixed stab + elevator -> all-moving stab per side, root boss'),
        ('tail_side', 'Tail side, FI-44 stab at +13 deg (gap 8.0 mm over the sweep)'),
        ('tail_side_m13', 'Tail side, FI-44 stab at -13 deg'),
        ('rack34', 'Wing station: R4M rack (built in Unity, not in the Me 262 blend) -> 12-rail IRM-S1 rack, stock IRM-S1 shown'),
        ('rack_front', 'Rack head-on: two tiers of six, 150 mm pitch (min missile gap from the check)'),
        ('seat_0', 'Stock ejection seat (orange) + figure at the eye, same hood on both (FI-44 keeps the r8h hood). Red = glazing section at x -0.139'),
        ('seat_60', 'Same with the seat lowered 60 mm (D3 maximum): headbox still through the fixed rear glazing')]
w, h = Image.open(os.path.join(RD, 'me262_intake34.png')).size
pad, th = 8, 26
try:
    font = ImageFont.truetype('arial.ttf', 17); small = ImageFont.truetype('arial.ttf', 14)
except OSError:
    font = small = ImageFont.load_default()
cols = 2
sheet = Image.new('RGB', (cols * w * 2 + (cols * 2 + 1) * pad, 60 + ((len(ROWS) + 1) // cols) * (h + th + pad)), (245, 245, 245))
d = ImageDraw.Draw(sheet)
d.text((pad, 10), 'FI-44 Schwalbe R0 art start: Me 262 r8h (left of each pair) vs FI-44 R0 (right). Built and offline-checked only; not in game.', fill=(0, 0, 0), font=font)
if SEAT:
    r60 = [r for r in SEAT['rows'] if r['drop_mm'] == 60][0]; r0 = SEAT['rows'][0]
    d.text((pad, 34), f"Seat (D3): headbox clearance {r0['headbox_clear_mm']:+.0f} mm at 0 drop, {r60['headbox_clear_mm']:+.0f} mm at 60 mm drop (need +15); "
                      f"smallest drop that clears: none up to 100 mm. Head itself +{r0['head_clear_mm']:.0f} mm.", fill=(150, 0, 0), font=small)
for i, (view, title) in enumerate(ROWS):
    r, c = divmod(i, cols)
    x0 = pad + c * (2 * w + 2 * pad)
    y0 = 60 + r * (h + th + pad)
    d.text((x0, y0 + 4), title, fill=(0, 0, 0), font=small)
    for k, tag in enumerate(('me262', 'fi44')):
        p = os.path.join(RD, f'{tag}_{view}.png')
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert('RGB'), (x0 + k * (w + pad // 2), y0 + th))
        d.text((x0 + k * (w + pad // 2) + 6, y0 + th + 4), 'Me 262 r8h' if tag == 'me262' else 'FI-44 R0', fill=(20, 20, 120), font=small)
sheet.save(OUT)
print('[fi44 compose]', OUT, sheet.size)
