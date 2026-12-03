"""LF-40 Zero spec patch (rounds R1 skeleton, R2 nose, R3 wings / gear / stores): what the LF-40 changes on top of the A6M2 r8o spec (docs/lf40_design.md 0.1, 3, 7).

The A6M2 generator is never edited (hash lock tools/lf40_a6m2_lock.json). blender/lf40/build_lf40.py imports build_a6m2 (which imports
a6m2_spec / a6m2_parts fresh), then calls apply(sys.modules['a6m2_spec']) to patch the spec IN MEMORY, then builds. Pure python (no bpy)
so the stubs can import it.

R1 changes only what the skeleton needs:
  * the part masses of design 3.2 (keys = the BUILD-TIME object names: the root part is still called 'A6M2' and the aft prop row 'prop'
    until build_lf40.rename_pass; prop_fwd = the second row);
  * the fuel tanks of design 7 (700 L Jet-A = 560 kg: root 150, wing_inner 2 x 205);
  * the second (front) prop row as a PLACEHOLDER: the A6M2 blades mirrored (handed for turnDirection -1) 0.23 m ahead of the aft row
    on a small hub; R2 builds the real split spinner and both rows (design 3.4);
  * empties for the two turbines, their exhaust points and the three sensors (design 3.3);
  * the radio mast + wire removed (design 3.5); hook, hook slot, gear, wing, canopy, cockpit stay the A6M2's (the canopy and cockpit are
    R1 PLACEHOLDERS: R4 builds the canopy as new geometry around the R0 stations and the glass cockpit).
"""

KEY = 'LF40'
ROOT_BUILD = 'A6M2'                 # the root part's name inside the A6M2 pipeline (renamed to KEY at the end)

# design 3.2 masses (kg); the Unity CHECK rule decides the CoM (27-30 % MAC), not real weights. R1 tuning: the design-3.2 start (root 300,
# fus_engine 840, wing_inner 200) gave 32.0 % MAC (the turbines are lighter than the Sakae, design 3.2 warned); armour / battery / avionics
# mass moved forward as the design says (never friction): root 300 -> 240, wing_inner 200 -> 190, fus_engine 840 -> 920 (total unchanged)
MASSES = {
    'A6M2': 240, 'fus_engine': 920, 'prop': 85, 'prop_fwd': 85, 'fus_rear': 50, 'fus_tail': 40, 'fin': 12, 'rudder': 8,
    'wing_inner_L': 190, 'wing_inner_R': 190, 'wing_mid_L': 65, 'wing_mid_R': 65, 'wing_tip_L': 14, 'wing_tip_R': 14,
    'wing_fold_L': 12, 'wing_fold_R': 12, 'aileron_L': 12, 'aileron_R': 12, 'flap_L': 8, 'flap_R': 8,
    'stab_L': 12, 'stab_R': 12, 'elevator_L': 5, 'elevator_R': 5,
}
FUEL_ROOT_KG, FUEL_WING_KG = 150.0, 205.0          # 700 L Jet-A at 0.80 = 560 kg
FUEL_PARTS = [('fuel_fus', FUEL_ROOT_KG, 'A6M2'), ('fuel_wing_L', FUEL_WING_KG, 'wing_inner_L'), ('fuel_wing_R', FUEL_WING_KG, 'wing_inner_R')]
MESH_OF = {'A6M2': ['fus_center', 'wing_C', 'fillet_L', 'fillet_R'], 'prop': ['prop_hub'], 'prop_fwd': ['prop_hub_fwd']}

# contra rows (built metres, design 3.4): front row hub ROW_GAP ahead of the aft hub
ROW_GAP = 0.23
FWD_HUB_R, FWD_HUB_HALF = 0.11, 0.035          # R1 placeholder hub drum (R2: gone, replaced by the split spinner's front cone)

