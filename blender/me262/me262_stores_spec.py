"""Me 262 round R8 stores: NUMBERS ONLY (plain Python; read by build_me262_stores.py in Blender, by the texture / icon tools, by the
flight-model fit tools/flightmodel/me262_r8_rockets.py and by tools/stub_tests_me262_r8.py; ME262Build.cs repeats the game numbers and the
stub keeps the two equal).

History: docs/me262_r8_history.md (its source list names where the study copies are). Mechanics: docs/me262_r8_mechanics.md.
FACT = a cited source gives it. INF = our inference or a game-balance choice; each is marked.

Frames: every store is built in its OWN local frame (Blender: x right, y nose, z up; metres, real size, no airframe scale K). The rockets'
origin is the middle of their length (as the R4M of ME262Build.R4MMesh: Missile linecasts from transform.position); a bomb's origin is its
suspension lug on the axis; the pylon's origin is its top centre = the hardpoint on the skin.
"""

# =============================================================================== rockets (one 'Rockets' slot, three options)
# the R4M motor is common to all three (FACT [1, 2, 4, 5]): ME262Build R4MThrust / R4MBurn / R4MFuel
MOTOR = dict(thrust=2250.0, burn=0.8, fuel=0.815, dia=0.055, fin_span=0.242, fin_chord=0.11, fins=8)

ROCKETS = {
    # R4M Orkan (unchanged; numbers here only for the sheet and the fit tool; the game object stays ME262Build.R4MMesh)
    'r4m': dict(label='R4M Orkan', mass=3.85, length=0.812, head_dia=0.055, fin_area=0.0107, per_rack=12),
    # Panzerblitz 2 (user: "R4HL 88mm"): R4M motor + complete 8.8 cm Panzerschreck shaped-charge head, ballistic cap, sleeve to 55 mm.
    # mass 5.0 kg / 380 m/s: USAF Historical Study 193 (Mix) p. 78 (FACT [5]); length 0.96 m INF (not found; 0.95-1.0 m in the history doc);
    # 6 per rack INF (88 mm heads do not fit side by side on rails 71 mm apart: six symmetric rails, see rail_indices); fin_area INF: drag scaled with the
    # frontal area of the 88 mm head (R4M 0.0107 x (88 / 55)^2 x 0.9 for the ballistic cap ~ 0.024)
    'pb2': dict(label='Panzerblitz 2', mass=5.0, length=0.96, head_dia=0.088, fin_area=0.024, per_rack=6),
    # Panzerblitz 3 (user: "R4HL 55mm"): R4M with its 55 mm head made a shaped charge; prototypes only. 4.0 kg / 480 m/s (FACT [5]);
    # length 0.85 INF (a pointed ballistic cap ahead of the 55 mm charge); fin_area = R4M (same calibre)
    'pb3': dict(label='Panzerblitz 3', mass=4.0, length=0.85, head_dia=0.055, fin_area=0.0107, per_rack=12),
}
RACK_KG = 21.0                      # the wooden Heber rack without rockets (me262_spec.R4M_STORE: 67 = 12 x 3.85 + 21)
PB2_RAIL_SHIFT = 0.32               # INF: the PB 2 sits 0.32 m further forward on its rail so the whole 88 mm head + sleeve (radius > the
                                    # 25.5 mm hanger reach) is ahead of the hanger blocks AND the head is ahead of the board's front lip
                                    # (r8a review fix 8: at 0.12 the head ran 18 mm into the hanger blocks); rack_clearance() proves it
# the R4M rack board + hanger blocks (ME262Build R4MRackMesh numbers, hardpoint frame: z up, y forward; rails at RAIL_Z)
RACK = dict(rail_z=-0.12, hanger=0.02, bottom=-0.040, top=0.045, fore=0.40, aft=0.45, strip_half=0.25, rail_span=0.78)

