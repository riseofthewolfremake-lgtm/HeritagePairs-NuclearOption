"""FI-44 R5 damage internals (docs/fi44_design.md 2.1 'Jumo 004 damage internals' row, 11, 13 R5; flag fi44_spec.R5). Run inside Blender
from build_fi44.py AFTER the R4 hook step (fi44_hook.build) and BEFORE the atlas pack / skin cut. No new face carries the skin material, so
the livery atlas does not move (check_fi44_r5.py R5_atlas row; no re-bake needed unless that row fails).

Reused, read only (the Me 262 R5 method, blender/me262/me262_r5.py): the builders MB / box / cylinder / tube, the fuselage frame and the
nacelle cowl law (_cowl_r), the fuselage section (me262_fuselage), the belly law (me262_gear.skin_bottom). Pre-scale builders go through
me262_geom.make_obj (scale K) as the Me 262's own internals; world-space pieces use the R4 world buffer (fi44_hook.Buf) and fi44_art.mk.

What it builds (each object render only, a child of the part it leaves with on break-up; contract key 'r5'):
  turbofan_L / _R  (nacelle_L / _R)  replaces jumo_L / _R: two-spool turbofan core inside the SAME envelope the Jumo core had (every radius
                   <= the Jumo radius at that station): fan case + flanges, fan-frame cone, HP compressor with stage rings, annular combustor
                   with fuel manifold + 12 injectors, HP / LP turbine case with flanges, exhaust case to the plug, accessory gearbox + tower
                   shaft (the Jumo gearbox place), FADEC box on the outboard fan case, two core pipes, three mounts to the inner shell.
  int_fus_nose     (fus_nose)  rebuilt: the Me 262 nose-root end frame kept; the MK 108 bodies, barrels and ammo boxes replaced by the gun-pack
                   interface: upper half-frame at the pack's front, two side cradle trays with rails and latches, the aft connector plates with
                   feed / power connectors, a barrel sleeve and quick-disconnect coupler behind each of the four blast tubes.
  sensor_box       (fus_nose)  the nose heat-sensor / laser head behind the faceted window: gimbal drum + electronics box on the window axis,
                   fitted inside the tip (every vertex >= R5_CLEAR inside the skin), ahead of the nose-leg pivot.
  hook_beam        (fus_rear)  the hook beam: two keel webs along the recess side walls (outside the liner), two cross beams aft of the fuel
                   cell, the centring damper on them.
  battery          (fus_rear)  the Me 262 belly battery (cut in two by the R4 recess) moved onto a tray across the keel webs ahead of the
                   first cross beam; its two slabs are deleted from int_fus_rear (islands wholly inside the old battery box only).
  stab_spigot      (fus_tail)  the all-moving tail's cross spigot on the pivot axis and its two bearing housings inside the fin skin.
"""
import math
import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import fi44_spec as F
import fi44_art as A
import me262_spec as S
import me262_geom as G
import me262_nacelle as NA
import me262_fuselage as FU
import me262_internals as IN
import me262_r5 as R5
from me262_geom import MB, box, cylinder
from me262_details import tube
from me262_gear import skin_bottom
from me262_wing import wing_lower_upper

O = bpy.data.objects
ST = 'structure'
LOG = {}


