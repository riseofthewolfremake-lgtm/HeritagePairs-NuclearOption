"""Me 262 R4 cockpit dial atlas (plain Python: PIL + numpy; no system font). Our own period Luftwaffe-style faces: black faces, white
ticks and numerals, German labels, all lettering rasterised from OUR stroke font (the 4 x 6 grid glyph table of
blender/v2/textures/tex_lib.py, read as data with ast, plus the German extras below: umlauts, degree, superscript two); design 5 /
A6M2 risk 13 (no font licence question). Scales, zero marks and sweeps come from blender/me262/me262_ck_layout.py (DIALS, SCALES,
tick_angle), so a needle moved by the plugin's value -> angle map (ME262Math) lands on the painted value.

  python blender/me262/textures/make_cockpit_art_me262.py [--out assets/textures_me262]

Writes me262_gauges.png (2048, 8 x 8 cells of 256 px, layout me262_ck_layout.GAUGE_CELLS; row 0 = the BOTTOM of the image, v = 0).
Drawn at 2x and reduced (anti-aliasing).
"""
import os, sys, math, ast
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..'))
import me262_ck_layout as L

argv = sys.argv[1:]
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'textures_me262')
SS = 2                                   # supersampling
N, G = L.GAUGE_N * SS, L.GAUGE_GRID
CELL = N // G
WHITE = (232, 230, 218)
FACE = (14, 14, 14)
GREY = (150, 150, 142)
RED = (175, 32, 24)


# ------------------------------------------------------------------------------------------------ our stroke font
def _glyphs():
    src = open(os.path.join(ROOT, 'blender', 'v2', 'textures', 'tex_lib.py'), encoding='utf-8').read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == '_G' for t in node.targets):
            g = ast.literal_eval(node.value)
            break
    else:
        raise RuntimeError('stroke font table _G not found in tex_lib.py')
    dots = ['1,7.0 1,7.4', '3,7.0 3,7.4']
    g.update({'Ä': g['A'] + dots, 'Ö': g['O'] + dots, 'Ü': g['U'] + dots,
              '°': ['1,5 1.6,6 2.4,6 3,5 2.4,4 1.6,4 1,5'], '²': ['2.4,6.4 3.2,7.2 4,6.4 2.4,4.6 4,4.6'],
              ',': ['2,0 1.6,-0.8'], '(': ['3,6 2,5 2,1 3,0'], ')': ['1,6 2,5 2,1 1,0'], '+': ['2,1.5 2,4.5', '0.5,3 3.5,3'],
              'X': g['X']})
    return g


GLYPHS = _glyphs()


def text_segs(text, h, adv=5.6):
    u = h / 6.0
    segs, x = [], 0.0
    for ch in text.upper():
        for stroke in GLYPHS.get(ch, []):
            pts = [tuple(float(c) for c in p.split(',')) for p in stroke.split()]
            segs += [((x + a[0]) * u, a[1] * u, (x + b[0]) * u, b[1] * u) for a, b in zip(pts[:-1], pts[1:])]
        x += adv
    w = (x - (adv - 4)) * u if text else 0.0
    return segs, w


def draw_text(d, text, cx, cy, h, col=WHITE, width=None, rot=0.0):
    """centred text at (cx, cy) (image px, y down), cap height h px, rotated rot deg clockwise."""
    segs, w = text_segs(text, h)
    width = width or max(2, int(h * 0.15))
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    for x0, y0, x1, y1 in segs:
        a = (x0 - w / 2, -(y0 - h / 2)); b = (x1 - w / 2, -(y1 - h / 2))
        pa = (cx + a[0] * ca - a[1] * sa, cy + a[0] * sa + a[1] * ca)
        pb = (cx + b[0] * ca - b[1] * sa, cy + b[0] * sa + b[1] * ca)
        d.line([pa, pb], fill=col, width=width)
        for p in (pa, pb):
            d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=col)


# ------------------------------------------------------------------------------------------------ geometry helpers
def region_box(region):
    c, r, s = L.GAUGE_CELLS[region]
    x0 = c * CELL
    y1 = N - r * CELL
    return x0, y1 - s * CELL, x0 + s * CELL, y1


