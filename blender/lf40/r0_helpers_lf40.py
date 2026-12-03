"""LF-40 R0 fix-ups: helpers render_r0_lf40.py runs in its own namespace (exec'd there, so they share its
globals: base_at, mesh_bvh, in_out, outer_r, section_of, PIECES ...). Split out only to keep each R0 file under the 100 kB hygiene limit.

  - push_bows (fix-up 1, ef797df: whole bows shifted out; kept for that failure-path variant);
  fix-up 3 (review of 4b0ff2a):
  - band_fit: rail cross-sections fitted section by section into a bow's band (no per-vertex clamp);
  - glass_pieces / bisect_glass_at_bows / tuck_glass: the glass under a bow's feet tucked in where the thickening fades out;
  - dump_pieces: debug npz of the proxy pieces (LF40_R0_DUMP);
  - rail_profiles / rail_smooth / bow_mirror: the profile and mirror-symmetry measures the stubs gate.
"""


BANDFIT = []          # fix-up 3: (rail object, bow object, side of the bow the rail comes from, ramp length)
SPLIT_JOIN_IN = 0.005 # the rail / continuation join: 5 mm inside the split bow's front face
CONT_SWEEP = os.environ.get('LF40_R0_SWEEP', '0') == '1'   # '1': the continuation is the rail's own straight line, eased into the hood
                      # aft bow over its whole length (rejected: the sill rails ran 28 mm off the widening canopy, the mid rails sank into the glass)
END_RAMP3 = None      # fix-up 3: the continuations ease into the hood aft bow over their whole length (80 / 150 mm ramps drew an S-bend)
BAND_MARGIN = (0.0006, 0.0008)   # the fitted section stays 0.6 mm inside the bow's inner face, 0.8 mm inside its outer face
BAND_TURN = os.environ.get('LF40_R0_BAND_TURN', '0') == '1'   # '1': the strip's depth band follows the bow's at each angle (rejected:
                                                              # it laid the strip 1-2 mm over its glass, the grazing glass cut it serrated)
RAY_SIDE_Z = 0.05     # a rail whose section centre is less than 0.05 m above the canopy foot (the sill rails) is fitted along x


