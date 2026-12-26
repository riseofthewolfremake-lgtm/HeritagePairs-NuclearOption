"""FI-44 ENG2 engine atlas (2026-12-24): paints assets/textures_fi44/fi44_engine_b / _n / _m / _ao.png (2048 x 1024) for the material fi44_engine
(fan, nozzle, liner, mixer, turbine, exhaust cone, aft band) and fi44_fan_b.png (1024 x 1024 RGBA: the two blurred fan layers). Procedural, own art, no source images. Layout: fi44_engine2.ATLAS.

  python blender/fi44/build_textures_fi44_engine.py [--out <dir>]

_b sRGB base colour; _n tangent normal (OpenGL, from the painted height); _m R = metallic, A = smoothness (URP Lit); _ao occlusion.
Fixed seed: the same files every run.
"""
import os, sys, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'me262')]
import fi44_spec as F
import fi44_engine2 as E
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(HERE, '..', '..', 'assets', 'textures_fi44')
W, H = 2048, 1024
rng = np.random.default_rng(4426)
col = np.zeros((H, W, 3)) + (0.10, 0.095, 0.09)
hgt = np.zeros((H, W)); met = np.zeros((H, W)) + 0.4; smo = np.zeros((H, W)) + 0.3; ao = np.ones((H, W)) * 0.6
scale = np.ones((H, W))                                       # height gain (texel per metre differs little; kept 1)


def noise(h, w, fx, fy, seed=None):
    """periodic smooth noise, -1..1; fx / fy = feature size in px"""
    n = rng.standard_normal((h, w)); X = np.fft.rfft2(n)
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    n = np.fft.irfft2(X * np.exp(-2 * (math.pi ** 2) * ((kx * fx) ** 2 + (ky * fy) ** 2) * 0.18), s=(h, w))
    return n / (np.abs(n).max() + 1e-9)


def ramp(x, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(x, xs, [s[1][c] for s in stops]) for c in range(3)], -1)


def line(d, w):
    """1 on the line, 0 beyond w (px)"""
    return np.clip(1 - np.abs(d) / w, 0, 1)


def band(name):
    """(slices, u 0..1 across, v 0..1 up) of a rectangle; the painted area reaches 4 px past the edge (mip bleed)"""
    a, b, c, d = E.ATLAS[name]
    x0, x1, y0, y1 = int(round(a * W)), int(round(c * W)), int(round(b * H)), int(round(d * H))
    p = 0 if (a == 0 and c == 1) else 4
    x0p, x1p, y0p, y1p = max(0, x0 - p), min(W, x1 + p), max(0, y0 - 4), min(H, y1 + 4)
    X, Y = np.meshgrid((np.arange(x0p, x1p) + 0.5 - x0) / (x1 - x0), (np.arange(y0p, y1p) + 0.5 - y0) / (y1 - y0))
    return (slice(y0p, y1p), slice(x0p, x1p)), X if p == 0 else np.clip(X, 0, 1), np.clip(Y, 0, 1)


def put(s, c, h, m, r, a):
    col[s] = np.clip(c, 0, 1); hgt[s] = h; met[s] = np.clip(m, 0, 1); smo[s] = np.clip(r, 0, 1); ao[s] = np.clip(a, 0, 1)


def stations(prof):
    """y of the profile as a function of v (v = 1 at the start of the profile)"""
    t = E.arc(prof); ys = [p[0] for p in prof]
    return lambda v: np.interp(1 - v, t, ys)


def grain(sh, k=1.0):
    return k * (0.030 * noise(*sh, 60, 60) + 0.018 * noise(*sh, 2, 40) + 0.012 * noise(*sh, 3, 3))


def dots(u, n, d, r_px, wpx):
    """row of n round marks at distance field d (px from the row line)"""
    du = (np.mod(u * n, 1) - 0.5) / n * wpx
    return np.clip(1.2 - np.hypot(du, d) / r_px, 0, 1)