# rocket shapes, distances from the NOSE (m) -> radius (m). Smooth body of revolution; 'mat' names the material of each segment.
PROFILES = {
    'r4m': [  # ME262Build.R4MMesh: 0.13 m ogive, then the cylinder (warhead / motor joint at 0.30 m on the icon)
        ('head', [(0.000, 0.000), (0.022, 0.0084), (0.043, 0.0153), (0.065, 0.0206), (0.087, 0.0244), (0.108, 0.0267), (0.130, 0.0275),
                  (0.300, 0.0275)]),
        ('motor', [(0.300, 0.0275), (0.800, 0.0275), (0.812, 0.0230), (0.812, 0.0)]),
    ],
    'pb2': [  # thin pointed sheet-metal ballistic cap, a 2.5 mm seam STEP onto the 88 mm head (r8a review fix 7), a painted stencil band,
              # rear taper, sleeve collar onto the 55 mm motor
        ('cap', [(0.000, 0.000), (0.010, 0.0035), (0.040, 0.0125), (0.080, 0.0230), (0.120, 0.0312), (0.160, 0.0372), (0.200, 0.0408),
                 (0.215, 0.0415)]),
        ('head', [(0.215, 0.0415), (0.215, 0.0440), (0.272, 0.0440)]),
        ('stencil', [(0.272, 0.0440), (0.287, 0.0440)]),
        ('head2', [(0.287, 0.0440), (0.330, 0.0440), (0.370, 0.0400), (0.400, 0.0320)]),
        ('sleeve', [(0.400, 0.0320), (0.415, 0.0305), (0.450, 0.0300), (0.452, 0.0275)]),
        ('motor', [(0.452, 0.0275), (0.948, 0.0275), (0.960, 0.0230), (0.960, 0.0)]),
    ],
    'pb3': [  # pointed ballistic cap over the 55 mm shaped charge (stand-off), a joint band, then the R4M motor
        ('cap', [(0.000, 0.000), (0.010, 0.0045), (0.060, 0.0130), (0.120, 0.0205), (0.170, 0.0255), (0.200, 0.0275), (0.206, 0.0275)]),
        ('band', [(0.206, 0.0275), (0.214, 0.0275)]),      # r8a review fix 9: 8 mm, flush (painted), off-white; r8a had a 16 mm ring standing 1.5 mm off
        ('head', [(0.214, 0.0275), (0.335, 0.0275)]),
        ('motor', [(0.335, 0.0275), (0.838, 0.0275), (0.850, 0.0230), (0.850, 0.0)]),
    ],
}

# =============================================================================== bombs (one 'Bombs' slot, two options, one per nose pylon)
# FACT [14-17] (history doc 3): overall 1.64 m, body dia 368 mm, tail span 508 mm, 250 kg; SC body 1.173 m / tail 635 mm, SD body 0.874 m
# (its 970 mm tail overlaps the body). Fill SC 125-130 kg, SD 79 kg. Colours: SC field grey + "yellow stripes on the tail" [16], SD dark
# green + "tail cone is striped with red and blue" [17] (both re-read 12-11; neither gives a count or a layout). Layout (r8a review fix
# 4): the usual Luftwaffe practice, short lengthwise stripes on the tail cone between the fins, nothing on the body, no ring (INF: the
# count, length and shades). lug = suspension lug from the nose, INF (near the centre of mass).
BOMBS = {
    'sc250': dict(label='SC 250', mass=250.0, length=1.64, dia=0.368, body=1.173, tail=0.635, tail_span=0.508, lug=0.62, fill=127.0,
                  stencil='SC 250', base=(0.40, 0.42, 0.37), stripes=[(0.86, 0.70, 0.14)]),
    'sd250': dict(label='SD 250', mass=250.0, length=1.64, dia=0.368, body=0.874, tail=0.97, tail_span=0.508, lug=0.52, fill=79.0,
                  stencil='SD 250', base=(0.22, 0.27, 0.19), stripes=[(0.72, 0.10, 0.08), (0.14, 0.25, 0.62)]),
}
# r8a review fix 6: smooth bodies of revolution made from a few shape numbers (no hand point lists): an elliptical nose (round tip, no flat),
# the cylinder, a smooth boat-tail, a 3 mm seam step and the sheet tail cone, ONE shell (r8a: separate body and cone shells met in a
# polygonal intersection). Distances from the nose (m). INF: nose / taper lengths read from the history-doc drawings, not measured.
BOMB_SHAPE = {
    'sc250': dict(nose=0.30, cyl_end=0.86, body=1.173, r_body_end=0.118, cone_end_r=0.048),
    'sd250': dict(nose=0.25, cyl_end=0.62, body=0.874, r_body_end=0.125, cone_end_r=0.048),
}


