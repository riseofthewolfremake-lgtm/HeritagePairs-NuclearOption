"""LF-40 round R6: the livery table and the R6 gate rules, numbers only (no bpy, no numpy needed for the table; the gates take plain
lists / dicts). docs/lf40_design.md 9 (liveries), 10 (UI), 15 R6, 16 (check-own-screenshots "tail seam", GA-25X "desert AWFUL").

Used by blender/lf40/lf40_paint.py (the painter), blender/lf40/build_textures_lf40.py (the bake), blender/lf40/check_r6_lf40.py (the
model-side R6 rows), blender/lf40/render_liveries_lf40.py (six-camera compares vs stock) and tools/stub_tests_lf40_r6.py.

Colours are the design 9 hex values, sampled from the stock textures (stock dump study/a6m2/cockpit_liveries_work/stock_liveries,
stock_livery_stats.json kmeans6): FS-12 = fighter1, FS-20 = SmallFighter1, CI-22 = COIN, T/A-30 = trainer, EW-25 = EW1.
"""

KEY = 'LF40'
PREFIX = 'lf40'

# ------------------------------------------------------------------------------------------------ the eight schemes (design 9)
# key: name (= the in-game label, exact), faction, gloss, colours. 'under' = a lower-surface colour with a paint demarcation line
# (fuselage: the smooth line DEMARC below; wings / tail: the lower surface by its smooth normal; gear, doors, pylons: all under).
SCHEMES = {
    'bdf_graycamo': dict(name='BDF Gray Camo', faction='BDF', gloss=0.0, pattern='pixel',
                         pixels=[('#7D7B7C', 0.40), ('#646364', 0.25), ('#4B4D4E', 0.20), ('#373635', 0.15)],
                         pixel_m=0.040, cluster_m=0.13, glare='#2A2929', mark='BDF', serial='0240'),
    # R6 attempt 2 (visual review of 80b5f2b: 'a hard checkerboard'): near-uniform as the stock FS-12 matte gray; +-1.5 % panel tones only
    'bdf_mattegray': dict(name='BDF Matte Gray', faction='BDF', gloss=0.0, pattern='panels', base='#7C7B7B', panel_tone=0.015,
                          glare='#2E2C2B', mark='BDF', serial='0240'),
    'bdf_temperate': dict(name='BDF Temperate Camo', faction='BDF', gloss=0.0, pattern='blotch', base='#7E8381', camo='#374530',
                          cover=0.42, glare='#2B3026', mark='BDF', serial='0240'),
    # R6fix (visual review of f79ada6: 'boxy stair-step blobs in two tones, mostly light grey'): a real HEXAGON lattice laid out on the
    # surface (lf40_paint.hexlat_index: plan view on wings / tail planes, side view on the fin + rudder, one cylindrical unwrap round the
    # fuselage, whole cells decided at the cell centre), 120 mm across flats and three tones in the stock FS-20 shares, all measured from
    # SmallFighter1_skin_BDF_hex_b at its own scale (14.9 mm per texel of the 1024 dump): navy 0.50 / pale blue-grey 0.36 / near-black 0.15
    # of the camo texels, tone medians #273947 / #526669 / #181718; the across-flats pitch 8.0 texels = 0.119 m (pooled lattice fit over 17
    # windows) and 0.119 m on the same-scale render of the stock wing (2.78 mm per pixel). hex_w = across flats (m); blob_m = wavelength of
    # the navy / pale field, black_m of the near-black clusters; fringe / black_cell = weight of the per-cell random term (ragged hexagon
    # fringes, single cells). R6 attempt 2 rules kept: plain lower grey #535556 under DEMARC / on the lower surfaces, base = one colour
    # (navy, the canopy frame colour).
    'bdf_navyhex': dict(name='BDF Navy Hex', faction='BDF', gloss=0.2, pattern='hexlat', base='#273947',
                        tones=[('#273947', 0.50), ('#526669', 0.35), ('#181718', 0.15)], hex_w=0.12, blob_m=1.20, black_m=0.60,
                        fringe=0.10, black_cell=0.20, thresholds=(0.502849, 0.640425),
                        under='#535556', glare='#23292E', mark='BDF', serial='0240'),
    # thresholds (n1 navy / pale, n2 near-black) = lf40_paint.hex_thresholds_aircraft over the camo texels of this model's bake (the FD-32
    # round-2 lesson; thresholds from a 24 m patch gave this aircraft 0.56 / 0.27 / 0.16); check_r6 recomputes them from the bake cache
    # R6 attempt 3 (visual review of c819053: 'a patchwork of similar-sized four-sided tiles'): overlapping random triangles in mixed sizes,
    # painted big to small as the stock FS-20 desert (lf40_paint.shard_index); shard_bands = (circumradius r m, share of grid cells holding
    # a shard, colour weights over `shards`), the base colour = shards[0]; edges antialiased over the texel (lf40_paint.pattern_aa)
    'pala_desertsplinter': dict(name='PALA Desert Splinter', faction='PALA', gloss=0.0, pattern='shards',
                                shards=[('#9B8B7C', 0.42), ('#5D433A', 0.33), ('#6A6661', 0.25)],      # R6 attempt 2: no near-black accent
                                shard_bands=[(1.40, 1.0, (0.10, 0.70, 0.20)), (0.80, 0.9, (0.40, 0.40, 0.20)),
                                             (0.40, 0.55, (0.45, 0.35, 0.20)), (0.20, 0.35, (0.45, 0.35, 0.20))],
                                splinter_w=(0.28, 0.33, 0.30, 0.42),                                  # attempt 2 slab widths (failure path only)
                                under='#707775', glare='#2E2624', mark='PALA', serial='4002'),
    'pala_desertdigital': dict(name='PALA Desert Digital Camo', faction='PALA', gloss=0.0, pattern='pixel',
                               pixels=[('#9C8572', 0.32), ('#907A68', 0.27), ('#836C5E', 0.25), ('#6E5849', 0.16)],
                               pixel_m=0.040, cluster_m=0.12, under='#707775', glare='#30261F', mark='PALA', serial='4002'),
    'pala_matteblack': dict(name='PALA Matte Black', faction='PALA', gloss=0.0, pattern='panels', base='#1C1C1C', alt='#141314',
                            panel_tone=0.04, glare='#101010', stencil='#8F8986', mark='PALA', serial='4002'),
    'pala_navysplinter': dict(name='PALA Navy Splinter', faction='PALA', gloss=0.0, pattern='splinter',
                              shards=[('#30464A', 0.36), ('#8E8E8E', 0.27), ('#5A5A5A', 0.22), ('#4E4F4F', 0.15)],
                              splinter_w=(0.85, 1.00, 0.90, 1.20), glare='#1D2526', mark='PALA', serial='4002'),
}
ORDER = ['bdf_graycamo', 'bdf_mattegray', 'bdf_temperate', 'bdf_navyhex',
         'pala_desertsplinter', 'pala_desertdigital', 'pala_matteblack', 'pala_navysplinter']    # menu order, the default first per faction