def band_fit(ob, bow_obj, side, L, m=BAND_MARGIN):
    """fix-up 3 (review of 4b0ff2a: the per-vertex clamp and the 0.3-slope end ramp crumpled and serrated the rail ends at the hood
    aft bow). The rail's cross-section is fitted into the bow's band section by section, never vertex by vertex:
      - a mid rail (section centre >= RAY_SIDE_Z above the canopy foot) lies across the arch as a thin strip whose band in the bow
        changes with the angle (14 mm across its 30 mm width at the hood aft bow). Every mm of y, the ORIGINAL section's points in polar
        form about the canopy foot point (angle, radius) give the strip's mid line r = a + b x angle (least squares) and its half
        depth h; the bow's inner / outer face on the frame ray through the strip's centre angle (station held BOW_EDGE inside the
        faces) give the band; M.band_map says where the centre's depth band goes, and every vertex moves by that shift with its
        depth about its own mid line compressed to fit (the strip keeps its orientation across the arch: BAND_TURN, turning it onto
        the bow's own slope at every angle, laid it 1-2 mm over its glass and the grazing glass cut drew a serrated top edge -
        study r0_t6 probe, shells hidden: clean). Its edges may stand a few mm off the bow's faces, as the A6M2's rail ends do at
        theirs (rail_cover: A6M2 hood mid rails 10.5 mm in / 8.7 mm out at their split bow);
      - a sill rail (centre < RAY_SIDE_Z above the foot) is fitted along x: its radial extent on the horizontal ray through its centre
        against the bow's band on that ray.
    BAND_MARGIN inside the faces; the section parameters are smoothed over 5 mm; every vertex moves along its ray by s x (mapped - own
    radius), s = 1 inside the bow and easing (smoothstep) to 0 over L outside its face: the rail keeps its shape and bends smoothly
    into the bow. side: 'fwd' = the rail lies forward of the bow (enters its front face), 'aft' = aft of it. Returns the largest
    move (m)."""
    W = np.array([tuple(v.co) for v in bow_obj.data.vertices])
    by0, by1 = float(W[:, 1].min()), float(W[:, 1].max())
    bb = mesh_bvh([bow_obj])
    me = ob.data
    P0 = np.array([tuple(v.co) for v in me.vertices])
    E = np.array([tuple(e.vertices) for e in me.edges])
    dist = (lambda y: y - by1) if side == 'fwd' else (lambda y: by0 - y)
    sel = np.array([dist(y) < L for y in P0[:, 1]])
    if not sel.any():
        return 0.0
    ylo, yhi = float(P0[sel, 1].min()), float(P0[sel, 1].max())
    ys = np.clip(np.arange(ylo, yhi + 0.0005, 0.001), P0[:, 1].min() + 2e-5, P0[:, 1].max() - 2e-5)
    c_all = 0.5 * (P0[sel].min(0) + P0[sel].max(0))
    sill = c_all[2] - base_at(float(c_all[1])) < RAY_SIDE_Z
    rows = []
    for yv in ys:
        sec = section_of(P0, E, float(yv) + 1e-6)
        if len(sec) < 3:
            rows.append([np.nan] * 5)
            continue
        zb = base_at(float(yv))
        if sill:
            c = 0.5 * (sec.min(0) + sec.max(0))
            sx = float(np.sign(c[0]))
            rr = sec[:, 0] * sx
            yb = float(np.clip(yv, by0 + BOW_EDGE, by1 - BOW_EDGE))
            bi, bo = in_out(bb, Vector((0.0, yb, c[1])), Vector((sx, 0.0, 0.0)))
            rows.append([c[1], rr.min(), rr.max(), np.nan if bi is None else bi + m[0], np.nan if bo is None else bo - m[1]])
        else:
            th = np.arctan2(sec[:, 1] - zb, sec[:, 0])
            r = np.hypot(sec[:, 0], sec[:, 1] - zb)
            b_, a_ = np.polyfit(th, r, 1)
            h = float(np.abs(r - (a_ + b_ * th)).max())
            thc = 0.5 * (th.min() + th.max())
            yb = float(np.clip(yv, by0 + BOW_EDGE, by1 - BOW_EDGE))
            bi, bo = in_out(bb, Vector((0.0, yb, base_at(yb))), Vector((math.cos(thc), 0.0, math.sin(thc))))
            rows.append([a_, b_, h, thc, np.nan if bi is None else bi + m[0], np.nan if bo is None else bo - m[1]])
    rows = [r_ + [np.nan] * (6 - len(r_)) for r_ in rows]
    A = np.array(rows, float)
    ncol = 5 if sill else 6
    for j in range(ncol):                                        # fill misses from the nearest sample, then smooth over 5 mm
        ok = ~np.isnan(A[:, j])
        if not ok.any():
            return 0.0
        A[:, j] = np.interp(np.arange(len(A)), np.flatnonzero(ok), A[ok, j])
        A[:, j] = np.convolve(np.pad(A[:, j], 2, mode='edge'), np.ones(5) / 5, mode='valid')
    if os.environ.get('LF40_R0_DEBUG'):
        for k_ in (0, len(ys) // 4, len(ys) // 2, len(ys) - 1):
            print('[bandfit]', ob.name, side, round(float(ys[k_]), 4), np.round(A[k_] * 1000, 2).tolist())
    mv = 0.0
    for v, p in zip(me.vertices, P0):
        dd = dist(p[1])
        if dd >= L:
            continue
        s_ = 1.0 if dd <= 0 else M.smoothstep(0.0, 1.0, 1.0 - dd / L)
        prm = [float(np.interp(p[1], ys, A[:, j])) for j in range(ncol)]
        yb = float(np.clip(p[1], by0 + BOW_EDGE, by1 - BOW_EDGE))
        if sill:
            sx = 1.0 if p[0] >= 0 else -1.0
            rv = p[0] * sx
            f = M.band_map(rv, prm[1], prm[2], prm[3], prm[4])
            v.co.x = p[0] + s_ * (f - rv) * sx
            mv = max(mv, abs(s_ * (f - rv)))
            continue
        zb = base_at(float(p[1]))
        th = math.atan2(p[2] - zb, p[0])
        rv = math.hypot(p[0], p[2] - zb)
        mid, h = prm[0] + prm[1] * th, prm[2]
        dv = Vector((math.cos(th), 0.0, math.sin(th)))
        # the strip keeps its own orientation across the arch (no turn onto the bow's slope: that tilted its side faces onto the
        # glass, whose grazing intersection drew a serrated edge): shift by what its centre needs, compressed about its own mid line
        if BAND_TURN:
            bi, bo = in_out(bb, Vector((0.0, yb, base_at(yb))), dv)
            if bi is None or bo is None:
                continue
            f = M.band_map(rv, mid - h, mid + h, bi + m[0], bo - m[1])
        else:
            mc = prm[0] + prm[1] * prm[3]
            fc = M.band_map(mc, mc - h, mc + h, prm[4], prm[5])         # where the centre's depth band goes
            hc = min(h, 0.5 * (prm[5] - prm[4]))
            f = fc + (rv - mid) * (hc / h if h > 0 else 1.0)
        v.co.x = p[0] + s_ * (f - rv) * dv.x; v.co.z = p[2] + s_ * (f - rv) * dv.z
        mv = max(mv, abs(s_ * (f - rv)))
    me.update()
    return mv


THICK_APPLIED, THICK_NEED = {}, {}
FOOT_FADE = math.radians(30.0)    # fix-up 3: the thickening fades in over the lowest 30 deg of each side of the arch


def glass_pieces(lay, grp):
    return [p['obj'] for p in PIECES if p['kind'] != 'bow' and p['layer'] == lay and p['group'] == grp and has_glass(p['obj'])]


def bisect_glass_at_bows():
    """fix-up 3: the glass of each bow's layer / group gets a ring 1 mm inside each face of the bow (so the part under the bow can be
    tucked without tilting the visible glass beside it)."""
    bows, _ = proxy_bows(ws=False)
    for name, lay, grp, objs, y0, y1 in bows:
        for ob in glass_pieces(lay, grp):
            ys = [(ob.matrix_world @ v.co).y for v in ob.data.vertices]
            cuts = [yc for yc in (y0 + 0.001, y1 - 0.001) if min(ys) + 1e-4 < yc < max(ys) - 1e-4]
            if not cuts:
                continue
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bisect_at(bm, cuts)
            bm.to_mesh(ob.data); bm.free(); ob.data.update()


def tuck_glass():
    """fix-up 3: where a bow is not thickened (its feet, FOOT_FADE) the glass under it is tucked in instead: every glass vertex
    strictly inside the bow's span (its 1 mm rings, bisect_glass_at_bows) is brought PUSH_TARGET inside the bow's outer surface on its
    radial ray (the station held BOW_EDGE inside the faces, as the check reads it). The visible glass beside the bow is not moved.
    Returns per bow the largest tuck (mm)."""
    out = {}
    bows, _ = proxy_bows(ws=False)
    for name, lay, grp, objs, y0, y1 in bows:
        bb = mesh_bvh(objs)
        mv = 0.0
        for ob in glass_pieces(lay, grp):
            gi = {i for p in ob.data.polygons if is_glass(ob, p) for i in p.vertices}
            for i in gi:
                v = ob.data.vertices[i]
                x, y, z = v.co
                zb = base_at(y)
                if not (y0 + 0.0009 < y < y1 - 0.0009) or z <= zb:
                    continue
                t = math.atan2(z - zb, x)
                rb = outer_r(bb, float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE)), t)
                r = math.hypot(x, z - zb)
                if rb is None or r <= rb - PUSH_TARGET:
                    continue
                k = (rb - PUSH_TARGET) / r
                v.co.x = x * k; v.co.z = zb + (z - zb) * k
                mv = max(mv, r - (rb - PUSH_TARGET))
            ob.data.update()
        # the glass between vertices (its chords near the foot, where the bow's outer surface turns in) is checked by rays too: the
        # in-span glass vertices move in by the remaining per-angle deficit (dilated +-8 deg) until none is left
        gls = glass_pieces(lay, grp)
        for _ in range(6):
            gb = mesh_bvh(gls, is_glass)
            if gb is None:
                break
            dfc = bow_deficit(bb, gb, gls, y0, y1, PUSH_TARGET)
            if dfc.max() <= 2e-5:
                break
            dfc = np.max([np.roll(dfc, k) for k in range(-4, 5)], axis=0)
            for ob in gls:
                gi = {i for p in ob.data.polygons if is_glass(ob, p) for i in p.vertices}
                for i in gi:
                    v = ob.data.vertices[i]
                    x, y, z = v.co
                    zb = base_at(y)
                    if not (y0 + 0.0009 < y < y1 - 0.0009):
                        continue
                    if z <= zb:
                        # below the foot (the glass's lower edge, whose faces reach up past the foot): sideways, by the foot's deficit
                        dd = float(dfc[0] if x >= 0 else dfc[-1])
                        if dd > 0 and abs(x) > dd:
                            v.co.x = x - math.copysign(dd, x)
                        continue
                    r = math.hypot(x, z - zb)
                    dd = float(np.interp(math.atan2(z - zb, x), TH_CHK, dfc))
                    if dd <= 0:
                        continue
                    k = max(r - dd, 0.0) / r
                    v.co.x = x * k; v.co.z = zb + (z - zb) * k
                ob.data.update()
            mv = max(mv, float(dfc.max()))
        if mv > 0:
            out[name] = round(mv * 1000, 2)
    return out


