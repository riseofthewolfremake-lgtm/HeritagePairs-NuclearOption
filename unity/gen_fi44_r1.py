"""FI-44 R1 (2026-12-13, art into the build; docs/fi44_design.md 13 R1): the model / skin / tail / engine-exit / sensor edits on top of the
R0 FI44Build text. Called once from unity/gen_fi44build.py generate() (last step); kept in its own file so the R1 geometry work and the R1
AI-landing work (gen_fi44build.py section 3b) do not edit the same lines. Weapon / rack / pack changes live in unity/fi44_sections/
fi44_weapons.cs and fi44_check_weapons.cs.

  - model: assets/model_fi44/fi44.fbx + fi44_contract.json (blender/fi44/run_fi44_r1.py); skin maps + the two placeholder liveries re-baked on
    the FI-44 atlas (assets/textures_fi44/fi44_*); new plain materials for the fan, nozzle, sensor window, gun steel and the stab root rib
  - all-moving tailplane (design 2.3): stab_L / R = one AeroPart each (the model's stab_X = collider source, renderer removed; 45 kg = stab 35 +
    elevator 10, 2.0 m^2 = 1.15 + 0.85, tail airfoil), the visible stab_X_visible on a hinge at the 25 % MAC pivot driven by a stock
    ControlSurface +-13 deg; no elevator parts, no R2d elevator area device
  - engines: JetNozzle / exhaust at the model's nozzle_exit_L / R (the petal nozzle exit) instead of the Me 262 thrust_ points
  - sensors: TargetDetector scanner = sensor_tip, TargetCam forward mount = sensor_cam, LaserDesignator on its own object at sensor_laser
  - mount prefabs saved after the generated-mesh bank (SaveFI44Mounts, fi44_weapons.cs)
"""


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R1: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    # ------------------------------------------------------------ model + textures
    rep('const string RepoModel = @"C:\\Users\\User\\Nuclear Option B-25\\assets\\model_me262\\me262.fbx";',
        'const string RepoModel = @"C:\\Users\\User\\Nuclear Option B-25\\assets\\model_fi44\\fi44.fbx";   // R1: the FI-44 art model (blender/fi44)')
    rep('const string RepoTextures = @"C:\\Users\\User\\Nuclear Option B-25\\assets\\textures_me262";',
        'const string RepoTextures = @"C:\\Users\\User\\Nuclear Option B-25\\assets\\textures_me262";       // read only: cockpit dial atlas\n'
        '        const string RepoTexturesFI44 = @"C:\\Users\\User\\Nuclear Option B-25\\assets\\textures_fi44";   // R1: skin maps + placeholder liveries on the FI-44 atlas\n'
        '        static string FiTex(string meName) => Path.Combine(RepoTexturesFI44, Own(meName) + ".png");')
    rep('var p = Path.Combine(Path.GetDirectoryName(RepoModel), "me262_contract.json");',
        'var p = Path.Combine(Path.GetDirectoryName(RepoModel), "fi44_contract.json");   // R1: blender/fi44/export_fi44.py')
    rep('if ((string)jo["meta"]["jsonKey"] != ModelKey) throw new Exception("contract is not the placeholder Me 262 model");',
        'if ((string)jo["meta"]["jsonKey"] != ModelKey) throw new Exception("contract is not the FI-44 model");')
    rep('tex["me262_skin_b"] = ImportTex(Path.Combine(RepoTextures, R0Liveries[0].file + ".png"), "me262_skin_b");   // FI-44 R0: PALA placeholder base',
        'tex["me262_skin_b"] = ImportTex(FiTex(R0Liveries[0].file), "me262_skin_b");   // FI-44: PALA placeholder base (R1: re-baked on the FI-44 atlas)')
    rep('foreach (var lv in R0Liveries) tex[lv.file] = ImportTex(Path.Combine(RepoTextures, lv.file + ".png"), lv.file);',
        'foreach (var lv in R0Liveries) tex[lv.file] = ImportTex(FiTex(lv.file), lv.file);')
    rep('tex["me262_skin_n"] = R3PanelMaps ? ImportTex(Path.Combine(RepoTextures, "me262_skin_n.png"), "me262_skin_n")',
        'tex["me262_skin_n"] = R3PanelMaps ? ImportTex(FiTex("me262_skin_n"), "me262_skin_n")')
    rep('tex["me262_skin_ao"] = R3PanelMaps ? ImportTex(Path.Combine(RepoTextures, "me262_skin_ao.png"), "me262_skin_ao")',
        'tex["me262_skin_ao"] = R3PanelMaps ? ImportTex(FiTex("me262_skin_ao"), "me262_skin_ao")')
    rep('L($"textures: {tex.Count} (placeholder skin from {RepoTextures}, ',
        'L($"textures: {tex.Count} (FI-44 skin from {RepoTexturesFI44}, ')
    rep('''        static (float, LiveryData.TextureColor[]) LiveryJson(string file)
        {
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTextures, "me262_liveries.json")));
            foreach (var kv in jo)
            {
                var e = (Newtonsoft.Json.Linq.JObject)kv.Value;
                if (Path.GetFileNameWithoutExtension((string)e["texture"]) != file) continue;''',
        '''        static (float, LiveryData.TextureColor[]) LiveryJson(string file)
        {
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTexturesFI44, "fi44_liveries.json")));   // R1: the re-baked rows
            foreach (var kv in jo)
            {
                var e = (Newtonsoft.Json.Linq.JObject)kv.Value;
                if (Path.GetFileNameWithoutExtension((string)e["texture"]) != Own(file)) continue;''')
    rep('File.Exists(Path.Combine(RepoTextures, "me262_skin_lines.png"))', 'File.Exists(FiTex("me262_skin_lines"))')
    rep('''{ "tank", (new Color(0.30f, 0.27f, 0.20f), 0.0f, 0.25f) } };''',
        '''{ "tank", (new Color(0.30f, 0.27f, 0.20f), 0.0f, 0.25f) },
            // R1 FI-44 art slots (blender/fi44/fi44_art.py materials): fan face, petal nozzle, nose sensor window, gun steel, the stab root rib
            { "fan_blade", (new Color(0.50f, 0.51f, 0.52f), 0.80f, 0.55f) }, { "fan_hub", (new Color(0.10f, 0.10f, 0.11f), 0.30f, 0.40f) },
            { "nozzle_metal", (new Color(0.26f, 0.24f, 0.23f), 0.70f, 0.35f) }, { "sensor_glass", (new Color(0.07f, 0.065f, 0.045f), 0.10f, 0.92f) },
            { "gun_steel", (new Color(0.16f, 0.16f, 0.17f), 0.75f, 0.45f) }, { "stab_rib", (new Color(0.12f, 0.12f, 0.13f), 0.20f, 0.30f) } };''')

    # ------------------------------------------------------------ all-moving tailplane
    rep('enum Lift { Own, Wing, Stab, Fin, Hinge }', 'enum Lift { Own, Wing, Stab, Fin, Hinge, AllMoving }   // R1: AllMoving = the FI-44 stab (part + its own hinge)')
    rep('''                l.Add(new PartSpec("stab_" + s,       "fus_tail",        "stab_" + s,       "COIN:hstab",         35, 1.15f, 0.00f, 1, Lift.Stab, 30000));
                l.Add(new PartSpec("elevator_" + s,   "stab_" + s,       "elevator_" + s,   "COIN:elevator",      10, 0.85f, 0.00f, 3, Lift.Hinge, 15000));''',
        '''                // R1 all-moving tailplane (design 2.3): one part per side = the Me 262 stab + elevator (35 + 10 kg, 1.15 + 0.85 m^2), tail airfoil
                l.Add(new PartSpec("stab_" + s,       "fus_tail",        "stab_" + s,       "COIN:hstab",         45, 2.00f, 0.00f, 1, Lift.AllMoving, 30000));''')
    rep('''            else go = Find(s.mesh).gameObject;
            if (s.name != "FI44") go.name = s.name;''',
        '''            else if (s.lift == Lift.AllMoving)
            {   // R1: the model's stab_X is the part (collider source, renderer removed in MakeAeroPart); stab_X_visible (origin = the 25 % MAC pivot,
                // identity frame: local X = the pitch axis) goes on a hinge the ControlSurface turns; the lift frame turns with it
                go = Find(s.mesh).gameObject;
                var vis = Find(s.name + "_visible");
                var hinge = NewGO(s.name + "_hinge", go.transform, vis.position, vis.rotation);
                vis.SetParent(hinge.transform, true);
                liftNormals[s.name] = hinge.transform;
            }
            else go = Find(s.mesh).gameObject;
            if (s.name != "FI44") go.name = s.name;''')
    rep('            if (s.lift == Lift.Hinge) ln = liftNormals[s.name];\n',
        '            if (s.lift == Lift.Hinge || s.lift == Lift.AllMoving) ln = liftNormals[s.name];\n')
    rep('''            S(ap, "centerOfLift", col);
            L($"part {s.name}: mass {s.mass}''',
        '''            S(ap, "centerOfLift", col);
            if (s.lift == Lift.AllMoving)
            {   // R1: the stab part's own mesh is the collider source only; the visible stab is the hinge child
                Object.DestroyImmediate(go.GetComponent<MeshRenderer>()); Object.DestroyImmediate(go.GetComponent<MeshFilter>());
            }
            L($"part {s.name}: mass {s.mass}''')
    rep('                CS("elevator_" + side, "CAS1:elevator_" + side, -ElevThrowBuilt, 0, 0, 60f);\n',
        '                CS("stab_" + side, "CAS1:elevator_" + side, -StabThrowDeg, 0, 0, 60f);   // R1: all-moving tailplane +-13 deg (design 2.3)\n')
    rep('        public const bool R2dElevatorArea = true;', '        public const bool R2dElevatorArea = false;   // FI-44 R1: no elevator parts (all-moving tailplane); was true')

    # ------------------------------------------------------------ engines + sensors
    rep('                var thrustT = Find("thrust_" + s);\n',
        '                var thrustT = Find("nozzle_exit_" + s);   // R1: the petal nozzle exit of the FI-44 art (fi44_contract thrust)\n')
    rep('var tcF = NewGO("targetCamForward", nose.transform, new Vector3(0, -0.40f, 3.70f), Quaternion.identity, 0);',
        'var tcF = NewGO("targetCamForward", nose.transform, Find("sensor_cam").position, Quaternion.identity, 0);   // R1: the nose sensor window (design 4)')
    rep('''            var ld = CloneComp(TplComp<LaserDesignator>("COIN:nose"), nose.gameObject);
            S(ld, "unitPart", nose); S(ld, "aircraft", aircraft);
            aircraft.cockpitViewPoint''',
        '''            var ldGO = NewGO("laser_designator", nose.transform, Find("sensor_laser").position, Quaternion.identity, 0);   // R1: the nose sensor window (LF-40 pattern)
            var ld = CloneComp(TplComp<LaserDesignator>("COIN:nose"), ldGO);
            S(ld, "unitPart", nose); S(ld, "aircraft", aircraft);
            aircraft.cockpitViewPoint''')
    rep('S(detector, "attachedUnit", aircraft); S(detector, "scanner", parts["FI44"].transform);',
        'S(detector, "attachedUnit", aircraft); S(detector, "scanner", Find("sensor_tip"));   // R1: the nose sensor (design 4)')

    # ------------------------------------------------------------ review shots (graphics-mode Unity run, study folder only)
    rep('        // =================================================================== entry points\n',
        rd('fi44_r1_shots.cs') + '        // =================================================================== entry points\n')

    # ------------------------------------------------------------ save order
    rep('            SaveR4MPrefabs();\n            SaveR8Prefabs();\n', '            SaveR4MPrefabs();\n            SaveR8Prefabs();\n            SaveFI44Mounts();   // R1: pack / rack prefabs use bank meshes\n')

    # ------------------------------------------------------------ CHECK rows
    rep('R($"parts: 23 AeroParts with the FI-44 R0 masses (design 2.2 + pack frame) + the CoM trim (total {PartsTotalKg:F0} kg)", aps.Length == 23 &&',
        'R($"parts: 21 AeroParts (R1: all-moving stabs, no elevators) with the FI-44 masses (design 2.2 + pack frame) + the CoM trim (total {PartsTotalKg:F0} kg)", aps.Length == 21 &&')
    rep('R("controls: 5 ControlSurfaces (2 ailerons, 2 elevators, rudder), 4 HighLiftDevice flaps", cs.Length == 5 && hl.Length == 4',
        'R("controls: 5 ControlSurfaces (2 ailerons, 2 all-moving stabs, rudder), 4 HighLiftDevice flaps", cs.Length == 5 && hl.Length == 4')
    rep('bool okAll = cen.Count == 23 && nw != null', 'bool okAll = cen.Count == aps.Length && aps.Length == 21 && nw != null')   # R1: 21 parts (no elevators)
    rep('bad.Count == 0 && matsOk && n >= 40, $"{n} objects, materials {matsOk}"',
        'bad.Count == 0 && matsOk && n >= 38, $"{n} objects (R1: the Me 262 40 less the two stab-root seam strips the all-moving tail replaced), materials {matsOk}"')
    a = s.index('                    var els = inst.GetComponentsInChildren<ControlSurface>(true).Where(c => c.name.StartsWith("elevator_")).ToList();')
    b = s.index('                    if (R2dElevatorArea)\n', a)
    s = s[:a] + rd('fi44_r1_check_stab.cs') + s[b:]
    for gone in ('Find("thrust_"', 'new Vector3(0, -0.40f, 3.70f)', '"elevator_" + s,', 'model_me262\\\\me262.fbx'):
        assert gone not in s, 'R1: R0 code left: ' + gone
    return s
