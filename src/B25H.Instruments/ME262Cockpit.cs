// Me 262 round 4 (offline worker, 2026-12-05): the Me 262 A-1a's period dials and gear lamps (A6M2Cockpit.cs pattern).
//
// Movers (model: blender/me262/me262_cockpit.py r4_objects, layout me262_ck_layout.py DIALS / SCALES): gauge_<id>_needle for asi, turn, vsi,
// alt (+ _needle_short), afn2, clock (+ _needle_short), flap, rpm_L / rpm_R, gas_L / gas_R, fuelp_L / fuelp_R, oilp_L / oilp_R, fuel_front,
// fuel_rear, gasp_L / gasp_R (R4a gas pressure); gauge_turn_ball; gauge_compass_card; lamps gauge_lamp_<L|N|R>_<red|green>_on (localScale 1 = lit, 0 = dark; ME262Build hides
// them). Needles: local +X (Unity) toward the pilot, rest = the scale's first value (VSI: 0 m/s at 9 o'clock), + angle = clockwise as seen
// by the pilot. Value -> angle maps in ME262Math (pure functions, mirrored in tools/stub_tests_me262_r4.py against me262_ck_layout).
// Sources: TAS + air density (IAS), altitude (GlobalY), rb velocity (climb), each stock Turbojet's rpm (1000-3000 -> Jumo 3,000-8,700),
// lagged gas temperature, fuel level (rear tank empties first), the inner flap's HighLiftDevice position (x 37 deg), yaw rate,
// apparent gravity (ball), heading (compass card turns by -heading), bearing to the nearest friendly airbase (AFN 2, +-60 deg), clock.
// The slats are NOT driven here: ME262Build R4Slats gives each wing part a stock HighLiftDevice (speed + alpha law) that moves them.
// Registered by the 2 s discovery pass (Scan1810.cs step 6); no scene search. Reads only the aircraft's own state (and its HQ's airbase
// list every 2 s); writes only transforms named gauge_* inside an ME262.
// Flag: config [ME262] Dials = Auto (OFF until probe P2 passes) / On / Off. Any exception detaches that aircraft.
// Ship gate until 2.0.0 (released for game 0.35): file named ME262* (left out of the public tree before 2.0.0); called through partial methods declared in Nimrod.cs (tools/me262_devstrip.py).
using System.Collections.Generic;
using UnityEngine;

namespace B25H.Instruments
{
    public static class ME262Math
    {
        public const string Key = "ME262";
        // me262_ck_layout.SCALES
        public const float AsiV0 = 100f, AsiV1 = 900f, AsiSweep = 300f;
        public const float RpmV1 = 10000f, RpmSweep = 300f;
        public const float GasV0 = 200f, GasV1 = 800f, GasSweep = 270f;
        public const float PressV1 = 10f, PressSweep = 270f;
        public const float FuelTankL = 900f, FuelSweep = 270f;
        public const float FlapV1 = 60f, FlapSweep = 180f, FlapVisualDeg = 37f;
        public const float VsiDegPerMs = 5f, VsiMax = 30f;
        public const float TurnDegPerDps = 8f, TurnMax = 40f, BallDegPerDeg = 1.5f, BallMax = 25f, Afn2Max = 60f;
        // me262_ck_layout JUMO / GAS_C / FUELP / OILP
        public const float GameRpm0 = 1000f, GameRpm1 = 3000f, JumoRpm0 = 3000f, JumoRpm1 = 8700f;
        public const float GasIdle = 380f, GasFull = 650f, GasCold = 20f, GasTau = 6f;
        public const float FuelPIdle = 2f, FuelPFull = 7f, OilPIdle = 1.5f, OilPFull = 4f;
        // R4a: me262_ck_layout SCALES gasp / GASP (Jumo 004 gas pressure, display only)
        public const float GasPV1 = 4f, GasPIdle = 0.6f, GasPFull = 2.6f;