def bomb_profile(key, n_nose=18, n_tail=10, n_cone=8):
    """[(from nose, radius)] of the whole bomb shell (nose tip r 0 ... tail end r 0)."""
    import math
    b = BOMBS[key]; sh = BOMB_SHAPE[key]; R = b['dia'] / 2.0; Lb = b['length']
    out = []
    for i in range(n_nose + 1):                      # elliptical nose, cosine spacing (dense at the tip)
        t = 0.5 - 0.5 * math.cos(math.pi * i / n_nose)
        d = sh['nose'] * t
        out.append((round(d, 5), round(R * math.sqrt(max(0.0, 1.0 - (1.0 - t) ** 2)), 5)))
    out.append((sh['cyl_end'], R))
    for i in range(1, n_tail + 1):                   # boat-tail: smoothstep from R to r_body_end
        t = i / n_tail; d = sh['cyl_end'] + (sh['body'] - sh['cyl_end']) * t
        e = t * t * (3 - 2 * t) * 0.6 + t * 0.4
        out.append((round(d, 5), round(R + (sh['r_body_end'] - R) * e, 5)))
    rs = sh['r_body_end'] - 0.003                    # the tail-cone seam: a 3 mm step in, then the straight cone
    out.append((round(sh['body'] + 0.002, 5), round(rs, 5)))
    for i in range(1, n_cone + 1):
        t = i / n_cone; d = sh['body'] + 0.002 + (Lb - sh['body'] - 0.002) * t
        out.append((round(d, 5), round(rs + (sh['cone_end_r'] - rs) * t, 5)))
    out.append((Lb, 0.0))
    return out


def bomb_radius_at(key, d):
    p = bomb_profile(key)
    for (d0, r0), (d1, r1) in zip(p, p[1:]):
        if d0 <= d <= d1 and d1 > d0:
            return r0 + (r1 - r0) * (d - d0) / (d1 - d0)
    return 0.0


FINS = {            # four fins at 45 deg (X): root (nose-side d, aft d), tip (nose-side d, aft d), tip radius = tail_span / 2
    'sc250': dict(root=(1.18, 1.64), tip=(1.32, 1.64), thick=0.0035),    # r8c review fix 6: 3.5 mm sheet with a rolled (half-round) edge
    'sd250': dict(root=(1.08, 1.64), tip=(1.24, 1.64), thick=0.0035),
}
# r8a review fixes 3 + 5: flat sheet-steel strut strips (STRUT_W wide along the bomb, 3 mm thick) in the BODY colour, tying each pair of
# fins together: SC 250 a square of strips between the fins at 0.60 of the tip radius near the trailing edge (cross-bracing); SD 250 the
# 'box-type' struts [17]: a square of strips joining the fin tips at the trailing edge. d = strip centre from the nose.
# r8e (2026-12-12, art review item 4): the SD 250 box strut read as a hairline from below at 28 mm; it is 40 mm wide now ('w'; INF), its centre
# moved 3 mm aft so the strip stays on the fin tips (1.595-1.635 of 1.64 m). The SC 250 strips keep STRUT_W.
# r8e-art fix 3 (2026-12-12, art review of r8e): from below the 40 mm box strut still read as a plain fin tail (dark green on dark green). The SD 250
# strips now use a darker shade of the body colour ('tone' x the body RGB; plain patch u 0.75-1.0, v > 0.92 of the bomb texture, STRUT_UV),
# so the box outline reads against the fins. INF (period photos show the struts in the body paint; a darker shade of it = dirtier bare bar steel
# edges, a readability choice). No mass, no shape change.
STRUTS = {'sc250': dict(rad=0.60, d=1.585), 'sd250': dict(rad=1.0, d=1.615, w=0.040, tone=0.35)}
STRUT_UV = (0.875, 0.96)                       # the darker strut patch of the bomb texture (only drawn for a bomb whose STRUTS entry has 'tone')
STRUT_W = 0.028
STRUT_T = 0.004                               # r8c review fix 6: strut strips 4 mm with rolled edges (r8b 3 mm flat slabs)
FUZE = {'sc250': 0.70, 'sd250': 0.12}     # transverse fuze pocket (from the nose) [14, 15]: SC in the side, SD in the nose
TEX = dict(size=1024, body_v=0.90)          # bomb texture: v 0 (tail end) .. 0.90 (nose) along the length; v > 0.92 = plain patches
# r8c review fix 5: small condensed DIN-style stencil (r8b: a 58 mm letter, 1.6 x too wide on the bomb). Letter heights and the data line are
# INF (period bombs carry the type and short data lines in small black stencil; no source here gives sizes). Data line = the filling code:
# 'Fp. 60/40' (Fuellpulver 60/40, TNT / ammonium nitrate, the usual SC fill) and 'Fp. 02' (TNT) for the SD 250; both INF.
STENCIL = dict(main_mm=34.0, data_mm=16.0, line_gap_mm=6.0, data={'sc250': 'Fp. 60/40', 'sd250': 'Fp. 02'})
STRIPES = dict(width=0.020, from_cone=0.05, length=0.17)   # m: tail-cone stripes (width as an arc at the cone start, start behind the seam, length)

