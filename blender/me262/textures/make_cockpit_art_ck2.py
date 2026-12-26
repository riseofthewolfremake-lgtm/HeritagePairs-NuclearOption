"""Me 262 cockpit rebuild (2026-12-24 user review): dial sheet + placard sheet (PIL, our own alphabet me262_ck_font.py; no font file, no
reference image is read). Scales, zero marks and sweeps come from me262_ck_layout.py, so every needle still lands on the painted value.

  python blender/me262/textures/make_cockpit_art_ck2.py [--out assets/textures_me262]

Writes me262_gauges.png (2048, cells GAUGE_CELLS), me262_ck_dglass.png (dial glass, RGBA) and me262_ck_decals.png (2048, me262_ck_decals.RECT). Drawn at 3x / 2x and reduced.
"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..'))
import me262_ck_layout as L
import me262_ck_font as F
import me262_ck_decals as DC
argv = sys.argv[1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'textures_me262')
W = (222, 219, 203); FACE = (36, 37, 40); DIM = (150, 148, 138); RED = (176, 48, 30); YEL = (205, 152, 38); WHT = (214, 213, 207); GRN = (54, 120, 56)


class Pen:
    def __init__(s, im, ss):
        s.im, s.ss, s.d = im, ss, ImageDraw.Draw(im)

    def line(s, pts, w, col=W):
        w = max(1.0, w); s.d.line(pts, fill=col, width=int(round(w)), joint='curve')
        r = w / 2
        for x, y in (pts[0], pts[-1]):
            s.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def text(s, t, cx, cy, h, col=W, w=0.16, rot=0.0, align='c'):
        """cap height h px, centred (align l: left edge at cx); rot clockwise."""
        pl, tw = F.segs(t, h); ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot)); x0 = tw / 2 if align == 'c' else 0
        for p in pl:
            q = [(x - x0, -(y - h / 2)) for x, y in p]
            s.line([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in q], h * w, col)

    def disc(s, cx, cy, r, col):
        s.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

    def ring(s, cx, cy, r, w, a0, a1, col):
        """arc centred on radius r, width w, degrees clockwise from 12 o'clock."""
        o = r + w / 2; s.d.arc([cx - o, cy - o, cx + o, cy + o], a0 - 90, a1 - 90, fill=col, width=int(round(w)))


def pol(cx, cy, r, a):
    a = math.radians(a); return cx + r * math.sin(a), cy - r * math.cos(a)


