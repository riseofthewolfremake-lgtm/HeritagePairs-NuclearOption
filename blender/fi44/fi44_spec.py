"""FI-44 Schwalbe art numbers (round R0 art start). Plain Python, no bpy. Blender frame x right, y nose, z up, metres, WORLD (post-scale,
i.e. the frame of assets/model_me262/me262.blend) unless a name ends in _PRE (Me 262 pre-scale, multiply by me262_spec.K = 1.017).

Source of every number: docs/fi44_design.md (DES), docs/fi44_review.md (REV), the R0 measures in nuclearoption-ref\\study\\fi44\\r0 (M:) and
the Me 262 r8h build (MB = assets/model_me262/me262.blend, read only).
"""
ME262_BLEND_SHA256 = '08cc84975ccbe9808ab6b4c694b131551817aef0447331011e24d1fa0131d1cc'   # the accepted r8h blend at 9560d2d (input lock)

KEY = 'FI44'
ROOT_NAME = 'FI44_root'          # was ME262_root (LF-40 rename precedent: LF40_root)
COLLECTION = 'FI44'

# ------------------------------------------------------------------ objects the FI-44 drops from the r8h exterior (period parts; DES 2.1)
REMOVE = ['starter_L', 'starter_R', 'starter_handle_L', 'starter_handle_R',        # Riedel starter bullet + pull handle
          'compressor_L', 'compressor_R', 'oil_ring_L', 'oil_ring_R',              # Jumo compressor face, annular oil tank ring
          'exhaust_cone_L', 'exhaust_cone_R',                                      # Zwiebel exhaust cone
          'fug16_mast', 'fug16_wire', 'fug25_rod',                                 # FuG 16 mast + wire, FuG 25a rod
          'elevator_L', 'elevator_R', 'shroud_elevator_L', 'shroud_elevator_R',    # merged into the all-moving stab (DES 2.3)
          'seam_stab_L_root', 'seam_stab_R_root']
REMOVE_PREFIX = ['r4m_rail_']                                                     # the 12 R4M rail empties per wing (rack replaced, D1)
RENAME = {'r4m_hardpoint_L': 'wing_hardpoint_L', 'r4m_hardpoint_R': 'wing_hardpoint_R'}  # DES 5.1 names; same position as the R4M rack

# ------------------------------------------------------------------ nacelle front: thin modern lip + fan face (DES 3, BD 1.8). Pre-scale
# (y, r) of the Me 262 front rings (me262_nacelle.nacelle: segs 0-3) -> FI-44 (y, r). The cowl outline (lip ring y 2.028, r 0.250 and aft)
# is not touched.
NAC_FRONT_PRE = {1.600: (1.800, 0.232),      # compressor-face cap ring -> fan-face plane (the duct is shorter: turbofan fan close behind the lip)
                 1.950: (1.950, 0.236),      # duct
                 2.024: (2.024, 0.239),      # inner lip  (Me 262 0.212: a thick rolled lip)
                 2.040: (2.036, 0.245)}      # lip crown  (Me 262 0.232) -> lip only ~5 mm thick at the crown
FAN_Y_PRE = 1.812          # fan disc plane (just ahead of the cap)
FAN_HUB_R_PRE = 0.082      # spinner base radius (hub/tip 0.35)
FAN_TIP_R_PRE = 0.229
FAN_BLADES = 18
FAN_SPINNER_TIP_Y_PRE = 1.925
VANES_ON = False          # R0 art review: the fan reads as a turbofan only without them (study r0 renders intake34 vs intake34_novanes)
VANES = 11                 # static radar-blocker / inlet guide vanes ahead of the fan (odd count: no beat with 18 blades)
VANE_Y_PRE = (1.872, 1.905)
# ------------------------------------------------------------------ nozzle: fixed convergent petals + short plug (DES 2.1, 3)
NOZ_PETALS = 14
NOZ_Y_PRE = (-1.700, -1.852)          # petals start inside the Me 262 nozzle lip (-1.755) and end ~10 mm ahead of the old cone tip (-1.861)
NOZ_R_PRE = (0.226, 0.197)            # inner radius at start / exit (lip radius 0.228)
NOZ_T_PRE = 0.006
NOZ_SAW_PRE = 0.014
NOZ_X_SCALE = 0.930                   # me262_nacelle segs: lip ring half-width 0.212 / half-height 0.228 -> petals elliptical like the pipe                   # trailing-edge sawtooth depth (alternate petals)
PLUG_PRE = [(-1.320, 0.118), (-1.560, 0.112), (-1.720, 0.085), (-1.800, 0.040), (-1.818, 0.0)]   # recessed plug, tip inside the exit

