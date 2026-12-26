"""Me 262 HUD weapon icons (round R2, design 6.1 / 6.2 / 10: own icons drawn from OUR weapon dimensions, never a recycled stock icon).

Stock format (assets/ui/a6m2_icon_*.png, lf40_icon_30mm.png): 512 x 256 RGBA, white line drawing on black, muzzle / nose to the LEFT,
the weapon ~0.93 of the width. Pure Python (PIL), drawn at 4x and box-downsampled; no Blender needed.
  r4m    the R4M rocket of ME262Build.R4MMesh (me262_spec.R4M_ROCKET: 812 mm x 55 mm, ogive nose, 8 fins open, fin span 242 mm)
  mk108  the MK 108 cannon side view (Inf, period photos as described in study/me262/history.md: short barrel with a muzzle
         sleeve, a long receiver with the recoil spring housing, a belt feed on top)

  R8 (me262_stores_spec, the same profiles the store generator revolves):
  pb2    Panzerblitz 2: 88 mm head under its ballistic cap, sleeve onto the 55 mm motor, fins open
  pb3    Panzerblitz 3: pointed cap over the 55 mm shaped charge, joint band, the R4M motor
  sc250 / sd250  the 250 kg bombs side view (body, tail cone, X fins seen as two, SC ring strut / SD box struts, lug)

  python blender/me262/make_weapon_icons_me262.py [--out assets/ui_me262] [--only pb2,pb3,sc250,sd250]
  (--only writes just those icons, so the shipped r4m / mk108 bytes stay as they are)
"""
import os, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S   # noqa: E402
import me262_stores_spec as SS_   # noqa: E402

W, H, SS = 512, 256, 4
LINE = 3 * SS


def canvas():
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 255))
    return im, ImageDraw.Draw(im)


def finish(im, path):
    im = im.resize((W, H), Image.LANCZOS)
    im.save(path)
    return path