# game numbers (ME262Build.cs repeats them; the stub keeps them equal)
BOMB_GAME = {
    # stock PAB-250 scale (bomb_250_1: 250 kg, pierce 350, yield 200, fuze 0) for the thin-walled SC 250 (INF: the stock law blast ~0.8 x mass)
    'sc250': dict(yield_=200.0, pierce=350.0, fuse_delay=0.0, arm_delay=1.0, anti_surface=0.5, armor_tier=7.0),
    # thick-walled SD 250: less blast (yield 200 x 79 / 130 ~ 120), semi-armour-piercing (a 20 ms delay: Missile.PenetrateObject moves it
    # inside the struck part only if pierce >= that part's pierceArmor, then it bursts) INF. Pierce 1000 (r8a 900, code review fix 2): the
    # stock MBT1 hull is 950, so at 900 it burst on the surface of an MBT1; 1000 goes inside both stock MBT hulls (950 / 600), not the
    # MBT1 turret (1450).
    'sd250': dict(yield_=120.0, pierce=1000.0, fuse_delay=0.02, arm_delay=1.0, anti_surface=0.45, armor_tier=8.0),
}
# the faired 'Wikinger-Schiff' / ETC pylon.
# r8c (review of r8b, fixes 1-4): narrow deep fairing, crutch line on the bomb's top, livery paint (stock ColorableMount), hook slot, short
# square screw braces with square pads on the case (history doc 3c).
# r8e (2026-12-12, art review of r8c + the r8b game test: "FIX", the pylon read as a plain pale slab / a straight-sided bathtub; INF throughout,
# no dimensioned drawing; FACT [10] only that the AWM pylon is a light-grey aluminium "lozenge" pylon):
#  - shape: a streamlined BOAT-shaped fairing, top_len 1.30 m along the belly. ONE keel (crutch line) for both bombs = the stretch where BOTH
#    bombs are at full width (pylon_keel(): the SD 250 cylinder, which lies inside the SC 250's), so it is one rack shape as in service; ahead of
#    and behind it a short raked, tapered BOW (bow_len) and a longer STERN (stern_len): in profile the lower edge rises from the keel to the belly
#    (depth fraction 1 - a t - (1 - a) t^2: blends from the keel, meets the skin at a rake of ~30-35 deg), in plan the width tapers to a fine
#    point (1 - t^plan_exp); the flanks bulge slightly (flank_bulge) and flare to the chine (chine_half_w);
#  - outline (review item 1): a dark SEAM band (seam_band high, groove seam deep) where the fillet meets the fairing = the attach line to the
#    belly; a CHINE (chine_h below the top, forced sharp) where the flank breaks into a chamfer toward the crutch = the tone break in light;
#    the rounded crutch corners in the dark r8_steel = a dark line along the bomb contact and up the bow / stern edges; a row of attach
#    screws (screw_pitch, hex heads) just under the seam band on both flanks;
#  - braces (review item 2): each arm starts in a root fitting on the flank (a boss plate root_plate, 2 bolts, a round boss) at brace_root_up
#    above the keel, no free end; arm, nut, screw and pad as r8c;
#  - still TWO materials (slot 0 the airframe paint, slot 1 r8_steel): the built C# row demands exactly that (ME262Build 'pylon livery').
# r8e-art (2026-12-12, art review of r8e, fixes 1 + 2):
#  - fix 2: the 0.24 m bow tip was 76 mm AHEAD of the SD 250 nose tip (measured from these numbers: keel fore end 0.356 + 0.24 = 0.596 vs the
#    SD 250 nose at lug 0.52; the r8e note said ~40 mm). bow_len 0.24 -> 0.14: the tip is at 0.496, 24 mm behind the SD 250 nose tip and
#    124 mm behind the SC 250's; from below every bow section is inside the bomb's nose outline (stub row). The pylon is 1.20 m long now.
#  - fix 1: smooth flank shading. The skin under the pylon is a least-squares smooth surface fitted to the ray-cast grid (the bilinear grid
#    put a kink every 40 mm along and 20 mm across, i.e. shading bands and blobs on the flank and fillet); paint / steel boundaries and the
#    chine are marked sharp (split normals), and a Weighted Normal modifier (face area, keep sharp) sets the fairing's normals.
#    skin_fit = the polynomial degrees (across, along); skin_fit_tol = the largest fit residual accepted (m).
#    FACT found while doing fix 1 (renders with shadows off + a dump of the corner normals: flank normals within 1 deg of the face normals):
#    the vertical band and the soft dark spot on the flank were NOT normals. They were the belly's panel line / fastener / AO content of
#    the atlas, which the r8c 'unfolded' UVs smeared down the flank (and in the game the paint material also carries the belly's normal
#    map and AO on those UVs). The dark blobs on the fillet above the seam were the cast shadows of the brace root fittings (gone with
#    shadows off; real geometry, left as they are). So the fairing now samples ONE clean texel of the belly paint under the pylon
#    (uv_mode 'clean_point': the candidate with the least line / normal-map / AO / livery variation in a uv_window-texel window), i.e. a
#    plain coat of the livery's underside colour; 'unfold' = the r8c mapping.
# depth + keel_gap keep lug_below = 0.346 m (r8b), so the bomb hangs where it did: stations, CoM unchanged.
PYLON = dict(depth=0.159, keel_gap=0.003, sink=0.012, half_w=0.041, chine_half_w=0.0415, crutch_half_w=0.026, corner_r=0.010, fillet_w=0.016,
             fillet_h=0.030, seam=0.0015, seam_band=0.009, chine_h=0.140, flank_bulge=0.0015, core_tol=0.012, kg=25.0, uv_unfold=0.5,
             top_len=1.20, bow_len=0.14, stern_len=0.54, skin_fit=(2, 5), skin_fit_tol=0.004, uv_mode='clean_point', uv_window=15, bow_a=0.60, stern_a=0.20, plan_exp=1.8,
             screw_pitch=0.065, screw_r=0.0035, screw_below_seam=0.007,
             slot=dict(len=0.075, width=0.034, proud=0.0015, h=0.040), brace_deg=30.0, brace_bar=0.016, brace_root_up=0.075,
             root_plate=dict(len=0.046, h=0.034, t=0.005, boss_r=0.013, boss_h=0.008, bolt_r=0.0045),
             brace_inset=0.03, pad_w=0.032, pad_t=0.006, nut_r=0.011,
             # fallback colour (R8PylonSkin off) = RLM 76 (the JG 7 underside, me262_schemes lw_jg7 rlm76 #B2C2C0; sRGB, as Unity reads Color)
             colour=(0.698, 0.761, 0.753), steel=(0.30, 0.31, 0.30))


