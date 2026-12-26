        // ================================================================== FI-44 R0 weapons (docs/fi44_design.md 5; unity/gen_fi44build.py section)
        // One nose hardpoint with two pack mounts (the stock gun-pod mechanism, Hardpoint.SpawnMount: the mount prefab's Guns register on spawn),
        // two fuselage stations (FI-44 only, outboard of the Me 262 +-0.27 m bomb stations: design 0.1 #3) and the two wing stations at the
        // r8h R4M hardpoints, all with stock stores by jsonKey; a PLACEHOLDER 12-rail IRM-S1 rack (12 stock launchers, art in R2). No hook in R0
        // (the r8h model has no hook arm or recess: R1 / R4). Pack meshes are R2: the R0 packs are guns + muzzle effects only.
        // R1 (2026-12-13, art into the build): the hardpoints are the FI-44 model's empties (gunpack_hardpoint, wing_hardpoint_L / R); the 30 mm
        // pack carries the model's pack30_barrels and fires from muzzle30_*; the 57 mm pack carries the stock 57 mm barrel (the stock pod's 'recoil'
        // object at the model's pack57_recoil = the stock pod root), the pack57_collar and a copy of the port plugs, and fires from muzzle57 through
        // BulletOrigin (the muzzle-ahead-of-hull law the 30 mm guns use); port_plugs = Hardpoint.Plug (shown with the slot empty, DEC Hardpoint.cs
        // 202-228). The rack = the model's irm_rack_L + 12 stock IRM-S1 missiles (the IRMS1_triple 'missile1' object: SAM_IR1 mesh + MountedMissile)
        // at the irm_rail points; no stock launcher mesh, no toe-in. Mount prefabs are saved after the generated-mesh bank (SaveFI44Mounts).
        public const int Pack30Guns = 4, Pack30Rounds = 90, Pack57Rounds = 50;     // 4 x 90 = 360 (design 0.1 #2: the label reads the first gun)
        public const float Pack30Rate = 750f;                                       // per gun: 4 x 750 = the stock rotary pod's 3,000 rpm
        // design risk 3 fallback, taken in R0: the pack frame and feeds (PackFrameKg) stay in fus_nose (spec fus_nose 300 + 150 = 450), only the guns
        // and rounds leave with the pack, so "Empty" moves the CoM ~7 % MAC instead of ~10 % (gen_fi44build.py COM search; CHECK CoM row)
        public const float PackFrameKg = 150f, Pack30EmptyKg = 44f, Pack57EmptyKg = 50f;
        public const float PackDrag = 0.02f, PackRCS = 0.005f;
        public const float FusStationX = 0.55f;                                     // |x| of the FI-44 fuselage stations (Me 262: 0.27); y = belly skin below
        public static readonly string[] FusOptions = { "AAM3_double", "AGM1_triple", "RocketPod1_single", "bomb_500_single", "bomb_250_glide_single", "bomb_125_double" };
        public const string NukeOption = "nuclearBomb1_external";                   // left station only (design 5.1)
        public static readonly string[] WingStock = { "AAM3_single", "bomb_glide1_double" };
        public const int RackRails = 12, RackCols = 6, RackRows = 2;                // D1: 12 stock IRM-S1 per wing, two tiers of six (placeholder layout)
        public const float RackColPitch = 0.142f, RackRowPitch = 0.234f;            // the stock IRMS1_triple launcher spacing (0.0716 + 0.0703 across, 0.234 down)
        public const float RackEmptyKg = 30f, RackDrag = 0.20f, RackEmptyDrag = 0.08f, RackRCS = 0.03f, RackEmptyRCS = 0.01f;
        public const float StabThrowDeg = 13f;                                      // R1 all-moving tailplane travel +-13 deg (design 2.3)
        static readonly List<(GameObject go, string path, WeaponMount m)> pendingMounts = new List<(GameObject, string, WeaponMount)>();
        static float rackSymErrMm = float.NaN, rackRollDeg = float.NaN;
        static readonly List<string> r1ArtLog = new List<string>();
        public static readonly string[] PresetNames = { "Pulk", "Pulkzerstoerer", "Sturmvogel", "New Sun" };   // R6 checks the umlaut glyph
        static WeaponMount pack30, pack57, rack12;
        static HardpointSet setPack, setFusL, setFusR, setWing;
        static readonly List<string> fusStationLog = new List<string>();
        public static string Own(string n) => n.Replace("me262_", "fi44_");

        static void Weapons()
        {
            sets.Clear(); fusStationLog.Clear(); pack30 = pack57 = rack12 = null; setPack = setFusL = setFusR = setWing = null; pendingMounts.Clear(); r1ArtLog.Clear();
            var nose = parts["fus_nose"];
            // ---- gun pack slot (R1): the model's gunpack_hardpoint on fus_nose; both packs hang from it
            var ports = new[] { "UL", "UR", "LL", "LR" }.Select(g => Find("muzzle30_" + g)).ToArray();
            var hpGO = Find("gunpack_hardpoint").gameObject;
            var plugs = Find("port_plugs");
            plugs.SetParent(hpGO.transform, true);            // stays on the aircraft: Hardpoint.Plug
            var info30 = Asset<WeaponInfo>("MonoBehaviour/Gun30mm_Rotary_PLACEHOLDER.asset");
            var label30 = Object.Instantiate(info30); label30.name = "FI44_pack30_label";
            label30.weaponName = "30mm Cannon x4";   // WeaponMount.Initialize writes "<mount.info.weaponName> (<first gun full ammo> rounds)", then takes the gun's own info
            AssetDatabase.CreateAsset(label30, $"{Folder}/FI44_pack30_label.asset");
            pack30 = BuildPack("FI44_pack_30x4", "gun_30mm_rotary_pod", hpGO.transform,
                ports.Select(p => (p.name.Replace("muzzle30_", ""), p.position, root.transform.rotation)).ToArray(), Pack30Rounds, Pack30Rate, Pack30EmptyKg, label30,
                g => Find("pack30_barrels").SetParent(g.transform, true));
            var info57 = Asset<WeaponInfo>("MonoBehaviour/Gun57mm_Pod_PLACEHOLDER.asset");
            var rate57 = (float)G(tpl["gun_57mm_pod"].GetComponentInChildren<Gun>(true), "fireRate");
            pack57 = BuildPack("FI44_pack_57", "gun_57mm_pod", hpGO.transform, new[] { ("C", Find("muzzle57").position, root.transform.rotation) }, Pack57Rounds, rate57, Pack57EmptyKg, info57,
                g => Pack57Art(g, plugs));
            var hpPack = HP(hpGO.transform, nose);
            hpPack.Plug = plugs.GetComponent<MeshRenderer>();
            setPack = Set("Gun Pack", new[] { pack30, pack57 }, hpPack);

            // ---- fuselage stations: the Me 262 bomb station (fore / aft, me262_stores.json, read only) moved out to |x| FusStationX, hung on the belly skin
            var st = Stores()["stations"]["bomb_L"]["unity"].Select(x => (float)x).ToArray();
            var belly = root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null && m.gameObject.layer != 3 && (m.name == "root" || m.name == "fus_nose")).ToList();
            var fusHps = new List<Hardpoint>();
            foreach (var sx in new[] { -1f, 1f })
            {
                var probe = root.transform.TransformPoint(new Vector3(sx * FusStationX, st[1] - 3f, st[2]));
                float y = BellyHitY(belly, probe, out string hitOn);
                var local = new Vector3(sx * FusStationX, float.IsNaN(y) ? st[1] : root.transform.InverseTransformPoint(new Vector3(probe.x, y, probe.z)).y, st[2]);
                var go = NewGO("fus_hardpoint_" + (sx < 0 ? "L" : "R"), parts["FI44"].transform, root.transform.TransformPoint(local), root.transform.rotation);
                fusStationLog.Add($"{go.name} at {local.ToString("F3")} ({(float.IsNaN(y) ? "NO SKIN HIT: Me 262 station height" : "on " + hitOn + " skin")})");
                fusHps.Add(HP(go.transform, parts["FI44"]));
            }
            var fusOpts = FusOptions.Select(Mount).ToList();
            setFusL = Set("Fuselage L", fusOpts.Concat(new[] { Mount(NukeOption) }), fusHps[0]);
            setFusR = Set("Fuselage R", fusOpts, fusHps[1]);

            // ---- wing pylons (R1): the model's wing_hardpoint_L / R (the r8h R4M points), rolled to the local wing underside (one prefab serves both
            // wings: SpawnMount does not mirror, DEC Hardpoint.cs:97), one mirrored set
            rack12 = BuildRack12();
            setWing = Set("Wing Pylons", new[] { rack12 }.Concat(WingStock.Select(Mount)), HP(Find("wing_hardpoint_L"), parts["wing_outer_L"]), HP(Find("wing_hardpoint_R"), parts["wing_outer_R"]));
            CleanDamageRenderers();

            var all = sets.SelectMany(x => x.hardpoints).OrderByDescending(h => h.transform.position.x).ThenByDescending(h => h.transform.position.z).ToList();
            for (int i = 0; i < all.Count; i++) all[i].HardpointIndex = i;
            weaponManager.hardpointSets = sets.ToArray();
            S(weaponManager, "aircraft", aircraft);
            L($"FI-44 R0 stations: {string.Join("; ", fusStationLog)}");
            L($"FI-44 R1 art: {string.Join("; ", r1ArtLog)}");
            L($"hardpoint sets: {string.Join(" | ", sets.Select(x => $"{x.name} ({x.hardpoints.Count} hp, {x.weaponOptions.Count - 1} options: {string.Join(", ", x.weaponOptions.Where(o => o != null).Select(o => o.jsonKey))})"))}");
        }

        // lowest skin point above 'probe' (a vertical ray up through the given render meshes, world space); NaN = no hit
        public static float BellyHitY(List<MeshFilter> mfs, Vector3 probe, out string hitOn)
        {
            float best = float.NaN; hitOn = "none";
            foreach (var mf in mfs)
            {
                var m = mf.sharedMesh; var v = m.vertices; var t = m.triangles; var M = mf.transform.localToWorldMatrix;
                var w = v.Select(p => M.MultiplyPoint3x4(p)).ToArray();
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 a = w[t[i]], b = w[t[i + 1]], c = w[t[i + 2]];
                    // 2-D point-in-triangle in the x / z plane, then the plane height at the probe
                    float d = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z);
                    if (Mathf.Abs(d) < 1e-9f) continue;
                    float l1 = ((b.z - c.z) * (probe.x - c.x) + (c.x - b.x) * (probe.z - c.z)) / d;
                    float l2 = ((c.z - a.z) * (probe.x - c.x) + (a.x - c.x) * (probe.z - c.z)) / d;
                    float l3 = 1f - l1 - l2;
                    if (l1 < 0f || l2 < 0f || l3 < 0f) continue;
                    float y = l1 * a.y + l2 * b.y + l3 * c.y;
                    if (y < probe.y) continue;
                    if (float.IsNaN(best) || y < best) { best = y; hitOn = mf.name; }
                }
            }
            return best;
        }

        // one pack mount: a prefab with one Gun per muzzle (cloned from the stock pod's Gun: its sound, tracers, impact effects), our muzzle effects at
        // each port (stock emitter pose, plain billboards: the Me 262 R3 cockpit-glow fix), bullet origins outside our own hull (MuzzlesAheadOfHull law)
        static WeaponMount BuildPack(string key, string stock, Transform hp, (string name, Vector3 pos, Quaternion rot)[] muzzles, int rounds, float rate, float emptyKg, WeaponInfo labelInfo, Action<GameObject> art = null)
        {
            var go = NewGO(key + "_mount", hp, hp.position, hp.rotation);
            art?.Invoke(go);                                   // R1: the pack's own meshes (in place, aircraft pose) before the muzzles are cast
            var tg = tpl[stock].GetComponentInChildren<Gun>(true);
            if (tg == null) throw new Exception(stock + " template has no Gun");
            var fx = new List<ParticleSystem>();
            foreach (var (n, p, r) in muzzles)
            {
                var port = NewGO("port_" + n, go.transform, p, r);
                var origin = BulletOrigin(port.transform);
                var g = NewGO("gun_" + n, go.transform, p - (r * Vector3.forward) * 0.6f, r);
                foreach (var a in tg.GetComponents<AudioSource>()) CloneComp(a, g);
                var gun = CloneComp(tg, g);
                gun.attachedUnit = null;                       // set by Gun.AttachToHardpoint at spawn
                S(gun, "magazineCapacity", rounds); S(gun, "magazines", 0); S(gun, "startLoaded", true); S(gun, "fireRate", rate);
                S(gun, "muzzles", new[] { origin }); S(gun, "recoilTransform", null); S(gun, "spinTransform", null);
                S(gun, "spinRate", 0f);                        // Gun.Fire spins spinTransform when spinRate > 0: no barrel object in R0 -> 0 (else a null reference per burst)
                // Gun.ShotSound: one AudioSource plays fireSounds[random] (empty list = exception, 0 rounds leave: A6M2 r6); two play fireStart + the fireSustained loop
                var srcs = g.GetComponents<AudioSource>();
                var fsnd = (AudioClip[])G(gun, "fireSounds");
                if (srcs.Length == 0 || (srcs.Length < 2 && (fsnd == null || fsnd.Length == 0)) || (srcs.Length >= 2 && (G(gun, "fireSustained") as AudioClip) == null))
                    throw new Exception($"{stock} Gun sound set-up would stop the gun firing ({srcs.Length} sources, {fsnd?.Length ?? 0} fireSounds)");
                var ps = CopyMuzzleParticles(tg, port.transform);
                foreach (var q in ps)
                {
                    ourParticles.Remove(q); fx.Add(q);         // the pack's own SetGlobalParticles, not the aircraft's
                    var pr = q.GetComponent<ParticleSystemRenderer>();
                    if (!q.name.EndsWith("_ejection")) { pr.renderMode = ParticleSystemRenderMode.Billboard; pr.velocityScale = 0f; pr.cameraVelocityScale = 0f; pr.lengthScale = 1f; }
                    var lights = q.lights; lights.enabled = false;
                }
                S(gun, "muzzleParticles", ps);
            }
            var sgp = go.AddComponent<SetGlobalParticles>(); S(sgp, "systems", fx.ToList());
            go.transform.SetParent(null, false);               // R1: off the aircraft (prefab root = the hardpoint frame), saved after the mesh bank
            var m = Object.Instantiate(Mount(stock)); m.name = key;
            pendingMounts.Add((go, $"{Folder}/{key}_mount.prefab", m));
            m.jsonKey = key; m.prefab = null; m.info = labelInfo; m.ammo = rounds; m.colorable = false;   // Initialize: ammo = the first Gun's full ammo, label "<weaponName> (<ammo> rounds)"
            m.GunAmmo = false; m.GearSafety = false; m.GroundSafety = false;   // guns fire with the gear down (Me 262 MK 108 / stock built-in guns)
            m.emptyMass = emptyKg; m.mass = emptyKg + rounds * muzzles.Length * tg.info.massPerRound;   // in game: emptyMass + each Gun.AttachToHardpoint ammo x massPerRound
            m.drag = PackDrag; m.emptyDrag = PackDrag; m.RCS = PackRCS; m.emptyRCS = PackRCS;
            AssetDatabase.CreateAsset(m, $"{Folder}/{key}.asset");
            L($"pack {key}: {muzzles.Length} x {stock} Gun, {rounds} rounds each at {rate} rpm, empty {emptyKg} kg, label info {labelInfo.name} '{labelInfo.weaponName}', origins ahead of the hull");
            return m;
        }

        // R1 57 mm pack art: the stock 57 mm barrel (the stock pod's 'recoil' object, renderers only) at the model's pack57_recoil (= the stock pod root
        // in the aircraft frame, so the barrel tip reaches muzzle57), the model's pack57_collar, and a copy of the port plugs (the 57 mm pack does not
        // use the 30 mm ports; the aircraft's own plugs hide while any pack is loaded). Plugs + collar are airframe paint: ColorableMount skinnable.
        static void Pack57Art(GameObject g, Transform plugs)
        {
            var rec = tpl["gun_57mm_pod"].GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "recoil") ?? throw new Exception("gun_57mm_pod has no 'recoil' object");
            var pod = tpl["gun_57mm_pod"].transform;
            var b = Object.Instantiate(rec.gameObject, g.transform, false); b.name = "barrel57"; b.SetActive(true);
            foreach (var c in b.GetComponentsInChildren<Component>(true).Reverse())
                if (!(c is Transform || c is MeshFilter || c is MeshRenderer || c is LODGroup)) Object.DestroyImmediate(c);
            var origin = Find("pack57_recoil");
            // the stock pose of 'recoil' relative to its pod root, re-rooted at pack57_recoil (aircraft axes)
            var relP = pod.InverseTransformPoint(rec.position); var relR = Quaternion.Inverse(pod.rotation) * rec.rotation;
            b.transform.SetPositionAndRotation(origin.position + root.transform.rotation * relP, root.transform.rotation * relR);
            foreach (var t in b.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 14;
            Find("pack57_collar").SetParent(g.transform, true);
            var pc = Object.Instantiate(plugs.gameObject, g.transform, true); pc.name = "port_plugs_57";
            var cm = g.AddComponent<ColorableMount>();
            var skin = g.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == mats["paint"]).Cast<Renderer>().ToArray();
            S(cm, "colorableRenderers", new Renderer[0]); S(cm, "skinnableRenderers", skin);
            var br = b.GetComponentsInChildren<MeshRenderer>(true);
            var bb = br.Length > 0 ? br[0].bounds : new Bounds(); foreach (var r in br) bb.Encapsulate(r.bounds);
            var tipErr = root.transform.InverseTransformPoint(new Vector3(bb.center.x, bb.center.y, bb.max.z)) - root.transform.InverseTransformPoint(Find("muzzle57").position);
            r1ArtLog.Add($"57 mm barrel {string.Join(",", br.Select(r => r.GetComponent<MeshFilter>()?.sharedMesh?.name))} rel {relP.ToString("F3")}, tip - muzzle57 {tipErr.ToString("F3")}; skinnable {skin.Length}");
        }

        // R1 12-rail IRM-S1 rack (D1): the model's irm_rack_L mesh + 12 stock IRM-S1 missiles at the model's irm_rail_L points. The prefab root is the
        // left hardpoint frame (rolled to the wing underside); the same prefab on the right hardpoint is the mirror image because the rack is
        // symmetric about its hardpoint (checked: rackSymErrMm). WeaponMount.Initialize counts the 12 Weapon children: "IRM-S1 x12".
        static WeaponMount BuildRack12()
        {
            var t = tpl["IRMS1_triple"];
            var mis1 = t.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "missile1") ?? throw new Exception("IRMS1_triple has no missile1");
            var fj = (Newtonsoft.Json.Linq.JObject)contract["fi44"]["rack"]["L"];
            float slope = (float)fj["wing_low_fit"]["slope_per_m"];
            rackRollDeg = Mathf.Atan(slope) * Mathf.Rad2Deg;
            var hps = new Dictionary<string, Transform>();
            foreach (var sd in new[] { "L", "R" })
            {
                var hp = Find("wing_hardpoint_" + sd); float side = sd == "L" ? -1f : 1f;
                hp.rotation = root.transform.rotation * Quaternion.LookRotation(Vector3.forward, new Vector3(-side * slope, 1f, 0f).normalized);
                hps[sd] = hp;
            }
            // symmetry: the right rack mesh in the right hardpoint frame == the left rack mesh in the left hardpoint frame, mirrored in x
            Vector3[] Local(string sd) { var mf = Find("irm_rack_" + sd).GetComponent<MeshFilter>(); return mf.sharedMesh.vertices.Select(v => hps[sd].InverseTransformPoint(mf.transform.TransformPoint(v))).ToArray(); }
            var vl = Local("L"); var vr = Local("R");
            Bounds Bd(IEnumerable<Vector3> ps) { var b = new Bounds(ps.First(), Vector3.zero); foreach (var p in ps) b.Encapsulate(p); return b; }
            var bl = Bd(vl); var br = Bd(vr.Select(v => new Vector3(-v.x, v.y, v.z)));
            rackSymErrMm = 1000f * Mathf.Max((bl.min - br.min).magnitude, (bl.max - br.max).magnitude, Mathf.Abs(bl.center.x) * 2f);
            var go = NewGO("FI44_irms1_x12_rack", hps["L"], hps["L"].position, hps["L"].rotation);
            Find("irm_rack_L").SetParent(go.transform, true);
            Object.DestroyImmediate(Find("irm_rack_R").gameObject);
            for (int i = 1; i <= RackRails; i++)
            {
                var rail = Find($"irm_rail_L_{i:00}");
                var mo = Object.Instantiate(mis1.gameObject, go.transform, false); mo.name = $"missile{i}"; mo.SetActive(true);
                mo.transform.SetPositionAndRotation(rail.position, hps["L"].rotation);      // level in the rack frame, no toe-in
                foreach (var comp in mo.GetComponentsInChildren<Component>(true)) if (comp != null) Remap(comp);
                foreach (var x in mo.GetComponentsInChildren<Transform>(true)) x.gameObject.layer = 14;
            }
            foreach (var sd in new[] { "L", "R" })
                for (int i = 1; i <= RackRails; i++) Object.DestroyImmediate(Find($"irm_rail_{sd}_{i:00}").gameObject);
            var cm = go.AddComponent<ColorableMount>();
            S(cm, "colorableRenderers", new Renderer[0]);
            S(cm, "skinnableRenderers", go.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == mats["paint"]).Cast<Renderer>().ToArray());
            go.transform.SetParent(null, false);
            var m = Object.Instantiate(Mount("IRMS1_triple")); m.name = "FI44_irms1_x12";
            m.jsonKey = "FI44_irms1_x12"; m.prefab = null; m.ammo = RackRails; m.mountName = "IRM-S1 x12";
            pendingMounts.Add((go, $"{Folder}/FI44_irms1_x12_rack.prefab", m));
            m.emptyMass = RackEmptyKg; m.drag = RackDrag; m.emptyDrag = RackEmptyDrag; m.RCS = RackRCS; m.emptyRCS = RackEmptyRCS;
            var mis = m.info != null && m.info.weaponPrefab != null ? m.info.weaponPrefab.GetComponent<Missile>() : null;
            if (mis == null || mis.definition == null) throw new Exception("IRMS1_triple info has no missile definition");
            m.mass = RackEmptyKg + RackRails * mis.definition.mass;      // WeaponMount.Initialize: emptyMass + massPerRound (= definition.mass) x the 12 Weapon children
            AssetDatabase.CreateAsset(m, $"{Folder}/FI44_irms1_x12.asset");
            r1ArtLog.Add($"wing hardpoints rolled {rackRollDeg:F2} deg (slope {slope}), rack symmetry {rackSymErrMm:F1} mm");
            L($"rack FI44_irms1_x12 (R1 art): irm_rack_L + {RackRails} stock IRM-S1 missiles at the irm_rail points, info {m.info?.name}, mass {m.mass:F0} kg, drag {RackDrag}");
            return m;
        }

        // R1: the mount prefabs reference meshes of the generated bank, so they are saved after it (SaveEverything)
        static void SaveFI44Mounts()
        {
            foreach (var (go, path, m) in pendingMounts)
            {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.8): pin the new stock fields (gun concrete effect, fuses) before each mount prefab save
                { var pl = new List<string>(); Port035.PinOldBehaviour(go, null, pl); foreach (var x in pl) L(Path.GetFileNameWithoutExtension(path) + " " + x); }
#endif
                var pf = PrefabUtility.SaveAsPrefabAsset(go, path);
                Object.DestroyImmediate(go);
                if (pf == null) throw new Exception(path + " was not saved");
                m.prefab = pf; EditorUtility.SetDirty(m);
            }
            L($"R1 mount prefabs saved after the mesh bank: {string.Join(", ", pendingMounts.Select(x => Path.GetFileName(x.path)))}");
            pendingMounts.Clear();
            AssetDatabase.SaveAssets();
        }

        // R1: renderers that left the aircraft (pack / rack art moved into the mount prefabs, the right rack mesh) leave every part's damage list
        static void CleanDamageRenderers()
        {
            int n = 0;
            foreach (var ap in parts.Values.Where(a => a != null))
            {
                var dm = G(ap, "damageMaterial"); if (dm == null) continue;
                var rs = G(dm, "renderers") as System.Collections.IEnumerable; if (rs == null) continue;
                var all = rs.Cast<Renderer>().ToList();
                var keep = all.Where(r => r != null && r.transform.IsChildOf(root.transform)).ToList();
                n += all.Count - keep.Count;
                S(dm, "renderers", keep);
            }
            r1ArtLog.Add($"{n} moved renderers left the damage lists");
        }

        // loadouts (design 5.5): [0] empty, [1] = Pulk = the player default; four presets, every one enabled for AI spawns (stock rule)
        static void FI44Loadouts(AircraftParameters prm)
        {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): Loadout keeps its mounts in _mounts (Port035.Lo copies them into the saved list)
            NuclearOption.SavedMission.Loadout LO(WeaponMount pk, WeaponMount fl, WeaponMount fr, WeaponMount wg)
                => Port035.Lo(sets.Select(s => s == setPack ? pk : s == setFusL ? fl : s == setFusR ? fr : s == setWing ? wg : null));
