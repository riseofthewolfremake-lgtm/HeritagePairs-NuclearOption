"""Me 262 R6 liveries (design 7 / 14 R6): seven livery textures (8 menu rows) + the skin set that goes with them, baked from the MODEL.

  blender --background <me262.blend> --python-exit-code 1 --python blender/me262/me262_liveries.py -- [--tex <dir>] [--lines <png>] [--no-dmg]

Every skin triangle of the shared atlas (material me262_skin, the active UV layer) is rasterised to 2048 x 2048 texels with its world
position, normal and part. All paint is evaluated per texel from the PRE-SCALE 3D position (me262_spec frame: x right, y forward, z up)
and the part name, never from fixed UV pixels: when R5 (or any later round) changes the geometry and the atlas re-packs, running this
script again puts every pattern and mark back on the same spot of the aircraft. Numbers live in textures/liveries/me262_schemes.json.

Inputs:  the .blend; <tex>/me262_skin_lines.png from bake_me262_maps.py run on the SAME .blend just before (R lines, G fasteners,
         B walkway paint). Its texels are checked against this atlas (lines on uncovered texels => stale => abort).
Outputs (in <tex>, default <blend dir>/../textures_me262):
  me262_livery_<key>.png x7   the seven liveries (2048, sRGB)
  me262_skin_b.png            = the JG 7 livery (default base colour of the paint material)
  me262_skin_m.png            metallic (RGB) + smoothness (A), panel lines rougher
  me262_skin_dmg_b.png / _n   hole-order damage map + damage normals (hole_damage189, unless --no-dmg)
  me262_liveries.json         menu table for ME262Build (texture, name, faction, both, glossiness, top colours)
  me262_atlas_manifest.json   atlas guard: per-part UV hash + sha of every texture painted on this atlas
  me262_liveries_report.json  bake statistics (coverage, mark texel counts, pattern shares) read by tools/stub_tests_me262_r6.py
No reference file is opened (no refs path in this file). Marks: faction emblems (faction_marks.py redraws), our own SDF cross marking
(late-war bracket style, JG 7 row only), no other national emblem, our own running-hound silhouette, tex_lib stroke font for numbers and stencils.
"""
import os, sys, json, math, types
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for p_ in (HERE, os.path.join(ROOT, 'blender', 'v2', 'textures'), os.path.join(ROOT, 'blender')):
    if p_ not in sys.path:
        sys.path.insert(0, p_)
try:
    import bpy
except ImportError:                       # plain Python (stub tests): the paint functions are numpy only
    bpy = None
    sys.modules.setdefault('bpy', types.ModuleType('bpy'))
import tex_lib as T
import faction_marks as FM
import me262_spec as S

F32 = np.float32
RES = 2048
DATA = os.path.join(HERE, 'textures', 'liveries', 'me262_schemes.json')
SKIN_MAT = 'me262_skin'


def log(*a):
    print('[me262 liv]', *a)


def load_data(path=DATA):
    return json.load(open(path, encoding='utf-8'))


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], F32)


def put(col, cov, rgb):
    cov = np.broadcast_to(np.clip(np.asarray(cov, F32), 0, 1), (len(col),))[:, None]
    return col * (1 - cov) + np.asarray(rgb, F32)[None, :] * cov


def cover(sd, aa):
    """signed distance (< 0 inside) -> anti-aliased coverage"""
    return np.clip(0.5 - sd / (2.0 * max(aa, 1e-6)), 0, 1).astype(F32)


# ================================================================================================== geometry tables (me262_spec numbers)
def body_at(y):
    rows = sorted(S.BODY, key=lambda r: r[0])
    ys = [r[0] for r in rows]
    return tuple(np.interp(y, ys, [r[i] for r in rows]).astype(F32) for i in (1, 2, 3, 4))   # zt, zb, hw, zw


def wing_at(ax):
    W_ = getattr(S, 'WING_GEOM', S.WING)      # r8h: the mesh planform (measured rounded tip); aero table WING unchanged
    xs = [r[0] for r in W_]
    return np.interp(ax, xs, [r[1] for r in W_]).astype(F32), np.interp(ax, xs, [r[2] for r in W_]).astype(F32)


def fin_le(z):
    rows = sorted(S.FIN, key=lambda r: r[0])
    return float(np.interp(z, [r[0] for r in rows], [r[1] for r in rows]))


def nacelle_axis_z(y):
    (y0, z0), (y1, z1) = S.NACELLE_AXIS
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


# ================================================================================================== part groups
GROUP_PREFIX = dict(fus=('fus_nose', 'root', 'fus_rear', 'fus_tail'), wing=('wing_', 'flap_', 'aileron_', 'slat_'),
                    flap=('flap_',), aileron=('aileron_',), slat=('slat_',), rudder=('rudder',), stab=('stab_', 'elevator_'),
                    nac=('nacelle_', 'oil_ring_'), door=('door_',), leg=('gear_',))


def groups(part, P, N):
    """part: (K,) array of part names per texel; P pre-scale positions; N normals -> dict of boolean masks (one class per texel)."""
    part = np.asarray(part).astype(str)
    def pre(*ps):
        m = np.zeros(len(part), bool)
        for p in ps:
            m |= np.char.startswith(part, p)
        return m
    G = {k: pre(*v) for k, v in GROUP_PREFIX.items()}
    ax = np.abs(P[:, 0])
    root = part == 'root'
    G['wing'] |= root & (ax > 0.80)                               # wing carry-through / root fairing outboard of the body (bake_me262_maps)
    G['fus'] &= ~G['wing']
    G['fin'] = G['rudder'] | (pre('fus_tail') & (P[:, 2] > 0.78) & (ax < 0.25))
    G['fus'] &= ~G['fin']
    G['under_part'] = G['door'] | G['leg']
    G['root_part'] = root                                         # r5r6k: wing-root fairing part (jg7 'fillet' blend)
    return G