DEFAULT = {'BDF': 'bdf_graycamo', 'PALA': 'pala_desertsplinter'}
NAMES = [SCHEMES[k]['name'] for k in ORDER]
SKIN_DEFAULT = 'bdf_graycamo'                            # lf40_skin_b = the BDF default (the material's default texture)

# the stock livery each scheme is judged against (prefab, stock texture in the 1024 dump, the stock livery's in-game name)
STOCK_REF = {
    'bdf_graycamo': ('Fighter1', 'fighter1_skin_digital_gray_b_1024.png', 'BDF Gray Camo (FS-12)'),
    'bdf_mattegray': ('Fighter1', 'fighter1_skin_matte_gray_b_1024.png', 'BDF Matte Gray (FS-12)'),
    'bdf_temperate': ('COIN', 'COIN_skin_camo_temperate_b_1024.png', 'BDF Temperate Camo (CI-22)'),
    'bdf_navyhex': ('SmallFighter1', 'SmallFighter1_skin_BDF_hex_b_1024.png', 'BDF Navy Hex (FS-20)'),
    'pala_desertsplinter': ('SmallFighter1', 'SmallFighter1_skin_PALA_desert_b_1024.png', 'PALA Desert (FS-20)'),
    # the T/A-30 digital desert is not in the 1024 dump; the CI-22 digital desert is the nearest dumped digital desert
    'pala_desertdigital': ('COIN', 'COIN_skin_digital_desert_b_1024.png', 'PALA Desert Camo, digital (CI-22)'),
    'pala_matteblack': ('SmallFighter1', 'SmallFighter1_skin_PALA_black_b_1024.png', 'PALA Matte Black (FS-20)'),
    'pala_navysplinter': ('EW1', 'EW1_livery_navy_pala_b_1024.png', 'PALA Navy Splinter (EW-25)'),
}
STOCK_STATS_TEX = {   # stock_livery_stats.json 'tex' entries the hue rows read (kmeans6)
    'bdf_graycamo': 'fighter1_skin_digital_gray_b', 'bdf_mattegray': 'fighter1_skin_matte_gray_b', 'bdf_temperate': 'COIN_skin_camo_temperate_b',
    'bdf_navyhex': 'SmallFighter1_skin_BDF_hex_b', 'pala_desertsplinter': 'SmallFighter1_skin_PALA_desert_b',
    'pala_desertdigital': 'trainer_skin_digi_desert_b', 'pala_matteblack': 'SmallFighter1_skin_PALA_black_b',
    'pala_navysplinter': 'EW1_livery_navy_pala_b'}