TI, STRAW, BRONZE, VIOLET, BLUE, GREY, SOOT = ((0.55, 0.54, 0.52), (0.57, 0.51, 0.42), (0.47, 0.39, 0.32), (0.39, 0.345, 0.365), (0.37, 0.39, 0.43),
                                              (0.42, 0.41, 0.40), (0.15, 0.14, 0.13))
NP = F.ENG2_PETALS

# ---- outer petals (u round, y from the profile): cool titanium at the collar, straw -> violet -> blue toward the hot lip
s, U, Vv = band('outer'); y = stations(F.ENG2_OUTER + F.ENG2_LIP)(Vv); sh = U.shape
px = lambda y0: (y - y0) / 0.20 * 205 * 1.0
t = np.mod(U * NP, 1.0); p = np.floor(U * NP).astype(int) % NP
per = rng.uniform(-1, 1, NP)[p]
c_ = 0.5 - 0.5 * np.cos(2 * math.pi * t)
heat = np.clip((-1.752 - y) / 0.100 + 0.07 * per + 0.10 * noise(*sh, 160, 30) - 0.10 * (c_ - 0.5), 0, 1.1)
c = ramp(heat, [(0, TI), (0.25, TI), (0.45, STRAW), (0.62, BRONZE), (0.75, VIOLET), (0.87, BLUE), (1.0, GREY), (1.1, (0.30, 0.29, 0.28))])
c = c * (1 + 0.05 * per + grain(sh, 1.2))[..., None]
dpet = np.minimum(t, 1 - t) / NP * W
seam = line(dpet, 3.0) * (y < -1.753)
stif = line((t - 0.5) / NP * W, 3.0) * (y < -1.768) * (y > -1.832)                         # centre stiffener bead
riv = dots(U, NP * 6, px(-1.7605), 2.6, W) + dots(U, NP * 6, px(-1.7665), 2.6, W) * 0
pair = sum(line(dpet - 9, 3.0) * (np.abs(np.mod((y + 1.765) / 0.0115, 1) - 0.5) < 0.16) for _ in (0,)) * (y < -1.765) * (y > -1.835)
streak = np.clip(noise(sh[0], sh[1], 5, 160), 0, 1) * np.clip((-1.765 - y) / 0.07, 0, 1)
c = c * (1 - 0.72 * seam - 0.30 * riv - 0.28 * pair)[..., None] * (1 + 0.07 * stif)[..., None] * (1 - 0.30 * streak)[..., None]
edge = np.clip((-1.8480 - y) / 0.004, 0, 1); c = c * (1 - edge[..., None]) + np.array((0.52, 0.49, 0.46)) * edge[..., None] * (1 + grain(sh))[..., None]
col_dark = np.clip((y + 1.7545) / 0.004, 0, 1)                                              # collar inside the nacelle lip: soot
c = c * (1 - 0.65 * col_dark)[..., None]
put(s, c, -1.6 * seam + 0.9 * riv + 0.9 * pair + 1.2 * stif + 0.12 * noise(*sh, 30, 30), 0.72 - 0.25 * streak, 0.47 - 0.12 * heat - 0.15 * streak + 0.05 * per - 0.2 * seam,
    1 - 0.65 * col_dark - 0.35 * seam)