# ------------------------------------------------------------------ nose sensor window (DES 2.1 nose row; laser + camera)
SENSOR_DIR = (0.0, 0.94, -0.34)       # window normal (forward, 20 deg down): below the gun line, on the tip
SENSOR_R = 0.062                      # window circumradius (8 facets)
SENSOR_FACETS = 8
SENSOR_PROUD_FRONT = 0.018           # faceted puck: glass face 30 mm ahead of the skin point on the window axis
SENSOR_SKIRT = 0.045                 # skirt foot 45 mm inside the skin (covers the tip curvature)
SENSOR_CAM_AHEAD = 0.006              # camera / laser empties 6 mm outside the glass (TargetCam landing-mode near clip 0.1 m)

# ------------------------------------------------------------------ all-moving tailplane (DES 2.3)
STAB_THROW_DEG = 21.0                 # R1b flight (2026-12-13): was 13. R1 game test: flaps down, full nose-up held only ~4 deg AoA (the stab's own
                                      # AoA = body AoA - throw, so 13 deg leaves ~2 deg at 11 deg body AoA); 21 = unity FI44Build StabThrowDeg
                                      # (tools/flightmodel/fi44_r1b_fm.py, tools/stub_tests_fi44_r1b.py). Root sweep at +-21: 0 overlaps, 8 mm gap.
STAB_PIVOT_MAC_FRAC = 0.25            # pivot on the 25 % MAC line, axis along x (normal to the fuselage side)
STAB_GAP = 0.008                      # root rib to boss face (target >= 5 mm, DES 2.3)
STAB_BOSS_MARGIN = 0.015              # boss outline = swept root section + 15 mm
RUDDER_CHECK_DEG = 25.0               # rudder throw used in the clearance check (Inference: Me 262 build value not read here)

# ------------------------------------------------------------------ 12-rail IRM-S1 rack (D1, DES 5.3), per wing at the R4M rack station
RACK_COLS = 6                         # two tiers of six
RACK_PITCH_X = 0.150                  # stock IRM-S1 fin span 0.116 (fins on the diagonals) -> 34 mm fin-tip gap (M: stock_fi44.json)
RACK_PITCH_Z = 0.200                  # tier pitch: fin box 0.116 + rail shoe + lower beam + gaps
RACK_TAIL_Y = -0.680                  # every missile tail ahead of the flap hinge line (-0.70 .. -0.76 at the rack span)
RACK_UPPER_DROP = 0.125               # upper-tier missile axis below the local wing lower surface
IRMS1_BODY_R = 0.040                  # M: stock SAM_IR1 body radius
IRMS1_FIN_R = 0.082                   # M: fin tip radius (diagonal fins)
IRMS1_Y = (-0.7923, 0.6691)           # M: missile own-frame y bounds (tail, nose)
RACK_BEAM_Y = (-0.47, 0.10)           # beams: wing LE is at y 0.15-0.44 over the rack span (M: probe)
RACK_SHOE_Y = (-0.28, 0.10)
RAIL_SHOE = dict(len=0.62, w=0.026, h=0.045)
BEAM_T = 0.024