def dump_pieces(path):
    """debug: every proxy piece (world vertices, polygons, layer / group / kind) into an npz outside the repo (LF40_R0_DUMP)."""
    d = {}
    for i, p in enumerate(PIECES):
        ob = p['obj']; Mw = ob.matrix_world
        d[f'V{i}'] = np.array([tuple(Mw @ v.co) for v in ob.data.vertices])
        d[f'F{i}'] = np.array([list(pl.vertices) for pl in ob.data.polygons], dtype=object)
        d[f'N{i}'] = np.array([p['name'], p['layer'], p['group'], p['kind']])
    np.savez(path, **d)


SMOOTH_STEP = 0.002      # profile samples every 2 mm along y
SMOOTH_WIN = 0.060       # the window before each bow face a rail enters (the ramps are 30 / 50 mm)


def rail_profiles(ob, y_a, y_b):
    """top edge (max z) and outer edge (max distance from the point 0.10 m below the canopy foot) of the rail's sections every
    SMOOTH_STEP from y_a to y_b (m); nan where the plane misses the rail."""
    Mw = ob.matrix_world
    P = np.array([tuple(Mw @ v.co) for v in ob.data.vertices])
    E = np.array([tuple(e.vertices) for e in ob.data.edges])
    top, out = [], []
    for y in np.arange(min(y_a, y_b), max(y_a, y_b) + 1e-6, SMOOTH_STEP):
        sec = section_of(P, E, float(y) + 1e-6)
        if len(sec) < 3:
            top.append(np.nan); out.append(np.nan); continue
        oz = base_at(float(y)) - FOLLOW_DROP
        top.append(float(sec[:, 1].max()))
        out.append(float(np.hypot(sec[:, 0], sec[:, 1] - oz).max()))
    if y_a > y_b:
        top, out = top[::-1], out[::-1]
    return np.array(top), np.array(out)


