// ME262Cockpit2.cs (2026-12-24, user review "looks like it is made of Lego": the rebuilt Me 262 cockpit, blender/me262/me262_ck2.py).
// SHIP GATE: file named ME262* (left out of the public tree); used by ME262Build.cs only, through whole added lines that end with the marker
// "[ck2 2026-12-24]" (tools/game035_view.py CK2_MARK: without those lines ME262Build.cs is the locked text; unity/gen_fi44build.py drops them, so the
// FI-44 builder never sees this file). On when the model contract says r4.ck2 = true.
//   - one cockpit atlas in the stock cockpit-material form (URP Lit: base / normal / metallic-gloss / occlusion, 4096, the A6M2_ckatlas pattern) and the
//     placard sheet (me262_ck_decals);
//   - a cockpit-view canopy (ckcanopy_fixed / ckcanopy_hood: heavy windscreen frame, hood frames) drawn on the cockpit layer in place of the exterior
//     canopy, as the A6M2 does; ckcanopy_hood is a child of canopy_hood and opens with it; the exterior canopy and armour block are hidden there;
//   - round 2 (user in the game test: dials "look painted on"): one pane per instrument (ck_dial_glass, ME262_dial_glass: the transparent form of
//     ME262_glass_ck with a faint reflection sheet, drawn before the combiner and the canopy glass);
//   - no map screen (stock screen_dummy, as the A6M2).
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace B25HTools
{
    public static class Cockpit2
    {
        public const int AtlasSize = 4096, DialGlassQueue = 2990, HandShadowQueue = 2985;
        public const float DialSmoothness = 0.28f;
        static readonly string[] Maps = { "me262_ck_b", "me262_ck_n", "me262_ck_m", "me262_ck_ao" };
        static readonly string[] CkCanopy = { "ckcanopy_fixed", "ckcanopy_hood" };
        static readonly string[] ExtOnly = { "canopy_windscreen", "canopy_hood", "canopy_rear", "ck_armour_glass", "ck_armour_frame" };

        public static bool On(Newtonsoft.Json.Linq.JObject contract)
        {
            var f = contract?["r4"]?["ck2"];
            return f != null && (bool)f;
        }

        public static void Textures(Newtonsoft.Json.Linq.JObject contract, Dictionary<string, Texture2D> tex, Func<string, string, Texture2D> import, string repoTextures)
        {
            if (!On(contract)) return;
            foreach (var n in Maps.Concat(new[] { "me262_ck_decals", "me262_ck_dglass" }))
            {
                var t = import(Path.Combine(repoTextures, n + ".png"), n); var path = AssetDatabase.GetAssetPath(t);
                var ti = (TextureImporter)AssetImporter.GetAtPath(path);
                if (Maps.Contains(n)) ti.maxTextureSize = AtlasSize;      // 1.2 mm per texel; ImportTex caps at 2048
                ti.anisoLevel = 8; ti.SaveAndReimport();
                tex[n] = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }
        }

        public static void Materials(Newtonsoft.Json.Linq.JObject contract, Shader lit, Dictionary<string, Texture2D> tex, Action<Material, string> save)
        {
            if (!On(contract)) return;
            var ck = new Material(lit) { name = "ME262_ckatlas" };
            ck.SetTexture("_BaseMap", tex["me262_ck_b"]); ck.SetTexture("_MainTex", tex["me262_ck_b"]);
            ck.SetColor("_BaseColor", Color.white); ck.SetColor("_Color", Color.white);
            ck.SetTexture("_BumpMap", tex["me262_ck_n"]); ck.SetFloat("_BumpScale", 1f); ck.EnableKeyword("_NORMALMAP");
            ck.SetTexture("_MetallicGlossMap", tex["me262_ck_m"]); ck.EnableKeyword("_METALLICSPECGLOSSMAP");
            ck.SetFloat("_SmoothnessTextureChannel", 0f); ck.SetFloat("_Metallic", 1f); ck.SetFloat("_Smoothness", 1f); ck.SetFloat("_GlossMapScale", 1f);
            ck.SetTexture("_OcclusionMap", tex["me262_ck_ao"]); ck.SetFloat("_OcclusionStrength", 1f); ck.EnableKeyword("_OCCLUSIONMAP");
            ck.SetFloat("_WorkflowMode", 1f); ck.SetFloat("_Surface", 0f); ck.SetFloat("_Cull", 2f);
            save(ck, "ckatlas");
            var dc = new Material(lit) { name = "ME262_ck_decals" };
            dc.SetTexture("_BaseMap", tex["me262_ck_decals"]); dc.SetTexture("_MainTex", tex["me262_ck_decals"]);
            dc.SetColor("_BaseColor", Color.white); dc.SetColor("_Color", Color.white);
            dc.SetFloat("_Metallic", 0f); dc.SetFloat("_Smoothness", 0.30f); dc.SetFloat("_WorkflowMode", 1f); dc.SetFloat("_Surface", 0f); dc.SetFloat("_Cull", 2f);
            save(dc, "ck_decals");
            // dial glass: the stock transparent Lit of glass_ck; its alpha comes from the sheet (0.02 in the middle, <= 0.25 on the rim arc), so the numerals
            // stay readable. Queue 2990: drawn before the combiner, the armour block and the canopy glass (3000 and up), which are always nearer the eye.
            var disc = AssetDatabase.FindAssets("COIN_propdisc1_PLACEHOLDER t:Material").Select(AssetDatabase.GUIDToAssetPath).Select(AssetDatabase.LoadAssetAtPath<Material>).FirstOrDefault(m => m != null);
            if (disc == null) throw new Exception("ck2: stock transparent material COIN_propdisc1_PLACEHOLDER not found");
            var dg = new Material(disc) { name = "ME262_dial_glass" };
            dg.SetTexture("_BaseMap", tex["me262_ck_dglass"]); dg.SetTexture("_MainTex", tex["me262_ck_dglass"]);
            foreach (var st in new[] { "_BaseMap", "_MainTex" }) { dg.SetTextureScale(st, Vector2.one); dg.SetTextureOffset(st, Vector2.zero); }
            dg.SetColor("_BaseColor", Color.white); dg.SetColor("_Color", Color.white);
            dg.SetFloat("_Smoothness", 0.90f); dg.SetFloat("_Cull", 2f); dg.SetTexture("_OcclusionMap", null); dg.DisableKeyword("_OCCLUSIONMAP");
            dg.SetFloat("_QueueOffset", DialGlassQueue - 3000f);          // the real URP Lit (0.34.6 project) re-derives the queue on save: 3000 + this
            dg.renderQueue = DialGlassQueue;
            save(dg, "dial_glass");
            // round 3 (user: depth still subtle): the soft contact shadow of the hands, right half of the same sheet, black with alpha <= 0.8; matt, same shader keywords as the pane (no new variant), drawn before the panes
            var ds = new Material(dg) { name = "ME262_dial_shadow" };
            ds.SetFloat("_Smoothness", 0f); ds.SetFloat("_Metallic", 0f);
            ds.SetFloat("_QueueOffset", HandShadowQueue - 3000f); ds.renderQueue = HandShadowQueue;
            save(ds, "dial_shadow");
        }

        // the exterior canopy and the exterior armour block get no cockpit-layer copy
        public static void CopyNames(Newtonsoft.Json.Linq.JObject contract, List<string> names)
        {
            if (On(contract)) names.RemoveAll(n => ExtOnly.Contains(n));
        }

        public static void Canopy(Newtonsoft.Json.Linq.JObject contract, Func<string, Transform> find, List<Renderer> cockpitR, List<Renderer> exteriorR,
            Dictionary<string, Material> mats, IEnumerable<List<Renderer>> damageLists)
        {
            if (!On(contract)) return;
            foreach (var n in ExtOnly)
            {
                var r = find(n)?.GetComponent<MeshRenderer>();
                if (r == null) throw new Exception("ck2: exterior canopy piece missing: " + n);
                if (!exteriorR.Contains(r)) exteriorR.Add(r);
            }
            if (!mats.TryGetValue("gauges", out var gg) || gg == null) throw new Exception("ck2: gauges material missing");
            gg.SetFloat("_Smoothness", DialSmoothness); EditorUtility.SetDirty(gg);      // round 3: matt faces and wells; 0.55 laid a sheen over the painted depth
            var pane = find("ck_dial_glass")?.GetComponent<MeshRenderer>();
            if (pane == null) throw new Exception("ck2: ck_dial_glass missing");
            pane.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;       // no shade on the dials it covers
            foreach (var n in CkCanopy)
            {
                var t = find(n); var r = t?.GetComponent<MeshRenderer>();
                if (r == null) throw new Exception("ck2: cockpit-view canopy missing: " + n);
                t.gameObject.layer = 3;
                r.sharedMaterials = r.sharedMaterials.Select(m => m == mats["glass"] ? mats["glass_ck"] : m).ToArray();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.enabled = false;
                cockpitR.Add(r); exteriorR.Remove(r);
                foreach (var l in damageLists) l.Remove(r);
            }
        }

        // ---- CHECK helpers: which contract objects need an "_int" copy; the stand-in for the map-screen row; the paint slots that moved into the atlas
        public static List<string> WantCopies(Newtonsoft.Json.Linq.JObject contract, List<string> want) =>
            On(contract) ? want.Where(n => !CkCanopy.Contains(n) && !ExtOnly.Contains(n)).ToList() : want;

        public static bool TacOk(Newtonsoft.Json.Linq.JObject contract, bool stockRow, Renderer tac, Renderer targetCamScreen, bool inCockpitList) =>
            On(contract) ? tac != null && tac.name == "screen_dummy" && targetCamScreen == tac && !tac.enabled && !inCockpitList : stockRow;

        public static void PaintSlots(Newtonsoft.Json.Linq.JObject contract, Dictionary<string, Material> onPrefab, Dictionary<string, Material> mats)
        {   // the flat ck_* paints are atlas paints now (ME262_ckatlas): the old "R4 materials" row judges the built asset instead of the prefab for them
            if (!On(contract)) return;
            foreach (var k in new[] { "ck_grey", "ck_black", "ck_alu", "ck_leather", "lamp_red_knob", "ck_yellow", "ck_blue", "ck_red" })
                if (mats.TryGetValue(k, out var m) && !onPrefab.ContainsKey(m.name)) onPrefab[m.name] = m;
        }

        public static void Check(Newtonsoft.Json.Linq.JObject contract, GameObject inst, Renderer[] cockR, Renderer[] extR, IEnumerable<IList> damageLists, Action<string, bool, string> R)
        {
            if (!On(contract)) return;
            var all = inst.GetComponentsInChildren<MeshRenderer>(true);
            MeshRenderer Q(string n) => all.FirstOrDefault(r => r.name == n);
            Bounds B(string n) { var r = Q(n); return r != null ? r.bounds : new Bounds(); }
            var bad = new List<string>();
            var cka = all.SelectMany(r => r.sharedMaterials).FirstOrDefault(m => m != null && m.name == "ME262_ckatlas");
            foreach (var (p, n) in new[] { ("_BaseMap", "me262_ck_b"), ("_BumpMap", "me262_ck_n"), ("_MetallicGlossMap", "me262_ck_m"), ("_OcclusionMap", "me262_ck_ao") })
            {
                var t = cka != null ? cka.GetTexture(p) : null;
                if (t == null || t.name != n || t.width != AtlasSize || t.height != AtlasSize) bad.Add($"{p} {(t != null ? t.name + " " + t.width : "none")}");
            }
            if (cka == null || cka.shader.name != "Universal Render Pipeline/Lit" || !cka.IsKeywordEnabled("_NORMALMAP") || !cka.IsKeywordEnabled("_METALLICSPECGLOSSMAP") || !cka.IsKeywordEnabled("_OCCLUSIONMAP")) bad.Add("ckatlas shader / keywords");
            int tris = 0; var users = new List<string>();
            foreach (var r in all.Where(r => !r.name.EndsWith("_int") && r.sharedMaterials.Contains(cka)))
            {
                var m = r.GetComponent<MeshFilter>().sharedMesh; users.Add(r.name); var uv = new List<Vector2>(); m.GetUVs(0, uv);
                for (int k = 0; k < m.subMeshCount; k++)
                    if (r.sharedMaterials[k] == cka) { var ix = m.GetIndices(k); tris += ix.Length / 3; if (ix.Any(i => i >= uv.Count || uv[i].x < 0f || uv[i].x > 1f || uv[i].y < 0f || uv[i].y > 1f)) bad.Add(r.name + " atlas UV outside 0..1"); }
            }
            foreach (var n in new[] { "ck_tub", "ck_seat", "ck_stick", "ck_throttles", "ck_revi", "ckcanopy_fixed", "ckcanopy_hood" }) if (!users.Contains(n)) bad.Add(n + " not on the atlas");
            var dec = all.SelectMany(r => r.sharedMaterials).FirstOrDefault(m => m != null && m.name == "ME262_ck_decals");
            if (dec == null || dec.GetTexture("_BaseMap")?.name != "me262_ck_decals") bad.Add("placard material");
            var plain = all.Where(r => r.name.StartsWith("ck_") && !r.name.StartsWith("ck_armour") && !r.name.EndsWith("_int")).SelectMany(r => r.sharedMaterials.Select(m => (r.name, m != null ? m.name : "null")))
                .Where(x => new[] { "ME262_ck_grey", "ME262_ck_black", "ME262_ck_alu", "ME262_ck_leather" }.Contains(x.Item2)).ToList();
            if (plain.Count > 0) bad.Add("flat paint left on " + plain[0]);
            R($"CK2 cockpit atlas (user review 2026-12-24): tub, seat, stick, levers, Revi and the cockpit-view canopy on ME262_ckatlas = URP Lit + its own base / normal / metallic-gloss / occlusion maps at {AtlasSize} with the three keywords, UVs in 0..1; placards on ME262_ck_decals; no flat grey / black / aluminium slot left",
                bad.Count == 0 && tris > 20000, bad.Count == 0 ? $"{tris} atlas triangles on {string.Join(", ", users)}" : string.Join("; ", bad.Take(6)));

            var b2 = new List<string>();
            foreach (var n in CkCanopy)
            {
                var r = Q(n);
                if (r == null) { b2.Add(n + " missing"); continue; }
                if (r.gameObject.layer != 3 || r.enabled || r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off || !cockR.Contains(r) || extR.Contains(r)) b2.Add(n + " not cockpit-view only");
                if (!r.sharedMaterials.Any(m => m != null && m.name == "ME262_glass_ck")) b2.Add(n + " has no faint glass");
                if (damageLists.Any(l => l != null && l.Contains(r))) b2.Add(n + " in a damage list");
            }
            foreach (var n in ExtOnly)
            {
                var r = Q(n);
                if (r == null || !extR.Contains(r) || Q(n + "_int") != null) b2.Add(n + " not exterior-view only");
            }
            var hood = Q("ckcanopy_hood");
            if (hood == null || hood.transform.parent == null || hood.transform.parent.name != "canopy_hood" || hood.transform.localPosition.magnitude > 1e-4f || Quaternion.Angle(hood.transform.localRotation, Quaternion.identity) > 0.01f) b2.Add("ckcanopy_hood is not on the hood hinge");
            R("CK2 cockpit-view canopy: ckcanopy_fixed / ckcanopy_hood drawn in the cockpit view only (layer 3, faint glass, no shadow, no damage list), the hood frame a child of canopy_hood (opens with it); exterior canopy and armour block exterior-view only",
                b2.Count == 0, b2.Count == 0 ? $"fixed {B("ckcanopy_fixed").size.ToString("F2")} m, hood {B("ckcanopy_hood").size.ToString("F2")} m" : string.Join("; ", b2.Take(6)));

            var b3 = new List<string>(); var gl = Q("ck_dial_glass"); var gi = Q("ck_dial_glass_int"); var gm = gl != null ? gl.sharedMaterials.FirstOrDefault() : null;
            if (gl == null || gi == null || !cockR.Contains(gi) || gi.gameObject.layer != 3 || gl.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off || gi.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) b3.Add("ck_dial_glass or its cockpit copy missing / wrong layer / casts a shadow");
            if (gm == null || gm.name != "ME262_dial_glass" || gm.GetTexture("_BaseMap")?.name != "me262_ck_dglass" || gm.GetFloat("_Surface") != 1f || gm.GetFloat("_ZWrite") != 0f) b3.Add("dial glass material");
            else foreach (var on in all.SelectMany(r => r.sharedMaterials).Where(m => m != null && (m.name == "ME262_revi_glass" || m.name == "ME262_glass_ck" || m.name == "ME262_armour_glass")).Distinct())
                if (on.renderQueue <= gm.renderQueue) b3.Add($"{on.name} queue {on.renderQueue} is not after the dial glass {gm.renderQueue}");
            R("CK2 dial glass (user 2026-12-24 'dials look painted on'): one pane object with a cockpit-layer copy, transparent, no depth write, no shadow, drawn before combiner, armour block and canopy glass",
                b3.Count == 0, b3.Count == 0 ? $"queue {gm.renderQueue}, {gl.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 96} panes" : string.Join("; ", b3));

            var b4 = new List<string>(); int hands = 0; Material sm = null;
            foreach (var r in all.Where(r => r.name.StartsWith("gauge_") && r.sharedMaterials.Any(m => m != null && m.name == "ME262_dial_shadow")))
            {
                hands++; sm = r.sharedMaterials.First(m => m != null && m.name == "ME262_dial_shadow");
                if (r.sharedMaterials.Length < 2) b4.Add(r.name + " lost its hand material");
            }
            if (hands < 20) b4.Add($"{hands} hands with a shadow");
            if (sm != null && (sm.GetTexture("_BaseMap")?.name != "me262_ck_dglass" || sm.GetFloat("_Surface") != 1f || sm.GetFloat("_ZWrite") != 0f || sm.renderQueue >= DialGlassQueue)) b4.Add($"shadow material, queue {sm.renderQueue}");
            var gf = all.SelectMany(r => r.sharedMaterials).FirstOrDefault(m => m != null && m.name == "ME262_gauges");
            if (gf == null || Mathf.Abs(gf.GetFloat("_Smoothness") - DialSmoothness) > 0.001f) b4.Add($"dial sheet smoothness {(gf != null ? gf.GetFloat("_Smoothness") : -1f)}");
            R("CK2 dial depth (round 3): every hand carries its contact shadow (transparent, no depth write, drawn before the pane) and the dial sheet is matt",
                b4.Count == 0, b4.Count == 0 ? $"{hands} hand renderers, queue {sm.renderQueue}" : string.Join("; ", b4.Take(5)));

            var scr = all.Where(r => r.sharedMaterials.Any(m => m != null && AssetDatabase.GetAssetPath(m).Contains("tacScreenDisplay"))).Select(r => r.name).ToList();
            R("CK2 no modern display: no renderer carries the stock tacScreenDisplay, no tac_screen object; Cockpit.tacScreenRender is the hidden stock dummy (as the A6M2). The 'R4 tac screen' row judges that dummy when the contract says ck2",
                scr.Count == 0 && !inst.GetComponentsInChildren<Transform>(true).Any(t => t.name.StartsWith("tac_screen")) && Q("screen_dummy") != null, scr.Count == 0 ? "none" : string.Join(", ", scr));
        }
    }
}
