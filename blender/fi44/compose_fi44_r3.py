"""FI-44 R3 art sheet (study only): python blender/fi44/compose_fi44_r3.py --renders <dir> --check <fi44_r3_check.json> --stock <dir with stock pictures> --out <png>

Renders from render_fi44_r3.py (tags r3 and r1d), the section data from check_fi44_r3.py (<check>.npz), stock cockpit pictures from
blender/lf40/render_stock_ck_lf40.py (study folder). Draws the centre-line / side-plate section with the clearance lines.
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
a = sys.argv


def arg(k):
    return a[a.index(k) + 1]


RD, CH, ST, OUT = arg('--renders'), arg('--check'), arg('--stock').split(';'), arg('--out')
F = lambda s: ImageFont.truetype('arial.ttf', s)  # noqa: E731
W = 2400
BG, INK = (245, 245, 242), (25, 25, 28)
J = json.load(open(CH, encoding='utf-8'))
R = {r['id']: r for r in J['rows']}
N = J['numbers']


def pic(p, w, h):
    im = Image.open(p).convert('RGB')
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s + .5), int(im.height * s + .5)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def find(n):
    for d in ST + [RD]:
        p = os.path.join(d, n)
        if os.path.exists(p):
            return p
    raise SystemExit('missing ' + n)


def band(title, items, h):
    k = len(items); w = (W - 10 * (k + 1)) // k
    im = Image.new('RGB', (W, h + 78), BG); d = ImageDraw.Draw(im)
    d.text((12, 6), title, font=F(28), fill=INK)
    for i, (p, cap) in enumerate(items):
        x = 10 + i * (w + 10)
        im.paste(pic(p, w, h), (x, 44)); d.text((x + 4, 48 + h), cap, font=F(21), fill=INK)
    return im


def section(w, h):
    Z = np.load(CH + '.npz')
    im = Image.new('RGB', (w, h), (255, 255, 255)); d = ImageDraw.Draw(im)
    y0, y1, z0, z1 = -1.06, 0.50, -0.26, 1.20
    s = min(w / (y1 - y0), h / (z1 - z0))

    def P(y, z):
        return ((y1 - y) * s, (z1 - z) * s)                        # nose to the left
    col = {'canopy': (40, 110, 190), 'ejection_seat': (200, 60, 20), 'well_seat_tub': (120, 60, 150), 'ck_': (60, 110, 60), 'well_': (150, 150, 150), 'FIGURE': (150, 120, 90)}
    for x, wd in (('0.1255', 1), ('0.0005', 3)):
        for k in Z.files:
            xx, n = k.split('|')
            if xx != x or n == 'ejection_seat_col':
                continue
            c = next((v for q, v in col.items() if n.startswith(q)), (190, 190, 190))
            if x == '0.1255' and not n.startswith(('canopy', 'ejection')):
                continue
            for a_, b_, c_, d_ in Z[k]:
                if max(a_, c_) < y0 or min(a_, c_) > y1:
                    continue
                d.line([P(a_, b_), P(c_, d_)], fill=c, width=wd)
    f = F(22)

    def dim(p, q, text, at, c=(190, 0, 90)):
        d.line([P(*p), P(*q)], fill=c, width=3)
        for e in (p, q):
            X, Y = P(*e); d.ellipse((X - 4, Y - 4, X + 4, Y + 4), fill=c)
        X, Y = P(*at); d.line([(X, Y + 12), P(*[(p[i] + q[i]) / 2 for i in (0, 1)])], fill=c, width=1); d.text((X, Y), text, font=f, fill=c)

    def glass_up(x, y, z):
        best = None
        for n in ('canopy_hood', 'canopy_rear'):
            k = '%s|%s' % (x, n)
            if k in Z.files:
                for a_, b_, c_, d_ in Z[k]:
                    if min(a_, c_) <= y <= max(a_, c_) and abs(a_ - c_) > 1e-6:
                        q = b_ + (d_ - b_) * (y - a_) / (c_ - a_)
                        if q > z and (best is None or q < best):
                            best = q
        return best
    for x, y, z, at in (('0.0005', -0.80, 0.9135, (-0.66, 1.150)), ('0.1255', -0.745, 0.938, (-0.50, 1.190))):
        g = glass_up(x, y, z)
        if g:
            dim((y, z), (y, g), '%s x %.2f: %.0f mm straight up' % ('headbox' if x == '0.0005' else 'side plate', float(x), (g - z) * 1000), at)
    dim((-0.40, -0.122), (-0.40, -0.143), 'seat bottom -0.122, recess tub -0.143', (-0.32, -0.165), (120, 60, 150))
    d.text((8, h - 62), 'Section at x = 0 (thick) and x = 0.126 (thin: canopy and seat only). Nose left.', font=f, fill=INK)
    d.text((8, h - 32), 'blue canopy, red seat, green cockpit, purple recess tub, grey well / hull, brown stock figure', font=F(19), fill=INK)
    return im


bands = []
T = Image.new('RGB', (W, 92), (32, 36, 42)); d = ImageDraw.Draw(T)
d.text((14, 8), 'FI-44 R3 art: fitted ejection seat, glass cockpit, jettison frames', font=F(40), fill=(255, 255, 255))
d.text((14, 58), 'Offline Blender renders of the model, not game pictures. Display content is a drawn stand-in. Stock parts read from the installed game at run time.', font=F(22), fill=(210, 215, 220))
bands.append(T)
r = lambda n: os.path.join(RD, n + '.png')  # noqa: E731
bands.append(band('1. Pilot eye, forward', [(r('r3_pov_fwd'), 'R3'), (find('fs12_pov_fwd.png'), 'stock FS-12'), (r('r1d_pov_fwd'), 'R1d (Me 262 period cockpit)')], 500))
bands.append(band('2. Pilot eye, down to the panel and controls', [(r('r3_pov_down'), 'R3'), (find('kr67_pov_down.png'), 'stock KR-67'), (r('r1d_pov_down'), 'R1d')], 500))
bands.append(band('3. Inside, three quarters (seat hidden)', [(r('r3_in34_L'), 'R3 from the left shoulder'), (r('r3_in34_R'), 'R3 from the right shoulder'), (r('r1d_in34_L'), 'R1d')], 500))
bands.append(band('4. Seat: ours against the stock seat (same texture)', [(r('r3_seat_f34'), 'R3 seat'), (find('stock_f34.png'), 'stock seat'), (r('r3_seat_r34'), 'R3 seat, rear'), (find('stock_r34.png'), 'stock seat, rear')], 560))
h5 = 1180
B = Image.new('RGB', (W, h5 + 60), BG); d = ImageDraw.Draw(B)
d.text((12, 6), '5. Side section with clearances', font=F(28), fill=INK)
B.paste(section(1330, h5), (10, 48))
lines = ['Headbox clearance to the closed canopy (nearest distance, any direction):', '']
for k, v in N['headbox_clearance'].items():
    lines.append('   %s: %.1f mm' % (k, v['min_mm']))
s6 = N['ejection_sweep_first_contact_m']['stock rail / seat']
g = R['S3']
lines += ['', 'Required 15 mm. Stock seat at this eye: -75 mm (through the glass).', 'Stock helmet to the canopy: %.1f mm.' % R['S1b']['min_mm'], '',
          'Seat bottom to recess floor: 10 mm; recess tub to the main wheels', 'during retraction: %.1f mm.' % g['min_mm'], 'Seat to the nearest cockpit part: %.1f mm.' % R['S4']['min_gap_mm'],
          'Knees and hands to the panel: %.0f mm.' % R['S5']['knees_hands_to_panel_mm'], 'Stick grip at full throw to seat / panel / wall: %.0f mm.' % R['C2']['ck_stick']['grip_gap_mm'], '',
          'View over the nose: %.1f deg (unchanged).' % R['C5']['deg'], 'All four displays: 100 % visible from the eye and 40 mm lower.', 'Canopy meshes: every vertex as before (0.0 mm).', '',
          'Ejection along the stock rail (1.5 m): the seat meets only the', 'rear glazing, after %.0f mm. It must leave with the hood' % (1000 * s6.get('canopy_rear', 0)), '(frame canopy_rear_eject is built for that).',
          'Elbows pass the sill and the lower legs the panel in the stock', 'pose, as the figure has no collision on the rail (visual only).']
for i, t in enumerate(lines):
    d.text((1370, 70 + i * 36), t, font=F(25), fill=INK)
bands.append(B)
bands.append(band('6. Outside: hood closed and hood off', [(r('r3_ext34'), 'R3'), (r('r1d_ext34'), 'R1d'), (r('r3_open34'), 'R3, hood hidden'), (r('r3_open34r'), 'R3, hood hidden, rear')], 400))
H = sum(b.height for b in bands); S = Image.new('RGB', (W, H), BG); y = 0
for b in bands:
    S.paste(b, (0, y)); y += b.height
os.makedirs(os.path.dirname(OUT), exist_ok=True); S.save(OUT); print(OUT, S.size)
