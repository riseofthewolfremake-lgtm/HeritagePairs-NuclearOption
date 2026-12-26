"""Me 262 R4 cockpit: the shared layout table, pure Python (no bpy / mathutils).

Read by blender/me262/me262_cockpit.py (geometry, dial UVs), blender/me262/textures/make_cockpit_art_me262.py (procedural dial atlas, our own
stroke font) and the plugin mirror tools/stub_tests_me262_r4.py (ME262Math in src/B25H.Instruments/ME262Cockpit.cs), so the painted scales,
the needle rest poses and the plugin's value -> angle maps stay in one place.

Frame: pre-scale metres, Blender (x right, y nose, z up); me262_geom.P() applies K. Stations are our own, laid out on the me262_spec
numbers (EYE, PANEL_Y, the DIALS table measured in R0 on the reference mesh as a VISUAL reference only, design 5 / C8); the R4 dial
positions keep the spec groups (flight left, engines right in L / R pairs) within ~10 %, spaced so no two bezels overlap (stub row).

Movers (ME262Cockpit.cs; Unity local +X toward the pilot, rest pose = the scale's first value, + angle = clockwise as seen by the pilot, the
A6M2 / Nimrod convention verified in game): gauge_<id>_needle, gauge_<id>_needle_short (altimeter 10 km hand, clock hour hand),
gauge_turn_ball, gauge_compass_card (the card turns -heading under the lubber line), gauge_lamp_<L|N|R>_<red|green>_on (lamp glow:
scale 1 = lit, 0 = dark; the dark lens stays), slat_<in|out>_<L|R> (slat_* in the wing generator; the plugin moves them, design 3.2).
"""
import math
try:
    import me262_spec as _S
    R4A = bool(getattr(_S, 'R4A_ART', False))
    CK2 = R4A and bool(getattr(_S, 'CK2', False))     # 2026-12-24 user review: cockpit rebuild (me262_ck2.py)
except ImportError:      # pragma: no cover (the layout is always read next to me262_spec)
    R4A = CK2 = False

# ------------------------------------------------------------------------------------------------ structure
PANEL_Y = 0.250                      # dial faces (me262_spec.PANEL_Y)
PANEL_T = 0.012                      # panel plate (face at PANEL_Y, back at PANEL_Y + PANEL_T)
PANEL_Z = (0.270, 0.650)             # main panel plate (flight + engine groups)
SUB = dict(z0=0.060, z1=0.270, half=0.175, y=0.262)                     # lower panel (switches, lamp row, tac screen), 12 mm recessed
BULKHEAD_Y = 0.300                   # closed forward bulkhead (full hull section, keel to the glass line): R4 cockpit-layer closure
COAMING = dict(y0=0.236, y1=0.420, z=0.650, t=0.030, lip=0.014)          # padded coaming over the panel, out to the windscreen sill
FLOOR_Z = -0.055
TUB_Y = (-0.95, 0.30)
# Revi 16B: body on its own column right of centre (me262_spec.REVI, C8: the measured sight stands right of the centreline), combiner
# glass on two posts, see-through (own faint transparent material), reticle ring + cross on the glass (emissive, period orange)
REVI = dict(x=0.073, body_y=(0.120, 0.300), body_z=(0.700, 0.770), half=0.032, column_y=0.272,
            glass_y=(0.150, 0.209), glass_z=(0.772, 0.831), glass_half=0.027, post_r=0.004, lamp_r=0.022)
# armoured glass block: 90 mm (real) laminated block behind the flat windscreen front panel; ours sits 8 mm behind the front pane
ARMOUR = dict(gap=0.008, t=0.060, inset=0.020, frame=0.010)
if R4A:
    ARMOUR = dict(gap=0.014, t=0.060, inset=0.020, frame=0.010)     # R4a review item 4: >= 5 mm off the windscreen panes
