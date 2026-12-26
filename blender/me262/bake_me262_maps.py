"""Me 262 R3 skin maps (design 14 R3 "panel lines and fastener rows baked into normal / AO and the livery atlas, not floating geometry").

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/bake_me262_maps.py -- [--tex <dir>]

Rasterises every skin triangle of the shared atlas (UV -> 2048 texels) with its world position and part, evaluates the panel-line /
fastener / walkway / slat-seam rules below on the PRE-SCALE position (me262_spec frame, numbers only, no reference file), and writes
  me262_skin_lines.png        line mask (R = panel lines, G = fasteners, B = painted walkway lines), for the R6 livery bakes
  me262_skin_placeholder.png  placeholder livery: plain grey + darker panel lines / fasteners / walkway lines (replaces the R1 grid)
  me262_skin_n.png            tangent-space normal map (OpenGL +Y, Unity convention): grooves for lines, domed fastener heads
  me262_skin_ao.png           ambient occlusion (lines darker)
Every map is dilated 8 texels past the island edges (no seams at mip levels). Re-run after any geometry change: the atlas re-packs.
"""
import bpy, sys, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
import me262_fuselage as FU
import me262_wing as WG
import me262_nacelle as NA

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEX = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else \
    os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures_me262')
os.makedirs(TEX, exist_ok=True)
N = 2048
K = S.K
LINE_W = 0.0065           # panel-line groove half-width (built m); texel ~7 mm at UV area 0.47
RIVET_OFF, RIVET_PITCH, RIVET_R = 0.020, 0.060, 0.0065   # a head must cover ~1 texel or it aliases away


def log(*a):
    print('[bake]', *a)


# ------------------------------------------------------------------------------------------------- rasterise
POS = np.zeros((N, N, 3), np.float32)
NRM = np.zeros((N, N, 3), np.float32)
OBJ = np.full((N, N), -1, np.int32)
names = []
bpy.context.view_layer.update()
skin_objs = [o for o in bpy.data.objects if o.type == 'MESH' and 'me262_skin' in [m.name for m in o.data.materials]]
ntri = 0
for oi, o in enumerate(skin_objs):
    names.append(o.name)
    me = o.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    si = [m.name for m in me.materials].index('me262_skin')
    Mw = o.matrix_world
    Nw = Mw.to_3x3().inverted().transposed()
    co = np.array([tuple(Mw @ v.co) for v in me.vertices], np.float32)
    for t in me.loop_triangles:
        if t.material_index != si:
            continue
        uvs = np.array([tuple(uv[l].uv) for l in t.loops], np.float64) * N
        ps = co[list(t.vertices)]
        n = np.array(tuple((Nw @ t.normal).normalized()), np.float32)
        x0, y0 = np.floor(uvs.min(0)).astype(int); x1, y1 = np.ceil(uvs.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, N - 1), min(y1, N - 1)
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = uvs
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l2 = 1 - l0 - l1
        m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        if not m.any():
            continue
        yy, xx = np.nonzero(m)
        P = (l0[m, None] * ps[0] + l1[m, None] * ps[1] + l2[m, None] * ps[2]).astype(np.float32)
        POS[yy + y0, xx + x0] = P
        NRM[yy + y0, xx + x0] = n
        OBJ[yy + y0, xx + x0] = oi
        ntri += 1
cov = OBJ >= 0
log(f'{ntri} skin triangles from {len(skin_objs)} objects, {cov.mean() * 100:.1f} % of the atlas covered')

# ------------------------------------------------------------------------------------------------- classes
X, Y, Z = POS[..., 0] / K, POS[..., 1] / K, POS[..., 2] / K          # pre-scale
ax_ = np.abs(X)
nm = np.array(names + ['-'])
on = nm[OBJ]


def cls(prefixes):
    m = np.zeros((N, N), bool)
    for p in prefixes:
        m |= np.char.startswith(on, p)
    return m & cov


