"""LF-40 round 0 (attempt 3 + fix-up): labelled side-by-sides of the R0 renders (plain python + PIL; run by run_lf40_r0.py after the renders).

  python blender/lf40/compose_r0_lf40.py <r0 dir>

Left: the shipped A6M2 r8o. Right: the LF-40 R0 canopy proxy (same camera). Every sheet carries a caption saying what the proxy is
and is not; store sheets are captioned as measurement proxies without pylons. Writes <r0 dir>/renders/cmp_*.png and sheet_*.png, plus
zoomed crops (zoom_*.png) of the changed junctions (hood aft edge, the kept split bow, the open hood's aft end).
R0 fix-up 2: the sheets draw what the game draws (outside views: exterior canopy layer only; cockpit POVs: the cockpit-view layer only;
sheets marked BOTH layers draw both, as attempts 2-3 did), the f2_* sheets (rail joins seen from the cockpit, the open hood from behind,
the tail hook, the bow pair close in orthographic views) and the bow pair beside the stock CI-22 / KR-67 two-piece canopies.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

R0 = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else r'C:\Users\User\nuclearoption-ref\study\lf40\r0_t6'
RD = os.path.join(R0, 'renders')
S = json.load(open(os.path.join(R0, 'seat.json')))
RJ = json.load(open(os.path.join(R0, 'render.json')))
P = S['pick']
SL = P['open_slide_m']
PROXY = (f"LF-40 R0 proxy: lift {P['rise_m']:.3f} m at y -1.12 ({P['profile'].split(' ')[0]} level top, windscreen top "
         f"+{P['windscreen_top_raise_mm']:.0f} mm), hood to y {RJ['hood_aft_edge_y']:.3f}, no mast / wire, stock seat + figure")
NOTE = ('measurement proxy, not the R4 build: A6M2 frames reused (one hood aft bow + one rear front bow at the new edge), '
        'the A6M2 cockpit interior is still shown; R4 rebuilds the windscreen with flat panes'
        + ('. Layers as the game draws them (outside: exterior canopy; cockpit POV: cockpit-view canopy)' if RJ.get('variant') in ('fixup2', 'fixup3') else ''))
STORE_NOTE = ('MEASUREMENT PROXIES - stock store meshes at the R0 hang points, NO PYLONS (pylons are R3); '
              'flaps 60 deg, gear down; not the loadout as it will look')


def font(sz):
    for f in ('arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def caption(img, lines, h=70):
    W = Image.new('RGB', (img.width, img.height + h), (255, 255, 255))
    W.paste(img, (0, h))
    d = ImageDraw.Draw(W)
    f = font(20)
    for i, t in enumerate(lines):
        d.text((10, 6 + 24 * i), t, fill=(0, 0, 0), font=f)
    return W


def pair(a, b, out, title, right_title=None, crop=None, half=True):
    pa, pb = os.path.join(RD, a + '.png'), os.path.join(RD, b + '.png')
    if not (os.path.exists(pa) and os.path.exists(pb)):
        return None
    A, B = Image.open(pa).convert('RGB'), Image.open(pb).convert('RGB')
    if crop:
        A, B = A.crop(crop), B.crop(crop)
        A = A.resize((A.width * 2, A.height * 2), Image.LANCZOS); B = B.resize((B.width * 2, B.height * 2), Image.LANCZOS)
    A = caption(A, ['A6M2 r8o (shipped) - ' + title], 34)
    B = caption(B, [right_title or PROXY], 34)
    W = Image.new('RGB', (A.width * 2 + 10, A.height), (255, 255, 255))
    W.paste(A, (0, 0)); W.paste(B, (A.width + 10, 0))
    W = caption(W, [NOTE], 34)
    if half:
        W = W.resize((W.width // 2, W.height // 2), Image.LANCZOS)
    W.save(os.path.join(RD, out + '.png'))
    return out


made = []
CLOSED = [('side', 'side, hood closed'), ('side_close', 'side close-up'), ('side_ortho_close', 'side, canopy (ortho)'), ('front', 'front'),
          ('front_high_close', 'front high close-up (windscreen arch vs hood arch)'), ('34front', '3/4 front'),
          ('34rear_low', '3/4 rear low'), ('rear_high', 'rear high'), ('junction_close', 'windscreen / hood junction'),
          ('ws_close_r', 'windscreen right close-up'), ('seam_close', 'the kept split bow at y -1.01 (hood / extension seam)'),
          ('hoopaft_side', 'hood aft edge, side'), ('hoopaft_close', 'hood aft edge close-up, 3/4 rear high'),
          ('hoopaft_34rear_high', 'hood aft edge, 3/4 rear high'), ('top', 'top'), ('top_close', 'top close-up')]
for nm, title in CLOSED:
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', title))
OPEN = [('side_open', 'side'), ('34front_open', '3/4 front'), ('rear_high_open', 'rear high'), ('hoopaft_34rear_high_open', 'hood aft end, 3/4 rear high'),
        ('open_junction', 'windscreen / open hood')]
for nm, title in OPEN:
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', f'{title}, hood open 0.50 m',
                     right_title=f'LF-40 R0 proxy, hood open {SL:.3f} m (picked slide: open end within the A6M2 + 15 mm)'))
for nm, title in (('rear_high_open50', 'rear high'), ('hoopaft_34rear_high_open50', 'hood aft end, 3/4 rear high')):
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', f'{title}, hood open 0.50 m',
                     right_title='LF-40 R0 proxy, hood open 0.50 m = the A6M2 slide (USER DECISION: open end '
                                 f"{RJ['open_gap_mesh']['050']['gap_m']:.2f} m vs A6M2 {RJ['open_gap_mesh']['a6m2']['gap_m']:.2f} m)"))
for nm, title in (('pov_fwd', 'cockpit POV forward'), ('pov_left', 'cockpit POV left'), ('pov_right', 'cockpit POV right'),
                  ('pov_up', 'cockpit POV up'), ('pov_up_rear', 'cockpit POV up / rear'), ('pov_rear_low', 'cockpit POV rear low'),
                  ('pov_right_rear', 'cockpit POV right / rear')):
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', title))
# zoomed crops of the changed junctions (full resolution, 2 x): centre of the frame where the camera aims
for nm, title, box in (('hoopaft_close', 'zoom: hood aft edge', (350, 150, 1050, 650)),
                       ('hoopaft_34rear_high', 'zoom: hood aft edge', (450, 200, 1000, 600)),
                       ('seam_close', 'zoom: split bow seam', (400, 200, 1000, 650)),
                       ('front_high_close', 'zoom: windscreen arch vs hood arch', (350, 100, 1050, 600)),
                       ('hoopaft_34rear_high_open', 'zoom: open hood aft end', (400, 150, 1050, 650))):
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'zoom_{nm}', title, crop=box))
# R0 fix-up: the two bows the glass broke through (b916652), whole and zoomed (2 x, centre of the frame)
FIX = [('top_splitbow', 'top-down ortho, kept split bow y -1.012'), ('top_rearfront', 'top-down ortho, hood aft bow + rear front bow'),
       ('l34_splitbow', '3/4 left close, kept split bow'), ('r34_splitbow', '3/4 right close, kept split bow'),
       ('l34_rearfront', '3/4 left close, hood aft bow + rear front bow'), ('r34_rearfront', '3/4 right close, hood aft bow + rear front bow'),
       ('graze_top_aft', 'grazing view along the top, aft'), ('r_side_close', 'right side close-up (ortho)'),
       ('r_side_rails', 'right side rails across the split bow')]
for nm, title in FIX:
    if not nm.startswith('top_'):
        title += f" (A6M2 camera {RJ.get('fix_shots_a6m2_cam_dz', 0) * 1000:.0f} mm lower: same bow)"
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', title))
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'zoom_{nm}', 'zoom: ' + title, crop=(475, 300, 925, 600)))
# R0 fix-up 2 (review of ef797df)
F2 = [('f2_pov_side_up', 'cockpit POV left / up (eye, dir (-1, -0.2, 0.8)): rails across the split bow, cockpit-view layer'),
      ('f2_pov_rear_left', 'cockpit POV rear left (dir (-0.7, -1, 0.35)), cockpit-view layer'),
      ('f2_pov_side_up_r', 'cockpit POV right / up, cockpit-view layer'), ('f2_pov_rear_right', 'cockpit POV rear right, cockpit-view layer'),
      ('f2_pov_side_up_both', 'cockpit POV left / up, BOTH layers drawn (not what the game draws)'),
      ('f2_pov_rear_left_both', 'cockpit POV rear left, BOTH layers drawn (not what the game draws)'),
      ('f2_pov_rear_left_open', 'cockpit POV rear left, hood open, cockpit-view layer'),
      ('f2_pov_side_up_open', 'cockpit POV left / up, hood open, cockpit-view layer'),
      ('f2_open_rear_axis', 'hood open, from behind on the axis (exterior layer)'), ('f2_open_rear_34', 'hood open, 3/4 rear left (exterior layer)'),
      ('f2_open_rear_34r', 'hood open, 3/4 rear right (exterior layer)'),
      ('f2_open_railend_close', 'hood open, close on the side rail end at the hood aft bow (exterior layer)'),
      ('f2_open_rear_axis_both', 'hood open, from behind, BOTH layers drawn (not what the game draws)'),
      ('f2_open_rear_34_both', 'hood open, 3/4 rear left, BOTH layers drawn (not what the game draws)'),
      ('f2_tail_below', 'tail from below: the tail hook (kept, user decision 2026-11-28)'), ('f2_tail_side', 'tail, side (ortho): the tail hook'),
      ('f2_l_rearfoot', 'foot of the hood aft bow + rear front bow, left'),
      ('f2_pair_side_ortho', 'hood aft bow + rear front bow, side, ortho 0.42 m'), ('f2_pair_top_ortho', 'bow pair, top-down, ortho 0.42 m'),
      ('f2_pair_34_ortho', 'bow pair, 3/4 rear high, ortho 0.50 m'), ('f2_pair_34_ortho_both', 'bow pair, 3/4 rear high, BOTH layers'),
      ('f2_pair_34_ortho_int', 'bow pair, 3/4 rear high, cockpit-view layer alone'),
      ('f2_pair_inside_int', 'bow pair from inside (cockpit-view layer)')]
for nm, title in F2:
    rt = 'LF-40 R0 proxy (fix-up 3)' + (f', hood open {SL:.3f} m' if 'open' in nm else '')
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', title + (' (A6M2 hood open 0.50 m)' if 'open' in nm else ''), right_title=rt))
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'zoom_{nm}', 'zoom: ' + title, right_title=rt, crop=(450, 250, 950, 650)))
# R0 fix-up 3 (review of 4b0ff2a): the joints the review named, close, both sides, outside and cockpit; full frame and 2 x centre crop
F3 = [('f3_split_fwd_l', 'kept split bow from forward left: the rail and its continuation run through the bow (no clamp)'),
      ('f3_split_aft_l', 'kept split bow from aft left'), ('f3_split_fwd_r', 'kept split bow from forward right'),
      ('f3_split_aft_r', 'kept split bow from aft right'), ('f3_split_low_l', 'kept split bow, sill rail, low left'),
      ('f3_ramp_l', 'side rail end at the hood aft bow, left (fitted section by section)'), ('f3_ramp_r', 'side rail end at the hood aft bow, right'),
      ('f3_ramp_low_l', 'sill rail end at the hood aft bow, left'), ('f3_pairfoot_l', 'foot of the bow pair, left'),
      ('f3_pairfoot_r', 'foot of the bow pair, right'), ('f3_rear4_l', 'end bow foot + sill rail, left'), ('f3_rear4_r', 'end bow foot + sill rail, right'),
      ('f3_rear4_aft_l', 'end bow foot, from aft left'), ('f3_open_ramp_l', 'hood open: side rail end at the slid hood aft bow, left'),
      ('f3_ck_split_l', 'cockpit view: split bow, left (cockpit-view layer)'), ('f3_ck_split_r', 'cockpit view: split bow, right'),
      ('f3_ck_ramp_l', 'cockpit view: rail ends at the hood aft bow, left'), ('f3_ck_rear4_l', 'cockpit view: end bow, left')]
for nm, title in F3:
    rt = 'LF-40 R0 proxy (fix-up 3)' + (f', hood open {SL:.3f} m' if 'open' in nm else '')
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'cmp_{nm}', title + (' (A6M2 hood open 0.50 m)' if 'open' in nm else ''), right_title=rt))
    made.append(pair(f'{nm}_a6m2', f'{nm}_lf40', f'zoom_{nm}', 'zoom: ' + title, right_title=rt, crop=(450, 250, 950, 650)))
# the bow pair beside the stock two-piece canopies (no stock aircraft slides its canopy: Canopy has hinges only)
SR = os.path.join(R0, 'stock_canopy_ref.json')
if os.path.exists(SR):
    for v in ('pair_side_ortho', 'pair_34_ortho', 'pair_top_ortho'):
        ims = [(f'f2_{v}_lf40', 'LF-40 R0 proxy: hood aft bow (moving) + rear front bow (fixed), 6 mm gap'),
               (f'ref_ci22_{v}', 'stock CI-22 Cricket: front + rear canopy frames meeting'),
               (f'ref_kr67_{v}', 'stock KR-67 Ifrit: front + rear canopy frames meeting')]
        ps = [os.path.join(RD, a + '.png') for a, _ in ims]
        if all(os.path.exists(p) for p in ps):
            I = [caption(Image.open(p).convert('RGB'), [t], 34) for p, (_, t) in zip(ps, ims)]
            W = Image.new('RGB', (I[0].width * 3 + 20, I[0].height), (255, 255, 255))
            for k, im in enumerate(I):
                W.paste(im, (k * (im.width + 10), 0))
            W = caption(W, ['same orthographic camera and scale; plain materials on the stock meshes (read from the user export at run time)'], 34)
            W = W.resize((W.width // 2, W.height // 2), Image.LANCZOS)
            W.save(os.path.join(RD, f'cmp_stockref_{v}.png'))
            made.append(f'cmp_stockref_{v}')
for lt in ('A', 'B'):
    ims = [os.path.join(RD, f'stores_{lt}_{v}.png') for v in ('front', '34front_below', 'rear_below_flaps', 'ground_3pt_side')]
    if all(os.path.exists(p) for p in ims):
        I = [Image.open(p).convert('RGB') for p in ims]
        W = Image.new('RGB', (I[0].width * 2 + 10, I[0].height * 2 + 10), (255, 255, 255))
        for k, im in enumerate(I):
            W.paste(im, ((k % 2) * (im.width + 10), (k // 2) * (im.height + 10)))
        load = {'A': 'GPO-N centre, AAM3 double inner, AAM3 single outer', 'B': 'glide bomb 250 centre, AGM1 triple inner, AAM3 single outer'}[lt]
        W = caption(W, [STORE_NOTE, f'load {lt}: {load} (worst cases of R0 section 6.1)'], 60)
        W = W.resize((W.width // 2, W.height // 2), Image.LANCZOS)
        W.save(os.path.join(RD, f'sheet_stores_{lt}_proxies.png'))
        made.append(f'sheet_stores_{lt}_proxies')
made = [m for m in made if m]
print('composed', len(made), made)
json.dump(made, open(os.path.join(R0, 'composed.json'), 'w'), indent=1)
