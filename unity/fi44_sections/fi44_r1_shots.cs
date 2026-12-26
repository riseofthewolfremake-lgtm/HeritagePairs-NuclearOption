        // =================================================================== R1 review shots (2026-12-13; unity/gen_fi44_r1.py): the BUILT prefab and mount
        // prefabs rendered in Unity (graphics mode, not -nographics), written to the study folder outside the repo; blender/fi44/compose_fi44_r1.py
        // makes the sheet. Read only: nothing is saved to the project.
        public static void ShotsR1()
        {
            var dir = Environment.GetEnvironmentVariable("FI44_SHOTS") ?? @"C:\Users\User\nuclearoption-ref\study\fi44\r1\unity";
            Directory.CreateDirectory(dir);
            ShaderUtil.allowAsyncCompilation = false;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/FI44.prefab") ?? throw new Exception("FI44.prefab not built");
            var lgo = new GameObject("shot_sun"); var lt = lgo.AddComponent<Light>(); lt.type = LightType.Directional; lt.intensity = 1.2f;
            lgo.transform.rotation = Quaternion.Euler(50f, -35f, 0f);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(0.58f, 0.60f, 0.64f);
            var cgo = new GameObject("shot_cam"); var cam = cgo.AddComponent<Camera>();
            cam.nearClipPlane = 0.02f; cam.farClipPlane = 500f; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.62f, 0.68f, 0.76f);
            GameObject Spawn(string pack, bool rack, string livery)
            {
                var inst = (GameObject)Object.Instantiate(prefab); inst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
                Transform T(string n) => inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
                var hp = T("gunpack_hardpoint");
                if (pack != null)
                {
                    Object.Instantiate(AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/{pack}.asset").prefab, hp);
                    var plug = T("port_plugs")?.GetComponent<MeshRenderer>(); if (plug != null) plug.enabled = false;    // Hardpoint: plug off while a pack is loaded
                }
                if (rack)
                    foreach (var sd in new[] { "L", "R" }) Object.Instantiate(AssetDatabase.LoadAssetAtPath<WeaponMount>($"{Folder}/FI44_irms1_x12.asset").prefab, T("wing_hardpoint_" + sd));
                if (livery != null)
                {   // the livery texture on material[0] of every paint renderer (instance copies, the project asset is not touched)
                    var lt2 = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Folder}/Textures/{Own(livery)}.png");
                    var m = new Material(AssetDatabase.LoadAssetAtPath<Material>($"{Folder}/Materials/FI44_paint.mat") ?? inst.GetComponentsInChildren<MeshRenderer>(true).Select(r => r.sharedMaterials.FirstOrDefault()).First(x => x != null && x.name == "FI44_paint"));
                    if (lt2 != null) { m.SetTexture("_Basecolor", lt2); m.SetTexture("_Livery", lt2); }
                    foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
                        if (r.sharedMaterials.Length > 0 && r.sharedMaterials[0] != null && r.sharedMaterials[0].name.StartsWith("FI44_paint")) { var ms = r.sharedMaterials; ms[0] = m; r.sharedMaterials = ms; }
                }
                return inst;
            }
            void Stab(GameObject inst, float deg)
            {
                foreach (var sd in new[] { "L", "R" })
                {
                    var h = inst.GetComponentsInChildren<Transform>(true).First(t => t.name == "stab_" + sd + "_hinge");
                    h.localRotation = Quaternion.Euler(deg, 0f, 0f);
                }
            }
            var a = Spawn("FI44_pack_30x4", true, null);
            cam.fieldOfView = 30f;
            ShotR1(cam, new Vector3(-2.55f, 2.25f, -7.55f), new Vector3(-0.75f, 1.04f, -5.30f), Path.Combine(dir, "u_tail34.png"));
            Stab(a, -13f); ShotR1(cam, new Vector3(-3.6f, 1.06f, -5.25f), new Vector3(0f, 1.06f, -5.25f), Path.Combine(dir, "u_tail_side_up13.png"));
            Stab(a, 13f); ShotR1(cam, new Vector3(-3.6f, 1.06f, -5.25f), new Vector3(0f, 1.06f, -5.25f), Path.Combine(dir, "u_tail_side_dn13.png"));
            Stab(a, 0f);
            ShotR1(cam, new Vector3(1.05f, 0.55f, 5.55f), new Vector3(0f, 0.28f, 3.75f), Path.Combine(dir, "u_nose_30mm.png"));
            ShotR1(cam, new Vector3(0.75f, -0.55f, 5.35f), new Vector3(0f, -0.05f, 4.05f), Path.Combine(dir, "u_nose_sensor.png"));
            ShotR1(cam, new Vector3(-1.3f, -0.1f, 3.65f), new Vector3(-2.21f, -0.55f, 2.05f), Path.Combine(dir, "u_intake.png"));
            ShotR1(cam, new Vector3(-1.15f, -0.05f, -3.35f), new Vector3(-2.21f, -0.52f, -1.75f), Path.Combine(dir, "u_nozzle.png"));
            ShotR1(cam, new Vector3(-5.2f, -1.15f, 2.7f), new Vector3(-3.28f, -0.25f, 0.1f), Path.Combine(dir, "u_rack34.png"));
            cam.fieldOfView = 24f;
            ShotR1(cam, new Vector3(0f, -0.9f, 14f), new Vector3(0f, -0.35f, 0f), Path.Combine(dir, "u_front.png"));
            Object.DestroyImmediate(a);
            var b = Spawn("FI44_pack_57", false, null);
            cam.fieldOfView = 30f;
            ShotR1(cam, new Vector3(1.35f, 1.15f, 4.75f), new Vector3(0f, 0.45f, 3.6f), Path.Combine(dir, "u_nose_57mm.png"));
            ShotR1(cam, new Vector3(2.6f, 0.9f, 2.0f), new Vector3(0f, 0.45f, 3.0f), Path.Combine(dir, "u_nose_57mm_side.png"));
            Object.DestroyImmediate(b);
            var c = Spawn(null, false, null);
            ShotR1(cam, new Vector3(1.05f, 0.55f, 5.55f), new Vector3(0f, 0.28f, 3.75f), Path.Combine(dir, "u_nose_empty.png"));
            Object.DestroyImmediate(c);
            foreach (var (lv, tag) in new[] { (R0Liveries[0].file, "pala"), (R0Liveries[1].file, "bdf") })
            {
                var d = Spawn("FI44_pack_30x4", true, lv);
                cam.fieldOfView = 28f;
                ShotR1(cam, new Vector3(-9.5f, 3.0f, 6.6f), new Vector3(0f, 0.2f, -0.7f), Path.Combine(dir, $"u_{tag}_side34.png"));
                ShotR1(cam, new Vector3(4.5f, 3.4f, -11.5f), new Vector3(0f, 0.4f, -2.5f), Path.Combine(dir, $"u_{tag}_rear34.png"));
                Object.DestroyImmediate(d);
            }
            Object.DestroyImmediate(cgo); Object.DestroyImmediate(lgo);
            Debug.Log("[B25H] FI44 R1 shots written to " + dir);
        }

        static void ShotR1(Camera cam, Vector3 pos, Vector3 target, string file)
        {
            cam.transform.position = pos; cam.transform.rotation = Quaternion.LookRotation(target - pos, Vector3.up);
            var rt = new RenderTexture(1200, 760, 24, RenderTextureFormat.ARGB32); rt.antiAliasing = 4;
            cam.targetTexture = rt; cam.Render(); cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1200, 760, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1200, 760), 0, 0); tex.Apply();
            File.WriteAllBytes(file, tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            Debug.Log("[B25H] FI44 shot " + file);
        }

