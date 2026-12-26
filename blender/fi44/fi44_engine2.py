"""FI-44 ENG2 (2026-12-24 user review): turbofan fan that can spin and a real engine rear, both nacelles. Runs inside build_fi44.py (Blender).

fan_face_X      22 cambered wide-chord blades + spinner, built square to the nacelle axis; the object's local forward axis (Blender y, Unity z) IS the
                engine axis and its origin sits on it, so turning the object about local forward spins the fan true (src/B25H.Instruments/FI44Fans.cs)
fan_blur_X      child of fan_face_X: the blurred fan disc + spinner for fast running (the stock Turbofan swaps slowMesh / fastMesh the same way);
                inactive in the prefab, only the plugin shows it; the Unity build clones it as fan_full_X (full-power look)
nozzle_X        16 overlapping convergent petals with chevron tips and a rounded lip, cooling liner, lobed core / bypass mixer, turbine stage,
                struts and exhaust cone
nozzle_ring_X   titanium aft band over the last nacelle ring, rolled round the lip, with the dark seal to the nozzle collar

One material (fi44_spec.ENG2_MAT) on the atlas painted by build_textures_fi44_engine.py; ATLAS is the shared layout. Plain numbers: fi44_spec.
"""
import math
try:
    import bpy
    from mathutils import Vector as V, Matrix
except ImportError:                                   # the texture script reads ATLAS / the profiles without Blender
    bpy = None
import fi44_spec as F

# atlas rectangles (u0, v0, u1, v1), v up. Bands: u = angle round the engine; polar patches: centre + radius
ATLAS = dict(outer=(0.0, 0.795, 1.0, 1.0), liner=(0.0, 0.565, 1.0, 0.785), ring=(0.0, 0.480, 1.0, 0.555), cone=(0.0, 0.330, 1.0, 0.470),
             mixer=(0.0, 0.215, 1.0, 0.320), blade=(0.005, 0.005, 0.085, 0.205), turb=(0.095, 0.105, 0.155, 0.205), strut=(0.165, 0.105, 0.225, 0.205),
             dark=(0.100, 0.010, 0.220, 0.095), spin=(0.235, 0.005, 0.335, 0.205), blur=(0.345, 0.005, 0.445, 0.205), spinblur=(0.455, 0.005, 0.555, 0.205))
# The blurred layers have their own sheet (fi44_fan_b.png): the materials scale and shift the fan_blur mesh UVs so that the blur + spinblur rectangles
# above fill one half of it: row 0 quick blur, row 1 full power (unity/gen_fi44_eng2.py clones the mesh as fan_full_X).
FAN_U, FAN_V = (0.34, 0.22), 0.21


def fan_st(row):
    """((scale u, offset u), (scale v, offset v)) of layer row"""
    return (1 / FAN_U[1], -FAN_U[0] / FAN_U[1]), (0.5 / FAN_V, 0.5 * row)


def arc(prof):
    """cumulative arc length of a (y, r) profile, 0..1"""
    d = [0.0]
    for (a, b), (c, e) in zip(prof, prof[1:]):
        d.append(d[-1] + math.hypot(c - a, e - b))
    return [x / d[-1] for x in d]


def sx(y):
    (a, b), (ya, yb) = F.ENG2_SX, F.ENG2_SX_Y
    return a + (b - a) * min(max((ya - y) / (ya - yb), 0.0), 1.0)


def petal_offset(t, y, lip_y):
    """(dy, dr) of the point at fraction t across its petal (0..1) at station y"""
    f = min(max((F.ENG2_CHEV_FROM - y) / (F.ENG2_CHEV_FROM - lip_y), 0.0), 1.0)
    g = min(max((-1.752 - y) / 0.012, 0.0), 1.0)
    c = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    return -F.ENG2_SAW * f * f * (c - 0.5), F.ENG2_STEP * (t - 0.5) * g - 0.0022 * f * f * c


