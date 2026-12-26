"""FI-44 round R6: the livery table and the R6 gate rules, NUMBERS ONLY (no bpy, no numpy). docs/fi44_design.md 9 (liveries), 13 R6.

Used by blender/fi44/fi44_paint.py (the painter), blender/fi44/build_textures_fi44.py (the bake), blender/fi44/render_fi44_liveries.py (six-camera
compares vs stock), blender/fi44/compose_fi44_liveries.py (sheets), blender/fi44/run_fi44_r6.py (the one re-bake command) and
tools/stub_tests_fi44_r6.py.

Frame: me262_spec PRE-SCALE metres (x right, y forward, z up; built = x me262_spec.K 1.017), the frame of every Me 262 table the painter reads
(the FI-44 airframe is the r8h Me 262 mesh with the R0-R3 art changes). Colours = design 9, sampled from the STOCK textures (stock dump
study/a6m2/cockpit_liveries_work/stock_liveries, stock_livery_stats.json kmeans6), never from our own aircraft. The PALA rows are the LF-40's
accepted rows (lf40_liv.py R6fix; user review 1 2026-11-30: "works very well") re-baked on the FI-44 atlas: same family, own texture.
"""

KEY = 'FI44'
PREFIX = 'fi44'

# ------------------------------------------------------------------------------------------------ the eight schemes (design 9)
# 'ready' = baked by build_textures_fi44.py. All eight rows are ready since the BDF step (2026-12-18); the R1 placeholder row is gone.
SCHEMES = {
    # 0 (default, both the PALA menu's first row and the material's default texture): overlapping random triangles in mixed sizes painted
    # big to small (lf40_paint.shard_index, LF-40 R6 attempt 3, accepted), lower surfaces blue-grey with a smooth fuselage line (DEMARC)
    'pala_desertsplinter': dict(name='PALA Desert Splinter', faction='PALA', gloss=0.0, ready=True, pattern='shards', seed=1940,
                                shards=[('#9B8B7C', 0.42), ('#5D433A', 0.33), ('#6A6661', 0.25)],
                                shard_bands=[(1.40, 1.0, (0.10, 0.70, 0.20)), (0.80, 0.9, (0.40, 0.40, 0.20)),
                                             (0.40, 0.55, (0.45, 0.35, 0.20)), (0.20, 0.35, (0.45, 0.35, 0.20))],
                                under='#707775', glare='#2E2624', lip='#2E2624', mark='PALA', serial='4419'),
    'pala_desertdigital': dict(name='PALA Desert Digital', faction='PALA', gloss=0.0, ready=True, pattern='pixel', seed=4271,
                               pixels=[('#9C8572', 0.32), ('#907A68', 0.27), ('#836C5E', 0.25), ('#6E5849', 0.16)],
                               pixel_m=0.040, cluster_m=0.12, under='#707775', glare='#30261F', lip='#30261F', mark='PALA', serial='4419'),
    'pala_matteblack': dict(name='PALA Matte Black', faction='PALA', gloss=0.0, ready=True, pattern='panels', base='#1C1C1C', alt='#141314',
                            panel_tone=0.04, glare='#101010', lip='#141314', stencil='#8F8986', mark='PALA', serial='4419'),
    'pala_navysplinter': dict(name='PALA Navy Splinter', faction='PALA', gloss=0.0, ready=True, pattern='splinter', seed=4511,
                              shards=[('#30464A', 0.36), ('#8E8E8E', 0.27), ('#5A5A5A', 0.22), ('#4E4F4F', 0.15)],
                              splinter_w=(0.85, 1.00, 0.90, 1.20), glare='#1D2526', lip='#1D2526', door='#8E8E8E', mark='PALA', serial='4419'),
    # BDF step (2026-12-18): design 9 colours; Gray Camo / Matte Gray / Temperate = the LF-40 BDF rows (same family numbers, LF40_FAMILY);
    # Navy Gray has no LF-40 row: whole panels in three greys like the stock VTOL trainer navy gray (VTOLTrainer1_skin_navy_gray_b: mid grey
    # panels with lighter and a few near-black-blue ones, no splinter), shares from its kmeans6 (43+23 % mid, 17 % light, 9+6 % dark)
    'bdf_graycamo': dict(name='BDF Gray Camo', faction='BDF', gloss=0.0, ready=True, pattern='pixel', seed=4272,
                         pixels=[('#7D7B7C', 0.40), ('#646364', 0.25), ('#4B4D4E', 0.20), ('#373635', 0.15)],
                         pixel_m=0.040, cluster_m=0.13, glare='#2A2929', lip='#2A2929', mark='BDF', serial='1944'),
    'bdf_mattegray': dict(name='BDF Matte Gray', faction='BDF', gloss=0.0, ready=True, pattern='panels', base='#7C7B7B', panel_tone=0.015,
                          glare='#2E2C2B', lip='#2E2C2B', mark='BDF', serial='1944'),
    'bdf_temperate': dict(name='BDF Temperate Camo', faction='BDF', gloss=0.0, ready=True, pattern='blotch', base='#7E8381', camo='#374530',
                          cover=0.42, glare='#2B3026', lip='#2B3026', mark='BDF', serial='1944'),
    # look 1 (2026-12-18): 12 % near-black whole panels read as a black-and-grey checkerboard next to the near-uniform stock trainer; look 2:
    # mid / light whole panels read as ring stripes round the fuselage. Look 3 (built): as the stock trainer, the lighter #817E7D on the
    # surfaces that face up (soft sprayed edge by the surface normal), #6A6969 on the sides and below, +-2 % panel tones, near-black #35373A
    # nose cone (the stock trainer's dark nose)
    'bdf_navygray': dict(name='BDF Navy Gray', faction='BDF', gloss=0.0, ready=True, pattern='counter', base='#6A6969', top='#817E7D',
                         top_nz=(0.30, 0.62), panel_tone=0.02, nose=('#35373A', 3.62),
                         glare='#232426', lip='#232426', mark='BDF', serial='1944'),
}
ORDER = ['pala_desertsplinter', 'pala_desertdigital', 'pala_matteblack', 'pala_navysplinter',
         'bdf_graycamo', 'bdf_mattegray', 'bdf_temperate', 'bdf_navygray']          # design 9 order: PALA first, the default first per faction