# ================================================================================================== patterns
def voronoi(P, cell, seed, stretch=(1, 1, 1), rot_deg=0.0, yaw_deg=0.0):
    """cell id of a jittered 3D grid Voronoi (straight edges = hard splinter / shard boundaries).
    yaw_deg (r5r6a): turns the lattice about z first. With yaw 0 and rot 0 the near-cubic cells cut the fuselage / nacelle sides on
    vertical lines that look like part edges (art review r5r6 item 4); a lattice turned about two axes gives slanted splinter edges."""
    Q = P.astype(np.float64).copy()
    if yaw_deg:
        b = math.radians(yaw_deg)
        x, y = Q[:, 0].copy(), Q[:, 1].copy()
        Q[:, 0] = x * math.cos(b) - y * math.sin(b)
        Q[:, 1] = x * math.sin(b) + y * math.cos(b)
    a = math.radians(rot_deg)
    y, z = Q[:, 1].copy(), Q[:, 2].copy()
    Q[:, 1] = y * math.cos(a) + z * math.sin(a)
    Q[:, 2] = -y * math.sin(a) + z * math.cos(a)
    Q = Q / (np.array(stretch, np.float64) * cell)
    base = np.floor(Q).astype(np.int64)
    best = np.full(len(P), 1e9); bid = np.zeros(len(P), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cc = base + np.array([dx, dy, dz])
                h = ((cc[:, 0] * 73856093) ^ (cc[:, 1] * 19349663) ^ (cc[:, 2] * 83492791) ^ seed) & 0x7FFFFFFF
                jit = np.stack([((h >> s) & 1023) / 1023.0 for s in (3, 13, 23)], -1)
                d = np.sum((Q - (cc + 0.15 + 0.7 * jit)) ** 2, -1)
                upd = d < best
                best[upd] = d[upd]; bid[upd] = h[upd]
    return bid


def pick(ids, palette):
    u = (ids % 10007) / 10007.0
    edges = np.cumsum([w for _, w in palette]); edges = edges / edges[-1]
    k = np.searchsorted(edges, u, side='right').clip(0, len(palette) - 1)
    cols = np.stack([hexc(h) for h, _ in palette])
    return cols[k], k


_CDF = {}


def fixed_cdf(freq, octaves, seed, n=40):
    """sorted fbm values on a fixed lattice that does not depend on the mesh (box 12.6 x 10.6 x 3.8 m around the aircraft). Pattern
    thresholds taken from it are a property of the 3D field alone, so a re-bake after a geometry change keeps every blotch / spot where
    it was (a quantile over the mesh's own texels would shift the edges when the texel set changes; stub density test)."""
    k = (freq, octaves, seed, n)
    if k not in _CDF:
        g = np.stack(np.meshgrid(np.linspace(-6.3, 6.3, n), np.linspace(-6.5, 4.1, n), np.linspace(-1.6, 2.2, n), indexing='ij'), -1)
        _CDF[k] = np.sort(T.fbm(g.reshape(-1, 3).astype(F32), freq, octaves, seed=seed))
    return _CDF[k]


def cdf_quantile(q, cdf):
    return float(np.interp(q, np.linspace(0, 1, len(cdf)), cdf))


def panel_cells(P, G):
    """integer panel id per texel from the panel-line stations (bake_me262_maps): tone variation follows the panels, not a checker."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    fr = np.array([3.62, 3.05, 2.45, 1.95, 1.45, 0.62, -1.42, -2.0, -2.6, -3.2, -3.8, -4.4, -5.0, -5.55])
    cid = np.searchsorted(-fr, -Y) * 7 + (Z > body_at(Y)[3]) * 3 + (X > 0)
    le, te = wing_at(ax)
    f = (le - Y) / np.maximum(le - te, 1e-3)
    wid = np.searchsorted([1.3, 3.2, 3.8, 4.4, 5.0, 5.6], ax) * 5 + np.searchsorted([0.18, 0.62], f) + (X > 0) * 97 + 300
    nid = np.searchsorted([-1.35, -0.75, 0.25, 1.05, 1.55], Y) * 3 + (X > 0) + 600
    out = np.where(G['wing'], wid, np.where(G['nac'], nid, cid))
    out = np.where(G['stab'] | G['fin'], 900 + np.searchsorted([0.6, 1.2], ax) + 5 * np.searchsorted([1.25, 1.75], Z) + 50 * (X > 0), out)
    return out.astype(np.int64)


def voronoi2(P, cell, seed, stretch=(1, 1, 1)):
    """nearest and second-nearest cell of the same jittered grid as voronoi() (rot / yaw 0) plus the distance to their bisector in
    metres: lets a splinter edge be feathered instead of cut (liv2: sprayed freehand, not masked)."""
    Q = P.astype(np.float64) / (np.array(stretch, np.float64) * cell)
    base = np.floor(Q).astype(np.int64)
    n = len(P)
    b1 = np.full(n, 1e9); b2 = np.full(n, 1e9); i1 = np.zeros(n, np.int64); i2 = np.zeros(n, np.int64)
    s1 = np.zeros((n, 3)); s2 = np.zeros((n, 3))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cc = base + np.array([dx, dy, dz])
                h = ((cc[:, 0] * 73856093) ^ (cc[:, 1] * 19349663) ^ (cc[:, 2] * 83492791) ^ seed) & 0x7FFFFFFF
                jit = np.stack([((h >> s) & 1023) / 1023.0 for s in (3, 13, 23)], -1)
                site = cc + 0.15 + 0.7 * jit
                d = np.sum((Q - site) ** 2, -1)
                u1 = d < b1
                u2 = ~u1 & (d < b2)
                b2 = np.where(u1, b1, np.where(u2, d, b2)); i2 = np.where(u1, i1, np.where(u2, h, i2))
                s2 = np.where(u1[:, None], s1, np.where(u2[:, None], site, s2))
                b1 = np.where(u1, d, b1); i1 = np.where(u1, h, i1); s1 = np.where(u1[:, None], site, s1)
    sc_ = np.array(stretch, np.float64) * cell
    sep = np.linalg.norm((s2 - s1) * sc_, axis=1)
    edge = (b2 - b1) / np.maximum(2.0 * np.linalg.norm(s2 - s1, axis=1), 1e-9) * float(np.mean(sc_))   # distance to the bisector, ~metres
    return i1, i2, edge, sep


def spot_field(P, spacing, keep, seed, r_lo=0.30, r_hi=0.50, soft=0.45, warp=0.0, rough=0.0, a_lo=1.0, stretch=None, rscale=None):
    """liv2 sprayed mottle: one round spot per jittered 3D grid cell (spacing m), radius r_lo..r_hi x spacing, kept with probability
    `keep` (per texel array, 0..1: the density profile), soft edge over `soft` of the radius. -> (alpha 0..1, colour pick 0..1).
    Separate dots, never a network: the light ground stays the background (the old fbm threshold at 55-74 % left the ground as
    isolated light holes, which read as white splotches; user review 1 U4)."""
    Q = P.astype(np.float64) / spacing
    # r5r6j: 'stretch' (x, y, z) = spot elongation (y = along the fuselage; area-preserving if the product is 1); 'rscale' = per-texel
    # radius multiplier (spots grow into a touching lacy band / net). Both None = the r5r6i field byte for byte.
    # Clip guard: r_hi x (1 + rough) x max(rscale) must stay < 1.1 (only the 3 x 3 x 3 neighbour cells are searched)
    if stretch is not None:
        Q = Q / np.asarray(stretch, np.float64)[None, :]
    n = len(P)
    if warp:                                                     # irregular, cloud-like spots (sprayed freehand), not polka dots
        Pf = P.astype(F32)
        Q = Q + warp * np.stack([T.fbm(Pf, 1.6 / spacing, 2, seed=seed + 11 * i) - 0.5 for i in range(3)], -1) * 2.0
    edge_n = (T.fbm(P.astype(F32), 4.0 / spacing, 2, seed=seed + 5) - 0.5) * 2.0 * rough if rough else 0.0
    base = np.floor(Q).astype(np.int64)
    a = np.zeros(n); pick_ = np.zeros(n)
    keep = np.broadcast_to(np.asarray(keep, np.float64), (n,))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cc = base + np.array([dx, dy, dz])
                h = ((cc[:, 0] * 2654435761) ^ (cc[:, 1] * 40503) ^ (cc[:, 2] * 97781) ^ (seed * 668265263)) & 0x7FFFFFFF
                jit = np.stack([((h >> s) & 1023) / 1023.0 for s in (1, 11, 21)], -1)
                u = ((h * 1103515245 + 12345) & 0x7FFFFFFF) / 2147483647.0
                v = ((h * 22695477 + 1) & 0x7FFFFFFF) / 2147483647.0
                r = (r_lo + (r_hi - r_lo) * v) * (1.0 + edge_n)
                if rscale is not None:
                    r = r * rscale
                d = np.sqrt(np.sum((Q - (cc + 0.1 + 0.8 * jit)) ** 2, -1))
                s = np.clip((r - d) / (soft * r), 0, 1)
                s = s * s * (3 - 2 * s) * (u < keep) * (a_lo + (1.0 - a_lo) * (((h >> 17) & 1023) / 1023.0))
                up = s > a
                a = np.where(up, s, a); pick_ = np.where(up, ((h >> 7) & 1023) / 1023.0, pick_)
    return a.astype(F32), pick_.astype(F32)


def jg7_base(sc, P, N, G):
    """RLM 81 / 82 upper surfaces (sprayed splinter, feathered edges), RLM 76 undersides, sprayed 81 / 82 mottle on the fuselage /
    nacelle sides and the fin. liv2 (user review 1 U4: 'too aggressive ... particularly on the tail, too many white splotches'):
    reworked against the period photos and the museum JG 7 aircraft (liv2 research notes, kept outside the repo):
      - the upper colours come down the fuselage side to a soft wavy line (sides of the spine and canopy decking are 81 / 82);
      - below it small (~10-14 cm) soft-edged separate dots of 81 / 82 on 76, dense just under the line and thinning out to clean 76
        on the lower side (dots on a light ground, not light holes in a dark field);
      - a light sprayed 82 overspray over the mottled zone (the 76 ground there is never the clean underside value);
      - fin and rudder: the same dots, denser, plus 82 overspray and the upper colours on the fin's leading edge root fillet: the
        fin reads mid-tone green-grey, no white patches."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    n = len(P)
    c81, c82, c76 = hexc(sc['rlm81']), hexc(sc['rlm82']), hexc(sc['rlm76'])
    mt = sc.get('mottle', {})
    col = np.tile(c76, (n, 1))
    # splinter in PLAN view (z dropped), feathered over ~sc.splinter_soft metres
    Pp = P.copy(); Pp[:, 2] = 0.0
    i1, i2, edge, _ = voronoi2(Pp, 1.05, 262, stretch=(1.0, 1.45, 1.0))
    k1 = ((i1 % 10007) / 10007.0) < 0.52; k2 = ((i2 % 10007) / 10007.0) < 0.52
    ca = np.where(k1[:, None], c81[None, :], c82[None, :]); cb = np.where(k2[:, None], c81[None, :], c82[None, :])
    fe = T.smoothstep(0.0, float(mt.get('splinter_soft', 0.05)), edge)
    t = (0.5 + 0.5 * fe)[:, None]
    spl = ca * t + cb * (1 - t)
    wob = T.fbm(P.astype(F32), 1.6, 2, seed=19) - 0.5
    nz = N[:, 2]
    flat = G['wing'] | G['stab']
    upper_flat = flat & (nz > -0.02)
    body = G['fus'] | G['nac']
    zt, zb, hw_, zw_ = body_at(Y)
    # aft of y -4.25 the BODY top row is the fin-root fairing (zt 0.72-0.75 up to the stabiliser); the painted spine runs on the
    # fuselage line under it (0.52 at y -4.25 to 0.28 at the tail cone), so the fairing belongs to the fin, not to the side demarcation
    ts_ = (np.clip(Y, -6.4, -4.25) + 6.4) / 2.15
    zt = np.where(Y < -4.25, (0.28 + (0.52 - 0.28) * ts_).astype(F32), zt)
    h_rel = np.clip((Z - zb) / np.maximum(zt - zb, 0.05), 0, 1)
    nacz = nacelle_axis_z(Y)
    h_rel = np.where(G['nac'], np.clip((Z - (nacz - 0.40)) / 0.80, 0, 1), h_rel)
    # demarcation height on the body sides: h_line +- wobble, feathered over ~3 % of the height
    # r5r6f (art review: pale tail cone with sparse clumps): aft of the band the side line rises to 'line_tail' and the fin's dense dots
    # + 82 haze carry down the tail cone to 'tail_floor' (0..1 of the local height); tw = 0 ahead of y_tail0, 1 aft of y_tail1
    tw = (1 - T.smoothstep(float(mt.get('y_tail1', -4.10)), float(mt.get('y_tail0', -3.55)), Y)).astype(F32) if 'y_tail0' in mt \
        else np.zeros(n, F32)
    tw = np.where(G['fus'], tw, 0.0).astype(F32)
    l_fus = float(mt.get('line_fus', 0.60)) * (1 - tw) + float(mt.get('line_tail', mt.get('line_fus', 0.60))) * tw
    h_line = np.where(G['nac'], float(mt.get('line_nac', 0.62)), l_fus) + float(mt.get('line_wave', 0.07)) * wob * 2
    ls_ = float(mt.get("line_soft", 0.04))
    up_w = T.smoothstep(h_line - ls_, h_line + ls_, h_rel)
    tnz = mt.get('top_nz')
    if tnz:                                                      # r5r6k: soft ramp (art review of r5r6j: the hard nz 0.80 switch gave the
        # wing-root fillet a pixel-stepped edge against the spotted side and pale 76 pinholes where facet normals straddle 0.80);
        # 'top_nz' = [nz0, nz1, wob]: upper weight 0 -> 1 over nz0..nz1, the ramp centre shifted by wob x the line wobble (sprayed edge)
        sh_ = float(tnz[2]) * wob * 2 if len(tnz) > 2 else 0.0
        up_w = np.where(G['fus'], np.maximum(up_w, T.smoothstep(float(tnz[0]) + sh_, float(tnz[1]) + sh_, nz)), up_w)
    else:
        up_w = np.where(G['fus'] & (nz > 0.80), 1.0, up_w)            # flat up-facing tops (root fairing) always upper colour
    up_w = np.where(body, up_w, 0.0).astype(F32)                   # fin / rudder / wings: no body demarcation (liv2 fix)
    # fin root (body texels above the local spine at the tail) and the fin itself: the upper colours fade up into the fin mottle over
    # 'fin_root' metres above the spine line (no hard step at the part boundary)
    finr = G['fus'] & (Z > zt - 0.02) & (np.abs(X) < 0.25) & (Y < -4.2)
    fz = Z - zt + 0.05 * wob * 2
    fin_up = 1 - T.smoothstep(0.0, float(mt.get('fin_root', 0.25)), fz)
    up_w = np.where(finr, np.minimum(up_w, fin_up), up_w)
    up_w = np.where(G['fin'], fin_up, up_w).astype(F32)
    # r5r6j (art review of r5r6i: a solid 81 band ran along the tail cone and up the fin root under the tailplane; the photos end the
    # upper colours at the fin's leading-edge root and carry the fin mottle down the fin root and the rear tail cone): 'tail_cut' =
    # [y0, y1]: the body demarcation fades out from y0 to y1 (aft), and aft of it the fin spot field takes over (tcw 0 -> 1)
    tc = mt.get('tail_cut')
    tcw = np.zeros(n, F32)
    if tc:
        tca = (1 - T.smoothstep(float(tc[1]), float(tc[0]), Y)).astype(F32)
        tcw = np.where(G['fus'], tca, 0.0).astype(F32)
        up_w = (up_w * (1 - tca)).astype(F32)                    # also the rudder foot (fin_up near the low tail-cone spine)
    # r5r6k (art review of r5r6j): the wing-root fairing ('root' part) was split by a hard |x| 0.80 switch between the body (spotted
    # side) and the wing (solid upper colour above a hard nz -0.02 switch): a pixel-stepped edge and pale 76 pinholes on the fillet.
    # 'fillet' = {ax: [a0, a1], wob, nz: [n0, n1], y_front: [y0, y1], ax_front}: on the root part and the body the upper colour weight
    # ramps in over |x| a0..a1 (centre moved by wob x the line wobble; both thresholds raised by ax_front toward the part's front end
    # y0..y1, so the nose waist ahead of the fairing is untouched) and fades out only where the fairing turns under (nz n0..n1); the
    # root part runs through the body blend (no hard group switch), and the side spots fade out under the ramp (sprayed edge)
    fl_ = mt.get('fillet')
    rootp = G.get('root_part') if fl_ else None
    if rootp is not None and rootp.any():
        sh_f = float(fl_.get('ax_front', 0.0)) * T.smoothstep(float(fl_.get('y_front', [9.0, 9.5])[0]), float(fl_.get('y_front', [9.0, 9.5])[1]), Y)
        axf = np.abs(X) + float(fl_.get('wob', 0.0)) * wob * 2 - sh_f
        fw = T.smoothstep(float(fl_['ax'][0]), float(fl_['ax'][1]), axf) * T.smoothstep(float(fl_['nz'][0]), float(fl_['nz'][1]), nz)
        up_w = np.where(rootp | G['fus'], np.maximum(np.where(G['fus'], up_w, 0.0), fw), up_w).astype(F32)
        upper_flat = upper_flat & ~rootp
    else:
        rootp = np.zeros(n, bool)
    col[upper_flat] = spl[upper_flat]
    bm = body | G['fin'] | rootp
    col[bm] = col[bm] * (1 - up_w[bm, None]) + spl[bm] * up_w[bm, None]
    # mottle zone: body sides below the line and the fin / rudder
    fin = G['fin'] | finr
    # density: 'top' just under the line falling to 0 at line - 'depth'
    depth = np.where(G['nac'], float(mt.get('depth_nac', mt.get('depth', 0.42))), float(mt.get('depth', 0.42)))
    fexp = float(mt.get('fade_exp', 1.0))                        # > 1: long thin tail of the fade (gradual, no sharp band floor)
    dens_b = float(mt.get('dens_top', 0.80)) * T.smoothstep(h_line - depth, h_line - 0.02, h_rel) ** fexp
    if 'y_tail0' in mt:                                          # tail cone: fin density down to tail_floor, then a short fade
        tf = float(mt.get('tail_floor', 0.30))
        dens_t = float(mt.get('dens_tail', mt.get('dens_fin', 0.85))) * T.smoothstep(tf, tf + 0.18, h_rel)
        dens_b = np.maximum(dens_b, dens_t * tw)
    zf = np.clip((Z - 0.80) / 1.30, 0, 1)                        # fin height 0..1
    # r5r6i: 'fin_lo' = density at the fin root as a share of the tip density (photos: 76 ground low on the fin, the green mottle
    # heavier toward the top); default 0.75 = the r5r6f / r5r6g profile
    fin_lo = float(mt.get('fin_lo', 0.75))
    dens_f = float(mt.get('dens_fin', 0.85)) * (fin_lo + (1 - fin_lo) * zf)
    keep = np.where(fin, dens_f, dens_b)
    if tc:                                                       # fin density (root value) on the rear tail cone, fading at tail_floor
        tf = float(mt.get('tail_floor', 0.30))
        dens_tc = dens_f * np.where(finr, 1.0, T.smoothstep(tf, tf + 0.18, h_rel))
        keep = np.where(fin, keep, keep * (1 - tcw) + dens_tc * tcw)
    mot = (body & (nz > -0.60) & (up_w < 0.999)) | fin
    def _st(b):                                                  # r5r6j: optional spot elongation (x, y, z)
        return tuple(float(v) for v in b['stretch']) if 'stretch' in b else None
    a, pk = spot_field(P[mot], float(mt.get('spacing', 0.20)), keep[mot], 81, float(mt.get('r_lo', 0.30)), float(mt.get('r_hi', 0.46)),
                       float(mt.get('soft', 0.55)), float(mt.get('warp', 0.0)), float(mt.get('rough', 0.0)), float(mt.get('a_lo', 1.0)),
                       stretch=_st(mt))
    a = a * float(mt.get('alpha', 0.92))
    share81 = float(mt.get('share81', 0.55))
    # r5r6i: 'share81_fin' = brown share of the fin / fin-root spots (photos: the fin mottle is mostly green); default = share81
    sh_m = np.where(fin[mot], float(mt.get('share81_fin', share81)), share81)
    fs = mt.get('fin_spots')
    wf = None
    if fs:
        # r5r6i: the fin / rudder / fin root get their own, larger and opaque spot field (photos: dense green mottle on a 76 ground,
        # heavier toward the top); r5r6j: also the rear tail cone aft of 'tail_cut' (blend weight tcw), and 'r_top' grows the spots
        # toward the fin tip (rscale 1 at z 0.8 -> r_top at the tip) so the upper fin closes into a green net with small pale gaps
        if tc:
            wf = np.where(fin[mot], 1.0, tcw[mot]).astype(F32)
            fm = wf > 0
        else:
            fm = fin[mot]
        rs = None
        if 'r_top' in fs:
            rs = (1.0 + (float(fs['r_top']) - 1.0) * zf[mot][fm]).astype(np.float64)
        af, pf = spot_field(P[mot][fm], float(fs['spacing']), keep[mot][fm], 84, float(fs['r_lo']), float(fs['r_hi']), float(fs['soft']),
                            float(fs.get('warp', 0.0)), float(fs.get('rough', 0.0)), float(fs.get('a_lo', 1.0)), stretch=_st(fs), rscale=rs)
        if wf is None:
            a[fm] = af * float(fs.get('alpha', 0.95)); pk[fm] = pf
        else:
            a_f = np.zeros_like(a); a_f[fm] = af * float(fs.get('alpha', 0.95))
            pk_f = np.zeros_like(pk); pk_f[fm] = pf
            a = (a * (1 - wf) + a_f * wf).astype(F32)
    a = a * (1 - up_w[mot])
    spot_col = np.where((pk < sh_m)[:, None], c81[None, :], c82[None, :])
    if wf is not None:                                           # r5r6j: fin-field spot colours (fin share) blended in by wf
        sc_f = np.where((pk_f < float(mt.get('share81_fin', share81)))[:, None], c81[None, :], c82[None, :])
        spot_col = spot_col * (1 - wf[:, None]) + sc_f * wf[:, None]
    # overspray haze of 82 over the mottled zone (proportional to the local density)
    hz_side = float(mt.get('haze', 0.22)) + (float(mt.get('haze_tail', mt.get('haze', 0.22))) - float(mt.get('haze', 0.22))) * tw[mot]
    haze = hz_side * np.where(fin[mot], 1.0, np.clip(keep[mot] / max(float(mt.get('dens_top', 0.80)), 1e-3), 0, 1)) * (1 - up_w[mot])
    hz = np.clip(haze + float(mt.get('haze_fin', 0.10)) * fin[mot], 0, 1)
    cloud = np.zeros(int(mot.sum()), F32)
    sd = mt.get('side')
    if sd:
        # r5r6g (checker of ur1_a, U4 'white moved forward'): nose, lower fuselage sides and nacelle sides get their own, larger and
        # softer sprayed mottle that reaches down to where the skin turns under; the clean 76 is left to the true underside only (by the
        # surface normal, not by a height band). Under it a light 82 overspray plus large soft 81 clouds make the ground mid-tone, so the
        # gaps between the spots are never the bright clean 76 (the NASM 'yellow 7' / period photos: dense brown-green mottle low on the
        # nose and pods). Fin / rudder and the tail cone aft of y_tail1 keep the r5r6f fine dots unchanged (accepted in game, ur1_a).
        sm_ = mot & ~fin
        w_s = ((1 - tw[mot]) * (~fin[mot])).astype(F32)                 # 1 = new side field, 0 = fin / tail-cone field
        nf = T.smoothstep(float(sd.get('n0', -0.50)), float(sd.get('n1', -0.10)), nz).astype(F32)
        hl = T.smoothstep(h_line - float(sd.get('depth', 1.2)), h_line - 0.02, h_rel)
        lo_ = float(sd.get('dens_low', 0.55))
        k_s = (float(sd.get('dens', 0.9)) * nf * (lo_ + (1 - lo_) * hl)).astype(F32)
        rs_s = None
        if 'r_top' in sd:                                        # r5r6j: spots grow to touch (lacy band) in the top 'top_band' of h_rel
            tb_ = T.smoothstep(h_line - float(sd.get('top_band', 0.10)), h_line - 0.02, h_rel)
            rs_s = (1.0 + (float(sd['r_top']) - 1.0) * tb_)[mot].astype(np.float64)
        a_s, pk_s = spot_field(P[mot], float(sd['spacing']), np.where(sm_, k_s, 0.0)[mot], 82, float(sd['r_lo']), float(sd['r_hi']),
                               float(sd['soft']), float(sd.get('warp', 0.0)), float(sd.get('rough', 0.0)), float(sd.get('a_lo', 1.0)),
                               stretch=_st(sd), rscale=rs_s)
        a_s = a_s * float(sd.get('alpha', 0.90)) * (1 - up_w[mot])
        a = a * (1 - w_s) + a_s * w_s
        sh_s = float(sd.get('share81', share81))
        if 'match_top' in sd:                                    # r5r6k (art review of r5r6j, photos 9 / 10): spot colour follows the upper
            # colour above it: the plan-view splinter is the same at a side texel and on the top directly above, so its 81 weight there
            # picks the brown share: match_top x w81 + (1 - match_top) x (1 - w81) (0.5 everywhere = the fixed share)
            d_ = c81 - c82
            w81 = np.clip(((spl[mot] - c82[None, :]) @ d_) / float(d_ @ d_), 0, 1)
            mtp = float(sd['match_top'])
            sh_s = (mtp * w81 + (1 - mtp) * (1 - w81)).astype(F32)
        sc_s = np.where((pk_s < sh_s)[:, None], c81[None, :], c82[None, :])
        spot_col = spot_col * (1 - w_s[:, None]) + sc_s * w_s[:, None]
        g_s = float(sd.get('haze', 0.35)) * nf[mot] * (1 - up_w[mot])
        hz = hz * (1 - w_s) + np.clip(g_s, 0, 1) * w_s
        if float(sd.get('cloud', 0.0)) > 0:
            cq = T.fbm(P[mot].astype(F32), float(sd.get('cloud_freq', 2.4)), 2, seed=83)
            c0 = cdf_quantile(1.0 - float(sd.get('cloud_cover', 0.45)), fixed_cdf(float(sd.get('cloud_freq', 2.4)), 2, 83))
            cloud = (float(sd['cloud']) * T.smoothstep(c0 - 0.06, c0 + 0.06, cq) * nf[mot] * (1 - up_w[mot]) * w_s).astype(F32)
    cm = col[mot] * (1 - hz[:, None]) + c82[None, :] * hz[:, None]
    cm = cm * (1 - cloud[:, None]) + c81[None, :] * cloud[:, None]
    cm = cm * (1 - a[:, None]) + spot_col * a[:, None]
    col[mot] = cm
    side = mot & ~fin
    am = np.zeros(n, F32); am[mot] = a
    sm = side & (keep > 0.05)
    lowside = body & (nz > -0.35) & (up_w < 0.5)
    _W = np.array([0.2126, 0.7152, 0.0722], F32)
    pale_t = float(c76 @ _W) - 0.25 * float((c76 - c82) @ _W)
    undr = body & (nz < -0.75)
    rep = dict(splinter_upper=float(upper_flat.sum() / max(flat.sum(), 1)),
               mottle_cover=float((am[sm] > 0.5).mean()) if sm.any() else 0.0,
               fin_cover=float((am[fin] > 0.5).mean()) if fin.any() else 0.0,
               fin_white=float((np.abs(col[fin] - c76[None, :]).max(1) < 0.05).mean()) if fin.any() else 0.0,   # r5r6f: clean 76 on the fin
               # r5r6g: clean 76 on the body / nacelle SIDES below the line (normal within ~70 deg of horizontal, nz > -0.35): the
               # 'pale nose and pods' of ur1_a; and the true underside (nz < -0.75) that must stay clean
               side_white=float((np.abs(col[lowside] - c76[None, :]).max(1) < 0.05).mean()) if lowside.any() else 0.0,
               under_white=float((np.abs(col[undr] - c76[None, :]).max(1) < 0.05).mean()) if undr.any() else 0.0,
               side_lum=float((col[lowside] @ np.array([0.2126, 0.7152, 0.0722], F32)).mean()) if lowside.any() else 0.0,
               # pale = luminance in the upper quarter between 82 and 76 (reads near-white in sun; the 'white' of ur1_a defect 4)
               side_pale=float((col[lowside] @ np.array([0.2126, 0.7152, 0.0722], F32) > pale_t).mean()) if lowside.any() else 0.0,
               spine_share=float((up_w[body] > 0.5).mean()) if body.any() else 0.0)
    # r5r6i (user review 2 of U4: the pale RLM 76 ground MUST show between distinct green / brown spots on the sides and the fin, no
    # near-white anywhere): on side-facing texels below the line (body / nacelle, |normal x| > 0.5, normal z in -0.35..0.5) and on the
    # fin: share of texels within 0.06 of clean 76 (pale ground), share under a spot core (alpha > 0.5), share of near-white texels
    # (every channel > 0.86, i.e. above ~220 / 255)
    sidef = body & (np.abs(N[:, 0]) > 0.5) & (nz > -0.35) & (nz < 0.5) & (up_w < 0.5)
    rep.update(r5r6i_side_p76=float(white_(col[sidef], c76)) if sidef.any() else 0.0,
               r5r6i_side_spot=float((am[sidef] > 0.5).mean()) if sidef.any() else 0.0,
               r5r6i_fin_p76=float(white_(col[G['fin']], c76)) if G['fin'].any() else 0.0,
               r5r6i_fin_spot=float((am[G['fin']] > 0.5).mean()) if G['fin'].any() else 0.0,
               r5r6i_near_white=float((col.min(1) > 0.86).mean()),
               r5r6i_side_texels=int(sidef.sum()))
    # r5r6j (art review of r5r6i): fin spot cover in the top / bottom third (z of the fin 0.8..2.1), and the share of rear tail-cone /
    # fin-root body texels aft of the tail cut still under the solid upper colours (the 81 band under the tailplane must be gone)
    ff = G['fin']
    ftop, fbot = ff & (zf > 2.0 / 3.0), ff & (zf < 1.0 / 3.0)
    tcm = tcw > 0.99
    rep.update(r5r6j_fin_spot_top=float((am[ftop] > 0.5).mean()) if ftop.any() else 0.0,
               r5r6j_fin_spot_root=float((am[fbot] > 0.5).mean()) if fbot.any() else 0.0,
               r5r6j_fin_p76_top=float(white_(col[ftop], c76)) if ftop.any() else 0.0,
               r5r6j_tailcut_upper=float((up_w[tcm] > 0.5).mean()) if tcm.any() else 0.0,
               r5r6j_tailcut_spot=float((am[tcm & (keep > 0.05)] > 0.5).mean()) if (tcm & (keep > 0.05)).any() else 0.0,
               r5r6j_tailcut_texels=int(tcm.sum()))
    # r5r6k (art review of r5r6j): wing-root fairing. fillet_pale = share of the up-facing wing-side fairing texels (|x| > 0.80, nz > -0.1)
    # that read pale (luminance > 0.55: 81 ~0.36, 82 ~0.45, 76 ~0.74); fillet_switch = jump of the upper weight across the old |x| 0.80
    # group switch (wing side |x| 0.80-0.82 vs body side 0.78-0.80, up-facing, y -1.0..0.9): large = the hard stepped edge, ~0 = continuous
    rp = G.get('root_part')
    if rp is not None and rp.any():
        _lum = col @ _W
        fw_ = rp & G['wing'] & (nz > -0.1)
        a_ = rp & G['wing'] & (np.abs(X) < 0.82) & (nz > -0.1) & (np.abs(Y + 0.05) < 0.95)
        b_ = rp & G['fus'] & (np.abs(X) > 0.78) & (nz > -0.1) & (np.abs(Y + 0.05) < 0.95)
        rep.update(r5r6k_fillet_pale=float((_lum[fw_] > 0.55).mean()) if fw_.any() else 0.0,
                   r5r6k_fillet_switch=float(abs(up_w[a_].mean() - up_w[b_].mean())) if a_.any() and b_.any() else 0.0,
                   r5r6k_fillet_texels=int(fw_.sum()))
    return col, rep


def white_(c, ref, tol=0.06):
    """share of colours within tol (max channel) of ref"""
    return (np.abs(c - ref[None, :]).max(1) < tol).mean()


def faction_base(key, sc, P, N, G, cells):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    n = len(P)
    nz = N[:, 2]
    pat = sc['pattern']
    rep = {}
    col = np.tile(hexc(sc.get('base', '#808080')), (n, 1))
    if pat == 'blotch':
        octv = int(sc.get('octaves', 3))                              # liv2: 2 octaves = smooth blob outlines, no small light islands
        f = T.fbm(P.astype(F32), sc['freq'], octv, seed=sc['seed'])
        und = nz < -0.3
        cdf = fixed_cdf(sc['freq'], octv, sc['seed'])                    # thresholds from the fixed field, not from this mesh's texels
        # r5r6a: the threshold blends from the top cover to the under cover over nz -0.10..-0.50 (a hard switch at -0.3 cut the blobs
        # on a line; with cover_under 0 the undersides are plain base colour, art review r5r6 item 3: plain nacelle bellies under
        # camouflaged wings read as a missed part)
        t_under = T.smoothstep(-0.10, -0.50, nz)
        th_top = cdf_quantile(1 - sc['cover_top'], cdf)
        th_und = cdf_quantile(1 - sc['cover_under'], cdf) if sc['cover_under'] > 0 else float(cdf[-1]) + 0.05   # 0: no blob at all
        thr = th_top + (th_und - th_top) * t_under
        cm = T.smoothstep(thr - 0.012, thr + 0.012, f)
        col = put(col, cm, hexc(sc['camo']))
        rep = dict(cover_top=float(cm[~und].mean()) if (~und).any() else 0.0, cover_under=float(cm[und].mean()) if und.any() else 0.0)
    elif pat == 'twotone':
        col = put(col, T.smoothstep(-0.18, -0.42, nz), hexc(sc['under']))
        rep = dict(under_share=float((nz < -0.3).mean()))
    elif pat == 'voronoi':
        ids = voronoi(P, sc['cell'], sc['seed'], stretch=sc['stretch'], rot_deg=sc['rot_deg'], yaw_deg=sc.get('yaw_deg', 0.0))
        col, k = pick(ids, sc['shards'])
        rep = dict(shares=[float((k == i).mean()) for i in range(len(sc['shards']))])
        if 'under' in sc:
            under = (nz < -0.25) & ~G['fin']
            col[under] = hexc(sc['under'])
    if 'panel_tone' in sc:
        t = ((cells * 2654435761) % 1009) / 1008.0 * 2 - 1
        col = col * (1 + sc['panel_tone'] * t[:, None])
    for g in ('under_part',):                                     # doors and leg covers: the underside colour
        m = G[g]                                                  # r5r6a: schemes without an 'under' give a 'door' colour (or the base),
        door = sc.get('under', sc.get('door', sc.get('base')))     # never the upper camouflage (art review r5r6 item 2)
        if m.any() and door:
            col[m] = hexc(door)
    return col, rep


# ============================ marks. NATIONAL CROSS MARKINGS: cross_marking() below paints the national crosses of the JG 7 row (outline on the fuselage sides and wing tops, filled under the wings); they stay (user decision, final, 2026-12-23)
def cross_marking(pu, pv, W, aa, style):
    """our own SDF cross marking, late-war style. style 'outline' = the white corner brackets only (camo shows in the arms),
    'filled' = black arms + white brackets. -> [(coverage, rgb)]; colours white / black from the caller."""
    h, t, o = 0.5 * W, 0.105 * W, 0.055 * W
    ax, ay = np.abs(pu), np.abs(pv)
    def box(hx, hy):
        qx, qy = ax - hx, ay - hy
        return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0)
    arms = np.minimum(box(h, t), box(t, h))                       # the plus
    outer = np.minimum(box(h, t + o), box(t + o, h))              # plus widened by the bracket width (arm ends stay at h)
    brackets = np.maximum(outer, -arms)
    out = [('white', cover(brackets, aa))]
    if style == 'filled':
        out.append(('black', cover(arms, aa)))
    return out


