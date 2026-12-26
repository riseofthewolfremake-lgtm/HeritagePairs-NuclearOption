        // ------------------------------------------------------------------ FI-44 R3 (unity/gen_fi44_r3.py): fitted seat, glass cockpit, jettison
        public const float StickRangeR3 = 9f, ThrottleRangeR3 = 6.5f;                 // FS-12 Cockpit values (the LF-40 R4 pair)
        public const float SeatClearMinR3 = 0.015f;                                  // user decision D3 follow-up: headbox to the closed canopy
        public const float RailLenR3 = 1.5f;                                         // EjectionSeat.cs RAIL_TIME (a length)
        public static readonly Quaternion StockNozzleR3 = new Quaternion(0.11626583f, -0.028804883f, 0.008936672f, 0.9927601f);   // pilotDismounted.prefab nozzle: rail = its up
        // Jettison: stock Canopy pushes along the frame's own up / forward for fireTime 0.2 s (Canopy.cs FixedUpdate). forcePosition is added in WORLD axes,
        // so the stock 0.2 m lever would tumble the canopy forward or aft by compass heading: 0 here (the stock SmallFighter1 value). Both pieces go up
        // and aft, the rear one faster: they part from each other and from the seat, which leaves 0.25 s later up and FORWARD (rail 13 deg)
        public const float HoodMassR3 = 40f, RearMassR3 = 30f, JettisonDelayR3 = 0.25f;
        public static readonly Vector3 HoodForceR3 = new Vector3(0f, 4000f, -1200f), RearForceR3 = new Vector3(0f, 4000f, -2000f), JettisonPointR3 = Vector3.zero;
        // displays: pages of the stock twin-jet screen tacScreen_Multirole1 in its 1024 x 512 render texture (rectangles from the prefab's layout, px,
        // y up). The CI-22 screen the Me 262 uses has a propeller page and engine pages that only find the CI-22's own parts. Rows stack top to bottom
        public static readonly (string display, Rect[] rows)[] PagesR3 = {
            ("map", new[] { new Rect(0f, 128f, 537f, 384f) }),                                                // radar / optical scope; target and landing camera
            ("fuel", new[] { new Rect(541f, 138f, 220f, 240f) }),                                             // fuel, heat signature, throttle, mass, thrust to weight
            ("attitude", new[] { new Rect(818.6f, 14f, 162.8f, 200f) }),                                      // heading, speed, horizon, climb, radar altitude
            ("engines", new[] { new Rect(769f, 389f, 126f, 120f), new Rect(897f, 389f, 126f, 120f) }) };      // thrust + rpm, left above right
        static Mesh seatMeshR3, seatColR3;

        static void R3Materials(Shader lit)
        {
            Save(LitMat(lit, "FI44_ck_grey", new Color(0.16f, 0.17f, 0.175f), 0.1f, 0.4f), "ck_grey");           // LF-40 cockpit values
            Save(LitMat(lit, "FI44_ck_console", new Color(0.075f, 0.078f, 0.082f), 0.1f, 0.3f), "ck_console");
            Save(LitMat(lit, "FI44_ck_panel", new Color(0.060f, 0.062f, 0.064f), 0.1f, 0.3f), "ck_panel");
            Save(LitMat(lit, "FI44_ck_black", new Color(0.030f, 0.030f, 0.032f), 0.10f, 0.22f), "ck_black");
            Save(LitMat(lit, "FI44_ck_yellow", new Color(0.80f, 0.60f, 0.08f), 0.05f, 0.45f), "ck_yellow");
            var sg = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "FI44_sightglass" };   // HUD pane (LF40_sightglass pattern)
            sg.SetTexture("_BaseMap", null); sg.SetTexture("_MainTex", null);
            sg.SetColor("_BaseColor", new Color(0.80f, 0.93f, 0.86f, 0.12f)); sg.SetColor("_Color", new Color(0.80f, 0.93f, 0.86f, 0.12f));
            sg.SetFloat("_Smoothness", 0.95f); sg.SetFloat("_Cull", 0f);
            sg.SetTexture("_OcclusionMap", null); sg.DisableKeyword("_OCCLUSIONMAP");
            Save(sg, "sightglass");
            mats["ck_art"] = Asset<Material>("Material/fighter1_cockpit_interior_PLACEHOLDER.mat");               // referenced, not copied
            mats["ck_seat_stock"] = Asset<Material>("Material/Seats_PLACEHOLDER.mat");
        }

        // the seat meshes leave the model before the render / parts pass: they go on the figure's stock EjectionSeat child
        static void R3TakeSeat()
        {
            Mesh Take(string n)
            {
                var t = Find(n);
                if (Quaternion.Angle(t.rotation, root.transform.rotation) > 0.01f || (t.lossyScale - Vector3.one).magnitude > 1e-3f) throw new Exception($"{n}: axes are not the stock seat frame (rot {t.rotation.eulerAngles}, scale {t.lossyScale})");
                var m = Object.Instantiate(t.GetComponent<MeshFilter>().sharedMesh); m.name = n;
                Object.DestroyImmediate(t.gameObject);
                return m;
            }
            seatMeshR3 = Take("ejection_seat"); seatColR3 = Take("ejection_seat_col");
            if (seatMeshR3.subMeshCount != 1) throw new Exception("ejection_seat: more than one material slot");
            // two-sided like every thin part of ours: from a moved head the single-sided plates of the headbox showed their culled backs (cockpit-view row)
            int one = seatMeshR3.triangles.Length / 3, nv = seatMeshR3.vertexCount;
            var v2 = seatMeshR3.vertices; var n2 = seatMeshR3.normals; var u2 = seatMeshR3.uv; var t2 = seatMeshR3.triangles;
            var two = new Mesh { name = "ejection_seat", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            two.vertices = v2.Concat(v2).ToArray(); two.normals = n2.Concat(n2.Select(x => -x)).ToArray(); two.uv = u2.Concat(u2).ToArray();
            var back = new int[t2.Length]; for (int i = 0; i < t2.Length; i += 3) { back[i] = t2[i] + nv; back[i + 1] = t2[i + 2] + nv; back[i + 2] = t2[i + 1] + nv; }
            two.triangles = t2.Concat(back).ToArray(); two.RecalculateTangents(); two.RecalculateBounds();
            seatMeshR3 = two;
            L($"R3 seat: {one} triangles, two-sided {two.triangles.Length / 3}, collider {seatColR3.vertexCount} vertices");
        }

        static void R3Seat(GameObject fig)
        {
            var t = fig.GetComponentsInChildren<Transform>(true).Single(x => x.name == "EjectionSeat");
            generatedMeshes.Add(seatMeshR3); generatedMeshes.Add(seatColR3);   // here, not first in the list: the first mesh of the bank asset takes the file's name
            t.GetComponent<MeshFilter>().sharedMesh = seatMeshR3;
            t.GetComponent<MeshRenderer>().sharedMaterials = new[] { mats["ck_seat_stock"] };
            var col = t.GetComponent<MeshCollider>(); if (col != null) col.sharedMesh = seatColR3;                // stock: switched off, stays so
            L($"R3 seat on the stock EjectionSeat child at {t.localPosition.ToString("F4")} in the figure, collider {(col != null ? (col.enabled ? "ON" : "off") : "none")}");
        }

        // stock stick / throttle meshes on our empties; display faces rebuilt on the twin-jet pages
        static MeshRenderer R3StockParts()
        {
            foreach (var (n, mesh) in new[] { ("ck_stick", "fighter1_joystick"), ("ck_throttles", "fighter1_throttle") })
            {
                var t = Find(n);
                var mf = t.GetComponent<MeshFilter>(); if (mf == null) mf = t.gameObject.AddComponent<MeshFilter>();   // Unity fake-null: no ?? here
                mf.sharedMesh = Asset<Mesh>($"Mesh/{mesh}_PLACEHOLDER.asset");
                var mr = t.GetComponent<MeshRenderer>(); if (mr == null) mr = t.gameObject.AddComponent<MeshRenderer>();
                mr.sharedMaterials = new[] { Asset<Material>("Material/hotas_PLACEHOLDER.mat") };
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            var st = Find("ck_screen"); var smf = st.GetComponent<MeshFilter>(); var old = smf.sharedMesh.bounds;
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var tc = new List<int>(); var tb = new List<int>();
            void Quad(List<int> tris, Vector3 c, float w, float h, Rect r)
            {   // seen from the pilot (-z side): right = +x, up = +y
                int i = v.Count;
                foreach (var (sx, sy) in new[] { (-1, -1), (1, -1), (1, 1), (-1, 1) })
                {
                    v.Add(c + new Vector3(sx * w / 2f, sy * h / 2f, 0f));
                    uv.Add(new Vector2((sx < 0 ? r.xMin : r.xMax) / 1024f, (sy < 0 ? r.yMin : r.yMax) / 512f));
                }
                tris.AddRange(new[] { i, i + 2, i + 1, i, i + 3, i + 2 });
            }
            foreach (var d in contract["fi44"]["cockpit"]["log"]["displays"])
            {
                var page = PagesR3.Single(p => p.display == (string)d["name"]);
                var c = st.InverseTransformPoint(root.transform.TransformPoint(B2U(d["centre"]))); float W = (float)d["w"], H = (float)d["h"];
                Quad(tb, c, W, H, new Rect(0f, 0f, 1f, 1f));
                float rowH = H / page.rows.Length;
                for (int k = 0; k < page.rows.Length; k++)
                {
                    var r = page.rows[k]; float s = Mathf.Min(W / r.width, rowH / r.height);                     // letterboxed: never stretched
                    Quad(tc, c + new Vector3(0f, H / 2f - rowH * (k + 0.5f), -0.0006f), r.width * s, r.height * s, r);
                }
            }
            var m = new Mesh { name = "ck_screen" };
            m.SetVertices(v); m.SetUVs(0, uv); m.subMeshCount = 2; m.SetTriangles(tc, 0); m.SetTriangles(tb, 1);
            m.RecalculateNormals(); m.RecalculateTangents(); m.RecalculateBounds(); generatedMeshes.Add(m);
            if ((m.bounds.center - old.center).magnitude > 0.002f || (m.bounds.size - old.size).magnitude > 0.003f) throw new Exception($"display faces moved: {old} -> {m.bounds}");
            smf.sharedMesh = m;
            var sr = st.GetComponent<MeshRenderer>();
            sr.sharedMaterials = new[] { Asset<Material>("Material/tacScreenDisplay_PLACEHOLDER.mat"), mats["screen"] };
            sr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            L($"R3 displays: {PagesR3.Length} faces, {tc.Count / 6} page quads of the 1024 x 512 stock screen texture on black");
            return sr;
        }

        // Two slits behind the seat that the Me 262's bucket seat and armour head hid (R3 cockpit-view rows): under the aft hoop of the rear glazing,
        // left and right of the spine (sky), and between the rear bulkhead top and the deck lip (fuel tank, frames). Each is closed by a thin two-sided
        // plate in the plane z, cut to the cross-section of 'src' there and kept 'drop' inside it: nothing changes outside the accepted outline
        static void R3SealPlate(string name, Transform parent, MeshFilter src, float z, float bottom, float drop, float xMax)
        {
            var v = src.sharedMesh.vertices.Select(x => src.transform.TransformPoint(x)).ToArray(); var ix = src.sharedMesh.triangles;
            var seg = new List<(Vector2 a, Vector2 b)>();
            for (int i = 0; i < ix.Length; i += 3)
            {
                var p = new List<Vector2>();
                for (int k = 0; k < 3; k++)
                {
                    Vector3 a = v[ix[i + k]], b = v[ix[i + (k + 1) % 3]]; float da = a.z - z, db = b.z - z;
                    if ((da < 0f) != (db < 0f)) { var q = Vector3.Lerp(a, b, da / (da - db)); p.Add(new Vector2(q.x, q.y)); }
                }
                if (p.Count == 2) seg.Add((p[0], p[1]));
            }
            float Top(float x)
            {
                float y = float.MinValue;
                foreach (var (a, b) in seg)
                    if (x >= Mathf.Min(a.x, b.x) && x <= Mathf.Max(a.x, b.x)) y = Mathf.Max(y, Mathf.Abs(b.x - a.x) < 1e-6f ? Mathf.Max(a.y, b.y) : Mathf.Lerp(a.y, b.y, (x - a.x) / (b.x - a.x)));
                return y - drop;
            }
            const int half = 60; var xs = new List<float>();
            for (int s = 0; s <= half; s++) { float x = xMax * s / half; if (Mathf.Min(Top(x), Top(-x)) < bottom + 0.002f) break; xs.Add(x); }
            if (xs.Count < 10) throw new Exception($"{name}: no cross-section at z {z}");
            var line = xs.Skip(1).Reverse().Select(x => -x).Concat(xs).ToList();
            var go = NewGO(name, parent, parent.position, parent.rotation, parent.gameObject.layer);
            Vector3 W(float x, float y) => go.transform.InverseTransformPoint(new Vector3(x, y, z));
            var vs = new List<Vector3>(); var tr = new List<int>(); int n = line.Count;
            for (int side = 0; side < 2; side++)
                foreach (var x in line) { vs.Add(W(x, bottom)); vs.Add(W(x, Top(x))); }
            for (int i = 0; i + 1 < n; i++)
            {
                int a = 2 * i, b = 2 * n + a;
                tr.AddRange(new[] { a, a + 1, a + 2, a + 2, a + 1, a + 3, b, b + 2, b + 1, b + 2, b + 3, b + 1 });
            }
            go.AddComponent<MeshFilter>().sharedMesh = NewMesh(name, vs.ToArray(), tr.ToArray(), vs.Select(_ => Vector2.zero).ToArray());
            go.AddComponent<MeshRenderer>().sharedMaterials = new[] { mats["ck_grey"] };
            L($"R3 {name}: plate at z {z:F3}, |x| <= {xs.Last():F3}, y {bottom:F3} .. {Top(0f):F3} at the middle, {drop * 1000f:F0} mm inside {src.name}");
        }
        static void R3Seals()
        {
            R3SealPlate("canopy_rear_seal", Find("canopy_rear"), Find("canopy_rear").GetComponent<MeshFilter>(), -1.297f, 0.880f, 0.003f, 0.30f);   // leaves with the glazing
            R3SealPlate("ck_aft_plate", Find("ck_tub"), Find("root").GetComponent<MeshFilter>(), -0.868f, 0.655f, 0.004f, 0.46f);
        }

        // the box that flies with a jettisoned piece: inside the piece and lifted off every collider of the aircraft, so it leaves without a kick
        static BoxCollider R3JettisonBox(Transform piece, Transform frame)
        {
            var b = piece.GetComponent<MeshFilter>().sharedMesh.bounds;
            var box = piece.gameObject.AddComponent<BoxCollider>();
            box.size = new Vector3(b.size.x * 0.85f, b.size.y, b.size.z * 0.85f);
            // the push acts at the frame origin: the box (= the body's centre of mass) sits over it, fore / aft and sideways
            var o = piece.InverseTransformPoint(frame.position); box.center = new Vector3(o.x, b.center.y, o.z);
            box.enabled = true; Physics.SyncTransforms(); int it = 0;
            while (GearBoxDeepest(box, out _) > 0f && box.size.y > 0.06f && it++ < 400)
            { box.size -= new Vector3(0f, 0.005f, 0f); box.center += new Vector3(0f, 0.0025f, 0f); Physics.SyncTransforms(); }
            float left = GearBoxDeepest(box, out var who); box.enabled = false;
            L($"R3 jettison box {piece.name}: {box.size.ToString("F3")} at {box.center.ToString("F3")}, overlap with the aircraft {left * 1000f:F0} mm ({who})");
            return box;
        }

        static Canopy R3RearCanopy(AeroPart cp)
        {
            var frame = Find("canopy_rear_eject"); var glass = Find("canopy_rear").GetComponent<MeshRenderer>();
            var c = CloneComp(TplComp<Canopy>("COIN:canopyFrame_F"), frame.gameObject);
            c.ejectionTransform = frame; c.attachedPart = cp; c.mass = RearMassR3; c.ejectionCollider = R3JettisonBox(glass.transform, frame);
            S(c, "ejectionForce", RearForceR3); S(c, "forcePosition", JettisonPointR3); S(c, "fireTime", 0.2f); S(c, "openSpeed", HoodOpenSpeedR5r6d);
            SetSeq(c, "canopyHinges", new object[0]);                                                           // fixed on the ground: only the hood opens
            S(c, "glassRenderers", new Renderer[] { glass });
            return c;
        }

        // triangles of the built prefab in aircraft axes, for the R3 clearance rows
        sealed class SoupR3
        {
            readonly List<Vector3> t = new List<Vector3>(); readonly List<string> who = new List<string>();
            public readonly List<(Vector3 p, string who)> verts = new List<(Vector3, string)>();
            public int Count => who.Count;
            public void Add(GameObject inst, MeshFilter mf, Mesh m = null)
            {
                if (m == null) m = mf.sharedMesh;
                var M = inst.transform.worldToLocalMatrix * mf.transform.localToWorldMatrix;
                var v = m.vertices.Select(x => M.MultiplyPoint3x4(x)).ToArray(); var ix = m.triangles;
                for (int i = 0; i < ix.Length; i += 3) { t.Add(v[ix[i]]); t.Add(v[ix[i + 1]]); t.Add(v[ix[i + 2]]); who.Add(mf.name); }
                foreach (var x in v.Distinct()) verts.Add((x, mf.name));
            }
            public SoupR3 Near(Bounds b)
            {
                var o = new SoupR3();
                for (int i = 0; i < who.Count; i++)
                {
                    var q = new Bounds(t[3 * i], Vector3.zero); q.Encapsulate(t[3 * i + 1]); q.Encapsulate(t[3 * i + 2]);
                    if (!q.Intersects(b)) continue;
                    o.t.Add(t[3 * i]); o.t.Add(t[3 * i + 1]); o.t.Add(t[3 * i + 2]); o.who.Add(who[i]);
                }
                o.verts.AddRange(verts.Where(x => b.Contains(x.p)));
                return o;
            }
            public Bounds Box() { var b = new Bounds(verts[0].p, Vector3.zero); foreach (var x in verts) b.Encapsulate(x.p); return b; }
            static Vector3 Closest(Vector3 p, Vector3 a, Vector3 b, Vector3 c)
            {
                Vector3 ab = b - a, ac = c - a, ap = p - a; float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap); if (d1 <= 0 && d2 <= 0) return a;
                Vector3 bp = p - b; float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp); if (d3 >= 0 && d4 <= d3) return b;
                float vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return a + ab * (d1 / (d1 - d3));
                Vector3 q = p - c; float d5 = Vector3.Dot(ab, q), d6 = Vector3.Dot(ac, q); if (d6 >= 0 && d5 <= d6) return c;
                float vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return a + ac * (d2 / (d2 - d6));
                float va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return b + (c - b) * ((d4 - d3) / (d4 - d3 + d5 - d6));
                float k = 1f / (va + vb + vc); return a + ab * (vb * k) + ac * (vc * k);
            }
            // smallest distance between this soup's vertices and the other's faces (one way; the caller asks both ways)
            public (float d, string a, string b, Vector3 at) Gap(SoupR3 o)
            {
                float best = float.MaxValue; string ba = "", bb = ""; Vector3 at = Vector3.zero;
                foreach (var (p, n) in verts)
                    for (int i = 0; i < o.who.Count; i++)
                    { var d = (Closest(p, o.t[3 * i], o.t[3 * i + 1], o.t[3 * i + 2]) - p).sqrMagnitude; if (d < best) { best = d; ba = n; bb = o.who[i]; at = p; } }
                return (Mathf.Sqrt(best), ba, bb, at);
            }
            // first face of 'o' met by any vertex of this soup moved along d (unit) up to len; nearest per object
            Dictionary<string, float> Sweep(SoupR3 o, Vector3 d, float len)
            {
                var hit = new Dictionary<string, float>();
                foreach (var (p, n) in verts)
                    for (int i = 0; i < o.who.Count; i++)
                    {
                        Vector3 a = o.t[3 * i], e1 = o.t[3 * i + 1] - a, e2 = o.t[3 * i + 2] - a, h = Vector3.Cross(d, e2); float det = Vector3.Dot(e1, h); if (Mathf.Abs(det) < 1e-12f) continue;
                        Vector3 s = p - a; float u = Vector3.Dot(s, h) / det; if (u < 0f || u > 1f) continue;
                        Vector3 q = Vector3.Cross(s, e1); float w = Vector3.Dot(d, q) / det; if (w < 0f || u + w > 1f) continue;
                        float x = Vector3.Dot(e2, q) / det; if (x < 1e-4f || x > len) continue;
                        if (!hit.TryGetValue(o.who[i], out var old) || x < old) hit[o.who[i]] = x;
                    }
                return hit;
            }
            // moved part against fixed part along d, both ways (vertex on face and face on vertex)
            public static Dictionary<string, float> Path(SoupR3 moved, SoupR3 fixedS, Vector3 d, float len)
            {
                var r = moved.Sweep(fixedS, d, len);
                foreach (var g in fixedS.verts.GroupBy(x => x.who))
                {
                    var one = new SoupR3(); one.verts.AddRange(g); var back = one.Sweep(moved, -d, len);
                    if (back.Count == 0) continue; float m = back.Values.Min();
                    if (!r.TryGetValue(g.Key, out var old) || m < old) r[g.Key] = m;
                }
                return r;
            }
        }