# seat: our own aluminium bucket on the centreline, armoured back + head plate (me262_spec.SEAT region)
SEAT = dict(y_front=-0.470, y_back=-0.840, pan_z=0.040, w=0.400, back_top=0.620, head=(0.600, 0.800, 0.130), side_h=0.120)
# stick: fixed floor mount (ck_stick_base) + pivoting column (ck_stick, origin = the pivot), KG 13-style grip (spade top, trigger, button hood)
STICK = dict(pivot=(0.0, -0.016, -0.040), base_r=0.055, boot_h=0.060, length=0.560, rake=-0.060, grip_h=0.110, grip_w=0.034)
JOY_RANGE = 14.0                     # Cockpit.Joystick range (deg): localEulerAngles = (pitch x range, 0, -roll x range)
# throttles: TWO levers on one shaft (ck_throttles, origin on the shaft, Cockpit.Throttle rotation range 40: lever top forward with throttle)
THROT = dict(x=(-0.345, -0.290), pivot_y=-0.260, pivot_z=0.215, length=0.150, rest_deg=-20.0, knob_r=0.013)   # R4 review: 55 mm apart, two knobs read as two levers
THROT_RANGE = 40.0
QUAD = dict(x=(-0.372, -0.264), y=(-0.360, -0.140), z=(0.170, 0.215))   # quadrant box under the levers (fixed, ck_consoles)
CONSOLE_L = dict(x0=-0.360, x1=-0.255, y=(-0.700, 0.120), z=0.170)
CONSOLE_R = dict(x0=0.255, x1=0.360, y=(-0.700, 0.120), z=0.170)
TRIM = dict(x=-0.330, y=-0.500, z=0.205, r=0.075, w=0.018)               # stabiliser trim wheel, outboard on the left console, rim upright
SELECTORS = dict(flap=(-0.300, -0.050), gear=(-0.300, 0.040))           # (x, y) on the left console, z = console top
RADIO = dict(x=(0.265, 0.355), y=(-0.150, 0.080), z=(0.170, 0.310))     # FuG 16ZY control box, right console
OXYGEN = dict(x=0.310, y=-0.330, z=0.230, r=0.030)
ELECTRICS = dict(x=(0.265, 0.355), y=(-0.640, -0.420), z=(0.170, 0.215))
TAC = dict(x=0.110, z=0.175, w=0.120, h=0.080)                          # compact retrofit tac screen, low right on the lower panel (design 5)
LAMPS = dict(x0=-0.150, z=0.235, dx=0.026, dz=0.022, r=0.008, y=SUB['y'])   # gear lamp block (L, N, R columns; red row over green row)
FLAP_IND = dict(x=-0.240, z=0.330)
if R4A:
    # R4a (review item 2): the gear / flap group stands on the LEFT forward console (reference: gear and flap lamps on the left lower console,
    # me262_spec.DIALS gear_lamps (-0.290, 0.243)); a box from the console top to z 0.36 with its face toward the pilot at y 0.0; the lamps
    # sit on that face (their frames still face -y like every gauge mover). Selectors move aft of it on the console top.
    GEARBOX = dict(x=(-0.355, -0.238), y=(0.000, 0.240), z=(0.170, 0.360))
    LAMPS = dict(x0=-0.325, z=0.318, dx=0.028, dz=0.024, r=0.008, y=GEARBOX['y'][0])
    SELECTORS = dict(flap=(-0.305, -0.095), gear=(-0.305, -0.035))
    FUELCOCKS = [(-0.322, 0.110, 'ck_yellow'), (-0.272, 0.110, 'ck_blue')]          # T-handles on the gear box top (fuel cocks)
    SWITCH_L = dict(x=-0.360, y=(-0.135, -0.012), z=(0.228, 0.335))                 # ignition / fuel-pump switch panel on the left wall
    TRIM2 = dict(x=-0.349, y=-0.640, z=0.250, r=0.045, w=0.012)                     # rudder trim hand wheel on the left wall, aft
    HANDLE_L = dict(x=-0.360, y=-0.450, z=0.335)                                    # red canopy-jettison T-handle out of the left wall
    RADIO = dict(x=(0.265, 0.355), y=(-0.420, -0.190), z=(0.170, 0.310))            # FuG 16ZY box aft on the right console
    OXYGEN = dict(x=(0.270, 0.352), y=(-0.600, -0.480), z=(0.170, 0.235), knob_r=0.026)
    ELECTRICS = dict(x=(0.265, 0.355), y=(-0.695, -0.615), z=(0.170, 0.200))
    FUSES = dict(x=0.360, y=(-0.120, 0.215), z=(0.255, 0.315), n=14)                 # two fuse strips on the right wall, forward
    EMERG_R = dict(x=0.310, y=(-0.010, 0.050), z=0.170)                              # red emergency lever (gear / flap emergency) right console
    PLACARDS_R = [(-0.560, 0.300), (-0.470, 0.300)]                                 # (y, z) placards on the right wall
    WEAPONS = dict(x=(-0.088, 0.038), z=(0.092, 0.212), y=0.200)                     # weapons box ("Scharf" / "Dauerfeuer") on the lower panel
    STRIP = dict(x=(-0.128, -0.008), z=(0.362, 0.400))                               # main-panel switch strip with the selector lamps