# ------------------------------------------------------------------ gun packs (D2, DES 5.4)
PACK_HP = (0.0, 2.55, 0.26)           # gunpack_hardpoint (fus_nose): about the centre of the pack mass
B30_R = 0.0195                        # 30 mm barrel outer radius (the Me 262 port tube bore is 0.0244)
B30_STICKOUT = 0.095                  # barrel tip ahead of the Me 262 muzzle points (y 3.034)
B57_AXIS_Z = 0.300                    # 57 mm device centre line on x = 0, above the nose-well roof (z 0.23)
B57_EXIT_POD_Y = 2.70                 # stock barrel (pod frame) station that sits at the nose skin: the muzzle device (pod y 2.8-3.26) is outside
B57_DEVICE_POD_Z = -0.985             # stock barrel device centre z (pod frame), M: stock_fi44.json
B57_COLLAR_R = 0.080
B57_AXIS_POD_Z = -0.931               # M: stock 57 mm barrel axis (pod frame z; rear and front slices agree within 3 mm)
B57_MUZZLE_POD = (0.0, 3.4053, -1.0119)   # M: stock gun_57mm_pod 'muzzle' point (pod frame)
OVERNOSE_DEG = 5.0                    # M: Me 262 eye over-nose angle (seat.json): the 57 mm barrel stays below this line
STOCK_DIR = r'C:\Users\User\nuclearoption-ref\study\fi44\r0'   # stock extracts (fi44_stock_facts.py), outside the repo

# ------------------------------------------------------------------ R1 (2026-12-13, art into the build; docs/fi44_design.md 13 R1)
R1 = True                             # R1 art changes below; False rebuilds the R0 art (fi44_r0.blend) unchanged
R1_STAB_LOFT = True                   # the all-moving stab is ONE loft of full Me 262 stab sections (me262_wing.stab_ring, h=None) instead of the R0
                                      # merge of the stab + elevator shells: no hinge gap, so no dark elevator line across the moving tail
R1_SKIN = ('rack_grey', 'fi44_grey')  # R0 flat greys -> the airframe paint (livery atlas): rack, port plugs, sensor skirt, root fairing
STAB_COLLIDER_MAT = 'stab_rib'        # the stab AeroPart mesh is the collider source only (renderer removed in Unity): no paint, no atlas space
FAIR_EDGE_R = 0.010                   # root fairing: rounded outer edge radius (m); the fairing face stays at |x| = boss face (STAB_GAP to the rib)
FAIR_FOOT = 0.020                     # fairing foot (inside the fuselage skin) outline grown by this much: no gap where it enters the skin
FAIR_SMOOTH = 2                       # Chaikin passes on the swept-section hull: an oval outline, no hull corners
FAIR_FILLET = 0.050                   # fillet skirt: the outline grown 50 mm at the fuselage skin, concave up to the face edge
FAIR_PTS = 64                         # outline points before smoothing (64 x 2^3 = 512 after FAIR_SMOOTH)
FAIR_RUDDER_GAP = 0.010               # fairing (incl. its fillet foot) ends 10 mm ahead of the rudder hinge line

# ------------------------------------------------------------------ R1b (2026-12-13, visual fixes from the R1 game test, sheet study\fi44\r1\ingame_r1.png)
R1B = True                            # False rebuilds the R1 art unchanged
FAIR_HW_MIN = 0.025                   # (a) fillet / foot outline points are pulled back toward the face outline until the fuselage half-width
                                      # there is >= this: the R1 foot ring (fixed |x| 0.03, outline +70 mm) stood in the air over the thin fin
                                      # leading edge / spine ahead of the stab root, so its inner side showed as a hole with the internals behind it
FAIR_FOOT_DEPTH = 0.020               # (a) foot ring this far inside the local skin (was a fixed |x| = 0.03)
SMOOTH_DEG = 38.0                     # (b) new FI-44 skin meshes: smooth-by-angle as build_me262.py R3a (the R1 stab loft was all flat faces: facet
                                      # lines along the span, one at the old elevator hinge chord), stab leading edge smooth as the r8h fix
PLUG_PROUD = 0.001                    # (c) port fairing patch: 1 mm outside the skin it replaces
PLUG_OVERLAP = 0.006                  # (c) patch reaches 6 mm onto the intact skin round the dark trough
PLUG_SKIRT = 0.005                    # (c) patch edge folded 5 mm inward (no see-through slit at grazing angles)
COLLAR57 = [(-0.24, 0.000), (-0.20, 0.030), (-0.13, 0.060), (-0.06, 0.078), (0.010, 0.080), (0.026, 0.074), (0.030, 0.066)]
                                      # (c) 57 mm exit fairing: (y - skin exit, r) painted teardrop (was a gun-steel drum read as a dark half ring)