class B:
    """faces with per-corner uv"""
    def __init__(self):
        self.v, self.f, self.uv = [], [], []

    def add(self, p):
        self.v.append(p); return len(self.v) - 1

    def face(self, ids, uvs):
        self.f.append(tuple(ids)); self.uv.append([tuple(x) for x in uvs])

    def grid(self, rows, uv, flip=False, wrap=False):
        """rows[i][j] = points, uv(i, j) -> corner uv; wrap closes j"""
        ids = [[self.add(p) for p in r] for r in rows]
        n = len(rows[0])
        for i in range(len(rows) - 1):
            for j in range(n if wrap else n - 1):
                k = (j + 1) % n
                q = [ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]]
                w = [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)]
                if flip:
                    q.reverse(); w.reverse()
                self.face(q, w)
        return ids


def rect(name, u, v):
    a, b, c, d = ATLAS[name]
    return a + (c - a) * u, b + (d - b) * v


def polar(name, a, r):
    """r 0..1 of the patch radius"""
    return rect(name, 0.5 + 0.485 * r * math.cos(a), 0.5 + 0.485 * r * math.sin(a))


def obj(name, b, parent, ax, y0, tilt=False, sharp=32.0):
    """b in the engine frame (x right, y forward along the axis from y0, z up; metres). tilt: the object's own axes are the engine axes."""
    import fi44_art as A
    o0, o1 = ax(y0), ax(y0 + 1.0)
    R = Matrix.Identity(3) if not tilt else Matrix.Rotation(math.atan2(o1.z - o0.z, 1.0), 3, 'X')
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in b.v], [], b.f)
    uv = me.uv_layers.new(name='UVMap')
    for p, c in zip(me.polygons, b.uv):
        for li, w in zip(p.loop_indices, c):
            uv.data[li].uv = w
    me.materials.append(A.mat(F.ENG2_MAT))
    if me.validate(verbose=False):
        print('[fi44 eng2] note: validate removed degenerate data in', name)
    me.set_sharp_from_angle(angle=math.radians(sharp))
    me.update()
    o = bpy.data.objects.new(name, me)
    A.G.coll().objects.link(o)
    o.matrix_world = Matrix.Translation(o0) @ R.to_4x4()
    bpy.context.view_layer.update()
    A.G.set_parent(o, parent)
    o['fi44_kind'] = 'detail'; o['fi44_new'] = 1
    return o


# ================================================================================================= fan
def spinner(b, patch, n=40, m=12):
    f = F.ENG2_FAN; K = kk()
    L, r0 = f['spinner_len'] * K, f['hub_r'] * K
    prof = [(-0.010 * K, r0)] + [(L * math.sin(0.5 * math.pi * i / m), r0 * math.cos(0.5 * math.pi * i / m) ** 0.80) for i in range(m)]
    rows = [[V((r * math.cos(2 * math.pi * j / n), y, r * math.sin(2 * math.pi * j / n))) for j in range(n)] for y, r in prof]
    ids = b.grid(rows, lambda i, j: polar(patch, 2 * math.pi * j / n, (len(prof) - i) / len(prof)), flip=True, wrap=True)
    tip = b.add(V((0, L, 0)))
    for j in range(n):
        k = (j + 1) % n
        q = [ids[-1][k], ids[-1][j], tip]; r1 = 1 / len(prof)
        b.face(q, [polar(patch, 2 * math.pi * (j + 1) / n, r1), polar(patch, 2 * math.pi * j / n, r1), polar(patch, 2 * math.pi * (j + 0.5) / n, 0)])