        public static float Lin(float v, float v0, float v1, float sweep) => Mathf.Clamp01((v - v0) / (v1 - v0)) * sweep;
        public static float IasKmh(float tas, float rho) => tas * Mathf.Sqrt(Mathf.Max(rho, 0f) / 1.225f) * 3.6f;
        public static float Asi(float tas, float rho) => Lin(IasKmh(tas, rho), AsiV0, AsiV1, AsiSweep);
        public static float AltLong(float altM) => Mathf.Repeat(altM * 0.36f, 360f);           // 1,000 m a turn
        public static float AltShort(float altM) => Mathf.Repeat(altM * 0.036f, 360f);         // 10,000 m a turn
        public static float Vsi(float vs) => Mathf.Clamp(vs, -VsiMax, VsiMax) * VsiDegPerMs;
        /// me262_ck_layout.jumo_rpm: the stock Turbojet's 1000-3000 rpm as the Jumo 004's 3,000-8,700 (below idle: proportional; stopped: 0)
        public static float JumoRpm(float gameRpm)
        {
            if (gameRpm <= 1f) return 0f;
            if (gameRpm < GameRpm0) return JumoRpm0 * gameRpm / GameRpm0;
            return JumoRpm0 + (JumoRpm1 - JumoRpm0) * (Mathf.Min(gameRpm, GameRpm1) - GameRpm0) / (GameRpm1 - GameRpm0);
        }
        public static float Rpm(float jumoRpm) => Lin(jumoRpm, 0f, RpmV1, RpmSweep);
        /// 0 at idle .. 1 at full (game rpm)
        public static float Spool(float gameRpm) => Mathf.Clamp01((gameRpm - GameRpm0) / (GameRpm1 - GameRpm0));
        public static bool Running(float gameRpm) => gameRpm > 0.9f * GameRpm0;
        public static float GasTarget(float gameRpm) => Running(gameRpm) ? Mathf.Lerp(GasIdle, GasFull, Spool(gameRpm)) : GasCold;
        public static float Gas(float c) => Lin(c, GasV0, GasV1, GasSweep);
        public static float FuelPress(float gameRpm) => Running(gameRpm) ? Mathf.Lerp(FuelPIdle, FuelPFull, Spool(gameRpm)) : 0f;
        public static float OilPress(float gameRpm) => Running(gameRpm) ? Mathf.Lerp(OilPIdle, OilPFull, Spool(gameRpm)) : 0f;
        public static float Press(float kg) => Lin(kg, 0f, PressV1, PressSweep);
        public static float GasPress(float gameRpm) => Running(gameRpm) ? Mathf.Lerp(GasPIdle, GasPFull, Spool(gameRpm)) : 0f;
        public static float GasP(float kg) => Lin(kg, 0f, GasPV1, PressSweep);
        /// me262_ck_layout.fuel_litres: the game's one fuel level over front 900 L + rear 900 L, the rear tank empties first
        public static float FuelFrontL(float level) => Mathf.Min(Mathf.Clamp01(level) * 2f * FuelTankL, FuelTankL);
        public static float FuelRearL(float level) => Mathf.Max(0f, Mathf.Clamp01(level) * 2f * FuelTankL - FuelTankL);
        public static float Fuel(float litres) => Lin(litres, 0f, FuelTankL, FuelSweep);
        public static float Flap(float hldPosition) => Lin(Mathf.Clamp01(hldPosition) * FlapVisualDeg, 0f, FlapV1, FlapSweep);
        public static float Turn(float yawRateDps) => Mathf.Clamp(yawRateDps * TurnDegPerDps, -TurnMax, TurnMax);
        public static float Ball(float downX, float downY) => Mathf.Clamp(-Mathf.Atan2(downX, Mathf.Max(-downY, 0.05f)) * Mathf.Rad2Deg * BallDegPerDeg, -BallMax, BallMax);
        /// repeater compass card: values painted clockwise, N up at rest; heading H comes to the lubber line when the card turns by -H
        public static float Compass(float headingDeg) => -Mathf.Repeat(headingDeg, 360f);
        /// AFN 2 homing needle: relative bearing (deg, + = right) of the nearest friendly airbase, clamped +-60 (A6M2 RDF law); 0 with none
        public static float Afn2(float headingDeg, float bearingDeg, bool have) => have ? Mathf.Clamp(Mathf.DeltaAngle(headingDeg, bearingDeg), -Afn2Max, Afn2Max) : 0f;
        public static float ClockLong(float minutes) => Mathf.Repeat(minutes * 6f, 360f);
        public static float ClockShort(float hours) => Mathf.Repeat(hours * 30f, 360f);
        /// gear lamps: red = locked up, green = locked down, both dark in transit (period practice)
        public static bool LampRed(LandingGear.GearState s) => s == LandingGear.GearState.LockedRetracted;
        public static bool LampGreen(LandingGear.GearState s) => s == LandingGear.GearState.LockedExtended;
        public static float Lag(float v, float target, float dt, float tau) => v + (target - v) * Mathf.Clamp01(dt / tau);
    }