# ------------------------------------------------------------------------------------------------ common markings (design 9 "Common")
LE_BAND = '#3A3D40'          # laser-resistant leading-edge band colour
LE_BAND_W = 0.070            # 60-80 mm along the chord from the LE (wings, stab, fin) and aft of the cowl lip
DIELECTRIC = '#2D3033'       # dielectric panels (spine at the A6M2 mast, belly, fin cap, tip RWR caps)
SPINE_PANEL = dict(y=(-2.45, -2.05), half_w=0.075)        # USER 2026-11-29: where the A6M2 mast stood (MAST_BASE y -1.86, now under the
                                                          # raised canopy's fair-out, which ends at y -2.016): the panel starts just aft of it
BELLY_PANEL = dict(y=(-3.40, -3.00), half_w=0.085)
FIN_CAP_H = 0.090            # top of the fin + rudder
TIP_CAP_W = 0.050            # wing-fold tip end
RED = '#B01E18'
WARN_YELLOW = '#D8A520'      # ejection triangle fill (the stock ejection marking language: red triangle on yellow)
EMBLEM_WING_X = 4.25         # |x| of the wing emblem centre (the fold is at |x| ~4.85: inboard of it)
EMBLEM_WING_CHORD = 0.80     # A6M2 r4c (accepted): emblem width / local chord
EMBLEM_FOLD_CLEAR = 0.04     # emblem edge >= this inboard of the fold line
EMBLEM_FUS = dict(y=-3.15, width=0.72)
SERIAL_H = 0.15              # fin serial height (shrunk until it fits between the strip and the rudder hinge with margins)
SERIAL_MARGIN = 0.045
STRIP_KEEP_OUT = 0.035       # every marking stays this far from a gear-down strip (they are separate objects on the skin)
NOSTEP = dict(text='NO STEP', h=0.045, stroke=0.0075)
WALKWAY = dict(x=(1.22, 1.75), y=(-0.95, -0.50), line=0.025)
RESCUE = dict(y=-0.17, z=0.40, tri=0.11, text_h=0.032)    # ahead of the fuselage strip (y -0.35 .. -1.15)
INTAKE_CHEVRON = dict(y=1.70, w=0.16)
PROP_LINE = dict(y=1.86, w=0.025, z=(-0.30, 0.30))         # red prop warning line, aft of the cowl-lip LE band
EXHAUST_TINT = dict(y=(0.62, 1.00))                        # heat tint aft of the exhaust recesses (EXH_REC_Y 0.98 .. 1.12)
ANTIGLARE = dict(y=(0.22, 0.90), half_w=0.17)              # ahead of the windscreen (ws_front y 0.20), behind the sensor fairings (0.905)

# ------------------------------------------------------------------------------------------------ fuselage paint demarcation (design 15 R6)
# The lower-surface colour of the desert schemes meets the upper colours on the fuselage at z = DEMARC(y): a smooth line, NOT read from
# the profile table (the 2026-11-01 "tail seam" was the line following a profile-table jump). Knots (y, z) through the fuselage side at
# ~30 % height, interpolated with a monotone cubic; it ignores the canopy rise, the intake, the sensor fairings and the hook slot.
DEMARC_KNOTS = [(2.10, -0.20), (1.40, -0.25), (0.60, -0.28), (-0.40, -0.27), (-1.60, -0.24), (-2.80, -0.18), (-4.00, -0.10),
                (-5.20, -0.02), (-6.80, 0.02)]
