"""LF-40 gate verdicts (pure python, no bpy): the pass / fail rules of the model rows, kept apart from the Blender measuring code so
the stubs (tools/stub_tests_lf40_r4.py) run every rule on stub data, normal AND failure paths. The check scripts (check_r3_lf40.py,
check_r4_lf40.py) measure on the built mesh and hand their numbers to these functions.
"""
import math

SEAL_BURY_MIN_MM = 5.0          # R4 step 0: the pylon top stands >= 5 mm inside the skin behind the rake (built PYLON_BURY 15 mm)


def seal_ok(v, bury_min=SEAL_BURY_MIN_MM):
    """R3 'pylon root sealed + symmetric' on one pylon's measure dict (check_r3_lf40.py)."""
    return (v.get('samples', 0) >= 36 and v.get('misses', 1) == 0 and v.get('wall_step_max_mm') is not None and v['wall_step_max_mm'] <= 1.0
            and v.get('mirror_max_mm', 9) <= 1.0 and v.get('normal_mirror_max_deg', 99) <= 10.0
            and v.get('bury_samples', 0) >= 60 and v.get('bury_missing', 1) == 0 and v.get('bury_min_mm') is not None and v['bury_min_mm'] >= bury_min)


# ================================================================================================ R4 canopy gates (design 15 R4 (a)-(g))
def rail_step_ok(steps, limit_mm=2.0):
    """(a) mid-rail height step across the bow pair, every side / layer measured (4 rows), each <= limit."""
    return len(steps) == 4 and all(v['step_mm'] <= limit_mm for v in steps.values())


def rail_cover_ok(cover):
    """(b) per canopy object: 0 rail vertices outside a bow's outer surface, 0 tabs, 0 free rail ends; rails and bows exist."""
    return len(cover) >= 5 and all(v['rail_vertices_outside_bow'] == 0 and v['rail_tabs'] == 0 and not v['free_rail_ends'] for v in cover.values()) \
        and sum(v['rails'] for v in cover.values()) >= 8


def rail_fair_ok(fair, a6m2_sd_mm, spread_mm=0.5):
    """(c) every hood mid rail: 2nd difference per 2 mm <= the A6M2's own, and its height over the glass constant within spread_mm."""
    return len(fair) == 4 and all(v['n'] >= 12 and v['second_diff_mm'] <= a6m2_sd_mm and (v['over_glass_mm'][1] - v['over_glass_mm'][0]) <= spread_mm
                                  for v in fair.values())


def sill_ok(sill, G):
    """(d) both hood sills: no exposed underside, no kink, no end dip (notch), gap within the limit on every ring."""
    return len(sill) == 2 and all(v['exposed_underside_faces'] == 0 and v['kink_deg'] <= G['sill_kink_deg'] and v['kink_near_114_deg'] <= G['sill_kink_deg']
                                  and v['end_dip_mm'] <= G['notch_mm'] and v['gap_max_mm'] is not None and v['gap_max_mm'] <= G['sill_gap_mm'] and v['rings'] >= 40
                                  for v in sill.values())


def end_bow_ok(bows, extra_deg=1.0):
    """(e) each layer's end bow leans no more than the largest lean of the other bows of that layer + extra_deg."""
    for lay in ('canopy_', 'ckcanopy_'):
        mine = {k: v for k, v in bows.items() if k.startswith(lay)}
        end = [v for k, v in mine.items() if k.endswith('bow_rear_end')]
        others = [v['lean_deg'] for k, v in mine.items() if not k.endswith('bow_rear_end')]
        if not end or not others:
            return False
        if max(e['lean_deg'] for e in end) > max(others) + extra_deg:     # every end bow of the layer (hood and rear), not the first found
            return False
    return True


def bow_kink_ok(bows, limit_deg=10.0):
    return len(bows) >= 14 and all(v['kink_deg'] <= limit_deg for v in bows.values())


def glass_in_bows_ok(gvb, margin_mm=1.5):
    return len(gvb) >= 14 and all(v['min_margin_mm'] is not None and v['rays'] > 50 and v['min_margin_mm'] >= margin_mm for v in gvb.values())


def panes_flat_ok(flat, tol_mm=0.5):
    keys = [k for k in flat if not k.endswith('(ruled, plane dev)')]
    return len(keys) == 8 and all(flat[k] <= tol_mm for k in keys)