def blade_loop(t, e_r_ang):
    """8-point airfoil section of the fan at span t (0 hub .. 1 tip), engine frame, blade stacked at angle e_r_ang"""
    f = F.ENG2_FAN; K = kk()
    r = (f['hub_r'] * 0.96 + (f['tip_r'] - f['hub_r'] * 0.96) * t) * K
    ch = (f['chord'][0] + (f['chord'][1] - f['chord'][0]) * t ** 0.8) * K
    be = math.radians(f['stagger'][0] + (f['stagger'][1] - f['stagger'][0]) * t ** 0.85)
    th = (f['thick'][0] + (f['thick'][1] - f['thick'][0]) * t) * K
    lean = math.radians(f['lean_deg']) * math.sin(math.pi * t)
    ax0 = f['y0'] * K - f['sweep'] * K * math.sin(math.pi * t) * 1.0
    pts = []
    for s, w in ((0.0, 0.0), (0.22, 1.0), (0.5, 1.0), (0.78, 0.7), (1.0, 0.0), (0.78, -0.7), (0.5, -1.0), (0.22, -1.0)):
        c = (0.5 - s) * ch                                          # + at the leading edge
        h = f['camber'] * ch * (1 - (2 * s - 1) ** 2) * (1.0 - 0.45 * t) + 0.5 * th * w
        y = ax0 + c * math.cos(be) + h * math.sin(be)
        tan = c * math.sin(be) - h * math.cos(be)                   # + = the way the fan turns: the leading edge leads
        a = e_r_ang + lean + tan / r
        pts.append((V((r * math.cos(a), y, r * math.sin(a))), s, w))
    return pts


def fan(side, parent, ax):
    f = F.ENG2_FAN; K = kk()
    b = B(); spinner(b, 'spin')
    ns, nb = f['spans'], f['blades']
    for i in range(nb):
        a = 2 * math.pi * i / nb
        ls = [blade_loop(k / (ns - 1), a) for k in range(ns)]
        ids = [[b.add(p) for p, _, _ in l] for l in ls]
        for k in range(ns - 1):
            for j in range(8):
                j1 = (j + 1) % 8
                back = j >= 4
                w = []
                for kk_, jj in ((k, j), (k, j1), (k + 1, j1), (k + 1, j)):
                    s = ls[kk_][jj][1]
                    w.append(rect('blade', (0.02 + 0.46 * s) if not back else (0.98 - 0.46 * s), kk_ / (ns - 1)))
                b.face((ids[k + 1][j], ids[k + 1][j1], ids[k][j1], ids[k][j]), w[::-1])
        b.face(tuple(reversed(ids[-1])), [rect('blade', 0.25, 0.99)] * 8)
    o = obj('fan_face_' + side, b, parent, ax, F.FAN_Y_PRE * K, tilt=True, sharp=40)
    # blurred disc: shallow dished annulus at the blades' mid plane + the spinner with its spiral smeared
    b = B(); spinner(b, 'spinblur')
    n, y0, r0, r1 = 64, f['y0'] * K, f['hub_r'] * K * 0.97, f['tip_r'] * K
    prof = [(y0 + 0.022 * K * (1 - q) + 0.006 * K, r0 + (r1 - r0) * q) for q in (0.0, 0.33, 0.66, 1.0)]
    rows = [[V((r * math.cos(2 * math.pi * j / n), y, r * math.sin(2 * math.pi * j / n))) for j in range(n)] for y, r in prof]
    b.grid(rows, lambda i, j: polar('blur', 2 * math.pi * j / n, prof[i][1] / r1), wrap=True)
    blur = obj('fan_blur_' + side, b, o, ax, F.FAN_Y_PRE * K, tilt=True, sharp=40)
    return o, blur


# ================================================================================================= nozzle
def kk():
    import me262_spec as S
    return S.K


