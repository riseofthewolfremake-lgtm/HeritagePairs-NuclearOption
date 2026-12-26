"""FI-44 round R6: the livery painter (numpy only; runs in Blender's Python for the bake and in plain Python for the stubs).

Every colour is a function of a surface point's PRE-SCALE position P (me262_spec frame), its normal N and its part name, never of its UV
(the A6M2 / Nimrod / LF-40 / Me 262 method): the paint is continuous across UV seams and part breaks, and a re-bake after a geometry change
(R4 hook recess, any re-pack of the atlas) puts every pattern and marking back on the same spot of the aircraft.

Reused READ ONLY (nothing under blender/me262 or blender/lf40 is edited):
  blender/me262/me262_liveries.py   body / wing / fin tables, panel cells, side reading frame, chevrons, top colours
  blender/lf40/lf40_paint.py        the LF-40 patterns (shard_index, slab_cells, pick_q, fixed-cloud thresholds) and the PALA emblem
                                    without the ring blocks (LF-40 R6 attempt 2)
  blender/v2/textures tex_lib / faction_marks   fbm, smoothstep, stroke font, SDF emblems

  groups(names, P, N)                   part classes per texel
  scheme_colour(key, P, N, G, aa)       pattern + lower colour (the colour the seam row compares)
  paint(key, P, N, names, aa, lines)    final RGB (0-1) + report (mark texel counts, hinge check)
"""
import math, os, sys, types
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p_ in (HERE, os.path.join(ROOT, 'blender', 'me262'), os.path.join(ROOT, 'blender', 'lf40'), os.path.join(ROOT, 'blender', 'v2', 'textures'),
           os.path.join(ROOT, 'blender')):
    if p_ not in sys.path:
        sys.path.append(p_)
if 'bpy' not in sys.modules:                     # tex_lib imports bpy for its image io only
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.modules['bpy'] = types.ModuleType('bpy')
import tex_lib as T                              # noqa: E402
import faction_marks as FM                       # noqa: E402
import me262_spec as S                           # noqa: E402
import me262_liveries as ML                      # noqa: E402
import lf40_paint as LP                          # noqa: E402
import fi44_liv as LV                            # noqa: E402

F32 = np.float32


def hexc(h):
    return np.array(LV.hexc(h), F32)


def put(col, cov, rgb):
    cov = np.broadcast_to(np.clip(np.asarray(cov, F32), 0, 1), (len(col),))[:, None]
    return col * (1 - cov) + np.asarray(rgb, F32)[None, :] * cov


def _inside(d, aa):
    return T.smoothstep(aa, -aa, d).astype(F32)


# ============================================================================================ part classes
FUS_PARTS = ('fus_nose', 'root', 'fus_rear', 'fus_tail', 'port_plugs', 'pack57_collar', 'sensor_window', 'stab_boss_', 'airbrake_')
WING_PARTS = ('wing_', 'flap_', 'aileron_', 'slat_')


def groups(names, P, N):
    """names: (K,) part name per point ('port_plugs~sleeves' = the four port caps: airframe paint, no soot). -> dict of bool masks."""
    part = np.asarray(names).astype(str)

    def pre(*ps):
        m = np.zeros(len(part), bool)
        for p in ps:
            m |= np.char.startswith(part, p)
        return m
    G = dict(fus=pre(*FUS_PARTS), wing=pre(*WING_PARTS), flap=pre('flap_'), aileron=pre('aileron_'), slat=pre('slat_'), rudder=pre('rudder'),
             stab=pre('stab_L_visible', 'stab_R_visible'), nac=pre('nacelle_'), door=pre('door_'), leg=pre('gear_'), rack=pre('irm_rack_'),
             sleeve=pre('port_plugs~sleeves'), hinge=pre(*LV.HINGE_PARTS), airbrake=pre('airbrake_'))
    ax = np.abs(P[:, 0])
    root = part == 'root'
    G['root_part'] = root
    G['wing'] |= root & (ax > 0.80)                               # wing carry-through / root fairing outboard of the body (me262_liveries)
    G['fus'] &= ~G['wing']
    G['fin'] = G['rudder'] | (np.char.startswith(part, 'fus_tail') & (P[:, 2] > 0.78) & (ax < 0.25))
    G['fus'] &= ~G['fin']
    G['under_part'] = G['door'] | G['leg'] | G['rack']           # doors, gear legs, the 12-rail racks: the lower colour (design 9: racks per row)
    return G