    public partial class Plugin
    {
        const bool ME262DialsDefault = true;    // probe P2 passed live (r4_a, ur1_a): default on (handover)
        static BepInEx.Configuration.ConfigEntry<string> me262DialMode;
        static readonly string[] ME262Names = { "gauge_asi_needle", "gauge_turn_needle", "gauge_turn_ball", "gauge_vsi_needle", "gauge_alt_needle",
            "gauge_alt_needle_short", "gauge_compass_card", "gauge_afn2_needle", "gauge_clock_needle", "gauge_clock_needle_short", "gauge_flap_needle",
            "gauge_rpm_L_needle", "gauge_rpm_R_needle", "gauge_gas_L_needle", "gauge_gas_R_needle", "gauge_fuelp_L_needle", "gauge_fuelp_R_needle",
            "gauge_oilp_L_needle", "gauge_oilp_R_needle", "gauge_fuel_front_needle", "gauge_fuel_rear_needle", "gauge_gasp_L_needle", "gauge_gasp_R_needle" };
        static readonly string[] ME262Lamps = { "gauge_lamp_L_red_on", "gauge_lamp_N_red_on", "gauge_lamp_R_red_on",
            "gauge_lamp_L_green_on", "gauge_lamp_N_green_on", "gauge_lamp_R_green_on" };
        static readonly System.Reflection.FieldInfo Me262FlapPos = typeof(HighLiftDevice).GetField("position", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);

        class ME262Gauges
        {
            public Aircraft aircraft;
            public readonly Dictionary<string, Transform> t = new Dictionary<string, Transform>();
            public readonly Dictionary<string, Quaternion> rest = new Dictionary<string, Quaternion>();
            public readonly List<Transform> red = new List<Transform>(), green = new List<Transform>();
            public Turbojet engL, engR; public HighLiftDevice flap;
            public float gasL = ME262Math.GasCold, gasR = ME262Math.GasCold, ball; public Vector3 vPrev; public bool havePrev;
            public float nextBase; public Transform baseT; public string baseName; public bool haveBase;   // r5r6d: the base's Transform, read every frame
        }
        readonly Dictionary<Aircraft, ME262Gauges> me262s = new Dictionary<Aircraft, ME262Gauges>();
        readonly Dictionary<Aircraft, int> me262Misses = new Dictionary<Aircraft, int>();

        static bool ME262DialsOn
        {
            get { var m = me262DialMode != null ? me262DialMode.Value : "Auto"; return m == "On" || (m != "Off" && ME262DialsDefault); }
        }