UNDER_NZ = -0.25             # wings / tail / fillet top: lower surface where the smooth normal's z < this
FILLET_UP_NZ = 0.30          # fuselage / fillet faces facing up more than this are never 'under' (the wing-root fillet top)
DEMARC_STEP_MM = 3.0         # gate: the line's height steps <= 3 mm between 10 mm stations beyond its own slope
CHANGED_ZONES = {            # design 15 R6: the zones whose demarcation / camo edges are sampled (built y ranges)
    'canopy': (-2.10, 0.25), 'nose_intake_sensors': (0.45, 2.00), 'spinner': (1.87, 2.70), 'belly_hook_slot': (-5.60, -4.40),
    'prop_rows': (1.87, 2.70), 'pylons': (-0.70, 0.60)}

# ------------------------------------------------------------------------------------------------ the hook (USER 2026-11-29)
# (rgba, metallic, roughness) as blender/v2 make_materials; Unity LF40Build uses the same colour with smoothness = 1 - roughness
HOOK_ARM = ((0.29, 0.30, 0.31, 1.0), 0.15, 0.45)   # Blender material 'hook': satin dark grey paint, the modern finish (Unity LF40_hook)
HOOK_TIP = ((0.56, 0.57, 0.58, 1.0), 0.85, 0.40)   # Blender 'hook_tip': bare worn steel point, NO yellow (Unity LF40_hook_tip)
R6 = True                                          # R6 model step: hook finish (material swap only, no geometry); False = the R5 model

# ------------------------------------------------------------------------------------------------ modern finishes (R6 attempt 2)
# The visual review of 80b5f2b: the A6M2 materials the LF-40 inherits carry WWII finishes seen from outside on every livery: 'well' = aotake
# teal (gear-door inner faces, wheel wells, flap interiors, hook slot), 'well_dark' (dark aotake), 'interior' = Mitsubishi cockpit green (the
# inner skin seen through every break / open bay), 'ck_dark' (shaded cockpit green), 'spinner' = mirror chrome. Memory rule: no period
# finish on the modern aircraft. Material colour only (no geometry: the atlas and the outline stay); Unity LF40Build uses the same values
# (smoothness = 1 - roughness). (rgba, metallic, roughness) as blender/v2 make_materials.
MODERN = dict(
    well=((0.70, 0.71, 0.72, 1.0), 0.10, 0.55),          # light-grey bay finish (stock gear bays / door insides are white-grey)
    well_dark=((0.26, 0.265, 0.27, 1.0), 0.10, 0.65),    # neutral dark grey (the bay ceiling between the ribs)
    interior=((0.20, 0.205, 0.21, 1.0), 0.10, 0.60),     # neutral dark grey inner skin / primer
    ck_dark=((0.14, 0.145, 0.15, 1.0), 0.10, 0.60),      # neutral dark grey (cockpit lips / plates)
    # R6 attempt 3: the blade texture's composite is sRGB (21, 17, 13) = 0.067 mean; 0.10 was LIGHTER than the blades once rendered in the
    # game's colour space (measured spinner 55 / 43 vs blades 39 / 41; 0.062 / metallic 0.1 still 47 vs 39 head-on): now below the blade
    # albedo with the blades' own shading (metallic 0, roughness 0.7 = Unity LF40_prop smoothness 0.3)
    spinner=((0.050, 0.050, 0.052, 1.0), 0.0, 0.70),     # dark composite, as dark as the blades
)
R6B = True                                          # R6 attempt 2 model step: MODERN finishes (material colours only); False = attempt 1


def period_colour(rgb, metallic=0.0):
    """a WWII finish: aotake / cockpit green (green or teal cast: g exceeds the r / b mean by > 0.03 with saturation > 0.04) or bright chrome
    (metallic > 0.5 and luminance > 0.5)."""
    r, g, b = rgb[:3]
    sat = max(r, g, b) - min(r, g, b)
    green = (g - (r + b) / 2 > 0.03) and sat > 0.04
    teal = (g - r > 0.10) and (b - r > 0.10)
    chrome = metallic > 0.5 and (r + g + b) / 3 > 0.5
    return green or teal or chrome


def modern_ok(mats):
    """mats: {name: (rgba, metallic, roughness)} of the materials seen from outside (well, well_dark, interior, ck_dark, spinner): every one
    present, none a period finish, the spinner dark (luminance <= 0.25: it matches the dark blades)."""
    need = ('well', 'well_dark', 'interior', 'ck_dark', 'spinner')
    if any(n not in mats for n in need):
        return False
    if any(period_colour(mats[n][0], mats[n][1]) for n in need):
        return False
    return sum(mats['spinner'][0][:3]) / 3 <= 0.25