def rail_smooth(pieces, tag=''):
    """fix-up 3 (review of 4b0ff2a: the continuation's end ramp at the hood aft bow was lumpy, serrated and dipped before the bow; the
    split-bow ends crumpled). For every side / sill rail of the hood (|x| > 0.10) and every bow face it runs into: its top-edge and
    outer-edge profiles over the SMOOTH_WIN before the face (sampled from SMOOTH_WIN out to 1 mm short of the face), and over the whole
    rail: the largest second difference (mm per 2 mm step) and the count of steps against the profile's direction (> 0.02 mm, a dip or
    a lump). pieces: dicts with obj, layer, kind, name, group."""
    rows = []
    bows = []
    for b in pieces:
        if b['kind'] == 'bow':
            W = np.array([tuple(b['obj'].matrix_world @ v.co) for v in b['obj'].data.vertices])
            bows.append((b, float(W[:, 1].min()), float(W[:, 1].max())))
    for p_ in pieces:
        if p_['kind'] != 'rail' or p_.get('group', 'hood') != 'hood':
            continue
        Mw = p_['obj'].matrix_world
        V = np.array([tuple(Mw @ v.co) for v in p_['obj'].data.vertices])
        if np.abs(V[:, 0]).max() < 0.10 or not (-1.10 < V[:, 1].min() < -0.95 or V[:, 1].min() < -1.30):
            continue
        ylo, yhi = float(V[:, 1].min()), float(V[:, 1].max())
        for b, y0, y1 in bows:
            if b['layer'] != p_['layer']:
                continue
            if y0 - 0.004 <= ylo <= y1 + 0.004:          # the rail's aft end is in this bow: it enters the bow's front face
                face, a, z = y1, y1 + SMOOTH_WIN, y1 + 0.001
            elif y0 - 0.004 <= yhi <= y1 + 0.004:        # its front end: it leaves the bow's aft face
                face, a, z = y0, y0 - SMOOTH_WIN, y0 - 0.001
            else:
                continue
            top, out = rail_profiles(p_['obj'], a, z)
            rows.append(dict(rail=tag + p_['name'], bow=tag + b['name'], layer=p_['layer'], face=round(face, 4),
                             d2_top_mm=round(M.second_diff_max(top * 1000, 1) , 3), d2_out_mm=round(M.second_diff_max(out * 1000, 1), 3),
                             breaks_top=M.monotone_breaks(top * 1000, 0.02), breaks_out=M.monotone_breaks(out * 1000, 0.02),
                             n=int((~np.isnan(top)).sum())))
            # and THROUGH the face: from 30 mm outside it to 1 mm short of the rail's own end inside the bow (the 4b0ff2a clamp
            # crumpled the rail right at the face)
            e_ = (ylo + 0.001) if face == y1 else (yhi - 0.001)
            top, out = rail_profiles(p_['obj'], face + (0.030 if face == y1 else -0.030), e_)
            rows.append(dict(rail=tag + p_['name'], bow=tag + b['name'] + ' (through)', layer=p_['layer'], face=round(face, 4),
                             d2_top_mm=round(M.second_diff_max(top * 1000, 1), 3), d2_out_mm=round(M.second_diff_max(out * 1000, 1), 3),
                             breaks_top=None, breaks_out=None, n=int((~np.isnan(top)).sum())))
        top, out = rail_profiles(p_['obj'], ylo + 0.003, yhi - 0.003)
        rows.append(dict(rail=tag + p_['name'], bow='(whole)', layer=p_['layer'], face=None,
                         d2_top_mm=round(M.second_diff_max(top * 1000, 1), 3), d2_out_mm=round(M.second_diff_max(out * 1000, 1), 3),
                         breaks_top=None, breaks_out=None, n=int((~np.isnan(top)).sum())))
    return rows