def _capsule(px, py, a, b, r):
    ax_, ay_ = px - a[0], py - a[1]
    bx_, by_ = b[0] - a[0], b[1] - a[1]
    h = np.clip((ax_ * bx_ + ay_ * by_) / (bx_ * bx_ + by_ * by_), 0, 1)
    return np.hypot(ax_ - bx_ * h, ay_ - by_ * h) - r


HOUND = [  # our own running-hound silhouette, unit length 1 (u forward = nose-ward, v up); capsules (a, b, r)
    ((-0.30, 0.02), (0.22, 0.06), 0.085),      # body
    ((0.22, 0.06), (0.36, 0.18), 0.050),       # neck
    ((0.36, 0.18), (0.50, 0.17), 0.045),       # head / muzzle
    ((0.38, 0.22), (0.33, 0.29), 0.020),       # ear
    ((0.16, 0.00), (0.40, -0.12), 0.026),      # front legs reaching forward
    ((0.10, 0.00), (0.30, -0.16), 0.024),
    ((-0.24, 0.00), (-0.48, -0.10), 0.028),    # hind legs stretched aft
    ((-0.20, -0.01), (-0.42, -0.16), 0.024),
    ((-0.30, 0.06), (-0.50, 0.16), 0.016),     # tail
]


def hound_sd(pu, pv, L):
    u, v = pu / L, pv / L
    d = np.full(u.shape, 1e9, F32)
    for a, b, r in HOUND:
        d = np.minimum(d, _capsule(u, v, a, b, r))
    return d * L