def r4m(path):
    """side view, nose left. Units: metres -> pixels with the rocket + fins ~0.93 of the width."""
    L, D, FS = S.R4M_ROCKET['length'], S.R4M_ROCKET['dia'], S.R4M_ROCKET['fin_span']
    total = L + 0.02
    k = 0.93 * W * SS / total
    x0 = (W * SS - total * k) / 2; yc = H * SS / 2
    nose, fin_len = 0.13, 0.11
    r = D / 2
    im, d = canvas()
    def P(x, y): return (x0 + x * k, yc - y * k)
    # body outline: ogive nose (5 segments) + cylinder
    pts = []
    for i in range(6):
        t = i / 5.0; x = nose * t; y = r * (1 - (1 - t) ** 2)
        pts.append(P(x, y))
    pts += [P(L, r), P(L, -r)]
    for i in range(5, -1, -1):
        t = i / 5.0; x = nose * t; y = -r * (1 - (1 - t) ** 2)
        pts.append(P(x, y))
    d.line(pts + [pts[0]], fill='white', width=LINE, joint='curve')
    # fins (open): one above, one below, one seen edge-on (side), swept trapezoids
    for s in (1, -1):
        d.line([P(L - fin_len, s * r), P(L - 0.02, s * FS / 2), P(L + 0.01, s * FS / 2), P(L, s * r)], fill='white', width=LINE)
    d.line([P(L - fin_len, 0.004), P(L + 0.01, 0.004)], fill='white', width=LINE)
    # warhead / motor joint and the nozzle ring
    d.line([P(0.30, r), P(0.30, -r)], fill='white', width=LINE // 2)
    d.line([P(L - 0.005, r * 0.7), P(L - 0.005, -r * 0.7)], fill='white', width=LINE // 2)
    return finish(im, path)


def mk108(path):
    """side view, muzzle left; 1.06 m long gun (barrel 0.55, receiver 0.51)."""
    total = 1.06
    k = 0.93 * W * SS / total
    x0 = (W * SS - total * k) / 2; yc = H * SS / 2 + 10 * SS
    def P(x, y): return (x0 + x * k, yc - y * k)
    im, d = canvas()
    def rect(xa, xb, ya, yb, w=LINE):
        d.line([P(xa, ya), P(xb, ya), P(xb, yb), P(xa, yb), P(xa, ya)], fill='white', width=w)
    rect(0.00, 0.07, 0.030, -0.030)            # muzzle sleeve
    rect(0.07, 0.55, 0.018, -0.018)            # barrel
    rect(0.40, 0.55, 0.040, -0.040, LINE // 2)  # barrel jacket
    rect(0.55, 1.06, 0.075, -0.075)            # receiver
    rect(0.62, 0.86, 0.125, 0.075)             # belt feed on top
    rect(0.90, 1.06, -0.075, -0.115, LINE // 2)  # rear mount lug
    for x in (0.70, 0.78, 0.94):
        d.line([P(x, 0.075), P(x, -0.075)], fill='white', width=LINE // 2)
    return finish(im, path)


def _outline(d, P, prof, w=LINE):
    """closed side outline of a body of revolution given as (from nose, radius) points"""
    top = [P(x, r) for x, r in prof]; bot = [P(x, -r) for x, r in reversed(prof)]
    d.line(top + bot + [top[0]], fill='white', width=w, joint='curve')


def rocket_icon(key, path):
    """side view, nose left, fins open: the rocket's own profile from me262_stores_spec.PROFILES"""
    R = SS_.ROCKETS[key]; L = R['length']; FS = SS_.MOTOR['fin_span']; fin_len = SS_.MOTOR['fin_chord']
    total = L + 0.02
    k = 0.93 * W * SS / total
    x0 = (W * SS - total * k) / 2; yc = H * SS / 2
    def P(x, y): return (x0 + x * k, yc - y * k)
    im, d = canvas()
    prof = []
    for _, seg in SS_.PROFILES[key]:
        for pt in seg:
            if not prof or pt != prof[-1]:
                prof.append(pt)
    _outline(d, P, prof)
    for name, seg in SS_.PROFILES[key][1:]:          # segment joints (cap / head / sleeve / motor)
        x, r = seg[0]
        d.line([P(x, r), P(x, -r)], fill='white', width=LINE // 2)
    rm = SS_.MOTOR['dia'] / 2
    for sg in (1, -1):
        d.line([P(L - fin_len, sg * rm), P(L - 0.02, sg * FS / 2), P(L + 0.01, sg * FS / 2), P(L, sg * rm)], fill='white', width=LINE)
    d.line([P(L - fin_len, 0.004), P(L + 0.01, 0.004)], fill='white', width=LINE)
    return finish(im, path)


def bomb_icon(key, path):
    """side view, nose left: body shell, tail cone, two of the X fins, struts, suspension lug"""
    B = SS_.BOMBS[key]; L = B['length']; span = B['tail_span'] / 2 * 0.7071   # X fins seen from the side
    total = L + 0.02
    k = 0.93 * W * SS / total
    x0 = (W * SS - total * k) / 2; yc = H * SS / 2 + 4 * SS
    def P(x, y): return (x0 + x * k, yc - y * k)
    im, d = canvas()
    prof = SS_.bomb_profile(key)
    _outline(d, P, prof)
    xs = SS_.BOMB_SHAPE[key]['body']                                           # tail-cone seam
    rs = SS_.bomb_radius_at(key, xs)
    d.line([P(xs, rs), P(xs, -rs)], fill='white', width=LINE // 2)
    f = SS_.FINS[key]
    for sg in (1, -1):
        r0 = SS_.bomb_radius_at(key, f['root'][0]) * 0.7071
        d.line([P(f['root'][0], sg * r0), P(f['tip'][0], sg * span), P(f['tip'][1], sg * span), P(f['root'][1], sg * 0.048)], fill='white', width=LINE)
    st = SS_.STRUTS[key]; h = st['rad'] * span; w = st.get('w', SS_.STRUT_W) / 2   # strut strips seen from the side (r8b; r8e-art: SD 250 40 mm)
    for sg in (1, -1):
        d.rectangle([P(st['d'] - w, sg * h + 0.006), P(st['d'] + w, sg * h - 0.006)], outline='white', width=LINE // 2)
    x = B['lug']                                                               # suspension lug on top
    r = 0.184
    d.line([P(x - 0.03, r), P(x - 0.02, r + 0.026), P(x + 0.02, r + 0.026), P(x + 0.03, r)], fill='white', width=LINE // 2)
    fz = SS_.FUZE[key]                                                         # fuze pocket
    d.ellipse([P(fz - 0.02, 0.02), P(fz + 0.02, -0.02)], outline='white', width=LINE // 2)
    return finish(im, path)


if __name__ == '__main__':
    argv = sys.argv[1:]
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(HERE, '..', '..', 'assets', 'ui_me262')
    os.makedirs(out, exist_ok=True)
    jobs = {'r4m': lambda p: r4m(p), 'mk108': lambda p: mk108(p),
            'pb2': lambda p: rocket_icon('pb2', p), 'pb3': lambda p: rocket_icon('pb3', p),
            'sc250': lambda p: bomb_icon('sc250', p), 'sd250': lambda p: bomb_icon('sd250', p)}
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else list(jobs)
    for key in only:
        f = jobs[key](os.path.join(out, f'me262_icon_{key}.png'))
        print('[icons] wrote', os.path.normpath(f))