# ------------------------------------------------------------------------------------------------ dials
# id: x, z (face centre on the panel), r (face radius), movers [(suffix, kind)], zero (rest angle of the needle, deg clockwise from 12
# o'clock), scale key, label (German, our stroke font), unit
DIALS_R4 = {
    # flight group, left of centre
    'asi':      dict(x=-0.195, z=0.555, r=0.037, movers=[('needle', 'needle')], zero=-150, scale='asi', label='KM/H', title='FAHRT'),
    'turn':     dict(x=-0.100, z=0.560, r=0.037, movers=[('needle', 'needle'), ('ball', 'ball')], zero=0, scale='turn', label='', title='WENDEZEIGER'),
    'vsi':      dict(x=-0.008, z=0.550, r=0.036, movers=[('needle', 'needle')], zero=-90, scale='vsi', label='M/S', title='STEIGEN'),
    'alt':      dict(x=-0.195, z=0.460, r=0.037, movers=[('needle', 'needle'), ('needle_short', 'short')], zero=0, scale='alt', label='KM', title='HÖHE'),
    'compass':  dict(x=-0.100, z=0.462, r=0.035, movers=[('card', 'card')], zero=0, scale='compass', label='', title='KURS'),
    'afn2':     dict(x=-0.020, z=0.462, r=0.026, movers=[('needle', 'needle')], zero=0, scale='afn2', label='', title='AFN 2'),
    'clock':    dict(x=-0.250, z=0.370, r=0.026, movers=[('needle', 'needle'), ('needle_short', 'short')], zero=0, scale='clock', label='', title='UHR'),
    'flap':     dict(x=-0.170, z=0.370, r=0.026, movers=[('needle', 'needle')], zero=-90, scale='flap', label='GRAD', title='KLAPPEN'),
    # engine group, right of centre: L / R pairs
    'rpm_L':    dict(x=0.095, z=0.545, r=0.036, movers=[('needle', 'needle')], zero=-150, scale='rpm', label='U/MIN', title='DREHZAHL L'),
    'rpm_R':    dict(x=0.185, z=0.545, r=0.036, movers=[('needle', 'needle')], zero=-150, scale='rpm', label='U/MIN', title='DREHZAHL R'),
    'gas_L':    dict(x=0.110, z=0.460, r=0.028, movers=[('needle', 'needle')], zero=-135, scale='gas', label='°C', title='GASTEMP L'),
    'gas_R':    dict(x=0.185, z=0.460, r=0.028, movers=[('needle', 'needle')], zero=-135, scale='gas', label='°C', title='GASTEMP R'),
    'fuelp_L':  dict(x=0.045, z=0.462, r=0.020, movers=[('needle', 'needle')], zero=-135, scale='fuelp', label='KG/CM²', title='KST-DRUCK L'),
    'fuelp_R':  dict(x=0.250, z=0.462, r=0.020, movers=[('needle', 'needle')], zero=-135, scale='fuelp', label='KG/CM²', title='KST-DRUCK R'),
    'oilp_L':   dict(x=0.060, z=0.390, r=0.020, movers=[('needle', 'needle')], zero=-135, scale='oilp', label='KG/CM²', title='SCHMIERSTOFF L'),
    'oilp_R':   dict(x=0.240, z=0.390, r=0.020, movers=[('needle', 'needle')], zero=-135, scale='oilp', label='KG/CM²', title='SCHMIERSTOFF R'),
    'fuel_front': dict(x=0.118, z=0.330, r=0.026, movers=[('needle', 'needle')], zero=-135, scale='fuel', label='LTR', title='VORN'),
    'fuel_rear':  dict(x=0.187, z=0.330, r=0.026, movers=[('needle', 'needle')], zero=-135, scale='fuel', label='LTR', title='HINTEN'),
}
# R4a (review item 2): the reference grouping. Blind-flying group left (ASI / turn / VSI over altimeter / compass / AFN 2, clock + flap under
# it beside the switch strip); engine group right: the two large rpm dials on top, then 4 + 4 + 2 small dials: gas pressure / gas
# temperature (black bezels), fuel / oil pressure (red / yellow rings), fuel contents (yellow rings). ring = bezel material.
_N = [('needle', 'needle')]
DIALS_R4A = {
    'asi':      dict(x=-0.205, z=0.570, r=0.037, movers=_N, zero=-150, scale='asi', label='KM/H', title='FAHRT'),
    'turn':     dict(x=-0.114, z=0.570, r=0.038, movers=[('needle', 'needle'), ('ball', 'ball')], zero=0, scale='turn', label='', title='WENDEZEIGER'),
    'vsi':      dict(x=-0.024, z=0.570, r=0.036, movers=_N, zero=-90, scale='vsi', label='M/S', title='STEIGEN'),
    'alt':      dict(x=-0.205, z=0.470, r=0.037, movers=[('needle', 'needle'), ('needle_short', 'short')], zero=0, scale='alt', label='KM', title='HÖHE'),
    'compass':  dict(x=-0.115, z=0.470, r=0.037, movers=[('card', 'card')], zero=0, scale='compass', label='', title='KURS'),
    'afn2':     dict(x=-0.030, z=0.470, r=0.026, movers=_N, zero=0, scale='afn2', label='', title='AFN 2'),
    'clock':    dict(x=-0.225, z=0.380, r=0.024, movers=[('needle', 'needle'), ('needle_short', 'short')], zero=0, scale='clock', label='', title='UHR'),
    'flap':     dict(x=-0.160, z=0.380, r=0.024, movers=_N, zero=-90, scale='flap', label='GRAD', title='KLAPPEN'),
    'rpm_L':    dict(x=0.095, z=0.565, r=0.040, movers=_N, zero=-150, scale='rpm', label='U/MIN', title='DREHZAHL L'),
    'rpm_R':    dict(x=0.200, z=0.565, r=0.040, movers=_N, zero=-150, scale='rpm', label='U/MIN', title='DREHZAHL R'),
    'gasp_L':   dict(x=0.072, z=0.475, r=0.0215, movers=_N, zero=-135, scale='gasp', label='KG/CM²', title='GASDRUCK L'),
    'gas_L':    dict(x=0.131, z=0.475, r=0.0215, movers=_N, zero=-135, scale='gas', label='°C', title='GASTEMP L'),
    'gas_R':    dict(x=0.190, z=0.475, r=0.0215, movers=_N, zero=-135, scale='gas', label='°C', title='GASTEMP R'),
    'gasp_R':   dict(x=0.249, z=0.475, r=0.0215, movers=_N, zero=-135, scale='gasp', label='KG/CM²', title='GASDRUCK R'),
    'fuelp_L':  dict(x=0.072, z=0.405, r=0.0215, movers=_N, zero=-135, scale='fuelp', label='KG/CM²', title='KST-DRUCK L', ring='ck_red'),
    'oilp_L':   dict(x=0.131, z=0.405, r=0.0215, movers=_N, zero=-135, scale='oilp', label='KG/CM²', title='SCHMIERSTOFF L', ring='ck_yellow'),
    'oilp_R':   dict(x=0.190, z=0.405, r=0.0215, movers=_N, zero=-135, scale='oilp', label='KG/CM²', title='SCHMIERSTOFF R', ring='ck_yellow'),
    'fuelp_R':  dict(x=0.249, z=0.405, r=0.0215, movers=_N, zero=-135, scale='fuelp', label='KG/CM²', title='KST-DRUCK R', ring='ck_red'),
    'fuel_front': dict(x=0.128, z=0.335, r=0.0235, movers=_N, zero=-135, scale='fuel', label='LTR', title='VORN', ring='ck_yellow'),
    'fuel_rear':  dict(x=0.193, z=0.335, r=0.0235, movers=_N, zero=-135, scale='fuel', label='LTR', title='HINTEN', ring='ck_yellow'),
}
DIALS = DIALS_R4A if R4A else DIALS_R4
BEZEL = 0.006                              # bezel rim outside the face radius
if CK2:
    # 2026-12-24 user review: cockpit rebuild. Positions as measured on the visual reference (panel plane, +-2 mm); same ids, movers, zero
    # marks and scale keys, so ME262Math and every gauge hookup stay as they are. The turn / slip instrument stands where the reference has the
    # large horizon case; the live flap dial takes the blank instrument position beside the clock.
    BEZEL = 0.0025
    _P2 = {'asi': (-0.181, 0.545, 0.036), 'turn': (-0.090, 0.558, 0.042), 'vsi': (0.013, 0.545, 0.036), 'alt': (-0.163, 0.456, 0.035),
           'compass': (-0.083, 0.452, 0.036), 'afn2': (-0.002, 0.455, 0.026), 'clock': (-0.247, 0.336, 0.025), 'flap': (-0.180, 0.341, 0.025),
           'rpm_L': (0.098, 0.524, 0.036), 'rpm_R': (0.181, 0.524, 0.036),
           'gasp_L': (0.0710, 0.449, 0.022), 'gas_L': (0.1272, 0.449, 0.022), 'gas_R': (0.1834, 0.449, 0.022), 'gasp_R': (0.2396, 0.449, 0.022),
           'oilp_L': (0.0710, 0.386, 0.022), 'fuelp_L': (0.1272, 0.386, 0.022), 'fuelp_R': (0.1834, 0.386, 0.022), 'oilp_R': (0.2396, 0.386, 0.022),
           'fuel_front': (0.1272, 0.3215, 0.022), 'fuel_rear': (0.1834, 0.3215, 0.022)}
    DIALS = {k: dict(d, x=_P2[k][0], z=_P2[k][1], r=_P2[k][2]) for k, d in DIALS_R4A.items()}
    for _k in ('oilp_L', 'oilp_R'):
        DIALS[_k]['ring'] = 'ck_red'                 # white / red arc (Schmierstoffdruck, outer pair)
    for _k in ('fuelp_L', 'fuelp_R'):
        DIALS[_k]['ring'] = 'ck_yellow'              # yellow / red arc (Einspritzdruck, inner pair)
    # gear lamps: red / green pairs flat on the left console top (columns L N R)
    LAMPS = dict(x0=-0.313, z=0.2425, dx=0.021, dz=0.0, y=0.067, dy=0.020, r=0.0062)
    SEAT = dict(y_front=-0.300, y_back=-0.800, pan_z=0.045, w=0.332, back_top=0.560, head=(0.560, 0.850, 0.150), side_h=0.120)
    STICK = dict(pivot=(0.0, -0.016, -0.040), base_r=0.050, boot_h=0.100, length=0.510, rake=0.004, grip_h=0.150, grip_w=0.036)
    THROT = dict(x=(-0.3465, -0.3095), pivot_y=-0.260, pivot_z=0.215, length=0.137, rest_deg=-22.0, knob_r=0.0195)
    CONSOLE_L = dict(x0=-0.376, x1=-0.224, y=(-0.920, 0.130), z=0.238)
    CONSOLE_R = dict(x0=0.224, x1=0.376, y=(-0.920, 0.298), z=0.238)
    TAC = None                                       # no tactical map screen in a 1944 cockpit (as the released A6M2)
    PLATE_Y, PLATE_RAISE = PANEL_Y + 0.0015, 0.0015      # panel sheet face; the blind-flying plate stands PLATE_RAISE proud of it
    FLIGHT = ('asi', 'turn', 'vsi', 'alt', 'compass', 'afn2')