def nozzle(side, parent, ax):
    K = kk(); y_org = F.NOZ_Y_PRE[1] * K
    b = B()
    P = lambda y, r, a, s=None: V(((sx(y) if s is None else s) * r * K * math.cos(a), y * K - y_org, r * K * math.sin(a)))
    # ---- petals + lip + liner: one swept shell, seven columns per petal (the edge columns doubled: the overlap step)
    ns, npet = F.ENG2_PETAL_SAMPLES, F.ENG2_PETALS
    prof = F.ENG2_OUTER + F.ENG2_LIP
    n_out = len(prof); lin = F.ENG2_LINER
    va, vl = arc(prof), arc([F.ENG2_LIP[-1]] + lin)
    lip_y = min(p[0] for p in prof)
    cols = [(p, k / ns) for p in range(npet) for k in range(ns + 1)]
    ang = lambda c: 2 * math.pi * (c[0] + c[1]) / npet

    def pt(y, r, c, step=1.0):
        dy, dr = petal_offset(c[1], y, lip_y)
        a = ang(c); s = sx(y)
        return V((s * (r + dr * step) * K * math.cos(a), (y + dy) * K - y_org, (r + dr * step) * K * math.sin(a)))
    rows = [[pt(y, r, c) for c in cols] for y, r in prof] + [[pt(y, r, c, max(0.0, 1 - 3 * i / len(lin))) for c in cols] for i, (y, r) in enumerate(lin)]
    nc = len(cols)
    u_of = lambda j: (cols[j % nc][0] + cols[j % nc][1]) / npet + (1.0 if j == nc else 0.0)

    ids = [[b.add(p) for p in r] for r in rows]
    for i in range(len(rows) - 1):
        for j in range(nc):
            k = (j + 1) % nc
            u0, u1 = u_of(j), (u_of(j + 1) if j + 1 < nc else 1.0)
            if i < n_out - 1:
                w = [rect('outer', u, 1 - va[r]) for u, r in ((u0, i), (u1, i), (u1, i + 1), (u0, i + 1))]
            else:
                q = i - (n_out - 1)
                w = [rect('liner', u, 1 - vl[r]) for u, r in ((u0, q), (u1, q), (u1, q + 1), (u0, q + 1))]
            if (rows[i][j] - rows[i][k]).length < 1e-6 and (rows[i + 1][j] - rows[i + 1][k]).length < 1e-6:
                continue                                      # no step here: the doubled edge columns coincide
            b.face((ids[i][j], ids[i][k], ids[i + 1][k], ids[i + 1][j]), w)
    # ---- exhaust cone
    n = 56; va = arc(F.ENG2_CONE)
    rows = [[P(y, r, 2 * math.pi * j / n, 1.0) for j in range(n)] for y, r in F.ENG2_CONE[:-1]]
    ci = b.grid(rows, lambda i, j: rect('cone', j / n, 1 - va[i]), wrap=True)
    tip = b.add(P(F.ENG2_CONE[-1][0], 0, 0, 1.0))
    for j in range(n):
        k = (j + 1) % n
        b.face((ci[-1][j], ci[-1][k], tip), [rect('cone', j / n, 1 - va[-2]), rect('cone', (j + 1) / n, 1 - va[-2]), rect('cone', (j + 0.5) / n, 0)])
    # ---- core duct -> lobed mixer (closed sheet: outside, trailing edge, inside)
    c, m = F.ENG2_CORE, F.ENG2_MIXER
    nl = m['lobes'] * m['samples']
    st = [(c['y'][0], 0.0), (c['y'][1], 0.0)] + [(c['y'][1] + (m['y'] - c['y'][1]) * q / m['rows'], (0.5 - 0.5 * math.cos(math.pi * q / m['rows']))) for q in range(1, m['rows'] + 1)]

    def lobe(f_, a):
        w = math.cos(m['lobes'] * a)
        w = math.copysign(abs(w) ** 0.70, w)                 # flat crowns, steep side walls
        return c['r'] + f_ * m['amp'] * (w - 0.10)
    vm = [(c['y'][0] - y) / (c['y'][0] - m['y']) for y, _ in st]
    out = [[P(y, lobe(f_, 2 * math.pi * j / nl), 2 * math.pi * j / nl, 1.0) for j in range(nl)] for y, f_ in st]
    inn = [[P(y, lobe(f_, 2 * math.pi * j / nl) - m['t'], 2 * math.pi * j / nl, 1.0) for j in range(nl)] for y, f_ in st]
    b.grid(out, lambda i, j: rect('mixer', j / nl, 1 - 0.48 * vm[i]), wrap=True)
    b.grid([out[-1], inn[-1]], lambda i, j: rect('mixer', j / nl, 0.51), wrap=True)
    b.grid(inn, lambda i, j: rect('mixer', j / nl, 0.48 * (1 - vm[i])), flip=True, wrap=True)
    # ---- turbine: dark disc + blades between the cone and the core duct; bypass annulus plate
    t = F.ENG2_TURB; dk = lambda u, v: rect('dark', u, v)

    def annulus(y, r0, r1, nn, s0=1.0, s1=1.0, hot=0.2):
        rr = [[P(y, r1, 2 * math.pi * j / nn, s1) for j in range(nn)], [P(y, r0, 2 * math.pi * j / nn, s0) for j in range(nn)]]
        b.grid(rr, lambda i, j: dk(0.1 + 0.8 * (j % 2), hot), wrap=True)
    annulus(t['disc_y'], 0.100, c['r'] + 0.001, 48)
    annulus(-1.4875, c['r'] - 0.001, F.ENG2_LINER[-1][1] + 0.001, 48, 1.0, sx(-1.49))
    for i in range(t['blades']):
        a = 2 * math.pi * i / t['blades']; ring = []
        for q in (0.0, 0.33, 0.67, 1.0):                  # three span steps: a thin twisted blade in one step crosses itself at the edges
            r = (0.110 + (c['r'] - 0.0025 - 0.110) * q); be = math.radians(t['stagger'][0] + (t['stagger'][1] - t['stagger'][0]) * q)
            pts = []
            for s, w in ((-0.5, 0), (0.0, 1), (0.5, 0), (0.0, -0.2)):
                y = t['y'] - s * t['chord'] * math.cos(be) - 0.004; tan = s * t['chord'] * math.sin(be) + 0.0035 * w
                pts.append(P(y, r, a - tan / r, 1.0))
            ring.append(pts)
        for j in range(4):
            k = (j + 1) % 4
            for g in range(3):
                q = [b.add(ring[g][j]), b.add(ring[g][k]), b.add(ring[g + 1][k]), b.add(ring[g + 1][j])]; v0, v1 = 0.03 + 0.94 * g / 3, 0.03 + 0.94 * (g + 1) / 3
                w = [rect('turb', 0.05 + 0.225 * x, y_) for x, y_ in ((j, v0), (j + 1, v0), (j + 1, v1), (j, v1))]
                b.face(q[::-1], w[::-1])
    # ---- struts cone -> core duct
    s = F.ENG2_STRUTS
    for i in range(s['n']):
        a0 = 2 * math.pi * i / s['n'] + 0.1; le = math.radians(s['lean_deg'])
        sec = [(0.0, 0.0), (0.22, 0.5), (0.65, 0.42), (1.0, 0.0), (0.65, -0.42), (0.22, -0.5)]
        R = []
        for r, da in ((0.100, 0.0), (c['r'] - 0.001, le)):
            R.append([P(s['y'][0] + (s['y'][1] - s['y'][0]) * q, r, a0 + da + w * s['t'] / r, 1.0) for q, w in sec])
        for j in range(6):
            k = (j + 1) % 6
            q = [b.add(R[0][j]), b.add(R[0][k]), b.add(R[1][k]), b.add(R[1][j])]
            u0, u1 = abs(sec[j][0]), abs(sec[k][0])
            b.face(q, [rect('strut', 0.05 + 0.9 * u0, 0.03), rect('strut', 0.05 + 0.9 * u1, 0.03), rect('strut', 0.05 + 0.9 * u1, 0.97), rect('strut', 0.05 + 0.9 * u0, 0.97)])
    return obj('nozzle_' + side, b, parent, ax, F.NOZ_Y_PRE[1] * K)


