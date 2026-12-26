        // ================================================================== FI-44 R4 carrier round (docs/fi44_design.md 2.4, 8, 13 R4; unity/gen_fi44_r4.py)
        // 1 Hook: the stock TailHook on our own WeaponMount FI44_tailhook (cloned from TailHook_Multirole1, tailHook = true), our visible arm (the
        //   model's `tailhook`, modelled stowed, origin = the pivot, aircraft axes) driven by TailHook.hook like the LF-40 arm (LF40Build
        //   BuildTailHookObject), own HardpointSet "Tail Hook" on hp_tailhook (fus_rear) carried by every preset. TailHook.hinge = the Linecast
        //   origin = the model's tailhook_cast (40 mm over the pivot, inside the fus_rear hull: a convex hull is not hit from inside).
        // 2 Hangars: + FleetCarrier1 hangar_R1..R3 (design 8), after the box fit (stock aircraft listed there are as large or larger) and the lift
        //   backstop clearance (LiftSpawn1911.Backstops, heights included: the FI-44 is a tricycle, its tail stands high over the Hyperion backstop).
        // 3 Struts: the nose strut 310 kN/m / 19 kN s/m (design 8; the arrest slap-down needs it, tools/flightmodel/fi44_hook.py); the mains keep the
        //   game-tested R1e 600 kN/m / 35 kN s/m (stiffer than the design's 560 kN/m start value); offline 4 m/s drop: tools/flightmodel/fi44_drop.py.
        // 4 fus_rear joint: 150,000 kept (>= 1.5 x the arrest peak / 10, the FixedJoint break = value x 10).
        // The numbers below are copied from the offline reports by unity/gen_fi44_r4.py (tools/stub_tests_fi44_r4.py compares them).
        public const string HookKeyR4 = "FI44_tailhook";
        static WeaponMount hookMountR4;
        static HardpointSet setHook;
        static readonly List<string> r4Log = new List<string>();
        public static readonly (string unit, string[] names)[] HangarsR4 = {
            ("hangar_med", new[] { "hangar_med" }), ("revetment1", new[] { "revetment1" }), ("shelter1", new[] { "shelter1" }),
            ("FleetCarrier1", new[] { "hangar_R1", "hangar_R2", "hangar_R3" }) };

        static Vector3 R4V(Newtonsoft.Json.Linq.JToken a) => new Vector3((float)a[0], (float)a[1], (float)a[2]);

        // the hook: our arm on a stock TailHook, saved as the mount prefab after the mesh bank (pendingMounts, SaveFI44Mounts)
        static void R4Hook()
        {
            var hookT = Find("tailhook");
            hookMountR4 = Object.Instantiate(Mount("TailHook_Multirole1")); hookMountR4.name = HookKeyR4;
            hookMountR4.jsonKey = HookKeyR4; hookMountR4.mountName = "Arrestor Hook"; hookMountR4.tailHook = true; hookMountR4.prefab = null;
            AssetDatabase.CreateAsset(hookMountR4, $"{Folder}/{HookKeyR4}.asset");
            var go = BuildTailHookR4(hookT);
            pendingMounts.Add((go, $"{Folder}/{HookKeyR4}_mount.prefab", hookMountR4));
            var hp = Find("hp_tailhook");
            if (hp.parent == null || hp.parent.name != "fus_rear") throw new Exception("hp_tailhook is not under fus_rear");
            setHook = Set("Tail Hook", new[] { hookMountR4 }, HP(hp, parts["fus_rear"]));
            var bay = root.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "hook_bay");
            r4Log.Add($"hook set on {hp.name} (fus_rear), bay {(bay != null ? bay.name + " kept on " + bay.parent.name : "MISSING")}, mount mass {hookMountR4.mass} kg");
            L($"FI-44 R4: {string.Join("; ", r4Log)}");
        }

        static GameObject BuildTailHookR4(Transform hookT)
        {
            var th = contract["tailhook"];
            float len = (float)th["length"], stow = (float)th["stowed_up_deg"], dep = (float)th["deployed_deg"];
            var go = new GameObject(HookKeyR4 + "_mount");
            var hinge = new GameObject("hinge"); hinge.transform.SetParent(go.transform, false);
            var hook = new GameObject("hook"); hook.transform.SetParent(hinge.transform, false);
            var mesh = new GameObject("hook_mesh"); mesh.transform.SetParent(hook.transform, false);
            mesh.transform.localRotation = Quaternion.Euler(-stow, 0, 0);              // the arm is modelled stowed: undo the stowed turn of the hook frame
            mesh.AddComponent<MeshFilter>().sharedMesh = hookT.GetComponent<MeshFilter>().sharedMesh;
            mesh.AddComponent<MeshRenderer>().sharedMaterials = hookT.GetComponent<MeshRenderer>().sharedMaterials;
            var end = new GameObject("hookEnd"); end.transform.SetParent(hook.transform, false); end.transform.localPosition = new Vector3(0, 0, -len);
            var cast = new GameObject("castPoint"); cast.transform.SetParent(end.transform, false);
            cast.transform.localPosition = new Vector3(0, 0, 0.887f * len); cast.transform.localRotation = Quaternion.Euler(180f, 0, 0);   // the stock 1.731 / 1.953 layout
            var t = go.AddComponent<TailHook>();
            EditorUtility.CopySerialized(TplComp<TailHook>("TailHook_Multirole1:TailHook_Multirole1"), t);
            Remap(t);
            var castO = new GameObject("castOrigin"); castO.transform.SetParent(go.transform, false);
            castO.transform.localPosition = R4V(th["cast"]) - R4V(th["pivot"]);       // the model's tailhook_cast, inside the fus_rear hull
            S(t, "hinge", castO.transform); S(t, "hook", hook.transform); S(t, "castPoint", cast.transform); t.hookEnd = end.transform;
            S(t, "stowedAngle", stow); S(t, "deployedAngle", dep);
            hook.transform.localEulerAngles = new Vector3(stow, 0, 0);
            Object.DestroyImmediate(hookT.gameObject);                                  // the arm lives in the mount (one renderer); tailhook_end goes with it
            var castT = root.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "tailhook_cast"); if (castT != null) Object.DestroyImmediate(castT.gameObject);   // its point lives on as castOrigin
            r4Log.Add($"tail hook mount: length {len:F2} m, stowed {stow} deg, deployed {dep} deg, Linecast origin {castO.transform.localPosition.ToString("F3")} from the pivot");
            return go;
        }

        // the stock aircraft the Hyperion lifts already spawn (FleetCarrier1 placeholder prefab: Hangar.availableAircraft), with their size
        public static List<(string hangar, string name, float width, float length)> R4CarrierStock(string[] hangars)
        {
            var res = new List<(string, string, float, float)>();
            var go = AssetDatabase.LoadAssetAtPath<GameObject>($"{DNS}/GameObject/FleetCarrier1_PLACEHOLDER.prefab");
            if (go == null) return res;
            foreach (var h in go.GetComponentsInChildren<Hangar>(true).Where(x => hangars.Contains(x.name)))
                foreach (var d in (G(h, "availableAircraft") as AircraftDefinition[]) ?? new AircraftDefinition[0])
                    if (d != null) res.Add((h.name, d.unitName, d.width, d.length));
            return res;
        }

        // the Hyperion lift backstop (LiftSpawn1911.Backstops, the stock prefab measured at build time) against EVERY solid collider of ours in the
        // spawn pose: anything within MinMargin of the backstop face (or behind it) must stand MinMargin over the backstop's top. Also the plan-view
        // margin of LiftSpawn1911 (reported) and the nose-up tip-back about the main contacts at which the first aft point reaches the top (reported).
        public static (bool ok, string text) R4LiftClear(GameObject inst, Vector3 spawnOffset, Vector3 restRotation, Vector3 mainContact)
        {
            var q = Quaternion.Euler(restRotation);
            Vector3 S0(Vector3 w) => q * inst.transform.InverseTransformPoint(w) + spawnOffset;
            var pts = new List<Vector3>();
            foreach (var c in inst.GetComponentsInChildren<Collider>(true).Where(c => c.enabled && !c.isTrigger && c.gameObject.activeInHierarchy))
            {
                if (c is MeshCollider mc && mc.sharedMesh != null) foreach (var v in mc.sharedMesh.vertices) pts.Add(S0(mc.transform.TransformPoint(v)));
                else if (c is BoxCollider bc)
                    for (int i = 0; i < 8; i++)
                        pts.Add(S0(bc.transform.TransformPoint(bc.center + Vector3.Scale(bc.size * 0.5f, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)))));
                else { var b = c.bounds; pts.Add(S0(b.min)); pts.Add(S0(b.max)); }
            }
            var pv = S0(mainContact);
            var bs = LiftSpawn1911.Backstops().Where(b => b.name.StartsWith("FleetCarrier1/")).ToList();
            var rows = new List<string>(); bool ok = bs.Count >= 1 && pts.Count > 100;
            float m = LiftSpawn1911.MinMargin;
            foreach (var b in bs)
            {
                var aft = pts.Where(p => p.z < b.faceZ + m).ToList();
                float low = aft.Count > 0 ? aft.Min(p => p.y) : float.PositiveInfinity;
                float plan = pts.Min(p => p.z) - b.faceZ;
                float tip = float.NaN;
                for (float a = 0f; a <= 30f; a += 0.25f)
                {
                    float r = a * Mathf.Deg2Rad, cs = Mathf.Cos(r), sn = Mathf.Sin(r);
                    if (pts.Any(p => { float dz = p.z - pv.z, dy = p.y - pv.y; float z2 = pv.z + dz * cs - dy * sn, y2 = pv.y + dy * cs + dz * sn; return z2 < b.faceZ + m && y2 < b.topY; })) { tip = a; break; }
                }
                bool okB = low >= b.topY + m;
                ok &= okB;
                rows.Add($"{b.name}: backstop face z {b.faceZ:F3}, top {b.topY:F2} m; our lowest point within {m:F2} m of / behind the face {low:F3} m (clearance {low - b.topY:F3} m, {aft.Count} points); "
                    + $"plan-view margin {plan:F3} m (reported: the tail overhangs in plan, high above); nose-up tip-back about the mains to touch the top {(float.IsNaN(tip) ? "> 30" : tip.ToString("F2"))} deg");
            }
            return (ok, $"spawnOffset {spawnOffset.ToString("F3")}, restRotation x {restRotation.x:F2}; {pts.Count} collider points; " + string.Join("; ", rows) + $" ({bs.Count} Hyperion backstops)");
        }