COLLAR57_BORE = 0.062                 # (c) bore lip radius (gun steel, the old collar's inner step) around the barrel

# ------------------------------------------------------------------ R1c (2026-12-13, art: visible airbrake panels, modern lights, R1b game-test leftovers;
# sheet study\fi44\r1b\ingame_r1b.png, docs/fi44_design.md 0.1 #4 / #5, 13 R1 row)
R1C = True                            # False rebuilds the R1b art unchanged
# airbrake: two flank panels on fus_rear, built by the FD-32 / LF-40 core (blender/fd32/airbrake1912_fd32.py, imported read only). Site (world m):
# between the fus_rear frames at y -3.254 / -3.865 (bake_me262_maps frames -3.2 / -3.8 pre-scale, so no frame line crosses the panel), 0.30 m
# aft of the PALA / BDF fuselage emblem (fus_emblem y -2.55 +- 0.36 pre-scale -> aft edge -2.96), around the widest line (skin normal |x| >=
# 0.89 over the whole outline), 0.43 m above the flare ejectors (Unity y -0.35 = Blender z -0.55), clear of gear, flaps (wing TE / root end
# y -2.03), the 12-rail racks (outer wing) and the stores (wing / nose); free edge 0.75 m ahead of the stab root fairing (y -4.60)
AB_SITE = dict(y_hinge=-3.29, y_aft=-3.83, z_lo=-0.11, z_hi=0.21)
AB_MAX_ANGLE = 55.0                   # stock jets / FD-32 / LF-40 (Airbrake.maxAngle)
AB_OPEN_SPEED = 1.0
AB_MATS = {'paint': 'me262_skin', 'cove': 'metal_dark', 'structure': 'structure', 'metal_dark': 'metal_dark'}   # panel
AB_TRAY_MATS = {'cove': 'inner', 'structure': 'structure'}                                                     # fixed well floor
# period lenses out, modern LED set in (design 0.1 #5, LF-40 R3 pattern)
LIGHTS_REMOVE = ['nav_light_L', 'nav_light_R', 'tail_light']
NAV_LED_Y = (-0.680, -0.860)          # flush LED lens on the outboard tip edge (period teardrop was y -0.695 .. -0.797)
NAV_LED_HALF_H = 0.010                # half height round the edge
NAV_LED_OFF = (0.0004, 0.0016)        # lens shell bottom / crown outside the tip skin
TAIL_LED = dict(z=(0.995, 1.040), r=0.0070, sink=0.004)   # white LED pill on the rudder trailing edge (period lamp z 0.999 .. 1.035)
BEACON = dict(top_y=-2.30, bot_y=-2.30, r_base=0.036, r_dome=0.029, h_dome=0.020, sink=0.004)   # red anti-collision domes, centre line
STRIP_W, STRIP_PROUD, STRIP_DEPTH = 0.032, 0.0025, 0.004  # R1c render: 1.5 mm proud left gaps on the curved root; green gear-down / formation strips (LF-40: 0.040 / 0.0015 / 0.004)
STRIP_FUS = dict(y=(0.30, -0.55), z=0.20)                 # root sides under the cockpit sill (skin normal mostly sideways)
STRIP_ROOT = dict(x=1.16, y=(0.28, -0.40))                # wing_inner top, chordwise
STRIP_SPINE = dict(y=(-2.62, -3.42))                      # fus_rear spine, aft of beacon_top
STRIP_FIN = dict(z=(1.66, 1.98), behind_le=0.11)          # fin sides near the LE, above the fin serial
STRIP_LEG = dict(z=(-0.50, -0.95))                        # main strut front face
# R1b game-test leftovers
PORT_SLEEVE_PAD = 0.0015              # port cap = painted sleeve over the whole protruding port tube (tube outer radius + this), closed blunt front
PORT_SLEEVE_BACK = 0.17               # sleeve starts this far behind the tube front (inside the nose skin on every side)
STRIP_N = 33                          # path samples per strip (first R1c build used 9: 0.1 m chords dipped under the curved skin = dashed strips)
DUCT_MAT = 'frame'                    # intake duct wall (lip to fan) light grey instead of the Me 262 metal_dark (the dark ring)
FAN_TIP_CLEAR = 0.004                 # fan blade corners kept this far inside the duct wall (R1b: wide-chord tips cut the duct = the jagged ring)
INT_SKIN_CLEAR = 0.006                # internals (int_fus_rear / int_fus_tail) vertices within 3 mm of / outside the skin moved to this depth
FIN_SERIAL = dict(z=1.27, height=0.15)  # pre-scale (me262_schemes marks.fin_serial z 1.0 / height 0.17): box bottom 1.211 pre = 1.232 m, above
                                        # the stab root fairing top (1.197 m); box corners inside the fin LE / rudder hinge (FI-44 data copy, --data)