def pylon_core(key):
    """(fore, aft) local y (lug = 0, + = forward) where THIS bomb is within core_tol of its full radius"""
    b = BOMBS[key]; R = b['dia'] / 2.0; ys = []
    n = 400
    for i in range(n + 1):
        d = b['length'] * i / n
        if bomb_radius_at(key, d) >= R - PYLON['core_tol']:
            ys.append(b['lug'] - d)
    return (round(max(ys), 4), round(min(ys), 4))


def pylon_keel():
    """r8e: (fore, aft) of the ONE keel / crutch line of the rack = where every bomb it carries is at full width (the intersection of the cores)"""
    cs = [pylon_core(k) for k in BOMBS]
    return (min(c[0] for c in cs), max(c[1] for c in cs))


def pylon_extent(key=None):
    """(fore tip, aft tip) local y of the whole pylon (r8e: the same for both bombs)"""
    f, a = pylon_keel()
    return (round(f + PYLON['bow_len'], 4), round(a - PYLON['stern_len'], 4))


def pylon_depth_frac(t, a):
    """lower-edge depth fraction of the bow / stern at t (0 keel end .. 1 tip): 1 - a t - (1 - a) t^2"""
    return max(0.0, 1.0 - a * t - (1.0 - a) * t * t)


def pylon_plan_frac(t):
    return max(0.0, 1.0 - t ** PYLON['plan_exp'])