def tone_spread(rgbs):
    """luminance spread (max - min, 0-1) of a scheme's pattern colours."""
    L = [sum(c[:3]) / 3 for c in rgbs]
    return max(L) - min(L) if L else 0.0


def uniform_ok(spread, max_spread=0.03):
    """BDF Matte Gray: the painted pattern is near-uniform (luminance spread of the pattern <= 3 %; the attempt-1 checker #7C7B7B / #696869
    spread 7.3 %)."""
    return spread <= max_spread


SHARD_TOP4_MAX = 0.45          # stock FS-20 desert 0.36-0.38 (three crops of SmallFighter1_skin_PALA_desert_b), attempt-2 quilt 0.81-0.87
SHARD_AREA_FACTOR = 2.0        # median shard-fragment area within 1/2 .. 2 x the stock FS-20's at the same scale
SHARD_SPREAD_MIN = 8.0         # area p90 / p10 of the fragments (mixed sizes; stock 10.6-41)
EDGE_MIXED_MIN = 0.6           # share of camo-edge texel pairs with a blended texel (antialiased edges; a hard texel staircase ~0)


# R6fix: BDF Navy Hex hexagon gates (lf40_paint.hex_stats; the stock measured at run time from the 1024 dump at 14.9 mm per texel, ours
# rendered / resampled at the same 14.9 mm per pixel and put through the same pipeline)
HEX_TEXEL_M = 0.0149           # SmallFighter1 skin: 15.2 m per UV unit / 1024 texels (as STOCK_TEXEL_M of check_r6)
HEX_W_RANGE = (0.06, 0.30)     # across-flats search range (m) of the pooled lattice fit (windows 0.95 m: longer periods fit by chance)
HEX_W_TOL = 0.20               # our across-flats pitch within 20 % of the stock's
HEX_SCORE_MIN = 0.40           # pooled lattice coherence (three edge families 60 deg apart on one period; stock 0.50, random ~0.3)
HEX_SHARE_TOL = 0.08           # each tone's share of the camo within 8 points of the stock's
HEX_TONE_MIN = 0.05            # three tones: each >= 5 %
HEX_F60_MIN = 0.60             # fine-scale edge directions (5 mm per pixel, our pattern only: the 1024 stock dump is too coarse for it)
HEX_DIR_MARGIN = 0.15          # three families 60 deg apart beat two 90 deg apart by >= 0.15 (the boxy attempt 3: the reverse)
STOCK_HEX_SEEDS = ('#25394A', '#5A6C6F', '#1C1C1E', '#5B5B5C', '#505354', '#A2A3A2', '#A28679', '#DDDDDD', '#767A78')   # navy, pale, black, the rest


def hexcam_ok(ours, stock):
    """R6fix: ours / stock = lf40_paint.hex_stats dicts (w_m, score, shares). Hexagon lattice at the stock's pitch, coherent, and three tones
    in the stock's shares."""
    if not ours or ours.get('w_m') is None or not stock or stock.get('w_m') is None:
        return False
    return (abs(ours['w_m'] / stock['w_m'] - 1.0) <= HEX_W_TOL and ours['score'] >= HEX_SCORE_MIN
            and tones_ok(ours['shares'], stock['shares']))


def tones_ok(ours, stock):
    return (len(ours) == 3 and min(ours) >= HEX_TONE_MIN
            and all(abs(a - b) <= HEX_SHARE_TOL for a, b in zip(ours, stock)))


def hexdirs_ok(f60, f90):
    return f60 >= HEX_F60_MIN and f60 - f90 >= HEX_DIR_MARGIN


NAVY_LOWER_TOL = 0.035         # BDF Navy Hex lower grey: absolute RGB distance to #535556 (the upper #5B6263 is 0.051 away)
NAVY_LOWER_SHARE = 0.90


def shards_ok(st, stock_med_area):
    """PALA Desert Splinter (attempt 3): jagged shards in random directions (edge length in the 4 most common of 18 directions <=
    SHARD_TOP4_MAX), fragment sizes at the stock FS-20 scale (median area within SHARD_AREA_FACTOR of the stock's) and mixed (p90 / p10 >=
    SHARD_SPREAD_MIN). st: dict(top4, area_p50, size_spread)."""
    return (st['top4'] <= SHARD_TOP4_MAX and stock_med_area / SHARD_AREA_FACTOR <= st['area_p50'] <= stock_med_area * SHARD_AREA_FACTOR
            and st['size_spread'] >= SHARD_SPREAD_MIN)


