// Me 262 round 4 (offline worker, 2026-12-05): compressibility for the Me 262 A-1a (docs/me262_design.md 3.4, decision 12).
//
// Fact (decompile): the game has no Mach term in AeroPart / Airfoil; Mach appears only in MachIndicator / SonicBoomManager, with the speed of
// sound LevelInfo.GetSpeedOfSound(h) = max(340 - 0.005 h, 290) m/s. This piece adds, for ME262 aircraft we simulate (LocalSim) only:
//   * drag rise: a force along -velocity on the aircraft Rigidbody = q x S x K x (M - 0.80)^2 above M 0.80 (K sized so a 60 deg
//     full-throttle dive from 8 km settles near M 0.86: tools/stub_tests_me262_r4.py dive model);
//   * tuck: a nose-down moment q x S x MAC x Cm, Cm growing linearly from 0 at M 0.84 to TuckCmMax at M 0.87 and held there. TuckCmMax 0.15
//     is ~2/3 of the elevator's estimated authority (2 x 0.85 m^2 x CL ~0.9 x ~6 m arm = q x 9.2 m^3 against q x 41.9 x 0.15 = q x 6.3):
//     the nose drops, full back stick still recovers once the speed bleeds (Inference; probe F4 measures it).
// Level flight never reaches it (865 km/h at 6 km = M 0.78). Pure functions in ME262MachMath, mirrored in the stub.
// Flag: config [ME262] MachEffects = Auto (OFF until probe F4 passes) / On / Off. Any exception switches the piece off for the session.
// Ship gate until 2.0.0 (released for game 0.35): file named ME262* (left out of the public tree before 2.0.0); called through partial methods declared in Nimrod.cs (tools/me262_devstrip.py).
using System.Collections.Generic;
using UnityEngine;

namespace B25H.Instruments
{
    public static class ME262MachMath
    {
        public const float WingArea = 21.7f, Mac = 1.932f;      // ME262Build: design wing area, MacLen
        public const float DragM0 = 0.80f, DragK = 25f;
        public const float TuckM0 = 0.84f, TuckM1 = 0.87f, TuckCmMax = 0.15f;
        public static float SpeedOfSound(float altM) => Mathf.Max(-0.005f * altM + 340f, 290f);   // LevelInfo.GetSpeedOfSound
        public static float Mach(float tas, float altM) => tas / SpeedOfSound(altM);
        public static float DeltaCd(float m) => m > DragM0 ? DragK * (m - DragM0) * (m - DragM0) : 0f;
        public static float TuckCm(float m) => TuckCmMax * Mathf.Clamp01((m - TuckM0) / (TuckM1 - TuckM0));
        public static float Q(float rho, float tas) => 0.5f * Mathf.Max(rho, 0f) * tas * tas;
        /// extra drag (N, >= 0) along -velocity
        public static float DragN(float rho, float tas, float altM) => Q(rho, tas) * WingArea * DeltaCd(Mach(tas, altM));
        /// nose-down moment (N m, >= 0) about the aircraft's right axis (+ torque about +x = nose down in Unity)
        public static float TuckNm(float rho, float tas, float altM) => Q(rho, tas) * WingArea * Mac * TuckCm(Mach(tas, altM));
    }

    public partial class Plugin
    {
        const bool ME262MachDefault = true;    // probe F4 passed live (r4_a, r5r6c): default on (handover)
        static BepInEx.Configuration.ConfigEntry<string> me262MachMode;
        readonly List<Aircraft> me262Mach = new List<Aircraft>();
        bool me262MachBroken;

        static bool ME262MachOn
        {
            get { var m = me262MachMode != null ? me262MachMode.Value : "Auto"; return m == "On" || (m != "Off" && ME262MachDefault); }
        }

        void ScanME262Mach()
        {
            if (me262MachMode == null) me262MachMode = Config.Bind("ME262", "MachEffects", "Auto", "Me 262: drag rise above Mach 0.80 and nose-down tuck above 0.84. Auto = Off until the live probe passes; On / Off.");
            me262Mach.RemoveAll(x => x == null);
            if (!ME262MachOn || me262MachBroken) return;
            foreach (var a in PassAircraft())
            {
                if (a == null || a.definition == null || a.definition.jsonKey != ME262Math.Key || me262Mach.Contains(a)) continue;
                me262Mach.Add(a);
                Logger.LogInfo($"ME262 Mach effects attached to {a.name} (drag rise from M {ME262MachMath.DragM0}, tuck from M {ME262MachMath.TuckM0})");
            }
        }

        partial void ME262FixedStep()
        {
            if (me262Mach.Count == 0 || me262MachBroken || !ME262MachOn) return;
            try
            {
                for (int i = 0; i < me262Mach.Count; i++)
                {
                    var a = me262Mach[i];
                    if (a == null || a.disabled || !a.LocalSim) continue;
                    var rb = a.rb;
                    if (rb == null || rb.isKinematic) continue;
                    var v = rb.velocity; float tas = v.magnitude;
                    if (tas < 150f) continue;                                  // M < 0.52 anywhere: nothing to do
                    float alt = a.transform.position.GlobalY(), rho = a.airDensity;
                    float d = ME262MachMath.DragN(rho, tas, alt);
                    if (d > 0f) rb.AddForce(-v / tas * d);
                    float t = ME262MachMath.TuckNm(rho, tas, alt);
                    if (t > 0f) rb.AddTorque(a.transform.right * t);
                }
            }
            catch (System.Exception e) { me262MachBroken = true; Logger.LogWarning("ME262 Mach effects disabled: " + e.Message); }
        }
    }
}