def box_outline_sd(pu, pv, hx, hy, w):
    qx, qy = np.abs(pu) - hx, np.abs(pv) - hy
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0)
    return np.abs(d) - w / 2


def chevrons(P, N, G, m, aa):
    """red intake-danger chevrons round both intake lips (outer cowl), pointing forward."""
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    sgn = np.sign(X)
    dx = (np.abs(X) - S.NACELLE_X) * sgn
    dz = Z - nacelle_axis_z(Y)
    r = np.hypot(dx, dz)
    d = S.INTAKE_LIP_Y - Y
    radial = (N[:, 0] * dx + N[:, 2] * dz) / np.maximum(r, 1e-6)
    sel = G['nac'] & (d > 0.0) & (d < m['d0'] + m['depth'] + 0.06) & (radial > 0.3) & (r > 0.20)
    th = np.arctan2(dz, dx)
    per = 2 * math.pi * r / m['count']
    a = np.mod(th * r + per / 2 + 0.25 * per, per) - per / 2
    a = a / np.maximum(per, 1e-6) * per
    sd = np.abs(d - m['d0'] - 0.55 * np.abs(a)) - m['width'] / 2
    sd = np.maximum(sd, np.abs(a) - 0.30 * per)
    return sel, cover(sd, aa)


def text_cov(pu, pv, txt, h, stroke, aa):
    return T.text_mask(pu, pv, [txt], h, stroke, aa=aa)