# ================================================================================================= turbofan core (pre-scale, left side; mirrored)
def turbofan(side=-1):
    """two-spool turbofan core between the fan-face cap (y 1.598 = the Jumo intake housing front) and the turbine cap (-1.296), pre-scale.
    Every radius is <= the Jumo 004 radius at the same station (me262_r5.jumo: housing 0.200 -> 0.255, casing 0.255 + rings 0.266, cans to
    0.272, turbine 0.282 / 0.292, jet pipe 0.250 -> 0.222), so the core sits in the envelope the r8h checks already proved hidden."""
    cx = side * S.NACELLE_X
    ax = lambda y: (cx, y, NA.axis_z(y))
    mb = MB()
    E = F.R5_FAN
    # fan case (front cone from the cap ring, then the case) + three flanges
    cylinder(mb, ax(1.598), ax(1.50), 0.200, 'gear_metal', 32, r_b=E['case_r'])
    cylinder(mb, ax(1.50), ax(1.24), E['case_r'], 'gear_metal', 32)
    for y in (1.46, 1.36, 1.27):
        tube(mb, ax(y + 0.008), ax(y - 0.008), E['case_r'] - 0.004, E['case_r'] + 0.008, 'metal_dark', 32)
    # fan frame cone (bypass splitter -> core) and the HP compressor with stage rings
    cylinder(mb, ax(1.24), ax(1.12), E['case_r'], 'gear_metal', 32, r_b=E['hpc_r'][0])
    cylinder(mb, ax(1.12), ax(0.50), E['hpc_r'][0], 'gear_metal', 28, r_b=E['hpc_r'][1])
    hpc = lambda y: E['hpc_r'][0] + (E['hpc_r'][1] - E['hpc_r'][0]) * (1.12 - y) / 0.62
    for k in range(6):
        y = 1.04 - 0.10 * k
        tube(mb, ax(y + 0.007), ax(y - 0.007), hpc(y) - 0.004, hpc(y) + 0.010, 'metal_dark', 28)
    # annular combustor (heat tint), fuel manifold ring + 12 injectors
    cylinder(mb, ax(0.50), ax(0.44), E['hpc_r'][1], 'heat', 28, r_b=E['comb_r'])
    cylinder(mb, ax(0.44), ax(0.02), E['comb_r'], 'heat', 28)
    ym = 0.40
    tube(mb, ax(ym + 0.008), ax(ym - 0.008), E['comb_r'] + 0.010, E['comb_r'] + 0.022, 'gear_metal', 28)
    for k in range(12):
        a = math.radians(15 + 30 * k)
        c, s = math.cos(a), math.sin(a)
        zc = NA.axis_z(ym)
        cylinder(mb, (cx + c * (E['comb_r'] - 0.003), ym, zc + s * (E['comb_r'] - 0.003)), (cx + c * (E['comb_r'] + 0.012), ym, zc + s * (E['comb_r'] + 0.012)),
                 0.008, 'gear_metal', 8)
    # HP / LP turbine case with flanges, exhaust case to the turbine cap (the plug starts behind it)
    t0, t1 = E['turb_r']
    cylinder(mb, ax(0.02), ax(-0.40), t0, 'heat', 32, r_b=t1)
    tr = lambda y: t0 + (t1 - t0) * (0.02 - y) / 0.42
    for y in (-0.03, -0.20, -0.37):
        tube(mb, ax(y + 0.008), ax(y - 0.008), tr(y) - 0.004, tr(y) + 0.012, 'metal_dark', 32)
    cylinder(mb, ax(-0.40), ax(-1.296), E['exh_r'][0], 'heat', 32, r_b=E['exh_r'][1])
    # accessory gearbox on top (the Jumo gearbox block, same place) + tower shaft down to the fan frame
    zc = NA.axis_z(1.30)
    box(mb, (cx - 0.085, 1.16, zc + 0.240), (cx + 0.085, 1.44, zc + 0.330), 'gear_metal')
    z18 = NA.axis_z(1.18)
    cylinder(mb, (cx, 1.18, z18 + 0.190), (cx, 1.18, z18 + 0.245), 0.018, 'gear_metal', 12)
    # FADEC box on the outboard side of the fan case: as deep as the cowl allows (>= 8 mm air), checked here
    a_out = math.pi if side < 0 else 0.0
    room = min(R5._cowl_r(y, a_out, 0.008) for y in (1.28, 1.34, 1.40, 1.46, 1.50)) - E['case_r']
    depth = max(0.0, min(E['fadec_depth'], room))
    LOG['fadec_depth_m'] = round(depth * S.K, 4)
    LOG['fadec_room_m'] = round(room * S.K, 4)
    if depth >= 0.015:
        x0, x1 = sorted((cx + side * (E['case_r'] - 0.006), cx + side * (E['case_r'] + depth)))
        z1 = NA.axis_z(1.38)
        box(mb, (x0, 1.28, z1 - 0.070), (x1, 1.48, z1 + 0.070), 'metal_dark')
    # two core pipes (fuel / oil) from the fan frame to the combustor casing, low inboard
    for a_deg in (235, 250):
        a = math.radians(a_deg if side < 0 else 180 - a_deg)
        r = E['comb_r'] - 0.002
        p0 = (cx + r * math.cos(a), 1.14, NA.axis_z(1.14) + r * math.sin(a))
        p1 = (cx + r * math.cos(a), 0.45, NA.axis_z(0.45) + r * math.sin(a))
        cylinder(mb, p0, p1, 0.009, 'gear_metal', 8)
    # mounts: fan case -> inner shell (two upper), turbine case -> inner shell (one lower): the Jumo mount law (me262_r5.jumo)
    # mounts: fan case -> inner shell (two upper), turbine case -> inner shell (one lower). The mount end is RAY-CAST onto the built nacelle
    # inner shell (+1 mm into it, so 3 mm under the paint): the analytic Jumo cowl law (me262_r5._cowl_r, an ellipse) is wider than the real
    # cowl section on the upper diagonals ahead of the wing, where the first R5 build poked both upper mounts through the paint (R5_hidden)
    shell = O.get('nacelle_inner_' + ('L' if side < 0 else 'R'))
    sb = BVHTree.FromPolygons([shell.matrix_world @ v.co for v in shell.data.vertices], [list(p.vertices) for p in shell.data.polygons]) if shell else None
    LOG['mounts'] = []
    for a_deg, y, r0 in ((50, 1.36, E['case_r'] - 0.02), (130, 1.36, E['case_r'] - 0.02), (270, -0.20, tr(-0.20) - 0.02)):
        a = math.radians(a_deg)
        dvec = V((math.cos(a), 0.0, math.sin(a)))
        org = V((cx, y, NA.axis_z(y)))
        r1 = R5._cowl_r(y, a, 0.006)
        if sb is not None:
            h = sb.ray_cast(G.P(tuple(org)), dvec, 1.0)
            if h[0] is not None:
                r1 = (h[3] + 0.001) / S.K
        LOG['mounts'].append(round(r1 * S.K, 4))
        p0 = (cx + r0 * math.cos(a), y, NA.axis_z(y) + r0 * math.sin(a))
        p1 = (cx + r1 * math.cos(a), y, NA.axis_z(y) + r1 * math.sin(a))
        cylinder(mb, p0, p1, 0.014, ST, 10)
    return mb


