// FI-44 R3 (2026-12-13): cockpit pieces the stock prefabs cannot bind by themselves. Ship-gated until 2.0.0 (file name FI44*: left out of the public
// tree by tools/make_public_tree.py '*FI44*'). Visual only: no stock AI code, no Harmony patch, nothing written to flight values.
//
// 1 Flying seat. Fact (decompile): Aircraft.SpawnEjectingPilot spawns the stock pilotDismounted prefab, which carries its own stock seat mesh on
//   its EjectionSeat child; our fitted seat is switched off with the cockpit figure. After a landed exit EjectionSeat.BailOut leaves that stock seat
//   in the cockpit (its headbox stands 75 mm through our rear glass). So the spawned EjectionSeat gets our seat's mesh, material and child pose.
//   Game 0.35 nulls PilotDismounted.ejectionSeat right after BailOut: the left seat is then found as the EjectionSeat parented to the cockpit part.
// 2 Engine pages. Fact: the twin-jet tac screen (tacScreen_Multirole1) binds EngineTelemetry by part NAME "engine_L" / "engine_R"; our Turbojets
//   sit on the nacelle parts (EngineOnNacelle, for the damage display). They are bound here (the FD32Tac pattern).
// 3 The radar cone picture of that screen stays on for an aircraft without a radar (TacScreen.Update returns before it); switched off here.
// Own BepInPlugin, no line in any shared plugin file. Flag: [FI44] CockpitParts = Auto / On / Off; Auto = ON since 2026-12-20: the live probe
// passed in the FI-44 game test on 0.35.2 (nuclearoption-ref\study\fi44_0352_test, logs\LogOutput_prelaunch_S2_070041.log: "FI44 displays:
// 2 engine pages bound (tacScreen_Multirole1(Clone)), radar cone off True", "FI44 seat: own seat mesh on the ejected pilot" on every
// ejection, logs\c1on-c3on.txt; TargetCam switch seen; with the piece Off the stock seat headrest stood through the rear glazing after a
// landed exit). Was Auto = OFF (2026-12-17: built and checked offline only). Off still works; an exception switches the piece off.
// Seat decision (2026-12-17): in the air the flying seat may stay the stock one (it leaves at 16 kN, seen for a second, a stock look);
// the case that needs the swap is the LANDED exit: speed < 10 m/s -> BailOut leaves the stock seat in the cockpit, the figure (with our seat) is
// hidden, and the stock headbox stands 75 mm through the rear glazing, which does not open on the ground (hood only). Off = that stays visible.
using System;
using System.Collections.Generic;
using System.Reflection;
using BepInEx;
using UnityEngine;

namespace B25H.Instruments
{
    public static class FI44CockpitMath
    {
        public const string SeatChild = "EjectionSeat";
        public const float SeatWatchSeconds = 10f;
        /// Auto = ON (FI44Mach pattern): 2026-12-20 the live probe passed on game 0.35.2 (study\fi44_0352_test: engine pages bound, radar cone
        /// off, own seat on the ejected pilot, TargetCam switch); was false
        public const bool AutoOn = true;
        public static bool Active(string mode) => mode == "On" || (mode == "Auto" && AutoOn);
        /// the FI-44 part that carries the engine a stock page asks for by name; null = not one of ours
        public static string EnginePart(string engineName) => engineName == "engine_L" ? "nacelle_L" : engineName == "engine_R" ? "nacelle_R" : null;
    }

    [BepInPlugin("b25h.fi44.cockpit", "Heritage Pairs FI-44 cockpit", "2.0.0")]
    public class FI44CockpitPlugin : BaseUnityPlugin
    {
        const BindingFlags BF = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        class Craft { public Aircraft a; public Mesh seat; public Material[] mats; public Vector3 pos; public Quaternion rot; public float ejectedAt = -1f; public bool seatDone; public TacScreen bound; }
        BepInEx.Configuration.ConfigEntry<string> mode;
        readonly List<Craft> list = new List<Craft>();
        float nextScan, nextTac;
        bool broken;

        void Awake()
        {
            mode = Config.Bind("FI44", "CockpitParts", "Auto", "FI-44: own seat on the ejected pilot, engine pages of the displays. Auto = On (the live probe passed on 0.35.2, 2026-12-20); On / Off (Off = the stock seat stands through the rear glazing after a landed exit).");
        }

        void Update()
        {
            if (broken || !FI44CockpitMath.Active(mode.Value)) return;
            try
            {
                float now = Time.unscaledTime;
                if (now >= nextScan) { nextScan = now + 2f; Scan(); }
                bool tac = now >= nextTac; if (tac) nextTac = now + 0.5f;
                for (int i = 0; i < list.Count; i++)
                {
                    var c = list[i];
                    if (c.a == null) continue;
                    if (!c.seatDone) WatchSeat(c, now);
                    if (tac) BindTac(c);
                }
            }
            catch (Exception e) { broken = true; Logger.LogWarning("FI44 cockpit parts disabled: " + e.Message); }
        }

