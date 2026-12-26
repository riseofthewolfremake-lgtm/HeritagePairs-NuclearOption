"""FI-44 R1c (2026-12-13, dev only, ship-gated; docs/fi44_design.md 4, 7.2, 13): called once from unity/gen_fi44build.py generate() after
gen_fi44_r1b_flight.apply. FI-44 aircraft values / geometry wiring only (no stock AI code, no Harmony patch). Evidence:
tools/flightmodel/fi44_r1c_fm.py + tools/stub_tests_fi44_r1c.py (game laws from the 0.34.6 decompile, described in our words).

1 Visible airbrake panels + LED lights (art: scratchpad fi44_r1c_parts.txt, assets/model_fi44 fi44_parts.json / fi44_contract.json fi44.airbrake,
  fi44.lights). The invisible root Airbrake is replaced by ONE stock Airbrake on the root turning airbrake_L / _R_hinge (fus_rear children in
  the main FBX; each hinge pose is re-set from the contract frame: local X = hinge line, Y = outward, Z = forward, the LF-40 1.9.17 pattern).
  Drag 1.0 unchanged (Airbrake.cs: force = dragAmount x rho x V^2, opens only at throttle exactly 0 = the stock threshold). Lights: stock
  NavLights entries (LED lenses, tail LED, two beacons on the stock blinking mesh-light shader, 9 green strips: leg strips gear-down only, the
  rest formation lights on the nav key).
3 AI crash on a fast steep final (R1b test, aircraft -88884): the AI switched its landing base to highwaystrip2 (834 m) because TakeoffDistance
  300 (= the runway MinSize, AIPilotLandingState.cs:100) made it suitable (Airbase.cs:498-519); the 0.06 glideslope to it from the south-west
  lies 51 m under the 430 m terrain 4 km out and Stabilized_Approach aims with ignoreCollisions (cs:304). TakeoffDistance 300 -> 900 (the Me 262
  value; both highway strips 834 / 889 m drop out; the carrier is unchanged: an arrestor runway ignores MinSize (hook -> always suitable; no hook -> landing-speed rule), and the FI-44 has no hook until R4).
4 AI 'stuck' in hangar 51 (same test, -68346): not stuck - it taxied 155 m and AIPilotTaxiState.EjectCheck (|cockpit.right . up| > 0.05 =
  2.87 deg roll, every 5 s) fired in a 150 deg turn at 12-14 m/s: body roll on the main springs (measured 0.53 deg per m/s^2).
  GearMainK 450 -> 600 kN/m (roll 0.39 deg per m/s^2 by the suspension law), GearMainC 30 -> 35 kN s/m (damping ratio kept ~0.41).
5 High-speed pitch: modelled (stock FBW integrator + 60 deg/s servo + part aero, 1/60 s): FI-44 damping 0.24-0.36 vs the Me 262 0.20-0.29 (FI-44 >= Me 262 at every point),
  gain margin x7.2 (Me 262 x14.6). No oscillation predicted -> no FBW change (stated in the stub).
6 Empty gun pack take-off: ThrustTiltDeg 4 -> 8 (min nose load at full thrust, every fuel case, empty pack 0.1 -> 1.7 kN by the build's own
  CHECK formula; full nose-up still lifts the nose at 30-32 m/s).
"""


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R1c: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    # ------------------------------------------------------------ constants
    rep('        const bool InvisibleAirbrake = true;      // design 0.1 #4: stock Airbrake on the root, drag only, no panels (A6M2 pattern), stock throttle-0 rule\n',
        '        const bool InvisibleAirbrake = !R1cAirbrakePanels;   // R1c: false (was true: design 0.1 #4 stock Airbrake on the root, drag only, no panels)\n')
    rep('        public const float ThrustTiltDeg = 4f;   ',
        '        public const float ThrustTiltDeg = 8f;   // R1c (was 4): empty-pack take-off keeps the nose loaded (gen_fi44_r1c.py 6)\n        ')
    rep('        public const float GearMainK = 450000f, GearMainC = 30000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;',
        '        public const float GearMainK = 600000f, GearMainC = 35000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   // R1c (was 450k / 30k): taxi roll (gen_fi44_r1c.py 4)')
    rep('        public const float TakeoffDistance = 300f, ',
        '        public const float TakeoffDistance = 900f, ')
    rep('AiShortLandingSpeed = 56f;   // FI-44 (design 7.2)',
        'AiShortLandingSpeed = 56f;   // FI-44 (design 7.2); R1c: TakeoffDistance 300 -> 900 (gen_fi44_r1c.py 3: highway-strip glideslope into terrain)')
    rep('        public const float GroundRootY = -1.53f;',
        '        // ------------------------------------------------------------------ R1c (unity/gen_fi44_r1c.py, 2026-12-13)\n'
        '        public const bool R1cAirbrakePanels = true;                                 // visible flank panels on the stock Airbrake (art: fi44_contract fi44.airbrake)\n'
        '        public const float AirbrakeMaxAngleR1c = 55f, AirbrakeMinEdgeOutR1c = 0.15f;  // LF-40 1.9.17 values; openSpeed / drag = AirbrakeOpenSpeed / AirbrakeDrag\n'
        '        public const bool R1cLights = true;                                         // LED nav / tail / beacons + 9 green strips as stock NavLights entries\n'
        '        public const float NavLightOutboardR1c = 0.10f, NavLightRangeR1c = 0.55f;     // LF-40 R3 point lights\n'
        '        public const float BeaconBlinkFreqR1c = 2f, BeaconOnOffFreqR1c = 1f;         // stock MeshLightSettings values (AssaultCarrier1 masthead lights)\n'
        '        public const float TakeoffEmptyNoseMinN = 1000f;                            // R1c CHECK: full-thrust nose load, every empty-pack case\n'
        '        public const float GroundRootY = -1.53f;')

    # ------------------------------------------------------------ materials: strip base + beacon blink
    rep('            foreach (var kv in PlainMats) Save(LitMat(lit, "FI44_" + kv.Key, kv.Value.col, kv.Value.met, kv.Value.sm), kv.Key);\n',
        '            foreach (var kv in PlainMats) Save(LitMat(lit, "FI44_" + kv.Key, kv.Value.col, kv.Value.met, kv.Value.sm), kv.Key);\n'
        '            if (R1cLights) LightMatsR1c();   // FI-44 R1c: light_off slot (stock light_green_off) + beacon blink materials\n')

    # ------------------------------------------------------------ prefab: hinge frames, airbrake component, nav entries
    rep('            L($"FI-44 R0: removed {period.Count} period objects ({string.Join(", ", PeriodObjects)})");\n',
        '            L($"FI-44 R0: removed {period.Count} period objects ({string.Join(", ", PeriodObjects)})");\n'
        '            if (R1cAirbrakePanels) AirbrakeHingesR1c();   // FI-44 R1c: hinge poses from the contract frame (before parts take the model objects)\n')
    rep('            if (InvisibleAirbrake) AddInvisibleAirbrake(parts["FI44"], AirbrakeDrag, AirbrakeOpenSpeed);\n',
        '            if (InvisibleAirbrake) AddInvisibleAirbrake(parts["FI44"], AirbrakeDrag, AirbrakeOpenSpeed);\n'
        '            if (R1cAirbrakePanels) AirbrakeComponentR1c();   // FI-44 R1c: the visible panels\n')
    rep('            SetSeq(nl, "navLights", new object[0]);      // period: no LED lights (nimrod-user-review-2); the list stays\n',
        '            SetSeq(nl, "navLights", R1cLights ? NavEntriesR1c(nl) : new List<object>());      // R1c: LED lights + strips (R0-R1b: empty, period lenses)\n')
    rep('        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)\n',
        rd('fi44_r1c_methods.cs') + '        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)\n')

    # ------------------------------------------------------------ CHECK rows
    rep('                    bool ok = !InvisibleAirbrake ? abs.Length == 0 : abs.Length == 1',
        '                    bool ok = !InvisibleAirbrake ? abs.Length == 1 && R1cAirbrakePanels : abs.Length == 1')   # R1c: the visible row below checks the one Airbrake
    rep('                    R($"invisible airbrake: one stock Airbrake, no transforms / panels / sound, dragAmount {AirbrakeDrag} (stock rule: throttle 0)", ok,',
        '                    R(InvisibleAirbrake ? $"invisible airbrake: one stock Airbrake, no transforms / panels / sound, dragAmount {AirbrakeDrag} (stock rule: throttle 0)" : "invisible airbrake retired (R1c): the visible-panel row checks the one stock Airbrake", ok,')
    # empty-pack nose load (gen_fi44_r1c.py 6) in the R1b take-off row
    rep('var rowsB = new List<string>(); float spawnShareB = float.NaN, minPackN = float.MaxValue;',
        'var rowsB = new List<string>(); float spawnShareB = float.NaN, minPackN = float.MaxValue, minEmptyN = float.MaxValue;   // R1c: + empty-pack minimum')
    rep('                                if (packB) minPackN = Mathf.Min(minPackN, nNB);\n',
        '                                if (packB) minPackN = Mathf.Min(minPackN, nNB); else minEmptyN = Mathf.Min(minEmptyN, nNB);\n')
    rep('okB &= spawnShareB >= 0.11f && spawnShareB <= 0.14f && minPackN >= TakeoffNoseMinN;',
        'okB &= spawnShareB >= 0.11f && spawnShareB <= 0.14f && minPackN >= TakeoffNoseMinN && minEmptyN >= TakeoffEmptyNoseMinN;')
    rep('leaves >= {TakeoffNoseMinN / 1000f:F1} kN on the nose wheel in every loaded-pack case (R1: ~0, tail sit; R0 ~1 kN)",',
        'leaves >= {TakeoffNoseMinN / 1000f:F1} kN on the nose wheel in every loaded-pack case and >= {TakeoffEmptyNoseMinN / 1000f:F1} kN in every empty-pack case (R1c; R1: ~0, tail sit; R0 ~1 kN)",')
    rep('okB, $"spawn share {spawnShareB:P1}, min loaded-pack nose {minPackN / 1000f:F2} kN; "',
        'okB, $"spawn share {spawnShareB:P1}, min loaded-pack nose {minPackN / 1000f:F2} kN, min empty-pack nose {minEmptyN / 1000f:F2} kN; "')
    rep('                {   // G0b 3: StatusDisplay.Initialize subscribes IReportDamage found ON a UnitPart object (aircraft.partLookup); mirror that lookup here\n',
        rd('fi44_r1c_check.cs') +
        '                {   // G0b 3: StatusDisplay.Initialize subscribes IReportDamage found ON a UnitPart object (aircraft.partLookup); mirror that lookup here\n')
    return s