def dial_form(gid):
    """round 2 (2026-12-24 user feedback "the dials look painted on"): the depth numbers of one instrument, all y stations in the panel frame.
    lip_y: bezel lip, face_y: painted face at the bottom of the well (10 / 11.5 / 14 mm behind the lip by size), needle_y: plane of the long hand
    (3.2 - 3.8 mm clear of the face), glass_y: dial glass under the lip, r_in: opening at the lip (wider than the face: steep views keep the scale)."""
    d = DIALS[gid]; r = d['r']; y0 = PLATE_Y - (PLATE_RAISE if gid in FLIGHT else 0.0)
    lip, depth, gap = (0.0110, 0.0140, 0.0038) if r > 0.03 else (0.0095, 0.0115, 0.0034) if r > 0.0245 else (0.0088, 0.0100, 0.0032)
    lip_y = y0 - lip
    return dict(y0=y0, lip=lip, depth=depth, lip_y=lip_y, face_y=lip_y + depth, needle_y=lip_y + depth - gap, glass_y=lip_y + 0.0022, r_in=r + 0.0014)


LAMP_IDS = ('L', 'N', 'R')
LAMP_COLOURS = ('red', 'green')

# value -> needle angle (deg clockwise from the zero mark); mirrored in ME262Math (ME262Cockpit.cs) and checked by the stub
SCALES = {
    'asi':   dict(v0=100.0, v1=900.0, sweep=300.0, unit='km/h', ticks=[100, 200, 300, 400, 500, 600, 700, 800, 900], minor=50),
    'alt':   dict(v0=0.0, v1=1000.0, sweep=360.0, unit='m', ticks=list(range(0, 10)), minor=None),          # long hand 1 km a turn
    'alt_short': dict(v0=0.0, v1=10000.0, sweep=360.0, unit='m'),                                           # short hand 10 km a turn
    'vsi':   dict(v0=-30.0, v1=30.0, sweep=300.0, unit='m/s', ticks=[-30, -20, -10, 0, 10, 20, 30], minor=5),
    'rpm':   dict(v0=0.0, v1=10000.0, sweep=300.0, unit='rpm', ticks=[0, 2, 4, 6, 8, 10], minor=1),           # x 1000
    'gas':   dict(v0=200.0, v1=800.0, sweep=270.0, unit='C', ticks=[200, 300, 400, 500, 600, 700, 800], minor=50),
    'fuelp': dict(v0=0.0, v1=10.0, sweep=270.0, unit='kg/cm2', ticks=[0, 2, 4, 6, 8, 10], minor=1),
    'oilp':  dict(v0=0.0, v1=10.0, sweep=270.0, unit='kg/cm2', ticks=[0, 2, 4, 6, 8, 10], minor=1),
    'fuel':  dict(v0=0.0, v1=900.0, sweep=270.0, unit='L', ticks=[0, 300, 600, 900], minor=100),
    'gasp':  dict(v0=0.0, v1=4.0, sweep=270.0, unit='kg/cm2', ticks=[0, 1, 2, 3, 4], minor=0.5),          # R4a: Jumo 004 gas pressure
    'flap':  dict(v0=0.0, v1=60.0, sweep=180.0, unit='deg', ticks=[0, 10, 20, 30, 40, 50, 60], minor=5),
    'afn2':  dict(max=60.0),                       # bearing to the nearest friendly airbase, clamped +-60 deg (A6M2 RDF law)
    'turn':  dict(deg_per_dps=8.0, max=40.0),
    'ball':  dict(deg_per_deg=1.5, max=25.0),
    'clock': dict(),
}
# Turbojet (stock) rpm 1000..3000 -> Jumo 004 3,000..8,700 rpm (design 5); fuel tanks: front 900 L, rear 900 L (+ the 170 L / 600 L
# auxiliaries are not dialled: the game has one fuel level), the rear gauge reads the first half of the burn
JUMO = dict(game=(1000.0, 3000.0), real=(3000.0, 8700.0))
FUEL_L = dict(front=900.0, rear=900.0)
GAS_C = dict(idle=380.0, full=650.0, cold=20.0, tau=6.0)
FUELP = dict(idle=2.0, full=7.0)
OILP = dict(idle=1.5, full=4.0)
GASP = dict(idle=0.6, full=2.6)            # R4a gas pressure (kg/cm2) idle -> full rpm (Inf: plausible Jumo 004 range, display only)