# ------------------------------------------------------------------ R3 (2026-12-13): custom fitted ejection seat, glass cockpit, jettison frames.
# The layout numbers live in fi44_cockpit.py; False rebuilds the R1c art (Me 262 period cockpit) unchanged
R3 = True
R3_CLEAR = 0.015                      # every ejection-seat vertex to the closed canopy (D3 follow-up: >= 15 mm)
R3_WHEEL_CLEAR = 0.030                # seat recess tub to the stowed main wheels

# ------------------------------------------------------------------ R4 (2026-12-18, offline): arrestor hook in a belly recess under fus_rear (design 2.4,
# blender/fi44/fi44_hook.py, LF-40 R8 lesson: the hook end must reach below the wire plane at every touchdown pitch). False rebuilds the R3 art unchanged
R4 = True
HOOK_BAY = dict(y_front=-2.44,        # recess front wall: 0.10 m aft of the belly beacon (beacon_bottom y -2.336 .. -2.264)
                y_aft=-4.36,          # aft wall: 0.09 m ahead of the fus_rear / fus_tail seam ring (seam_fus_rear_aft y -4.449)
                half_w=0.078,         # half width of the opening (review fix 2026-12-18: arm head 0.100 wide + 28 mm each side)
                depth=0.150,          # roof plane this far above the fitted belly centre line (tank bottom ~0.2 m above the belly at y -3.0)
                rib_y=(-2.89, -3.27, -3.65, -4.03),   # transverse roof ribs (about the int_fus_rear frame stations)
                rib_h=0.022, rib_t=0.010, stringer=0.018, liner_back=0.0012, edge_out=0.004)
HOOK_ARM = dict(pivot_y=-2.53,        # pivot pin 0.09 m aft of the front wall, between two lugs hanging from the roof
                axis_up=0.076,        # arm axis this far above the fitted belly line (stowed): arm tube bottom 34-40 mm inside the skin line
                length=1.76,          # pivot -> hook end along the arm axis (= the game's TailHook.hookLength); the stock figures are in STOCK_HOOK
                deployed_deg=-68.0,   # arm angle below the aft horizontal when fully down (stock travel 60 deg; ours stow +7 -> -68 = 75 deg). First
                                      # build -62: hook end only 0.08 m under the deck at 0 deg (nose wheel down) and +0.04 at -1 deg = FAIL
                                      # (check_fi44_r4 H_reach); -68 gains 0.078 m
                tube_r=(0.042, 0.036), boss_r=0.046, boss_half=0.050, lug_x=0.061, lug_t=0.012, pin_r=0.015,
                head_len=0.20, head_half_w=0.050, head_scale=1.0,
                uplock_h=0.028)       # aft up-lock block: hangs this far from the roof (was 0.040; the deeper head needs the room)