def slide_ok(sl, clear_mm=5.0):
    """(f) both layers: 0 overlaps at every slide, clearance >= clear_mm once the hood moved 2 cm, the front bow likewise."""
    return set(sl) == {'ext', 'ck'} and all(v['overlapping_pairs'] == 0 and v['min_clear_after_20mm'] >= clear_mm and len(v['steps']) == 24
                                            and min(r[3] for r in v['steps'] if r[0] >= 0.02) >= clear_mm for v in sl.values())


def bow_pair_ok(pair, tol=0.002):
    a, r = pair['hood_aft_bow_y'], pair['rear_front_bow_y']
    return abs(a[0] + 1.3978) <= tol and abs(a[1] + 1.3578) <= tol and abs(r[0] + 1.4438) <= tol and abs(r[1] + 1.4038) <= tol and 3.0 <= pair['gap_mm'] <= 10.0


LEVEL_NOISE_DEG = 0.5


def top_line(rows, chord=0.10):
    """rows = [(y, z built top, z A6M2 apex)] with y descending in 0.025 steps: (max rising slope deg, max slope added to the A6M2 line
    where the built line rises, steepest fall deg)."""
    n = max(1, int(round(chord / 0.025)))
    rise, added, fall = -90.0, 0.0, 90.0
    for i in range(len(rows) - n):
        (y0, z0, a0), (y1, z1, a1) = rows[i], rows[i + n]
        s = math.degrees(math.atan2(z1 - z0, y0 - y1))
        sa = math.degrees(math.atan2(a1 - a0, y0 - y1))
        rise = max(rise, s)
        fall = min(fall, s)
        if s > LEVEL_NOISE_DEG:                 # a built level top reads +-0.1 deg of ray noise: only a real rise counts (R0 rule)
            added = max(added, s - sa)
    return rise, added, fall


# ================================================================================================ R4 cockpit gates
def stick_ok(w, panel_mm=15.0):
    return w.get('poses', 0) == 289 and w['hits_other'] == 0 and w['hits_console_outside_boot'] == 0 and w['hits_seat'] == 0 and w['min_panel_mm'] >= panel_mm


def throttle_ok(t, console_mm=3.0, panel_mm=15.0):
    return t['hits'] == 0 and t['hits_seat'] == 0 and t.get('arm_hits', 1) == 0 and t['min_console_mm'] >= console_mm and t['min_panel_mm'] >= panel_mm and t['grip_travel_m'] is not None \
        and 0.08 <= t['grip_travel_m'] <= 0.16 and -6.0 <= t['console_floor_gap_mm'] <= 0.0


def figure_ok(f):
    return f['visible_clipping'] == 0 and f['outside_airframe_sampled'] == 0


def zfight_pairs(faces, dist=0.0005, ang_deg=1.0):
    """faces = [(object name, [points])]: pairs of faces of DIFFERENT objects that are near-coplanar (normals within ang_deg, either
    facing) and overlap: centroid of one within dist of the other's plane and inside the other's bounding box."""
    def norm(pts):
        n = [0.0, 0.0, 0.0]
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
        L = math.sqrt(sum(c * c for c in n))
        return [c / L for c in n] if L > 1e-12 else None
    F = []
    for name, pts in faces:
        n = norm(pts)
        if n is None:
            continue
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        lo = [min(p[k] for p in pts) for k in range(3)]
        hi = [max(p[k] for p in pts) for k in range(3)]
        F.append((name, n, c, lo, hi))
    bins = {}
    for i, f in enumerate(F):
        key = tuple(int(math.floor(f[2][k] / 0.05)) for k in range(3))
        bins.setdefault(key, []).append(i)
    cos_t = math.cos(math.radians(ang_deg))
    out = []
    for i, (na, n, c, lo, hi) in enumerate(F):
        key = tuple(int(math.floor(c[k] / 0.05)) for k in range(3))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in bins.get((key[0] + dx, key[1] + dy, key[2] + dz), []):
                        if j <= i:
                            continue
                        nb, m, c2, lo2, hi2 = F[j]
                        if nb == na:
                            continue
                        if abs(sum(n[k] * m[k] for k in range(3))) < cos_t:
                            continue
                        if abs(sum((c2[k] - c[k]) * n[k] for k in range(3))) > dist:
                            continue
                        tb = max(1e-4, dist)     # box test padded by the plane distance: a flat face's box has no depth (a 0.3 mm offset fell outside it)
                        if all(lo[k] - tb <= c2[k] <= hi[k] + tb for k in range(3)) or all(lo2[k] - tb <= c[k] <= hi2[k] + tb for k in range(3)):
                            out.append((na, nb, [round(x, 4) for x in c]))
    return out