# ============================================================================================ patterns (LF-40 family, FI-44 rows)
def pattern(key, P, N, G):
    sc = LV.SCHEMES[key]
    n = len(P)
    pt = sc['pattern']
    if pt == 'shards':
        pal = np.stack([hexc(h) for h, _ in sc['shards']])
        return pal[LP.shard_index(P, sc, sc['seed'])]
    if pt == 'pixel':
        pm = sc['pixel_m']
        Pc = (np.floor(P / pm) + 0.5).astype(F32) * pm
        fn = (lambda X: T.fbm(X.astype(F32), 1.0 / sc['cluster_m'], 3, seed=sc['seed']))
        cum = np.cumsum([s for _, s in sc['pixels']])[:-1]
        return LP.pick_q(fn(Pc), sc['pixels'], LP._thr(fn, cum))
    if pt == 'splinter':
        u = LP.slab_cells(P, LP.SPLINTER_DIRS, sc['splinter_w'], sc['seed'])
        cum = list(np.cumsum([s for _, s in sc['shards']])[:-1])
        return LP.pick_q(u, sc['shards'], cum)
    if pt == 'panels':
        cells = ML.panel_cells(P, G)                              # the Me 262 panel stations (bake_me262_maps): tones follow the panels
        t = ((cells * 2654435761) % 1009) / 1008.0 * 2 - 1
        return np.tile(hexc(sc['base']), (n, 1)) * (1 + sc['panel_tone'] * t[:, None]).astype(F32)
    if pt == 'counter':                                           # BDF Navy Gray: lighter grey on the surfaces facing up, as the stock trainer
        lo, hi = sc['top_nz']
        col = put(np.tile(hexc(sc['base']), (n, 1)), T.smoothstep(lo, hi, N[:, 2]), hexc(sc['top']))
        t = ((panel_cells_pos(P) * 2654435761) % 1009) / 1008.0 * 2 - 1   # +-panel_tone per panel, by position only (no part class)
        return col * (1 + sc['panel_tone'] * t[:, None]).astype(F32)
    if pt == 'blotch':
        fn = (lambda X: T.fbm(X.astype(F32), 0.95, 3, seed=31))
        thr = LP._thr(fn, 1 - sc['cover'])[0]
        return put(np.tile(hexc(sc['base']), (n, 1)), T.smoothstep(thr - 0.010, thr + 0.010, fn(P)), hexc(sc['camo']))
    raise ValueError(pt)


