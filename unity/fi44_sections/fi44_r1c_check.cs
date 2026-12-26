                {   // FI-44 R1c (unity/gen_fi44_r1c.py 1): visible airbrake panels on the stock Airbrake (the LF-40 1.9.17 rows, FI-44 objects from the main FBX)
                    var abs = inst.GetComponentsInChildren<global::Airbrake>(true);
                    var abT = abs.Length == 1 ? ((Transform[])G(abs[0], "transforms")) : new Transform[0];
                    var bad = new List<string>();
                    if (abs.Length != 1) bad.Add($"{abs.Length} Airbrake components");
                    else
                    {
                        if (abs[0].gameObject != inst || !(G(abs[0], "part") is AeroPart ap0) || ap0.gameObject != inst) bad.Add("not on the root / part not the root AeroPart");
                        if (!Near((float)G(abs[0], "dragAmount"), AirbrakeDrag) || !Near((float)G(abs[0], "openSpeed"), AirbrakeOpenSpeed)) bad.Add($"drag {G(abs[0], "dragAmount")} openSpeed {G(abs[0], "openSpeed")}");
                        if ((G(abs[0], "airbrakeSound") as Object) != null) bad.Add("sound set");
                        if (R1cAirbrakePanels && (!Near((float)G(abs[0], "maxAngle"), AirbrakeMaxAngleR1c) || abT.Length != 2)) bad.Add($"maxAngle {G(abs[0], "maxAngle")}, {abT.Length} transforms");
                        if (!R1cAirbrakePanels && abT.Length != 0) bad.Add("panels off but transforms set");
                    }
                    foreach (var h in abT)
                    {
                        if (h == null) { bad.Add("null hinge"); continue; }
                        if (!h.name.StartsWith("airbrake_") || !h.name.EndsWith("_hinge") || h.parent == null || h.parent.name != "fus_rear") bad.Add(h.name + ": not an airbrake hinge under fus_rear");
                        if (h.GetComponentsInChildren<Collider>(true).Length > 0 || h.GetComponentsInChildren<AeroPart>(true).Length > 0) bad.Add(h.name + ": collider / part under the hinge");
                        var pn = h.Find(h.name.Replace("_hinge", ""));
                        var pr = pn != null ? pn.GetComponent<MeshRenderer>() : null;
                        if (pr == null || pr.sharedMaterials.Length == 0 || pr.sharedMaterials[0] != mats["paint"] || !pr.enabled || pn.gameObject.layer != 14) bad.Add(h.name + ": panel missing / not painted on slot 0 / off / not layer 14");
                    }
                    foreach (var sd in new[] { "L", "R" })
                    {
                        var tr = T("airbrake_tray_" + sd);
                        if (R1cAirbrakePanels && (tr == null || tr.parent == null || tr.parent.name != "fus_rear" || tr.GetComponentsInChildren<Collider>(true).Length > 0)) bad.Add("airbrake_tray_" + sd + ": missing / not under fus_rear / collider");
                    }
                    var gains = abT.Where(h => h != null).Select(h => AirbrakeOpenGainR1c(h, inst.transform, AirbrakeMaxAngleR1c)).ToList();
                    bool gOk = !R1cAirbrakePanels || (gains.Count == 2 && gains.All(g => g >= AirbrakeMinEdgeOutR1c) && Mathf.Abs(gains[0] - gains[1]) < 0.01f);
                    R($"R1c airbrake panels VISIBLE: one stock Airbrake on the root (drag {AirbrakeDrag} = rho V^2 x {AirbrakeDrag}, openSpeed {AirbrakeOpenSpeed}, maxAngle {AirbrakeMaxAngleR1c}, no sound; the stock rule opens it at throttle exactly 0), " +
                      $"transforms = airbrake_L / _R_hinge under fus_rear, painted panel child (slot 0 = the livery paint, layer 14), no collider / part, fixed wells; +{AirbrakeMaxAngleR1c} deg about each hinge X moves the free edge >= {AirbrakeMinEdgeOutR1c} m outward, L = R",
                        R1cAirbrakePanels && bad.Count == 0 && gOk, (bad.Count == 0 ? "" : string.Join("; ", bad.Take(6)) + "; ") + "edge out " + string.Join(" / ", gains.Select(g => g.ToString("F3") + " m")));
                }
                {   // FI-44 R1c (gen_fi44_r1c.py 1): LED nav lenses, red anti-collision beacons (stock blinking mesh-light shader), tail LED, green formation /
                    // gear-down strips: every one a stock NavLights entry (NavLights.cs: lit material swap + objects on the pilot's nav key (Auto) or with the gear down)
                    var nlc = inst.GetComponentInChildren<NavLights>(true);
                    var ents = nlc != null ? ((IEnumerable)G(nlc, "navLights")).Cast<object>().ToList() : new List<object>();
                    string Rn(object e) => ((Renderer)G(e, "renderer"))?.name ?? "null";
                    int St(object e) => Convert.ToInt32(G(e, "controlState"));
                    string LitP(object e) => G(e, "litMaterial") is Material lm ? (AssetDatabase.GetAssetPath(lm) is string ap2 && ap2 != "" ? ap2 : lm.name) : "none";
                    var bad = new List<string>();
                    var strips = ((Newtonsoft.Json.Linq.JArray)contract["fi44"]["lights"]["strips"]).Select(x => (string)x).ToList();
                    var want = new Dictionary<string, (string lit, int state, int objs)> {
                        { "nav_led_L", ("navlight_L", 1, 1) }, { "nav_led_R", ("navlight_R", 1, 1) }, { "tail_led", ("gearLight", 1, 0) },
                        { "beacon_top", ("FI44_beacon_blink", 1, 0) }, { "beacon_bottom", ("FI44_beacon_blink_b", 1, 0) } };
                    foreach (var sn in strips) want[sn] = ("slimelight_on", sn.Contains("_leg_") ? 0 : 1, 0);
                    foreach (var kv in want)
                    {
                        var e = ents.FirstOrDefault(x => Rn(x) == kv.Key);
                        if (e == null) { bad.Add(kv.Key + ": no entry"); continue; }
                        var r = (Renderer)G(e, "renderer"); var objs = (GameObject[])G(e, "objects") ?? new GameObject[0];
                        if (!LitP(e).Contains(kv.Value.lit)) bad.Add($"{kv.Key}: lit {LitP(e)}");
                        if (St(e) != kv.Value.state) bad.Add($"{kv.Key}: state {St(e)}");
                        if (objs.Length != kv.Value.objs || objs.Any(o => o == null || o.activeSelf)) bad.Add($"{kv.Key}: {objs.Length} objects / active at rest");
                        if (r.GetComponentsInChildren<Collider>(true).Length > 0) bad.Add(kv.Key + ": collider");
                        if (!(G(e, "part") is AeroPart)) bad.Add(kv.Key + ": no part");
                        var m0 = r.sharedMaterials.Length > 0 ? r.sharedMaterials[0] : null;
                        bool baseOk = kv.Key.StartsWith("slimelight_") ? r.sharedMaterials.All(m => m != null && AssetDatabase.GetAssetPath(m).Contains("light_green_off"))
                                    : m0 != null && m0.name.StartsWith("FI44_lens_");
                        if (!baseOk) bad.Add($"{kv.Key}: slot 0 {m0?.name}");
                        if (kv.Key.Contains("_leg_") && !(G(e, "gear") is LandingGear)) bad.Add(kv.Key + ": no LandingGear (dark on a gear break)");
                    }
                    foreach (var gone in new[] { "nav_light_L", "nav_light_R", "tail_light" }) if (T(gone) != null) bad.Add(gone + " still in the model");
                    if (ents.Count != want.Count) bad.Add($"{ents.Count} entries, want {want.Count}");
                    var bm = mats.TryGetValue("beacon_blink", out var bmm) ? bmm : null;
                    if (bm == null || !Near(bm.GetFloat("_Frequency"), BeaconBlinkFreqR1c) || !Near(bm.GetFloat("_OnOffFrequency"), BeaconOnOffFreqR1c)) bad.Add("beacon material blink values");
                    R($"R1c lights: stock NavLights entries - LED nav lenses L red / R green (stock navlight_L / _R, one point light each, Auto = nav key or gear down), tail LED (stock gearLight white, Auto), " +
                      $"two red anti-collision beacons (stock blinking mesh-light shader, blink {BeaconBlinkFreqR1c} / on-off {BeaconOnOffFreqR1c}, Auto), {strips.Count} green strips (stock light_green_off -> slimelight_on; " +
                      "leg strips gear-down only with their LandingGear, the rest = formation lights, Auto); period lenses gone; no collider on any light",
                        R1cLights && bad.Count == 0 && strips.Count >= 9, bad.Count == 0 ? $"{ents.Count} entries: " + string.Join(", ", ents.Select(e => $"{Rn(e)}({St(e)})")) : string.Join("; ", bad.Take(8)));
                }
                {   // FI-44 R1c (gen_fi44_r1c.py 3, 4): AI values - runway choice and taxi roll
                    var mainsR = inst.GetComponentsInChildren<LandingGear>(true).Where(l => (bool)G(l, "braked")).ToList();
                    bool okR = Near(TakeoffDistance, 900f) && mainsR.Count == 2 && mainsR.All(l => Near((float)G(l, "springRate"), GearMainK, 1f) && Near((float)G(l, "dampingRate"), GearMainC, 1f));
                    R($"R1c AI values: TakeoffDistance {TakeoffDistance} (= the AI landing-runway MinSize: the 834 / 889 m highway strips are no longer chosen; the Me 262 value), main springs {GearMainK / 1000f:F0} kN/m, dampers {GearMainC / 1000f:F0} kN s/m (taxi roll under the stock 2.87 deg eject check)",
                        okR, $"takeoffDistance {TakeoffDistance}; mains " + string.Join(", ", mainsR.Select(l => $"{l.name} k {G(l, "springRate")} c {G(l, "dampingRate")}")));
                }
