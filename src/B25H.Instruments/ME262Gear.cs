// Me 262 r5r6c (offline worker, 2026-12-06): a broken Me 262 leg must not knock its own wings off (r5r6_b defect 1, blocker).
//
// Fact (decompile 0.34.6, LandingGear.cs:480-531): BreakWheel switches on the leg's gearCollider, unparents the hinge (SetParent(null)) and gives
// it a Rigidbody (mass = the leg's mass, the part's velocity). It is called when the leg is over its limits (FixedUpdate, LandingGear.cs:620)
// and when the leg's part comes off the aircraft (attachedPart.onParentDetached, LandingGear.cs:278 / 317-320; UnitPart.cs:221-225 / 381-392
// set detachedFromUnit before the event). Fact (r5r6_b LogOutput_125116.log): after both main legs broke, gear_main_*_hinge hit wing_inner_*
// with 25,881 / 26,560 N s at relV 0.00 (a freshly enabled collider pushed out of an overlap, not an impact) -> impact damage 901 / 925 ->
// both inner wings, then nacelles and outer wings came off. Fact (OverlapJoint1915.cs:632): the plugin's self-collision pass pairs only the
// colliders enabled at that time, so the leg box (disabled until the break) is never in it.
// This piece, for Me 262s only:
//   * a leg that breaks while its part is still on the aircraft breaks the stock way, then (Harmony postfix) its box ignores every collider of
//     its own aircraft: the leg falls away instead of wedging between the wing and the runway;
//   * a leg whose part has come off (wing shot / torn off) stays on that part (Harmony prefix skips the stock break; the LandingGear component
//     is removed the way BreakWheel removes it, with its wheel sounds and dust stopped): the leg leaves WITH its wing.
// Flag: config [ME262] GearBreakFix = Auto / On / Off. Auto = ON since r5r6d: probe G1 passed in r5r6_c (A settle, B 3 breaks with no wing lost,
// D "GEAR KEEP" with the wheel on the detached wing; C control with the fix Off lost both inner wings again: impacts 989 / 534). Pure decision in ME262GearMath (mirrored in
// tools/stub_tests_me262_r5r6c.py). Any exception switches the piece off for the session (the stock break then runs untouched).
// Ship gate until 2.0.0 (released for game 0.35): file named ME262* (left out of the public tree before 2.0.0); reached through ScanME262 (ME262Cockpit.cs), no new hook in a shared file.
using System.Collections.Generic;
using UnityEngine;

namespace B25H.Instruments
{
    public static class ME262GearMath
    {
        public enum Act { Stock = 0, KeepOnPart = 1, StockThenIgnoreOwn = 2 }
        /// <summary>what to do with a BreakWheel call: on = the piece is on; me262 = the leg's aircraft is an ME262; detached = its part is off the aircraft</summary>
        public static Act Decide(bool on, bool me262, bool partMissing, bool detached)
        {
            if (!on || !me262) return Act.Stock;
            if (partMissing) return Act.Stock;
            return detached ? Act.KeepOnPart : Act.StockThenIgnoreOwn;
        }
        public static bool ModeOn(string mode, bool autoDefault) => mode == "On" || (mode != "Off" && autoDefault);
    }

