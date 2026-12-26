                {   // FI-44 R1d (unity/gen_fi44_r1d.py 1): full thrust on the brakes at a standstill (stock wheel law: each wheel's force <= frictionCoef x its
                    // load; the unbraked nose holds 0.05 x 0.8 x its own). The brake force reacts the thrust at the ground under the CoM, so the nose takes
                    // (Wn x_m + Fz H - Mt) / wheelbase and the braked mains the rest (tools/flightmodel/fi44_r1d_fm.py, the same formula).
                    var cenD = PhysXPartCentroids(prefab).ToDictionary(c => c.part, c => c.com);
                    var fuelD = new List<(string part, float kg)>();
                    foreach (var tD in inst.GetComponentsInChildren<FuelTank>(true)) { var pD = (AeroPart)G(tD, "part"); fuelD.Add((pD.gameObject == inst ? "FI44" : pD.name, (float)G(tD, "fuelCapacity"))); }
                    var nwD = T("gear_nose_wheel"); var mwD = T("gear_main_L_wheel");
                    var mainsD = inst.GetComponentsInChildren<LandingGear>(true).Where(l => (bool)G(l, "braked")).ToList();
                    var noseD = inst.GetComponentsInChildren<LandingGear>(true).Where(l => !(bool)G(l, "braked")).ToList();
                    var jnD = inst.GetComponentsInChildren<JetNozzle>(true).Select(j => (Transform)G(j, "thrustTransform")).Where(tD => tD != null).ToList();
                    bool okD = nwD != null && mwD != null && mainsD.Count == 2 && noseD.Count == 1 && jnD.Count == 2 && cenD.Count == aps.Length;
                    var rowsD = new List<string>(); float minSpawnD = float.MaxValue;
                    if (okD)
                    {
                        float zND = inst.transform.InverseTransformPoint(nwD.position).z, zMD = inst.transform.InverseTransformPoint(mwD.position).z, wbD = zND - zMD;
                        float muM = mainsD.Average(l => (float)G(l, "frictionCoef")), muN = (float)G(noseD[0], "frictionCoef");
                        foreach (var ffD in new[] { 1.0f, DefaultFuel, 0.1f })
                            foreach (var packD in new[] { true, false })
                            {
                                double mD = 0; Vector3 sumD = Vector3.zero;
                                foreach (var apD in aps) { var nD = apD.gameObject == inst ? "FI44" : apD.name; mD += apD.mass; sumD += apD.mass * cenD[nD]; }
                                foreach (var (fpD, kgD) in fuelD) { mD += kgD * ffD; sumD += kgD * ffD * cenD[fpD]; }
                                if (packD) { mD += Pack30LoadedKg; sumD += Pack30LoadedKg * cenD["fus_nose"]; }
                                var comD = sumD / (float)mD; float WgD = (float)mD * 9.81f;
                                float MtD = 0f, FyD = 0f, FzD = 0f;
                                foreach (var ttD in jnD)
                                {
                                    var rD = inst.transform.InverseTransformPoint(ttD.position) - comD; var fD = inst.transform.InverseTransformDirection(ttD.forward) * MaxThrust;
                                    MtD += -rD.y * fD.z + rD.z * fD.y; FyD += fD.y; FzD += fD.z;
                                }
                                float xmD = comD.z - zMD, HgD = comD.y - GroundRootY, WnD = WgD - FyD;
                                float nND = (WnD * xmD + FzD * HgD - MtD) / wbD, nMD = WnD - nND;
                                float ratioD = (muM * nMD + 0.05f * muN * nND) / FzD;
                                if (ffD >= DefaultFuel - 1e-4f) minSpawnD = Mathf.Min(minSpawnD, ratioD);
                                rowsD.Add($"fuel {ffD:P0}{(packD ? " + pack" : ", empty pack")}: {mD:F0} kg, nose {nND / 1000f:F1} kN, mains {nMD / 1000f:F1} kN, holds {ratioD:F2} x full thrust");
                            }
                        okD &= Near(muM, MainGearFriction) && minSpawnD >= BrakeHoldMinRatioR1d;
                    }
                    L("R1d brake hold: " + string.Join("; ", rowsD));
                    R($"R1d brakes: frictionCoef {MainGearFriction} on the two braked mains holds full thrust (2 x {MaxThrust} N, pitched up {ThrustTiltDeg} deg) at a standstill with >= {BrakeHoldMinRatioR1d:F2} x in every 80 % and 100 % fuel case, " +
                      "with and without the gun pack (load split with the brake force at the ground; 10 % fuel cases reported only: the unbraked nose then carries most of the weight)",
                        okD, $"min {minSpawnD:F2}; " + string.Join("; ", rowsD));
                }
                {   // FI-44 R1d (gen_fi44_r1d.py 2): each beacon entry switches a stock PointLight_Red + MeshLightBlinking child (the carrier masthead pair)
                    var nlD = inst.GetComponentInChildren<NavLights>(true);
                    var entsD = nlD != null ? ((IEnumerable)G(nlD, "navLights")).Cast<object>().ToList() : new List<object>();
                    var badD = new List<string>(); var infoD = new List<string>();
                    foreach (var (bn, dl) in new[] { ("beacon_top", 0f), ("beacon_bottom", 0.5f) })
                    {
                        var e = entsD.FirstOrDefault(x => ((Renderer)G(x, "renderer"))?.name == bn);
                        if (e == null) { badD.Add(bn + ": no entry"); continue; }
                        var objs = (GameObject[])G(e, "objects") ?? new GameObject[0];
                        var lit = G(e, "litMaterial") as Material;
                        if (lit == null || !AssetDatabase.GetAssetPath(lit).Contains("navlight_L")) badD.Add($"{bn}: lens lit {(lit != null ? lit.name : "none")}");
                        if (objs.Length != 1 || objs[0] == null) { badD.Add($"{bn}: {objs.Length} objects"); continue; }
                        var g = objs[0];
                        var mf = g.GetComponent<MeshFilter>(); var mr = g.GetComponent<MeshRenderer>(); var mls = g.GetComponent<global::MeshLightSettings>();
                        if (g.activeSelf) badD.Add(bn + ": glow active at rest");
                        if (g.transform.parent == null || g.transform.parent.name != bn) badD.Add(bn + ": glow not under its lens");
                        if (mf == null || mf.sharedMesh == null || !AssetDatabase.GetAssetPath(mf.sharedMesh).Contains("PointLight_Red")) badD.Add(bn + ": mesh not the stock PointLight_Red");
                        if (mr == null || mr.sharedMaterial == null || !AssetDatabase.GetAssetPath(mr.sharedMaterial).Contains("MeshLightBlinking")) badD.Add(bn + ": material not the stock MeshLightBlinking");
                        if (mls == null || !Near(mls.blink_freq, BeaconBlinkFreqR1c) || !Near(mls.on_off_freq, BeaconOnOffFreqR1c) || !Near(mls.delay, dl) || mls.randomized_delay) badD.Add(bn + ": MeshLightSettings values");
                        if (g.GetComponentsInChildren<Collider>(true).Length > 0) badD.Add(bn + ": collider");
                        float across = g.transform.lossyScale.x * 8.8f;
                        if (Mathf.Abs(across - BeaconGlowScaleR1d * 8.8f) > 0.01f) badD.Add($"{bn}: glow {across:F2} m across");
                        infoD.Add($"{bn}: {g.name} {across:F2} m, delay {(mls != null ? mls.delay : -1f)}");
                    }
                    R($"R1d beacons: each beacon entry (Auto: nav key or gear down) lights its lens with the stock navlight_L red and switches a child glow = stock PointLight_Red mesh + stock MeshLightBlinking material + " +
                      $"MeshLightSettings (blink {BeaconBlinkFreqR1c} / on-off {BeaconOnOffFreqR1c}, bottom half a cycle later), {BeaconGlowScaleR1d * 8.8f:F2} m across, off at rest, no collider",
                        R1dBeaconGlow && badD.Count == 0 && entsD.Count > 0, badD.Count == 0 ? string.Join("; ", infoD) : string.Join("; ", badD.Take(6)));
                }
