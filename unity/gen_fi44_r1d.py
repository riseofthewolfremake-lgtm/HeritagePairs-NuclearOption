"""FI-44 R1d (2026-12-13, dev only, ship-gated; docs/fi44_design.md 4, 7.3, 13): called once from unity/gen_fi44build.py generate() after
gen_fi44_r1c.apply. FI-44 aircraft values / wiring only (no stock AI code, no Harmony patch). Evidence: tools/flightmodel/fi44_r1d_fm.py +
tools/stub_tests_fi44_r1d.py (game laws from the 0.34.6 decompile, described in our words).

1 Brake regression (R1c game test: full thrust + brake 1 creeps 4.3-4.6 m/s after 8 s, 8.3 after 13 s; R1b held 0.0 m/s for 14 s, both
  at 6,838 kg). Cause: the stock wheel law caps each wheel at frictionCoef x its own load (LandingGear.cs:627, 653-654) and only the mains
  are braked. With the thrust on the brakes the brake force acts at the ground, 1.55 m under the CoM, and moves ~22 kN onto the unbraked
  nose. R1c's thrust tilt 4 -> 8 deg adds 4.1 kN of upward thrust at the nozzles (off the total load) and, 2.1 m behind the CoM, a
  nose-down moment: the mains lose 5.7 kN (36.6 -> 30.9 kN), holding capacity at frictionCoef 1.6 falls 59.6 -> 50.6 kN against 58.9 kN
  of thrust. R1b held by 0.5 %. The new springs change nothing here (a tricycle's static load split does not depend on spring rates).
  Fix: MainGearFriction 1.6 -> 2.6 (holds ~1.38 x at the test weight, >= 1.10 x in every 80 / 100 % fuel case by the build CHECK; 2.5 left the 80 % empty-pack case at 1.08 with PhysX CoM). The 8 deg tilt, the CoM,
  the stab and the gear positions stay, so the game-measured empty-pack nose load, flaps-down AoA 13.6-15.5 deg and rotation are unchanged.
2 Beacons never lit (R1c test, 22 frames): the stock MeshLightBlinking shader graph has no colour property; it draws its glare texture over
  the mesh's UV0 with the vertex colours. R1c put a copy of the material on the lens (atlas UVs, no vertex colours). Now each beacon entry
  switches a child glow = stock PointLight_Red mesh + stock MeshLightBlinking material + MeshLightSettings (the carrier masthead pattern),
  and the lens lights with the stock navlight_L red. Auto (nav key or gear down), as every other FI-44 light.
3 AI taxi bail-out (R1c shelter 37): GearMainK 600 -> 800 kN/m, GearMainC 35 -> 50 kN s/m (roll per m/s^2 x 0.75, damping ratio 0.41 -> 0.51).
  The trigger is the stock 5 s EjectCheck (|cockpit.right . up| > 0.05 = 2.87 deg roll) by elimination: stuck timers 0, not yielding,
  destination 1,732 m away, no damage / collision logged before the eject; the roll needed came in a brake-on / brake-off taxi turn at only
  ~3.5 m/s^2 (other R1c AIs turned at 5.6-6.0 m/s^2 with 1.4-1.7 deg), so a transient (or the ground under one wheel), not the steady roll.
"""


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R1d: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    # ------------------------------------------------------------ 1 brakes, 3 taxi roll
    rep('        public const float MainGearFriction = 1.6f;   // FI-44 R1:',
        '        public const float MainGearFriction = 2.6f;   // R1d (was 1.6): full thrust on the brakes with the 8 deg tilt (gen_fi44_r1d.py 1). FI-44 R1:')
    rep('        public const float GearMainK = 600000f, GearMainC = 35000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   // R1c (was 450k / 30k): taxi roll (gen_fi44_r1c.py 4)',
        '        public const float GearMainK = 800000f, GearMainC = 50000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   // R1d (R1c 600k / 35k, R1b 450k / 30k): taxi roll (gen_fi44_r1d.py 3)')
    rep('        public const float GroundRootY = -1.53f;',
        '        // ------------------------------------------------------------------ R1d (unity/gen_fi44_r1d.py, 2026-12-13)\n'
        '        public const float BrakeHoldMinRatioR1d = 1.10f;                            // R1d CHECK: brake capacity / full thrust, 80 + 100 % fuel cases\n'
        '        public const bool R1dBeaconGlow = true;                                     // beacons switch a stock PointLight_Red + MeshLightBlinking child\n'
        '        public const float BeaconGlowScaleR1d = 0.06f;                              // stock PointLight mesh is 8.8 m across (carrier) -> 0.53 m\n'
        '        public const float GroundRootY = -1.53f;')

    # ------------------------------------------------------------ 2 beacons
    rep('            Entry("beacon_top", mats["beacon_blink"], new GameObject[0], 1, null);\n'
        '            Entry("beacon_bottom", mats["beacon_blink_b"], new GameObject[0], 1, null);\n',
        '            if (R1dBeaconGlow)\n'
        '            {   // R1d: lens -> stock steady red, glow child = the stock blinking mesh light (BeaconGlowR1d)\n'
        '                var redLit = Asset<Material>("Material/navlight_L_PLACEHOLDER.mat");\n'
        '                Entry("beacon_top", redLit, new[] { BeaconGlowR1d("beacon_top", 1f, 0f) }, 1, null);\n'
        '                Entry("beacon_bottom", redLit, new[] { BeaconGlowR1d("beacon_bottom", -1f, 0.5f) }, 1, null);\n'
        '            }\n'
        '            else\n'
        '            {\n'
        '                Entry("beacon_top", mats["beacon_blink"], new GameObject[0], 1, null);\n'
        '                Entry("beacon_bottom", mats["beacon_blink_b"], new GameObject[0], 1, null);\n'
        '            }\n')
    rep('        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)\n',
        rd('fi44_r1d_methods.cs') + '        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)\n')
    # the R1c lights row: beacons now lit by navlight_L with one glow object each; the blink values live on MeshLightSettings (R1d row)
    rep('                        { "beacon_top", ("FI44_beacon_blink", 1, 0) }, { "beacon_bottom", ("FI44_beacon_blink_b", 1, 0) } };',
        '                        { "beacon_top", R1dBeaconGlow ? ("navlight_L", 1, 1) : ("FI44_beacon_blink", 1, 0) }, { "beacon_bottom", R1dBeaconGlow ? ("navlight_L", 1, 1) : ("FI44_beacon_blink_b", 1, 0) } };   // R1d')
    rep('$"two red anti-collision beacons (stock blinking mesh-light shader, blink {BeaconBlinkFreqR1c} / on-off {BeaconOnOffFreqR1c}, Auto)',
        '$"two red anti-collision beacons (R1d: red lens + stock blinking mesh-light glow, blink {BeaconBlinkFreqR1c} / on-off {BeaconOnOffFreqR1c}, Auto)')

    # ------------------------------------------------------------ CHECK rows (after the R1c rows)
    rep('                {   // FI-44 R1c (gen_fi44_r1c.py 3, 4): AI values - runway choice and taxi roll\n',
        rd('fi44_r1d_check.cs') + '                {   // FI-44 R1c (gen_fi44_r1c.py 3, 4): AI values - runway choice and taxi roll\n')
    return s