def panel_cells_pos(P):
    """panel id per point from its POSITION only (no part class, so a part break never changes a panel's tone: the seam row's frame jumps
    stay 0; BDF Navy Gray panel tones): fuselage frames (the Me 262 panel stations) x upper / lower x side inside the body half width; outboard, span bands x chord bins
    (wings, nacelles, tailplane); the fin above the tailplane by span x height. Panel bands stay clear of the part breaks they would cut."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    fr = np.array([3.62, 3.05, 2.45, 1.95, 1.45, 0.62, -1.42, -2.0, -2.6, -3.2, -3.8, -4.4, -5.0, -5.55])
    _, _, hw, zw = ML.body_at(Y)
    side = (X > 0).astype(np.int64)
    fus = np.searchsorted(-fr, -Y) * 7 + (Z > zw) * 3 + side
    le, te = ML.wing_at(ax)
    f = (le - Y) / np.maximum(le - te, 1e-3)
    wng = np.searchsorted([1.05, 1.9, 2.9, 3.75, 4.6, 5.3], ax) * 5 + np.searchsorted([0.0, 0.30, 0.65, 1.0], f) + side * 97 + 300
    tail = Y < -4.75
    tl = 900 + np.searchsorted([0.7, 1.4], ax) + 5 * np.searchsorted([0.95, 1.55], Z) + 50 * side
    out = np.where(ax < hw + 0.04, fus, wng)
    out = np.where(tail & (ax >= hw + 0.04), tl, out)
    out = np.where(tail & (Z > 0.78) & (ax < 0.25), 950 + 5 * np.searchsorted([1.10, 1.55], Z) + np.searchsorted([-5.6], Y), out)
    return out.astype(np.int64)


AA_PATTERNS = ('shards', 'pixel', 'splinter')


def pattern_aa(key, P, N, G, aa):
    """hard pattern edges antialiased over the texel footprint (lf40_paint.pattern_aa: four tetrahedron taps in the tangent plane)."""
    if LV.SCHEMES[key]['pattern'] not in AA_PATTERNS or not aa:
        return pattern(key, P, N, G)
    rho = F32(LP.AA_RHO * aa)
    acc = np.zeros((len(P), 3), F32)
    for t in LP._TETRA:
        tt = t[None, :] - (N @ t)[:, None] * N
        acc += pattern(key, (P + rho * tt).astype(F32), N, G)
    return acc / F32(len(LP._TETRA))


_DZ = None


def demarc_vec(y):
    global _DZ
    if _DZ is None:
        ys = np.arange(-6.6, 4.2001, 0.002)
        _DZ = (ys, np.array([LV.demarc_z(float(v)) for v in ys], F32))
    return np.interp(y, _DZ[0], _DZ[1]).astype(F32)


def under_cov(P, N, G, aa):
    """lower-colour coverage: fuselage (incl. the root fairing inboard of |x| 0.80, airbrakes, stab-root fairings) below DEMARC and not
    facing up; wings / tailplane / nacelles by the normal; fin none; doors, legs, racks all."""
    zd = demarc_vec(P[:, 1])
    nz = N[:, 2]
    c_f = T.smoothstep(zd + aa, zd - aa, P[:, 2]) * (1 - T.smoothstep(LV.UP_NZ - 0.04, LV.UP_NZ + 0.04, nz))
    c_n = T.smoothstep(LV.UNDER_NZ + 0.04, LV.UNDER_NZ - 0.04, nz)
    cov = np.where(G['fus'], c_f, np.where(G['wing'] | G['stab'] | G['nac'], c_n, 0.0)).astype(F32)
    cov[G['under_part']] = 1.0
    return cov


def scheme_colour(key, P, N, G, aa):
    """pattern + lower colour (+ the door colour of the schemes without one): the colour the scheme gives a point before any marking."""
    sc = LV.SCHEMES[key]
    col = pattern_aa(key, P, N, G, aa)
    if 'nose' in sc:                                              # dark nose cone ahead of a station (BDF Navy Gray, as the stock trainer)
        h, y0 = sc['nose']
        col = put(col, np.where(G['fus'], T.smoothstep(y0 - aa, y0 + aa, P[:, 1]), 0.0), hexc(h))
    if 'under' in sc:
        col = put(col, under_cov(P, N, G, aa), hexc(sc['under']))
    elif 'door' in sc:
        col[G['under_part']] = hexc(sc['door'])
    return col


# ============================================================================================ markings
def _ink(key):
    sc = LV.SCHEMES[key]
    base = hexc(sc.get('base') or (sc.get('pixels') or sc.get('shards') or sc.get('tones'))[0][0])
    return hexc(sc.get('stencil', '#8F8986')) if float(base.mean()) < 0.25 else hexc('#161616')


def _box_cov(P, y, half_w, aa):
    return np.minimum(_inside(np.maximum(y[0] - P[:, 1], P[:, 1] - y[1]), aa), _inside(np.abs(P[:, 0]) - half_w, aa))


def wing_emblem_uv(P, N, sgn, e):
    """emblem frame on one wing: top seen from above (nose up), bottom seen from below (mirror), never mirrored to the viewer."""
    top = N[:, 2] > 0
    pu = np.where(top, P[:, 0] - sgn * e['x'], -(P[:, 0] - sgn * e['x']))
    return pu, P[:, 1] - e['y'], top


def serial_frame():
    """fin serial box: centre (yc, zc), half extents (bw, bh) in pre-scale m; between the fin LE and the rudder front at the box's top."""
    fs = LV.FIN_SERIAL
    h = fs['height']
    zc = fs['z'] + h / 2
    _, wtxt = T.glyph_segments(LV.SCHEMES['pala_desertsplinter']['serial'], h)
    bw, bh = wtxt / 2 + fs['margin'], h / 2 + fs['margin']
    yc = 0.5 * (ML.fin_le(zc + bh) + LV.RUDDER_FRONT_Y)
    return yc, zc, bw, bh, wtxt