def edges_aa_ok(mixed_share):
    return mixed_share >= EDGE_MIXED_MIN


def no_flecks_ok(rgbs, min_lum=0.16):
    """desert / navy splinter: no near-black colour in the pattern (the attempt-1 accent #1F1B1A, luminance 0.11, read as black confetti)."""
    return all(sum(c[:3]) / 3 >= min_lum for c in rgbs)

# ------------------------------------------------------------------------------------------------ R6 gates (numbers in, verdict out)
# seam_jump_share: set after the first full measurement (R6 attempt 1): the residual jumps are 2-4 points at the inboard ends of the left aileron
# and of the elevators in the camo schemes (<= 0.56 % of the facing pairs); the failure paths measure 1.4 % (fin in its own frame) and 50-67 %
# (white island edges)
GATES = dict(reproj_share=0.004, reproj_zone_share=0.010, seam_jump_share=0.006, demarc_agree=0.999, hue_de=0.13, keepout_mm=20.0)


def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rows_ok(table):
    """8 rows, 4 per faction, the exact design names in menu order, none shared, glossiness as designed, every texture its own."""
    keys = list(table)
    if keys != ORDER:
        return False
    if [table[k]['name'] for k in keys] != NAMES:
        return False
    if any(table[k].get('both') for k in keys):
        return False
    facs = [table[k]['faction'] for k in keys]
    if facs.count('BDF') != 4 or facs.count('PALA') != 4 or facs != ['BDF'] * 4 + ['PALA'] * 4:
        return False
    if len({table[k]['texture'] for k in keys}) != 8:
        return False
    return all(abs(float(table[k]['glossiness']) - SCHEMES[k]['gloss']) < 1e-6 for k in keys)