        partial void ScanME262()
        {
            if (me262DialMode == null) me262DialMode = Config.Bind("ME262", "Dials", "Auto", "Me 262: drive the period cockpit dials and gear lamps. Auto = Off until the live probe passes; On / Off.");
            ScanME262Mach(); ScanME262Sight(); ScanME262Gear(); ScanME262GroundAim();   // r5r6c: gear-break fix (ME262Gear.cs); R4b: optional live override of the R4M sight data (ME262Sight.cs)
            if (!ME262DialsOn) return;
            foreach (var a in PassAircraft())
            {
                if (a == null || me262s.ContainsKey(a) || a.definition == null || a.definition.jsonKey != ME262Math.Key) continue;
                var g = new ME262Gauges { aircraft = a };
                var all = new HashSet<Transform>(a.GetComponentsInChildren<Transform>(true));
                if (a.partLookup != null) foreach (var part in a.partLookup) if (part != null) foreach (var pt in part.GetComponentsInChildren<Transform>(true)) all.Add(pt);
                foreach (var tr in all)
                {
                    if (System.Array.IndexOf(ME262Names, tr.name) >= 0 && !g.t.ContainsKey(tr.name)) { g.t[tr.name] = tr; g.rest[tr.name] = tr.localRotation; }
                    if (System.Array.IndexOf(ME262Lamps, tr.name) >= 0) (tr.name.Contains("_red_") ? g.red : g.green).Add(tr);
                    var tj = tr.GetComponent<Turbojet>();
                    if (tj != null) { if (a.transform.InverseTransformPoint(tj.transform.position).x < 0f) g.engL = tj; else g.engR = tj; }
                    if (g.flap == null && tr.name == "flap_in_L") g.flap = tr.GetComponent<HighLiftDevice>();
                }
                if (g.t.Count == 0) { me262Misses.TryGetValue(a, out var m); me262Misses[a] = m + 1; if (m + 1 < 10) continue; }
                me262s[a] = g;
                Logger.LogInfo($"ME262 dials attached to {a.name}: {g.t.Count}/{ME262Names.Length} movers, lamps {g.red.Count}+{g.green.Count}, engines {(g.engL != null)}/{(g.engR != null)}, flap {(g.flap != null)}");
            }
        }

        partial void DriveME262All()
        {
            if (me262s.Count == 0) return;
            List<Aircraft> dead = null;
            foreach (var kv in me262s)
            {
                if (kv.Key == null) { (dead = dead ?? new List<Aircraft>()).Add(kv.Key); continue; }
                try { DriveME262(kv.Value); } catch (System.Exception e) { Logger.LogWarning("ME262 dials: " + e.Message); (dead = dead ?? new List<Aircraft>()).Add(kv.Key); }
            }
            if (dead != null) foreach (var a in dead) me262s.Remove(a);
        }

        static void SetM(ME262Gauges g, string n, float deg)
        {
            if (g.t.TryGetValue(n, out var tr) && tr != null) tr.localRotation = g.rest[n] * Quaternion.AngleAxis(deg, Vector3.right);
        }

        static float DriveJumo(ME262Gauges g, Turbojet e, string side, float gas, float dt)
        {
            float rpm = e != null ? e.GetRPM() : 0f;
            SetM(g, "gauge_rpm_" + side + "_needle", ME262Math.Rpm(ME262Math.JumoRpm(rpm)));
            gas = ME262Math.Lag(gas, ME262Math.GasTarget(rpm), dt, ME262Math.GasTau);
            SetM(g, "gauge_gas_" + side + "_needle", ME262Math.Gas(gas));
            SetM(g, "gauge_fuelp_" + side + "_needle", ME262Math.Press(ME262Math.FuelPress(rpm)));
            SetM(g, "gauge_oilp_" + side + "_needle", ME262Math.Press(ME262Math.OilPress(rpm)));
            SetM(g, "gauge_gasp_" + side + "_needle", ME262Math.GasP(ME262Math.GasPress(rpm)));
            return gas;
        }

        static void Lamps(List<Transform> l, bool on)
        {
            var s = on ? Vector3.one : Vector3.zero;
            for (int i = 0; i < l.Count; i++) if (l[i] != null && l[i].localScale != s) l[i].localScale = s;
        }

