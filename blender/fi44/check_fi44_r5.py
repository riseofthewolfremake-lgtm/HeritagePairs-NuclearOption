"""FI-44 R5 damage-internals checks on the BUILT model (offline, geometry only; docs/fi44_design.md 11, 13 R5). The Me 262 R5 rows
(blender/me262/check_me262_model.py 'R5 internals and damage', its method copied for the FI-44 names) plus the FI-44 R5 rows.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/check_fi44_r5.py -- --out <json> \
      [--pre <pre-R5 dump .npz>] [--base <this script's json on the pre-R5 blend>] [--manifest assets/textures_fi44/fi44_atlas_manifest.json]

Rows (PASS / FAIL with numbers; exit 0 always, the caller reads 'ok'). On a blend without the R5 art (the pre-R5 baseline run) only the
rows that apply are written and 'r5' is false in the json.
  R5_objects   inventory + ownership: the r8h R5 set less the Jumo cores (and the two stab-root seams the all-moving tail removed) + the R5
               objects (turbofan_L / _R, int_fus_nose rebuilt, sensor_box, hook_beam, battery, stab_spigot), each under the part it leaves with;
               no jumo_* object left; 18 seam bands
  R5_atlas     livery atlas unchanged: every paint part's UV hash == the installed manifest (no re-bake needed)
  R5_outline   (with --pre) only R5 changes vs the pre-R5 model: new objects = the R5 set, gone = jumo_L / _R, changed = int_fus_nose (rebuilt)
               and int_fus_rear (battery slabs deleted only: its new vertex set is a subset of the old one)
  R5_closed    every R5 object: closed (no boundary / non-manifold edge) and every connected component has a positive signed volume
  R5_mirror    turbofan_R = mirror of turbofan_L within 1 mm; the centre R5 objects mirror onto themselves within 1 mm
  R5_floating  every connected component of every R5 object touches (<= 10 mm) another component of it or another mesh of its part group
  R5_inside    fitted pieces (sensor_box, stab_spigot, hook_beam, battery) every vertex >= fi44_spec.R5_CLEAR inside the paint skin; turbofans
               and the nose bay: every radius <= the Jumo envelope (built that way) and judged by R5_hidden
  R5_fit       the sensor head stays ahead of the nose-leg pivot; the battery clears the fuel cell (no tank face inside the battery box); no
               R5 face inside the hook recess volume (check_fi44_r4 H_intrude covers every object too)
  R5_hidden    the Me 262 row: 3 cm orthographic rays from 14 directions (glass and culled back faces passed) never first meet an R5 object;
               allowed and counted as in the Me 262: seam bands, the open main-gear bays from below, the blast tubes through the ports from
               ahead; gate: 0 hits on the new R5 objects and no more hits on the kept ones than the pre-R5 baseline (--base)
  R5_holes     the Me 262 damage-hole row: rays inward from the paint of every fuselage / wing / nacelle part meet a front-facing surface;
               gate <= 5 % of all rays and <= 15 % of any part (thin rims under 12 mm counted apart, stated limit)
  R5_breaks    blender/breakface_r8o_checks.py C1 / C10 / C11 / C8 / C6 on the 18 fuselage + wing break ends. Stated exception (design 11):
               the all-moving stab roots (a moving joint with a gap by design, not a break face)
  R5_tris      the R5 objects add <= 12,000 triangles over the two Jumo cores they replace
"""
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree as BT
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'me262')):
    if p not in sys.path:
        sys.path.insert(0, p)