def lin_deg(key, v):
    s = SCALES[key]
    t = (min(max(v, s['v0']), s['v1']) - s['v0']) / (s['v1'] - s['v0'])
    return t * s['sweep']


def vsi_deg(vs):
    """VSI: rest (zero -90 = 9 o'clock) = 0 m/s; climb clockwise, sink anticlockwise, +-150 deg at +-30 m/s."""
    return max(-30.0, min(30.0, vs)) * 5.0


def jumo_rpm(game_rpm):
    g0, g1 = JUMO['game']; r0, r1 = JUMO['real']
    if game_rpm <= 1.0:
        return 0.0
    return r0 + (r1 - r0) * (min(max(game_rpm, g0), g1) - g0) / (g1 - g0) if game_rpm >= g0 else r0 * game_rpm / g0


def fuel_litres(level):
    """(front, rear) litres for the game's one fuel level 0..1: the rear tank empties first (real procedure: rear tank first for trim)."""
    tot = FUEL_L['front'] + FUEL_L['rear']
    v = max(0.0, min(1.0, level)) * tot
    rear = max(0.0, v - FUEL_L['front'])
    return min(v, FUEL_L['front']), rear


def tick_angle(key, v, zero):
    """painted mark angle (deg clockwise from 12 o'clock) of value v on dial `key` whose needle rests at `zero`."""
    if key == 'vsi':
        return zero + vsi_deg(v)
    if key == 'alt':
        return zero + v * 36.0
    return zero + lin_deg(key, v)


