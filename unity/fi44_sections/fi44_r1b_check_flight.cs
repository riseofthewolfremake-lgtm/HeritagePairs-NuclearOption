                {   // FI-44 R1b (unity/gen_fi44_r1b_flight.py 1): the stab's low-speed area on the flap schedule, throw
                    var sh = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("stab_")).ToList();
                    var fh = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("flap_")).ToList();
                    var scs = inst.GetComponentsInChildren<ControlSurface>(true).Where(c => c.name.StartsWith("stab_")).ToList();
                    bool okS = R1bStabLowSpeedArea && sh.Count == 2 && fh.Count == 4 && scs.Count == 2 && scs.All(c => Near((float)G(c, "pitchRange"), -StabThrowDeg, 1e-4f))
                        && sh.All(h => G(h, "aeroPart") is AeroPart a && a.gameObject == h.gameObject && Near((float)G(a, "wingArea"), 2.0f, 1e-4f)
                            && Near((float)G(h, "deployedArea"), StabDeployedAreaR1b, 1e-4f) && Near((float)G(h, "speedDeployed"), FlapSpeedDeployed) && Near((float)G(h, "speedRetracted"), FlapSpeedRetracted)
                            && (float)G(h, "alphaFactor") == 0f && ((System.Collections.ICollection)G(h, "movingParts")).Count == 0);
                    R($"R1b stab pitch authority: ControlSurface +-{StabThrowDeg} deg on both stabs; a HighLiftDevice on each stab AeroPart adds {StabDeployedAreaR1b} m^2 (2.0 -> {2f + StabDeployedAreaR1b}) on the flap schedule ({FlapSpeedDeployed} / {FlapSpeedRetracted} m/s), no moving parts; 4 flap devices unchanged",
                        okS, string.Join(", ", sh.Select(h => $"{h.name} +{G(h, "deployedArea")} at {G(h, "speedDeployed")}/{G(h, "speedRetracted")}")) + $"; stabs {string.Join("/", scs.Select(c => G(c, "pitchRange")))}; flaps {fh.Count}");
                }
                {   // FI-44 R1b (gen_fi44_r1b_flight.py 2): nose-wheel load on the take-off roll at full thrust, before aero matters (quasi-static, moments
                    // about the CoM: weight split, thrust at each JetNozzle thrustTransform along its axis, the braked mains' rollingResistance at the ground).
                    // R1 game test: 6.5 kN static -> 0.1 kN at 10 m/s, tail sit at 17.5 deg; R0 rolled level with ~1 kN.
                    var cenB = PhysXPartCentroids(prefab).ToDictionary(c => c.part, c => c.com);
                    var fuelB = new List<(string part, float kg)>();
                    foreach (var tB in inst.GetComponentsInChildren<FuelTank>(true)) { var pB = (AeroPart)G(tB, "part"); fuelB.Add((pB.gameObject == inst ? "FI44" : pB.name, (float)G(tB, "fuelCapacity"))); }
                    var nwB = T("gear_nose_wheel"); var mwB = T("gear_main_L_wheel");
                    var mainsB = inst.GetComponentsInChildren<LandingGear>(true).Where(l => (bool)G(l, "braked")).ToList();
                    var jnB = inst.GetComponentsInChildren<JetNozzle>(true).Select(j => (Transform)G(j, "thrustTransform")).Where(tB => tB != null).ToList();
                    bool okB = nwB != null && mwB != null && mainsB.Count == 2 && jnB.Count == 2 && cenB.Count == aps.Length;
                    var rowsB = new List<string>(); float spawnShareB = float.NaN, minPackN = float.MaxValue;
                    if (okB)
                    {
                        float zNB = inst.transform.InverseTransformPoint(nwB.position).z, zMB = inst.transform.InverseTransformPoint(mwB.position).z, wbB = zNB - zMB;
                        float muB = mainsB.Average(l => (float)G(l, "rollingResistance"));
                        foreach (var ffB in new[] { 1.0f, DefaultFuel, 0.1f })
                            foreach (var packB in new[] { true, false })
                            {
                                double mB = 0; Vector3 sumB = Vector3.zero;
                                foreach (var apB in aps) { var nB = apB.gameObject == inst ? "FI44" : apB.name; mB += apB.mass; sumB += apB.mass * cenB[nB]; }
                                foreach (var (fpB, kgB) in fuelB) { mB += kgB * ffB; sumB += kgB * ffB * cenB[fpB]; }
                                if (packB) { mB += Pack30LoadedKg; sumB += Pack30LoadedKg * cenB["fus_nose"]; }
                                var comB = sumB / (float)mB; float WgB = (float)mB * 9.81f;
                                float MtB = 0f, FyB = 0f;
                                foreach (var ttB in jnB)
                                {
                                    var rB = inst.transform.InverseTransformPoint(ttB.position) - comB; var fB = inst.transform.InverseTransformDirection(ttB.forward) * MaxThrust;
                                    MtB += -rB.y * fB.z + rB.z * fB.y; FyB += fB.y;   // nose-up moment about the CoM (Unity: nose-up = -x rotation)
                                }
                                float xmB = comB.z - zMB, HgB = comB.y - GroundRootY, WnB = WgB - FyB;
                                float nNB = (WnB * xmB - MtB + muB * WnB * HgB) / (wbB + muB * HgB);
                                float shB = xmB / wbB;
                                if (ffB == DefaultFuel && packB) spawnShareB = shB;
                                if (packB) minPackN = Mathf.Min(minPackN, nNB);
                                rowsB.Add($"fuel {ffB:P0}{(packB ? " + pack" : ", empty pack")}: {mB:F0} kg, CoM y {comB.y:+0.000;-0.000} z {comB.z:+0.000;-0.000}, static nose {shB:P1}, full-thrust nose {nNB / 1000f:F1} kN");
                            }
                        okB &= spawnShareB >= 0.11f && spawnShareB <= 0.14f && minPackN >= TakeoffNoseMinN;
                    }
                    L("R1b take-off nose load: " + string.Join("; ", rowsB));
                    R($"R1b take-off: static nose share at spawn (80 % fuel + pack) 11-14 %; full thrust (2 x {MaxThrust} N, pitched up {ThrustTiltDeg} deg) leaves >= {TakeoffNoseMinN / 1000f:F1} kN on the nose wheel in every loaded-pack case (R1: ~0, tail sit; R0 ~1 kN)",
                        okB, $"spawn share {spawnShareB:P1}, min loaded-pack nose {minPackN / 1000f:F2} kN; " + string.Join("; ", rowsB));
                }
