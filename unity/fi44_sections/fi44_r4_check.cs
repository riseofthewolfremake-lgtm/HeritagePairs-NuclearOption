                {   // FI-44 R4 (unity/gen_fi44_r4.py): carrier round (design 2.4, 8, 13 R4); constants from the offline reports (see fi44_r4_methods.cs)
                    var wmR4 = inst.GetComponentInChildren<WeaponManager>(true);
                    var setsR4 = wmR4?.hardpointSets ?? new HardpointSet[0];
                    var hookSetR4 = setsR4.FirstOrDefault(s => s.name == "Tail Hook");
                    var hkR4 = hookSetR4?.weaponOptions?.LastOrDefault();
                    var thR4 = hkR4 != null && hkR4.prefab != null ? hkR4.prefab.GetComponent<TailHook>() : null;
                    var stockR4 = Mount("TailHook_Multirole1");
                    var conR4 = contract["tailhook"];
                    float lenR4 = (float)conR4["length"], stR4 = (float)conR4["stowed_up_deg"], dpR4 = (float)conR4["deployed_deg"];
                    var hp0R4 = hookSetR4?.hardpoints?.FirstOrDefault();
                    R($"R4 hook mount: own {HookKeyR4} (tailHook; mass / drag / gear safety of the stock TailHook_Multirole1), the LAST HUD set 'Tail Hook' = [Empty, {HookKeyR4}] on hp_tailhook (fus_rear); the stock TailHook with our arm (one renderer), stowed {stR4} > 0 > deployed {dpR4} = the contract",
                        hookSetR4 != null && setsR4.Last() == hookSetR4 && hookSetR4.weaponOptions.Count == 2 && hookSetR4.weaponOptions[0] == null && hkR4 != null && hkR4.tailHook && hkR4.jsonKey == HookKeyR4
                        && stockR4 != null && Near(hkR4.mass, stockR4.mass) && Near(hkR4.drag, stockR4.drag) && hkR4.GearSafety == stockR4.GearSafety
                        && hookSetR4.hardpoints.Count == 1 && hp0R4.part != null && hp0R4.part.name == "fus_rear" && hp0R4.transform != null && hp0R4.transform.name == "hp_tailhook"
                        && thR4 != null && thR4.GetComponentsInChildren<MeshRenderer>(true).Length == 1 && thR4.hookEnd != null && stR4 > 0f && dpR4 < 0f
                        && Near((float)G(thR4, "stowedAngle"), stR4, 0.01f) && Near((float)G(thR4, "deployedAngle"), dpR4, 0.01f),
                        thR4 != null ? $"mount mass {hkR4.mass} (stock {stockR4?.mass}), stowed {G(thR4, "stowedAngle")} deployed {G(thR4, "deployedAngle")}, renderers {thR4.GetComponentsInChildren<MeshRenderer>(true).Length}, sets [{string.Join(", ", setsR4.Select(s => s.name))}]" : "no hook prefab");
                    // the mount as the game spawns it (Hardpoint.SpawnMount: under the hardpoint), measured in the aircraft frame
                    var goR4 = hkR4 != null && hkR4.prefab != null && hp0R4?.transform != null ? (GameObject)Object.Instantiate(hkR4.prefab, hp0R4.transform) : null;
                    var t4 = goR4 != null ? goR4.GetComponent<TailHook>() : null;
                    Transform orgR4 = t4 != null ? (Transform)G(t4, "hinge") : null, armR4 = t4 != null ? (Transform)G(t4, "hook") : null;
                    var rootR4 = inst.transform;
                    Vector3 Loc(Transform x) => rootR4.InverseTransformPoint(x.position);
                    bool geoR4 = false; string geoTxt = "missing";
                    if (t4 != null && orgR4 != null && armR4 != null)
                    {
                        armR4.localEulerAngles = new Vector3(stR4, 0f, 0f); var eS = Loc(t4.hookEnd);
                        armR4.localEulerAngles = new Vector3(dpR4, 0f, 0f); var eD = Loc(t4.hookEnd);
                        float dPiv = Vector3.Distance(Loc(armR4), R4V(conR4["pivot"])), dOrg = Vector3.Distance(Loc(orgR4), R4V(conR4["cast"]));
                        float dS = Vector3.Distance(eS, R4V(conR4["end_stowed"])), dD = Vector3.Distance(eD, R4V(conR4["end_deployed"]));
                        geoR4 = dPiv < 0.002f && dOrg < 0.002f && dS < 0.003f && dD < 0.003f && Mathf.Abs(Vector3.Distance(armR4.position, t4.hookEnd.position) - lenR4) < 0.002f;
                        geoTxt = $"pivot {dPiv * 1000:F1} mm, Linecast origin {dOrg * 1000:F1} mm, end stowed {dS * 1000:F1} mm, end deployed {dD * 1000:F1} mm from the contract; arm {Vector3.Distance(armR4.position, t4.hookEnd.position):F3} m";
                    }
                    R("R4 hook geometry: pivot, Linecast origin (the model's tailhook_cast) and the hook end stowed / deployed of the spawned mount = the contract (mm); tools/flightmodel/fi44_hook.py judges the contract", geoR4, geoTxt);
                    // TailHook.FixedUpdate: Physics.Linecast(hinge -> hookEnd) on ALL layers; a hit pushes the hook up, so no collider of our own may be on that line
                    Physics.SyncTransforms();
                    var ownR4 = new List<string>(); int ncR4 = 0;
                    if (t4 != null && orgR4 != null)
                        for (int k = 0; k <= 50; k++)
                        {
                            armR4.localEulerAngles = new Vector3(Mathf.Lerp(stR4, dpR4, k / 50f), 0f, 0f);
                            Physics.SyncTransforms();
                            Vector3 e = t4.hookEnd.position; ncR4 = 0;
                            foreach (var c in inst.GetComponentsInChildren<Collider>(true))
                            {
                                if (!c.enabled || c.isTrigger || !c.gameObject.activeInHierarchy) continue; ncR4++;
                                if (c.Raycast(new Ray(orgR4.position, (e - orgR4.position).normalized), out var hi, Vector3.Distance(orgR4.position, e))) ownR4.Add($"{k}:{c.name}");
                            }
                        }
                    var rearC = P("fus_rear")?.GetComponent<MeshCollider>();
                    bool inHull = rearC != null && orgR4 != null && rearC.sharedMesh.bounds.Contains(rearC.transform.InverseTransformPoint(orgR4.position));
                    R("R4 hook Linecast: origin -> hook end meets no collider of the aircraft at any of 51 positions stowed .. deployed (else the stock hook is pushed up every step and never comes down); the origin sits inside the fus_rear collider",
                        t4 != null && ncR4 > 10 && ownR4.Count == 0 && inHull, $"{ncR4} colliders, own hits [{string.Join(" ", ownR4.Take(8))}], origin in fus_rear bounds {inHull}");
                    // reach (cross-check of the model step's mesh check H_reach on the BUILT prefab): wheels touching, pitch 0 .. tail strike
                    var lgR4 = inst.GetComponentsInChildren<LandingGear>(true);
                    var botR4 = lgR4.Select(l => (main: (bool)G(l, "braked"), p: rootR4.InverseTransformPoint(((Transform[])G(l, "wheels"))[0].position) - Vector3.up * (float)G(l, "wheelRadius"))).ToList();
                    float worstR4 = float.NegativeInfinity, worstAt = 0f, behindR4 = float.NaN, hlR4 = float.NaN, shR4 = float.NaN;
                    if (t4 != null && botR4.Count == 3)
                    {
                        armR4.localEulerAngles = new Vector3(dpR4, 0f, 0f);
                        var eD = Loc(t4.hookEnd);
                        // review fix 2026-12-18: TailHook.FixedUpdate takes a Linecast(hinge -> hookEnd) hit only when hit.distance < hookLength
                        // (= |hook -> hookEnd|, TailHook.Awake); our hinge is 0.04 m over the pivot, so the end of the line never catches: judge the counted end
                        var oR4 = Loc(orgR4); hlR4 = Vector3.Distance(armR4.position, t4.hookEnd.position);
                        shR4 = Mathf.Min(1f, hlR4 / Vector3.Distance(oR4, eD));
                        var eC = oR4 + (eD - oR4) * shR4;
                        float Hgt(Vector3 p, float deg) { float r = deg * Mathf.Deg2Rad; return p.y * Mathf.Cos(r) + p.z * Mathf.Sin(r); }   // nose-up pitch raises the points ahead
                        for (float a = 0f; a <= TailStrikeDegR4 + 1e-3f; a += 0.25f)
                        {
                            float deck = botR4.Min(b => Hgt(b.p, a)), h = Hgt(eC, a) - deck;
                            if (h > worstR4) { worstR4 = h; worstAt = a; }
                        }
                        behindR4 = botR4.Where(b => b.main).Min(b => b.p.z) - eC.z;
                    }
                    R($"R4 hook reach on the built prefab: the counted hook end (the hinge -> hookEnd line cut at hookLength: TailHook only takes hits closer than hookLength) under the wire limit (+{WireLimitR4:F3} m over the deck = the lowest wheel) at every pitch 0 .. {TailStrikeDegR4} deg (tail strike, MEASURED), at least 2 m behind the mains",
                        worstR4 <= WireLimitR4 && behindR4 >= 2f, $"worst {worstR4:+0.000;-0.000} m at {worstAt:F2} deg (mesh check {MeshWorstEndR4:+0.000;-0.000}), counted {100f * shR4:F1} % of the line (hookLength {hlR4:F3} m), {behindR4:F2} m behind the mains");
                    if (goR4 != null) Object.DestroyImmediate(goR4);
                    // every preset and the player default carry the hook (design 2.4)
                    int hiR4 = Array.IndexOf(setsR4, hookSetR4);
                    var loR4 = new List<(string name, object mount)>();
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): mounts read through Port035.W
                    if (hiR4 >= 0 && prm != null)
                    {
                        foreach (var s in prm.StandardLoadouts) { var w = Port035.W(s.loadout); loR4.Add((s.Name, w.Count > hiR4 ? w[hiR4] : null)); }
                        var dw = Port035.W(Port035.PlayerDefault(prm)); loR4.Add(("player default", dw.Count > hiR4 ? dw[hiR4] : null));
                    }