# ------------------------------------------------------------------------------------------------ R2 nose (built metres; design 3.3, 3.4)
R2 = True
# rows: the whole prop assembly (both rows, the spinner from its cylindrical section forward, the split, the front cone) PROP_SHIFT forward
# of the A6M2 blade plane; the spinner back plate stays on the nose case (its cylindrical part grows by PROP_SHIFT). R2 finding: the A6M2
# aft blade's trailing edge passes up to 47 mm INSIDE the cowl lip at r ~0.51 (signed axial measure; R0's unsigned nearest distance read
# that as "0.0 mm, touching"), so the design's ~4 mm became 60 mm; gate blade-lip >= 2.5 mm, measured signed in check_lf40_model
PROP_SHIFT = 0.060
SPLIT_Y, SPLIT_GAP = 2.130 + PROP_SHIFT, 0.003  # spinner split (aft piece | front cone), axial gap <= 5 mm, radii matched
DRUM_R, DRUM_INTO = 0.200, 0.010                # dark drum on the aft piece, reaching DRUM_INTO into the front cone's socket
SOCKET_R, SOCKET_DEPTH = 0.2065, 0.020          # the front cone's back socket (radius, depth); drum clearance 6.5 mm radial
# front cone: (dy from its back face, radius / split radius); ends 0.4985 m ahead (tip y ~2.63 + PROP_SHIFT, design 3.4)
FWD_CONE = [(0.0, 1.0), (0.07, 0.999), (0.17, 0.975), (0.25, 0.915), (0.32, 0.80), (0.38, 0.645), (0.43, 0.47), (0.47, 0.28),
            (0.49, 0.13), (0.4985, 0.0)]
COL_AFT_Y0 = 1.985                              # aft hub collider starts here (ahead of the cowl lip front ~1.972)
# intake (replaces the Sakae front row)
NOSECASE_R = 0.2062                             # gearbox nose case radius (= the A6M2 reduction housing, 0.205 pre)
LIP_BACKING_IN = 0.050                          # dark backing ring this far behind the lip front ring (closes the duct / skin annulus)
FACE_STANDOFF = 0.012                           # compressor faces this far ahead of the duct back wall
SPLIT_R_OUT, SPLIT_LEN, SPLIT_T = 0.390, 0.19, 0.012
FACE_R, FACE_HUB_R, IGV_N, IGV_TWIST, IGV_CHORD = 0.150, 0.045, 15, 18.0, 0.026
# turbine cores (design 3.3, R0: r 0.23 at x +-0.24 with 20 mm to the cowl skin = the fire can)
CORE_X, CORE_Y, CORE_R, CAN_R = 0.24, (1.05, 1.50), 0.200, 0.230
# exhaust slots (design 3.3; R2 attempt 2, visual review of 83cbf4d: the attempt-1 pipe bent OUT through the cowl skin into a 55 mm hump
# with a spike, and started inside the open fire can, crossing its wall). Now: each fire can is closed aft by a dome (CAN_CAP); the jet
# pipe leaves the can WALL through a flange (no tube through a wall), bends down and aft inside the cowl and ends in a flush ejector slot:
# a recess cut into the lower cowl skin (whole skin quads between two skin stations and ring columns, removed AFTER the livery pack so
# the atlas keeps every island) with an aft-facing front wall holding the slot, a cool-air gap and a lip frame, and a floor that ramps up
# to the skin aft (the reverse of a NACA inlet). Everything of it lies at or inside the cowl's own skin surface.
EXH_N, EXH_R0, EXH_HALF_W, EXH_HALF_H, EXH_WALL = 24, 0.045, 0.060, 0.016, 0.003
EXH_REC_Y = (0.980, 1.120)          # recess from the first skin station >= 0.980 (aft, flush) to the first >= 1.120 (front wall), built
EXH_REC_HALF = 0.080                # half width of the recess along the skin; snapped out to the ring points
EXH_DEPTH, EXH_MOUTH_DEPTH = 0.066, 0.034    # front-wall depth below the skin; slot centre depth below the skin (radial)
EXH_GAP, EXH_GAP_DEPTH, EXH_LIP, EXH_LIP_PROUD = 0.004, 0.010, 0.006, 0.0015   # cool-air gap round the pipe, its depth; lip frame width / standing aft of the wall
EXH_BACK_FWD = 0.014               # back (interior) layer: its front wall this far ahead of the visible one, under the intact inner skin
EXH_START_DY, EXH_STRAIGHT = 0.12, 0.035     # pipe leaves its can this far ahead of the front wall; straight run behind the slot
EXH_FLANGE = (0.010, 0.012)         # flange collar on the can wall: radial size, length
CAN_CAP = 0.035                     # aft dome on each fire can (depth aft of the can rim)
# sensor fairings in the cowl troughs (design 3.3): from the trough's aft end to FAIR_Y1 (pre-scale), windows on a raked face.
# R2 attempt 2 (visual review of 83cbf4d: a 1.2 mm sheet with a visible lip, laid one ring step beyond the groove; a dark triangular
# hole for a window): the fairing top is the cowl's own flush surface over the groove, FAIR_LIFT above it inside the groove and exactly ON
# the skin at its edges (no sheet edge, no step: a 2 mm crown that fades to 0 over one ring step), starting at the skin row where the groove begins; the window = a dark frame band round a
# visibly tinted pane (IRST: a faceted pane standing WIN_FACET forward; camera / laser: two round panes in ringed frames)
FAIR_Y1, FAIR_LIFT = 1.25, 0.0021               # crown over the groove; the edges sit ON the skin (no sheet edge). >= 3 x 0.6 mm so no triangle
                                                # beside the flush skin is a near-coplanar copy of it (A6M2 z-fight rule: centroid within 0.6 mm)
