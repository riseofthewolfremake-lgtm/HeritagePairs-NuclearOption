"""LF-40 R4 sheets (plain python + PIL): the A6M2 | LF-40 pairs of render_r4_lf40.py (compose_lf40.py layout) and, for every cockpit POV,
one reference sheet A6M2 r8o | LF-40 R4 | FS-12 | KR-67 | CI-22 from the same POV (stock cockpits rendered by render_stock_ck_lf40.py from
the user's export at run time; the pictures stay in the study folder).

  python blender/lf40/compose_r4_lf40.py <renders dir> <stock dir>   -> <renders>/cmp_<shot>.png, <renders>/ck_ref_<pov>.png
"""
import os, sys, subprocess
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
rd, sd = sys.argv[1], sys.argv[2]
subprocess.run([sys.executable, os.path.join(HERE, 'compose_lf40.py'), rd, '--label', 'LF-40 R4 cockpit + canopy (attempt 2; livery = placeholder, R6)'], check=True)
made = 0
for pov in ('pov_wide_fwd', 'pov_fwd', 'pov_down', 'pov_left', 'pov_right', 'pov_side_L_up30', 'pov_side_R_up30'):
    cells = [('A6M2 r8o (shipped)', os.path.join(rd, f'a6m2_{pov}.png')), ('LF-40 R4', os.path.join(rd, f'lf40_{pov}.png')),
             ('stock FS-12 Revoker', os.path.join(sd, f'fs12_{pov}.png')), ('stock KR-67 Ifrit', os.path.join(sd, f'kr67_{pov}.png')),
             ('stock CI-22 Cricket', os.path.join(sd, f'ci22_{pov}.png'))]
    cells = [(t, p) for t, p in cells if os.path.exists(p)]
    if len(cells) < 3:
        continue
    W = 700
    ims = [Image.open(p).convert('RGB') for _, p in cells]
    H = int(ims[0].size[1] * W / ims[0].size[0])
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    out = Image.new('RGB', (cols * W + (cols - 1) * 8, rows * (H + 30)), (25, 25, 25))
    dr = ImageDraw.Draw(out)
    for k, ((t, _), im) in enumerate(zip(cells, ims)):
        x, y = (k % cols) * (W + 8), (k // cols) * (H + 30)
        out.paste(im.resize((W, H)), (x, y + 30))
        dr.text((x + 8, y + 9), f'{t} - {pov} (from its own eye)', fill=(235, 235, 235))
    out.save(os.path.join(rd, f'ck_ref_{pov}.png'))
    made += 1
print('[compose r4]', made, 'cockpit reference sheets in', rd)