# ================================================================================================= nose bay: gun-pack interface (pre-scale)
def _arc_frame(mb, y, zmin, depth=0.026, w=0.016, off=0.008):
    """open half frame at station y: the inset skin section above zmin only (no member across the nose-wheel well), closed ends."""
    r = FU.body_row(y)
    c = (0.0, r['zw'])
    base = G.dedupe(FU.ring(y))
    o = IN._inset(base, c, off); i = IN._inset(base, c, off + depth)
    keep = [k for k in range(len(o)) if o[k][2] >= zmin and i[k][2] >= zmin]
    n = len(o)
    start = next(k for k in keep if (k - 1) % n not in keep)          # first kept point after a dropped one (the arc is contiguous)
    seq = [(start + j) % n for j in range(n) if (start + j) % n in keep]
    seq = seq[:next((j for j in range(1, len(seq)) if (seq[j] - seq[j - 1]) % n != 1), len(seq))]
    rings = [[(o[k][0], y + w / 2, o[k][2]), (i[k][0], y + w / 2, i[k][2]), (i[k][0], y - w / 2, i[k][2]), (o[k][0], y - w / 2, o[k][2])] for k in seq]
    mb.loft(rings, ST, cap0='ngon', cap1='ngon')
    return len(seq)


def int_fus_nose():
    N = F.R5_NOSE
    mb = MB()
    R5.frame(mb, FU.BREAKS['nose_root'] + S.R5_SETBACK)                # the Me 262 end frame (break rules unchanged)
    LOG['nose_front_frame_pts'] = _arc_frame(mb, N['front_frame_y'], N['front_frame_zmin'])
    y0, y1 = N['tray_y']
    for s in (-1, 1):
        xa, xb = sorted((s * N['tray_x'][0], s * N['tray_x'][1]))
        zb = max(skin_bottom(N['tray_x'][1], yy) for yy in (y0, (y0 + y1) / 2, y1)) + 0.008     # flat floor above the highest belly point
        box(mb, (xa, y0, zb), (xb, y1, zb + 0.012), ST)                                         # tray
        for xr in N['rail_x']:                                                                   # inner / outer rail
            ra, rb = sorted((s * xr, s * (xr + 0.030)))
            box(mb, (ra, y0, zb + 0.012), (rb, y1, zb + 0.040), 'gear_metal')
        xo = N['rail_x'][1]
        for yl in N['latch_y']:                                                                  # latch hooks on the outer rail
            la, lb = sorted((s * (xo - 0.005), s * (xo + 0.035)))
            box(mb, (la, yl - 0.020, zb + 0.040), (lb, yl + 0.020, zb + 0.066), 'metal_dark')
        box(mb, (xa, y0 - 0.025, zb), (xb, y0, N['plate_top']), 'metal_dark')                   # aft connector plate (the old ammo-box front)
        for xc, rc in ((0.20, 0.022), (0.31, 0.018)):                                            # feed / power connectors, facing the pack
            cylinder(mb, (s * xc, y0, N['conn_z']), (s * xc, y0 + 0.045, N['conn_z']), rc, 'gear_metal', 12)
    for k, (x, y, z) in S.MK108_MUZZLES.items():                         # sleeve + quick-disconnect coupler behind each blast tube plug
        cylinder(mb, (x, y - 0.096, z), (x, N['sleeve_back_y'], z), 0.022, 'metal_dark', 12)
        tube(mb, (x, N['sleeve_back_y'] + 0.030, z), (x, N['sleeve_back_y'] - 0.030, z), 0.021, 0.036, 'gear_metal', 14)
    return mb


