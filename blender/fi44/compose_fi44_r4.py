"""FI-44 R4 hook sheet + silhouette regression (study only).

  python blender/fi44/compose_fi44_r4.py --renders <dir> --check <check_r4.json> --model <hook_model.json> --out <hook_r4.png> [--sil-json <out.json>]

Renders from render_fi44_r4.py (tag r4 = the R4 model, tag pre = the model before R4: silhouettes only). The silhouette rows compare the
flat side / bottom / front outlines pixel by pixel (threshold 50 %): any differing pixel must lie in the hook zone (the recess +- 0.15 m).
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
a = sys.argv


def arg(k, d=None):
    return a[a.index(k) + 1] if k in a else d


RD, CH, MD, OUT = arg('--renders'), arg('--check'), arg('--model'), arg('--out')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fi44_spec as FS  # noqa: E402
SH, HA = FS.STOCK_HOOK, FS.HOOK_ARM
SJ = arg('--sil-json')
F = lambda s: ImageFont.truetype('arial.ttf', s)  # noqa: E731
BG, INK = (245, 245, 242), (25, 25, 28)
J = json.load(open(CH, encoding='utf-8'))
M = json.load(open(MD, encoding='utf-8'))
TH = J['contract']
bay = TH['bay']

# ------------------------------------------------------------------ silhouettes: (view, ortho scale, image-x axis -> world, image-y axis -> world)
SIL = {'sil_side': (11.5, ('y', -1, -1.0), ('z', -1, 0.0)), 'sil_bottom': (13.5, ('x', -1, 0.0), ('y', -1, -1.0)), 'sil_front': (13.5, ('x', -1, 0.0), ('z', -1, -0.3))}
zone = J['data']['outline']['zone'] if 'outline' in J['data'] else None
sil = {}
for v, (scale, ax, ay) in SIL.items():
    pa, pb = os.path.join(RD, f'pre_{v}.png'), os.path.join(RD, f'r4_{v}.png')
    A = np.asarray(Image.open(pa).convert('L')) > 127
    B = np.asarray(Image.open(pb).convert('L')) > 127
    D = A ^ B
    ys, xs = np.nonzero(D)
    px = scale / A.shape[1]
    ent = dict(pixels=int(D.sum()), pre_area=int(A.sum()), r4_area=int(B.sum()), pixel_mm=round(1000 * px, 1))
    if len(xs):
        def world(i, axis):
            n, s, c = axis
            mid = (A.shape[1] if axis is ax else A.shape[0]) / 2
            return c + s * (i - mid) * px
        wx = [world(i, ax) for i in (xs.min(), xs.max())]
        wy = [world(i, ay) for i in (ys.min(), ys.max())]
        ent['bbox_world'] = {ax[0]: sorted(wx), ay[0]: sorted(wy)}
        inside = True
        if zone:
            lo, hi = zone
            for k, rng in ent['bbox_world'].items():
                i = 'xyz'.index(k)
                inside &= rng[0] >= lo[i] - px and rng[1] <= hi[i] + px
        ent['inside_hook_zone'] = bool(inside)
    else:
        ent['inside_hook_zone'] = True
    sil[v] = ent
sil_ok = all(e['inside_hook_zone'] for e in sil.values())
if SJ:
    json.dump(dict(ok=sil_ok, views=sil), open(SJ, 'w', encoding='utf-8'), indent=1)
print('[sheet r4] silhouettes', 'OK' if sil_ok else 'CHANGED OUTSIDE THE HOOK ZONE', json.dumps({k: v['pixels'] for k, v in sil.items()}))

# ------------------------------------------------------------------ sheet
SHOTS = [('belly_stowed', 'belly from below, hook stowed'), ('belly_deployed', 'belly from below, hook down'),
         ('belly34_stowed', 'recess, hook stowed'), ('belly34_half', 'hook half way'), ('belly34_deployed', 'hook down'),
         ('bay_look_aft', 'into the bay (looking aft), stowed'), ('bay_look_aft_deployed', 'into the bay, hook down'),
         ('bay_pivot_closeup_deployed', 'pivot lugs, pin, roof structure'), ('hook_side_deployed', 'hook down, side'),
         ('side_stowed', 'side, stowed'), ('side_deployed', 'side, hook down'),
         ('deck_0deg', f"deck at 0 deg + wire (deck = nose wheel level)"), ('deck_tailstrike', f"deck at the tail-strike pitch {J['data']['reach']['tail_strike']['touching'][0]:.1f} deg"),
         ('stock_compare_side', 'ours (grey) vs stock TailHook_Multirole1 (yellow)'), ('stock_compare_34', 'ours vs stock, 3/4')]
CW, CHh, COLS = 760, 489, 3
rows_ = (len(SHOTS) + COLS - 1) // COLS
TXT = 640
W, H = COLS * CW + 40, 90 + rows_ * (CHh + 40) + TXT
im = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(im)
d.text((20, 20), 'FI-44 R4 arrestor hook: arm + closed belly recess under fus_rear (offline renders, livery PALA Desert Splinter, Unity plain colours)', fill=INK, font=F(30))
for i, (n, cap) in enumerate(SHOTS):
    p = os.path.join(RD, f'r4_{n}.png')
    x, y = 20 + (i % COLS) * CW, 80 + (i // COLS) * (CHh + 40)
    if os.path.exists(p):
        t = Image.open(p).convert('RGB')
        t.thumbnail((CW - 20, CHh))
        im.paste(t, (x, y))
    d.text((x, y + CHh + 4), cap, fill=INK, font=F(22))
y0 = 80 + rows_ * (CHh + 40) + 10
R = {r['id']: r for r in J['rows']}
lines = [
    f"Geometry (MEASURED on the built blend): pivot Blender {TH['pivot_blender']}, arm {TH['length']} m, stowed +{TH['stowed_up_deg']:.2f} deg (along the belly), "
    f"down {TH['deployed_deg']} deg (travel {TH['stowed_up_deg'] - TH['deployed_deg']:.1f}); recess y {bay['y_front']} .. {bay['y_aft']}, {2 * bay['half_w']:.3f} m wide, roof {bay['depth']} m over the belly line.",
    f"Reach: {R['H_reach']['msg']}",
    f"Stock TailHook_Multirole1 (MEASURED): hook end {SH['hook_end']} m from the pivot (the game's hookLength), mesh {SH['mesh_len']} m long with the claw, head "
    f"{SH['head_w']} m wide; ours: arm {TH['length']} m, head {2 * HA['head_half_w']:.3f} m wide, tube {2000 * HA['tube_r'][0]:.0f} -> {2000 * HA['tube_r'][1]:.0f} mm "
    f"(stock shank {1000 * SH['shank'][0][0]:.0f} -> {1000 * SH['shank'][1][0]:.0f} mm); finish: satin dark grey arm, bare steel claw (LF-40).",
    f"Closed / two-sided / joined: {R['H_closed']['msg'][:150]}; {R['H_twosided']['msg']}; {R['H_edge']['msg']}",
    f"Sweep / stowed: {R['H_sweep']['msg'][:140]}; {R['H_stowed']['msg']}",
    f"Arrest (game law stub, FleetCarrier1 wire 4000 / 3500, mass/20000): peak hook force {M['peak_hook_force_N'] / 1000:.0f} kN (8.1 t, 70 m/s), "
    f"{M['per_mass']['6500']['F_kN']:.0f} kN at 6.5 t; decel {M['peak_decel_g']} g; joint force {M['peak_joint_force_N'] / 1000:.0f} kN, torque {M['peak_joint_torque_Nm'] / 1000:.0f} kN m",
    f"fus_rear joint: needs PartJoint >= {M['joint']['need_partjoint']} (1.5 x peak / 10, FixedJoint x 10); current {M['joint']['current_partjoint']:.0f} kept "
    f"(margins {M['joint']['margin_force']} force / {M['joint']['margin_torque']} torque). Wire rolls: {M['rolls'] - M['missed']}/{M['rolls']} caught.",
    f"Atlas: {R['H_atlas']['msg'][:210]}",
    f"Outline: {R['H_outline']['msg'][:200]}; silhouettes vs pre-R4: " + ', '.join(f"{k[4:]} {v['pixels']} px" for k, v in sil.items()) + (' (all inside the hook zone)' if sil_ok else ' CHANGED OUTSIDE'),
]
for k, ln in enumerate(lines):
    d.text((20, y0 + k * 62), ln[:230], fill=INK, font=F(21))
    if len(ln) > 230:
        d.text((40, y0 + k * 62 + 26), ln[230:460], fill=INK, font=F(21))
im.save(OUT)
print('[sheet r4]', OUT, im.size)