def disc_geom(region):
    x0, y0, x1, y1 = region_box(region)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return cx, cy, (x1 - x0) / 2 * 0.96


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def face(d, region, fill=FACE):
    cx, cy, R = disc_geom(region)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=fill)
    return cx, cy, R


def tick(d, cx, cy, R, a, major, w_major=0.035, w_minor=0.016):
    d.line([polar(cx, cy, R * (0.76 if major else 0.85), a), polar(cx, cy, R * 0.94, a)], fill=WHITE,
           width=max(2, int(R * (w_major if major else w_minor))))


def scale_face(d, region, key, zero, majors, minor, fmt, title='', unit='', num_r=0.58, num_h=0.15):
    cx, cy, R = face(d, region)
    s = L.SCALES[key]
    v = s['v0']
    while v <= s['v1'] + 1e-6:
        is_major = any(abs(v - m) < 1e-6 for m in majors)
        tick(d, cx, cy, R, L.tick_angle(key, v, zero), is_major)
        v += minor
    for m in majors:
        tick(d, cx, cy, R, L.tick_angle(key, m, zero), True)
        t = fmt(m)
        if t:
            px, py = polar(cx, cy, R * num_r, L.tick_angle(key, m, zero))
            draw_text(d, t, px, py, R * num_h)
    if title:
        draw_text(d, title, cx, cy + R * 0.30, R * 0.085, GREY)
    if unit:
        draw_text(d, unit, cx, cy - R * 0.28, R * 0.085, GREY)
    return cx, cy, R


def plate(d, region, fill):
    x0, y0, x1, y1 = region_box(region)
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=fill)
    return x0, y0, x1, y1