#else
                    if (hiR4 >= 0 && prm != null)
                    {   // read by reflection so this branch compiles against both games (the C-run error count of tools/check_035_compile.sh stays)
                        foreach (var s in prm.StandardLoadouts) { var w = (System.Collections.IList)G(s.loadout, "weapons"); loR4.Add((s.Name, w != null && w.Count > hiR4 ? w[hiR4] : null)); }
                        var loadsR4 = (System.Collections.IList)G(prm, "loadouts");
                        var dw = loadsR4 != null && loadsR4.Count > 1 ? (System.Collections.IList)G(loadsR4[1], "weapons") : null; loR4.Add(("player default", dw != null && dw.Count > hiR4 ? dw[hiR4] : null));
                    }
#endif
                    R($"R4 presets: every preset ({string.Join(", ", PresetNames)}) and the player default carry {HookKeyR4} in the Tail Hook set (design 2.4)",
                        hkR4 != null && loR4.Count == PresetNames.Length + 1 && loR4.All(x => ReferenceEquals(x.mount, hkR4)),
                        string.Join(", ", loR4.Select(x => $"{x.name}: {((x.mount as WeaponMount)?.jsonKey ?? "-")}")));
                    // struts (design 8) and the offline drop / arrest numbers
                    var noseR4 = lgR4.Where(l => !(bool)G(l, "braked")).ToList(); var mainsR4 = lgR4.Where(l => (bool)G(l, "braked")).ToList();
                    R($"R4 struts: nose {GearNoseK / 1000f:F0} kN/m / {GearNoseC / 1000f:F0} kN s/m (design 8; was 250 / 15), mains {GearMainK / 1000f:F0} / {GearMainC / 1000f:F0} kept (R1e, game-tested in R1c; stiffer than the design's 560); "
                        + $"INFERRED offline: 4 m/s drop main stroke {DropMainStrokeR4:F3} m (< {GearMainMaxComp}), nose {DropNoseStrokeR4:F3} m (< {GearNoseMaxComp}); arrest nose stroke {ArrestNoseStrokeR4:F3} m (old strut {ArrestNoseStrokeOldR4:F3})",
                        noseR4.Count == 1 && mainsR4.Count == 2 && Near(GearNoseK, 310000f, 1f) && Near(GearNoseC, 19000f, 1f)
                        && noseR4.All(l => Near((float)G(l, "springRate"), GearNoseK, 1f) && Near((float)G(l, "dampingRate"), GearNoseC, 1f))
                        && mainsR4.All(l => Near((float)G(l, "springRate"), 600000f, 1f) && Near((float)G(l, "dampingRate"), 35000f, 1f))
                        && DropMainStrokeR4 < GearMainMaxComp && DropNoseStrokeR4 < GearNoseMaxComp && ArrestNoseStrokeR4 < GearNoseMaxComp,
                        string.Join(", ", lgR4.Select(l => $"{l.name} k {G(l, "springRate")} c {G(l, "dampingRate")} maxComp {G(l, "maxCompression")}")));
                    // fus_rear joint (design 2.4): break >= 1.5 x the arrest peak (FixedJoint break = PartJoint value x 10, AeroPart.CreateJoints)
                    var jR4 = (P("fus_rear")?.Joints ?? new PartJoint[0]).FirstOrDefault(j => j.connectedPart != null && j.connectedPart.gameObject == inst);
                    R($"R4 fus_rear joint: PartJoint to the root {(jR4 != null ? jR4.breakForce : 0f):F0} (force and torque) >= {FusRearJointNeedR4:F0} = 1.5 x the INFERRED arrest peak {PeakJointForceR4 / 1000f:F0} kN / {PeakJointTorqueR4 / 1000f:F0} kN m / 10",
                        jR4 != null && jR4.breakForce >= FusRearJointNeedR4 && jR4.breakTorque >= FusRearJointNeedR4,
                        jR4 != null ? $"margins {10f * jR4.breakForce / PeakJointForceR4:F1} (force) / {10f * jR4.breakTorque / PeakJointTorqueR4:F1} (torque); peak hook force {PeakHookForceR4 / 1000f:F0} kN" : "no fus_rear -> root joint");
                    // hangars (design 8)
                    var opR4 = AssetDatabase.LoadAssetAtPath<Blueprinter.OpAddAircraftToHangars>(Folder + "/OpAddAircraftToHangars.asset");
                    var gotR4 = opR4 == null ? new List<string>() : opR4.hangars.SelectMany(h => h.hangarNames.Select(n => h.hangarUnitJsonKey + ":" + n)).ToList();
                    var wantH = HangarsR4.SelectMany(h => h.names.Select(n => h.unit + ":" + n)).ToList();
                    R($"R4 hangars (design 8): {string.Join(", ", wantH)} ({wantH.Count} names); no AssaultCarrier1 / SmallCarrier1",
                        opR4 != null && opR4.aircraftJsonKey == JsonKey && gotR4.SequenceEqual(wantH) && !gotR4.Any(x => x.StartsWith("AssaultCarrier1") || x.StartsWith("SmallCarrier1")), $"[{string.Join(", ", gotR4)}]");
                    // box fit: the Hyperion lifts already spawn stock aircraft at least as wide and as long (MEASURED on the stock prefab at build time)
                    var stR4list = R4CarrierStock(new[] { "hangar_R1", "hangar_R2", "hangar_R3" });
                    var fitBad = new List<string>();
                    foreach (var hn in new[] { "hangar_R1", "hangar_R2", "hangar_R3" })
                    {
                        var on = stR4list.Where(x => x.hangar == hn).ToList();
                        if (on.Count == 0) { fitBad.Add(hn + ": no stock aircraft read"); continue; }
                        if (on.Max(x => x.width) < def.width || on.Max(x => x.length) < def.length) fitBad.Add($"{hn}: largest stock {on.Max(x => x.width):F1} x {on.Max(x => x.length):F1} m");
                    }
                    R($"R4 Hyperion box fit: FI-44 {def.width:F2} m span x {def.length:F2} m <= the largest stock aircraft each of hangar_R1..R3 already spawns (no wing fold needed)",
                        fitBad.Count == 0 && def.width > 10f && def.length > 9f,
                        fitBad.Count == 0 ? string.Join("; ", stR4list.GroupBy(x => x.hangar).Select(g => $"{g.Key}: {string.Join(", ", g.Select(x => $"{x.name} {x.width:F1} x {x.length:F1}"))}")) : string.Join("; ", fitBad));
                    // carrier lift spawn (LiftSpawn1911 rule, heights included)
                    var mw = mainsR4.Select(l => ((Transform[])G(l, "wheels"))[0]).FirstOrDefault();
                    var mainPt = mw != null ? mw.position - rootR4.up * (float)G(mainsR4[0], "wheelRadius") : rootR4.position;
                    var lsR4 = R4LiftClear(inst, def.spawnOffset, def.restRotation, mainPt);
                    R($"R4 carrier-lift spawn (LiftSpawn1911.MinMargin {LiftSpawn1911.MinMargin} m): every solid collider within the margin of / behind the Hyperion hangar_R1 lift backstop stands >= the margin over its top in the spawn pose",
                        lsR4.ok, lsR4.text);
                }
