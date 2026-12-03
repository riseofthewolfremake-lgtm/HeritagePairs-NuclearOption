"""LF-40 round R6 model-side checks (design 15 R6 + 16 "tail seam" / "desert AWFUL"; lf40_liv gates), run on the built blend with the
baked textures:

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/check_r6_lf40.py -- \
      --tex assets/textures_lf40 --cache <study>/bake --out assets/model_lf40/lf40_check_r6.json [--keys k1,k2] [--samples N]

Rows (each with its failure path run on a mutated copy of the same texture, so every gate is shown to fail when the defect is there):
  table      8 rows, 4 per faction, exact names, none shared (lf40_liv.rows_ok)
  atlas      the texture manifest == this model's livery atlas (atlas_guard; the 1.8.16 guard)
  display    every paint face: the colour the baked texture shows at the face's UV == the scheme at the face's own world position (borrowed
             UVs of the canopy / fairings / pylons / gun fairings included), overall and per changed zone; failure paths: the texture
             shifted 3 texels (UV mismatch), the borrowers rasterised last
  seams      across every part break: samples on two parts within 6 mm show the same colour where the scheme is the same; failure
             paths: one part (fin) painted in its own frame (camo jump at the break), light texels along every island edge (the GA-25X
             white tail seam) in PALA Matte Black and BDF Navy Hex
  demarc     desert schemes: the lower colour meets the upper colours on the fuselage at the smooth line DEMARC(y): the line's steps <= 3 mm
             (failure path: a line from the fuselage profile table, as the 2026-11-01 tail seam), baked side texels agree with it
  keep-out   every marking >= 20 mm from a gear-down strip
  hook       the tail hook has no yellow material (USER 2026-11-29)
  navyhex    R6fix: hexagon lattice / pitch / tone shares / tone colours vs the stock FS-20 Navy Hex dump at one scale (pattern on a flat patch
             and the BAKED wing tops resampled), edge directions, antialiased cell edges; failure paths: the f79ada6 row and texture
"""
import bpy, os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'blender', 'v2', 'textures'), os.path.join(ROOT, 'blender'), HERE]
import tex_lib as T
import atlas_guard as AG
import lf40_liv as LV
import lf40_paint as LP
from mathutils import kdtree, Vector
F32 = np.float32
argv = sys.argv[sys.argv.index('--') + 1:]
TEX = os.path.abspath(argv[argv.index('--tex') + 1])
CACHE = os.path.abspath(argv[argv.index('--cache') + 1])
OUT = os.path.abspath(argv[argv.index('--out') + 1])
KEYS = argv[argv.index('--keys') + 1].split(',') if '--keys' in argv else list(LV.ORDER)
NS = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 3
RES = 2048
STOCK_DUMP = r'C:\Users\User\nuclearoption-ref\study\a6m2\cockpit_liveries_work\stock_liveries'
STOCK_TEXEL_M = 0.0149       # SmallFighter1 skin: 15.2 m per UV unit (median over its triangles) / 1024 texels of the dump
rows = []


def R(name, ok, detail=''):
    rows.append(dict(name='LF-40 R6: ' + name, ok=bool(ok), detail=detail))
    print('[r6]', 'PASS' if ok else 'FAIL', name, '|', str(detail)[:400])


TB = json.load(open(os.path.join(CACHE, 'tables.json')))
ts, aa = TB['texel_m'], TB['aa']


def load_tex(key):
    return T.load_image(os.path.join(TEX, f'lf40_livery_{key}.png'))[..., :3]      # rows bottom-up (row 0 = v 0)


def bilinear(img, uv):
    x = uv[:, 0] * RES - 0.5; y = uv[:, 1] * RES - 0.5
    x0 = np.clip(np.floor(x).astype(int), 0, RES - 2); y0 = np.clip(np.floor(y).astype(int), 0, RES - 2)
    fx = np.clip(x - x0, 0, 1)[:, None]; fy = np.clip(y - y0, 0, 1)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


# ============================================================================================ surface samples
def samples(n_per_tri=NS, seed=6):
    """random barycentric points on every paint triangle (+ points 1.5 mm inside each edge), with world position, smooth normal, livery
    UV and group name; and points just inside every open edge of a part's paint region (the part breaks) for the seam pairs."""
    rng = np.random.default_rng(seed)
    P, N, U, nm, bP, bU, bnm, bN = [], [], [], [], [], [], [], []
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        me = ob.data
        mats = [m.name if m else '' for m in me.materials]
        if 'paint' not in mats or 'livery' not in me.uv_layers:
            continue
        pi = mats.index('paint')
        M = ob.matrix_world; N3 = M.to_3x3().inverted().transposed()
        me.calc_loop_triangles()
        uv = me.uv_layers['livery'].data
        cn = me.corner_normals
        srcA = me.attributes.get('src')
        V = np.array([tuple(M @ v.co) for v in me.vertices], F32)
        tris = [lt for lt in me.loop_triangles if lt.material_index == pi]
        if not tris:
            continue
        vi = np.array([tuple(lt.vertices) for lt in tris]); li = np.array([tuple(lt.loops) for lt in tris])
        UV = np.array([tuple(d.uv) for d in uv], F32)
        CN = np.array([tuple(N3 @ c.vector) for c in cn], F32)
        if srcA is not None:
            sv = np.array([srcA.data[lt.polygon_index].value for lt in tris])
            cx = V[vi].sum(1)[:, 0]
            gname = np.where(sv == 1, 'wing_C', np.where(sv == 2, np.where(cx > 0, 'fillet_R', 'fillet_L'), ob.name))
        else:
            gname = np.full(len(tris), ob.name, object)
        k = len(tris)
        w = rng.random((k, n_per_tri, 3)).astype(F32); w = -np.log(np.maximum(w, 1e-6)); w /= w.sum(-1, keepdims=True)
        A = V[vi]; Ua = UV[li]; Na = CN[li]
        P.append(np.einsum('kns,ksd->knd', w, A).reshape(-1, 3)); U.append(np.einsum('kns,ksd->knd', w, Ua).reshape(-1, 2))
        nn = np.einsum('kns,ksd->knd', w, Na).reshape(-1, 3); N.append(nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None])
        nm.append(np.repeat(gname, n_per_tri))
        # open edges of this object's paint region (used by one paint triangle): points 1.5 mm inside the triangle
        from collections import Counter
        ec = Counter()
        for t in vi:
            for a_, b_ in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                ec[(min(a_, b_), max(a_, b_))] += 1
        for ti, t in enumerate(vi):
            c_ = A[ti].mean(0)
            for j, (a_, b_) in enumerate(((0, 1), (1, 2), (2, 0))):
                if ec[(min(t[a_], t[b_]), max(t[a_], t[b_]))] != 1:
                    continue
                pa, pb = A[ti][a_], A[ti][b_]
                L = float(np.linalg.norm(pb - pa))
                m_ = max(1, int(L / 0.010))
                for s in (np.arange(m_) + 0.5) / m_:
                    q = pa + (pb - pa) * s
                    d = c_ - q; dl = float(np.linalg.norm(d))
                    if dl < 1e-6:
                        continue
                    q2 = q + d / dl * min(0.0015, dl * 0.5)
                    # barycentric of q2 in the triangle for UV / normal
                    T0 = A[ti]
                    v0, v1, v2 = T0[1] - T0[0], T0[2] - T0[0], q2 - T0[0]
                    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
                    den = d00 * d11 - d01 * d01
                    if abs(den) < 1e-14:
                        continue
                    bb = (d11 * d20 - d01 * d21) / den; cc = (d00 * d21 - d01 * d20) / den
                    ww = np.array([1 - bb - cc, bb, cc], F32)
                    bP.append(q2); bU.append(ww @ Ua[ti]); n_ = ww @ Na[ti]; bN.append(n_ / max(np.linalg.norm(n_), 1e-9)); bnm.append(gname[ti])
    S = dict(P=np.concatenate(P), N=np.concatenate(N), U=np.concatenate(U), nm=np.concatenate(nm).astype(str))
    B = dict(P=np.array(bP, F32), N=np.array(bN, F32), U=np.array(bU, F32), nm=np.array(bnm).astype(str))
    return S, B