# Review fix 2026-12-18 (R4 art review, defect 2): the first head was a plain block 0.080 wide with a shallow notch and the tube was
# 72 -> 60 mm. Now the head is a curved claw (fi44_hook.HEAD: rounded nose, a point that reaches forward under a throat that opens toward the
# pivot, as on the stock and LF-40 hooks), 0.100 m wide = the stock head (STOCK_HOOK head_w), and the tube is 84 -> 72 mm (stock shank
# 90 x 90 -> 66 x 67 mm). The review's "0.144 m stock head" is the widest point of the whole stock mesh (a thin strip under the shank).
STOCK_HOOK = dict(hook_end=1.953,     # MEASURED 2026-12-18, TailHook_Multirole1 prefab: hookEnd at local z -1.953 under `hook` = the game's hookLength
                  mesh_len=2.055,     # MEASURED, multirole1_tailHook mesh: 0.011 m ahead of the pivot .. 2.044 m behind it (the claw ends 0.091 m
                                      # past hookEnd). The "2.05 m" quoted in the R4 review is this mesh length, 1.953 the hook end: both named here
                  head_w=0.098, max_w=0.143, depth=0.132,    # MEASURED on the mesh: head (last 0.15 m) 0.098 wide; 0.143 = a thin flat strip
                  shank=((0.090, 0.090), (0.066, 0.067)))    # under the shank; overall depth with the claw; shank width x depth at root / at the head
HOOK_MASS_KG = 75.0                   # stock TailHook_Multirole1 mass (prefab), carried by the FI44_tailhook clone

# ------------------------------------------------------------------ R5 (2026-12-20, offline): damage internals (docs/fi44_design.md 2.1, 11, 13 R5;
# blender/fi44/fi44_internals.py). Turbofan cores replace the Jumo cores inside the same envelope, the nose bay shows the gun-pack interface and
# the sensor head, the hook beam + damper and the moved battery sit beside / over the R4 recess, the stab spigot crosses the fin on the pivot axis.
# No new face carries the skin material (atlas unchanged). False rebuilds the R4 art unchanged
R5 = True
R5_CLEAR = 0.005                      # world m: every vertex of a fitted R5 piece (sensor box, spigot) at least this far inside the paint skin
R5_FAN = dict(case_r=0.255,           # pre-scale radii (<= the Jumo radius at the same station, me262_r5.jumo): fan case (Jumo casing 0.255)
              hpc_r=(0.180, 0.150),   # HP compressor front / rear
              comb_r=0.195,           # annular combustor case (+ manifold ring to 0.217; Jumo cans reached 0.272)
              turb_r=(0.205, 0.228),  # turbine case front / rear (+ flanges 0.012; Jumo turbine 0.282 / 0.292)
              exh_r=(0.236, 0.220),   # exhaust case to the turbine cap (Jumo jet pipe 0.250 -> 0.222)
              fadec_depth=0.050)      # FADEC box depth on the outboard fan case (clamped to the cowl room - 8 mm)
R5_NOSE = dict(front_frame_y=2.30, front_frame_zmin=0.10,    # pre-scale: upper half frame at the pack front (nothing across the nose-wheel well)
               tray_y=(1.64, 2.20), tray_x=(0.13, 0.38),     # side cradle trays (the old ammo-box footprint, |x| 0.13-0.42, y 1.62-1.955)
               rail_x=(0.14, 0.34), latch_y=(1.80, 2.08), plate_top=0.30, conn_z=0.20,
               sleeve_back_y=2.40)                           # barrel sleeves from the blast-tube plug back to the coupler
R5_SENSOR = dict(setback=0.050, drum_len=0.060, drum_r=0.050, back=0.140, box_half=(0.060, 0.050), ahead_of_pivot=0.10)   # world m
R5_HOOK_BEAM = dict(gap=0.004, web_t=0.010, end_in=0.030, above_skin=0.014, above_roof=0.030, flange_w=0.030, flange_t=0.006,
                    cross_y=(-3.27, -4.03), cross_w=0.030, cross_h=0.030, damper_r=0.022, damper_rod_r=0.010, damper_split=0.62)   # world m
R5_BATTERY = dict(y=(-3.05, -3.24), half_w=0.13, h=0.17)    # world m: behind the fuel cell (aft end y -3.00), ahead of the first cross beam
R5_SPIGOT = dict(r=0.025, bearing_r=0.042, bearing_len=0.035, end_air=0.004,   # world m
                 post_half=(0.010, 0.030), post_floor=0.030)       # centreline pivot post: half thickness x / depth y, top of the tail-cone floor