# ================================================================================================= world-space pieces
def _paint_bvh(names=None):
    vs, fs, ns = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or (names is not None and o.name not in names):
            continue
        mi = [m.name if m else '' for m in o.data.materials]
        if 'me262_skin' not in mi:
            continue
        si = mi.index('me262_skin'); M = o.matrix_world; b = len(vs)
        vs += [M @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            if p.material_index == si:
                fs.append([b + k for k in p.vertices])
    return BVHTree.FromPolygons(vs, fs)


DIRS14 = [V(d).normalized() for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (-1, 1, 1), (1, -1, 1),
                                     (-1, -1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1))]


_ALL = []


def all_bvh():
    """every visible mesh except the internals (int_*, the R5 objects, seam bands): the sky test sees doors, glazing, liners as cover"""
    if not _ALL:
        vs, fs = [], []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.get('fi44_kind') == 'internal' or o.name.startswith(('int_', 'seam_')) or o.hide_render:
                continue
            M = o.matrix_world; b = len(vs)
            vs += [M @ v.co for v in o.data.vertices]; fs += [[b + k for k in p.vertices] for p in o.data.polygons]
        _ALL.append(BVHTree.FromPolygons(vs, fs))
    return _ALL[0]


def inside_depth(bvh, pts):
    """smallest clearance of pts to the paint skin (m), negative if a point is outside. Outside = at least one of 14 rays from the point
    reaches open sky past every visible mesh of the aircraft (internals excluded) (R5 2026-12-20: neither the signed nearest-face test nor ray parity works in the fin, where the
    fuselage top skin runs on inside the fin shell: the volumes overlap)."""
    worst = 9.0
    for p in pts:
        q, n, _, d = bvh.find_nearest(p)
        if q is None:
            return -9.0
        inside = all(all_bvh().ray_cast(p, dv, 50.0)[0] is not None for dv in DIRS14)
        worst = min(worst, d if inside else -d)
    return worst