# ---- liner: lip -> screech / cooling-hole rows -> dark forward end
s, U, Vv = band('liner'); y = stations([F.ENG2_LIP[-1]] + F.ENG2_LINER)(Vv); sh = U.shape
mmv = (y.max() - y.min()) / sh[0]                                                           # m per px
depth = np.clip((y + 1.850) / 0.36, 0, 1)
c = ramp(depth, [(0, (0.46, 0.42, 0.38)), (0.10, (0.42, 0.36, 0.30)), (0.30, (0.36, 0.31, 0.27)), (0.55, (0.27, 0.24, 0.215)), (1, (0.13, 0.12, 0.115))])
c = c * (1 + grain(sh, 1.6))[..., None] * (1 - 0.35 * np.clip(noise(sh[0], sh[1], 7, 200), 0, 1))[..., None]
row = (y + 1.835) / 0.0105; k = np.floor(row); hole = np.zeros(sh)
zone = (y > -1.832) & (y < -1.672)
du = (np.mod(U * 160 + 0.5 * np.mod(k, 2), 1) - 0.5) / 160 * W; dv = (np.mod(row, 1) - 0.5) * 0.0105 / mmv
hole = np.clip(1.5 - np.hypot(du, dv) / 2.4, 0, 1) * zone
t = np.mod(U * NP, 1.0); dpet = np.minimum(t, 1 - t) / NP * W
seam = line(dpet, 2.5) * (y < -1.70)
ringl = sum(line((y - q) / mmv, 2.2) for q in (-1.664, -1.600, -1.540)) + line((y + 1.838) / mmv, 2.0)
c = c * (1 - 0.70 * hole - 0.55 * seam - 0.45 * np.clip(ringl, 0, 1))[..., None]
put(s, c, -1.0 * hole - 1.2 * seam - 1.2 * np.clip(ringl, 0, 1), 0.55 - 0.25 * depth, 0.36 - 0.16 * depth - 0.2 * hole, (1.0 - 0.72 * depth ** 0.8) * (1 - 0.4 * hole))

# ---- titanium aft band: v 1 = front chamfer; the last ~40 % rolls round the lip
s, U, Vv = band('ring'); sh = U.shape; q = 1 - Vv; hpx = sh[0]
c = ramp(q, [(0, (0.50, 0.49, 0.47)), (0.45, TI), (0.62, (0.58, 0.53, 0.45)), (0.78, (0.42, 0.37, 0.33)), (1.0, (0.20, 0.185, 0.175))]) * (1 + grain(sh, 1.2))[..., None]
seg = line((np.mod(U * 8, 1) - 0.5) / 8 * W, 2.4) * (q < 0.62)
riv = dots(U, 96, (q - 0.10) * hpx, 2.4, W) + dots(U, 96, (q - 0.40) * hpx, 2.4, W)
c = c * (1 - 0.6 * seg - 0.32 * riv)[..., None] * (1 - 0.22 * np.clip(noise(sh[0], sh[1], 9, 90), 0, 1))[..., None]
put(s, c, -1.4 * seg + 0.8 * riv, 0.70, 0.48 - 0.2 * np.clip((q - 0.7) / 0.3, 0, 1), 1 - 0.7 * np.clip((q - 0.80) / 0.2, 0, 1))

# ---- exhaust cone
s, U, Vv = band('cone'); y = stations(F.ENG2_CONE)(Vv); sh = U.shape
tt = np.clip((-1.480 - y) / 0.3125, 0, 1)
c = ramp(tt + 0.05 * noise(*sh, 200, 25), [(0, (0.24, 0.21, 0.19)), (0.25, (0.33, 0.28, 0.23)), (0.50, (0.44, 0.37, 0.29)), (0.70, (0.42, 0.35, 0.34)), (0.85, (0.37, 0.37, 0.40)), (1, (0.40, 0.39, 0.38))])
c = c * (1 + grain(sh, 1.8))[..., None] * (1 - 0.30 * np.clip(noise(sh[0], sh[1], 10, 120), 0, 1))[..., None]
mm = 0.36 / sh[0]
rg = sum(line((y - a) / mm, 1.8) for a in (-1.575, -1.690)); sm = line((np.mod(U * 4, 1) - 0.5) / 4 * W, 3.0) * (y > -1.690)
riv = dots(U, 48, (y + 1.583) / mm, 2.2, W * 0.75) + dots(U, 36, (y + 1.683) / mm, 2.2, W * 0.45)
c = c * (1 - 0.5 * np.clip(rg, 0, 1) - 0.4 * sm - 0.35 * np.clip(riv, 0, 1))[..., None]
put(s, c, -1.2 * np.clip(rg, 0, 1) - 0.8 * sm + 0.7 * riv, 0.62, 0.40, 0.42 + 0.45 * tt)

