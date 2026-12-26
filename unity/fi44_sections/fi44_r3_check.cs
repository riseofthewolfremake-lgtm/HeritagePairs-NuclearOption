                {   // ---- FI-44 R3 rows (unity/gen_fi44_r3.py): seat, ejection path, jettison, glass cockpit, no period parts
                    var plR = inst.GetComponentsInChildren<Pilot>(true); var pR = plR.Length == 1 ? plR[0] : null;
                    var seatT = pR != null ? pR.transform.Find("EjectionSeat") : null; var seatF = seatT != null ? seatT.GetComponent<MeshFilter>() : null;
                    var seatM = seatT != null ? seatT.GetComponent<MeshRenderer>() : null; var seatC = seatT != null ? seatT.GetComponent<MeshCollider>() : null;
                    var ckJ = contract["fi44"]["cockpit"];
                    float seatOff = seatT != null ? (inst.transform.InverseTransformPoint(seatT.position) - B2U(ckJ["seat"]["origin"])).magnitude : 9f;
                    float eyeOff = ac.cockpitViewPoint != null ? (inst.transform.InverseTransformPoint(ac.cockpitViewPoint.position) - B2U(ckJ["eye"])).magnitude : 9f;
                    R("R3 seat: one pilot with Pilot.ejectionSeat true; our fitted seat mesh on the figure's stock EjectionSeat child (stock Seats material, stock switched-off collider), at the model's seat origin and the Me 262 eye (each within 1 mm)",
                        pR != null && (bool)G(pR, "ejectionSeat") && seatF != null && seatF.sharedMesh != null && seatF.sharedMesh.name == "ejection_seat" && !AssetDatabase.GetAssetPath(seatF.sharedMesh).Contains("PLACEHOLDER")
                        && seatM != null && seatM.enabled && AssetDatabase.GetAssetPath(seatM.sharedMaterial).Contains("Seats_PLACEHOLDER") && (seatC == null || !seatC.enabled && seatC.sharedMesh != null && seatC.sharedMesh.name == "ejection_seat_col")
                        && seatOff < 0.001f && eyeOff < 0.001f, $"seat {seatOff * 1000f:F2} mm, eye {eyeOff * 1000f:F2} mm off");

                    var cansR = (Canopy[])G(ac, "canopies") ?? new Canopy[0];
                    var hoodC = cansR.FirstOrDefault(c => c.name == "canopy_eject"); var rearC = cansR.FirstOrDefault(c => c.name == "canopy_rear_eject");
                    if (seatF != null && hoodC != null && rearC != null)
                    {
                        bool Draw(MeshFilter m) { var r = m.GetComponent<MeshRenderer>(); return r != null && r.enabled && m.sharedMesh != null && !m.name.EndsWith("_int") && m.gameObject.activeInHierarchy; }
                        var drawnR = inst.GetComponentsInChildren<MeshFilter>(true).Where(Draw).Where(m => m.GetComponentInParent<Pilot>(true) == null).ToList();
                        var seatS = new SoupR3(); seatS.Add(inst, seatF);
                        var stockS = new SoupR3(); stockS.Add(inst, seatF, Asset<Mesh>("Mesh/ejectionSeat_PLACEHOLDER.asset"));
                        var glassS = new SoupR3(); foreach (var m in drawnR.Where(m => m.name.StartsWith("canopy_"))) glassS.Add(inst, m);
                        float Gap(SoupR3 s, out string d)
                        {
                            var b = s.Box(); b.Expand(0.3f); var g = glassS.Near(b); var x = s.Gap(g); var y = g.Gap(s);
                            d = x.d < y.d ? $"{x.d * 1000f:F1} mm to {x.b} at {x.at.ToString("F3")}" : $"{y.d * 1000f:F1} mm to {y.a} at {y.at.ToString("F3")}";
                            return Mathf.Min(x.d, y.d);
                        }
                        float gap = Gap(seatS, out var gapD), gapStock = Gap(stockS, out var gapSD);
                        R($"R3 seat clearance: nearest distance seat to closed canopy (glass, frames, cord strips, windscreen) >= {SeatClearMinR3 * 1000f:F0} mm on the built prefab; the stock seat in the same place fails the same test",
                            gap >= SeatClearMinR3 && gapStock < SeatClearMinR3, $"{gapD}; stock seat {gapSD}");

                        {   // landed exit (2026-12-17). Stock chain (decompile 0.34.6): RpcJettisonCanopy -> IsLanded -> OpenCanopies (only the hood has a hinge, the rear
                            // glazing stays shut); PilotDismounted.Setup: speed < 10 -> EjectionSeat.BailOut parents the SPAWNED seat (stock mesh; pilotDismounted sits on the
                            // Pilot transform, its EjectionSeat child at identity) to the cockpit part and hides the figure that carries our seat. Measured here: where that
                            // left-behind stock seat stands against the shut rear glazing (FI44Cockpit.cs swaps it for ours; that plugin piece is OFF until a live probe)
                            var tmp = new GameObject("stock_seat_left"); tmp.transform.SetParent(pR.transform, false);
                            var tmf = tmp.AddComponent<MeshFilter>(); tmf.sharedMesh = Asset<Mesh>("Mesh/ejectionSeat_PLACEHOLDER.asset");
                            var leftS = new SoupR3(); leftS.Add(inst, tmf); Object.DestroyImmediate(tmp);
                            var rearS = new SoupR3(); foreach (var m in drawnR.Where(m => m.transform.IsChildOf(rearC.transform))) rearS.Add(inst, m);
                            (float d, string t) GapTo(SoupR3 a, SoupR3 b) { var x = a.Gap(b); var y = b.Gap(a); return x.d < y.d ? (x.d, $"{x.d * 1000f:F1} mm at {x.at.ToString("F3")}") : (y.d, $"{y.d * 1000f:F1} mm at {y.at.ToString("F3")}"); }
                            var ours = GapTo(seatS, rearS); var left = GapTo(leftS, rearS);
                            var hingesH = ((IEnumerable)G(hoodC, "canopyHinges")).Cast<object>().Count(); var hingesR = ((IEnumerable)G(rearC, "canopyHinges")).Cast<object>().Count();
                            R("R3 landed exit (stock IsLanded -> OpenCanopies, speed < 10 -> BailOut): the hood opens on its hinge, the rear glazing stays shut, the pilot has a seat (BailOut path); our seat in the pose FI44Cockpit.cs gives the left-behind seat clears the shut rear glazing by >= 15 mm; the stock seat the game leaves there does not (= what shows while that plugin piece is Off)",
                                hingesH == 1 && hingesR == 0 && (bool)G(pR, "ejectionSeat") && rearS.Count > 0 && ours.d >= SeatClearMinR3 && left.d < SeatClearMinR3,
                                $"hood hinges {hingesH}, rear {hingesR}; ours {ours.t}; stock seat left behind {left.t}");
                        }

                        // the rail: EjectionSeat.FirePhysics moves pilot and seat 1.5 m along the nozzle's up axis, aircraft attitude kept
                        var rail = (StockNozzleR3 * Vector3.up).normalized;
                        var sb = seatS.Box(); var sMin = sb.min; var sMax = sb.max; sb.Encapsulate(sMin + rail * RailLenR3); sb.Encapsulate(sMax + rail * RailLenR3); sb.Expand(0.05f);
                        var gone = new HashSet<MeshFilter>(drawnR.Where(m => m.transform.IsChildOf(hoodC.ejectionTransform) || m.transform.IsChildOf(rearC.ejectionTransform)));
                        var stay = new SoupR3(); foreach (var m in drawnR.Where(m => !gone.Contains(m))) stay.Add(inst, m);
                        var shut = new SoupR3(); foreach (var m in gone) shut.Add(inst, m);
                        var pathOpen = SoupR3.Path(seatS, stay.Near(sb), rail, RailLenR3); var pathShut = SoupR3.Path(seatS, shut.Near(sb), rail, RailLenR3);
                        string Met(Dictionary<string, float> h) => h.Count == 0 ? "nothing" : string.Join(", ", h.OrderBy(k => k.Value).Select(k => $"{k.Key} after {k.Value * 1000f:F0} mm"));
                        // stick and throttle: in every stock jet measured (R3 probe 2026-12-13) the stock seat sweeps through its throttle grip 133-295 mm up the same
                        // rail, the Multirole1's also through the stick (314 mm). None of them collides. Same here: named in the row, allowed only without a collider
                        var grips = pathOpen.Where(k => k.Key == "ck_stick" || k.Key == "ck_throttles").ToDictionary(k => k.Key, k => k.Value);
                        foreach (var k in grips.Keys) if (T(k).GetComponentsInChildren<Collider>(true).Length == 0) pathOpen.Remove(k);
                        R($"R3 ejection path: along the stock rail ({rail.ToString("F3")}, {RailLenR3} m) the seat meets nothing that stays on the aircraft once both canopy pieces are gone, but the hand controls every stock jet's seat sweeps through too (no colliders); with the canopy on it does (failure path: both pieces must be jettisoned)",
                            pathOpen.Count == 0 && pathShut.Count > 0 && stay.Count > 5000 && gone.Count >= 3, $"{stay.Count} triangles stay; met: {Met(pathOpen)}; hand controls: {Met(grips)}; with the canopy on: {Met(pathShut)}");

                        // wiring of both jettisoned pieces
                        var bad = new List<string>(); var det = new List<string>();
                        foreach (var (c, glass, force, mass) in new[] { (hoodC, "canopy_hood", HoodForceR3, HoodMassR3), (rearC, "canopy_rear", RearForceR3, RearMassR3) })
                        {
                            var gT = T(glass); var bx = c.ejectionCollider as BoxCollider; var gr = (Renderer[])G(c, "glassRenderers");
                            if (c.ejectionTransform != c.transform) bad.Add(c.name + ": component off its frame");
                            if (c.attachedPart == null || c.attachedPart.parentUnit != ac) bad.Add(c.name + ": part");
                            if (gT == null || !gT.IsChildOf(c.transform) || T(glass + "_int") == null || !T(glass + "_int").IsChildOf(c.transform)) bad.Add(glass + ": glass or its cockpit copy stays behind");
                            if ((Vector3)G(c, "ejectionForce") != force || (Vector3)G(c, "forcePosition") != Vector3.zero || !Near(c.mass, mass) || !Near((float)G(c, "fireTime"), 0.2f)) bad.Add(c.name + ": push values");
                            if (Quaternion.Angle(c.transform.rotation, inst.transform.rotation) > 0.01f) bad.Add(c.name + ": frame axes");
                            if (gr == null || gr.Length != 1 || gr[0] == null || gr[0].name != glass || gr[0].sharedMaterials[0] != mats["glass"]) bad.Add(c.name + ": crack glass");
                            if ((G(c, "ejectSound") as Object) == null) bad.Add(c.name + ": sound");
                            if (bx == null || bx.enabled) { bad.Add(c.name + ": box"); continue; }
                            var com = c.transform.InverseTransformPoint(bx.transform.TransformPoint(bx.center)); float pen = -GearBoxClearance(bx);
                            if (pen > 0f || new Vector2(com.x, com.z).magnitude > 0.005f) bad.Add($"{c.name}: box overlaps the aircraft {pen * 1000f:F0} mm, push line {new Vector2(com.x, com.z).magnitude * 1000f:F0} mm off its centre");
                            det.Add($"{c.name} {mass} kg {force.ToString("F0")} N, box {bx.size.ToString("F2")}");
                        }
                        if (T("canopy_mdc") == null || !T("canopy_mdc").IsChildOf(T("canopy_hood"))) bad.Add("cord strips do not leave with the hood");
                        if (T("canopy_rear_seal") == null || !T("canopy_rear_seal").IsChildOf(T("canopy_rear"))) bad.Add("aft closing plate does not leave with the rear glazing");
                        if (T("canopy_windscreen") == null || cansR.Any(c => T("canopy_windscreen").IsChildOf(c.transform))) bad.Add("windscreen not fixed");
                        R("R3 jettison (stock Aircraft.EjectionSequence -> RpcJettisonCanopy -> Canopy.Eject): Aircraft.canopies = hood + rear glazing, each stock Canopy on its own frame, glass and cockpit copy leave together, box clear of the aircraft, push through its centre, cord strips go with the hood, windscreen stays",
                            cansR.Length == 2 && inst.GetComponentsInChildren<Canopy>(true).Length == 2 && bad.Count == 0, bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));

                        // motion, aircraft axes, level flight, no air load on the pieces beyond the stock drag 0.1 (an estimate, not a game measurement)
                        {
                            const float dt = 0.02f; var gv = new Vector3(0f, -9.81f, 0f);
                            (Vector3 c, float r) Ball(Canopy c) { var bx = (BoxCollider)c.ejectionCollider; return (inst.transform.InverseTransformPoint(bx.transform.TransformPoint(bx.center)), bx.size.magnitude / 2f); }
                            var (h0, hr) = Ball(hoodC); var (r0, rr) = Ball(rearC); Vector3 hv = Vector3.zero, rv = Vector3.zero, h = h0, r = r0, vs = Vector3.zero, s = seatS.Box().center;
                            float sr = seatS.Box().extents.magnitude, rs = 0f, spd = 0f, gapH = 99f, gapR = 99f, gapHR = 99f, fin = 99f; const float seatAcc = 16000f / 200f;   // pilotDismounted 100 kg + seat 100 kg
                            var tail = drawnR.Where(m => m.GetComponentInParent<AeroPart>(true) != null && (m.GetComponentInParent<AeroPart>(true).name == "fus_tail" || m.name.Contains("rudder") || m.name.Contains("fin"))).Select(m => m.GetComponent<MeshRenderer>().bounds).ToList();
                            float tz = tail.Count > 0 ? tail.Max(b => b.max.z) : 99f, ty = tail.Count > 0 ? tail.Max(b => b.max.y) : 99f;
                            float hAt = 0f, rAt = 0f;
                            for (float tt = 0f; tt < 2f; tt += dt)
                            {
                                bool push = tt < 0.2f;
                                hv += ((push ? HoodForceR3 / HoodMassR3 : Vector3.zero) + gv) * dt; hv *= 1f - 0.1f * dt; h += hv * dt;
                                rv += ((push ? RearForceR3 / RearMassR3 : Vector3.zero) + gv) * dt; rv *= 1f - 0.1f * dt; r += rv * dt;
                                gapHR = Mathf.Min(gapHR, Mathf.Abs(r.z - h.z));
                                foreach (var (p, rad) in new[] { (h, hr), (r, rr) }) if (p.z - rad < tz) fin = Mathf.Min(fin, p.y - rad - ty);
                                float ts = tt - JettisonDelayR3 - dt; if (ts < 0f) { hAt = h.y - h0.y; rAt = r.y - r0.y; continue; }
                                if (rs < RailLenR3) { spd += seatAcc * dt; rs += spd * dt; s += rail * spd * dt; vs = rail * spd; }
                                else { vs += ((ts < 0.5f ? rail * seatAcc : Vector3.zero) + gv) * dt; s += vs * dt; }
                                gapH = Mathf.Min(gapH, (s - h).magnitude - sr - hr); gapR = Mathf.Min(gapR, (s - r).magnitude - sr - rr);
                            }
                            float apart0 = Mathf.Abs(r0.z - h0.z);
                            R("R3 jettison motion (level-flight estimate from the stock push, rail and 0.25 s delay): when the seat fires both pieces are > 2 m up; the ball round the seat never touches theirs; the pieces do not close on each other; both pass over the fin",
                                hAt > 2f && rAt > 2f && gapH > 0f && gapR > 0f && gapHR >= apart0 - 0.02f && fin > 0.3f && tail.Count > 0,
                                $"hood {hAt:F2} m, rear {rAt:F2} m up at seat fire; smallest gap seat-hood {gapH:F2} m, seat-rear {gapR:F2} m; pieces {apart0:F2} -> min {gapHR:F2} m apart fore / aft; over the fin by {(fin > 98f ? "never level with it" : fin.ToString("F2") + " m")}");
                        }
                    }
                    else R("R3 seat clearance / ejection path / jettison", false, "seat or a canopy frame missing");

                    // glass cockpit: stock parts and their stock components
                    var ckR = inst.GetComponentInChildren<global::Cockpit>(true); var ckList = (Renderer[])G(ac, "cockpitRenderers") ?? new Renderer[0]; var exList = (Renderer[])G(ac, "exteriorRenderers") ?? new Renderer[0];
                    var wantC = ckJ["cockpit"].Select(x => (string)x).Append("canopy_mdc").Append("canopy_rear_seal").Append("ck_aft_plate").ToList();
                    var missC = wantC.Where(n => T(n) == null || T(n).GetComponent<MeshRenderer>() == null || !exList.Contains(T(n).GetComponent<MeshRenderer>()) || !ckList.Any(r => r != null && r.name == n + "_int" && r.gameObject.layer == 3)).ToList();
                    R("R3 glass cockpit: every part of the model's cockpit list (and the cord strips, the two closing plates) is drawn, with its cockpit-view copy", missC.Count == 0 && wantC.Count >= 15, missC.Count == 0 ? $"{wantC.Count} parts" : "missing " + string.Join(", ", missC));
                    string AP(Object o) => o != null ? AssetDatabase.GetAssetPath(o) : "";
                    var jsR = (IList)G(ckR, "joysticks"); var thR = (IList)G(ckR, "throttles");
                    var jt = jsR.Count == 1 ? (Transform)G(jsR[0], "transform") : null; var tt2 = thR.Count == 1 ? (Transform)G(thR[0], "transform") : null;
                    R($"R3 controls: stock fighter1_joystick on the one Cockpit.Joystick (range {StickRangeR3}), stock fighter1_throttle on the one Cockpit.Throttle (turns, range {ThrottleRangeR3}) with our lever arm on it, stock hotas material, both at rest at zero",
                        jt != null && tt2 != null && AP(jt.GetComponent<MeshFilter>()?.sharedMesh).Contains("fighter1_joystick_PLACEHOLDER") && AP(tt2.GetComponent<MeshFilter>()?.sharedMesh).Contains("fighter1_throttle_PLACEHOLDER")
                        && AP(jt.GetComponent<MeshRenderer>()?.sharedMaterial).Contains("hotas_PLACEHOLDER") && AP(tt2.GetComponent<MeshRenderer>()?.sharedMaterial).Contains("hotas_PLACEHOLDER")
                        && Near((float)G(jsR[0], "range"), StickRangeR3) && Near((float)G(thR[0], "range"), ThrottleRangeR3) && (bool)G(thR[0], "rotation") && !(bool)G(thR[0], "motion")
                        && Quaternion.Angle(jt.localRotation, Quaternion.identity) < 0.01f && Quaternion.Angle(tt2.localRotation, Quaternion.identity) < 0.01f && T("ck_throttle_arm") != null && T("ck_throttle_arm").IsChildOf(tt2),
                        $"{jt?.name}, {tt2?.name}");
                    var scrR = (Renderer)G(ckR, "tacScreenRender"); var ui = G(ckR, "tacScreenUIPrefab") as GameObject;
                    var tel = ui != null ? ui.GetComponentsInChildren<EngineTelemetry>(true).Select(e => (string)G(e, "engineName")).OrderBy(x => x).ToList() : new List<string>();
                    int Cnt<TC>() where TC : Component => ui != null ? ui.GetComponentsInChildren<TC>(true).Length : 0;
                    bool uiOk = ui != null && AP(ui).Contains("tacScreen_Multirole1_PLACEHOLDER") && Cnt<TacScreen>() == 1 && Cnt<MFDAppManager>() == 1 && Cnt<StatusGauges>() == 1 && Cnt<BasicFlightInstruments>() == 1 && Cnt<PropGauge>() == 0
                        && string.Join(",", tel) == "engine_L,engine_R" && P("nacelle_L")?.GetComponent<Turbojet>() != null && P("nacelle_R")?.GetComponent<Turbojet>() != null;
                    R("R3 displays, stock components: Cockpit draws the stock twin-jet screen (TacScreen, MFDAppManager, StatusGauges, BasicFlightInstruments, two EngineTelemetry pages for engine_L / engine_R, which FI44Cockpit.cs binds to the Turbojets on nacelle_L / _R), no propeller page; ck_screen is Cockpit.tacScreenRender = TargetCam.targetScreenRenderer on the stock tacScreenDisplay",
                        uiOk && scrR != null && scrR.name == "ck_screen" && (Renderer)G(ac.targetCam, "targetScreenRenderer") == scrR && scrR.sharedMaterials.Length == 2 && AP(scrR.sharedMaterials[0]).Contains("tacScreenDisplay_PLACEHOLDER")
                        && T("ck_screen_int")?.GetComponent<MeshRenderer>()?.sharedMaterials[0] == scrR.sharedMaterials[0],
                        $"{ui?.name}: TacScreen {Cnt<TacScreen>()}, MFDAppManager {Cnt<MFDAppManager>()}, StatusGauges {Cnt<StatusGauges>()}, BasicFlightInstruments {Cnt<BasicFlightInstruments>()}, PropGauge {Cnt<PropGauge>()}, engine pages [{string.Join(", ", tel)}]");
                    {   // pages: undistorted, inside the texture, in front of their backing
                        var m = T("ck_screen").GetComponent<MeshFilter>().sharedMesh; var v = m.vertices; var uv = m.uv; var ix = m.GetTriangles(0); var off = new List<string>(); float worst = 0f;
                        for (int i = 0; i < ix.Length; i += 6)
                        {
                            var q = ix.Skip(i).Take(6).Distinct().ToList(); float w = q.Max(k => v[k].x) - q.Min(k => v[k].x), h = q.Max(k => v[k].y) - q.Min(k => v[k].y), pu = (q.Max(k => uv[k].x) - q.Min(k => uv[k].x)) * 1024f, pv = (q.Max(k => uv[k].y) - q.Min(k => uv[k].y)) * 512f;
                            worst = Mathf.Max(worst, Mathf.Abs(w / pu / (h / pv) - 1f)); if (q.Any(k => uv[k].x < 0f || uv[k].x > 1f || uv[k].y < 0f || uv[k].y > 1f)) off.Add("page outside the texture");
                        }
                        R("R3 display pages: five page quads on four displays (the engine display shows both engines), none stretched (< 1 %), all inside the stock texture", off.Count == 0 && ix.Length == 30 && worst < 0.01f, $"{ix.Length / 6} quads, stretch {worst * 100f:F2} %");
                    }
                    {
                        var dm = inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name == "ck_details" || r.name == "ck_details_int").ToList(); var gm = T("ck_combiner_glass")?.GetComponent<MeshRenderer>()?.sharedMaterial;
                        R("R3 HUD and switch panels: Trainer_HUDExtras (stock jet HUD), clear HUD pane (alpha <= 0.2, transparent queue), switch plates on the stock fighter1_cockpit_interior material",
                            prm != null && prm.HUDExtras != null && prm.HUDExtras.name.StartsWith("Trainer_HUDExtras") && gm != null && gm.GetColor("_BaseColor").a <= 0.2f && gm.renderQueue >= 3000 && dm.Count == 2 && dm.All(r => r.sharedMaterials.Any(x => AP(x).Contains("fighter1_cockpit_interior_PLACEHOLDER"))),
                            $"{prm?.HUDExtras?.name}, pane alpha {gm?.GetColor("_BaseColor").a:F2}");
                        var per = new[] { "gauge_", "ck_revi", "ck_armour", "ck_seat", "ck_stick_base", "tac_screen", "fug16_", "fug25_" };
                        var perT = inst.GetComponentsInChildren<Transform>(true).Select(t => t.name).Where(n => per.Any(p => n.StartsWith(p)) || n.ToLowerInvariant().Contains("pedal")).Distinct().ToList();
                        var perA = AssetDatabase.FindAssets("", new[] { Folder }).Select(AssetDatabase.GUIDToAssetPath).Where(p => new[] { "gauges", "revi", "reticle", "armour_glass", "ck_leather", "lamp_" }.Any(k => Path.GetFileName(p).ToLowerInvariant().Contains(k))).Distinct().ToList();
                        R("R3 no period cockpit parts: no dial, gear lamp, reflector sight, armour glass, bucket seat, radio mast, retrofit screen or pedal on the prefab, and none of their materials / textures in the mod folder",
                            perT.Count == 0 && perA.Count == 0, perT.Count + perA.Count == 0 ? "none" : string.Join(", ", perT.Concat(perA).Take(8)));
                    }
                    {   // the cockpit view of the built prefab, each material's own culling (LF-40 R7b test)
                        var cv = new CockpitView(ac);
                        foreach (var en in CockpitView.Eyes)
                        {
                            var q = cv.Sphere(en.offset);
                            R($"R3 cockpit view, eye {en.name}: every ray first meets a surface that faces the eye and leaves the aircraft only through glass", q.rays > 45000 && q.back == 0 && q.leak == 0, q.text);
                        }
                        foreach (var en in CockpitView.Eyes.Take(2))
                        {
                            var q = cv.Screens(en.offset);
                            R($"R3 displays, eye {en.name}: every page triangle faces the eye and >= 95 % of it is the first thing seen", q.tris == 10 && q.facing == 10 && q.minSeen >= 0.95f, q.text);
                        }
                    }
                }