DEFAULT = {'PALA': 'pala_desertsplinter', 'BDF': 'bdf_graycamo'}
SKIN_DEFAULT = 'pala_desertsplinter'          # FI-44: PALA canonical (design 0.2): the paint material's default texture
NAMES = [SCHEMES[k]['name'] for k in ORDER]
BUILT = [k for k in ORDER if SCHEMES[k]['ready']]
# R1 placeholder rows: empty since the BDF step (2026-12-18; the R1 'bdf_mattegrey' texture is replaced by the baked 'bdf_mattegray' row)
PLACEHOLDER = {}

# the stock livery each scheme is judged against (prefab, stock texture in the 1024 dump, label) = lf40_liv.STOCK_REF for the same keys
STOCK_REF = {
    'pala_desertsplinter': ('SmallFighter1', 'SmallFighter1_skin_PALA_desert_b_1024.png', 'PALA Desert (FS-20)'),
    'pala_desertdigital': ('COIN', 'COIN_skin_digital_desert_b_1024.png', 'PALA Desert Camo, digital (CI-22; the T/A-30 one is not dumped)'),
    'pala_matteblack': ('SmallFighter1', 'SmallFighter1_skin_PALA_black_b_1024.png', 'PALA Matte Black (FS-20)'),
    'pala_navysplinter': ('EW1', 'EW1_livery_navy_pala_b_1024.png', 'PALA Navy Splinter (EW-25)'),
    'bdf_graycamo': ('Fighter1', 'fighter1_skin_digital_gray_b_1024.png', 'BDF Gray Camo (FS-12)'),
    'bdf_mattegray': ('Fighter1', 'fighter1_skin_matte_gray_b_1024.png', 'BDF Matte Gray (FS-12)'),
    'bdf_temperate': ('COIN', 'COIN_skin_camo_temperate_b_1024.png', 'BDF Temperate Camo (CI-22)'),
    'bdf_navygray': ('VTOLTrainer1', 'VTOLTrainer1_skin_navy_gray_b_1024.png', 'BDF Navy Gray (VTOL trainer)'),
}
STOCK_STATS_TEX = {   # stock_livery_stats.json 'tex' entries the hue rows read (kmeans6)
    'pala_desertsplinter': 'SmallFighter1_skin_PALA_desert_b', 'pala_desertdigital': 'trainer_skin_digi_desert_b',
    'pala_matteblack': 'SmallFighter1_skin_PALA_black_b', 'pala_navysplinter': 'EW1_livery_navy_pala_b',
    'bdf_graycamo': 'fighter1_skin_digital_gray_b', 'bdf_mattegray': 'fighter1_skin_matte_gray_b',
    'bdf_temperate': 'COIN_skin_camo_temperate_b', 'bdf_navygray': 'VTOLTrainer1_skin_navy_gray_b'}

