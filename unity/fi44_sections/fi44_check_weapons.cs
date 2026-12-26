                // ---- FI-44 R0 weapons (docs/fi44_design.md 5; unity/gen_fi44build.py section fi44_check_weapons.cs)
                {
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var hs = wm?.hardpointSets ?? new HardpointSet[0];
                    string Keys(HardpointSet h) => string.Join(",", h.weaponOptions.Select(o => o == null ? "null" : o.jsonKey));
                    string PartOf(Hardpoint h) => h.part == null ? "null" : h.part.gameObject == inst ? "FI44" : h.part.name;
                    var want = new[] {
                        ("Gun Pack", "null,FI44_pack_30x4,FI44_pack_57", "fus_nose"),
                        ("Fuselage L", "null," + string.Join(",", FusOptions) + "," + NukeOption, "FI44"),
                        ("Fuselage R", "null," + string.Join(",", FusOptions), "FI44"),
                        ("Wing Pylons", "null,FI44_irms1_x12," + string.Join(",", WingStock), "wing_outer_L,wing_outer_R") };
                    var bad = new List<string>();
                    if (hs.Length != want.Length) bad.Add($"{hs.Length} sets");
                    for (int i = 0; i < Mathf.Min(hs.Length, want.Length); i++)
                    {
                        var (n, k, p) = want[i];
                        if (hs[i].name != n) bad.Add($"set {i} '{hs[i].name}'");
                        if (Keys(hs[i]) != k) bad.Add($"{n} options [{Keys(hs[i])}]");
                        if (string.Join(",", hs[i].hardpoints.Select(PartOf)) != p) bad.Add($"{n} parts [{string.Join(",", hs[i].hardpoints.Select(PartOf))}]");
                        if (hs[i].precludingHardpointSets.Count != 0) bad.Add($"{n} precludes");
                        if (hs[i].hardpoints.Any(h => h.BuiltInWeapons.Length != 0)) bad.Add($"{n} built-in weapons");
                    }
                    R("FI-44 sets (design 5.1, HUD order): Gun Pack (fus_nose, the two packs) | Fuselage L (6 stock + GPO-N) | Fuselage R (6 stock) | Wing Pylons (12-rail IRM-S1 rack + 2 stock) on wing_outer_L / R; Empty first, no preclusion, no built-in guns; no hook set in R0 (model has none)",
                        bad.Count == 0, bad.Count == 0 ? string.Join(" | ", hs.Select(h => $"{h.name}: {h.weaponOptions.Count - 1} options on {string.Join(",", h.hardpoints.Select(PartOf))}")) : string.Join("; ", bad));
                }
                {   // the two pack mounts, read from the saved assets the way the game reads them (WeaponMount.Initialize, Hardpoint.SpawnMount, Gun.AttachToHardpoint)
                    var info30 = Asset<WeaponInfo>("MonoBehaviour/Gun30mm_Rotary_PLACEHOLDER.asset"); var info57 = Asset<WeaponInfo>("MonoBehaviour/Gun57mm_Pod_PLACEHOLDER.asset");
                    foreach (var (key, nGuns, rounds, rate, emptyKg, gunInfo, label) in new[] {
                        ("FI44_pack_30x4", Pack30Guns, Pack30Rounds, Pack30Rate, Pack30EmptyKg, info30, $"30mm Cannon x4 ({Pack30Rounds} rounds)"),
                        ("FI44_pack_57", 1, Pack57Rounds, -1f, Pack57EmptyKg, info57, $"57mm Cannon ({Pack57Rounds} rounds)") })
                    {
                        var m = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/{key}.asset");
                        var bad = new List<string>();
                        var guns = m?.prefab != null ? m.prefab.GetComponentsInChildren<Gun>(true) : new Gun[0];
                        if (m == null || m.prefab == null) bad.Add("no mount / prefab");
                        if (guns.Length != nGuns) bad.Add($"{guns.Length} Guns");
                        foreach (var g in guns)
                        {
                            if ((int)G(g, "magazineCapacity") != rounds || (int)G(g, "magazines") != 0 || !(bool)G(g, "startLoaded")) bad.Add($"{g.name} magazine {G(g, "magazineCapacity")} x {G(g, "magazines")}");
                            if (rate > 0f && !Near((float)G(g, "fireRate"), rate)) bad.Add($"{g.name} fireRate {G(g, "fireRate")}");
                            if (g.info != gunInfo) bad.Add($"{g.name} info {g.info?.name}");
                            if (!Near((float)G(g, "spinRate"), 0f) || (G(g, "spinTransform") as Object) != null || (G(g, "recoilTransform") as Object) != null) bad.Add($"{g.name} spin / recoil");
                            var srcs = g.GetComponents<AudioSource>(); var fs = (AudioClip[])G(g, "fireSounds");
                            bool sndOk = srcs.Length >= 2 ? (G(g, "fireSustained") as AudioClip) != null && (G(g, "fireStart") as AudioClip) != null : srcs.Length == 1 && fs != null && fs.Length > 0 && fs.All(c => c != null);
                            if (!sndOk) bad.Add($"{g.name} sound ({srcs.Length} sources, {fs?.Length ?? 0} fireSounds)");
                            var mz = (Transform[])G(g, "muzzles");
                            if (mz == null || mz.Length != 1 || mz[0] == null || !mz[0].IsChildOf(m.prefab.transform)) bad.Add($"{g.name} muzzles");
                            var mp = (ParticleSystem[])G(g, "muzzleParticles");
                            if (mp == null || mp.Length == 0 || mp.Any(q => q == null || !q.transform.IsChildOf(m.prefab.transform))) bad.Add($"{g.name} muzzle fx");
                        }
                        var sgp = m?.prefab != null ? m.prefab.GetComponent<SetGlobalParticles>() : null;
                        var sys = sgp != null ? (List<ParticleSystem>)G(sgp, "systems") : null;
                        int nFx = guns.Sum(g => ((ParticleSystem[])G(g, "muzzleParticles"))?.Length ?? 0);
                        if (sys == null || sys.Count != nFx || sys.Any(q => q == null)) bad.Add($"SetGlobalParticles {sys?.Count} of {nFx}");
                        float loaded = emptyKg + nGuns * rounds * gunInfo.massPerRound;
                        string gameLabel = m?.info != null && guns.Length > 0 ? $"{m.info.weaponName} ({(int)G(guns[0], "magazineCapacity") * (1 + (int)G(guns[0], "magazines"))} rounds)" : "";
                        if (m != null && (m.GunAmmo || m.GearSafety || m.GroundSafety || !Near(m.emptyMass, emptyKg) || !Near(m.mass, loaded, 0.01f) || m.ammo != rounds || m.colorable)) bad.Add($"mount fields: GunAmmo {m.GunAmmo} Gear {m.GearSafety} Ground {m.GroundSafety} empty {m.emptyMass} mass {m.mass} ammo {m.ammo}");
                        if (gameLabel != label) bad.Add($"label '{gameLabel}'");
                        R($"pack {key}: {nGuns} stock Gun(s) {gunInfo.name} in the mount prefab, {rounds} rounds each{(rate > 0f ? $" at {rate} rpm" : "")}, sound path live (Gun.ShotSound), no spin / recoil object, own SetGlobalParticles; emptyMass {emptyKg} kg (pack frame {PackFrameKg} kg stays in fus_nose), loaded {loaded:F0} kg; game label '{label}'",
                            bad.Count == 0, bad.Count == 0 ? $"{guns.Length} guns, fx {nFx}, label '{gameLabel}', mass {m.mass:F1}" : string.Join("; ", bad));
                    }
                    R($"CoM input: the pack-loaded mass used by the CoM rows ({Pack30LoadedKg:F0} kg) equals both packs (stock massPerRound 30 mm {info30.massPerRound}, 57 mm {info57.massPerRound})",
                        Near(Pack30LoadedKg, Pack30EmptyKg + Pack30Guns * Pack30Rounds * info30.massPerRound, 0.01f) && Near(Pack30LoadedKg, Pack57EmptyKg + Pack57Rounds * info57.massPerRound, 1f),
                        $"30 mm {Pack30EmptyKg + Pack30Guns * Pack30Rounds * info30.massPerRound:F1}, 57 mm {Pack57EmptyKg + Pack57Rounds * info57.massPerRound:F1}");
                }
                {   // fire clear: each pack's bullet origins, with the pack hung on our hardpoint, lie outside every convex collider of ours and ahead of the nose
                    var hp = T("gunpack_hardpoint");
                    var fc = new List<string>(); bool okFc = hp != null;
                    Physics.SyncTransforms();
                    var cols = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.convex && c.sharedMesh != null).ToList();
                    foreach (var key in new[] { "FI44_pack_30x4", "FI44_pack_57" })
                    {
                        var m = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/{key}.asset");
                        if (hp == null || m?.prefab == null) { okFc = false; continue; }
                        var pk = (GameObject)Object.Instantiate(m.prefab, hp);
                        Physics.SyncTransforms();
                        foreach (var g in pk.GetComponentsInChildren<Gun>(true))
                        {
                            var o = ((Transform[])G(g, "muzzles"))[0];
                            bool inside = cols.Any(c => (c.ClosestPoint(o.position) - o.position).sqrMagnitude < 1e-8f);
                            float bore = Vector3.Angle(inst.transform.InverseTransformDirection(o.forward), Vector3.forward);
                            okFc &= !inside && bore < 0.5f;
                            fc.Add($"{key}/{g.name} z {inst.transform.InverseTransformPoint(o.position).z:F2}{(inside ? " INSIDE" : "")} bore {bore:F2} deg");
                        }
                        Object.DestroyImmediate(pk);
                    }
                    R("pack fire clear: hung on gunpack_hardpoint, every bullet origin lies outside every convex collider of ours (MuzzlesAheadOfHull law) and fires along the aircraft axis (< 0.5 deg)", okFc && fc.Count == Pack30Guns + 1, string.Join("; ", fc));
                }
                {   // the 12-rail IRM-S1 rack (D1; R1: the FI-44 rack art + stock missiles)
                    var m = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/FI44_irms1_x12.asset");
                    var stock = Mount("IRMS1_triple");
                    var ws = m?.prefab != null ? m.prefab.GetComponentsInChildren<Weapon>(true) : new Weapon[0];
                    var mis = m?.info?.weaponPrefab != null ? m.info.weaponPrefab.GetComponent<Missile>() : null;
                    var pos = ws.Select(w => m.prefab.transform.InverseTransformPoint(w.transform.position)).ToList();   // rack-root space (the Weapon may sit on a child of its launcher)
                    float minGap = 99f;
                    for (int i = 0; i < pos.Count; i++) for (int j = i + 1; j < pos.Count; j++) minGap = Mathf.Min(minGap, Vector2.Distance(new Vector2(pos[i].x, pos[i].y), new Vector2(pos[j].x, pos[j].y)));
                    bool ok = m != null && ws.Length == RackRails && ws.All(w => w.info == stock.info) && m.info == stock.info && mis != null
                        && Near(m.mass, RackEmptyKg + RackRails * mis.definition.mass, 0.01f) && Near(m.emptyMass, RackEmptyKg) && m.GearSafety == stock.GearSafety && m.GroundSafety == stock.GroundSafety
                        && minGap >= RackColPitch - 0.001f && Mathf.Abs(pos.Sum(p => p.x)) < 0.001f && ws.All(w => Vector3.Angle(m.prefab.transform.InverseTransformDirection(w.transform.up), Vector3.up) < 0.5f);
                    R($"IRM-S1 x12 rack (D1, R1 art): {RackRails} stock IRM-S1 rails ({RackRows} x {RackCols}, rail gaps >= {RackColPitch} m, symmetric, rails level), the stock IRM-S1 info on every rail, mass = {RackEmptyKg} + 12 x the missile (WeaponMount.Initialize rule), stock safeties",
                        ok, m == null ? "no mount" : $"{ws.Length} rails, min gap {minGap:F3} m, sum x {pos.Sum(p => p.x):F4}, rails level {ws.All(w => Vector3.Angle(m.prefab.transform.InverseTransformDirection(w.transform.up), Vector3.up) < 0.5f)}, missile {(mis != null ? mis.definition.mass.ToString("F1") : "null")} kg, info {m.info?.name}, mass {m.mass:F1}, launch-path clearance NOT measured in R0");
                }
                {   // fuselage stations (design 0.1 #3 / 5.2): FI-44 only, outboard of the Me 262 +-0.27 m; widest stores side by side, gear down, ground at the rest attitude
                    var hl = T("fus_hardpoint_L"); var hr = T("fus_hardpoint_R");
                    var det = new List<string>(); bool ok = hl != null && hr != null;
                    if (ok)
                    {
                        var pl = inst.transform.InverseTransformPoint(hl.position); var pr = inst.transform.InverseTransformPoint(hr.position);
                        ok &= Near(Mathf.Abs(pl.x), FusStationX, 0.001f) && (new Vector3(-pl.x, pl.y, pl.z) - pr).magnitude < 0.002f && fusStationLog.Count == 2 && fusStationLog.All(s => s.Contains("skin"));
                        det.Add($"L {pl.ToString("F3")}, R {pr.ToString("F3")}");
                        var wheels = new[] { "gear_nose_wheel", "gear_main_L_wheel", "gear_main_R_wheel" }.Select(T).Where(t => t != null).Select(t => t.GetComponentsInChildren<Renderer>(true).Select(r => r.bounds)).SelectMany(b => b).ToList();
                        float groundY = -(def != null ? def.spawnOffset.y : 1f) + SpawnLift;      // aircraft frame, level approximation of the rest attitude (AABB check, stated)
                        foreach (var key in FusOptions)
                        {
                            var m = Mount(key);
                            if (m.prefab == null) continue;
                            var a = (GameObject)Object.Instantiate(m.prefab, hl); var b = (GameObject)Object.Instantiate(m.prefab, hr);
                            Bounds Bx(GameObject g) { var rs = g.GetComponentsInChildren<Renderer>(true); if (rs.Length == 0) return new Bounds(g.transform.position, Vector3.zero); var bb = rs[0].bounds; foreach (var r in rs) bb.Encapsulate(r.bounds); return bb; }
                            var ba = Bx(a); var bb2 = Bx(b);
                            float gap = bb2.min.x - ba.max.x;     // R is +x
                            float low = Mathf.Min(ba.min.y, bb2.min.y) - inst.transform.position.y;
                            bool hitsWheel = wheels.Any(w => w.Intersects(ba) || w.Intersects(bb2));
                            bool rowOk = gap >= 0.03f && low - groundY >= 0.15f && !hitsWheel;
                            ok &= rowOk;
                            det.Add($"{key} gap {gap:F2} m, ground {low - groundY:F2} m{(hitsWheel ? ", TOUCHES A WHEEL" : "")}{(rowOk ? "" : " FAIL")}");
                            Object.DestroyImmediate(a); Object.DestroyImmediate(b);
                        }
                    }
                    R($"fuselage stations at |x| {FusStationX} m on the belly skin (Me 262 stations untouched): every fuselage option side by side L + R >= 30 mm apart, >= 0.15 m above the ground, clear of the wheels (gear down; AABB of the stock mount renderers, level attitude)",
                        ok, string.Join("; ", det));
                }
                {   // loadouts (design 5.5)
                    var names = prm?.StandardLoadouts?.Select(x => x.Name).ToArray() ?? new string[0];
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    int ns = wm?.hardpointSets?.Length ?? -1;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[0] / [1]; read through Port035.W
                    var pd = Port035.PlayerDefault(prm);
                    bool ok = names.SequenceEqual(PresetNames) && pd != null && Port035.W(pd).Count == ns
                        && Port035.W(pd).Select(w => w?.jsonKey).SequenceEqual(Port035.W(prm.StandardLoadouts[0].loadout).Select(w => w?.jsonKey))
                        && prm.StandardLoadouts.All(s => Port035.W(s.loadout).Count == ns && Port035.W(s.loadout)[0] != null && Port035.W(s.loadout).Select((w, i) => w == null || wm.hardpointSets[i].weaponOptions.Contains(w)).All(x => x) && !s.disabled && Near(s.FuelRatio, DefaultFuel));
                    R($"loadouts: DefaultPlayerLoadout (player default) = Pulk; presets {string.Join(" | ", PresetNames)}, one entry per set, only that set's options, never an empty gun pack, all enabled for AI spawns (stock rule)",
                        ok, string.Join(" | ", (prm?.StandardLoadouts ?? new StandardLoadout[0]).Select(s => s.Name + ": " + string.Join(", ", Port035.W(s.loadout).Select(w => w?.jsonKey ?? "-")))));
#else
                    bool ok = names.SequenceEqual(PresetNames) && prm.loadouts.Count == 2 && prm.loadouts[0].weapons.Count == ns && prm.loadouts[0].weapons.All(w => w == null)
                        && prm.loadouts[1].weapons.Select(w => w?.jsonKey).SequenceEqual(prm.StandardLoadouts[0].loadout.weapons.Select(w => w?.jsonKey))
                        && prm.StandardLoadouts.All(s => s.loadout.weapons.Count == ns && s.loadout.weapons[0] != null && s.loadout.weapons.Select((w, i) => w == null || wm.hardpointSets[i].weaponOptions.Contains(w)).All(x => x) && !s.disabled && Near(s.FuelRatio, DefaultFuel));
                    R($"loadouts: loadouts[1] (player default) = Pulk; presets {string.Join(" | ", PresetNames)}, one entry per set, only that set's options, never an empty gun pack, all enabled for AI spawns (stock rule)",
                        ok, string.Join(" | ", (prm?.StandardLoadouts ?? new StandardLoadout[0]).Select(s => s.Name + ": " + string.Join(", ", s.loadout.weapons.Select(w => w?.jsonKey ?? "-")))));
#endif
                }
                // ---- FI-44 R0 systems and identity values (design 1, 4, 7)
                {
                    var bad = new List<string>();
                    var js = inst.GetComponentsInChildren<RadarJammer>(true);
                    if (js.Length != 1 || !Near((float)G(js[0], "jammingIntensity"), JammerIntensity) || !Near((float)G(js[0], "powerUsage"), JammerPowerKW) || !Near((float)G(js[0], "capacitance"), JammerCapacitance)) bad.Add($"{js.Length} jammers");
                    var ps = inst.GetComponentsInChildren<PowerSupply>(true);
                    if (ps.Length != 1 || !Near((float)G(ps[0], "maxCharge"), PowerMaxCharge) || !Near((float)G(ps[0], "chargePerRPM"), PowerChargePerRPM, 1e-6f) || ((GameObject[])G(ps[0], "powerSources")).Length != 2) bad.Add("power supply");
                    var td = inst.GetComponentInChildren<TargetDetector>(true);
                    if (td == null || !Near((float)G(td, "visualRange"), OpticsRange) || !Near((float)G(td, "magnification"), OpticsZoom)) bad.Add("target detector");
                    if (inst.GetComponentsInChildren<Radar>(true).Length != 0) bad.Add("a Radar");
                    if (inst.GetComponentInChildren<LaserDesignator>(true) == null || ac.targetCam == null) bad.Add("laser / target cam");
                    if (def == null || !Near(def.radarSize, RadarSize) || !Near(def.value, Value) || prm.rankRequired != Rank || !Near(def.roleIdentity.antiAir, RoleAir) || !Near(def.roleIdentity.antiSurface, RoleSurface)) bad.Add("definition values");
                    if (def == null || !Near(def.aircraftInfo.maxSpeed, EncMaxSpeed) || !Near(def.aircraftInfo.stallSpeed, EncStall) || !Near(def.aircraftInfo.emptyWeight, EncEmpty) || !Near(def.aircraftInfo.maxWeight, EncMaxWeight)) bad.Add("aircraftInfo");
                    R($"FI-44 systems: RadarJammer {JammerIntensity} / {JammerPowerKW} kW / +{JammerCapacitance}, PowerSupply {PowerMaxCharge} kJ at {GeneratorKW} kW per engine, TargetDetector {OpticsRange} m x{OpticsZoom}, laser + target cam, no radar; radarSize {RadarSize}, rank {Rank}, value {Value}, role {RoleAir}/{RoleSurface}; encyclopedia {EncMaxSpeed} km/h, stall {EncStall}, {EncEmpty} / {EncMaxWeight} kg",
                        bad.Count == 0, bad.Count == 0 ? $"capacitor {G(ps[0], "maxCharge")}, chargePerRPM {G(ps[0], "chargePerRPM"):F4}" : string.Join("; ", bad));
                    var gone = inst.GetComponentsInChildren<Transform>(true).Where(t => PeriodObjects.Any(p => t.name.StartsWith(p))).Select(t => t.name).ToList();
                    R($"no period sight or antenna on the modern twin: no object named {string.Join(" / ", PeriodObjects.Select(p => p + "*"))} (Revi gunsight, FuG masts; the rest of the Me 262 cockpit is the stated R0 placeholder)", gone.Count == 0, gone.Count == 0 ? "none" : string.Join(", ", gone));
                }
                // ---- FI-44 R1 art in the build (2026-12-13; docs/fi44_design.md 13 R1)
                {   // engines + sensors
                    var bad = new List<string>(); var det = new List<string>();
                    foreach (var sd in new[] { "L", "R" })
                    {
                        var ex = T("nozzle_exit_" + sd); var nz = inst.GetComponentsInChildren<JetNozzle>(true).Select(j => (Transform)G(j, "thrustTransform")).FirstOrDefault(t => t != null && t.parent != null && t.parent.name == "nacelle_" + sd);
                        if (ex == null || nz == null || (ex.position - nz.position).magnitude > 1e-3f) bad.Add($"{sd} nozzle not at nozzle_exit");
                        else det.Add($"{sd} thrust at {inst.transform.InverseTransformPoint(nz.position).ToString("F3")}");
                        foreach (var n in new[] { "fan_face_", "nozzle_" }) if (!inst.GetComponentsInChildren<MeshRenderer>(true).Any(r => r.name == n + sd)) bad.Add(n + sd + " mesh");   // the Engines() thrust object is also named nozzle_X
                    }
                    var td = inst.GetComponentInChildren<TargetDetector>(true);
                    if (td == null || (G(td, "scanner") as Transform) != T("sensor_tip")) bad.Add("scanner != sensor_tip");
                    var tcF = ac.targetCam != null ? (Transform)G(ac.targetCam, "camMountForward") : null;
                    if (tcF == null || T("sensor_cam") == null || (tcF.position - T("sensor_cam").position).magnitude > 1e-3f) bad.Add("target cam not at sensor_cam");
                    var ldr = inst.GetComponentInChildren<LaserDesignator>(true);
                    if (ldr == null || T("sensor_laser") == null || (ldr.transform.position - T("sensor_laser").position).magnitude > 1e-3f) bad.Add("laser not at sensor_laser");
                    R("R1 engines + sensors: each JetNozzle thrust transform at the art's nozzle_exit_L / R (petal nozzle exit), fan faces and nozzles rendered; TargetDetector scanner = sensor_tip, TargetCam forward mount = sensor_cam, LaserDesignator at sensor_laser (nose window)",
                        bad.Count == 0, bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
                {   // gun pack art + rack art
                    var bad = new List<string>(); var det = new List<string>();
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var hp = wm?.hardpointSets?.FirstOrDefault(h => h.name == "Gun Pack")?.hardpoints.FirstOrDefault();
                    if (hp == null || hp.transform != T("gunpack_hardpoint") || hp.Plug == null || hp.Plug.name != "port_plugs" || !hp.Plug.transform.IsChildOf(hp.transform)) bad.Add("gun pack hardpoint / Plug");
                    var m30 = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/FI44_pack_30x4.asset"); var m57 = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/FI44_pack_57.asset");
                    Transform C(GameObject g, string n) => g == null ? null : g.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
                    if (C(m30?.prefab, "pack30_barrels")?.GetComponent<MeshRenderer>() == null) bad.Add("30 mm barrels not in the 30 mm prefab");
                    foreach (var n in new[] { "pack57_collar", "port_plugs_57", "barrel57" }) if (C(m57?.prefab, n) == null) bad.Add(n + " not in the 57 mm prefab");
                    var cm = m57?.prefab != null ? m57.prefab.GetComponent<ColorableMount>() : null;
                    if (cm == null || !((Renderer[])G(cm, "skinnableRenderers")).Any(r => r != null && r.name == "port_plugs_57")) bad.Add("57 mm plugs not skinnable");
                    if (T("pack30_barrels") != null || T("pack57_collar") != null || T("irm_rack_L") != null || T("irm_rack_R") != null || T("irm_rail_L_01") != null) bad.Add("pack / rack art left on the airframe");
                    if (hp != null && m57?.prefab != null)
                    {   // 57 mm barrel tip at muzzle57; the 57 mm bullet origin ahead of the barrel tip and outside the hull (fire-clear row)
                        var pk = (GameObject)Object.Instantiate(m57.prefab, hp.transform);
                        var brs = C(pk, "barrel57").GetComponentsInChildren<MeshRenderer>(true);
                        var bb = brs[0].bounds; foreach (var r in brs) bb.Encapsulate(r.bounds);
                        var mz = T("muzzle57"); var tip = inst.transform.InverseTransformPoint(new Vector3(bb.center.x, bb.center.y, bb.max.z)); var mzl = inst.transform.InverseTransformPoint(mz.position);
                        var o = ((Transform[])G(pk.GetComponentInChildren<Gun>(true), "muzzles"))[0];
                        float oz = inst.transform.InverseTransformPoint(o.position).z;
                        // muzzle57 = the stock pod's own muzzle point (ahead of its barrel mesh tip) carried over: pack57_recoil -> muzzle57 must equal the
                        // stock prefab's root -> Gun muzzle, and the barrel tip must sit just behind it (stock gap)
                        var sp = Mount("gun_57mm_pod").prefab; var sg = sp != null ? sp.GetComponentInChildren<Gun>(true) : null;
                        var smz = sg != null ? ((Transform[])G(sg, "muzzles"))[0] : null;
                        var stockRel = smz != null ? sp.transform.InverseTransformPoint(smz.position) : Vector3.positiveInfinity;
                        var ourRel = mzl - inst.transform.InverseTransformPoint(T("pack57_recoil").position);
                        if (!((ourRel - stockRel).magnitude < 0.005f) || tip.z > mzl.z || mzl.z - tip.z > 0.20f || oz < mzl.z) bad.Add($"57 mm muzzle {ourRel.ToString("F3")} vs stock {stockRel.ToString("F3")}, barrel tip {tip.ToString("F3")} muzzle57 {mzl.ToString("F3")}, origin z {oz:F2}");
                        det.Add($"57 mm barrel {brs[0].GetComponent<MeshFilter>()?.sharedMesh?.name} tip {tip.ToString("F3")}, muzzle57 {mzl.ToString("F3")} (stock muzzle offset {stockRel.ToString("F3")}), origin z {oz:F2}");
                        Object.DestroyImmediate(pk);
                    }
                    var rk = AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/FI44_irms1_x12.asset");
                    var rp = rk?.prefab;
                    var mm = rp != null ? rp.GetComponentsInChildren<MountedMissile>(true) : new MountedMissile[0];
                    var stockLauncher = Mount("IRMS1_triple").prefab != null ? Mount("IRMS1_triple").prefab.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "launcher1")?.GetComponent<MeshFilter>()?.sharedMesh : null;
                    var rmeshes = rp != null ? rp.GetComponentsInChildren<MeshFilter>(true).Select(f => f.sharedMesh).ToList() : new List<Mesh>();
                    if (mm.Length != RackRails || mm.Any(x => x.GetComponentInChildren<MeshRenderer>(true) == null)) bad.Add($"{mm.Length} missiles with a mesh");
                    if (stockLauncher == null || rmeshes.Contains(stockLauncher)) bad.Add("stock launcher mesh in the rack (or no template to compare)");
                    if (rp == null || C(rp, "irm_rack_L") == null) bad.Add("no rack mesh");
                    var rail = ((Newtonsoft.Json.Linq.JArray)contract["fi44"]["rack"]["L"]["rails_world"]).Select(B2U).ToList();
                    var hl = T("wing_hardpoint_L"); var hr = T("wing_hardpoint_R");
                    float railErr = 0f;
                    if (hl != null && rp != null && mm.Length == RackRails)
                        for (int i = 0; i < RackRails; i++)
                        {
                            var w = hl.TransformPoint(rp.transform.InverseTransformPoint(mm[i].transform.position));
                            railErr = Mathf.Max(railErr, rail.Min(r => (inst.transform.TransformPoint(r) - w).magnitude));
                        }
                    if (railErr > 0.001f) bad.Add($"missiles off the rail points by {railErr * 1000:F1} mm");
                    float rollL = hl != null ? Vector3.SignedAngle(inst.transform.up, hl.up, inst.transform.forward) : 99f, rollR = hr != null ? Vector3.SignedAngle(inst.transform.up, hr.up, inst.transform.forward) : 99f;
                    float toe = hl != null && hr != null ? Mathf.Max(Vector3.Angle(hl.forward, inst.transform.forward), Vector3.Angle(hr.forward, inst.transform.forward)) : 99f;
                    if (Mathf.Abs(Mathf.Abs(rollL) - rackRollDeg) > 0.05f || Mathf.Abs(rollL + rollR) > 0.05f || toe > 0.01f) bad.Add($"hardpoint roll L {rollL:F2} R {rollR:F2} (want +-{rackRollDeg:F2}), toe {toe:F3}");
                    if (!(rackSymErrMm < 5f)) bad.Add($"rack not symmetric about its hardpoint ({rackSymErrMm:F1} mm): one prefab cannot serve both wings");
                    det.Add($"rack {mm.Length} stock IRM-S1, rail error {railErr * 1000:F2} mm, roll L {rollL:F2} / R {rollR:F2} deg, toe {toe:F3}, symmetry {rackSymErrMm:F1} mm");
                    R("R1 pack + rack art: port_plugs = Hardpoint.Plug on gunpack_hardpoint; 30 mm prefab carries pack30_barrels; 57 mm prefab carries the stock barrel (muzzle57 = the stock muzzle point, < 5 mm; barrel tip just behind it; bullet origin ahead), pack57_collar and skinnable plug copy; rack = irm_rack_L + 12 stock IRM-S1 missiles on the art's rail points (< 1 mm), no stock launcher mesh, wing hardpoints rolled to the underside slope, no toe-in, rack symmetric (< 5 mm); no pack / rack art left on the airframe",
                        bad.Count == 0, bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
                {   // skin + description
                    var bad = new List<string>();
                    var paintM = AssetDatabase.LoadAssetAtPath<Material>($"{Folder}/Materials/FI44_paint.mat") ?? inst.GetComponentsInChildren<MeshRenderer>(true).Select(r => r.sharedMaterials.FirstOrDefault()).FirstOrDefault(x => x != null && x.name == "FI44_paint");
                    foreach (var n in new[] { "stab_L_visible", "stab_R_visible", "stab_boss_L", "stab_boss_R", "sensor_window" })
                    {
                        var r = T(n)?.GetComponent<MeshRenderer>();
                        if (r == null) bad.Add(n + " missing");
                        else if (n != "sensor_window" && (r.sharedMaterials.Length == 0 || r.sharedMaterials[0] == null || r.sharedMaterials[0].name != "FI44_paint")) bad.Add(n + " not painted");
                    }
                    foreach (var f in new[] { "fi44_skin_n", "fi44_skin_ao", "fi44_skin_lines", "fi44_livery_pala_desert", "fi44_livery_bdf_mattegrey" })
                        if (!File.Exists(Path.Combine(RepoTexturesFI44, f + ".png"))) bad.Add(f + ".png missing");
                    foreach (var w in new[] { "carrier", "wires", "ejection", "glass cockpit", "zero-zero" }) if (Description.ToLowerInvariant().Contains(w)) bad.Add("description promises '" + w + "'");
                    R("R1 skin + text: the all-moving stabs and the root fairings carry the airframe paint (livery atlas UVs, re-baked FI-44 skin maps and placeholder liveries from assets/textures_fi44); the description promises no carrier wires, ejection seat or glass cockpit",
                        bad.Count == 0, bad.Count == 0 ? $"paint {paintM?.name}" : string.Join("; ", bad));
                }
