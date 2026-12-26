// Me 262 round 4b (offline worker, 2026-12-06): optional live override of the R4M sight data, for the r4b aim probe only.
//
// Fact (decompile): the player's R4M sight is the lead pip, ControlsFilter's aimPoint, computed every 0.1 s by Kinematics.TrajectorySim from
// the station's WeaponInfo muzzleVelocity / dragCoef / gravMult (ControlsFilter.cs:770-797). ME262Build writes the fitted values into the asset
// ME262_r4m_info (v0 350 / drag 0 / grav 1.0, tools/flightmodel/me262_r4m_aim.py --pip). If the live probe still shows a systematic offset,
// these three entries let the game worker try other values without a rebuild (the r4a study helper can change a config entry at runtime):
//   [ME262] R4MSightV0 / R4MSightDrag / R4MSightGrav : 0 or less = keep the built value (default). Any value > 0 replaces that field in the
//   WeaponInfo named ME262_r4m_info (found on a spawned ME262's weapon stations, no scene search), and the built value is put back when the entry returns to 0.
// Nothing else reads these fields for the player (the AI's lead uses range / muzzleVelocity: AIPilotCombatModes.cs:899-903, so V0 also moves
// the AI's rocket lead; the AI uses the R4M only with empty guns in R4b). Any exception switches the piece off for the session.
// r5r6c: [ME262] R4MRailThrow : 0 or less = keep the built rail throw (2.6 m/s Up, ME262Build.R4MRailThrow); > 0 replaces railSpeed on every
//   R4M MountedMissile of spawned ME262s (the rocket leaves with the aircraft's point velocity + up * railSpeed: MountedMissile.cs:150-163), so the
//   game worker can re-harmonise the pattern without a rebuild. The built value is put back when the entry returns to 0.
// Ship gate until 2.0.0 (released for game 0.35): file named ME262* (left out of the public tree before 2.0.0); reached through ScanME262 (ME262Cockpit.cs), no new hook in a shared file.
using UnityEngine;

namespace B25H.Instruments
{
    public partial class Plugin
    {
        const string ME262R4MInfoName = "ME262_r4m_info";
        static BepInEx.Configuration.ConfigEntry<float> me262SightV0, me262SightDrag, me262SightGrav;
        WeaponInfo me262R4MInfo;
        float me262BuiltV0 = -1f, me262BuiltDrag = -1f, me262BuiltGrav = -1f;
        bool me262SightBroken;

        static BepInEx.Configuration.ConfigEntry<float> me262RailThrow;
        static readonly System.Reflection.FieldInfo MmRailSpeedF = HarmonyLib.AccessTools.Field(typeof(MountedMissile), "railSpeed");
        readonly System.Collections.Generic.Dictionary<MountedMissile, float> me262RailBuilt = new System.Collections.Generic.Dictionary<MountedMissile, float>();
        bool me262RailBroken;

        public static float ME262SightPick(float cfg, float built) => cfg > 0f ? cfg : built;   // mirrored in tools/stub_tests_me262_r4b.py

