// 1.9.17: the airbrake of the Heritage Pairs aircraft is the STOCK one again: it opens at throttle exactly 0, as on every stock aircraft.
//
// The owner (2026-12-04, about 1.9.16): "the plugin that sets airbrake mode at 5 % - I'm thinking of getting rid of it so that all of the
// aircraft deploy air brakes at the same throttle level as stock aircraft." 1.9.12 - 1.9.16 had two Harmony patches here, both removed in 1.9.17
// together with their three config entries ([Airbrake] AirbrakeIdle1912, AirbrakeThrottle1912, HudAirbrake1912; BepInEx keeps such entries in
// an existing cfg as orphans, nothing reads them):
//   - a prefix on Airbrake.Update that lifted Airbrake.openAmount while 0 < throttle < 5 % on our aircraft (the stock Update opens only at 0);
//   - a postfix on ThrottleGauge.UpdateThrottleDisplay that printed AIRBRAKE under 5 % on our gauges.
// Nothing patches Airbrake or ThrottleGauge now. The game (decompiled Airbrake.cs): Airbrake.Update opens the brake while
// ControlInputs.throttle == 0 EXACTLY (openAmount moves by openSpeed x dt, 0..1, anything else closes it at the same rate) and turns its hinge
// transforms; Airbrake.FixedUpdate applies dragAmount x airDensity x V^2 x openAmount against the part's velocity. No ground test.
//
// What stays (1.9.12, unchanged, stock code does the work): the HUD reads AIRBRAKE at throttle exactly 0 on our aircraft that carry an
// Airbrake. ThrottleGauge.UpdateThrottleDisplay (decompiled) prints "AIRBRAKE" at throttle == 0 when the COIN gauge's serialized flag
// ThrottleGauge.airbrake is set (B25H / NIMROD1 / B17G / MSB17 / A6M2 / LF40: the stock COIN gauge, no regions), and the KR-67 gauge (GA25X /
// FD32) from its region that is active at 0 and is called "AIRBRAKE". So the flag is set on our COIN gauges and the KR-67 region name is kept
// (Plugin.BoostLabels would otherwise rename it IDLE, the 1.2.0 text for an aircraft without an airbrake); a gauge handed to another
// aircraft gets the stock value back. An aircraft WITHOUT an Airbrake component keeps the 1.9.11 texts ("0%" / "IDLE").
//
// AirbrakeIdleMath.IsKey / IsCoinHudKey stay here (the name is kept so the callers do not change): AiGroundWatch1915, AiTaxiDeadEnd1915,
// OverlapJoint1915 and Plugin.BoostLabels use them as "one of our aircraft" / "our COIN HUD".
using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace B25H.Instruments
{
    public static class AirbrakeIdleMath
    {
        public const string HudText = "AIRBRAKE";      // the game's own text (ThrottleGauge.UpdateThrottleDisplay), shown by the stock code at throttle 0

        public static bool IsKey(string k) => k == "B25H" || k == "GA25X" || k == "NIMROD1" || k == "FD32" || k == "B17G" || k == "ME262" || k == "MSB17" || k == "A6M2" || k == "LF40";   // 2026-11-18: + A6M2 (memory airbrake-works-on-landing: every aircraft)   // LF-40 (released 1.9.16)   // ME262 (dev, ship-gated: tools/me262_devstrip.py)
        /// the six on the stock COIN HUD (no throttle regions): the gauge's airbrake flag is set
        public static bool IsCoinHudKey(string k) => k == "B25H" || k == "NIMROD1" || k == "B17G" || k == "MSB17" || k == "A6M2" || k == "LF40";   // A6M2: COIN_HUDExtras   // LF-40 (released 1.9.16)
        /// 1.9.17: the stock rule, for the stubs and the log: the brake is told to open at throttle exactly 0 only (NaN = no)
        public static bool StockCommanded(float throttle) => throttle == 0f;
    }

    public partial class Plugin
    {
        bool hudBrakeBroken1912, brakeLogged1917;

        static bool HasAirbrake1912(Aircraft a)
        {
            if (a.GetComponentInChildren<Airbrake>(true) != null) return true;
            if (a.partLookup != null) foreach (var p in a.partLookup) if (p != null && p.GetComponentInChildren<Airbrake>(true) != null) return true;
            return false;
        }

        // ---- HUD (stock text at throttle 0)
        class BrakeHud1912
        {
            public ThrottleGauge g; public Aircraft ac; public string key;
            public object region; public FieldInfo nameField; public string stockName;   // KR-67 gauge: the region at 0. null = COIN gauge (airbrake flag)
        }
        readonly List<BrakeHud1912> brakeHuds1912 = new List<BrakeHud1912>();
        static readonly FieldInfo tgAircraft1912 = typeof(ThrottleGauge).GetField("aircraft", BFI), tgAirbrake1912 = typeof(ThrottleGauge).GetField("airbrake", BFI), tgPrev1912 = typeof(ThrottleGauge).GetField("throttlePrev", BFI);

        /// from BoostLabels, once per gauge. region == null: a COIN gauge (IsCoinHudKey). Returns true when the gauge is registered here
        /// (the caller then leaves a region called AIRBRAKE alone instead of renaming it IDLE).
        bool RegisterBrakeHud1912(ThrottleGauge g, Aircraft ac, object region, FieldInfo nameField)
        {
            if (hudBrakeBroken1912) return false;
            try
            {
                if (!HasAirbrake1912(ac)) return false;                           // pack without the airbrake: the 1.9.11 texts
                if (region == null && tgAirbrake1912 == null) { hudBrakeBroken1912 = true; Logger.LogWarning("HUD airbrake text disabled: ThrottleGauge.airbrake not found"); return false; }
                var e = new BrakeHud1912 { g = g, ac = ac, key = ac.definition.jsonKey, region = region, nameField = nameField };
                if (region != null) e.stockName = nameField.GetValue(region) as string;
                else tgAirbrake1912.SetValue(g, true);                           // stock text "AIRBRAKE" at throttle exactly 0
                brakeHuds1912.Add(e);
                tgPrev1912?.SetValue(g, -1f);                                     // redraw on the gauge's next Refresh
                Logger.LogInfo($"HUD: {e.key} throttle gauge reads AIRBRAKE at throttle 0 (stock rule) {(region != null ? "(stock region name kept, no IDLE)" : "(stock COIN gauge flag set)")}");
                return true;
            }
            catch (Exception ex) { hudBrakeBroken1912 = true; Logger.LogWarning("HUD airbrake text disabled: " + ex.Message); return false; }
        }

        /// every frame from Update: housekeeping of the registered gauges only (no Harmony patch, no throttle rule)
        void DriveAirbrake1912()
        {
            if (!brakeLogged1917) { brakeLogged1917 = true; Logger.LogInfo("1.9.17 airbrake: stock rule on every aircraft (opens at throttle exactly 0; the 1.9.12 - 1.9.16 'under 5 %' patches are gone)"); }
            if (hudBrakeBroken1912 || brakeHuds1912.Count == 0) return;
            try
            {
                for (int i = brakeHuds1912.Count - 1; i >= 0; i--)
                {
                    var e = brakeHuds1912[i];
                    if (e.g == null) { brakeHuds1912.RemoveAt(i); continue; }
                    var now = tgAircraft1912?.GetValue(e.g) as Aircraft;
                    if (e.ac == null || !ReferenceEquals(now, e.ac))
                    {
                        // the gauge was handed to another aircraft (or ours is gone): give it back as stock made it and let BoostLabels see it again
                        if (e.region != null) e.nameField.SetValue(e.region, e.stockName); else tgAirbrake1912.SetValue(e.g, false);
                        tgPrev1912?.SetValue(e.g, -1f);
                        relabelled.Remove(e.g);
                        brakeHuds1912.RemoveAt(i);
                    }
                }
            }
            catch (Exception ex) { hudBrakeBroken1912 = true; Logger.LogWarning("HUD airbrake text disabled: " + ex.Message); }
        }
    }
}