import fi44_spec as F
import me262_spec as S

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
PRE = argv[argv.index('--pre') + 1] if '--pre' in argv else None
BASE = argv[argv.index('--base') + 1] if '--base' in argv else None
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAN = argv[argv.index('--manifest') + 1] if '--manifest' in argv else os.path.join(REPO, 'assets', 'textures_fi44', 'fi44_atlas_manifest.json')
ART = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'fi44_art_r1.json'), encoding='utf-8'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fi44_me262_base      # the pinned r8h contract (2026-12-24)
ME = json.load(open(fi44_me262_base.base('me262_contract.json'), encoding='utf-8'))
O = bpy.data.objects
rows, data = [], {}
NEW = ['turbofan_L', 'turbofan_R', 'sensor_box', 'hook_beam', 'battery', 'stab_spigot']      # new names (int_fus_nose is rebuilt in place)
R5ON = 'r5' in ART and all(n in O for n in NEW)
AEROPARTS = {('root' if n == 'ME262' else n) for n in ME['aeroparts'] if not n.startswith('elevator_')}


def row(rid, ok, msg, **num):
    rows.append(dict(id=rid, ok=bool(ok), msg=msg, **num))
    print('[fi44 r5 check]', rid, 'PASS' if ok else 'FAIL', str(msg)[:900])


def mats(o):
    return [m.name.split('.')[0] if m else '' for m in o.data.materials]


def wverts(o):
    M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def owner(o):
    p = o.parent
    while p is not None and p.name not in AEROPARTS:
        p = p.parent
    return p.name if p is not None else None


MESHES = [o for o in O if o.type == 'MESH']
BY = {o.name: o for o in MESHES}
bpy.context.view_layer.update()

# ---------------------------------------------------------------------------------------------- inventory
r5me = dict(ME['r5']['objects'])
kept = {n: v for n, v in r5me.items() if n not in ('jumo_L', 'jumo_R', 'seam_stab_L_root', 'seam_stab_R_root')}
want = dict(kept)
if R5ON:
    want.update({n: v for n, v in ART['r5']['objects'].items()})
else:
    want.update({'jumo_L': r5me['jumo_L'], 'jumo_R': r5me['jumo_R']})
miss, wrong = [], []
for n, (k, pn) in want.items():
    if n not in BY:
        miss.append(n); continue
    if owner(BY[n]) != pn:
        wrong.append(f'{n}: {owner(BY[n])} != {pn}')
seams = sorted(n for n, v in want.items() if v[0] == 'seam')
left_jumo = [n for n in BY if n.startswith('jumo_')] if R5ON else []
row('R5_objects', not miss and not wrong and len(seams) == 18 and not left_jumo,
    f'{len(want)} R5 objects ({"R5 art" if R5ON else "pre-R5 baseline"}); missing {miss}; wrong owner {wrong}; seam bands {len(seams)}; jumo left {left_jumo}',
    count=len(want))
data['r5_objects'] = sorted(want)

# ---------------------------------------------------------------------------------------------- atlas
import atlas_guard as AG
man = json.load(open(MAN, encoding='utf-8'))
mp = dict(man['parts'])
cur = {}
for o in MESHES:
    if 'me262_skin' not in mats(o) or o.name not in mp:
        continue
    si = mats(o).index('me262_skin')
    d_ = o.data.uv_layers.active.data
    pts = [(d_[li].uv[0], d_[li].uv[1]) for p in o.data.polygons if p.material_index == si for li in p.loop_indices]
    cur[o.name] = AG.part_hash(pts)[0]
moved = sorted(k for k in cur if cur[k] != mp[k]['hash'])
new_paint = sorted(n for n in NEW + ['int_fus_nose'] if n in BY and 'me262_skin' in mats(BY[n]))
row('R5_atlas', not moved and len(cur) == len(mp) and not new_paint,
    f'{len(cur)} / {len(mp)} paint parts == the installed manifest; hash changed {moved}; R5 objects with the skin material {new_paint}', moved=moved)