def brace_ys(key=None):
    """local y of the two brace pairs: brace_inset inside each end of the keel"""
    f, a = pylon_keel()
    return (round(a + PYLON['brace_inset'], 4), round(f - PYLON['brace_inset'], 4))


# bomb stations under the forward fuselage (FACT [10, 12]: two pylons side by side under the nose, ahead of the main-gear doors;
# exact place INF): built-model Blender coordinates of the lug (x, y); the pylon top follows the skin (measured by ray at build time)
STATIONS = dict(x=0.27, y=1.30)
BOMB_MOUNT = dict(drag=0.08, empty_drag=0.03)   # mechanics 5: CdA ~0.04 m^2 per bomb + pylon (INF)

# =============================================================================== materials (Blender renders and Unity share these)
MATERIALS = {
    'r8_motor': dict(rgb=(0.26, 0.28, 0.22), metal=0.30, smooth=0.35),     # = ME262Build 'ME262_r4m' (the R4M body colour)
    # r8a review fix 7: period dark olive on the Panzerschreck head (as the RPzB rounds), a darker cap, a dull yellow stencil band (INF shades).
    # All rgb are sRGB (Unity: Material.SetColor in a linear project); the Blender tools convert them to linear (r8a did not: every plain
    # colour rendered too light, e.g. the PB 2 head as 'cream').
    'r8_head_pb2': dict(rgb=(0.29, 0.31, 0.22), metal=0.20, smooth=0.35),
    'r8_cap_pb2': dict(rgb=(0.17, 0.18, 0.14), metal=0.35, smooth=0.40),
    'r8_stencil_pb2': dict(rgb=(0.62, 0.55, 0.30), metal=0.10, smooth=0.30),
    'r8_head_pb3': dict(rgb=(0.20, 0.21, 0.20), metal=0.25, smooth=0.35),  # INF: dark grey HL head
    'r8_band_pb3': dict(rgb=(0.56, 0.55, 0.48), metal=0.10, smooth=0.30),  # INF: dull off-white painted band at the cap joint (tells the HL round apart)
    'r8_fin': dict(rgb=(0.26, 0.28, 0.22), metal=0.30, smooth=0.35),
    'r8_pylon': dict(rgb=PYLON['colour'], metal=0.30, smooth=0.40),       # R8PylonSkin off: RLM 76 (FACT [10]: light grey pylon; RLM 76 INF)
    # r8c review fix 4: the fairing's material in the store file; ME262Build maps it to the airframe paint (ME262_paint, livery atlas UVs)
    # when R8PylonSkin is on, else to the plain r8_pylon colour above (rgb = that fallback)
    'r8_pylon_skin': dict(rgb=PYLON['colour'], metal=0.30, smooth=0.40, airframe_paint=True),
    'r8_steel': dict(rgb=PYLON['steel'], metal=0.55, smooth=0.35),         # r8c: dark metal grey braces / slot (r8b 0.16 read as black)
    'r8_sc250': dict(rgb=BOMBS['sc250']['base'], metal=0.20, smooth=0.30, texture='me262_store_sc250'),
    'r8_sd250': dict(rgb=BOMBS['sd250']['base'], metal=0.20, smooth=0.30, texture='me262_store_sd250'),
}
SEG_MAT = {('pb2', 'cap'): 'r8_cap_pb2', ('pb2', 'head'): 'r8_head_pb2', ('pb2', 'stencil'): 'r8_stencil_pb2', ('pb2', 'head2'): 'r8_head_pb2',
           ('pb2', 'sleeve'): 'r8_motor', ('pb2', 'motor'): 'r8_motor',
           ('pb3', 'cap'): 'r8_head_pb3', ('pb3', 'band'): 'r8_band_pb3', ('pb3', 'head'): 'r8_head_pb3', ('pb3', 'motor'): 'r8_motor',
           ('r4m', 'head'): 'r8_motor', ('r4m', 'motor'): 'r8_motor'}

