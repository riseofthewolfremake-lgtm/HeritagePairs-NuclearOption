"""FI-44 R1b flight fix-up (2026-12-13, offline; docs/fi44_design.md 2.2, 2.3, 7.2): the two flight faults of the R1 game test
(MODLOG 2026-12-13 05:15-06:54). Called once from unity/gen_fi44build.py generate() after gen_fi44_r1.apply; FI-44 aircraft values and
stab wiring only (no stock AI code, no Harmony patch). Evidence: tools/flightmodel/fi44_r1b_fm.py + tools/stub_tests_fi44_r1b.py.

1 Flaps down, full nose-up held only ~4 deg AoA (flaps held up 8.5-11.8; Me 262 13-14); AI landings nose-first.
  Cause: the stab's own AoA at full nose-up is body AoA - throw (ControlSurfaceJob_Math.cs:52-54, 74-75 turns the liftNormal = hinge;
  AeroJob_Math.cs:91-93 takes the AoA in that frame). With 13 deg and the flaps' nose-down moment the balance sits at ~4 deg; R0 had the
  Me 262 elevator at 30 deg on 0.85 + 0.65 m^2 (R2d device), which the all-moving R1 dropped. The runtime 13 -> 20 / 26 deg probe changed
  nothing because ControlSurface copies pitchRange into its job fields once (ControlSurface.cs:136-158) - it never reached the stab.
  Fix: StabThrowDeg 13 -> 21 (stock all-moving tails: Multirole1 35, trainer 30, AR prefabs) + a HighLiftDevice on each stab AeroPart on
  the flap schedule adding StabDeployedAreaR1b 1.0 m^2 (2.0 -> 3.0 below 75 m/s, none above 85; the Me 262 R2d device pattern).
  Model (Me 262 calibrated torque laws L1 / L2, unchanged): flaps down >= 11.6 deg at the most forward CoM case.
2 Tail sit on the take-off roll: nose wheel 6.5 kN static -> 0.1 kN at 10 m/s when the thrust spools up; 17.5 deg with nose-down stick.
  Cause: 2 x 30 kN act 0.52 m below the CoM (nozzle y -0.517, JetNozzle.cs:409 AddForceAtPosition) = 31 kN m nose-up against a weight
  moment of ~29 kN m about the mains: the R0 airframe rolled level with only ~1 kN on the nose, and only because the R0 placeholder rack's 24
  stock launcher BoxColliders pulled the wing_outer bodies' PhysX centres forward / down (Unity CoM from colliders); the R1 art rack has none.
  Fix: ComTrim 175 kg more from root to fus_nose (= the Me 262 r8h trim -450 / +550; spawn nose share 10.8 -> 12.6 %) and the thrust line
  pitched up ThrustTiltDeg 4 deg (engine installation angle; the exhaust FX stays on the nacelle axis).
"""


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R1b flight: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    # ------------------------------------------------------------ constants
    rep('        public const float StabThrowDeg = 13f;                                      // R1 all-moving tailplane travel +-13 deg (design 2.3)\n',
        '        public const float StabThrowDeg = 21f;                                      // R1b (was 13): all-moving tailplane travel +-21 deg (gen_fi44_r1b_flight.py 1;\n'
        '                                                                                    // = blender/fi44/fi44_spec.py STAB_THROW_DEG, the root fairing is swept to it)\n'
        '        public const bool R1bStabLowSpeedArea = true;                               // R1b: HighLiftDevice on each stab AeroPart on the flap schedule (R2d pattern)\n'
        '        public const float StabDeployedAreaR1b = 1.0f;                              // 2.0 -> 3.0 m^2 per side below FlapSpeedDeployed, back to 2.0 above FlapSpeedRetracted\n'
        '        public const float ThrustTiltDeg = 4f;                                      // R1b: thrust line pitched up (engine installation angle; gen_fi44_r1b_flight.py 2)\n'
        '        public const float TakeoffNoseMinN = 1500f;                                 // R1b CHECK: nose wheel load at full thrust, every loaded-pack case (R0 rolled level at ~1 kN)\n'
        '        public const float GroundRootY = -1.53f;                                    // ground below the root at rest (R1 game test: root height 1.53 m)\n')
    rep('{ { "FI44", -275f }, { "fus_rear", -100f }, { "fus_nose", 375f } };   // FI-44 R0 fit (gen_fi44build / CoM rows): spawn ~25 %, all cases 20-33 %',
        '{ { "FI44", -450f }, { "fus_rear", -100f }, { "fus_nose", 550f } };   // FI-44 R1b (was -275 / +375, R0 fit): spawn 21.6 % MAC, nose 12.6 % (gen_fi44_r1b_flight.py 2)')
    rep('ComSpawnPct = (21f, 27f), ComAnyPct = (20f, 34f);',
        'ComSpawnPct = (21f, 27f), ComAnyPct = (15f, 34f);   // R1b 2026-12-13: any-case floor 20 -> 15 (10 % fuel + pack 15.4 %); the forward limit is\n'
        '        // the flare, and the R1b stab holds >= 11 deg flaps down there (tools/stub_tests_fi44_r1b.py)')

    # ------------------------------------------------------------ thrust line pitched up; exhaust haze stays on the nacelle axis
    rep('                var noz = NewGO("nozzle_" + s, nac.transform, thrustT.position, Quaternion.LookRotation(thrustT.forward, Vector3.up));\n',
        '                var nozAxis = Quaternion.LookRotation(thrustT.forward, Vector3.up);   // the nacelle axis (exhaust FX)\n'
        '                var noz = NewGO("nozzle_" + s, nac.transform, thrustT.position, nozAxis * Quaternion.Euler(-ThrustTiltDeg, 0f, 0f));   // R1b: thrust pitched up ThrustTiltDeg\n')
    rep('                    ps.transform.rotation = noz.transform.rotation * Quaternion.Inverse(jnSrc.transform.rotation) * hazeSrc.transform.rotation;\n',
        '                    ps.transform.rotation = nozAxis * Quaternion.Inverse(jnSrc.transform.rotation) * hazeSrc.transform.rotation;   // R1b: on the nacelle axis, not the tilted thrust\n')
    rep('                        ok = mirror < 0.002f && Vector3.Dot(fl, Vector3.forward) > 0.999f && Vector3.Dot(fr, Vector3.forward) > 0.999f && tl.x < -1.5f;\n',
        '                        var tiltAxis = Quaternion.Euler(-ThrustTiltDeg, 0f, 0f) * Vector3.forward;   // R1b: both pitched up ThrustTiltDeg, no toe\n'
        '                        ok = mirror < 0.002f && Vector3.Dot(fl, tiltAxis) > 0.99999f && Vector3.Dot(fr, tiltAxis) > 0.99999f && tl.x < -1.5f;\n')
    rep('R("symmetric thrust: one nozzle per nacelle part, thrustTransforms mirror within 2 mm, both along +z (no net yaw moment)", ok, d);',
        'R($"symmetric thrust: one nozzle per nacelle part, thrustTransforms mirror within 2 mm, both along +z pitched up {ThrustTiltDeg} deg (R1b), no toe (no net yaw moment)", ok, d);')

    # ------------------------------------------------------------ stab low-speed area
    rep('            if (R2dElevatorArea) ElevatorLowSpeedArea();\n',
        '            if (R2dElevatorArea) ElevatorLowSpeedArea();\n'
        '            if (R1bStabLowSpeedArea) StabLowSpeedArea();   // FI-44 R1b\n')
    rep('        static void ElevatorLowSpeedArea()\n',
        '        // FI-44 R1b: the all-moving stab grows on the flap schedule (HighLiftDevice on the stab AeroPart, no moving parts; the visible stab is the\n'
        '        // ControlSurface\'s). Its force acts through the stab part (no torque needed: the Me 262 R2d torque-law finding).\n'
        '        static void StabLowSpeedArea()\n'
        '        {\n'
        '            foreach (var side in new[] { "L", "R" })\n'
        '            {\n'
        '                var ap = parts["stab_" + side];\n'
        '                var h = CloneComp(TplComp<HighLiftDevice>("COIN:flap_L"), ap.gameObject);\n'
        '                S(h, "aeroPart", ap); S(h, "swingWingController", null);\n'
        '                S(h, "speedDeployed", FlapSpeedDeployed); S(h, "speedRetracted", FlapSpeedRetracted);\n'
        '                S(h, "alphaMin", 0f); S(h, "alphaFactor", 0f);\n'
        '                S(h, "deployedArea", StabDeployedAreaR1b);\n'
        '                SetSeq(h, "movingParts", new object[0]);\n'
        '                L($"stab_{side}: R1b low-speed area {(float)G(ap, "wingArea")} -> {(float)G(ap, "wingArea") + StabDeployedAreaR1b} m^2 below {FlapSpeedDeployed} m/s TAS (HighLiftDevice, no moving parts), back above {FlapSpeedRetracted}; throw +-{StabThrowDeg}");\n'
        '            }\n'
        '        }\n\n'
        '        static void ElevatorLowSpeedArea()\n')

    # ------------------------------------------------------------ CHECK rows
    rep('                {   // G0b 3: StatusDisplay.Initialize subscribes IReportDamage found ON a UnitPart object (aircraft.partLookup); mirror that lookup here\n',
        rd('fi44_r1b_check_flight.cs') +
        '                {   // G0b 3: StatusDisplay.Initialize subscribes IReportDamage found ON a UnitPart object (aircraft.partLookup); mirror that lookup here\n')
    return s