# ================================================================================================ R4 attempt 2 (visual review of 5c6a53b)
def ws_joint_ok(joints, step_mm=2.0, min_lines=3, min_samples=40):
    """windscreen frame joints (front-pane loop corner B -> quarter-pane top member -> arch at D), both sides and layers: every line across the
    joint (centre and +-30 % of the frame width) is hit by the frame at every 1 mm sample (no gap the light shows through) and its outer
    surface height steps <= step_mm between neighbouring samples (no notch, no proud bar, no exposed end face)."""
    need = {f'{lay}_{j}_{s}' for lay in ('ext', 'ck') for j in ('B', 'D') for s in 'LR'}
    if set(joints) != need:
        return False
    return all(v['lines'] >= min_lines and v['samples'] >= min_samples and v['misses'] == 0 and v['max_step_mm'] is not None
               and v['max_step_mm'] <= step_mm for v in joints.values())


def foot_ok(f):
    """no cockpit vertex stands out beside the glazing: 0 cockpit_* vertices from which a ray up, out-and-up or forward-and-up leaves the
    aircraft without meeting the fuselage, wings or exterior canopy (the attempt-1 wedges at the windscreen foot), over >= 1000 vertices."""
    return f.get('vertices', 0) >= 1000 and f.get('exposed', 1) == 0


def art_ok(a):
    """the stock-art plates (R4B): >= 6 plates, every ck_art face UV inside the unit square and inside its stock rectangle, each plate's
    aspect within 15 % of its art's (no stretched lettering), and no console plate over the throttle slot or the stick boot."""
    return (a.get('plates', 0) >= 6 and a.get('uv_outside', 1) == 0 and a.get('worst_aspect_err', 9) <= 0.15
            and not a.get('over_slot') and not a.get('over_boot'))


# ================================================================================================ R4 attempt 3: stock-art lettering upright
# The way the lettering of each stock-art region faces IN THE ATLAS, measured on the user's export of the stock FS-12 base map
# fighter1_cockpit_b (2048 x 1024; study/lf40/r4c/atlas/<name>.png and <name>_ccw_cw.png, the crop turned both ways): a unit vector in
# image pixels (x right, y DOWN) pointing from the foot of the letters to their tops. Measured data, kept apart from the generator's ART
# rotations, so the gate catches a wrong turn (attempt 2: toggles upside down, fuel / placard / gear sideways - the bounds-only gate passed them).
ART_UP_PX = {
    'antiskid': (-1, 0),   # ANTI-SKID / NAV LIGHT / AUTO-TRIM run bottom to top, letter tops toward image left
    'toggles': (1, 0),     # CONTRAST / BRIGHT / ENHANCE / IR MODE run top to bottom, letter tops toward image right (the opposite turn)
    'gear': (-1, 0),       # GEAR runs bottom to top; turned upright the lever stands vertical with GEAR under it, as in the FS-12
    'master': (0, -1),     # MASTER CAUTION / RDR MODE upright in the atlas
    'fuel': (0, -1),       # FUEL upright in the atlas (portrait panel)
    'placard': (1, 0),     # the certification placard runs top to bottom, letter tops toward image right
}
ART_ROTS = (0, 90, -90, 180)   # 90: the art is shown turned a quarter clockwise from the atlas (atlas up = image -x); -90 counter-clockwise


def art_corners_px(box, rot):
    """the atlas pixel (x, y-down) under the plate's bottom-left, bottom-right, top-right, top-left corner for a signed rotation."""
    x0, y0, x1, y1 = box
    ring = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]          # rot 0: plate bottom = image bottom (y1)
    k = {0: 0, 90: 1, 180: 2, -90: 3}[rot]
    return ring[k:] + ring[:k]


def art_up_px(box, rot):
    """unit vector in atlas pixels from the plate's bottom edge to its top edge (what the plate shows as 'up')."""
    c = art_corners_px(box, rot)
    dx, dy = c[3][0] - c[0][0], c[3][1] - c[0][1]
    n = math.hypot(dx, dy)
    return (dx / n, dy / n)