def paint_marks(key, P, N, G, col, aa):
    """common markings + faction marks into col (in place). -> (counts {name: texels with coverage > 0.5}, union mask, hinge report)"""
    sc = LV.SCHEMES[key]
    n = len(P)
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    nz = N[:, 2]
    counts = {}
    any_m = np.zeros(n, bool)
    ink = _ink(key)

    def add(name, mask, cov, rgb):
        if mask.any():
            c_ = np.clip(np.broadcast_to(np.asarray(cov, F32), (int(mask.sum()),)), 0, 1)
            col[mask] = put(col[mask], c_, rgb)
            counts[name] = counts.get(name, 0) + int((c_ > 0.5).sum())
            mm = np.zeros(n, bool); mm[mask] = c_ > 0.02
            any_m[:] |= mm

    hinge_ink = {}

    # --- anti-glare panel ahead of the windscreen; dielectric panels where the FuG 16 mast / FuG 25a rod stood (design 9)
    ag = LV.ANTIGLARE
    m = G['fus'] & (nz > 0.35) & (Y > ag['y'][0] - 0.05) & (Y < ag['y'][1] + 0.05) & (ax < ag['half_w'] + 0.05)
    add('antiglare', m, _box_cov(P[m], ag['y'], ag['half_w'], aa), hexc(sc['glare']))
    sp, be = LV.SPINE_PANEL, LV.BELLY_PANEL
    m = G['fus'] & (nz > 0.55) & (Y > sp['y'][0] - 0.05) & (Y < sp['y'][1] + 0.05)
    add('dielectric', m, _box_cov(P[m], sp['y'], sp['half_w'], aa), hexc(LV.DIELECTRIC))
    m = G['fus'] & (nz < -0.55) & (Y > be['y'][0] - 0.05) & (Y < be['y'][1] + 0.05)
    add('dielectric_belly', m, _box_cov(P[m], be['y'], be['half_w'], aa), hexc(LV.DIELECTRIC))
    # --- intake lip ring (thin dark erosion band on the outer cowl lip)
    d = LV.LIP_Y - Y
    m = G['nac'] & (d < 0.06) & (d > -0.05)
    add('lip', m, 1.0, hexc(sc['lip']))
    # --- faction emblems: upper and lower outer wing (fixed panel only, outboard of the rack), both fuselage sides
    e = LV.EMBLEM_WING
    for sgn, s in ((-1, 'L'), (1, 'R')):
        near = G['wing'] & (np.sign(X) == sgn) & (np.abs(ax - e['x']) < e['width']) & (np.abs(Y - e['y']) < e['width'])
        m = near & ~G['hinge']
        if m.any():
            pu, pv, top = wing_emblem_uv(P[m], N[m], sgn, e)
            for cv, rgb in LP.mark_layers(sc['mark'], pu, pv, e['width'], aa):
                add(f'emblem_wing_top_{s}', m, np.where(top, cv, 0.0), rgb)
                add(f'emblem_wing_under_{s}', m, np.where(top, 0.0, cv), rgb)
        mh = near & G['hinge']                                     # gate: an emblem HINGE_CLEAR_M larger all round puts no ink on a moving part
        if mh.any():
            pu, pv, top = wing_emblem_uv(P[mh], N[mh], sgn, e)
            w2 = e['width'] + 2 * LV.HINGE_CLEAR_M
            cmax = np.zeros(int(mh.sum()), F32)
            for cv, _ in LP.mark_layers(sc['mark'], pu * e['width'] / w2, pv * e['width'] / w2, e['width'], aa):
                cmax = np.maximum(cmax, cv)
            hinge_ink[f'emblem_wing_{s}'] = int((cmax > 0.02).sum())
    fe = LV.EMBLEM_FUS
    zt, zb, _, _ = ML.body_at(np.float32(fe['y']))
    zc = float(0.5 * (zt + zb))
    for sgn, s in ((-1, 'L'), (1, 'R')):
        m = G['fus'] & (np.sign(X) == sgn) & (np.abs(N[:, 0]) > 0.30) & (np.abs(Y - fe['y']) < fe['width'] * 0.8) & (np.abs(Z - zc) < fe['width'] * 0.8)
        if m.any():
            pu, pv = ML.side_uv(P[m], fe['y'], zc)
            for cv, rgb in LP.mark_layers(sc['mark'], pu, pv, fe['width'], aa):
                add(f'emblem_fus_{s}', m, cv, rgb)
    # --- boxed 4-digit fin serial on both fin faces, never across the rudder hinge
    fs = LV.FIN_SERIAL
    yc, zc, bw, bh, wtxt = serial_frame()
    side = np.abs(N[:, 0]) > 0.30
    for sgn, s in ((-1, 'L'), (1, 'R')):
        m = side & G['fin'] & ~G['rudder'] & (np.sign(X) == sgn) & (np.abs(Z - zc) < bh + 0.05) & (np.abs(Y - yc) < bw + 0.05)
        if m.any():
            pu, pv = ML.side_uv(P[m], yc, zc)
            add(f'serial_{s}', m, ML.text_cov(pu, pv, sc['serial'], fs['height'], fs['stroke'], aa), ink)
            add('serial_box', m, ML.cover(ML.box_outline_sd(pu, pv, bw, bh, fs['box']), aa), ink)
    mh = G['rudder'] & side & (np.abs(Z - zc) < bh + 0.05)
    if mh.any():
        pu, pv = ML.side_uv(P[mh], yc, zc)
        c_ = ML.cover(ML.box_outline_sd(pu, pv, bw + LV.HINGE_CLEAR_M, bh, fs['box']), aa)
        hinge_ink['serial'] = int((c_ > 0.02).sum())
    # --- NO STEP on the inner and outer flaps (upper surface; the stencil is ON the flap and stays inside it)
    ns = LV.NOSTEP
    for lo, hi in (S.FLAP_IN, S.FLAP_OUT):
        xc = 0.5 * (lo + hi)
        _, te = ML.wing_at(np.float32(xc)); ycn = float(te) + ns['dy_from_te']
        for sgn in (1, -1):
            m = G['flap'] & (nz > 0.3) & (np.sign(X) == sgn) & (np.abs(ax - xc) < 0.5)
            add('no_step', m, ML.text_cov(X[m] - sgn * xc, Y[m] - ycn, ns['text'], ns['height'], ns['stroke'], aa), ink)
    # --- ejection-seat warning triangle + RESCUE + arrow aft, under the windscreen sill (both sides)
    rs = LV.RESCUE
    m = G['fus'] & (np.abs(N[:, 0]) > 0.5) & (np.abs(Y - rs['y']) < 0.22) & (np.abs(Z - rs['z']) < 0.20)
    if m.any():
        pu, pv = ML.side_uv(P[m], rs['y'], rs['z'])
        t = rs['tri']
        sd = FM.sd_poly(pu, pv, [(0.0, t * 0.55), (-t * 0.5, -t * 0.32), (t * 0.5, -t * 0.32)])
        add('rescue_tri', m, FM.cover(sd, aa), hexc(LV.RED))
        add('rescue_tri_fill', m, FM.cover(sd + 0.012, aa), hexc(LV.WARN_YELLOW))
        ex = T.seg_dist(pu, pv, [(0.0, t * 0.27, 0.0, -t * 0.05)])
        dot = np.hypot(pu, pv + t * 0.16)
        add('rescue_tri_mark', m, np.maximum(T.smoothstep(0.0075 + aa, 0.0075 - aa, ex), T.smoothstep(0.009 + aa, 0.009 - aa, dot)), hexc('#141414'))
        tx = T.text_mask(pu, pv + t * 0.62, ['RESCUE'], rs['text_h'], 0.15 * rs['text_h'])
        # side_uv reads nose -> tail on the left side and tail -> nose on the right, so 'aft' is +u on the left and -u on the right: the arrow
        # sits at the aft end of the word and points aft on BOTH sides (r6 look 2026-12-18: the first bake pointed it forward on the left)
        aft = np.where(X[m] < 0, 1.0, -1.0).astype(F32)
        ar = T.seg_dist(aft * pu, pv + t * 0.62, [(0.075, 0.0, 0.15, 0.0), (0.15, 0.0, 0.125, 0.016), (0.15, 0.0, 0.125, -0.016)])
        add('rescue', m, np.maximum(tx, T.smoothstep(0.004 + aa, 0.004 - aa, ar)), hexc(LV.RED))
    # --- red intake-danger chevrons round both intake lips (me262_liveries.chevrons: the lip and nacelle axis are unchanged on the FI-44)
    sel, cv = ML.chevrons(P, N, G, LV.CHEVRONS, aa)
    add('chevrons', sel, cv[sel], hexc(LV.RED))
    return counts, any_m, hinge_ink


