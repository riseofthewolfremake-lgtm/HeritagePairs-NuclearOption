"""FI-44 R4 (2026-12-18, carrier round, dev only, ship-gated; docs/fi44_design.md 2.4, 8, 13 R4): called once from unity/gen_fi44build.py
generate() after gen_fi44_r6.apply. Wires the R4 model step (blender/fi44/fi44_hook.py: arm `tailhook`, recess `hook_bay`, hp_tailhook,
tailhook_cast, contract key `tailhook`) with stock components only (no AI code; the gear-break fix is a plugin piece, Off by default):

1 Hook: the stock TailHook on our own WeaponMount FI44_tailhook (cloned from TailHook_Multirole1, tailHook = true), our arm driven like the
  LF-40 arm (LF40Build BuildTailHookObject), own HardpointSet "Tail Hook" (the last HUD set) on hp_tailhook (fus_rear), in every preset and in
  the player default. The mount prefab is saved with the other mounts after the mesh bank (pendingMounts / SaveFI44Mounts, GAME035 pin).
2 Hangars: + FleetCarrier1 hangar_R1..R3 (design 8), with the box-fit row (stock aircraft listed there are as large or larger) and the lift
  backstop row (LiftSpawn1911.MinMargin, heights included: a tricycle's tail stands high over the Hyperion backstop).
3 Struts: nose 310 kN/m / 19 kN s/m (design 8: the arrest slap-down, fi44_hook.py); mains keep the game-tested R1e 600 / 35 (already stiffer
  than the design's 560 kN/m start value); the offline 4 m/s drop is tools/flightmodel/fi44_drop.py.
4 fus_rear joint: 150,000 kept, CHECK row against 1.5 x the arrest peak / 10 (the model step's report).
5 Text: the description is unchanged until the H1 / H2 game probes (design 13 R4); the R1 text row says so.

The report numbers are COPIED here as literals (the generator also runs on a temp copy of unity/ in tools/stub_tests_035_port.py, without the
assets); tools/stub_tests_fi44_r4.py compares every one with assets/model_fi44/fi44_hook_r4.json and tools/flightmodel/fi44_drop.py.
"""

# from assets/model_fi44/fi44_hook_r4.json (model step, 2026-12-18): mesh = MEASURED on the built mesh, model = INFERRED (game wire law offline)
# review fix 2026-12-18: mesh_worst_end is the COUNTED hook end (the hinge -> hookEnd line cut at hookLength, TailHook only takes hits closer
# than hookLength; the geometric end is -0.0313, fi44_hook_r4.json mesh.worst_end_geom_h)
REPORT = dict(tail_strike_deg=17.34, wire_limit=0.018, mesh_worst_end=0.003, need_partjoint=47939, peak_hook_force_N=336995,
              peak_joint_force_N=319591, peak_joint_torque_Nm=238329, nose_stroke_r4=0.251, nose_stroke_old=0.29)
# from tools/flightmodel/fi44_drop.py (INFERRED; lift 1 g and 2/3 g, 5.5-8.1 t, pitch 0-10 deg)
DROP = dict(main=0.221, nose=0.126)