FAIR_MIN_COL = 0.006                            # fairing columns closer than this (flush points) are merged: no sliver triangles
FAIR_MIN_DIP = 0.0015                           # skin points less than this below flush stay skin points (the fairing meets them; no near-coplanar sliver)
WIN_RAKE, WIN_INSET, WIN_FACET = 0.025, 0.70, 0.006     # rake of the face; IRST pane radius / the face's incircle; dome height
CAM_R, CAM_OFF, LASER_R, LASER_OFF = 0.008, 0.0085, 0.005, 0.0105   # inside the face's ~20 mm incircle with their 2.8 mm ring frames
# Type 97 period parts gone (R1 visual review): their empties are deleted after the contract (A6M2 contract builder reads them)
REMOVE_EMPTIES = ['muzzle_gun_L', 'muzzle_gun_R', 'flash_gun_L', 'flash_gun_R']
SENSOR_GLASS = ((0.16, 0.13, 0.06, 1.0), 0.8, 0.10)   # gold-coated EO / IR window (Blender material; Unity LF40_sensor_glass), R2 attempt 2: was near-black

# ------------------------------------------------------------------------------------------------ R3 wings / gear / stores (built metres; design 3.5, 6, 15 R3)
R3 = True
# 30 mm cannon (design 3.5, 6.2): the barrel leaves the LE at the A6M2 Type 99 muzzle station (1.916, 0.657, -0.272 pre-scale); the period
# barrel object (cannon_L/R) stays in the livery pack (its islands keep their place) and is deleted after the objects, like the mast
GUN_PROUD = 0.35                    # barrel proud of the LE (design 3.5)
GUN_BARREL_R = (0.026, 0.021)       # barrel radius root / muzzle
GUN_BRAKE = (0.033, 0.095, 4)       # muzzle device: radius, length, port rings
GUN_FAIR = (0.058, 0.040, 0.13, 0.11)   # blast fairing: radius at the LE / at its front, reach ahead of the LE, buried behind it
GUN_BULLET_AHEAD = 0.03             # bullet origin (muzzle_cannon_*) this far ahead of the muzzle device; flash at the device exit
# gun bay inside wing_inner (internals, design 3.5 / 11): receiver on the barrel line, belt box outboard of it in the same rib bay;
# the rib at |x| 2.1 and the front-spar web segments the receiver crosses are taken out of the wing_inner mesh (internal faces only)
GUN_RX_Y = (0.300, -0.540)          # receiver front / back (built y)
GUN_RX_HALF = (0.068, 0.062)        # receiver half width (x) / half height (z)
BELT_X = (2.030, 2.370)             # belt box span (built |x|), 120 rounds (design: x ~2.0-2.55); clipped 20 mm inboard of the lined break cavity's bay-end wall
BELT_MARGIN = 0.015                 # belt box this far inside the spars and the skins
BAY_RIBS_OUT = (2.1,)               # rib stations (built |x|) removed for the bay
# pylons (design 3.5 / 6.1; R0 store-box hangs, final): hardpoint = the pylon's flat bottom face (stock mount convention)
PYLONS = {   # name: (parent part, hp (built x, y, z) of the right / centre one, length fwd of hp, length aft of hp, half width)
    # R3 attempt 3 (visual review of f26e51a: "blisters / soap bars", not the stock pylon family). Stock pylons measured at run time
    # (study refs_r3 pylon_dims.json + the SmallFighter1 / CAS1 prefabs): flat vertical sides, a flat keel over the whole length, a
    # nose whose top falls from the wing to ~0.4 of the depth over the front ~30 % (the "raked" nose in side view, narrowing to half
    # width in plan), a squared full-height tail cut narrowing to half width over the last ~20 %; width / visible depth 0.76-0.80.
    # The R0 hang points are fixed (store clearances, GPO-N ground 0.141 m), so the visible depth stays 0.115-0.122 m (stock 0.26-0.29):
    # widths follow the stock width / depth (~0.85 here) instead of the stock widths: 0.104 / 0.100 / 0.092 m (attempt 2: 0.17 / 0.15 / 0.13).
    'centre': ('fus_center', (0.0, -0.034, -0.766), 0.32, 0.58, 0.052),   # nose at y 0.286; the open main doors hang at |x| >= 0.076 (24 mm clear)
    'inner': ('wing_inner', (2.383, 0.023, -0.495), 0.55, 0.55, 0.050),
    'outer': ('wing_mid', (3.400, -0.197, -0.357), 0.45, 0.45, 0.046),
}
PYLON_BURY = 0.015                  # pylon top this far inside the skin above it (where it is not the raked nose)
PYLON_RAKE = 0.30                   # side view: the nose top falls from the skin to PYLON_NOSE_H over this fraction of the length (stock 0.25-0.30)
PYLON_RAKE_POW = 1.8                # the rake line rises as (s / PYLON_RAKE)^1.8: it meets the skin at ~2x the mean rake angle (no thin
                                    # wedge of air under the skin: the A6M2 'root unified' row saw the straight rake 4.4 mm under fus_center)