def hue_under(img):
    """the desert schemes' lower colour #707775 is the only blue-leaning colour of their palettes (b / r 1.04; the sands, browns, the grey
    shard #6A6661 and the accent are 0.6-0.92): a tone-proof classifier (weathering and panel lines scale all channels)."""
    return (img[:, 2] / np.maximum(img[:, 0], 1e-3)) > 0.98


def zone_masks(P, nm):
    G = LP.groups(nm)
    y = P[:, 1]
    Z = {}
    c = LV.CHANGED_ZONES
    Z['canopy'] = (G['canopy'] | G['fus']) & (y > c['canopy'][0]) & (y < c['canopy'][1]) & (P[:, 2] > 0.30)
    Z['nose_intake_sensors'] = G['engine'] & (y > c['nose_intake_sensors'][0])
    Z['belly_hook_slot'] = G['fus'] & (y > c['belly_hook_slot'][0]) & (y < c['belly_hook_slot'][1]) & (P[:, 2] < 0.0)
    Z['pylons'] = G['pylon'] | (G['wing'] & (P[:, 2] < -0.2) & (np.abs(P[:, 0]) > 2.1) & (np.abs(P[:, 0]) < 3.6) & (y > c['pylons'][0]) & (y < c['pylons'][1]))
    Z['gun_fairings'] = G['gun']
    Z['sensor_fairings'] = G['sensor']
    return Z


def jitter_ok(key, Sp, Sn, nm, shown, tol=0.10):
    """True where `shown` is within tol of the scheme at the point, at one of 16 points 1-2 texels away along the surface, or on the blend
    between two of them (bilinear filtering across a hard camo / marking edge)."""
    exp = LP.colour(key, Sp, Sn, nm, TB, aa)
    good = np.abs(shown - exp).max(1) <= tol
    if (~good).any():
        idx = np.where(~good)[0]
        n = Sn[idx]
        a = np.cross(n, np.array([0, 0, 1], F32)); a[np.linalg.norm(a, axis=1) < 0.1] = np.array([1, 0, 0], F32)
        a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(n, a)
        rem = np.arange(len(idx))
        E = [exp[idx]]
        for D in (a, -a, b, -b, (a + b) * 0.7071, -(a + b) * 0.7071, (a - b) * 0.7071, -(a - b) * 0.7071):
            for r in (1.0, 2.0):
                E.append(LP.colour(key, Sp[idx] + D * ts * r, Sn[idx], nm[idx], TB, aa))
        E = np.stack(E, 1)                                         # (k, m, 3): the scheme around each sample
        sh = shown[idx][:, None, :]
        okp = (np.abs(sh - E).max(-1) <= tol).any(1)
        # bilinear filtering blends the two sides of a hard edge: accept a colour on the segment between two colours of the neighbourhood
        m = E.shape[1]
        for i_ in range(m):
            for j_ in range(i_ + 1, m):
                A_, B_ = E[:, i_], E[:, j_]
                d_ = B_ - A_
                t_ = np.clip(((shown[idx] - A_) * d_).sum(1) / np.maximum((d_ * d_).sum(1), 1e-9), 0, 1)
                okp |= np.abs(shown[idx] - (A_ + t_[:, None] * d_)).max(1) <= tol
        good[idx[okp]] = True
    return good


BORROW = ('sensor_fairing_', 'pylon_', 'gun30_')
_BV = None


def covered(P, nm):
    """samples of the skin that lie under a borrower (sensor fairing, pylon, gun fairing: within 20 mm of its surface): their texels
    belong to the borrower that covers them (rasterised last), so they are not seen."""
    global _BV
    from mathutils.bvhtree import BVHTree
    if _BV is None:
        _BV = [BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(BORROW)]
        _BV = [(b, o) for b, o in zip(_BV, [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(BORROW)])]
    out = np.zeros(len(P), bool)
    for k, (p, n) in enumerate(zip(P, nm)):
        if str(n).startswith(BORROW):
            continue
        for b, o in _BV:
            q = o.matrix_world.inverted() @ Vector(p.tolist())
            hit = b.find_nearest(q, 0.02)
            if hit[0] is not None:
                out[k] = True
                break
    return out


RASTER = None


def end_faces(P, N, nm):
    """R6 attempt 3: the wing break / fold END faces (normal along the span, |x| > 1.0: the wing_inner | wing_mid break at |x| 2.21, the
    fold joint at |x| 5.34). Measured on the first attempt-3 bake: 97 % of their texels are written by a SKIN point 31-300 mm away
    (p10-p90): their livery UV lies on the skin's texels, so they show the paint of the skin they close, like the fittings."""
    G = LP.groups(nm)
    return (G['wingskin'] | G['fold']) & (np.abs(N[:, 0]) > 0.85) & (np.abs(P[:, 0]) > 1.0)


def borrowed(S, ends=True):
    """fittings built after the pack (sensor fairings, pylons, gun fairings) carry the paint of the skin they are mounted on: their texels
    are the skin's (rasterised after them). For their samples the scheme is evaluated where the texel's writer lies on the skin; returns the
    substituted P / N / names and the distance (m) from each borrower sample to that skin point."""
    P, N, nm = S['P'].copy(), S['N'].copy(), S['nm'].copy()
    b = np.array([str(n).startswith(BORROW) for n in nm])
    if ends:
        b |= end_faces(S['P'], S['N'], S['nm'])
    x = np.clip(np.round(S['U'][b, 0] * RES - 0.5).astype(int), 0, RES - 1); y = np.clip(np.round(S['U'][b, 1] * RES - 0.5).astype(int), 0, RES - 1)
    names = list(RASTER['names']) + ['']
    wn = np.array(names)[RASTER['pid'][y, x]]
    skin = ~np.array([str(n).startswith(BORROW) for n in wn]) & (RASTER['pid'][y, x] >= 0)
    idx = np.where(b)[0][skin]
    dist = np.linalg.norm(RASTER['pos'][y, x][skin] - S['P'][idx], axis=1)
    P[idx] = RASTER['pos'][y, x][skin]; N[idx] = RASTER['nrm'][y, x][skin]; nm[idx] = wn[skin]
    return P, N, nm, b, dist