        void DriveME262(ME262Gauges g)
        {
            var a = g.aircraft;
            if (a.disabled) return;
            var tr = a.transform;
            float dt = Mathf.Max(Time.deltaTime, 1e-4f);
            SetM(g, "gauge_asi_needle", ME262Math.Asi(a.speed, a.airDensity));
            float altM = tr.position.GlobalY();
            SetM(g, "gauge_alt_needle", ME262Math.AltLong(altM));
            SetM(g, "gauge_alt_needle_short", ME262Math.AltShort(altM));
            g.gasL = DriveJumo(g, g.engL, "L", g.gasL, dt);
            g.gasR = DriveJumo(g, g.engR, "R", g.gasR, dt);
            float lvl = a.GetFuelLevel();
            SetM(g, "gauge_fuel_front_needle", ME262Math.Fuel(ME262Math.FuelFrontL(lvl)));
            SetM(g, "gauge_fuel_rear_needle", ME262Math.Fuel(ME262Math.FuelRearL(lvl)));
            if (g.flap != null && Me262FlapPos != null) SetM(g, "gauge_flap_needle", ME262Math.Flap((float)Me262FlapPos.GetValue(g.flap)));
            var rb = a.rb;
            if (rb != null)
            {
                SetM(g, "gauge_vsi_needle", ME262Math.Vsi(rb.velocity.y));
                SetM(g, "gauge_turn_needle", ME262Math.Turn(rb.angularVelocity.y * Mathf.Rad2Deg));
                var v = rb.velocity;
                var acc = g.havePrev ? (v - g.vPrev) / dt : Vector3.zero;
                g.vPrev = v; g.havePrev = true;
                var down = tr.InverseTransformDirection(Physics.gravity - acc);
                g.ball = Mathf.Lerp(g.ball, ME262Math.Ball(down.x, down.y), Mathf.Clamp01(dt * 4f));
                SetM(g, "gauge_turn_ball", g.ball);
            }
            float hdg = tr.eulerAngles.y;
            SetM(g, "gauge_compass_card", ME262Math.Compass(hdg));
            if (Time.time >= g.nextBase)
            {   // AFN 2: nearest friendly airbase, re-chosen every 2 s. r5r6d: keep the base's Transform, not a world position: the floating origin
                // moves every transform when it shifts, so a stored Vector3 pointed the needle at a stale spot (km off) until the next refresh.
                g.nextBase = Time.time + 2f; Transform bestT = null; string bestN = null; float best = float.MaxValue;
                var hq = a.NetworkHQ;
                if (hq != null) foreach (var ab in hq.GetAirbases())
                    {
                        if (ab == null || ab.disabled) continue;
                        var ct = ab.center != null ? ab.center : ab.transform;
                        float d = (ct.position - tr.position).sqrMagnitude;
                        if (d < best) { best = d; bestT = ct; bestN = ab.name; }
                    }
                g.baseT = bestT; g.haveBase = bestT != null;
                if (bestN != g.baseName && GameManager.IsLocalAircraft(a))
                {   // one line per change of base, local player only (the r5r6d AFN probe reads it)
                    g.baseName = bestN;
                    if (bestT != null) { var t0 = bestT.position - tr.position; Logger.LogInfo($"ME262 AFN2 base {bestN} {Mathf.Sqrt(best) / 1000f:F1} km, bearing {Mathf.Repeat(Mathf.Atan2(t0.x, t0.z) * Mathf.Rad2Deg, 360f):F1}, heading {hdg:F1}, needle {ME262Math.Afn2(hdg, Mathf.Atan2(t0.x, t0.z) * Mathf.Rad2Deg, true):F1}"); }
                    else Logger.LogInfo("ME262 AFN2 base none (needle centred)");
                }
            }
            if (g.haveBase && g.baseT == null) g.haveBase = false;           // base destroyed between refreshes
            var to = g.haveBase ? g.baseT.position - tr.position : Vector3.zero;
            SetM(g, "gauge_afn2_needle", ME262Math.Afn2(hdg, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, g.haveBase && to.sqrMagnitude > 100f));
            var now = System.DateTime.Now;
            SetM(g, "gauge_clock_needle", ME262Math.ClockLong(now.Minute + now.Second / 60f));
            SetM(g, "gauge_clock_needle_short", ME262Math.ClockShort(now.Hour + now.Minute / 60f));
            Lamps(g.red, ME262Math.LampRed(a.gearState));
            Lamps(g.green, ME262Math.LampGreen(a.gearState));
        }
    }
}