PYLON_NOSE_H = 0.40                 # nose front height / the depth at the hardpoint (stock FS-20 0.35-0.36)
PYLON_PLAN_NOSE, PYLON_PLAN_TAIL = 0.30, 0.20   # plan view: the width narrows to PYLON_END_W over these fractions (stock 0.30 / 0.20)
PYLON_END_W = 0.50                  # end width / full width (stock FS-20 0.50)
PYLON_CHAMFER = (0.03, 0.05, 0.25)  # keel chamfers: front / aft fraction of the length, rise as a fraction of the local height (stock FS-20 ends)
PYLON_R_BOT, PYLON_R_TOP = 0.010, 0.006  # corner radii (m), capped at 0.25 / 0.2 of the half width; top < PYLON_BURY so a buried top stays inside
PYLON_STOCK_OPTIONS = {             # design 6.1 option lists (stock jsonKeys); the 30 mm and the hook are their own sets
    'Centreline': ['nuclearBomb1_external', 'bomb_500_single', 'bomb_250_glide_single'],
    'Inner Pylons': ['AAM1_single', 'AAM3_double', 'AGM1_triple', 'Rocket2_4Pod', 'bomb_glide1_double_line'],
    'Outer Pylons': ['AAM3_single'],
}
# strengthened main gear (design 3.5): same layout, axle, track, wells, retraction axis, cover. R3 FINDING (measured on the shipped A6M2 r8o:
# blender/lf40/check_r3_lf40.py gear sweep, study r3): the A6M2 oleo, gland bands and torque link pass the leg slot in the lower skin with
# 0.5 mm to spare at 75-85 deg, so a +15-20 % radius there cuts the skin; they keep the A6M2 radii (widening the slot is an outline +
# atlas change, not R3). Strengthened where the stowed leg lies in the round well: slider, fork head / arm, stub axle +17 %; a brake line.
# Unity spring / damper scaled for maxWeight 3,900 kg (A6M2 2,796 kg)
GEAR_SCALES = dict(oleo=1.0, slider=1.17, fork=1.17, link=1.0)
GEAR_MASS_RATIO = 3900.0 / 2796.0
GEAR_LINK_ROT = 75.0                # torque link plane swung this far from straight ahead toward the stowed-up face (R3 finding: the shipped A6M2 link cuts the slot's front edge at 77.6 / 81.2 deg)
# gear-down light strips (design 3.5, bug-fix review 11-07 #8): 11 strips, each its own object on the part it sits on (stock light_green_off,
# lit only with the gear down: NavLights controlState Never). (name, parent object, kind)
STRIP_W, STRIP_PROUD, STRIP_DEPTH = 0.040, 0.0015, 0.004
STRIP_W_DOOR = 0.024                # R3 attempt 2 (visual review: the leg-cover strip read as a wide flat bar): narrower on the leg cover
FUS_STRIP_Y = (-0.35, -1.15)        # fuselage strips (R3 attempt 2, visual review "stuck-on decal"): along the cockpit opening, FUS_STRIP_BELOW_SILL
FUS_STRIP_BELOW_SILL = 0.10         # under the sill line fitted on fus_center (parallel to it), ends square to the strip
STRIPS = [('slimelight_leg_L', 'gear_main_L_strut'), ('slimelight_leg_R', 'gear_main_R_strut'),
          ('slimelight_door_L', 'gear_main_L_strut'), ('slimelight_door_R', 'gear_main_R_strut'),
          ('slimelight_fus_L', 'fus_center'), ('slimelight_fus_R', 'fus_center'),
          ('slimelight_root_L', 'wing_inner_L'), ('slimelight_root_R', 'wing_inner_R'),
          ('slimelight_spine', 'fus_rear'), ('slimelight_fin_L', 'fin'), ('slimelight_fin_R', 'fin')]