def side_uv(P, yc, zc):
    """fuselage-side local coordinates as seen by a viewer on that side: pu = reading direction (aft on the left side, forward on the
    right), pv = up"""
    return np.where(P[:, 0] < 0, -(P[:, 1] - yc), P[:, 1] - yc), P[:, 2] - zc


def paint_marks(key, sc, M, P, N, G, col, aa):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    nz = N[:, 2]
    counts = {}
    side = (G['fus'] | G['fin']) & (np.abs(N[:, 0]) > 0.30)
    flank = side & (np.abs(N[:, 0]) > 0.55)                     # r6 pass 2: the nose number / hound stay off the top (top view showed the 7's bar)
    W, B = hexc('#E4E4E2'), hexc('#141414')

    def add(name, mask, cov, rgb):
        if mask.any():
            col[mask] = put(col[mask], cov, rgb)
            c_ = np.broadcast_to(np.asarray(cov, F32), (int(mask.sum()),))
            counts[name] = counts.get(name, 0) + int((c_ > 0.5).sum())

    if key == 'lw_jg7':
        W, B = hexc(sc['mark_white']), hexc(sc['mark_black'])
        # Reich-defence band (blue forward, red aft) all round the aft fuselage
        bd = M['band']
        add('band_blue', G['fus'] & (Y <= bd['y_fwd']) & (Y > bd['y_mid']), 1.0, hexc(sc['band_blue']))
        add('band_red', G['fus'] & (Y <= bd['y_mid']) & (Y > bd['y_aft']), 1.0, hexc(sc['band_red']))
        # fuselage crosses (bracket outline, late war)
        c = M['fus_cross']; zt, zb, _, _ = body_at(np.float32(c['y'])); zc = 0.5 * (zt + zb)
        m = side & G['fus'] & (np.abs(Y - c['y']) < c['width']) & (np.abs(Z - zc) < c['width'])
        pu, pv = side_uv(P[m], c['y'], zc)
        for which, cv in cross_marking(pu, pv, c['width'], aa, 'outline'):
            add('cross_fus', m, cv, W if which == 'white' else B)
        # wing crosses: upper outline only, lower black + white brackets
        wm = M['wing_mark']
        for sgn in (1, -1):
            bx = wm['x']; le, te = wing_at(np.float32(bx)); yw = float(le - wm['chord'] * (le - te))
            m = G['wing'] & (np.sign(X) == sgn) & (np.abs(ax - bx) < wm['cross_width']) & (np.abs(Y - yw) < wm['cross_width'])
            top = nz[m] > 0
            pu = np.where(top, X[m] - sgn * bx, -(X[m] - sgn * bx)); pv = Y[m] - yw
            for which, cv in cross_marking(pu, pv, wm['cross_width'], aa, 'outline'):
                add('cross_wing_top', m, np.where(top, cv, 0), W)
            for which, cv in cross_marking(pu, pv, wm['cross_width'], aa, 'filled'):
                add('cross_wing_under', m, np.where(top, 0, cv), W if which == 'white' else B)
        # yellow tactical number on the nose sides, black keyline
        nn = M['nose_number']
        m = flank & G['fus'] & (np.abs(Y - nn['y']) < 0.6) & (np.abs(Z - nn['z']) < 0.5)
        pu, pv = side_uv(P[m], nn['y'], nn['z'])
        add('number_key', m, text_cov(pu, pv, sc['number_text'], nn['height'], nn['stroke'] + 2 * nn['keyline'], aa), hexc(sc['keyline']))
        add('number', m, text_cov(pu, pv, sc['number_text'], nn['height'], nn['stroke'], aa), hexc(sc['number']))
        # running hound (our own simplified emblem), running nose-ward on both sides: white with a black keyline
        hd = M['hound']
        m = flank & G['fus'] & (np.abs(Y - hd['y']) < hd['length']) & (np.abs(Z - hd['z']) < hd['length'])
        d = hound_sd(Y[m] - hd['y'], Z[m] - hd['z'], hd['length'])
        add('hound_key', m, cover(d - 0.012, aa), B)
        add('hound', m, cover(d, aa), W)
        # Werknummer on the fin (six digits, black stencil); no other marks
        wn = M['werknummer']
        m = side & G['fin'] & ~G['rudder']
        yc = 0.5 * (fin_le(wn['z']) + S.RUDDER_HINGE_Y)
        pu, pv = side_uv(P[m], yc, wn['z'])
        add('werknummer', m, text_cov(pu, pv, sc['werknummer'], wn['height'], wn['stroke'], aa), B)
        return col, counts

    # ---------------------------------------------------------------------------- faction rows
    kind = sc['mark']
    wm = M['wing_mark']
    for sgn in (1, -1):                                           # emblem on the upper and lower outer wings
        bx = wm['x']; le, te = wing_at(np.float32(bx)); yw = float(le - wm['chord'] * (le - te))
        ew = wm['emblem_chord'] * float(le - te)
        m = G['wing'] & (np.sign(X) == sgn) & (np.abs(ax - bx) < ew * 0.8) & (np.abs(Y - yw) < ew * 0.8)
        if m.any():
            top = nz[m] > 0
            pu = np.where(top, X[m] - sgn * bx, -(X[m] - sgn * bx)); pv = Y[m] - yw
            for cv, rgb in FM.layers(kind, pu, pv, ew, aa):
                add('emblem_wing', m, cv, rgb)
    fe = M['fus_emblem']; zt, zb, _, _ = body_at(np.float32(fe['y'])); zc = 0.5 * (zt + zb)
    m = side & G['fus'] & (np.abs(Y - fe['y']) < fe['width'] * 0.8) & (np.abs(Z - zc) < fe['width'] * 0.8)
    if m.any():
        pu, pv = side_uv(P[m], fe['y'], zc)
        for cv, rgb in FM.layers(kind, pu, pv, fe['width'], aa):
            add('emblem_fus', m, cv, rgb)
    # boxed 4-digit fin serial, fin faces only (never across the rudder hinge)
    fs = M['fin_serial']
    m = side & G['fin'] & ~G['rudder']
    zc = fs['z'] + fs['height'] / 2
    _, wtxt = T.glyph_segments(sc['serial'], fs['height'])
    yc = 0.5 * (fin_le(zc) + S.RUDDER_HINGE_Y)
    pu, pv = side_uv(P[m], yc, zc)
    ink = hexc(sc['ink'])
    add('serial', m, text_cov(pu, pv, sc['serial'], fs['height'], fs['stroke'], aa), ink)
    add('serial_box', m, cover(box_outline_sd(pu, pv, wtxt / 2 + fs['margin'], fs['height'] / 2 + fs['margin'], fs['box']), aa), ink)
    # NO STEP stencils on the inner and outer flaps (upper surface)
    ns = M['no_step']
    for lo, hi in (S.FLAP_IN, S.FLAP_OUT):
        xc = 0.5 * (lo + hi)
        _, te = wing_at(np.float32(xc)); yc = float(te) + ns['dy_from_te']
        for sgn in (1, -1):
            m = G['flap'] & (nz > 0.3) & (np.sign(X) == sgn) & (np.abs(ax - xc) < 0.5)
            pu, pv = X[m] - sgn * xc, Y[m] - yc
            add('no_step', m, text_cov(pu, pv, 'NO STEP', ns['height'], ns['stroke'], aa), ink)
    # red intake-danger chevrons on both intake lips
    # r5r6a: off by default (marks.chevrons.enabled false): no 1945 jet carried intake-danger chevrons (period parts only, art review
    # r5r6 item 7); the function stays for a later faction stencil
    if M['chevrons'].get('enabled', False):
        sel, cv = chevrons(P, N, G, M['chevrons'], aa)
        add('chevrons', sel, cv[sel], hexc('#A8201C'))
    return col, counts


