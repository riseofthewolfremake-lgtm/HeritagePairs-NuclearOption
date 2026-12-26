                    {   // R1 all-moving tailplane (design 2.3; unity/gen_fi44_r1.py): replaces the Me 262 R2c elevator row
                        var sts = inst.GetComponentsInChildren<ControlSurface>(true).Where(c => c.name.StartsWith("stab_")).ToList();
                        var badS = new List<string>(); var detS = new List<string>();
                        if (sts.Count != 2) badS.Add($"{sts.Count} stab surfaces");
                        foreach (var c in sts)
                        {
                            var ap = G(c, "attachedSurface") as AeroPart; var vm = G(c, "visibleMesh") as GameObject;
                            string sd = c.name.EndsWith("_L") ? "L" : "R";
                            if (!Near((float)G(c, "pitchRange"), -StabThrowDeg, 1e-4f)) badS.Add($"{c.name} pitchRange {G(c, "pitchRange")}");
                            if (ap == null || ap.gameObject != c.gameObject || !Near((float)G(ap, "wingArea"), 2.0f, 1e-4f) || Convert.ToInt32(G(ap, "airfoil")) != 1 || !Near(ap.mass, GameMass(c.name, 45f), 0.01f))
                                badS.Add($"{c.name} part");
                            if (c.GetComponent<MeshRenderer>() != null || c.GetComponent<MeshCollider>() == null) badS.Add($"{c.name} renderer / collider");
                            if (vm == null || vm.name != c.name + "_hinge" || vm.transform.Find(c.name + "_visible") == null || ap == null || (G(ap, "liftNormal") as Transform) != vm.transform)
                                badS.Add($"{c.name} hinge / visible / liftNormal");
                            else
                            {
                                var piv = B2U(contract["fi44"]["stab"][sd]["pivot"]);
                                var d = inst.transform.InverseTransformPoint(vm.transform.position) - piv;
                                if (d.magnitude > 0.002f || Quaternion.Angle(vm.transform.localRotation, Quaternion.identity) > 0.01f) badS.Add($"{c.name} hinge off the pivot by {d.magnitude * 1000:F1} mm");
                                var mc = c.GetComponent<MeshCollider>(); var vr = vm.transform.Find(c.name + "_visible").GetComponent<MeshRenderer>();
                                var cb = mc != null && mc.sharedMesh != null ? c.transform.TransformPoint(mc.sharedMesh.bounds.center) : Vector3.positiveInfinity;
                                float cOff = vr != null ? (cb - vr.bounds.center).magnitude : 99f;
                                if (!(cOff < 0.03f)) badS.Add($"{c.name} collider centre {cOff:F3} m from the visible stab");   // R0 art defect (collider source 0.85 m off), fixed in R1
                                detS.Add($"{c.name} pivot {inst.transform.InverseTransformPoint(vm.transform.position).ToString("F3")}, collider-visible {cOff * 1000:F0} mm");
                            }
                        }
                        var elevLeft = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("elevator_") || t.name.StartsWith("shroud_elevator")).Select(t => t.name).ToList();
                        if (elevLeft.Count > 0) badS.Add("elevator objects: " + string.Join(",", elevLeft));
                        R($"R1 all-moving tailplane: stab_L / R = one AeroPart each (45 kg, 2.0 m^2, tail airfoil, own renderer removed, convex collider), a stock ControlSurface +-{StabThrowDeg} deg turning stab_X_hinge (= liftNormal) at the 25 % MAC pivot of the art contract (< 2 mm) with stab_X_visible on it; no elevator object left",
                            badS.Count == 0, badS.Count == 0 ? string.Join("; ", detS) : string.Join("; ", badS));
                    }