# wing tips (design 3.5): the period teardrop lamp replaced by a flush LED lens (own object on wing_fold, stock NavLights) and forward / aft
# RWR dielectric windows (in the wing_fold mesh)
LED_Y = (-0.135, -0.255)            # LED lens fore / aft ends (built y) on the outboard tip edge
LED_HALF_H = 0.014                  # half height
RWR = {'fwd': ((-0.075, -0.115), 0.009),   # attempt 2: (y fore -> aft on the tip edge, half height round the edge), either side of the LED lens on
       'aft': ((-0.270, -0.310), 0.009)}   # the straight tip edge (~10 mm radius over 2-3 cm: the attempt-1 24 mm discs wrapped round the LE / TE)
LENS_OFF = (0.0004, 0.0012)         # R3 attempt 2: LED lens shell bottom / top OUTSIDE the tip skin (every vertex, measured gap; visual review)
RWR_OFF = (0.0003, 0.0008)          # RWR window shell bottom / top outside the skin (flush, no rim proud more than ~1 mm)
STRIP_NAMES = [n for n, _ in STRIPS]
LIGHT_OFF = ((0.10, 0.22, 0.12, 1.0), 0.0, 0.3)     # gear-down strips unlit (Unity: stock light_green_off, slimelight_on while the gear is down)
DIELECTRIC = ((0.10, 0.105, 0.11, 1.0), 0.0, 0.5)  # RWR windows: dark dielectric (Unity LF40_dielectric)

# ------------------------------------------------------------------------------------------------ R4 cockpit + canopy (built metres; design 3.6, 4, 15 R4, 20)
R4 = True
EYE_R4 = (0.0, -0.85, 0.74)          # R0 pick (design 4): hands 48 mm behind the panel face, over-nose 2.6 deg
_K = 9.06 / 9.009                    # a6m2_spec.K (pure python: the stubs import this file without bpy)
# canopy: NEW geometry around the R0 stations (blender/lf40/lf40_canopy.py). L4 = one level top H from -0.35 to -1.12, ramped in from the
# windscreen foot +0.20 and faired out by -1.98 (lf40_r0_math.rise_weight 'level' profile); R0 measured rise 0.166 m at -1.12 -> H 1.135
CAN_PROFILE = (0.20, -0.35, -1.12, -1.98, 'level', -1.12)
CAN_LEVEL_H = 1.135
CAN_LIFT_BAND = 0.16                 # the rise fades in (C2 smootherstep) over the lowest 0.16 m of glass above the foot (R0 lift law: 0.07 m,
                                     # which bent the bows where it ended: R4 leftover (a), gate "no kink > 10 deg")
CAN_HOOD_LIFT = 0.022                # hood glass offset outward along its own normal (A6M2 0.012): hood bow inner face 8 mm in -> 10 mm over
                                     # the fixed glass, the fixed bows stand 4 mm out: 6 mm slide clearance, more aft where the glazing falls
CAN_HALF_N = 24                      # points per half section (rails)
CAN_GLASS_N = 32                     # glass half-section points (chord sag < 1 mm inside the bows)
CAN_BOW_N = 96                       # bow points per half arch (~6 mm: the polyline corners stay well under the 10 deg kink gate)
CAN_LEG = 0.006                      # bow legs run on 6 mm under the glass foot (into the skin / sill)
CAN_CK_HOOD_DROP = 0.010             # cockpit view: the hood glass foot reaches 10 mm under the fixed sill panel top (no low ray between them)
CAN_SILL_CENTRE = 0.016              # sill strip centre 16 mm up the glass from its foot (the 40 mm strip reaches 4 mm under the foot)
CAN_STEP, CAN_RAIL_STEP = 0.025, 0.010
CAN_Y = dict(ws_front=0.200 * _K, ws_top=-0.115 * _K, arch=-0.264 * _K, hood_frame=-0.620 * _K, split=-1.006 * _K,
             hood_aft=-1.3778, hood_glass_end=-1.3878, rear_front=-1.4238, rear_glass_start=-1.4138, rear_frame=-1.750 * _K, rear_end=-1.985 * _K)
CAN_HOOD_AFT_SPAN = (-1.3578, -1.3978)   # R0: the hood aft bow (the A6M2 rear bow moved to the hood); the ejection needs -1.351
CAN_REAR_FRONT_SPAN = (-1.4038, -1.4438) # R0: the rear front bow, 6 mm aft of it
# frame sections (width, out, in, corner radius): bows = the A6M2 section (a6m2_canopy FW / FH / FI / FC; cockpit view CK_FRAME); rails inset
# 2 mm from both bow faces (they run INSIDE every bow they cross); windscreen loop / posts heavier (armoured, ~40 x 14 mm, design 3.6)
R4B = True                           # R4 attempt 2 (visual review of 5c6a53b): ONE joined, slimmer windscreen frame (convex knuckles where the front-pane
                                     # loop meets the quarter-pane top members / base rails, tapered posts into the arch), cockpit kit to stock level
                                     # (stock FS-12 panel art via the 'ck_art' material, MFD bezels, glareshield roll, stock floor look), no combiner posts,
                                     # cockpit pieces kept inside the glazing foot (the wedges at the windscreen foot). False = attempt 1.