def antiglare(sc, M, P, N, G, col):
    ag = M['antiglare']
    m = G['fus'] & (P[:, 1] > ag['y0']) & (P[:, 1] < ag['y1']) & (np.abs(P[:, 0]) < ag['half_width']) & (N[:, 2] > 0.55)
    col[m] = hexc(sc['accent'])
    return int(m.sum())


def lips(sc, P, N, G, col, rgb, wear=None):
    d = S.INTAKE_LIP_Y - P[:, 1]
    m = G['nac'] & (d < 0.06) & (d > -0.05)
    if wear is None:
        col[m] = rgb
    else:
        col[m] = put(col[m], wear[m], rgb)
    return int(m.sum())


# ================================================================================================== one scheme
def paint(key, D, P, N, G, cells, lines, aa):
    sc = D['schemes'][key]; M = D['marks']
    rep = {}
    if sc['pattern'] == 'jg7':
        col, rep = jg7_base(sc, P, N, G)
    else:
        col, rep = faction_base(key, sc, P, N, G, cells)
        rep['antiglare_texels'] = antiglare(sc, M, P, N, G, col)
        rep['lip_texels'] = lips(sc, P, N, G, col, hexc(sc.get('lip', sc['accent'])))
    col, counts = paint_marks(key, sc, M, P, N, G, col, aa)
    rep['marks'] = counts
    col = weather(key, sc, P, N, G, col, lines)
    return np.clip(col, 0, 1), rep