    public partial class Plugin
    {
        const bool ME262GearDefault = true;    // r5r6d: probe G1 passed live (r5r6_c results.md G1-A/B/D; G1-C reproduced the defect with it off)
        static BepInEx.Configuration.ConfigEntry<string> me262GearMode;
        static bool me262GearPatched, me262GearBroken;
        static int me262GearLogs;
        static readonly System.Reflection.FieldInfo LgGearColF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "gearCollider"),
            LgTireF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "tireNoiseSound"), LgSkidF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "tireSkidSound"),
            LgDustF = HarmonyLib.AccessTools.Field(typeof(LandingGear), "dust"), LgAc2F = HarmonyLib.AccessTools.Field(typeof(LandingGear), "aircraft"),
            LgPart2F = HarmonyLib.AccessTools.Field(typeof(LandingGear), "attachedPart");

        static bool ME262GearOn => me262GearMode != null && !me262GearBroken && ME262GearMath.ModeOn(me262GearMode.Value, ME262GearDefault);

        void ScanME262Gear()
        {
            if (me262GearMode == null) me262GearMode = Config.Bind("ME262", "GearBreakFix", "Auto", "Me 262: a broken leg ignores its own aircraft's colliders, and a leg whose wing comes off stays on that wing. Auto = On (live probe G1 passed); On / Off (Off = the stock break, which can knock the inner wings off).");
            if (me262GearPatched || me262GearBroken) return;
            me262GearPatched = true;
            try
            {
                var m = typeof(LandingGear).GetMethod("BreakWheel", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
                if (m == null || LgGearColF == null || LgPart2F == null || LgAc2F == null) { me262GearBroken = true; Logger.LogWarning("ME262 gear break fix: LandingGear.BreakWheel / fields not found, piece off"); return; }
                var t = typeof(Plugin); var bf = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic;
                new HarmonyLib.Harmony("b25h.instruments.me262gear").Patch(m, prefix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262BreakPrefix), bf)),
                    postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262BreakPostfix), bf)));
                Logger.LogInfo($"ME262 gear break fix patched (mode {me262GearMode.Value}, default {(ME262GearDefault ? "On" : "Off")})");
            }
            catch (System.Exception e) { me262GearBroken = true; Logger.LogWarning("ME262 gear break fix disabled: " + e.Message); }
        }

        static bool ME262BreakPrefix(LandingGear __instance, out int __state)
        {
            __state = 0;
            try
            {
                if (__instance == null || me262GearMode == null) return true;
                var a = LgAc2F.GetValue(__instance) as Aircraft;
                bool me = a != null && a.definition != null && a.definition.jsonKey == ME262Math.Key;
                var part = LgPart2F.GetValue(__instance) as UnitPart;
                var act = ME262GearMath.Decide(ME262GearOn, me, part == null, part != null && part.IsDetached());
                __state = (int)act;
                if (act == ME262GearMath.Act.KeepOnPart)
                {
                    StopByName(LgTireF?.GetValue(__instance)); StopByName(LgSkidF?.GetValue(__instance)); StopByName(LgDustF?.GetValue(__instance));   // wheel sounds, dust
                    __instance.enabled = false;
                    Object.Destroy(__instance);            // as BreakWheel does (its OnDestroy drops the onSetGear subscription); the hinge stays on the part
                    if (me262GearLogs++ < 40) Log.LogInfo($"ME262 GEAR KEEP {__instance.name}: its part {part.name} came off; the leg stays on it (stock break skipped)");
                    return false;
                }
                return true;
            }
            catch (System.Exception e) { me262GearBroken = true; Log.LogWarning("ME262 gear break fix (prefix) disabled: " + e.Message); __state = 0; return true; }
        }

        // AudioSource / ParticleSystem live in modules the plugin build does not reference: call their parameterless Stop() by reflection
        static void StopByName(object o)
        {
            if (!(o is Object uo) || uo == null) return;
            var m = o.GetType().GetMethod("Stop", System.Type.EmptyTypes); if (m != null) m.Invoke(o, null);
        }

        static void ME262BreakPostfix(LandingGear __instance, int __state)
        {
            if (__state != (int)ME262GearMath.Act.StockThenIgnoreOwn) return;
            try
            {
                var gc = LgGearColF.GetValue(__instance) as Collider;
                var a = LgAc2F.GetValue(__instance) as Aircraft;
                if (gc == null || a == null) return;
                var cols = new HashSet<Collider>(a.GetComponentsInChildren<Collider>(true));
                if (a.partLookup != null) foreach (var p in a.partLookup) if (p != null) foreach (var c in p.GetComponentsInChildren<Collider>(true)) cols.Add(c);
                int n = 0;
                foreach (var c in cols)
                {
                    if (c == null || c == gc || c.isTrigger || !c.enabled || !c.gameObject.activeInHierarchy) continue;   // IgnoreCollision needs live colliders (OverlapJoint1915 round 2)
                    Physics.IgnoreCollision(gc, c, true); n++;
                }
                if (me262GearLogs++ < 40) Log.LogInfo($"ME262 GEAR BREAK {__instance.name} on {a.name}: broken leg ignores {n} own colliders (box enabled {gc.enabled}, active {gc.gameObject.activeInHierarchy})");
            }
            catch (System.Exception e) { me262GearBroken = true; Log.LogWarning("ME262 gear break fix (postfix) disabled: " + e.Message); }
        }
    }
}