_WS_EXT = (0.028, 0.005, 0.008, 0.003) if R4B else (0.040, 0.005, 0.009, 0.003)
_WS_CK = (0.018, 0.003, 0.008, 0.002) if R4B else (0.030, 0.004, 0.010, 0.003)
CAN_FRAME = {'ext': dict(bow=(0.040, 0.004, 0.008, 0.0025), rail=(0.040, 0.001, 0.006, 0.001), ws=_WS_EXT, arch=(0.040, 0.002, 0.010, 0.0005),
                         post=(_WS_EXT if R4B else (0.040, 0.0015, 0.010, 0.0005))),
             'ck': dict(bow=(0.030, 0.003, 0.008, 0.0015), rail=(0.030, 0.0008, 0.006, 0.0008), ws=_WS_CK, arch=(0.030, 0.002, 0.010, 0.0005),
                        post=(_WS_CK if R4B else (0.030, 0.0015, 0.010, 0.0005)))}
# R4B: the quarter-pane top members (posts) taper from the loop section at the front-pane corner B to this section where they run into the arch
# (outer face 0.5 mm over the arch's: the joint gate allows 2 mm); the knuckle radius gathers the two rings that meet at a corner
CAN_POST_END = {'ext': (0.014, 0.0025, 0.008, 0.002), 'ck': (0.012, 0.0025, 0.008, 0.002)}   # width tapers too: a full-width end's corner stood 3 mm over the arch where it turns in (build t4)
CAN_KNUCKLE_R = 1.25                 # x the loop width: the loop corner ring
CAN_KNUCKLE_RUN = 1.8                # x the loop width: the post / base rail starts this far from the loop corner; the knuckle fairs the gap
CAN_JOINT_STEP_MM = 2.0              # gate: the outer-surface height along a line across a frame joint steps <= 2 mm, and no ray falls through
CAN_ARMOUR_INSET = 0.7 if R4B else 1.4   # the armour tunnel inset (x half the loop width) - attempt 1's 1.4 read as a heavy dark box from the seat
# (R4 attempt 1, build t4: the bows' edge round-off is kept under the rail tops (bow FH - FC > rail FH): a rail never stands over a bow's rounded
# edge where it enters the bow (gate (b)); the windscreen arch stands 2 mm proud so the slid hood's front bow clears it by >= 5 mm)
CAN_MID_SHARE = {'ext': 0.50, 'ck': 0.50}            # mid rails at half the section height
CAN_REAR_END_SHARE = {'ext': 0.72, 'ck': 0.75}       # the rear mid rail ends at the A6M2 rear-bar end height (x 0.150 / 0.120 pre-scale)
CAN_WS_HALF_TOP = 0.105 * _K         # front pane top half width (A6M2 fp_half_top)
CAN_WS_HALF_BOT = 0.105 * _K         # front pane bottom half width (A6M2 fp_half_bot): fixes the quarter-pane corner D on the arch
CAN_WS_FILLET = 0.100                # the windscreen arch eases from the quarter pane's straight aft edge onto the section over this arc length
CAN_SEAL_ZMIN = {'ext': 0.62, 'ck': 0.635}   # the hood's front seal skirt runs down to these heights (the cockpit-view sill panel top 0.6255)
CAN_ARMOUR_BACK = 0.035              # inner armour pane behind the front pane (design 3.6: 30-40 mm)
# R8 (user test of r7b: 3 of 3 landings missed the wires): longer, steeper hook hinged further forward (built metres, Blender frame). The slot of
# the A6M2 tail stays and is lengthened forward AFTER the livery pack (lf40_hook.py). cast = TailHook.hinge, the Linecast origin: inside the fus_tail
# hull, so the line never enters the aircraft's own colliders (stowed, the line from the visible pivot would hit fus_tail: the hook would never go down).
# The pivot stands high (0.08 m under the CG): while hooked the arm trails along the wire and the pull goes through it; lower it noses over with the brakes on.
HOOK = dict(pivot=(0.0, -3.62, -0.165), length=1.90, stow=0.1, dep=-70.0, slot_y0=-3.575, roof=-0.143, cast=(0.0, -4.22, -0.24))
CAN_MDC_SHARE, CAN_MDC_IN, CAN_MDC_W = 0.80, 0.0015, 0.005
CAN_SLIDE = 0.225                    # R0 slide (open end <= the A6M2's + 15 mm); LF40Build HoodSlide
CAN_HINGE_DROP = 8.0                 # LF40Build HoodPivotDrop: the hood swings about a hinge 8 m below its centre (Canopy hinge = slide)
R4_MATERIALS = {   # Blender materials of the R4 cockpit / canopy (Unity: LF40Build R4 block)
    'ck_grey': ((0.16, 0.17, 0.175, 1.0), 0.1, 0.6),      # modern cockpit grey (tub walls, cockpit-view sills)
    'ck_console': ((0.075, 0.078, 0.082, 1.0), 0.1, 0.7), # consoles / coaming (dark, matt anti-glare)
    'ck_frame': ((0.12, 0.125, 0.13, 1.0), 0.1, 0.6),     # canopy frame inner faces, cockpit-view frames, armour tunnel
    'mdc': ((0.20, 0.17, 0.10, 1.0), 0.2, 0.5),           # MDC cord inside the hood glass
    'screen': ((0.02, 0.03, 0.03, 1.0), 0.0, 0.3),        # display quad (Unity: stock tacScreenDisplay)
    'ck_art': ((0.20, 0.20, 0.20, 1.0), 0.1, 0.6),        # R4B stock-art plates (Unity: the stock fighter1_cockpit_interior material, UV0 = its base map)
}
CAN_GATES = dict(rail_step_mm=2.0, slide_clear_mm=5.0, glass_in_bow_mm=1.5, bow_kink_deg=10.0, sill_kink_deg=10.0, sill_gap_mm=2.0,
                 pane_flat_mm=0.5, notch_mm=2.0, seat_clear_mm=15.0, front_step_extra_mm=15.0, open_gap_extra_m=0.015, top_rise_deg=13.0,
                 top_added_deg=10.0)

