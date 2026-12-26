#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md section 4): the whole file is 0.35-only; its 0.34.6 view is empty
// Port035: shared helpers for the game 0.35 data names and the new stock fields. Every builder calls these ONLY from inside its own
// `#if GAME035` blocks, so the 0.34.6 build (no symbol) compiles exactly the old code. The builders' own helpers (Fld / S / G / CloneComp /
// Remap) are private per builder, so this class takes components as arguments and has its own reflection and SerializedObject code.
// Names of our aircraft are never written here (the file is shared by every aircraft, released or not).
using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using NuclearOption.SavedMission;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace B25HTools
{
    public static class Port035
    {
        /// FamilyBuild.BuildAll prints "[B25H] " + this; tools/build_dev_pack_035.sh requires it (proves GAME035 reached the asmdef assembly).
        public const string BuildMarker = "GAME035 build: game 0.35 data names";
        /// prefix of every AudioSource child that WireAircraftAudio / WireTurbojetAudio / WireAfterburnerSilent create: "audio035_<field>@<donor>"
        public const string AudioPrefix = "audio035_";
        /// lines written by the Wire* helpers (the builder may print them; PinOldBehaviour writes into the list it is given)
        public static readonly List<string> Notes = new List<string>();

        const BindingFlags BF = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        // =================================================================== reflection
        static FieldInfo Fld(Type t, string n)
        {
            for (var x = t; x != null; x = x.BaseType)
            {
                var f = x.GetField(n, BF | BindingFlags.DeclaredOnly);
                if (f != null) return f;
            }
            throw new Exception($"Port035: field {t.Name}.{n} not found");
        }
        static void S(object o, string n, object v) => Fld(o.GetType(), n).SetValue(o, v);
        static object G(object o, string n) => Fld(o.GetType(), n).GetValue(o);
        static string Nm(Object o) => o == null ? "null" : o.name;

        // =================================================================== loadouts (plan 3.1)
        /// One entry per hardpoint set (null = empty set). Builds the runtime mounts AND copies them into the serialized _mounts
        /// (DebugCopyRuntimeToInspector): the runtime list is [NonSerialized], so without the copy the asset would save an empty loadout.
        public static Loadout Lo(IEnumerable<WeaponMount> perSet)
        {
            var lo = new Loadout(perSet.Select(Loadout.Mount.FromWeaponMountSafe).ToList());
            lo.DebugCopyRuntimeToInspector();
            return lo;
        }

        /// The old `Loadout.weapons` view: one WeaponMount (or null) per hardpoint set. A fresh list each call (writing to it changes nothing).
        public static List<WeaponMount> W(Loadout lo) => lo == null ? new List<WeaponMount>() : lo.mounts.Select(m => m.WeaponMount).ToList();

        /// Replaces the old `prm.loadouts = { <empty>, X }` (the game read only index 1).
        public static void SetPlayerDefault(AircraftParameters prm, Loadout lo) => prm.DefaultPlayerLoadout = lo;

        public static Loadout PlayerDefault(AircraftParameters prm) => prm.DefaultPlayerLoadout;

        /// arraySize of "<propertyPath>._mounts" as SAVED in the asset (e.g. "DefaultPlayerLoadout", "StandardLoadouts.Array.data[2].loadout"); -1 if absent.
        public static int SerializedMounts(Object asset, string propertyPath)
        {
            if (asset == null) return -1;
            var p = new SerializedObject(asset).FindProperty(propertyPath + "._mounts");
            return p != null && p.isArray ? p.arraySize : -1;
        }

        /// jsonKey per saved mount ("-" = empty) of "<propertyPath>._mounts"; cargo mounts are reported as "CARGO:<jsonKey>".
        public static List<string> SerializedMountKeys(Object asset, string propertyPath)
        {
            var res = new List<string>();
            if (asset == null) return res;
            var p = new SerializedObject(asset).FindProperty(propertyPath + "._mounts");
            if (p == null || !p.isArray) return res;
            for (int i = 0; i < p.arraySize; i++)
            {
                var wm = p.GetArrayElementAtIndex(i).FindPropertyRelative("WeaponMount")?.objectReferenceValue as WeaponMount;
                res.Add(wm == null ? "-" : (wm.Cargo ? "CARGO:" : "") + wm.jsonKey);
            }
            return res;
        }

        // =================================================================== audio (plan 3.3)
        static readonly string[] AircraftSources = { "distantAudio", "turbineAirAudio", "intakeAirAudio", "intakeAirDistantAudio", "exhaustAirMaxAudio", "exhaustAirMinAudio", "exhaustAirDistantAudio" };
        static readonly string[] AircraftExhaustSources = { "exhaustAirMaxAudio", "exhaustAirMinAudio", "exhaustAirDistantAudio" };

        static string DonorKey(Component donor) => donor == null ? "none" : donor.transform.root.name.Replace("TEMPLATE_", "");

        static AudioSource NewSource(Transform parent, string field, string donorKey, AudioSource donorSrc)
        {
            var go = new GameObject(AudioPrefix + field + "@" + donorKey);
            go.transform.SetParent(parent, false);
            go.layer = parent.gameObject.layer;
            var a = go.AddComponent<AudioSource>();
            if (donorSrc != null) EditorUtility.CopySerialized(donorSrc, a);
            else { a.clip = null; a.playOnAwake = false; a.loop = false; a.volume = 0f; a.spatialBlend = 1f; }   // muted, never plays
            return a;
        }

        /// Fills the seven new Aircraft AudioSource fields with children "audio035_<field>@<donor>" under the aircraft (the three exhaust sources
        /// under exhaustAt when given), each a CopySerialized of the donor aircraft's source (clip, volume, roll-off, mixer group); a donor source
        /// that is null gives a muted clip-less source. Copies useDirectionalAudio, the two turbine-air clips and the three floats from the donor
        /// (donor null: muted sources, useDirectionalAudio false). Sets `nozzles` (null -> empty). Donor fields that share one AudioSource share our copy.
        public static void WireAircraftAudio(Aircraft ac, Aircraft donor, JetNozzle[] nozzles, Transform exhaustAt)
        {
            if (ac == null) throw new ArgumentNullException(nameof(ac));
            var key = DonorKey(donor);
            var made = new Dictionary<AudioSource, AudioSource>();
            int muted = 0;
            foreach (var f in AircraftSources)
            {
                var ds = donor != null ? G(donor, f) as AudioSource : null;
                AudioSource ours;
                if (ds != null && made.TryGetValue(ds, out var prev)) ours = prev;
                else
                {
                    var parent = exhaustAt != null && AircraftExhaustSources.Contains(f) ? exhaustAt : ac.transform;
                    ours = NewSource(parent, f, key, ds);
                    if (ds != null) made[ds] = ours; else muted++;
                }
                S(ac, f, ours);
            }
            if (donor != null)
            {
                foreach (var f in new[] { "useDirectionalAudio", "turbineAirInteriorSound", "turbineAirExteriorSound", "turbineAirBasePitch", "turbineAirPitchRange", "flightSoundVolume" })
                    S(ac, f, G(donor, f));
            }
            else S(ac, "useDirectionalAudio", false);
            S(ac, "nozzles", nozzles ?? new JetNozzle[0]);
            Notes.Add($"0.35 audio: {ac.name} donor {key}: 7 Aircraft sources ({made.Count} copied, {muted} muted), directional {G(ac, "useDirectionalAudio")}, " +
                      $"clips {Nm(G(ac, "turbineAirInteriorSound") as Object)} / {Nm(G(ac, "turbineAirExteriorSound") as Object)}, nozzles {(nozzles ?? new JetNozzle[0]).Length}");
        }

        /// Turbojet 0.35 audio. donorTj set and !silent: clones the donor's turbineSpoolAudio / turbineIntakeAudio as children of host and copies
        /// both spool clips and turbineAudioVolume. silent (boost jets) or no donor: two clip-less sources (playOnAwake false, volume 0), null
        /// spool clips; silent also sets turbineAudioVolume 0 (Turbojet.Animate writes the volume every frame, so a clip would become audible).
        /// basePitch / pitchRange always written (0.35 law: base + (rpmRatio - 0.3) / 0.7 * range; old law rpmRatio * maxPitch == base 0.3 * maxPitch, range 0.7 * maxPitch).
        public static void WireTurbojetAudio(Turbojet tj, Turbojet donorTj, GameObject host, float basePitch = 1f, float pitchRange = 1f, bool silent = false)
        {
            if (tj == null || host == null) throw new ArgumentNullException(tj == null ? nameof(tj) : nameof(host));
            var useDonor = donorTj != null && !silent;
            var key = silent ? "silent" : DonorKey(donorTj);
            foreach (var f in new[] { "turbineSpoolAudio", "turbineIntakeAudio" })
                S(tj, f, NewSource(host.transform, f, key, useDonor ? G(donorTj, f) as AudioSource : null));
            if (useDonor)
            {
                S(tj, "interiorSpoolSound", G(donorTj, "interiorSpoolSound")); S(tj, "exteriorSpoolSound", G(donorTj, "exteriorSpoolSound"));
                S(tj, "turbineAudioVolume", G(donorTj, "turbineAudioVolume"));
            }
            else
            {
                S(tj, "interiorSpoolSound", null); S(tj, "exteriorSpoolSound", null);
                if (silent) S(tj, "turbineAudioVolume", 0f);
            }
            S(tj, "turbineAudioBasePitch", basePitch); S(tj, "turbineAudioPitchRange", pitchRange);
            Notes.Add($"0.35 turbojet audio: {host.name} donor {key}: spool {Nm(G(tj, "interiorSpoolSound") as Object)} / {Nm(G(tj, "exteriorSpoolSound") as Object)}, " +
                      $"volume {G(tj, "turbineAudioVolume")}, pitch base {basePitch} range {pitchRange}");
        }

        /// One JetNozzle Afterburner element (the private nested class, as the builders get it from G(jn, "afterburners")): distantSource = a new
        /// clip-less muted source on host, interior / exterior clips null, afterburnerVolume 0. Afterburner.Run touches distantSource with no
        /// null check BEFORE JetNozzle.Thrust adds the force, so a null here would also remove the boost thrust.
        public static void WireAfterburnerSilent(object afterburnerElement, GameObject host)
        {
            if (afterburnerElement == null || host == null) throw new ArgumentNullException(afterburnerElement == null ? nameof(afterburnerElement) : nameof(host));
            S(afterburnerElement, "distantSource", NewSource(host.transform, "afterburnerDistant", "silent", null));
            S(afterburnerElement, "interiorSound", null); S(afterburnerElement, "exteriorSound", null);
            S(afterburnerElement, "afterburnerVolume", 0f);
            Notes.Add($"0.35 afterburner: {host.name}: distantSource muted, clips null, volume 0");
        }

        /// A disabled MeshRenderer with no mesh (child `name` of parent, given layer, no shadows): a target for a renderer field the stock code
        /// toggles without a null check (CockpitWarningLights.terrainWarningRenderer) that must never show anything.
        public static Renderer HiddenRenderer(Transform parent, string name, int layer)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.layer = layer;
            go.AddComponent<MeshFilter>();
            var r = go.AddComponent<MeshRenderer>();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; r.enabled = false;
            return r;
        }

        // =================================================================== pins (plan 3.2, 3.6 - 3.8)
        public static AnimationCurve FlatCurve() => new AnimationCurve(new Keyframe(0f, 1f, 0f, 0f), new Keyframe(20f, 1f, 0f, 0f));

        /// Sets every new 0.35 field that a stock donor would otherwise carry into our components back to the value that reproduces 0.34.6.
        /// Call right before each aircraft prefab save (root = the aircraft, prm = its AircraftParameters) and each weapon prefab save
        /// (root = the weapon, prm = null). One log line per field with the count. Idempotent.
        public static void PinOldBehaviour(GameObject root, AircraftParameters prm, List<string> log)
        {
            if (root == null) throw new ArgumentNullException(nameof(root));
            void Lg(string s) { log?.Add(s); }
            int n;
            n = 0; foreach (var c in root.GetComponentsInChildren<TurbineEngine>(true)) { S(c, "powerAltitudeCurve", FlatCurve()); n++; }
            if (n > 0) Lg($"0.35 pin: TurbineEngine.powerAltitudeCurve = flat 1.0 (0-20 km) x{n}");
            n = 0; foreach (var c in root.GetComponentsInChildren<LandingGear>(true)) { S(c, "hingeBaseAngles", Vector3.zero); n++; }
            if (n > 0) Lg($"0.35 pin: LandingGear.hingeBaseAngles = 0 (captured from our hinge at Awake) x{n}");
            n = 0; foreach (var c in root.GetComponentsInChildren<HighLiftDevice>(true)) { S(c, "highThrottleLimitPosition", 1f); n++; }
            if (n > 0) Lg($"0.35 pin: HighLiftDevice.highThrottleLimitPosition = 1 x{n}");
            n = 0; foreach (var c in root.GetComponentsInChildren<Turret>(true)) { var f = Fld(c.GetType(), "alignmentType"); f.SetValue(c, Enum.ToObject(f.FieldType, 0)); n++; }
            if (n > 0) Lg($"0.35 pin: Turret.alignmentType = upright x{n}");
            // 2026-12-23 user decision "Follow 0.35 stock": every balance value of our lasers = the live 0.35.3 stock Laser_EW1 (rb_R4.txt): minCharge 50 kJ,
            // nearClip 2 m, fireDamage 40, damageTickRate 0.5 s. Written here, not taken from the 0.35 placeholder (minCharge 0, fireDamage 20: wrong).
            n = 0; foreach (var c in root.GetComponentsInChildren<Laser>(true)) { S(c, "minCharge", LaserMinChargeKJ); S(c, "nearClip", LaserNearClip); n++; }
            if (n > 0) Lg($"0.35 pin: Laser.minCharge = {LaserMinChargeKJ} kJ (charge factor 1 from {LaserMinChargeKJ * 1.2f} kJ, 0 below {LaserMinChargeKJ} kJ: stock Laser_EW1), nearClip = {LaserNearClip} x{n}");
            n = 0; var fdFrom = new List<string>();
            foreach (var c in root.GetComponentsInChildren<Laser>(true)) { fdFrom.Add(Convert.ToString(G(c, "fireDamage"), System.Globalization.CultureInfo.InvariantCulture)); S(c, "fireDamage", LaserFireDamage); n++; }
            if (n > 0) Lg($"0.35 pin: Laser.fireDamage = {LaserFireDamage} (donor value was {string.Join("/", fdFrom.Distinct())}; live 0.35.3 stock Laser_EW1: 40) x{n}");
            // damageTickRate is new in game 0.35.2; an editor that loads an older Assembly-CSharp has no such field and cannot save it (the game then keeps
            // its 0.2 s default): logged here, and the "pinned fields" / "laser fireDamage 40" rows fail, so such a build cannot pass.
            n = 0; int nNoTick = 0;
            foreach (var c in root.GetComponentsInChildren<Laser>(true)) { if (LaserHasTick(c)) { S(c, "damageTickRate", LaserDamageTickRate); n++; } else nNoTick++; }
            if (n > 0) Lg($"0.35 pin: Laser.damageTickRate = {LaserDamageTickRate} s (stock Laser_EW1) x{n}");
            if (nNoTick > 0) Lg($"0.35 pin: Laser.damageTickRate NOT WRITTEN x{nNoTick}: the editor's Laser type has no damageTickRate (Assembly-CSharp older than game 0.35.2 loaded; see tools/build_release_pack_035.sh)");
            // 2026-12-24 RC6 (B1, "Follow 0.35 stock"): considerAirDensity / considerAirCooling = true like the live 0.35.3 stock Laser_EW1 (LogOutput_R5b.log).
            // Both fields are new in game 0.35.2 (absent from the 0.34.6 and 0.35.0 Laser); written only when the editor's Laser type has them, else
            // logged NOT WRITTEN and the "pinned fields" / "laser charge factor" rows fail (as for damageTickRate).
            n = 0; int nNoAir = 0;
            foreach (var c in root.GetComponentsInChildren<Laser>(true)) { if (LaserHasAir(c)) { S(c, "considerAirDensity", LaserConsiderAirDensity); S(c, "considerAirCooling", LaserConsiderAirCooling); n++; } else nNoAir++; }
            if (n > 0) Lg($"0.35 pin: Laser.considerAirDensity = {LaserConsiderAirDensity}, considerAirCooling = {LaserConsiderAirCooling} (stock Laser_EW1) x{n}");
            if (nNoAir > 0) Lg($"0.35 pin: Laser.considerAirDensity / considerAirCooling NOT WRITTEN x{nNoAir}: the editor's Laser type lacks them (Assembly-CSharp older than game 0.35.2 loaded; see tools/build_release_pack_035.sh)");
            n = 0; foreach (var c in root.GetComponentsInChildren<Airbrake>(true)) { S(c, "deployWithReverseThrust", false); n++; }
            if (n > 0) Lg($"0.35 pin: Airbrake.deployWithReverseThrust = false x{n}");
            n = 0; foreach (var c in root.GetComponentsInChildren<Missile>(true)) { PinFuse(c); n++; }
            if (n > 0) Lg($"0.35 pin: Missile.proxyFuse.enabled = false x{n}");
            // 2026-12-23 user decision "Follow 0.35 stock": Missile fire armour and collider material follow the stock donor (no pin; the RC4 D2 / D3 pins
            // to the 0.34.6 values are gone). Logged per weapon; MissileFireRow checks the live 0.35.3 stock pairs and the "Metal" material.
            foreach (var c in root.GetComponentsInChildren<Missile>(true)) Lg(DescribeMissileFire(c));
            int g = 0, gFall = 0, gNone = 0;
            foreach (var c in root.GetComponentsInChildren<Gun>(true))
            {
                g++;
                if (G(c, "impactEffectConcrete") as Object != null) continue;
                var ground = G(c, "impactEffectGround") as GameObject;
                if (ground != null) { S(c, "impactEffectConcrete", ground); gFall++; } else gNone++;
            }
            if (g > 0) Lg($"0.35 pin: Gun.impactEffectConcrete: {g} guns, {g - gFall - gNone} keep the donor's, {gFall} = ground effect, {gNone} without any");
            // 2026-12-19 (0.35 game test 035a, failure 4): Gun.FixedUpdate reads spinTransform.position whenever spinRate > 0 (Gun.cs:759, the
            // same code as 0.34.6 Gun.cs:739). A gun cloned from a spinning stock donor with no spin transform of ours threw a
            // NullReferenceException on every shot (MSB-17 20 mm turrets, 15 in the test), which also skipped the reload / sound code below it.
            // Nothing to spin -> spinRate 0. Guns that have a spin transform keep their value.
            n = 0; foreach (var c in root.GetComponentsInChildren<Gun>(true)) { if ((float)G(c, "spinRate") > 0f && G(c, "spinTransform") as Transform == null) { S(c, "spinRate", 0f); n++; } }
            if (n > 0) Lg($"0.35 pin: Gun.spinRate = 0 where spinTransform is null x{n}");
            n = 0; foreach (var c in root.GetComponentsInChildren<Aircraft>(true)) { c.loadout = new Loadout(); n++; }
            if (n > 0) Lg($"0.35 pin: Aircraft.loadout = empty (the game falls back to DefaultPlayerLoadout) x{n}");
            if (prm != null) { prm.physicalHUDExtras = null; Lg("0.35 pin: AircraftParameters.physicalHUDExtras = null"); }
        }

        static void PinFuse(Missile m)
        {
            var f = Fld(m.GetType(), "proxyFuse");
            var fuse = f.GetValue(m);
            if (fuse == null) { fuse = Activator.CreateInstance(f.FieldType, true); f.SetValue(m, fuse); }
            S(fuse, "enabled", false);
        }

        /// AutopilotPlane.bankLimit (0.35; replaces preventInvertedFlight: true = 135, false = 180). Throws if the field is missing
        /// (the old preventInvertedFlight write was silently skipped when absent).
        public static void SetBankLimit(Component autopilot, float limit)
        {
            if (autopilot == null) throw new ArgumentNullException(nameof(autopilot));
            var so = new SerializedObject(autopilot);
            var p = so.FindProperty("bankLimit");
            if (p == null) throw new Exception($"Port035: {autopilot.GetType().Name}.bankLimit not found");
            p.floatValue = limit;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // =================================================================== check rows
        public class Expect
        {
            public string key;                  // aircraft key, for the row text only
            public float bankLimit;             // 135 bombers (B-25H, B-17G, MSB-17, GA-25X), 180 the others
            public string audioDonor;           // template key of the Aircraft audio donor: "CAS1" (propeller aircraft) or "trainer" (jets)
            public bool jet, boost, cwl;        // jet = Turbojet main engines (spool / intake from a donor); boost = boost Turbojets (silent); cwl = CockpitWarningLights present
            public int jointMax = 19;           // every PartJoint.solverIterations <= this (< 20 keeps the FixedJoint path)
            public string[] defaultLoadoutKeys; // jsonKey per hardpoint set of the designed player default ("-" or null = empty); null = not checked
            public float jetBasePitch = float.NaN, jetPitchRange = float.NaN;   // jets: expected Turbojet base pitch / range (NaN = not checked)
        }

        static (string, bool, string) Row(string key, string name, bool ok, string detail) => ($"{key} 0.35 {name}", ok, detail);

        /// 2026-12-23 laser values (user decision "Follow 0.35 stock", 2026-12-23): our lasers (GA-25X mount, MSB-17 dorsal + ventral) take every
        /// balance value from the LIVE game 0.35.3 stock Laser_EW1 (study rel200rc4_game logs\rb_R4.txt: fireDamage 40, minCharge 50, nearClip 2,
        /// power 120, damageTickRate 0.5; MEASURED), not from the 0.35 Blueprinter placeholder (minCharge 0, fireDamage 20: wrong).
        /// Laser.FixedUpdate (dec 0.35.3 Laser.cs:329) multiplies the power ratio by Mathf.InverseLerp(minCharge, minCharge * 1.2f, chargeKJ):
        /// with 50 kJ the factor is 0 below 50 kJ, rises to 1 at 60 kJ and is 1 above (RC4 measured 1,598-1,600 kJ while firing). With the engines
        /// off the capacitor runs down and the laser stops below 50 kJ, like the game's own laser (tools/stub_tests_200_laser.py models it).
        /// History: RC1 / RC2 pinned 0 (InverseLerp(0, 0, x) = 0: no damage), RC3 / RC4 pinned 0.001 kJ (the 0.34.6 law).
        public const float LaserMinChargeKJ = 50f;

        /// The game's own 0.35.2+ charge factor (the same Unity call as Laser.FixedUpdate).
        public static float LaserChargeFactor(float minCharge, float chargeKJ) => Mathf.InverseLerp(minCharge, minCharge * 1.2f, chargeKJ);

        /// 2026-12-23 Laser.fireDamage (stock Laser_EW1 live 0.35.3: 40; the 0.35 placeholder has 20). Laser.FixedUpdate deals fireDamage x range x
        /// powerRatio x 0.2 per damage tick (dec 0.35.3 Laser.cs:364): 8 per tick at full power and close range.
        public const float LaserFireDamage = 40f;

        /// 2026-12-23 Laser.damageTickRate (new in game 0.35.2, dec 0.35.3 Laser.cs:106 default 0.2, :355 the tick test): stock Laser_EW1 live 0.5 s,
        /// so 40 x 0.2 = 8 fire per hit every 0.5 s (16 per second at full power), the game's own laser. RC4 kept 0.2 s (40 per second).
        public const float LaserDamageTickRate = 0.5f;

        /// 2026-12-23 Laser.nearClip (stock Laser_EW1 live 0.35.3: 2 m): the game's damage line starts nearClip metres out along the beam
        /// (dec 0.35.3 Laser.cs:335). It only shortens the cast, so it cannot add a hit on our own aircraft; LaserGuard197 still casts from the
        /// aperture (0 m) and holds the beam whenever its line crosses our own aircraft. Only a target nearer than 2 m to the aperture is skipped.
        public const float LaserNearClip = 2f;

        /// true when the editor's Laser type has damageTickRate (game 0.35.2+ Assembly-CSharp loaded)
        public static bool LaserHasTick(Laser l)
        {
            for (var x = l.GetType(); x != null; x = x.BaseType) if (x.GetField("damageTickRate", BF | BindingFlags.DeclaredOnly) != null) return true;
            return false;
        }

        /// damageTickRate of a laser, NaN when the editor's Laser type has no such field (then the game keeps its 0.2 s default)
        public static float LaserTick(Laser l) => LaserHasTick(l) ? (float)G(l, "damageTickRate") : float.NaN;

        /// 2026-12-24 RC6 (B1): Laser.considerAirDensity (new in game 0.35.2; stock Laser_EW1 live 0.35.3: True, LogOutput_R5b.log). In
        /// GetTheoreticalEffectiveness (dec 0.35.3 Laser.cs:283-293) the range read on damageAtRange becomes distance x air density at the hit
        /// point (LevelInfo.GetAirDensity, kg/m3, about 1.225 at sea level): the damage falls off faster near the ground and slower high up.
        /// False (RC5) = the 0.34.6 range law (distance only).
        public const bool LaserConsiderAirDensity = true;

        /// 2026-12-24 RC6 (B1): Laser.considerAirCooling (new in game 0.35.2; stock Laser_EW1 live 0.35.3: True). Serialized only: no code of
        /// the 0.35.3 decompile reads it (grep of dec_new), so it has no effect today; set like stock so a later game update that uses it
        /// treats our lasers like the stock one.
        public const bool LaserConsiderAirCooling = true;

        static bool LaserHasField(Laser l, string f)
        {
            for (var x = l.GetType(); x != null; x = x.BaseType) if (x.GetField(f, BF | BindingFlags.DeclaredOnly) != null) return true;
            return false;
        }

        /// true when the editor's Laser type has both considerAirDensity and considerAirCooling (game 0.35.2+ Assembly-CSharp loaded)
        public static bool LaserHasAir(Laser l) => LaserHasField(l, "considerAirDensity") && LaserHasField(l, "considerAirCooling");

        /// true when both air flags are present and equal the stock values (true / true); false when absent (old editor DLL) or false (RC5)
        public static bool LaserAirStock(Laser l) => LaserHasAir(l) && (bool)G(l, "considerAirDensity") == LaserConsiderAirDensity && (bool)G(l, "considerAirCooling") == LaserConsiderAirCooling;

        static string LaserAirText(Laser l) => LaserHasAir(l) ? $"air density {G(l, "considerAirDensity")} air cooling {G(l, "considerAirCooling")}" : "air flags: no field";

        /// 2026-12-23 user decision "Follow 0.35 stock": the live game 0.35.3 stock (fireArmor, fireTolerance) pairs of the three donors our bombs
        /// and rockets are cloned from (study rel200rc4_game logs\rb_R4.txt RC4MIS lines; MEASURED). The 0.35 placeholders carry the same pairs, so
        /// our weapons follow the donor and nothing is written. The 0.34.6 pairs (Rocket1 0.5 / 0.1, bomb_125_1 3.5 / 0.3, bomb_250_1 5 / 0.3,
        /// the RC4 pins) now FAIL the "weapon fire armour" row.
        public static readonly (string donor, float a, float t)[] StockFirePairs035 =
        {
            ("Rocket1", 0.25f, 0.05f),
            ("bomb_125_1", 1.75f, 0.15f),
            ("bomb_250_1", 2.5f, 0.15f),
        };

        /// the stock physics material of the game 0.35.3 bombs / rockets (rb_R4.txt: CapsuleCollider ... :Metal); in the editor the donor's
        /// material is the Blueprinter placeholder "Metal_PLACEHOLDER", which the game resolves to its own "Metal"
        public const string StockMissileColliderMaterial = "Metal";

        static bool Near(float x, float y) => Mathf.Abs(x - y) < 1e-4f;

        /// true when (fireArmor, fireTolerance) is one of the live 0.35.3 stock pairs
        public static bool MissileFireIsStock035(float a, float t) => StockFirePairs035.Any(p => Near(p.a, a) && Near(p.t, t));

        /// 2026-12-24 RC6: the donor each of our Missile prefabs is cloned from (the aircraft builders' clone lines); the "weapon fire armour" row
        /// requires that donor's own pair (before RC6 any of the three stock pairs passed). Matched on the weapon token in the Missile name
        /// ("<key>_<token>_bomb" / "_rocket"; no aircraft name is written here, see the file header); null = not one of ours.
        public static readonly (string token, string donor)[] WeaponDonor035 =
        {
            ("no6", "bomb_125_1"), ("cooper", "bomb_125_1"),
            ("tokko", "bomb_250_1"), ("sc250", "bomb_250_1"), ("sd250", "bomb_250_1"),
            ("r4m", "Rocket1"), ("pb2", "Rocket1"), ("pb3", "Rocket1"),
        };

        public static string DonorOf(string missileName) => missileName == null ? null : WeaponDonor035.Where(w => missileName.IndexOf("_" + w.token + "_", StringComparison.Ordinal) >= 0 || missileName.EndsWith("_" + w.token, StringComparison.Ordinal)).Select(w => w.donor).FirstOrDefault();

        /// 2026-12-24 RC6: true when (fireArmor, fireTolerance) is the live 0.35.3 stock pair of the weapon's OWN donor (unknown weapon: false)
        public static bool MissileFireIsOwnDonor035(string missileName, float a, float t) { var d = DonorOf(missileName); return d != null && StockFirePairs035.Any(p => p.donor == d && Near(p.a, a) && Near(p.t, t)); }

        /// true when the collider carries the stock "Metal" physics material (editor name "Metal" or the placeholder "Metal_PLACEHOLDER")
        public static bool IsStockMetal(Object m) => m != null && (m.name == StockMissileColliderMaterial || m.name == StockMissileColliderMaterial + "_PLACEHOLDER");

        static string DescribeMissileFire(Missile m)
        {
            var ap = G(m, "armorProperties");
            if (ap == null) return $"0.35 stock: {m.name} Missile.armorProperties null (the weapon fire row fails)";
            float a = (float)G(ap, "fireArmor"), t = (float)G(ap, "fireTolerance");
            var cols = m.GetComponentsInChildren<Collider>(true);
            var donor = StockFirePairs035.Where(p => Near(p.a, a) && Near(p.t, t)).Select(p => p.donor).FirstOrDefault();
            return $"0.35 stock: {m.name} Missile fireArmor / fireTolerance {a} / {t} ({(donor != null ? "stock " + donor : "NOT a stock 0.35 pair: the weapon fire row fails")}), " +
                   $"collider material {string.Join("/", cols.Select(c => Nm(c.sharedMaterial)).Distinct())} (follows the donor)";
        }

        /// 2026-12-23: the lasers of an aircraft: on the aircraft itself and in every weapon-mount prefab its hardpoint sets offer.
        public static List<Laser> LasersOf(GameObject inst)
        {
            var list = new List<Laser>(inst.GetComponentsInChildren<Laser>(true));
            var wm = inst.GetComponentInChildren<WeaponManager>(true);
            if (wm != null && wm.hardpointSets != null)
                foreach (var hs in wm.hardpointSets)
                    foreach (var m in (hs != null && hs.weaponOptions != null ? hs.weaponOptions : new List<WeaponMount>()))
                        if (m != null && m.prefab != null)
                            foreach (var l in m.prefab.GetComponentsInChildren<Laser>(true)) if (!list.Contains(l)) list.Add(l);
            return list;
        }

        /// 2026-12-23: the "laser charge factor" row (also used for a laser mount prefab on its own): each laser draws from the aircraft
        /// PowerSupply (vehicularPowerSupply false), has the stock Laser_EW1 values (minCharge 50, nearClip 2, fireDamage 40, damageTickRate 0.5),
        /// and the game's factor is 1 at 1.2 x minCharge (60 kJ) and at the full capacitor (maxCharge), 0 just below minCharge (the stock stop).
        /// Failure paths: minCharge 0 (factor 0 everywhere), 0.001 (RC4: no stop), nearClip 0, fireDamage 20, tick 0.2 or no tick field,
        /// 2026-12-24 RC6: considerAirDensity / considerAirCooling false (RC5) or absent (old editor DLL).
        public static (string, bool, string) LaserRow(string k, IList<Laser> lasers, float maxCharge)
        {
            var bad = new List<string>(); var det = new List<string>();
            foreach (var l in lasers)
            {
                float mc = (float)G(l, "minCharge"), nc = (float)G(l, "nearClip"); bool veh = (bool)G(l, "vehicularPowerSupply");
                float fLow = LaserChargeFactor(mc, LaserMinChargeKJ * 1.2f), fFull = LaserChargeFactor(mc, maxCharge), fBelow = LaserChargeFactor(mc, LaserMinChargeKJ * 0.98f);
                float fd = (float)G(l, "fireDamage"), tick = LaserTick(l);
                det.Add($"{l.name}: minCharge {mc} nearClip {nc} vehicular {veh} power {G(l, "power")} fireDamage {fd} damageTickRate {(float.IsNaN(tick) ? "no field" : tick.ToString(System.Globalization.CultureInfo.InvariantCulture))} " +
                        $"factor {fLow}@{LaserMinChargeKJ * 1.2f}kJ {fFull}@{maxCharge}kJ {fBelow}@{LaserMinChargeKJ * 0.98f}kJ {LaserAirText(l)}");
                if (veh || mc != LaserMinChargeKJ || nc != LaserNearClip || fLow != 1f || fFull != 1f || fBelow != 0f || fd != LaserFireDamage || !(tick == LaserDamageTickRate) || !LaserAirStock(l)) bad.Add(l.name);   // 2026-12-24 RC6: + air flags
            }
            return Row(k, "laser charge factor", lasers.Count > 0 && bad.Count == 0, (bad.Count > 0 ? "BAD " + string.Join(",", bad) + "; " : "") + string.Join("; ", det));
        }

        /// 2026-12-23: one row per aircraft with lasers (its own and those in its weapon-mount prefabs): every Laser.fireDamage == 40 and
        /// damageTickRate == 0.5 (the live 0.35.3 stock Laser_EW1: 8 fire per hit every 0.5 s). Failure paths: the 0.35 placeholder's 20,
        /// the 0.2 s tick (RC4) and an editor Laser type without damageTickRate (the game would keep 0.2 s).
        public static (string, bool, string) LaserFireRow(string k, IList<Laser> lasers)
        {
            var fd = lasers.Select(l => (l.name, v: (float)G(l, "fireDamage"), t: LaserTick(l))).ToList();
            bool ok = fd.Count > 0 && fd.All(x => x.v == LaserFireDamage && x.t == LaserDamageTickRate);
            return Row(k, "laser fireDamage 40", ok, $"{fd.Count} lasers: " + string.Join(", ", fd.Select(x => $"{x.name} {x.v} every {(float.IsNaN(x.t) ? "? (no damageTickRate field)" : x.t + " s")}")) +
                $" (live 0.35.3 stock Laser_EW1: {LaserFireDamage} every {LaserDamageTickRate} s, {LaserFireDamage * 0.2f} fire per hit at full power){(ok ? "" : " - NOT the stock values")}");
        }

        /// 2026-12-21: == WingSolver035Math.Marker in the plugin (src/B25H.Instruments/WingSolver035.cs; tools/stub_tests_wingsolver035.py compares the two)
        public const int WingSolverMarker = 19;

        /// The 0.35 CHECK rows of one aircraft: inst = the built aircraft (scene instance or loaded prefab), prmAsset = its SAVED AircraftParameters.
        public static IEnumerable<(string name, bool ok, string detail)> Rows(GameObject inst, AircraftParameters prmAsset, Expect e)
        {
            var rows = new List<(string, bool, string)>();
            var k = e.key ?? inst.name;
            var ac = inst.GetComponentInChildren<Aircraft>(true);

            // loadouts
            {
                int sets = ac != null && ac.weaponManager != null && ac.weaponManager.hardpointSets != null ? ac.weaponManager.hardpointSets.Length : -1;
                int def = SerializedMounts(prmAsset, "DefaultPlayerLoadout");
                var std = new List<int>();
                var keys = new List<string>(SerializedMountKeys(prmAsset, "DefaultPlayerLoadout"));
                var stdArr = prmAsset != null ? prmAsset.StandardLoadouts : null;
                for (int i = 0; stdArr != null && i < stdArr.Length; i++)
                {
                    std.Add(SerializedMounts(prmAsset, $"StandardLoadouts.Array.data[{i}].loadout"));
                    keys.AddRange(SerializedMountKeys(prmAsset, $"StandardLoadouts.Array.data[{i}].loadout"));
                }
                var defKeys = SerializedMountKeys(prmAsset, "DefaultPlayerLoadout");
                bool keysOk = e.defaultLoadoutKeys == null || defKeys.SequenceEqual(e.defaultLoadoutKeys.Select(x => string.IsNullOrEmpty(x) ? "-" : x));
                bool cargo = keys.Any(x => x.StartsWith("CARGO:"));
                bool ok = sets > 0 && def == sets && std.Count > 0 && std.All(x => x == sets) && keysOk && !cargo;
                rows.Add(Row(k, "loadouts", ok, $"sets {sets}, saved DefaultPlayerLoadout._mounts {def} [{string.Join(",", defKeys)}]" +
                    $"{(e.defaultLoadoutKeys == null ? "" : keysOk ? " == designed" : " != designed [" + string.Join(",", e.defaultLoadoutKeys) + "]")}, StandardLoadouts _mounts [{string.Join(",", std)}], cargo {(cargo ? "YES" : "none")}"));
            }

            // engines (propeller aircraft)
            {
                var te = inst.GetComponentsInChildren<TurbineEngine>(true);
                var bad = te.Where(t => { var c = G(t, "powerAltitudeCurve") as AnimationCurve; return c == null || new[] { 0f, 5f, 10f, 15f }.Any(km => Mathf.Abs(c.Evaluate(km) - 1f) > 1e-5f); }).Select(t => t.name).ToList();
                rows.Add(Row(k, "engines", (e.jet || te.Length > 0) && bad.Count == 0, $"{te.Length} TurbineEngine, curve == 1.0 at 0 / 5 / 10 / 15 km{(bad.Count > 0 ? ", NOT on " + string.Join(",", bad) : "")}"));
            }

            // Aircraft audio
            if (ac != null)
            {
                var srcs = AircraftSources.Select(f => (f, s: G(ac, f) as AudioSource)).ToList();
                var missing = srcs.Where(x => x.s == null || !x.s.transform.IsChildOf(inst.transform)).Select(x => x.f).ToList();
                var donors = srcs.Where(x => x.s != null).Select(x => { var nm = x.s.gameObject.name; var at = nm.LastIndexOf('@'); return at >= 0 ? nm.Substring(at + 1) : "?"; }).Distinct().ToList();
                var noz = G(ac, "nozzles") as JetNozzle[];
                bool nozOk = noz != null && (e.jet ? noz.Length > 0 && noz.All(z => z != null) : noz.Length == 0);
                bool donorOk = donors.All(d => d == e.audioDonor || d == "none");
                rows.Add(Row(k, "audio", missing.Count == 0 && donorOk && nozOk, $"7 Aircraft sources{(missing.Count > 0 ? ", missing / not ours: " + string.Join(",", missing) : " set, children of the aircraft")}, " +
                    $"donor {string.Join("/", donors)} (expected {e.audioDonor}), nozzles {(noz == null ? "null" : noz.Length.ToString())}, directional {G(ac, "useDirectionalAudio")}"));
            }
            else rows.Add(Row(k, "audio", false, "no Aircraft component"));

            // Turbojet audio (jets and boost jets)
            {
                var tjs = inst.GetComponentsInChildren<Turbojet>(true);
                if (e.jet || e.boost || tjs.Length > 0)
                {
                    var bad = tjs.Where(t => G(t, "turbineSpoolAudio") as AudioSource == null || G(t, "turbineIntakeAudio") as AudioSource == null).Select(t => t.name).ToList();
                    bool volOk = !e.boost || tjs.All(t => (float)G(t, "turbineAudioVolume") == 0f);
                    bool pitchOk = !e.jet || ((float.IsNaN(e.jetBasePitch) || tjs.All(t => Mathf.Abs((float)G(t, "turbineAudioBasePitch") - e.jetBasePitch) < 1e-4f))
                                           && (float.IsNaN(e.jetPitchRange) || tjs.All(t => Mathf.Abs((float)G(t, "turbineAudioPitchRange") - e.jetPitchRange) < 1e-4f)));
                    rows.Add(Row(k, "turbojet audio", tjs.Length > 0 && bad.Count == 0 && volOk && pitchOk,
                        $"{tjs.Length} Turbojet, spool / intake {(bad.Count == 0 ? "set" : "NULL on " + string.Join(",", bad))}, volume {string.Join("/", tjs.Select(t => G(t, "turbineAudioVolume")))}" +
                        $"{(e.boost ? " (boost: 0)" : "")}, pitch base {string.Join("/", tjs.Select(t => G(t, "turbineAudioBasePitch")))} range {string.Join("/", tjs.Select(t => G(t, "turbineAudioPitchRange")))}"));
                }
            }

            // afterburners (boost jets)
            if (e.boost)
            {
                int n = 0, bad = 0;
                foreach (var jn in inst.GetComponentsInChildren<JetNozzle>(true))
                    foreach (var ab in (G(jn, "afterburners") as Array) ?? new object[0])
                    {
                        n++;
                        if (ab == null || G(ab, "distantSource") as AudioSource == null || (float)G(ab, "afterburnerVolume") != 0f) bad++;
                    }
                rows.Add(Row(k, "afterburner audio", n > 0 && bad == 0, $"{n} afterburners, distantSource set and volume 0 on {n - bad}"));
            }

            // cockpit warning lights
            if (e.cwl)
            {
                var cw = inst.GetComponentsInChildren<CockpitWarningLights>(true);
                bool ok = cw.Length > 0 && cw.All(c =>
                {
                    var r = G(c, "terrainWarningRenderer") as Renderer; var lamps = G(c, "lightRenderers") as Renderer[];
                    var mf = r != null ? r.GetComponent<MeshFilter>() : null;
                    return r != null && !r.enabled && (mf == null || mf.sharedMesh == null) && lamps != null && lamps.Length > 0 && lamps.All(x => x != null);
                });
                rows.Add(Row(k, "warning lights", ok, $"{cw.Length} CockpitWarningLights: terrain renderer set (hidden, no mesh), lamps " +
                    string.Join("/", cw.Select(c => ((G(c, "lightRenderers") as Renderer[]) ?? new Renderer[0]).Length))));
            }

            // joints
            {
                var its = new List<int>();
                foreach (var p in inst.GetComponentsInChildren<AeroPart>(true))
                    foreach (var j in (G(p, "joints") as PartJoint[]) ?? new PartJoint[0]) if (j != null) its.Add(j.solverIterations);
                int mx = its.Count > 0 ? its.Max() : 0;
                rows.Add(Row(k, "joints", its.Count > 0 && mx <= e.jointMax && mx < 20, $"{its.Count} PartJoints, solverIterations max {mx} (limit {e.jointMax}; >= 20 would be a 0.35 sprung HingeJoint)"));
            }

            // 2026-12-21 wing solver marker (plugin WingSolver035.cs, [Port035] WingSolverPasses): the plugin raises a body to the 0.34.6 passes only
            // when the part owns a FixedJoint built from exactly WingSolverMarker. Read from the built prefab: every joint that is not the stock 6 holds
            // the marker (a 7..18 value would be left at that count in game, a value >= 20 is a sprung hinge); the owners are listed.
            {
                var owners = new List<string>(); var odd = new List<string>(); int marked = 0;
                foreach (var p in inst.GetComponentsInChildren<AeroPart>(true))
                    foreach (var j in (G(p, "joints") as PartJoint[]) ?? new PartJoint[0])
                    {
                        if (j == null || j.solverIterations == 6) continue;
                        if (j.solverIterations == WingSolverMarker) { marked++; if (!owners.Contains(p.name)) owners.Add(p.name); }
                        else odd.Add($"{p.name}->{(j.connectedPart != null ? j.connectedPart.name : "parent")} {j.solverIterations}");
                    }
                rows.Add(Row(k, "wing solver marker", odd.Count == 0,
                    odd.Count == 0 ? $"{marked} PartJoints at the marker {WingSolverMarker} on {owners.Count} parts ({string.Join(", ", owners)}), the rest 6; plugin [Port035] WingSolverPasses raises those bodies to 100 in game"
                                   : $"not 6 and not the marker {WingSolverMarker}: {string.Join("; ", odd.Take(8))}"));
            }

            // bank limit
            {
                var ap = inst.GetComponentsInChildren<AutopilotPlane>(true);
                rows.Add(Row(k, "bank limit", ap.Length > 0 && ap.All(a => Mathf.Abs((float)G(a, "bankLimit") - e.bankLimit) < 1e-3f), $"{ap.Length} AutopilotPlane, bankLimit {string.Join("/", ap.Select(a => G(a, "bankLimit")))} (expected {e.bankLimit})"));
            }

            // pins
            {
                var bad = new List<string>();
                foreach (var c in inst.GetComponentsInChildren<LandingGear>(true)) if ((Vector3)G(c, "hingeBaseAngles") != Vector3.zero) bad.Add("gear " + c.name);
                foreach (var c in inst.GetComponentsInChildren<HighLiftDevice>(true)) if ((float)G(c, "highThrottleLimitPosition") != 1f) bad.Add("flap " + c.name);
                foreach (var c in inst.GetComponentsInChildren<Turret>(true)) if (Convert.ToInt32(G(c, "alignmentType")) != 0) bad.Add("turret " + c.name);
                foreach (var c in inst.GetComponentsInChildren<Laser>(true)) if ((float)G(c, "minCharge") != LaserMinChargeKJ || (float)G(c, "nearClip") != LaserNearClip || (float)G(c, "fireDamage") != LaserFireDamage || !(LaserTick(c) == LaserDamageTickRate) || !LaserAirStock(c)) bad.Add("laser " + c.name);   // 2026-12-23 "Follow 0.35 stock": the live stock Laser_EW1 values (2026-12-24 RC6: + air flags)
                foreach (var c in inst.GetComponentsInChildren<Airbrake>(true)) if ((bool)G(c, "deployWithReverseThrust")) bad.Add("airbrake " + c.name);
                foreach (var c in inst.GetComponentsInChildren<Missile>(true)) if (FuseOn(c)) bad.Add("missile " + c.name);
                if (ac != null && ac.loadout != null && ac.loadout.mounts.Count != 0) bad.Add("Aircraft.loadout not empty");
                if (prmAsset != null && prmAsset.physicalHUDExtras != null) bad.Add("physicalHUDExtras");
                rows.Add(Row(k, "pinned fields", bad.Count == 0, bad.Count == 0 ? "gear hinge angles 0, flap throttle limit 1, turrets upright, lasers minCharge 50 / nearClip 2 / fireDamage 40 / damageTickRate 0.5 / considerAirDensity + considerAirCooling true (stock Laser_EW1), airbrakes no reverse-thrust, fuses off, Aircraft.loadout empty, no physical HUD" : "NOT pinned: " + string.Join(", ", bad.Take(8))));
            }

            // 2026-12-23 laser fix: the game's charge factor on every laser of the aircraft (its own and those in its weapon-mount prefabs)
            {
                var lz = LasersOf(inst);
                if (lz.Count > 0) { var ps = inst.GetComponentInChildren<PowerSupply>(true); rows.Add(LaserRow(k, lz, ps != null ? (float)G(ps, "maxCharge") : 0f)); rows.Add(LaserFireRow(k, lz)); }
            }

            rows.Add(GunRow(k, inst.GetComponentsInChildren<Gun>(true)));
            return rows;
        }

        /// 2026-12-23 user decision "Follow 0.35 stock": every Missile we build has a live 0.35.3 stock (fireArmor, fireTolerance) pair (StockFirePairs035)
        /// and at least one collider, every collider with the stock "Metal" physics material (follows the donor). Failure paths: a 0.34.6 pair
        /// (5 / 0.3, 3.5 / 0.3, 0.5 / 0.1: the RC4 pins), an unknown pair, a collider with no material (the RC4 output).
        public static (string, bool, string) MissileFireRow(string key, IList<Missile> ms)
        {
            var det = new List<string>(); var bad = new List<string>();
            foreach (var m in ms)
            {
                var ap = G(m, "armorProperties"); float a = ap == null ? -1f : (float)G(ap, "fireArmor"), t = ap == null ? -1f : (float)G(ap, "fireTolerance");
                var cols = m.GetComponentsInChildren<Collider>(true);
                int metal = cols.Count(c => IsStockMetal(c.sharedMaterial));
                det.Add($"{m.name} {a}/{t} (donor {DonorOf(m.name) ?? "unknown"}) metal {metal}/{cols.Length}");
                if (!MissileFireIsOwnDonor035(m.name, a, t) || cols.Length == 0 || metal != cols.Length) bad.Add(m.name);   // 2026-12-24 RC6: own donor pair (was: any stock pair)
            }
            return Row(key, "weapon fire armour", bad.Count == 0, $"{ms.Count} Missile, fireArmor/fireTolerance = the live 0.35.3 stock pair of its own donor and \"Metal\" colliders on {ms.Count - bad.Count}" +
                (det.Count > 0 ? ": " + string.Join(", ", det) : "") + (bad.Count > 0 ? "; NOT: " + string.Join(",", bad) : ""));
        }

        static bool FuseOn(Missile m) { var f = G(m, "proxyFuse"); return f != null && (bool)G(f, "enabled"); }

        static (string, bool, string) GunRow(string k, Gun[] guns)
        {
            // 2026-12-19 (first 0.35 dev pack 035a): a gun that fires a guidedProjectile and has no bullet impact effect at all (the GA-25X 76 mm,
            // copied from the stock turret_76mm_SideMount gun, whose 0.35 placeholder has all five effects null: MEASURED) gets its impacts from
            // the shell, as the stock donor does; it is listed as such instead of failing the concrete row.
            var guided = guns.Where(g => G(g, "guidedProjectile") as Object != null && G(g, "impactEffectGround") as Object == null
                && G(g, "impactEffectConcrete") as Object == null).Select(g => g.name).ToList();
            var noConcrete = guns.Where(g => G(g, "impactEffectConcrete") as Object == null && !guided.Contains(g.name)).Select(g => g.name).ToList();
            var otherNull = new[] { "impactEffectGround", "impactEffectArmor", "impactEffectWater", "selfDestructEffect" }
                .Select(f => (f, n: guns.Count(g => G(g, f) as Object == null))).Where(x => x.n > 0).Select(x => $"{x.f} null on {x.n}").ToList();
            var spinNull = guns.Where(g => (float)G(g, "spinRate") > 0f && G(g, "spinTransform") as Transform == null).Select(g => g.name).ToList();   // 2026-12-19 failure 4
            return Row(k, "guns", noConcrete.Count == 0 && spinNull.Count == 0, $"{guns.Length} guns, concrete effect {(noConcrete.Count == 0 ? "set on all" : "MISSING on " + string.Join(",", noConcrete))}" +
                $", spin {(spinNull.Count == 0 ? "ok" : "spinRate > 0 with no spinTransform on " + string.Join(",", spinNull))}" +
                $"{(guided.Count > 0 ? " (guided-shell guns, impacts by the shell as the stock donor: " + string.Join(",", guided) + ")" : "")}" +
                $"{(otherNull.Count > 0 ? "; (info) " + string.Join(", ", otherNull) : "")}");
        }

        /// Rows for the weapon prefabs WE build (rockets, bombs, gun pods): every Missile proxyFuse off, every Gun has a concrete effect.
        public static IEnumerable<(string name, bool ok, string detail)> WeaponRows(string key, IEnumerable<GameObject> weaponPrefabs)
        {
            var w = weaponPrefabs.Where(x => x != null).ToList();
            var ms = w.SelectMany(x => x.GetComponentsInChildren<Missile>(true)).ToList();
            var on = ms.Where(FuseOn).Select(m => m.name).ToList();
            return new[]
            {
                Row(key, "weapon fuses", on.Count == 0, $"{w.Count} weapon prefabs, {ms.Count} Missile, proxyFuse.enabled false on {ms.Count - on.Count}{(on.Count > 0 ? ", ON: " + string.Join(",", on) : "")}"),
                GunRow(key + " weapons", w.SelectMany(x => x.GetComponentsInChildren<Gun>(true)).ToArray()),
                MissileFireRow(key, ms),
            };
        }
    }
}
#endif