def gauges():
    ss = 3; N = L.GAUGE_N * ss; cell = N / L.GAUGE_GRID; im = Image.new('RGB', (N, N), FACE); p = Pen(im, ss)

    def box(reg):
        c, r, s = L.GAUGE_CELLS[reg]; return c * cell, N - (r + s) * cell, s * cell

    def geo(reg, col=FACE):
        x, y, s = box(reg); cx, cy, R = x + s / 2, y + s / 2, s / 2 * 0.96
        for k in range(12):                                       # faint radial light falloff, matt black
            f = 1 - k / 12; c = tuple(int(v * (0.80 + 0.35 * k / 12)) for v in col); p.disc(cx, cy, R * (0.35 + 0.65 * f) if k else R * 1.04, c)
        return cx, cy, R

    def tick(cx, cy, R, a, r0, r1, w):
        p.line([pol(cx, cy, R * r0, a), pol(cx, cy, R * r1, a)], R * w)

    D = L.DIALS; ang = L.tick_angle
    # airspeed: fine marks every 10 km/h, numerals every 100
    cx, cy, R = geo('asi'); z = D['asi']['zero']
    for v in range(100, 901, 10):
        k = 2 if v % 100 == 0 else 1 if v % 50 == 0 else 0; tick(cx, cy, R, ang('asi', v, z), (0.86, 0.80, 0.76)[k], 0.945, (0.014, 0.020, 0.028)[k])
    for v in range(100, 901, 100):
        x, y = pol(cx, cy, R * 0.60, ang('asi', v, z)); p.text(str(v), x, y, R * (0.140 if v in (300, 500, 700) else 0.118))
    p.ring(cx, cy, R * 0.90, R * 0.09, ang('asi', 868, z), ang('asi', 876, z), RED); p.text('km/h', cx, cy + R * 0.34, R * 0.13)
    # altimeter: long hand 1 km a turn, short hand 10 km
    cx, cy, R = geo('alt')
    for k in range(100):
        g = 2 if k % 10 == 0 else 1 if k % 5 == 0 else 0; tick(cx, cy, R, k * 3.6, (0.87, 0.82, 0.76)[g], 0.945, (0.014, 0.020, 0.030)[g])
    for k in range(10):
        x, y = pol(cx, cy, R * 0.60, k * 36); p.text(str(k), x, y, R * 0.165)
    p.text('km', cx, cy + R * 0.30, R * 0.125); p.text('Höhe', cx, cy - R * 0.28, R * 0.085, DIM)
    # climb and descent
    cx, cy, R = geo('vsi'); z = D['vsi']['zero']
    for v in range(-30, 31):
        g = 2 if v % 10 == 0 else 1 if v % 5 == 0 else 0; tick(cx, cy, R, ang('vsi', v, z), (0.84, 0.78, 0.72)[g], 0.93, (0.016, 0.026, 0.034)[g])
    for v in range(-30, 31, 10):
        x, y = pol(cx, cy, R * 0.56, ang('vsi', v, z)); p.text(str(abs(v)), x, y, R * 0.145)
    p.text('Steigt', cx + R * 0.02, cy - R * 0.24, R * 0.100); p.text('Sinkt', cx + R * 0.02, cy + R * 0.26, R * 0.100); p.text('m/s', cx + R * 0.72, cy, R * 0.10)
    p.ring(cx, cy, R * 0.40, R * 0.018, 246, 294, W)
    for a, d in ((246, 1), (294, -1)):
        x, y = pol(cx, cy, R * 0.40, a); t = math.radians(a); e = (-math.cos(t) * d, -math.sin(t) * d); n = (math.sin(t), -math.cos(t))
        p.d.polygon([(x + e[0] * R * 0.07, y + e[1] * R * 0.07), (x + n[0] * R * 0.04, y + n[1] * R * 0.04), (x - n[0] * R * 0.04, y - n[1] * R * 0.04)], fill=W)
    # turn and slip in the large horizon case
    cx, cy, R = geo('turn', (37, 38, 41)); p.ring(cx, cy, R * 0.90, R * 0.012, 0, 360, (92, 91, 86)); p.ring(cx, cy, R * 0.76, R * 0.010, 0, 360, (58, 58, 56))
    for a, w in ((0, 0.070), (-24, 0.045), (24, 0.045), (-40, 0.022), (40, 0.022)):
        tick(cx, cy, R, a, 0.80, 0.93 if w > 0.03 else 0.90, w)
    for s in (-1, 1):                                             # horizon index blocks of the case
        p.d.rectangle([cx + s * R * 0.80 - R * 0.09, cy - R * 0.035, cx + s * R * 0.80 + R * 0.09, cy + R * 0.035], fill=W)
    br = R * 0.62; p.ring(cx, cy, br, R * 0.20, 140, 220, (74, 71, 58)); p.ring(cx, cy, br, R * 0.15, 141, 219, (126, 121, 98)); p.ring(cx, cy, br - R * 0.025, R * 0.05, 143, 217, (164, 158, 130))
    for a in (171, 189):
        tick(cx, cy, R, a, 0.525, 0.715, 0.022)
    p.text('L', cx - R * 0.56, cy - R * 0.44, R * 0.11); p.text('R', cx + R * 0.56, cy - R * 0.44, R * 0.11); p.text('Fest', cx, cy + R * 0.835, R * 0.085)
    # compass card + face
    cx, cy, R = geo('compass_card')
    for k in range(0, 360, 5):
        g = 1 if k % 10 == 0 else 0; tick(cx, cy, R, k, (0.88, 0.82)[g], 0.955, (0.016, 0.026)[g])
    for k in range(0, 360, 30):
        x, y = pol(cx, cy, R * 0.69, k); t = {0: 'N', 90: 'O', 180: 'S', 270: 'W'}.get(k, str(k // 10)); p.text(t, x, y, R * (0.155 if k % 90 == 0 else 0.115), rot=k)
    al = [(0, -.44), (.035, -.38), (.045, -.14), (.42, -.05), (.42, .04), (.045, .06), (.03, .30), (.15, .37), (.15, .43), (0, .42)]
    p.d.polygon([(cx + x * R, cy + y * R) for x, y in al + [(-x, y) for x, y in reversed(al)]], fill=W)
    cx, cy, R = geo('compass_face'); p.ring(cx, cy, R * 0.95, R * 0.03, 0, 360, DIM)
    # homing indicator
    cx, cy, R = geo('afn2'); p.ring(cx, cy, R * 0.80, R * 0.014, -66, 66, DIM)
    for a in range(-60, 61, 15):
        tick(cx, cy, R, a, 0.70 if a % 30 == 0 else 0.76, 0.86, 0.045 if a == 0 else 0.028)
    p.text('nahe', cx - R * 0.44, cy + R * 0.14, R * 0.13); p.d.rectangle([cx - R * 0.62, cy + R * 0.28, cx - R * 0.40, cy + R * 0.36], fill=W); p.text('AFN 2', cx + R * 0.10, cy + R * 0.62, R * 0.12, DIM)
    # clock
    cx, cy, R = geo('clock')
    for k in range(60):
        tick(cx, cy, R, k * 6, 0.78 if k % 5 == 0 else 0.86, 0.94, 0.035 if k % 5 == 0 else 0.016)
    for h in range(1, 13):
        x, y = pol(cx, cy, R * 0.59, h * 30); p.text(str(h), x, y, R * (0.19 if h % 3 == 0 else 0.15))
    # flaps
    cx, cy, R = geo('flap'); z = D['flap']['zero']
    for v in range(0, 61, 5):
        tick(cx, cy, R, ang('flap', v, z), 0.72 if v % 20 == 0 else 0.80, 0.92, 0.040 if v % 10 == 0 else 0.022)
    for v in (0, 20, 40, 60):
        x, y = pol(cx, cy, R * 0.50, ang('flap', v, z)); p.text(str(v), x, y, R * 0.18)
    p.text('Klappen', cx, cy + R * 0.42, R * 0.13); p.text('Grad', cx, cy + R * 0.66, R * 0.11, DIM)
    # rpm: white running arc, red limit, inner scale ring
    cx, cy, R = geo('rpm'); z = D['rpm_L']['zero']
    p.ring(cx, cy, R * 0.955, R * 0.075, ang('rpm', 0, z), ang('rpm', 8700, z), WHT); p.ring(cx, cy, R * 0.955, R * 0.075, ang('rpm', 8700, z), ang('rpm', 10000, z), RED)
    for v in range(0, 10001, 200):
        g = 2 if v % 2000 == 0 else 1 if v % 1000 == 0 else 0; tick(cx, cy, R, ang('rpm', v, z), (0.82, 0.77, 0.72)[g], 0.905, (0.018, 0.026, 0.034)[g])
    for v in range(0, 10001, 2000):
        x, y = pol(cx, cy, R * 0.56, ang('rpm', v, z)); p.text(str(v // 1000), x, y, R * 0.165)
    p.ring(cx, cy, R * 0.37, R * 0.014, ang('rpm', 2000, z), ang('rpm', 9000, z), W)
    p.text('U/min', cx, cy + R * 0.69, R * 0.120); p.text('x1000', cx, cy + R * 0.875, R * 0.105)

    def small(reg, key, z, arcs, maj, minor, unit, num, thick=0.10, nr=0.52, nh=0.19):
        cx, cy, R = geo(reg); s = L.SCALES[key]
        for a, b, c in arcs:
            p.ring(cx, cy, R * (1.0 - thick / 2), R * thick, ang(key, a, z), ang(key, b, z), c)
        v = s['v0']
        while v <= s['v1'] + 1e-6:
            g = any(abs(v - m) < 1e-6 for m in maj); tick(cx, cy, R, ang(key, v, z), 0.66 if g else 0.74, 0.86, 0.042 if g else 0.024); v += minor
        for m in maj:
            x, y = pol(cx, cy, R * nr, ang(key, m, z)); p.text(num(m), x, y, R * nh)
        return cx, cy, R
    zz = -135
    cx, cy, R = small('gasp', 'gasp', zz, [(1.9, 2.1, RED), (2.1, 2.8, WHT), (2.8, 3.1, RED)], [0, 1, 2, 3, 4], 0.25, '', lambda m: str(m)); p.text('kg/cm²', cx, cy + R * 0.68, R * 0.120)
    cx, cy, R = small('gas', 'gas', zz, [(200, 650, WHT), (650, 800, RED)], [200, 400, 600, 800], 50, '', lambda m: str(m // 100)); p.text('x100', cx, cy + R * 0.30, R * 0.115); p.text('°C', cx, cy + R * 0.66, R * 0.19)
    cx, cy, R = small('oilp', 'oilp', zz, [(0, 4.5, WHT), (4.5, 10, RED)], [0, 5, 10], 1, '', lambda m: str(m), 0.22); p.text('kg/cm²', cx, cy + R * 0.62, R * 0.120)
    cx, cy, R = small('fuelp', 'fuelp', zz, [(0, 7.5, YEL), (7.5, 10, RED)], [0, 2, 4, 6, 8, 10], 1, '', lambda m: str(m), 0.22); p.text('kg/cm²', cx, cy + R * 0.62, R * 0.120)
    cx, cy, R = small('fuel', 'fuel', zz, [(100, 900, YEL), (0, 100, RED)], [0, 300, 600, 900], 100, '', lambda m: str(m // 100), 0.22, nh=0.21); p.ring(cx, cy, R * 0.89, R * 0.22, 135, 225, YEL)
    p.text('x100', cx, cy + R * 0.32, R * 0.115); p.text('L', cx, cy + R * 0.62, R * 0.17)
    # static dials of the left block: supply pressure (needle painted) and oxygen flow
    cx, cy, R = geo('press')
    for k in range(0, 41):
        tick(cx, cy, R, -135 + k * 6.75, 0.70 if k % 8 == 0 else 0.80, 0.92, 0.036 if k % 8 == 0 else 0.018)
    for k in range(6):
        x, y = pol(cx, cy, R * 0.50, -135 + k * 54); p.text(str(k * 40), x, y, R * 0.155)
    p.text('kg/cm²', cx, cy + R * 0.66, R * 0.11)          # the hand is geometry
    cx, cy, R = geo('o2', (32, 34, 39)); p.d.rounded_rectangle([cx - R * 0.66, cy - R * 0.34, cx + R * 0.66, cy + R * 0.42], R * 0.36, outline=W, width=int(R * 0.05))
    p.text('O2-Wächter', cx, cy - R * 0.60, R * 0.135)
    for reg, c in (('needle', (232, 229, 214)), ('needle_short', (232, 229, 214)), ('hub', (30, 30, 31)), ('ball', (12, 12, 13)), ('black', (14, 14, 14)), ('switchplate', (20, 20, 20)), ('placard', (30, 30, 30)), ('spare_a', FACE), ('spare_b', FACE)):
        x, y, s = box(reg); p.d.rectangle([x, y, x + s, y + s], fill=c)
    for reg, lo, hi in (('lamp_red', (92, 14, 10), (190, 90, 78)), ('lamp_green', (14, 66, 26), (96, 160, 104))):
        cx, cy, R = geo(reg, lo); p.disc(cx - R * 0.25, cy - R * 0.32, R * 0.22, hi)
    im = im.resize((L.GAUGE_N,) * 2, Image.LANCZOS)
    # occlusion at the bottom of the instrument wells (game round 2: "depth still subtle"; the face was so black that no shade could show on it): a dark
    # charcoal face, black towards the wall, a cast shadow of the upper lip, a soft contact shadow round the spindle. The scale ring keeps at least half of
    # its brightness, the numeral ring three quarters. The compass card turns: even shade only
    import numpy as np
    A = np.asarray(im).astype(np.float32); c1 = L.GAUGE_N / L.GAUGE_GRID
    for reg in ('asi', 'alt', 'rpm', 'turn', 'vsi', 'compass_card', 'gas', 'fuel', 'fuelp', 'oilp', 'gasp', 'flap', 'clock', 'afn2', 'compass_face', 'press', 'o2'):
        c, r, sp = L.GAUGE_CELLS[reg]; x0, y0, w = int(c * c1), int(L.GAUGE_N - (r + sp) * c1), int(sp * c1); yy, xx = np.mgrid[0:w, 0:w]; R = w / 2 * 0.96
        u, v = (xx + 0.5 - w / 2) / R, (w / 2 - yy - 0.5) / R; d = np.hypot(u, v); st = lambda a, b, t: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
        cast = 0.0 if reg in ('compass_card', 'compass_face') else st(0.80, 1.08, np.hypot(u, v + 0.20)); m = (1 - 0.42 * st(0.74, 1.0, d)) * (1 - 0.42 * cast)
        if reg != 'o2':
            m = m * (1 - 0.45 * (1 - st(0.10, 0.22, d)))
        A[y0:y0 + w, x0:x0 + w] *= np.clip(m, 0, 1)[..., None]
    # spare_a: inside wall of the wells, rho 0.95 = lip .. 0.36 = bottom; spare_b: bevel of the turned ring, rho 0.95 = outer edge .. 0.60 = inner lip.
    # Light from above and a little from the left: the lower wall and the upper bevel catch it (me262_ck2.well maps them ring by ring)
    for reg in ('spare_a', 'spare_b'):
        c, r, sp = L.GAUGE_CELLS[reg]; x0, y0, w = int(c * c1), int(L.GAUGE_N - (r + sp) * c1), int(sp * c1); yy, xx = np.mgrid[0:w, 0:w]; R = w / 2 * 0.96
        u, v = (xx + 0.5 - w / 2) / R, (w / 2 - yy - 0.5) / R; d = np.hypot(u, v); a = np.degrees(np.arctan2(u, v)); da = lambda c0: np.abs(((a - c0 + 180) % 360) - 180)
        if reg == 'spare_a':
            k = 13 + 92 * st(0.0, 1.0, 1 - da(172) / 125) * (0.16 + 0.84 * st(0.34, 0.92, d)); col = k[..., None] * np.array([1.0, 1.01, 1.04])
        else:
            lit = 78 + 118 * st(0, 1, 1 - da(-22) / 105) + 40 * st(0, 1, 1 - da(160) / 55); edge = 0.72 + 0.28 * st(0.95, 0.82, 1.77 - d) + 0.22 * np.exp(-((d - 0.69) / 0.035) ** 2)
            col = (lit * edge)[..., None] * np.array([0.985, 1.0, 1.02])
        A[y0:y0 + w, x0:x0 + w] = col
    im = Image.fromarray(np.clip(A + 0.5, 0, 255).astype(np.uint8)); im.save(os.path.join(OUT, 'me262_gauges.png'), optimize=True)


def glass():
    """left half: dial glass, RGBA: nearly clear in the middle (numerals stay readable), a faint window streak and a thin bright arc along the rim."""
    import numpy as np
    n = 256; yy, xx = np.mgrid[0:n, 0:n]; u, v = (xx + 0.5) / n * 2 - 1, 1 - (yy + 0.5) / n * 2; d = np.hypot(u, v); a = np.degrees(np.arctan2(u, v))
    g = lambda x, m, s_: np.exp(-((x - m) / s_) ** 2)
    al = 0.022 + 0.055 * g(u * 0.80 + v * 0.60, 0.46, 0.13) + 0.030 * g(u * 0.80 + v * 0.60, 0.74, 0.05) + 0.22 * g(d, 0.925, 0.030) * g(((a + 42 + 180) % 360) - 180, 0, 46) + 0.09 * g(d, 0.935, 0.025) * g(((a - 140 + 180) % 360) - 180, 0, 34)
    im = np.zeros((n, 2 * n, 4), np.uint8); im[:, :n, :3] = (226, 238, 247); im[:, :n, 3] = np.clip(al * 255 + 0.5, 0, 255)
    # right half: contact shadow of the hands (me262_ck2.shade_uv): dark in the middle, soft to both sides, gone at the far end
    a_, b_ = ((xx + 0.5) / n - 0.04) / 0.92, (1 - (yy + 0.5) / n - 0.03) / 0.94; s_ = np.clip((1 - np.abs(a_ * 2 - 1)) * 1.55, 0, 1); f_ = np.clip(1 - b_, 0, 1)
    im[:, n:, 3] = np.clip(0.80 * 255 * (s_ * s_ * (3 - 2 * s_)) ** 0.85 * np.minimum(1, f_ * 1.0), 0, 255)
    Image.fromarray(im, 'RGBA').save(os.path.join(OUT, 'me262_ck_dglass.png'), optimize=True)


def decals():
    ss = 2; N = DC.SHEET * ss; im = Image.new('RGB', (N, N), (28, 28, 29)); p = Pen(im, ss); k = DC.PX * ss; rnd = random.Random(262)
    BLK = (24, 24, 25); FRM = (196, 184, 150); TXT = (214, 208, 186)

    def block(lines, x, y, w, h, col, sc=1.0, gap=0.62):
        tot = sum(t[1] for t in lines) + gap * sum(t[1] for t in lines[:-1]); yy = y + h / 2 - tot * k / 2
        for t, th in lines:
            p.text(t, x + w / 2, yy + th * k / 2, th * k * sc, col, 0.17); yy += th * k * (1 + gap)
    for n, d in DC.DECALS.items():
        x, y, w, h = [v * ss for v in DC.RECT[n]]; st = d['style']; g = DC.PAD * ss * 0.7; fr = max(2, 0.0004 * k)
        full = [x - g, y - g, x + w + g, y + h + g]; bg = {'red': (140, 34, 26), 'redbox': (140, 34, 26), 'white': (206, 203, 190), 'bluebox': (32, 44, 60), 'bare': (43, 46, 51), 'fuse': (196, 190, 162), 'screw': (120, 121, 122), 'hex': (126, 127, 129), 'terminal': (52, 53, 55), 'lampplate': BLK}.get(st, BLK)
        p.d.rectangle(full, fill=bg)
        rim = lambda c, m=0.0010: p.d.rectangle([x + m * k, y + m * k, x + w - m * k, y + h - m * k], outline=c, width=int(fr))
        if st in ('tag', 'red', 'redbox', 'tag2'):
            rim(FRM if st.startswith('tag') else (214, 196, 178)); block(d['lines'], x, y, w, h, TXT if st.startswith('tag') else (224, 212, 196))
        elif st == 'bare':
            block(d['lines'], x, y, w, h, TXT)
        elif st == 'tag_v':
            rim(FRM); t, th = d['lines'][0]; p.text(t, x + w / 2, y + h / 2, th * k, TXT, 0.17, rot=-90)
        elif st == 'white':
            for i, (t, th) in enumerate(d['lines']):
                yy = y + h * (0.16 + 0.225 * i); p.text(t, x + w * 0.10, yy, th * k, (40, 40, 42), 0.15, align='l'); p.line([(x + w * 0.56, yy), (x + w * 0.90, yy)], 0.0004 * k, (90, 90, 90)); p.line([(x + w * 0.05, yy + h * 0.11), (x + w * 0.95, yy + h * 0.11)], 0.0003 * k, (120, 118, 110))
        elif st == 'table':
            rim(FRM); t, th = d['lines'][0]; p.text(t, x + w / 2, y + th * k * 1.1, th * k, TXT)
            y0 = y + th * k * 2.0; rows, cols = 6, 4; ch = (y + h - 0.003 * k - y0) / rows; cw = (w - 0.006 * k) / cols
            for r in range(rows + 1):
                p.line([(x + 0.003 * k, y0 + r * ch), (x + w - 0.003 * k, y0 + r * ch)], 0.00035 * k, FRM)
            for c in range(cols + 1):
                p.line([(x + 0.003 * k + c * cw, y0), (x + 0.003 * k + c * cw, y0 + rows * ch)], 0.00035 * k, FRM)
            for r in range(rows):
                for c in range(cols):
                    dev = n == 'kompass_l'
                    p.text(str((r * 2 + c // 2) * 30) if dev and c % 2 == 0 else str((r * 2 + c // 2) * 30 + (1, 2, 1, 0, -1, -2)[(r + c) % 6]) if dev else rnd.choice(['MK', 'L', 'R', '1', '2', '3', '4', 'ob.', 'unt.', '100', '80']), x + 0.003 * k + (c + 0.5) * cw, y0 + (r + 0.5) * ch, ch * 0.38, TXT, 0.15)
        elif st == 'fuse':
            m = len(d['lines']); cw = w / m
            for i, (t, th) in enumerate(d['lines']):
                fit = min(th * k, (cw * 0.84) / F.width(t)); p.text(t, x + (i + 0.5) * cw, y + h / 2, fit, (34, 32, 28), 0.15)
                if i:
                    p.line([(x + i * cw, y), (x + i * cw, y + h)], 0.0004 * k, (70, 66, 56))
        elif st == 'counter':
            p.d.rectangle(full, fill=(26, 26, 27)); rim((58, 58, 58), 0.002)
            for sx in (0.182, 0.818):
                cx = x + w * sx; cy = y + h * 0.115; r = 0.0066 * k; p.disc(cx, cy, r * 1.15, (12, 12, 12)); p.disc(cx, cy, r, (206, 88, 40))
                for a in (0, 120, 240):
                    p.d.pieslice([cx - r, cy - r, cx + r, cy + r], a - 30, a + 30, fill=(14, 14, 14))
                p.disc(cx, cy, r * 0.24, (206, 88, 40))          # the slots are openings in the box
                for j in range(9):
                    yy = y + h * (0.215 + 0.071 * j); sg = 1 if sx < 0.5 else -1; p.line([(cx + sg * 0.0062 * k, yy), (cx + sg * 0.0092 * k, yy)], 0.0004 * k, TXT)
                    if j % 2 == 0:
                        p.text(str(100 - j * 10 - (20 if j == 8 else 0) if j < 8 else 0), cx + sg * 0.0128 * k, yy, 0.0021 * k, TXT)
            for yy in (0.10, 0.90):
                p.d.rectangle([x + w * 0.38, y + h * yy - 0.0030 * k, x + w * 0.62, y + h * yy + 0.0030 * k], outline=FRM, width=int(fr)); p.text('MK 108', x + w * 0.5, y + h * yy, 0.0025 * k, TXT)
        elif st == 'trimscale':
            p.d.rounded_rectangle([x + w * 0.14, y + h * 0.18, x + w * 0.86, y + h * 0.82], 0.002 * k, fill=(16, 16, 16), outline=(92, 90, 80), width=int(fr))
            for i in range(9):
                xx = x + w * (0.22 + 0.07 * i); p.d.rectangle([xx - 0.0007 * k, y + h * 0.30, xx + 0.0007 * k, y + h * 0.70], fill=(196, 176, 96) if i != 4 else (176, 48, 30))
        elif st == 'lampplate':
            for i, (t, th) in enumerate(d['lines']):
                p.text(t, x + w / 2 + (i - 1) * 0.021 * k, y + h * 0.10, th * k, TXT)
            p.text('Aus', x + w / 2 - 0.0305 * k, y + h * 0.30, 0.0026 * k, TXT); p.text('Ein', x + w / 2 - 0.0305 * k, y + h * 0.70, 0.0026 * k, TXT); p.text('Fahrwerk', x + w / 2, y + h * 0.93, 0.0030 * k, TXT)
        elif st == 'freqdial':
            cx, cy = x + w / 2, y + h / 2
            for a in range(-120, 121, 12):
                p.line([pol(cx, cy, 0.0208 * k, a), pol(cx, cy, (0.0238 if a % 24 == 0 else 0.0228) * k, a)], 0.0006 * k, TXT)
        elif st == 'selector':
            cx, cy = x + w / 2, y + h / 2; p.ring(cx, cy, 0.0165 * k, 0.0006 * k, 0, 360, (90, 90, 86))
            for a, t in ((0, 'I'), (90, 'II'), (180, 'III'), (270, '0')):
                px, py = pol(cx, cy, 0.0190 * k, a); p.text(t, px, py, 0.0032 * k, TXT)
        elif st == 'bluebox':
            block(d['lines'], x + w * 0.10, y + h * 0.70, w * 0.8, h * 0.24, TXT); p.text('Aus', x + w * 0.80, y + h * 0.16, 0.0030 * k, TXT); rim((52, 68, 88), 0.0015)
        elif st == 'sector':
            cx, cy = x + w / 2, y + h / 2; p.d.rectangle(full, fill=(100, 106, 114)); p.disc(cx, cy, 0.0165 * k, (196, 194, 184)); p.d.pieslice([cx - 0.0165 * k, cy - 0.0165 * k, cx + 0.0165 * k, cy + 0.0165 * k], 100, 190, fill=(150, 40, 28)); p.disc(cx, cy, 0.0095 * k, (90, 95, 102))
        elif st == 'terminal':
            for i in range(11):
                xx = x + w * (0.06 + 0.088 * i); p.d.rectangle([xx - 0.0026 * k, y + h * 0.12, xx + 0.0026 * k, y + h * 0.52], fill=(122, 122, 120)); p.disc(xx, y + h * 0.32, 0.0015 * k, (46, 46, 47))
            p.d.rectangle([x + w * 0.02, y + h * 0.64, x + w * 0.98, y + h * 0.92], fill=(150, 148, 138))
        elif st in ('screw', 'hex'):
            cx, cy, r = x + w / 2, y + h / 2, w / 2
            for j in range(10):
                c = int((112 if st == 'screw' else 118) + 5 * j); p.disc(cx - r * 0.02 * j, cy - r * 0.02 * j, r * (0.95 - 0.07 * j), (c, c, c + 1))
            if st == 'screw':
                p.line([(cx - r * 0.72, cy), (cx + r * 0.72, cy)], r * 0.17, (30, 30, 31)); p.line([(cx - r * 0.70, cy + r * 0.10), (cx + r * 0.70, cy + r * 0.10)], r * 0.035, (186, 186, 184))
            else:
                p.disc(cx, cy, r * 0.42, (138, 139, 141)); p.ring(cx, cy, r * 0.44, r * 0.05, 0, 360, (70, 71, 73))
    im = im.resize((DC.SHEET,) * 2, Image.LANCZOS)
    # handling marks: soft grime + small nicks (one multiply layer, deterministic)
    m = Image.new('L', (DC.SHEET,) * 2, 255); q = ImageDraw.Draw(m)
    for _ in range(5200):
        x, y = rnd.uniform(0, DC.SHEET), rnd.uniform(0, DC.SHEET); r = rnd.uniform(0.5, 3.0); q.ellipse([x - r, y - r, x + r * rnd.uniform(1, 3), y + r], fill=rnd.randint(170, 235))
    m = m.filter(ImageFilter.GaussianBlur(1.1)); im = Image.composite(im, Image.new('RGB', im.size, (58, 54, 48)), m); im.save(os.path.join(OUT, 'me262_ck_decals.png'), optimize=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); gauges(); decals(); glass(); print('[me262 art] wrote me262_gauges.png + me262_ck_decals.png to', OUT)