def demarc_z(y):
    """the fuselage demarcation height at built y (monotone cubic through DEMARC_KNOTS; y outside the knots: end value)."""
    ks = sorted(DEMARC_KNOTS)
    xs = [k[0] for k in ks]; zs = [k[1] for k in ks]
    if y <= xs[0]:
        return zs[0]
    if y >= xs[-1]:
        return zs[-1]
    n = len(xs)
    d = [(zs[i + 1] - zs[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):                                   # Fritsch-Carlson limiter (no overshoot)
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
    """worst step (mm) of a sampled line beyond its local slope: |z[i+1] - z[i] - (slope of the neighbours) * dy| over the stations."""
    worst = 0.0
    for i in range(1, len(ys) - 2):
        dy = ys[i + 1] - ys[i]
        s_prev = (zs[i] - zs[i - 1]) / (ys[i] - ys[i - 1])
        s_next = (zs[i + 2] - zs[i + 1]) / (ys[i + 2] - ys[i + 1])
        pred = 0.5 * (s_prev + s_next) * dy
        worst = max(worst, abs((zs[i + 1] - zs[i]) - pred) * 1000.0)
    return worst


def demarc_ok(ys, zs, max_step_mm=DEMARC_STEP_MM):
    return len(ys) >= 4 and line_steps_mm(ys, zs) <= max_step_mm


def reproj_ok(st):
    """display check: share of surface samples whose colour, looked up in the baked texture at the sample's UV, differs from the scheme
    at the sample's own world position (beyond the anti-alias / edge tolerance), overall and per changed zone."""
    if st.get('samples', 0) < 1000:
        return False
    if st['bad'] / st['samples'] > GATES['reproj_share']:
        return False
    return all(z['samples'] >= 50 and z['bad'] / z['samples'] <= GATES['reproj_zone_share'] for z in st['zones'].values())


def seam_ok(st):
    """across part breaks: pairs of samples on two different parts within 6 mm whose displayed colours jump although the scheme says the
    same colour there."""
    if not (st.get('pairs', 0) >= 200 and st['jumps'] / st['pairs'] <= GATES['seam_jump_share']):
        return False
    # per break (part pair with >= 8 compared pairs): at most a third of them jump (a part painted in its own frame jumps along its whole break)
    return all(j <= p / 3.0 for p, j in st.get('breaks', {}).values() if p >= 8)


def demarc_agree_ok(st):
    """baked fuselage-side texels agree with the demarcation rule (under below the line) except within one texel of it."""
    return st.get('texels', 0) >= 1000 and st['agree'] / st['texels'] >= GATES['demarc_agree']


def hue_ok(design_hex, stock_kmeans, de=None):
    """every design colour lies within `de` (RGB Euclidean, 0-1) of one of the stock livery's six kmeans colours."""
    de = GATES['hue_de'] if de is None else de
    sk = [hexc(h) for h, _ in stock_kmeans]
    for h in design_hex:
        c = hexc(h)
        if min(sum((a - b) ** 2 for a, b in zip(c, s)) ** 0.5 for s in sk) > de:
            return False
    return True


def design_colours(key):
    sc = SCHEMES[key]
    out = []
    for f in ('base', 'alt', 'camo', 'patch', 'under', 'accent'):
        if f in sc:
            out.append(sc[f])
    for f in ('pixels', 'shards', 'tones'):
        out += [h for h, _ in sc.get(f, [])]
    return out


def keepout_ok(min_dist_mm):
    """every marking texel stays >= keepout_mm from the gear-down strips."""
    return min_dist_mm >= GATES['keepout_mm']


def hook_ok(mats_by_obj):
    """the tail hook: no yellow material (USER 2026-11-29), a modern arm + a bare tip."""
    m = mats_by_obj.get('tailhook', [])
    return bool(m) and 'hookyellow' not in m and 'hook' in m and 'hook_tip' in m


def status_ok(layout, parts, failure_messages):
    """status layout: one sprite per UnitPart (names equal), every failure indicator named after a real failureMessage."""
    names = [p['name'] for p in layout.get('parts', [])]
    if sorted(names) != sorted(parts) or len(set(names)) != len(names):
        return False
    fi = [f['name'] for f in layout.get('failure_indicators', [])]
    return bool(fi) and all(f in failure_messages for f in fi) and sorted(set(failure_messages)) == sorted(fi)


# attempt-1 scheme rows (80b5f2b), kept ONLY for the failure paths of the attempt-2 gates
# attempt-2 desert row (c819053: three-plus-one slab families = the 'quilt'), kept ONLY for the failure path of shards_ok
ATTEMPT2 = {'pala_desertsplinter': dict(SCHEMES['pala_desertsplinter'], pattern='splinter')}
# attempt-3 Navy Hex row (f79ada6: jittered axis-aligned 3D Voronoi 'hex' 55 mm, fbm patches at the cell centres = boxy two-tone blobs),
# kept ONLY for the failure paths of the R6fix hexagon gates (and as the base of the attempt-1 row below, as it was built in 80b5f2b)
ATTEMPT3 = {'bdf_navyhex': dict(name='BDF Navy Hex', faction='BDF', gloss=0.2, pattern='hex', base='#5B6263', patch='#2B3A45',
                                cover=0.30, hex_m=0.055, under='#535556', glare='#23292E', mark='BDF', serial='0240')}
ATTEMPT1 = {
    'bdf_mattegray': dict(SCHEMES['bdf_mattegray'], alt='#696869', panel='#565352'),
    'pala_desertsplinter': dict(SCHEMES['pala_desertsplinter'], pattern='splinter', accent='#1F1B1A', accent_share=0.07, splinter_w=(0.46, 0.55, 0.50, 0.70)),
    'bdf_navyhex': dict(ATTEMPT3['bdf_navyhex'], base='#595E62', alt='#535556'),
}
for _k in ATTEMPT1:
    if _k == 'bdf_mattegray':
        ATTEMPT1[_k].pop('panel_tone', None)
    if _k == 'bdf_navyhex':
        ATTEMPT1[_k].pop('under', None)
PERIOD_NAMES = ('well', 'well_dark', 'interior', 'ck_dark', 'spinner')


def a6m2_materials(text):
    """the A6M2 MATERIALS rows (blender/a6m2/build_a6m2.py, read as text: the failure path of modern_ok) -> {name: (rgba, metallic, rough)}."""
    import re
    out = {}
    for n in PERIOD_NAMES:
        m = re.search(r"'%s': \(\(([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+)\), ([-\d.]+), ([-\d.]+)\)" % n, text)
        if m:
            v = [float(x) for x in m.groups()]
            out[n] = (tuple(v[:4]), v[4], v[5])
    return out