# ------------------------------------------------------------------------------------------------ R5 internals / damage (built metres; design 11, 15 R5)
R5 = True                            # blender/lf40/lf40_damage.py objects (after the pack, no paint faces); False = the R4 model
AVI_FRAMES = (-3.185, -3.530)        # the fus_rear frames that bound the avionics bay (measured on the built fus_rear: structure rings)
AVI_TRAY_Z = -0.20                   # top of the two cross beams (lower half of the bay)
AVI_BEAM = (0.025, 0.020)            # cross beam section (along y, height)
AVI_RAIL = (0.020, 0.015)            # R5 attempt 1 rails (attempt 2: not built; the units sit on the tray)
AVI_RAIL_X = (-0.100, 0.100)
# R5 attempt 2 (visual review of e134eb1: units "on stilts", pillow-shaped, three-dot faces, the third unit hidden): one 4 mm tray over both
# beams, three hard-edged LRU boxes (4 mm chamfer) side by side across the tray, each FLAT on it, two front hold-down clamps each, a connector
# block + a cable into a harness that lies on the tray along the forward beam (three collar clamps)
AVI_TRAY_T = 0.004                   # tray plate thickness (on the beams)
AVI_TRAY_IN = 0.015                  # tray edge inside the shorter beam end
AVI_UNITS = (('flight_computer', (0.060, 0.070, 0.045)),             # left to right across the tray: (name, half sizes x, y, z)
             ('jammer', (0.085, 0.100, 0.060)),
             ('datalink', (0.070, 0.080, 0.052)))