def ring_band(side, nac, ax):
    """titanium band on the real last nacelle rings (read from the skin mesh), smoothed round (periodic cubic: the 32-side skin polygon becomes a
    smooth 96-side edge), rolled round the lip; + the seal to the nozzle collar"""
    K = kk(); g = F.ENG2_RING; n = 96
    M = nac.matrix_world
    W = [M @ v.co for v in nac.data.vertices]
    blk = [W[i:i + 32] for i in range(0, len(W) - len(W) % 32, 32)]
    skin = sorted([r for r in blk if max(p.y for p in r) - min(p.y for p in r) < 1e-4], key=lambda r: r[0].y)
    cx = ax(0.0).x
    lip = [r for r in skin if abs(r[0].y / K + 1.761) < 1e-3]
    rest = [r for r in skin if r[0].y / K > -1.75 and max(abs(p.x - cx) for p in r) > 0.24 * K]
    assert len(lip) == 1 and len(rest) >= 2, ('ENG2 ring: nacelle aft rings not found', side, len(lip), len(rest))
    chain = [lip[0]] + rest[:3]

    def smooth(r):
        z0 = ax(r[0].y).z; q = [(p.x - cx, p.z - z0) for p in r]; out = []
        i0 = max(range(32), key=lambda i: q[i][0] - abs(q[i][1])); q = q[i0:] + q[:i0]              # start at angle 0 and run counter-clockwise on both
        if sum(q[i][0] * q[(i + 1) % 32][1] - q[(i + 1) % 32][0] * q[i][1] for i in range(32)) < 0:   # sides (the right nacelle is a mirrored mesh)
            q = q[:1] + q[:0:-1]
        for j in range(n):
            t = j * 32 / n; i = int(t); f = t - i; p = [q[(i + d) % 32] for d in (-1, 0, 1, 2)]
            out.append(tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * f + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * f * f
                                    + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * f ** 3) for c in (0, 1)))
        return out
    S_ = [(r[0].y, smooth(r)) for r in chain]
    # the fuselage-side order of ring points: angle grows counter-clockwise in (x, z), as every grid here

    def at(y):
        for (ya, a), (yb, b_) in zip(S_, S_[1:]):
            if ya - 1e-9 <= y <= yb + 1e-9:
                f = (y - ya) / (yb - ya)
                return [(p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f) for p, q in zip(a, b_)]
        return S_[0][1]

    def grow(pts, d):
        return [(x + d * x / math.hypot(x, z), z + d * z / math.hypot(x, z)) for x, z in pts]
    e = [(math.cos(2 * math.pi * j / n), math.sin(2 * math.pi * j / n)) for j in range(n)]
    inner = lambda r: [(r * K * F.NOZ_X_SCALE * c, r * K * s) for c, s in e]
    mix = lambda a, b_, f: [(p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f) for p, q in zip(a, b_)]
    pr, ch = g['proud'] * K, g['chamfer'] * K
    yf, yl = g['y_front'] * K, -1.761 * K
    edge, inn = grow(at(yl), pr), inner(g['lip_r'])
    rows = [(yf + ch, grow(at(yf + ch), -0.0010)), (yf, grow(at(yf), pr)), (0.5 * (yf + yl), grow(at(0.5 * (yf + yl)), pr)), (yl, edge),
            (yl - 0.0030 * K, mix(edge, inn, 0.14)), (yl - 0.0042 * K, mix(edge, inn, 0.38)), (yl - 0.0040 * K, mix(edge, inn, 0.70)),
            (yl - 0.0022 * K, mix(edge, inn, 0.93)), (yl + 0.0010 * K, inn), (g['lip_y'] * K, inn)]
    b = B(); y0 = -1.761 * K; oy = ax(y0)
    pt = [[V((x, y - y0, z + ax(y).z - oy.z)) for x, z in r] for y, r in rows]
    d = [0.0]
    for r, q in zip(pt, pt[1:]):
        d.append(d[-1] + sum((r[j] - q[j]).length for j in range(0, n, 8)) / 12)
    b.grid(pt, lambda i, j: rect('ring', j / n, 1 - d[i] / d[-1]), wrap=True)
    ys = F.ENG2_SEAL_Y * K
    sr = [[V((x, ys - y0, z + ax(ys).z - oy.z)) for x, z in r] for r in (inner(g['lip_r'] + 0.001), [(sx(F.ENG2_SEAL_Y) * 0.2180 * K * c, 0.2180 * K * s) for c, s in e])]
    b.grid(sr, lambda i, j: rect('dark', 0.1 + 0.8 * (j % 2), 0.1), wrap=True)
    return obj('nozzle_ring_' + side, b, nac, ax, y0)