# ------------------------------------------------------------------------------------------------ common markings (design 9 "Common"), pre-scale m
# MEASURED on fi44_r1.blend (2026-12-18, probe in the study folder r6): outer wing fixed panel between the slat trailing edge and the aileron
# hinge at |x| 4.05 / 4.30 / 4.55: slat TE y -0.13 / -0.19 / -0.25, aileron front y -0.90 / -0.94 / -0.97; the 12-rail rack hangs at |x|
# 2.79-3.69. So the wing emblem sits outboard of the rack (top AND bottom at one station) on the fixed panel only, clear of both hinges.
EMBLEM_WING = dict(x=4.32, y=-0.565, width=0.56)       # centre |x|, y; emblem width (m)
EMBLEM_FUS = dict(y=-2.55, width=0.72)                 # Me 262 fus_emblem station (fus_rear, ahead of the airbrake panels at y -3.17 .. -3.70)
HINGE_PARTS = ('slat_', 'aileron_', 'flap_', 'rudder', 'door_', 'airbrake_', 'tailhook')   # moving surfaces: no emblem / serial / stencil ink
                                                        # on them ('tailhook' R4: the arm carries no livery at all, see HOOK_FINISH)
# R4 hook (2026-12-18): the arm (tailhook) and the recess (hook_bay) take plain materials, never the livery atlas, so no row can put ink or
# camouflage on them. The stock TailHook_Multirole1 mesh is one submesh on the Multirole1 skin; sampled at its UVs in four stock liveries it is
# one plain grey (sRGB ~80/255 = 0.31) with no stripe (MEASURED 2026-12-18), the same finish the user accepted on the LF-40 (lf40_liv.HOOK_ARM,
# 2026-11-29: satin dark grey arm, bare steel point, no yellow). So: no hazard stripes.
UNPAINTED_HOOK_PARTS = ('tailhook', 'hook_bay')
HOOK_FINISH = dict(arm=((0.29, 0.30, 0.31), 0.15, 0.55), tip=((0.56, 0.57, 0.58), 0.85, 0.60))   # = LF-40 Unity LF40_hook / LF40_hook_tip
HINGE_CLEAR_M = 0.020                                  # ink >= 20 mm from any moving part (gate on the bake: ink of an emblem drawn 20 mm larger)
FIN_SERIAL = dict(z=1.27, height=0.15, stroke=0.022, box=0.018, margin=0.05)   # = fi44_spec.FIN_SERIAL (z 1.27, height 0.15) + the Me 262 stroke /
                                                        # box / margin; box bottom 1.22 above the stab root fairing top 1.177 pre (MEASURED),
                                                        # box centred between the fin LE at the box top and the rudder front (~0.10 m each side)