def main():
    os.makedirs(OUT, exist_ok=True)
    img = Image.new('RGB', (N, N), (26, 26, 25))
    d = ImageDraw.Draw(img)
    D = L.DIALS
    # flight group
    cx, cy, R = scale_face(d, 'asi', 'asi', D['asi']['zero'], list(range(100, 901, 100)), 50, lambda v: str(v // 100), 'FAHRT', 'KM/H X 100')
    cx, cy, R = scale_face(d, 'alt', 'alt', 0, list(range(0, 10)), 0.2, lambda v: str(int(v)), 'HÖHE', 'KM')
    cx, cy, R = face(d, 'vsi')
    for k in range(-30, 31, 5):
        tick(d, cx, cy, R, L.tick_angle('vsi', k, D['vsi']['zero']), k % 10 == 0)
        if k % 10 == 0:
            px, py = polar(cx, cy, R * 0.58, L.tick_angle('vsi', k, D['vsi']['zero']))
            draw_text(d, str(abs(k)), px, py, R * 0.15)
    draw_text(d, 'STEIGEN', cx + R * 0.02, cy - R * 0.22, R * 0.062, GREY)
    draw_text(d, 'SINKEN', cx + R * 0.02, cy + R * 0.24, R * 0.062, GREY)
    draw_text(d, 'M/S', cx + R * 0.10, cy, R * 0.08, GREY)
    # turn and slip (Wendezeiger): centre index + one-needle-width marks, ball tube at the bottom
    cx, cy, R = face(d, 'turn')
    for a, big in ((0, True), (-12, False), (12, False), (-24, False), (24, False)):
        tick(d, cx, cy, R, a, big, 0.05, 0.03)
    ball_r = R * 0.62
    d.arc([cx - ball_r - R * 0.07, cy - ball_r - R * 0.07, cx + ball_r + R * 0.07, cy + ball_r + R * 0.07], 62, 118,
          fill=(60, 60, 58), width=int(R * 0.14))
    for a in (-8, 8):
        px, py = polar(cx, cy, ball_r, 180 + a)
        d.line([(px, py - R * 0.09), (px, py + R * 0.09)], fill=WHITE, width=max(2, int(R * 0.02)))
    draw_text(d, 'L', cx - R * 0.55, cy - R * 0.15, R * 0.12)
    draw_text(d, 'R', cx + R * 0.55, cy - R * 0.15, R * 0.12)
    draw_text(d, 'WENDEZEIGER', cx, cy + R * 0.22, R * 0.07, GREY)
    # repeater compass card (rotates; values clockwise, N up at rest; the plugin turns it by -heading) and its fixed face
    cx, cy, R = face(d, 'compass_card', (20, 20, 19))
    for k in range(0, 360, 5):
        tick(d, cx, cy, R, k, k % 30 == 0, 0.03, 0.012)
    for k in range(0, 360, 30):
        lab = {0: 'N', 90: 'O', 180: 'S', 270: 'W'}.get(k, str(k // 10))
        px, py = polar(cx, cy, R * 0.60, k)
        draw_text(d, lab, px, py, R * (0.17 if k % 90 == 0 else 0.12), WHITE if k % 90 else (235, 225, 170), rot=k)
    cx, cy, R = face(d, 'compass_face')
    d.ellipse([cx - R * 0.95, cy - R * 0.95, cx + R * 0.95, cy + R * 0.95], outline=GREY, width=int(R * 0.03))
    # AFN 2 homing: vertical needle, +-60 deg marks
    cx, cy, R = face(d, 'afn2')
    for a in range(-60, 61, 15):
        tick(d, cx, cy, R, a, a % 30 == 0)
    draw_text(d, 'L', cx - R * 0.55, cy - R * 0.35, R * 0.16)
    draw_text(d, 'R', cx + R * 0.55, cy - R * 0.35, R * 0.16)
    draw_text(d, 'AFN 2', cx, cy + R * 0.40, R * 0.12, GREY)
    # clock
    cx, cy, R = face(d, 'clock')
    for k in range(60):
        tick(d, cx, cy, R, k * 6, k % 5 == 0)
    for h in range(1, 13):
        px, py = polar(cx, cy, R * 0.60, h * 30)
        draw_text(d, str(h), px, py, R * 0.15)
    draw_text(d, 'UHR', cx, cy + R * 0.32, R * 0.10, GREY)
    scale_face(d, 'flap', 'flap', D['flap']['zero'], [0, 20, 40, 60], 10, lambda v: str(v), 'KLAPPEN', 'GRAD')
    # engine group
    scale_face(d, 'rpm', 'rpm', D['rpm_L']['zero'], [0, 2000, 4000, 6000, 8000, 10000], 500, lambda v: str(v // 1000), 'DREHZAHL', 'U/MIN X 1000')
    cx, cy, R = disc_geom('rpm')
    a0, a1 = L.tick_angle('rpm', 8000, D['rpm_L']['zero']), L.tick_angle('rpm', 8700, D['rpm_L']['zero'])
    d.arc([cx - R * 0.90, cy - R * 0.90, cx + R * 0.90, cy + R * 0.90], a0 - 90, a1 - 90, fill=(40, 140, 60), width=int(R * 0.08))
    scale_face(d, 'gas', 'gas', D['gas_L']['zero'], [200, 400, 600, 800], 50, lambda v: str(v // 100), 'GASTEMP.', '°C X 100')
    cx, cy, R = disc_geom('gas')
    a0, a1 = L.tick_angle('gas', 650, D['gas_L']['zero']), L.tick_angle('gas', 800, D['gas_L']['zero'])
    d.arc([cx - R * 0.90, cy - R * 0.90, cx + R * 0.90, cy + R * 0.90], a0 - 90, a1 - 90, fill=RED, width=int(R * 0.08))
    scale_face(d, 'fuel', 'fuel', D['fuel_front']['zero'], [0, 300, 600, 900], 100, lambda v: str(v), 'KRAFTSTOFF', 'LTR', num_h=0.13)
    scale_face(d, 'fuelp', 'fuelp', D['fuelp_L']['zero'], [0, 2, 4, 6, 8, 10], 1, lambda v: str(v), 'KST.', 'KG/CM²', num_h=0.17)
    scale_face(d, 'oilp', 'oilp', D['oilp_L']['zero'], [0, 2, 4, 6, 8, 10], 1, lambda v: str(v), 'ÖL', 'KG/CM²', num_h=0.17)
    # needles (cream white), hub, ball, lamps
    x0, y0, x1, y1 = plate(d, 'needle', (236, 233, 218))
    plate(d, 'needle_short', (236, 233, 218))
    plate(d, 'hub', (30, 30, 30))
    plate(d, 'ball', (10, 10, 10))
    plate(d, 'black', (12, 12, 12))
    for reg, base, hi in (('lamp_red', (95, 12, 8), (170, 60, 50)), ('lamp_green', (12, 62, 22), (70, 130, 80))):
        cx, cy, R = face(d, reg, base)
        d.ellipse([cx - R * 0.45, cy - R * 0.55, cx - R * 0.05, cy - R * 0.20], fill=hi)
    x0, y0, x1, y1 = plate(d, 'placard', (200, 194, 172))
    draw_text(d, 'ME 262 A-1A', (x0 + x1) / 2, y0 + (y1 - y0) * 0.25, (y1 - y0) * 0.08, (25, 25, 22))
    draw_text(d, 'J 2 / 1.000 L', (x0 + x1) / 2, y0 + (y1 - y0) * 0.55, (y1 - y0) * 0.07, (25, 25, 22))
    x0, y0, x1, y1 = plate(d, 'switchplate', (20, 20, 19))
    draw_text(d, 'EIN', (x0 + x1) / 2, y0 + (y1 - y0) * 0.25, (y1 - y0) * 0.10)
    draw_text(d, 'AUS', (x0 + x1) / 2, y0 + (y1 - y0) * 0.75, (y1 - y0) * 0.10)
    if 'gasp' in L.GAUGE_CELLS:     # R4a: Jumo 004 gas-pressure face in the former plain 'label' cell
        scale_face(d, 'gasp', 'gasp', D['gasp_L']['zero'], [0, 1, 2, 3, 4], 0.5, lambda v: str(int(v)), 'GASDRUCK', 'KG/CM²', num_h=0.17)
    else:
        plate(d, 'label', (20, 20, 19))
    # FuG 16ZY control box face (u along y, v along -x on the console top; drawn upright in the cell)
    x0, y0, x1, y1 = plate(d, 'radio', (34, 35, 34))
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.04, y0 + h * 0.04, x1 - w * 0.04, y1 - h * 0.04], outline=GREY, width=int(w * 0.01))
    draw_text(d, 'FUG 16 ZY', x0 + w * 0.5, y0 + h * 0.14, h * 0.06)
    for k, (lab, kx) in enumerate((('KANAL', 0.25), ('LAUTST.', 0.5), ('ABST.', 0.75))):
        cx, cy = x0 + w * kx, y0 + h * 0.48
        d.ellipse([cx - w * 0.09, cy - w * 0.09, cx + w * 0.09, cy + w * 0.09], fill=(12, 12, 12), outline=GREY, width=int(w * 0.008))
        d.line([(cx, cy), (cx, cy - w * 0.08)], fill=WHITE, width=int(w * 0.012))
        draw_text(d, lab, cx, cy + h * 0.17, h * 0.032)
    for k, lab in enumerate(('I', 'II', 'III', 'IV')):
        draw_text(d, lab, x0 + w * (0.2 + 0.2 * k), y0 + h * 0.84, h * 0.05)
    # title plates (labels strip): black plates, white German titles, in DIALS order (me262_ck_layout.title_uv)
    c, r, s = L.GAUGE_CELLS['labels_strip']
    for i, t in enumerate(L.TITLES):
        col, row = i % 4, i // 4
        cw = s * CELL / 4.0; rh = 2.0 * CELL / L.TITLE_ROWS
        px0 = c * CELL + col * cw; py1 = N - r * CELL - (L.TITLE_ROWS - 1 - row) * rh; py0 = py1 - rh
        d.rectangle([px0 + cw * 0.04, py0 + rh * 0.08, px0 + cw * 0.96, py1 - rh * 0.08], fill=(18, 18, 17))
        draw_text(d, t, px0 + cw / 2, (py0 + py1) / 2, min(rh * 0.34, cw * 0.84 / max(1, len(t)) / 0.93))
    out = img.resize((L.GAUGE_N, L.GAUGE_N), Image.LANCZOS)
    p = os.path.join(OUT, 'me262_gauges.png')
    out.save(p)
    print('[me262 art] wrote', p, out.size)


if __name__ == '__main__':
    main()
