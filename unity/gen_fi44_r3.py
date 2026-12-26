"""FI-44 R3 (2026-12-13, dev only, ship-gated; docs/fi44_design.md 6.2, 6.3, 13): called once from unity/gen_fi44build.py generate() after
gen_fi44_r1e.apply. Wires the R3 art (blender/fi44/fi44_cockpit.py, contract fi44.cockpit) with stock components only (no AI code, no Harmony):

1 Seat: our fitted mesh on the pilot figure's stock EjectionSeat child, Pilot.ejectionSeat true (the Me 262 bails out). The pilot the game
  spawns brings the stock seat mesh: src/B25H.Instruments/FI44Cockpit.cs puts ours on it.
2 Canopy: two stock Canopy components (hood, rear glazing), jettisoned by the stock ejection sequence; on the ground the stock trigger opens
  the hood only.
3 Cockpit: stock FS-12 stick / throttle meshes, switch-panel and seat materials; stock twin-jet screen tacScreen_Multirole1 on our four displays
  (the CI-22 screen of the Me 262 has a propeller page, and its engine pages never found our engines).
4 The Me 262 cockpit code (dials, lamps, Revi, retrofit screen) and its materials are cut out, not only switched off.
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))


def cockpit_view():
    """the cockpit-view test class of LF40Build.cs (R7b), on our display object"""
    s = open(os.path.join(HERE, 'Editor', 'LF40Build.cs'), encoding='utf-8', newline='').read()
    a = s.index('        sealed class CockpitView\n'); b = s.index('\n        }\n', a) + len('\n        }\n')
    c = s[a:b]
    assert c.count('"cockpit_screen_c_int|"') == 2 and c.count('Screens(Vector3 off)') == 1, 'R3: LF-40 CockpitView changed'
    c = c.replace('"cockpit_screen_c_int|"', '"ck_screen_int|tacScreen"')
    skip = '                        if (who.StartsWith("EjectionSeat|")) { seat++; continue; }      // the stock seat\'s own mesh is not ours: exempt by name, counted\n'
    assert c.count(skip) == 1
    return '        // copied by unity/gen_fi44_r3.py from LF40Build.cs (R7b cockpit-view test); our seat is judged like every other part\n' + c.replace(skip, '')


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R3: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    def splice(start, end, new):
        nonlocal s
        assert s.count(start) == 1, f'R3: splice start {s.count(start)} x: {start[:100]}'
        a = s.index(start); b = s.index(end, a + len(start)); s = s[:a] + new + s[b:]

    # ------------------------------------------------------------ period cockpit out
    rep('        public const bool R4Cockpit = true;', '        public const bool R4Cockpit = false;   // FI-44 R3: the Me 262 period cockpit; its code is cut out by gen_fi44_r3.py')
    rep('        public const bool R5r6eLampColour = true;', '        public const bool R5r6eLampColour = false;   // FI-44 R3: no gear lamps')
    rep('            if (R4Cockpit) R4Materials(lit);\n', '            R3Materials(lit);   // FI-44 R3\n')
    splice('        // R4 cockpit materials (me262_geom.MAT_RGBA R4 slots)', '        // =================================================================== the prefab\n', '')
    splice('            if (R4Cockpit) tex["me262_gauges"] =', '\n', '            // FI-44 R3: no dial atlas')
    rep('        public static readonly string[] PeriodObjects = { "ck_revi", "fug16_", "fug25_" };',
        '        public static readonly string[] PeriodObjects = { "fug16_", "fug25_" };   // R3: the model brings no period cockpit any more (the CHECK row looks for all of it)')
    # ------------------------------------------------------------ text (the round that builds it puts it back, design 10)
    rep('nose heat sensor and laser designator replace radar. A removable " +\n',
        'nose heat sensor and laser designator replace radar. The glass cockpit has a head-up display and an ejection seat cut to fit under the old canopy line. A removable " +\n')
    rep('new[] { "carrier", "wires", "ejection", "glass cockpit", "zero-zero" }', 'new[] { "carrier", "wires", "zero-zero" }')
    rep('the description promises no carrier wires, ejection seat or glass cockpit"', 'the description promises no carrier wires (R3: the seat and the glass cockpit are built)"')
    # ------------------------------------------------------------ prefab
    rep('            if (R1cAirbrakePanels) AirbrakeHingesR1c();', '            R3TakeSeat();   // FI-44 R3\n            if (R1cAirbrakePanels) AirbrakeHingesR1c();')
    rep('        // ------------------------------------------------------------------ cockpit (R1: simple box cockpit, the stock CI-22 pilot figure without its ejection seat)\n',
        rd('fi44_r3_methods.cs') + '        // ------------------------------------------------------------------ cockpit (R3: glass cockpit, the stock pilot figure on our fitted ejection seat)\n')
    rep('            foreach (var t in fig.GetComponentsInChildren<Transform>(true).ToList()) if (t != null && t.name == "EjectionSeat") Object.DestroyImmediate(t.gameObject);\n',
        '            R3Seat(fig);\n')
    splice('            if (R4bReviEye && R4Cockpit)\n            {   // R4b blocker 3: the eye on', '            foreach (var comp in fig.GetComponentsInChildren<Component>(true))', '')
    rep('S(pc, "ejectionSeat", false);', 'S(pc, "ejectionSeat", true);')
    rep('            var copyNames = new List<string> { "root", "fus_nose", "canopy_windscreen", "canopy_hood", "canopy_rear" };\n',
        '            var sr = R3StockParts(); R3Seals();   // before the list: the stick and throttle get their stock meshes here\n'
        '            var copyNames = new List<string> { "root", "fus_nose", "canopy_windscreen", "canopy_hood", "canopy_rear", "canopy_mdc", "canopy_rear_seal" };\n')
    splice('            if (R4Cockpit) copyNames.AddRange(', '            foreach (var n in copyNames.Distinct())', '')
    splice('            MeshRenderer sr;\n            var tacE = ', '            if (R5r6dExtFlash) exteriorR.AddRange(extFlashR);', '')
    rep('            S(ck, "tacScreenRender", sr); S(ck, "aircraft", aircraft);\n',
        '            S(ck, "tacScreenRender", sr); S(ck, "aircraft", aircraft);\n'
        '            S(ck, "tacScreenUIPrefab", Asset<GameObject>("GameObject/tacScreen_Multirole1_PLACEHOLDER.prefab"));   // the stock twin-jet pages\n')
    rep('S(js, "transform", DrivenFrame(Find("ck_stick"))); S(js, "range", 14f);', 'S(js, "transform", DrivenFrame(Find("ck_stick"))); S(js, "range", StickRangeR3);')
    rep('S(th, "transform", DrivenFrame(Find("ck_throttles"))); S(th, "range", 40f);', 'S(th, "transform", DrivenFrame(Find("ck_throttles"))); S(th, "range", ThrottleRangeR3);')
    splice('            L($"cockpit: {(R4Cockpit ? ', '\n', '            L($"cockpit: R3 glass cockpit (four displays, HUD pane, stock stick / throttle, fitted seat), {cockpitR.Count} cockpit-layer copies");')
    # ------------------------------------------------------------ canopy
    rep('            var box = hoodT.gameObject.AddComponent<BoxCollider>(); box.center = hmf.sharedMesh.bounds.center; box.size = hmf.sharedMesh.bounds.size; box.enabled = false;\n'
        '            hood = CloneComp(TplComp<Canopy>("COIN:canopyFrame_F"), mount.gameObject);\n'
        '            hood.ejectionTransform = mount; hood.attachedPart = cp; hood.mass = 40f; hood.ejectionCollider = box;\n'
        '            S(hood, "ejectionForce", new Vector3(0f, 4000f, 0f)); S(hood, "forcePosition", new Vector3(0f, 0f, 0.2f));   // mount local Y = up\n',
        '            var frame = Find("canopy_eject");                  // R3: the jettison frame at the hood centre, aircraft axes\n'
        '            if (!mount.IsChildOf(frame)) throw new Exception("hoodMount is not under canopy_eject");\n'
        '            hood = CloneComp(TplComp<Canopy>("COIN:canopyFrame_F"), frame.gameObject);\n'
        '            hood.ejectionTransform = frame; hood.attachedPart = cp; hood.mass = HoodMassR3; hood.ejectionCollider = R3JettisonBox(hoodT, frame);\n'
        '            S(hood, "ejectionForce", HoodForceR3); S(hood, "forcePosition", JettisonPointR3);\n')
    rep('            S(aircraft, "canopies", new[] { hood });\n', '            S(aircraft, "canopies", new[] { hood, R3RearCanopy(cp) });\n')
    rep('            L($"hood: Canopy on hoodMount, hinge hoodHinge', '            L($"hood: Canopy on canopy_eject, hinge hoodHinge')
    # ------------------------------------------------------------ CHECK rows of the Me 262 that change
    # Collider.ClosestPoint gives the query point itself for a switched-off collider (the seat's): it would read every muzzle as inside
    rep('var cols = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.convex && c.sharedMesh != null).ToList();\n                    foreach (var key in new[] { "FI44_pack_30x4"',
        'var cols = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.enabled && c.convex && c.sharedMesh != null).ToList();\n                    foreach (var key in new[] { "FI44_pack_30x4"')
    rep('                    bool ok = cans.Length == 1 && cans[0].transform.name == "hoodMount";\n',
        '                    cans = cans.Where(c => c.name == "canopy_eject").ToArray();   // R3: the rear glazing is the second Canopy (R3 rows)\n'
        '                    bool ok = cans.Length == 1 && T("hoodMount") != null && T("hoodMount").IsChildOf(cans[0].transform);\n')
    rep('Vector3.Dot(inst.transform.InverseTransformDirection(cans[0].transform.right), Vector3.forward) > 0.99f;',
        'Vector3.Dot(inst.transform.InverseTransformDirection(T("hoodMount").right), Vector3.forward) > 0.99f;')
    rep('hoodMount local X = {inst.transform.InverseTransformDirection(cans[0].transform.right).ToString("F3")},', 'hoodMount local X = {inst.transform.InverseTransformDirection(T("hoodMount").right).ToString("F3")},')
    rep('R("hood: one stock Canopy on hoodMount (local X = +z), hinge', 'R("hood: stock Canopy on canopy_eject over hoodMount (local X = +z), hinge')
    splice('                    var pl = inst.GetComponentsInChildren<Pilot>(true);\n                    R("pilot: one stock pilot figure, no ejection seat (1944',
           '                    var cs = inst.GetComponentsInChildren<ControlSurface>(true);', '')
    splice('                // ---- R4 rows (design 5 cockpit', '                if (R4Slats)\n', rd('fi44_r3_check.cs'))
    splice('                if (R4bReviEye && R4Cockpit)\n                {   // R4b blocker 3: reticle', '                // ---- r5r6d rows', '')
    rep('FirstOrDefault(r => r.name == "ck_seat");', 'FirstOrDefault(r => r.name == "EjectionSeat");   // R3: the fitted seat')
    rep('                    var rr = inst.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "ck_revi_reticle");\n', '')
    rep('                    float retDeg = vp != null && rr != null ? Vector3.Angle(inst.transform.InverseTransformDirection(rr.bounds.center - vp.position), Vector3.forward) : 99f;\n', '')
    rep('; the Revi reticle is visual only (its angle off the eye line is reported, not judged)",', '",')
    rep('; reticle {retDeg:F2} deg off the eye line"', '"')
    rep('                    var c0 = cans != null && cans.Length == 1 ? cans[0] : null;\n',
        '                    var c0 = cans != null && cans.Length == 2 && cans[0].name == "canopy_eject" ? cans[0] : null;   // R3: [1] = the rear glazing\n')
    rep('                    R($"r5r6d canopy wiring (U3;',
        '                    ok &= cans != null && cans.Length == 2 && ((IEnumerable)G(cans[1], "canopyHinges")).Cast<object>().Count() == 0;   // R3: the ground trigger opens the hood only\n'
        '                    R($"r5r6d canopy wiring (U3;')
    rep('Aircraft.canopies = the one hood Canopy,', 'Aircraft.canopies = the hood Canopy (+ the hinge-less rear glazing),')
    # ------------------------------------------------------------ the cockpit-view test class, at the end of the builder
    e = s.rstrip(); assert e.endswith('\n    }\n}'), 'R3: builder end'
    s = e[:-len('    }\n}')] + '\n' + cockpit_view() + '    }\n}\n'
    for gone in ('R4Materials', '"ck_revi_reticle"', '"revi_glass"', 'lamp_red_knob', '"FI44_ck_leather"', 'tac_screen_quad', '"me262_gauges"'):
        assert gone not in s, 'R3: period cockpit code left: ' + gone
    return s