def art_up_ok(o, min_faces=6):
    """lettering upright on every ck_art face: the face's world 'up' (+z on the panel face, +y = forward on a console top) maps through its
    UVs to the measured atlas up of the region it samples (dot >= 0.9), every face assigned to a region, >= min_faces faces."""
    return o.get('faces', 0) >= min_faces and o.get('unassigned', 1) == 0 and not o.get('wrong')


# ================================================================================================ R5 internals / damage gates (design 11, 15 R5)
R5_TOUCH_MM = 3.0               # every island of an R5 object reaches its part (or a joined island) within this
R5_PLANE_MIN_M = 0.08           # R5 internals stay this far inside their part's break planes (bolts sit on the 0.10 m set-back frames)
R5_SEAT_MM = 20.0               # armour plate to the stock seat / posed figure
R5_HOLE_FRAC = 0.0005           # detached part: back-face-first rays <= 0.05 % of the rays that hit it (A6M2 see-through rule)
R5_STRUCT_BOX_M = 0.05          # no 'structure' piece with all three extents above this (design 11 "no plain structure boxes")
R5_INTERNALS = {                # design 11 "internals behind holes" per part: (material on the part mesh, R5 / R3 object) - at least one each
    'fus_engine': ('engine', 'engine_accessories'), 'fus_center': ('tank', 'armour_seat'), 'fus_rear': (None, 'avionics_rear'),
    'wing_inner_L': ('tank', 'gun30_bay_L'), 'wing_inner_R': ('tank', 'gun30_bay_R')}
R5_GEAR = {'wing_inner_L': ('gear_main_L_strut', 'gear_main_L_wheel', 'slimelight_leg_L', 'slimelight_door_L'),
           'wing_inner_R': ('gear_main_R_strut', 'gear_main_R_wheel', 'slimelight_leg_R', 'slimelight_door_R')}


def r5_internals_ok(inv):
    """inv[part] = dict(mat_faces=N of the named material on the part mesh, obj=True/False, units=..)."""
    return all(p in inv and (R5_INTERNALS[p][0] is None or inv[p]['mat_faces'] > 0) and inv[p]['obj'] for p in R5_INTERNALS) \
        and inv.get('fus_rear', {}).get('units', 0) >= 3 and all(inv.get('bolts', {}).get(k, 0) >= 20 for k in ('bolts_fus_center_fwd', 'bolts_fus_center_aft',
                                                                                                                  'bolts_fus_engine_aft', 'bolts_fus_rear_fwd'))


def r5_joined_ok(j, touch_mm=R5_TOUCH_MM):
    """j[obj] = dict(islands=N, floating=[...], worst_mm=..): every island chained to the part within touch_mm."""
    return len(j) >= 9 and all(v['islands'] > 0 and not v['floating'] and v['worst_mm'] <= touch_mm for v in j.values())


def r5_layers_ok(lay):
    """lay[obj] = dict(faces=N, outside=N vertices not under the outer surface): both back layers built, none outside."""
    return len(lay) == 2 and all(v['faces'] >= 20 and v['outside'] == 0 for v in lay.values())


def r5_overlap_ok(o):
    """o[obj] = number of intersecting triangle pairs with the rest of its part (and the other R5 objects): all 0."""
    return len(o) >= 7 and all(n == 0 for n in o.values())


def r5_inside_ok(ins, plane_min=R5_PLANE_MIN_M):
    """ins[obj] = dict(outside=N vertices whose rays leave the part, plane_min_m=nearest break-plane distance)."""
    return len(ins) >= 7 and all(v['outside'] == 0 and v['plane_min_m'] >= plane_min for v in ins.values())


def r5_seat_ok(s, lim=R5_SEAT_MM, top=None):
    """R5 attempt 2: both plates >= lim from the stock seat and the posed figure, the head plate top in R5_HEAD_TOP (attempt 1 asked for the
    plate top UNDER the sill - the visual review rejected that: it covered the seat bucket only)."""
    lo, hi = top or R5_HEAD_TOP
    return s.get('seat_mm') is not None and s['seat_mm'] >= lim and s.get('figure_mm') is not None and s['figure_mm'] >= lim         and s.get('head_top_z') is not None and lo <= s['head_top_z'] <= hi