def weather(key, P, N, G, col, lines, marks):
    """restrained wear (LF-40 / Me 262 level): +-3 % tone, gun soot aft of the four 30 mm ports, heat tint on the nacelle tails, light LE
    wear, panel lines / fasteners darkened, walkways (lines B channel) in the glare colour. -> col, heat-tint texel count"""
    sc = LV.SCHEMES[key]
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    col = col * (1.0 + 0.03 * (T.fbm(P.astype(F32), 0.8, 3, seed=7) - 0.5) * 2)[:, None]
    for (mx, my, mz) in S.MK108_MUZZLES.values():
        k = np.exp(-(((ax - abs(mx)) / 0.05) ** 2 + ((Z - mz) / 0.05) ** 2)) * np.clip(1 - (my - Y) / 0.7, 0, 1) * (Y < my)
        m = G['fus'] & ~G['sleeve'] & (k > 0.02)
        col[m] = put(col[m], 0.45 * k[m], hexc('#1A1816'))
    ht = LV.HEAT_TINT
    m = G['nac'] & (Y < ht['y'][1])
    heat = 0
    if m.any():
        t = np.clip((ht['y'][1] - Y[m]) / (ht['y'][1] - ht['y'][0]), 0, 1)
        ang = np.arctan2(Z[m] - ML.nacelle_axis_z(Y[m]), (ax[m] - S.NACELLE_X))
        band = 0.5 + 0.5 * np.sin(3.0 * ang + 1.3 * T.fbm(P[m].astype(F32), 6.0, 2, seed=21))
        tint = hexc(ht['colours'][1])[None, :] * (1 - band[:, None]) + hexc(ht['colours'][2])[None, :] * band[:, None]
        w_ = (0.55 * t ** 1.4)[:, None]
        c = col[m] * (1 - w_) + tint * w_                        # straw / blue heat colours toward the nozzle (per-texel tint)
        col[m] = put(c, 0.30 * t ** 2.2, hexc(ht['colours'][0]))   # soot at the very end
        heat = int((t > 0.5).sum())
    le, te = ML.wing_at(ax)
    c = (le - Y) / np.maximum(le - te, 1e-3)
    f = T.fbm(P.astype(F32), 55.0, 2, seed=11)
    lead = G['wing'] & (c < 0.02) & (f > 0.70) & ~marks
    col[lead] = col[lead] * 1.11
    if lines is not None:
        L, R, Wk = lines[:, 0], lines[:, 1], lines[:, 2]
        col = col * (1 - 0.16 * L - 0.06 * R)[:, None]
        col = put(col, 0.85 * Wk, hexc(sc['glare']))
    return col, heat


