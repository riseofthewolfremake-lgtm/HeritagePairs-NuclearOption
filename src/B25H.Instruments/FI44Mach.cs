// FI-44 R0 (offline worker, 2026-12-13): drag rise for the FI-44 Schwalbe (docs/fi44_design.md 0.1 #1, 7.3). Ship-gated until 2.0.0 (file name FI44*:
// left out of the public tree by tools/make_public_tree.py '*FI44*').
//
// Fact (decompile; the same basis as the Me 262's own Mach file, which this file never edits): the game has no Mach term in AeroPart / Airfoil; the speed of
// sound is LevelInfo.GetSpeedOfSound(h) = max(340 - 0.005 h, 290) m/s. 60 kN on the Me 262 airframe would run past ~1,290 km/h without it.
// This piece adds, for FI44 aircraft we simulate (LocalSim) only, a force along -velocity on the aircraft Rigidbody
//     q x S x K x (M - M0)^2 above M0,  S 21.7 m^2, M0 0.81, K 25  (design 7.3: ~1,022-1,046 km/h at sea level).
// NO tuck term (the FI-44 has an all-moving tailplane; design 0.1 #1).
// Self-contained: its own BepInPlugin (GUID b25h.fi44, config file b25h.fi44.cfg), no line in any shared plugin file. Discovery: the game's
// UnitRegistry.allAircraft list, read every 2 s (no scene scan, 1.8.10 performance rule).
// Flag: [FI44] MachEffects = Auto (= ON since R1c, 2026-12-13: live probe F2 passed in the R1 game test - hands-off -35 deg dive held
// -35.3 -> -35.1 deg, no tuck, the drag wall stopped it at M 0.850-0.855; MODLOG 2026-12-13) / On / Off. Any exception switches the piece off for the session.
using System.Collections.Generic;
using BepInEx;
using UnityEngine;

namespace B25H.Instruments
{
    public static class FI44MachMath
    {
        public const string Key = "FI44";
        public const float WingArea = 21.7f;                    // the Me 262 r8h wing (placeholder airframe; FI44Build MAC / area unchanged)
        public const float DragM0 = 0.81f, DragK = 25f;          // design 7.3
        public const bool DefaultOn = true;                     // R1c (2026-12-13): Auto = On (probe F2 passed: wall at M ~0.855, no tuck); was false
        public static float SpeedOfSound(float altM) => Mathf.Max(-0.005f * altM + 340f, 290f);   // LevelInfo.GetSpeedOfSound
        public static float Mach(float tas, float altM) => tas / SpeedOfSound(altM);
        public static float DeltaCd(float m) => m > DragM0 ? DragK * (m - DragM0) * (m - DragM0) : 0f;
        public static float Q(float rho, float tas) => 0.5f * Mathf.Max(rho, 0f) * tas * tas;
        /// extra drag (N, >= 0) along -velocity
        public static float DragN(float rho, float tas, float altM) => Q(rho, tas) * WingArea * DeltaCd(Mach(tas, altM));
        public static bool IsOn(string mode) => mode == "On" || (mode != "Off" && DefaultOn);
    }

    [BepInPlugin("b25h.fi44", "Heritage Pairs FI-44", "2.0.0")]
    public class FI44MachPlugin : BaseUnityPlugin
    {
        BepInEx.Configuration.ConfigEntry<string> mode;
        readonly List<Aircraft> list = new List<Aircraft>();
        float nextScan;
        bool broken;

        void Awake()
        {
            mode = Config.Bind("FI44", "MachEffects", "Auto", "FI-44: drag rise above Mach 0.81, no tuck. Auto = On (the live dive probe passed); On / Off.");
        }

        void Update()
        {
            if (broken || !FI44MachMath.IsOn(mode.Value) || Time.unscaledTime < nextScan) return;
            nextScan = Time.unscaledTime + 2f;
            try
            {
                list.RemoveAll(x => x == null);
                foreach (var a in UnitRegistry.allAircraft)
                {
                    if (a == null || a.definition == null || a.definition.jsonKey != FI44MachMath.Key || list.Contains(a)) continue;
                    list.Add(a);
                    Logger.LogInfo($"FI44 Mach drag attached to {a.name} (from M {FI44MachMath.DragM0}, K {FI44MachMath.DragK}, no tuck)");
                }
            }
            catch (System.Exception e) { broken = true; Logger.LogWarning("FI44 Mach effects disabled: " + e.Message); }
        }

        void FixedUpdate()
        {
            if (broken || list.Count == 0 || !FI44MachMath.IsOn(mode.Value)) return;
            try
            {
                for (int i = 0; i < list.Count; i++)
                {
                    var a = list[i];
                    if (a == null || a.disabled || !a.LocalSim) continue;
                    var rb = a.rb;
                    if (rb == null || rb.isKinematic) continue;
                    var v = rb.velocity; float tas = v.magnitude;
                    if (tas < 150f) continue;                                  // M < 0.52 anywhere: nothing to do
                    float d = FI44MachMath.DragN(a.GetAirDensity(), tas, a.transform.position.GlobalY());
                    if (d > 0f) rb.AddForce(-v / tas * d);
                }
            }
            catch (System.Exception e) { broken = true; Logger.LogWarning("FI44 Mach effects disabled: " + e.Message); }
        }
    }
}