def consts():
    r, d = REPORT, DROP
    return ('        // R4 numbers (copied by unity/gen_fi44_r4.py; tools/stub_tests_fi44_r4.py compares them with the reports)\n'
            f'        public const float TailStrikeDegR4 = {r["tail_strike_deg"]}f;            // MEASURED, wheels touching (fi44_hook_r4.json mesh)\n'
            f'        public const float WireLimitR4 = {r["wire_limit"]}f;                // hook end over the deck at most this (wire box top 0.118 - 0.10 m)\n'
            f'        public const float MeshWorstEndR4 = {r["mesh_worst_end"]}f;          // MEASURED worst COUNTED hook end over the deck (line cut at hookLength), -1 deg .. tail strike\n'
            f'        public const float FusRearJointNeedR4 = {r["need_partjoint"]}f;         // INFERRED: 1.5 x peak joint load / 10\n'
            f'        public const float PeakHookForceR4 = {r["peak_hook_force_N"]}f, PeakJointForceR4 = {r["peak_joint_force_N"]}f, PeakJointTorqueR4 = {r["peak_joint_torque_Nm"]}f;   // INFERRED, 8.1 t\n'
            f'        public const float ArrestNoseStrokeR4 = {r["nose_stroke_r4"]}f, ArrestNoseStrokeOldR4 = {r["nose_stroke_old"]}f;   // INFERRED nose stroke in the arrest, 310k / 19k vs 250k / 15k\n'
            f'        public const float DropMainStrokeR4 = {d["main"]}f, DropNoseStrokeR4 = {d["nose"]}f;   // INFERRED 4 m/s drop (tools/flightmodel/fi44_drop.py)\n')


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R4: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    # ------------------------------------------------------------ templates, methods, weapons
    rep('new[] { "COIN", "CAS1", "trainer", "gun_57mm_pod", "gun_30mm_rotary_pod", "IRMS1_triple", "EW1" })',
        'new[] { "COIN", "CAS1", "trainer", "gun_57mm_pod", "gun_30mm_rotary_pod", "IRMS1_triple", "EW1", "TailHook_Multirole1" })')   # R4: the stock TailHook
    rep('        // R1: the mount prefabs reference meshes of the generated bank, so they are saved after it (SaveEverything)\n',
        rd('fi44_r4_methods.cs') + consts() + '\n'
        '        // R1: the mount prefabs reference meshes of the generated bank, so they are saved after it (SaveEverything)\n')
    rep('sets.Clear(); fusStationLog.Clear(); pack30 = pack57 = rack12 = null; setPack = setFusL = setFusR = setWing = null; pendingMounts.Clear(); r1ArtLog.Clear();',
        'sets.Clear(); fusStationLog.Clear(); pack30 = pack57 = rack12 = null; setPack = setFusL = setFusR = setWing = null; pendingMounts.Clear(); r1ArtLog.Clear();\n'
        '            hookMountR4 = null; setHook = null; r4Log.Clear();   // FI-44 R4')
    rep('            CleanDamageRenderers();\n\n            var all = sets.SelectMany',
        '            R4Hook();   // FI-44 R4: the Tail Hook set (the last HUD set), before the damage lists are cleaned (the model arm leaves them)\n'
        '            CleanDamageRenderers();\n\n            var all = sets.SelectMany')
    rep('s == setWing ? wg : null', 's == setWing ? wg : s == setHook ? hookMountR4 : null', count=2)   # R4: every preset + the player default carry the hook
    # ------------------------------------------------------------ arm materials (review fix 2026-12-18): the model's arm slots 'hook' (satin dark grey) and
    # 'hook_tip' (bare steel claw) = the LF-40 finish accepted 2026-11-29 (LF40_hook / LF40_hook_tip; fi44_liv.HOOK_FINISH). The first R4 arm used
    # gear_metal (light) + gun_steel (near black), the reverse. Model (blender/fi44/fi44_hook.py) and builder change together: an unknown slot stops the build.
    rep('            { "gun_steel", (new Color(0.16f, 0.16f, 0.17f), 0.75f, 0.45f) }, { "stab_rib", (new Color(0.12f, 0.12f, 0.13f), 0.20f, 0.30f) } };',
        '            { "gun_steel", (new Color(0.16f, 0.16f, 0.17f), 0.75f, 0.45f) }, { "stab_rib", (new Color(0.12f, 0.12f, 0.13f), 0.20f, 0.30f) },\n'
        '            // R4 hook arm (unity/gen_fi44_r4.py): satin dark grey arm, bare steel claw (= the LF-40 LF40_hook / LF40_hook_tip finish)\n'
        '            { "hook", (new Color(0.29f, 0.30f, 0.31f), 0.15f, 0.55f) }, { "hook_tip", (new Color(0.56f, 0.57f, 0.58f), 0.85f, 0.60f) } };')
    # ------------------------------------------------------------ hangars (design 8)
    rep('        static readonly string[] Hangars = { "hangar_med", "revetment1", "shelter1" };   // design 8: land only, no carriers',
        '        static readonly string[] Hangars = { "hangar_med", "revetment1", "shelter1", "FleetCarrier1" };   // R4 (design 8): + the Hyperion lifts (HangarsR4: hangar_R1-R3)')
    rep('            foreach (var h in Hangars) op.hangars.Add(new Blueprinter.OpAddAircraftToHangars.HangarTarget { hangarUnitJsonKey = h, hangarNames = new List<string> { h } });',
        '            foreach (var (hu, hn) in HangarsR4) op.hangars.Add(new Blueprinter.OpAddAircraftToHangars.HangarTarget { hangarUnitJsonKey = hu, hangarNames = hn.ToList() });   // R4')
    rep('                    R($"hangars: exactly {string.Join(", ", Hangars)} (land bases only, no carrier)", op != null && op.aircraftJsonKey == JsonKey && hs.Count == 3 && Hangars.All(hs.Contains), $"[{string.Join(", ", hs)}]");',
        '                    R($"hangars: units exactly {string.Join(", ", Hangars)} (R4: + FleetCarrier1; names in the R4 row)", op != null && op.aircraftJsonKey == JsonKey && hs.Count == 4 && Hangars.All(hs.Contains), $"[{string.Join(", ", hs)}]");')
    # ------------------------------------------------------------ struts (design 8)
    rep('        public const float GearNoseK = 250000f, GearNoseC = 15000f, GearNoseTravel = 0.32f, GearNoseMaxComp = 0.28f;',
        '        public const float GearNoseK = 310000f, GearNoseC = 19000f, GearNoseTravel = 0.32f, GearNoseMaxComp = 0.28f;   // R4 (design 8): was 250k / 15k; arrest slap-down 0.29 -> 0.25 m (fi44_hook.py)')
    # ------------------------------------------------------------ CHECK rows
    rep('                        ("Wing Pylons", "null,FI44_irms1_x12," + string.Join(",", WingStock), "wing_outer_L,wing_outer_R") };',
        '                        ("Wing Pylons", "null,FI44_irms1_x12," + string.Join(",", WingStock), "wing_outer_L,wing_outer_R"),\n'
        '                        ("Tail Hook", "null," + HookKeyR4, "fus_rear") };   // R4')
    rep('on wing_outer_L / R; Empty first, no preclusion, no built-in guns; no hook set in R0 (model has none)",',
        'on wing_outer_L / R | Tail Hook (R4: FI44_tailhook on fus_rear); Empty first, no preclusion, no built-in guns",')
    rep('the description promises no carrier wires (R3: the seat and the glass cockpit are built)"',
        'the description promises no carrier wires (R3: the seat and the glass cockpit are built; R4 builds the hook, the text waits for the H1 / H2 game probes)"')
    rep('                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n',
        rd('fi44_r4_check.cs') + '                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n')
    for need in ('R4Hook();', 'HangarsR4', 'R4 hook Linecast', 'GearNoseK = 310000f', '"TailHook_Multirole1" })', '{ "hook_tip", (new Color('):
        assert need in s, 'R4: missing ' + need
    return s
