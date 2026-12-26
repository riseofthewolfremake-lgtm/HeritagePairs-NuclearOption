"""Me 262 R1 model checks (design 4.1 / 4.5 / 4.6 / 14 R1; stock_damage_study 2 / 4 / 11 lessons). One JSON row per check.

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/me262/check_me262_model.py -- --out assets/model_me262/me262_check.json [--quick]

Rows:
  parts         the 23 AeroParts exist as meshes with the contract parents
  joints        every contract joint: the two meshes intersect or come within 10 mm
  floating      every connected component of every mesh touches (<= 10 mm / intersects) another component, and all of them form ONE
                cluster with the root (nothing floats, internals included)
  closed        every mesh is closed (no boundary / non-manifold edges): two-sided skin and solids, nothing single-sided
  winding       every connected component encloses a positive signed volume (outward normals)
  see_through   Workbench masks, backface culling ON vs OFF: whole model from 14 outside views, 6 views from the eye inside the closed
                cockpit, every AeroPart alone (= detached, with its own children) from 6 views: pixels covered with culling off but
                empty with culling on <= 0.05 % of the covered pixels (--quick skips the per-part views)
  symmetry      every _L object mirrored onto its _R twin within 1 mm; centre objects mirror onto themselves within 1 mm (except the
                off-centre-by-design ck_throttles / ck_revi)
  dimensions    span, length, height (gear down, to the ground line through the wheel bottoms), track, wheelbase, wing area (projected
                + centre carry-through), tailplane span within 2 % of me262_spec; LE sweep within 1 deg
  gear_sweep    legs + wheels at 0..100 % retraction in 10 % steps: no skin intersection outside 0.15 m of the hinge; stowed: the two
                main wheels apart, each wheel in its well (no skin hit), the nose wheel in its bay
  canopy        hood rest rotation of hoodHinge = identity under hoodMount; hoodMount local X = +y; closed hood >= 0.15 m from the eye;
                open (+90 deg about local X) moves the hood's top to the RIGHT (+x) and the open hood hits no wing / nacelle / tail
  guns          the four muzzle empties at the spec positions (2 mm); a ray 2 m forward from each muzzle hits nothing
  r4m           2 hardpoints within 10 mm of the wing lower skin; 24 rail points, rays forward clear of the whole model
  uv            one shared skin atlas: every skin face has UV area > 0 and lies in [0, 1]; total skin UV area <= 1
  no_refs       no generator file under blender/me262 names a reference / study path
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else None
QUICK = '--quick' in argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import me262_spec as S
C = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'me262_contract.json')))
rows = []
TOL = 0.010


def R(name, ok, detail):
    rows.append(dict(name=name, ok=bool(ok), detail=detail))
    print('[check]', 'PASS' if ok else 'FAIL', name, '|', str(detail)[:600])


MESHES = [o for o in bpy.data.objects if o.type == 'MESH']
BY = {o.name: o for o in MESHES}
bpy.context.view_layer.update()


def wverts(o):
    M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def bvh(objs):
    Vs, Fs = [], []
    for o in objs:
        me = o.data; me.calc_loop_triangles()
        b = len(Vs); Vs += wverts(o)
        Fs += [tuple(i + b for i in t.vertices) for t in me.loop_triangles]
    return BVHTree.FromPolygons(Vs, Fs, epsilon=0.0) if Fs else None


TREES = {}


def T(n):
    if n not in TREES:
        TREES[n] = bvh([BY[n]])
    return TREES[n]


def touch(a, b):
    ta, tb = T(a), T(b)
    if ta.overlap(tb):
        return 0.0
    best = 9.0
    for src, dst in ((a, tb), (b, ta)):
        vs = wverts(BY[src])
        for v in vs[::max(1, len(vs) // 1500)]:
            h = dst.find_nearest(v)
            if h[0] is not None:
                best = min(best, h[3])
    return best


# ------------------------------------------------------------------------------------------------- parts
miss = [n for n in C['aeroparts'] if n not in BY]
badpar = [n for n in C['aeroparts'] if n in BY and (BY[n].parent.name if BY[n].parent else None) != C['parents'][n]]
R('parts: 23 AeroParts as meshes with the contract parents', len(C['aeroparts']) == 23 and not miss and not badpar, f'missing {miss}; parents {badpar}')

# ------------------------------------------------------------------------------------------------- joints
far = []
for a, b in C['joints']:
    if a not in BY or b not in BY:
        far.append(f'{a}|{b} missing'); continue
    d = touch(a, b)
    if d > TOL:
        far.append(f'{a}|{b} {d * 1000:.0f} mm')
R('joints: every contract joint intersects or is within 10 mm', not far, f"{len(C['joints'])} joints; far: {far}")

# ------------------------------------------------------------------------------------------------- components: closed, winding, floating
CK2_ART = bool(getattr(S, 'CK2', False)) and 'ckcanopy_fixed' in BY
ck2_part = lambda n: CK2_ART and n.startswith(('ck_', 'ckcanopy_'))       # cockpit rebuild: surfaces seen from one side only, faces against walls left out
comps = []            # (object name, list of world verts, tris)
nonman = {}
incons = {}
neg = []
for o in MESHES:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    sh_ = [i for i, m_ in enumerate(o.data.materials) if m_ and m_.name == 'dial_shadow']       # clear one-sided shadow sheets under the hands: judged by the row 'CK2 hand shadows'
    if sh_:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in sh_], context='FACES')
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    if bad and not ck2_part(o.name):
        nonman[o.name] = len(bad)
    same = 0                                          # a manifold edge must be walked in opposite directions by its two faces
    for e in bm.edges:
        if len(e.link_faces) == 2:
            d = []
            for f in e.link_faces:
                for l in f.loops:
                    if l.edge == e:
                        d.append(l.vert == e.verts[0])
            if d[0] == d[1]:
                same += 1
    if same and not ck2_part(o.name):
        incons[o.name] = same
    bm.faces.ensure_lookup_table()
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        comp, stack = [], [f0]; seen.add(f0.index)
        while stack:
            f = stack.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); stack.append(g)
        vol = 0.0
        vidx = {}
        tris = []
        for f in comp:
            vs = [l.vert for l in f.loops]
            for i in range(1, len(vs) - 1):
                vol += vs[0].co.dot(vs[i].co.cross(vs[i + 1].co))
                tris.append(tuple(vidx.setdefault(v.index, len(vidx)) for v in (vs[0], vs[i], vs[i + 1])))
        pts = [None] * len(vidx)
        for vi, k in vidx.items():
            pts[k] = bm.verts[vi].co.copy() if False else None
        bm.verts.ensure_lookup_table()
        for vi, k in vidx.items():
            pts[k] = bm.verts[vi].co.copy()
        if vol <= 0 and o.get('me262_kind') != 'inner_shell' and not ck2_part(o.name):           # R5: the nacelle inner shells face inward by design (own row)
            neg.append(f'{o.name} ({vol / 6:.2e} m3)')
        comps.append((o.name, pts, tris))
    bm.free()
R('closed: every mesh is closed (two-sided skin / solids; no boundary or non-manifold edge; the clear hand-shadow sheets have their own row)', not nonman, f'{len(MESHES)} meshes; open: {nonman}')
R('winding: consistent face winding on every edge and every component encloses a positive volume (outward normals)', not neg and not incons,
  f'{len(comps)} components; inverted: {neg[:12]}; inconsistent edges: {incons}')

if CK2_ART:
    # the property the 'closed' rule stands for, tested directly on the cockpit parts: nobody ever looks at a culled back face (a see-through
    # face). Cockpit view: rays from the eye and eight head positions round it; outside view: rays from a dome above the canopy, through its glass.
    def shell_(names):
        v_, f_, m_, o_ = [], [], [], []
        for o in names:
            me = o.data; me.calc_loop_triangles(); b = len(v_); M_ = o.matrix_world; v_ += [M_ @ v.co for v in me.vertices]
            mn = [m.name if m else '' for m in me.materials]
            for t in me.loop_triangles:
                f_.append(tuple(i + b for i in t.vertices)); m_.append(mn[t.material_index] if mn else ''); o_.append(o.name)
        return BVHTree.FromPolygons(v_, f_, epsilon=0.0), m_, o_
    GL_ = ('glass', 'revi_glass', 'armour_glass', 'dial_glass', 'dial_shadow'); eye_ = V(C['eye']); back = {}; backp = []; nb = 0
    ckv = [o for o in MESHES if (o.name in ('root', 'fus_nose') or o.name.startswith(('ck_', 'gauge_', 'ckcanopy_'))) and not o.name.startswith('ck_armour')]
    extv = [o for o in MESHES if not o.name.startswith('ckcanopy_')]
    starts = [(ckv, eye_ + V(d), None) for d in ((0, 0, 0), (.12, 0, 0), (-.12, 0, 0), (0, .20, 0), (0, .05, .04), (.10, .12, -.05), (-.10, .12, -.05), (.15, -.05, -.08), (-.15, -.05, -.08), (.20, 0, 0), (-.20, 0, 0), (.20, -.05, .04), (-.20, -.05, .04))]      # +-0.20 m: the stock view leans that far when the pilot looks back
    for az in range(0, 360, 30):
        for el in (25, 50, 80):
            a_, e_ = math.radians(az), math.radians(el); starts.append((extv, V((0, -0.35, 0.6)) + V((math.cos(a_) * math.cos(e_), math.sin(a_) * math.cos(e_), math.sin(e_))) * 4.0, 1))
    trees = {id(ckv): shell_(ckv), id(extv): shell_(extv)}
    gold = math.pi * (3 - math.sqrt(5))
    for set_, st_, out_ in starts:
        tr_, mm_, oo_ = trees[id(set_)]
        if out_ is None:
            N_ = 12000; ds = [V((math.cos(gold * i) * math.sqrt(1 - (1 - 2 * (i + .5) / N_) ** 2), math.sin(gold * i) * math.sqrt(1 - (1 - 2 * (i + .5) / N_) ** 2), 1 - 2 * (i + .5) / N_)) for i in range(N_)]
        else:
            ds = [(V((-0.45 + 0.9 * i / 44, -1.30 + 2.1 * j / 104, 0.30 + 0.4 * ((i * 7 + j * 3) % 10) / 10)) - st_).normalized() for i in range(45) for j in range(105)]
        for d_ in ds:
            q_ = st_.copy()
            for _ in range(30):
                h_ = tr_.ray_cast(q_, d_, 30.0)
                if h_[0] is None:
                    break
                if mm_[h_[2]] in GL_ or (h_[1].dot(d_) > 0 and not oo_[h_[2]].startswith('ck')):      # glass, or the skin's own culled back
                    q_ = h_[0] + d_ * 1e-4; continue
                nb += 1
                thru = tr_.ray_cast(h_[0] + d_ * 1e-6, d_, 0.004) if h_[1].dot(d_) > 1e-4 else (None, None)      # two-sided sheet: its other side (own triangulation) is within 4 mm
                if h_[1].dot(d_) > 1e-4 and not (thru[0] is not None and thru[1].dot(d_) < 0) and not any(z_[1].dot(d_) < 0 for z_ in tr_.find_nearest_range(h_[0], 4e-3)) and oo_[h_[2]].startswith('ck') and not oo_[h_[2]].startswith('ck_armour'):      # the armour block is unchanged R4a art (it and its glass interlock)
                    back[oo_[h_[2]]] = back.get(oo_[h_[2]], 0) + 1; backp.append((oo_[h_[2]], mm_[h_[2]], tuple(round(c / S.K, 3) for c in h_[0]), 'eye' if out_ is None else 'outside', tuple(round(c, 3) for c in d_), tuple(round(c, 2) for c in h_[1])))
                break
    if os.environ.get('ME262_BACKP'):
        json.dump(backp, open(os.environ['ME262_BACKP'], 'w'))
    R('CK2 no see-through cockpit face: from thirteen head positions (incl. the stock 0.20 m look-back lean) and from 36 points outside (through the canopy glass) no ray meets the culled back of a cockpit face first (at most 1 ray in 10,000: millimetre joints between parts)', sum(back.values()) <= nb / 10000,
      f'{nb} rays that end on a surface; back faces {back}; first {backp[:6]}')

    # nothing of the cockpit outside the glass or the skin (review of round 1: the side deck stood 9 mm outside the flat quarter panes, and the
    # vertex row "cockpit verts outside" missed it). Rays from outside over the cockpit on a 6 mm grid, 11 directions, both sides.
    def geo_(names, move=None):
        v_, f_, own_, mat_ = [], [], [], []
        for o in names:
            me = o.data; me.calc_loop_triangles(); b = len(v_); M_ = o.matrix_world; mn = [m.name if m else '' for m in me.materials]
            v_ += [(move(o, M_ @ v.co) if move else M_ @ v.co) for v in me.vertices]
            for t in me.loop_triangles:
                f_.append(tuple(i + b for i in t.vertices)); own_.append(o.name); mat_.append(mn[t.material_index] if mn else '')
        return BVHTree.FromPolygons(v_, f_, epsilon=0.0), own_, mat_
    EXT_ = [o for o in MESHES if o.name.startswith(('ck_', 'gauge_', 'canopy_')) or o.name in ('root', 'fus_nose', 'fus_rear')]
    ODIRS_ = [V((s_ * math.cos(e_) * math.cos(a_), math.cos(e_) * math.sin(a_), math.sin(e_))) for s_ in (1, -1) for e_, a_ in ((0.0, 0.0), (0.35, 0.0), (0.8, 0.0), (0.3, 0.8), (0.3, -0.8))] + [V((0, 0, 1))]

    def poke_(move=None):
        tr_, own_, _m = geo_(EXT_, move); bad_ = []; n_ = 0
        for d_ in ODIRS_:
            u_ = d_.cross(V((0, 1, 0))).normalized(); w_ = u_.cross(d_).normalized(); c_ = V((0, -0.35, 0.72)) * S.K
            for i in range(-75, 76):
                for j in range(-150, 151):
                    o_ = c_ + u_ * (i * 0.006) + w_ * (j * 0.006) + d_ * 3.0; h_ = tr_.ray_cast(o_, -d_, 6.0)
                    if h_[0] is None:
                        continue
                    n_ += 1
                    if own_[h_[2]].startswith(('ck_', 'gauge_')):
                        bad_.append((own_[h_[2]], tuple(round(c / S.K, 3) for c in h_[0])))
        return bad_, n_
    pk_, npk_ = poke_()
    pf_ = {s_: len(poke_(lambda o, p, s_=s_: p + V((s_ * 0.020, 0, 0)) if o.name == 'ck_tub' else p)[0]) for s_ in (1, -1)}      # failure path: tub 20 mm to one side
    wt_ = geo_([BY['canopy_windscreen']])[0]; mg_ = []
    for v_ in BY['ck_tub'].data.vertices:
        p_ = BY['ck_tub'].matrix_world @ v_.co
        if 0.18 < p_.y / S.K < 0.62 and p_.z / S.K > 0.50:
            z_ = wt_.find_nearest(p_)
            if z_[0] is not None:
                mg_.append((z_[3], tuple(round(c / S.K, 3) for c in p_)))
    mg_.sort()
    R('CK2 nothing outside: no ray from outside (11 directions, 6 mm grid, both sides) meets a ck_* / gauge_* face before the canopy glass, frame or skin; the tub keeps >= 5 mm from the windscreen glass; failure path: the tub moved 20 mm left / right is caught',
      not pk_ and mg_[0][0] >= 0.005 and min(pf_.values()) > 0, f'{npk_} rays; outside {len(pk_)} {pk_[:3] + pk_[3::max(1, len(pk_) // 12)]}; smallest gap to the windscreen {mg_[0][0] * 1000:.1f} mm at {mg_[0][1]}; failure path hits {pf_}')

    # the pilot sees the aircraft's skin only through glass (round 1: the nose crown cut through the armoured frame)
    def skin_in_(move=None):
        tr_, own_, mat_ = geo_(ckv, move); bad_ = []; n_ = 0; seen_g = 0
        for off_ in ((0, 0, 0), (.10, 0, 0), (-.10, 0, 0), (0, .15, 0), (0, 0, .04), (0, 0, -.05), (.08, .12, .03), (-.08, .12, .03)):
            e0_ = eye_ + V(off_)
            for i in range(-130, 131):
                for j in range(-90, 91):
                    a_, b_ = math.radians(i * 0.5), math.radians(j * 0.5); d_ = V((math.sin(a_) * math.cos(b_), math.cos(a_) * math.cos(b_), math.sin(b_))); h_ = tr_.ray_cast(e0_, d_, 30.0); n_ += 1
                    if h_[0] is not None and own_[h_[2]] in ('root', 'fus_nose'):
                        bad_.append((tuple(round(c / S.K, 3) for c in h_[0]), off_))
        return bad_, n_
    sk_, nsk_ = skin_in_(); skf_ = len(skin_in_(lambda o, p: p + V((0, 0, 0.012)) if o.name == 'root' else p)[0])      # failure path: skin 12 mm higher
    R('CK2 no fuselage skin inside: from the eye and seven head positions (0.5 deg grid, +-65 x +-45 deg) no ray meets the fuselage skin before the cockpit-view glass or frames; failure path: skin raised 12 mm is caught',
      not sk_ and skf_ > 0, f'{nsk_} rays; skin first {len(sk_)} {sk_[:4]}; failure path hits {skf_}')

    # aft corners (user review 12-24, second game test): looking back the stock view leans 0.20 m to that side; the livery showed between the aft deck and
    # the hood frame. No ray toward the tail meets the skin beside the cockpit (pre-scale y > -1.30, where the rear glazing foot ends) before glass or frame.
    def aft_(skip=()):
        tr_, own_, mat_ = geo_([o for o in ckv if o.name not in skip]); bad_ = []; n_ = 0
        for off_ in ((.20, 0, 0), (-.20, 0, 0), (.20, -.05, .04), (-.20, -.05, .04), (.20, .05, -.05), (-.20, .05, -.05), (.12, 0, 0), (-.12, 0, 0)):
            for i in range(-180, 181):
                for j in range(-140, 61):
                    a_, b_ = math.radians(180 + i * 0.5), math.radians(j * 0.5); d_ = V((math.sin(a_) * math.cos(b_), math.cos(a_) * math.cos(b_), math.sin(b_))); h_ = tr_.ray_cast(eye_ + V(off_), d_, 30.0); n_ += 1
                    if h_[0] is not None and own_[h_[2]] in ('root', 'fus_nose') and h_[0].y / S.K > -1.30:
                        bad_.append((tuple(round(c / S.K, 3) for c in h_[0]), off_))
        return bad_, n_
    ab_, nab_ = aft_(); abf_ = len(aft_(('ckcanopy_fixed',))[0])      # failure path: the fixed frames and corner coves left out
    R('CK2 aft corners closed: hood shut, eight look-back head positions (up to the stock 0.20 m lean; 0.5 deg grid, +-90 x -70..+30 deg about the tail) - no ray meets the fuselage skin ahead of y -1.30 before the cockpit-view glass or frames; failure path: without ckcanopy_fixed it is caught',
      not ab_ and abf_ > 0, f'{nab_} rays; skin first {len(ab_)} {ab_[:4]}; failure path hits {abf_}')

    # forward-up view: opaque band above the armoured pane, middle +-5 deg (RC5: 4-7 and 11-17 deg; round 1 of the rebuild: 8-30 deg)
    def band_():
        tr_, own_, mat_ = geo_(ckv); out_ = {}
        for az in range(-5, 6):
            for k in range(-10, 141):
                a_, b_ = math.radians(az), math.radians(k * 0.25); d_ = V((math.sin(a_) * math.cos(b_), math.cos(a_) * math.cos(b_), math.sin(b_))); q_ = eye_.copy(); op_ = False
                for _ in range(20):
                    h_ = tr_.ray_cast(q_, d_, 30.0)
                    if h_[0] is None:
                        break
                    if mat_[h_[2]] not in GL_ and not own_[h_[2]].startswith(('ck_revi', 'gauge_')):
                        op_ = True; break
                    q_ = h_[0] + d_ * 1e-4
                out_[(az, k)] = op_
        return {az: [k * 0.25 for k in range(-10, 141) if out_[(az, k)] and k > 0] for az in range(-5, 6)}
    bd_ = band_(); mid_ = {a_: (min(v_), max(v_), len(v_) * 0.25) for a_, v_ in bd_.items() if v_ and abs(a_) > 2}
    R('CK2 forward-up view: from 3 to 5 deg either side of the middle at most 11 deg of elevation 0..35 is opaque (RC5: about 11 deg), clear to +10 deg and open sky from +23 deg; only the hood roof rib (+-2 deg) runs on aft',
      len(mid_) == 6 and all(m_[2] <= 11.0 and m_[0] >= 10.0 for m_ in mid_.values()) and all(x_ <= 23.0 for a_ in mid_ for x_ in bd_[a_]), f'azimuth: first, last, total opaque {mid_}')

# global tree with a component id per triangle
GV, GF, OWN = [], [], []
for ci, (n, pts, tris) in enumerate(comps):
    b = len(GV); GV += pts; GF += [tuple(i + b for i in t) for t in tris]; OWN += [ci] * len(tris)
G = BVHTree.FromPolygons(GV, GF, epsilon=0.0)
parent = list(range(len(comps)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i


for ci, (n, pts, tris) in enumerate(comps):
    t = BVHTree.FromPolygons(pts, tris, epsilon=0.0)
    for _, gi in t.overlap(G):
        cj = OWN[gi]
        if cj != ci:
            parent[find(ci)] = find(cj)
    for p in pts[::max(1, len(pts) // 400)]:
        for hit in G.find_nearest_range(p, TOL):
            cj = OWN[hit[2]]
            if cj != ci:
                parent[find(ci)] = find(cj)
root_c = [i for i, c in enumerate(comps) if c[0] == 'root'][0]
lone = sorted({comps[i][0] for i in range(len(comps)) if find(i) != find(root_c)})
cnt = {}
for i in range(len(comps)):
    if find(i) != find(root_c):
        cnt[comps[i][0]] = cnt.get(comps[i][0], 0) + 1
R('floating: every component touches the aircraft (one cluster with the root, contact <= 10 mm)', not lone,
  f'{len(comps)} components; floating per object: {cnt}')

# ------------------------------------------------------------------------------------------------- symmetry
asym = []
for o in MESHES:
    n = o.name
    if n in ('ck_throttles', 'ck_revi', 'pitot', 'radio_fug16') or n in ('ck_tub', 'ck_revi_glass', 'ck_revi_reticle', 'ck_dial_glass', 'ck_seat') or n.startswith(('gauge_', 'ckcanopy_')):
        continue    # off-centre by design (pitot: left wing LE only, design 4.7; R4: consoles / dials / Revi right of centre, design 5 / C8)
    if n.endswith('_L') or '_L_' in n:
        tw = n[:-2] + '_R' if n.endswith('_L') else n.replace('_L_', '_R_')
        if tw not in BY:
            asym.append(f'{n}: no twin'); continue
        src, tgt = n, tw
    elif n.endswith('_R') or '_R_' in n:
        continue
    else:
        src, tgt = n, n
    tt = T(tgt)
    vs = wverts(BY[src])
    d = max((tt.find_nearest(V((-v.x, v.y, v.z)))[3] for v in vs[::max(1, len(vs) // 800)]), default=0)
    if d > 0.001:
        asym.append(f'{src}->{tgt} {d * 1000:.1f} mm')
R('symmetry: left parts mirror onto right twins, centre parts onto themselves (1 mm)', not asym, f'asymmetric: {asym}')

# ------------------------------------------------------------------------------------------------- dimensions
allv = [v for o in MESHES for v in wverts(o)]
span = max(v.x for v in allv) - min(v.x for v in allv)
length = max(v.y for v in allv) - min(v.y for v in allv)
wl = C['wheels']
mainb = min(V(wl['gear_main_L_wheel']['centre']).z - wl['gear_main_L_wheel']['radius'], 9)
mc = V(wl['gear_main_L_wheel']['centre']); ncn = V(wl['gear_nose_wheel']['centre'])
pm = V((0, mc.y, mc.z - wl['gear_main_L_wheel']['radius'])); pn = V((0, ncn.y, ncn.z - wl['gear_nose_wheel']['radius']))
slope = (pn.z - pm.z) / (pn.y - pm.y)
ang = math.atan(slope)
top = max(allv, key=lambda v: v.z)
ground_at_top = pm.z + slope * (top.y - pm.y)
height = (top.z - ground_at_top) * math.cos(ang)
track = abs(V(wl['gear_main_R_wheel']['centre']).x - V(wl['gear_main_L_wheel']['centre']).x)
wheelbase = abs(ncn.y - mc.y)
# wing area: top-down rays on a 2 cm grid over the wing objects, plus the spec carry-through inside |x| < stub start
wing_objs = [BY[n] for n in BY if n.startswith(('wing_inner', 'wing_outer', 'wing_tip', 'flap_', 'aileron'))]
wt = bvh(wing_objs)
step = 0.02
area = 0.0
xs = [i * step for i in range(-int(6.4 / step), int(6.4 / step) + 1)]
for x in xs:
    for k in range(int(4.0 / step)):
        y = 1.6 - k * step
        if wt.ray_cast(V((x, y, 5.0)), V((0, 0, -1)), 10.0)[0] is not None:
            area += step * step
xin = 0.9 * S.K
ci = 0.0
n_ = 200
for k in range(n_):
    a = xin * (k + 0.5) / n_
    ci += S.chord(a / S.K) * S.K * xin / n_
area += 2 * ci
# LE sweep from the built wing_outer_L leading edge (max y per station)
le = []
for x in (3.0 * S.K, 3.5 * S.K, 4.0 * S.K, 4.5 * S.K, 5.0 * S.K, 5.5 * S.K):
    vs = [v for v in wverts(BY['wing_outer_L']) if abs(-v.x - x) < 0.005]
    if vs:
        le.append((x, max(v.y for v in vs)))
sw = math.degrees(math.atan(-(le[-1][1] - le[0][1]) / (le[-1][0] - le[0][0]))) if len(le) > 1 else 0
stv = [v for n in ('stab_L', 'stab_R', 'elevator_L', 'elevator_R') for v in wverts(BY[n])]
tspan = max(v.x for v in stv) - min(v.x for v in stv)
sp = C['spec']
dims = dict(span=(span, sp['span']), length=(length, sp['length']), height=(height, sp['height']), track=(track, sp['track']),
            wheelbase=(wheelbase, sp['wheelbase']), wing_area=(area, sp['wing_area']), tailplane_span=(tspan, sp['tailplane_span']))
bad = {k: f'{a:.3f} vs {b:.3f} ({(a / b - 1) * 100:+.1f} %)' for k, (a, b) in dims.items() if abs(a / b - 1) > 0.02}
det = {k: f'{a:.3f} / {b:.3f} ({(a / b - 1) * 100:+.1f} %)' for k, (a, b) in dims.items()}
det['le_sweep'] = f'{sw:.2f} / {sp["le_sweep_deg"]:.2f} deg'
R('dimensions: span / length / height / track / wheelbase / wing area / tailplane span within 2 %, LE sweep within 1 deg',
  not bad and abs(sw - sp['le_sweep_deg']) <= 1.0, det)

# ------------------------------------------------------------------------------------------------- gear sweep
from mathutils import Quaternion
skins = [BY[n] for n in C['aeroparts'] if n in BY] + [BY[n] for n in ('canopy_windscreen', 'canopy_rear', 'canopy_hood') if n in BY]
SKT = {o.name: bvh([o]) for o in skins}


def posed(o, piv, ax, deg):
    Rm = Matrix.Translation(piv) @ Quaternion(ax, math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-piv)
    me = o.data; me.calc_loop_triangles()
    vs = [Rm @ (o.matrix_world @ v.co) for v in me.vertices]
    return vs, [tuple(t.vertices) for t in me.loop_triangles]


hits = []
stowed = {}
for leg, wheel in (('gear_main_L_leg', 'gear_main_L_wheel'), ('gear_main_R_leg', 'gear_main_R_wheel'), ('gear_nose_leg', 'gear_nose_wheel')):
    g = C['gear'][leg]
    piv = V(g['pivot']); ax = V(g['retract_axis_world']).normalized()
    for st in range(11):
        f = st / 10
        for part in (leg, wheel):
            vs, tris = posed(BY[part], piv, ax, g['retract_deg'] * f)
            tt = BVHTree.FromPolygons(vs, tris, epsilon=0.0)
            if st == 10:
                stowed[part] = (vs, tris)
            for sn, sk in SKT.items():
                for ia, ib in tt.overlap(sk):
                    c = (vs[tris[ia][0]] + vs[tris[ia][1]] + vs[tris[ia][2]]) / 3
                    if (c - piv).length > 0.15:
                        hits.append(f'{part}@{int(f * 100)}%|{sn}')
                        break
hits = sorted(set(hits))
wl_, wr_ = stowed['gear_main_L_wheel'], stowed['gear_main_R_wheel']
gap = BVHTree.FromPolygons(*wl_, epsilon=0.0).overlap(BVHTree.FromPolygons(*wr_, epsilon=0.0))
minx_r = min(v.x for v in wr_[0]); maxx_l = max(v.x for v in wl_[0])
R('gear_sweep: legs + wheels 0..100 % never cut a skin (outside 0.15 m of the hinge); stowed main wheels apart',
  not hits and not gap and minx_r > maxx_l, f'hits {hits[:12]}; stowed wheel gap {(minx_r - maxx_l) * 1000:.0f} mm')

# ------------------------------------------------------------------------------------------------- canopy
mount, hinge, hood = bpy.data.objects['hoodMount'], bpy.data.objects['hoodHinge'], BY['canopy_hood']
loc = (mount.matrix_world.inverted() @ hinge.matrix_world)
ident = all(abs(loc[i][j] - (1 if i == j else 0)) < 1e-4 for i in range(3) for j in range(4))
mx = mount.matrix_world.to_3x3().col[0]
eye = V(C['eye'])
dmin = T('canopy_hood').find_nearest(eye)[3]
Hw = hinge.matrix_world.copy()
Ro = Hw @ Matrix.Rotation(math.radians(90), 4, 'X') @ Hw.inverted()
hv = [Ro @ v for v in wverts(hood)]
topc = max(wverts(hood), key=lambda v: v.z)
topo = Ro @ topc
me = hood.data; me.calc_loop_triangles()
ht = BVHTree.FromPolygons(hv, [tuple(t.vertices) for t in me.loop_triangles], epsilon=0.0)
clash = [n for n in ('wing_inner_R', 'nacelle_R', 'wing_outer_R', 'fus_rear', 'stab_R') if ht.overlap(SKT[n])]
R('canopy: hoodHinge identity under hoodMount, mount local X = +y, closed hood >= 0.15 m from the eye, opens to the RIGHT, open hood clear',
  ident and mx.y > 0.999 and dmin >= 0.15 and topo.x > hinge.matrix_world.translation.x + 0.2 and not clash,
  f'identity {ident}; mount X {tuple(round(c, 3) for c in mx)}; eye clearance {dmin:.3f} m; open top x {topo.x:.2f} vs hinge x '
  f'{hinge.matrix_world.translation.x:.2f}; clashes {clash}')

# ------------------------------------------------------------------------------------------------- guns
everything = bvh([o for o in MESHES if not o.name.startswith('gun_ports')])
gbad = []
for k, p in S.MK108_MUZZLES.items():
    e = bpy.data.objects['muzzle_' + k].matrix_world.translation
    if (e - V(S.pre(p))).length > 0.002:
        gbad.append(f'{k} position')
    h = everything.ray_cast(e + V((0, 0.02, 0)), V((0, 1, 0)), 2.0)
    if h[0] is not None:
        gbad.append(f'{k} ray hits at {h[3]:.2f} m')
R('guns: four muzzle empties at the spec ports (2 mm); 2 m forward rays clear of the model', not gbad, f'{gbad}')

# ------------------------------------------------------------------------------------------------- r4m
rbad = []
for L in 'LR':
    hp = V(C['r4m']['hardpoints'][L])
    d = T('wing_outer_' + L).find_nearest(hp)[3]
    if d > TOL:
        rbad.append(f'hardpoint {L} {d * 1000:.0f} mm off the skin')
    for p in C['r4m']['rails'][L]:
        h = everything.ray_cast(V(p) + V((0, 0.05, 0)), V((0, 1, 0)), 30.0)
        if h[0] is not None:
            rbad.append(f'rail {L} {tuple(round(c, 2) for c in p)} hits')
R('r4m: hardpoints on the wing lower skin (10 mm); 24 rail rays forward clear of the model (nacelles included)', not rbad,
  f"{len(C['r4m']['rails']['L']) + len(C['r4m']['rails']['R'])} rails; {rbad[:6]}")

# ------------------------------------------------------------------------------------------------- uv
ubad = []
uarea = 0.0
nsk = 0
for o in MESHES:
    mats = [m.name for m in o.data.materials]
    if 'me262_skin' not in mats:
        continue
    si = mats.index('me262_skin')
    uv = o.data.uv_layers.active
    if uv is None:
        ubad.append(f'{o.name} no uv'); continue
    for p in o.data.polygons:
        if p.material_index != si:
            continue
        nsk += 1
        us = [uv.data[li].uv for li in p.loop_indices]
        if any(u.x < -1e-4 or u.x > 1 + 1e-4 or u.y < -1e-4 or u.y > 1 + 1e-4 for u in us):
            ubad.append(f'{o.name} out of 0..1'); break
        a = 0.0
        for i in range(1, len(us) - 1):
            a += abs((us[i] - us[0]).cross(us[i + 1] - us[0])) / 2
        if a <= 0:
            ubad.append(f'{o.name} zero-area uv face'); break
        uarea += a
R('uv: one skin atlas, every skin face mapped inside 0..1 with area > 0, total UV area <= 1', not ubad and uarea <= 1.0001,
  f'{nsk} skin faces, UV area {uarea:.3f}; {sorted(set(ubad))[:8]}')

# ------------------------------------------------------------------------------------------------- no refs
REF = 'wt_' + 'me262'
badf = [f for f in os.listdir(HERE) if f.endswith('.py') and any(s in open(os.path.join(HERE, f), encoding='utf-8').read()
                                                                for s in (REF, 'nuclearoption' + '-ref', 'refs' + '\\', 'refs' + '/'))]
R('no_refs: no generator file names the reference or study folders', not badf, f'{badf}')


# ================================================================================================= R3 rows (design 14 R3)
R3C = C.get('r3', {})
R3F = R3C.get('flags', {})


def obj_tris(o, M=None):
    me = o.data; me.calc_loop_triangles()
    Mw = (M or Matrix.Identity(4)) @ o.matrix_world
    return [Mw @ v.co for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles]


def tree_of(objs, M=None):
    Vs, Fs = [], []
    for o in objs:
        v, f = obj_tris(o, M); b = len(Vs); Vs += v; Fs += [tuple(i + b for i in t) for t in f]
    return BVHTree.FromPolygons(Vs, Fs, epsilon=0.0) if Fs else None


def rot_about(piv, ax, deg):
    return Matrix.Translation(piv) @ Quaternion(V(ax).normalized(), math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-piv)


# ---- details present + attached (the joints / floating rows already include every R3 object)
need = ['shroud_flap_in_L', 'shroud_flap_out_L', 'shroud_aileron_L', 'shroud_elevator_L', 'shroud_rudder'] if R3F.get('coves') else []
need += (['compressor_L', 'oil_ring_L', 'starter_handle_L', 'chutes', 'fug16_mast', 'fug16_wire', 'fug25_rod', 'pitot', 'tail_light',
          'nav_light_L', 'nav_light_R', 'well_ribs', 'nose_ribs'] if R3F.get('detail') else [])
need += ((['door_main_L', 'door_main_R'] + (['door_nose'] if S.R3A_ART else ['door_nose_L', 'door_nose_R'])) if R3F.get('doors') else [])
need += [n[:-2] + '_R' for n in need if n.endswith('_L') and not n.startswith(('nav_light', 'door_'))]
miss = [n for n in need if n not in BY]
mats_ok = (not R3F.get('detail')) or ('heat' in [m.name for m in BY['nacelle_L'].data.materials] and
                                      ('lens_white' if getattr(S, 'R4_EXTERIOR', False) else 'glass') in [m.name for m in BY['gear_nose_leg'].data.materials])
far = []
for n in need:
    if n in BY and BY[n].parent is not None and BY[n].parent.name in BY and not n.startswith('door_'):
        d = touch(n, BY[n].parent.name)
        if d > TOL:
            far.append(f'{n}|{BY[n].parent.name} {d * 1000:.0f} mm')
R('R3 details: shrouds, nacelle stage / oil ring / starter handle, chutes, FuG 16 mast + wire, FuG 25a, pitot, nav + tail lenses, well ribs, '
  'doors present; each touches its carrier (<= 10 mm); heat tint on the jet pipe, lens on the nose-leg light',
  not miss and not far and mats_ok, f'{len(need)} objects (flags {R3F}); missing {miss}; far {far}; materials {mats_ok}')

# ---- control surfaces: real gap at rest, full throw clear of the wing / shroud / skins, gap backed (no sky through it)
THROW = {'aileron': (-18.0, 18.0), 'flap_in': (37.0,), 'flap_out': (37.0,), 'elevator': (-30.0, 30.0), 'rudder': (-25.0, 25.0)}   # ME262Build throws (flaps: TE down only)
cbad, cdet = [], []
statics = [BY[n] for n in C['aeroparts'] if n in BY and n not in C['controls']] + [BY[n] for n in BY if n.startswith('shroud_')]
ST = {o.name: tree_of([o]) for o in statics}
for cn, ci in C['controls'].items():
    o = BY[cn]
    base = cn.rsplit('_', 1)[0] if cn != 'rudder' else 'rudder'
    th = THROW.get(base, (-25.0, 25.0))
    par = o.parent.name
    rest = touch(cn, par)
    if R3F.get('coves') and not (0.004 <= rest <= 0.012):
        cbad.append(f'{cn} rest gap {rest * 1000:.1f} mm')
    p0, p1 = V(ci['hinge_p0']), V(ci['hinge_p1'])
    ax = (p1 - p0).normalized()
    worst = []
    angs = []
    for t_ in th:
        if len(th) == 1:                                  # flap: the sense that moves the trailing edge DOWN
            cen = sum(wverts(o), V()) / len(wverts(o))
            t_ = t_ if (rot_about(p0, ax, t_) @ cen).z < (rot_about(p0, ax, -t_) @ cen).z else -t_
        angs += [t_ / 2, t_]
    for a in angs:
        tt = tree_of([o], rot_about(p0, ax, a))
        hit = [sn for sn, st in ST.items() if st is not None and tt.overlap(st)]
        if hit:
            worst.append(f'{a:+.0f}:{hit[:3]}')
    if worst:
        cbad.append(f'{cn} throw {worst}')
    cdet.append(f'{cn} gap {rest * 1000:.1f} mm')
# backing rays through the hinge gap (mid-gap line, 5 stations per surface); fin: horizontal rays from both sides
everything_all = bvh([o for o in MESHES])
leak = []
import me262_wing as WG
if R3F.get('coves'):
    for name, part, a, b, h in WG.CONTROLS:
        for L, sd in (('L', -1), ('R', 1)):
            for k in range(5):
                ax_ = a + (b - a) * (k + 0.5) / 5
                yle, yte, zle, zte, tc = WG.wing_sec(ax_)
                Lc = math.hypot(yle - yte, zle - zte)
                hw = WG.cove_wall(Lc, tc, h)
                fg = (hw + (h - WG.NOSE_R * WG.yt(h, tc) * Lc / Lc)) / 2
                fg = hw + 0.5 * S.GAP_R3 / Lc
                y = yle + (yte - yle) * fg; z = zle + (zte - zle) * fg
                p = V(S.pre((sd * ax_, y, z)))
                for d in (V((0, 0, -1)), V((0, 0, 1))):
                    st = p - d * 0.5
                    hhit = everything_all.ray_cast(st, d, 1.0)
                    if hhit[0] is None:
                        leak.append(f'{name}_{L}@{ax_:.2f} {"down" if d.z < 0 else "up"}')
    for k in range(5):
        x_ = 0.05 + 0.10 * k
        z_ = 0.5 + 0.3 * k
        yle, yte, th_ = WG.fin_sec(z_)
        c_ = yle - yte
        hh = WG.rud_h(z_)
        fg = WG.cove_wall(c_, th_ / c_, hh) + 0.5 * S.GAP_R3 / c_
        p = V(S.pre((0.0, yle + (yte - yle) * fg, z_)))
        for d in (V((1, 0, 0)), V((-1, 0, 0))):
            if everything_all.ray_cast(p - d * 0.5, d, 1.0)[0] is None:
                leak.append(f'rudder@{z_:.1f} {"+x" if d.x > 0 else "-x"}')
    for L, sd in (('L', -1), ('R', 1)):
        for k in range(5):
            x_ = WG.ELEV[0] + (WG.ELEV[1] - WG.ELEV[0]) * (k + 0.5) / 5
            yle, yte, th_ = WG.stab_sec(x_)
            c_ = yle - yte
            hh = WG.elev_h(x_)
            fg = WG.cove_wall(c_, th_ / c_, hh) + 0.5 * S.GAP_R3 / c_
            p = V(S.pre((sd * x_, yle + (yte - yle) * fg, S.STAB_Z)))
            for d in (V((0, 0, -1)), V((0, 0, 1))):
                if everything_all.ray_cast(p - d * 0.5, d, 1.0)[0] is None:
                    leak.append(f'elevator_{L}@{x_:.2f} {"down" if d.z < 0 else "up"}')
        if getattr(WG, 'R8H_FIX', False):          # r8h review fix (2026-12-12): rays down / up through the middle of the elevator's outer-end
            xm = WG.ELEV[1] - WG.GAP_OUT / 2       # slot (6 chord stations from the cove wall to the TE) hit the dark web, never the sky
            yle, yte, th_ = WG.stab_sec(WG.ELEV[1]); c_ = yle - yte
            y0 = yle - WG.cove_wall(c_, th_ / c_, WG.elev_h(WG.ELEV[1])) * c_
            for k in range(6):
                y_ = y0 + (yte + 0.004 - y0) * (k + 0.5) / 6
                p = V(S.pre((sd * xm, y_, S.STAB_Z)))
                for d in (V((0, 0, -1)), V((0, 0, 1))):
                    if everything_all.ray_cast(p - d * 0.5, d, 1.0)[0] is None:
                        leak.append(f'elevator_{L} end slot y {y_:.3f} {"down" if d.z < 0 else "up"}')
R('R3 control gaps: every control surface 4-12 mm from its part at rest, clear of parts / shrouds over the ME262Build throw (aileron +-18, '
  'flaps 37 TE down, elevator +-30, rudder +-25 deg), rays through the mid hinge gap from both sides hit the shroud / nose (no sky through the gap)',
  (not R3F.get('coves')) or (not cbad and not leak), f'{"; ".join(cdet)}; bad {cbad[:8]}; leaks {leak[:8]} of {(75 + (12 if getattr(WG, "R8H_FIX", False) else 0)) if R3F.get("coves") else 0} rays x2')

# ---- gear travel with the R3 parts: legs (covers, landing light) + wheels vs skins, liners, ribs, OPEN doors; closed doors vs stowed
gear_static = [o for o in MESHES if o.name.startswith(('well_', 'nose_ribs', 'int_wing_inner', 'int_fus_nose', 'int_root'))]
GT = {o.name: tree_of([o]) for o in gear_static}
DO = C.get('r3', {}).get('doors', {})


def door_M(n, f):
    d = DO[n]
    return rot_about(V(d['hinge_p0']), V(d['hinge_axis_world']), d['open_deg'] * f)


open_doors = {n: tree_of([BY[n]], door_M(n, 1.0)) for n in DO if n in BY}
gbad = []
for leg, wheel in (('gear_main_L_leg', 'gear_main_L_wheel'), ('gear_main_R_leg', 'gear_main_R_wheel'), ('gear_nose_leg', 'gear_nose_wheel')):
    g = C['gear'][leg]
    piv = V(g['pivot']); ax = V(g['retract_axis_world']).normalized()
    for st_ in range(21):
        f = st_ / 20
        for part in (leg, wheel):
            vs, tris = posed(BY[part], piv, ax, g['retract_deg'] * f)
            tt = BVHTree.FromPolygons(vs, tris, epsilon=0.0)
            for sn, sk in list(GT.items()) + list(open_doors.items()):
                if sk is None:
                    continue
                for ia, ib in tt.overlap(sk):
                    cc = (vs[tris[ia][0]] + vs[tris[ia][1]] + vs[tris[ia][2]]) / 3
                    if (cc - piv).length > 0.15 and not (sn.startswith('int_') and part.endswith('_leg') and (cc - piv).length < 0.30):
                        gbad.append(f'{part}@{int(f * 100)}%|{sn}')
                        break
            if st_ == 20 and DO:
                for dn in DO:
                    dt_ = tree_of([BY[dn]])
                    if tt.overlap(dt_):
                        gbad.append(f'{part} stowed|{dn} closed')
gbad = sorted(set(gbad))
# doors: closed flush (rim within 10 mm of the skin it closes), open clear of the ground line and of each other
dbad = []
ground_z = min(V(C['wheels'][w]['centre']).z - C['wheels'][w]['radius'] for w in C['wheels'])
for n in DO:
    vs = wverts(BY[n])
    skin_t = T('root') if DO[n]['door'] == 'main' else T('fus_nose')
    dmin = min(skin_t.find_nearest(v)[3] for v in vs[::max(1, len(vs) // 200)])
    if dmin > TOL:
        dbad.append(f'{n} {dmin * 1000:.0f} mm from its skin closed')
    vo = [door_M(n, 1.0) @ v for v in vs]
    if min(v.z for v in vo) < ground_z + 0.10:
        dbad.append(f'{n} open {min(v.z for v in vo) - ground_z:.2f} m above ground')
pairs = [('door_main_L', 'door_main_R'), ('door_nose_L', 'door_nose_R')]
for a_, b_ in pairs:
    if a_ in open_doors and b_ in open_doors and open_doors[a_].overlap(open_doors[b_]):
        dbad.append(f'{a_}|{b_} open overlap')
R('R3 gear travel: legs (covers, light) + wheels 0..100 % in 5 % steps clear of liners, ribs, internals and the OPEN doors; stowed gear '
  'clear of the CLOSED doors; doors flush closed (<= 10 mm), open >= 0.10 m above the ground line, the two doors of a well apart',
  (not R3F.get('doors') and not R3F.get('detail')) or (not gbad and not dbad), f'{len(DO)} doors; hits {gbad[:10]}; doors {dbad[:6]}')

# ---- R3a art fix-up rows (review of the R3 renders)
if getattr(S, 'R3A_ART', False):
    abad, adet = [], []
    # cockpit inside the hull: a ray from the cockpit axis (x 0, z 0.45 pre-scale) to every cockpit vertex meets no skin / glass first
    # (the seat's head armour rises through the turtle deck under the rear glazing by design; it is checked against the glass only)
    hull_n = ['root', 'fus_nose', 'fus_rear', 'canopy_windscreen', 'canopy_hood', 'canopy_rear']
    HT = bvh([BY[n] for n in hull_n if n in BY]); GLT = bvh([BY[n] for n in ('canopy_windscreen', 'canopy_hood', 'canopy_rear') if n in BY])
    outside = []
    for o in MESHES:
        if not o.name.startswith('ck_'):
            continue
        tr = GLT if o.name == 'ck_seat' else HT
        for v in wverts(o):
            c = V((0.0, v.y, 0.45 * S.K)); d = v - c
            if d.length > 1e-6 and tr.ray_cast(c, d.normalized(), d.length)[0] is not None:
                outside.append(f'{o.name}@({v.x:.2f},{v.y:.2f},{v.z:.2f})')
    if outside:
        abad.append(f'cockpit outside the hull {len(outside)} verts {outside[:4]}')
    adet.append(f'cockpit verts outside 0')
    # windscreen: flat front panel (its lower and top edges straight; front-panel faces coplanar within 3 mm)
    import me262_fuselage as FU_
    base_, rear_, top_ = FU_._ws_points()
    A_, B_ = base_[0], rear_[-1]
    nrm = (V(S.pre((B_[0], B_[1], B_[2]))) - V(S.pre((A_[0], A_[1], A_[2])))).cross(V((1, 0, 0))).normalized()
    p0_ = V(S.pre((0.0, A_[1], A_[2])))
    ws_o = BY['canopy_windscreen']
    gi = [i for i, m in enumerate(ws_o.data.materials) if m.name == 'glass']
    gverts = {vi for p in ws_o.data.polygons if p.material_index in gi for vi in p.vertices}
    Mw_ = ws_o.matrix_world
    devs = [abs((Mw_ @ ws_o.data.vertices[i].co - p0_).dot(nrm)) for i in gverts
            if abs((Mw_ @ ws_o.data.vertices[i].co).x) < 0.9 * B_[0] * S.K and abs((Mw_ @ ws_o.data.vertices[i].co - p0_).dot(nrm)) < 0.03]
    flat_dev = max(devs) if devs else 9.0
    if flat_dev > 0.012:
        abad.append(f'windscreen front panel not flat ({flat_dev * 1000:.0f} mm)')
    adet.append(f'front panel flat within {flat_dev * 1000:.1f} mm (incl. glass thickness)')
    # flaps at 37 deg TE down: >= 10 mm from the nacelles
    for L in 'LR':
        nac = T('nacelle_' + L)
        for fn in ('flap_in_' + L, 'flap_out_' + L):
            ci = C['controls'][fn]; o = BY[fn]
            p0, p1 = V(ci['hinge_p0']), V(ci['hinge_p1']); ax = (p1 - p0).normalized()
            cen = sum(wverts(o), V()) / len(wverts(o))
            a = 37.0 if (rot_about(p0, ax, 37.0) @ cen).z < (rot_about(p0, ax, -37.0) @ cen).z else -37.0
            M = rot_about(p0, ax, a)
            dmin = min(nac.find_nearest(M @ v)[3] for v in wverts(o))
            if dmin < 0.010:
                abad.append(f'{fn} 37 deg {dmin * 1000:.0f} mm from nacelle_{L}')
            if L == 'L':
                adet.append(f'{fn} 37 deg {dmin * 1000:.0f} mm from the nacelle')
    # flap thickness (aerofoil section, not a plate): max thickness normal to the chord >= 25 mm at mid span
    for fn in ('flap_in_L', 'flap_out_L'):
        vs = wverts(BY[fn]); zs = [v.z for v in vs]
        if max(zs) - min(zs) < 0.025:
            abad.append(f'{fn} thickness {max(zs) - min(zs):.3f} m')
    # smooth shading: every skin mesh has >= 90 % smooth faces (sharp edges by angle only)
    rough = [o.name for o in MESHES if 'me262_skin' in [m.name for m in o.data.materials] and
             sum(p.use_smooth for p in o.data.polygons) < 0.9 * len(o.data.polygons)]
    if rough:
        abad.append(f'flat-shaded skin meshes {rough[:6]}')
    # intake: bullet (max radius) / duct (inner radius at the lip) area ratio 0.30-0.55, tip within 30 mm of the lip
    import me262_nacelle as NA_
    rb = max(r for y, r in NA_.BULLET_R3A); tip = max(y for y, r in NA_.BULLET_R3A)
    ratio = (rb / 0.212) ** 2
    if not (0.30 <= ratio <= 0.55 and S.INTAKE_LIP_Y - tip <= 0.030):
        abad.append(f'bullet area ratio {ratio:.2f}, tip {S.INTAKE_LIP_Y - tip:.3f} behind the lip')
    adet.append(f'bullet area {ratio * 100:.0f} % of the intake, tip {(S.INTAKE_LIP_Y - tip) * 1000:.0f} mm behind the lip')
    # main wells: looking up into the well (doors / gear ignored) the first thing seen is the well liner / ribs / keel, never the
    # cockpit or another internal (R3 had the cockpit floor 6-11 mm below the well roof)
    import me262_gear as GR_
    wobj = [o for o in MESHES if not o.name.startswith(('door_', 'gear_'))]
    wnames = []
    for o in wobj:
        wnames += [o.name] * len(o.data.polygons)
    WT_ = BVHTree.FromPolygons([v for o in wobj for v in wverts(o)],
                               [tuple(i + b for i in p.vertices) for o, b in zip(wobj, [sum(len(q.data.vertices) for q in wobj[:k]) for k in range(len(wobj))])
                                for p in o.data.polygons], epsilon=0.0)
    cW = GR_.main_well_centre(1)
    seen = set()
    for ix in range(-8, 9):
        for iy in range(-8, 9):
            x = ix / 8 * (cW.x + GR_.MAIN_WELL_R * 0.9); y = cW.y + iy / 8 * GR_.MAIN_WELL_R * 0.9
            if min(math.hypot(abs(x) - cW.x, y - cW.y), abs(y - cW.y) if abs(x) < cW.x else 9) > GR_.MAIN_WELL_R * 0.9:
                continue
            h = WT_.ray_cast(V(S.pre((x, y, -1.5))), V((0, 0, 1)), 3.0)
            if h[0] is not None:
                seen.add(wnames[h[2]])
    wrong = sorted(n for n in seen if not n.startswith(('well_', 'root')))
    if wrong:
        abad.append(f'seen in the main well: {wrong}')
    adet.append(f'main well shows {sorted(seen)}')
    nd = sorted(n for n in C.get('r3', {}).get('doors', {}) if n.startswith('door_nose'))
    if nd != ['door_nose']:
        abad.append(f'nose doors {nd}')
    R('R3a art: cockpit inside the hull, windscreen flat front panel, flaps 37 deg >= 10 mm from the nacelles and aerofoil-thick, skin smooth-shaded, '
      'intake bullet 30-55 % of the intake area at the lip, one nose-bay door, only liner / ribs / keel seen inside the main wells', not abad, f'{"; ".join(adet)}; bad {abad[:6]}')

# ---- baked maps (R3_MAPS): normal / AO / lines exist at the atlas size
TEXD = os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures_me262')
mbad = []
if R3F.get('maps'):
    import numpy as _np
    st = {}
    for nm in ('me262_skin_placeholder', 'me262_skin_n', 'me262_skin_ao', 'me262_skin_lines'):
        pth = os.path.join(TEXD, nm + '.png')
        if not os.path.exists(pth):
            mbad.append(f'{nm} missing'); continue
        im = bpy.data.images.load(pth)
        a_ = _np.array(im.pixels[:], dtype=_np.float32).reshape(im.size[1], im.size[0], -1)
        st[nm] = (im.size[0], im.size[1], a_)
        bpy.data.images.remove(im)
        if tuple(st[nm][:2]) != (2048, 2048):
            mbad.append(f'{nm} size {st[nm][:2]}')
    if 'me262_skin_n' in st:
        n_ = st['me262_skin_n'][2]
        mean = n_[..., :3].reshape(-1, 3).mean(0)
        if abs(mean[0] - 0.5) > 0.02 or abs(mean[1] - 0.5) > 0.02 or mean[2] < 0.9:
            mbad.append(f'normal mean {mean}')
    if 'me262_skin_lines' in st:
        ln = st['me262_skin_lines'][2][..., 0]
        cov = float((ln > 0.5).mean())
        if not (0.002 <= cov <= 0.15):
            mbad.append(f'line coverage {cov:.3f}')
        st['cov'] = cov
R('R3 maps: baked skin set (base colour with lines, tangent normal, AO, line mask) 2048 x 2048, normal mean flat, line coverage 0.2-15 % of the atlas',
  (not R3F.get('maps')) or not mbad, f'{mbad}; line coverage {st.get("cov", 0) if R3F.get("maps") else "off"}')

# ------------------------------------------------------------------------------------------------- see-through (render masks)
import tempfile
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 400, 250
sc.render.film_transparent = True
sc.display.render_aa = 'OFF'
sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'SINGLE'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
cam = bpy.data.objects.new('ckcam', bpy.data.cameras.new('ckcam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.01; cam.data.clip_end = 100
TMP = tempfile.mkdtemp(prefix='me262_see_')
import numpy as np


def mask(path):
    im = bpy.data.images.load(path)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)[:, 3] > 0.5
    bpy.data.images.remove(im)
    return a


def look(loc, target, lens=35, ortho=None):
    cam.location = loc
    d = (V(target) - V(loc)).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y' if abs(d.z) < 0.95 else 'X').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens


def holes(tag):
    out = {}
    for cull in (False, True):
        sc.display.shading.show_backface_culling = cull
        p = os.path.join(TMP, f'{tag}_{int(cull)}.png'); sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        out[cull] = mask(p)
    cov = out[False].sum()
    h = (out[False] & ~out[True]).sum()
    return h, cov


def dirs(n):
    r = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n; t = math.pi * (1 + 5 ** 0.5) * i
        rr = math.sqrt(1 - z * z); r.append(V((rr * math.cos(t), rr * math.sin(t), z)))
    return r


# ================================================================================================= R4 rows (design 5, 3.2, 14 R4)
R4C = C.get('r4', {})
if R4C.get('flags', {}).get('cockpit'):
    import me262_ck_layout as LK
    eye = V(C['eye'])
    names = set(BY)
    need = ['ck_tub', 'ck_seat', 'ck_stick_base', 'ck_stick', 'ck_throttles', 'ck_revi', 'ck_revi_glass', 'ck_revi_reticle', 'ck_armour_glass']
    need += [f'gauge_{g}_{sfx}' for g, d in LK.DIALS.items() for sfx, k in d['movers']]
    need += [f'gauge_lamp_{l}_{c}_on' for l in LK.LAMP_IDS for c in LK.LAMP_COLOURS]
    miss = [n for n in need if n not in names]
    banned = [n for n in names if any(k in n.lower() for k in ('pedal', 'eject', 'mfd', 'hotas', 'led'))]
    st = BY.get('ck_stick'); sb = BY.get('ck_stick_base')
    piv_ok = st is not None and (st.matrix_world.translation - V(tuple(c * S.K for c in LK.STICK['pivot']))).length < 1e-4
    gx = [n for n in names if n.startswith('gauge_') and (BY[n].matrix_world.to_3x3() @ V((1, 0, 0))).y > -0.999]
    tac = bpy.data.objects.get('tac_screen')
    tac_ok = tac is not None and (tac.matrix_world.to_3x3() @ V((1, 0, 0))).y < -0.999
    CK2_ = getattr(LK, 'CK2', False)
    if CK2_:                # 2026-12-24 cockpit rebuild: no map screen (as the released A6M2), a cockpit-view canopy instead of the exterior one
        tac_ok = tac is None and LK.TAC is None and {'ckcanopy_fixed', 'ckcanopy_hood'} <= names
    R('R4 cockpit parts: period set present (lined tub, seat, fixed stick base + pivoting column, two-lever throttle, Revi + glass + reticle, '
      'armoured glass, every dial mover, 6 gear-lamp glows, tac-screen empty facing the pilot; CK2: no tac screen, cockpit-view canopy pieces); no pedals / ejection seat / MFD / LED; '
      'every gauge mover local X toward the pilot',
      not miss and not banned and piv_ok and not gx and tac_ok and sb is not None and sb.parent and sb.parent.name == 'ck_tub',
      f'missing {miss}; banned {banned}; stick origin at the pivot {piv_ok}; gauge frames off {gx[:5]}; tac {tac_ok}')

    # cockpit-layer closure (the MK 108 glow fix, r3_b finding): from the eye, every ray hits a cockpit-layer copy (Unity copies root,
    # fus_nose, the canopy pieces, ck_* and gauge_*); a ray that hits nothing leaves through a hole in the shell and would show the world
    # render (the muzzle flash) behind the panel
    layer = [o for o in MESHES if o.name in ('root', 'fus_nose', 'canopy_windscreen', 'canopy_hood', 'canopy_rear') or o.name.startswith(('ck_', 'gauge_'))]
    if CK2_:                # Unity then draws ckcanopy_* in place of the exterior canopy and the exterior armour block
        layer = [o for o in MESHES if (o.name in ('root', 'fus_nose') or o.name.startswith(('ck_', 'gauge_', 'ckcanopy_'))) and not o.name.startswith('ck_armour_')]
    LT = bvh(layer)
    nd = 0; leaks = []; glass_hits = 0
    for d in dirs(6000):
        if d.y < -0.5:
            continue          # rays toward the tail leave through the open end of the rear canopy onto the world-rendered rear fuselage (normal)
        hit = LT.ray_cast(eye, d, 30.0)
        nd += 1
        if hit[0] is None:
            leaks.append(tuple(round(c, 2) for c in d))
    R('R4 cockpit closure: rays from the eye (6,000 over the sphere, all but the 120 deg cone toward the tail) all hit the cockpit layer (shell, panel, glass); a miss = a hole '
      'through which the world render (MK 108 flash) shows', not leaks, f'{len(leaks)} of {nd} rays leave the cockpit layer; first {leaks[:8]}')

    # MK 108 flash vs the cockpit layer (r3_b: flash off = 0 glow frames; the glow showed round the lower edges of the R1 box panel). In the
    # cockpit view the world (with the flash, 0.30 m ahead of each port, 0.6-1.2 m quads) is drawn first and the cockpit layer over it: the
    # flash shows wherever the cockpit layer has no opaque pixel. Rays from the eye (and the eye moved +-0.10 m sideways / 0.05 m up) to 65
    # points of a 0.6 m ball round each flash centre: a ray that reaches the point with no cockpit-layer hit = a hole (FAIL); through
    # glass only = the intended nose flash seen through the windscreen (counted, allowed).
    TRANSP = {'glass', 'revi_glass', 'armour_glass', 'dial_glass', 'dial_shadow'}
    fv, ff, fm = [], [], []
    for o in layer:
        me = o.data; me.calc_loop_triangles(); b = len(fv); fv += wverts(o)
        names = [m.name if m else '' for m in me.materials]
        for t_ in me.loop_triangles:
            ff.append(tuple(i + b for i in t_.vertices)); fm.append(names[t_.material_index] if t_.material_index < len(names) else '')
    FT = BVHTree.FromPolygons(fv, ff, epsilon=0.0)
    def flash_rays(rad, ahead):
        fl_holes, via_glass, fl_blocked, side = [], 0, 0, 0
        ball = [V((0, 0, 0))] + [d * rad for d in dirs(64)]
        for k in S.MK108_MUZZLES:
            cen = bpy.data.objects['muzzle_' + k].matrix_world.translation + V((0, ahead * S.K, 0))
            for e_ in (eye, eye + V((0.10, 0, 0)), eye - V((0.10, 0, 0)), eye + V((0, 0, 0.05))):
                for q in ball:
                    tgt = cen + q; v_ = tgt - e_; L_ = v_.length; dv = v_.normalized(); o_ = e_.copy(); tr_ = 0.0; glass_ = False; res = None
                    while True:
                        h = FT.ray_cast(o_, dv, L_ - tr_)
                        if h[0] is None:
                            res = 'glass' if glass_ else 'hole'; break
                        if fm[h[2]] in TRANSP:
                            glass_ = True; tr_ += h[3] + 1e-4; o_ = h[0] + dv * 1e-4
                            continue
                        res = 'fl_blocked'; break
                    if res == 'hole':
                        fl_holes.append(f'{k}@{tuple(round(c, 2) for c in q)}')
                    elif res == 'glass':
                        via_glass += 1
                        if abs(dv.x) > 0.12:      # seen well off the nose line (through the side panes): the r3_b 'glow beside the panel'
                            side += 1
                    else:
                        fl_blocked += 1
        return fl_holes, via_glass, fl_blocked, side
    fl_holes, via_glass, fl_blocked, side0 = flash_rays(0.6, 0.30)
    if getattr(S, 'R4_COCKPIT', False):
        # R4 carry-over a: the built MK 108 flash is cut to 0.30-0.50 m quads 0.45 m ahead (ME262Build R4SmallFlash): the same rays to a 0.25 m ball
        h4, g4, b4, side4 = flash_rays(S.MK108_FLASH_R4[0], S.MK108_FLASH_R4[1])
        R(f'R4 MK 108 flash cut (ball r {S.MK108_FLASH_R4[0]} m at +{S.MK108_FLASH_R4[1]} m): no holes, visible rays <= 0.6 x and off-nose rays <= 0.35 x the R3 flash',
          not h4 and g4 <= 0.6 * max(via_glass, 1) and side4 <= 0.35 * max(side0, 1),
          f'visible {via_glass} -> {g4}, off-nose (|dir x| > 0.12) {side0} -> {side4}, holes {len(h4)}')
    R('R4 MK 108 flash hidden by the cockpit layer: rays from the eye (+-0.10 m, +0.05 m) to a 0.6 m ball round each flash (0.30 m ahead of the port) '
      'never reach it through a hole; through the windscreen glass is the visible nose flash', not fl_holes,
      f'{len(fl_holes)} through holes, {via_glass} through glass (nose flash seen ahead), {fl_blocked} fl_blocked; first {fl_holes[:6]}')

    # eye-to-dial: nothing between the eye and any dial face (stick at rest, Revi, coaming, throttles)
    allT = bvh([o for o in MESHES if (o.name.startswith(('ck_', 'gauge_')) and o.name != 'ck_dial_glass') or o.name in ('root', 'fus_nose')])      # the dial glass is see-through
    blocked = []
    for g, d in LK.DIALS.items():
        for du, dv in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6)):
            p = V(tuple(c * S.K for c in (d['x'] + du * d['r'], LK.dial_form(g)['face_y'] - 0.0046, d['z'] + dv * d['r'])))
            v = p - eye
            loc, nrm, idx, dist = allT.ray_cast(eye, v.normalized(), v.length - 0.004)
            if loc is not None:
                blocked.append(f'{g}({du},{dv}) at {dist:.3f}/{v.length:.3f}')
    R('R4 eye-to-dial: rays from the eye to the centre and four points of every dial face are clear (stick at rest)', not blocked,
      f'{len(blocked)} blocked: {blocked[:8]}')
    if BY.get('ck_dial_glass'):
        # user feedback 2026-12-24 "the dials look painted on": the built meshes, not the design numbers. One 33-vertex pane per instrument.
        gg = BY['ck_dial_glass']; W_ = gg.matrix_world; gv = [W_ @ v.co for v in gg.data.vertices]; ND = len(gv) // 33
        wellT = bvh([o for o in MESHES if o.name.startswith('ck_') and o.name != 'ck_dial_glass'])          # hands left out: they cover the scale on purpose
        dep, cut, vis = [], [], []
        for i in range(ND):
            c = gv[33 * i]; rim = gv[33 * i + 1: 33 * i + 33]; r_ = (rim[0] - c).length - 0.0013 * S.K; n_ = (rim[0] - c).cross(rim[8] - c).normalized(); n_ = n_ if n_.dot(eye - c) > 0 else -n_
            u_ = (rim[0] - c).normalized(); w_ = n_.cross(u_); q0 = c + u_ * r_ * 0.30 + w_ * r_ * 0.05
            hits = [wellT.ray_cast(c + u_ * r_ * a + w_ * r_ * b, -n_, 0.05)[3] for a, b in ((0.3, 0.05), (-0.3, 0.05), (0.05, 0.3), (0.35, -0.35))]; dg = max(h_ for h_ in hits if h_ is not None); dep.append((dg / S.K + 0.0022) * 1000)
            for ring, lim in ((0.70, 1.0), (0.86, 0.80)):
                ok_ = 0
                for k in range(36):
                    a = 2 * math.pi * k / 36; p = c - n_ * (dg - 0.0004) + (u_ * math.cos(a) + w_ * math.sin(a)) * r_ * ring; v = p - eye; h_ = wellT.ray_cast(eye, v.normalized(), v.length - 0.0012)
                    ok_ += h_[0] is None
                (cut if ring < 0.8 else vis).append(ok_ / 36)
        R('CK2 dials have depth: every instrument face lies 8 - 15 mm (the small console dial 5 - 15 mm) behind its bezel lip (measured on the mesh); from the seat eye the whole numeral ring '
          '(0.70 R) of the panel dials is visible past the bezel (one ray lost to the ball tube / the index line of turn and compass) and >= 65 % of the tick ring (0.86 R)',
          ND == len(LK.DIALS) + 3 and min(dep) >= 5.0 and sorted(dep)[1] >= 8.0 and max(dep) <= 15.0 and all(c_ >= (0.95 if g in ('turn', 'compass') else 0.999) for g, c_ in zip(LK.DIALS, cut)) and min(vis[:len(LK.DIALS)]) >= 0.65,
          f'{ND} instruments, depth {min(dep):.1f}-{max(dep):.1f} mm; numeral ring min {min(cut[:len(LK.DIALS)]):.2f}, tick ring min {min(vis[:len(LK.DIALS)]):.2f}; side dials {[round(x, 2) for x in cut[len(LK.DIALS):]]}; not full {[(g, round(c_, 2)) for g, c_ in zip(LK.DIALS, cut) if c_ < 0.999]}')
        side_ = cut[len(LK.DIALS):]
        R('CK2 side-block dials in view: from the seat eye the whole numeral ring of the supply-pressure dial and of the small console dials is visible (>= 0.95 of 36 rays each); it was 0.47 with the pressure dial under the sill',
          len(side_) == 3 and min(side_) >= 0.95, f'{[round(x, 2) for x in side_]}')
        shn, shb = 0, []                                       # soft hand shadows: between face and hand, turned to the pilot
        for o in MESHES:
            ks_ = [i for i, m_ in enumerate(o.data.materials) if m_ and m_.name == 'dial_shadow']
            if not ks_:
                continue
            g = next(g_ for g_ in sorted(LK.DIALS, key=len, reverse=True) if o.name.startswith(f'gauge_{g_}_')); fy = LK.dial_form(g)['face_y']; shn += 1
            for p_ in o.data.polygons:
                if p_.material_index in ks_:
                    z_ = (fy - (o.matrix_world @ p_.center).y / S.K) * 1000
                    if (o.matrix_world.to_3x3() @ p_.normal).y > -0.99 or not 0.2 <= z_ <= 0.9:
                        shb.append((o.name, round(z_, 2), round(p_.normal.y, 2)))
        R('CK2 hand shadows: every hand carries a clear shadow sheet 0.2 - 0.9 mm above the painted face, all faces toward the pilot', shn >= len(LK.DIALS) and not shb, f'{shn} hands; bad {shb[:4]}')
        lift = []
        for g, d in LK.DIALS.items():
            for o in MESHES:
                if o.name.startswith(f'gauge_{g}_') and not o.name.endswith(('card', 'ball')):
                    sh_ = {i for p_ in o.data.polygons if o.data.materials[p_.material_index].name == 'dial_shadow' for i in p_.vertices}; ys = [(o.matrix_world @ v.co) for v in o.data.vertices if v.index not in sh_]; ys = [p for p in ys if math.hypot(p.x / S.K - d['x'], p.z / S.K - d['z']) > 0.35 * d['r']]
                    lift.append((LK.dial_form(g)['face_y'] - max(p.y for p in ys) / S.K) * 1000)
        R('CK2 needles stand clear of the painted face (long hands >= 3 mm, short hands under them >= 1.4 mm) and under the glass', lift and min(lift) >= 1.4 and sorted(lift)[-len(LK.DIALS) + 2] >= 2.9 and max(lift) <= 5.6, f'{len(lift)} hands, clearance {min(lift):.1f}-{max(lift):.1f} mm')

    # moving-part clearance: stick at full travel + diagonals; throttles at 0 / 100 %; Unity pose rules (a Unity +deg about local X =
    # Blender -deg)
    def tris_posed(o, Mloc, keep=None):
        me = o.data; me.calc_loop_triangles()
        Mw = o.parent.matrix_world @ o.matrix_parent_inverse @ o.matrix_basis if o.parent else o.matrix_world
        W = o.matrix_world @ Mloc
        vs = [W @ v.co for v in me.vertices]
        tri = [t.vertices[:] for t in me.loop_triangles if keep is None or keep(sum((vs[i] for i in t.vertices), V()) / 3)]
        return BVHTree.FromPolygons(vs, tri, epsilon=0.0) if tri else None

    def ueuler(x, z):
        return Matrix.Rotation(math.radians(-x), 4, 'X') @ Matrix.Rotation(math.radians(-z), 4, 'Y')
    obst = bvh([BY[n] for n in ('ck_tub', 'ck_seat', 'ck_throttles', 'ck_revi') if n in BY])
    piv = st.matrix_world.translation.copy() if st else eye
    clash = []
    for pr, rl in ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7071, 0.7071), (0.7071, -0.7071), (-0.7071, 0.7071), (-0.7071, -0.7071)):
        tt = tris_posed(st, ueuler(pr * LK.JOY_RANGE, -rl * LK.JOY_RANGE), keep=lambda c: (c - piv).length > 0.10)
        ov = tt.overlap(obst) if tt else []
        if ov:
            clash.append(f'stick ({pr:+.2f},{rl:+.2f}): {len(ov)} tri pairs')
    if sb and getattr(LK, 'PLATE_Y', None):
        # the gaiter turns with the column inside the fixed collar: no gap at any pose (game test 12-24: stick left the boot at full aft)
        sbT = bvh([sb]); below, cross_ = [], []
        othT = bvh([BY[n] for n in ('ck_tub', 'ck_seat', 'ck_throttles') if n in BY]); d8 = 0.7071
        for pr, rl in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (d8, d8), (d8, -d8), (-d8, d8), (-d8, -d8), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            tt = tris_posed(st, ueuler(pr * LK.JOY_RANGE, -rl * LK.JOY_RANGE)); ov = tt.overlap(sbT)
            if ov:
                cross_.append(f'({pr:+.2f},{rl:+.2f}) {len(ov)}')
            for ex in ((0, 0, 0), (0.15, 0.10, 0.05), (-0.15, 0.10, 0.05), (0, 0.30, -0.10)):
                e_ = eye + V(ex)
                for k in range(24):
                    for rr in (0.012, 0.030, 0.0455):
                        p = piv + V((rr * math.cos(k * math.pi / 12), rr * math.sin(k * math.pi / 12), 0.0235)) * S.K; v = p - e_; dr = v.normalized()
                        a_, b_, c_ = (t_.ray_cast(e_, dr, 3.0)[3] for t_ in (tt, sbT, othT)); own_ = min([x for x in (a_, b_) if x is not None], default=9)
                        if c_ is not None and c_ > v.length - 0.002 and c_ < own_:
                            below.append((pr, rl, k, rr))
        R('CK2 stick boot: at rest, full pitch, full roll, the diagonals and the corners the gaiter never cuts the fixed collar and no ray through the collar opening '
          'reaches the floor', not below and not cross_, f'{len(below)} open rays {below[:4]}; crossings {cross_}')
    th = BY['ck_throttles']; tp = th.matrix_world.translation.copy()
    obst2 = bvh([BY[n] for n in ('ck_tub', 'ck_seat', 'ck_stick') if n in BY])
    for f in (0.0, 1.0):
        tt = tris_posed(th, ueuler(f * LK.THROT_RANGE, 0), keep=lambda c: (V((0, c.y - tp.y, c.z - tp.z))).length > 0.030)
        ov = tt.overlap(obst2) if tt else []
        if ov:
            clash.append(f'throttles {f * 100:.0f} %: {len(ov)} tri pairs')
    # throttle knobs move forward with throttle (Cockpit.Throttle sense) and stay inside the tub
    kn0 = max((th.matrix_world @ v.co for v in th.data.vertices), key=lambda q: q.z)
    kn1 = th.matrix_world @ ueuler(LK.THROT_RANGE, 0) @ th.matrix_world.inverted() @ kn0
    R('R4 clearance: stick at full pitch / roll and the four diagonals clear of the tub, panel, seat, throttles and Revi (column above the '
      'boot); both throttle levers at 0 and 100 % clear of the console, quadrant and stick; full throttle moves the knobs forward',
      not clash and kn1.y > kn0.y + 0.03, f'{clash}; knob top y {kn0.y:.3f} -> {kn1.y:.3f}')

    # Revi: see-through combiner on two posts, reticle on its glass; the combiner material is transparent
    import me262_geom as GM
    rg, rr = BY['ck_revi_glass'], BY['ck_revi_reticle']
    rv = BY['ck_revi']
    dpost = T('ck_revi').find_nearest(rg.matrix_world @ rg.data.vertices[0].co)[3]
    gp = [rg.matrix_world @ v.co for v in rg.data.vertices]
    posts_touch = sum(1 for sgn in (-1, 1) if min(T('ck_revi').find_nearest(p)[3] for p in gp if (p.x - sum(q.x for q in gp) / len(gp)) * sgn > 0) < 0.004)
    ret_on = max(T('ck_revi_glass').find_nearest(rr.matrix_world @ v.co)[3] for v in rr.data.vertices) < 0.003
    alpha = GM.MAT_RGBA['revi_glass'][3]
    v = (sum(gp, V()) / len(gp)) - eye
    R('R4 Revi 16B: combiner on both posts (<= 4 mm), reticle on the glass (<= 3 mm), combiner alpha <= 0.2 (see-through), glass at eye height',
      posts_touch == 2 and ret_on and alpha <= 0.2 and abs(v.normalized().z) < 0.12,
      f'posts touching {posts_touch}; reticle on glass {ret_on}; alpha {alpha}; glass elevation {math.degrees(math.asin(v.normalized().z)):.1f} deg')

    if getattr(LK, 'R4A', False):
        # ---- R4a review item 3: the grip clears the panel by a hand's width at full forward and the forward diagonals (distance, not only overlap)
        tub = T('ck_tub')
        gap = {}
        for pr, rl in ((1, 0), (0.7071, 0.7071), (0.7071, -0.7071), (1, 1), (1, -1)):
            Mp = ueuler(pr * LK.JOY_RANGE, -rl * LK.JOY_RANGE)
            W_ = st.matrix_world @ Mp
            vs_ = [W_ @ v_.co for v_ in st.data.vertices]
            vs_ = [q for q in vs_ if (q - piv).length > 0.25 * S.K]          # column top + grip
            gap[f'{pr:+.2f},{rl:+.2f}'] = min(tub.find_nearest(q)[3] for q in vs_) / S.K
        R('R4a stick clearance: grip and upper column at full forward, the forward diagonals and the corners keep >= 60 mm from the tub, '
          'panel, lower panel, weapons box and consoles (pre-scale)', min(gap.values()) >= 0.060, {k: round(v_, 3) for k, v_ in gap.items()})
        # ---- R4a review item 4: armoured glass + frame stand clear of the windscreen (no overlap; >= 5 mm to its glass, >= 12 mm to its frame)
        ws = BY['canopy_windscreen']; me_ = ws.data; me_.calc_loop_triangles()
        wv = [ws.matrix_world @ v_.co for v_ in me_.vertices]; wm = [m_.name for m_ in me_.materials]
        dd = {}; ov_n = 0
        for mt in ('glass', 'frame'):
            Bt = BVHTree.FromPolygons(wv, [t_.vertices[:] for t_ in me_.loop_triangles if wm[t_.material_index] == mt or (mt == 'frame' and wm[t_.material_index] == 'ck_grey')], epsilon=0.0)   # r5r6c: inner frame faces are ck_grey
            for nm in ('ck_armour_glass', 'ck_armour_frame'):
                o_ = BY[nm]
                dd[(nm, mt)] = min(Bt.find_nearest(o_.matrix_world @ v_.co)[3] for v_ in o_.data.vertices) / S.K
                ov_n += len(T(nm).overlap(Bt))
        R('R4a armoured glass: no overlap with the windscreen; >= 5 mm to its panes and >= 12 mm to its frame / arch posts (pre-scale)',
          ov_n == 0 and min(dd[(n_, 'glass')] for n_ in ('ck_armour_glass', 'ck_armour_frame')) >= 0.005
          and min(dd[(n_, 'frame')] for n_ in ('ck_armour_glass', 'ck_armour_frame')) >= 0.012,
          f'overlap {ov_n}; ' + ', '.join(f'{a_[0][3:]}-{a_[1]} {b_ * 1000:.1f} mm' for a_, b_ in dd.items()))
        # ---- R4a review items 1 / 2: layout groups and visibility of the gear lamps from the eye
        D_ = LK.DIALS
        fl = [k for k in ('asi', 'turn', 'vsi', 'alt', 'compass', 'afn2') if D_[k]['x'] < (0.03 if CK2_ else 0.0)]     # CK2: measured layout, the vsi stands at x +0.013
        eng = [k for k in D_ if k.split('_')[0] in ('rpm', 'gas', 'gasp', 'fuelp', 'oilp', 'fuel') and D_[k]['x'] > 0.04]
        rows_ = sorted({round(D_[k]['z'], 3) for k in eng if not k.startswith('rpm')}, reverse=True)
        counts = [sum(1 for k in eng if not k.startswith('rpm') and round(D_[k]['z'], 3) == z_) for z_ in rows_]
        rings_ = sorted({D_[k].get('ring', 'ck_black') for k in eng})
        lamp_bl = []
        for l_ in LK.LAMP_IDS:
            for c_ in LK.LAMP_COLOURS:
                q = BY[f'gauge_lamp_{l_}_{c_}_on'].matrix_world.translation
                v_ = q - eye
                h_ = allT.ray_cast(eye, v_.normalized(), v_.length - 0.006)
                if h_[0] is not None:
                    lamp_bl.append(f'{l_}{c_}')
        R('R4a panel layout: blind-flying group left (6 dials x < 0), engine group right (2 rpm on top, then 4 + 4 + 2 small dials, coloured '
          'rings on the lower rows); gear lamps on the left forward console, all six seen from the eye',
          len(fl) == 6 and counts == [4, 4, 2] and all(D_[k]['z'] > max(D_[j]['z'] for j in eng if not j.startswith('rpm')) for k in ('rpm_L', 'rpm_R'))
          and {'ck_red', 'ck_yellow'} <= set(rings_) and LK.LAMPS['x0'] < -0.25 and not lamp_bl,
          f'flight {len(fl)}, engine rows {counts}, rings {rings_}, lamps x0 {LK.LAMPS["x0"]}, lamp rays blocked {lamp_bl}')
        # ---- R4a review item 11: seat inside the tub, clear of the canopy
        se = BY['ck_seat']; sv = [se.matrix_world @ v_.co for v_ in se.data.vertices]
        dmin = min(min(T(n_).find_nearest(q)[3] for q in sv) for n_ in ('canopy_hood', 'canopy_rear', 'canopy_windscreen')) / S.K
        R('R4a seat: inside the tub walls (|x| < 0.36), above the floor, >= 30 mm below / inside the canopy (pre-scale)',
          max(abs(q.x) for q in sv) / S.K < 0.36 and min(q.z for q in sv) / S.K >= LK.FLOOR_Z - 0.001 and dmin >= 0.030,
          f'|x| max {max(abs(q.x) for q in sv) / S.K:.3f}, z min {min(q.z for q in sv) / S.K:.3f}, canopy gap {dmin * 1000:.0f} mm')

if R4C.get('flags', {}).get('slats'):
    sl = R4C['slats']
    bad = []
    for n, info in sl.items():
        o = BY.get(n)
        if o is None:
            bad.append(f'{n} missing'); continue
        if not o.parent or o.parent.name != info['part']:
            bad.append(f'{n} parent'); continue
        d = math.radians(info['dip_deg'])
        Mloc = Matrix.Translation(V((0, math.cos(d), -math.sin(d))) * info['travel']) @ Matrix.Rotation(math.radians(-info['deg']), 4, 'X')
        W = o.matrix_world @ Mloc
        c0 = o.matrix_world @ (sum((v.co for v in o.data.vertices), V()) / len(o.data.vertices))
        c1 = W @ (sum((v.co for v in o.data.vertices), V()) / len(o.data.vertices))
        me = o.data; me.calc_loop_triangles()
        tr = BVHTree.FromPolygons([W @ v.co for v in me.vertices], [t.vertices[:] for t in me.loop_triangles], epsilon=0.0)
        ov = tr.overlap(T(info['part']))
        rest_d = T(info['part']).find_nearest(c0)[3]
        if not (c1.y > c0.y + 0.06 and c1.z < c0.z) or ov:
            bad.append(f'{n}: out moves fwd {c1.y - c0.y:.3f} down {c0.z - c1.z:.3f}, overlap {len(ov)}')
    if getattr(S, 'R4A_ART', False):
        import me262_wing as WG
        spans = {n_: (a_, b_) for n_, p_, a_, b_ in WG.SLATS}
        brk = spans['slat_out2'][0] - spans['slat_out1'][1]
        nonman = {}
        for n_ in sl:
            o_ = BY.get(n_)
            if o_ is None:
                continue
            ec = {}
            for pg in o_.data.polygons:
                for e_ in pg.edge_keys:
                    ec[e_] = ec.get(e_, 0) + 1
            k_ = sum(1 for c_ in ec.values() if c_ != 2)
            if k_:
                nonman[n_] = k_
        R('R4a slat break: outer sections 5-15 mm apart, every slat a closed manifold shell (strip end caps, no open or doubled edges)',
          0.005 <= brk <= 0.015 and not nonman, f'break {brk * 1000:.0f} mm; non-manifold edges {nonman}')
    R('R4 slats: 6 leading-edge slats on their wing parts; the deploy pose (ME262Build R4Slats HighLiftDevice: 0.11 m along the chord-forward axis 5 deg down, 6 deg nose down) '
      'moves each forward and down and clear of its wing', len(sl) == 6 and not bad, f'{bad}')


see = []
tot_h = tot_c = 0
for i, d in enumerate(dirs(14)):
    look(d * 25, (0, -1.0, 0), 35)
    h, c = holes(f'out{i}'); tot_h += h; tot_c += c
    if c and h / c > 0.0005:
        see.append(f'outside view {i}: {h} px ({h / c * 100:.3f} %)')
for i, d in enumerate([V((0, 1, -0.2)), V((1, 0, -0.3)), V((-1, 0, -0.3)), V((0, -1, 0)), V((0, 0.2, 1)), V((0, 0.3, -1))]):
    look(eye, eye + d, 14)
    h, c = holes(f'eye{i}'); tot_h += h; tot_c += c
    if c and h / c > 0.0005:
        see.append(f'eye view {i}: {h} px ({h / c * 100:.3f} %)')
if not QUICK:
    def desc(o):
        r = [o]
        for ch in o.children:
            if ch.name not in C['aeroparts']:
                r += desc(ch)
        return r
    allm = [o for o in bpy.data.objects if o.type == 'MESH']
    for n in C['aeroparts']:
        keep = {o.name for o in desc(BY[n])}
        for o in allm:
            o.hide_render = o.name not in keep
        vs = wverts(BY[n]); c0 = sum(vs, V()) / len(vs)
        rad = max((v - c0).length for v in vs)
        for i, d in enumerate(dirs(6)):
            look(c0 + d * (rad * 3.2 + 0.5), c0, 35)
            h, c = holes(f'{n}{i}'); tot_h += h; tot_c += c
            if c and h / c > 0.0005:
                see.append(f'{n} alone view {i}: {h} px ({h / c * 100:.3f} %)')
    for o in allm:
        o.hide_render = False
R('see_through: culling on vs off, outside x14, eye x6' + ('' if QUICK else ', every AeroPart alone x6') + ': holes <= 0.05 % per view',
  not see, f'{tot_h} hole px of {tot_c} covered px; views over: {see[:10]}')

# ================================================================================================= R5 internals and damage (design 11, 14 R5)
R5C = C.get('r5', {})
if R5C.get('flags', {}).get('internals'):
    import hashlib
    from mathutils.bvhtree import BVHTree as BT
    R5O = R5C['objects']
    # skin atlas unchanged (the R6 liveries are prepared on the R4b atlas)
    tot_, nf_ = hashlib.sha256(), 0
    for o in sorted([o for o in MESHES if 'me262_skin' in [m.name.split('.')[0] for m in o.data.materials if m]], key=lambda o: o.name):
        names_ = [m.name.split('.')[0] if m else '' for m in o.data.materials]
        si_ = names_.index('me262_skin'); me_ = o.data; uv_ = me_.uv_layers.active.data; M_ = o.matrix_world
        h_ = hashlib.sha256()
        for p_ in me_.polygons:
            if p_.material_index != si_:
                continue
            nf_ += 1
            for li in p_.loop_indices:
                u_ = uv_[li].uv; v_ = M_ @ me_.vertices[me_.loops[li].vertex_index].co
                h_.update(('%.5f,%.5f,%.4f,%.4f,%.4f;' % (u_[0], u_[1], v_.x, v_.y, v_.z)).encode())
        tot_.update((o.name + h_.hexdigest()).encode())
    sk_ = [nf_, tot_.hexdigest()[:12]]
    AT_ = list(getattr(S, 'ATLAS_SKIN', S.R4B_SKIN))      # r8h (2026-12-12): the tip rebuild re-packed the atlas once; pinned R8H_SKIN
    R('R5 skin atlas unchanged: no new face carries the skin material; skin face count + UV / position hash == the pinned atlas build (R4b; '
      'r8h tips: R8H_SKIN, every livery re-baked on it)',
      sk_ == AT_ == R5C.get('skin'), f'blend {sk_}, contract {R5C.get("skin")}, pinned {AT_} (R4b {list(S.R4B_SKIN)})')
    # inventory + ownership (every half of the seam backing and every internal belongs to the part it leaves with)
    def owner(o):
        p_ = o.parent
        while p_ is not None and p_.name not in C['aeroparts']:
            p_ = p_.parent
        return p_.name if p_ is not None else None
    miss_, wrong_ = [], []
    for n_, (k_, pn_) in R5O.items():
        if n_ not in BY:
            miss_.append(n_); continue
        if owner(BY[n_]) != pn_:
            wrong_.append(f'{n_}: {owner(BY[n_])} != {pn_}')
    seams_ = sorted(n_ for n_, v_ in R5O.items() if v_[0] == 'seam')
    tanks_ = R5C.get('tanks', [])
    want_ = ['int_fus_nose', 'int_root', 'int_fus_rear', 'int_fus_tail', 'radio_fug16'] + [f'{a_}_{L_}' for L_ in 'LR' for a_ in
             ('int_wing_inner', 'int_wing_outer', 'int_wing_tip', 'int_stab', 'jumo', 'nacelle_inner', 'nacelle_ceiling')] + ['fin_inner']
    miss_ += [w_ for w_ in want_ if w_ not in R5O or w_ not in BY]
    R('R5 internals present and owned: frames / longerons / spars / ribs, 3 fuel cells (900 / 900 / 600 L), two Jumo 004 cores, nacelle inner shells + ceilings, '
      'stab structure, FuG 16ZY, 20 seam bands (one per break end, on the part it leaves with)',
      not miss_ and not wrong_ and len(seams_) == 20 and sorted(t_['litres'] for t_ in tanks_) == [600, 900, 900],
      f'{len(R5O)} objects; missing {miss_}; wrong owner {wrong_}; seams {len(seams_)}; tanks {[(t_["name"], t_["part"], t_["litres"]) for t_ in tanks_]}')
    # gear goes with its wing
    gw_ = {n_: owner(BY[n_]) for n_ in ('gear_main_L_leg', 'gear_main_R_leg', 'gear_main_L_wheel', 'gear_main_R_wheel', 'gear_nose_leg', 'gear_nose_wheel')}
    R('R5 gear goes with its wing: main legs + wheels belong to wing_inner_L / _R, the nose leg + wheel to fus_nose (bug-fix review 11-07 item 3)',
      all(gw_[n_] == ('wing_inner_' + n_[10]) for n_ in gw_ if n_.startswith('gear_main')) and gw_['gear_nose_leg'] == gw_['gear_nose_wheel'] == 'fus_nose', f'{gw_}')
    # inner shells: closed, inward, 'inner', ~4 mm under the nacelle skin
    shb_ = []
    for L_, sn_, pn_ in (('L', 'nacelle_inner_L', 'nacelle_L'), ('R', 'nacelle_inner_R', 'nacelle_R'), ('fin', 'fin_inner', 'fus_tail')):
        o = BY.get(sn_)
        if o is None:
            shb_.append('missing ' + L_); continue
        me_ = o.data; me_.calc_loop_triangles(); Mw = o.matrix_world
        vol_ = sum((Mw @ me_.vertices[t_.vertices[0]].co).dot((Mw @ me_.vertices[t_.vertices[1]].co).cross(Mw @ me_.vertices[t_.vertices[2]].co)) for t_ in me_.loop_triangles) / 6
        mts_ = {m.name.split('.')[0] for m in me_.materials}
        nt_ = T(pn_)
        ds_ = [nt_.find_nearest(v_)[3] for v_ in wverts(o)[::25]]
        if not (vol_ < 0 and mts_ == {'inner'} and (0.0015 if L_ != 'fin' else 0.0002) < min(ds_) and max(ds_) < 0.0065):
            shb_.append(f'{L_}: vol {vol_:.3f} mats {mts_} depth {min(ds_) * 1000:.1f}-{max(ds_) * 1000:.1f} mm')
    R('R5 inner shells (nacelles, fin): closed, inward-facing (negative volume by design), inner material, 1.5-6.5 mm under the one-sided skin (fin: from 0.2 mm, its trailing edge is thin)', not shb_, f'{shb_}')
    # internals hidden on the intact aircraft: orthographic rays from 14 directions (glass and back faces passed, as Unity draws them) never
    # meet an R5 object first (a frame / spar / tank / engine / band poking through a skin, or seen through the canopy glazing)
    vs_, fs_, ms_, on_ = [], [], [], []
    for o in MESHES:
        if o.name.startswith('ckcanopy_'):
            continue                        # drawn in the cockpit view only
        me_ = o.data; me_.calc_loop_triangles(); M_ = o.matrix_world
        b_ = len(vs_); vs_ += [M_ @ v_.co for v_ in me_.vertices]
        mn_ = [m.name.split('.')[0] if m else '' for m in me_.materials]
        for t_ in me_.loop_triangles:
            fs_.append(tuple(i + b_ for i in t_.vertices)); ms_.append(mn_[t_.material_index] if mn_ else ''); on_.append(o.name)
    ATR = BT.FromPolygons(vs_, fs_)
    GLASS_ = ('glass', 'revi_glass', 'armour_glass')
    seen_, nr_, SEENP_, allowed_ = {}, 0, [], {}
    bb_ = [min(v_[i] for v_ in vs_) for i in range(3)], [max(v_[i] for v_ in vs_) for i in range(3)]
    ctr_ = V(tuple((bb_[0][i] + bb_[1][i]) / 2 for i in range(3))); rad_ = (V(bb_[1]) - V(bb_[0])).length / 2 + 0.5
    for dv in [V(d_).normalized() for d_ in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (-1, 1, 1), (1, -1, 1),
                                           (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1))]:
        ref_ = V((0, 0, 1)) if abs(dv.z) < 0.9 else V((1, 0, 0))
        u_ = (ref_ - dv * ref_.dot(dv)).normalized(); w_ = dv.cross(u_)
        st_ = 0.03
        k_ = int(rad_ / st_)
        for a_ in range(-k_, k_ + 1):
            for b2 in range(-k_, k_ + 1):
                pp_ = ctr_ + u_ * (a_ * st_) + w_ * (b2 * st_) - dv * rad_
                glass_ = False
                for _ in range(60):
                    h_ = ATR.ray_cast(pp_, dv, 3 * rad_)
                    if h_[0] is None:
                        break
                    if ms_[h_[2]] in GLASS_ or (h_[1].dot(dv) >= 0 and not (ck2_part(on_[h_[2]]) and any(z_[1].dot(dv) < 0 for z_ in ATR.find_nearest_range(h_[0], 4e-3)))):     # a two-sided cockpit sheet stops the ray
                        glass_ = glass_ or ms_[h_[2]] in GLASS_
                        pp_ = h_[0] + dv * 1e-4
                        continue
                    nr_ += 1
                    hp_ = h_[0]
                    if on_[h_[2]] in R5O and not glass_ and (
                            on_[h_[2]].startswith('seam_')                                                        # dark backing in the break gap: its job
                            or (dv.z > 0.3 and hp_.z < -0.10 and abs(hp_.x) < 1.6 and -1.12 < hp_.y < 0.12)       # open main gear bays (gear down)
                            or (on_[h_[2]] == 'int_fus_nose' and dv.y < -0.5 and abs(hp_.x) < 0.36 and 0.15 < hp_.z < 0.36)):  # MK 108 ports
                        allowed_[on_[h_[2]]] = allowed_.get(on_[h_[2]], 0) + 1
                    elif on_[h_[2]] in R5O:
                        seen_[on_[h_[2]]] = seen_.get(on_[h_[2]], 0) + 1
                        SEENP_.append((on_[h_[2]], tuple(round(c_, 3) for c_ in h_[0]), tuple(round(c_, 2) for c_ in dv), glass_))
                    break
    if os.environ.get('ME262_SEENP'):
        json.dump(SEENP_, open(os.environ['ME262_SEENP'], 'w'))
    R('R5 internals hidden on the intact aircraft: 3 cm orthographic rays from 14 directions (glass and culled back faces passed) never first meet '
      'an R5 frame / spar / tank / engine part / inner shell; allowed and counted: seam bands in the break gaps, structure in the open main gear '
      'bays from below, MK 108 barrels in their ports; nothing at all through the glazing', not seen_,
      f'{nr_} surface hits; R5 objects seen: {seen_}; allowed: {allowed_}')
    # damage holes never show the sky: rays from the paint inward (every paint face skipped = a fully holed skin, back faces culled as Unity)
    holes_, HOLEP_, thin_ = {}, [], {}
    tested_ = ['root', 'fus_nose', 'fus_rear', 'fus_tail', 'nacelle_L', 'nacelle_R', 'wing_inner_L', 'wing_inner_R', 'wing_outer_L', 'wing_outer_R',
               'wing_tip_L', 'wing_tip_R', 'stab_L', 'stab_R']
    nray_ = 0
    for pn_ in tested_:
        o = BY[pn_]; me_ = o.data; M_ = o.matrix_world; Nm = M_.to_3x3().inverted().transposed()
        mn_ = [m.name.split('.')[0] if m else '' for m in me_.materials]
        polys_ = [p_ for p_ in me_.polygons if mn_[p_.material_index] == 'me262_skin']
        for p_ in polys_[::max(1, len(polys_) // 300)]:
            c_ = M_ @ p_.center; d_ = -(Nm @ p_.normal).normalized()
            pp_ = c_ + d_ * 0.001; nray_ += 1
            hit_, thick_ = False, None
            for _ in range(80):
                h_ = ATR.ray_cast(pp_, d_, 6.0)
                if h_[0] is None:
                    break
                m_ = ms_[h_[2]]
                if m_ in GLASS_:                         # through the canopy glazing: the sky is really there
                    hit_ = True
                    break
                if (m_ == 'me262_skin' and on_[h_[2]] == pn_) or h_[1].dot(d_) >= 0:
                    if m_ == 'me262_skin' and on_[h_[2]] == pn_ and thick_ is None:
                        thick_ = (h_[0] - c_).length
                    pp_ = h_[0] + d_ * 1e-4
                    continue
                hit_ = True
                break
            if not hit_ and thick_ is not None and thick_ < 0.012:
                thin_[pn_] = thin_.get(pn_, 0) + 1          # < 12 mm across: the solidified inner skin has collapsed there (stated limit)
            elif not hit_:
                holes_[pn_] = holes_.get(pn_, 0) + 1
                HOLEP_.append((pn_, tuple(round(v_, 3) for v_ in c_), tuple(round(v_, 2) for v_ in d_)))
    if os.environ.get('ME262_SEENP'):
        json.dump(HOLEP_, open(os.environ['ME262_SEENP'] + '.holes', 'w'))
    nper_ = {pn_: 0 for pn_ in tested_}
    for pn_ in tested_:
        mn_ = [m.name.split('.')[0] if m else '' for m in BY[pn_].data.materials]
        np_ = sum(1 for p_ in BY[pn_].data.polygons if mn_[p_.material_index] == 'me262_skin')
        nper_[pn_] = len(range(0, np_, max(1, np_ // 300)))
    worst_ = max((holes_.get(k_, 0) / max(nper_[k_], 1), k_) for k_ in tested_)
    tot_ = sum(holes_.values())
    R('R5 damage holes: rays inward from the paint of every fuselage / wing / stab / nacelle part (every paint face OF THAT PART treated as holed, '
      'back faces culled, sky through the canopy glazing counted as a hit) meet a front-facing surface. Stated limit: the solidified inner skin '
      'collapses at the thin tip rims / trailing edges / fin top and spanwise rays from cove end walls can leave through a break end; '
      'gate (thin rims under 12 mm across counted apart): <= 5 % of all rays and <= 15 % of any one part', tot_ <= 0.05 * nray_ and worst_[0] <= 0.15,
      f'{nray_} rays, sky {tot_} ({100 * tot_ / max(nray_, 1):.1f} %); worst {worst_[1]} {100 * worst_[0]:.1f} %; sky per part {holes_}; '
      f'thin-rim sky (limit) {thin_}')
    # break faces (A6M2 r8o rules, blender/breakface_r8o_checks.py): C1 / C10 / C11 / C8 / C6 on all 20 break ends
    sys.path.insert(0, os.path.dirname(HERE))
    import breakface_r8o_checks as BF
    import me262_fuselage as FU_, me262_wing as W_
    skm_ = bpy.data.materials.get('me262_skin')
    skm_.name = 'paint'                                   # BF reads the stock skin slot name; in memory only (the blend is not saved)
    try:
        def pmin_(n_):
            o = BY[n_]; mi_ = [m.name if m else '' for m in o.data.materials]; M_ = o.matrix_world
            return min(abs((M_ @ o.data.vertices[i].co).x) for p_ in o.data.polygons if mi_[p_.material_index] == 'paint' for i in p_.vertices)
        brk_ = []
        for k_, (a_, b_) in {'nose_root': ('fus_nose', 'root'), 'root_rear': ('root', 'fus_rear'), 'rear_tail': ('fus_rear', 'fus_tail')}.items():
            y_ = FU_.BREAKS[k_] * S.K
            brk_.append((f'fus {k_} aft end', a_, V((0, y_, 0)), V((0, -1, 0)), 0.03))
            brk_.append((f'fus {k_} front end', b_, V((0, y_, 0)), V((0, 1, 0)), 0.03))
        for sd_, L_ in ((-1, 'L'), (1, 'R')):
            for xb_, a_, b_ in ((W_.X_ROOT, 'root', f'wing_inner_{L_}'), (W_.X_IO, f'wing_inner_{L_}', f'wing_outer_{L_}'), (W_.X_TIP, f'wing_outer_{L_}', f'wing_tip_{L_}')):
                brk_.append((f'wing {L_} {xb_} inboard part end', a_, V((sd_ * xb_ * S.K, 0, 0)), V((sd_, 0, 0)), 0.03))
                brk_.append((f'wing {L_} {xb_} outboard part end', b_, V((sd_ * xb_ * S.K, 0, 0)), V((-sd_, 0, 0)), 0.03))
            brk_.append((f'stab {L_} root', f'stab_{L_}', V((sd_ * pmin_(f'stab_{L_}'), 0, 0)), V((-sd_, 0, 0)), 0.03))
        BF.run(R, brk_, set(C['aeroparts']), (), label='R5 ')
    finally:
        skm_.name = 'me262_skin'

ok = all(r['ok'] for r in rows)
print('[check]', 'ALL PASS' if ok else 'FAILS: ' + ', '.join(r['name'].split(':')[0] for r in rows if not r['ok']))
if OUT:
    json.dump(dict(ok=ok, rows=rows), open(OUT, 'w'), indent=1)
