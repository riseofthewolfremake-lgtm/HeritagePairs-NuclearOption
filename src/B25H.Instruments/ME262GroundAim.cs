// Me 262 R8d (released 2.0.0 for game 0.35; ship-gated before): the r8a game-test fixes that need code (docs/me262_r8_mechanics.md 8).
//  * GroundRocketAim (F1): the stock lead pip (ControlsFilter.AimAssist.CalcAim) fires from Weapons[0] (the OUTERMOST rail, 3.3-3.7 m off the
//    centreline) with the fitted v0 / grav of the info and one correction step; the Panzerblitz ripples landed left and short. For the
//    Panzerblitz infos only, against ground targets only, a postfix replaces its aim point with our own solution: the rocket's own physics
//    (Missile mass, motor, finArea, dragCurve read from the prefab, rail throw from the rail) from the mean LOADED rail, launched along the mean
//    rail forward, Newton on that forward until the rocket passes through the target at mid-ripple (target velocity horizontal). The pip is drawn
//    where the HUD boresight point (aircraft + forward x 3000 m) has to be, seen from the camera. The same piece toes each Panzerblitz rail in by
//    a further ToeExtraDeg (one rack prefab serves both wings, so the sign comes from the rail's side: done at run time), which pulls the two rack
//    patterns together (model: 3.8 m -> 1.4 m apart at 350 m). The R4M is untouched.
//  * AiGroundRocketPass (F2): AIPilotCombatModes.UseMissiles breaks off whenever a line along velocity x 5 s hits the ground: any dive at a
//    ground target inside ~1000 m. For an ME262 on a Panzerblitz station the horizon becomes AiHorizonS (2 s) by a transpiler on that constant.
//  * UnguidedCardLabel (F6): the loadout card prints MissileSeeker.GetSeekerType(); our rockets carry a LaserSeeker (it deploys the fins) and
//    read "Laser". For prefabs whose definition key starts ME262_ the label reads "Unguided". Card text only.
// r8e (after the r8b game retest, docs/me262_r8_mechanics.md 9):
//  * GroundRocketAim and UnguidedCardLabel passed their probes (R8d-1, R8d-3): Auto = On.
//  * GroundRocketHullAim (new, Auto = Off until probe R8e-3): the solver aims at the centre of the target's root BoxCollider (the hull) instead of the
//    unit origin. A stock vehicle's origin is its hull top deck, so the r8b ripples passed the hull edge 0.4-0.65 m above the deck and hit the
//    turret (MBT1 1450 > PB 2 1150) or the deck at 78 deg (max(cos, 0.5) x 1150 < 950): a Spearhead survived 11 hits.
//  * AiGroundRocketPass (Auto = Off until probe R8e-2; r8b probe R8d-2 FAILED: 0 launches) now also (a) lets an ME262 on a Panzerblitz station enter and
//    keep the rocket attack from AiEntryRange (3000 m) while the info maxRange (650 m) stays the FIRE range: FlyToTarget / UseMissiles share one
//    maxRange, and at 650 m from 600 m up the target was 70+ deg below the nose, so the AI never dived (UseMissiles aims at the target only
//    inside 20 deg); (b) while it dives at the target sets ignoreCollision = true and aimVelocity = false for the whole dive. This goes beyond
//    stock: UseFixedGuns sets aimVelocity = false but ignoreCollision only while targetAngle > 5 or the closing time < 3 s (:702). The autopilot's
//    own terrain warning (velocity x 5 s) otherwise lifts the nose off the target inside ~1000 m. During the dive the only ground guard is the
//    2 s line check (once a second); the dive ends once the pass has fired (see the review fixes below).
//  * the toe log line has its own counter.
// r8e review fixes (mechanics review of r8e, docs/me262_r8_mechanics.md 9.4-9.6):
//  * logs: the 'PB AIM' line was written on every re-solve (20 per second) against a session-long cap of 60 shared with 'PB HULL', so the lines ran
//    out after about 3 s of aiming in the first run. Now: at most one AIM line per second per sight (AimCache.nextLog), a per-mission cap, PB HULL
//    has its own counter, and every counter and per-mission cache is reset when a new mission loads (Time.timeSinceLevelLoad goes backwards).
//  * the dive goes beyond stock: stock UseFixedGuns sets ignoreCollision only while targetAngle > 5 or the closing time < 3 s; this piece sets it
//    for the whole Panzerblitz dive (from up to 3000 m, target within 20 deg). The only ground guard during the dive is the 2 s line check (once a
//    second). So the dive now ends as soon as the pass has fired and the salvo is done: ignoreCollision false, aimVelocity true, breakOffTimer 5,
//    SetCombatMode(BreakOffAttack) (what the stock code does after a launch inside minRange x 2, AIPilotCombatModes :919-927).
//  * a broken piece clears ignoreCollision on every aircraft it had set it on; the hull offset is cached in the unit's local frame.
// r8g (2026-12-12, USER DECISION: the AI rocket fixes made the Me 262 AI worse; the weak AI rocket attack is a stock Nuclear Option limit):
//  * AiGroundRocketPass is NOT patched into the game at all unless the config value is exactly "On" when the plugin first scans (default Off; Auto
//    counts as Off). With it Off no AI method (UseMissiles, FlyToTarget, BreakOffAttack) is touched: the AI flies the stock code.
//  * GroundRocketAim stays (player only): the pip postfix runs inside ControlsFilter.AimAssist.CalcAim, which the game calls only from
//    AimAssist.GetAim <- ControlsFilter.GetAim <- HUDBoresightState.DisplayLead / TargetScreenUI.Update (the player's HUD); the AI never calls it.
//    The extra rail toe-in is now applied only to aircraft flown by a player (Aircraft.Player != null): AI Me 262s keep the plain rack.
// Each piece: own config key; Auto follows the code default below; any exception turns that piece off.
// Pure maths in ME262GroundAimMath, mirrored in tools/flightmodel/me262_r8d_aim.py and pinned by tools/stub_tests_me262_r8d.py.
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace B25H.Instruments
{
    public static class ME262GroundAimMath
    {
        public const float Dt = 0.01f, TMax = 4.0f, Eps = 0.002f, Tol = 0.05f, G = 9.81f;
        public const int Iters = 6;
        public const float ToeExtraDeg = 0.45f;     // me262_r8d_aim.EXTRA_TOE
        public const float AiHorizonS = 2.0f;       // stock 5 s
        public const float StockHorizonS = 5.0f;
        public const float AiEntryRange = 3000f;    // r8e: rocket attack entry / stay range for the AI (fire range stays the info maxRange, 650 m); model tools/flightmodel/me262_r8e.py
        public const float AiDiveAngle = 20f;       // UseMissiles: followTerrain = targetAngle > 20 (the AI aims at the target only inside it)
        public const float MaxHullOffset = 2f;      // r8e: a root box centre further than this from the unit origin is not a hull (ships, buildings): aim at the origin
        public const int FlyToTargetRangeSites = 5; // FlyToTarget reads targetRequirements.maxRange 5 times (missile, laser x1.2, gun x2, jammer, energy x1.2)
        public const float Period = 0.05f;          // re-solve at 20 Hz; the pip is re-projected every call
        public const float AimLogPeriod = 1.0f;     // r8e review: at most one 'PB AIM' line per second per sight
        public const int AimLogCap = 300, HullLogCap = 60, AiLogCap = 40, ToeLogCap = 20;   // per mission (reset when a new mission loads)
        public const float LevelResetSlack = 0.5f;
        public static readonly string[] Infos = { "ME262_pb2_info", "ME262_pb3_info" };

        public struct Rocket { public float mass, thrust, burn, fuel, finArea; public System.Func<float, float> drag; }

        public static bool ModeOn(string mode, bool autoDefault) => mode == "On" || (mode != "Off" && autoDefault);
        /// <summary>r8g: the AI rocket pass is patched / active only for the exact value "On" (Auto and Off = not patched)</summary>
        public static bool AiPassExplicitOn(string mode) => mode == "On";
        /// <summary>r8g: the extra rail toe-in is for player-flown aircraft only</summary>
        public static bool ToeThisAircraft(bool hasPlayer) => hasPlayer;
        public static bool IsGroundInfo(string infoName) => infoName == Infos[0] || infoName == Infos[1];
        public static float HalfRipple(int loaded, float fireInterval) => Mathf.Max(0, loaded - 1) * 0.5f * fireInterval;
        /// <summary>yaw (deg, about aircraft up) that turns a rail on side localX further toward the centreline</summary>
        public static float ToeYaw(float localX, float extraDeg) => localX < 0f ? extraDeg : (localX > 0f ? -extraDeg : 0f);
        public static Vector3 Horizontal(Vector3 v) => v.magnitude < 1f ? Vector3.zero : new Vector3(v.x, 0f, v.z);
        /// <summary>r8e: aim offset from the unit origin to its hull centre (root BoxCollider centre, world); zero when implausibly far</summary>
        public static Vector3 HullOffset(Vector3 boxCentreWorld, Vector3 rootPos) { Vector3 d = boxCentreWorld - rootPos; return d.magnitude <= MaxHullOffset ? d : Vector3.zero; }
        /// <summary>r8e: the AI's rocket-attack range test value: AiEntryRange for an ME262 Panzerblitz pass, else the stock maxRange</summary>
        public static float EntryRange(float stock, bool pbPass) => pbPass ? Mathf.Max(stock, AiEntryRange) : stock;
        /// <summary>r8e: the AI is diving at the target (UsingMissiles and the target inside 20 deg of the nose: the stock followTerrain = false branch)</summary>
        public static bool Diving(bool usingMissiles, float targetAngle) => usingMissiles && targetAngle <= AiDiveAngle;
        /// <summary>r8e review: a new mission (or scene) loaded: Time.timeSinceLevelLoad went backwards</summary>
        public static bool LevelRestarted(float now, float last) => now + LevelResetSlack < last;
        /// <summary>r8e review: the dive ends once this pass has fired (a launch at or after the dive start) and the salvo is over</summary>
        public static bool PassFired(float lastFired, float diveStart, bool salvoInProgress) => lastFired >= diveStart && !salvoInProgress;

        /// <summary>the rocket from p along body axis b (velocity v0 at release) vs the target tg moving vt: miss vector (rocket - target) at the
        /// closest approach and its time. Missile.ApplyAero: drag = dragCurve(angle rad) x rho v^2 / 2 x finArea against the velocity; thrust on
        /// the body axis (no torque: the axis stays b); motor mass burns off; gravity.</summary>
        public static Vector3 Miss(Vector3 p, Vector3 b, Vector3 v0, Vector3 tg, Vector3 vt, Rocket r, float rho, out float tof)
        {
            Vector3 v = v0; float m = r.mass, fuel = r.fuel, rate = r.burn > 0f ? r.fuel / r.burn : 0f, t = 0f;
            float best = float.MaxValue; Vector3 bestD = p - tg; tof = 0f;
            while (t < TMax)
            {
                float F = 0f;
                if (fuel > 0f) { fuel -= rate * Dt; m -= rate * Dt; F = r.thrust; }
                float sp = v.magnitude;
                float ang = Mathf.Acos(Mathf.Clamp(Vector3.Dot(b, v) / Mathf.Max(sp, 1e-6f), -1f, 1f));
                float D = r.drag(ang) * rho * sp * sp * 0.5f * r.finArea;
                Vector3 a = b * (F / m) - v / Mathf.Max(sp, 1e-6f) * (D / m) + Vector3.down * G;
                v += a * Dt; Vector3 pn = p + v * Dt, tn = tg + vt * Dt;
                Vector3 d0 = p - tg, dd = (pn - tn) - d0; float den = Vector3.Dot(dd, dd);
                float s = den < 1e-12f ? 0f : Mathf.Clamp01(-Vector3.Dot(d0, dd) / den);
                Vector3 dm = d0 + dd * s;
                if (dm.magnitude < best) { best = dm.magnitude; bestD = dm; tof = t + s * Dt; }
                else if (t > 0.1f) break;
                p = pn; tg = tn; t += Dt;
            }
            return bestD;
        }

        /// <summary>Newton on the launch axis b (two angles) until the closest-approach miss is under Tol. b0 = warm start.</summary>
        public static Vector3 Solve(Vector3 p, Vector3 b0, Vector3 v0, Vector3 tg, Vector3 vt, Rocket r, float rho, out Vector3 miss, out int iters)
        {
            Vector3 b = b0.normalized; miss = Vector3.zero; iters = 0;
            for (int k = 0; k < Iters; k++)
            {
                miss = Miss(p, b, v0, tg, vt, r, rho, out _); iters = k + 1;
                if (miss.magnitude < Tol) break;
                Vector3 e1 = Vector3.Cross(b, Vector3.up); if (e1.sqrMagnitude < 1e-8f) break; e1.Normalize(); Vector3 e2 = Vector3.Cross(e1, b);
                float r0 = Vector3.Dot(miss, e1), r1 = Vector3.Dot(miss, e2);
                Vector3 m1 = Miss(p, (b + e1 * Eps).normalized, v0, tg, vt, r, rho, out _), m2 = Miss(p, (b + e2 * Eps).normalized, v0, tg, vt, r, rho, out _);
                float j00 = (Vector3.Dot(m1, e1) - r0) / Eps, j10 = (Vector3.Dot(m1, e2) - r1) / Eps, j01 = (Vector3.Dot(m2, e1) - r0) / Eps, j11 = (Vector3.Dot(m2, e2) - r1) / Eps;
                float det = j00 * j11 - j01 * j10; if (Mathf.Abs(det) < 1e-9f) break;
                float x0 = (-r0 * j11 + r1 * j01) / det, x1 = (-j00 * r1 + j10 * r0) / det;
                b = (b + e1 * x0 + e2 * x1).normalized;
            }
            return b;
        }

        /// <summary>where the pip goes: the point at the target's distance from the camera, on the line camera -> (aircraft + b x 3000 m), the
        /// point HUDBoresightState draws the boresight at.</summary>
        public static Vector3 Pip(Vector3 cam, Vector3 aircraftPos, Vector3 b, Vector3 target)
        {
            Vector3 bp = aircraftPos + b * 3000f; return cam + (bp - cam).normalized * (target - cam).magnitude;
        }
    }

    public partial class Plugin
    {
        // r8e: R8d-1 (aim) and R8d-3 (card) PASSED in the r8b retest -> Auto = On; the AI pass (R8d-2 FAILED, reworked) and the new hull aim stay Off until R8e-2 / R8e-3
        const bool ME262GroundAimDefault = true, ME262AiPassDefault = false, ME262LabelDefault = true, ME262HullAimDefault = false;
        static BepInEx.Configuration.ConfigEntry<string> me262AimMode, me262AiPassMode, me262LabelMode, me262HullMode;
        static bool me262AiPassPatched;   // r8g: true only when AiGroundRocketPass was exactly "On" at start and the AI patches went in
        static bool me262AimPatched, me262AimBroken, me262AiPassBroken, me262LabelBroken;
        static int me262AimLogs, me262ToeLogs, me262AiLogs, me262HullLogs;
        static float me262LastLevelT = -1f;
        static readonly Dictionary<int, Vector3> me262HullOff = new Dictionary<int, Vector3>();   // r8e review: LOCAL offset (unit frame)
        static readonly Dictionary<int, float> me262AiDiving = new Dictionary<int, float>();     // AI id -> dive start (timeSinceLevelLoad)
        static readonly Dictionary<int, AIPilotCombatModes> me262AiDivers = new Dictionary<int, AIPilotCombatModes>();
        static System.Reflection.FieldInfo aiAttackMode, aiIgnoreColl, aiAimVel, aiTargetAngle, aiTargetDist, trMaxRange, aiLastFired, aiBreakOffTimer;
        static System.Reflection.MethodInfo aiSetCombatMode;
        static object aiUsingMissiles, aiBreakOffMode;
        static readonly HashSet<int> me262Toed = new HashSet<int>();
        static System.Type aimAssistT;
        static System.Reflection.FieldInfo aaAim, aaImpact, aaCcip, aaTgtVec, mmRailSpeed, mmRailVector, misMass, misFin, misMotors, misDrag, pbAircraft;
        static readonly Dictionary<WeaponInfo, ME262GroundAimMath.Rocket> me262Rockets = new Dictionary<WeaponInfo, ME262GroundAimMath.Rocket>();
        class AimCache { public float next, nextLog; public Vector3 bLocal, miss; public bool ok; }
        static readonly Dictionary<object, AimCache> me262AimCache = new Dictionary<object, AimCache>();

        static bool ME262AimOn => me262AimMode != null && !me262AimBroken && ME262GroundAimMath.ModeOn(me262AimMode.Value, ME262GroundAimDefault);
        static bool ME262AiPassOn => me262AiPassPatched && me262AiPassMode != null && !me262AiPassBroken && ME262GroundAimMath.AiPassExplicitOn(me262AiPassMode.Value);
        static bool ME262LabelOn => me262LabelMode != null && !me262LabelBroken && ME262GroundAimMath.ModeOn(me262LabelMode.Value, ME262LabelDefault);
        // r8e review: Time.timeSinceLevelLoad went backwards -> a new mission: reset the log counters and the per-mission caches (the AimCache 'next'
        // times of the old mission would otherwise hold the re-solve off until the new clock caught up)
        static void ME262LevelCheck()
        {
            float now = Time.timeSinceLevelLoad;
            if (ME262GroundAimMath.LevelRestarted(now, me262LastLevelT))
            {
                me262AimLogs = me262ToeLogs = me262AiLogs = me262HullLogs = 0;
                me262AimCache.Clear(); me262HullOff.Clear(); me262AiDiving.Clear(); me262AiDivers.Clear();
                Log.LogInfo("ME262 ground aim: new mission, log counters and caches reset");
            }
            me262LastLevelT = now;
        }

        static bool ME262HullOn => ME262AimOn && me262HullMode != null && ME262GroundAimMath.ModeOn(me262HullMode.Value, ME262HullAimDefault);

        void ScanME262GroundAim()
        {
            if (me262AimMode == null)
            {
                me262AimMode = Config.Bind("ME262", "GroundRocketAim", "Auto", "Me 262 (r8d): Panzerblitz lead pip from the rocket's own physics + rails toed in a further 0.45 deg. Auto = On (probe R8d-1 passed); On / Off.");
                me262AiPassMode = Config.Bind("ME262", "AiGroundRocketPass", "Off", "Me 262 (r8e; r8g: OFF by user decision 12-12): experimental AI Panzerblitz attack (dive from 3000 m, fire inside 650 m, terrain warning off while diving). Only the exact value On patches it into the game (read once at start, restart to change); Off / Auto = not patched, the AI flies the stock code.");
                me262LabelMode = Config.Bind("ME262", "UnguidedCardLabel", "Auto", "Me 262 (r8d): loadout card guidance reads 'Unguided' for the Me 262 rockets (stock text 'Laser'). Auto = On (probe R8d-3 passed); On / Off.");
                me262HullMode = Config.Bind("ME262", "GroundRocketHullAim", "Auto", "Me 262 (r8e): with GroundRocketAim, the Panzerblitz pip aims at the hull centre of a ground vehicle instead of its origin (the hull top deck). Auto = Off until probe R8e-3; On / Off.");
            }
            if (!me262AimPatched)
            {
                me262AimPatched = true;
                PatchME262GroundAim();
            }
            if (ME262AimOn) ToeME262Rails();
        }

        void PatchME262GroundAim()
        {
            var t = typeof(Plugin); var bf = System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic;
            var h = new HarmonyLib.Harmony("b25h.instruments.me262groundaim");
            try
            {
                aimAssistT = HarmonyLib.AccessTools.Inner(typeof(ControlsFilter), "AimAssist");
                var calc = aimAssistT == null ? null : HarmonyLib.AccessTools.Method(aimAssistT, "CalcAim");
                aaAim = HarmonyLib.AccessTools.Field(aimAssistT, "accurateAimpoint"); aaImpact = HarmonyLib.AccessTools.Field(aimAssistT, "accurateImpactPoint");
                aaCcip = HarmonyLib.AccessTools.Field(aimAssistT, "ccipVector"); aaTgtVec = HarmonyLib.AccessTools.Field(aimAssistT, "targetVector");
                mmRailSpeed = HarmonyLib.AccessTools.Field(typeof(MountedMissile), "railSpeed"); mmRailVector = HarmonyLib.AccessTools.Field(typeof(MountedMissile), "railVector");
                misMass = HarmonyLib.AccessTools.Field(typeof(Missile), "mass"); misFin = HarmonyLib.AccessTools.Field(typeof(Missile), "finArea");
                misMotors = HarmonyLib.AccessTools.Field(typeof(Missile), "motors"); misDrag = HarmonyLib.AccessTools.Field(typeof(Missile), "dragCurve");
                if (calc == null || aaAim == null || aaImpact == null || aaCcip == null || aaTgtVec == null || mmRailSpeed == null || mmRailVector == null || misMass == null || misFin == null || misMotors == null || misDrag == null)
                { me262AimBroken = true; Logger.LogWarning("ME262 ground rocket aim: AimAssist.CalcAim / fields not found, piece off"); }
                else
                {
                    h.Patch(calc, postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262CalcAimPostfix), bf)));
                    Logger.LogInfo($"ME262 ground rocket aim patched (mode {me262AimMode.Value}, default {(ME262GroundAimDefault ? "On" : "Off")})");
                }
            }
            catch (System.Exception e) { me262AimBroken = true; Logger.LogWarning("ME262 ground rocket aim disabled: " + e.Message); }
            // r8g (user decision 12-12): no AI method is patched unless AiGroundRocketPass is exactly "On"
            if (!ME262GroundAimMath.AiPassExplicitOn(me262AiPassMode.Value))
                Logger.LogInfo($"ME262 AI rocket pass NOT patched (mode {me262AiPassMode.Value}; only On patches it): the AI flies the stock code");
            else try
            {
                var cm = typeof(AIPilotCombatModes);
                var um = HarmonyLib.AccessTools.Method(cm, "UseMissiles"); var ft = HarmonyLib.AccessTools.Method(cm, "FlyToTarget"); var bo = HarmonyLib.AccessTools.Method(cm, "BreakOffAttack");
                pbAircraft = HarmonyLib.AccessTools.Field(typeof(PilotBaseState), "aircraft");
                aiAttackMode = HarmonyLib.AccessTools.Field(cm, "attackMode"); aiIgnoreColl = HarmonyLib.AccessTools.Field(cm, "ignoreCollision");
                aiAimVel = HarmonyLib.AccessTools.Field(cm, "aimVelocity"); aiTargetAngle = HarmonyLib.AccessTools.Field(cm, "targetAngle");
                aiTargetDist = HarmonyLib.AccessTools.Field(cm, "targetDist"); trMaxRange = HarmonyLib.AccessTools.Field(typeof(TargetRequirements), "maxRange");
                aiLastFired = HarmonyLib.AccessTools.Field(cm, "lastFiredTime"); aiBreakOffTimer = HarmonyLib.AccessTools.Field(cm, "breakOffTimer");
                bool modeEnum = aiAttackMode != null && aiAttackMode.FieldType.IsEnum;
                aiUsingMissiles = modeEnum && System.Enum.IsDefined(aiAttackMode.FieldType, "UsingMissiles") ? System.Enum.Parse(aiAttackMode.FieldType, "UsingMissiles") : null;
                aiBreakOffMode = modeEnum && System.Enum.IsDefined(aiAttackMode.FieldType, "BreakOffAttack") ? System.Enum.Parse(aiAttackMode.FieldType, "BreakOffAttack") : null;
                aiSetCombatMode = modeEnum ? HarmonyLib.AccessTools.Method(cm, "SetCombatMode", new[] { aiAttackMode.FieldType }) : null;
                if (um == null || ft == null || bo == null || pbAircraft == null || aiAttackMode == null || aiIgnoreColl == null || aiAimVel == null || aiTargetAngle == null || aiTargetDist == null || trMaxRange == null || aiUsingMissiles == null
                    || aiLastFired == null || aiBreakOffTimer == null || aiBreakOffMode == null || aiSetCombatMode == null)
                { me262AiPassBroken = true; Logger.LogWarning("ME262 AI rocket pass: UseMissiles / FlyToTarget / fields not found, piece off"); }
                else
                {
                    h.Patch(um, transpiler: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262UseMissilesTranspiler), bf)),
                        postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262UseMissilesPostfix), bf)));
                    h.Patch(ft, transpiler: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262FlyToTargetTranspiler), bf)),
                        postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262UseMissilesPostfix), bf)));
                    // the stock code never clears ignoreCollision outside UseFixedGuns: if the attack mode changes outside UseMissiles (target lost,
                    // break-off), the FlyToTarget / BreakOffAttack postfix (same method: not UsingMissiles -> clear) puts it back to false
                    h.Patch(bo, postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262UseMissilesPostfix), bf)));
                    me262AiPassPatched = true;
                    Logger.LogInfo($"ME262 AI rocket pass patched (mode {me262AiPassMode.Value}, default {(ME262AiPassDefault ? "On" : "Off")}{(me262AiPassBroken ? ", but a transpiler found the wrong site count: piece off" : "")})");
                }
            }
            catch (System.Exception e) { me262AiPassBroken = true; Logger.LogWarning("ME262 AI rocket pass disabled: " + e.Message); }
            try
            {
                var gs = HarmonyLib.AccessTools.Method(typeof(LaserSeeker), "GetSeekerType");
                if (gs == null) { me262LabelBroken = true; Logger.LogWarning("ME262 unguided label: LaserSeeker.GetSeekerType not found, piece off"); }
                else h.Patch(gs, postfix: new HarmonyLib.HarmonyMethod(t.GetMethod(nameof(ME262SeekerTypePostfix), bf)));
            }
            catch (System.Exception e) { me262LabelBroken = true; Logger.LogWarning("ME262 unguided label disabled: " + e.Message); }
        }

        // ---------------------------------------------------------------- toe (run time: the one rack prefab serves both wings)
        void ToeME262Rails()
        {
            try
            {
                ME262LevelCheck();
                foreach (var a in PassAircraft())
                {
                    if (a == null || a.definition == null || a.definition.jsonKey != ME262Math.Key || a.weaponStations == null) continue;
                    if (!ME262GroundAimMath.ToeThisAircraft(a.Player != null)) continue;   // r8g: AI Me 262s keep the plain rack (stock-style AI)
                    foreach (var st in a.weaponStations)
                    {
                        if (st == null || st.WeaponInfo == null || !ME262GroundAimMath.IsGroundInfo(st.WeaponInfo.name)) continue;
                        int toed = 0;
                        foreach (var w in st.Weapons)
                        {
                            if (!(w is MountedMissile mm) || mm == null || !me262Toed.Add(mm.GetInstanceID())) continue;
                            float x = a.transform.InverseTransformPoint(mm.transform.position).x;
                            mm.transform.rotation = Quaternion.AngleAxis(ME262GroundAimMath.ToeYaw(x, ME262GroundAimMath.ToeExtraDeg), a.transform.up) * mm.transform.rotation;
                            toed++;
                        }
                        // r8e: own counter, and only when rails were actually toed (r8b logged every scan on the shared me262AimLogs counter)
                        if (toed > 0 && me262ToeLogs++ < ME262GroundAimMath.ToeLogCap) Log.LogInfo($"ME262 PB TOE {a.name}: {st.WeaponInfo.name} {toed} rails toed in a further {ME262GroundAimMath.ToeExtraDeg} deg");
                    }
                }
            }
            catch (System.Exception e) { me262AimBroken = true; Log.LogWarning("ME262 ground rocket aim (toe) disabled: " + e.Message); }
        }

        static ME262GroundAimMath.Rocket? ME262RocketOf(WeaponInfo info)
        {
            if (me262Rockets.TryGetValue(info, out var r)) return r;
            var mis = info.weaponPrefab != null ? info.weaponPrefab.GetComponent<Missile>() : null;
            if (mis == null) return null;
            var motors = misMotors.GetValue(mis) as System.Array; if (motors == null || motors.Length == 0) return null;
            var m0 = motors.GetValue(0); var mt = m0.GetType();
            var curve = misDrag.GetValue(mis) as AnimationCurve; if (curve == null) return null;
            r = new ME262GroundAimMath.Rocket
            {
                mass = (float)misMass.GetValue(mis), finArea = (float)misFin.GetValue(mis), drag = curve.Evaluate,
                thrust = (float)mt.GetField("thrust").GetValue(m0), burn = (float)mt.GetField("burnTime").GetValue(m0), fuel = (float)mt.GetField("fuelMass").GetValue(m0)
            };
            me262Rockets[info] = r;
            Log.LogInfo($"ME262 PB AIM {info.name}: rocket {r.mass} kg, thrust {r.thrust} N x {r.burn} s, fuel {r.fuel} kg, fin {r.finArea}");
            return r;
        }

        // r8e: origin -> hull centre of a ground unit (root BoxCollider, trigger boxes skipped), cached per unit. The collider's own centre and transform are
        // used (not Collider.bounds, which is empty while a collider is disabled).
        // r8e review: the offset is cached in the unit's LOCAL frame and turned back into world space on every call (a world-space cache gave a turned or
        // tilted unit the wrong offset).
        static Vector3 ME262HullOffsetOf(Unit target)
        {
            int id = target.GetInstanceID();
            if (me262HullOff.TryGetValue(id, out var local)) return target.transform.TransformVector(local);
            Vector3 off = Vector3.zero;
            foreach (var bc in target.GetComponents<BoxCollider>())
                if (bc != null && !bc.isTrigger) { off = ME262GroundAimMath.HullOffset(bc.transform.TransformPoint(bc.center), target.transform.position); break; }
            me262HullOff[id] = target.transform.InverseTransformVector(off);
            if (me262HullLogs++ < ME262GroundAimMath.HullLogCap) Log.LogInfo($"ME262 PB HULL {target.name}: aim offset {off.ToString("F2")} (world) from the unit origin");
            return off;
        }

        // ---------------------------------------------------------------- F1: the pip
        static void ME262CalcAimPostfix(object __instance, Unit target, Aircraft aircraft)
        {
            if (!ME262AimOn || __instance == null || target == null || aircraft == null || target is Aircraft) return;
            try
            {
                ME262LevelCheck();
                if (aircraft.definition == null || aircraft.definition.jsonKey != ME262Math.Key || aircraft.weaponManager == null) return;
                var st = aircraft.weaponManager.currentWeaponStation; var info = st?.WeaponInfo;
                if (info == null || !ME262GroundAimMath.IsGroundInfo(info.name)) return;
                if (!((GlobalPosition?)aaAim.GetValue(__instance)).HasValue) return;           // stock gave no pip (range, angle): neither do we
                if (!aircraft.NetworkHQ.TryGetKnownPosition(target, out var known)) return;
                var loaded = st.Weapons.OfType<MountedMissile>().Where(w => w != null && w.GetAmmoLoaded() > 0).ToList();
                if (loaded.Count == 0) return;
                var rk = ME262RocketOf(info); if (rk == null) return;
                Vector3 P = Vector3.zero, F = Vector3.zero;
                foreach (var w in loaded) { P += w.transform.position; F += w.transform.forward; }
                P /= loaded.Count; F.Normalize();
                Vector3 K = known.ToLocalPosition() + (ME262HullOn ? ME262HullOffsetOf(target) : Vector3.zero);
                if (!me262AimCache.TryGetValue(__instance, out var c)) { c = new AimCache(); me262AimCache[__instance] = c; }
                if (Time.timeSinceLevelLoad >= c.next || !c.ok)
                {
                    c.next = Time.timeSinceLevelLoad + ME262GroundAimMath.Period;
                    var r0 = loaded[0]; var rv = (Vector3)mmRailVector.GetValue(r0); float rs = (float)mmRailSpeed.GetValue(r0);
                    Vector3 throw_ = (rv.z * r0.transform.forward + rv.y * r0.transform.up + rv.x * r0.transform.right) * rs;
                    Vector3 va = aircraft.rb.velocity, v0 = va + throw_;
                    Vector3 vt = ME262GroundAimMath.Horizontal(target.rb != null ? target.rb.velocity : Vector3.zero);
                    float tm = ME262GroundAimMath.HalfRipple(loaded.Count, info.fireInterval);
                    float rho = LevelInfo.GetAirDensity(aircraft.GlobalPosition().y);
                    Vector3 warm = c.ok ? aircraft.transform.TransformDirection(c.bLocal) : F;
                    Vector3 b = ME262GroundAimMath.Solve(P + va * tm, warm, v0, K + vt * tm, vt, rk.Value, rho, out var miss, out int it);
                    c.ok = miss.magnitude < 5f;
                    c.bLocal = aircraft.transform.InverseTransformDirection(b);
                    c.miss = ME262GroundAimMath.Miss(P + va * tm, F, v0, K + vt * tm, vt, rk.Value, rho, out _);   // where the current axis puts it (CCIP)
                    if (Time.timeSinceLevelLoad >= c.nextLog && me262AimLogs++ < ME262GroundAimMath.AimLogCap)
                    {
                        c.nextLog = Time.timeSinceLevelLoad + ME262GroundAimMath.AimLogPeriod;
                        Log.LogInfo($"ME262 PB AIM {info.name}: {loaded.Count} loaded, range {(K - P).magnitude:F0} m, solve {it} it, residual {miss.magnitude:F2} m, lead {Vector3.Angle(b, F):F2} deg");
                    }
                }
                if (!c.ok) return;                                                            // no solution: leave the stock pip
                var cam = SceneSingleton<CameraStateManager>.i != null && SceneSingleton<CameraStateManager>.i.mainCamera != null
                    ? SceneSingleton<CameraStateManager>.i.mainCamera.transform.position : aircraft.transform.position;
                Vector3 pip = ME262GroundAimMath.Pip(cam, aircraft.transform.position, aircraft.transform.TransformDirection(c.bLocal), K);
                Vector3 imp = K + c.miss;
                aaAim.SetValue(__instance, (GlobalPosition?)pip.ToGlobalPosition());
                aaImpact.SetValue(__instance, (GlobalPosition?)imp.ToGlobalPosition());
                aaCcip.SetValue(__instance, imp - P); aaTgtVec.SetValue(__instance, K - P);
            }
            catch (System.Exception e) { me262AimBroken = true; Log.LogWarning("ME262 ground rocket aim (pip) disabled: " + e.Message); }
        }

        // ---------------------------------------------------------------- F2: the AI break-off horizon
        static IEnumerable<HarmonyLib.CodeInstruction> ME262UseMissilesTranspiler(IEnumerable<HarmonyLib.CodeInstruction> instructions)
        {
            var list = instructions.ToList(); int hits = 0;
            var mul = HarmonyLib.AccessTools.Method(typeof(Vector3), "op_Multiply", new[] { typeof(Vector3), typeof(float) });
            var hz = HarmonyLib.AccessTools.Method(typeof(Plugin), nameof(ME262RocketHorizon));
            for (int i = 0; i + 1 < list.Count; i++)
            {
                if (list[i].opcode == System.Reflection.Emit.OpCodes.Ldc_R4 && list[i].operand is float f && f == ME262GroundAimMath.StockHorizonS
                    && (list[i + 1].opcode == System.Reflection.Emit.OpCodes.Call) && Equals(list[i + 1].operand, mul))
                {
                    list[i] = new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Ldarg_0) { labels = list[i].labels, blocks = list[i].blocks };
                    list.Insert(i + 1, new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Call, hz));
                    hits++; i++;
                }
            }
            // r8e: the stay test 'targetDist > maxRange * 1.2' -> ME262AiEntryRange(maxRange, this) * 1.2 (the fire test 'targetDist < maxRange' stays the info's 650 m)
            var er = HarmonyLib.AccessTools.Method(typeof(Plugin), nameof(ME262AiEntryRange)); int stay = 0;
            for (int i = 0; i + 1 < list.Count; i++)
            {
                if (list[i].opcode == System.Reflection.Emit.OpCodes.Ldfld && Equals(list[i].operand, trMaxRange)
                    && list[i + 1].opcode == System.Reflection.Emit.OpCodes.Ldc_R4 && list[i + 1].operand is float k && Mathf.Abs(k - 1.2f) < 1e-4f)
                {
                    list.Insert(i + 1, new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Ldarg_0));
                    list.Insert(i + 2, new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Call, er));
                    stay++; i += 2;
                }
            }
            if (hits != 1 || stay != 1) { me262AiPassBroken = true; Log.LogWarning($"ME262 AI rocket pass: {hits} velocity x 5 s sites / {stay} maxRange x 1.2 sites in UseMissiles (want 1 / 1); piece off"); return instructions; }
            Log.LogInfo("ME262 AI rocket pass: UseMissiles ground horizon now asks ME262RocketHorizon, its stay range ME262AiEntryRange");
            return list;
        }

        // r8e: every maxRange read in FlyToTarget -> ME262AiEntryRange(maxRange, this). For an ME262 on a Panzerblitz station only the missile branch reads it
        // (the laser / gun / jammer / energy branches test their flag first), so that is the entry range; everyone else gets the stock value back.
        static IEnumerable<HarmonyLib.CodeInstruction> ME262FlyToTargetTranspiler(IEnumerable<HarmonyLib.CodeInstruction> instructions)
        {
            var list = instructions.ToList(); int sites = 0;
            var er = HarmonyLib.AccessTools.Method(typeof(Plugin), nameof(ME262AiEntryRange));
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].opcode == System.Reflection.Emit.OpCodes.Ldfld && Equals(list[i].operand, trMaxRange))
                {
                    list.Insert(i + 1, new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Ldarg_0));
                    list.Insert(i + 2, new HarmonyLib.CodeInstruction(System.Reflection.Emit.OpCodes.Call, er));
                    sites++; i += 2;
                }
            }
            if (sites != ME262GroundAimMath.FlyToTargetRangeSites) { me262AiPassBroken = true; Log.LogWarning($"ME262 AI rocket pass: {sites} maxRange sites in FlyToTarget (want {ME262GroundAimMath.FlyToTargetRangeSites}); piece off"); return instructions; }
            Log.LogInfo("ME262 AI rocket pass: FlyToTarget rocket entry range now asks ME262AiEntryRange");
            return list;
        }

        static bool ME262PbPass(AIPilotCombatModes self)
        {
            if (!ME262AiPassOn || self == null) return false;
            var a = pbAircraft.GetValue(self) as Aircraft;
            if (a == null || a.definition == null || a.definition.jsonKey != ME262Math.Key || a.weaponManager == null) return false;
            var info = a.weaponManager.currentWeaponStation?.WeaponInfo;
            return info != null && ME262GroundAimMath.IsGroundInfo(info.name);
        }

        static float ME262AiEntryRange(float stock, AIPilotCombatModes self)
        {
            try { return ME262GroundAimMath.EntryRange(stock, ME262PbPass(self)); }
            catch (System.Exception e) { me262AiPassBroken = true; Log.LogWarning("ME262 AI rocket pass disabled: " + e.Message); return stock; }
        }

        // r8e: after every UseMissiles call (each physics step and the 1 s check). Diving at the target on a Panzerblitz pass: ignoreCollision = true and
        // aimVelocity = false. NOT the stock gun-attack values: stock UseFixedGuns (:702) sets ignoreCollision = targetAngle > 5 || closingTime < 3 s, so its
        // terrain warning stays on while the nose is on the target with more than 3 s to go; this piece turns it off for the whole dive (from up to 3000 m,
        // target within 20 deg). The only ground guard in the dive is the 2 s line check, once a second.
        // r8e review: so the dive ends as soon as this pass has fired and the salvo is over (lastFiredTime >= dive start, SalvoInProgress false): the
        // stock break-off after a launch (:919-927) runs only inside minRange x 2 (400 m); a launch at ~650 m would otherwise keep the dive going with the
        // terrain warning off. Leaving the dive any other way (range opened, target gone, mode changed) also puts ignoreCollision back to false. Also runs
        // after FlyToTarget and BreakOffAttack (there attackMode is not UsingMissiles, so it only clears a dive this piece started).
        static void ME262UseMissilesPostfix(AIPilotCombatModes __instance)
        {
            if (__instance == null) return;
            int id = __instance.GetHashCode();
            if (me262AiPassBroken) { ME262ClearDives(); return; }
            try
            {
                ME262LevelCheck();
                bool dive = ME262PbPass(__instance) && ME262GroundAimMath.Diving(Equals(aiAttackMode.GetValue(__instance), aiUsingMissiles), (float)aiTargetAngle.GetValue(__instance));
                if (dive && me262AiDiving.TryGetValue(id, out float t0))
                {
                    var a = pbAircraft.GetValue(__instance) as Aircraft;
                    bool salvo = a != null && a.weaponManager != null && a.weaponManager.currentWeaponStation != null && a.weaponManager.currentWeaponStation.SalvoInProgress;
                    if (ME262GroundAimMath.PassFired((float)aiLastFired.GetValue(__instance), t0, salvo))
                    {
                        me262AiDiving.Remove(id); me262AiDivers.Remove(id);
                        aiIgnoreColl.SetValue(__instance, false); aiAimVel.SetValue(__instance, true);
                        aiBreakOffTimer.SetValue(__instance, 5f);
                        aiSetCombatMode.Invoke(__instance, new[] { aiBreakOffMode });
                        if (me262AiLogs++ < ME262GroundAimMath.AiLogCap) Log.LogInfo($"ME262 AI rocket pass: fired, dive ended at {(float)aiTargetDist.GetValue(__instance):F0} m -> Breaking Off Attack (terrain warning back on)");
                        return;
                    }
                }
                if (dive)
                {
                    aiIgnoreColl.SetValue(__instance, true); aiAimVel.SetValue(__instance, false);
                    if (!me262AiDiving.ContainsKey(id))
                    {
                        me262AiDiving[id] = Time.timeSinceLevelLoad; me262AiDivers[id] = __instance;
                        if (me262AiLogs++ < ME262GroundAimMath.AiLogCap) Log.LogInfo($"ME262 AI rocket pass: dive started at {(float)aiTargetDist.GetValue(__instance):F0} m, target {(float)aiTargetAngle.GetValue(__instance):F1} deg off the nose");
                    }
                }
                else if (me262AiDiving.Remove(id))
                {
                    me262AiDivers.Remove(id);
                    aiIgnoreColl.SetValue(__instance, false);
                    if (me262AiLogs++ < ME262GroundAimMath.AiLogCap) Log.LogInfo($"ME262 AI rocket pass: dive ended at {(float)aiTargetDist.GetValue(__instance):F0} m (mode {aiAttackMode.GetValue(__instance)})");
                }
            }
            catch (System.Exception e) { me262AiPassBroken = true; Log.LogWarning("ME262 AI rocket pass disabled: " + e.Message); ME262ClearDives(); }
        }

        // r8e review: when the piece breaks (any exception, here or in a transpiled call) every aircraft it put into a dive gets ignoreCollision back to
        // false (the stock code clears it only in UseFixedGuns, and RetreatToStandoff sets it true).
        static void ME262ClearDives()
        {
            if (me262AiDivers.Count == 0) return;
            foreach (var kv in me262AiDivers)
                try { if (kv.Value != null) aiIgnoreColl.SetValue(kv.Value, false); } catch { }
            me262AiDivers.Clear(); me262AiDiving.Clear();
        }

        static float ME262RocketHorizon(AIPilotCombatModes self)
        {
            try
            {
                return ME262PbPass(self) ? ME262GroundAimMath.AiHorizonS : ME262GroundAimMath.StockHorizonS;
            }
            catch (System.Exception e) { me262AiPassBroken = true; Log.LogWarning("ME262 AI rocket pass disabled: " + e.Message); return ME262GroundAimMath.StockHorizonS; }
        }

        // ---------------------------------------------------------------- F6: card label
        static void ME262SeekerTypePostfix(LaserSeeker __instance, ref string __result)
        {
            if (!ME262LabelOn || __instance == null) return;
            try
            {
                var m = __instance.GetComponent<Missile>();
                if (m != null && m.definition != null && m.definition.jsonKey != null && m.definition.jsonKey.StartsWith("ME262_")) __result = "Unguided";
            }
            catch (System.Exception e) { me262LabelBroken = true; Log.LogWarning("ME262 unguided label disabled: " + e.Message); }
        }
    }
}