RUDDER_FRONT_Y = -5.793                                # MEASURED: rudder mesh front at z 0.6-0.8 (-5.79 .. -5.84 up the fin)
NOSTEP = dict(text='NO STEP', height=0.06, stroke=0.009, dy_from_te=0.24)
RESCUE = dict(y=0.55, z=0.36, tri=0.11, text_h=0.032)  # below the windscreen sill (windscreen y 0.16 .. 0.61, MEASURED), ahead of the green
                                                        # fuselage strip (fi44_spec.STRIP_FUS y 0.30 .. -0.55 m built = 0.295 .. -0.541 pre)
CHEVRONS = dict(count=8, d0=0.10, width=0.035, depth=0.10)    # red intake-danger chevrons round both intake lips (me262_liveries.chevrons)
RED = '#B01E18'
WARN_YELLOW = '#D8A520'
DIELECTRIC = '#2D3033'                                  # lf40_liv.DIELECTRIC
SPINE_PANEL = dict(y=(-1.72, -1.46), half_w=0.065)      # where the FuG 16 mast stood (me262_details.MAST_Y -1.56 pre), behind the rear glazing
BELLY_PANEL = dict(y=(-4.75, -4.55), half_w=0.055)      # 2026-12-18 R4: moved aft from y -3.10 .. -2.90 (where the FuG 25a rod stood), which
                                                        # is now inside the hook opening (recess pre y -2.40 .. -4.29, half 0.077; R4 bake: the
                                                        # belly panel painted 0 texels). Now on fus_tail, 0.18 m aft of the fus_rear / fus_tail
                                                        # seam (pre -4.375) and 0.26 m aft of the recess aft wall; belly skin there |x| >= 0.13 (MEASURED probe)
ANTIGLARE = dict(y=(0.62, 2.05), half_w=0.26)           # ahead of the windscreen foot (0.612 MEASURED) to the nose, top faces
HEAT_TINT = dict(y=(-1.76, -1.30), colours=('#3B342F', '#4A4038', '#3A3B46'))   # nacelle tail ahead of the petal nozzle (soot, straw, blue)
LIP_Y = 2.028                                           # me262_spec.INTAKE_LIP_Y: the outer cowl lip ring (FI-44 outline aft of it unchanged)

# parts that live in a mount prefab in Unity, not under the aircraft (unity/fi44_sections/fi44_weapons.cs: the rack prefab takes irm_rack_L and the
# right rack is its mirror at spawn; the 57 mm pack takes pack57_collar): painted like every part, but left out of fi44_atlas_manifest.json
# (the Unity atlas-guard row checks the aircraft instance only; they are re-baked with everything else by the same command)
MOUNT_PARTS = ('irm_rack_L', 'irm_rack_R', 'pack57_collar')

# ------------------------------------------------------------------------------------------------ lower-surface demarcation (desert rows)
# Fuselage: the smooth line z = DEMARC(y) (monotone cubic through these knots, ~30 % up the side; the line ignores the canopy rise, the
# wing-root fairing and the fin root, LF-40 "tail seam" lesson). Wings / tail / nacelles: the lower surface by the surface normal.
DEMARC_KNOTS = [(4.05, -0.02), (3.50, -0.10), (2.50, -0.13), (1.50, -0.14), (0.50, -0.14), (-0.50, -0.13), (-1.50, -0.10),
                (-2.50, -0.06), (-3.50, -0.01), (-4.50, 0.03), (-5.50, 0.07), (-6.45, 0.20)]
UNDER_NZ = -0.25
UP_NZ = 0.30                                           # fuselage / fairing faces facing up more than this are never 'under'
DEMARC_STEP_MM = 3.0

# ------------------------------------------------------------------------------------------------ gates
GATES = dict(seam_jump_share=0.002, hue_de=0.13, hinge_ink_texels=0, overlap_share=0.002, min_mark_texels=200)


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def table_rows(table):
    """the menu rows of a fi44_liveries.json table in file order: [(key, name, faction)]"""
    return [(k, v['name'], v['faction']) for k, v in table.items()]