# ------------------------------------------------------------------ ENG2 (2026-12-24 user review: "the front fans are static", "the rear of the
# engines is modelled very poorly"). blender/fi44/fi44_engine2.py replaces the R0 fan (flat plates) and the 14-petal nozzle + plug (one flat
# brown shape in a plain nacelle hole). Every new face uses one material 'fi44_engine' on its own atlas (build_textures_fi44_engine.py): no
# skin material, so the livery atlas is unchanged; the nacelle skin is not touched; nozzle_exit_L / _R stay at the R0 point (the JetNozzle
# thrust transform: flight unchanged). False rebuilds the R5 art unchanged. All numbers pre-scale (x me262_spec.K) unless noted.
ENG2 = True
ENG2_MAT = 'fi44_engine'
ENG2_PETALS = 16                      # convergent petals, overlapping (radial step at each petal edge), chevron tips
ENG2_PETAL_SAMPLES = 6                # columns per petal (96 round the nozzle)
ENG2_SAW = 0.011                      # chevron depth (petal centre reaches this far aft of the petal edges)
ENG2_STEP = 0.0018                    # petal overlap step (radial)
ENG2_SX = (0.930, 0.985)              # x scale about the axis: elliptical collar (the Jumo pipe, NOZ_X_SCALE) -> nearly round exit
ENG2_SX_Y = (-1.700, -1.850)
# (y, r), the round profile before the x scale: collar -> petals -> lip, then the liner forward to the turbine face
ENG2_OUTER = [(-1.700, 0.2215), (-1.744, 0.2215), (-1.7475, 0.2190), (-1.752, 0.2190), (-1.755, 0.2205), (-1.775, 0.2180), (-1.795, 0.2142),
              (-1.815, 0.2092), (-1.832, 0.2040), (-1.846, 0.1990)]
ENG2_LIP = [(-1.8510, 0.1968), (-1.8532, 0.1940), (-1.8528, 0.1908), (-1.8500, 0.1888)]
ENG2_LINER = [(-1.838, 0.1888), (-1.815, 0.1908), (-1.780, 0.1946), (-1.740, 0.1985), (-1.700, 0.2008), (-1.664, 0.2020), (-1.661, 0.2042),
              (-1.600, 0.2044), (-1.540, 0.2046), (-1.486, 0.2046)]
ENG2_CHEV_FROM = -1.790               # the chevron offset fades in aft of this station (0 here, full at the lip)
ENG2_SEAL_Y = -1.7480                 # dark seal annulus in the 5 mm gap between the nacelle lip and the collar
ENG2_CONE = [(-1.480, 0.1130), (-1.520, 0.1122), (-1.560, 0.1085), (-1.600, 0.1012), (-1.640, 0.0905), (-1.680, 0.0765), (-1.715, 0.0615),
             (-1.745, 0.0460), (-1.768, 0.0315), (-1.783, 0.0190), (-1.7905, 0.0085), (-1.7925, 0.0)]
ENG2_CORE = dict(r=0.152, y=(-1.486, -1.575), t=0.003)                      # core duct behind the turbine (the bypass runs outside it)
ENG2_MIXER = dict(lobes=12, y=-1.662, amp=0.029, t=0.0030, samples=8, rows=7)   # lobed core / bypass mixer
ENG2_TURB = dict(y=-1.492, blades=41, chord=0.024, stagger=(35.0, 58.0), disc_y=-1.484)
ENG2_STRUTS = dict(n=9, y=(-1.508, -1.562), t=0.0075, lean_deg=8.0)
ENG2_RING = dict(y_front=-1.700, proud=0.0014, chamfer=0.004, lip_r=0.2262, lip_y=-1.7430)    # titanium aft band round the nacelle lip
# fan: built square to the nacelle axis (its own local forward axis), hub + blades in one rotating part; the plugin (FI44Fans.cs) turns it
ENG2_FAN = dict(blades=22, tip_r=0.2262, hub_r=0.082, y0=0.032, chord=(0.066, 0.104), stagger=(27.0, 61.0), thick=(0.0050, 0.0018), camber=0.075,
                lean_deg=7.0, sweep=0.010, spans=9, spinner_len=0.118)
