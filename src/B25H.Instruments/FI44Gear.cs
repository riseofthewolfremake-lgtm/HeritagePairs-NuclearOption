// FI-44 R4 (2026-12-18, offline; docs/fi44_design.md 0.1 #1, 8, 13 R4 / R5 probe D3): the Me 262 gear-break fix for the FI-44 Schwalbe.
// Ship-gated until 2.0.0 (file name FI44*: left out of the public tree by tools/make_public_tree.py '*FI44*' before 2.0.0; released for game 0.35).
//
// Fact (decompile 0.34.6 and 0.35, the same members: LandingGear.BreakWheel, gearCollider, attachedPart, aircraft, tireNoiseSound,
// tireSkidSound, dust; UnitPart.IsDetached; Aircraft.partLookup): BreakWheel turns the leg's box collider on and drops the leg as its own
// Rigidbody; it runs when the leg is over its limits and when the leg's part comes off. On the Me 262 the freshly enabled box was pushed out of
// the wing and knocked both inner wings off (the Me 262 gear file header, probe G1). The FI-44 carries the same airframe and legs, and R4 makes it
// land harder (carrier sink, the stiffer nose strut), so design 8 gives it the same fix, through its own patch and key check:
//   * a leg that breaks while its part is still on the aircraft breaks the stock way, then its box ignores every collider of its own aircraft;
//   * a leg whose part has come off stays on that part (the stock break is skipped, the LandingGear removed as BreakWheel removes it).
// The decision is a copy of the Me 262 gear decision (the locked Me 262 gear file, read only) with "is this an FI44" in the place of
// "is this a Me 262". A copy, not a call: the release-source builds (tools/stub_tests_1915.py) leave every Me 262 plugin file out,
// so this file must compile without them; tools/stub_tests_fi44_r4.py checks the copy against the Me 262 text line for line.
// Own BepInPlugin (GUID b25h.fi44.gear, config b25h.fi44.gear.cfg), no line in any shared plugin file. Flag: [FI44] GearBreakFix =
// Auto / On / Off; Auto = OFF until the live probe D3 passes (break a main leg on landing with the fix On and Off: On = no wing lost, the leg
// stays with a detached wing). While the flag resolves Off nothing is patched. Any exception switches the piece off for the session.
using System.Collections.Generic;
using System.Reflection;
using BepInEx;
using UnityEngine;

namespace B25H.Instruments
{
    public static class FI44GearMath
    {
        public const string Key = "FI44";
        /// Auto stays OFF until probe D3 passes in the game (the FI44Mach pattern: flip Auto to On only with that evidence)
        public const bool AutoOn = false;
        public static bool Active(string mode) => mode == "On" || (mode == "Auto" && AutoOn);
        public enum Act { Stock = 0, KeepOnPart = 1, StockThenIgnoreOwn = 2 }
        /// what a BreakWheel call does: the Me 262 gear decision with the FI-44 key
        public static Act Decide(bool on, string jsonKey, bool partMissing, bool detached)
        {
            if (!on || jsonKey != Key) return Act.Stock;
            if (partMissing) return Act.Stock;
            return detached ? Act.KeepOnPart : Act.StockThenIgnoreOwn;
        }
    }