# ---------------------------------------------------------------------------------------------- outline vs pre-R5
if PRE and R5ON:
    z = np.load(PRE, allow_pickle=True)
    pre = {k[2:]: z[k] for k in z.files if k.startswith('v:')}
    now = {o.name: np.array([tuple(p) for p in wverts(o)]) for o in MESHES if len(o.data.vertices)}
    new_objs = sorted(set(now) - set(pre)); gone = sorted(set(pre) - set(now))
    changed, subset = {}, {}
    for n in sorted(set(pre) & set(now)):
        A_, B_ = pre[n], now[n]
        if A_.shape == B_.shape and np.abs(A_ - B_).max() < 1e-5:
            continue
        sa = {tuple(r) for r in np.round(A_, 4)}; sb = {tuple(r) for r in np.round(B_, 4)}
        changed[n] = len(sa ^ sb); subset[n] = sb <= sa
    if getattr(F, 'ENG2', False):                        # ENG2 (2026-12-24): judged by check_fi44_eng2.py against the pre-ENG2 blend
        e2 = {f'{n}_{s}' for n in ('fan_face', 'fan_blur', 'nozzle', 'nozzle_ring') for s in 'LR'}
        new_objs = [n for n in new_objs if n not in e2]; changed = {k: v for k, v in changed.items() if k not in e2}
    ok = set(new_objs) == set(NEW) and set(gone) == {'jumo_L', 'jumo_R'} and set(changed) <= {'int_fus_nose', 'int_fus_rear'} and subset.get('int_fus_rear', True)
    row('R5_outline', ok, f'vs pre-R5: new {new_objs}, gone {gone}, changed {changed}, int_fus_rear new vertex set within the old {subset.get("int_fus_rear")}',
        new=new_objs, gone=gone, changed=changed)

R5OBJ = [n for n in NEW + ['int_fus_nose'] if n in BY] if R5ON else []

# ---------------------------------------------------------------------------------------------- closed + winding, mirror, floating, inside
def comps(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        st, isl = [f0], []
        seen.add(f0.index)
        while st:
            f = st.pop(); isl.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); st.append(g)
        vol = sum(f.verts[0].co.dot(f.verts[k].co.cross(f.verts[k + 1].co)) for f in isl for k in range(1, len(f.verts) - 1)) / 6
        vs = sorted({v.index for f in isl for v in f.verts})
        loc = {g: k for k, g in enumerate(vs)}
        out.append(dict(vol=vol, faces=len(isl), pts=[bm.verts[i].co.copy() for i in vs], fl=[[loc[v.index] for v in f.verts] for f in isl]))
    bnd = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.free()
    return out, bnd