AVI_UNIT_GAP_X = 0.040               # gap between neighbouring units
AVI_UNIT_FRONT = 0.060               # unit front face this far aft of the forward beam's aft face (connector + cable + clamps in front)
AVI_UNIT_STAGGER = (0.000, 0.020, 0.008)   # extra set-back of each unit (not three faces in one plane)
AVI_BEVEL = 0.004                    # LRU edge chamfer
AVI_HARNESS_R = 0.011                # harness bundle radius (lies on the tray along the forward beam)
AVI_CABLE_R = 0.0065                 # unit cable radius
# armour (R5 attempt 2, visual review: the attempt-1 plate covered the seat bucket only): a BACK plate on the cockpit rear bulkhead (up to under
# the deck) and a HEAD / SHOULDER plate standing on the deck behind the headrest, top ARM_HEAD_TOP, on two angle brackets + two braces aft
ARM_PROBE_Y = -1.30                  # rays aft from here find the cockpit rear bulkhead's forward face
ARM_T, ARM_PAD = 0.012, 0.010        # plate thickness, stand-off pad length
ARM_BELOW_SILL = 0.060               # attempt 1 (top under the sill): no longer used
ARM_SIDE_IN = 0.050                  # back plate edge this far inside the side wall
ARM_TOP_IN = 0.030                   # back plate top this far under the deck / bulkhead top
ARM_BACK_HALF = 0.270                # back plate half width at most (the stock seat is 0.269 half wide; not a full-bulkhead sheet)
ARM_Z0 = 0.02                        # back plate foot (the seat pan height)
ARM_HEAD_FRONT = -1.380              # head plate front face y (the stock headrest's aft-most point is y -1.353 at z 0.88: 27 mm)
ARM_HEAD_TOP = 0.900                 # head plate top (stock headrest top 1.009; the posed figure's head top 0.901)
ARM_HEAD_GLASS = 0.022               # head plate surface >= this from every hood / rear glazing surface (3D nearest, frames incl.)
ARM_HEAD_BRACE_Y = -1.500            # the two braces land on the deck here
ARM_HEAD_BRACKET_X = 0.110           # brackets / braces at +-x
GEN_R, GEN_LEN, GEN_FLANGE = 0.050, 0.150, 0.012
GEN_PROBE_Y = 1.20                   # rays forward from here find the duct back wall / gearbox aft face
GEN_Z_RANGE = (-0.42, -0.12)         # search band below the cores (the oil tank sits above them, the jet pipes leave the cans further aft)
GEN_TARGET = (0.13, -0.28)           # attempt 1: one target for both (a mirrored pair read as a face from below)
GEN_SIDES = {'L': dict(target=(0.120, -0.250), length=0.150, term=(1.0, 0.35)),     # attempt 2: each side placed on its own (no mirror pair):
             'R': dict(target=(0.150, -0.310), length=0.125, term=(1.0, -0.45))}    # own target, own length, terminal box at its own clock angle
GEN_CLEAR = 0.008                    # every generator surface point >= 8 mm from the rest of fus_engine (the flange ring excepted)
BOLT_PITCH = 0.065                   # bolt spacing on the end frames
FAIR_BACK = 0.0006                   # sensor fairing back layer: inward offset of the reversed dark copy
FAIR_BACK_WIN = 0.004                # ... left out within this of a pane / ring frame vertex

# empties, PRE-SCALE A6M2 frame (a6m2_parts.P maps them to built metres), design 3.3
EMPTIES = [
    ('engine_L', 'fus_engine', (-0.24, 1.30, 0.0), 'turbine core L (TurbineEngine)'),
    ('engine_R', 'fus_engine', (0.24, 1.30, 0.0), 'turbine core R (TurbineEngine)'),
    ('exhaust_point_L', 'fus_engine', (-0.29, 1.062, -0.59), 'IR source engine L'),
    ('exhaust_point_R', 'fus_engine', (0.29, 1.062, -0.59), 'IR source engine R'),
    ('sensor_irst', 'fus_engine', (-0.206, 1.25, 0.55), 'TargetDetector scanner (left cowl trough window)'),
    ('sensor_cam', 'fus_engine', (0.206, 1.25, 0.55), 'TargetCam (right cowl trough window)'),
    ('sensor_laser', 'fus_engine', (0.206, 1.25, 0.50), 'LaserDesignator (right cowl trough window)'),
]

REMOVE_OBJECTS = ['aerial', 'cannon_L', 'cannon_R']    # design 3.5: the radio mast + wire (one object); R3: the period Type 99 barrels
REMOVE_ATTACH = ['aerial', 'aerial_wire', 'cannon_L', 'cannon_R']

# end-of-build renames (object names in the saved .blend / FBX); the collection names follow the root
RENAME = {'A6M2_root': 'LF40_root', 'prop': 'prop_aft', 'prop_hub': 'prop_hub_aft',
          'prop_blade_0': 'prop_blade_aft_0', 'prop_blade_1': 'prop_blade_aft_1', 'prop_blade_2': 'prop_blade_aft_2'}
RENAME_COLLECTIONS = {'A6M2': 'LF40', 'A6M2_extras': 'LF40_extras'}


def apply(S):
    """patch the imported a6m2_spec module in memory (never the file)."""
    S.MASSES = dict(MASSES)
    S.LF40 = True
    if R4:                                      # R4: the R0 eye and the 0.225 m slide (pre-scale values in the A6M2 spec)
        S.EYE = (EYE_R4[0] / S.K, EYE_R4[1] / S.K, EYE_R4[2] / S.K)
        S.CANOPY_SLIDE = CAN_SLIDE / S.K
    return S


def com_mac_band():
    return (0.27, 0.30)
