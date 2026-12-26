        // =================================================================== FI-44 ENG2 (2026-12-24, unity/gen_fi44_eng2.py): engine atlas material, fan disc
        static readonly string[] Eng2Maps = { "fi44_engine_b", "fi44_engine_n", "fi44_engine_m", "fi44_engine_ao" };

        static void Eng2Textures()
        {
            foreach (var n in Eng2Maps.Append("fi44_fan_b")) tex[n] = ImportTex(Path.Combine(RepoTexturesFI44, n + ".png"), n);
        }

        static void Eng2Materials(Shader lit)
        {   // URP Lit with base / normal / metallic-gloss / occlusion maps (the A6M2_ckatlas material form)
            var m = new Material(lit) { name = "FI44_engine" };
            m.SetTexture("_BaseMap", tex["fi44_engine_b"]); m.SetTexture("_MainTex", tex["fi44_engine_b"]);
            m.SetColor("_BaseColor", Color.white); m.SetColor("_Color", Color.white);
            m.SetTexture("_BumpMap", tex["fi44_engine_n"]); m.SetFloat("_BumpScale", 1f); m.EnableKeyword("_NORMALMAP");
            m.SetTexture("_MetallicGlossMap", tex["fi44_engine_m"]); m.EnableKeyword("_METALLICSPECGLOSSMAP");
            m.SetFloat("_SmoothnessTextureChannel", 0f); m.SetFloat("_Metallic", 1f); m.SetFloat("_Smoothness", 1f); m.SetFloat("_GlossMapScale", 1f);
            m.SetTexture("_OcclusionMap", tex["fi44_engine_ao"]); m.SetFloat("_OcclusionStrength", 1f); m.EnableKeyword("_OCCLUSIONMAP");
            m.SetFloat("_WorkflowMode", 1f); m.SetFloat("_Surface", 0f); m.SetFloat("_Cull", 2f);
            Save(m, "fi44_engine");
            // the two blurred fan layers: copies of the stock propeller-disc material (URP Lit transparent, the glass_ck / prop-disc form), base colour and
            // opacity from fi44_fan_b. The plugin fades them per renderer. Both read the same mesh UVs, scaled and shifted to their half of the sheet.
            foreach (var (key, row, queue) in new[] { ("fi44_fan_blur", 0, 2999), ("fi44_fan_full", 1, 3000) })
            {
                var f = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = key.Replace("fi44_", "FI44_") };
                foreach (var t in new[] { "_BaseMap", "_MainTex" }) { f.SetTexture(t, tex["fi44_fan_b"]); f.SetTextureScale(t, Eng2FanScale); f.SetTextureOffset(t, Eng2FanOffset(row)); }
                f.SetTexture("_OcclusionMap", null); f.DisableKeyword("_OCCLUSIONMAP");
                f.SetColor("_BaseColor", Color.white); f.SetColor("_Color", Color.white);
                f.SetFloat("_Metallic", 0.5f);     // half metal: silver in the dim duct, not a white plate when the sun shines straight in
                f.SetFloat("_Smoothness", 0.36f); f.SetFloat("_Cull", 2f);
                f.SetFloat("_QueueOffset", queue - 3000f); f.renderQueue = queue;      // URP Lit re-derives the queue on save as 3000 + offset (0.34.6 project)
                Save(f, key);
            }
        }

        // the blur mesh for a layer without depth writes (one mesh asset, used by both layers): the disc's inner rim pulled in under the spinner
        // (0.081 -> 0.070 m; the blade roots showed through the 7 mm ring), the spinner skirt behind the disc left out, the disc drawn before the spinner
        static void Eng2LayerMesh(Mesh me, Vector3 scale, string side)
        {
            var v = me.vertices; var tri = me.triangles; var disc = new List<int>(); var spin = new List<int>(); int rim = 0;
            Vector3 P(int i) => Vector3.Scale(v[i], scale);
            float Rad(int i) => new Vector2(P(i).x, P(i).y).magnitude;
            for (int k = 0; k < tri.Length; k += 3)
            {
                int a = tri[k], b = tri[k + 1], c = tri[k + 2];
                if (Mathf.Max(Rad(a), Mathf.Max(Rad(b), Rad(c))) > 0.10f) disc.AddRange(new[] { a, b, c });
                else if (Mathf.Min(P(a).z, Mathf.Min(P(b).z, P(c).z)) > 0.0595f) spin.AddRange(new[] { a, b, c });
            }
            foreach (int i in disc.Distinct())
                if (Rad(i) < 0.0815f) { float f = 0.070f / Rad(i); v[i] = new Vector3(v[i].x * f, v[i].y * f, v[i].z); rim++; }
            if (rim < 64 || disc.Count < 3 * 380 || spin.Count < 3 * 500 || me.subMeshCount != 1) throw new Exception($"ENG2: fan_blur_{side} not as expected (rim {rim}, disc {disc.Count / 3}, spinner {spin.Count / 3} triangles)");
            me.vertices = v; me.triangles = disc.Concat(spin).ToArray(); me.RecalculateBounds();
        }

        // the blurred layers are off in the prefab: only the plugin (FI44Fans.cs) shows them; without the plugin the blades stand still as before.
        // Both sit ahead of the blades' leading edges (they fade in over the turning blades); fan_full_X = fan_blur_X once more, 1 mm further ahead.
        static void Eng2FanBlur()
        {
            foreach (var s in new[] { "L", "R" })
            {
                var t = Find("fan_blur_" + s);
                if (t == null || t.parent == null || t.parent.name != "fan_face_" + s) throw new Exception("ENG2: fan_blur_" + s + " is not a child of fan_face_" + s);
                var r = t.GetComponent<MeshRenderer>(); r.sharedMaterials = new[] { mats["fi44_fan_blur"] };
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                t.localPosition = new Vector3(0f, 0f, Eng2BlurAhead);
                Eng2LayerMesh(t.GetComponent<MeshFilter>().sharedMesh, t.localScale, s);
                t.gameObject.SetActive(false);
                var f = Object.Instantiate(t.gameObject, t.parent); f.name = "fan_full_" + s;
                f.transform.localPosition = new Vector3(0f, 0f, Eng2BlurAhead + 0.001f);
                f.GetComponent<MeshRenderer>().sharedMaterials = new[] { mats["fi44_fan_full"] };
            }
        }