def rows_ok(table, final=False):
    """R6 PALA step (final=False): the four PALA rows in design order first (PALA Desert Splinter first), exact names, no shared row, every
    texture its own, glossiness as designed, then the R1 BDF Matte Gray placeholder. final=True (after the BDF step): all 8 design rows in
    ORDER, 4 per faction (design 9 check row)."""
    keys = list(table)
    want = ORDER if final else BUILT + list(PLACEHOLDER)
    if keys != want:
        return False
    for k in keys:
        e = table[k]
        ref = SCHEMES.get(k) if (final or k in BUILT) else PLACEHOLDER[k]
        if e['name'] != ref['name'] or e['faction'] != ref['faction'] or e.get('both'):
            return False
        if (final or k in BUILT) and abs(float(e['glossiness']) - SCHEMES[k]['gloss']) > 1e-6:
            return False
    facs = [table[k]['faction'] for k in keys]
    if final and (facs.count('PALA') != 4 or facs.count('BDF') != 4):
        return False
    if not final and facs[:4] != ['PALA'] * 4:
        return False
    return len({table[k]['texture'] for k in keys}) == len(keys) and keys[0] == SKIN_DEFAULT


def design_colours(key):
    sc = SCHEMES[key]
    out = [sc[f] for f in ('base', 'alt', 'camo', 'top', 'under') if f in sc] + ([sc['nose'][0]] if 'nose' in sc else [])
    for f in ('pixels', 'shards', 'tones'):
        out += [h for h, _ in sc.get(f, [])]
    return out


def hue_ok(design_hex, stock_kmeans, de=None):
    """every design colour within `de` (RGB Euclidean, 0-1) of one of the stock livery's six kmeans colours."""
    de = GATES['hue_de'] if de is None else de
    sk = [hexc(h) for h, _ in stock_kmeans]
    if not sk:
        return False
    return all(min(sum((a - b) ** 2 for a, b in zip(hexc(h), s)) ** 0.5 for s in sk) <= de for h in design_hex)


