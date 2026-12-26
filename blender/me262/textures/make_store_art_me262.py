"""Me 262 R8: the paint of the two 250 kg bombs (our own art, drawn here; no photo or game texture is read).

One 1024 x 1024 RGBA texture per bomb, laid out for the UVs of blender/me262/build_me262_stores.py:
  u (x, 0..1) = angle round the bomb from its top (+z) toward its right side (+x); v (up, 0..0.90) = along the length, tail end -> nose;
  v > 0.92 = plain patches for the fins / struts / lug (left half body colour, right half the first stripe colour).
Paint (docs/me262_r8_history.md 3): SC 250 field grey with yellow stripes on the tail cone, SD 250 dark green with red and blue stripes
on the tail cone (short lengthwise stripes between the fins; fins, struts and lug in the body colour);
stencil = the type name in a small condensed stencil + one data line (filling code), once on each side, turned so it reads upright from
that side (r8c). No insignia and no other markings.
The stencil font is the DIN-style Bahnschrift of the user's Windows install, used only to rasterise the two words (Arial Bold if absent);
no font file is copied.

  python blender/me262/textures/make_store_art_me262.py [--out assets/textures_me262]
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import me262_stores_spec as SS   # noqa: E402

N = SS.TEX['size']
BODY_V = SS.TEX['body_v']


def font(px):
    for f, var in ((r'C:\Windows\Fonts\bahnschrift.ttf', b'SemiBold Condensed'), (r'C:\Windows\Fonts\arialbd.ttf', None)):
        if os.path.exists(f):
            ft = ImageFont.truetype(f, px)
            if var:
                try:
                    ft.set_variation_by_name(var)
                except Exception:
                    pass
            return ft
    return ImageFont.load_default()


def col(rgb, a=255):
    return tuple(int(round(c * 255)) for c in rgb) + (a,)


def row_of(v):
    """texture v (0 bottom .. 1 top) -> image row"""
    return int(round((1.0 - v) * N))


def v_of(from_nose, length):
    """distance from the nose -> texture v (nose = BODY_V, tail end = 0)"""
    return BODY_V * (1.0 - from_nose / length)


def paint(key, out_dir):
    b = SS.BOMBS[key]
    L = b['length']
    im = Image.new('RGBA', (N, N), col(b['base']))
    d = ImageDraw.Draw(im)
    # subtle weathering: a soft darker band along the bottom (u 0.5) and lighter top, drawn as columns (u = column)
    shade = Image.new('L', (N, N), 0)
    sd = ImageDraw.Draw(shade)
    for x in range(N):
        u = x / N
        t = abs(u - 0.5) * 2.0                     # 0 bottom .. 1 top
        sd.line([(x, row_of(BODY_V)), (x, N)], fill=int(18 * (1.0 - t)))
    im = Image.composite(Image.new('RGBA', (N, N), (0, 0, 0, 255)), im, shade)
    d = ImageDraw.Draw(im)
    # tail stripes (r8a review fix 4): short lengthwise stripes on the tail cone between the fins (fins at 45 deg -> stripes at u 0, 0.25,
    # 0.5, 0.75), constant painted width (the u-width grows as the cone narrows), in the class colour(s): SC 250 four yellow, SD 250 red /
    # blue alternating. Nothing on the body: no ring, no lengthwise line (r8a had both).
    import math
    St = SS.STRIPES
    d0 = SS.BOMB_SHAPE[key]['body'] + St['from_cone']; d1 = min(L - 0.05, d0 + St['length'])
    for k in range(4):
        c = b['stripes'][k % len(b['stripes'])]
        left, right = [], []
        for i in range(21):
            dd = d0 + (d1 - d0) * i / 20
            du = St['width'] / (2 * math.pi * max(SS.bomb_radius_at(key, dd), 0.02)) / 2
            yv = row_of(v_of(dd, L))
            left.append(((k * 0.25 - du) * N, yv)); right.append(((k * 0.25 + du) * N, yv))
        poly = left + list(reversed(right))
        for off in (0, N, -N):                                  # wrap u = 0
            d.polygon([(x + off, y) for x, y in poly], fill=col(c))
    # stencil (r8c review fix 5): a SMALL condensed DIN-style stencil (letter height STENCIL['main_mm'], Bahnschrift SemiBold Condensed) and
    # one smaller data line under it (the filling code, STENCIL['data']), on the right (u 0.25) and left (u 0.75) sides. The texture's
    # texels are not square on the bomb (u: 2 pi R / N per px round, v: L / BODY_V / N per px along), so the rotated tile is squeezed along
    # v by that ratio (r8b drew the condensed face without it: on the bomb it came out 1.6 x too wide, "Arial-like").
    import math
    R = b['dia'] / 2.0
    mm_u = 2 * math.pi * R / N * 1000.0                 # mm per texel round the bomb (the letter-height direction after rotation)
    mm_v = L / BODY_V / N * 1000.0                      # mm per texel along the bomb (the text direction)
    ST = SS.STENCIL

    def tile_of(txt, mm, alpha):
        ft = font(max(8, int(round(mm / mm_u / 0.72))))   # cap height ~ 0.72 em
        bb = ft.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        t = Image.new('RGBA', (tw + 6, th + 6), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((3 - bb[0], 3 - bb[1]), txt, font=ft, fill=(16, 16, 14, alpha))
        return t.filter(ImageFilter.GaussianBlur(0.5))
    main_t = tile_of(b['stencil'], ST['main_mm'], 225); data_t = tile_of(ST['data'][key], ST['data_mm'], 200)
    gap = int(round(ST['line_gap_mm'] / mm_u))
    block = Image.new('RGBA', (max(main_t.width, data_t.width), main_t.height + gap + data_t.height), (0, 0, 0, 0))
    block.alpha_composite(main_t, ((block.width - main_t.width) // 2, 0)); block.alpha_composite(data_t, ((block.width - data_t.width) // 2, main_t.height + gap))
    span = block.width * mm_v / 1000.0                  # text length along the bomb (m), after the squeeze
    c_m = 0.50 * b['body']
    fz = SS.FUZE.get(key)
    if fz is not None and fz > 0.3 and abs(fz - c_m) < span / 2 + 0.05:   # clear of a side fuze pocket (SC 250 at 0.70 m)
        c_m = fz - span / 2 - 0.06
    vc = v_of(c_m, L)
    for u, rot in ((0.25, 90), (0.75, -90)):
        t = block.rotate(rot, expand=True)
        t = t.resize((t.width, max(1, int(round(t.height * mm_u / mm_v)))), Image.LANCZOS)   # squeeze along v (text direction)
        cx, cy = int(u * N), row_of(vc)
        im.alpha_composite(t, (cx - t.width // 2, cy - t.height // 2))
    # plain patches (v > 0.92): body colour left half (fins, struts, lug, fuze caps), first stripe colour right half (unused since r8b)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, N // 2 - 1, row_of(0.92)], fill=col(b['base']))
    d.rectangle([N // 2, 0, N, row_of(0.92)], fill=col(b['stripes'][0]))
    tone = SS.STRUTS[key].get('tone')                   # r8e-art fix 3: a darker strut patch (u 0.75-1.0) where the spec asks for one
    if tone:
        d.rectangle([3 * N // 4, 0, N, row_of(0.92)], fill=col(tuple(c * tone for c in b['base'])))
    p = os.path.join(out_dir, f'me262_store_{key}.png')
    im.save(p)
    return p


if __name__ == '__main__':
    argv = sys.argv[1:]
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(HERE, '..', '..', '..', 'assets', 'textures_me262')
    os.makedirs(out, exist_ok=True)
    for k in SS.BOMBS:
        print('[store art] wrote', os.path.normpath(paint(k, out)))