        void ScanME262Sight()
        {
            ScanME262RailThrow();
            if (me262SightBroken) return;
            try
            {
                if (me262SightV0 == null)
                {
                    me262SightV0 = Config.Bind("ME262", "R4MSightV0", 0f, "Me 262 (r4b aim probe): R4M sight muzzle velocity override (m/s). 0 = built value.");
                    me262SightDrag = Config.Bind("ME262", "R4MSightDrag", 0f, "Me 262 (r4b aim probe): R4M sight drag coefficient override. 0 = built value.");
                    me262SightGrav = Config.Bind("ME262", "R4MSightGrav", 0f, "Me 262 (r4b aim probe): R4M sight gravity multiplier override. 0 = built value.");
                }
                bool any = me262SightV0.Value > 0f || me262SightDrag.Value > 0f || me262SightGrav.Value > 0f;
                if (me262R4MInfo == null)
                {
                    if (!any) return;   // nothing asked: never touch the asset
                    foreach (var a in PassAircraft())   // the shared pass snapshot (1.8.10: no scene search); the asset is shared by every ME262
                    {
                        if (a == null || a.definition == null || a.definition.jsonKey != ME262Math.Key || a.weaponStations == null) continue;
                        foreach (var st in a.weaponStations)
                            if (st != null && st.WeaponInfo != null && st.WeaponInfo.name == ME262R4MInfoName) { me262R4MInfo = st.WeaponInfo; break; }
                        if (me262R4MInfo != null) break;
                    }
                    if (me262R4MInfo == null) return;
                    me262BuiltV0 = me262R4MInfo.muzzleVelocity; me262BuiltDrag = me262R4MInfo.dragCoef; me262BuiltGrav = me262R4MInfo.gravMult;
                    Logger.LogInfo($"ME262 R4M sight: built v0 {me262BuiltV0} drag {me262BuiltDrag} grav {me262BuiltGrav}");
                }
                float v0 = ME262SightPick(me262SightV0.Value, me262BuiltV0), dc = ME262SightPick(me262SightDrag.Value, me262BuiltDrag), gm = ME262SightPick(me262SightGrav.Value, me262BuiltGrav);
                if (!Mathf.Approximately(me262R4MInfo.muzzleVelocity, v0) || !Mathf.Approximately(me262R4MInfo.dragCoef, dc) || !Mathf.Approximately(me262R4MInfo.gravMult, gm))
                {
                    me262R4MInfo.muzzleVelocity = v0; me262R4MInfo.dragCoef = dc; me262R4MInfo.gravMult = gm;
                    Logger.LogInfo($"ME262 R4M sight now v0 {v0} drag {dc} grav {gm}{(any ? " (config override)" : " (built values restored)")}");
                }
            }
            catch (System.Exception e) { me262SightBroken = true; Logger.LogWarning("ME262 R4M sight override disabled: " + e.Message); }
        }

        void ScanME262RailThrow()
        {
            if (me262RailBroken) return;
            try
            {
                if (me262RailThrow == null) me262RailThrow = Config.Bind("ME262", "R4MRailThrow", 0f, "Me 262 (r5r6c aim probe): R4M rail throw (m/s, body up) override. 0 = built value (2.6).");
                if (MmRailSpeedF == null) { me262RailBroken = true; return; }
                float cfg = me262RailThrow.Value;
                if (cfg <= 0f && me262RailBuilt.Count == 0) return;   // nothing asked, nothing changed: never touch the weapons
                foreach (var a in PassAircraft())
                {
                    if (a == null || a.definition == null || a.definition.jsonKey != ME262Math.Key || a.weaponStations == null) continue;
                    foreach (var st in a.weaponStations)
                    {
                        if (st == null || st.WeaponInfo == null || st.WeaponInfo.name != ME262R4MInfoName || st.Weapons == null) continue;
                        foreach (var w in st.Weapons)
                        {
                            var mm = w as MountedMissile; if (mm == null) continue;
                            if (!me262RailBuilt.ContainsKey(mm)) me262RailBuilt[mm] = (float)MmRailSpeedF.GetValue(mm);
                            float want = ME262SightPick(cfg, me262RailBuilt[mm]);
                            if (!Mathf.Approximately((float)MmRailSpeedF.GetValue(mm), want)) MmRailSpeedF.SetValue(mm, want);
                        }
                    }
                }
                if (cfg <= 0f) { me262RailBuilt.Clear(); }   // restored this pass
                else if (me262RailBuilt.Count > 400) { var dead = new System.Collections.Generic.List<MountedMissile>(); foreach (var k in me262RailBuilt.Keys) if (k == null) dead.Add(k); foreach (var k in dead) me262RailBuilt.Remove(k); }
            }
            catch (System.Exception e) { me262RailBroken = true; Logger.LogWarning("ME262 R4M rail throw override disabled: " + e.Message); }
        }
    }
}