def paint(key, P, N, names, aa, lines=None, G=None):
    """-> final colour (K, 3) in 0-1, report dict (marks, hinge_ink, shares), scheme colour (pattern + under, for the seam row)."""
    P = np.asarray(P, F32); N = np.asarray(N, F32)
    G = groups(names, P, N) if G is None else G
    base = scheme_colour(key, P, N, G, aa)
    col = base.copy()
    counts, marks, hinge_ink = paint_marks(key, P, N, G, col, aa)
    col, heat = weather(key, P, N, G, col, lines, marks)
    counts['heat_tint'] = heat
    rep = dict(marks=counts, hinge_ink=hinge_ink, mark_texels=int(marks.sum()),
               under_share=float((under_cov(P, N, G, aa) > 0.5).mean()) if 'under' in LV.SCHEMES[key] else 0.0)
    return np.clip(col, 0, 1).astype(F32), rep, base


def seam_stats(P, N, names, base, radius=0.006, tol=0.08, max_pts=2500000, seed=44, min_dot=0.85, recolour=None):
    """pairs of points on two DIFFERENT parts within `radius` (m, pre-scale): share whose scheme colours differ by more than tol (max channel),
    overall and per part pair ('break'). Only pairs whose normals agree (dot >= min_dot): two faces continuing one surface across the break
    (a slat nose tucked over the hidden wing nose, or a skin and the face under it, are not a visible seam). Same-cell pairs of a radius grid.
    Two texels 6 mm apart also jump where a crisp camo edge runs between them (same_pairs / same_jumps = that rate inside one part). The DEFECT
    count is `frame_jumps`: recolour(P_i, N_i, part_j) = the colour point i would get had it belonged to part j; it differs from point i's own
    colour only where a part is painted in its own frame / class (the gated number; doors in the lower colour are listed apart, by design)."""
    rng = np.random.default_rng(seed)
    idx = np.arange(len(P)) if len(P) <= max_pts else rng.choice(len(P), max_pts, replace=False)
    Q = np.floor(P[idx] / radius).astype(np.int64)
    part = np.asarray(names)[idx]
    pid = np.unique(part, return_inverse=True)[1]
    key = (Q[:, 0] * 73856093) ^ (Q[:, 1] * 19349663) ^ (Q[:, 2] * 83492791)
    order = np.argsort(key, kind='stable')
    ks = key[order]
    # same-cell pairs only (cheap, enough samples at 2M texels): consecutive runs of the sorted key
    pairs = jumps = 0
    same_pairs = same_jumps = 0          # baseline: pairs inside ONE part (a crisp camo edge between two texels 6 mm apart jumps anyway)
    breaks = {}
    where = {}
    xi, xj, xn = [], [], []
    starts = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
    ends = np.r_[starts[1:], len(ks)]
    for a, b in zip(starts, ends):
        if b - a < 2:
            continue
        ii = idx[order[a:b]]; pp = pid[order[a:b]]
        multi = len(np.unique(pp)) >= 2
        if not multi and (b - a > 6 or (a // 1) % 7):      # baseline: every 7th single-part cell
            continue
        for i in range(b - a):
            for j in range(i + 1, b - a):
                if np.linalg.norm(P[ii[i]] - P[ii[j]]) > radius or float(N[ii[i]] @ N[ii[j]]) < min_dot:
                    continue
                jmp = float(np.abs(base[ii[i]] - base[ii[j]]).max()) > tol
                if pp[i] == pp[j]:
                    same_pairs += 1; same_jumps += jmp
                    continue
                pairs += 1; jumps += jmp
                nm = '|'.join(sorted((str(names[ii[i]]), str(names[ii[j]]))))
                e = breaks.setdefault(nm, [0, 0]); e[0] += 1; e[1] += jmp
                if jmp:
                    where.setdefault(nm, []).append([round(float(v), 3) for v in P[ii[i]]])
                xi.append(ii[i]); xj.append(ii[j]); xn.append(nm)
    out = dict(pairs=pairs, jumps=jumps, same_pairs=same_pairs, same_jumps=same_jumps, breaks={k: tuple(v) for k, v in breaks.items()},
               where={k: v[:6] for k, v in where.items()})
    if recolour is not None and xi:
        xi = np.asarray(xi); xj = np.asarray(xj)
        c = recolour(P[xi], N[xi], np.asarray(names)[xj])
        fj = np.abs(c - base[xi]).max(1) > tol
        door = np.array(['door_' in n for n in xn])
        fb = {}
        for n_, f_ in zip(xn, fj):
            e = fb.setdefault(n_, [0, 0]); e[0] += 1; e[1] += int(f_)
        out.update(frame_jumps=int(fj[~door].sum()), frame_jumps_doors=int(fj[door].sum()), frame_breaks={k: tuple(v) for k, v in fb.items() if v[1]})
    return out
