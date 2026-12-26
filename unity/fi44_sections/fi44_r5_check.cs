                {   // FI-44 R5 (unity/gen_fi44_r5.py): damage internals (design 11, 13 R5; blender/fi44/fi44_internals.py); render only, no new component
                    var allT5 = inst.GetComponentsInChildren<Transform>(true);
                    Transform T5(string q5) => allT5.FirstOrDefault(x5 => x5.name == q5);
                    string Own5(Transform q5) { var a5 = q5 == null ? null : q5.GetComponentsInParent<AeroPart>(true).FirstOrDefault(); return a5 == null ? "none" : a5.gameObject == inst ? "FI44" : a5.name; }
                    var bad5 = new List<string>(); int tris5 = 0;
                    foreach (var (nm5, want5) in R5NewObjects)
                    {
                        var tt5 = T5(nm5);
                        if (tt5 == null) { bad5.Add("missing " + nm5); continue; }
                        if (Own5(tt5) != want5) bad5.Add($"{nm5} under {Own5(tt5)} (want {want5})");
                        if (tt5.GetComponentsInChildren<Collider>(true).Length > 0) bad5.Add(nm5 + " has a collider");
                        var mf5 = tt5.GetComponent<MeshFilter>();
                        if (tt5.GetComponent<MeshRenderer>() == null || mf5 == null || mf5.sharedMesh == null) { bad5.Add(nm5 + " no renderer / mesh"); continue; }
                        tris5 += mf5.sharedMesh.triangles.Length / 3;
                    }
                    var jumo5 = allT5.Where(x5 => x5.name.StartsWith("jumo_")).Select(x5 => x5.name).ToList();
                    var heat5 = new[] { "turbofan_L", "turbofan_R" }.All(q5 => T5(q5)?.GetComponent<MeshRenderer>()?.sharedMaterials.Any(m5 => m5 != null && m5.name == "FI44_heat") == true);
                    R($"R5 FI-44 internals (design 11): {string.Join(", ", R5NewObjects.Select(x5 => x5.Item1 + " on " + x5.Item2))}; each under the part it leaves with, render only (no collider), the turbofan cores in the heat tint, no Jumo core left; <= {R5TriBudget} triangles",
                        bad5.Count == 0 && jumo5.Count == 0 && heat5 && tris5 <= R5TriBudget,
                        $"{R5NewObjects.Length} objects, {tris5} triangles, heat {heat5}" + (jumo5.Count > 0 ? "; JUMO " + string.Join(", ", jumo5) : "") + (bad5.Count > 0 ? "; BAD " + string.Join(", ", bad5.Take(8)) : ""));
                    // probe D1 prep: each turbofan core leaves with its own nacelle, which carries that side's Turbojet (failure message = indicator name)
                    var d1r5 = new List<string>();
                    foreach (var (s5, fm5) in new[] { ("L", FailLeft), ("R", FailRight) })
                    {
                        var nac5 = T5("nacelle_" + s5); var core5 = T5("turbofan_" + s5);
                        var tj5 = nac5 != null ? nac5.GetComponent<Turbojet>() : null;
                        if (nac5 == null || core5 == null || tj5 == null) { d1r5.Add($"{s5}: nacelle / core / Turbojet missing"); continue; }
                        if (Own5(core5) != "nacelle_" + s5) d1r5.Add($"{s5}: core under {Own5(core5)}");
                        if ((string)G(tj5, "failureMessage") != fm5) d1r5.Add($"{s5}: failureMessage {(string)G(tj5, "failureMessage")}");
                        if (nac5.GetComponent<AeroPart>() == null || nac5.gameObject == inst) d1r5.Add($"{s5}: nacelle is not its own AeroPart");
                    }
                    R("R5 probe D1 prep: each turbofan core sits under its own nacelle AeroPart, which carries that side's Turbojet (LEFT / RIGHT ENGINE FAILURE): a nacelle shot off takes its engine and core only",
                        d1r5.Count == 0, d1r5.Count == 0 ? "nacelle_L / nacelle_R each: core + Turbojet + failure message" : string.Join("; ", d1r5));
                    // the offline model check (blender/fi44/check_fi44_r5.py, copied next to the model by run_fi44_r1.py): every row passed on THIS model
                    var rep5 = Path.Combine(Path.GetDirectoryName(RepoModel), "fi44_r5_check.json");
                    bool ok5 = false; string txt5 = "no report " + rep5;
                    if (File.Exists(rep5))
                    {
                        var jr5 = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(rep5));
                        var rows5 = ((Newtonsoft.Json.Linq.JArray)jr5["rows"]).ToList();
                        var fail5 = rows5.Where(x5 => !(bool)x5["ok"]).Select(x5 => (string)x5["id"]).ToList();
                        // 2026-12-20 (R5 review): the report must name the blend this fi44.fbx was exported from (contract meta.blend_sha256, written by
                        // export_fi44.py in the same run as the FBX), not merely be newer than it; a missing or empty hash fails
                        string rsha5 = (string)jr5["blend_sha256"] ?? "", csha5 = (string)LoadContract()["meta"]?["blend_sha256"] ?? "";
                        bool same5 = rsha5.Length == 64 && rsha5 == csha5;
                        ok5 = (bool)jr5["ok"] && (bool)jr5["r5"] && fail5.Count == 0 && rows5.Count >= R5ModelRows && same5;
                        txt5 = $"{rows5.Count} rows, failed [{string.Join(", ", fail5)}], report blend {(rsha5.Length >= 12 ? rsha5.Substring(0, 12) : "none")} vs contract / fbx source blend {(csha5.Length >= 12 ? csha5.Substring(0, 12) : "none")} (same {same5})";
                    }
                    R($"R5 model check (blender/fi44/check_fi44_r5.py on this fi44.fbx's blend): >= {R5ModelRows} rows ALL PASS (Me 262 R5 rows: hidden on the intact aircraft, damage holes, break faces C1 / C10 / C11 / C8 / C6; FI-44 rows: atlas unchanged, outline, closed, mirror, floating, inside, fit, triangles)",
                        ok5, txt5);
                }
