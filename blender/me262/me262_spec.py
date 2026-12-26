"""Messerschmitt Me 262 A-1a: reviewed dimensions (round R0, 2026-12-04). NUMBERS ONLY. docs/me262_design.md 0.1, 4, 5, 13, 14.

Frame (Blender, ours): x right, y forward, z up, metres; y 0 / z 0 = the reference model origin (wing-root area, near the thrust line).
Tables below are "ours, pre-scale": reference numbers after the axis swap only (reference x fwd / y left / z up -> ours x = -y_ref,
y = x_ref, z = z_ref), measured read-only and hand-reviewed, rounded to 5 mm (shape exponents to 0.1, angles to 0.1 deg). Every
consumer goes through pre() / wt_to_ours(): one uniform scale K = 1.017 (design 0.1.1; no spanwise plug). The measuring scripts and
their raw output live in the study folder named in docs/me262_design.md (R0 notes), outside the repo; NOTHING in this file is a vertex,
UV, texture or animation curve of the reference, and no file of the generator opens the reference (stub row: no reference path string
in any blender/me262 file).

Masses / centroids / tanks are design numbers (Inference, design 3.5), not measurements.
"""
import math

K = 1.017                                   # uniform scale: span 12.278 -> 12.49 m, length 10.444 -> 10.62 m


def pre(p):
    """ours pre-scale point -> built point."""
    return (p[0] * K, p[1] * K, p[2] * K)


def wt_to_ours(p_ref):
    """reference frame (x fwd, y left, z up) -> built model (x right, y fwd, z up): the ONE conversion point (design 0.1.1)."""
    return pre((-p_ref[1], p_ref[0], p_ref[2]))


def axis_to_ours(a_ref):
    """a direction (no scale) from the reference frame to ours."""
    return (-a_ref[1], a_ref[0], a_ref[2])