# ------------------------------------------------------------------------------------------------ dial atlas (2048 px, 8 x 8 cells)
GAUGE_N, GAUGE_GRID = 2048, 8
GAUGE_CELLS = {   # region: (col, row, span), row 0 at the bottom (v 0)
    'asi': (0, 0, 2), 'alt': (2, 0, 2), 'rpm': (4, 0, 2), 'turn': (6, 0, 2),
    'vsi': (0, 2, 2), 'compass_card': (2, 2, 2), 'gas': (4, 2, 2), 'fuel': (6, 2, 2),
    'fuelp': (0, 4, 1), 'oilp': (1, 4, 1), 'flap': (2, 4, 1), 'clock': (3, 4, 1),
    'needle': (4, 4, 1), 'needle_short': (5, 4, 1), 'ball': (6, 4, 1), 'hub': (7, 4, 1),
    'afn2': (0, 5, 1), 'compass_face': (1, 5, 1), 'lamp_red': (2, 5, 1), 'lamp_green': (3, 5, 1),
    'placard': (4, 5, 1), 'switchplate': (5, 5, 1), 'black': (6, 5, 1), 'label': (7, 5, 1),
    'reticle': (0, 6, 2), 'radio': (2, 6, 2), 'labels_strip': (4, 6, 4),
}
if R4A:
    GAUGE_CELLS['gasp'] = GAUGE_CELLS.pop('label')       # R4a: the unused plain 'label' cell holds the gas-pressure face