def weather(key, sc, P, N, G, col, lines):
    X, Y, Z = P[:, 0], P[:, 1], P[:, 2]
    ax = np.abs(X)
    col = col * (1.0 + 0.03 * (T.fbm(P.astype(F32), 0.8, 3, seed=7) - 0.5) * 2)[:, None]
    # gun-port soot: streaks aft of the four MK 108 muzzles (all rows)
    for (mx, my, mz) in S.MK108_MUZZLES.values():
        k = np.exp(-(((ax - abs(mx)) / 0.05) ** 2 + ((Z - mz) / 0.05) ** 2)) * np.clip(1 - (my - Y) / 0.7, 0, 1) * (Y < my)
        m = G['fus'] & (k > 0.02)
        col[m] = put(col[m], 0.55 * k[m], hexc('#1A1816'))
    # jet-pipe soot on the nacelle tail (all rows)
    m = G['nac'] & (Y < -1.05)
    col[m] = put(col[m], 0.35 * np.clip((-1.05 - Y[m]) / 0.6, 0, 1), hexc('#1C1A18'))
    f = T.fbm(P.astype(F32), 55.0, 2, seed=11)
    le, te = wing_at(ax)
    c = (le - Y) / np.maximum(le - te, 1e-3)
    if key == 'lw_jg7':
        bare = hexc(sc['bare_metal'])
        # r5r6k: 'root_wear' = bare-metal walkway chips on the inner wing tops (art review of r5r6j: pale specks in the solid 81 / 82
        # at the wing root, not in the photos; 0 = none); default 0.70 = the earlier rows
        rw = float(sc.get('root_wear', 0.70))
        if rw > 0:
            root = G['wing'] & (N[:, 2] > 0.3) & (ax > 0.85) & (ax < 1.65) & (c > 0.18) & (c < 0.62) & (f > 0.80)
            col[root] = put(col[root], rw, bare)
        lead = G['wing'] & (c < 0.03) & (f > 0.72)
        if 'root_part' in G and 'root_wear' in sc:              # r5r6k: no leading-edge chips on the wing-root fairing (pale specks
            lead &= ~G['root_part']                              # on its solid nose, art review of r5r6j); only with the r5r6k data
        col[lead] = put(col[lead], 0.55, bare)
        d = S.INTAKE_LIP_Y - Y
        lipm = G['nac'] & (d < 0.07) & (d > -0.05)
        # r5r6g: 'lip_wear' caps the chipped bare metal on the intake ring (ur1_a: bright pale patches next to the left intake in sun)
        col[lipm] = put(col[lipm], np.clip((T.fbm(P[lipm].astype(F32), 18.0, 2, seed=5) - 0.30) * 3, 0, float(sc.get('lip_wear', 0.85))), bare)
    else:
        lead = G['wing'] & (c < 0.02) & (f > 0.70)
        col[lead] = put(col[lead], 0.35, np.clip(col[lead].mean(0) * 1.35, 0, 1))
    if lines is not None:
        L, R, Wk = lines[:, 0], lines[:, 1], lines[:, 2]
        col = col * (1 - 0.16 * L - 0.06 * R)[:, None]
        wk = hexc(sc.get('accent', '#2E2E2C')) if key != 'lw_jg7' else hexc('#2C2B28')
        col = put(col, 0.85 * Wk, wk)
    return col


def top_colors(cols):
    q = (np.clip(cols, 0, 1) * 15).round().astype(int) * 16
    q = np.clip(q, 0, 255)
    keys, cnt = np.unique(q[:, 0] * 65536 + q[:, 1] * 256 + q[:, 2], return_counts=True)
    order = np.argsort(-cnt)[:5]
    return [dict(color='#%02X%02X%02XFF' % ((k >> 16) & 255, (k >> 8) & 255, k & 255), count=int(c)) for k, c in zip(keys[order], cnt[order])]