def bow_mirror(objs_named):
    """fix-up 3 (review: the thickened bows must be mirror-symmetric within 0.5 mm): per bow, the largest distance from a vertex mirrored
    in x to the nearest vertex of the same bow (mm)."""
    from mathutils.kdtree import KDTree
    out = {}
    for name, ob in objs_named:
        Mw = ob.matrix_world
        V = [Mw @ v.co for v in ob.data.vertices]
        kd = KDTree(len(V))
        for i, v in enumerate(V):
            kd.insert(v, i)
        kd.balance()
        out[name] = round(max(kd.find(Vector((-v.x, v.y, v.z)))[2] for v in V) * 1000, 3)
    return out


def push_bows(passes=4):
    """R0 fix-up, review point 1 ('push the bow out'): every bow of the proxy moves out radially (from the canopy foot point of each
    vertex's station) just enough that its outer surface stands PUSH_TARGET above the glass of its own layer and group at that station
    (face vertices: BOW_EDGE inside the face) and angle; inner and outer vertices move together (the section keeps its thickness). The glass is not touched.
    Repeated until no bow needs more than 0.1 mm. Returns per bow the largest move (mm)."""
    moved = {}
    before = {p['name']: np.array([tuple(v.co) for v in p['obj'].data.vertices]) for p in PIECES if p['kind'] == 'bow'}
    for _ in range(passes):
        bows, gl = proxy_bows(ws=False)
        worst = 0.0
        for name, lay, grp, objs, y0, y1 in bows:
            gb = mesh_bvh(gl.get((lay, grp), []), is_glass)
            if gb is None:
                continue
            ob = objs[0]
            bb = mesh_bvh([ob])
            V = np.array([tuple(v.co) for v in ob.data.vertices])
            rb, rg, dirs = [], [], []
            for x, y, z in V:
                zb = base_at(y)
                t = math.atan2(max(z - zb, 0.0), x)          # below the foot: the bow's legs move sideways with the foot of the arch
                ysn = float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE))
                r_ = outer_r(bb, ysn, t)
                g_ = outer_r(gb, ysn, t)                     # the glass at the vertex's own station (a face vertex: BOW_EDGE inside)
                rb.append(np.nan if r_ is None else r_)
                rg.append(np.nan if g_ is None else g_)
                dirs.append((math.cos(t), math.sin(t)))
            rg = np.array(rg)
            d = M.bow_push(rb, rg, PUSH_TARGET)
            if d.max() <= 1e-4:
                continue
            worst = max(worst, float(d.max()))
            for v, dd, (cx, sz) in zip(ob.data.vertices, d, dirs):
                if dd > 0:
                    v.co.x += cx * dd; v.co.z += sz * dd
            ob.data.update()
        if worst <= 1e-4:
            break
    # the vertices sit every few degrees; the glass between them can still come within the target of the bow's chords: a last pass
    # moves each bow out by its remaining deficit per angle (dense samples over its top surface, dilated +-2 deg), whole sections at once
    for _ in range(3):
        bows, gl = proxy_bows(ws=False)
        worst = 0.0
        for name, lay, grp, objs, y0, y1 in bows:
            gb = mesh_bvh(gl.get((lay, grp), []), is_glass)
            if gb is None:
                continue
            ob = objs[0]
            bb = mesh_bvh([ob])
            dfc = np.zeros(len(TH_CHK))
            for j, t in enumerate(TH_CHK):
                for y in np.linspace(y0 + BOW_EDGE, y1 - BOW_EDGE, 9):
                    rb_, rg_ = outer_r(bb, float(y), t), outer_r(gb, float(y), t)
                    if rb_ is not None and rg_ is not None:
                        dfc[j] = max(dfc[j], rg_ + PUSH_TARGET - rb_)
            for ob_g in gl.get((lay, grp), []):
                Mw = ob_g.matrix_world
                gi = {i for p in ob_g.data.polygons if is_glass(ob_g, p) for i in p.vertices}
                for i in gi:
                    x, y, z = Mw @ ob_g.data.vertices[i].co
                    zb = base_at(y)
                    if not (y0 <= y <= y1) or z <= zb:
                        continue
                    t = math.atan2(z - zb, x)
                    rb_ = outer_r(bb, float(np.clip(y, y0 + BOW_EDGE, y1 - BOW_EDGE)), t)
                    if rb_ is not None:
                        j = int(np.argmin(np.abs(TH_CHK - t)))
                        dfc[j] = max(dfc[j], math.hypot(x, z - zb) + PUSH_TARGET - rb_)
            dfc = np.maximum(dfc, np.maximum(np.roll(dfc, 1), np.roll(dfc, -1)))
            if dfc.max() <= 2e-4:
                continue
            worst = max(worst, float(dfc.max()))
            for v in ob.data.vertices:
                zb = base_at(v.co.y)
                t = math.atan2(max(v.co.z - zb, 0.0), v.co.x)
                dd = float(np.interp(t, TH_CHK, dfc))
                v.co.x += math.cos(t) * dd; v.co.z += math.sin(t) * dd
            ob.data.update()
        if worst <= 2e-4:
            break
    for p in PIECES:
        if p['kind'] == 'bow':
            V = np.array([tuple(v.co) for v in p['obj'].data.vertices])
            d = float(np.linalg.norm(V - before[p['name']], axis=1).max()) * 1000
            if d > 0.05:
                moved[p['name']] = round(d, 2)
    return moved