FUS = cls(['fus_nose', 'root', 'fus_rear', 'fus_tail'])
WING = cls(['wing_', 'flap_', 'aileron_', 'shroud_flap', 'shroud_aileron']) | (cls(['root']) & (ax_ > 0.80))
FUS &= ~WING
FIN = cls(['rudder', 'shroud_rudder']) | (cls(['fus_tail']) & (Z > 0.78) & (ax_ < 0.25))
FUS &= ~FIN
STAB = cls(['stab_', 'elevator_', 'shroud_elevator'])
NAC = cls(['nacelle_', 'oil_ring'])
UP = NRM[..., 2] > 0.25                                       # upper-facing surface

LINES = np.zeros((N, N), np.float32)
RIV = np.zeros((N, N), np.float32)
PAINT = np.zeros((N, N), np.float32)
w = LINE_W / K


def put_line(mask, d, along, rivets=True, axis=None):
    """d: signed distance (pre-scale m) to the line on the surface; along: coordinate along the line (pre-scale m).
    A line is a cut by a plane; where the skin faces along that plane's normal (end caps, rib faces) the cut would smear into a
    band, so texels whose normal is within ~50 deg of the cut direction are skipped."""
    if axis is not None:
        mask = mask & (np.abs(NRM[..., axis]) < 0.65)
    a = np.abs(d)
    LINES[mask] = np.maximum(LINES[mask], np.clip(1.0 - a[mask] / w, 0, 1))
    if rivets:
        for s in (-1, 1):
            dd = np.abs(d - s * RIVET_OFF / K)
            ph = (along / (RIVET_PITCH / K)) % 1.0
            ph = np.minimum(ph, 1 - ph) * RIVET_PITCH / K
            r = np.sqrt(dd ** 2 + ph ** 2)
            RIV[mask] = np.maximum(RIV[mask], np.clip(1.0 - r[mask] / (RIVET_R / K), 0, 1))


def along_xz():
    return np.where(np.abs(NRM[..., 2]) > np.abs(NRM[..., 0]), X, Z)


# fuselage frames + side seam + gun-cover panel + belly hatch
for yc in (3.62, 3.05, 2.45, 1.95, 1.45, 0.62, -1.42, -2.0, -2.6, -3.2, -3.8, -4.4, -5.0, -5.55):
    put_line(FUS, Y - yc, along_xz(), axis=1)
zw = np.interp(Y, [r[0] for r in reversed(S.BODY)], [r[4] for r in reversed(S.BODY)])
side = FUS & (Y < 1.45) & (Y > -4.4) & (np.abs(NRM[..., 2]) < 0.6)
put_line(side, Z - zw, Y, axis=2)
gun = FUS & (Y > 1.95) & (Y < 3.62) & UP
put_line(gun, ax_ - 0.40, Y)
belly = FUS & (Y > -3.2) & (Y < -1.42) & (NRM[..., 2] < -0.6)
put_line(belly, ax_ - 0.22, Y)

# wing: ribs, spars, slat seams, walkway (painted)
WG_ = getattr(S, 'WING_GEOM', S.WING)          # r8h: the mesh planform (measured rounded tip); aero table WING unchanged
yle = np.interp(ax_, [r[0] for r in WG_], [r[1] for r in WG_])
yte = np.interp(ax_, [r[0] for r in WG_], [r[2] for r in WG_])
f = (yle - Y) / np.maximum(yle - yte, 1e-3)
for xc in (1.3, 3.2, 3.8, 4.4, 5.0, 5.6):
    put_line(WING, ax_ - xc, Y, axis=0)
ch = np.maximum(yle - yte, 1e-3)
for fc in (0.18, 0.62):
    put_line(WING & (ax_ > 0.9), (f - fc) * ch, X, axis=1)
for a, b in (S.SLAT_IN, S.SLAT_OUT):
    sl = WING & (ax_ > a) & (ax_ < b)
    put_line(sl & UP, (f - 0.13) * ch, X, axis=1)
    put_line(sl & ~UP, (f - 0.05) * ch, X, axis=1)
    for xe in (a, b):
        put_line(WING & (f < 0.13) & (np.abs(ax_ - xe) < 0.02), ax_ - xe, Y, rivets=False, axis=0)
walk = WING & UP & (ax_ > 0.95) & (ax_ < 1.55)
for fc in (0.22, 0.58):
    d = (f - fc) * ch
    PAINT[walk] = np.maximum(PAINT[walk], np.clip(1.0 - np.abs(d[walk]) / (0.012 / K), 0, 1))
