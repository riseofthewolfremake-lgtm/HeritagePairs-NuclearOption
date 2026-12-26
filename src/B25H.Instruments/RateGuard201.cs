// B25H.Instruments 2.0.1: a joined multiplayer player's gun turrets and gun hits stay inside the game's own network limits.
//
// Cause of the 2.0.0 "error flood" (game 0.35.4, read as reference only): a turret under pilot control, without a target, in cockpit view, reports
// its direction to the server every 0.2 s through Aircraft.SetTurretVector. The B-17G's "Flexible guns" station has five such turrets, about 25
// reports a second. For a player who joined somebody else's game the network layer allows 20 a second (100 in reserve) and then THROWS inside
// Turret.FixedUpdate, before the turret's timer is set and before it aims: all five retry on every physics step, about 250 exceptions a second,
// and the reserve can never recover. Hosts and single player use another path without a limit.
//
// The same layer limits hit reports (Unit.CmdClaimHit: 20 a second, 400 in reserve). A refused hit throws before the bullet is taken away, so that
// bullet hits, and throws, again on every step.
//
// Fix, only on a client that is not the server:
//   - turret directions: the report names the STATION, and the server hands it to every turret of that station. One report per station per 0.19 s
//     therefore carries everything; the others are left out. A reserve below the game's own is the second layer.
//   - hit reports: one over the limit is left out (the game would refuse it anyway); the bullet then ends normally.
// Flag: config [Network] RateGuard201 = Auto (build default) / On / Off. Any exception disables the guard for the session (stock behaviour).
using System;
using System.Reflection;
using UnityEngine;

namespace B25H.Instruments
{
    /// a reserve of calls that fills up again with time (no Unity scene needed: the offline tests drive it with their own clock)
    public sealed class CallReserve201
    {
        readonly float perSecond, max;
        float left, last;
        public CallReserve201(float perSecond, float max) { this.perSecond = perSecond; this.max = max; left = max; last = float.NegativeInfinity; }
        public bool Take(float now)
        {
            if (now > last && !float.IsNegativeInfinity(last)) left = Mathf.Min(max, left + (now - last) * perSecond);
            last = now;
            if (left < 1f) return false;
            left -= 1f; return true;
        }
    }

    public static class RateGuardMath201
    {
        public const float VectorEvery = 0.19f;                             // the game's own interval is "more than 0.2 s" per turret
        public const float VectorPerSecond = 18f, VectorMax = 60f;          // game: 20 a second, 100 in reserve
        public const float HitPerSecond = 18f, HitMax = 360f;               // game: 20 a second, 400 in reserve
        /// a second report for the same station inside the interval says nothing new
        public static bool Repeat(int unit, int station, float now, int lastUnit, int lastStation, float lastTime)
            => unit == lastUnit && station == lastStation && now >= lastTime && now - lastTime < VectorEvery;
    }

    public partial class Plugin
    {
        const bool RateGuardDefault201 = true;
        static BepInEx.Configuration.ConfigEntry<string> rateGuardMode;
        static bool rateGuardBroken;
        static CallReserve201 vectorReserve201 = new CallReserve201(RateGuardMath201.VectorPerSecond, RateGuardMath201.VectorMax);
        static CallReserve201 hitReserve201 = new CallReserve201(RateGuardMath201.HitPerSecond, RateGuardMath201.HitMax);
        static int rgUnit, rgStation = -1; static float rgTime = -1f; static bool rgHitSaid, rgVectorSaid;

        void PatchRateGuard201()
        {
            rateGuardMode = Config.Bind("Network", "RateGuard201", "Auto", "2.0.1: as a joined multiplayer player, turret directions and gun hits are reported no faster than the game's network limits allow (stops the error flood of 2.0.0). Auto = build default, On, Off.");
            if (rateGuardMode.Value == "Off" || (rateGuardMode.Value != "On" && !RateGuardDefault201)) { Logger.LogInfo("2.0.1 network rate guard: off (config [Network] RateGuard201)"); return; }
            const BindingFlags f = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
            var h = new HarmonyLib.Harmony("b25h.instruments.rateguard201"); string on = "";
            try
            {
                var m = typeof(Aircraft).GetMethod("SetTurretVector", f, null, new[] { typeof(byte), typeof(Vector3) }, null);
                if (m == null) Logger.LogWarning("2.0.1 network rate guard: Aircraft.SetTurretVector not found");
                else { h.Patch(m, prefix: new HarmonyLib.HarmonyMethod(typeof(Plugin).GetMethod(nameof(TurretVectorPrefix201), BindingFlags.Static | BindingFlags.NonPublic))); on += " turret directions"; }
            }
            catch (Exception e) { Logger.LogWarning("2.0.1 network rate guard, turret directions disabled: " + e.Message); }
            try
            {
                var m = typeof(Unit).GetMethod("CmdClaimHit", f);
                if (m == null) Logger.LogWarning("2.0.1 network rate guard: Unit.CmdClaimHit not found");
                else { h.Patch(m, prefix: new HarmonyLib.HarmonyMethod(typeof(Plugin).GetMethod(nameof(ClaimHitPrefix201), BindingFlags.Static | BindingFlags.NonPublic))); on += on == "" ? " gun hits" : ", gun hits"; }
            }
            catch (Exception e) { Logger.LogWarning("2.0.1 network rate guard, gun hits disabled: " + e.Message); }
            if (on != "") Logger.LogInfo("2.0.1 network rate guard on:" + on);
        }

        static bool TurretVectorPrefix201(Aircraft __instance, byte weaponStationIndex)
        {
            if (rateGuardBroken) return true;
            try
            {
                if (__instance.IsServer || !__instance.HasAuthority) return true;   // single player and host: no limit there; not ours: the game sends nothing
                float now = Time.unscaledTime; int id = __instance.GetInstanceID();
                if (RateGuardMath201.Repeat(id, weaponStationIndex, now, rgUnit, rgStation, rgTime)) return false;
                if (!vectorReserve201.Take(now))
                {
                    if (!rgVectorSaid) { rgVectorSaid = true; Log.LogInfo("2.0.1 network rate guard: turret directions held back (reserve used up)"); }
                    return false;
                }
                rgUnit = id; rgStation = weaponStationIndex; rgTime = now;
            }
            catch (Exception e) { rateGuardBroken = true; Log.LogWarning("2.0.1 network rate guard disabled: " + e.Message); }
            return true;
        }

        static bool ClaimHitPrefix201(Unit __instance)
        {
            if (rateGuardBroken) return true;
            try
            {
                if (__instance.IsServer || !__instance.HasAuthority) return true;
                if (hitReserve201.Take(Time.unscaledTime)) return true;
                if (!rgHitSaid) { rgHitSaid = true; Log.LogInfo("2.0.1 network rate guard: gun hits over the game's limit left out"); }
                return false;
            }
            catch (Exception e) { rateGuardBroken = true; Log.LogWarning("2.0.1 network rate guard disabled: " + e.Message); }
            return true;
        }
    }
}