# ---- mixer: v 1 .. 0.52 outside (bypass side, front -> edge), 0.48 .. 0 inside (edge -> front)
s, U, Vv = band('mixer'); sh = U.shape
q = np.where(Vv > 0.5, (1 - Vv) / 0.48, Vv / 0.48).clip(0, 1)
c = ramp(q, [(0, (0.16, 0.145, 0.135)), (0.45, (0.27, 0.235, 0.205)), (0.80, (0.40, 0.335, 0.27)), (1.0, (0.45, 0.40, 0.37))]) * (1 + grain(sh, 1.8))[..., None]
lob = np.cos(2 * math.pi * U * F.ENG2_MIXER['lobes'])
c = c * (1 + 0.10 * lob * q)[..., None]; ed = line((Vv - 0.5) * sh[0], 3.0)
c = c * (1 - ed[..., None]) + np.array((0.52, 0.48, 0.44)) * ed[..., None]
put(s, c, 0.15 * noise(*sh, 12, 12), 0.6, 0.34, 0.30 + 0.50 * q)

# ---- fan blade: u 0..0.5 suction side LE -> TE, 1 .. 0.5 pressure side; v = span
s, U, Vv = band('blade'); sh = U.shape; ch = np.where(U < 0.5, U / 0.5, (1 - U) / 0.5)
c = np.array((0.47, 0.48, 0.50)) * (0.50 + 0.50 * Vv ** 0.7)[..., None] * (1 + 0.5 * grain(sh) + 0.05 * (0.5 - ch))[..., None]
le = np.clip(1 - ch / 0.13, 0, 1) ** 0.5; le = np.where(ch < 0.13, 1.0, 0.0)
c = c * (1 - le[..., None]) + np.array((0.63, 0.635, 0.64)) * (0.62 + 0.38 * Vv)[..., None] * le[..., None]
put(s, c, 0.0 * U, 0.65, 0.52, 0.45 + 0.55 * Vv)
# ---- turbine blades / struts
s, U, Vv = band('turb'); sh = U.shape
put(s, np.array((0.42, 0.36, 0.30)) * (0.7 + 0.3 * np.cos(2 * math.pi * (U * 4 - 0.5)))[..., None] * (1 + grain(sh))[..., None], 0 * U, 0.65, 0.42, 0.42 + 0 * U)
s, U, Vv = band('strut'); sh = U.shape
put(s, np.array((0.32, 0.27, 0.225)) * (1.12 - 0.35 * U)[..., None] * (1 + grain(sh, 1.5))[..., None], 0 * U, 0.55, 0.36, 0.40 + 0 * U)
s, U, Vv = band('dark'); sh = U.shape
put(s, np.array((0.055, 0.050, 0.047)) * (1 + grain(sh))[..., None], 0 * U, 0.2, 0.15, 0.30 + 0 * U)


def polar(name):
    s, U, Vv = band(name); a = E.ATLAS[name]
    x, z = (U - 0.5) / 0.485, (Vv - 0.5) / 0.485
    return s, np.hypot(x, z), np.arctan2(z, x)


# ---- spinner with the painted spiral of a real turbofan (one arm: it shows that the fan turns). The arm ends at SP_END, ahead of the blade roots:
#      run out to the hub it showed between the leading edges as small white teeth (game test 2026-12-24)
HUB, LIT = np.array((0.085, 0.087, 0.092)), np.array((0.74, 0.74, 0.72))
SP_END, SP_TURNS = 0.56, 0.95
SP_R = lambda R: 2 * math.pi * SP_TURNS * np.clip(R / 0.58, 0, 1) ** 0.8


def spiral(R, A, soft=0.0):
    a = np.mod(A - SP_R(R), 2 * math.pi); k = max(soft, 0.004)
    w = 0.62 * np.clip(R / 0.30, 0.25, 1)
    return np.clip((w - np.minimum(a, 2 * math.pi - a)) * np.maximum(R, 0.05) * 60, 0, 1) * np.clip((R - 0.10) / k, 0, 1) * np.clip((SP_END - R) / k, 0, 1)


s, R, A = polar('spin'); arm = spiral(R, A)
c = HUB * (1 + 0.6 * grain(R.shape))[..., None] * (1 - arm[..., None]) + LIT * arm[..., None]
put(s, c, 0 * R, 0.15, 0.50, 0.75 + 0 * R)