def display(key, img, S, Z):
    shown = bilinear(img, S['U'])
    P, N, nm, b, dist = BORROWED
    good = jitter_ok(key, P, N, nm, shown)
    st = dict(samples=int(len(good)), bad=int((~good).sum()), borrowed_samples=int(b.sum()), zones={})
    if '--dump' in argv:
        bi = np.where(~good)[0]
        np.savez(os.path.join(CACHE, f'bad_{key}.npz'), P=S['P'][bi], N=S['N'][bi], nm=S['nm'][bi], U=S['U'][bi], shown=shown[bi],
                 exp=LP.colour(key, P[bi], N[bi], nm[bi], TB, aa))
    for zn, zm in Z.items():
        st['zones'][zn] = dict(samples=int(zm.sum()), bad=int((zm & ~good).sum()))
    G = LP.groups(S['nm'])
    st['bad_by_group'] = {g: int((G[g] & ~good).sum()) for g in ('canopy', 'sensor', 'pylon', 'gun', 'wing', 'fus', 'vtail', 'htail', 'gear')}
    return st, good


def seams(key, img, B, kd_pairs):
    shown = bilinear(img, B['U'])
    exp = LP.colour(key, B['P'], B['N'], B['nm'], TB, aa)
    i, j = kd_pairs
    # skin continuity across a break: both faces facing the same way (two walls facing each other across a hinge gap are not seen)
    facing = (B['N'][i] * B['N'][j]).sum(1) > 0.5
    i, j = i[facing], j[facing]
    same_scheme = np.abs(exp[i] - exp[j]).max(1) < 0.06
    jump = same_scheme & (np.abs(shown[i] - shown[j]).max(1) > 0.15)
    # a hard camo / marking edge within two texels of either sample is not a seam (bilinear filtering blurs it over one texel):
    # count a jump only where the scheme is uniform (+- 0.06) at both samples and at 2 texels around each
    cand = np.where(jump)[0]
    if len(cand):
        for side in (i, j):
            q = side[cand]
            n = B['N'][q]
            a = np.cross(n, np.array([0, 0, 1], F32)); a[np.linalg.norm(a, axis=1) < 0.1] = np.array([1, 0, 0], F32)
            a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(n, a)
            for D in (a, -a, b, -b):
                e2 = LP.colour(key, B['P'][q] + D * 2 * ts, n, B['nm'][q], TB, aa)
                edge = np.abs(e2 - exp[q]).max(1) >= 0.06
                jump[cand[edge]] = False
    pk = np.array([' | '.join(sorted((PART(B['nm'][a_]), PART(B['nm'][b_])))) for a_, b_ in zip(i, j)])
    brk = {}
    for k_ in np.unique(pk[same_scheme]):
        m_ = same_scheme & (pk == k_)
        brk[str(k_)] = [int(m_.sum()), int((jump & m_).sum())]
    return dict(pairs=int(same_scheme.sum()), jumps=int(jump.sum()), breaks=brk, examples=[(B['nm'][a], B['nm'][b], [round(float(v), 3) for v in B['P'][a]]) for a, b in zip(i[jump][:5], j[jump][:5])])


def PART(n):
    return {'wing_C': 'fus_center', 'fillet_L': 'fus_center', 'fillet_R': 'fus_center'}.get(str(n), str(n))


def pairs_across_parts(B, r=0.006):
    from collections import defaultdict
    part = np.array([{'wing_C': 'fus_center', 'fillet_L': 'fus_center', 'fillet_R': 'fus_center'}.get(n, n) for n in B['nm']])   # one Unity part per object
    kd = kdtree.KDTree(len(B['P']))
    for k, p in enumerate(B['P']):
        kd.insert(Vector(p.tolist()), k)
    kd.balance()
    I, J = [], []
    for k, p in enumerate(B['P']):
        best = None
        for (co, idx, d) in kd.find_range(Vector(p.tolist()), r):
            if part[idx] != part[k] and idx > k:
                if best is None or d < best[1]:
                    best = (idx, d)
        if best is not None:
            I.append(k); J.append(best[0])
    return np.array(I, int), np.array(J, int)