# ================================================================================================== Blender side
def rasterise():
    """-> pos (N,N,3) world, nrm, obj index, names, metres per texel"""
    POS = np.zeros((RES, RES, 3), F32); NRM = np.zeros((RES, RES, 3), F32); OBJ = np.full((RES, RES), -1, np.int32)
    names, a_w, a_uv = [], 0.0, 0.0
    bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and SKIN_MAT in [m.name for m in o.data.materials if m]]
    for oi, o in enumerate(objs):
        names.append(o.name)
        me = o.data
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        si = [m.name if m else '' for m in me.materials].index(SKIN_MAT)
        Mw = o.matrix_world; Nw = Mw.to_3x3().inverted().transposed()
        co = np.array([tuple(Mw @ v.co) for v in me.vertices], np.float64)
        for t in me.loop_triangles:
            if t.material_index != si:
                continue
            uvs = np.array([tuple(uv[l].uv) for l in t.loops], np.float64) * RES
            ps = co[list(t.vertices)]
            aw = 0.5 * np.linalg.norm(np.cross(ps[1] - ps[0], ps[2] - ps[0]))
            au = 0.5 * abs((uvs[1, 0] - uvs[0, 0]) * (uvs[2, 1] - uvs[0, 1]) - (uvs[2, 0] - uvs[0, 0]) * (uvs[1, 1] - uvs[0, 1]))
            a_w += aw; a_uv += au
            n = np.array(tuple((Nw @ t.normal).normalized()), F32)
            x0, y0 = np.floor(uvs.min(0)).astype(int); x1, y1 = np.ceil(uvs.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, RES - 1), min(y1, RES - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax_, ay_), (bx_, by_), (cx_, cy_) = uvs
            den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
            if abs(den) < 1e-12:
                continue
            l0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den
            l1 = ((cy_ - ay_) * (gx - cx_) + (ax_ - cx_) * (gy - cy_)) / den
            l2 = 1 - l0 - l1
            m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
            if not m.any():
                continue
            yy, xx = np.nonzero(m)
            POS[yy + y0, xx + x0] = l0[m, None] * ps[0] + l1[m, None] * ps[1] + l2[m, None] * ps[2]
            NRM[yy + y0, xx + x0] = n
            OBJ[yy + y0, xx + x0] = oi
    mpt = math.sqrt(a_w / max(a_uv, 1e-9))
    return POS, NRM, OBJ, names, objs, mpt


def stale_fraction(cov, hit, grow=9):
    """share of line / fastener texels of a line mask that lie more than `grow` texels outside this atlas's islands (bake_me262_maps
    dilates 8): ~0 when the mask was baked on this atlas, large after a re-pack (stub-tested both ways)"""
    dil = cov.copy()
    for _ in range(grow):
        dil = dil | np.roll(dil, 1, 0) | np.roll(dil, -1, 0) | np.roll(dil, 1, 1) | np.roll(dil, -1, 1)
    return float((hit & ~dil).sum() / max(hit.sum(), 1))


def load_png(path):
    im = bpy.data.images.load(path, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, F32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def atlas_parts(objs):
    import atlas_guard as AG
    out = {}
    for o in objs:
        me = o.data
        si = [m.name if m else '' for m in me.materials].index(SKIN_MAT)
        data = me.uv_layers.active.data
        pts = [(data[li].uv[0], data[li].uv[1]) for p in me.polygons if p.material_index == si for li in p.loop_indices]
        h, n = AG.part_hash(pts)
        out[o.name] = dict(hash=h, n=n, cells=AG.encode_cells(AG.part_cells(pts)))
    return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    tex = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else \
        os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures_me262')
    os.makedirs(tex, exist_ok=True)
    lines_png = os.path.abspath(argv[argv.index('--lines') + 1]) if '--lines' in argv else os.path.join(tex, 'me262_skin_lines.png')
    D = load_data(os.path.abspath(argv[argv.index('--data') + 1]) if '--data' in argv else DATA)   # r5r6g: --data for before / after bakes
    POS, NRM, OBJ, names, objs, mpt = rasterise()
    cov = OBJ >= 0
    K = float(S.K)
    P = POS[cov] / K; N = NRM[cov]
    part = np.array(names)[OBJ[cov]]
    G = groups(part, P, N)
    aa = mpt / K * 0.7
    log(f'{len(names)} skin objects, {cov.mean() * 100:.1f} % of the atlas covered, {mpt * 1000:.2f} mm per texel')
    lines = None
    if os.path.exists(lines_png):
        Lm = load_png(lines_png)
        if Lm.shape[:2] != (RES, RES):
            raise SystemExit(f'{lines_png}: size {Lm.shape[:2]}')
        # stale check: bake_me262_maps dilates 8 texels past the islands; a line texel further out means another atlas
        out_frac = stale_fraction(cov, (Lm[..., 0] > 0.5) | (Lm[..., 1] > 0.5))
        hit = (Lm[..., 0] > 0.5) | (Lm[..., 1] > 0.5)
        log(f'lines {lines_png}: {int(hit.sum())} line texels, {out_frac * 100:.2f} % outside this atlas')
        if out_frac > 0.01:
            raise SystemExit('me262_skin_lines.png was baked on another atlas: run bake_me262_maps.py on this .blend first')
        lines = Lm[cov][:, :3]
    else:
        log('WARNING: no line mask', lines_png, '- liveries without panel lines')
    cells = panel_cells(P, G)
    table, report = {}, dict(atlas_cover=float(cov.mean()), mm_per_texel=mpt * 1000, n_texels=int(cov.sum()), parts=sorted(set(names)),
                            group_texels={k: int(v.sum()) for k, v in G.items()}, schemes={})
    written = []
    for key in D['order']:
        sc = D['schemes'][key]
        col, rep = paint(key, D, P, N, G, cells, lines, aa)
        img = np.zeros((RES, RES, 3), F32); img[cov] = col
        img = T.fill_outside(img, cov, 24)
        fn = f'me262_livery_{key}.png'
        T.save_png(img, os.path.join(tex, fn)); written.append(os.path.join(tex, fn))
        if key == D['order'][0]:
            T.save_png(img, os.path.join(tex, 'me262_skin_b.png')); written.append(os.path.join(tex, 'me262_skin_b.png'))
        table[key] = dict(texture=fn, name=sc['name'], label=sc['name'], faction=sc['faction'], both=sc['both'], glossiness=sc['gloss'],
                          colors=top_colors(col))
        rep['mean_rgb'] = [float(v) for v in col.mean(0)]
        report['schemes'][key] = rep
        log(key, table[key]['colors'][:2], json.dumps(rep['marks']))
    json.dump(table, open(os.path.join(tex, 'me262_liveries.json'), 'w'), indent=1)
    line = lines[:, 0] if lines is not None else np.zeros(len(P), F32)
    met = np.full(len(P), 0.22, F32)
    sm = (0.38 * (1 - 0.3 * line)).astype(F32)
    mimg = np.zeros((RES, RES, 3), F32); mimg[cov] = met[:, None]
    aimg = np.zeros((RES, RES), F32); aimg[cov] = sm
    T.save_png(T.fill_outside(mimg, cov, 24), os.path.join(tex, 'me262_skin_m.png'), alpha=T.fill_outside(aimg, cov, 24))
    written.append(os.path.join(tex, 'me262_skin_m.png'))
    if '--no-dmg' not in argv:
        import hole_damage189 as HD
        rgb, alpha, Hh, st = HD.build(T, POS[cov].astype(F32), scale=0.6, seed=262, log=log)
        ri = np.zeros((RES, RES, 3), F32); ri[cov] = rgb
        ai = np.full((RES, RES), HD.FILL_ALPHA, F32); ai[cov] = alpha
        T.save_png(T.fill_outside(ri, cov, 24), os.path.join(tex, 'me262_skin_dmg_b.png'), alpha=ai)
        hi = np.zeros((RES, RES), F32); hi[cov] = Hh
        T.save_png(T.encode_normal(T.normal_from_height(T.fill_outside(hi, cov, 8), mpt, 3.0)), os.path.join(tex, 'me262_skin_dmg_n.png'))
        written += [os.path.join(tex, 'me262_skin_dmg_b.png'), os.path.join(tex, 'me262_skin_dmg_n.png')]
        report['damage'] = st
    for extra in ('me262_skin_n.png', 'me262_skin_ao.png', 'me262_skin_lines.png'):
        if os.path.exists(os.path.join(tex, extra)) and lines is not None:
            written.append(os.path.join(tex, extra))            # baked on this atlas by bake_me262_maps (checked above)
    import atlas_guard as AG
    mp = os.path.join(tex, 'me262_atlas_manifest.json')
    if os.path.exists(mp):
        os.remove(mp)
    m = AG.write_manifest(mp, 'ME262', atlas_parts(objs), bpy.data.filepath, written,
                          written_by='blender/me262/me262_liveries.py', note=f'material {SKIN_MAT}, active UV layer (UV0 in Unity)')
    report['atlas_hash'] = m['atlas_hash']
    json.dump(report, open(os.path.join(tex, 'me262_liveries_report.json'), 'w'), indent=1)
    log('atlas manifest', m['atlas_hash'], len(m['parts']), 'parts,', len(m['textures']), 'textures; liveries', len(table))


if __name__ == '__main__' and bpy is not None:
    main()