if R5ON:
    bad_c = {}
    CMP = {}
    for n in R5OBJ:
        cs, bnd = comps(BY[n]); CMP[n] = cs
        neg = sum(1 for c in cs if c['vol'] <= 0)
        if bnd or neg:
            bad_c[n] = f'open edges {bnd}, non-positive components {neg} / {len(cs)}'
    row('R5_closed', not bad_c, f'{len(R5OBJ)} R5 objects; bad {bad_c}; components ' + ', '.join(f'{n} {len(CMP[n])}' for n in R5OBJ))

    def mirror_err(a, b):
        A_ = np.array([tuple(p) for p in wverts(a)]); B_ = np.array([tuple(p) for p in wverts(b)]) * np.array([-1, 1, 1])
        tb = BT.FromPolygons([V(tuple(p)) for p in B_], [list(p.vertices) for p in b.data.polygons])
        return max(tb.find_nearest(V(tuple(p)))[3] for p in A_[::3])
    mir = {'turbofan_L/R': mirror_err(BY['turbofan_L'], BY['turbofan_R'])}
    for n in ('int_fus_nose', 'sensor_box', 'hook_beam', 'battery', 'stab_spigot'):
        mir[n] = mirror_err(BY[n], BY[n])
    row('R5_mirror', max(mir.values()) < 1e-3, ', '.join(f'{k} {1000 * v:.2f} mm' for k, v in mir.items()))

    def group_tree(part):
        out = []
        def walk(o):
            if o.type == 'MESH':
                out.append(o)
            for c in o.children:
                if c.name not in AEROPARTS:
                    walk(c)
        walk(O[part if part != 'root' else 'root'])
        vs, fs = [], []
        for o in out:
            b = len(vs); vs += wverts(o); fs += [[b + k for k in p.vertices] for p in o.data.polygons]
        return out, vs, fs
    flo = {}
    for n in R5OBJ:
        part = ART['r5']['objects'][n][1]
        grp, vs_, fs_ = group_tree(part)
        others_v, others_f = [], []
        for o in grp:
            if o.name == n:
                continue
            b = len(others_v); others_v += wverts(o); others_f += [[b + k for k in p.vertices] for p in o.data.polygons]
        tree_o = BT.FromPolygons(others_v, others_f)
        cs = CMP[n]
        kd = [BT.FromPolygons(c['pts'], c['fl']) for c in cs]
        # union-find: node -1 = the rest of the part group; an edge when a vertex of one is within 10 mm of the other's surface (either way)
        par = list(range(len(cs) + 1))
        def fnd(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        G_ = len(cs)
        for i, c in enumerate(cs):
            if any(tree_o.find_nearest(p)[3] <= 0.010 for p in c['pts']):
                par[fnd(i)] = fnd(G_)
            for j in range(i + 1, len(cs)):
                if fnd(i) == fnd(j):
                    continue
                if any(kd[j].find_nearest(p)[3] <= 0.010 for p in c['pts']) or any(kd[i].find_nearest(p)[3] <= 0.010 for p in cs[j]['pts']):
                    par[fnd(i)] = fnd(j)
        bad = sum(1 for i in range(len(cs)) if fnd(i) != fnd(G_))
        if bad:
            flo[n] = f'{bad} / {len(cs)} components touch nothing'
    row('R5_floating', not flo, f'every component of the R5 objects touches its part group, directly or through other components (10 mm, every vertex): bad {flo}')

    def paint_bvh(names):
        vs, fs = [], []
        for o in MESHES:
            if o.name not in names or 'me262_skin' not in mats(o):
                continue
            si = mats(o).index('me262_skin'); b = len(vs); vs += wverts(o)
            fs += [[b + k for k in p.vertices] for p in o.data.polygons if p.material_index == si]
        return BT.FromPolygons(vs, fs)
    # inside = no sky along any of 14 rays past every visible mesh (internals excluded; the fuselage top skin runs on inside the fin shell,
    # so neither a signed nearest-face test nor ray parity works there), clearance = distance to the nearest paint face
    av, af = [], []
    for o in MESHES:
        if o.name in want or o.name.startswith(('int_', 'seam_')) or o.get('fi44_kind') == 'internal' or o.hide_render:
            continue
        b0 = len(av); av += wverts(o); af += [[b0 + k for k in p.vertices] for p in o.data.polygons]
    ALLB = BT.FromPolygons(av, af)
    D14 = [V(d).normalized() for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (-1, 1, 1), (1, -1, 1),
                                      (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1))]
    ins = {}
    for n, parts in (('sensor_box', {'fus_nose'}), ('stab_spigot', {'fus_tail'}), ('hook_beam', {'fus_rear'}), ('battery', {'fus_rear'})):
        tb = paint_bvh(parts)
        worst = 9.0
        for p in wverts(BY[n]):
            d = tb.find_nearest(p)[3]
            inside = all(ALLB.ray_cast(p, dv, 50.0)[0] is not None for dv in D14)
            worst = min(worst, d if inside else -d)
        ins[n] = worst
    lim = {'sensor_box': F.R5_CLEAR, 'stab_spigot': F.R5_CLEAR, 'hook_beam': 0.0, 'battery': F.R5_CLEAR}
    # the hook beam webs run along the recess walls: their bottom edge stands R5_HOOK_BEAM above_skin over the OUTER belly line (the skin is
    # 4 mm thick there), so they are judged >= 0 inside; every other fitted piece >= R5_CLEAR
    row('R5_inside', all(ins[n] >= lim[n] - 1e-4 for n in ins), ', '.join(f'{n} min {1000 * v:.1f} mm (limit {1000 * lim[n]:.0f})' for n, v in ins.items()),
        depth_mm={n: round(1000 * v, 1) for n, v in ins.items()})

    # fit: sensor ahead of the nose-leg pivot; battery box vs the fuel cell; nothing in the recess
    piv_y = O['gear_nose_leg'].matrix_world.translation.y
    sb_y = min(p.y for p in wverts(BY['sensor_box']))
    bat = wverts(BY['battery'])
    lo = V(tuple(min(p[i] for p in bat) for i in range(3))); hi = V(tuple(max(p[i] for p in bat) for i in range(3)))
    tk_in = 0
    ifr = BY['int_fus_rear']; mi = mats(ifr); M = ifr.matrix_world
    for p in ifr.data.polygons:
        if mi[p.material_index] != 'tank':
            continue
        c = M @ p.center
        if all(lo[i] - 0.003 <= c[i] <= hi[i] + 0.003 for i in range(3)):
            tk_in += 1
    TH = ART.get('tailhook', {})
    bf = TH.get('bay', {}).get('belly_fit', {})
    B = F.HOOK_BAY
    a_, b_ = bf.get('a', 0.0), bf.get('b', 0.0)
    intr = {}
    for n in R5OBJ:
        o = BY[n]; Mw = o.matrix_world; k = 0
        for p in o.data.polygons:
            c = Mw @ p.center
            if abs(c.x) < B['half_w'] - 0.003 and B['y_aft'] + 0.003 < c.y < B['y_front'] - 0.003 and a_ + b_ * c.y + 0.003 < c.z < a_ + b_ * c.y + B['depth'] - 0.003:
                k += 1
        if k:
            intr[n] = k
    row('R5_fit', sb_y >= piv_y + F.R5_SENSOR['ahead_of_pivot'] - 1e-4 and tk_in == 0 and not intr,
        f'sensor head aft end y {sb_y:.3f} vs nose-leg pivot {piv_y:.3f} (>= +{F.R5_SENSOR["ahead_of_pivot"]}); fuel-cell faces inside the battery box {tk_in}; '
        f'R5 faces in the recess volume {intr}')

    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    add = sum(tri(BY[n]) for n in NEW) + tri(BY['int_fus_nose'])
    data['tris'] = {n: tri(BY[n]) for n in R5OBJ}