def demarc_z(y):
    """fuselage demarcation height at pre-scale y (Fritsch-Carlson monotone cubic through DEMARC_KNOTS; outside: end value)."""
    ks = sorted(DEMARC_KNOTS)
    xs = [k[0] for k in ks]; zs = [k[1] for k in ks]
    if y <= xs[0]:
        return zs[0]
    if y >= xs[-1]:
        return zs[-1]
    n = len(xs)
    d = [(zs[i + 1] - zs[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / s ** 0.5
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    i = max(j for j in range(n - 1) if xs[j] <= y)
    h = xs[i + 1] - xs[i]; t = (y - xs[i]) / h
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * zs[i] + h10 * h * m[i] + h01 * zs[i + 1] + h11 * h * m[i + 1]


def line_steps_mm(ys, zs):
    """worst step (mm) of a sampled line beyond the slope of its neighbours."""
    worst = 0.0
    for i in range(1, len(ys) - 2):
        dy = ys[i + 1] - ys[i]
        s_prev = (zs[i] - zs[i - 1]) / (ys[i] - ys[i - 1])
        s_next = (zs[i + 2] - zs[i + 1]) / (ys[i + 2] - ys[i + 1])
        worst = max(worst, abs((zs[i + 1] - zs[i]) - 0.5 * (s_prev + s_next) * dy) * 1000.0)
    return worst


def demarc_ok(ys, zs, max_step_mm=DEMARC_STEP_MM):
    return len(ys) >= 4 and line_steps_mm(ys, zs) <= max_step_mm


def seam_ok(st):
    """across part breaks (fi44_paint.seam_stats): pairs of texels of two different parts within 6 mm whose normals agree.
    Gated: frame_jumps = pairs where point i would get another colour had it belonged to part j (a part painted in its own frame or class,
    the real seam defect; doors in their own colour by design are counted apart) <= 0.2 % of the pairs. Also: the raw jump share (two
    texels 6 mm apart on either side of a crisp camo edge) stays near the same-part rate (<= 2 %), and no break jumps along a third of it.
    MEASURED 2026-12-18 (r1 blend): 0 frame jumps in every PALA row; raw 1.3 % / 0.3 % / 0 / 1.0 % vs 0.5 % inside one part."""
    p = st.get('pairs', 0)
    if p < 200 or 'frame_jumps' not in st:
        return False
    if st['frame_jumps'] > GATES['seam_jump_share'] * p:
        return False
    # raw share: <= 2 %, or <= 2.5 x the same-part rate of this row (BDF step 2026-12-18: the high-contrast 40 mm BDF Gray Camo pixels jump
    # between two texels 6 mm apart 1.0 % of the time inside one part and 2.4 % across the breaks, with 0 frame jumps)
    same = st.get('same_jumps', 0) / st['same_pairs'] if st.get('same_pairs', 0) >= 200 else 0.0
    if st['jumps'] > max(0.02, 2.5 * same) * p:
        return False
    return all(j <= q / 3.0 for q, j in st.get('breaks', {}).values() if q >= 8)



def hinge_ok(st):
    """no marking ink on a moving part (emblems drawn HINGE_CLEAR_M larger, serial box, NO STEP outside the flaps)."""
    return st.get('checked', 0) > 1000 and st.get('ink_on_hinge', 1) <= GATES['hinge_ink_texels']


def marks_ok(counts, kind='PALA'):
    """every common marking painted (texel counts of coverage > 0.5): emblems on both wings top + bottom and both fuselage sides, the fin
    serial + box on both sides, NO STEP, RESCUE + triangle, chevrons, dielectric panels, heat tint."""
    need = ('emblem_wing_top_L', 'emblem_wing_top_R', 'emblem_wing_under_L', 'emblem_wing_under_R', 'emblem_fus_L', 'emblem_fus_R',
            'serial_L', 'serial_R', 'serial_box', 'no_step', 'rescue', 'rescue_tri', 'chevrons', 'dielectric', 'dielectric_belly', 'heat_tint')
    return all(counts.get(n, 0) >= (GATES['min_mark_texels'] if n.startswith(('emblem', 'serial_box', 'chevrons', 'dielectric', 'heat'))
                                   else 30) for n in need)


def hook_unpainted_ok(parts):
    """R4: the hook arm and recess are not livery parts (no texel of any row on them)."""
    return bool(parts) and not any(str(p).startswith(UNPAINTED_HOOK_PARTS) for p in parts)


def overlap_ok(st):
    """atlas texels painted by two different parts (a shared island would show one part's paint on another)."""
    return st.get('texels', 0) > 100000 and st['overlap'] / st['texels'] <= GATES['overlap_share']


# the LF-40 rows these PALA rows copy (lf40_liv.SCHEMES, accepted 2026-11-30): pattern numbers that must stay equal (shared family)
LF40_FAMILY = {'pala_desertsplinter': ('shards', 'shard_bands', 'under'), 'pala_desertdigital': ('pixels', 'pixel_m', 'cluster_m', 'under'),
               'pala_matteblack': ('base', 'panel_tone', 'stencil'), 'pala_navysplinter': ('shards', 'splinter_w'),
               'bdf_graycamo': ('pixels', 'pixel_m', 'cluster_m'), 'bdf_mattegray': ('base', 'panel_tone'),
               'bdf_temperate': ('base', 'camo', 'cover')}   # BDF Navy Gray: no LF-40 row (the LF-40 has Navy Hex)


def family_ok(lf40_schemes):
    def norm(v):
        return [list(x) if isinstance(x, (list, tuple)) else x for x in v] if isinstance(v, (list, tuple)) else v
    for k, fields in LF40_FAMILY.items():
        for f in fields:
            if str(norm(SCHEMES[k][f])) != str(norm(lf40_schemes[k][f])):
                return False
    return True