def lin(tab, x, col=1):
    """piecewise-linear lookup in a table sorted by column 0 (either direction), clamped."""
    t = sorted(tab, key=lambda r: r[0])
    if x <= t[0][0]:
        return t[0][col]
    if x >= t[-1][0]:
        return t[-1][col]
    for a, b in zip(t, t[1:]):
        if a[0] <= x <= b[0]:
            f = (x - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0.0
            return a[col] + (b[col] - a[col]) * f
    return t[-1][col]


# =============================================================================== overall (pre-scale; built = x K)
NOSE_Y, TAIL_Y = 4.009, -6.435             # gun-nose tip / rudder trailing edge
HALF_SPAN = 6.139                           # wing tip |x|
HEIGHT_GEAR_DOWN = 3.835                    # ground to fin top, gear down, static
ORIGIN_ABOVE_GROUND = 1.789
GROUND_ATTITUDE_DEG = 0.66                  # nose down, static, gear down

# =============================================================================== fuselage body (closed loft; canopy, fin, tailplane separate)
# (y, zt, zb, hw, zw, nt, nb): top / bottom z on the centreline, max half-width hw at height zw, superellipse exponents of the upper and
# lower halves (|x / hw|^n + |dz / dz_half|^n = 1). Measured outside-in on the body skin only (wings, nacelles, glass, gear excluded),
# fit rms 6-47 mm outside the rows marked. Rows y +1.00 .. -1.25: hw 0.885-0.89 is the WING-ROOT FAIRING (zw -0.2 .. -0.38), part of
# the body in the reference. Rows +0.25 .. -1.25: zt is the canopy sill / rail (the cockpit opening and the hidden deck under the
# glazing are cut by the generator). Rows -4.50 .. -5.75: the top tapers into the fin root (nt ~1.1-1.7 = the dorsal ridge); the fin
# and the tailplane are their own tables. Row +3.00 bridges the gun troughs (R3 detail); rows 0.00 .. -0.50 bridge the belly over the
# main-wheel wells (zb / nb from rows +0.25 and -0.75).
BODY = [
    (+4.000, +0.040, -0.070, 0.055, -0.020, 2.1, 2.0),
    (+3.750, +0.180, -0.220, 0.210, -0.020, 2.3, 2.1),
    (+3.500, +0.260, -0.310, 0.300, -0.020, 2.2, 2.0),
    (+3.250, +0.330, -0.340, 0.380, -0.060, 2.0, 2.6),
    (+3.000, +0.385, -0.380, 0.455, -0.080, 1.9, 2.7),     # gun troughs bridged
    (+2.750, +0.440, -0.420, 0.530, -0.100, 1.8, 2.7),
    (+2.500, +0.490, -0.450, 0.600, -0.110, 1.7, 3.0),
    (+2.250, +0.530, -0.480, 0.660, -0.230, 1.9, 2.3),
    (+2.000, +0.570, -0.490, 0.710, -0.240, 1.8, 2.8),
    (+1.750, +0.600, -0.510, 0.750, -0.260, 1.8, 2.6),
    (+1.500, +0.630, -0.530, 0.780, -0.270, 1.8, 2.5),
    (+1.250, +0.650, -0.540, 0.805, -0.280, 1.8, 2.6),
    (+1.000, +0.670, -0.550, 0.890, -0.380, 1.6, 1.8),     # wing-root fairing from here
    (+0.750, +0.690, -0.550, 0.890, -0.220, 1.4, 3.0),
    (+0.500, +0.715, -0.550, 0.885, -0.200, 1.3, 3.4),     # windscreen frame foot (R1 fix: 0.750 was the glass top; body under it)
    (+0.250, +0.620, -0.560, 0.885, -0.210, 1.6, 2.8),     # canopy sill
    (+0.000, +0.570, -0.560, 0.885, -0.210, 1.8, 2.8),     # belly bridged (wells)
    (-0.250, +0.530, -0.555, 0.880, -0.220, 1.9, 2.8),     # belly bridged
    (-0.500, +0.530, -0.550, 0.885, -0.240, 1.9, 2.8),     # belly bridged
    (-0.750, +0.580, -0.550, 0.885, -0.270, 1.8, 2.7),
    (-1.000, +0.670, -0.540, 0.885, -0.310, 1.6, 2.2),
    (-1.250, +0.820, -0.520, 0.890, -0.380, 1.4, 1.7),     # rear glazing / turtle deck rise (R1 fix: 0.790)
    (-1.500, +0.800, -0.510, 0.785, -0.370, 1.6, 1.7),     # R1 fix: 0.780 (reference deck 0.801 behind the glazing)
    (-1.750, +0.680, -0.490, 0.750, -0.140, 1.5, 2.8),
    (-2.000, +0.640, -0.470, 0.720, -0.140, 1.6, 2.6),
    (-2.250, +0.620, -0.440, 0.690, -0.130, 1.6, 2.7),
    (-2.500, +0.600, -0.420, 0.660, -0.120, 1.6, 2.4),
    (-2.750, +0.580, -0.390, 0.620, -0.120, 1.6, 2.4),
    (-3.000, +0.570, -0.360, 0.575, -0.110, 1.6, 2.4),
    (-3.250, +0.550, -0.330, 0.530, -0.100, 1.7, 2.4),
    (-3.500, +0.530, -0.300, 0.480, -0.090, 1.8, 2.3),
    (-3.750, +0.510, -0.270, 0.425, -0.050, 1.8, 2.3),
    (-4.000, +0.490, -0.240, 0.375, -0.010, 1.8, 2.3),
    (-4.250, +0.520, -0.200, 0.330, +0.030, 1.5, 2.5),
    (-4.500, +0.720, -0.170, 0.285, +0.070, 1.1, 2.4),     # into the fin root
    (-4.750, +0.750, -0.140, 0.245, +0.090, 1.1, 2.3),
    (-5.000, +0.750, -0.110, 0.205, +0.110, 1.2, 2.2),
    (-5.250, +0.750, -0.080, 0.165, +0.120, 1.4, 2.1),
    (-5.500, +0.750, -0.050, 0.125, +0.120, 1.7, 2.3),
    (-5.750, +0.750, -0.020, 0.085, +0.110, 2.7, 2.6),
    (-6.000, +0.310, +0.020, 0.055, +0.170, 7.1, 3.9),     # tail cone under the rudder
    (-6.250, +0.310, +0.090, 0.025, +0.180, 6.2, 3.1),
    (-6.400, +0.280, +0.240, 0.020, +0.260, 2.1, 1.8),
]
BODY_COLS = ('y', 'zt', 'zb', 'hw', 'zw', 'nt', 'nb')

# =============================================================================== wing (left half, |x| outward; right = mirror)
# Straight leading edge over the whole span: y_LE = 1.369 - 0.3261 |x| (18.1 deg; fitted over |x| 2.74-5.79, holds to |x| 0.9);
# dihedral of the chord line: dz / d|x| = 0.107 (6.1 deg), both panels; incidence +1.0 deg at the root, +0.55 deg at |x| 5.8 (washout);
# t/c 11.4 % root, 12.3 % outboard of the nacelle, 9.0 % at the tip. Through the nacelle span (|x| 1.70 .. 2.65) the wing is the
# straight-line continuation (the nacelle sits under it). Columns: (|x|, y_LE, y_TE, z_LE, z_TE, t/c).
WING_ROOT_X = 0.757                         # where the wing mesh meets the fuselage fairing
LE_SWEEP_DEG = 18.06
DIHEDRAL_DEG = math.degrees(math.atan(0.107))
WING = [
    (0.000, 1.369, -1.548, -0.425, -0.465, 0.114),      # carried to the centreline (wing-area method; hidden in the body)
    (0.900, 1.076, -1.397, -0.327, -0.369, 0.113),
    (1.300, 0.946, -1.329, -0.284, -0.323, 0.115),
    (1.700, 0.815, -1.261, -0.242, -0.278, 0.119),
    (2.650, 0.505, -1.159, -0.141, -0.170, 0.124),      # nacelle span bridged straight (1.70 .. 2.65)
    (3.000, 0.391, -1.188, -0.103, -0.130, 0.123),
    (3.500, 0.228, -1.227, -0.049, -0.073, 0.119),
    (4.000, 0.065, -1.267, +0.005, -0.016, 0.115),
    (4.500, -0.098, -1.307, +0.058, +0.041, 0.109),
    (5.000, -0.261, -1.346, +0.112, +0.098, 0.103),
    (5.500, -0.424, -1.386, +0.165, +0.155, 0.095),
    (5.800, -0.522, -1.410, +0.197, +0.189, 0.090),
    (6.000, -0.587, -1.294, +0.219, +0.215, 0.093),     # tip rounding
    (6.139, -0.950, -0.950, +0.225, +0.225, 0.000),     # tip point
]
WING_COLS = ('x', 'le', 'te', 'zle', 'zte', 'tc')
SLAT_IN = (0.773, 1.906)                    # |x| span, inner slat (reference slat_l)
SLAT_OUT = (2.500, 6.065)
FLAP_IN = (0.834, 1.859)                    # |x| span; chord TE .. ~0.63 m (reference flap_l: y -0.765 .. -1.398)
FLAP_OUT = (2.473, 3.797)
AILERON = (3.763, 5.889)

# =============================================================================== tailplane (left half) and fin
STAB_Z = 0.826                              # flat (no dihedral), chord plane
STAB = [(0.100, -4.593, -5.922, 0.131), (0.500, -4.767, -6.011, 0.112), (1.000, -4.985, -5.978, 0.088),
        (1.500, -5.203, -5.944, 0.065), (1.700, -5.299, -5.920, 0.051), (1.823, -5.540, -5.660, 0.000)]   # (|x|, y_LE, y_TE, thickness)
ELEVATOR_HINGE_Y = -5.447                   # reference elevator0 leading edge
FIN = [(0.80, -4.375, -6.342, 0.234), (0.90, -4.471, -6.330, 0.154), (1.20, -4.758, -6.295, 0.124), (1.50, -5.045, -6.261, 0.092),
       (1.80, -5.332, -6.226, 0.060), (2.00, -5.537, -6.150, 0.032), (2.114, -5.850, -5.950, 0.000)]      # (z, y_LE, y_TE, thickness)
RUDDER_HINGE_Y = -5.850                     # R1 fix: hinge line (reference rudder LE -5.83 .. -5.87 over z 0.33-2.1); -5.681 was the
                                            # tip of the small mass-balance horn at z 1.78-1.87 (R3 detail)
RUDDER_Z = (0.321, 2.113)                   # reference rudder bottom / top: full height to the fin top (R1 fix: ours stopped at 1.95)

# =============================================================================== nacelles (Jumo 004B), left at x = -2.172 (ours), right mirrored
NACELLE_X = 2.172                           # |x| of the axis
NACELLE_AXIS = [(2.005, -0.743), (-1.761, -0.706)]   # (y, z) intake-ring centre .. nozzle-exit centre (axis slopes 0.6 deg)
# (y, lower radius r (90-270 deg about the axis, i.e. the free sides and belly), half-width hw, bottom z); the upper part merges with the wing
NACELLE = [(2.028, 0.250, 0.250, -0.995), (2.000, 0.265, 0.280, -1.010), (1.900, 0.315, 0.330, -1.065), (1.750, 0.360, 0.375, -1.110),
           (1.500, 0.390, 0.400, -1.135), (1.250, 0.395, 0.410, -1.135), (1.000, 0.405, 0.420, -1.135), (0.500, 0.405, 0.420, -1.135),
           (0.000, 0.410, 0.420, -1.135), (-0.500, 0.410, 0.420, -1.135), (-1.000, 0.410, 0.415, -1.130), (-1.250, 0.390, 0.390, -1.105),
           (-1.500, 0.340, 0.335, -1.055), (-1.700, 0.275, 0.265, -0.995), (-1.761, 0.250, 0.230, -0.965)]
INTAKE_LIP_Y = 2.028
INTAKE_RING_DIA = 0.568
NOZZLE_EXIT = (-1.761, -0.706)              # (y, z) per side, |x| 2.206
EXHAUST_CONE_TIP_Y = -1.861                 # the "Zwiebel" tip
NACELLE_LENGTH = 3.889

# =============================================================================== gear (reference poses: the deltas from gear-up to gear-down)
MAIN_WHEEL = dict(down=(1.225, -0.317, -1.378), r_fm=0.385, r_mesh=0.408)    # (|x|, y, z) static, gear down
NOSE_WHEEL = dict(down=(0.0, 3.523, -1.502), r_fm=0.303, r_mesh=0.328)
MAIN_TRACK = 2.450
WHEELBASE = 3.840
# main leg: folds INWARD about an almost fore-aft axis (4.0 deg toe in plan), 79.0 deg, axis through (|x| 1.492, y -0.327, z -0.305);
# axis direction in OURS for the LEFT leg (x right): (-0.0698, 0.9976, 0.0) -> a pure fore-aft hinge tilted 4 deg (outboard end aft)
MAIN_HINGE = dict(point=(1.492, -0.327, -0.305), axis_left=(-0.06976, 0.99756, 0.0), angle_deg=79.0)
# nose leg: swings AFT about a lateral axis through (0, y 3.264, z -0.274), 108.0 deg (wheel lies flat in the bay under the guns)
NOSE_HINGE = dict(point=(0.0, 3.264, -0.274), axis=(1.0, 0.0, 0.0), angle_deg=108.0)
MAIN_DOOR_INNER = dict(point=(0.0, -0.296, -0.562), axis=(0.0, -1.0, 0.0), angle_deg=85.0)   # belly well door (reference gear_l4), on the centreline
NOSE_DOOR = dict(point=(0.128, 2.142, -0.491), axis=(0.0, -0.9966, -0.0830), angle_deg=90.0)   # nose bay door (reference gear_c6), one side

# =============================================================================== canopy (stock Canopy, one hinge on the RIGHT sill; design 4.6)
GLASS_BOX = dict(y=(-1.390, 0.597), x=0.338, z=(0.614, 1.106))      # all glazing incl. windscreen and rear glazing
HOOD_BOX = dict(y=(-0.752, 0.160), x=0.351, z=(0.522, 1.075))        # the opening hood (reference blister)
HOOD_HINGE = dict(point=(0.330, -0.306, 0.544), axis=(0.0, 1.0, 0.0), angle_deg=90.0, opens='right')
# canopy outline (R1 fix, measured on the reference glass faces at 0.1 m stations; pre-scale). Columns:
# (y, w_base, z_top, z_shoulder, w_shoulder): w_base = half-width where the glass meets OUR body (shared with the body ring); the
# reference glass sits on a sill at (w_shoulder, z_shoulder) and rises from there in the tent-shaped arch CANOPY_ARCH to z_top. Between
# our body and the shoulder the section is a straight wall. None = no reference glass at that station (shoulder made by the generator).
# The windscreen rakes back ~0.57 m per metre (reference 0.753 at y 0.5 .. 1.043 at y 0.0); the rear glazing ends on the turtle deck.
CANOPY_OUTLINE = [
    (+0.600, 0.220, 0.718, None, None),
    (+0.500, 0.280, 0.760, 0.698, 0.160),
    (+0.400, 0.310, 0.822, 0.670, 0.201),
    (+0.300, 0.330, 0.887, 0.641, 0.241),
    (+0.160, 0.338, 0.985, 0.599, 0.297),
    (+0.000, 0.338, 1.043, 0.629, 0.318),
    (-0.300, 0.338, 1.073, 0.629, 0.318),
    (-0.600, 0.335, 1.038, 0.629, 0.318),
    (-0.752, 0.330, 1.009, 0.600, 0.330),
    (-1.000, 0.300, 0.946, 0.677, 0.285),
    (-1.200, 0.250, 0.891, 0.769, 0.218),
    (-1.390, 0.180, 0.845, 0.820, 0.130),
]
# normalised arch from the shoulder: (s = (z - z_shoulder) / (z_top - z_shoulder), |x| / w_shoulder); the same shape fits every reference
# station within ~0.02 (y +0.4 .. -1.2): sloping side panels, narrow rounded crown (half-width 0.141 at 90 % height, 0.114 at 97 %)
CANOPY_ARCH = [(0.0, 1.0), (0.25, 0.86), (0.50, 0.74), (0.68, 0.63), (0.82, 0.54), (0.91, 0.45), (0.96, 0.36), (0.985, 0.27),
               (0.997, 0.14), (1.0, 0.0)]
# ours: hinge line along the RIGHT sill (x +0.33), axis fore-aft. Stock CanopyHinge.Animate turns about the hinge's LOCAL X only and
# overwrites the rest rotation (design 4.6 critic): hoodMount oriented with local X = +y (nose-ward) at HOOD_HINGE.point, hoodHinge
# identity, the hood mesh under it; the sign of hingeAngle that lifts the LEFT edge (opens to the right) is set in R1 by its CHECK row.

# =============================================================================== cockpit (design 5; C8 settled from the cockpit MESH)
# C8: the reference seat region is symmetric (mean x of its vertices 2.5 mm off the centreline) and the panel within 18 mm of it ->
# seat, stick base and EYE on the centreline. The reference REFLECTOR SIGHT body IS off-centre: collimator glass at x +0.073 (right),
# headPos follows it. Rule C8 keeps the eye centred and lets the measured sight body stand where the mesh has it (right of centre).
EYE = (0.0, -0.500, 0.807)                  # (x, y, z): centreline, reference headPos fore-aft / height
REVI = dict(centre=(0.073, 0.179, 0.801), glass_box=dict(x=(0.046, 0.100), y=(0.150, 0.209), z=(0.772, 0.831)))
PANEL_Y = 0.250                             # dial faces (reference dial needles at y 0.224 .. 0.256)
PANEL_HALF_WIDTH = 0.320
PANEL_Z = (0.20, 0.65)
# flight group LEFT of centre (ours x < 0), engine group RIGHT (two of each); (x, z) of the dial centres
DIALS = dict(airspeed=(-0.184, 0.550), altimeter=(-0.164, 0.460), horizon=(-0.091, 0.563), turn_slip=(-0.108, 0.561), vsi=(0.015, 0.544),
             compass=(-0.085, 0.457), rpm_L=(0.100, 0.524), rpm_R=(0.184, 0.524), gas_temp_L=(0.124, 0.459), gas_temp_R=(0.184, 0.459),
             fuel_press_L=(0.072, 0.455), fuel_press_R=(0.246, 0.455), oil_press_L=(0.072, 0.392), oil_press_R=(0.246, 0.392),
             fuel_front=(0.122, 0.327), fuel_rear=(0.183, 0.327), clock=(-0.251, 0.340), gear_lamps=(-0.290, 0.243))
SEAT = dict(x=(-0.30, 0.30), y=(-0.854, -0.451), z=(-0.009, 0.712))   # region of the reference seat bucket + armour (bounds)
FLOOR_Z = -0.055
STICK_BASE = (0.0, -0.016, -0.079)          # pivot on the floor, centreline; grip top ~0.60 m above it
THROTTLES = dict(x=(-0.366, -0.287), y=(-0.332, -0.188), z=(0.205, 0.357))   # LEFT console, two levers side by side
# no pedals (memory nimrod-user-review-2), no ejection seat

# =============================================================================== weapons
MK108_MUZZLES = dict(UL=(-0.164, 2.983, 0.340), UR=(0.164, 2.983, 0.340), LL=(-0.330, 2.983, 0.180), LR=(0.330, 2.983, 0.180))
MK108_ROUNDS = dict(UL=100, UR=100, LL=80, LR=80)
CASE_CHUTES = [(-0.534, 2.256, -0.422), (0.519, 2.256, -0.422)]
R4M_RACK = dict(y=(-0.747, 0.379), x=(2.740, 3.709), z=(-0.291, -0.069), rails=12, toe_deg=0.0)   # LEFT rack, |x|; rails parallel
R4M_RAIL_FIRST = (3.609, -0.428, -0.231)    # (|x|, y, z) outermost rail launch point; 12 rails stepping inboard ~0.071 m, aft rise
R4M_RAIL_LAST = (2.833, -0.177, -0.325)
R4M_ROCKET = dict(length=0.812, dia=0.055, fin_span=0.242)

# =============================================================================== masses (Inference, design 3.5) and centroids (ours pre-scale)
# (part, kg, (|x| or 0, y, z) centroid, mirrored?) - the game mass = parts + fuel + ammo + stores.
# R0 review: with the first centroids (nacelle y 0.40, root -0.35, tanks 0.85 / -1.65 / -2.75) the CoM sat 0.002 m ahead of the main
# axle at full fuel without ammo (tail-sit); these are the reviewed centroids + 70 kg front armour counted in fus_nose (design 3.5 note).
MASSES = [
    ('nacelle', 850.0, (2.172, 0.750, -0.740), True),   # Jumo 004B 745 kg dry + cowl / intake / starter / accessories; CG ~1.3 m aft of the lip (compressor + cans)
    ('root', 1075.0, (0.0, -0.100, 0.000), False),      # centre fuselage, carry-through, cockpit, pilot 80, armour ~150, radio, oil
    ('fus_nose', 450.0, (0.0, 2.450, -0.050), False),   # 4 x MK 108 (58 each), empty ammo boxes, nose gear 60, skin, + the 70 kg front armour bulkhead (R0: moved from root)
    ('wing_inner', 260.0, (1.600, 0.000, -0.300), True),  # incl. main leg + wheel 90
    ('wing_outer', 140.0, (4.000, -0.450, 0.000), True),
    ('wing_tip', 20.0, (5.900, -0.750, 0.210), True),
    ('fus_rear', 220.0, (0.0, -3.200, 0.150), False),
    ('fus_tail', 120.0, (0.0, -5.400, 0.600), False),
    ('stab', 35.0, (0.900, -5.300, 0.826), True),
    ('elevator', 10.0, (0.900, -5.850, 0.826), True),
    ('rudder', 15.0, (0.0, -6.000, 1.300), False),
    ('aileron', 15.0, (4.800, -1.250, 0.120), True),
    ('flap_in', 15.0, (1.350, -1.050, -0.300), True),
    ('flap_out', 15.0, (3.100, -1.050, -0.150), True),
]
FUEL_DENSITY = 0.82                         # kg/L J2 (Inference)
TANKS = [                                   # (name, litres, part, centroid (x, y, z))
    ('front_main', 900.0, 'root', (0.0, 1.000, -0.050)),   # between the gun bay (y 1.45) and the cockpit
    ('under_seat', 170.0, 'root', (0.0, -0.550, -0.200)),
    ('rear_main', 900.0, 'root', (0.0, -1.250, 0.050)),    # directly behind the seat back
    ('rear_aux', 600.0, 'fus_rear', (0.0, -2.150, 0.000)),  # the tail-heavy tank (HIST)
]
AMMO = dict(kg=173.0, rounds=360, centroid=(0.0, 1.900, -0.050))     # 360 x 0.48 kg with links (Inference), boxes behind the guns
R4M_STORE = dict(kg_per_rack=67.0, centroid=(3.225, -0.180, -0.180))  # 12 x 3.85 + 21 kg rack, per side
PILOT_IN_ROOT = True                        # the 80 kg pilot is inside 'root'


def parts_mass():
    return sum(m * (2 if mir else 1) for n, m, c, mir in MASSES)


def mass_items(fuel_frac=0.8, ammo_frac=1.0, racks=False, tank_fracs=None):
    """(kg, (x, y, z)) items in ours PRE-SCALE for a loading case; tank_fracs overrides the uniform fill per tank name."""
    items = []
    for n, m, c, mir in MASSES:
        if mir:
            items += [(m, (-c[0], c[1], c[2])), (m, (c[0], c[1], c[2]))]
        else:
            items.append((m, c))
    for n, L, part, c in TANKS:
        f = (tank_fracs or {}).get(n, fuel_frac)
        items.append((L * FUEL_DENSITY * f, c))
    items.append((AMMO['kg'] * ammo_frac, AMMO['centroid']))
    if racks:
        c = R4M_STORE['centroid']
        items += [(R4M_STORE['kg_per_rack'], (-c[0], c[1], c[2])), (R4M_STORE['kg_per_rack'], c)]
    return items


def com(items):
    M = sum(m for m, c in items)
    return M, tuple(sum(m * c[i] for m, c in items) / M for i in range(3))


# =============================================================================== derived planform (pre-scale; x K for built)
def chord(ax):
    return lin(WING, ax, 1) - lin(WING, ax, 2)


def wing_area_pre(n=2000):
    """both halves, centreline chord carried in (the reference measurement's second method: 20.17 m^2 pre-scale)."""
    s = 0.0
    for k in range(n):
        a = HALF_SPAN * (k + 0.5) / n
        s += chord(a) * HALF_SPAN / n
    return 2 * s


def mac_pre(n=2000):
    """mean aerodynamic chord over the half wing incl. the carried-in centre: (length, y of its leading edge, |x| station)."""
    A = C2 = YL = XS = 0.0
    for k in range(n):
        a = HALF_SPAN * (k + 0.5) / n; c = chord(a); da = HALF_SPAN / n
        A += c * da; C2 += c * c * da; YL += lin(WING, a, 1) * c * da; XS += a * c * da
    return C2 / A, YL / A, XS / A


def pct_mac(y_cg):
    c, yle, _ = mac_pre()
    return (yle - y_cg) / c * 100.0


# built-scale headline numbers (design 2 rows)
SPAN = 2 * HALF_SPAN * K
LENGTH = (NOSE_Y - TAIL_Y) * K
HEIGHT = HEIGHT_GEAR_DOWN * K
TRACK = MAIN_TRACK * K
WHEELBASE_BUILT = WHEELBASE * K

# =============================================================================== R3 exterior detail (design 14 R3, 4.4-4.7)
# Ship-gated aircraft: these switch the R3 geometry / maps on for the dev packs; False rebuilds the R2d model (the R3 CHECK rows then report
# 'off'). Each one stays switchable until its live probe passes (STATUS / design 14 R3 note).
R3_COVES = True            # control surfaces: rounded nose on the hinge line, 10 mm chordwise gap, hinge shroud under the gap
R3_DETAIL = True           # nacelle compressor stage / oil ring / starter handle / heat tint, blast tubes, chutes, pitot, FuG 16 mast + wire,
                           # FuG 25a rod, nav-light lenses, nose-leg landing light, main-leg covers, well structure
R3_DOORS = True            # main well doors (two, centreline hinge, 85 deg) + nose bay doors (two, bay edges); Unity LandingGear.gearDoors
R3_MAPS = True             # baked panel lines / fasteners / walkways / slat seams: normal + AO + base-colour lines in the skin atlas
GAP_R3 = 0.010             # chordwise hinge gap (pre-scale m) between the wing's cove wall and the control-surface nose
# R3a art fix-up (review of the R3 renders): windscreen with a flat armoured front panel + side panes, cockpit panel / coaming / bulkhead
# inside the hull, Jumo intake (dark duct + stage, large forward Riedel bullet, recessed handle), smooth-by-angle normals, one full-width
# nose-bay door hinged on the left edge, main wells split by a keel, main-leg wheel covers, FuG 16 wire to the fin top. False = the R3 model.
R3A_ART = True
# R4 (design 5, 3.2, 14 R4): the period cockpit (me262_cockpit.r4_objects, layout me262_ck_layout, dial atlas
# textures/make_cockpit_art_me262.py; closed cockpit-layer shell: lined tub, full forward bulkhead, coaming to the skin), the moving slats
# (slat_* objects on the wing parts, driven by the ME262Cockpit plugin piece) and the R4 exterior fixes (design 14 R4 list). False = the
# R3b model (box cockpit, no slat objects).
R4_COCKPIT = True
R4_SLATS = True
R4_EXTERIOR = True
# R4a art fix-up (review of the R4 renders, one pass): cockpit consoles / walls / pedestal populated after the reference layout (gear + flap
# group with the gear lamps on the left forward console, fuel cocks, ignition switches, trim hand wheels, canopy and emergency handles,
# fuse strips, oxygen regulator, weapons box), main panel regrouped (blind-flying group left; engine group right: two large rpm dials over a
# 4 + 4 + 2 block with coloured rings, two gas-pressure dials added), switch strip with selector lamps, upright Revi 16B body, metal throttle
# levers with coloured knobs, armoured glass kept >= 5 mm off the windscreen, slat sections with a 10 mm break and strip end caps.
# False = the R4 model.
R4A_ART = True
# R4 carry-over a (MK 108 cockpit glow): ME262Build R4SmallFlash cuts the flash quads to 0.30-0.50 m, 0.45 m ahead of each port; the model
# check casts the eye rays to a ball of this radius (m) at this distance ahead (m) and compares with the R3 flash (0.6 m ball at +0.30 m).
MK108_FLASH_R4 = (0.25, 0.45)
# R5 internals and damage (design 11, 14 R5). False = the R4b model (R4 cockpit, R1-R3 internals).
#  - internal structure: fuselage end frames set back R5_SETBACK from every break (open 30 mm frames), intermediate frames and four longerons
#    in fus_rear / fus_tail, the solid tail bulkhead replaced by an open frame; wing front / rear spars through every wing part (ending
#    R5_STUB short of each break plane), open ribs (end ribs set back R5_RIB_SETBACK), stab spar + ribs; 'structure' = RLM 02 primer
#  - Jumo 004B internals in each nacelle (intake housing, compressor casing with 8 stage rings, accessory gearbox, six combustion cans,
#    turbine casing, jet pipe, three mounts) inside an inward-facing inner shell (holes in the cowl no longer show the sky)
#  - fuel cells (front 900 L / rear 900 L in root, rear auxiliary 600 L in fus_rear) as rounded conformal cells in 'tank' with straps
#  - nose: MK 108 receivers + feed chutes, ammo boxes staggered, front armour plate; fus_rear: FuG 16ZY rack, battery, oxygen bottles
#  - seam backing: inner-skin faces within 25 mm of a break plane -> metal_dark, plus a dark band 4.6-5.4 mm under the outer skin from
#    0.5 to 25 mm inside every break end (each half leaves with its own part); no new skin faces (the livery atlas is unchanged)
R5_INTERNALS = True
R5_SETBACK = 0.10          # end frame / end rib distance from its break plane (pre-scale; A6M2 r8o END_FRAME_SETBACK)
R5_RIB_SETBACK = 0.16      # wing / stab end ribs: past the 0.15 m C10 window (thin sections: an open rib still covers much of the view)
R5_STUB = 0.030            # spars / longerons end this far short of a break plane (C6: >= 15 mm; > 25.5 mm keeps their end caps out of the C8 band)
R5_SEAM = (0.0005, 0.025, 0.0046, 0.0054)   # band: from / to inside the plane (m), depth under the outer skin from / to (m), built frame
R4B_SKIN = (13357, '5ea70c8e927f')          # R4b skin: face count + UV/position hash (R5 must not change the livery atlas)
# r5r6c (2026-12-06, r5r6_b item 7): the canopy frames' faces that look toward the pilot's eye and the armoured-glass sealing frame (the
# 'glare shield box' above the coaming) were 'frame' light grey; period interiors were RLM 66 -> those faces take 'ck_grey'. Material slots
# only: no vertex, face or UV changes (the livery atlas and the skin hash stay as R4b).
R5R6C_FRAME_DARK = True
# r8h (2026-12-12, user after flying r8g: the right tailplane tip "looks like someone could snap that off with their bare hands"; "fix
# the tips ... as close to the reference model as you can"). r8g lofted the stab straight from |x| 1.70 to a 12 cm flat ring of ZERO
# thickness at 1.823 (an angular 7 cm wedge outboard of the elevator, knife edge at the tip, and the 4 mm solidify skin crossed through it
# so the dark inner paint showed at the tip). The fin top (2.00 -> 2.114) and the wing tip (6.00 -> 6.139) were the same straight
# wedge thinning to zero. Measured on the visual reference (study folder r8h, docs/me262_design.md 'r8h tail tips'): every tip is a
# rounded planform with real thickness to within ~1 cm of the end and a small rounded rim (thickness 17-20 mm at 0.8-1 cm from the end).
# The rows below are those measurements (pre-scale, ours frame); the last row of each is the zero-thickness rim of the rounded cap.
# The elevator now ends at |x| 1.669 (reference 1.669; r8g 1.75), so the fixed tip outboard of it is 15 cm wide and 55 mm thick at
# its inner wall (r8g: 7 cm, 30 mm -> 0). Geometry only: the aero tables (WING for wing area / MAC / the flight model) are unchanged,
# the wing tip uses WING_GEOM for the mesh, panel lines and liveries. False rebuilds the r8g model.
R8H_TIPS = True
STAB_R8G = list(STAB)
FIN_R8G = list(FIN)
STAB_TIP_R8H = [(1.720, -5.314, -5.911, 0.048), (1.740, -5.331, -5.888, 0.043), (1.760, -5.358, -5.860, 0.0375),
                (1.780, -5.387, -5.817, 0.032), (1.790, -5.411, -5.789, 0.029), (1.800, -5.435, -5.758, 0.025),
                (1.810, -5.459, -5.707, 0.020), (1.815, -5.494, -5.682, 0.0177),
                # rounded cap: thickness 17.7 mm x sqrt(1 - (d / 8 mm)^2), planform closing onto the reference rim x -5.551 .. -5.657
                (1.8185, -5.512, -5.673, 0.0159), (1.8210, -5.527, -5.666, 0.0117), (1.8222, -5.538, -5.662, 0.0077),
                (1.8228, -5.545, -5.659, 0.0039), (1.8230, -5.551, -5.657, 0.000)]
FIN_TIP_R8H = [(2.050, -5.605, -6.105, 0.027), (2.080, -5.679, -6.061, 0.022), (2.100, -5.750, -6.005, 0.015),
               # rounded top: fin nose closes at ~2.111 ahead of the hinge, the rudder top rises to the 2.114 rim (reference 2.1138)
               (2.104, -5.770, -5.990, 0.0125), (2.108, -5.795, -5.965, 0.0085), (2.111, -5.830, -5.935, 0.005),
               (2.113, -5.860, -5.915, 0.002), (2.114, -5.875, -5.905, 0.000)]
WING_TIP_R8H = [(5.950, -0.5708, -1.330, 0.2135, 0.2085, 0.0922),      # TE rounding begins on the tip part (reference TE 5.90 -1.389, 5.95 -1.350)
                (6.050, -0.617, -1.222, 0.2212, 0.2186, 0.095), (6.080, -0.645, -1.143, 0.2225, 0.2208, 0.094),
                (6.100, -0.682, -1.094, 0.2233, 0.2222, 0.099), (6.120, -0.736, -1.013, 0.2242, 0.2236, 0.097),
                (6.130, -0.778, -0.973, 0.2246, 0.2244, 0.100),
                # rounded cap: thickness 19.5 mm x sqrt(1 - (d / 9 mm)^2), closing onto a 6 cm rim around the reference tip point x -0.89
                (6.1335, -0.795, -0.960, 0.2247, 0.2246, 0.109), (6.1365, -0.818, -0.945, 0.2249, 0.2248, 0.106),
                (6.1380, -0.838, -0.933, 0.2250, 0.2249, 0.094), (6.1387, -0.852, -0.925, 0.2250, 0.2250, 0.068),
                (6.1390, -0.860, -0.920, 0.2250, 0.2250, 0.000)]
STAB_TIP_FIXED_X = 1.669     # elevator outer end / fixed-tip inner wall (|x|, pre-scale; reference elevator0 outer rib 1.669)
WING_GEOM = list(WING)
# r8h review fix (2026-12-12, offline review of r8h: NOT PASS). (1) sky showed through the 9 mm slot between the elevator's outer end
# and the fixed tip, over its whole chord (the reference is closed there); (2) the fixed tip's aft finger beside the elevator end was
# thin (the closed NACA trailing edge: 2-13 mm at y -5.75 against 6-20 mm on the reference); (3) the tip outline was visibly faceted;
# (4) a small notch where the leading edge meets the cap. Fix, all geometry only, behind this flag (False rebuilds the r8h model):
#  - the elevator's outer end gap is ELEV_GAP_OUT (5 mm, model check window 4-12 mm; the hinge axis is pure x, so the end rib keeps its
#    x at every deflection and cannot reach the wall), and a 2 mm dark web on the chord plane fills the slot from the cove wall to 1 cm
#    short of the trailing edge (part of shroud_elevator: static, metal_dark, like the hinge shroud). From above / below one sees a dark
#    panel line, never the sky;
#  - outboard of the elevator end the section's aft part follows a fuller law: past the chord fraction fm the half-thickness is
#    t/2 * (1 - u^p)^q (u = 0 at fm, 1 at the TE), blended in from the 1.669 wall (0, so the wall still matches the elevator end) to full
#    at x1. p, q, fm, x1 fitted to 82 reference thickness probes on the fixed tip (study r8h_fix/fit.py): RMS 3.4 mm, r8h 3.9 mm, with
#    the aft finger (y -5.75 world, |x| 1.832-1.844) 22 / 19 / 17 / 14 mm (reference 20 / 19 / 18 / 14; r8h 15 / 13 / 10 / 7);
#  - the tip planform and the thickness rows outboard of 1.70 are smoothed and re-sampled so no outline segment is longer than TIP_STEP;
#    the measured rows stay the input (STAB_TIP_R8H). Leading edge: the measured LE turned in three lumps (1.74, 1.78, 1.81, with a
#    slight reverse turn at 1.815 = the notch) -> a curve whose tangent angle runs smoothly (monotone cubic in arc length) from the inboard
#    LE sweep at 1.70 to -y at the rim corner, fitted to the measured LE rows (STAB_LE_FIT; study r8h_fix/fit_outline2.py: max 2.5 mm,
#    RMS 1.3 mm off the rows, ends on the rim corner within 0.01 mm). Trailing edge and thickness: Chaikin (5 passes, ends kept).
R8H_TIP_FIX = True
STAB_TIP_LAW = (3.0, 0.6, 0.30, 1.72)       # p, q, fm, x1 (|x| where the full law applies)
ELEV_GAP_OUT = 0.005                        # elevator outer-end gap (pre-scale m)
TIP_STEP = 0.007                            # max outline segment (pre-scale m) between re-sampled tip stations


def _chaikin(pts, n):
    for _ in range(n):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out.append(tuple(0.75 * p + 0.25 * q for p, q in zip(a, b)))
            out.append(tuple(0.25 * p + 0.75 * q for p, q in zip(a, b)))
        out.append(pts[-1])
        pts = out
    return pts


def _branch(pts):
    """dense smoothed polyline (monotone in x) -> f(x) by linear interpolation."""
    d = _chaikin([tuple(p) for p in pts], 5)

    def f(x):
        if x <= d[0][0]:
            return d[0][1]
        for a, b in zip(d, d[1:]):
            if a[0] <= x <= b[0]:
                return a[1] + (b[1] - a[1]) * ((x - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0)
        return d[-1][1]
    return f


STAB_LE_FIT = (0.29162, (0.45968, 0.6113, 0.78515))     # arc length (m), tangent-angle fraction at 1/4, 1/2, 3/4 of it


def _pchip(xs, ys):
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        i = min(max(0, int((x - xs[0]) / (xs[-1] - xs[0]) * (n - 1))), n - 2)
        t = (x - xs[i]) / h[i]
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1]
                + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return f


def _le_fit_branch(rows, inboard, fit=STAB_LE_FIT, n=400):
    """the smooth LE: tangent angle from the inboard sweep (row `inboard` -> first row) to -y, shape `fit`; ends exactly on the rim corner."""
    L, q = fit
    th0 = math.atan2(rows[0][1] - inboard[1], rows[0][0] - inboard[0])
    th1 = -math.pi / 2
    g = _pchip([0.0, 0.25, 0.5, 0.75, 1.0], [0.0] + list(q) + [1.0])
    x, y = rows[0][0], rows[0][1]
    pts = [(x, y)]
    for i in range(n):
        th = th0 + (th1 - th0) * g((i + 0.5) / n)
        x += L / n * math.cos(th)
        y += L / n * math.sin(th)
        pts.append((x, y))
    ex, ey = rows[-1][0] - pts[-1][0], rows[-1][1] - pts[-1][1]        # < 0.1 mm: spread along the curve so it lands on the corner
    pts = [(px + ex * k / n, py + ey * k / n) for k, (px, py) in enumerate(pts)]

    def f(xq):
        if xq <= pts[0][0]:
            return pts[0][1]
        for a, b in zip(pts, pts[1:]):
            if a[0] <= xq <= b[0]:
                return a[1] + (b[1] - a[1]) * ((xq - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0)
        return pts[-1][1]
    return f


def smooth_tip_rows(rows, step=TIP_STEP, inboard=None):
    """rows (x, le, te, t) from the 1.70 row to the rim -> re-sampled smooth rows (same first and last row)."""
    fl, ft, fth = (_branch([(r[0], r[c]) for r in rows]) for c in (1, 2, 3))
    if inboard is not None:
        fl = _le_fit_branch(rows, inboard)
    x0, x1 = rows[0][0], rows[-1][0]
    out, x = [tuple(rows[0])], x0
    while True:
        h = 1e-5
        sl = max(abs(fl(min(x + h, x1)) - fl(max(x - h, x0))), abs(ft(min(x + h, x1)) - ft(max(x - h, x0)))) / (2 * h)
        dx = min(max(step / math.sqrt(1 + sl * sl), 0.00015), 0.010)
        x = round(x + dx, 5)
        if x >= x1 - 0.0001:
            break
        out.append((x, round(fl(x), 5), round(ft(x), 5), round(fth(x), 5)))
    out.append(tuple(rows[-1]))
    return out


STAB_TIP_R8H_FIX = smooth_tip_rows([r for r in STAB_R8G if r[0] == 1.700] + STAB_TIP_R8H, inboard=[r for r in STAB_R8G if r[0] == 1.500][0])
if R8H_TIPS:
    STAB = [r for r in STAB_R8G if r[0] <= 1.700] + (STAB_TIP_R8H_FIX[1:] if R8H_TIP_FIX else STAB_TIP_R8H)
    FIN = [r for r in FIN_R8G if r[0] <= 2.000] + FIN_TIP_R8H
    WING_GEOM = sorted([r for r in WING if r[0] <= 6.000] + WING_TIP_R8H, key=lambda r: r[0])     # the 5.95 row sits between WING's 5.80 / 6.00
# r8h: the new tip stations add skin faces, so smart_project re-packs the livery atlas; every livery is re-baked on it (me262_liveries.py)
# and the R5 atlas row now pins this build (deterministic: two builds, same hash). R4B_SKIN stays as the record of the R4b-R8g atlas.
R8H_SKIN = (14452, 'e608aec3a6f0')
R8H_FIX_SKIN = (16036, 'fc2aa4bc9985')    # r8h review fix: the smoothed / re-sampled stab tip stations re-pack the atlas once more (re-baked)
ATLAS_SKIN = (R8H_FIX_SKIN if R8H_TIP_FIX else R8H_SKIN) if R8H_TIPS else R4B_SKIN
# 2026-12-24 user review: cockpit rebuild (me262_ck2.py, me262_ck_decals.py, textures/make_cockpit_art_ck2.py, textures/bake_ck_atlas_me262.py).
# True = the rebuilt cockpit with its own atlas and the cockpit-view canopy set (ckcanopy_*); False = the R4a cockpit.
CK2 = True