# ---- the two blurred layers: their own sheet fi44_fan_b.png (RGBA, 1024 x 1024; layout fi44_engine2.fan_st: the fan_blur mesh UVs, scaled and shifted by
#      the two materials). Lower half = quick blur (idle), upper half = full power; left = disc, right = spinner.
#      The disc is lit by the dim light inside the duct (measured in the game: 0.2 .. 0.35 of the albedo, linear), so the smear has to be painted as light
#      silver to come out as silver grey; painted dark, as it looks in there, it came out black (game test 2026-12-24).
#      Turned by FI44Fans.cs up to ~ 82 deg per frame: the strong shading is a bow-tie of one bright and one weaker wing (reads forward up to 90 deg and
#      more); the blade smear is IRREGULAR faint streaks, no 22-fold pattern that could be counted or strobe.
FAN = 1024
fan = np.zeros((FAN, FAN, 4)); frng = np.random.default_rng(2244)
R0 = F.ENG2_FAN['hub_r'] / F.ENG2_FAN['tip_r']


def fan_patch(row, name):
    """(slices, R, A) of a mesh patch on layer row of the fan sheet, by the material's texture transform"""
    (su, ou), (sv, ov) = E.fan_st(row); a, b, c_, d = E.ATLAS[name]
    u0, u1, v0, v1 = a * su + ou, c_ * su + ou, b * sv + ov, d * sv + ov
    half = 0 if name == 'blur' else FAN // 2
    X, Y = np.meshgrid((np.arange(half, half + FAN // 2) + 0.5) / FAN, (np.arange(row * FAN // 2, (row + 1) * FAN // 2) + 0.5) / FAN)
    x, z = ((X - u0) / (u1 - u0) - 0.5) / 0.485, ((Y - v0) / (v1 - v0) - 0.5) / 0.485
    return (slice(row * FAN // 2, (row + 1) * FAN // 2), slice(half, half + FAN // 2)), np.hypot(x, z), np.arctan2(z, x)


def smear(R, A, tail_deg, n, power):
    """the spiral drawn out behind its turning direction (+A leads), fading over tail_deg; the brightest point of every ring stays fully lit"""
    d = np.linspace(0, math.radians(tail_deg), n); w = (1 - np.linspace(0, 1, n)) ** power
    f = lambda r, a: sum(k * spiral(r, a + x, 0.05) for x, k in zip(d, w))
    rr = np.linspace(0, 1, 160); th = np.linspace(0, 2 * math.pi, 361)[:-1]
    peak = np.array([f(np.full(360, r), th).max() for r in rr]); edge = np.clip((rr - 0.08) / 0.06, 0, 1) * np.clip((SP_END + 0.03 - rr) / 0.09, 0, 1)
    return f(R, A) / np.maximum(np.interp(R, rr, peak), 1e-3) * np.interp(R, rr, edge)


def streaks(R, A, sw, width_deg, runs):
    """irregular soft radial streaks, -1..1 (std 1/3): periodic noise over the angle that changes slowly with the span; no blade count in it"""
    n = 2048; m = 64; q = frng.standard_normal((m, n)); f = np.fft.rfftfreq(n, 1 / n); X = np.fft.rfft(q, axis=1) * np.exp(-0.5 * (f * math.radians(width_deg)) ** 2) * (f > 4)
    q = np.fft.irfft(X, n, axis=1); k = np.exp(-0.5 * ((np.arange(m) - m // 2) / runs) ** 2); q = np.apply_along_axis(lambda c: np.convolve(np.concatenate([c, c, c]), k, 'same')[m:2 * m], 0, q)
    q = np.clip(q / q.std() / 3, -1, 1); from_a = np.mod((A + sw) / (2 * math.pi), 1) * n; sp = np.clip((R - R0) / (1 - R0), 0, 1) * (m - 1)
    i, j = np.floor(from_a).astype(int), np.floor(sp).astype(int); fi, fj = from_a - i, sp - j; j1 = np.minimum(j + 1, m - 1)
    g = lambda a, b: q[a, b % n]
    return (g(j, i) * (1 - fi) + g(j, i + 1) * fi) * (1 - fj) + (g(j1, i) * (1 - fi) + g(j1, i + 1) * fi) * fj


def disc(row, bright, sheen, second, streak, width, alpha):
    s, R, A = fan_patch(row, 'blur'); sp = np.clip((R - R0) / (1 - R0), 0, 1); sw, bl = 0.35 * sp, -0.12 * np.sin(math.pi * sp)     # the sheen trails a little; the smear follows the blades' bow
    lobe = lambda x: np.exp(2.0 * (np.cos(x) - 1)); mean = float(np.mean(lobe(np.linspace(0, 2 * math.pi, 361)[:-1])))
    wing = (lobe(A + sw) - mean) + second * (lobe(A + sw + math.pi) - mean)                                    # one bright wing, one weaker: a bow-tie that still has a front
    ring = np.interp(sp, (0, 0.05, 0.25, 0.55, 0.85, 0.95, 1.0), (0.30, 0.36, 0.55, 0.84, 1.06, 1.10, 0.90))      # dark root, light outer span (linear light)
    ring = ring * (1 + 0.10 * np.exp(-((sp - 0.60) / 0.018) ** 2) - 0.10 * np.exp(-((sp - 0.80) / 0.022) ** 2) + 0.14 * np.exp(-((sp - 0.945) / 0.020) ** 2))   # soft rings: what turning marks smear into
    fade = np.clip(sp / 0.25, 0.25, 1)
    v = bright * ring * (1 + sheen * wing * fade + streak * streaks(R, A, bl, width, 12) * fade)                    # linear albedo
    fan[s + (slice(0, 3),)] = np.clip(np.array((0.985, 1.0, 1.03)) * v[..., None], 0, 1) ** (1 / 2.2)
    fan[s + (3,)] = np.clip(np.interp(sp, (0, 0.3, 1.0), (alpha[0], alpha[1], alpha[2])) + 0.10 * wing * fade, 0, 1)


def spin_layer(row, f):
    s, R, A = fan_patch(row, 'spinblur'); f = np.clip(f(R, A), 0, 1)[..., None]                                  # a smear averages light, so mix linear
    fan[s + (slice(0, 3),)] = (HUB ** 2.2 * (1 - f) + LIT ** 2.2 * f) ** (1 / 2.2); fan[s + (3,)] = 1.0


disc(0, 0.30, 0.90, 0.35, 0.42, 3.2, (0.66, 0.74, 0.80)); spin_layer(0, lambda R, A: smear(R, A, 100, 60, 1.2))        # quick blur: smeared blades, a short comet
disc(1, 0.355, 1.30, 0.42, 0.20, 2.0, (0.72, 0.80, 0.86)); spin_layer(1, lambda R, A: 0.96 * smear(R, A, 230, 120, 1.0))   # full power: denser, stronger sheen, the comet drawn out most of a turn

# ---- write
hx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5; hy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5
n = np.stack([-0.55 * hx, -0.55 * hy, np.ones_like(hgt)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
flip = lambda a: a[::-1]
u8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
os.makedirs(OUT, exist_ok=True)
Image.fromarray(u8(flip(col))).save(os.path.join(OUT, 'fi44_engine_b.png'), optimize=True)
Image.fromarray(u8(flip(n * 0.5 + 0.5))).save(os.path.join(OUT, 'fi44_engine_n.png'), optimize=True)
z = np.zeros_like(met)
Image.fromarray(u8(flip(np.stack([met, z, z, smo], -1)))).save(os.path.join(OUT, 'fi44_engine_m.png'), optimize=True)
Image.fromarray(u8(flip(np.stack([ao] * 3, -1)))).save(os.path.join(OUT, 'fi44_engine_ao.png'), optimize=True)
Image.fromarray(u8(flip(fan))).save(os.path.join(OUT, 'fi44_fan_b.png'), optimize=True)
print('[fi44 eng2] engine atlas and fan sheet written', os.path.abspath(OUT))