# R5 attempt 2 (visual review of e134eb1) -------------------------------------------------------------------------------------------
R5_HEAD_TOP = (0.85, 0.95)      # head plate top z: at the headrest (stock seat top 1.009, posed figure head top 0.901, eye 0.74)
R5_COVER_BANDS = {'shoulders': (0.44, 0.56), 'head': (0.66, 0.90), 'neck': (0.56, 0.66)}   # posed figure bands (eye 0.74 - 0.30 .. figure top)
R5_COVER_HALF_X = 0.20          # figure points within this of the centreline (head +-0.1, shoulders +-0.2)
R5_COVER_SHARE = 0.90           # head and shoulder bands: share of aft rays that meet a plate (the neck band is the deck lip: reported only)
R5_GLASS_MM = 15.0              # armour to every canopy surface, hood at every slide step (the R4 seat-to-glass rule)
R5_POV_SHIFT = 0.15             # eye moved this far sideways (head turned to look back over a shoulder)
R5_POV_SHARE = 0.10             # share of the head plate front face seen from each shoulder view
R5_EXT_SHARE = 0.25             # share seen from outside through the canopy glass, each side
R5_UNIT_MIN_M = 0.06            # an avionics unit: a metal_dark island with all three extents above this
R5_SEAT_GAP_MM = 3.0            # unit underside to its support
R5_SEAT_SHARE = 0.90            # ... over this share of the footprint
R5_UNIT_FILL = 0.93             # volume / bounding box: a chamfered box ~0.99, the attempt-1 superellipsoid (n 5) ~0.87
R5_UNIT_VIS = 0.50              # share of a unit's facing side in plain view from each break
R5_GEN_ASYM_M = 0.020           # the two starter-generators differ by this in at least two of x / length / height


def r5_cover_ok(cov, share=R5_COVER_SHARE):
    """cov[band] = dict(points, covered, share): head and shoulder bands >= share with enough points."""
    return all(cov.get(b, {}).get('points', 0) >= 20 and cov[b]['share'] >= share for b in ('head', 'shoulders'))


def r5_glass_ok(g, lim=R5_GLASS_MM):
    return g.get('fixed_mm', 0) >= lim and g.get('hood_mm', 0) >= lim


def r5_pov_ok(p, share=R5_POV_SHARE, ext=R5_EXT_SHARE):
    return all(p.get(k, {}).get('points', 0) >= 50 and p[k]['share'] >= share for k in ('left_shoulder', 'right_shoulder'))         and all(p.get(k, {}).get('points', 0) >= 50 and p[k]['share'] >= ext for k in ('outside_left', 'outside_right'))


def r5_seated_ok(s, share=R5_SEAT_SHARE):
    """s[unit] = dict(share=footprint share within R5_SEAT_GAP_MM): three units, each >= share."""
    return len(s) >= 3 and all(v['share'] >= share for v in s.values())


def r5_shape_ok(sh, fill=R5_UNIT_FILL):
    return len(sh) >= 3 and all(v['fill'] >= fill for v in sh.values())


def r5_unit_vis_ok(v, share=R5_UNIT_VIS):
    return len(v) >= 3 and all(x.get('fwd', 0) >= share and x.get('aft', 0) >= share for x in v.values())


def r5_gen_asym_ok(m, lim=R5_GEN_ASYM_M):
    return sum(1 for k in ('dx_min', 'dx_max', 'dy_aft', 'dz') if m.get(k, 0) >= lim) >= 2


def r5_gear_ok(gw):
    """gw[part] = dict(children=[names under the part], door_root=..): every leg / wheel / leg + door strip under its wing_inner; inner well doors on the root."""
    return all(all(n in gw.get(p, {}).get('children', []) for n in names) for p, names in R5_GEAR.items()) and gw.get('doors_on_root') is True


def r5_hole_ok(h, frac=R5_HOLE_FRAC):
    """h[group] = dict(rays_hit=N, back_first=N): back-face-first share <= frac for every detached group."""
    return len(h) >= 3 and all(v['rays_hit'] > 1000 and v['back_first'] <= frac * v['rays_hit'] for v in h.values())


def r5_struct_ok(sb, lim=R5_STRUCT_BOX_M):
    """sb[obj] = list of 'structure' island extents (sorted, m): none with all three above lim."""
    return all(not any(min(e) > lim for e in v) for v in sb.values())