        void Scan()
        {
            list.RemoveAll(x => x.a == null);
            foreach (var a in UnitRegistry.allAircraft)
            {
                if (a == null || a.definition == null || a.definition.jsonKey != FI44MachMath.Key || list.Exists(x => x.a == a)) continue;
                var c = new Craft { a = a, seatDone = true };
                var p = a.pilots != null && a.pilots.Length > 0 ? a.pilots[0] : null;
                var s = p != null ? p.transform.Find(FI44CockpitMath.SeatChild) : null;
                var mf = s != null ? s.GetComponent<MeshFilter>() : null; var mr = s != null ? s.GetComponent<MeshRenderer>() : null;
                if (mf != null && mr != null && mf.sharedMesh != null)
                { c.seat = mf.sharedMesh; c.mats = mr.sharedMaterials; c.pos = s.localPosition; c.rot = s.localRotation; c.seatDone = p.ejected; }
                list.Add(c);
            }
        }

        // only after Pilot.ejected turns true, and for at most SeatWatchSeconds: PilotDismounted.Setup puts the spawned pilot in UnitRegistry.allUnits one
        // physics step after the spawn (at the end of the list). No scene search: the 1.8.10 rule (Scan1810.cs, the lag fix)
        void WatchSeat(Craft c, float now)
        {
            var p = c.a.pilots[0];
            if (p == null) { c.seatDone = true; return; }
            if (!p.ejected) return;
            if (c.ejectedAt < 0f) c.ejectedAt = now;
            if (now - c.ejectedAt > FI44CockpitMath.SeatWatchSeconds) { c.seatDone = true; Logger.LogInfo("FI44 seat: no ejected pilot found"); return; }
            var units = UnitRegistry.allUnits;
            for (int i = units.Count - 1; i >= 0; i--)
            {
                var d = units[i] as PilotDismounted;
                if (d == null || !d.parentUnit.Equals(c.a.persistentID)) continue;
                var es = typeof(PilotDismounted).GetField("ejectionSeat", BF)?.GetValue(d) as EjectionSeat;
                // 2026-12-18: game 0.35 PilotDismounted.Setup sets ejectionSeat = null right after BailOut (landed exit), so the field no longer
                // finds the seat left in the cockpit: fall back to the EjectionSeat that BailOut parented straight to the cockpit part
                // (our fitted seat sits under the Pilot transform, not directly under the part, so it is not picked)
                if (es == null) es = LeftSeat(c.a.pilots[0]);
                c.seatDone = true;
                if (es == null) return;
                var mf = es.GetComponent<MeshFilter>(); var mr = es.GetComponent<MeshRenderer>();
                if (mf == null || mr == null) return;
                mf.sharedMesh = c.seat; mr.sharedMaterials = c.mats;
                if (es.transform.parent == d.transform) { es.transform.localPosition = c.pos; es.transform.localRotation = c.rot; }
                else if (c.a.pilots[0] != null) es.transform.SetPositionAndRotation(c.a.pilots[0].transform.TransformPoint(c.pos), c.a.pilots[0].transform.rotation * c.rot);   // already left in the cockpit (landed exit)
                Logger.LogInfo($"FI44 seat: own seat mesh on the ejected pilot, {now - c.ejectedAt:F2} s after the ejection flag");
                return;
            }
        }

        static EjectionSeat LeftSeat(Pilot p)
        {
            var cp = p != null ? p.GetUnitPart() : null;
            if (cp == null) return null;
            foreach (var s in cp.GetComponentsInChildren<EjectionSeat>(true))
                if (s != null && s.transform.parent == cp.transform) return s;
            return null;
        }

        void BindTac(Craft c)
        {
            if (c.a.disabled || !GameManager.IsLocalAircraft(c.a)) return;
            var t = c.a.GetComponentInChildren<TacScreen>(true);
            if (t == null || t == c.bound) return;
            var ty = typeof(EngineTelemetry); var fe = ty.GetField("engineInterface", BF); var fn = ty.GetField("engineName", BF);
            var tels = t.GetComponentsInChildren<EngineTelemetry>(true);
            foreach (var e in tels)                                   // Start runs on the first frame and sets 'aircraft': wait for it
                if (ty.GetField("aircraft", BF)?.GetValue(e) as Aircraft == null) return;
            c.bound = t; int n = 0;
            foreach (var e in tels)
            {
                if (fe.GetValue(e) as UnityEngine.Object != null) continue;
                var part = FI44CockpitMath.EnginePart(fn.GetValue(e) as string);
                if (part == null) continue;
                foreach (var u in c.a.partLookup)
                {
                    if (u == null || u.name != part) continue;
                    var eng = u.GetComponent<IEngine>();
                    if (eng == null) break;
                    fe.SetValue(e, eng);
                    ty.GetField("displayPower", BF)?.SetValue(e, eng is IPowerSource);
                    ty.GetField("displayPitch", BF)?.SetValue(e, eng is IPitchTelemetry);
                    // the two handlers Start would have added (EngineTelemetry.OnDestroy takes them off again)
                    eng.OnEngineDisable += (Action)Delegate.CreateDelegate(typeof(Action), e, ty.GetMethod("EngineTelemetry_OnEngineFailure", BF));
                    eng.OnEngineDamage += (Action)Delegate.CreateDelegate(typeof(Action), e, ty.GetMethod("EngineTelemetry_OnEngineDamage", BF));
                    e.enabled = true; n++;
                    break;
                }
            }
            bool cone = false;
            if (c.a.radar == null)
            {
                var rc = typeof(TacScreen).GetField("radarCone", BF)?.GetValue(t) as Behaviour;
                if (rc != null) { rc.enabled = false; cone = true; }
            }
            Logger.LogInfo($"FI44 displays: {n} engine pages bound ({t.name}), radar cone off {cone}");
        }
    }
}