# mesh budget (triangles, after bevel + triangulation): the stub and the generator both check it
TRI_BUDGET = dict(rocket=4000, bomb=9000, pylon=7500)   # pylon 3000 -> 4500 (r8b) -> 7500 (r8e: boat fairing, seam / chine / crutch bands, 40 screws, 4 root fittings)


def rocket_burnout_dv(key, ve=None):
    """ideal burnout speed gain (rocket equation, no drag / gravity) for the common R4M motor."""
    import math
    m = ROCKETS[key]['mass']
    ve = MOTOR['thrust'] * MOTOR['burn'] / MOTOR['fuel'] if ve is None else ve
    return ve * math.log(m / (m - MOTOR['fuel']))


def rail_indices(key):
    """which of the 12 rack rails carry a rocket: mirror-symmetric about the rack centre, because ONE rack prefab serves both wings
    (PB 2: 0, 2, 4 | 7, 9, 11; the r8a build's CHECK row caught the first 'every second rail' 0..10 layout as lopsided)"""
    per = ROCKETS[key]['per_rack']; step = 12 // per
    half = [k * step for k in range(per // 2)]
    return sorted(set(half) | {11 - i for i in half})


def rack_mass(key):
    r = ROCKETS[key]
    return round(r['per_rack'] * r['mass'] + RACK_KG, 3)


def bomb_mount_mass(key):
    return BOMBS[key]['mass'] + PYLON['kg']


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def lug_below(key):
    """hardpoint (pylon top) -> bomb axis at the lug: keel depth + keel gap + body radius"""
    return round(PYLON['depth'] + PYLON['keel_gap'] + BOMBS[key]['dia'] / 2.0, 5)


def rocket_radius_at(key, d):
    """outer radius of a rocket's body of revolution at d from its nose (max over coincident segment points)"""
    best = 0.0
    for _, prof in PROFILES[key]:
        for (d0, r0), (d1, r1) in zip(prof, prof[1:]):
            if d0 <= d <= d1:
                best = max(best, r0 if d1 == d0 else r0 + (r1 - r0) * (d - d0) / (d1 - d0), r1 if d1 == d0 else 0.0)
    return best


def rack_clearance(key, shift=None):
    """smallest gap (m) between a rocket hanging on its rail and the rack's hanger blocks / board (hardpoint frame, z up, y fwd).
    The rocket axis is (bottom - hanger - 27.5 mm) below; a hanger block reaches down to the motor top (axis + 25.5 mm) over
    rail_z +- strip_half; the board bottom is 'bottom' over rail_z - aft .. rail_z + fore. Negative = the body runs into the rack."""
    R = RACK; r = ROCKETS[key]; Lr = r['length']
    sh = (PB2_RAIL_SHIFT if key == 'pb2' else 0.0) if shift is None else shift
    axis = R['bottom'] - R['hanger'] - MOTOR['dia'] / 2.0
    nose_y = R['rail_z'] + sh + Lr / 2.0
    strip_low = axis + MOTOR['dia'] / 2.0 - 0.002
    gap = 9.0
    n = 400
    for i in range(n + 1):
        d = Lr * i / n; y = nose_y - d; rr = rocket_radius_at(key, d)
        top = axis + rr
        if abs(y - R['rail_z']) <= R['strip_half'] and rr > MOTOR['dia'] / 2.0 + 1e-6:
            gap = min(gap, strip_low - top)
        if R['rail_z'] - R['aft'] <= y <= R['rail_z'] + R['fore']:
            gap = min(gap, R['bottom'] - top)
    return gap