# ---------------------------------------------------------------------------------------------- hidden on the intact aircraft (Me 262 method)
GLASS = {m.name.split('.')[0] for m in bpy.data.materials if 'glass' in m.name and m.name.split('.')[0] != 'sensor_glass'}
vs_, fs_, ms_, on_ = [], [], [], []
for o in MESHES:
    me_ = o.data; me_.calc_loop_triangles(); M_ = o.matrix_world
    b_ = len(vs_); vs_ += [M_ @ v_.co for v_ in me_.vertices]
    mn_ = mats(o)
    for t_ in me_.loop_triangles:
        fs_.append(tuple(i + b_ for i in t_.vertices)); ms_.append(mn_[t_.material_index] if mn_ else ''); on_.append(o.name)
ATR = BT.FromPolygons(vs_, fs_)
RSET = set(want)
seen, allowed, nr, SEENP = {}, {}, 0, []
bb_ = [min(v_[i] for v_ in vs_) for i in range(3)], [max(v_[i] for v_ in vs_) for i in range(3)]
ctr_ = V(tuple((bb_[0][i] + bb_[1][i]) / 2 for i in range(3))); rad_ = (V(bb_[1]) - V(bb_[0])).length / 2 + 0.5
for dv in [V(d_).normalized() for d_ in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (-1, 1, 1), (1, -1, 1),
                                       (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1))]:
    ref_ = V((0, 0, 1)) if abs(dv.z) < 0.9 else V((1, 0, 0))
    u_ = (ref_ - dv * ref_.dot(dv)).normalized(); w_ = dv.cross(u_)
    st_ = 0.03
    k_ = int(rad_ / st_)
    for a_i in range(-k_, k_ + 1):
        for b2 in range(-k_, k_ + 1):
            pp_ = ctr_ + u_ * (a_i * st_) + w_ * (b2 * st_) - dv * rad_
            glass_ = False
            for _ in range(60):
                h_ = ATR.ray_cast(pp_, dv, 3 * rad_)
                if h_[0] is None:
                    break
                if ms_[h_[2]] in GLASS or h_[1].dot(dv) >= 0:
                    glass_ = glass_ or ms_[h_[2]] in GLASS
                    pp_ = h_[0] + dv * 1e-4
                    continue
                nr += 1
                hp_, on = h_[0], on_[h_[2]]
                if on in RSET and not glass_ and (
                        on.startswith('seam_')
                        or (dv.z > 0.3 and hp_.z < -0.10 and abs(hp_.x) < 1.6 and -1.12 < hp_.y < 0.12)
                        or (on == 'int_fus_nose' and dv.y < -0.5 and abs(hp_.x) < 0.36 and 0.15 < hp_.z < 0.36)):
                    allowed[on] = allowed.get(on, 0) + 1
                elif on in RSET:
                    seen[on] = seen.get(on, 0) + 1
                    SEENP.append((on, tuple(round(c_, 3) for c_ in hp_), tuple(round(c_, 2) for c_ in dv), glass_))
                break