# ============================================================================================ run
def main():
    table = json.load(open(os.path.join(TEX, 'lf40_liveries.json')))
    R('table: 8 rows in menu order, BDF Gray Camo / Matte Gray / Temperate Camo / Navy Hex then PALA Desert Splinter / Desert Digital Camo / '
      'Matte Black / Navy Splinter, none shared, gloss as designed; FAILURE PATH: a shared row', LV.rows_ok(table) and not LV.rows_ok(
          {**table, LV.ORDER[0]: dict(table[LV.ORDER[0]], both=True)}), ', '.join(e['name'] for e in table.values()))
    ok, d = AG.compare(AG.scene_parts(), AG.load_manifest(os.path.join(TEX, 'lf40_atlas_manifest.json')), TEX)
    R('atlas guard: the texture manifest == this model\'s livery atlas, every livery / skin texture painted on it', ok, AG.summary(ok, d, 'lf40_atlas_manifest.json')[:300] if hasattr(AG, 'summary') else str(d)[:300])
    raster = np.load(os.path.join(CACHE, 'raster.npz'))
    conflict = raster['conflict']
    R('UV sharing measured (faces built after the pack borrow UV): texels written by two faces > 10 mm apart (reported; the display rows judge it)',
      True, f"{int((conflict > 0.010).sum())} texels, worst {conflict.max() * 1000:.1f} mm")
    S, B = samples()
    Z = zone_masks(S['P'], S['nm'])
    global RASTER, BORROWED
    RASTER = {k: raster[k] for k in raster.files}
    BORROWED = borrowed(S)
    dist = BORROWED[4]
    bn = BORROWED[2][BORROWED[3]]
    per = {}
    for g in BORROW:
        sel = np.array([str(n).startswith(g) for n in S['nm'][BORROWED[3]]])
        if sel.any():
            dd = np.linalg.norm(BORROWED[0][BORROWED[3]][sel] - S['P'][BORROWED[3]][sel], axis=1)
            per[g.rstrip('_')] = dict(samples=int(sel.sum()), p50_mm=round(float(np.median(dd)) * 1000, 1), p90_mm=round(float(np.percentile(dd, 90)) * 1000, 1))
    ef = end_faces(S['P'], S['N'], S['nm'])
    if ef.any():
        dd = np.linalg.norm(BORROWED[0][ef] - S['P'][ef], axis=1)
        per['wing_end_faces'] = dict(samples=int(ef.sum()), p50_mm=round(float(np.median(dd)) * 1000, 1), p90_mm=round(float(np.percentile(dd, 90)) * 1000, 1))
    R('borrowed paint: sensor fairings, pylons and gun fairings carry the paint of the skin they sit on (their texels are the skin texels), taken from '
      'within 0.25 m of each face at 90 % of their samples (the camo continues onto the fitting); R6 attempt 3: the wing break / fold end faces '
      'likewise (their texels are skin texels), within 0.35 m at 90 %',
      all(v['p90_mm'] <= (350 if k == 'wing_end_faces' else 250) for k, v in per.items()) and len(per) == 4, per)
    BORROWED_OLD = borrowed(S, ends=False)
    print('[r6] samples', len(S['P']), 'boundary points', len(B['P']))
    # seam pairs: the surface samples + points every 10 mm just inside every open edge (the part breaks), within 8 mm on two parts
    Bnd = B
    B = {k: np.concatenate([S[k], Bnd[k]]) for k in ('P', 'N', 'U', 'nm')}
    kdp = pairs_across_parts(B, r=0.008)
    print('[r6] seam pairs', len(kdp[0]))
    res = dict(display={}, seams={}, demarc={})
    for key in KEYS:
        img = load_tex(key)
        st, good = display(key, img, S, Z)
        keep_b = BORROWED; BORROWED = BORROWED_OLD
        st_old, _ = display(key, img, S, Z) if key in ('pala_desertsplinter', 'pala_desertdigital') else ({'bad': None}, None)
        BORROWED = keep_b
        st['bad_end_faces_own_position'] = st_old['bad']
        res['display'][key] = st
        R(f'display {key}: the baked texture shows the scheme at every paint face\'s own position (<= {LV.GATES["reproj_share"]:.1%} off overall, '
          f'<= {LV.GATES["reproj_zone_share"]:.0%} per changed zone)', LV.reproj_ok(st),
          f"{st['bad']}/{st['samples']} off" + (f" (end faces scored at their own position instead: {st['bad_end_faces_own_position']})" if st['bad_end_faces_own_position'] is not None else '') + "; zones " + ', '.join(f"{k} {v['bad']}/{v['samples']}" for k, v in st['zones'].items()) + f"; by group {st['bad_by_group']}")
        sm = seams(key, img, B, kdp)
        res['seams'][key] = sm
        R(f'seams {key}: no colour jump across a part break where the scheme is continuous (overall and per break)', LV.seam_ok(sm),
          f"{sm['jumps']}/{sm['pairs']} jumps over {len(sm['breaks'])} breaks; worst breaks {sorted(sm['breaks'].items(), key=lambda kv: -kv[1][1] / max(kv[1][0], 1))[:3]} {sm['examples'][:2]}")
    # ---------------------------------------------------------------- failure paths (mutated copies)
    k0 = 'pala_matteblack'
    img = load_tex(k0)
    sh = np.roll(img, 3, axis=1)
    st, _ = display(k0, sh, S, Z)
    st2, _ = display('bdf_temperate', np.roll(load_tex('bdf_temperate'), 3, axis=1), S, Z)
    R('FAILURE PATH display: the texture shifted 3 texels (a UV mismatch) fails the display row (matte black and temperate)', not LV.reproj_ok(st2),
      f"temperate {st2['bad']}/{st2['samples']}; matte black {st['bad']}/{st['samples']} (a near-uniform scheme hides a shift: the temperate camo shows it)")
    for k1 in ('pala_matteblack', 'bdf_navyhex'):
        img = load_tex(k1)
        mk = (img.sum(-1) > -1)
        m = raster['pid'] >= 0
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        bad = img.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                bad[np.roll(np.roll(edge, dy, 0), dx, 1)] = 0.85
        sm = seams(k1, bad, B, kdp); st, _ = display(k1, bad, S, Z)
        R(f'FAILURE PATH seams {k1}: light texels along every UV island edge (the GA-25X white tail seam) fail the seam / display rows',
          not (LV.seam_ok(sm) and LV.reproj_ok(st)), f"seam jumps {sm['jumps']}/{sm['pairs']}, display {st['bad']}/{st['samples']}")
    k2 = 'pala_desertsplinter'
    img = load_tex(k2).copy()
    m = raster['pid'] >= 0
    names = list(raster['names'])
    fin_id = names.index('wing_mid_L')
    fm = raster['pid'] == fin_id
    Pf = raster['pos'][fm] + np.array([0.0, 0.37, 0.21], F32)
    img[fm] = LP.colour(k2, Pf, raster['nrm'][fm], np.full(fm.sum(), 'wing_mid_L'), TB, aa)
    sm = seams(k2, img, B, kdp)
    R('FAILURE PATH seams: the left middle wing painted in its own frame (camo shifted 0.43 m: jumps at its breaks to the inner wing, tip, aileron) fails the seam row',
      not LV.seam_ok(sm), f"{sm['jumps']}/{sm['pairs']} jumps; its breaks {dict((k, v) for k, v in sm['breaks'].items() if 'wing_mid_L' in k)}")
    # ---------------------------------------------------------------- demarcation (desert schemes)
    ys = np.arange(-6.6, 2.05, 0.01)
    zs = np.array([LV.demarc_z(float(v)) for v in ys])
    pos = raster['pos'][m]; nrm = raster['nrm'][m]; nm = np.array(names + [''])[raster['pid'][m]]
    G = LP.groups(nm)
    fus = G['fus'] & ~G['wing'] & ~G['canopy']
    # the A6M2-style failure path: a line at 30 % of the local fuselage height read from the texels' profile (zt / zb per 10 mm)
    zt = np.array([pos[fus & (np.abs(pos[:, 1] - v) < 0.006), 2].max() if (fus & (np.abs(pos[:, 1] - v) < 0.006)).any() else np.nan for v in ys])
    zb = np.array([pos[fus & (np.abs(pos[:, 1] - v) < 0.006), 2].min() if (fus & (np.abs(pos[:, 1] - v) < 0.006)).any() else np.nan for v in ys])
    ok_ = ~np.isnan(zt)
    prof = zb + 0.30 * (zt - zb)
    R(f'demarcation line DEMARC(y) steps <= {LV.DEMARC_STEP_MM} mm (10 mm stations, nose to tail, canopy / intake / sensors / hook slot '
      'included); FAILURE PATH: the line from the fuselage profile (30 % of the local height, the 2026-11-01 tail-seam cause) steps',
      LV.demarc_ok(list(ys), list(zs)) and not LV.demarc_ok(list(ys[ok_]), list(prof[ok_])),
      f"DEMARC worst {LV.line_steps_mm(list(ys), list(zs)):.2f} mm; profile line worst {LV.line_steps_mm(list(ys[ok_]), list(prof[ok_])):.1f} mm")
    res['demarc']['profile_line_worst_mm'] = LV.line_steps_mm(list(ys[ok_]), list(prof[ok_]))
    side = fus & (np.abs(nrm[:, 0]) > 0.5) & (nrm[:, 2] < LV.FILLET_UP_NZ - 0.05)
    side &= ~LP.le_band(pos, G, TB) & ~LP.dielectric(pos, nrm, G, TB) & ~LP.antiglare(pos, nrm, G)
    side &= LP.strip_dist(TB, pos) > 0.06
    side &= ~((np.abs(pos[:, 1] - LV.EMBLEM_FUS['y']) < 0.5) | (np.abs(pos[:, 1] - LV.RESCUE['y']) < 0.25) | (pos[:, 1] > 1.5))
    zd = LP.demarc_vec(pos[:, 1])
    for key in ('pala_desertsplinter', 'pala_desertdigital'):
        img = load_tex(key)[m]
        under = LP.hexc(LV.SCHEMES[key]['under'])
        uppers = [LP.hexc(h) for h, _ in (LV.SCHEMES[key].get('shards') or LV.SCHEMES[key].get('pixels'))] + ([LP.hexc(LV.SCHEMES[key]['accent'])] if 'accent' in LV.SCHEMES[key] else [])
        is_under = hue_under(img)
        expect = pos[:, 2] < zd
        far = np.abs(pos[:, 2] - zd) > ts
        sel = side & far
        st = dict(texels=int(sel.sum()), agree=int((sel & (is_under == expect)).sum()))
        # measured line per 10 mm bin and side: the highest 'under' texel below the line +- 50 mm
        meas = {}
        for sgn, sn in ((-1, 'L'), (1, 'R')):
            yl, zl = [], []
            for v in np.arange(-6.0, 1.45, 0.01):
                b = side & (np.sign(pos[:, 0]) == sgn) & (np.abs(pos[:, 1] - v) < 0.005) & (np.abs(pos[:, 2] - LV.demarc_z(float(v))) < 0.05)
                if (b & is_under).sum() >= 1 and (b & ~is_under).sum() >= 1:
                    zu = pos[b & is_under, 2].max(); zo = pos[b & ~is_under, 2]
                    zo = zo[zo > zu]
                    if len(zo):
                        yl.append(v); zl.append(0.5 * (zu + zo.min()))
            dev = np.abs(np.array(zl) - np.array([LV.demarc_z(float(v)) for v in yl])) * 1000 if yl else np.array([1e9])
            meas[sn] = dict(stations=len(yl), dev_p95_mm=round(float(np.percentile(dev, 95)), 2), dev_max_mm=round(float(dev.max()), 2))
        st['measured'] = meas
        res['demarc'][key] = st
        dev_ok = all(v['stations'] >= 300 and v['dev_p95_mm'] <= 1.5 * ts * 1000 for v in meas.values())
        R(f'demarcation {key}: baked fuselage-side texels agree with DEMARC (under below it) beyond one texel of the line (>= {LV.GATES["demarc_agree"]:.1%}), '
          'and the line measured on the texels (10 mm stations, each side) stays within 1.5 texels of DEMARC at 95 % of the stations',
          LV.demarc_agree_ok(st) and dev_ok, f"{st['agree']}/{st['texels']} agree; measured line (texel-quantised, {ts * 1000:.1f} mm texels): {meas}")
    # FAILURE PATH: a texture painted with the profile line instead of DEMARC disagrees
    key = 'pala_desertsplinter'
    img = load_tex(key)[m].copy()
    zp = np.interp(pos[:, 1], ys[ok_], prof[ok_])
    flip = side & ((pos[:, 2] < zp) != (pos[:, 2] < zd))
    img[flip & (pos[:, 2] < zp)] = LP.hexc(LV.SCHEMES[key]['under'])
    img[flip & (pos[:, 2] >= zp)] = LP.hexc('#9B8B7C')
    is_under = hue_under(img)
    sel = side & (np.abs(pos[:, 2] - zd) > ts)
    stf = dict(texels=int(sel.sum()), agree=int((sel & (is_under == (pos[:, 2] < zd))).sum()))
    R('FAILURE PATH demarcation: a desert texture painted on the profile line fails the agreement row', not LV.demarc_agree_ok(stf), f"{stf['agree']}/{stf['texels']}")
    # ---------------------------------------------------------------- keep-out + hook
    _, parts = LP.colour('bdf_mattegray', pos, nrm, nm, TB, aa, return_parts=True)
    dmin = float(LP.strip_dist(TB, pos[parts['marks']]).min() * 1000) if parts['marks'].any() else 1e9
    R(f'keep-out: every marking texel >= {LV.GATES["keepout_mm"]:.0f} mm from a gear-down strip', LV.keepout_ok(dmin), f'{dmin:.1f} mm; {int(parts["marks"].sum())} marking texels')
    R('keep-out FAILURE PATH: a marking 5 mm from a strip fails', not LV.keepout_ok(5.0), '')
    hk = bpy.data.objects.get('tailhook')
    mats = {'tailhook': [s.material.name for s in hk.material_slots if s.material]} if hk else {}
    used = sorted({hk.material_slots[p.material_index].material.name for p in hk.data.polygons}) if hk else []
    R('hook (USER 2026-11-29): modern finish, no yellow tip: tailhook materials hook (satin dark grey) + hook_tip (bare steel), none yellow; '
      'FAILURE PATH: the A6M2 materials (hook + hookyellow)', LV.hook_ok(mats) and 'hookyellow' not in used and not LV.hook_ok({'tailhook': ['hook', 'hookyellow']}),
      f'slots {mats.get("tailhook")}, faces use {used}')
    # ---------------------------------------------------------------- R6 attempt 2 (visual review of 80b5f2b), each with its failure path
    a1 = LV.a6m2_materials(open(os.path.join(ROOT, 'blender', 'a6m2', 'build_a6m2.py'), encoding='utf-8').read())
    got = {}
    for n_ in LV.PERIOD_NAMES:
        mt = bpy.data.materials.get(n_)
        b_ = mt.node_tree.nodes.get('Principled BSDF') if mt and mt.use_nodes else None
        if b_:
            got[n_] = (tuple(b_.inputs['Base Color'].default_value), float(b_.inputs['Metallic'].default_value), float(b_.inputs['Roughness'].default_value))
    users = {n_: sorted({o.name for o in bpy.data.objects if o.type == 'MESH' and any(sl.material and sl.material.name == n_ for sl in o.material_slots)}) for n_ in LV.PERIOD_NAMES}
    R('modern finishes (attempt 2): the materials seen from outside (well = gear-door insides / wheel wells / flap interiors / hook slot, well_dark, '
      'interior = inner skin, ck_dark, spinner) are neutral modern finishes, the spinner dark; FAILURE PATH: the A6M2 rows (aotake teal, cockpit green, chrome)',
      LV.modern_ok(got) and not LV.modern_ok(a1) and len(a1) == 5, dict(got={k: [round(x, 3) for x in v[0][:3]] + [round(v[1], 2)] for k, v in got.items()}, users={k: v[:8] for k, v in users.items()}))
    Gt = LP.groups(nm)
    sp = LP.pattern_spread('bdf_mattegray', pos, nrm, Gt)
    with LP.with_scheme('bdf_mattegray', LV.ATTEMPT1['bdf_mattegray']):
        sp1 = LP.pattern_spread('bdf_mattegray', pos, nrm, Gt)
    img = load_tex('bdf_mattegray')[m]
    _, pm = LP.colour('bdf_mattegray', pos, nrm, nm, TB, aa, return_parts=True)
    plain = ~pm['marks'] & ~LP.le_band(pos, Gt, TB) & ~LP.dielectric(pos, nrm, Gt, TB) & ~LP.antiglare(pos, nrm, Gt) & ~Gt['canopy']
    Lb = img[plain].mean(1)
    R('BDF Matte Gray near-uniform like the stock FS-12 matte gray: pattern luminance spread (p5-p95) <= 3 % over every paint texel; FAILURE PATH: '
      'the attempt-1 checker (#7C7B7B / #696869)', LV.uniform_ok(sp) and not LV.uniform_ok(sp1),
      f'spread {sp:.3f} (attempt 1 {sp1:.3f}); baked plain-skin texels p5-p95 {np.percentile(Lb, 95) - np.percentile(Lb, 5):.3f} incl. panel lines / weathering')
    dk = {}
    for k_ in ('pala_desertsplinter', 'pala_navysplinter'):
        dk[k_] = LP.dark_share(k_, pos, nrm, Gt)
    with LP.with_scheme('pala_desertsplinter', LV.ATTEMPT1['pala_desertsplinter']):
        dk1 = LP.dark_share('pala_desertsplinter', pos, nrm, Gt)
    imd = load_tex('pala_desertsplinter')[m]
    _, pd = LP.colour('pala_desertsplinter', pos, nrm, nm, TB, aa, return_parts=True)
    pl2 = ~pd['marks'] & ~LP.le_band(pos, Gt, TB) & ~LP.dielectric(pos, nrm, Gt, TB) & ~LP.antiglare(pos, nrm, Gt)
    baked_dark = float((imd[pl2].mean(1) < 0.14).mean())
    R('splinter schemes: no near-black flecks (no pattern colour darker than luminance 0.16, 0 % of the paint texels); FAILURE PATH: the attempt-1 '
      'desert accent #1F1B1A', all(v == 0.0 for v in dk.values()) and LV.no_flecks_ok([LP.hexc(h) for h in LV.design_colours('pala_desertsplinter')])
      and dk1 > 0.03 and not LV.no_flecks_ok([LP.hexc(h) for h in LV.design_colours('pala_desertsplinter')] + [LP.hexc('#1F1B1A')]),
      f'dark share {dk} (attempt 1 {dk1:.3f}); baked desert plain-skin texels < 0.14: {baked_dark:.4f}')
    g0, g1 = LP.pala_gap_dark(False), LP.pala_gap_dark(True)
    R('PALA mark: no dark block behind the three point triangles (the ring gaps show the paint); FAILURE PATH: the faction_marks blocks (attempt 1)',
      g0 < 0.02 and g1 > 0.9 and not LP.PALA_BLOCKS, f'black in the gaps {g0:.3f} (with blocks {g1:.3f})')
    nh = LV.SCHEMES['bdf_navyhex']
    lo_ = LP.under_cov(pos, nrm, Gt, aa)
    im_n = load_tex('bdf_navyhex')[m]
    _, pn = LP.colour('bdf_navyhex', pos, nrm, nm, TB, aa, return_parts=True)
    sel_u = (lo_ > 0.99) & ~pn['marks'] & ~LP.dielectric(pos, nrm, Gt, TB) & ~LP.le_band(pos, Gt, TB) & ~Gt['engine'] & ~Gt['canopy']
    sel_u &= pn['H'] == 0                                         # off the panel lines (they darken the paint 16 %)

    def lower_share(im):
        """R6 attempt 3 (technical review of c819053): ABSOLUTE colour (brightness and cast) within 0.035 of #535556 (the upper #5B6263 is
        0.051 away), not the tone-normalised cast of attempt 2."""
        return float((np.abs(im[sel_u] - LP.hexc(nh['under'])).max(1) <= LV.NAVY_LOWER_TOL).mean())
    sh0 = lower_share(im_n)
    a1p = os.path.join(CACHE, 'a1_lf40_livery_bdf_navyhex.png')        # the attempt-1 texture (80b5f2b, same atlas), extracted by run_lf40
    sh1 = lower_share(T.load_image(a1p)[..., :3][m]) if os.path.exists(a1p) else None
    up_ = im_n.copy(); up_[sel_u] = LP.hexc(nh['base'])                 # the lower surfaces painted the upper grey
    sh2 = lower_share(up_)
    R('BDF Navy Hex: plain lower grey #535556 (brightness and cast, within 0.035) on >= 90 % of the lower texels off the panel lines, one upper '
      'grey; FAILURE PATHS: the attempt-1 texture (80b5f2b: no lower colour, two greys + patches) and the lower surfaces in the upper grey #5B6263',
      'under' in nh and 'alt' not in nh and sh0 >= LV.NAVY_LOWER_SHARE and sh1 is not None and sh1 < LV.NAVY_LOWER_SHARE and sh2 < LV.NAVY_LOWER_SHARE,
      f'{int(sel_u.sum())} lower texels: {sh0:.4f} the lower grey; attempt-1 texture {sh1 if sh1 is None else round(sh1, 4)}; upper grey there {sh2:.4f}')
    # ---------------------------------------------------------------- R6 attempt 3 (visual review of c819053), each with its failure path
    sd = T.load_image(os.path.join(STOCK_DUMP, LV.STOCK_REF['pala_desertsplinter'][1]))[..., :3][::-1]       # rows top-down
    sst = LP.stock_shard_stats(sd, STOCK_TEXEL_M)
    smed = float(np.median([x['area_p50'] for x in sst]))
    ours = LP.shard_stats('pala_desertsplinter')
    with LP.with_scheme('pala_desertsplinter', LV.ATTEMPT2['pala_desertsplinter']):
        a2s = LP.shard_stats('pala_desertsplinter')
    R('PALA Desert Splinter shards (attempt 3): jagged triangles in random directions (edge length in the 4 most common of 18 directions <= '
      f'{LV.SHARD_TOP4_MAX}), fragment median area within 1/2-2 x the stock FS-20 desert at the same scale, mixed sizes (p90/p10 >= {LV.SHARD_SPREAD_MIN:.0f}); '
      'FAILURE PATH: the attempt-2 slab-cell quilt', LV.shards_ok(ours, smed) and not LV.shards_ok(a2s, smed),
      dict(ours={k: (round(v, 4) if isinstance(v, float) else v) for k, v in ours.items()}, stock=[dict(crop=x['crop'], top4=round(x['top4'], 3),
           area_p50=round(x['area_p50'], 4), size_spread=round(x['size_spread'], 1)) for x in sst], stock_median_area=round(smed, 4),
           attempt2=dict(top4=round(a2s['top4'], 3), area_p50=round(a2s['area_p50'], 4))))
    res['shards'] = dict(ours=ours, stock=sst, attempt2=a2s)
    # antialiased camo edges on the BAKED desert texture: wing upper surfaces off markings / bands / panel lines / the lower colour
    full = load_tex('pala_desertsplinter')
    _, pdd = LP.colour('pala_desertsplinter', pos, nrm, nm, TB, aa, return_parts=True)
    keep = (Gt['wingskin'] & (nrm[:, 2] > 0.5) & ~pdd['marks'] & ~LP.le_band(pos, Gt, TB) & ~LP.dielectric(pos, nrm, Gt, TB) & (pdd['H'] == 0)
            & (LP.under_cov(pos, nrm, Gt, aa) < 0.01))
    msk = np.zeros(m.shape, bool); msk[m] = keep
    pal_d = np.stack([LP.hexc(h) for h, _ in LV.SCHEMES['pala_desertsplinter']['shards']])
    mix0, ne0 = LP.edge_mixed_share(full, pal_d, 0.04, msk)
    hard = full.copy()
    hc = LP.pattern('pala_desertsplinter', pos[keep], nrm[keep], LP.groups(nm[keep]))
    yy_, xx_ = np.where(m)
    hard[yy_[keep], xx_[keep]] = hc
    mix1, ne1 = LP.edge_mixed_share(hard, pal_d, 0.04, msk)
    R(f'PALA Desert Splinter edges antialiased in the baked texture (>= {LV.EDGE_MIXED_MIN:.0%} of the camo-edge texel pairs on the wing tops hold a '
      'blended texel: no texel staircase); FAILURE PATH: the same texels painted with the hard pattern (the attempt-2 bake)',
      LV.edges_aa_ok(mix0) and not LV.edges_aa_ok(mix1), f'{mix0:.3f} of {ne0} edge pairs (hard {mix1:.3f} of {ne1})')
    # ---------------------------------------------------------------- R6fix (visual review of f79ada6: Navy Hex), each with its failure path
    sh_ = T.load_image(os.path.join(STOCK_DUMP, LV.STOCK_REF['bdf_navyhex'][1]))[..., :3][::-1]          # rows top-down
    sidx, smed = LP.stock_hex_index(sh_)
    s_blk = LP.hex_stats(sidx, LV.HEX_TEXEL_M, 'black'); s_all = LP.hex_stats(sidx, LV.HEX_TEXEL_M, 'all')
    nh = LV.SCHEMES['bdf_navyhex']
    o_idx = LP.plane_hex_index('bdf_navyhex', 12.0)
    o_blk = LP.hex_stats(o_idx, LV.HEX_TEXEL_M, 'black'); o_all = LP.hex_stats(o_idx, LV.HEX_TEXEL_M, 'all')
    with LP.with_scheme('bdf_navyhex', LV.ATTEMPT3['bdf_navyhex']):
        a_idx = LP.plane_hex_index('bdf_navyhex', 12.0)
        a3_blk = LP.hex_stats(a_idx, LV.HEX_TEXEL_M, 'black'); a3_all = LP.hex_stats(a_idx, LV.HEX_TEXEL_M, 'all')
        a3_dirs = LP.hex_plane_dirs('bdf_navyhex')
    o_dirs = LP.hex_plane_dirs('bdf_navyhex')
    tone_d = [float(np.abs(LP.hexc(h) - smed[i]).max()) for i, (h, _) in enumerate(nh['tones'])]
    a3_cols = [nh_ for nh_ in (LV.ATTEMPT3['bdf_navyhex']['base'], LV.ATTEMPT3['bdf_navyhex']['patch'])]
    a3_d = [float(min(np.abs(LP.hexc(h) - m_).max() for m_ in smed)) for h in a3_cols]
    res['navyhex'] = dict(stock_black=s_blk, stock_all=s_all, stock_medians=['#%02X%02X%02X' % tuple(int(round(v * 255)) for v in m_) for m_ in smed],
                          ours_black=o_blk, ours_all=o_all, ours_dirs=o_dirs, attempt3_black=a3_blk, attempt3_all=a3_all, attempt3_dirs=a3_dirs)
    R('BDF Navy Hex (R6fix) pattern vs the stock FS-20 Navy Hex at the same scale (14.9 mm per pixel, one pipeline): hexagon lattice of the near-black '
      f'clusters and of all tones at the stock pitch (+- {LV.HEX_W_TOL:.0%}), coherent (>= {LV.HEX_SCORE_MIN}), three tones each within '
      f'{LV.HEX_SHARE_TOL} of the stock shares, tone colours within 0.03 of the stock medians; FAILURE PATH: the f79ada6 row (axis-aligned 3D Voronoi, 2 tones)',
      LV.hexcam_ok(o_blk, s_blk) and LV.hexcam_ok(o_all, s_blk) and max(tone_d) <= 0.03
      and not LV.hexcam_ok(a3_blk, s_blk) and not LV.hexcam_ok(a3_all, s_blk) and max(a3_d) > 0.03,
      dict(stock=dict(w_black=s_blk['w_m'], w_all=s_all['w_m'], score=s_blk['score'], shares=s_blk['shares'], medians=res['navyhex']['stock_medians']),
           ours=dict(w_black=o_blk['w_m'], w_all=o_all['w_m'], score=[o_blk['score'], o_all['score']], shares=o_blk['shares'], tone_d=[round(v, 3) for v in tone_d]),
           attempt3=dict(w_black=a3_blk['w_m'], w_all=a3_all['w_m'], score=a3_all['score'], shares=a3_blk['shares'], colour_d=[round(v, 3) for v in a3_d])))
    R(f'BDF Navy Hex (R6fix) cell edges in three directions 60 deg apart (flat patch, 5 mm per pixel): f60 >= {LV.HEX_F60_MIN}, f60 - f90 >= '
      f'{LV.HEX_DIR_MARGIN}; FAILURE PATH: the f79ada6 row (stair steps along the axes)', LV.hexdirs_ok(*o_dirs) and not LV.hexdirs_ok(*a3_dirs),
      dict(ours=[round(v, 3) for v in o_dirs], attempt3=[round(v, 3) for v in a3_dirs]))
    # the BAKED texture on the wing tops, resampled to the plan view at the stock scale (grid turned 17 deg)
    _, pnh = LP.colour('bdf_navyhex', pos, nrm, nm, TB, aa, return_parts=True)
    keep_n = (Gt['wingskin'] & (nrm[:, 2] > 0.5) & ~pnh['marks'] & ~LP.le_band(pos, Gt, TB) & ~LP.dielectric(pos, nrm, Gt, TB) & (pnh['H'] == 0)
              & (LP.under_cov(pos, nrm, Gt, aa) < 0.01))

    # tone shares over EVERY camo texel of the aircraft (upper colour, off markings / bands / panel lines / canopy / anti-glare): the wing
    # tops alone are ~13 m2 against a 1.2 m tone field (first R6fix bake: wing tops 0.547 / 0.251 / 0.203, whole aircraft reported below)
    camo_n = ((LP.under_cov(pos, nrm, Gt, aa) < 0.01) & ~pnh['marks'] & ~LP.le_band(pos, Gt, TB) & ~LP.dielectric(pos, nrm, Gt, TB) & (pnh['H'] == 0)
              & ~Gt['canopy'] & ~LP.antiglare(pos, nrm, Gt))

    def baked_stats(img_full):
        pl = LP.resample_plan(pos, img_full[m], keep_n)
        ti = LP.tone_index(np.nan_to_num(pl, nan=9.0), tol=0.06)
        ta = LP.tone_index(img_full[m][camo_n], tol=0.06)
        ta = ta[ta >= 0]
        sh_all = [round(float((ta == t).mean()), 4) for t in range(3)] if len(ta) else [0.0, 0.0, 0.0]
        b, a = LP.hex_stats(ti, LV.HEX_TEXEL_M, 'black'), LP.hex_stats(ti, LV.HEX_TEXEL_M, 'all')
        wing_sh = b['shares']
        b = dict(b, shares=sh_all, wing_shares=wing_sh); a = dict(a, shares=sh_all, wing_shares=wing_sh)
        return b, a, ti
    b_blk, b_all, b_ti = baked_stats(load_tex('bdf_navyhex'))
    a3p = os.path.join(CACHE, 'a3_lf40_livery_bdf_navyhex.png')              # the f79ada6 texture (same atlas), extracted by run_lf40 --r6fix
    if os.path.exists(a3p):
        f_blk, f_all, _ = baked_stats(T.load_image(a3p)[..., :3])
    else:
        f_blk = f_all = None
    res['navyhex'].update(baked_black=b_blk, baked_all=b_all, f79ada6_black=f_blk, f79ada6_all=f_all, baked_camo_px=int((b_ti >= 0).sum()))
    R('BDF Navy Hex (R6fix) BAKED texture: hexagon pitch / coherence on the wing tops resampled to the plan view at 14.9 mm per pixel, tone shares '
      'over every camo texel of the aircraft, the same gate against the stock; FAILURE PATH: the f79ada6 texture (same atlas, same resampling)', LV.hexcam_ok(b_blk, s_blk) and LV.hexcam_ok(b_all, s_blk)
      and f_blk is not None and not LV.hexcam_ok(f_blk, s_blk) and not LV.hexcam_ok(f_all, s_blk),
      dict(baked=dict(w_black=b_blk['w_m'], w_all=b_all['w_m'], score=[b_blk['score'], b_all['score']], shares=b_blk['shares'], wing_shares=b_blk['wing_shares'],
                      windows=b_blk['windows'], camo_px=int((b_ti >= 0).sum()), camo_texels=int(camo_n.sum())),
           f79ada6=None if f_blk is None else dict(w_black=f_blk['w_m'], w_all=f_all['w_m'], score=f_all['score'], shares=f_blk['shares'])))
    thr_now = LP.hex_thresholds_aircraft(pos[camo_n], nrm[camo_n], LP.groups(nm[camo_n]), nh)
    ix_now = LP.hexlat_index(pos[camo_n], nrm[camo_n], LP.groups(nm[camo_n]), nh)
    sh_now = (np.bincount(ix_now, minlength=3) / max(len(ix_now), 1)).round(4).tolist()
    nh_patch = {k_: v_ for k_, v_ in nh.items() if k_ != 'thresholds'}
    LP._HEXT.clear()
    ix_p = LP.hexlat_index(pos[camo_n], nrm[camo_n], LP.groups(nm[camo_n]), nh_patch)
    sh_p = (np.bincount(ix_p, minlength=3) / max(len(ix_p), 1)).round(4).tolist()
    tgt = [s_ for _, s_ in nh['tones']]
    R('BDF Navy Hex (R6fix) tone thresholds are current: recomputed from the camo texels of this bake (quantiles over the aircraft surface) == the '
      'scheme row within 1e-4, the aircraft then shows the design shares within 0.01; FAILURE PATH: thresholds from a 24 m flat patch miss the '
      'shares by > 0.05 on this aircraft', all(abs(a_ - b_) <= 1e-4 for a_, b_ in zip(thr_now, nh['thresholds']))
      and all(abs(a_ - b_) <= 0.01 for a_, b_ in zip(sh_now, tgt)) and max(abs(a_ - b_) for a_, b_ in zip(sh_p, tgt)) > 0.05,
      dict(row=nh['thresholds'], recomputed=thr_now, shares=sh_now, patch_threshold_shares=sh_p, texels=int(camo_n.sum())))
    full_n = load_tex('bdf_navyhex')
    msk_n = np.zeros(m.shape, bool); msk_n[m] = keep_n
    pal_n = np.stack([LP.hexc(h) for h, _ in nh['tones']])
    mixn0, nen0 = LP.edge_mixed_share(full_n, pal_n, 0.04, msk_n)
    hard_n = full_n.copy()
    yy_, xx_ = np.where(m)
    hard_n[yy_[keep_n], xx_[keep_n]] = LP.pattern('bdf_navyhex', pos[keep_n], nrm[keep_n], LP.groups(nm[keep_n]))
    mixn1, nen1 = LP.edge_mixed_share(hard_n, pal_n, 0.04, msk_n)
    R(f'BDF Navy Hex (R6fix) cell edges antialiased in the baked texture (>= {LV.EDGE_MIXED_MIN:.0%} of the tone-edge texel pairs on the wing tops hold '
      'a blended texel); FAILURE PATH: the same texels painted with the hard pattern', LV.edges_aa_ok(mixn0) and not LV.edges_aa_ok(mixn1),
      f'{mixn0:.3f} of {nen0} edge pairs (hard {mixn1:.3f} of {nen1})')
    ok = all(r['ok'] for r in rows)
    json.dump(dict(ok=ok, rows=rows, results=res, tables=dict((k, TB[k]) for k in ('serial', 'emblem_fus_z', 'fold_x', 'tip_x', 'fin_top', 'cowl_front', 'exhaust'))),
              open(OUT, 'w'), indent=1, default=str)
    print('[r6] ALL', 'PASS' if ok else 'FAIL', f'{sum(r["ok"] for r in rows)}/{len(rows)}')


main()