for xc in (0.95, 1.55):
    m = WING & UP & (f > 0.22) & (f < 0.58)
    d = ax_ - xc
    PAINT[m] = np.maximum(PAINT[m], np.clip(1.0 - np.abs(d[m]) / (0.012 / K), 0, 1))

# tail
for xc in (0.6, 1.2):
    put_line(STAB, ax_ - xc, Y, axis=0)
for zc in (1.25, 1.75):
    put_line(FIN, Z - zc, Y, axis=2)

# nacelles: cowl rings + side seams + bottom seam
for yc in (1.55, 1.05, 0.25, -0.75, -1.35):
    put_line(NAC, Y - yc, along_xz(), axis=1)
ncx = S.NACELLE_X
azc = np.interp(Y, [S.NACELLE_AXIS[1][0], S.NACELLE_AXIS[0][0]], [S.NACELLE_AXIS[1][1], S.NACELLE_AXIS[0][1]])
nside = NAC & (Y < 1.55) & (Y > -1.35) & (np.abs(NRM[..., 2]) < 0.5)
put_line(nside, Z - azc, Y, axis=2)
nbot = NAC & (Y < 1.55) & (Y > -1.35) & (NRM[..., 2] < -0.7)
put_line(nbot, ax_ - ncx, Y, axis=0)

log(f'lines {float((LINES > 0.5)[cov].mean()) * 100:.2f} %, fasteners {float((RIV > 0.5)[cov].mean()) * 100:.2f} %, '
    f'walkway {float((PAINT > 0.5)[cov].mean()) * 100:.2f} % of the covered texels')

# ------------------------------------------------------------------------------------------------- dilate (8 texels)
def dilate(arrs, mask, it=8):
    arrs = [a.copy() for a in arrs]
    m = mask.copy()
    for _ in range(it):
        grow = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(m, dy, 0), dx, 1)
            new = sh & ~m & ~grow
            if new.any():
                for a in arrs:
                    src = np.roll(np.roll(a, dy, 0), dx, 1)
                    a[new] = src[new]
            grow |= new
        m |= grow
    return arrs


LINES, RIV, PAINT = dilate([LINES, RIV, PAINT], cov)

# ------------------------------------------------------------------------------------------------- maps
H = -0.6 * LINES + 0.35 * np.sqrt(np.clip(RIV, 0, 1))          # height (texel units of the normal strength below)
gy, gx = np.gradient(H.astype(np.float64))
STR = 1.6
nx, ny = -gx * STR, -gy * STR
L = np.sqrt(nx ** 2 + ny ** 2 + 1.0)
NM = np.stack([nx / L * 0.5 + 0.5, ny / L * 0.5 + 0.5, 1.0 / L * 0.5 + 0.5], -1)
AO = 1.0 - 0.30 * LINES - 0.10 * RIV
base = np.full((N, N), 0.58, np.float32)
base = base * (1 - 0.22 * LINES) * (1 - 0.10 * RIV) * (1 - 0.45 * PAINT)
COL = np.stack([base, base + 0.01, base, np.ones_like(base)], -1)


def save(name, rgb, alpha=None):
    img = bpy.data.images.new(name, N, N, alpha=False, float_buffer=False)
    if name.endswith(('_n', '_ao', '_lines')):
        img.colorspace_settings.name = 'Non-Color'   # before the pixels: a colour-space change regenerates the buffer
    a = np.ones((N, N, 4), np.float32)
    a[..., :3] = rgb if rgb.ndim == 3 else rgb[..., None]
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = os.path.join(TEX, name + '.png'); img.file_format = 'PNG'
    img.save()
    log('wrote', img.filepath_raw)


save('me262_skin_lines', np.stack([LINES, RIV, PAINT], -1))
save('me262_skin_placeholder', COL[..., :3])
save('me262_skin_n', NM.astype(np.float32))
save('me262_skin_ao', np.repeat(AO[..., None], 3, -1).astype(np.float32))
log('normal mean', NM.reshape(-1, 3).mean(0))