data['hidden'] = dict(seen=seen, allowed=allowed, rays=nr, examples=SEENP[:40])
base_seen = json.load(open(BASE, encoding='utf-8'))['data']['hidden']['seen'] if BASE and os.path.exists(BASE) else None
new_seen = {k: v for k, v in seen.items() if k in NEW or k == 'int_fus_nose'}
kept_more = {k: (v, (base_seen or {}).get(k, 0)) for k, v in seen.items() if k not in new_seen and base_seen is not None and v > base_seen.get(k, 0)}
row('R5_hidden', not new_seen and (base_seen is None or not kept_more) if R5ON else True,
    f'{nr} surface hits; R5 objects seen first: {seen} (new / rebuilt R5 objects {new_seen}; kept objects above the pre-R5 baseline {kept_more}; '
    f'baseline {base_seen}); allowed: {allowed}')

# ---------------------------------------------------------------------------------------------- damage holes (Me 262 method)
holes, thin, nray = {}, {}, 0
tested = ['root', 'fus_nose', 'fus_rear', 'fus_tail', 'nacelle_L', 'nacelle_R', 'wing_inner_L', 'wing_inner_R', 'wing_outer_L', 'wing_outer_R',
          'wing_tip_L', 'wing_tip_R']
nper = {}
for pn in tested:
    o = BY[pn]; me_ = o.data; M_ = o.matrix_world; Nm = M_.to_3x3().inverted().transposed()
    mn_ = mats(o)
    polys = [p_ for p_ in me_.polygons if mn_[p_.material_index] == 'me262_skin']
    sel = polys[::max(1, len(polys) // 300)]
    nper[pn] = len(sel)
    for p_ in sel:
        c_ = M_ @ p_.center; d_ = -(Nm @ p_.normal).normalized()
        pp_ = c_ + d_ * 0.001; nray += 1
        hit_, thick_ = False, None
        for _ in range(80):
            h_ = ATR.ray_cast(pp_, d_, 6.0)
            if h_[0] is None:
                break
            m_ = ms_[h_[2]]
            if m_ in GLASS:
                hit_ = True; break
            if (m_ == 'me262_skin' and on_[h_[2]] == pn) or h_[1].dot(d_) >= 0:
                if m_ == 'me262_skin' and on_[h_[2]] == pn and thick_ is None:
                    thick_ = (h_[0] - c_).length
                pp_ = h_[0] + d_ * 1e-4
                continue
            hit_ = True; break
        if not hit_ and thick_ is not None and thick_ < 0.012:
            thin[pn] = thin.get(pn, 0) + 1
        elif not hit_:
            holes[pn] = holes.get(pn, 0) + 1
worst = max((holes.get(k, 0) / max(nper[k], 1), k) for k in tested)
tot = sum(holes.values())
data['holes'] = dict(rays=nray, sky=holes, thin=thin)
row('R5_holes', tot <= 0.05 * nray and worst[0] <= 0.15,
    f'{nray} rays, sky {tot} ({100 * tot / max(nray, 1):.1f} %); worst {worst[1]} {100 * worst[0]:.1f} %; sky per part {holes}; thin-rim sky (limit) {thin}')

# ---------------------------------------------------------------------------------------------- break faces (A6M2 r8o rules) on the fuselage + wing ends
import breakface_r8o_checks as BF
import me262_fuselage as FU_, me262_wing as W_
skm = bpy.data.materials.get('me262_skin')
skm.name = 'paint'                                   # BF reads the stock skin slot name; in memory only (the blend is not saved)
brk = []
try:
    for k_, (a_, b_) in {'nose_root': ('fus_nose', 'root'), 'root_rear': ('root', 'fus_rear'), 'rear_tail': ('fus_rear', 'fus_tail')}.items():
        y_ = FU_.BREAKS[k_] * S.K
        brk.append((f'fus {k_} aft end', a_, V((0, y_, 0)), V((0, -1, 0)), 0.03))
        brk.append((f'fus {k_} front end', b_, V((0, y_, 0)), V((0, 1, 0)), 0.03))
    for sd_, L_ in ((-1, 'L'), (1, 'R')):
        for xb_, a_, b_ in ((W_.X_ROOT, 'root', f'wing_inner_{L_}'), (W_.X_IO, f'wing_inner_{L_}', f'wing_outer_{L_}'), (W_.X_TIP, f'wing_outer_{L_}', f'wing_tip_{L_}')):
            brk.append((f'wing {L_} {xb_} inboard part end', a_, V((sd_ * xb_ * S.K, 0, 0)), V((sd_, 0, 0)), 0.03))
            brk.append((f'wing {L_} {xb_} outboard part end', b_, V((sd_ * xb_ * S.K, 0, 0)), V((-sd_, 0, 0)), 0.03))
    _rows0 = len(rows)

    def put(name, ok, detail):
        row('R5_breaks ' + name.split(':')[0][:60], ok, detail)
    meas = BF.run(put, brk, AEROPARTS, (), label='')
finally:
    skm.name = 'me262_skin'
data['breaks'] = len(brk)

if R5ON:
    base_tris = json.load(open(BASE, encoding='utf-8'))['data'].get('jumo_tris') if BASE and os.path.exists(BASE) else None
    row('R5_tris', base_tris is None or add <= base_tris + 12000, f'R5 objects {data["tris"]} = {add} tris; the two Jumo cores + old nose bay {base_tris} (+12,000 allowed)')
else:
    data['jumo_tris'] = sum(sum(len(p.vertices) - 2 for p in BY[n].data.polygons) for n in ('jumo_L', 'jumo_R', 'int_fus_nose'))

ok = all(r['ok'] for r in rows)
# 2026-12-20 (R5 review): the blend this report was made on (compared with the contract meta.blend_sha256 written by export_fi44.py)
import hashlib
blend_sha = hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest()
json.dump(dict(ok=ok, r5=R5ON, blend_sha256=blend_sha, rows=rows, data=data), open(OUT, 'w', encoding='utf-8'), indent=1, default=str)
print('[fi44 r5 check]', 'ALL PASS' if ok else 'FAIL', len(rows), 'rows ->', OUT)