#else
            NuclearOption.SavedMission.Loadout LO(WeaponMount pk, WeaponMount fl, WeaponMount fr, WeaponMount wg) => new NuclearOption.SavedMission.Loadout
            { weapons = sets.Select(s => s == setPack ? pk : s == setFusL ? fl : s == setFusR ? fr : s == setWing ? wg : null).ToList() };
#endif
            WeaponMount aam2 = Mount("AAM3_double"), aam1 = Mount("AAM3_single");
            var pulk = LO(pack30, aam2, aam2, rack12);
            var los = new[] { pulk, LO(pack57, aam2, aam2, aam1), LO(pack30, Mount("RocketPod1_single"), Mount("AGM1_triple"), aam1), LO(pack30, Mount(NukeOption), aam2, aam1) };
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[1] (same content: Pulk)
            Port035.SetPlayerDefault(prm, LO(pack30, aam2, aam2, rack12));
#else
            prm.loadouts = new List<NuclearOption.SavedMission.Loadout> { new NuclearOption.SavedMission.Loadout { weapons = Enumerable.Repeat<WeaponMount>(null, sets.Count).ToList() }, LO(pack30, aam2, aam2, rack12) };
#endif
            prm.StandardLoadouts = los.Select((lo, i) => new StandardLoadout { Name = PresetNames[i], loadout = lo, FuelRatio = DefaultFuel }).ToArray();
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
            L($"loadouts: default (DefaultPlayerLoadout) = Pulk; presets {string.Join(" | ", prm.StandardLoadouts.Select(s => s.Name + ": " + string.Join(", ", Port035.W(s.loadout).Select(w => w?.jsonKey ?? "-"))))}");
#else
            L($"loadouts: default [1] = Pulk; presets {string.Join(" | ", prm.StandardLoadouts.Select(s => s.Name + ": " + string.Join(", ", s.loadout.weapons.Select(w => w?.jsonKey ?? "-"))))}");
#endif
        }
