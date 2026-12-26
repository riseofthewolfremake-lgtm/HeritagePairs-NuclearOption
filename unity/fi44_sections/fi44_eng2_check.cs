                {   // FI-44 ENG2 (unity/gen_fi44_eng2.py, 2026-12-24 user review): fans that can spin, new engine rear
                    var bad = new List<string>(); var det = new List<string>();
                    foreach (var sd in new[] { "L", "R" })
                    {
                        var fan = T("fan_face_" + sd); var blur = T("fan_blur_" + sd); var noz = inst.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "nozzle_" + sd);
                        var ring = T("nozzle_ring_" + sd);
                        if (fan == null || blur == null || noz == null || ring == null) { bad.Add(sd + " object missing"); continue; }
                        var tj = fan.GetComponentInParent<Turbojet>(true);
                        if (tj == null || tj.name != "nacelle_" + sd) bad.Add(sd + " fan not under its own Turbojet");
                        if (blur.parent != fan || blur.gameObject.activeSelf || (blur.localPosition - new Vector3(0f, 0f, Eng2BlurAhead)).magnitude > 1e-4f || Quaternion.Angle(blur.localRotation, Quaternion.identity) > 0.01f) bad.Add(sd + " blur disc not an inactive child on the fan axis");
                        var full = T("fan_full_" + sd);
                        if (full == null || full.parent != fan || full.gameObject.activeSelf || full.localPosition.z <= blur.localPosition.z || Quaternion.Angle(full.localRotation, blur.localRotation) > 0.01f
                            || full.localScale != blur.localScale || full.GetComponent<MeshFilter>().sharedMesh != blur.GetComponent<MeshFilter>().sharedMesh) { bad.Add(sd + " dense disc not an inactive copy ahead of the blur"); continue; }
                        // both layers lie ahead of every blade edge, so the blades never show through a layer that is fully faded in
                        float Reach(Transform q, float r0) => q.GetComponent<MeshFilter>().sharedMesh.vertices.Select(p => Vector3.Scale(p, q.localScale)).Where(p => new Vector2(p.x, p.y).magnitude > r0).Min(p => p.z);
                        float bladeMax = fan.GetComponent<MeshFilter>().sharedMesh.vertices.Select(p => Vector3.Scale(p, fan.localScale)).Where(p => new Vector2(p.x, p.y).magnitude > 0.20f).Max(p => p.z);
                        if (Reach(blur, 0.20f) + blur.localPosition.z < bladeMax) bad.Add($"{sd} blades reach through the blur layer ({bladeMax:F4})");
                        if (blur.GetComponent<MeshRenderer>().sharedMaterial.renderQueue >= full.GetComponent<MeshRenderer>().sharedMaterial.renderQueue) bad.Add(sd + " dense disc not drawn after the blur");
                        foreach (var (q, mn, row) in new[] { (blur, "FI44_fan_blur", 0), (full, "FI44_fan_full", 1) })
                        {
                            var qr = q.GetComponent<MeshRenderer>(); var qm = qr.sharedMaterials.Length == 1 ? qr.sharedMaterials[0] : null;
                            if (qm == null || qm.name != mn || qm.GetFloat("_Surface") != 1f || qm.shader.name != mats["glass_ck"].shader.name || qm.renderQueue < 2900 || qm.GetColor("_BaseColor").a != 1f || qm.GetTexture("_BaseMap")?.name != "fi44_fan_b"
                                || (qm.GetTextureOffset("_BaseMap") - Eng2FanOffset(row)).magnitude > 1e-4f || (qm.GetTextureScale("_BaseMap") - Eng2FanScale).magnitude > 1e-4f || !UnityEngine.Experimental.Rendering.GraphicsFormatUtility.HasAlphaChannel(qm.GetTexture("_BaseMap").graphicsFormat) || qr.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) bad.Add(q.name + " material");
                        }
                        if (!fan.gameObject.activeInHierarchy || !fan.GetComponent<MeshRenderer>().enabled) bad.Add(sd + " blades hidden in the prefab");
                        foreach (var r in new[] { fan.GetComponent<MeshRenderer>(), noz, ring.GetComponent<MeshRenderer>() })
                            if (r.sharedMaterials.Length != 1 || r.sharedMaterials[0] == null || r.sharedMaterials[0].name != "FI44_engine") bad.Add(r.name + " material");
                        // spins true: turned by one blade pitch about its local forward the mesh lands on itself (so origin and forward ARE the engine axis)
                        var v = fan.GetComponent<MeshFilter>().sharedMesh.vertices.Select(p => Vector3.Scale(p, fan.localScale)).ToArray(); float rMax = v.Max(p => new Vector2(p.x, p.y).magnitude);
                        var blade = v.Where(p => new Vector2(p.x, p.y).magnitude > 0.10f).ToArray(); var rot = Quaternion.AngleAxis(360f / Eng2Blades, Vector3.forward); float worst = 0f;
                        for (int i = 0; i < blade.Length; i += 7) { var q = rot * blade[i]; float d = blade.Min(p => (p - q).sqrMagnitude); worst = Mathf.Max(worst, Mathf.Sqrt(d)); }
                        if (blade.Length < 500 || worst > 5e-4f) bad.Add($"{sd} fan does not map onto itself after one pitch ({worst * 1000f:F2} mm)");
                        if (rMax > Eng2TipR + 5e-4f) bad.Add($"{sd} fan radius {rMax:F4}");
                        // leading edges lead: the forward half of each blade tip lies toward + turn (the plugin turns + about forward)
                        var tips = blade.Where(p => new Vector2(p.x, p.y).magnitude > rMax - 0.003f).ToList(); float mid = (tips.Max(p => p.z) + tips.Min(p => p.z)) * 0.5f; float corr = 0f;
                        foreach (var p in tips) { foreach (var q in tips) if ((p - q).magnitude < 0.115f && p.z - q.z > 0.02f) corr += Mathf.Sign(Vector3.Cross(new Vector3(q.x, q.y, 0f), new Vector3(p.x, p.y, 0f)).z); }
                        if (corr <= 0f) bad.Add($"{sd} blades face the wrong way for + turn ({corr:F0})");
                        var ax = fan.forward; var ex = T("nozzle_exit_" + sd).position - fan.position; float off = Vector3.Angle(-ax, ex);
                        if (off > 0.1f) bad.Add($"{sd} fan axis {off:F2} deg off the nozzle exit");
                        det.Add($"{sd} axis {off:F3} deg, pitch error {worst * 1000f:F2} mm, r {rMax:F4}, tris fan {fan.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3} nozzle {noz.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3} ring {ring.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3}");
                    }
                    var em = T("fan_face_L")?.GetComponent<MeshRenderer>()?.sharedMaterial;
                    foreach (var (p, n) in new[] { ("_BaseMap", "fi44_engine_b"), ("_BumpMap", "fi44_engine_n"), ("_MetallicGlossMap", "fi44_engine_m"), ("_OcclusionMap", "fi44_engine_ao") })
                        if (em == null || em.GetTexture(p)?.name != n) bad.Add("map " + p);
                    R($"ENG2 fans + engine rear: {Eng2Blades}-blade fan_face_X under its own Turbojet, spins true about local forward (axis through nozzle_exit within 0.1 deg, blades face + turn), both blurred layers inactive, ahead of the blades, on the fading materials; nozzle, aft band and fan on FI44_engine with its four maps",
                        bad.Count == 0, bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
