        // ------------------------------------------------------------------ FI-44 R1c (unity/gen_fi44_r1c.py 1): visible airbrake panels, LED lights
        static Vector3 J3R1c(Newtonsoft.Json.Linq.JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

        /// how far the panel's free (aft) edge moves away from the centre line when the hinge turns `deg` about its local X exactly as the stock
        /// Airbrake does (Rotate(deg, 0, 0) in Space.Self from the rest pose); the hinge is restored (LF40Build.AirbrakeOpenGain1917)
        public static float AirbrakeOpenGainR1c(Transform hinge, Transform centre, float deg)
        {
            var mf = hinge.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.name == hinge.name.Replace("_hinge", ""));
            if (mf == null || mf.sharedMesh == null) return float.NaN;
            var pts = mf.sharedMesh.vertices.Select(v => hinge.InverseTransformPoint(mf.transform.TransformPoint(v))).ToList();
            float zmin = pts.Min(p => p.z);
            var edge = pts.Where(p => p.z < zmin + 0.01f).ToList();
            var free = new Vector3(edge.Average(p => p.x), edge.Max(p => p.y), zmin);
            var keep = hinge.localRotation;
            float shut = Mathf.Abs(centre.InverseTransformPoint(hinge.TransformPoint(free)).x);
            hinge.Rotate(new Vector3(deg, 0f, 0f), Space.Self);
            float open = Mathf.Abs(centre.InverseTransformPoint(hinge.TransformPoint(free)).x);
            hinge.localRotation = keep;
            return open - shut;
        }

        /// the FBX hinge empties keep their place; their rotation is set from the contract frame (fi44.airbrake.sides.X: hinge_unity, forward_unity,
        /// outward_unity; LookRotation(forward, outward) makes local X the hinge line), the panel keeps its world pose. Throws when the FBX and contract disagree.
        static void AirbrakeHingesR1c()
        {
            var fusRear = Find("fus_rear");
            foreach (var sd in new[] { "L", "R" })
            {
                var js = contract["fi44"]["airbrake"]["sides"][sd];
                var hl = J3R1c(js["hinge_unity"]); var fwd = J3R1c(js["forward_unity"]); var outw = J3R1c(js["outward_unity"]);
                var hinge = Find($"airbrake_{sd}_hinge"); var panel = Find($"airbrake_{sd}"); var tray = Find($"airbrake_tray_{sd}");
                if (hinge.parent != fusRear || panel.parent != hinge || tray.parent != fusRear)
                    throw new Exception($"airbrake {sd}: hierarchy hinge<-{hinge.parent?.name} panel<-{panel.parent?.name} tray<-{tray.parent?.name} (want fus_rear / hinge / fus_rear)");
                var got = root.transform.InverseTransformPoint(hinge.position);
                if ((got - hl).magnitude > 0.002f) throw new Exception($"airbrake_{sd}_hinge: FBX position {got.ToString("F4")} != contract {hl.ToString("F4")} (FBX and contract from different runs?)");
                if (Mathf.Abs(Vector3.Dot(fwd, outw)) > 1e-3f || outw.x * Mathf.Sign(hl.x) <= 0f) throw new Exception($"airbrake_{sd}: contract frame not orthogonal / not outward");
                panel.SetParent(fusRear, true);
                hinge.rotation = root.transform.rotation * Quaternion.LookRotation(fwd, outw);
                panel.SetParent(hinge, true);
                float gain = AirbrakeOpenGainR1c(hinge, root.transform, AirbrakeMaxAngleR1c);
                if (!(gain >= AirbrakeMinEdgeOutR1c)) throw new Exception($"airbrake_{sd}: +{AirbrakeMaxAngleR1c} deg about the hinge X moves the free edge {gain:F3} m outward (>= {AirbrakeMinEdgeOutR1c} expected): hinge frame wrong");
                var pm = panel.GetComponent<MeshFilter>().sharedMesh;
                L($"R1c airbrake panel {sd}: hinge {hl.ToString("F3")}, X {(Quaternion.Inverse(root.transform.rotation) * hinge.right).ToString("F3")}, outward {outw.ToString("F3")}, panel {pm.vertexCount} v, " +
                  $"free edge +{gain:F3} m outward at {AirbrakeMaxAngleR1c} deg (Blender: +{(float)js["free_edge_gain_abs_x_m"]:F3})");
            }
        }

        /// ONE stock Airbrake on the root: transforms = both hinges, force on the root part (LF40Build.AirbrakeComponent1917, FI-44 drag 1.0)
        static void AirbrakeComponentR1c()
        {
            var hinges = new[] { "L", "R" }.Select(sd => Find($"airbrake_{sd}_hinge")).ToArray();
            var ab = root.AddComponent<global::Airbrake>();
            S(ab, "transforms", hinges); S(ab, "dragAmount", AirbrakeDrag); S(ab, "maxAngle", AirbrakeMaxAngleR1c); S(ab, "openSpeed", AirbrakeOpenSpeed);
            S(ab, "part", parts["FI44"]); S(ab, "airbrakeSound", null); S(ab, "constraints", new UnityEngine.Animations.AimConstraint[0]);
            S(ab, "volumeMultiplier", 0f); S(ab, "aircraft", aircraft);
            L($"R1c airbrake: stock Airbrake on the root, {hinges.Length} hinges, dragAmount {AirbrakeDrag} ({AirbrakeDrag * 1.225f * 80f * 80f / 1000f:F1} kN at 80 m/s SL), maxAngle {AirbrakeMaxAngleR1c}, opens at throttle exactly 0 in {1f / AirbrakeOpenSpeed:F1} s");
        }

        /// strip base (stock light_green_off, the 'light_off' model slot) and the two beacon materials (copies of the stock blinking mesh-light
        /// material, red, the stock MeshLightSettings blink values; the bottom one half a cycle later)
        static void LightMatsR1c()
        {
            mats["light_off"] = Asset<Material>("Material/light_green_off_PLACEHOLDER.mat");
            var blinkSrc = Asset<Material>("Material/MeshLightBlinking_PLACEHOLDER.mat");
            foreach (var (key, delay) in new[] { ("beacon_blink", 0f), ("beacon_blink_b", 0.5f) })
            {
                var m = new Material(blinkSrc) { name = "FI44_" + key };
                m.SetColor("_EmissionColor", new Color(7.9f, 0.2f, 0.08f));   // stock navlight_L emission
                m.SetFloat("_Frequency", BeaconBlinkFreqR1c); m.SetFloat("_OnOffFrequency", BeaconOnOffFreqR1c); m.SetFloat("_Delay", delay);
                Save(m, key);
            }
        }

        /// stock NavLights entries (NavLights.cs: renderer.material = litMaterial and objects on while lit; Auto = the pilot's nav key or gear down,
        /// Never = gear down only; part / gear switch it off when that part leaves / that gear breaks)
        static List<object> NavEntriesR1c(object nl)
        {
            var list = new List<object>();
            AeroPart OwnPart(Transform t) { for (var x = t; x != null; x = x.parent) { var ap = x.GetComponent<AeroPart>(); if (ap != null) return ap; } return parts["FI44"]; }
            void Entry(string obj, Material lit, GameObject[] objs, int state, LandingGear gear)
            {
                var t = Find(obj); var mf = t.GetComponent<MeshFilter>(); var r = t.GetComponent<MeshRenderer>();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                var ms = r.sharedMaterials; int lensIdx = Array.FindIndex(ms, m => m != null && m.name.StartsWith("FI44_lens_"));
                if (lensIdx > 0)
                {   // NavLights swaps renderer.material = slot 0: put the lens sub-mesh first (beacons: metal_dark + lens_red)
                    var mesh = mf.sharedMesh; var tris = Enumerable.Range(0, mesh.subMeshCount).Select(i => mesh.GetTriangles(i)).ToList();
                    (tris[0], tris[lensIdx]) = (tris[lensIdx], tris[0]); (ms[0], ms[lensIdx]) = (ms[lensIdx], ms[0]);
                    for (int i = 0; i < tris.Count; i++) mesh.SetTriangles(tris[i], i);
                    r.sharedMaterials = ms;
                }
                var e = NewElem(nl, "navLights");
                S(e, "renderer", r); S(e, "objects", objs); S(e, "litMaterial", lit); S(e, "part", OwnPart(t)); S(e, "gear", gear);
                var f = Fld(e.GetType(), "controlState"); f.SetValue(e, Enum.ToObject(f.FieldType, state));
                list.Add(e);
            }
            foreach (var (sd, col) in new[] { ("L", Color.red), ("R", Color.green) })
            {
                var lens = Find("nav_led_" + sd);
                var lg = NewGO("nav_led_" + sd + "_light", lens, lens.position + new Vector3((sd == "L" ? -1f : 1f) * NavLightOutboardR1c, 0f, 0f), Quaternion.identity);
                var li = lg.AddComponent<Light>(); li.type = LightType.Point; li.color = col; li.range = NavLightRangeR1c; li.intensity = 2f; lg.SetActive(false);
                Entry("nav_led_" + sd, Asset<Material>($"Material/navlight_{sd}_PLACEHOLDER.mat"), new[] { lg }, 1, null);
            }
            Entry("tail_led", Asset<Material>("Material/gearLight_PLACEHOLDER.mat"), new GameObject[0], 1, null);
            Entry("beacon_top", mats["beacon_blink"], new GameObject[0], 1, null);
            Entry("beacon_bottom", mats["beacon_blink_b"], new GameObject[0], 1, null);
            var slimeOn = Asset<Material>("Material/slimelight_on_PLACEHOLDER.mat");
            foreach (var nm in ((Newtonsoft.Json.Linq.JArray)contract["fi44"]["lights"]["strips"]).Select(x => (string)x))
            {
                bool leg = nm.Contains("_leg_");
                Entry(nm, slimeOn, new GameObject[0], leg ? 0 : 1, leg ? gears[nm.EndsWith("_L") ? 1 : 2] : null);
            }
            L($"R1c nav lights: {list.Count} entries (LED lenses 2, tail LED 1, beacons 2, strips {list.Count - 5}: leg strips gear-down only, the rest Auto)");
            return list;
        }