    [BepInPlugin("b25h.fi44.gear", "Heritage Pairs FI-44 gear", "2.0.0")]
    public class FI44GearPlugin : BaseUnityPlugin
    {
        static BepInEx.Configuration.ConfigEntry<string> mode;
        static BepInEx.Logging.ManualLogSource log;
        static bool patched, broken;
        static int logs;
        static readonly FieldInfo GearColF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "gearCollider"),
            TireF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "tireNoiseSound"), SkidF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "tireSkidSound"),
            DustF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "dust"), AcF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "aircraft"),
            PartF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "attachedPart");

        static bool On => mode != null && !broken && FI44GearMath.Active(mode.Value);

        void Awake()
        {
            log = Logger;
            mode = Config.Bind("FI44", "GearBreakFix", "Auto", "FI-44: a broken leg ignores its own aircraft's colliders, and a leg whose wing comes off stays on that wing. Auto = Off until the live probe D3 passes; On / Off.");
        }

        void Update()
        {
            if (patched || broken || !On) return;          // Off (the default): nothing is patched
            patched = true;
            try
            {
                var m = typeof(LandingGear).GetMethod("BreakWheel", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
                if (m == null || GearColF == null || PartF == null || AcF == null) { broken = true; Logger.LogWarning("FI44 gear break fix: LandingGear.BreakWheel / fields not found, piece off"); return; }
                var bf = BindingFlags.Static | BindingFlags.NonPublic;
                new HarmonyLib.Harmony("b25h.fi44.gear").Patch(m, prefix: new HarmonyLib.HarmonyMethod(typeof(FI44GearPlugin).GetMethod(nameof(BreakPrefix), bf)),
                    postfix: new HarmonyLib.HarmonyMethod(typeof(FI44GearPlugin).GetMethod(nameof(BreakPostfix), bf)));
                Logger.LogInfo($"FI44 gear break fix patched (mode {mode.Value}, Auto = {(FI44GearMath.AutoOn ? "On" : "Off")})");
            }
            catch (System.Exception e) { broken = true; Logger.LogWarning("FI44 gear break fix disabled: " + e.Message); }
        }

        static bool BreakPrefix(LandingGear __instance, out int __state)
        {
            __state = 0;
            try
            {
                if (__instance == null || !On) return true;
                var a = AcF.GetValue(__instance) as Aircraft;
                var part = PartF.GetValue(__instance) as UnitPart;
                var act = FI44GearMath.Decide(true, a != null && a.definition != null ? a.definition.jsonKey : null, part == null, part != null && part.IsDetached());
                __state = (int)act;
                if (act == FI44GearMath.Act.KeepOnPart)
                {
                    Stop(TireF?.GetValue(__instance)); Stop(SkidF?.GetValue(__instance)); Stop(DustF?.GetValue(__instance));
                    __instance.enabled = false;
                    Object.Destroy(__instance);                // as BreakWheel does; the hinge stays on the part
                    if (logs++ < 40) log?.LogInfo($"FI44 GEAR KEEP {__instance.name}: its part {part.name} came off; the leg stays on it (stock break skipped)");
                    return false;
                }
                return true;
            }
            catch (System.Exception e) { broken = true; log?.LogWarning("FI44 gear break fix (prefix) disabled: " + e.Message); __state = 0; return true; }
        }

        static void BreakPostfix(LandingGear __instance, int __state)
        {
            if (__state != (int)FI44GearMath.Act.StockThenIgnoreOwn) return;
            try
            {
                var gc = GearColF.GetValue(__instance) as Collider;
                var a = AcF.GetValue(__instance) as Aircraft;
                if (gc == null || a == null) return;
                var cols = new HashSet<Collider>(a.GetComponentsInChildren<Collider>(true));
                if (a.partLookup != null) foreach (var p in a.partLookup) if (p != null) foreach (var c in p.GetComponentsInChildren<Collider>(true)) cols.Add(c);
                int n = 0;
                foreach (var c in cols)
                {
                    if (c == null || c == gc || c.isTrigger || !c.enabled || !c.gameObject.activeInHierarchy) continue;
                    Physics.IgnoreCollision(gc, c, true); n++;
                }
                if (logs++ < 40) log?.LogInfo($"FI44 GEAR BREAK {__instance.name} on {a.name}: broken leg ignores {n} own colliders");
            }
            catch (System.Exception e) { broken = true; log?.LogWarning("FI44 gear break fix (postfix) disabled: " + e.Message); }
        }

        // AudioSource / ParticleSystem live in modules the plugin build does not reference: their parameterless Stop() by reflection
        static void Stop(object o)
        {
            if (!(o is Object uo) || uo == null) return;
            var m = o.GetType().GetMethod("Stop", System.Type.EmptyTypes); if (m != null) m.Invoke(o, null);
        }
    }
}