def _weld(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(o.data); bm.free(); o.data.update()


def sensor_box():
    """heat-sensor / laser head behind the window, on the window axis, shrunk until every vertex is >= R5_CLEAR inside the fus_nose skin."""
    import fi44_hook as HK
    SB_ = F.R5_SENSOR
    win = O['sensor_window']
    Mw = win.matrix_world
    pts = [Mw @ v.co for v in win.data.vertices]
    c = sum(pts, V()) / len(pts)
    d = V(F.SENSOR_DIR).normalized()                    # window normal (forward, down)
    e1 = V((1, 0, 0)); e2 = d.cross(e1).normalized()
    bvh = _paint_bvh({'fus_nose'})
    piv_y = O['gear_nose_leg'].matrix_world.translation.y
    for k in range(40):
        f = 1.0 - 0.025 * k
        bf = HK.Buf()
        back = SB_['back'] * f
        a0 = c - d * SB_['setback']                     # drum front just behind the glass skirt
        a1 = a0 - d * SB_['drum_len'] * f
        bf.tube(a0, a1, SB_['drum_r'] * f, SB_['drum_r'] * f, 16, 'metal_dark', e1, e2)
        bc = a1 - d * (back / 2)
        bf.box(bc, e1 * SB_['box_half'][0] * f, d * (back / 2 + 0.002), e2 * SB_['box_half'][1] * f, 'metal_dark')
        bf.box(bc - d * (back / 2 + 0.010), e1 * 0.030 * f, d * 0.012, e2 * 0.020 * f, 'gear_metal')   # connector block on the back
        dep = inside_depth(bvh, bf.v)
        ymin = min(p.y for p in bf.v)
        if dep >= F.R5_CLEAR and ymin >= piv_y + SB_['ahead_of_pivot']:
            break
    else:
        raise SystemExit(f'[fi44 r5] sensor box does not fit (depth {dep:.4f}, ymin {ymin:.3f}, pivot {piv_y:.3f})')
    o = A.mk('sensor_box', bf.v, bf.f, bf.m, parent=O['fus_nose'], kind='internal')
    _weld(o)
    LOG['sensor_box'] = dict(scale=round(f, 3), min_depth_mm=round(dep * 1000, 1), y_min=round(ymin, 4), nose_pivot_y=round(piv_y, 4))
    return o


def battery_out():
    """delete the two battery slabs the R4 recess left in int_fus_rear: islands whose EVERY vertex lies in the old battery box (+5 mm)."""
    o = O['int_fus_rear']
    zb = (max(skin_bottom(0.15, yy) for yy in (-3.42, -3.30, -3.18)) + 0.008) * S.K
    lo = V((-0.155 * S.K, -3.425 * S.K, (zb / S.K - 0.007) * S.K)); hi = V((0.155 * S.K, -3.175 * S.K, (zb / S.K + 0.240) * S.K))
    lo -= V((0.005, 0.005, 0.005)); hi += V((0.005, 0.005, 0.005))
    M = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen, kill = set(), []
    for v0 in bm.verts:
        if v0.index in seen:
            continue
        isl, st = [], [v0]
        seen.add(v0.index)
        while st:
            v = st.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen:
                    seen.add(w.index); st.append(w)
        if all(lo.x <= (M @ v.co).x <= hi.x and lo.y <= (M @ v.co).y <= hi.y and lo.z <= (M @ v.co).z <= hi.z for v in isl):
            kill.append(isl)
    nv = sum(len(i) for i in kill)
    bmesh.ops.delete(bm, geom=[v for i in kill for v in i], context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update()
    LOG['battery_islands_removed'] = len(kill)
    LOG['battery_verts_removed'] = nv
    return len(kill)


def _loft4(bf, rings):
    """closed loft of 4-point sections (x0 z0, x1 z0, x1 z1, x0 z1 at each station y, stations front to aft), outward faces, two end caps."""
    for a, b in zip(rings, rings[1:]):
        mid = V(tuple(sum(p[i] for p in a + b) / 8 for i in range(3)))
        for j in range(4):
            q = [a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]]
            ctr = sum((V(p) for p in q), V()) / 4
            out = ctr - V((mid.x, ctr.y, mid.z))
            bf.add(q, ST, out)
    bf.add(rings[0], ST, V((0, 1, 0))); bf.add(rings[-1], ST, V((0, -1, 0)))


def hook_beam_and_battery():
    import fi44_hook as HK
    g = HK.geo()
    roof = g['roof']
    B, HB = F.HOOK_BAY, F.R5_HOOK_BEAM
    bvh = HK.skin_bvh()
    xw = B['half_w'] + B['edge_out'] + HB['gap']                 # web inner face, outside the side-wall liner (+ its back face)
    ys = [B['y_front'] + HB['end_in'] - (B['y_front'] - B['y_aft'] - 2 * HB['end_in']) * k / 12 for k in range(13)]
    bf = HK.Buf()
    for s in (-1, 1):
        x0, x1 = sorted((s * xw, s * (xw + HB['web_t'])))
        rings = []
        for y in ys:
            zl = max(HK.belly_z(bvh, x0, y), HK.belly_z(bvh, x1, y)) + HB['above_skin']
            zt = roof(y) + HB['above_roof']
            rings.append([(x0, y, zl), (x1, y, zl), (x1, y, zt), (x0, y, zt)])
        _loft4(bf, rings)                                          # web
        fx0, fx1 = s * (xw + HB['web_t'] / 2) - HB['flange_w'] / 2, s * (xw + HB['web_t'] / 2) + HB['flange_w'] / 2
        _loft4(bf, [[(fx0, y, roof(y) + HB['above_roof']), (fx1, y, roof(y) + HB['above_roof']),          # top flange (T section), one loft
                     (fx1, y, roof(y) + HB['above_roof'] + HB['flange_t']), (fx0, y, roof(y) + HB['above_roof'] + HB['flange_t'])] for y in ys])
    for yc in HB['cross_y']:                                          # cross beams on the roof back, between the webs
        zc = roof(yc) + B['liner_back'] + HB['cross_h'] / 2 + 0.0005
        bf.box(V((0, yc, zc)), V((xw + HB['web_t'], 0, 0)), V((0, HB['cross_w'] / 2, 0)), V((0, 0, HB['cross_h'] / 2)), ST)
    # centring damper lying on the two cross beams
    ya, yb = HB['cross_y']
    za = roof(ya) + B['liner_back'] + HB['cross_h'] + HB['damper_r']; zb_ = roof(yb) + B['liner_back'] + HB['cross_h'] + HB['damper_r']
    pa, pb = V((0, ya, za)), V((0, yb, zb_))
    ax_ = (pb - pa).normalized(); e1 = V((1, 0, 0)); e2 = ax_.cross(e1).normalized()
    pm = pa.lerp(pb, HB['damper_split'])
    bf.tube(pa, pm, HB['damper_r'], HB['damper_r'], 14, 'gear_metal', e1, e2)
    bf.tube(pm, pb, HB['damper_rod_r'], HB['damper_rod_r'], 10, 'gear_metal', e1, e2)
    for p in (pa, pb):                                                # end eyes on the cross beams
        bf.box(p - V((0, 0, HB['damper_r'] / 2)), V((0.018, 0, 0)), V((0, 0.020, 0)), V((0, 0, HB['damper_r'] / 2 + 0.002)), 'metal_dark')
    beam = A.mk('hook_beam', bf.v, bf.f, bf.m, parent=O['fus_rear'], kind='internal')
    _weld(beam)
    # battery on a tray across the web flanges, ahead of the first cross beam (behind the fuel cell)
    BT = F.R5_BATTERY
    y0, y1 = BT['y']
    # tray and battery follow the roof slope (the flange tops), tray edge = the flange outer edge (it rests on both flanges along its length)
    ym = (y0 + y1) / 2
    up = V((0, 0, 1))
    zt = roof(ym) + HB['above_roof'] + HB['flange_t']
    ey = V((0, (y0 - y1) / 2, (roof(y0) - roof(y1)) / 2))
    tray_hw = xw + HB['web_t'] / 2 + HB['flange_w'] / 2
    bb = HK.Buf()
    bb.box(V((0, ym, zt + 0.006)), V((tray_hw, 0, 0)), ey, up * 0.006, ST)
    bb.box(V((0, ym, zt + 0.012 + BT['h'] / 2)), V((min(BT['half_w'], tray_hw - 0.006), 0, 0)), ey * (1 - 0.015 / ey.length), up * (BT['h'] / 2), 'metal_dark')
    e1, e2 = V((1, 0, 0)), V((0, 1, 0))
    for sx in (-0.05, 0.05):
        p0 = V((sx, ym, zt + 0.012 + BT['h'] - 0.002))
        bb.tube(p0, p0 + V((0, 0, 0.036)), 0.016, 0.016, 10, 'gear_metal', e1, e2)
    bat = A.mk('battery', bb.v, bb.f, bb.m, parent=O['fus_rear'], kind='internal')
    _weld(bat)
    LOG['hook_beam'] = dict(web_x=[round(xw, 4), round(xw + HB['web_t'], 4)], y=[round(ys[0], 4), round(ys[-1], 4)], cross_y=list(HB['cross_y']),
                            damper=[[round(c, 4) for c in pa], [round(c, 4) for c in pb]])
    LOG['battery'] = dict(y=list(BT['y']), tray_z=round(zt, 4), top_z=round(zt + 0.012 + BT['h'] + 0.036, 4))
    return beam, bat


def stab_spigot():
    """cross spigot on the stab pivot axis + two bearing housings, inside the fus_tail skin by >= R5_CLEAR (lengths fitted by rays)."""
    import fi44_hook as HK
    SP = F.R5_SPIGOT
    piv = V(O['stab_L_visible'].matrix_world.translation)            # pivot (stab_L_visible origin, design 2.3)
    c = V((0.0, piv.y, piv.z))
    bvh = _paint_bvh({'fus_tail'})
    hw = None
    for sx in (-1, 1):
        h = bvh.ray_cast(c, V((sx, 0, 0)), 1.0)
        if h[0] is None:
            raise SystemExit('[fi44 r5] no fus_tail skin beside the stab pivot')
        hw = min(hw or 9.0, abs(h[0].x))
    e1, e2 = V((0, 1, 0)), V((0, 0, 1))
    for k in range(30):
        f = 1.0 - 0.03 * k
        bf = HK.Buf()
        xe = hw - F.R5_CLEAR - SP['end_air'] - (1.0 - f) * 0.040       # shorter AND thinner each pass (the fin skin tapers toward the ends)
        bf.tube(V((-xe, c.y, c.z)), V((xe, c.y, c.z)), SP['r'] * f, SP['r'] * f, 16, 'gear_metal', e1, e2)
        for sx in (-1, 1):
            bf.tube(V((sx * (xe - SP['bearing_len'] * f), c.y, c.z)), V((sx * xe, c.y, c.z)), SP['bearing_r'] * f, SP['bearing_r'] * f, 16, 'metal_dark', e1, e2)
        # pivot post: a centreline web from the spigot down to the tail-cone floor (the spigot's carry-through, so the pivot does not
        # hang in the fin shell); bottom = the paint skin under the pivot + POST_FLOOR
        hits, q = [], V(c)
        for _ in range(10):                                       # every paint crossing straight down from the pivot; the post stands on the LAST
            hb = bvh.ray_cast(q, V((0, 0, -1)), 2.0)               # one (the tail-cone floor), through the fuselage top skin hidden in the fin
            if hb[0] is None:
                break
            hits.append(hb[0].z); q = hb[0] - V((0, 0, 1e-5))
        zb = (hits[-1] if hits else c.z - 0.3) + SP['post_floor']
        for _ in range(60):                                       # raise the post foot until the whole post stands inside the skin
            pb = HK.Buf()
            pb.box(V((0, c.y, (c.z + zb) / 2)), V((SP['post_half'][0], 0, 0)), V((0, SP['post_half'][1] * f, 0)), V((0, 0, (c.z - zb) / 2)), ST)
            if inside_depth(bvh, pb.v) >= F.R5_CLEAR or zb > c.z - 0.06:
                break
            zb += 0.01
        bf.box(V((0, c.y, (c.z + zb) / 2)), V((SP['post_half'][0], 0, 0)), V((0, SP['post_half'][1] * f, 0)), V((0, 0, (c.z - zb) / 2)), ST)
        post_h = c.z - zb
        dep = inside_depth(bvh, bf.v)
        if dep >= F.R5_CLEAR:
            break
    else:
        raise SystemExit(f'[fi44 r5] spigot does not fit (depth {dep:.4f}; post {inside_depth(bvh, pb.v):.4f} foot z {zb:.3f} pivot z {c.z:.3f} hits {hits})')
    o = A.mk('stab_spigot', bf.v, bf.f, bf.m, parent=O['fus_tail'], kind='internal')
    _weld(o)
    LOG['stab_spigot'] = dict(post_height=round(post_h, 4), pivot=[round(x, 4) for x in c], skin_half_width=round(hw, 4), half_length=round(xe, 4), scale=round(f, 3), min_depth_mm=round(dep * 1000, 1))
    return o


# ================================================================================================= entry
def build(remove):
    """replace / add the R5 internals; returns the contract block (objects {name: [kind, part]}, removed names, log)."""
    gone = []
    objs = {}
    # turbofan cores replace the Jumo cores
    for L in 'LR':
        gone += remove('jumo_' + L)
    mb_ = turbofan(-1)
    tl = G.make_obj('turbofan_L', mb_, R5.mats_of(mb_), merge=None, parent=O['nacelle_L'])
    tr = G.mirror_obj(tl, 'turbofan_R', parent=O['nacelle_R'])
    for o, p in ((tl, 'nacelle_L'), (tr, 'nacelle_R')):
        o['fi44_kind'] = 'internal'; o['fi44_new'] = 1; objs[o.name] = ['internal', p]
    # nose bay: the int_fus_nose object is rebuilt (same name, same part)
    gone_nose = remove('int_fus_nose')
    mb_ = int_fus_nose()
    nn = G.make_obj('int_fus_nose', mb_, R5.mats_of(mb_), merge=None, parent=O['fus_nose'])
    nn['fi44_kind'] = 'internal'; nn['fi44_new'] = 1
    objs['int_fus_nose'] = ['internal', 'fus_nose']
    objs[sensor_box().name] = ['internal', 'fus_nose']
    battery_out()
    beam, bat = hook_beam_and_battery()
    objs[beam.name] = ['internal', 'fus_rear']; objs[bat.name] = ['internal', 'fus_rear']
    objs[stab_spigot().name] = ['internal', 'fus_tail']
    LOG['tris'] = {n: sum(len(p.vertices) - 2 for p in O[n].data.polygons) for n in objs}
    # 2026-12-20 (R5 review): int_fus_rear is rebuilt too (battery_out deletes the two battery slabs: 68 verts on the R5 model)
    rebuilt = (['int_fus_nose'] if gone_nose else []) + (['int_fus_rear'] if LOG.get('battery_verts_removed') else [])
    return dict(objects=objs, removed=gone, rebuilt=rebuilt, log=dict(LOG))