if CK2:
    GAUGE_CELLS.pop('radio')                             # its 2 x 2 block: O2 flow indicator, supply-pressure dial, two spare black cells
    GAUGE_CELLS.update(o2=(2, 6, 1), press=(3, 6, 1), spare_a=(2, 7, 1), spare_b=(3, 7, 1))
TITLE_ROWS = 6         # 'labels_strip' holds up to 24 title plates (6 rows x 4 columns), title_uv()


def gauge_uv(region, lu, lv):
    """UV of a point in a gauge region; lu, lv in -1..1 (disc radius 0.96 of the half cell)."""
    c, r, s = GAUGE_CELLS[region]
    g = GAUGE_GRID
    h = 0.5 * s / g * 0.96
    return ((c + s / 2) / g + lu * h, (r + s / 2) / g + lv * h)


TITLES = [d['title'] for d in DIALS.values()]
# R4a: placard titles after the dial titles (console / pedestal plates), same strip (24 plates in all)
EXTRA_TITLES = ['FAHRWERK', 'SCHARF', 'DAUERFEUER', 'ZÜNDUNG'] if R4A else []
TITLES += EXTRA_TITLES


def extra_title(name):
    return len(DIALS) + EXTRA_TITLES.index(name)


def title_uv(i, u, v):
    """UV of (u, v) in 0..1 on title plate i of the labels strip (4 columns x TITLE_ROWS rows over a 4 x 2 cell block)."""
    c, r, s = GAUGE_CELLS['labels_strip']
    g = GAUGE_GRID
    col, row = i % 4, i // 4
    w = s / 4.0; h = 2.0 / TITLE_ROWS
    return ((c + (col + 0.04 + 0.92 * u) * w) / g, (r + (TITLE_ROWS - 1 - row + 0.08 + 0.84 * v) * h) / g)


def bezel_overlaps(margin=0.003):
    """pairs of dials whose bezels (face r + 6 mm rim) come closer than margin."""
    out = []
    ks = list(DIALS)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            da, db = DIALS[a], DIALS[b]
            d = math.hypot(da['x'] - db['x'], da['z'] - db['z'])
            if d < da['r'] + db['r'] + 2 * BEZEL + margin:
                out.append((a, b, round(d, 4)))
    return out
