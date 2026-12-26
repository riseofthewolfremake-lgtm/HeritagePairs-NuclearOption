// Messerschmitt Me 262 A-1a (Heritage Pairs, ninth aircraft, the pack's first jet, jsonKey ME262): builds the Blueprinter prefab + assets from our
// own procedural model (blender/me262, assets/model_me262/me262.fbx + me262_contract.json) into the family addon folder heritage_pairs/me262.
// Design: docs/me262_design.md (0 decisions, 3 flight model, 4 airframe, 6 weapons, 8 hangars / AI, 9 plugin keys, 12 ship gate, 14 rounds).
//
// SHIP-GATED (memory new-aircraft-ship-gate, design 12): FamilyBuild.ShipGated lists ("ME262", "me262", "B25HTools.ME262Build"); FamilyBuild calls
// this generator by name ONLY for a dev pack (HP_DEV=1, tools/build_dev_pack.sh). A release build removes the me262 folder and Pack() refuses any
// ME262 definition. This file is excluded from the public tree (tools/make_public_tree.py, '*ME262*').
//
//   powershell -File C:\Users\User\nuclearoption-ref\unity.ps1 ME262Build.BuildOnly me262_build     (assets + check, no pack)
//   bash tools/build_dev_pack.sh <name>                                                             (all nine + dev pack)
//
// Round R1 (design 14 R1): skeleton for the game smoke test G0. Structure follows A6M2Build.cs (helpers marked "from NimrodBuild.cs" /
// "from B25HBuild.cs" are copies with the outputs renamed); the jet engines follow the GA25XBuild.Boost clone of a stock Turbojet + JetNozzle,
// here the T/A-30 Compass ('trainer') pair with OUR values (design 3.1); the tricycle gear follows the B-25H law (B25HBuild.cs Gear / MakeGear:
// nose steering 30 deg / 40 deg/s / aligning 5, braked mains, fold 15 deg/s) with the retraction axes of OUR model (A6M2 frame + identity hinge).
// Values: docs/me262_design.md 3 / 6.1 / 8; tools/flightmodel/me262_fm.py CONST / GEAR / INFO (stub_tests_me262_r1u keeps them equal);
// part masses = blender/me262/me262_spec.MASSES. Every number marked Inf is a design inference that G0 / R2 (F1, W1, A1) settles.
// The external model reference is visual only: nothing here reads the reference folder (CHECK row 'no reference data').
#if GAME035   // 2026-12-21 release 2.0.0 (game 0.35 only; RELEASE_CHECKLIST_2.0.0.md step 0; Me 262 lock entry release_2026_12_21 in tools/fi44_me262_lock.json): on game 0.35 the Me 262 is RELEASED (FamilyBuild.ShipGated empty, BuildAll calls BuildAssets in every pack); the
              // SHIP-GATED note above describes the 0.34.6 build only. Nothing visible or in the handling changes (lock).
#endif
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace B25HTools
{
    public static class ME262Build
    {
        // ------------------------------------------------------------------ paths and identity (design 1)
        const string ModName = "me262";
        const string DisplayName = "Me 262 A-1a";
        const string CodeName = "Me 262";
        public const string Folder = FamilyBuild.FamilyRoot + "/me262";
        const string RepoModel = @"C:\Users\User\Nuclear Option B-25\assets\model_me262\me262.fbx";
        const string RepoTextures = @"C:\Users\User\Nuclear Option B-25\assets\textures_me262";
        const string SrcDir = "Assets/ME262Source";
        const string DNS = "Assets/Blueprinter/_donotship";
        public const string JsonKey = "ME262";
        const string LogPath = @"C:\Users\User\nuclearoption-ref\unitylogs\me262_check_table.txt";
        public static string lastCheck = "";

        // ------------------------------------------------------------------ R1 flags (true = in the R1 dev build for the G0 probes; false = left out)
        const bool InvisibleAirbrake = true;      // design 0.1 #4: stock Airbrake on the root, drag only, no panels (A6M2 pattern), stock throttle-0 rule
        const bool KeepFlareEjector = true;       // 48 flares (pack convention)
        const bool CrashImpactDamage = true;      // own ImpactDamage on every part (airframe-build-lessons)
        const bool MuzzlesAheadOfHull = true;     // bullet origins 0.15 m ahead of our own convex colliders (the nose cone runs 1 m ahead of the gun ports)
        const bool RetractingGear = true;         // false = all three legs fixed (0.5 deg fold)
        const bool HoodOnHinge = true;            // the hood is a stock Canopy turning hoodHinge about its local X (critic note 9); false = no canopy component
        // ------------------------------------------------------------------ R2 flags (G0b defects 1-5 + the R4M; on in the R2 DEV pack = its probe vehicle, the aircraft stays ship-gated)
        public const bool RudderFrameFix = true;   // G0b 1: the rudder lift frame = A6M2Build LookRotation(forward, left); R1b used the model object's axes (x up, y aft, z left),
                                                   // so the air met the rudder at alpha 90 deg: COIN tail CD ~1.7 x 0.8 m^2 = 1.36 m^2 of q*CdA (me262_parts_fm: 451 km/h at 500 m, G0b 446)
        public const bool R2DragFit = true;        // residual dragArea on the root (counts x0.25 rho V^2): SL ~826 km/h, 6 km ~900, 10 km ~861 (me262_parts_fm R2)
        public const float ResidualDragArea = 0.18f;
        public const bool R2TakeoffFlaps = true;   // G0b 4: flap HighLiftDevice deployedArea 1.1 -> 2.0 m^2 per flap (below 75 m/s only): stick lift-off ~57 m/s (G0b 62)
        public const float FlapDeployedAreaR2 = 2.0f;
        public const bool EngineOnNacelle = true;  // G0b 3: the Turbojet sits ON the nacelle UnitPart: StatusDisplay.Initialize hears IReportDamage only on UnitPart objects
        public const bool MuzzleFxStockPose = true; // G0b 5: each stock muzzle particle keeps its pose relative to the stock gun muzzle (57 mm flash 0.77 m ahead); the case ejector goes under the nose
        public const bool R4MRockets = true;       // design 6.2: 24 R4M on two wooden racks of 12, one station
        // ------------------------------------------------------------------ R2b flag (r2_a A1 blocker: AI landing crash; on in the R2b DEV pack = its probe vehicle)
        public const bool R2bAiPattern = true;     // AircraftParameters.turningRadius 600 -> 1500 (stock Fighter1 / SFB / GA-25X value). AIPilotLandingState puts the final
                                                   // aim point 3 x R out on the 0.06 glideslope: 600 gave a 1.8 km final that the jet reached at 106 m/s, high and unaligned
                                                   // (A1); tools/flightmodel/me262_ai_landing.py: stabilized 3.7-5.2 km out, touchdown 53-55 m/s from every bearing
        public const float AiTurningRadiusR2b = 1500f;
        public static float AiPatternRadius => R2bAiPattern ? AiTurningRadiusR2b : AiTurningRadius;
        // ------------------------------------------------------------------ R2c flags (r2_b blocker 1 + r2_a W1 / W2 look defects; on in the R2c DEV pack = its probe vehicle)
        public const bool R2cFlapLift = true;      // r2_b: below 75 m/s the flaps deploy and full nose-up elevator holds only ~2.8 deg AoA (10 flaps up). Cause (Fact,
                                                   // AeroJob_Math + AeroPart.cs:645-649): a part's lift acts at its PhysX centroid + centerOfLift; HighLiftDevice adds
                                                   // deployedArea (4 x 2.0 m^2) to the FLAP part, whose lift point sat 0.82-0.93 m behind the CoM (70 % MAC).
                                                   // Fix: the flap part's lift point moves to FlapLiftMacFrac of the MAC (stock T/A-30 / CI-22 flaps carry
                                                   // centerOfLift +1.5 / +1.0 m for the same reason). me262_parts_fm pitch model: 2.4 -> 9.6-14.3 deg.
        public const float FlapLiftMacFrac = 0.40f;
        public static float FlapLiftZ => MacLeZ - FlapLiftMacFrac * MacLen;   // aircraft-frame z of the flap lift point (-0.083)
        public const bool R2cElevator = true;      // elevator pitchRange 25 -> 30 deg (the stock T/A-30 value): margin for the forward CoM (10 % fuel) with flaps down
        public const float ElevatorThrowR2c = 30f;
        public static float ElevThrowBuilt => R2cElevator ? ElevatorThrowR2c : ElevatorThrow;
        public const bool R2cMuzzle30 = true;      // r2_a W1: the stock 57 mm pod emitters (5 x 3 m flash, 8 x 12 m smoke for 1-5 s, a 15/s smoke loop) made a 4 m fireball
                                                   // and a cloud round the aircraft. Scaled to the stock 30 mm / 27 mm look (study\me262\r2c\stock_muzzle_fx.txt):
                                                   // flash 2 x 0.6-1.2 m at +0.30 m, smoke 1 x 4 m for 0.3-1.2 s, no smoke loop; 30 mm cases (size 0.35) from a
                                                   // chute OUTSIDE the nose hull (R2 put the case emitter inside fus_nose: cases streamed out along the nacelles)
        public const float Mk108FlashMin = 0.6f, Mk108FlashMax = 1.2f, Mk108FlashAhead = 0.30f, Mk108SmokeSize = 4f, Mk108SmokeLifeMin = 0.3f, Mk108SmokeLifeMax = 1.2f;
        public const float Mk108SmokeSpeedMin = 5f, Mk108SmokeSpeedMax = 15f, Mk108SmokeAhead = 0.45f, Mk108CaseSize = 0.35f, Mk108CaseLife = 8f, CaseChuteClear = 0.08f;
        public const int Mk108FlashCount = 2, Mk108SmokeCount = 1;
        public const bool R2cR4MToe = true;        // r2_a W2: the pipper (ControlsFilter.CalcAim) is computed for WeaponStation.Weapons[0] = one rack; the other rack's rockets
                                                   // passed 7.3 m to the side, the pattern centre 3.7 m off. Toe each rack in by R4MToeDeg (historical harmonisation):
                                                   // both racks' rockets cross on the centreline ~600 m ahead (relative path ~400 m at 120-210 m/s, me262_ports)
        public const float R4MToeDeg = 0.47f;
        // ------------------------------------------------------------------ R2d flag (r2c_a blocker: flaps down, full nose-up still held only 4.4-4.7 deg AoA; 11.5 flaps up)
        public const bool R2dElevatorArea = true;  // r2c_a measured the R2c flap lift-point fix at ~17 % of its modelled effect (2.75 -> 4.5 deg, model 2.4 -> 12.7). Fit of the
                                                   // four game points (r2_b + r2c_a, me262_parts_fm --pitch): the centerOfLift TORQUE of a light jointed part is only partly
                                                   // felt by the aircraft (flap torque x0.25, or every part's torque x0.5; Inf, rms 1.1-1.2 deg), while a part's FORCE is.
                                                   // Fix that needs no torque: a HighLiftDevice on each elevator AeroPart (the flap schedule, below FlapSpeedDeployed only)
                                                   // adds ElevDeployedAreaR2d, so the elevator's own force grows when the flaps are down; nothing changes above 85 m/s.
        public const float ElevAreaBase = 0.85f, ElevDeployedAreaR2d = 0.65f;   // 0.85 -> 1.50 m^2 per side at low speed (stock T/A-30 elevators 1.8 m^2 each)

        // ------------------------------------------------------------------ R3 flags (design 14 R3 exterior detail + carry-over a; on in the me262_r3 DEV pack = its probe vehicle)
        public const bool R3PanelMaps = true;      // the baked skin set (bake_me262_maps.py: panel lines / fasteners / walkway lines) replaces the flat normal / AO maps; the
                                                   // placeholder base colour already carries the lines. false = R2 flat maps
        public const bool R3GearDoors = true;      // contract r3.doors: two main doors (one per main leg) + two nose doors as stock LandingGear.gearDoors (DoorHinge pattern,
                                                   // closed = local euler 0, open about the hinge's local Z; doors open 1 s before extension, close 1 s after retraction)
        public const bool R3MuzzleBillboard = true; // carry-over a (orange glow in the cockpit when the MK 108s fire). Cause (Fact, placeholder prefab YAML): the copied 57 mm
                                                   // flash and smoke render as Stretched Billboards with velocityScale 0.1; world-space smoke inherits the aircraft's velocity
                                                   // (InheritVelocity x1), so at 200 m/s each puff is drawn as a ~20 m streak back from the nose over the canopy (Inference: the
                                                   // glow). Stock 30 / 27 / 20 mm flashes use velocityScale 0, their smoke plain Billboard. Fix: plain Billboard, velocity scales 0.
        public const bool R3MuzzleSmokeLocal = false; // fallback if the r3 probe still shows a glow: the smoke simulates in local space (cannot be overtaken by the canopy)
        public static readonly string[] R3PlainExtra = { "heat", "lens_red", "lens_green", "lens_white" };
        // R3a art fix-up (review of the R3 renders; Blender flag me262_spec.R3A_ART builds the matching model): metal_dark is a near-black matt
        // (ducts, wells, liners read dark and deep instead of reflecting the sky), and the nose bay has ONE full-width door hinged on the left
        // bay edge (contract r3.doors door_nose). The door list is read from the contract, so this flag and the model always agree.
        public const bool R3aArt = true;
        // R3b fix-up after the r3_a game test (design 14 R3b note). On in the me262_r3b DEV pack (probe vehicle); false = R3a.
        // R3bSmokeLocal (blocker 1, the MK 108 glow still in 5 of 249 frames): Fact (r3a build log) the flash already simulates in Local space, the smoke in
        // Custom (world) space; the r3_a frames 041 / 057 / 079 show 4 m orange puffs low beside the nose, i.e. world-space smoke falling back along the nose
        // sides toward the eye (Inference). Local space keeps every puff moving forward of its port (start speed along the bore), so none can reach the cockpit.
        public const bool R3bSmokeLocal = true;
        // R3bAiPattern (blocker 2, AI landing aborts): Fact (r3_a l2 / l3 plog vs r2c_b l3) both rounds touch down at the same spot; r3_a joined the pattern
        // 6.2 km out at 1,060 m above the field (r2c_b 8.7 km), dived, touched down at 76 m/s, bounced -> TouchedDown radarAlt > 1 -> Aborting_Landing
        // (AIPilotLandingState.cs:380-383). me262_ai_landing reproduces both with the R2b set (r3_a geometry 75-86 m/s, r2c_b 54-61): the regression is the
        // start geometry, not the R3a airframe (build-log diff r2d -> r3a: masses, areas, drag and AI parameters unchanged). Options on the model's 30-start grid
        // (5 bearings x 5.0 / 6.2 / 9.0 km x 140 / 1,060 m, 5,800 + 7,015 kg): R2b 3 + 6 fail; airbrake 1.2: 1 + 1; airbrake 1.5: 0 + 1 (and ~1.1 g
        // of braking at 200 m/s for the player); turningRadius 2000: 0 + 0, worst touchdown adjusted + 6.9 m/s. Chosen: the AI-only radius (final aim
        // point 6 km out; no flight-model or player change). Cost: RetreatToStandoff after an R4M pass runs 4 km instead of 3 (AIPilotCombatModes.cs:473).
        public const bool R3bAiPattern = true;
        public const float AiTurningRadiusR3b = 2000f;
        public static float AiPatternRadiusUsed => R3bAiPattern ? AiTurningRadiusR3b : AiPatternRadius;
        // ------------------------------------------------------------------ R4 flags (design 5 cockpit, 3.2 slats, r3_b carry-overs a-c; on in the me262_r4 DEV pack = its probe vehicle)
        // R4Cockpit: the period cockpit of the R4 model (me262_cockpit.r4_objects): RLM 66 grey / black crinkle / aluminium / leather materials, the dial atlas
        // (assets/textures_me262/me262_gauges.png on UV0), Revi 16B combiner + armoured glass on transparent Lit, emissive reticle and gear lamps (lamps start at
        // scale 0; the ME262Cockpit plugin piece shows them), every gauge_* mesh on the cockpit layer, and the compact retrofit tac screen (stock tacScreenDisplay
        // on our quad at the model's tac_screen empty = Cockpit.tacScreenRender = TargetCam.targetScreenRenderer). false = the R3b box cockpit path.
        public const bool R4Cockpit = true;
        // R4a (art fix-up after the R4 render review, built into the me262_r4a dev pack; false = R4): the model's R4A_ART cockpit needs the
        // three handle paints (ck_yellow / ck_blue / ck_red) and two more dial movers (gas pressure L / R: 23 movers).
        public const bool R4aArt = true;
        // R4Slats: one '<slat>_deployed' marker per slat object (sibling, same parent) holding the deployed local pose (contract r4.slats: travel along the
        // aircraft-frame chord axis dipped dip_deg, turned deg nose down about the slat's span axis); the plugin interpolates rest -> marker.
        public const bool R4Slats = true;
        // R4SmallFlash (carry-over a): Fact (R3b blend, check_me262_model 'flash' rows) the cockpit layer has no holes; the r3_b glow frames show the
        // orange flash beside the panel through the side panes (Inference: the 0.6-1.2 m quads at the lower ports, x +-0.33 m, stand out past the
        // narrow nose). Model check: rays from the eye that see the flash off the nose line 104 -> 2, all visible 290 -> 126 with 0.30-0.50 m at +0.45 m.
        public const bool R4SmallFlash = true;
        public const float Mk108FlashMinR4 = 0.30f, Mk108FlashMaxR4 = 0.50f, Mk108FlashAheadR4 = 0.45f;
        // R4RocketAim (carry-over b): Fact (ControlsFilter.CalcAim) the pipper re-simulates Weapons[0] (the outer right rail, 3.67 m off the
        // centreline) every 0.1 s and smooths it 0.15 s; the r3_b 7 m miss at 230 m was the harness tgt3put adding the settled offset 8 times in one
        // frame (Inference from the code; R4 harness fixes it). tools/flightmodel/me262_r4m_aim.py fit: toe 0.50, rails raised 0.8 deg (on the hardpoint,
        // the MountedMissiles stay identity), info v0 380 / drag 0 / grav 1.3: worst pattern-centre miss of the settled pipper 2.31 m (R2c set 2.70).
        public const bool R4RocketAim = true;
        public const float R4MToeDegR4 = 0.50f, R4MElevDegR4 = 0.8f, R4MInfoV0R4 = 380f, R4MInfoDragR4 = 0f, R4MInfoGravR4 = 1.3f;
        // R4AiRockets (carry-over c): Fact (CombatAI.ChooseHQTarget, CombatAI.cs:245-307) the weapon score is typeIdentity . effectiveness and a strict '>'
        // keeps the first station (MK 108) on a tie; both had antiAir 0.9, so the AI never picked the R4M. The score is also halved beyond 1.2 x
        // maxRange (R4M 720 m, MK 108 1,200 m), so the R4M needs > 1.8 x the MK 108's antiAir to win at every range: 2.0 (effectiveness is read only
        // by the AI score and by HUDOptions' antiAir > antiSurface icon test). targetRequirements.maxSpeed 170 m/s (AnalyzeTarget returns 0 above it)
        // keeps the rockets off fast targets (fighters; also stock jet bombers at cruise: a stated limit). Empty racks: the station is skipped -> guns.
        public const bool R4AiRockets = true;
        public const float R4MAntiAirR4 = 2.0f, R4MMaxSpeedR4 = 170f;
        // ------------------------------------------------------------------ R4b flags (fix-up after the r4_a game test; on in the me262_r4b DEV pack = its probe vehicle; false = R4a)
        // R4bRocketSight (blocker 1): Fact (HUDBoresightState.cs:103-140, 181-187; ControlsFilter.cs:770-797) the player's sight is the LEAD PIP
        // (ControlsFilter aimPoint) against the HUD boresight = the station's MEAN weapon forward; the CCIP impact point only feeds the target-camera
        // screen (TargetScreenUI.cs:29). aimPoint comes from a TrajectorySim fired from Weapons[0]'s position toward the lead point, so the rail
        // elevation moves the boresight together with the rockets and the toe cancels in the mean. R2c / R4 fitted the CCIP; r4_a measured the CCIP.
        // tools/flightmodel/me262_r4m_aim.py --pip: info v0 350 / drag 0 / grav 1.0, rails level (elevation 0: the Revi line, the MK 108 and the R4M
        // boresight are one line), toe 0.50 kept (spread only): worst pattern-centre offset 3.12 m (150-230 m/s, 1 / 6 km, 200-600 m), first pair
        // 3.3 m on a 20 deg crossing bomber. The r4_a 8-12 m misses are not reproduced by any sight data (Inference: harness, design 14 R4b note).
        public const bool R4bRocketSight = true;
        public const float R4MElevDegR4b = 0f, R4MInfoV0R4b = 350f, R4MInfoDragR4b = 0f, R4MInfoGravR4b = 1.0f;
        // R4bAiGuns (blocker 2): r4_a: with antiAir 2.0 the AI flew UsingMissiles -> RetreatToStandoff on the R4M and never used the MK 108 (0 / 2 rocket
        // hits, no kill in 200 s; R3b guns killed in 72 s). antiAir 0.6 < the MK 108's 0.9: the guns win CombatAI.ChooseHQTarget at every range
        // (R4M halved beyond 720 m, MK 108 beyond 1,440 m); the AI takes the R4M only when the guns are empty (station Ammo 0 is skipped). The player's
        // R4M is unchanged. Stated limit: the AI no longer opens with rockets.
        public const bool R4bAiGuns = true;
        public const float R4MAntiAirR4b = 0.6f;
        // R4bReviEye (blocker 3): the Revi glass stands 73 mm right of the centreline where it was measured (design rule C8; the reference's own head
        // position is 74 mm right, behind the sight). R4a kept the eye on the centreline, so the reticle on the glass showed ~6 deg (105 px) right of
        // the boresight. R4b moves the pilot figure (helmetCamPoint = Aircraft.cockpitViewPoint) so the eye sits on the reticle centre's forward line:
        // the reticle then lies on the aircraft forward = the gun and rocket boresight (a collimated sight seen straight through its glass).
        // The sight body stays where it was measured. false = R4a centred eye.
        // r5r6d (user review 1, 2026-12-11): OFF. The user: the pilot sat behind the Revi instead of in his seat and clipped the right side of the
        // frame; the reticle is visual only and centred it blocks the view; the Nimrod keeps the pilot in his seat. Design rule C8 (seat, eye and
        // figure on the centreline) wins; the Revi stays where it was measured, its reticle need not line up with the eye. See R5r6dPilotSeat.
        public const bool R4bReviEye = false;
        // R4cRocketGrav (r4_b defect 1, integration 2026-12-06): with the built R4b sight data (grav 1.0) the r4_b pattern centre fell 9.3 m low
        // and 5.3 m left at ~590 m (0 hits; fine at ~260 m). The live override [ME262] R4MSightGrav (ME262Sight.cs) measured: 1.45 over-corrects
        // (9.1 m HIGH at ~536 m), 1.23 gives 3.2 m at ~598 m and 1.0 m / 11 of 11 hits at ~241 m (study r4_b results, rows R). Fact (decompile, R4b note)
        // gravMult is read only by the player's lead-pip TrajectorySim; the AI lead uses range / muzzleVelocity, so this moves the player sight only.
        // Inference: the rocket drops ~2.6 m more at 600 m than the R4b model (replay residual); 1.23 is the measured value, not a fitted one.
        // false = the R4b grav 1.0.
        // r5r6b (fix-up, 2026-12-06): OFF until its live probe passes. Fact (decompile, ControlsFilter.cs:775-781): CalcAim's lead holds
        // 0.5 t^2 targetAccelSmoothed, re-estimated on EVERY GetAim call as dv / fixedDeltaTime. No r4_b / r5r6a R4M shot locked the target, so
        // the HUD drew no pip and only the test helper's sparse calls (every 0.35 s or more) ran CalcAim: a held target with ~0 true acceleration
        // showed accelSm y -5.7 / -1.7 / +3.1 m/s^2 at the 1.0 / 1.23 / 1.45 shots and -7.0 at the r5r6a 591 m shot (along track up to 459).
        // Inference (study r5r6b_harness/analysis/accel_artefact.py):
        // that term alone moved the pip 2.2-9.2 m at 600 m, so the three-way pick was confounded; with it removed the four 600 m shots give
        // -1.5 / -2.9 / +0.9 / +0.6 m vertical at grav 1.0 (the R4b offline fit) against 0.1 / 3.5 m at 1.23. The r5r6b R4c probe measures
        // built 1.0 and the live override 1.23 with the read-only gate (accelSm < 0.5 at fire). true = 1.23.
        public const bool R4cRocketGrav = false;
        public const float R4MInfoGravR4c = 1.23f;
        public static float R4MToeUsed => R4RocketAim ? R4MToeDegR4 : R4MToeDeg;
        public static float R4MElevUsed => R4bRocketSight ? R4MElevDegR4b : R4RocketAim ? R4MElevDegR4 : 0f;
        public static float R4MV0Used => R5r6cRocketThrow ? R4MInfoV0R5r6c : R4bRocketSight ? R4MInfoV0R4b : R4RocketAim ? R4MInfoV0R4 : R4MInfoV0;
        public static float R4MDragUsed => R4bRocketSight ? R4MInfoDragR4b : R4RocketAim ? R4MInfoDragR4 : R4MInfoDrag;
        public static float R4MGravUsed => R5r6cRocketThrow ? R4MInfoGravR5r6c : R4cRocketGrav ? R4MInfoGravR4c : R4bRocketSight ? R4MInfoGravR4b : R4RocketAim ? R4MInfoGravR4 : R4MInfoGrav;
        public static float R4MMaxSpeedUsed => R4AiRockets ? R4MMaxSpeedR4 : R4MMaxSpeed;
        public static float R4MAntiAirUsed => R4bAiGuns ? R4MAntiAirR4b : R4AiRockets ? R4MAntiAirR4 : 0.9f;
        // R4HeatTint (r3_a defect 6, Blender R4_EXTERIOR): the jet-pipe heat tint read near-black; lighter bronze, less metallic
        public const bool R4HeatTint = true;

        // ------------------------------------------------------------------ R5 flags (design 11 / 14 R5: internals, armour, tanks, damage; on in the me262_r5 DEV pack = its probe vehicle)
        // R5Internals: keep the model's R5 objects (contract r5.objects: frames / longerons / spars / ribs / tank cells / Jumo 004 internals /
        // nacelle + fin inner shells / dark seam bands at the break lines), plain 'structure' and 'tank' materials, render only (no colliders).
        // false = the objects are removed at build time (the R4b look). They are children of their own part, so they leave with it on break-up.
        public const bool R5Internals = true;
        // R5Armour (design 11; the light-fighter R5 pattern, Fact: CloneComp copies each COIN template's armorProperties, pierceArmor 20 / control surfaces 10,
        // tolerances 3-20): every part a NEW ArmorProperties from its (mirrored _L) template; pierceArmor 30 on root (cockpit armour / carry-through),
        // 20 on fus_nose (front armour bulkhead), the template's elsewhere; fireArmor 0; tolerances kept. UnitPart damage = max(pierce - pierceArmor, 0)
        // / pierceTolerance (UnitPart.cs:305), so pierceArmor only removes a flat amount per hit.
        public const bool R5Armour = true;
        public const float RootPierceArmorR5 = 30f, NosePierceArmorR5 = 20f;
        // R5SelfSealing (MSB-17 SelfSealing190 factors): the one root FuelTank leaks x0.5 and needs x1.5 pierce / blast to ignite.
        // Deviation from the brief (stated in design 14 R5): the 600 L rear auxiliary stays fuel on root (R1b ComTrim: moving 394 kg to fus_rear puts the
        // spawn CoM at ~36 % MAC, outside the 20-34 % band); its cell in fus_rear is geometry only, so a fus_rear hit does not leak.
        public const bool R5SelfSealing = true;
        public const float SealLeakR5 = 0.5f, SealIgnitionR5 = 1.5f;

        // ------------------------------------------------------------------ R6 flags (design 7 / 14 R6: liveries; on in the me262_r5r6 DEV pack = its probe vehicle)
        // R6Liveries: the seven baked liveries (blender/me262/me262_liveries.py -> assets/textures_me262/me262_livery_*.png, me262_liveries.json,
        // me262_atlas_manifest.json) replace the two R1 placeholders; base colour (= JG 7) and metal / smoothness come from the same bake.
        // false = the R1 placeholders. The aircraft stays ship-gated (FamilyBuild.ShipGated); this flag only chooses the dev-pack look.
        public const bool R6Liveries = true;
        // R6DamageMaps: the hole-order damage map + damage normals of the same bake (hole_damage189, as A6M2 / B-17G / FD-32) replace the flat
        // dmg maps. Integration: on, because R5 kept the flat R1 dmg maps (alpha 255 = no hole order) and its D2 probe expects holes to open
        // onto the R5 internals. false = the flat maps.
        public const bool R6DamageMaps = true;
        // ------------------------------------------------------------------ r5r6c flags (fix-up after the r5r6_b game test; on in the me262_r5r6c DEV pack = its probe vehicle; false = r5r6b)
        // R5r6cGearBox (r5r6_b defect 1, blocker): Fact (LandingGear.cs:480-531) BreakWheel switches on the leg's gearCollider, unparents the hinge
        // and gives it its own 90 kg Rigidbody. Our box was the whole strut mesh's bounds: it starts 216 mm inside wing_inner and 34 mm inside
        // flap_in (ME262GearStudy, unitylogs\me262_r5r6c_study.txt), and the plugin's 1.9.15 self-collision pass only paired colliders that were
        // enabled at spawn (OverlapJoint1915.cs:632), so PhysX pushed the fresh leg out of the wing: 25,881 / 26,560 N s on wing_inner_R / _L,
        // relV 0.00 (r5r6_b LogOutput_125116.log) -> impact damage 901 / 925 -> both inner wings off. Stock boxes overlap too (Fighter1 574 mm,
        // Multirole1 674 mm: the same study), so the box alone is not the whole story; the plugin piece ME262Gear.cs ([ME262] GearBreakFix) makes
        // the broken leg ignore its own aircraft. This flag clips each leg's box from the top until it clears every own collider by
        // GearBoxMargin (never below GearBoxMinHeight). false = the strut-bounds box.
        public const bool R5r6cGearBox = true;
        public const float GearBoxMargin = 0.02f, GearBoxMinHeight = 0.30f;
        // R5r6cRocketThrow (r5r6_b defect 2): Fact (r5r6_b r4c_g10_250c / _600): with the pip steady on the target the pattern sat 2.3 m low at
        // ~240 m and ~1.5 m high at ~577 m. tools/flightmodel/me262_r4m_r5r6c.py (the R4b lead-pip model, validated on those two shots within
        // 0.35 / 0.62 m) splits it: the eye is ~1.1 m above the rails (parallax, constant) and the sight's slug (aircraft v + v0, no motor)
        // arrives sooner than the accelerating R4M at short range. Rail pitch cannot help (the HUD boresight is the MEAN rail forward,
        // HUDBoresightState.cs:181-187); sight data alone leaves 1.9 / 1.6 m. MountedMissile.RailLaunch (MountedMissile.cs:150-163) spawns the
        // rocket with + railVector x railSpeed: railDirection Up, railLength 0.001 m (one frame), railSpeed R4MRailThrow gives +2.6 m/s up
        // that the sight does not see; with sight v0 370 / grav 0.6 the model gives -0.56 / +0.03 m at 250 / 600 m (bias-corrected -0.9 / +0.6),
        // envelope 150-230 m/s, 1 / 6 km, 250-600 m worst 1.87 m (as built 2.95). The live overrides [ME262] R4MSightV0 / Grav / R4MRailThrow
        // stay for the probe. false = the R4b / r5r6b set (v0 350, grav 1.0, no throw).
        public const bool R5r6cRocketThrow = true;
        public const float R4MRailThrow = 2.6f, R4MRailThrowLength = 0.001f, R4MInfoV0R5r6c = 370f, R4MInfoGravR5r6c = 0.6f;
        // ------------------------------------------------------------------ r5r6d flags (user review 1 + the r5r6_c checker blockers; on in the me262_r5r6d DEV pack = its probe vehicle; false = r5r6c)
        // R5r6dPilotSeat (U1): CHECK rows only (the move itself is R4bReviEye = false): cockpit eye, pilot figure and seat on the centreline, the
        // baked pilot figure clear of every exterior shell (skin, canopy frames, glass) by >= PilotClearMin on rays from the cockpit axis; the R4b
        // pose (+74 mm) is measured too as the failure path (it must show the clip the user saw).
        public const bool R5r6dPilotSeat = true;
        public const float PilotClearMin = 0.005f; public static float PilotClearBelowEye = 0.45f;   // r5r6d: 5 mm = mesh precision (any positive margin is no clip); 0.45 m under the eye = shoulders, elbows, head (below that the hood meets the skin at the sill and a sideways ray can pass between them)
        // R5r6dGlassUV (U2 "the glass looks broken"): Fact (assets/model_me262/me262.blend, scratch/me262_r5r6d/glass_uv_probe.py) every glass face of
        // canopy_hood / _rear / _windscreen carries its own 0..1 UV square (1,128 faces), and the copied stock glass material samples the COIN canopy
        // UV atlas (COIN_glass_b: white pane shapes on black, 40 % black) on UV0, so every small face shows the whole black-and-white pane sheet:
        // a mosaic of white shards on black. Our released A6M2 and its twin glass samples one texel (UV0 (0, 0) on every glass vertex). Fix: the same,
        // at build time (no model or texture change). false = the model's UVs.
        public const bool R5r6dGlassUV = true;
        // R5r6dExtFlash (r5r6_c MK: 0 of 8 mid-burst stills show a muzzle flash outside). Fact: R4SmallFlash cut the flash to 0.30-0.50 m (r4_a:
        // outside 0-1 frames of 60, r3_b 14-16); the cockpit glow (r3_b) was the flash itself. Aircraft.SetCockpitRenderers (Aircraft.cs:1443-1452)
        // turns every Aircraft.exteriorRenderers entry OFF in the cockpit view and ON outside. Fix: a second flash per gun at the R3b size / place
        // (0.6-1.2 m, 0.30 m ahead of the port, Local, plain billboard) whose renderer is listed in exteriorRenderers only: seen from outside,
        // never drawn in the cockpit. The R4 small flash stays as it was (the pilot's own flash over the coaming). false = r5r6c.
        public const bool R5r6dExtFlash = true;
        public const float Mk108ExtFlashMin = 0.6f, Mk108ExtFlashMax = 1.2f, Mk108ExtFlashAhead = 0.30f;
        static readonly List<Renderer> extFlashR = new List<Renderer>();
        // R5r6dCanopy (U3): Fact (decompile) the game opens a canopy only in AircraftSelectionMenu (preview, AircraftSelectionMenu.cs:490) and in
        // Aircraft.RpcJettisonCanopy when IsLanded() (radarAlt < 5 m, speed < 2.5 m/s; Aircraft.cs:1560-1567, 2778-2786), i.e. the Eject key /
        // radial-menu Eject on the ground (PilotPlayerState.cs:174-180) or the AI taxi-in Disembark (AIPilotTaxiState.cs:181-187). Our wiring
        // equals the released A6M2 and its twin (stock Canopy, Aircraft.canopies); openSpeed 0.5 -> 0.6 (the released value, ~1.7 s); CHECK row for the chain.
        public const bool R5r6dCanopy = true;
        public const float HoodOpenSpeedR5r6d = 0.6f;
        // r5r6d one engine out (r5r6_c D3S: hands-off roll-off ~2.6 deg/s toward the dead engine). Fact (ControlsFilter.cs:287-298): the FBW roll
        // command = rollTightness x roll-rate error + rollTrim; rollTrim integrates at rollTrimRate and is clamped to +-rollTrimLimit (template 0.05).
        // Study (tools/me262_unity_study/ME262OeiStudy.cs, game lift law, unitylogs/me262_r5r6d_oei.txt, 180 m/s): one engine out needs 12.8 % of
        // full aileron to hold the wings (slip 1.64 deg x L_beta 35.6 against L_da 7.9 per q); stock T/A-30 needs 4.4 % under its 5 % limit,
        // Multirole1 6.3 % under 10 %. 0.20 = the Multirole1 margin (1.6 x the need). Live probe D3S again.
        public const bool R5r6dRollTrim = true;
        public const float RollTrimLimitR5r6d = 0.20f;
        // ------------------------------------------------------------------ r5r6e flags (user review 1 game evidence ur1_ev; on in the me262_r5r6e DEV pack; false = r5r6d)
        // R5r6eLampColour (ur1_ev E6a: with [ME262] Dials = On the lit gear lamps read pale mint (195,234,182) and peach, not green / red). Cause
        // (inference from the numbers): albedo (0.25,1,0.30) under cockpit light + emission (0.35,1.6,0.40) puts 0.6-0.7 linear into the two minor
        // channels and > 2 into the major one; the tonemapper rolls the major channel off near white and the minor channels come up, so the hue
        // washes out. Fix: a dark lens albedo (the lit disc is only shown when lit) and a saturated emission whose major channel stays <= 1.0 and
        // whose minor channels are <= 1/8 of it. false = the R4 values.
        public const bool R5r6eLampColour = true;
        public static readonly Color LampRedAlbR5r6e = new Color(0.20f, 0.02f, 0.01f), LampRedEmiR5r6e = new Color(0.85f, 0.040f, 0.012f);
        public static readonly Color LampGreenAlbR5r6e = new Color(0.02f, 0.12f, 0.03f), LampGreenEmiR5r6e = new Color(0.045f, 0.60f, 0.070f);
        // ------------------------------------------------------------------ R8 flags (user 12-11 after flying r5r6i: rockets for ground targets + 250 kg bombs; on in the me262_r8a
        // DEV pack = its probe vehicle; false = r5r6k). History: docs/me262_r8_history.md; mechanics: docs/me262_r8_mechanics.md; design 6.4.
        // R8GroundRockets: the ONE rocket slot (renamed 'Rockets') offers the R4M (unchanged: same mount / info / sight data / AI rule, still
        // weaponOptions[1]) + Panzerblitz 2 (R4M motor + 8.8 cm Panzerschreck shaped charge, 6 per rack) + Panzerblitz 3 (55 mm shaped charge,
        // 12 per rack), all on the same wooden racks and hardpoints. The user's names "R4HL 88mm" / "R4HL 55mm" = PB 2 / PB 3 (history 1).
        public const bool R8GroundRockets = true;
        // R8Bombs: a 'Bombs' slot with SC 250 / SD 250 (one per pylon, a pair) on two faired nose pylons under the forward fuselage (history 2: the
        // A-2a racks were there, not under the wings); it and the rocket slot preclude each other (HardpointSet.precludingHardpointSets both
        // ways, the shipped A6M2 Bombs <-> Special pattern). Models: blender/me262/build_me262_stores.py -> assets/model_me262/me262_stores.json.
        public const bool R8Bombs = true;
        // R8JaboRole: OFF (offered, decided by an AI probe): AircraftDefinition.roleIdentity.antiSurface 0.2 -> 0.4. The game multiplies every
        // target score by our own role (WeaponStation.cs:435), so with 0.2 the AI bombs / fires Panzerblitz only when no enemy aircraft is the
        // better target (mechanics 3.2). Raising it changes the whole aircraft (threat seen by others, every attack choice).
        public const bool R8JaboRole = false;
        // R8StockPresets (r8e, USER DECISION 12-11): AI aircraft taking ground stores and then dogfighting is stock Nuclear Option behaviour, not a mod
        // bug, so every preset stays enabled for AI spawns exactly like the stock aircraft (AircraftParameters.GetRandomStandardLoadout picks evenly
        // among the presets that are not disabled). false = the r8b rule (the two ground presets disabled while R8JaboRole is off).
        public const bool R8StockPresets = true;
        // R8PylonSkin (r8c review fix 4): the bomb pylon fairing is drawn with the airframe paint (ME262_paint; its UVs sit on the livery-atlas
        // patch of the belly above it, build_me262_stores.py) and the mount registers it as a skinnable renderer (stock ColorableMount, as the
        // stock gun pods do: ColorableMount.AttachToAircraft -> WeaponManager.RegisterSkinnable -> UpdateColorables sets _Livery), so it takes
        // every livery. false = the plain RLM 76 r8_pylon colour (r8b). Dev pack only (R8Bombs is ship-gated).
        public const bool R8PylonSkin = true;
        // R8AiGround (r8d, fix F2 of the r8a game test: an AI given Panzerblitz made 0 launches in 300 s): (1) Panzerblitz / bomb
        // effectiveness.antiSurface x R8AiGroundScale (10: PB 2 6.0, PB 3 5.0, SC 250 5.0, SD 250 4.5; the shipped B-25H / GA-25X cannon used 1.2 > 1
        // the same way) so an ME262 that CARRIES them picks ground targets (R4M / MK 108 untouched: a guns or R4M ME262 is unchanged);
        // (2) Panzerblitz maxRange 1000 -> 650 m (the AI fires nose-on with no drop term: model hits 9-12 / 12 at 400-600 m, 0 beyond 800;
        // the player pip ends at 650 m too) and minAlignment 3 -> 1.5 deg. The break-off cause itself (UseMissiles: ground within velocity x 5 s
        // = any dive inside ~1000 m) is the plugin piece AiGroundRocketPass (ME262GroundAim.cs). false = the r8a values.
        // r8g (2026-12-12, USER DECISION): OFF. The user judged that the rocket-attack fixes made the Me 262 AI worse; the poor AI rocket attack is
        // a stock Nuclear Option limit, not a mod bug. So the AI runs on plain stock-style values: antiSurface PB 2 0.6 / PB 3 0.5 / SC 250 0.5 /
        // SD 250 0.45 (stock rockets 0.55, stock 250 kg bomb 0.5), Panzerblitz maxRange 1000 m / minAlignment 3 deg (the r8a values). Do not turn on.
        public const bool R8AiGround = false;
        public const float R8AiGroundScale = 10f, ATMaxRangeR8d = 650f, ATMinAlignmentR8d = 1.5f;
        public static float AiGroundScale => R8AiGround ? R8AiGroundScale : 1f;
        public static float ATMaxRange => R8AiGround ? ATMaxRangeR8d : ATMaxRangeR8a;
        public static float ATMinAlignment => R8AiGround ? ATMinAlignmentR8d : ATMinAlignmentR8a;
        // R8Names (r8d, fix F3): WeaponMount.Initialize REWRITES mountName = info.weaponName + " x" + rails (one rail: weaponName alone), so the
        // asset mountName is set to exactly that and the weaponName carries the name the docs use. false = the r8a names.
        public const bool R8Names = true;
        // R8MountMass (r8d, fix F4): WeaponMount.Initialize sets mass = emptyMass + massPerRound x rounds and Hardpoint.ModifyMass adds emptyMass:
        // r8a left emptyMass 0, so the 21 kg racks and 25 kg pylons were not counted (2 SC 250 showed 619 kg). Racks emptyMass R8RackEmpty,
        // pylons PylonMass. The R4M mount (emptyMass 50 copied from the stock RocketPod1_single: rack 96 kg in game, not 67) is left as it is.
        public const bool R8MountMass = true;
        public const float R8RackEmpty = 21f;
        public const float JaboAntiSurfaceR8 = 0.4f;
        public static string RocketSetName => R8GroundRockets ? "Rockets" : "R4M Rockets";
        public static int StdLoadoutCount => (R4MRockets ? 2 : 1) + (R8GroundRockets ? 1 : 0) + (R8Bombs ? 1 : 0);
        static readonly List<string> gearBoxLog = new List<string>();
        static readonly List<(string file, string label, string faction, bool both)> Liveries = new List<(string, string, string, bool)>();
        public static string MirrorTemplate(string t) => t.EndsWith("_R") ? t.Substring(0, t.Length - 2) + "_L" : t;
        static readonly Dictionary<string, ArmorProperties> tplArmour = new Dictionary<string, ArmorProperties>();
        static readonly Dictionary<string, float> coinTank = new Dictionary<string, float>();
        static void Armour(AeroPart ap, PartSpec s)
        {
            var af = Fld(typeof(UnitPart), "armorProperties");
            var tq = (ArmorProperties)af.GetValue(TplComp<AeroPart>(MirrorTemplate(s.template)));
            tplArmour[s.name] = new ArmorProperties { pierceArmor = tq.pierceArmor, blastArmor = tq.blastArmor, fireArmor = tq.fireArmor, pierceTolerance = tq.pierceTolerance,
                blastTolerance = tq.blastTolerance, fireTolerance = tq.fireTolerance, overpressureLimit = tq.overpressureLimit };
            af.SetValue(ap, new ArmorProperties
            {
                pierceArmor = s.name == "ME262" ? RootPierceArmorR5 : s.name == "fus_nose" ? NosePierceArmorR5 : tq.pierceArmor, blastArmor = tq.blastArmor, fireArmor = 0f,
                pierceTolerance = tq.pierceTolerance, blastTolerance = tq.blastTolerance, fireTolerance = tq.fireTolerance, overpressureLimit = tq.overpressureLimit
            });
        }
        static float WantPierceArmour(string part) => part == "ME262" ? RootPierceArmorR5 : part == "fus_nose" ? NosePierceArmorR5 : tplArmour.TryGetValue(part, out var a) ? a.pierceArmor : -1f;
        static Newtonsoft.Json.Linq.JObject R5Objects() => (Newtonsoft.Json.Linq.JObject)contract["r5"]?["objects"];
        static string[] NoseDoorNames() => ((Newtonsoft.Json.Linq.JObject)contract["r3"]["doors"]).Properties().Select(p => p.Name).Where(n => n.StartsWith("door_nose")).OrderBy(n => n).ToArray();

        // ------------------------------------------------------------------ engines (design 3.1; tools/flightmodel/me262_fm.py CONST)
        public const float MaxThrust = 8800f;                 // N per engine (HIST 8.8 kN)
        public const float SpoolRate = 200f;                  // rpm/s: idle -> full ~10 s (stock T/A-30 700); range 150-300 (A1 may raise it to 300)
        public const float StartupRate = 200f, MinRPM = 1000f, MaxRPM = 3000f;
        public const float FuelMin = 0.05f, FuelMax = 0.25f;  // kg/s per engine (critic change 0.35 -> 0.25)
        public const float JetMaxSpeed = 250f, MinDensity = 0.25f, IRMin = 2f, IRMax = 5f, TurbineMaxPitch = 1.5f;
        public static readonly (float h, float v)[] AltitudeThrust = { (0f, 1.000f), (3000f, 0.813f), (6000f, 0.624f), (8000f, 0.477f), (10000f, 0.358f), (12000f, 0.251f), (15000f, 0.160f) };
        public const string FailLeft = "LEFT ENGINE FAILURE", FailRight = "RIGHT ENGINE FAILURE";   // design 10: indicator names == failureMessage

        // ------------------------------------------------------------------ masses, fuel (design 3.5; me262_spec.MASSES / TANKS)
        public const float FuelDensity = 0.82f;
        public const float FuelRootL = 900f + 170f + 900f, FuelRearL = 600f;   // front main + under-seat + rear main in 'root', rear auxiliary in fus_rear
        public const float DefaultFuel = 0.8f;
        // ------------------------------------------------------------------ CoM trim (R1b; G0 blocker 1)
        // In the game every AeroPart gets its own Rigidbody (Aircraft.SetComplexPhysics -> AeroPart.CreateRB) whose CoM Unity puts at the volume
        // centroid of that part's colliders, so a part's mass cannot sit at its me262_spec.MASSES centroid. G0 (`com`, full fuel): 6,824 kg at
        // z -0.309 = 51.7 % MAC, 0.08 m behind the main axle -> tail-sit, no take-off, pitch-up. Fix by mass, not geometry (memory
        // bugfix-review-2026-11-07: "tell the game the weight of things"): the game masses move between parts (total stays 4,600 kg) and the
        // rear auxiliary tank's fuel is carried by 'root' (one 2,570 L tank), so fuel burn moves the CoM only ~5 % MAC. Gate: the PhysX
        // collider-centroid CoM (RunCheck) at 80 % fuel + ammo inside ComSpawnPct, every fuel / ammo case inside ComAnyPct, nose leg loaded.
        public const bool ComTrimG0 = true;
        public static readonly Dictionary<string, float> ComTrim = new Dictionary<string, float> { { "ME262", -450f }, { "fus_rear", -100f }, { "fus_nose", 550f } };
        public static readonly (float lo, float hi) ComSpawnPct = (24f, 30f), ComAnyPct = (20f, 34f);
        public const float ComMinNoseShare = 0.05f;           // static nose-leg share of the weight in every case (stock tricycle ~0.08-0.15)
        static float GameMass(string part, float specMass) => specMass + (ComTrimG0 && ComTrim.TryGetValue(part, out var d) ? d : 0f);
        static string FuelPart(string specPart) => ComTrimG0 ? "ME262" : specPart;   // the rear auxiliary tank rides on root (see above)
        // ------------------------------------------------------------------ flight model (Inf; R2 F1 / F2 settle)
        public const float WingIncidence = 1.5f, StabIncidence = 0f, AlphaLimiter = 14.5f;   // A6M2 airfoil set (CLmax angle 16 deg = limiter + incidence)
        public const float DihedralDeg = 6.1f;                // me262_spec.DIHEDRAL_DEG = atan(0.107)
        public const float AileronThrow = 18f, ElevatorThrow = 25f, RudderThrow = 25f;
        const float FlapVisualDeg = 37f, FlapLiftDeg = 12f, FlapDeployedArea = 1.1f, FlapSpeedDeployed = 75f, FlapSpeedRetracted = 85f;   // design 3.2 travel 37 deg
        public const float AirbrakeDrag = 0.8f, AirbrakeOpenSpeed = 1.0f;
        // ------------------------------------------------------------------ gear (design 4.5; me262_fm.GEAR; B-25H law)
        public const float GearMainK = 450000f, GearMainC = 30000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;
        public const float GearNoseK = 250000f, GearNoseC = 15000f, GearNoseTravel = 0.32f, GearNoseMaxComp = 0.28f;
        const float NoseSteerLock = 30f, NoseSteerSpeed = 40f, NoseAligning = 5f, GearFoldSpeed = 15f, NoseContactArea = 0.05f;   // B25HBuild nose + 1.8.6F contact
        const float MainGearDrag = 0.15f, NoseGearDrag = 0.10f;
        const float SpawnLift = 0.03f;
        // ------------------------------------------------------------------ MK 108 (design 6.1; me262_fm.INFO['MK108'])
        public const float Mk108Rate = 650f, Mk108V0 = 520f, Mk108Drag = 0.176f, Mk108Pierce = 350f, Mk108Blast = 0.12f, Mk108Mass = 0.33f, Mk108Range = 1000f;
        public const float Mk108MaxAltitude = 15000f, Mk108MaxSpeed = 400f;   // R0 finding (1): CombatAI drops targets above these (stock 30 mm info: 100 m/s)
        public const int RoundsUpper = 100, RoundsLower = 80;
        public const float AmmoMountMass = 173f;              // design 6.1 (360 x 0.48 kg with links)
        public const float Mk108SoundPitch = 1.4f;
        public const int FlareCount = 48;
        // ------------------------------------------------------------------ AI / identity (design 1, 8)
        public const float TakeoffDistance = 900f, AiTakeoffSpeed = 55f, AiApproachSpeed = 64f, AiLandingSpeed = 56f, AiShortLandingSpeed = 54f;
        public const float AiCornerSpeed = 140f, AiMaxSpeed = 235f, AiCruiseThrottle = 0.8f, AiTurningRadius = 600f, AiGroundTurningRadius = 10f, AiMinRadarAlt = 80f;
        public const float GLimit = 7f, FbwGLimit = 6.5f, FbwTakeoffSpeed = 50f;
        public const float FbwMaxRollAngVel = 4f, FbwMaxRollSpeed = 1.0f, FbwRollTightness = 0.5f;   // A6M2 r4b values (heavy ailerons when fast)
        // MAC (me262_spec.mac_pre() x K, Unity z of its LE = spec y x K - cg_blender y): 1.932 m, LE z 0.690 (stub checks)
        public const float MacLen = 1.932f, MacLeZ = 0.690f;
        static readonly string[] Hangars = { "hangar_med", "revetment1", "shelter1" };   // design 8: land only, no carriers

        static readonly BindingFlags BF = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        // ------------------------------------------------------------------ part table (design 3.5 masses; areas per part, Inf)
        enum Lift { Own, Wing, Stab, Fin, Hinge }
        class PartSpec
        {
            public string name, parent, mesh, template; public float mass, wingArea, dragArea, dihedral, incidence; public int airfoil; public Lift lift; public float joint;
            public PartSpec(string n, string p, string m, string t, float mass, float wa, float da, int af, Lift l, float j, float dih = 0f, float inc = float.NaN)
            { name = n; parent = p; mesh = m; template = t; this.mass = mass; wingArea = wa; dragArea = da; airfoil = af; lift = l; joint = j; dihedral = dih; incidence = inc; }
        }
        // airfoils: 0 wing, 1 tail / body, 2 aileron, 3 elevator. Wing 21.2 m^2 = root 5.02 + 2 x (inner 3.12 + flap_in 0.60 + outer 3.08 + flap_out 0.55
        // + aileron 0.62 + tip 0.13) (strip areas of me262_spec.WING at the built scale). Tail: stab 1.15 + elevator 0.85 per side, fin 1.3 on fus_tail,
        // rudder 0.8. Body drag areas 0.33 m^2 in all; with the wing / tail profile drag ~ the R0 CdA 0.531 (Inf; F1 sets it).
        static List<PartSpec> Parts()
        {
            var l = new List<PartSpec>
            {
                new PartSpec("ME262",    null,       "root",     "COIN:COIN",      1075, 5.02f, 0.10f, 0, Lift.Wing, 0, 0f),     // centre section + fuselage, cockpit, tanks
                new PartSpec("fus_nose", "ME262",    "fus_nose", "COIN:fuselage",   450, 0.30f, 0.04f, 1, Lift.Own, 200000),      // guns, ammo, nose gear, front armour
                new PartSpec("fus_rear", "ME262",    "fus_rear", "COIN:tailboom_L", 220, 0.40f, 0.03f, 1, Lift.Own, 150000),
                new PartSpec("fus_tail", "fus_rear", "fus_tail", "COIN:tailboom_L", 120, 1.30f, 0.02f, 1, Lift.Fin, 90000),       // tail cone + fin
                new PartSpec("rudder",   "fus_tail", "rudder",   "COIN:rudder_L",    15, 0.80f, 0.00f, 1, Lift.Hinge, 15000),
            };
            foreach (var s in new[] { "L", "R" })
            {
                l.Add(new PartSpec("wing_inner_" + s, "ME262",           "wing_inner_" + s, "COIN:wing1_" + s,   260, 3.12f, 0.00f, 0, Lift.Wing, 220000, DihedralDeg));
                l.Add(new PartSpec("nacelle_" + s,    "wing_inner_" + s, "nacelle_" + s,    "COIN:fuselage",     850, 0.30f, 0.07f, 1, Lift.Own, 160000));
                l.Add(new PartSpec("wing_outer_" + s, "wing_inner_" + s, "wing_outer_" + s, "COIN:wing2_" + s,   140, 3.08f, 0.00f, 0, Lift.Wing, 140000, DihedralDeg));
                l.Add(new PartSpec("wing_tip_" + s,   "wing_outer_" + s, "wing_tip_" + s,   "COIN:wing3_" + s,    20, 0.13f, 0.00f, 0, Lift.Wing, 40000, DihedralDeg));
                l.Add(new PartSpec("aileron_" + s,    "wing_outer_" + s, "aileron_" + s,    "COIN:aileron_" + s,  15, 0.62f, 0.00f, 2, Lift.Hinge, 20000));
                l.Add(new PartSpec("flap_in_" + s,    "wing_inner_" + s, "flap_in_" + s,    "COIN:flap_" + s,     15, 0.60f, 0.00f, 0, Lift.Hinge, 15000));
                l.Add(new PartSpec("flap_out_" + s,   "wing_outer_" + s, "flap_out_" + s,   "COIN:flap_" + s,     15, 0.55f, 0.00f, 0, Lift.Hinge, 15000));
                l.Add(new PartSpec("stab_" + s,       "fus_tail",        "stab_" + s,       "COIN:hstab",         35, 1.15f, 0.00f, 1, Lift.Stab, 30000));
                l.Add(new PartSpec("elevator_" + s,   "stab_" + s,       "elevator_" + s,   "COIN:elevator",      10, 0.85f, 0.00f, 3, Lift.Hinge, 15000));
            }
            return l;
        }
        // memory multipart-wing-joint-solver / design 4.3: 100 PhysX iterations on every joint owned by a wing, nacelle or tail part
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.4): 19 = the largest count that keeps AeroPart.CreateJoints on the rigid FixedJoint path (>= 20 = sprung HingeJoint)
        public const int JointSolverIterations = 19;
#else
        public const int JointSolverIterations = 100;
#endif
        static bool SolverOwner(string part) => part.StartsWith("wing_") || part.StartsWith("nacelle_") || part.StartsWith("stab_") || part == "fus_tail";

        // ------------------------------------------------------------------ state for one build
        static GameObject root;
        static readonly Dictionary<string, GameObject> tpl = new Dictionary<string, GameObject>();
        static readonly HashSet<Transform> tplRoots = new HashSet<Transform>();
        static readonly Dictionary<string, AeroPart> parts = new Dictionary<string, AeroPart>();
        static readonly Dictionary<string, GameObject> partGO = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Transform> liftNormals = new Dictionary<string, Transform>();
        static readonly List<Mesh> generatedMeshes = new List<Mesh>();
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();
        static readonly List<string> log = new List<string>();
        static readonly List<ParticleSystem> ourParticles = new List<ParticleSystem>();
        static readonly List<Pilot> crew = new List<Pilot>();
        static readonly List<HardpointSet> sets = new List<HardpointSet>();
        static readonly Dictionary<string, Texture2D> tex = new Dictionary<string, Texture2D>();
        static readonly List<GameObject> engineGOs = new List<GameObject>();
        static readonly List<AudioSource> engineAudio = new List<AudioSource>();
        static Aircraft aircraft; static ControlsFilter controlsFilter; static WeaponManager weaponManager;
        static Newtonsoft.Json.Linq.JObject contract;
        static Vector3 cgB;                 // contract cg_blender: Blender (x, y fwd, z up) of the prefab origin
        static Transform helmetCam;
        static WeaponMount ammoMk108; static WeaponInfo infoMk108;
        static WeaponMount r4mMount; static WeaponInfo r4mInfo; static MissileDefinition r4mDef; static GameObject r4mRocketGO, r4mMountGO;
        static LandingGear noseGear;

        static void L(string s) { log.Add(s); Debug.Log("[B25H] ME262 " + s); }
        // contract positions are Blender world coordinates; the prefab origin is the CoM (cg_blender): Unity = (x, z - cg z, y - cg y)
        static Vector3 B2U(Newtonsoft.Json.Linq.JToken t) => new Vector3((float)t[0] - cgB.x, (float)t[2] - cgB.z, (float)t[1] - cgB.y);
        static Vector3 B2UDir(Newtonsoft.Json.Linq.JToken t) => new Vector3((float)t[0], (float)t[2], (float)t[1]);

        // =================================================================== entry points
        public static void BuildOnly() => BuildAssets();

        public static bool BuildAssets()
        {
            bool ok = false;
            log.Clear(); tpl.Clear(); tplRoots.Clear(); parts.Clear(); partGO.Clear(); aircraft = null; controlsFilter = null; weaponManager = null;
            liftNormals.Clear(); generatedMeshes.Clear(); mats.Clear(); ourParticles.Clear(); glassUvLog.Clear(); extFlashR.Clear(); crew.Clear(); sets.Clear(); engineGOs.Clear(); engineAudio.Clear();
            ammoMk108 = null; infoMk108 = null; noseGear = null; helmetCam = null; doorPoses.Clear();
            r4mMount = null; r4mInfo = null; r4mDef = null; r4mRocketGO = null; r4mMountGO = null;
            r8Rockets.Clear(); r8Bombs.Clear(); storesJson = null; r8BombHps.Clear();
            try
            {
#if GAME035   // 2026-12-21 release 2.0.0 (game 0.35 only; RELEASE_CHECKLIST_2.0.0.md step 0; Me 262 lock entry release_2026_12_21 in tools/fi44_me262_lock.json): released, built in release and dev packs alike
#else
                if (!FamilyBuild.DevPackEnabled) throw new Exception("SHIP GATE: the Me 262 is built only for a dev pack (HP_DEV=1)");
#endif
                PrepareFolders();
                contract = LoadContract();
                var cg = contract["cg_blender"]; cgB = new Vector3((float)cg[0], (float)cg[1], (float)cg[2]);
                var model = ImportModel();
                ImportTextures();
                LoadTemplates();
                BuildMaterials();
                root = (GameObject)Object.Instantiate(model);
                root.name = "ME262";
                BuildPrefab();
                var prefab = SaveEverything();
                DestroyTemplates();
                Object.DestroyImmediate(root);
                AssetDatabase.SaveAssets();
                ok = RunCheck(prefab);
                L($"ASSETS DONE check={(ok ? "PASS" : "FAIL")} folder={Folder}");
            }
            finally
            {
                DestroyTemplates();
                File.AppendAllText(LogPath, string.Join("\n", log) + "\n");
            }
            return ok;
        }

        public static void Check()
        {
            log.Clear();
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/ME262.prefab");
            if (prefab == null) throw new Exception("prefab not built");
            contract = LoadContract();
            var cg = contract["cg_blender"]; cgB = new Vector3((float)cg[0], (float)cg[1], (float)cg[2]);
            RunCheck(prefab);
            File.WriteAllText(LogPath, string.Join("\n", log) + "\n");
        }

        // =================================================================== import
        static void PrepareFolders()
        {
            if (AssetDatabase.IsValidFolder(Folder)) AssetDatabase.DeleteAsset(Folder);
            foreach (var f in new[] { Folder, Folder + "/Textures", Folder + "/Materials", Folder + "/Generated", Folder + "/Liveries", SrcDir })
                Blueprinter.BlueprinterAssets.EnsureFolder(f);
            File.WriteAllText(LogPath, $"ME262 build {DateTime.Now:s}\n");
        }

        static Newtonsoft.Json.Linq.JObject LoadContract()
        {
            var p = Path.Combine(Path.GetDirectoryName(RepoModel), "me262_contract.json");
            if (!File.Exists(p)) throw new Exception("no model contract " + p + " (run blender/me262/run_me262.py)");
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(p));
            if ((string)jo["meta"]["jsonKey"] != JsonKey) throw new Exception("contract is not the ME262 model");
            return jo;
        }

        static GameObject ImportModel()
        {
            var dst = SrcDir + "/me262.fbx";
            File.Copy(RepoModel, dst, true);
            AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceUpdate);
            var mi = (ModelImporter)AssetImporter.GetAtPath(dst);
            mi.isReadable = true; mi.importAnimation = false; mi.importCameras = false; mi.importLights = false;
            mi.globalScale = 1f; mi.useFileScale = true; mi.importBlendShapes = false;
            mi.SaveAndReimport();
            L($"model imported {dst} ({new FileInfo(RepoModel).Length} bytes)");
            return AssetDatabase.LoadAssetAtPath<GameObject>(dst);
        }

        static Texture2D ImportTex(string src, string name)
        {
            if (!File.Exists(src)) throw new Exception("missing texture " + src + " (run blender/me262/run_me262.py)");
            var dst = $"{Folder}/Textures/{name}.png";
            if (Path.GetFullPath(src) != Path.GetFullPath(dst)) File.Copy(src, dst, true);
            AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(dst);
            bool normal = name.EndsWith("_n");
            bool linear = name.EndsWith("_m") || name.EndsWith("_ao") || normal;
            ti.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            ti.sRGBTexture = !linear; ti.mipmapEnabled = true; ti.maxTextureSize = 2048;
            ti.textureCompression = TextureImporterCompression.Compressed;
            ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(dst);
        }

        // R6: the livery table written by blender/me262/me262_liveries.py (keys in design-7 order; JObject keeps the file order)
        static void LoadLiveryTable()
        {
            Liveries.Clear();
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTextures, "me262_liveries.json")));
            foreach (var kv in jo)
            {
                var e = (Newtonsoft.Json.Linq.JObject)kv.Value;
                Liveries.Add((Path.GetFileNameWithoutExtension((string)e["texture"]), (string)e["name"],
                    ((string)e["faction"]).ToUpperInvariant().Contains("PALA") ? "PALA" : "BDF", e["both"] != null && (bool)e["both"]));
            }
        }

        static (float, LiveryData.TextureColor[]) LiveryJson(string file)
        {
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTextures, "me262_liveries.json")));
            foreach (var kv in jo)
            {
                var e = (Newtonsoft.Json.Linq.JObject)kv.Value;
                if (Path.GetFileNameWithoutExtension((string)e["texture"]) != file) continue;
                var cols = new List<LiveryData.TextureColor>();
                foreach (var c in (Newtonsoft.Json.Linq.JArray)e["colors"])
                {
                    var h = ((string)c["color"]).TrimStart('#'); if (h.Length == 6) h += "FF";
                    byte B(int o) => Convert.ToByte(h.Substring(o, 2), 16);
                    cols.Add(new LiveryData.TextureColor { Color = new Color32(B(0), B(2), B(4), B(6)), Count = (int)c["count"] });
                }
                return ((float)e["glossiness"], cols.ToArray());
            }
            return (0.2f, new LiveryData.TextureColor[0]);
        }

        // R1: the placeholder skin (assets/textures_me262/me262_skin_placeholder.png, 2048, from build_me262.py) is the base colour of both
        // placeholder liveries; the other skin maps are flat (generated here: normal up, metal 0 / smoothness 0.35, AO white). R6 bakes the real set.
        static Texture2D FlatTex(string name, Color32 c, int n = 256)
        {
            var t = new Texture2D(n, n, TextureFormat.RGBA32, false);
            t.SetPixels32(Enumerable.Repeat(c, n * n).ToArray()); t.Apply();
            var path = $"{Folder}/Textures/{name}.png";
            File.WriteAllBytes(path, t.EncodeToPNG());
            Object.DestroyImmediate(t);
            return ImportTex(path, name);
        }

        static void ImportTextures()
        {
            tex.Clear();
            tex["me262_skin_b"] = ImportTex(Path.Combine(RepoTextures, "me262_skin_placeholder.png"), "me262_skin_b");
            tex["me262_skin_n"] = R3PanelMaps ? ImportTex(Path.Combine(RepoTextures, "me262_skin_n.png"), "me262_skin_n") : FlatTex("me262_skin_n", new Color32(128, 128, 255, 255));
            tex["me262_skin_m"] = FlatTex("me262_skin_m", new Color32(0, 0, 0, 90));
            tex["me262_skin_ao"] = R3PanelMaps ? ImportTex(Path.Combine(RepoTextures, "me262_skin_ao.png"), "me262_skin_ao") : FlatTex("me262_skin_ao", new Color32(255, 255, 255, 255));
            tex["me262_skin_dmg_b"] = FlatTex("me262_skin_dmg_b", new Color32(40, 38, 36, 255));
            tex["me262_skin_dmg_n"] = FlatTex("me262_skin_dmg_n", new Color32(128, 128, 255, 255));
            if (R4Cockpit) tex["me262_gauges"] = ImportTex(Path.Combine(RepoTextures, "me262_gauges.png"), "me262_gauges");   // R4 dial atlas (textures/make_cockpit_art_me262.py), UV0 cells
            Cockpit2.Textures(contract, tex, ImportTex, RepoTextures);   // [ck2 2026-12-24]
            if (R6Liveries)
            {   // R6: baked skin set + the seven liveries (all on the atlas named by me262_atlas_manifest.json)
                LoadLiveryTable();
                tex["me262_skin_b"] = ImportTex(Path.Combine(RepoTextures, "me262_skin_b.png"), "me262_skin_b");
                tex["me262_skin_m"] = ImportTex(Path.Combine(RepoTextures, "me262_skin_m.png"), "me262_skin_m");
                if (R6DamageMaps)
                {
                    tex["me262_skin_dmg_b"] = ImportTex(Path.Combine(RepoTextures, "me262_skin_dmg_b.png"), "me262_skin_dmg_b");
                    tex["me262_skin_dmg_n"] = ImportTex(Path.Combine(RepoTextures, "me262_skin_dmg_n.png"), "me262_skin_dmg_n");
                }
                foreach (var lv in Liveries) tex[lv.file] = ImportTex(Path.Combine(RepoTextures, lv.file + ".png"), lv.file);
                L($"R6 liveries: {Liveries.Count} table rows, {Liveries.Select(x => x.file).Distinct().Count()} textures; damage maps {(R6DamageMaps ? "baked" : "flat")}");
            }
            L($"textures: {tex.Count} (placeholder skin from {RepoTextures}, {(R3PanelMaps ? "R3 baked normal + AO" : "flat normal / AO")}, flat metal / damage maps generated)");
        }

        // =================================================================== stock templates (starting values only)
        static void LoadTemplates()
        {
            foreach (var n in (R4MRockets ? new[] { "COIN", "CAS1", "trainer", "gun_57mm_pod", "Rocket1", "RocketPod1_single" } : new[] { "COIN", "CAS1", "trainer", "gun_57mm_pod" })
                .Concat(R8Bombs ? new[] { "bomb_250_1", "bomb_250_single" } : new string[0]))   // R8: the stock PAB-250 body + single mount (A6M2 Stores pattern)
            {
                var p = AssetDatabase.LoadAssetAtPath<GameObject>($"{DNS}/GameObject/{n}_PLACEHOLDER.prefab");
                if (p == null) throw new Exception("missing placeholder " + n);
                var inst = (GameObject)Object.Instantiate(p);
                inst.name = "TEMPLATE_" + n;
                inst.SetActive(false);
                tpl[n] = inst; tplRoots.Add(inst.transform);
            }
        }

        // =================================================================== materials (model slots: me262_skin, inner, metal_dark, interior, glass, tyre, gear_metal, frame)
        static readonly Dictionary<string, (Color col, float met, float sm)> PlainMats = new Dictionary<string, (Color, float, float)> {
            { "inner", (new Color(0.20f, 0.21f, 0.21f), 0.1f, 0.30f) }, { "metal_dark", R3aArt ? (new Color(0.05f, 0.05f, 0.055f), 0.05f, 0.15f) : (new Color(0.09f, 0.09f, 0.10f), 0.5f, 0.40f) },
            { "interior", (new Color(0.24f, 0.245f, 0.245f), 0.05f, 0.30f) }, { "tyre", (new Color(0.04f, 0.04f, 0.04f), 0f, 0.15f) },
            { "gear_metal", (new Color(0.45f, 0.46f, 0.46f), 0.6f, 0.45f) }, { "frame", (new Color(0.42f, 0.43f, 0.42f), 0.2f, 0.40f) },
            // R3 detail slots (me262_geom.MAT_RGBA): heat-tinted jet pipe, nav / tail light lenses
            { "heat", R4HeatTint ? (new Color(0.36f, 0.25f, 0.15f), 0.35f, 0.40f) : (new Color(0.16f, 0.12f, 0.09f), 0.7f, 0.35f) }, { "lens_red", (new Color(0.55f, 0.04f, 0.03f), 0.0f, 0.90f) },
            { "lens_green", (new Color(0.03f, 0.45f, 0.10f), 0.0f, 0.90f) }, { "lens_white", (new Color(0.85f, 0.86f, 0.80f), 0.0f, 0.90f) },
            // R5 internals (me262_geom.MAT_RGBA): primer-grey structure, dark rubberised fuel cells (unused unless the model carries R5 objects)
            { "structure", (new Color(0.36f, 0.37f, 0.31f), 0.10f, 0.30f) }, { "tank", (new Color(0.30f, 0.27f, 0.20f), 0.0f, 0.25f) } };

        static void BuildMaterials()
        {
            var skin = Asset<Shader>("Shader/Shader Graphs_AircraftSkin_PLACEHOLDER.shader");
            var paint = new Material(skin) { name = "ME262_paint" };
            paint.SetTexture("_Basecolor", tex["me262_skin_b"]); paint.SetTexture("_Normal", tex["me262_skin_n"]);
            paint.SetTexture("_Metallic", tex["me262_skin_m"]); paint.SetTexture("_AO", tex["me262_skin_ao"]);
            paint.SetTexture("_BasecolorDmg", tex["me262_skin_dmg_b"]); paint.SetTexture("_NormalDmg", tex["me262_skin_dmg_n"]);
            paint.SetTexture("_Livery", tex["me262_skin_b"]);
            paint.SetFloat("_Glossiness", 0.25f); paint.SetFloat("_HitPoints", 100f);
            Save(paint, "paint"); mats["me262_skin"] = paint;
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) throw new Exception("URP Lit shader not found");
            foreach (var kv in PlainMats) Save(LitMat(lit, "ME262_" + kv.Key, kv.Value.col, kv.Value.met, kv.Value.sm), kv.Key);
            Save(new Material(Asset<Material>("Material/COIN_glass_PLACEHOLDER.mat")) { name = "ME262_glass" }, "glass");
            {   // cockpit-layer glass = faint transparent Lit (A6M2 r8 glass_ck: COIN_glass_int darkens the view)
                var gck = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "ME262_glass_ck" };
                gck.SetTexture("_BaseMap", null); gck.SetTexture("_MainTex", null);
                gck.SetColor("_BaseColor", new Color(0.86f, 0.92f, 0.97f, 0.06f)); gck.SetColor("_Color", new Color(0.86f, 0.92f, 0.97f, 0.06f));
                gck.SetFloat("_Smoothness", 0.95f); gck.SetFloat("_Cull", 0f);
                gck.SetTexture("_OcclusionMap", null); gck.DisableKeyword("_OCCLUSIONMAP");
                Save(gck, "glass_ck");
            }
            Save(LitMat(lit, "ME262_screen", Color.black, 0f, 0.5f), "screen");
            if (R4Cockpit) R4Materials(lit);
            Cockpit2.Materials(contract, lit, tex, Save);   // [ck2 2026-12-24]
            L("materials: " + string.Join(", ", mats.Keys));
        }

        // R4 cockpit materials (me262_geom.MAT_RGBA R4 slots): RLM 66 grey, black crinkle, aluminium, leather, dial atlas, Revi combiner and
        // armoured glass (transparent Lit, the glass_ck pattern), emissive reticle and gear lamps (period filament lamps), red knob
        static void R4Materials(Shader lit)
        {
            Save(LitMat(lit, "ME262_ck_grey", new Color(0.24f, 0.245f, 0.245f), 0.05f, 0.28f), "ck_grey");
            Save(LitMat(lit, "ME262_ck_black", new Color(0.030f, 0.030f, 0.032f), 0.10f, 0.22f), "ck_black");
            Save(LitMat(lit, "ME262_ck_alu", new Color(0.55f, 0.56f, 0.57f), 0.75f, 0.50f), "ck_alu");
            Save(LitMat(lit, "ME262_ck_leather", new Color(0.09f, 0.07f, 0.05f), 0f, 0.30f), "ck_leather");
            Save(LitMat(lit, "ME262_lamp_red_knob", new Color(0.45f, 0.05f, 0.04f), 0.05f, 0.55f), "lamp_red_knob");
            if (R4aArt)
            {   // R4a: period handle paints (me262_geom.MAT_RGBA ck_yellow / ck_blue / ck_red)
                Save(LitMat(lit, "ME262_ck_yellow", new Color(0.80f, 0.60f, 0.08f), 0.05f, 0.45f), "ck_yellow");
                Save(LitMat(lit, "ME262_ck_blue", new Color(0.10f, 0.22f, 0.55f), 0.05f, 0.45f), "ck_blue");
                Save(LitMat(lit, "ME262_ck_red", new Color(0.62f, 0.07f, 0.04f), 0.05f, 0.50f), "ck_red");
            }
            var gm = LitMat(lit, "ME262_gauges", Color.white, 0f, 0.55f);
            gm.SetTexture("_BaseMap", tex["me262_gauges"]); gm.SetTexture("_MainTex", tex["me262_gauges"]);
            Save(gm, "gauges");
            foreach (var (key, col, emi) in new[] { ("reticle", new Color(1f, 0.45f, 0.10f), new Color(2.2f, 0.9f, 0.18f)),
                                                   ("lamp_red_on", R5r6eLampColour ? LampRedAlbR5r6e : new Color(1f, 0.18f, 0.08f), R5r6eLampColour ? LampRedEmiR5r6e : new Color(2.0f, 0.30f, 0.12f)),
                                                   ("lamp_green_on", R5r6eLampColour ? LampGreenAlbR5r6e : new Color(0.25f, 1f, 0.30f), R5r6eLampColour ? LampGreenEmiR5r6e : new Color(0.35f, 1.6f, 0.40f)) })   // r5r6e: saturated, <= 1.0 (E6a pale mint / peach)
            {
                var m = LitMat(lit, "ME262_" + key, col, 0f, 0.5f);
                m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", emi); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                Save(m, key);
            }
            foreach (var (key, col) in new[] { ("revi_glass", new Color(0.80f, 0.90f, 0.86f, 0.16f)), ("armour_glass", new Color(0.70f, 0.82f, 0.78f, 0.12f)) })
            {   // transparent Lit = a copy of the stock prop-disc material (glass_ck pattern), no texture
                var g = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "ME262_" + key };
                g.SetTexture("_BaseMap", null); g.SetTexture("_MainTex", null);
                g.SetColor("_BaseColor", col); g.SetColor("_Color", col);
                g.SetFloat("_Smoothness", 0.95f); g.SetFloat("_Cull", 0f);
                g.SetTexture("_OcclusionMap", null); g.DisableKeyword("_OCCLUSIONMAP");
                Save(g, key);
            }
        }

        // =================================================================== the prefab
        static void BuildPrefab()
        {
            var r5o = R5Objects();
            if (r5o != null && !R5Internals)       // R5 off: the R4b look (the model's R5 objects removed)
                foreach (var pr in r5o.Properties()) { var t = Find(pr.Name); if (t != null) Object.DestroyImmediate(t.gameObject); }
            else if (r5o != null) L($"R5 internals: {r5o.Count} model objects kept (render only, children of their part)");
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                var mr = mf.GetComponent<MeshRenderer>();
                var names = mr.sharedMaterials.Select(m => m ? MatKey(m.name) : "null").ToArray();
                mf.sharedMesh = CopyMesh(mf.sharedMesh, mf.name, names, out var ordered);
                mr.sharedMaterials = ordered.Select(n => mats.TryGetValue(n, out var m) ? m : throw new Exception($"no material '{n}' for {mf.name}")).ToArray();
                int gsub = Array.IndexOf(ordered, "glass");
                if (R5r6dGlassUV && gsub >= 0) GlassUV0(mf.sharedMesh, gsub);
            }
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 14;

            GameObjectUtility.RemoveMonoBehavioursWithMissingScript(root);
            root.AddComponent<Mirage.NetworkIdentity>();
            var rb = root.AddComponent<Rigidbody>();
            EditorUtility.CopySerialized(tpl["COIN"].GetComponent<Rigidbody>(), rb);
            CloneComp(tpl["COIN"].GetComponent<Aircraft>(), root);

            var specs = Parts();
            foreach (var s in specs) MakePartObject(s);
            foreach (var s in specs) MakeAeroPart(s);
            AddJoints(specs);

            var cockpitGO = parts["ME262"].gameObject;
            controlsFilter = CloneComp(TplComp<ControlsFilter>("COIN:cockpit_F"), cockpitGO);
            weaponManager = CloneComp(TplComp<WeaponManager>("COIN:cockpit_F"), cockpitGO);
            CloneComp(TplComp<AutopilotPlane>("COIN:cockpit_F"), cockpitGO);
            Remap(aircraft); Remap(controlsFilter); Remap(weaponManager);

            ControlSurfaces();
            Flaps();
            if (R2dElevatorArea) ElevatorLowSpeedArea();
            if (R4Slats) SlatDevices();
            Gear();
            Engines();
            Weapons();
            Cockpit();
            RootSystems();
            if (InvisibleAirbrake) AddInvisibleAirbrake(parts["ME262"], AirbrakeDrag, AirbrakeOpenSpeed);
            FlyByWire(noseGear);

            int dropped = 0;
            foreach (var c in root.GetComponentsInChildren<Component>(true))
            {
                if (c == null) continue;
                var so = new SerializedObject(c); var it = so.GetIterator(); bool enter = true, changed = false;
                while (it.Next(enter))
                {
                    enter = true;
                    if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue != null && IsTemplateObject(it.objectReferenceValue))
                    { L($"WARN dropped stale stock ref {c.GetType().Name}@{c.name}.{it.propertyPath} -> {it.objectReferenceValue.name}"); it.objectReferenceValue = null; dropped++; changed = true; }
                }
                if (changed) so.ApplyModifiedPropertiesWithoutUndo();
            }
            L($"final sweep dropped {dropped} stock refs");
        }

        // FBX material names may carry an importer suffix ("me262_skin.001"); the slot name is the part before the first '.'
        static string MatKey(string n)
        {
            n = n.Replace(" (Instance)", "");
            int d = n.IndexOf('.'); if (d > 0) n = n.Substring(0, d);
            return n == "me262_skin" ? "paint" : n;
        }

        // R1 mesh copy: the paint (skin) submesh first (the game puts the livery on material[0]); one UV set (UV0 = the livery atlas on the
        // skin faces; the plain materials have no texture)
        static Mesh CopyMesh(Mesh src, string name, string[] matNames, out string[] orderedNames)
        {
            var m = Object.Instantiate(src);
            m.name = name;
            orderedNames = matNames;
            int paintIdx = Array.IndexOf(matNames, "paint");
            if (paintIdx > 0)
            {
                var order = new List<int> { paintIdx };
                order.AddRange(Enumerable.Range(0, matNames.Length).Where(i => i != paintIdx));
                var subs = order.Select(i => src.GetIndices(i)).ToArray();
                var topo = order.Select(i => src.GetTopology(i)).ToArray();
                m.subMeshCount = subs.Length;
                for (int i = 0; i < subs.Length; i++) m.SetIndices(subs[i], topo[i], i);
                orderedNames = order.Select(i => matNames[i]).ToArray();
            }
            generatedMeshes.Add(m);
            return m;
        }

        // r5r6d (R5r6dGlassUV): every vertex of the glass submesh samples one texel of the stock glass sheet (UV0 (0, 0), the released A6M2 /
        // twin value); a vertex the glass shares with another submesh is split first, so no frame or paint UV moves.
        static readonly List<string> glassUvLog = new List<string>();
        static void GlassUV0(Mesh m, int sub)
        {
            var uv = new List<Vector2>(); m.GetUVs(0, uv);
            if (uv.Count != m.vertexCount) { uv = Enumerable.Repeat(Vector2.zero, m.vertexCount).ToList(); }
            var gl = m.GetIndices(sub);
            var other = new HashSet<int>();
            for (int s2 = 0; s2 < m.subMeshCount; s2++) if (s2 != sub) foreach (var i in m.GetIndices(s2)) other.Add(i);
            var verts = new List<Vector3>(); m.GetVertices(verts); var nrm = new List<Vector3>(); m.GetNormals(nrm); var tan = new List<Vector4>(); m.GetTangents(tan);
            var cols = new List<Color>(); m.GetColors(cols);
            var extraUV = new List<List<Vector2>>();
            for (int ch = 1; ch < 8; ch++) { var l = new List<Vector2>(); m.GetUVs(ch, l); extraUV.Add(l); }
            var map = new Dictionary<int, int>(); int split = 0; int before = m.vertexCount;
            for (int k = 0; k < gl.Length; k++)
            {
                int i = gl[k];
                if (!other.Contains(i)) { uv[i] = Vector2.zero; continue; }
                if (!map.TryGetValue(i, out int j))
                {
                    j = verts.Count; map[i] = j; split++;
                    verts.Add(verts[i]); uv.Add(Vector2.zero);
                    if (nrm.Count > 0) nrm.Add(nrm[i]); if (tan.Count > 0) tan.Add(tan[i]); if (cols.Count > 0) cols.Add(cols[i]);
                    foreach (var l in extraUV) if (l.Count > 0) l.Add(l[i]);
                }
                gl[k] = j;
            }
            if (split > 0)
            {
                if (verts.Count > 65535) m.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
                m.SetVertices(verts); if (nrm.Count > 0) m.SetNormals(nrm); if (tan.Count > 0) m.SetTangents(tan); if (cols.Count > 0) m.SetColors(cols);
                for (int ch = 1; ch < 8; ch++) if (extraUV[ch - 1].Count > 0) m.SetUVs(ch, extraUV[ch - 1]);
            }
            m.SetUVs(0, uv);
            m.SetIndices(gl, m.GetTopology(sub), sub);
            var line = $"{m.name}: {gl.Length / 3} glass triangles -> UV0 (0, 0), {split} shared vertices split ({before} -> {m.vertexCount})";
            glassUvLog.Add(line); L("r5r6d glass UV " + line);
        }

        // ------------------------------------------------------------------ parts
        static void MakePartObject(PartSpec s)
        {
            GameObject go;
            if (s.name == "ME262")
            {   // the prefab root is the main AeroPart; the model's 'root' object stays as its render mesh (its children: cockpit, canopy, wells, internals)
                go = root;
            }
            else if (s.lift == Lift.Hinge)
            {   // the model object carries local X = hinge line (export_me262: hinge_axis_unity == local X); the part frame takes that pose
                var mesh = Find(s.mesh);
                mesh.name = s.name + "_visible";
                // R2 (G0b 1): the rudder frame must have z forward for the lift / drag charts (A6M2Build.cs:532); its local X stays the vertical hinge
                var rot = s.name == "rudder" && RudderFrameFix ? Quaternion.LookRotation(Vector3.forward, Vector3.left) : mesh.rotation;
                go = NewGO(s.name, mesh.parent, mesh.position, rot);
                var hinge = NewGO(s.name + "_hinge", go.transform, mesh.position, rot);
                mesh.SetParent(hinge.transform, true);
                liftNormals[s.name] = hinge.transform;
            }
            else go = Find(s.mesh).gameObject;
            if (s.name != "ME262") go.name = s.name;
            if (s.parent != null) go.transform.SetParent(partGO[s.parent].transform, true);
            parts[s.name] = null;
            partGO[s.name] = go;
        }

        static void MakeAeroPart(PartSpec s)
        {
            var go = partGO[s.name];
            var ap = CloneComp(TplComp<AeroPart>(s.template), go);
            parts[s.name] = ap;
            S(ap, "parentUnit", aircraft);
            ap.mass = GameMass(s.name, s.mass);
            S(ap, "criticalPart", false);
            S(ap, "wingArea", s.wingArea);
            ap.dragArea = s.dragArea + (s.name == "ME262" && R2DragFit ? ResidualDragArea : 0f);
            S(ap, "airfoil", s.airfoil);
            S(ap, "disintegrateObjects", new GameObject[0]);
            S(ap, "centerOfMass", null);
            S(ap, "connectedAnchor", null);
            S(ap, "joints", new PartJoint[0]);
            if (CrashImpactDamage)
            {
                var idf = Fld(ap.GetType(), "impactDamage");
                var id = System.Activator.CreateInstance(idf.FieldType);
                S(id, "threshold", 30f); S(id, "multiplier", 1f);                               // all-metal stressed skin (A6M2 values)
                if (s.name == "rudder") { S(id, "threshold", 0f); S(id, "multiplier", 0f); }  // as every stock rudder (1.9.11)
                idf.SetValue(ap, id);
            }
            if (R5Armour) Armour(ap, s);
            var own = new List<MeshFilter>();
            if (s.name == "ME262") own.Add(Find("root").GetComponent<MeshFilter>());
            else if (s.lift == Lift.Hinge) own.Add(Find(s.name + "_visible").GetComponent<MeshFilter>());
            else if (s.mesh != null) own.Add(go.GetComponent<MeshFilter>());
            own = own.Where(m => m != null).ToList();
            if (own.Count > 0)
            {
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = BakeCollider(go.transform, s.name + "_col", own.ToArray());
                mc.convex = true;
            }
            Transform ln = null;
            if (s.lift == Lift.Hinge) ln = liftNormals[s.name];
            else if (s.lift == Lift.Wing || s.lift == Lift.Stab || s.lift == Lift.Fin)
            {
                Quaternion q;
                if (s.lift == Lift.Fin) q = Quaternion.LookRotation(Vector3.forward, Vector3.left);
                else
                {
                    float side = s.name.EndsWith("_L") ? -1f : 1f;
                    var x = new Vector3(side, Mathf.Tan(s.dihedral * Mathf.Deg2Rad), 0f).normalized; if (x.x < 0) x = -x;
                    var y = Vector3.Cross(Vector3.forward, x).normalized;
                    q = Quaternion.LookRotation(Vector3.forward, y);
                    float inc = s.lift == Lift.Wing ? (float.IsNaN(s.incidence) ? WingIncidence : s.incidence) : StabIncidence;
                    q = Quaternion.AngleAxis(-inc, q * Vector3.right) * q;
                }
                ln = NewGO(s.name + "_liftNormal", go.transform, go.transform.position, q).transform;
                liftNormals[s.name] = ln;
            }
            S(ap, "liftNormal", ln);
            // lift point: the quarter chord of the part's lifting mesh, as a centerOfLift offset from the collider centroid
            Vector3 col = Vector3.zero;
            var liftMesh = own.FirstOrDefault();
            if (s.wingArea > 0.5f && liftMesh != null && ln != null && go.GetComponent<MeshCollider>() != null && s.lift != Lift.Own)
            {
                var b = liftMesh.sharedMesh.bounds;
                var lePt = liftMesh.transform.TransformPoint(new Vector3(b.center.x, b.center.y, b.max.z));
                var tePt = liftMesh.transform.TransformPoint(new Vector3(b.center.x, b.center.y, b.min.z));
                var qc = Vector3.Lerp(lePt, tePt, 0.25f);
                if (s.name == "ME262") qc = new Vector3(0f, qc.y, MacLeZ - 0.25f * MacLen);   // the root mesh is the whole centre fuselage: lift at the MAC quarter chord
                var centroid = go.transform.TransformPoint(go.GetComponent<MeshCollider>().sharedMesh.bounds.center);
                col = ln.InverseTransformVector(qc - centroid);
            }
            S(ap, "centerOfLift", col);
            L($"part {s.name}: mass {s.mass} wingArea {s.wingArea} drag {s.dragArea} airfoil {s.airfoil} lift {(ln ? ln.name : "own")} col {col.ToString("F2")}");
            var rends = PartRenderers(go).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == mats["paint"]).Cast<Renderer>().ToList();
            S(G(ap, "damageMaterial"), "renderers", rends);
        }

        static void AddJoints(List<PartSpec> specs)
        {
            var bySpec = specs.ToDictionary(s => s.name);
            var joined = new HashSet<(string, string)>();
            var jl = specs.ToDictionary(s => s.name, s => new List<PartJoint>());
            var breakSnd = TplComp<AeroPart>("CAS1:wing2_L").Joints[0].breakSound;
            PartJoint J(string owner, string to, string tensor, float force) => new PartJoint { connectedPart = parts[to], tensor = tensor == null ? null : parts[tensor],
                solverIterations = SolverOwner(owner) ? JointSolverIterations : 6, breakForce = force, breakTorque = force, breakSound = breakSnd };
            void Add(string a, string b, string tensor, float f) { jl[a].Add(J(a, b, tensor, f)); joined.Add((a, b)); joined.Add((b, a)); }
            foreach (var s in specs)
            {
                if (s.parent == null) continue;
                Add(s.name, s.parent, null, s.joint);
                var gp = bySpec[s.parent].parent;
                if (gp != null) Add(s.name, gp, s.parent, s.joint * 0.5f);
            }
            var names = specs.Select(s => s.name).ToList();
            int extra = 0;
            for (int i = 0; i < names.Count; i++)
                for (int j = i + 1; j < names.Count; j++)
                {
                    var a = names[i]; var b = names[j];
                    if (joined.Contains((a, b))) continue;
                    var ca = parts[a].GetComponent<MeshCollider>(); var cb = parts[b].GetComponent<MeshCollider>();
                    if (ca == null || cb == null) continue;
                    var ba = WorldBounds(ca); var bb = WorldBounds(cb);
                    ba.Expand(-0.02f); bb.Expand(-0.02f);
                    if (!ba.Intersects(bb)) continue;
                    int da = Depth(bySpec, a), db = Depth(bySpec, b);
                    var owner = da >= db ? a : b; var other = owner == a ? b : a;
                    Add(owner, other, other == "ME262" ? bySpec[owner].parent : other, Mathf.Min(bySpec[a].joint == 0 ? 1e6f : bySpec[a].joint, bySpec[b].joint == 0 ? 1e6f : bySpec[b].joint) * 0.3f);
                    extra++; L($"overlap joint {owner} -> {other}");
                }
            foreach (var s in specs) S(parts[s.name], "joints", jl[s.name].ToArray());
            L($"joints: {jl.Values.Sum(x => x.Count)} total, {extra} anti-overlap, solverIterations {JointSolverIterations} on wing / nacelle / tail owners");
        }
        static int Depth(Dictionary<string, PartSpec> by, string n) { int d = 0; while (by[n].parent != null) { n = by[n].parent; d++; } return d; }

        // ------------------------------------------------------------------ control surfaces (A6M2 / Nimrod sign conventions; G0 / F2 verify the sense)
        static void ControlSurfaces()
        {
            foreach (var side in new[] { "L", "R" })
            {
                float sgn = side == "L" ? -1f : 1f;
                CS("aileron_" + side, "COIN:aileron_" + side, 0, AileronThrow * sgn, 0, 70f);
                CS("elevator_" + side, "CAS1:elevator_" + side, -ElevThrowBuilt, 0, 0, 60f);
            }
            CS("rudder", "CAS1:rudder_L", 0, 0, -RudderThrow, 60f);
        }

        static void CS(string part, string template, float pitch, float roll, float yaw, float servo)
        {
            var c = CloneComp(TplComp<ControlSurface>(template), parts[part].gameObject);
            S(c, "pitchRange", pitch); S(c, "rollRange", roll); S(c, "yawRange", yaw); S(c, "brakeRange", 0f);
            S(c, "attachedSurface", parts[part]);
            S(c, "visibleMesh", liftNormals[part].gameObject);
            S(c, "flap", false); S(c, "servoSpeed", servo);
            S(c, "splitDrag", 0f); S(c, "maxSplit", 0f); S(c, "yawSplitFactor", 0f);
            S(c, "splitUpper", null); S(c, "splitLower", null); S(c, "splitSound", null);
        }

        // ------------------------------------------------------------------ flaps: HighLiftDevice (A6M2 pattern) turning the flap 37 deg and a lift frame 12 deg
        static void Flaps()
        {
            foreach (var f in new[] { "flap_in_L", "flap_in_R", "flap_out_L", "flap_out_R" })
            {
                var ap = parts[f];
                var hinge = liftNormals[f];
                var vis = Find(f + "_visible");
                var c0 = vis.GetComponent<MeshFilter>().sharedMesh.bounds.center;
                Vector3 Centre(float deg) { hinge.localRotation = Quaternion.Euler(deg, 0, 0); var w = vis.TransformPoint(c0); hinge.localRotation = Quaternion.identity; return w; }
                float sg = Centre(30f).y < Centre(-30f).y ? 1f : -1f;      // the trailing edge must go DOWN
                var lf = NewGO(f + "_liftFrame", ap.transform, hinge.position, hinge.rotation);
                S(ap, "liftNormal", lf.transform); liftNormals[f + "_lift"] = lf.transform;
                if (R2cFlapLift)
                {   // the game applies the part's force at its Rigidbody CoM (PhysX collider centroid) plus the torque of liftTransform.rotation * centerOfLift
                    var cen = PhysXCentroid(ap.GetComponent<MeshCollider>());
                    var cl = root.transform.InverseTransformPoint(cen);
                    var tgt = root.transform.TransformPoint(new Vector3(cl.x, cl.y, FlapLiftZ));
                    var col = lf.transform.InverseTransformVector(tgt - cen);
                    S(ap, "centerOfLift", col);
                    L($"flap {f}: R2c lift point z {FlapLiftZ:F3} ({FlapLiftMacFrac * 100:F0} % MAC; body centroid z {cl.z:F3}), centerOfLift {col.ToString("F3")}");
                }
                var h = CloneComp(TplComp<HighLiftDevice>("COIN:flap_L"), ap.gameObject);
                S(h, "aeroPart", ap); S(h, "swingWingController", null);
                S(h, "speedDeployed", FlapSpeedDeployed); S(h, "speedRetracted", FlapSpeedRetracted);
                S(h, "alphaMin", 0f); S(h, "alphaFactor", 0f);
                S(h, "deployedArea", R2TakeoffFlaps ? FlapDeployedAreaR2 : FlapDeployedArea);
                var mpV = NewElem(h, "movingParts");
                S(mpV, "move", false); S(mpV, "rotate", true); S(mpV, "transform", hinge);
                S(mpV, "positionRetracted", Vector3.zero); S(mpV, "positionDeployed", Vector3.zero);
                S(mpV, "anglesRetracted", Vector3.zero); S(mpV, "anglesDeployed", new Vector3(sg * FlapVisualDeg, 0, 0));
                var mpL = NewElem(h, "movingParts");
                S(mpL, "move", false); S(mpL, "rotate", true); S(mpL, "transform", lf.transform);
                S(mpL, "positionRetracted", Vector3.zero); S(mpL, "positionDeployed", Vector3.zero);
                S(mpL, "anglesRetracted", Vector3.zero); S(mpL, "anglesDeployed", new Vector3(sg * FlapLiftDeg, 0, 0));
                SetSeq(h, "movingParts", new[] { mpV, mpL });
                L($"flap {f}: HighLiftDevice {sg * FlapVisualDeg} / lift frame {sg * FlapLiftDeg} deg (local X), deployedArea {(R2TakeoffFlaps ? FlapDeployedAreaR2 : FlapDeployedArea)}, down below {FlapSpeedDeployed} m/s TAS, up above {FlapSpeedRetracted}");
            }
        }

        // R4 slats (design 3.2): Fact (HighLiftDevice.cs FixedUpdate) the stock device deploys by speed (fully out below speedDeployed, in above
        // speedRetracted) PLUS alpha (Clamp01(|alpha| - alphaMin) x alphaFactor, alpha measured in the device's own transform frame), moves at
        // most 1 / s and animates its movingParts by localPosition / localEulerAngles lerps. One device per wing part on an aircraft-aligned
        // child frame, deployedArea 0 (the slat lift is in the wing airfoil already), moving parts = the contract's slat objects. Runs on every
        // client for every pilot (AI included); no plugin. Deployed pose: travel along the aircraft's forward axis dipped dip_deg, turned deg
        // nose down about the slat's span axis (contract r4.slats).
        public const float SlatSpeedDeployed = 75f, SlatSpeedRetracted = 95f, SlatAlphaMin = 7.5f, SlatAlphaFactor = 1f;   // alpha term saturates 1 deg above alphaMin: fully out from 8.5 deg
        static readonly List<HighLiftDevice> slatDevices = new List<HighLiftDevice>();
        static void SlatDevices()
        {
            slatDevices.Clear();
            var sj = (Newtonsoft.Json.Linq.JObject)contract["r4"]?["slats"];
            if (sj == null) { L("WARN R4Slats: the contract has no r4.slats (model built without R4_SLATS)"); return; }
            foreach (var grp in sj.Properties().GroupBy(p => (string)p.Value["part"]))
            {
                var ap = parts[grp.Key];
                var frame = NewGO("slats_" + grp.Key, ap.transform, ap.transform.position, root.transform.rotation);
                var h = CloneComp(TplComp<HighLiftDevice>("COIN:flap_L"), frame);
                S(h, "aeroPart", ap); S(h, "swingWingController", null);
                S(h, "speedDeployed", SlatSpeedDeployed); S(h, "speedRetracted", SlatSpeedRetracted);
                S(h, "alphaMin", SlatAlphaMin); S(h, "alphaFactor", SlatAlphaFactor);
                S(h, "deployedArea", 0f);
                var mps = new List<object>();
                foreach (var p in grp)
                {
                    var t = Find(p.Name);
                    float travel = (float)p.Value["travel"], dip = (float)p.Value["dip_deg"], deg = (float)p.Value["deg"];
                    var dW = root.transform.TransformDirection(new Vector3(0f, -Mathf.Sin(dip * Mathf.Deg2Rad), Mathf.Cos(dip * Mathf.Deg2Rad))) * travel;

                    var qW = Quaternion.AngleAxis(deg, t.right);
                    if ((qW * root.transform.forward).y > root.transform.forward.y) qW = Quaternion.AngleAxis(-deg, t.right);   // nose DOWN
                    var posD = t.parent.InverseTransformPoint(t.position + dW);
                    var rotD = Quaternion.Inverse(t.parent.rotation) * (qW * t.rotation);
                    var e0 = t.localEulerAngles; var e1 = rotD.eulerAngles;
                    e1 = new Vector3(e0.x + Mathf.DeltaAngle(e0.x, e1.x), e0.y + Mathf.DeltaAngle(e0.y, e1.y), e0.z + Mathf.DeltaAngle(e0.z, e1.z));   // lerp the short way
                    var mp = NewElem(h, "movingParts");
                    S(mp, "move", true); S(mp, "rotate", true); S(mp, "transform", t);
                    S(mp, "positionRetracted", t.localPosition); S(mp, "positionDeployed", posD);
                    S(mp, "anglesRetracted", e0); S(mp, "anglesDeployed", e1);
                    mps.Add(mp);
                    L($"slat {p.Name} on {grp.Key}: out {travel:F3} m (dip {dip}) + {deg} deg nose down; local pos {t.localPosition.ToString("F3")} -> {posD.ToString("F3")}, euler {e0.ToString("F1")} -> {e1.ToString("F1")}");
                }
                SetSeq(h, "movingParts", mps);
                slatDevices.Add(h);
            }
            L($"R4 slats: {slatDevices.Count} stock HighLiftDevices (out below {SlatSpeedDeployed} m/s TAS, in above {SlatSpeedRetracted}; + alpha above {SlatAlphaMin} deg x {SlatAlphaFactor}), deployedArea 0");
        }

        // R2d: the elevators grow with the flap schedule (HighLiftDevice on the elevator AeroPart, no moving parts: the visible elevator is the
        // ControlSurface's). HighLiftDevice is read by nothing else in the game (decompile: only HighLiftDevice.cs names it).
        static void ElevatorLowSpeedArea()
        {
            foreach (var side in new[] { "L", "R" })
            {
                var ap = parts["elevator_" + side];
                var h = CloneComp(TplComp<HighLiftDevice>("COIN:flap_L"), ap.gameObject);
                S(h, "aeroPart", ap); S(h, "swingWingController", null);
                S(h, "speedDeployed", FlapSpeedDeployed); S(h, "speedRetracted", FlapSpeedRetracted);
                S(h, "alphaMin", 0f); S(h, "alphaFactor", 0f);
                S(h, "deployedArea", ElevDeployedAreaR2d);
                SetSeq(h, "movingParts", new object[0]);
                L($"elevator_{side}: R2d low-speed area {ElevAreaBase} -> {ElevAreaBase + ElevDeployedAreaR2d} m^2 below {FlapSpeedDeployed} m/s TAS (HighLiftDevice, no moving parts), back to {ElevAreaBase} above {FlapSpeedRetracted}");
            }
        }

        // PhysX volume centroid of one convex collider (what Unity gives the part's Rigidbody when UnitPart.centerOfMass is null; PhysXPartCentroids method)
        static Vector3 PhysXCentroid(MeshCollider mc)
        {
            var g = new GameObject("tmp_centroid");
            try
            {
                g.transform.SetPositionAndRotation(mc.transform.position, mc.transform.rotation); g.transform.localScale = mc.transform.lossyScale;
                var c = g.AddComponent<MeshCollider>(); c.sharedMesh = mc.sharedMesh; c.convex = true;
                var rb = g.AddComponent<Rigidbody>(); rb.isKinematic = false; rb.useGravity = false;
                Physics.SyncTransforms(); rb.ResetCenterOfMass();
                return rb.worldCenterOfMass;
            }
            finally { Object.DestroyImmediate(g); }
        }

        // ------------------------------------------------------------------ landing gear: tricycle, B-25H law, retraction about the model's measured axes
        class GearSpec { public string name, part; public float k, c, travel, maxComp, mass, drag; public bool steer, brake; public float diff; }
        static readonly Dictionary<LandingGear, Transform> gearHinges = new Dictionary<LandingGear, Transform>();
        static readonly List<LandingGear> gears = new List<LandingGear>();

        static void Gear()
        {
            gearHinges.Clear(); gears.Clear(); gearBoxLog.Clear();
            noseGear = MakeGear(new GearSpec { name = "gear_nose", part = "fus_nose", k = GearNoseK, c = GearNoseC, travel = GearNoseTravel, maxComp = GearNoseMaxComp,
                mass = 60f, drag = NoseGearDrag, steer = true, brake = false, diff = 0f }, "CAS1:gear_F_sprung", "COIN:wheel_F");
            gears.Add(noseGear);
            foreach (var s in new[] { "L", "R" })
                gears.Add(MakeGear(new GearSpec { name = "gear_main_" + s, part = "wing_inner_" + s, k = GearMainK, c = GearMainC, travel = GearMainTravel, maxComp = GearMainMaxComp,
                    mass = 90f, drag = MainGearDrag, steer = false, brake = true, diff = s == "L" ? -1f : 1f }, "CAS1:gear_" + s + "_sprung", "COIN:wheel_" + s));
        }

        static LandingGear MakeGear(GearSpec g, string tplGear, string tplWheel)
        {
            var strut = Find(g.name + "_leg"); var wheel = Find(g.name + "_wheel"); var part = parts[g.part];
            var gj = contract["gear"][g.name + "_leg"];
            var axis = B2UDir(gj["retract_axis_world"]).normalized;
            float deg = Mathf.Abs((float)gj["retract_deg"]);
            var upTarget = B2U(gj["wheel_up"]);
            float r = (float)contract["wheels"][g.name + "_wheel"]["radius"];       // contract radius (the wheel object's origin is its centre: logged)
            Vector3 axle = wheel.position;
            L($"gear {g.name}: wheel origin {(axle - B2U(contract["wheels"][g.name + "_wheel"]["centre"])).magnitude * 1000:F1} mm from the contract centre");
            // frame: local X = the retraction axis (A6M2 MakeGear); hinge = identity child, so LandingGear's (fold, 0, 0) euler is a pure turn about it
            var frame = NewGO(g.name + "_frame", part.transform, strut.position, Quaternion.FromToRotation(Vector3.right, axis));
            var hinge = NewGO(g.name + "_hinge", frame.transform, strut.position, frame.transform.rotation);
            strut.SetParent(hinge.transform, true);
            var sprung = NewGO(g.name + "_sprung", hinge.transform, strut.position, part.transform.rotation);
            var unsprung = NewGO(g.name + "_unsprung", sprung.transform, axle, part.transform.rotation);
            wheel.SetParent(unsprung.transform, true);
            var bump = NewGO(g.name + "_bumpstop", sprung.transform, axle + Vector3.up * (g.travel - r), part.transform.rotation);
            var dust = CopyParticle(TplFind(tplWheel).GetComponent<ParticleSystem>(), unsprung.transform, axle - Vector3.up * r, g.name + "_dust");
            var tw = TplFind(tplWheel).GetComponents<AudioSource>();
            var a0 = CloneComp(tw[0], wheel.gameObject); var a1 = CloneComp(tw[1], wheel.gameObject);
            var box = sprung.AddComponent<BoxCollider>();
            var sb = strut.GetComponent<MeshFilter>().sharedMesh.bounds;
            box.center = sprung.transform.InverseTransformPoint(strut.TransformPoint(sb.center)); box.size = sb.size; box.enabled = false;
            if (R5r6cGearBox) ClipGearBox(box, g.name, axle);
            var lg = CloneComp(TplComp<LandingGear>(tplGear), sprung);
            S(lg, "attachedPart", part); S(lg, "aircraft", aircraft);
            S(lg, "extendedDrag", part.dragArea + g.drag);       // LandingGear.Start takes retractedDrag = the part's own dragArea (A6M2 note)
            S(lg, "bumpStop", bump); S(lg, "unsprung", unsprung);
            S(lg, "suspensionTravel", g.travel); S(lg, "springRate", g.k); S(lg, "dampingRate", g.c);
            S(lg, "castPoint", bump.transform); S(lg, "wheelRadius", r);
            S(lg, "wheels", new[] { wheel }); S(lg, "axle", unsprung.transform);
            SetSeq(lg, "joints", new object[0]);
            S(lg, "tireNoiseSound", a0); S(lg, "tireSkidSound", a1);
            S(lg, "maxCompression", g.maxComp); S(lg, "mass", g.mass); S(lg, "gearCollider", box);
            if (g.steer) S(lg, "contactArea", NoseContactArea);
            S(lg, "gearHinge", hinge.transform); S(lg, "hingeFoldMotion", Vector3.zero);
            // fold sign: the one that takes the wheel to the contract's stowed position
            float Err(float f) { hinge.transform.localRotation = Quaternion.Euler(f, 0, 0); var w = wheel.position; hinge.transform.localRotation = Quaternion.identity; return (w - upTarget).magnitude; }
            float fold = !RetractingGear ? 0.5f : Err(deg) <= Err(-deg) ? deg : -deg;
            L($"gear {g.name}: fold {fold:F1} deg puts the wheel {Err(fold) * 1000:F0} mm from the stowed target (other sense {Err(-fold) * 1000:F0} mm)");
            S(lg, "foldDegrees", fold); S(lg, "foldSpeed", GearFoldSpeed);
            S(lg, "strutRotationTransform", null); S(lg, "strutRotation", 0f);
            SetSeq(lg, "movingParts", new object[0]);
            S(lg, "steering", g.steer); S(lg, "braked", g.brake);
            S(lg, "steeringLock", g.steer ? NoseSteerLock : 0f); S(lg, "steeringSpeed", g.steer ? NoseSteerSpeed : 0f); S(lg, "aligningStrength", g.steer ? NoseAligning : 0f);
            S(lg, "differentialBrakeFactor", g.diff);
            S(lg, "dust", dust);
            var doors = new List<LandingGear.GearDoor>();
            if (R3GearDoors)
                foreach (var dn in g.name == "gear_nose" ? NoseDoorNames() : new[] { "door_main_" + g.name.Substring(g.name.Length - 1) })   // R3: door_nose_L / _R; R3a: door_nose
                {
                    var hb = DoorHinge(Find(dn), contract["r3"]["doors"][dn]);
                    doors.Add(new LandingGear.GearDoor { transform = hb.Item1, closedAngle = Vector3.zero, openAngle = new Vector3(0, 0, hb.Item2) });
                }
            S(lg, "gearDoors", doors);   // R1/R2: none; R3: contract r3.doors
            gearHinges[lg] = hinge.transform;
            L($"gear {g.name}: r={r:F3} axle={axle.ToString("F3")} travel={g.travel} k={g.k} c={g.c} maxComp={g.maxComp} steer={g.steer} brake={g.brake} part={part.name} axis={axis.ToString("F3")}");
            return lg;
        }

        // r5r6c (R5r6cGearBox): lower the top face of the broken-leg box until it clears every collider of ours by GearBoxMargin (PhysX
        // ComputePenetration on the extended pose; every other leg's box is still disabled) and never below GearBoxMinHeight; the bottom (wheel end) stays.
        static float GearBoxDeepest(BoxCollider box, out string worst)
        {
            float w = 0f; worst = "-";
            foreach (var o in box.transform.root.GetComponentsInChildren<Collider>(true))   // the aircraft the box is on (build root or the CHECK instance)
            {
                if (o == box || !o.enabled || o.isTrigger || (o is MeshCollider m && !m.convex)) continue;
                if (Physics.ComputePenetration(box, box.transform.position, box.transform.rotation, o, o.transform.position, o.transform.rotation, out _, out var d) && d > w) { w = d; worst = o.name; }
            }
            return w;
        }
        public static float GearBoxClearance(BoxCollider box)   // signed: < 0 = penetration depth, else 0 (used by the CHECK row with the margin probe below)
        {
            bool was = box.enabled; box.enabled = true; Physics.SyncTransforms();
            try { return -GearBoxDeepest(box, out _); } finally { box.enabled = was; }
        }
        static void ClipGearBox(BoxCollider box, string gname, Vector3 axleWorld)
        {
            box.enabled = true; Physics.SyncTransforms();
            float h0 = box.size.y, d0 = GearBoxDeepest(box, out var w0);
            float topSign = box.transform.up.y >= 0f ? 1f : -1f;
            int it = 0;
            void Cut(float c) { var sz = box.size; c = Mathf.Min(c, sz.y - GearBoxMinHeight); if (c <= 0f) return; sz.y -= c; box.size = sz; box.center -= new Vector3(0f, topSign * c / 2f, 0f); Physics.SyncTransforms(); }
            while (GearBoxDeepest(box, out _) > 0f && box.size.y > GearBoxMinHeight + 1e-4f && it++ < 400) Cut(0.005f);
            bool clear = GearBoxDeepest(box, out var w1) <= 0f;
            if (clear) { Cut(GearBoxMargin); }
            float d1 = GearBoxDeepest(box, out w1);
            float bottom = box.transform.TransformPoint(box.center - new Vector3(0f, topSign * box.size.y / 2f, 0f)).y;
            box.enabled = false;
            var line = $"{gname}: box height {h0:F3} -> {box.size.y:F3} m, deepest own overlap {d0 * 1000:F0} mm ({w0}) -> {d1 * 1000:F0} mm{(d1 > 0f ? " (" + w1 + ")" : "")}, margin {(clear ? GearBoxMargin : 0f):F2} m, box bottom {bottom - axleWorld.y:+0.000;-0.000} m from the axle";
            gearBoxLog.Add(line); L("r5r6c gear box " + line);
        }

        // R3 door (A6M2Build.DoorHinge pattern, but modelled CLOSED in the file): hingeA at the hinge midpoint, local Z = the hinge axis; hingeB is what
        // LandingGear animates (closed = euler 0, open = (0, 0, open)). Blender +a about b = Unity AngleAxis(-a, B2UDir(b)) (B2U swaps y / z, a mirror);
        // the sense is then verified: the open door's centre must be the LOWER one (doors hang down). The prefab rests gear-down, so hingeB starts open.
        static readonly Dictionary<string, (Vector3 closedC, Vector3 openC, float open)> doorPoses = new Dictionary<string, (Vector3, Vector3, float)>();
        static (Transform, float) DoorHinge(Transform door, Newtonsoft.Json.Linq.JToken dj)
        {
            var p0 = B2U(dj["hinge_p0"]); var p1 = B2U(dj["hinge_p1"]);
            var axisW = B2UDir(dj["hinge_axis_world"]).normalized;
            float open = -(float)dj["open_deg"];
            var mid = (p0 + p1) * 0.5f;
            var perp = Vector3.Cross(axisW, Vector3.right).sqrMagnitude > 0.01f ? Vector3.Cross(axisW, Vector3.right).normalized : Vector3.up;
            var qa = Quaternion.LookRotation(axisW, perp);
            var ha = NewGO(door.name + "_hingeA", door.parent, mid, qa);
            var hb = NewGO(door.name + "_hingeB", ha.transform, mid, qa);
            var mf = door.GetComponent<MeshFilter>();
            var c0 = door.TransformPoint(mf.sharedMesh.bounds.center);
            Vector3 Turn(float a) => mid + Quaternion.AngleAxis(a, axisW) * (c0 - mid);
            bool flipped = Turn(-open).y < Turn(open).y;
            if (flipped) open = -open;
            door.SetParent(hb.transform, true);
            hb.transform.localEulerAngles = new Vector3(0, 0, open);
            doorPoses[door.name] = (c0, Turn(open), open);
            L($"door {door.name}: hinge {mid.ToString("F3")} axis {axisW.ToString("F3")} open {open:F1} deg about hingeA Z{(flipped ? " (sense flipped from the contract conversion)" : "")}; centre closed y {c0.y:F3} -> open y {Turn(open).y:F3}");
            return (hb.transform, open);
        }

        // ------------------------------------------------------------------ engines: two stock Turbojet + JetNozzle pairs (T/A-30 'trainer'), one per nacelle (design 3.1)
        static AnimationCurve ThrustCurve()
        {
            var k = AltitudeThrust; var keys = new Keyframe[k.Length];
            for (int i = 0; i < k.Length; i++)
            {   // tangents = me262_fm.thrust_keys (centred differences, one-sided at the ends)
                float s = i == 0 ? (k[1].v - k[0].v) / (k[1].h - k[0].h) : i == k.Length - 1 ? (k[i].v - k[i - 1].v) / (k[i].h - k[i - 1].h)
                    : (k[i + 1].v - k[i - 1].v) / (k[i + 1].h - k[i - 1].h);
                keys[i] = new Keyframe(k[i].h, k[i].v, s, s);
            }
            return new AnimationCurve(keys);
        }

        static void Engines()
        {
            engineGOs.Clear(); engineAudio.Clear();
            var tjs = tpl["trainer"].GetComponentsInChildren<Turbojet>(true);
            if (tjs.Length == 0) throw new Exception("trainer template has no Turbojet");
            var tjSrc = tjs[0];
            var jnSrc = ((JetNozzle[])G(tjSrc, "nozzles"))?.FirstOrDefault() ?? tpl["trainer"].GetComponentInChildren<JetNozzle>(true);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3)
            var nozzles035 = new List<JetNozzle>();   // Turbojet.turbineAudio / JetNozzle.thrustAudio are gone in 0.35 (spool / intake on the Turbojet, roar on the Aircraft)
#else
            var turbSrc = (AudioSource)G(tjSrc, "turbineAudio"); var thrSrc = (AudioSource)G(jnSrc, "thrustAudio");
#endif
            var hazeSrc = G(G(jnSrc, "heatHaze"), "system") as ParticleSystem;
            foreach (var s in new[] { "L", "R" })
            {
                var nac = parts["nacelle_" + s];
                var thrustT = Find("thrust_" + s);
                var intake = Find("intake_" + s);
                var eng = NewGO("engine_" + s, nac.transform, Vector3.Lerp(intake.position, thrustT.position, 0.45f), Quaternion.LookRotation(Vector3.forward, Vector3.up));
                var noz = NewGO("nozzle_" + s, nac.transform, thrustT.position, Quaternion.LookRotation(thrustT.forward, Vector3.up));
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): no turbine / thrust source clones; the Turbojet spool / intake sources are made below
#else
                var turb = CloneComp(turbSrc, eng); turb.playOnAwake = false;
                var thr = CloneComp(thrSrc, noz);
#endif
                var tj = CloneComp(tjSrc, EngineOnNacelle ? nac.gameObject : eng);   // R2 (G0b 3): on the UnitPart, so StatusDisplay hears its IReportDamage (StatusDisplay.cs Initialize)
                var jn = CloneComp(jnSrc, noz);
                tj.maxThrust = MaxThrust;
                S(tj, "spoolRate", SpoolRate); S(tj, "startupRate", StartupRate); S(tj, "minRPM", MinRPM); S(tj, "maxRPM", MaxRPM);
                S(tj, "fuelConsumptionMin", FuelMin); S(tj, "fuelConsumptionMax", FuelMax);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): turbineMaxPitch removed; the pitch law is set by Port035.WireTurbojetAudio
                S(tj, "maxSpeed", JetMaxSpeed); S(tj, "minDensity", MinDensity);
#else
                S(tj, "maxSpeed", JetMaxSpeed); S(tj, "minDensity", MinDensity); S(tj, "turbineMaxPitch", TurbineMaxPitch);
#endif
                S(tj, "altitudeThrust", ThrustCurve()); S(tj, "throttleRemap", new Vector2(0f, 1f));
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): turbineAudio removed
                S(tj, "nozzles", new[] { jn }); S(tj, "vectoringTransforms", new Transform[0]);
#else
                S(tj, "turbineAudio", turb); S(tj, "nozzles", new[] { jn }); S(tj, "vectoringTransforms", new Transform[0]);
#endif
                S(tj, "thrustVectoring", Vector3.zero); S(tj, "splitThrustFactor", 0f); S(tj, "thrustVectoringMaxAirspeed", 0f);
                S(tj, "criticalParts", new UnitPart[] { nac });
                S(tj, "failureMessage", s == "L" ? FailLeft : FailRight);
                S(jn, "part", nac); S(jn, "turbojet", tj); S(jn, "engine", null);
                S(jn, "thrustTransform", noz.transform); S(jn, "vectorTransforms", new Transform[0]); S(jn, "glow", null);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): thrustAudio removed
                S(jn, "IRMin", IRMin); S(jn, "IRMax", IRMax);
#else
                S(jn, "thrustAudio", thr); S(jn, "IRMin", IRMin); S(jn, "IRMax", IRMax);
#endif
                S(jn, "thrustProportion", 1f); S(jn, "pitchThrust", 0f); S(jn, "rollThrust", 0f);
                S(jn, "afterburners", Array.CreateInstance(Elem(Fld(typeof(JetNozzle), "afterburners")), 0));   // no afterburner (design 3.1)
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3)
                // spool / intake sources cloned from the T/A-30 onto engine_X; base 0.3 x and range 0.7 x TurbineMaxPitch = the old law rpm / max x TurbineMaxPitch
                Port035.WireTurbojetAudio(tj, tjSrc, eng, TurbineMaxPitch * 0.3f, TurbineMaxPitch * 0.7f);
                var turb = (AudioSource)G(tj, "turbineSpoolAudio"); var thr = (AudioSource)G(tj, "turbineIntakeAudio");
                nozzles035.Add(jn);
#endif
                if (hazeSrc != null)
                {   // JetNozzle heatHaze on (design 4.4): our copy of the trainer's haze emitter at our nozzle
                    var ps = CopyParticle(hazeSrc, noz.transform, noz.transform.position, "heatHaze_" + s);
                    ps.transform.rotation = noz.transform.rotation * Quaternion.Inverse(jnSrc.transform.rotation) * hazeSrc.transform.rotation;
                    var hh = G(jn, "heatHaze"); S(hh, "system", ps); S(jn, "heatHaze", hh);
                }
                engineGOs.Add(EngineOnNacelle ? nac.gameObject : eng); engineAudio.Add(turb); engineAudio.Add(thr);   // PowerSupply / Cockpit GetComponent<IEngine>() on these
                L($"engine {s}: Turbojet {MaxThrust} N spool {SpoolRate} startup {StartupRate} rpm {MinRPM}-{MaxRPM} fuel {FuelMin}/{FuelMax} kg/s maxSpeed {JetMaxSpeed} " +
                  $"IR {IRMin}/{IRMax} on {tj.gameObject.name} ({nac.name}); nozzle at {noz.transform.position.ToString("F3")} forward {noz.transform.forward.ToString("F3")}; " +
                  $"failureEffect {(G(jn, "failureEffect") as Object)?.name}; turbine clip {turb.clip?.name}, thrust clip {thr.clip?.name}, haze {(hazeSrc != null ? hazeSrc.name : "none")}");
            }
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3)
            {   // the Aircraft flight-audio sources from the T/A-30 (our Turbojet donor); the three exhaust sources at the midpoint of our nozzles
                var ex = NewGO("exhaust035", aircraft.transform, nozzles035.Aggregate(Vector3.zero, (a, z) => a + z.transform.position) / Mathf.Max(1, nozzles035.Count), aircraft.transform.rotation);
                Port035.WireAircraftAudio(aircraft, tpl["trainer"].GetComponent<Aircraft>(), nozzles035.ToArray(), ex.transform);
                foreach (var x in Port035.Notes) L(x); Port035.Notes.Clear();
            }
#endif
        }

        // ------------------------------------------------------------------ weapons (design 6.1): four MK 108, one Gun per barrel, one set, one ammo mount
        static Hardpoint HP(Transform t, AeroPart part, Weapon[] builtIn = null)
        {
            var h = new Hardpoint { transform = t, part = part, bayDoors = new BayDoor[0], doorOpenDuration = 1f, BuiltInWeapons = builtIn ?? new Weapon[0], BuiltInTurrets = new Turret[0] };
            S(h, "pylonOptions", Array.CreateInstance(Elem(Fld(typeof(Hardpoint), "pylonOptions")), 0));
            return h;
        }
        static HardpointSet Set(string name, IEnumerable<WeaponMount> options, params Hardpoint[] hps)
        {
            var hs = new HardpointSet { name = name, precludingHardpointSets = new List<byte>(), SymmetryWithPrev = false, SymmetryName = "", weaponOptions = new List<WeaponMount> { null }, hardpoints = hps.ToList() };
            hs.weaponOptions.AddRange(options);
            sets.Add(hs); return hs;
        }

        static WeaponInfo OwnInfo(string stock, string name, string wname, string sname, string desc, float v0, float drag, float pierce, float blast, float mass, float range, float aSurf, float aAir)
        {
            var wi = Object.Instantiate(Asset<WeaponInfo>($"MonoBehaviour/{stock}_PLACEHOLDER.asset")); wi.name = name;
            wi.weaponName = wname; wi.shortName = sname; wi.description = desc;
            wi.muzzleVelocity = v0; wi.maxSpeed = v0; wi.dragCoef = drag; wi.pierceDamage = pierce; wi.blastDamage = blast;
            wi.massPerRound = mass; wi.boresight = true; wi.gun = true; wi.targetRequirements.maxRange = range;
            wi.targetRequirements.maxAltitude = Mk108MaxAltitude; wi.targetRequirements.maxSpeed = Mk108MaxSpeed;
            wi.effectiveness.antiSurface = aSurf; wi.effectiveness.antiAir = aAir;
            AssetDatabase.CreateAsset(wi, $"{Folder}/{name}.asset");
            return wi;
        }

        static WeaponMount AmmoMount(string key, string label, WeaponInfo info, int rounds, float mass)
        {
            var go = new GameObject(key + "_prefab");
            var pf = PrefabUtility.SaveAsPrefabAsset(go, $"{Folder}/{key}_prefab.prefab");
            Object.DestroyImmediate(go);
            var m = Object.Instantiate(Asset<WeaponMount>("MonoBehaviour/gun_ammo_35mm_720_PLACEHOLDER.asset")); m.name = key;
            m.prefab = pf; m.jsonKey = key; m.info = info; m.mountName = label; m.ammo = rounds; m.GunAmmo = true; m.mass = mass;
            m.GearSafety = false;                // guns fire with the gear down too (stock gun ammo behaviour; FD-32 v1 lesson)
            AssetDatabase.CreateAsset(m, $"{Folder}/{key}.asset");
            return m;
        }

        static Gun MakeGun(string name, Gun template, Transform parent, Vector3 at, Transform[] muzzles, Transform[] flashes, WeaponInfo info, float rate, int rounds, int tracerRatio, float tracerSize, Color tracer, float spread)
        {
            var go = NewGO(name, parent, at, Quaternion.identity);
            foreach (var a in template.GetComponents<AudioSource>()) CloneComp(a, go).loop = false;
            var gun = CloneComp(template, go);
            gun.attachedUnit = aircraft; gun.info = info;
            S(gun, "magazineCapacity", rounds); S(gun, "magazines", 0); S(gun, "startLoaded", true);
            S(gun, "fireRate", rate); S(gun, "muzzles", muzzles);
            S(gun, "tracerRatio", tracerRatio); S(gun, "tracerSize", tracerSize); S(gun, "tracerColor", tracer);
            S(gun, "bulletSpread", spread);
            S(gun, "recoilTransform", null); S(gun, "spinTransform", null);
            try { S(gun, "heatEnabled", false); } catch { }
            try { S(gun, "proximityTimer", false); } catch { }    // impact fuze (design 6.1)
            var ps = new List<ParticleSystem>();
            foreach (var fl in flashes) ps.AddRange(R2cMuzzle30 ? Muzzle30mm(CopyMuzzleParticles(template, fl), fl) : CopyMuzzleParticles(template, fl));
            S(gun, "muzzleParticles", ps.ToArray());
            return gun;
        }

        // bullet origin for a muzzle: on the bore line, 0.15 m ahead of the point where it leaves every convex collider of ours (BulletSim casts
        // from the origin; the convex nose hull runs ~1 m ahead of the gun ports)
        static Transform BulletOrigin(Transform muzzle)
        {
            if (!MuzzlesAheadOfHull) return muzzle;
            Physics.SyncTransforms();
            var cols = root.GetComponentsInChildren<MeshCollider>(true).Where(c => c.enabled && c.convex && c.sharedMesh != null).ToList();
            bool Inside(Vector3 p) => cols.Any(c => (c.ClosestPoint(p) - p).sqrMagnitude < 1e-8f);
            var p0 = muzzle.position; float d = 0f;
            while (d < 4f && Inside(p0 + muzzle.forward * d)) d += 0.02f;
            var o = NewGO(muzzle.name + "_origin", muzzle.parent, p0 + muzzle.forward * (d + 0.15f), muzzle.rotation);
            L($"bullet origin {o.name}: {d + 0.15f:F2} m ahead of the port (hull exit {d:F2} m)");
            return o.transform;
        }

        static void Weapons()
        {
            sets.Clear();
            var nose = parts["fus_nose"];
            var g57 = tpl["gun_57mm_pod"].GetComponentInChildren<Gun>(true);
            infoMk108 = OwnInfo("Gun30mm_Chaingun_Turret", "ME262_mk108_info", "MK 108 30mm", "MK 108",
                "Four Rheinmetall-Borsig MK 108 30 mm cannon in the nose: slow-firing, short-ranged, and a few hits break up a heavy bomber.",
                Mk108V0, Mk108Drag, Mk108Pierce, Mk108Blast, Mk108Mass, Mk108Range, 0.3f, 0.9f);
            if (R4MRockets && File.Exists(Path.Combine(RepoUI, "me262_icon_mk108.png")))
            {   // R2: own HUD icon (blender/me262/make_weapon_icons_me262.py)
                S(infoMk108, "weaponIcon", ImportRepoSprite(Path.Combine(RepoUI, "me262_icon_mk108.png"), "me262_icon_mk108")); EditorUtility.SetDirty(infoMk108);
            }
            var hps = new List<Hardpoint>();
            foreach (var (g, rounds) in new[] { ("UL", RoundsUpper), ("UR", RoundsUpper), ("LL", RoundsLower), ("LR", RoundsLower) })
            {
                var port = Find("muzzle_" + g);
                var origin = BulletOrigin(port);
                var gun = MakeGun("mk108_" + g, g57, nose.transform, port.position - port.forward * 0.6f, new[] { origin }, new[] { port }, infoMk108, Mk108Rate, rounds,
                    3, 1.6f, new Color(32f, 10f, 1f), 2.0f);
                // one AudioSource -> Gun.ShotSound plays fireSounds[random] once per round (the 57 mm pod's 4 clips; A6M2 r6: never an empty list)
                foreach (var a in gun.GetComponents<AudioSource>().Skip(1).ToList()) Object.DestroyImmediate(a);
                var fs = (AudioClip[])G(gun, "fireSounds");
                if (fs == null || fs.Length == 0 || fs.Any(c => c == null)) throw new Exception("gun_57mm_pod Gun has no fireSounds: MK 108 would fire 0 rounds");
                S(gun, "pitch", (float)G(gun, "pitch") * Mk108SoundPitch);
                hps.Add(HP(gun.transform, nose, new Weapon[] { gun }));
            }
            ammoMk108 = AmmoMount("ME262_mk108_ammo", "MK 108 30mm x4 (100 / 100 / 80 / 80)", infoMk108, 2 * RoundsUpper + 2 * RoundsLower, AmmoMountMass);
            Set("MK 108", new[] { ammoMk108 }, hps.ToArray());
            if (R4MRockets) R4M();
            var all = sets.SelectMany(x => x.hardpoints).OrderByDescending(h => h.transform.position.x).ThenByDescending(h => h.transform.position.z).ToList();
            for (int i = 0; i < all.Count; i++) all[i].HardpointIndex = i;
            weaponManager.hardpointSets = sets.ToArray();
            S(weaponManager, "aircraft", aircraft);
            L($"hardpoint sets: {string.Join(" | ", sets.Select(x => $"{x.name} ({x.hardpoints.Count} hp, {x.weaponOptions.Count - 1} options)"))}");
        }

        // ------------------------------------------------------------------ cockpit (R1: simple box cockpit, the stock CI-22 pilot figure without its ejection seat)
        static void Cockpit()
        {
            var cp = parts["ME262"];
            var eye = Find("pilot_eye");
            var fig = (GameObject)Object.Instantiate(TplFind("COIN:pilot").gameObject);
            fig.SetActive(true); fig.name = "pilot";
            foreach (var t in fig.GetComponentsInChildren<Transform>(true).ToList()) if (t != null && t.name == "EjectionSeat") Object.DestroyImmediate(t.gameObject);
            fig.transform.SetParent(eye.parent, false);
            var cam = fig.GetComponentsInChildren<Transform>(true).First(t => t.name == "helmetCamPoint");
            fig.transform.rotation = Quaternion.LookRotation(Vector3.forward, Vector3.up);
            fig.transform.position += eye.position - cam.position;
            if (R4bReviEye && R4Cockpit)
            {   // R4b blocker 3: the eye on the reticle centre's forward line (aircraft frame: same fore / aft, the reticle's x and height)
                var ret = TryFind("ck_revi_reticle");
                var rr = ret != null ? ret.GetComponent<MeshRenderer>() : null;
                if (rr == null) throw new Exception("R4bReviEye: no ck_revi_reticle renderer");
                var rc = root.transform.InverseTransformPoint(rr.bounds.center); var ce = root.transform.InverseTransformPoint(cam.position);
                var shift = root.transform.TransformVector(new Vector3(rc.x - ce.x, rc.y - ce.y, 0f));
                fig.transform.position += shift;
                L($"R4b Revi eye: pilot figure moved {root.transform.InverseTransformVector(shift).ToString("F4")} (reticle centre {rc.ToString("F4")}): eye {root.transform.InverseTransformPoint(cam.position).ToString("F4")}");
            }
            foreach (var comp in fig.GetComponentsInChildren<Component>(true)) if (comp != null) Remap(comp);
            var pc = fig.GetComponent<Pilot>();
            S(pc, "aircraft", aircraft); S(pc, "unitPart", cp); S(pc, "ejectionSeat", false); S(pc, "autoTrimmer", controlsFilter);
            S(pc, "pilotCollider", fig.GetComponent<CapsuleCollider>());
            pc.exitDirection = Pilot.ExitDirection.Left;
            helmetCam = cam; crew.Add(pc);
            if (HoodOnHinge) BuildHood(cp); else S(aircraft, "canopies", new Canopy[0]);
            L($"pilot eye {cam.position.ToString("F3")} vs pilot_eye {eye.position.ToString("F3")}");

            // cockpit-layer copies (the exterior originals are hidden in cockpit view); glass copies on the faint glass_ck
            var cockpitR = new List<Renderer>(); var exteriorR = new List<Renderer>();
            var copyNames = new List<string> { "root", "fus_nose", "canopy_windscreen", "canopy_hood", "canopy_rear" };
            copyNames.AddRange(root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.StartsWith("ck_")).Select(m => m.name));
            if (R4Cockpit) copyNames.AddRange(root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.StartsWith("gauge_")).Select(m => m.name));   // R4 needles, cards, lamps
            Cockpit2.CopyNames(contract, copyNames);   // [ck2 2026-12-24]
            foreach (var n in copyNames.Distinct())
            {
                var orig = TryFind(n);
                if (orig == null || orig.GetComponent<MeshRenderer>() == null) continue;
                var src = orig.GetComponent<MeshRenderer>();
                var copy = NewGO(n + "_int", orig, orig.position, orig.rotation, 3);
                copy.AddComponent<MeshFilter>().sharedMesh = orig.GetComponent<MeshFilter>().sharedMesh;
                var cr = copy.AddComponent<MeshRenderer>();
                cr.sharedMaterials = src.sharedMaterials.Select(m => m == mats["glass"] ? mats["glass_ck"] : m).ToArray();
                cr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                cr.enabled = false;
                cockpitR.Add(cr); exteriorR.Add(src);
                if (src.sharedMaterials[0] == mats["paint"])
                {
                    var owner = parts.Values.FirstOrDefault(p => PartRenderers(p.gameObject).Contains(src));
                    if (owner != null) ((List<Renderer>)G(G(owner, "damageMaterial"), "renderers")).Add(cr);
                }
            }
            MeshRenderer sr;
            Cockpit2.Canopy(contract, TryFind, cockpitR, exteriorR, mats, parts.Values.Select(p => (List<Renderer>)G(G(p, "damageMaterial"), "renderers")).Where(l => l != null).ToList());   // [ck2 2026-12-24]
            var tacE = R4Cockpit ? TryFind("tac_screen") : null;
            if (tacE != null)
            {   // R4: the compact retrofit tac screen (design 5) on the cockpit layer: stock tacScreenDisplay on our quad (map + the three stock pages)
                var tj = contract["r4"]["tac_screen"];
                float w = (float)tj["w"], h = (float)tj["h"];
                var scrGO = NewGO("tac_screen_quad", tacE.parent, tacE.position, Quaternion.LookRotation(tacE.position - eye.position, root.transform.up), 3);
                scrGO.AddComponent<MeshFilter>().sharedMesh = TacScreenMesh(QuadMesh("tac_screen_src", w / 2f, h / 2f), "tac_screen_tac");
                sr = scrGO.AddComponent<MeshRenderer>();
                sr.sharedMaterials = new[] { Asset<Material>("Material/tacScreenDisplay_PLACEHOLDER.mat"), mats["screen"] };
                sr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; sr.enabled = false;
                cockpitR.Add(sr);
                L($"R4 tac screen: {w:F3} x {h:F3} m at {tacE.position.ToString("F3")}, facing the eye; stock tacScreenDisplay + black backing, cockpit layer");
            }
            else
            {
                var screen = NewGO("screen_dummy", cp.transform, eye.position + new Vector3(0, -0.6f, 0.5f), Quaternion.identity, 3);
                screen.AddComponent<MeshFilter>().sharedMesh = QuadMesh("screen_dummy", 0.01f, 0.01f);
                sr = screen.AddComponent<MeshRenderer>(); sr.sharedMaterial = mats["screen"]; sr.enabled = false;
            }
            if (R4Cockpit)
            {   // gear lamps start dark (scale 0; the ME262Cockpit plugin piece lights them; its cockpit-layer copy is a child and follows)
                int nl = 0;
                foreach (var lt in root.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("gauge_lamp_") && t.name.EndsWith("_on")).ToList())
                {
                    if ((lt.localScale - Vector3.one).sqrMagnitude > 1e-4f) L($"WARN lamp {lt.name} rest scale {lt.localScale.ToString("F3")} (the plugin lights it at scale 1)");
                    lt.localScale = Vector3.zero; nl++;
                }
                L($"R4 cockpit: {nl} gear lamps dark at spawn; gauge_* copies on the cockpit layer");
            }
            if (R5r6dExtFlash) exteriorR.AddRange(extFlashR);     // r5r6d: outside MK 108 flash, never drawn in the cockpit view
            S(aircraft, "cockpitRenderers", cockpitR.ToArray());
            S(aircraft, "exteriorRenderers", exteriorR.ToArray());
            var ckGO = NewGO("cockpit", cp.transform, eye.position, Quaternion.identity);
            var ck = CloneComp(TplComp<global::Cockpit>("COIN:cockpit_F_interior"), ckGO);
            S(ck, "tacScreenRender", sr); S(ck, "aircraft", aircraft);
            S(ck, "engineSources", engineGOs.ToArray());
            var js = NewElem(ck, "joysticks"); S(js, "transform", DrivenFrame(Find("ck_stick"))); S(js, "range", 14f);
            SetSeq(ck, "joysticks", new[] { js });
            var th = NewElem(ck, "throttles"); S(th, "rotation", true); S(th, "motion", false); S(th, "transform", DrivenFrame(Find("ck_throttles"))); S(th, "range", 40f);
            SetSeq(ck, "throttles", new[] { th });
            L($"cockpit: {(R4Cockpit ? "R4 period cockpit (panel + dials, Revi 16B, armoured glass, consoles, seat, stick, twin throttles, tac screen)" : "R1 box cockpit (tub, seat, stick, throttles, Revi block)")}, {cockpitR.Count} cockpit-layer copies");

            var nose = parts["fus_nose"];
            var tcF = NewGO("targetCamForward", nose.transform, new Vector3(0, -0.40f, 3.70f), Quaternion.identity, 0);
            var tcR = NewGO("targetCamRear", parts["fus_tail"].transform, new Vector3(0, 0.60f, -6.0f), Quaternion.LookRotation(Vector3.back), 0);
            var tcL = NewGO("landingCamPoint", nose.transform, new Vector3(0, -0.60f, 3.30f), Quaternion.LookRotation(new Vector3(0, -0.3f, 1f)), 0);
            var tc = CloneComp(TplComp<TargetCam>("COIN:nose"), nose.gameObject);
            S(tc, "currentMount", tcF.transform); S(tc, "camMountForward", tcF.transform); S(tc, "camMountRear", tcR.transform); S(tc, "camMountLanding", tcL.transform);
            S(tc, "attachedPart", nose); S(tc, "targetScreenRenderer", sr);
            var ld = CloneComp(TplComp<LaserDesignator>("COIN:nose"), nose.gameObject);
            S(ld, "unitPart", nose); S(ld, "aircraft", aircraft);
            aircraft.cockpitViewPoint = helmetCam;
            aircraft.pilots = crew.ToArray();
            aircraft.targetCam = tc;
            aircraft.weaponManager = weaponManager;
            aircraft.cockpit = cp;
            S(aircraft, "controlsFilter", controlsFilter);
            S(aircraft, "groundEquipment", new GameObject[0]);
        }

        // r5r6d (R5r6dPilotSeat): the pilot figure against the exterior shells. Every baked vertex of the stock pilot figure (shifted by shiftLocal in
        // the aircraft frame) is reached by two rays from the cockpit centreline: one horizontal (same height and station) and one from the
        // shoulder point (x 0, eye height - 0.35 m, same station; covers the head under the hood). margin = first shell hit beyond the vertex
        // minus the vertex distance; < 0 = the vertex is outside a shell (visible clipping). Shells: root / fus_nose / fus_rear skin and the
        // three canopy pieces (glass + frames), the exterior originals (closed hood). Returns the smallest margin.
        public const float R4bEyeShiftX = 0.0742f;
        public static readonly List<string> shellNames = new List<string>();
        public static float PilotClearance(GameObject inst, Vector3 shiftLocal, out string detail, out float figX) => PilotClearance(inst, shiftLocal, out detail, out figX, out _, out _);
        public static float PilotClearance(GameObject inst, Vector3 shiftLocal, out string detail, out float figX, out Vector2 figSpan, out int misses) => PilotClearance(inst, shiftLocal, false, out detail, out figX, out figSpan, out misses);
        public static float PilotClearance(GameObject inst, Vector3 shiftLocal, bool withTub, out string detail, out float figX, out Vector2 figSpan, out int misses)
        {
            figX = 99f; detail = "no pilot"; figSpan = Vector2.zero; misses = -1;
            var ac = inst.GetComponent<Aircraft>();
            var pl = inst.GetComponentsInChildren<Pilot>(true).FirstOrDefault();
            if (pl == null || ac == null || ac.cockpitViewPoint == null) return -1f;
            var W2L = inst.transform.worldToLocalMatrix;
            var pv = new List<Vector3>();
            // r5r6d: explicit linear-blend skinning (bones x bindposes x weights). SkinnedMeshRenderer.BakeMesh in the batch build gave a figure
            // collapsed to a few mm (first r5r6d build: figure x -3..4 mm, every ray missed), so the row could not see a clip.
            foreach (var smr in pl.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var sm = smr.sharedMesh; if (sm == null) continue;
                var vs = sm.vertices; var bones = smr.bones; var bp = sm.bindposes; var bw = sm.boneWeights;
                if (bones == null || bones.Length == 0 || bw == null || bw.Length != vs.Length || bp.Length != bones.Length)
                {
                    var M0 = smr.transform.localToWorldMatrix;
                    foreach (var v in vs) pv.Add(W2L.MultiplyPoint3x4(M0.MultiplyPoint3x4(v)) + shiftLocal);
                    continue;
                }
                var sk = new Matrix4x4[bones.Length];
                for (int b = 0; b < bones.Length; b++) sk[b] = (bones[b] != null ? bones[b].localToWorldMatrix : smr.transform.localToWorldMatrix) * bp[b];
                for (int i = 0; i < vs.Length; i++)
                {
                    var w = bw[i]; var v = vs[i];
                    var o = sk[w.boneIndex0].MultiplyPoint3x4(v) * w.weight0 + sk[w.boneIndex1].MultiplyPoint3x4(v) * w.weight1
                          + sk[w.boneIndex2].MultiplyPoint3x4(v) * w.weight2 + sk[w.boneIndex3].MultiplyPoint3x4(v) * w.weight3;
                    float ws = w.weight0 + w.weight1 + w.weight2 + w.weight3; if (ws > 1e-6f) o /= ws;
                    pv.Add(W2L.MultiplyPoint3x4(o) + shiftLocal);
                }
            }
            foreach (var mr in pl.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var M = mr.transform.localToWorldMatrix;
                foreach (var v in mf.sharedMesh.vertices) pv.Add(W2L.MultiplyPoint3x4(M.MultiplyPoint3x4(v)) + shiftLocal);
            }
            if (pv.Count == 0) return -1f;
            float minX = pv.Min(v => v.x), maxX = pv.Max(v => v.x); figX = inst.transform.InverseTransformPoint(pl.transform.position).x + shiftLocal.x;
            var lo = new Vector3(pv.Min(v => v.x), pv.Min(v => v.y), pv.Min(v => v.z)) - Vector3.one * 0.4f;
            var hi = new Vector3(pv.Max(v => v.x), pv.Max(v => v.y), pv.Max(v => v.z)) + Vector3.one * 0.4f;
            // shells: the centre-fuselage skin (child renderer "root"), nose, rear fuselage, the three canopy parts (hood closed) = what the user saw
            // the R4b figure clip through; withTub adds the cockpit tub (reported, not judged: the game poses the seated figure with its Animator,
            // Pilot.cs:82, so the arms in game need not match the prefab rest pose). Not the wings: the spar runs under the cockpit floor.
            var shells = new HashSet<string> { "root", "fus_nose", "fus_rear", "canopy_windscreen", "canopy_hood", "canopy_rear" }; if (withTub) shells.Add("ck_tub");
            var tris = new List<Vector3>(); var triName = new List<string>(); shellNames.Clear();
            foreach (var mr in inst.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!shells.Contains(mr.name)) continue;
                shellNames.Add(mr.name); var shellName = mr.name;
                var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var M = W2L * mr.transform.localToWorldMatrix; var vs = mf.sharedMesh.vertices; var ix = mf.sharedMesh.triangles;
                for (int i = 0; i < ix.Length; i += 3)
                {
                    Vector3 a = M.MultiplyPoint3x4(vs[ix[i]]), b = M.MultiplyPoint3x4(vs[ix[i + 1]]), c = M.MultiplyPoint3x4(vs[ix[i + 2]]);
                    var mn = Vector3.Min(a, Vector3.Min(b, c)); var mx = Vector3.Max(a, Vector3.Max(b, c));
                    if (mx.x < lo.x || mn.x > hi.x || mx.y < lo.y || mn.y > hi.y || mx.z < lo.z || mn.z > hi.z) continue;
                    tris.Add(a); tris.Add(b); tris.Add(c); triName.Add(shellName);
                }
            }
            // our frame: x right, y up, z forward (Unity); cockpitViewPoint height for the shoulder point
            float eyeY = inst.transform.InverseTransformPoint(ac.cockpitViewPoint.position).y;
            float best = float.MaxValue; Vector3 worst = Vector3.zero; float bestL = float.MaxValue, bestR = float.MaxValue; int nClip = 0, nMiss = 0;
            // both rays of a vertex lie in the plane z = v.z: bucket the triangles by their z span (2 cm slabs)
            const float slab = 0.02f; int nb = Mathf.Max(1, Mathf.CeilToInt((hi.z - lo.z) / slab) + 1);
            var buckets = new List<int>[nb]; for (int b = 0; b < nb; b++) buckets[b] = new List<int>();
            for (int i = 0; i < tris.Count; i += 3)
            {
                float z0 = Mathf.Min(tris[i].z, Mathf.Min(tris[i + 1].z, tris[i + 2].z)), z1 = Mathf.Max(tris[i].z, Mathf.Max(tris[i + 1].z, tris[i + 2].z));
                int b0 = Mathf.Clamp(Mathf.FloorToInt((z0 - lo.z) / slab), 0, nb - 1), b1 = Mathf.Clamp(Mathf.FloorToInt((z1 - lo.z) / slab), 0, nb - 1);
                for (int b = b0; b <= b1; b++) buckets[b].Add(i);
            }
            int hitTri = -1;
            float Hit(Vector3 o, Vector3 d, float maxT)
            {
                float tmin = float.MaxValue; hitTri = -1;
                foreach (int i in buckets[Mathf.Clamp(Mathf.FloorToInt((o.z - lo.z) / slab), 0, nb - 1)])
                {
                    Vector3 e1 = tris[i + 1] - tris[i], e2 = tris[i + 2] - tris[i], pq = Vector3.Cross(d, e2); float det = Vector3.Dot(e1, pq);
                    if (Mathf.Abs(det) < 1e-9f) continue;
                    float inv = 1f / det; var tv = o - tris[i]; float u = Vector3.Dot(tv, pq) * inv; if (u < 0f || u > 1f) continue;
                    var qv = Vector3.Cross(tv, e1); float w = Vector3.Dot(d, qv) * inv; if (w < 0f || u + w > 1f) continue;
                    float t = Vector3.Dot(e2, qv) * inv; if (t > 1e-5f && t < tmin && t < maxT) { tmin = t; hitTri = i; }
                }
                return tmin;
            }
            // judged: the figure from PilotClearBelowEye under the eye upward (body, shoulders, arms, head: where the user saw the clip), sideways:
            // a horizontal ray from the aircraft axis through each vertex (the first r5r6d rows also cast diagonal rays down to the legs; those cross
            // the floor and the wing spar under it and say nothing about a clip through the sides)
            float yCut = eyeY - PilotClearBelowEye; int nJudged = 0; string worstBy = ""; var clipBy = new Dictionary<string, int>();
            for (int k = 0; k < pv.Count; k += 2)                       // every second vertex (the figure is dense; ~mm spacing)
            {
                var v = pv[k]; if (v.y < yCut) continue; nJudged++;
                foreach (var o in new[] { new Vector3(0f, v.y, v.z) })
                {
                    var dv = v - o; float L = dv.magnitude; if (L < 0.03f) continue;
                    var d = dv / L; float t = Hit(o, d, L + 0.6f);
                    if (t == float.MaxValue) { nMiss++; continue; }      // no shell within L + 0.6 m on this ray: counted, judged by the row
                    float m = t - L;
                    if (m < 0f) { nClip++; var sn = triName[hitTri / 3]; clipBy[sn] = clipBy.TryGetValue(sn, out int cn) ? cn + 1 : 1; }
                    if (m < best) { best = m; worst = v; worstBy = triName[hitTri / 3]; }
                    if (v.x < 0f) bestL = Mathf.Min(bestL, m); else bestR = Mathf.Min(bestR, m);
                }
            }
            detail = $"{pv.Count} figure vertices, {tris.Count / 3} shell triangles ({string.Join(" ", shellNames)}), figure x {minX * 1000:F0}..{maxX * 1000:F0} mm (bounds centre {(minX + maxX) * 500:F1}); min clearance {best * 1000:F1} mm (left {bestL * 1000:F1}, right {bestR * 1000:F1}) at {worst.ToString("F3")} (shell {worstBy}), clipped rays by shell [{string.Join(", ", clipBy.Select(kv => kv.Key + " " + kv.Value))}], {nClip} of {nJudged} rays (vertices >= {yCut:F2} m) outside a shell, {nMiss} rays with no shell; figure size {(maxX - minX) * 1000:F0} x {(pv.Max(v => v.y) - pv.Min(v => v.y)) * 1000:F0} mm (x by height)";
            figSpan = new Vector2(maxX - minX, pv.Max(v => v.y) - pv.Min(v => v.y)); misses = nMiss;
            return best;
        }

        // Hood (design 4.6, critic note 9): stock Canopy; CanopyHinge.Animate SETS localEulerAngles = right x hingeAngle x open, i.e. turns about the
        // hinge's LOCAL X and overwrites any rest rotation. The model brings hoodMount (local X along the right sill, nose-ward) > hoodHinge (identity
        // rest pose) > canopy_hood; the sign of hingeAngle that opens to the RIGHT (hood centre moves to +x and up) is picked here.
        static Canopy hood;
        public const float HoodOpenDeg = 90f;
        static void BuildHood(AeroPart cp)
        {
            var mount = Find("hoodMount"); var hinge = Find("hoodHinge"); var hoodT = Find("canopy_hood");
            if (Quaternion.Angle(hinge.localRotation, Quaternion.identity) > 0.01f) throw new Exception("hoodHinge rest pose is not identity under hoodMount");
            var hmf = hoodT.GetComponent<MeshFilter>();
            var c0 = hoodT.TransformPoint(hmf.sharedMesh.bounds.center);
            Vector3 Centre(float deg) { hinge.localRotation = Quaternion.Euler(deg, 0, 0); var w = hoodT.TransformPoint(hmf.sharedMesh.bounds.center); hinge.localRotation = Quaternion.identity; return w; }
            float sgn = Centre(HoodOpenDeg).x > Centre(-HoodOpenDeg).x ? 1f : -1f;
            var box = hoodT.gameObject.AddComponent<BoxCollider>(); box.center = hmf.sharedMesh.bounds.center; box.size = hmf.sharedMesh.bounds.size; box.enabled = false;
            hood = CloneComp(TplComp<Canopy>("COIN:canopyFrame_F"), mount.gameObject);
            hood.ejectionTransform = mount; hood.attachedPart = cp; hood.mass = 40f; hood.ejectionCollider = box;
            S(hood, "ejectionForce", new Vector3(0f, 4000f, 0f)); S(hood, "forcePosition", new Vector3(0f, 0f, 0.2f));   // mount local Y = up
            var hh = NewElem(hood, "canopyHinges"); S(hh, "transform", hinge); S(hh, "hingeAngle", sgn * HoodOpenDeg);
            SetSeq(hood, "canopyHinges", new[] { hh });
            S(hood, "fireTime", 0.2f); S(hood, "openSpeed", R5r6dCanopy ? HoodOpenSpeedR5r6d : 0.5f);
            S(hood, "glassRenderers", new Renderer[] { hoodT.GetComponent<MeshRenderer>() });
            S(aircraft, "canopies", new[] { hood });
            var c1 = Centre(sgn * HoodOpenDeg);
            L($"hood: Canopy on hoodMount, hinge hoodHinge (identity rest), hingeAngle {sgn * HoodOpenDeg:F0} deg: centre {c0.ToString("F3")} -> {c1.ToString("F3")} (opens right)");
        }

        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)
        {
            var ab = root.AddComponent<global::Airbrake>();
            S(ab, "transforms", new Transform[0]); S(ab, "dragAmount", drag); S(ab, "maxAngle", 0f); S(ab, "openSpeed", openSpeed);
            S(ab, "part", rootPart); S(ab, "airbrakeSound", null); S(ab, "constraints", new UnityEngine.Animations.AimConstraint[0]);
            S(ab, "volumeMultiplier", 0f); S(ab, "aircraft", aircraft);
            L($"invisible airbrake: stock Airbrake on the root, dragAmount {drag}, no transforms (stock rule: opens at throttle exactly 0)");
        }

        // ------------------------------------------------------------------ root systems
        static void RootSystems()
        {
            var coin = tpl["COIN"];
            var detector = CloneComp(coin.GetComponent<TargetDetector>(), root);       // visual search only, no radar (design 0.1 #11)
            S(detector, "attachedUnit", aircraft); S(detector, "scanner", parts["ME262"].transform);
            aircraft.EOTS = detector;
            var cap = CloneComp(TplAudio("COIN:COIN", "capacitor"), root);
            var power = CloneComp(coin.GetComponent<PowerSupply>(), root);
            S(power, "powerSources", engineGOs.ToArray());
            S(power, "source", cap); S(power, "aircraft", aircraft);
            S(aircraft, "powerSupply", power);
            CloneComp(coin.GetComponent<NuclearOption.NetworkTransforms.AircraftNetworkTransform>(), root);
            // design 3.5: 1,970 L in 'root' (front main 900 + under-seat 170 + rear main 900), 600 L rear auxiliary in fus_rear; with ComTrimG0 one 2,570 L tank on root
            var tanks = new List<FuelTank>();
            var tankLitres = new Dictionary<string, float>();
            foreach (var (sp, litres) in new[] { ("ME262", FuelRootL), ("fus_rear", FuelRearL) }) { var fp = FuelPart(sp); tankLitres[fp] = (tankLitres.TryGetValue(fp, out var l0) ? l0 : 0f) + litres; }
            foreach (var (pn, litres) in tankLitres.Select(kv => (kv.Key, kv.Value)))
            {
                float kg = litres * FuelDensity;
                var ft = CloneComp(coin.GetComponent<FuelTank>(), parts[pn].gameObject);
                S(ft, "fuelCapacity", kg); S(ft, "fuelMass", kg); S(ft, "part", parts[pn]);
                if (R5SelfSealing)          // R5: self-sealing (MSB-17 SelfSealing190 factors on the cloned COIN values)
                    foreach (var (f, k) in new[] { ("leakPerHP", SealLeakR5), ("maxLeakRate", SealLeakR5), ("ignitionPierceMin", SealIgnitionR5), ("ignitionPierceMax", SealIgnitionR5),
                                                   ("ignitionBlastMin", SealIgnitionR5), ("ignitionBlastMax", SealIgnitionR5) })
                    { coinTank[f] = (float)G(ft, f); S(ft, f, (float)G(ft, f) * k); }
                tanks.Add(ft);
            }
            foreach (var ft in tanks) SetSeq(ft, "connectedTanks", tanks.Where(t => t != ft).Cast<object>());
            var nl = CloneComp(coin.GetComponent<NavLights>(), root);
            SetSeq(nl, "navLights", new object[0]);      // period: no LED lights (nimrod-user-review-2); the list stays
            S(nl, "aircraft", aircraft);
            if (KeepFlareEjector)
            {
                var fe = CloneComp(coin.GetComponent<FlareEjector>(), root);
                var pts = new List<object>();
                foreach (var sx in new[] { -1f, 1f })
                {
                    var part = parts["fus_rear"];
                    var g = NewGO("flareEjector_" + (sx < 0 ? "L" : "R"), part.transform, new Vector3(sx * 0.2f, -0.35f, -3.0f), Quaternion.LookRotation(Vector3.down));
                    var a = CloneComp(TplAudio("COIN:flareEjector_L", "flare"), g);
                    var ep = NewElem(fe, "ejectionPoints");
                    S(ep, "part", part); S(ep, "transform", g.transform); S(ep, "sound", a);
                    pts.Add(ep);
                }
                SetSeq(fe, "ejectionPoints", pts);
                foreach (var f in new[] { "doors", "flareDoors" }) { try { SetSeq(fe, f, new object[0]); } catch { } }
                S(fe, "aircraft", aircraft);
                fe.ammo = FlareCount;
            }
            var sparks = CopyParticle(TplFind("COIN:contactSparks").GetComponent<ParticleSystem>(), root.transform, root.transform.position, "contactSparks");
            S(aircraft, "sparksEmitter", sparks);
            var sgp = root.AddComponent<SetGlobalParticles>();
            S(sgp, "systems", ourParticles.ToList());
            S(aircraft, "dopplerSounds", engineAudio.ToList());
            aircraft.maxRadius = 6.5f;
            aircraft.obstacleTop = 2.4f;
        }

        static void FlyByWire(LandingGear nose)
        {
            var so = new SerializedObject(controlsFilter);
            void F(string p, float v) { var sp = so.FindProperty("flyByWire." + p); if (sp == null) throw new Exception("no flyByWire." + p); sp.floatValue = v; }
            F("gLimitPositive", FbwGLimit); F("cornerSpeed", AiCornerSpeed); F("postStallManeuverSpeed", 0f);
            F("maxRollSpeed", FbwMaxRollSpeed); F("maxRollAngularVel", FbwMaxRollAngVel); F("rollTightness", FbwRollTightness);
            F("takeoffSpeed", FbwTakeoffSpeed); F("pidTransitionSpeed", 110f); F("alphaLimiter", AlphaLimiter);
            if (R5r6dRollTrim) F("rollTrimLimit", RollTrimLimitR5r6d);
            so.FindProperty("flyByWire.noseGear").objectReferenceValue = nose;
            var rt = so.FindProperty("ReverseThrust"); if (rt != null) rt.boolValue = false;
            so.ApplyModifiedPropertiesWithoutUndo();
            var ap = parts["ME262"].GetComponent<AutopilotPlane>();
            var so2 = new SerializedObject(ap);
            var rs = so2.FindProperty("forwardFlightController.referenceAirspeed"); if (rs != null) rs.floatValue = AiCornerSpeed;
            var pi = so2.FindProperty("preventInvertedFlight"); if (pi != null) pi.boolValue = false;
            so2.ApplyModifiedPropertiesWithoutUndo();
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.5): bankLimit replaces preventInvertedFlight (false = 180 = no limit)
            Port035.SetBankLimit(ap, 180f);
#endif
            L($"FBW: g {FbwGLimit}, corner {AiCornerSpeed}, roll {FbwMaxRollSpeed}/{FbwMaxRollAngVel}/{FbwRollTightness}, alpha limiter {AlphaLimiter}, takeoff {FbwTakeoffSpeed}; noseGear -> {nose.name}");
        }

        // =================================================================== aero curves (A6M2Build: the validated A6M2 set; R2 F1 / F2 tune the Me 262's own)
        static AnimationCurve DragCurve((float, float)[] pts)
        {
            var keys = new List<Keyframe>();
            foreach (var (t, v) in pts.Reverse()) if (t > 0f) keys.Add(new Keyframe(-t, v));
            foreach (var (t, v) in pts) keys.Add(new Keyframe(t, v));
            var c = new AnimationCurve(keys.ToArray());
            for (int i = 0; i < c.length; i++) c.SmoothTangents(i, 0f);
            return c;
        }
        static AnimationCurve Mirror((float t, float v)[] phys)
        {
            var keys = phys.Select(k => (t: -k.t, v: -k.v)).OrderBy(k => k.t).GroupBy(k => k.t).Select(g => g.First()).Select(k => new Keyframe(k.t, k.v)).ToArray();
            var c = new AnimationCurve(keys);
            for (int i = 0; i < c.length; i++) AnimationUtility.SetKeyLeftTangentMode(c, i, AnimationUtility.TangentMode.Linear);
            for (int i = 0; i < c.length; i++) AnimationUtility.SetKeyRightTangentMode(c, i, AnimationUtility.TangentMode.Linear);
            return c;
        }

        // =================================================================== save
        static float restPitchDeg, contactHeight;
        static GameObject SaveEverything()
        {
            var bank = Folder + "/Generated/ME262_meshes.asset";
            AssetDatabase.CreateAsset(generatedMeshes[0], bank);
            foreach (var m in generatedMeshes.Skip(1)) AssetDatabase.AddObjectToAsset(m, bank);
            SaveR4MPrefabs();
            SaveR8Prefabs();
            var coinParams = Asset<AircraftParameters>("MonoBehaviour/COINParameters_PLACEHOLDER.asset");
            var tdrag = coinParams.airfoils[0].dragCoef;
            var wing = new Airfoil { name = "ME262_wing", liftCoef = Mirror(A6M2Build.WingCL), dragCoef = DragCurve(A6M2Build.WingCD) };
            var tail = new Airfoil { name = "ME262_tail", liftCoef = Mirror(A6M2Build.TailCL), dragCoef = new AnimationCurve(tdrag.keys) };
            var ail = new Airfoil { name = "ME262_aileron", liftCoef = Mirror(A6M2Build.AileronCL), dragCoef = DragCurve(A6M2Build.WingCD) };
            var elev = new Airfoil { name = "ME262_elevator", liftCoef = Mirror(A6M2Build.ElevCL), dragCoef = new AnimationCurve(tdrag.keys) };

            // R1 placeholder liveries: one per faction, both on the placeholder skin (design 14 R1); R6Liveries: the seven baked liveries,
            // 8 menu rows (BDF: JG 7, Temperate, Matte Gray, Navy Gray; PALA: JG 7, Desert, Matte Black, Navy Splinter; design 7)
            var facBDF = coinParams.liveries[0].faction; var facPALA = coinParams.liveries[2].faction;
            var livs = new List<AircraftParameters.Livery>();
            if (R6Liveries)
            {
                var livGuid = new Dictionary<string, string>();
                foreach (var (file, label, fac, _) in Liveries)
                {
                    var ld = ScriptableObject.CreateInstance<LiveryData>();
                    var (gloss, cols) = LiveryJson(file);
                    ld.Texture = tex[file]; ld.Glossiness = gloss; ld.Colors = cols;
                    var lp = $"{Folder}/Liveries/{file}.asset";
                    AssetDatabase.CreateAsset(ld, lp);
                    livGuid[file] = AssetDatabase.AssetPathToGUID(lp);
                }
                foreach (var side in new[] { "BDF", "PALA" })
                    foreach (var (file, label, fac, both) in Liveries.Where(x => x.both || x.faction == side))
                        livs.Add(new AircraftParameters.Livery { name = label, faction = side == "BDF" ? facBDF : facPALA, assetReference = new AssetReferenceLiveryData(livGuid[file]) });
            }
            else
            foreach (var (label, side) in new[] { ("BDF Placeholder (R1)", "BDF"), ("PALA Placeholder (R1)", "PALA") })
            {
                var ld = ScriptableObject.CreateInstance<LiveryData>();
                ld.Texture = tex["me262_skin_b"]; ld.Glossiness = 0.2f; ld.Colors = new LiveryData.TextureColor[0];
                var p = $"{Folder}/Liveries/me262_placeholder_{side.ToLowerInvariant()}.asset";
                AssetDatabase.CreateAsset(ld, p);
                livs.Add(new AircraftParameters.Livery { name = label, faction = side == "BDF" ? facBDF : facPALA, assetReference = new AssetReferenceLiveryData(AssetDatabase.AssetPathToGUID(p)) });
            }

            var prm = Object.Instantiate(coinParams);
            prm.HUDExtras = Asset<GameObject>("GameObject/Trainer_HUDExtras_PLACEHOLDER.prefab");   // jet throttle gauge, AIRBRAKE label, no afterburner label (design 0.1 #3)
            prm.name = "ME262_Parameters";
            BuildDiagramSprites();
            prm.StatusDisplay = BuildStatusDisplayPrefab();
            prm.aircraftName = DisplayName; prm.rankRequired = 1;
            prm.airfoils = new[] { wing, tail, ail, elev };
            prm.liveries = livs;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): Loadout keeps its mounts in _mounts (Port035.Lo copies them into the saved list)
            var guns = Port035.Lo(sets.Select(s => s.name == "MK 108" ? ammoMk108 : null));
            var gunsR4M = Port035.Lo(sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == RocketSetName ? r4mMount : null));
#else
            var guns = new NuclearOption.SavedMission.Loadout { weapons = sets.Select(s => s.name == "MK 108" ? ammoMk108 : null).ToList() };
            var gunsR4M = new NuclearOption.SavedMission.Loadout { weapons = sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == RocketSetName ? r4mMount : null).ToList() };
#endif
            // loadouts[1] is the game's default / fallback (Aircraft.cs:1207, LoadoutSelector.cs:118): guns + R4M when the rockets are built (design 6.2)
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[1] (same content)
            Port035.SetPlayerDefault(prm, R4MRockets ? gunsR4M : guns);
#else
            prm.loadouts = new List<NuclearOption.SavedMission.Loadout> { new NuclearOption.SavedMission.Loadout { weapons = Enumerable.Repeat<WeaponMount>(null, sets.Count).ToList() }, R4MRockets ? gunsR4M : guns };
#endif
            prm.StandardLoadouts = R4MRockets
                ? new[] { new StandardLoadout { Name = "Guns + R4M", loadout = gunsR4M, FuelRatio = DefaultFuel }, new StandardLoadout { Name = "Guns", loadout = guns, FuelRatio = DefaultFuel } }
                : new[] { new StandardLoadout { Name = "Guns", loadout = guns, FuelRatio = DefaultFuel } };
            if (R8GroundRockets || R8Bombs) prm.StandardLoadouts = prm.StandardLoadouts.Concat(R8StandardLoadouts()).ToArray();   // R8: Guns + Panzerblitz 2, Guns + 2 x SC 250
            prm.DefaultFuelLevel = DefaultFuel;
            prm.aircraftGLimit = GLimit; prm.PIDReferenceAirspeed = AiCornerSpeed; prm.maxSpeed = AiMaxSpeed; prm.takeoffSpeed = AiTakeoffSpeed; prm.takeoffDistance = TakeoffDistance;
            prm.turningRadius = AiPatternRadiusUsed; prm.cornerSpeed = AiCornerSpeed; prm.approachSpeed = AiApproachSpeed; prm.landingSpeed = AiLandingSpeed; prm.shortLandingSpeed = AiShortLandingSpeed;
            prm.cruiseThrottle = AiCruiseThrottle; prm.minimumRadarAlt = AiMinRadarAlt; prm.groundTurningRadius = AiGroundTurningRadius;
            AssetDatabase.CreateAsset(prm, Folder + "/ME262_Parameters.asset");

            float total = parts.Values.Sum(p => p.mass);
            var def = Object.Instantiate(Asset<AircraftDefinition>("MonoBehaviour/CI-22_PLACEHOLDER.asset"));
            def.name = "ME262";
            def.jsonKey = JsonKey; def.WorkshopTag = DisplayName; def.unitName = DisplayName; def.code = CodeName; def.bogeyName = "";
            def.description = "The world's first operational jet fighter. Two axial-flow turbojets carry it far beyond any piston fighter, but they are slow to " +
                "spool up and must be handled gently. Four heavy 30 mm cannon in the nose and racks of 55 mm rockets under the wings let it break up " +
                "bomber formations in a single pass. It needs a long runway.";
            def.length = 10.62f; def.width = 12.49f; def.height = 3.90f; ((UnitDefinition)def).mass = total;
            def.value = 14f; def.radarSize = 0.5f; def.visibleRange = 4000f; def.manpower = 1;
            def.roleIdentity.antiAir = 0.9f; def.roleIdentity.antiSurface = R8JaboRole ? JaboAntiSurfaceR8 : 0.2f;
            // rest attitude + spawn height from the wheels at full extension: both contacts on the ground (nose wheel bottom sits lower -> nose up)
            {
                var nw = Find("gear_nose_wheel"); var mw = Find("gear_main_L_wheel");
                float rn = (float)G(noseGear, "wheelRadius"), rm = (float)G(gears[1], "wheelRadius");
                var pn = new Vector2(nw.position.z, nw.position.y - rn); var pm = new Vector2(mw.position.z, mw.position.y - rm);
                float th = Mathf.Atan2(pm.y - pn.y, pn.x - pm.x);   // > 0: nose contact lower than the mains -> pitch nose UP by th
                restPitchDeg = -th * Mathf.Rad2Deg;                  // Unity +X euler = nose down
                contactHeight = -(pm.y * Mathf.Cos(th) + pm.x * Mathf.Sin(th));
                L($"rest attitude {restPitchDeg:F2} deg (Unity X euler), origin {contactHeight:F3} m above the ground at full extension (nose contact {pn}, main contact {pm})");
            }
            def.spawnOffset = new Vector3(0f, contactHeight + SpawnLift, 0f);
            def.restRotation = new Vector3(restPitchDeg, 0f, 0f);
            def.aircraftParameters = prm;
            def.mapIcon = mapIconSprite; def.mapIconSize = 0.9f; def.mapOrient = true;
            def.aircraftInfo = new AircraftInfo { emptyWeight = 3800f, maxSpeed = 870f, stallSpeed = 180f, maneuverability = 5f, maxWeight = 7100f };
            def.unitPrefab = null;
            AssetDatabase.CreateAsset(def, Folder + "/ME262.asset");
            foreach (var u in root.GetComponentsInChildren<Unit>(true)) u.definition = def;
            root.GetComponent<Rigidbody>().mass = total;
            {   // every paint renderer joins the livery list of its nearest part (A6M2 r8e)
                var listed = new HashSet<Renderer>();
                foreach (var pp in root.GetComponentsInChildren<AeroPart>(true)) foreach (var r in (List<Renderer>)G(G(pp, "damageMaterial"), "renderers")) if (r != null) listed.Add(r);
                int added = 0;
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (r.sharedMaterials.Length == 0 || r.sharedMaterials[0] != mats["paint"] || listed.Contains(r) || r.gameObject.layer == 3) continue;
                    var owner = r.GetComponentInParent<AeroPart>(true);
                    if (owner == null) continue;
                    ((List<Renderer>)G(G(owner, "damageMaterial"), "renderers")).Add(r); added++;
                }
                L($"livery renderers: {added} paint renderers added to their part's damageMaterial list");
            }
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.2, 3.8): new stock fields back to the 0.34.6 behaviour (gear, flaps, airbrake, guns, loadout, HUD)
            { var pl = new List<string>(); Port035.PinOldBehaviour(root, prm, pl); EditorUtility.SetDirty(prm); foreach (var x in pl) L(x); }
#endif
            var prefab = PrefabUtility.SaveAsPrefabAsset(root, Folder + "/ME262.prefab");
            def.unitPrefab = prefab;
            EditorUtility.SetDirty(def);

            var op = ScriptableObject.CreateInstance<Blueprinter.OpAddAircraftToHangars>();
            op.aircraftJsonKey = JsonKey;
            foreach (var h in Hangars) op.hangars.Add(new Blueprinter.OpAddAircraftToHangars.HangarTarget { hangarUnitJsonKey = h, hangarNames = new List<string> { h } });
            AssetDatabase.CreateAsset(op, Folder + "/OpAddAircraftToHangars.asset");
            AssetDatabase.SaveAssets();
            L($"saved prefab, definition (parts {total} kg), {livs.Count} livery entries, {generatedMeshes.Count} meshes, hangars {string.Join(", ", Hangars)}");
            return prefab;
        }


        // =================================================================== check (design 14 R1 CHECK rows)
        static bool Near(float a, float b, float tol = 1e-3f) => Mathf.Abs(a - b) <= tol;
        static WeaponInfo r4mInfoCheck(WeaponMount m) => m?.info;

        // R1b: the bodies the game builds for a locally simulated aircraft (Aircraft.SetComplexPhysics -> AeroPart.CreateRB: the part leaves the
        // hierarchy and gets its own Rigidbody; the root keeps the prefab's), built here in the editor's PhysX on a throw-away instance, so Unity
        // itself reports each body's CoM from that part's colliders (GroundPhysX method). Aircraft frame, prefab at the origin.
        public static List<(string part, Vector3 com)> PhysXPartCentroids(GameObject prefab)
        {
            var inst = (GameObject)Object.Instantiate(prefab);
            inst.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);
            var made = new List<GameObject>(); var res = new List<(string, Vector3)>();
            try
            {
                foreach (var mb in inst.GetComponentsInChildren<MonoBehaviour>(true)) if (mb != null) mb.enabled = false;
                var aps = inst.GetComponentsInChildren<AeroPart>(true);
                var rootRb = inst.GetComponent<Rigidbody>(); rootRb.isKinematic = false; rootRb.useGravity = false;
                foreach (var ap in aps)
                {
                    if (ap.gameObject == inst) continue;
                    ap.transform.SetParent(null, true); made.Add(ap.gameObject);
                    var rb = ap.gameObject.AddComponent<Rigidbody>(); rb.isKinematic = false; rb.useGravity = false;
                }
                Physics.SyncTransforms();
                foreach (var ap in aps)
                {
                    var rb = ap.GetComponent<Rigidbody>(); rb.ResetCenterOfMass();
                    res.Add((ap.gameObject == inst ? "ME262" : ap.name, rb.worldCenterOfMass));
                }
            }
            finally { foreach (var g in made) if (g != null) Object.DestroyImmediate(g); Object.DestroyImmediate(inst); }
            return res;
        }

        /// <summary>R1b offline oracle on the BUILT prefab (no rebuild): PhysX part centroids + CoM cases (RunCheck's rows), then the ground run of
        /// GroundPhysX (edit-mode PhysX, the game's per-part bodies and joints, our wheel model) at 80 % fuel + ammo and full fuel without ammo:
        /// wheel loads at rest, pitch, colliders on the ground. -> unitylogs\me262_com_oracle.txt.
        ///   bash nuclearoption-ref/unity.sh - me262_oracle -executeMethod B25HTools.ME262Build.ComOracle</summary>
        public static void ComOracle()
        {
            const string outPath = @"C:\Users\User\nuclearoption-ref\unitylogs\me262_com_oracle.txt";
            var sb = new System.Text.StringBuilder($"# ME262 CoM oracle {DateTime.Now:s}\n");
            try
            {
                var path = Folder + "/ME262.prefab";
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null) throw new Exception("prefab not built: " + path);
                var aps = prefab.GetComponentsInChildren<AeroPart>(true);
                var massOf = aps.ToDictionary(a => a.gameObject == prefab ? "ME262" : a.name, a => a.mass);
                var tanks = prefab.GetComponentsInChildren<FuelTank>(true).Select(t => { var p = (AeroPart)G(t, "part"); return (part: p.gameObject == prefab ? "ME262" : p.name, kg: (float)G(t, "fuelCapacity")); }).ToList();
                foreach (var c in PhysXPartCentroids(prefab))
                    sb.Append($"BODY {c.part} mass {massOf[c.part]:F1} com {c.com.x:F3},{c.com.y:F3},{c.com.z:F3}\n");
                sb.Append("TANKS " + string.Join(", ", tanks.Select(t => $"{t.part} {t.kg:F1} kg")) + "\n");
                float ammoKg = (2 * RoundsUpper + 2 * RoundsLower) * Mk108Mass;
                foreach (var (nm, ff, ammo) in new[] { ("80 % fuel + ammo", DefaultFuel, true), ("full fuel, no ammo", 1f, false), ("full fuel + ammo (G0 case)", 1f, true) })
                {
                    var extra = tanks.Select(t => (t.part, t.kg * ff)).ToList();
                    if (ammo) extra.Add(("fus_nose", ammoKg));
                    sb.Append(GroundPhysX.Run(path, new GroundPhysX.Config { name = "ME262 at rest, " + nm, seconds = 6f, kick = 1f }, extra.ToArray()));
                }
            }
            catch (Exception e) { sb.Append("EXCEPTION " + e + "\n"); }
            File.WriteAllText(outPath, sb.ToString());
            Debug.Log("[B25H] ME262 ComOracle -> " + outPath + "\n" + sb);
        }

        static bool RunCheck(GameObject prefab)
        {
            var rows = new List<(string name, bool ok, string detail)>();
            void R(string n, bool ok, string d) => rows.Add((n, ok, d));
            var inst = (GameObject)Object.Instantiate(prefab);
            try
            {
                var ac = inst.GetComponent<Aircraft>();
                var aps = inst.GetComponentsInChildren<AeroPart>(true);
                Transform T(string n) => inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
                AeroPart P(string n) => aps.FirstOrDefault(p => (p.gameObject == inst ? "ME262" : p.name) == n);
                var def = ac.definition; var prm = def != null ? def.aircraftParameters : null;
                R("identity: definition ME262 / 'Me 262 A-1a' / code 'Me 262', prefab in heritage_pairs/me262",
                    def != null && def.jsonKey == JsonKey && def.unitName == DisplayName && def.code == CodeName && prm != null && prm.aircraftName == DisplayName && def.unitPrefab == prefab
                    && AssetDatabase.GetAssetPath(prefab) == Folder + "/ME262.prefab",
                    $"jsonKey {def?.jsonKey}, unitName {def?.unitName}, code {def?.code}, prefab {AssetDatabase.GetAssetPath(prefab)}");

                // ---- propulsion (design 3.1)
                var tjs = inst.GetComponentsInChildren<Turbojet>(true);
                var jns = inst.GetComponentsInChildren<JetNozzle>(true);
                {
                    var bad = new List<string>();
                    if (tjs.Length != 2) bad.Add($"{tjs.Length} Turbojets");
                    foreach (var tj in tjs)
                    {
                        if (!Near(tj.maxThrust, MaxThrust, 0.5f)) bad.Add($"{tj.name} maxThrust {tj.maxThrust}");
                        if (!Near((float)G(tj, "spoolRate"), SpoolRate)) bad.Add($"{tj.name} spoolRate {G(tj, "spoolRate")}");
                        foreach (var (f, v) in new[] { ("startupRate", StartupRate), ("minRPM", MinRPM), ("maxRPM", MaxRPM), ("fuelConsumptionMin", FuelMin), ("fuelConsumptionMax", FuelMax),
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): turbineMaxPitch -> base / range
                            ("maxSpeed", JetMaxSpeed), ("minDensity", MinDensity), ("turbineAudioBasePitch", TurbineMaxPitch * 0.3f), ("turbineAudioPitchRange", TurbineMaxPitch * 0.7f) })
#else
                            ("maxSpeed", JetMaxSpeed), ("minDensity", MinDensity), ("turbineMaxPitch", TurbineMaxPitch) })
#endif
                            if (!Near((float)G(tj, f), v, 1e-4f)) bad.Add($"{tj.name} {f} {G(tj, f)}");
                        var c = (AnimationCurve)G(tj, "altitudeThrust");
                        if (c == null || c.length != AltitudeThrust.Length || AltitudeThrust.Where((k, i) => !Near(c.keys[i].time, k.h, 0.01f) || !Near(c.keys[i].value, k.v, 1e-4f)).Any())
                            bad.Add($"{tj.name} altitudeThrust keys");
                        else foreach (var (h, v) in new[] { (1500f, 0.9065f), (9000f, 0.4175f) }) if (!Near(c.Evaluate(h), v, 0.02f)) bad.Add($"{tj.name} altitudeThrust({h}) = {c.Evaluate(h):F3}");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3)
                        if (G(tj, "turbineSpoolAudio") as AudioSource == null || G(tj, "turbineIntakeAudio") as AudioSource == null) bad.Add($"{tj.name} spool / intake audio null");
#else
                        if (G(tj, "turbineAudio") as AudioSource == null) bad.Add($"{tj.name} turbineAudio null");
#endif
                        var tv = (Vector2)G(tj, "throttleRemap"); if (tv != new Vector2(0f, 1f)) bad.Add($"{tj.name} throttleRemap {tv}");
                    }
                    R($"engines: two stock Turbojets, maxThrust {MaxThrust} N, spoolRate {SpoolRate} rpm/s (stock T/A-30 700), startup {StartupRate}, rpm {MinRPM}-{MaxRPM}, fuel {FuelMin}/{FuelMax} kg/s, " +
                      $"maxSpeed {JetMaxSpeed}, minDensity {MinDensity}, altitudeThrust = me262_fm thrust_keys (7 keys)", bad.Count == 0,
                        bad.Count == 0 ? string.Join("; ", tjs.Select(t => $"{t.name} {t.maxThrust} N spool {G(t, "spoolRate")}")) : string.Join("; ", bad));
                }
                {
                    var bad = new List<string>();
                    if (jns.Length != 2) bad.Add($"{jns.Length} JetNozzles");
                    foreach (var jn in jns)
                    {
                        var ab = (Array)G(jn, "afterburners");
                        if (ab != null && ab.Length != 0) bad.Add($"{jn.name} {ab.Length} afterburners");
                        if (!Near((float)G(jn, "IRMin"), IRMin) || !Near((float)G(jn, "IRMax"), IRMax)) bad.Add($"{jn.name} IR {G(jn, "IRMin")}/{G(jn, "IRMax")}");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3)
                        // 0.35: no nozzle audio (the jet roar is the Aircraft exhaust sources, checked by the Port035 audio row)
#else
                        if (G(jn, "thrustAudio") as AudioSource == null) bad.Add($"{jn.name} thrustAudio null");
#endif
                    }
                    var hud = prm != null ? prm.HUDExtras : null;
                    if (hud == null || !hud.name.StartsWith("Trainer_HUDExtras")) bad.Add($"HUDExtras {hud?.name}");
                    R($"no afterburner (every JetNozzle.afterburners empty), IR {IRMin}/{IRMax}, thrust / turbine audio set, HUDExtras = Trainer_HUDExtras", bad.Count == 0,
                        bad.Count == 0 ? $"{jns.Length} nozzles, HUD {hud?.name}" : string.Join("; ", bad));
                }
                {
                    var nz = jns.Select(j => (Transform)G(j, "thrustTransform")).ToList();
                    var nl = jns.FirstOrDefault(j => ((UnitPart)G(j, "part"))?.name == "nacelle_L"); var nr = jns.FirstOrDefault(j => ((UnitPart)G(j, "part"))?.name == "nacelle_R");
                    bool ok = nl != null && nr != null;
                    string d = "nozzle parts missing";
                    if (ok)
                    {
                        var tl = inst.transform.InverseTransformPoint(((Transform)G(nl, "thrustTransform")).position); var tr = inst.transform.InverseTransformPoint(((Transform)G(nr, "thrustTransform")).position);
                        var fl = inst.transform.InverseTransformDirection(((Transform)G(nl, "thrustTransform")).forward); var fr = inst.transform.InverseTransformDirection(((Transform)G(nr, "thrustTransform")).forward);
                        float mirror = (new Vector3(-tl.x, tl.y, tl.z) - tr).magnitude;
                        ok = mirror < 0.002f && Vector3.Dot(fl, Vector3.forward) > 0.999f && Vector3.Dot(fr, Vector3.forward) > 0.999f && tl.x < -1.5f;
                        // net yaw moment of the two thrust lines about the origin (equal thrust): must be ~0
                        float yaw = Vector3.Cross(tl, fl).y + Vector3.Cross(tr, fr).y;
                        ok &= Mathf.Abs(yaw) < 0.01f;
                        d = $"L {tl.ToString("F3")} fwd {fl.ToString("F4")}, R {tr.ToString("F3")} fwd {fr.ToString("F4")}, mirror error {mirror * 1000:F1} mm, yaw arm {yaw:F4} m";
                    }
                    R("symmetric thrust: one nozzle per nacelle part, thrustTransforms mirror within 2 mm, both along +z (no net yaw moment)", ok, d);
                }
                {
                    var bad = new List<string>();
                    foreach (var tj in tjs)
                    {
                        var cp = (UnitPart[])G(tj, "criticalParts");
                        var own = tj.GetComponentInParent<AeroPart>();
                        if (cp == null || cp.Length != 1 || cp[0] != own || own == null || !own.name.StartsWith("nacelle_")) bad.Add($"{tj.name}: criticalParts [{(cp == null ? "" : string.Join(",", cp.Select(p => p?.name)))}] on {own?.name}");
                        var fm = (string)G(tj, "failureMessage");
                        if (fm != (own != null && own.name.EndsWith("_L") ? FailLeft : FailRight)) bad.Add($"{tj.name}: failureMessage '{fm}'");
                    }
                    var sdp = prm?.StatusDisplay;
                    var ind = sdp != null ? ((IEnumerable)G(sdp.GetComponent<StatusDisplay>(), "failureIndicators")).Cast<GameObject>().Select(g => g.name).ToList() : new List<string>();
                    if (!ind.Contains(FailLeft) || !ind.Contains(FailRight)) bad.Add($"failure indicators [{string.Join(", ", ind)}]");
                    R("criticalParts: each Turbojet's critical part is its own nacelle; failureMessage LEFT / RIGHT ENGINE FAILURE == the status-display indicator names", bad.Count == 0,
                        bad.Count == 0 ? string.Join("; ", tjs.Select(t => $"{t.name} -> {((UnitPart[])G(t, "criticalParts"))[0].name}")) : string.Join("; ", bad));
                }

                // ---- structure
                {
                    var specs = Parts();
                    var bad = new List<string>();
                    foreach (var s in specs) { var p = P(s.name); if (p == null) bad.Add($"{s.name} missing"); else if (!Near(p.mass, GameMass(s.name, s.mass), 0.01f)) bad.Add($"{s.name} mass {p.mass}"); }
                    float tot = aps.Sum(p => p.mass);
                    R("parts: 23 AeroParts with the me262_spec.MASSES masses + the R1b CoM trim (total 4,600 kg)", aps.Length == 23 && bad.Count == 0 && Near(tot, 4600f, 0.5f), $"{aps.Length} parts, {tot} kg {string.Join("; ", bad)}");
                }
                {
                    var bad = new List<string>(); int n100 = 0, n6 = 0;
                    foreach (var p in aps)
                        foreach (var j in p.Joints ?? new PartJoint[0])
                        {
                            var owner = p.gameObject == inst ? "ME262" : p.name;
                            int want = SolverOwner(owner) ? JointSolverIterations : 6;
                            if (j.solverIterations != want) bad.Add($"{owner}->{j.connectedPart?.name} {j.solverIterations}");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.4)
                            if (j.solverIterations == JointSolverIterations) n100++; else n6++;
#else
                            if (j.solverIterations == 100) n100++; else n6++;
#endif
                        }
                    R($"joints: solverIterations {JointSolverIterations} on every joint owned by a wing / nacelle / stab / fus_tail part (memory multipart-wing-joint-solver), 6 elsewhere", bad.Count == 0 && n100 > 10,
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.4)
                        $"{n100} joints at {JointSolverIterations}, {n6} at 6 {string.Join("; ", bad.Take(6))}");
#else
                        $"{n100} joints at 100, {n6} at 6 {string.Join("; ", bad.Take(6))}");
#endif
                }
                {
                    var tanks = inst.GetComponentsInChildren<FuelTank>(true);
                    float kg = tanks.Sum(t => (float)G(t, "fuelCapacity"));
                    var on = tanks.Select(t => ((UnitPart)G(t, "part"))).Select(p => p == null ? "null" : p.gameObject == inst ? "ME262" : p.name).ToList();
                    R(ComTrimG0 ? $"fuel: 2,570 L x 0.82 = 2,107 kg in one tank on root (R1b CoM trim: the rear auxiliary 600 L rides on root), default fuel {DefaultFuel}"
                                : $"fuel: 2,570 L x 0.82 = 2,107 kg in two linked tanks (root 1,970 L, fus_rear 600 L), default fuel {DefaultFuel}",
                        tanks.Length == (ComTrimG0 ? 1 : 2) && Near(kg, (FuelRootL + FuelRearL) * FuelDensity, 1f) && on.Contains("ME262") && (ComTrimG0 || on.Contains("fus_rear")) && prm != null && Near(prm.DefaultFuelLevel, DefaultFuel),
                        $"{tanks.Length} tanks on {string.Join(", ", on)}, {kg:F0} kg");
                }
                {   // CoM (R1b): the game's own rule measured in Unity's PhysX - every part its own Rigidbody, CoM at its colliders' volume centroid
                    // (PhysXPartCentroids; G0 `com` agreed with this model to 1 mm), the fuel on its tank's part, the MK 108 rounds on the ammo
                    // hardpoint's part (fus_nose: rounds x massPerRound, as Gun.LoadAmmunition / Hardpoint.ModifyMass); reported against the MAC
                    var cen = PhysXPartCentroids(prefab);
                    var cenOf = cen.ToDictionary(c => c.part, c => c.com);
                    var fuel = new List<(string part, float kg)>();
                    foreach (var t in inst.GetComponentsInChildren<FuelTank>(true)) { var p = (AeroPart)G(t, "part"); fuel.Add((p.gameObject == inst ? "ME262" : p.name, (float)G(t, "fuelCapacity"))); }
                    float ammoKg = (2 * RoundsUpper + 2 * RoundsLower) * Mk108Mass;
                    var nw = T("gear_nose_wheel"); var mw = T("gear_main_L_wheel");
                    float zN = nw != null ? inst.transform.InverseTransformPoint(nw.position).z : 99f, zM = mw != null ? inst.transform.InverseTransformPoint(mw.position).z : 0f;
                    var cases = new List<string>(); bool okAll = cen.Count == 23 && nw != null && mw != null; float spawnPct = float.NaN; float minNose = 1f;
                    foreach (var ff in new[] { 1.0f, DefaultFuel, 0.1f })
                        foreach (var withAmmo in new[] { true, false })
                        {
                            double m = 0; Vector3 sum = Vector3.zero;
                            foreach (var ap in aps) { var n = ap.gameObject == inst ? "ME262" : ap.name; m += ap.mass; sum += ap.mass * cenOf[n]; }
                            foreach (var (fp, kg) in fuel) { m += kg * ff; sum += kg * ff * cenOf[fp]; }
                            if (withAmmo) { m += ammoKg; sum += ammoKg * cenOf["fus_nose"]; }
                            var com = sum / (float)m; float pct = (MacLeZ - com.z) / MacLen * 100f; float nose = (com.z - zM) / (zN - zM);
                            minNose = Mathf.Min(minNose, nose);
                            if (ff == DefaultFuel && withAmmo) { spawnPct = pct; okAll &= pct >= ComSpawnPct.lo && pct <= ComSpawnPct.hi && Mathf.Abs(com.x) < 0.01f; }
                            okAll &= pct >= ComAnyPct.lo && pct <= ComAnyPct.hi && nose >= ComMinNoseShare;
                            cases.Add($"fuel {ff:P0}{(withAmmo ? " + ammo" : ", no ammo")}: {m:F0} kg z {com.z:+0.000;-0.000} = {pct:F1} % MAC, nose leg {nose:P1}");
                        }
                    L("CoM bodies (PhysX collider centroids, aircraft frame): " + string.Join(", ", cen.Select(c => $"{c.part} {c.com.z:+0.000;-0.000}")));
                    L("CoM cases: " + string.Join("; ", cases));
                    R($"CoM (R1b, PhysX collider centroids = the game's rule): spawn (80 % fuel + ammo) {ComSpawnPct.lo}-{ComSpawnPct.hi} % MAC on the centreline; full / 80 % / 10 % fuel with and without ammo all {ComAnyPct.lo}-{ComAnyPct.hi} % and the nose leg >= {ComMinNoseShare:P0} (main axle z {zM:F3}, nose z {zN:F3}; MAC {MacLen} m, LE z {MacLeZ}; G0 R1: 51.7 %)",
                        okAll, $"spawn {spawnPct:F1} % MAC, min nose share {minNose:P1}; " + string.Join("; ", cases));
                    var asym = cen.Where(c => c.part.EndsWith("_L")).Select(c => (c.part, d: (new Vector3(-c.com.x, c.com.y, c.com.z) - cenOf[c.part.Substring(0, c.part.Length - 2) + "_R"]).magnitude)).Where(a => a.d > 0.005f).Select(a => $"{a.part} {a.d * 1000f:F1} mm").ToList();
                    R("CoM bodies mirror L / R: every _L body centroid is the mirror image of its _R one within 5 mm", asym.Count == 0, asym.Count == 0 ? "all within 5 mm" : string.Join(", ", asym));
                    // the trim moves mass only: parts total 4,600 kg and fuel 2,107 kg as the spec (me262_spec.MASSES / TANKS)
                    float partsKg = aps.Sum(a => a.mass), fuelKg = fuel.Sum(f => f.kg);
                    R($"CoM trim keeps the budget: parts {aps.Length} = 4,600 kg (trim {(ComTrimG0 ? string.Join(", ", ComTrim.Select(kv => $"{kv.Key} {kv.Value:+0;-0}")) : "off")}, sum {ComTrim.Values.Sum():F0}), fuel 2,107 kg",
                        Near(partsKg, 4600f, 0.5f) && Near(fuelKg, (FuelRootL + FuelRearL) * FuelDensity, 1f) && Mathf.Abs(ComTrim.Values.Sum()) < 0.01f, $"parts {partsKg:F1} kg, fuel {fuelKg:F1} kg");
                    // R1b colliders: every part's convex source is a support-point hull small enough for PhysX to cook whole (no partial hull)
                    var big = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.convex && c.sharedMesh != null && c.GetComponent<AeroPart>() != null && c.sharedMesh.vertexCount > ColliderHullDirs).Select(c => $"{c.sharedMesh.name} {c.sharedMesh.vertexCount}").ToList();
                    R($"part colliders: support-point hulls of <= {ColliderHullDirs} points (<= {2 * ColliderHullDirs - 4} faces < PhysX 255: no partial hull, G0 defect 5)", !SupportHullColliders || big.Count == 0, big.Count == 0 ? "all within" : string.Join(", ", big));
                }

                // ---- weapons (design 6.1)
                {
                    var guns = inst.GetComponentsInChildren<Gun>(true).OrderBy(g => g.name).ToList();
                    var want = new Dictionary<string, int> { { "mk108_LL", RoundsLower }, { "mk108_LR", RoundsLower }, { "mk108_UL", RoundsUpper }, { "mk108_UR", RoundsUpper } };
                    var bad = new List<string>();
                    if (guns.Count != 4) bad.Add($"{guns.Count} guns");
                    foreach (var g in guns)
                    {
                        if (!want.TryGetValue(g.name, out var r) || (int)G(g, "magazineCapacity") != r) bad.Add($"{g.name} magazine {G(g, "magazineCapacity")}");
                        if (!Near((float)G(g, "fireRate"), Mk108Rate)) bad.Add($"{g.name} fireRate {G(g, "fireRate")}");
                        if (g.info == null || g.info.name != "ME262_mk108_info") bad.Add($"{g.name} info {g.info?.name}");
                    }
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var set = wm?.hardpointSets?.FirstOrDefault(h => h.name == "MK 108");
                    var mount = set?.weaponOptions?.FirstOrDefault(o => o != null);
                    if (wm == null || wm.hardpointSets.Length != (R4MRockets ? 2 : 1) + (R8Bombs ? 1 : 0) || set == null || set.hardpoints.Count != 4) bad.Add("hardpoint set");
                    if (mount == null || mount.ammo != 360 || !mount.GunAmmo || mount.GearSafety || !Near(mount.mass, AmmoMountMass) || mount.info == null || mount.info.name != "ME262_mk108_info")
                        bad.Add($"mount {mount?.name} ammo {mount?.ammo} GunAmmo {mount?.GunAmmo} GearSafety {mount?.GearSafety} mass {mount?.mass}");
                    int mkIdx = wm == null ? -1 : Array.IndexOf(wm.hardpointSets, set);
                    var lo = prm?.StandardLoadouts?.FirstOrDefault(x => x.Name == "Guns");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                    if (lo == null || mkIdx < 0 || Port035.W(lo.loadout).Count != wm.hardpointSets.Length || Port035.W(lo.loadout)[mkIdx] != mount || Port035.W(lo.loadout).Count(w => w != null) != 1) bad.Add("standard loadout 'Guns'");
#else
                    if (lo == null || mkIdx < 0 || lo.loadout.weapons.Count != wm.hardpointSets.Length || lo.loadout.weapons[mkIdx] != mount || lo.loadout.weapons.Count(w => w != null) != 1) bad.Add("standard loadout 'Guns'");
#endif
                    R($"MK 108 x4: one Gun per barrel, magazines 100 / 100 / 80 / 80 (UL UR / LL LR), {Mk108Rate} rpm, one set via ammo mount ME262_mk108_ammo (360 rounds, {AmmoMountMass} kg, GunAmmo, GearSafety false)",
                        bad.Count == 0, bad.Count == 0 ? string.Join(", ", guns.Select(g => $"{g.name} {G(g, "magazineCapacity")}")) + $"; mount {mount.ammo} rounds" : string.Join("; ", bad));
                    var snd = new List<string>();
                    foreach (var g in guns)
                    {
                        var fs = (AudioClip[])G(g, "fireSounds"); var srcs = g.GetComponents<AudioSource>();
                        if (fs == null || fs.Length == 0 || fs.Any(c => c == null) || srcs.Length != 1) snd.Add($"{g.name}: fireSounds {fs?.Length ?? 0}, {srcs.Length} AudioSources");
                    }
                    R("MK 108 sound: fireSounds non-empty (Gun.ShotSound needs a clip, else 0 rounds leave: A6M2 r6), one AudioSource per gun (per-round firing sound)", snd.Count == 0,
                        snd.Count == 0 ? $"{guns.Count} guns x {((AudioClip[])G(guns[0], "fireSounds")).Length} clips" : string.Join("; ", snd));
                    var wi = guns.FirstOrDefault()?.info;
                    R($"MK 108 info: v0 {Mk108V0}, drag {Mk108Drag}, pierce {Mk108Pierce}, blast {Mk108Blast}, {Mk108Mass} kg, range {Mk108Range}, targetRequirements maxAltitude {Mk108MaxAltitude} / maxSpeed {Mk108MaxSpeed}, boresight gun, fireInterval 0",
                        wi != null && Near(wi.muzzleVelocity, Mk108V0) && Near(wi.dragCoef, Mk108Drag, 1e-4f) && Near(wi.pierceDamage, Mk108Pierce) && Near(wi.blastDamage, Mk108Blast, 1e-4f) && Near(wi.massPerRound, Mk108Mass, 1e-4f)
                        && Near(wi.targetRequirements.maxRange, Mk108Range) && Near(wi.targetRequirements.maxAltitude, Mk108MaxAltitude) && Near(wi.targetRequirements.maxSpeed, Mk108MaxSpeed) && wi.boresight && wi.gun && Near(wi.fireInterval, 0f),
                        wi == null ? "no info" : $"v0 {wi.muzzleVelocity} drag {wi.dragCoef} pierce {wi.pierceDamage} blast {wi.blastDamage} mass {wi.massPerRound} range {wi.targetRequirements.maxRange} alt {wi.targetRequirements.maxAltitude} spd {wi.targetRequirements.maxSpeed} fireInterval {wi.fireInterval}");
                    var fc = new List<string>();
                    Physics.SyncTransforms();
                    var cols = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.convex && c.sharedMesh != null).ToList();
                    foreach (var g in guns)
                    {
                        var o = ((Transform[])G(g, "muzzles"))[0]; var port = T(g.name.Replace("mk108_", "muzzle_"));
                        float ahead = port == null ? -1f : Vector3.Dot(o.position - port.position, port.forward);
                        bool inside = cols.Any(c => (c.ClosestPoint(o.position) - o.position).sqrMagnitude < 1e-8f);
                        if (port == null || inside || ahead < 0.14f || ahead > 1.6f) fc.Add($"{g.name}: {ahead:F2} m ahead, inside {inside}");
                        else fc.Add($"{g.name} {ahead:F2} m");
                    }
                    R("MK 108 fire clear: each bullet origin lies outside every convex collider of ours, 0.15-1.6 m ahead of its gun port (flash stays at the port)",
                        fc.All(x => !x.Contains("inside")) && guns.Count == 4, string.Join("; ", fc));
                }

                // ---- gear (design 4.5)
                {
                    var lgs = inst.GetComponentsInChildren<LandingGear>(true);
                    var bad = new List<string>();
                    if (lgs.Length != 3) bad.Add($"{lgs.Length} LandingGear");
                    foreach (var lg in lgs)
                    {
                        bool nose = (bool)G(lg, "steering");
                        float k = (float)G(lg, "springRate"), c = (float)G(lg, "dampingRate"), tr = (float)G(lg, "suspensionTravel"), mc = (float)G(lg, "maxCompression");
                        if (nose && (!Near(k, GearNoseK) || !Near(c, GearNoseC) || !Near(tr, GearNoseTravel) || !Near(mc, GearNoseMaxComp) || (bool)G(lg, "braked") || !Near((float)G(lg, "steeringLock"), NoseSteerLock)))
                            bad.Add($"nose {k}/{c}/{tr}/{mc}");
                        if (!nose && (!Near(k, GearMainK) || !Near(c, GearMainC) || !Near(tr, GearMainTravel) || !Near(mc, GearMainMaxComp) || !(bool)G(lg, "braked")))
                            bad.Add($"{lg.name} {k}/{c}/{tr}/{mc}");
                        if (RetractingGear && Mathf.Abs((float)G(lg, "foldDegrees")) < 70f) bad.Add($"{lg.name} fold {G(lg, "foldDegrees")}");
                        // stowed check: turn the hinge by the fold and compare the wheel to the contract's wheel_up
                        var h = (Transform)G(lg, "gearHinge"); var w = ((Transform[])G(lg, "wheels"))[0];
                        var key = lg.name.Replace("_sprung", "");
                        var up = inst.transform.TransformPoint(B2U(contract["gear"][key + "_leg"]["wheel_up"]));
                        var save = h.localRotation; h.localRotation = Quaternion.Euler((float)G(lg, "foldDegrees"), 0, 0); var e = (w.position - up).magnitude; h.localRotation = save;
                        if (RetractingGear && e > 0.03f) bad.Add($"{key} stowed {e * 1000:F0} mm from wheel_up");
                    }
                    int noses = lgs.Count(l => (bool)G(l, "steering"));
                    var nzg = new SerializedObject(inst.GetComponentInChildren<ControlsFilter>(true)).FindProperty("flyByWire.noseGear").objectReferenceValue as LandingGear;
                    R($"tricycle gear (B-25H law): steerable unbraked nose (lock {NoseSteerLock}) + two braked mains, k / c / travel / maxCompression = me262_fm.GEAR, fold about the model's retract axes, stowed wheel within 30 mm of wheel_up; FBW noseGear set",
                        bad.Count == 0 && noses == 1 && nzg != null && (bool)G(nzg, "steering"),
                        bad.Count == 0 ? string.Join("; ", lgs.Select(l => $"{l.name} fold {G(l, "foldDegrees"):F0}")) : string.Join("; ", bad));
                    R($"rest pose: spawnOffset.y {def.spawnOffset.y:F3} (contact + {SpawnLift}), restRotation x {def.restRotation.x:F2} deg (nose up when negative); both within the tricycle range",
                        def.spawnOffset.y > 1.0f && def.spawnOffset.y < 2.2f && def.restRotation.x > -4f && def.restRotation.x < 1f, $"spawnOffset {def.spawnOffset.ToString("F3")}, restRotation {def.restRotation.ToString("F2")}");
                }

                // ---- canopy (design 4.6)
                {
                    var cans = inst.GetComponentsInChildren<Canopy>(true);
                    bool ok = cans.Length == 1 && cans[0].transform.name == "hoodMount";
                    string d = $"{cans.Length} canopies";
                    if (ok)
                    {
                        var hl = ((IEnumerable)G(cans[0], "canopyHinges")).Cast<object>().ToList();
                        var ht = hl.Count == 1 ? (Transform)G(hl[0], "transform") : null; float ang = hl.Count == 1 ? (float)G(hl[0], "hingeAngle") : 0f;
                        var hoodR = T("canopy_hood")?.GetComponent<MeshRenderer>();
                        ok = ht != null && ht.name == "hoodHinge" && Quaternion.Angle(ht.localRotation, Quaternion.identity) < 0.01f && hoodR != null;
                        if (ok)
                        {
                            var c0 = inst.transform.InverseTransformPoint(hoodR.bounds.center);
                            ht.localEulerAngles = Vector3.right * ang;          // CanopyHinge.Animate at open = 1
                            var c1 = inst.transform.InverseTransformPoint(hoodR.bounds.center);
                            ht.localRotation = Quaternion.identity;
                            ok = c1.x > c0.x + 0.2f && c1.y > c0.y - 0.05f && Vector3.Dot(inst.transform.InverseTransformDirection(cans[0].transform.right), Vector3.forward) > 0.99f;
                            d = $"hoodMount local X = {inst.transform.InverseTransformDirection(cans[0].transform.right).ToString("F3")}, hingeAngle {ang}: hood centre {c0.ToString("F2")} -> {c1.ToString("F2")}";
                        }
                    }
                    R("hood: one stock Canopy on hoodMount (local X = +z), hinge hoodHinge with identity rest; open turns the hood to the RIGHT (centre +x)", ok, d);
                }

                // ---- systems
                {
                    var abs = inst.GetComponentsInChildren<global::Airbrake>(true);
                    bool ok = !InvisibleAirbrake ? abs.Length == 0 : abs.Length == 1 && ((Transform[])G(abs[0], "transforms")).Length == 0 && Near((float)G(abs[0], "dragAmount"), AirbrakeDrag) && (G(abs[0], "airbrakeSound") as Object) == null;
                    R($"invisible airbrake: one stock Airbrake, no transforms / panels / sound, dragAmount {AirbrakeDrag} (stock rule: throttle 0)", ok,
                        abs.Length == 1 ? $"transforms {((Transform[])G(abs[0], "transforms")).Length}, drag {G(abs[0], "dragAmount")}, sound {((G(abs[0], "airbrakeSound") as Object) == null ? "none" : "set")}" : $"{abs.Length} Airbrake(s)");
                    var fe = inst.GetComponentInChildren<FlareEjector>(true);
                    R($"flares: {FlareCount}", fe != null && fe.ammo == FlareCount, $"flares {(fe != null ? fe.ammo.ToString() : "none")}");
                    var td = inst.GetComponentInChildren<TargetDetector>(true);
                    R("TargetDetector on the root (visual search, no radar); Aircraft.EOTS set", td != null && ac.EOTS == td, td == null ? "none" : $"{td.GetType().Name} on {td.name}");
                    var pl = inst.GetComponentsInChildren<Pilot>(true);
                    R("pilot: one stock pilot figure, no ejection seat (1944: bail out over the side)", pl.Length == 1 && !(bool)G(pl[0], "ejectionSeat") && pl[0].GetComponentsInChildren<Transform>(true).All(t => t.name != "EjectionSeat"),
                        $"{pl.Length} pilot(s)");
                    var cs = inst.GetComponentsInChildren<ControlSurface>(true);
                    var hl = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("flap_")).ToArray();   // R2d: the elevators carry their own (row below)
                    R("controls: 5 ControlSurfaces (2 ailerons, 2 elevators, rudder), 4 HighLiftDevice flaps", cs.Length == 5 && hl.Length == 4, $"{cs.Length} surfaces, {hl.Length} flaps");
                }
                {
                    var bad = new List<string>();
                    if (prm == null) bad.Add("no parameters");
                    else
                    {
                        if (!Near(prm.takeoffDistance, TakeoffDistance)) bad.Add($"takeoffDistance {prm.takeoffDistance}");
                        if (!Near(prm.aircraftGLimit, GLimit) || !Near(prm.takeoffSpeed, AiTakeoffSpeed) || !Near(prm.landingSpeed, AiLandingSpeed) || !Near(prm.maxSpeed, AiMaxSpeed)) bad.Add("AI speeds / g");
                        var fac = prm.liveries.Select(l => l.faction != null ? l.faction.name : "null").ToList();
                        if (!R6Liveries && (prm.liveries.Count != 2 || fac.Distinct().Count() != 2)) bad.Add($"liveries {prm.liveries.Count} [{string.Join(",", fac)}]");
                    }
                    R($"AI / parameters: takeoffDistance {TakeoffDistance}, g {GLimit}, takeoff {AiTakeoffSpeed} / landing {AiLandingSpeed} / max {AiMaxSpeed} m/s; {(R6Liveries ? "liveries: see the R6 rows" : "2 placeholder liveries (one BDF, one PALA)")}", bad.Count == 0,
                        bad.Count == 0 ? string.Join(", ", prm.liveries.Select(l => $"{l.name} ({l.faction?.name})")) : string.Join("; ", bad));
                }
                if (R6Liveries)
                {   // R6 (design 7): 8 rows, 4 per faction, JG 7 first on both, exact names in menu order
                    var want = new[] { "Luftwaffe JG 7 (1945)", "BDF Temperate Camo", "BDF Matte Gray", "BDF Navy Gray", "Luftwaffe JG 7 (1945)", "PALA Desert Camo", "PALA Matte Black", "PALA Navy Splinter" };
                    var got = prm.liveries.Select(l => l.name).ToArray();
                    var facs = prm.liveries.Select(l => l.faction).ToArray();
                    R("R6 liveries: 8 rows, 4 per faction, JG 7 first on both, design 7 names and order", got.SequenceEqual(want)
                        && facs.Take(4).Distinct().Count() == 1 && facs.Skip(4).Distinct().Count() == 1 && facs[0] != facs[4], string.Join(", ", got));
                    var paintR6 = AssetDatabase.LoadAssetAtPath<Material>($"{Folder}/Materials/ME262_paint.mat");
                    // part names = the Blender skin objects (manifest "parts"); AtlasGuard maps "<part>_int" / "<part>_visible" itself.
                    var renameR6 = new Dictionary<string, string> { { "ME262", "root" } };
                    var ag = AtlasGuard1816.Check(inst, paintR6, Path.Combine(RepoTextures, "me262_atlas_manifest.json"), renameR6);
                    R("R6 livery atlas guard: UV0 of the paint meshes == me262_atlas_manifest.json (re-run blender/me262/me262_liveries.py after any model change)", ag.Item1, ag.Item2);
                    var lt = Liveries.Select(l => l.file).Distinct().Select(f => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Folder}/Textures/{f}.png")).ToArray();
                    R("R6 livery textures: 7 imported at 2048, sRGB, mipmapped", lt.Length == 7 && lt.All(t => t != null && t.width == 2048 && t.height == 2048 && t.mipmapCount > 1),
                        string.Join(", ", lt.Select(t => t == null ? "null" : $"{t.name} {t.width}")));
                }
                {
                    var op = AssetDatabase.LoadAssetAtPath<Blueprinter.OpAddAircraftToHangars>(Folder + "/OpAddAircraftToHangars.asset");
                    var hs = op == null ? new List<string>() : op.hangars.Select(h => h.hangarUnitJsonKey).ToList();
                    R($"hangars: exactly {string.Join(", ", Hangars)} (land bases only, no carrier)", op != null && op.aircraftJsonKey == JsonKey && hs.Count == 3 && Hangars.All(hs.Contains), $"[{string.Join(", ", hs)}]");
                }
                {   // r8e rule: every exterior paint renderer gets the livery
                    var lst = new HashSet<Renderer>(aps.SelectMany(pp => ((List<Renderer>)G(G(pp, "damageMaterial"), "renderers")).Where(r => r != null)));
                    var paint = AssetDatabase.LoadAssetAtPath<Material>($"{Folder}/Materials/ME262_paint.mat");
                    var miss = inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == paint && r.gameObject.layer != 3 && !lst.Contains(r)).Select(r => r.name).ToArray();
                    R("liveries reach every exterior paint renderer", paint != null && miss.Length == 0, miss.Length == 0 ? $"{lst.Count} renderers listed" : "missing: " + string.Join(", ", miss));
                }
                // ---- R2 rows (G0b defects 1-5, design 6.2 R4M)
                {
                    var rud = P("rudder"); var ln = rud != null ? (Transform)G(rud, "liftNormal") : null;
                    float fz = ln == null ? 0f : Vector3.Dot(inst.transform.InverseTransformDirection(ln.forward), Vector3.forward);
                    float xu = ln == null ? 0f : Mathf.Abs(Vector3.Dot(inst.transform.InverseTransformDirection(ln.right), Vector3.up));
                    R("R2 rudder lift frame: z forward, x along the vertical hinge (G0b 1: R1b had the air at alpha 90 deg = 1.36 m^2 of extra drag; A6M2Build frame)",
                        !RudderFrameFix || (fz > 0.999f && xu > 0.999f), ln == null ? "no liftNormal" : $"{ln.name}: forward.z {fz:F4}, |right.y| {xu:F4}");
                    var root = P("ME262");
                    float want = Parts().First(x => x.name == "ME262").dragArea + (R2DragFit ? ResidualDragArea : 0f);
                    R($"R2 drag fit: root dragArea {want:F2} (0.10 + residual {ResidualDragArea}; me262_parts_fm: ~826 km/h SL, ~900 at 6 km); other parts as the part table",
                        root != null && Near(root.dragArea, want, 1e-4f) && Parts().Where(x => x.name != "ME262").All(x => { var q = P(x.name); return q != null && Near(q.dragArea, x.dragArea, 1e-4f); }),
                        $"root {root?.dragArea:F3}");
                    var hls = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("flap_")).ToArray();
                    float wantA = R2TakeoffFlaps ? FlapDeployedAreaR2 : FlapDeployedArea;
                    R($"R2 flaps: 4 HighLiftDevices deployedArea {wantA} m^2 (G0b 4: stick lift-off 62 m/s; model ~57), down below {FlapSpeedDeployed} m/s only", hls.Length == 4 && hls.All(h => Near((float)G(h, "deployedArea"), wantA, 1e-4f)),
                        string.Join(", ", hls.Select(h => $"{h.name} {G(h, "deployedArea")}")));
                }
                {   // r2_a A1 (R2b): the AI landing pattern size; AIPilotLandingState aims at 3 x turningRadius along the glideslope
                    R($"R2b AI pattern: turningRadius {AiPatternRadiusUsed} (R3b {(R3bAiPattern ? "on" : "off")}; final aim point {3f * AiPatternRadiusUsed:F0} m out; A1 crashed off a 1.8 km final at R 600), cornerSpeed {AiCornerSpeed}, landingSpeed {AiLandingSpeed}, cruise {AiCruiseThrottle}",
                        prm != null && Near(prm.turningRadius, AiPatternRadiusUsed) && (!R3bAiPattern || Near(prm.turningRadius, AiTurningRadiusR3b)) && (!R2bAiPattern || prm.turningRadius >= 1200f) && Near(prm.cornerSpeed, AiCornerSpeed) && Near(prm.landingSpeed, AiLandingSpeed) && Near(prm.cruiseThrottle, AiCruiseThrottle),
                        prm == null ? "no parameters" : $"turningRadius {prm.turningRadius}, cornerSpeed {prm.cornerSpeed}, landingSpeed {prm.landingSpeed}, cruise {prm.cruiseThrottle}");
                }
                // ---- R2c rows (r2_b blocker 1: flaps-down pitch authority; r2_a W1 muzzle look / cases, W2 R4M pipper)
                {
                    var cen = PhysXPartCentroids(prefab).ToDictionary(c => c.part, c => c.com);
                    var bad = new List<string>(); var det = new List<string>();
                    foreach (var h in inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("flap_")))
                    {
                        var ap = h.GetComponent<AeroPart>(); var ln = ap != null ? (Transform)G(ap, "liftNormal") : null;
                        if (ap == null || ln == null || !cen.TryGetValue(ap.name, out var c0)) { bad.Add($"{h.name}: no part / lift frame / centroid"); continue; }
                        var col = (Vector3)G(ap, "centerOfLift");
                        var mps = (System.Collections.IEnumerable)G(h, "movingParts"); Vector3 dep = Vector3.zero;
                        foreach (var mp in mps) if ((Transform)G(mp, "transform") == ln) dep = (Vector3)G(mp, "anglesDeployed");
                        var restRot = ln.rotation;                                   // the lift frame rests at identity in its flap part (HighLiftDevice writes localEulerAngles)
                        var depRot = ln.parent.rotation * Quaternion.Euler(dep);
                        float zr = inst.transform.InverseTransformPoint(c0 + restRot * col).z, zd = inst.transform.InverseTransformPoint(c0 + depRot * col).z;
                        if (R2cFlapLift && (Mathf.Abs(zr - FlapLiftZ) > 0.03f || Mathf.Abs(zd - FlapLiftZ) > 0.05f)) bad.Add($"{h.name}: lift z rest {zr:F3} deployed {zd:F3}");
                        det.Add($"{h.name} z {zr:F3}/{zd:F3}");
                    }
                    R($"R2c flap lift points: each flap part's lift (PhysX centroid + centerOfLift, rest and deployed) at {FlapLiftMacFrac * 100:F0} % MAC z {FlapLiftZ:F3} +- 0.03 / 0.05 (r2_b: 70 % MAC, elevator held 2.8 deg flaps down; me262_parts_fm pitch model >= 9.6 deg)",
                        bad.Count == 0 && det.Count == 4, bad.Count == 0 ? string.Join(", ", det) : string.Join("; ", bad));
                    var els = inst.GetComponentsInChildren<ControlSurface>(true).Where(c => c.name.StartsWith("elevator_")).ToList();
                    R($"R2c elevator: both elevators pitchRange -{ElevThrowBuilt} (stock T/A-30 -30; R2b -25), 0.85 m^2 each", els.Count == 2 && els.All(c => Near((float)G(c, "pitchRange"), -ElevThrowBuilt, 1e-4f))
                        && els.All(c => Near((float)G(c.GetComponent<AeroPart>() ?? (AeroPart)G(c, "attachedSurface"), "wingArea"), 0.85f, 1e-4f)),
                        string.Join(", ", els.Select(c => $"{c.name} {G(c, "pitchRange")}")));
                    if (R2dElevatorArea)
                    {   // r2c_a blocker: the elevator's low-speed area follows the flap schedule (no torque needed)
                        var eh = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("elevator_")).ToList();
                        var fh = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(h => h.name.StartsWith("flap_")).ToList();
                        bool ok2 = eh.Count == 2 && fh.Count == 4 && eh.All(h => G(h, "aeroPart") is AeroPart a && a.gameObject == h.gameObject && Near((float)G(a, "wingArea"), ElevAreaBase, 1e-4f)
                            && Near((float)G(h, "deployedArea"), ElevDeployedAreaR2d, 1e-4f) && Near((float)G(h, "speedDeployed"), FlapSpeedDeployed) && Near((float)G(h, "speedRetracted"), FlapSpeedRetracted)
                            && (float)G(h, "alphaFactor") == 0f && ((System.Collections.ICollection)G(h, "movingParts")).Count == 0);
                        R($"R2d elevator low-speed area: a HighLiftDevice on each elevator AeroPart adds {ElevDeployedAreaR2d} m^2 ({ElevAreaBase} -> {ElevAreaBase + ElevDeployedAreaR2d}) on the flap schedule ({FlapSpeedDeployed} / {FlapSpeedRetracted} m/s), no moving parts; 4 flap devices unchanged",
                            ok2, string.Join(", ", eh.Select(h => $"{h.name} +{G(h, "deployedArea")} at {G(h, "speedDeployed")}/{G(h, "speedRetracted")}")) + $"; flaps {fh.Count}");
                    }
                }
                {   // r2_a W1: effect size against the stock 30 mm guns (flash 0.5-2 m, smoke 4-20 m per stock emitter, study\me262\r2c\stock_muzzle_fx.txt)
                    var bad = new List<string>(); var det = new List<string>();
                    Physics.SyncTransforms();
                    var cols = inst.GetComponentsInChildren<MeshCollider>(true).Where(c => c.enabled && c.convex && c.sharedMesh != null).ToList();
                    foreach (var g in inst.GetComponentsInChildren<Gun>(true))
                    {
                        var port = T(g.name.Replace("mk108_", "muzzle_")); var mp = (ParticleSystem[])G(g, "muzzleParticles");
                        if (!R2cMuzzle30) break;
                        if (port == null || mp == null || mp.Length != (R5r6dExtFlash ? 4 : 3)) { bad.Add($"{g.name}: {mp?.Length ?? 0} emitters (want flash, smoke, case{(R5r6dExtFlash ? ", outside flash" : "")})"); continue; }
                        float flashMax = 0f, smokeMax = 0f, life = 0f; int burst = 0; bool loop = false;
                        foreach (var q in mp)
                        {
                            if (q.name.EndsWith("_muzzleFlashX")) continue;        // r5r6d outside flash: own row
                            var m = q.main; var em = q.emission;
                            float sz = m.startSize3D ? Mathf.Max(m.startSizeX.constantMax, m.startSizeY.constantMax) : Mathf.Max(m.startSize.constantMax, m.startSize.constant);
                            int nb = 0; for (int i = 0; i < em.burstCount; i++) nb += (int)em.GetBurst(i).count.constantMax;
                            if (em.rateOverTime.constantMax > 0f || em.rateOverDistance.constantMax > 0f) loop = true;
                            if (q.name.EndsWith("_muzzleFlash")) { flashMax = sz; burst += nb; }
                            else if (q.name.EndsWith("_muzzleSmoke")) { smokeMax = sz; life = m.startLifetime.constantMax; burst += nb; }
                            else if (q.name.EndsWith("_ejection"))
                            {
                                var e = q.transform.position; bool inside = cols.Any(c => (c.ClosestPoint(e) - e).sqrMagnitude < 1e-8f);
                                var r = port.InverseTransformPoint(e);
                                if (inside || sz > 0.4f || r.y > -0.2f || q.subEmitters.enabled) bad.Add($"{g.name}: case chute {r.ToString("F2")} inside {inside} size {sz:F2}");
                            }
                        }
                        if (flashMax < (R4SmallFlash ? 0.3f : 0.5f) || flashMax > (R4SmallFlash ? 0.55f : 1.5f) || smokeMax < 2f || smokeMax > 5f || life > 1.5f || burst > 3 || loop)
                            bad.Add($"{g.name}: flash {flashMax:F2} m smoke {smokeMax:F2} m / {life:F1} s, {burst} particles per shot, loop {loop}");
                        det.Add($"{g.name} flash {flashMax:F1} smoke {smokeMax:F1}/{life:F1}s x{burst}");
                    }
                    R("R2c MK 108 effect size (30 mm look, r2_a W1: 57 mm 3 m flash x5 + 12 m smoke x8 for 5 s + 15/s loop): per shot flash 0.5-1.5 m (R4SmallFlash: <= 0.55 m), smoke 2-5 m for <= 1.5 s, <= 3 particles, no emission loop; " +
                      "case chute outside every collider of ours, below the bore, case size <= 0.4, no smoke-trail sub-emitter", !R2cMuzzle30 || (bad.Count == 0 && det.Count == 4),
                        bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
                if (R4MRockets)
                {   // r2_a W2: CalcAim uses Weapons[0]; with toe-in the two racks' rails cross on the centreline and the pattern centre meets the pipper there
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var set = wm?.hardpointSets?.FirstOrDefault(h => h.name == RocketSetName);
                    var hps = set?.hardpoints ?? new List<Hardpoint>();
                    var det = new List<string>(); bool ok = hps.Count == 2;
                    float[] conv = new float[2]; int k = 0;
                    foreach (var hp in hps)
                    {
                        var x = inst.transform.InverseTransformPoint(hp.transform.position).x; var f = inst.transform.InverseTransformDirection(hp.transform.forward);
                        float toe = Mathf.Atan2(f.x, f.z) * Mathf.Rad2Deg;
                        float elev = Mathf.Asin(Mathf.Clamp(f.y, -1f, 1f)) * Mathf.Rad2Deg;
                        ok &= Near(elev, R4MElevUsed, 0.02f) && (R2cR4MToe ? Near(Mathf.Abs(toe), R4MToeUsed, 0.01f) && Mathf.Sign(toe) == -Mathf.Sign(x) : Mathf.Abs(toe) < 0.01f);
                        if (k < 2) conv[k++] = Mathf.Abs(toe) > 1e-4f ? Mathf.Abs(x) / Mathf.Tan(Mathf.Abs(toe) * Mathf.Deg2Rad) : float.PositiveInfinity;
                        det.Add($"{hp.transform.name} x {x:F3} toe {toe:F3} elev {elev:F3}");
                    }
                    ok &= !R2cR4MToe || (Mathf.Abs(conv[0] - conv[1]) < 2f && conv[0] > 350f && conv[0] < (R4RocketAim ? 460f : 450f));
                    R($"R2c/R4 R4M harmonisation: both racks toed in {R4MToeUsed} deg and raised {R4MElevUsed} deg (R4RocketAim / R4bRocketSight, me262_r4m_aim fit), mirror-symmetric, rails cross the centreline 350-450 m ahead on the relative path (~600 m range at 120-210 m/s, me262_ports), so the pipper's rack and the pattern centre meet at 600 m",
                        ok, string.Join(", ", det) + $"; crossing {conv[0]:F0} / {conv[1]:F0} m");
                }
                {   // G0b 3: StatusDisplay.Initialize subscribes IReportDamage found ON a UnitPart object (aircraft.partLookup); mirror that lookup here
                    var heard = new List<string>();
                    foreach (var up in inst.GetComponentsInChildren<UnitPart>(true))
                        if (up.TryGetComponent<IReportDamage>(out var rep) && rep is Turbojet tjr) heard.Add($"{up.name}:{(string)G(tjr, "failureMessage")}");
                    var ps = inst.GetComponentInChildren<PowerSupply>(true); var ck = inst.GetComponentInChildren<global::Cockpit>(true);
                    var srcs = ((GameObject[])G(ps, "powerSources")).Concat((GameObject[])G(ck, "engineSources")).ToList();
                    bool engOk = srcs.Count == 4 && srcs.All(g => g != null && g.GetComponent<IEngine>() != null);
                    R("R2 engine failure report: each Turbojet sits on its nacelle UnitPart, so the StatusDisplay hears LEFT / RIGHT ENGINE FAILURE (G0b 3); PowerSupply + Cockpit engine sources resolve IEngine",
                        !EngineOnNacelle || (heard.Count == 2 && heard.Contains("nacelle_L:" + FailLeft) && heard.Contains("nacelle_R:" + FailRight) && engOk),
                        $"heard [{string.Join(", ", heard)}], engine sources {srcs.Count(g => g != null && g.GetComponent<IEngine>() != null)}/{srcs.Count}");
                }
                {   // G0b 5: muzzle flash ahead of the port, case ejector below / behind it
                    var bad = new List<string>(); var det = new List<string>();
                    foreach (var g in inst.GetComponentsInChildren<Gun>(true))
                    {
                        var port = T(g.name.Replace("mk108_", "muzzle_")); var mp = (ParticleSystem[])G(g, "muzzleParticles");
                        if (port == null || mp == null || mp.Length != (R2cMuzzle30 ? 3 : 4) + (R5r6dExtFlash ? 1 : 0)) { bad.Add($"{g.name}: {mp?.Length ?? 0} muzzle particles"); continue; }
                        var rel = mp.Select(q => port.InverseTransformPoint(q.transform.position)).ToList();
                        float ahead = rel.Max(r => r.z); var ej = rel.OrderBy(r => r.z).First();
                        if (MuzzleFxStockPose && (ahead < (R2cMuzzle30 ? (R4SmallFlash ? Mk108FlashAheadR4 : Mk108FlashAhead) - 0.01f : 0.5f) || ej.z > -1.0f || ej.y > -0.2f)) bad.Add($"{g.name}: front {ahead:F2} ejector {ej.ToString("F2")}");
                        det.Add($"{g.name} front {ahead:F2} m, ejector {ej.ToString("F2")}");
                    }
                    R("R2 MK 108 muzzle fx: the stock emitters keep their pose to the muzzle (flash ahead of the port: R2 >= 0.5 m, R2c 30 mm look >= 0.30 m), the case ejector sits under the nose (G0b 5)", bad.Count == 0,
                        bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
                if (R4MRockets)
                {
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var set = wm?.hardpointSets?.FirstOrDefault(h => h.name == RocketSetName);
                    var mnt = set?.weaponOptions?.FirstOrDefault(o => o != null);
                    var info = mnt?.info;
                    {
                        var bad = new List<string>();
                        if (info == null || info.name != "ME262_r4m_info") bad.Add($"info {info?.name}");
                        else
                        {
                            if (!(info.boresight && info.missile && !info.gun && !info.laserGuided && !info.bomb)) bad.Add("flags");
                            if (!Near(info.fireInterval, R4MFireInterval, 1e-4f) || info.fireInterval <= 0f) bad.Add($"fireInterval {info.fireInterval}");
                            if (!Near(info.muzzleVelocity, R4MV0Used) || !Near(info.dragCoef, R4MDragUsed, 1e-4f) || !Near(info.gravMult, R4MGravUsed, 1e-4f)) bad.Add("ballistics");
                            if (!Near(info.pK, R4MPK, 1e-4f) || info.blastDamage >= 500f) bad.Add($"pK {info.pK} blast {info.blastDamage}");
                            var tr = info.targetRequirements;
                            if (!Near(tr.minRange, R4MMinRange) || !Near(tr.maxRange, R4MMaxRange) || !Near(tr.maxAltitude, R4MMaxAltitude) || !Near(tr.maxSpeed, R4MMaxSpeedUsed) || !Near(info.effectiveness.antiAir, R4MAntiAirUsed) || !Near(tr.minAlignment, R4MMinAlignment)) bad.Add("targetRequirements");
                            if (info.weaponIcon == null || !info.weaponIcon.name.StartsWith("me262_icon_r4m")) bad.Add($"icon {info.weaponIcon?.name}");
                            if (info.weaponPrefab == null || info.weaponPrefab.GetComponent<Missile>() == null) bad.Add("weaponPrefab");
                        }
                        int salvoFighter = Mathf.Max(Mathf.FloorToInt(1.0f / Mathf.Max(R4MPK, 0.01f)), 1), salvoHeavy = Mathf.Max(Mathf.FloorToInt(1.5f / Mathf.Max(R4MPK, 0.01f)), 1);
                        if (salvoFighter < 1 || salvoFighter > 3) bad.Add($"AI salvo vs fighters {salvoFighter}");
                        R($"R4M info: boresight + missile (not gun / laser / bomb), fireInterval {R4MFireInterval}, v0 {R4MV0Used} / drag {R4MDragUsed} / grav {R4MGravUsed} (R0 port; R4RocketAim fit), pK {R4MPK} -> AI salvo {salvoFighter} at fighters / {salvoHeavy} at heavies, " +
                          $"blastDamage < 500 (not interceptable), range {R4MMinRange}-{R4MMaxRange}, maxAltitude {R4MMaxAltitude}, maxSpeed {R4MMaxSpeedUsed}, antiAir {R4MAntiAirUsed} (R4bAiGuns: below the MK 108's 0.9; R4AiRockets: > 1.8 x), minAlignment {R4MMinAlignment}, own icon", bad.Count == 0,
                            bad.Count == 0 ? $"{info.weaponName}, prefab {info.weaponPrefab.name}" : string.Join("; ", bad));
                    }
                    {
                        var bad = new List<string>();
                        var rp = info?.weaponPrefab;
                        var mis = rp?.GetComponent<Missile>();
                        if (mis == null) bad.Add("no rocket prefab");
                        else
                        {
                            var so = new SerializedObject(mis);
                            float F(string n) => so.FindProperty(n).floatValue;
                            if (!Near(F("mass"), R4MMass, 1e-4f) || !Near(F("torque"), 0f) || !Near(F("finArea"), R4MFinArea, 1e-5f) || !Near(F("blastYield"), R4MYield, 1e-4f)) bad.Add($"mass {F("mass")} torque {F("torque")} fin {F("finArea")} yield {F("blastYield")}");
                            if (so.FindProperty("motors").arraySize != 1 || !Near(F("motors.Array.data[0].thrust"), R4MThrust) || !Near(F("motors.Array.data[0].burnTime"), R4MBurn, 1e-4f) || !Near(F("motors.Array.data[0].fuelMass"), R4MFuel, 1e-4f)) bad.Add("motor");
                            var lc = so.FindProperty("liftCurve").animationCurveValue;
                            if (lc == null || lc.keys.Any(k => Mathf.Abs(k.value) > 1e-6f)) bad.Add("lift curve not flat");
                            var sk = rp.GetComponent<MissileSeeker>();
                            if (sk == null || sk.triggerMissileWarning || !Near((float)G(sk, "selfDestructAtSpeed"), R4MSelfDestructSpeed) || !Near((float)G(sk, "guidanceDelay"), R4MGuidanceDelay)) bad.Add("seeker");
                            if (rp.GetComponent<Mirage.NetworkIdentity>() == null || rp.GetComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>() == null || rp.GetComponent<Rigidbody>() == null) bad.Add("network / rigidbody");
                            if (mis.definition == null || mis.definition.jsonKey != "ME262_r4m" || mis.definition.unitPrefab != rp) bad.Add($"definition {mis.definition?.jsonKey}");
                            var b = rp.GetComponent<MeshFilter>()?.sharedMesh?.bounds;
                            if (b == null || !Near(b.Value.size.z, R4MLength + 0.01f, 0.03f) || b.Value.center.magnitude > 0.05f) bad.Add($"mesh bounds {b?.size}");
                            int stale = 0;
                            foreach (var c in rp.GetComponentsInChildren<Component>(true))
                            {
                                if (c == null) continue;
                                var it = new SerializedObject(c).GetIterator(); bool en = true;
                                while (it.Next(en)) { en = true; if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue != null && AssetDatabase.GetAssetPath(it.objectReferenceValue).Contains("/Rocket1_PLACEHOLDER")) stale++; }
                            }
                            if (stale > 0) bad.Add($"{stale} refs into the stock Rocket1 prefab");
                        }
                        R($"R4M rocket prefab: {R4MMass} kg, motor {R4MThrust} N x {R4MBurn} s ({R4MFuel} kg), torque 0, flat lift curve (unguided), seeker kept (20 m tangibility) with no missile warning, " +
                          $"self-destruct below {R4MSelfDestructSpeed} m/s, NetworkIdentity + MissileNetworkTransform, definition ME262_r4m, pivot at the body centre, no ref into the stock prefab",
                            bad.Count == 0, bad.Count == 0 ? $"{rp.name}: {rp.GetComponentsInChildren<Component>(true).Length} components" : string.Join("; ", bad));
                    }
                    {
                        var bad = new List<string>();
                        if (set == null || set.hardpoints.Count != 2 || set.hardpoints.Any(h => h.part == null || !h.part.name.StartsWith("wing_outer_"))) bad.Add("set / hardpoints");
                        if (mnt == null || mnt.ammo != R4MPerRack || !Near(mnt.mass, R4MRackMass) || !Near(mnt.drag, R4MRackDrag, 1e-4f) || !Near(mnt.emptyDrag, R4MRackEmptyDrag, 1e-4f) || !mnt.GearSafety || !mnt.GroundSafety || mnt.GunAmmo)
                            bad.Add($"mount {mnt?.name} ammo {mnt?.ammo} mass {mnt?.mass} drag {mnt?.drag}/{mnt?.emptyDrag} gear {mnt?.GearSafety} ground {mnt?.GroundSafety}");
                        var mms = mnt?.prefab != null ? mnt.prefab.GetComponentsInChildren<MountedMissile>(true) : new MountedMissile[0];
                        if (mms.Length != R4MPerRack || mms.Any(m => m.info != r4mInfoCheck(mnt) || Quaternion.Angle(m.transform.localRotation, Quaternion.identity) > 0.01f)) bad.Add($"{mms.Length} MountedMissiles / info / toe");
                        float sx = mms.Sum(m => m.transform.localPosition.x);
                        if (Mathf.Abs(sx) > 1e-3f) bad.Add($"rails not mirror-symmetric (sum x {sx:F4})");
                        var lo = prm?.StandardLoadouts?.FirstOrDefault();
                        int ri = wm == null ? -1 : Array.IndexOf(wm.hardpointSets, set);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                        if (lo == null || lo.Name != "Guns + R4M" || ri < 0 || Port035.W(lo.loadout)[ri] != mnt || Port035.PlayerDefault(prm) == null || Port035.W(Port035.PlayerDefault(prm))[ri] != mnt || prm.StandardLoadouts.Length != StdLoadoutCount) bad.Add("loadouts");
#else
                        if (lo == null || lo.Name != "Guns + R4M" || ri < 0 || lo.loadout.weapons[ri] != mnt || prm.loadouts.Count < 2 || prm.loadouts[1].weapons[ri] != mnt || prm.StandardLoadouts.Length != StdLoadoutCount) bad.Add("loadouts");
#endif
                        R($"R4M racks: set '{RocketSetName}' on wing_outer_L / R, mount ME262_r4m_x12 ({R4MPerRack} rounds, {R4MRackMass} kg, drag {R4MRackDrag} / empty {R4MRackEmptyDrag}, Gear + Ground safety), " +
                          $"{R4MPerRack} MountedMissiles, toe 0, mirror-symmetric rails; loadouts[1] + StandardLoadouts[0] = Guns + R4M, [1] = Guns", bad.Count == 0,
                            bad.Count == 0 ? $"rails x {mms.Min(m => m.transform.localPosition.x):F3}..{mms.Max(m => m.transform.localPosition.x):F3}" : string.Join("; ", bad));
                    }
                    {   // every rocket path clears our own airframe: line-cast 40 m forward from each rail at both hardpoints
                        Physics.SyncTransforms();
                        var cols = inst.GetComponentsInChildren<Collider>(true).Where(c => c.enabled).ToList();
                        var hits = new List<string>(); int n = 0;
                        var mms = mnt?.prefab != null ? mnt.prefab.GetComponentsInChildren<MountedMissile>(true) : new MountedMissile[0];
                        foreach (var hp in set?.hardpoints ?? new List<Hardpoint>())
                            foreach (var m in mms)
                            {
                                var o = hp.transform.TransformPoint(m.transform.localPosition); n++;
                                foreach (var c in cols) if (c.Raycast(new Ray(o, hp.transform.forward), out var hit, 40f)) hits.Add($"{hp.transform.name}/{m.name} -> {c.name} at {hit.distance:F2} m");
                                if (cols.Any(c => (c.ClosestPoint(o) - o).sqrMagnitude < 1e-8f)) hits.Add($"{hp.transform.name}/{m.name} starts inside");
                            }
                        R("R4M rocket paths: 40 m forward from all 24 rails clear every collider of ours (nacelles, wing, flaps)", n == 2 * R4MPerRack && hits.Count == 0, hits.Count == 0 ? $"{n} rails clear" : string.Join("; ", hits.Take(6)));
                    }
                    {
                        var mk = inst.GetComponentsInChildren<Gun>(true).FirstOrDefault()?.info;
                        R("MK 108 own HUD icon (me262_icon_mk108)", mk != null && mk.weaponIcon != null && mk.weaponIcon.name.StartsWith("me262_icon_mk108"), mk?.weaponIcon?.name ?? "none");
                    }
                }
                // ---- R3 rows (design 14 R3: panel maps, gear doors, detail materials; carry-over a: no stretched muzzle fx)
                {
                    var paint = inst.GetComponentsInChildren<MeshRenderer>(true).Select(r => r.sharedMaterials.FirstOrDefault()).FirstOrDefault(m => m != null && m.name == "ME262_paint");
                    var nT = paint?.GetTexture("_Normal"); var aoT = paint?.GetTexture("_AO");
                    bool ok = paint != null && nT != null && aoT != null;
                    string det = $"normal {nT?.name ?? "none"} {nT?.width}x{nT?.height}, AO {aoT?.name ?? "none"} {aoT?.width}x{aoT?.height}";
                    if (R3PanelMaps) ok &= nT.width == 2048 && aoT.width == 2048 && File.Exists(Path.Combine(RepoTextures, "me262_skin_lines.png"))
                        && ((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(nT))).textureType == TextureImporterType.NormalMap
                        && !((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(aoT))).sRGBTexture;
                    R("R3 panel maps: the paint material carries the baked 2048 tangent normal (NormalMap import) and linear AO from bake_me262_maps.py (lines in the placeholder base colour)", !R3PanelMaps || ok, det);
                }
                {
                    var bad = new List<string>(); int n = 0;
                    var used = new HashSet<string>(inst.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name));
                    foreach (var k in R3PlainExtra) if (!used.Contains("ME262_" + k)) bad.Add(k + " unused");
                    foreach (var lg in inst.GetComponentsInChildren<LandingGear>(true))
                    {
                        var ds = (List<LandingGear.GearDoor>)G(lg, "gearDoors") ?? new List<LandingGear.GearDoor>();
                        int want = lg.name.StartsWith("gear_nose") ? NoseDoorNames().Length : 1; n += ds.Count;
                        if (ds.Count != want) bad.Add($"{lg.name}: {ds.Count} doors (want {want})");
                        foreach (var d in ds)
                        {
                            if (d.transform == null) { bad.Add($"{lg.name}: door without transform"); continue; }
                            var dn = d.transform.name.Replace("_hingeB", "");
                            if (d.closedAngle != Vector3.zero || Mathf.Abs(d.openAngle.z) < 80f || Mathf.Abs(d.openAngle.z) > 100f || d.openAngle.x != 0f || d.openAngle.y != 0f) bad.Add($"{dn}: angles {d.closedAngle} -> {d.openAngle}");
                            var le = d.transform.localEulerAngles;
                            if (Mathf.Abs(Mathf.DeltaAngle(le.z, d.openAngle.z)) > 0.5f || Mathf.Abs(Mathf.DeltaAngle(le.x, 0f)) > 0.5f || Mathf.Abs(Mathf.DeltaAngle(le.y, 0f)) > 0.5f)
                                bad.Add($"{dn}: prefab not open (gear-down rest) {d.transform.localEulerAngles}");
                            if (d.transform.GetComponentsInChildren<Collider>(true).Any(c => c.enabled)) bad.Add($"{dn}: has a collider");
                            if (doorPoses.TryGetValue(dn, out var dp) && dp.openC.y > dp.closedC.y - 0.05f) bad.Add($"{dn}: open centre not below closed ({dp.openC.y:F3} vs {dp.closedC.y:F3})");
                        }
                    }
                    R("R3 gear doors + detail materials: main legs 1 door, nose leg the contract's nose doors (R3a: 1), closed = euler 0 (stock retract end), open 80-100 deg about local Z only, prefab open at the gear-down rest, open centre >= 5 cm lower, no collider; heat / lens slots in use",
                        !R3GearDoors || (bad.Count == 0 && n == 2 + NoseDoorNames().Length && NoseDoorNames().Length == (R3aArt ? 1 : 2)), bad.Count == 0 ? $"{n} doors; {string.Join(", ", doorPoses.Select(kv => $"{kv.Key} {kv.Value.open:F0}"))}" : string.Join("; ", bad.Take(8)));
                }
                {
                    var bad = new List<string>(); int n = 0;
                    foreach (var g in inst.GetComponentsInChildren<Gun>(true))
                        foreach (var q in (ParticleSystem[])G(g, "muzzleParticles") ?? new ParticleSystem[0])
                        {
                            if (q == null || q.name.EndsWith("_ejection")) continue;
                            var pr = q.GetComponent<ParticleSystemRenderer>(); n++;
                            if (pr.renderMode == ParticleSystemRenderMode.Stretch || pr.velocityScale != 0f || pr.cameraVelocityScale != 0f || q.lights.enabled)
                                bad.Add($"{q.name}: {pr.renderMode} v{pr.velocityScale} cam{pr.cameraVelocityScale} lights {q.lights.enabled}");
                            if ((R3MuzzleSmokeLocal || R3bSmokeLocal) && q.name.EndsWith("_muzzleSmoke") && q.main.simulationSpace != ParticleSystemSimulationSpace.Local)
                                bad.Add($"{q.name}: smoke space {q.main.simulationSpace} (R3b wants Local)");
                            if ((q.name.EndsWith("_muzzleFlash") || q.name.EndsWith("_muzzleFlashX")) && q.main.simulationSpace != ParticleSystemSimulationSpace.Local)
                                bad.Add($"{q.name}: flash space {q.main.simulationSpace} (Local expected)");
                        }
                    R("R3 MK 108 muzzle fx not stretched (carry-over a, cockpit glow): flash + smoke of all four guns plain Billboard, velocity / camera-velocity scale 0, no Light module (57 mm source: Stretched, velocityScale 0.1); R3b: flash and smoke simulate in Local space (r3_a: world smoke fell back beside the cockpit)",
                        !R3MuzzleBillboard || (bad.Count == 0 && n == (R5r6dExtFlash ? 12 : 8)), bad.Count == 0 ? $"{n} emitters billboard{(R3MuzzleSmokeLocal || R3bSmokeLocal ? ", flash + smoke Local (R3b)" : "")}" : string.Join("; ", bad.Take(6)));
                }
                // ---- R4 rows (design 5 cockpit, 3.2 slats, carry-overs a-c)
                if (R4Cockpit)
                {
                    var ckc = inst.GetComponentInChildren<global::Cockpit>(true);
                    var allM = inst.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m != null).Distinct().ToDictionary(m => m.name, m => m);
                    Material MM(string k) => allM.TryGetValue("ME262_" + k, out var m) ? m : null;
                    var cockR = ((Renderer[])G(ac, "cockpitRenderers")) ?? new Renderer[0];
                    var want = ((Newtonsoft.Json.Linq.JArray)contract["r4"]["cockpit"]).Select(x => (string)x).ToList();
                    want = Cockpit2.WantCopies(contract, want); Cockpit2.PaintSlots(contract, allM, mats); Cockpit2.Check(contract, inst, cockR, ((Renderer[])G(ac, "exteriorRenderers")) ?? new Renderer[0], inst.GetComponentsInChildren<AeroPart>(true).Select(p => (IList)G(G(p, "damageMaterial"), "renderers")).ToList(), R);   // [ck2 2026-12-24]
                    var missing = want.Where(n => T(n) == null).ToList();
                    var noCopy = want.Where(n => T(n) != null && T(n).GetComponent<MeshRenderer>() != null && !cockR.Any(r => r != null && r.name == n + "_int" && r.gameObject.layer == 3)).ToList();
                    bool noModern = T("EjectionSeat") == null && !inst.GetComponentsInChildren<Transform>(true).Any(t => t.name.ToLowerInvariant().Contains("pedal") || t.name.ToLowerInvariant().Contains("mfd"));
                    var js = ckc != null ? (IList)G(ckc, "joysticks") : null; var th = ckc != null ? (IList)G(ckc, "throttles") : null;
                    var jsT = js != null && js.Count == 1 ? (Transform)G(js[0], "transform") : null; var thT = th != null && th.Count == 1 ? (Transform)G(th[0], "transform") : null;
                    var baseT = T("ck_stick_base");
                    bool stickOk = jsT != null && T("ck_stick") != null && T("ck_stick").IsChildOf(jsT) && baseT != null && !baseT.IsChildOf(jsT) && Near((float)G(js[0], "range"), 14f);
                    bool throtOk = thT != null && T("ck_throttles") != null && T("ck_throttles").IsChildOf(thT) && Near((float)G(th[0], "range"), 40f);
                    R("R4 period cockpit (design 5): every contract r4.cockpit object present with a cockpit-layer copy; one Joystick on ck_stick (range 14) whose fixed base is NOT under the drive; one Throttle on the twin levers (range 40); no ejection seat, pedals or MFD",
                        missing.Count == 0 && noCopy.Count == 0 && noModern && stickOk && throtOk,
                        $"{want.Count} objects, missing [{string.Join(", ", missing.Take(5))}], no copy [{string.Join(", ", noCopy.Take(5))}], stick {stickOk}, throttles {throtOk}, no modern {noModern}");
                    var eyeT = T("pilot_eye");
                    var needles = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("gauge_") && !t.name.StartsWith("gauge_lamp_") && !t.name.EndsWith("_int")).ToList();
                    var badAxis = needles.Where(t => eyeT == null || Vector3.Dot(t.right, (eyeT.position - t.position).normalized) < 0.5f).Select(t => t.name).ToList();
                    var lamps = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("gauge_lamp_") && t.name.EndsWith("_on")).ToList();
                    R($"R4 dials: {(R4aArt ? 23 : 21)} movers whose local +X points at the eye (the plugin turns + angle = clockwise as seen by the pilot), 6 gear lamps dark (scale 0) at spawn, dial atlas on UV0",
                        needles.Count == (R4aArt ? 23 : 21) && badAxis.Count == 0 && lamps.Count == 6 && lamps.All(t => t.localScale == Vector3.zero) && MM("gauges") != null && MM("gauges").GetTexture("_BaseMap") != null,
                        $"movers {needles.Count}, axis off [{string.Join(", ", badAxis.Take(5))}], lamps {lamps.Count} dark {lamps.Count(t => t.localScale == Vector3.zero)}");
                    var tacR = ckc != null ? (Renderer)G(ckc, "tacScreenRender") : null;
                    bool tacOk = tacR != null && tacR.name == "tac_screen_quad" && tacR.gameObject.layer == 3 && cockR.Contains(tacR) && (Renderer)G(ac.targetCam, "targetScreenRenderer") == tacR
                        && tacR.sharedMaterials.Length == 2 && AssetDatabase.GetAssetPath(tacR.sharedMaterials[0]).Contains("tacScreenDisplay")
                        && eyeT != null && Vector3.Dot(-tacR.transform.forward, (eyeT.position - tacR.transform.position).normalized) > 0.95f;
                    tacOk = Cockpit2.TacOk(contract, tacOk, tacR, (Renderer)G(ac.targetCam, "targetScreenRenderer"), tacR != null && cockR.Contains(tacR));   // [ck2 2026-12-24]
                    R("R4 tac screen: tac_screen_quad (map + the three stock pages + black backing) = Cockpit.tacScreenRender = TargetCam.targetScreenRenderer, stock tacScreenDisplay, cockpit layer, faces the eye", tacOk, tacR != null ? $"{tacR.name} layer {tacR.gameObject.layer}" : "none");
                    var glassM = new[] { "revi_glass", "armour_glass" }.Select(MM).ToList();
                    var emiM = new[] { "reticle", "lamp_red_on", "lamp_green_on" }.Select(MM).ToList();
                    R("R4 materials: Revi combiner and armoured glass transparent (alpha <= 0.2, queue >= 3000), reticle and lamps emissive, RLM 66 grey / black / aluminium / leather slots",
                        glassM.All(m => m != null && m.GetColor("_BaseColor").a <= 0.2f && m.renderQueue >= 3000) && emiM.All(m => m != null && m.IsKeywordEnabled("_EMISSION"))
                        && new[] { "ck_grey", "ck_black", "ck_alu", "ck_leather", "lamp_red_knob" }.Concat(R4aArt ? new[] { "ck_yellow", "ck_blue", "ck_red" } : new string[0]).All(k => MM(k) != null),
                        string.Join(", ", glassM.Select(m => m == null ? "null" : $"{m.name} a {m.GetColor("_BaseColor").a:F2} q {m.renderQueue}")));
                }
                if (R4Slats)
                {
                    var hl = inst.GetComponentsInChildren<HighLiftDevice>(true).Where(x => x.transform.name.StartsWith("slats_")).ToList();
                    var det = new List<string>(); bool ok = hl.Count == 4;
                    int nMp = 0;
                    foreach (var h in hl)
                    {
                        ok &= Near((float)G(h, "deployedArea"), 0f) && Near((float)G(h, "speedDeployed"), SlatSpeedDeployed) && Near((float)G(h, "speedRetracted"), SlatSpeedRetracted)
                            && Near((float)G(h, "alphaMin"), SlatAlphaMin) && Near((float)G(h, "alphaFactor"), SlatAlphaFactor) && Quaternion.Angle(h.transform.rotation, inst.transform.rotation) < 0.1f;
                        foreach (var mp in (IList)G(h, "movingParts"))
                        {
                            nMp++;
                            var t = (Transform)G(mp, "transform");
                            Vector3 p0 = (Vector3)G(mp, "positionRetracted"), p1 = (Vector3)G(mp, "positionDeployed"), e0 = (Vector3)G(mp, "anglesRetracted"), e1 = (Vector3)G(mp, "anglesDeployed");
                            var d = inst.transform.InverseTransformVector(t.parent.TransformVector(p1 - p0));
                            var q0 = t.parent.rotation * Quaternion.Euler(e0); var q1 = t.parent.rotation * Quaternion.Euler(e1);
                            float ang = Quaternion.Angle(q0, q1);
                            bool nose = Vector3.Dot(q1 * Quaternion.Inverse(q0) * inst.transform.forward, inst.transform.up) < 0f;
                            bool m = (bool)G(mp, "move") && (bool)G(mp, "rotate") && t.name.StartsWith("slat_") && d.z > 0.09f && d.z < 0.13f && d.y < 0f && Mathf.Abs(d.x) < 0.01f && ang > 4f && ang < 8f && nose
                                && (t.localPosition - p0).sqrMagnitude < 1e-8f;
                            ok &= m;
                            det.Add($"{t.name} d {d.ToString("F3")} {ang:F1} deg{(m ? "" : " BAD")}");
                        }
                    }
                    ok &= nMp == 6;
                    R($"R4 slats: 4 stock HighLiftDevices (one per wing part, aircraft-aligned frame for the alpha), 6 moving slats, out below {SlatSpeedDeployed} m/s / in above {SlatSpeedRetracted} or alpha > {SlatAlphaMin} deg, deployedArea 0; each slat ~0.11 m forward, down, 6 deg nose down, prefab at the retracted pose",
                        ok, string.Join("; ", det));
                }
                {
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var r4 = wm?.hardpointSets?.FirstOrDefault(h => h.name == RocketSetName)?.weaponOptions?.FirstOrDefault(o => o != null)?.info;
                    var mk = inst.GetComponentsInChildren<Gun>(true).FirstOrDefault()?.info;
                    bool ok = r4 != null && mk != null && (R4bAiGuns ? r4.effectiveness.antiAir < mk.effectiveness.antiAir && r4.effectiveness.antiAir > r4.effectiveness.antiSurface
                        : (!R4AiRockets || (r4.effectiveness.antiAir * 0.5f > mk.effectiveness.antiAir && Near(r4.targetRequirements.maxSpeed, R4MMaxSpeedR4))));
                    R(R4bAiGuns ? "R4b AI guns (r4_a blocker 2): R4M antiAir below the MK 108's, so the guns win CombatAI.ChooseHQTarget at every range and the AI takes the rockets only with empty guns; still above its antiSurface (HUD air icon)"
                                : "R4 AI rockets (carry-over c): R4M antiAir > 1.8 x the MK 108's (CombatAI.ChooseHQTarget: first station wins ties, score halved beyond 1.2 x maxRange) and targetRequirements.maxSpeed 170 m/s (fast fighters rejected)",
                        ok, $"R4M antiAir {r4?.effectiveness.antiAir} maxSpeed {r4?.targetRequirements.maxSpeed}, MK 108 antiAir {mk?.effectiveness.antiAir}");
                }
                if (R4bReviEye && R4Cockpit)
                {   // R4b blocker 3: reticle centre on the eye's forward line; the MK 108 and R4M boresights (mean weapon forward, HUDBoresightState) on the same line
                    var vp = ac.cockpitViewPoint;
                    var rr = inst.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "ck_revi_reticle");
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    float retDeg = 99f, mkDeg = 99f, r4Deg = 99f;
                    if (vp != null && rr != null)
                    {
                        var d = inst.transform.InverseTransformDirection(rr.bounds.center - vp.position);
                        retDeg = Vector3.Angle(d, Vector3.forward);
                    }
                    var guns = inst.GetComponentsInChildren<Gun>(true).ToList();
                    if (guns.Count > 0) mkDeg = Vector3.Angle(inst.transform.InverseTransformDirection(guns.Aggregate(Vector3.zero, (acc, g) => acc + g.transform.forward)), Vector3.forward);
                    var r4set = wm?.hardpointSets?.FirstOrDefault(h => h.name == RocketSetName);
                    if (r4set != null) r4Deg = Vector3.Angle(inst.transform.InverseTransformDirection(r4set.hardpoints.Aggregate(Vector3.zero, (acc, h) => acc + h.transform.forward)), Vector3.forward);
                    R("R4b Revi eye (r4_a blocker 3): the reticle centre lies on the cockpit eye's forward line (<= 0.05 deg), and the MK 108 and R4M boresights (mean weapon forward) are the aircraft forward (<= 0.05 deg): the Revi shows where the guns and rockets point",
                        retDeg <= 0.05f && mkDeg <= 0.05f && (!R4MRockets || r4Deg <= 0.05f),
                        $"reticle {retDeg:F3} deg off the eye line, MK 108 bore {mkDeg:F3} deg, R4M bore {r4Deg:F3} deg, eye {(vp != null ? inst.transform.InverseTransformPoint(vp.position).ToString("F4") : "none")}");
                }
                // ---- r5r6d rows (user review 1 + r5r6_c checker blockers)
                if (R5r6dPilotSeat)
                {   // U1: the pilot in his seat on the centreline (design rule C8), clear of every exterior shell; the R4b pose (+74 mm) as the failure path
                    var vp = ac.cockpitViewPoint;
                    var seatR = inst.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "ck_seat");
                    float eyeX = vp != null ? inst.transform.InverseTransformPoint(vp.position).x : 99f;
                    float seatX = seatR != null ? inst.transform.InverseTransformPoint(seatR.bounds.center).x : 99f;
                    var pc = PilotClearance(inst, Vector3.zero, out var pcd, out float figX, out var span, out int miss);
                    var pb = PilotClearance(inst, new Vector3(R4bEyeShiftX, 0f, 0f), out var pbd, out _);
                    var pt = PilotClearance(inst, Vector3.zero, true, out var ptd, out _, out _, out _);
                    bool human = span.x > 0.30f && span.y > 0.60f;   // a real figure (the first r5r6d build baked a few-mm blob and passed on 0 hits)
                    var rr = inst.GetComponentsInChildren<MeshRenderer>(true).FirstOrDefault(r => r.name == "ck_revi_reticle");
                    float retDeg = vp != null && rr != null ? Vector3.Angle(inst.transform.InverseTransformDirection(rr.bounds.center - vp.position), Vector3.forward) : 99f;
                    R($"r5r6d pilot in his seat (user review 1, design C8): cockpit eye, pilot figure and seat on the centreline (|x| <= 2 mm); the skinned pilot figure (body from {PilotClearBelowEye:F2} m under the eye up) clears every exterior shell (fuselage skin, canopy frames, glass; hood closed) by >= {PilotClearMin * 1000:F0} mm on horizontal rays from the aircraft axis, both sides; the R4b pose (+{R4bEyeShiftX * 1000:F0} mm) must FAIL the same test (proves the test sees the user's clip); the figure must be human-sized and every ray must meet a shell; the Revi reticle is visual only (its angle off the eye line is reported, not judged)",
                        !R4bReviEye && Mathf.Abs(eyeX) <= 0.002f && Mathf.Abs(seatX) <= 0.002f && Mathf.Abs(figX) <= 0.002f && human && miss == 0 && pc >= PilotClearMin && pb < PilotClearMin,
                        $"eye x {eyeX * 1000:F1} mm, figure x {figX * 1000:F1} mm, seat x {seatX * 1000:F1} mm; centred: {pcd} | R4b pose: {pbd} | NOT JUDGED, centred with the cockpit tub (rest pose; live probe P-U1): {pt * 1000:F1} mm: {ptd}; reticle {retDeg:F2} deg off the eye line");
                }
                if (R5r6dGlassUV)
                {   // U2: every glass vertex samples one texel of the stock glass sheet (the released A6M2 and its twin value), on the exterior and the cockpit copies
                    var bad = new List<string>(); int nm = 0, nv = 0;
                    foreach (var r in inst.GetComponentsInChildren<MeshRenderer>(true))
                    {
                        var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                        var ms = r.sharedMaterials; var m = mf.sharedMesh;
                        for (int k = 0; k < ms.Length && k < m.subMeshCount; k++)
                        {
                            if (ms[k] != mats["glass"] && ms[k] != mats["glass_ck"]) continue;
                            nm++; var uv = new List<Vector2>(); m.GetUVs(0, uv);
                            foreach (var i in m.GetIndices(k)) { nv++; if (i >= uv.Count || uv[i].sqrMagnitude > 1e-10f) { bad.Add($"{r.name} sub {k}"); break; } }
                        }
                    }
                    if (Cockpit2.On(contract)) nm++;   // two ckcanopy pieces in place of the three canopy copies   // [ck2 2026-12-24]
                    R("r5r6d canopy glass UV (user review 1 'the glass looks broken'): every glass vertex (exterior + cockpit copies) has UV0 (0, 0) = one texel of the stock glass sheet, as the released A6M2 and its twin (the model's per-face 0..1 squares drew the whole pane sheet on each face)",
                        bad.Count == 0 && nm >= 6, bad.Count == 0 ? $"{nm} glass submeshes, {nv} indices; build: {string.Join(" | ", glassUvLog)}" : string.Join("; ", bad.Take(6)));
                }
                if (R5r6dExtFlash)
                {   // MK: outside flash on the exterior renderer list only; the small R4 flash stays off that list (the pilot still sees his own flash)
                    var ext = ((Renderer[])G(ac, "exteriorRenderers")).Where(r => r != null).ToList();
                    var ckl = ((Renderer[])G(ac, "cockpitRenderers")).Where(r => r != null).ToList();
                    var bad = new List<string>(); var det = new List<string>();
                    foreach (var g in inst.GetComponentsInChildren<Gun>(true))
                    {
                        var port = T(g.name.Replace("mk108_", "muzzle_")); var mp = (ParticleSystem[])G(g, "muzzleParticles") ?? new ParticleSystem[0];
                        var x = mp.FirstOrDefault(q => q != null && q.name.EndsWith("_muzzleFlashX")); var sm = mp.FirstOrDefault(q => q != null && q.name.EndsWith("_muzzleFlash"));
                        if (x == null || sm == null || port == null) { bad.Add($"{g.name}: outside flash {(x != null)}, small flash {(sm != null)}"); continue; }
                        var xr = x.GetComponent<ParticleSystemRenderer>(); var ahead = port.InverseTransformPoint(x.transform.position);
                        bool ok = Near(x.main.startSize.constantMin, Mk108ExtFlashMin) && Near(x.main.startSize.constantMax, Mk108ExtFlashMax) && Near(ahead.z, Mk108ExtFlashAhead, 0.01f)
                            && x.main.simulationSpace == ParticleSystemSimulationSpace.Local && xr.renderMode == ParticleSystemRenderMode.Billboard
                            && ext.Contains(xr) && !ckl.Contains(xr) && !ext.Contains(sm.GetComponent<ParticleSystemRenderer>()) && x.emission.burstCount >= 1;
                        if (!ok) bad.Add($"{x.name}: size {x.main.startSize.constantMin:F2}-{x.main.startSize.constantMax:F2} ahead {ahead.z:F2} space {x.main.simulationSpace} mode {xr.renderMode} ext {ext.Contains(xr)} ck {ckl.Contains(xr)}");
                        det.Add($"{x.name} {x.main.startSize.constantMin:F1}-{x.main.startSize.constantMax:F1} m at {ahead.z:F2} m");
                    }
                    R($"r5r6d MK 108 outside flash (r5r6_c: 0 of 8 mid-burst stills): one more flash per gun, {Mk108ExtFlashMin}-{Mk108ExtFlashMax} m, {Mk108ExtFlashAhead} m ahead of the port, Local, plain billboard, played with the gun, its renderer in Aircraft.exteriorRenderers only (off in the cockpit view: no glow); the R4 small flash not on that list",
                        bad.Count == 0 && det.Count == 4, bad.Count == 0 ? string.Join("; ", det) : string.Join("; ", bad));
                }
                if (R5r6dCanopy)
                {   // U3: the stock trigger chain (AircraftSelectionMenu preview; RpcJettisonCanopy when IsLanded) reaches our hood
                    var cans = (Canopy[])G(ac, "canopies");
                    var c0 = cans != null && cans.Length == 1 ? cans[0] : null;
                    var hinges = c0 != null ? ((IEnumerable)G(c0, "canopyHinges")).Cast<object>().ToList() : new List<object>();
                    var ht = hinges.Count == 1 ? G(hinges[0], "transform") as Transform : null;
                    var gr = c0 != null ? (Renderer[])G(c0, "glassRenderers") : null;
                    var hoodR = T("canopy_hood")?.GetComponent<MeshRenderer>();
                    bool ok = c0 != null && c0.attachedPart != null && c0.attachedPart.parentUnit == ac && ht != null && ht.name == "hoodHinge" && hoodR != null && hoodR.transform.IsChildOf(ht)
                        && Near((float)G(c0, "openSpeed"), HoodOpenSpeedR5r6d) && Mathf.Abs((float)G(hinges[0], "hingeAngle")) >= 80f && gr != null && gr.Length == 1 && gr[0] == hoodR
                        && hoodR.sharedMaterials.Length > 0 && hoodR.sharedMaterials[0] == mats["glass"] && c0.gameObject.activeInHierarchy;
                    R($"r5r6d canopy wiring (U3; stock trigger chain: AircraftSelectionMenu.cs:490 preview, Aircraft.RpcJettisonCanopy -> IsLanded -> OpenCanopies -> Canopy.OpenHinges): Aircraft.canopies = the one hood Canopy, attachedPart.parentUnit = this Aircraft, hinge hoodHinge with the hood mesh under it, openSpeed {HoodOpenSpeedR5r6d} (released A6M2 and its twin), |hingeAngle| >= 80, glassRenderers = the hood (glass on material 0: _Cracked_Amount)",
                        ok, c0 == null ? $"{cans?.Length ?? 0} canopies" : $"part {c0.attachedPart?.name} unit {(c0.attachedPart?.parentUnit == ac)}, hinge {ht?.name}, openSpeed {G(c0, "openSpeed")}, hingeAngle {G(hinges[0], "hingeAngle")}, glass {gr?.Length} {(gr != null && gr.Length > 0 ? gr[0].name : "-")}");
                }
                if (R5r6dRollTrim)
                {   // one engine out: the FBW roll trim may hold the 12.8 % of aileron the study asks for (1.6 x margin, as stock Multirole1)
                    var fb = new SerializedObject(inst.GetComponentInChildren<ControlsFilter>(true));
                    float lim = fb.FindProperty("flyByWire.rollTrimLimit").floatValue, rate = fb.FindProperty("flyByWire.rollTrimRate").floatValue;
                    R($"r5r6d one engine out roll trim (r5r6_c D3S roll-off; ME262OeiStudy: 12.8 % of full aileron needed, stock trim limit 0.05 too small): flyByWire.rollTrimLimit {RollTrimLimitR5r6d:F2}",
                        Near(lim, RollTrimLimitR5r6d), $"rollTrimLimit {lim:F2}, rollTrimRate {rate:F2}/s (unchanged), rollTightness {fb.FindProperty("flyByWire.rollTightness").floatValue:F2}");
                }
                if (R5r6eLampColour)
                {   // r5r6e (ur1_ev E6a): lit gear lamps keep their hue (major emission channel <= 1.0, minor channels <= 1/8 of it, dark lens albedo)
                    bool LampOk(Material m, int major)
                    {
                        if (m == null || !m.IsKeywordEnabled("_EMISSION")) return false;
                        Color e = m.GetColor("_EmissionColor"), c = m.GetColor("_BaseColor");
                        float mj = e[major]; bool minorOk = true;
                        for (int k = 0; k < 3; k++) if (k != major && e[k] > mj / 8f) minorOk = false;
                        return mj > 0.4f && mj <= 1.0f && minorOk && c.maxColorComponent <= 0.25f;
                    }
                    var lampM = inst.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m != null && m.name.StartsWith("ME262_lamp_")).GroupBy(m => m.name).ToDictionary(q => q.Key, q => q.First());
                    Material mr = lampM.TryGetValue("ME262_lamp_red_on", out var m1) ? m1 : null, mg = lampM.TryGetValue("ME262_lamp_green_on", out var m2) ? m2 : null;
                    R("r5r6e gear lamp colour (ur1_ev E6a: lit lamps read pale mint / peach): lamp_red_on / lamp_green_on emission saturated (major channel 0.4-1.0, others <= 1/8 of it), lens albedo <= 0.25",
                        LampOk(mr, 0) && LampOk(mg, 1),
                        $"red emi {mr?.GetColor("_EmissionColor")} alb {mr?.GetColor("_BaseColor")}; green emi {mg?.GetColor("_EmissionColor")} alb {mg?.GetColor("_BaseColor")}");
                }
                if (R4SmallFlash)
                {
                    var fl = inst.GetComponentsInChildren<ParticleSystem>(true).Where(q => q.name.EndsWith("_muzzleFlash")).ToList();
                    R("R4 MK 108 flash cut (carry-over a): 4 flashes 0.30-0.50 m, 0.45 m ahead of the port (model check: off-nose visible rays 104 -> 2)",
                        fl.Count == 4 && fl.All(q => Near(q.main.startSize.constantMin, Mk108FlashMinR4) && Near(q.main.startSize.constantMax, Mk108FlashMaxR4)),
                        string.Join(", ", fl.Select(q => $"{q.name} {q.main.startSize.constantMin:F2}-{q.main.startSize.constantMax:F2}")));
                }
                // ---- R5 rows (design 11 / 14 R5)
                string Nm(AeroPart p) => p.gameObject == inst ? "ME262" : p.name;
                var afR5 = Fld(typeof(UnitPart), "armorProperties");
                if (R5Armour)
                {
                    var bad = new List<string>(); var tab = new List<string>();
                    foreach (var p in aps)
                    {
                        var a = (ArmorProperties)afR5.GetValue(p); var n = Nm(p);
                        var tq = tplArmour.TryGetValue(n, out var t0) ? t0 : null;
                        if (a == null || tq == null || Mathf.Abs(a.pierceArmor - WantPierceArmour(n)) > 1e-4f || a.fireArmor != 0f || Mathf.Abs(a.pierceTolerance - tq.pierceTolerance) > 1e-4f
                            || Mathf.Abs(a.blastTolerance - tq.blastTolerance) > 1e-4f || Mathf.Abs(a.fireTolerance - tq.fireTolerance) > 1e-4f) bad.Add(n);
                        if (a != null) tab.Add($"{n} {a.pierceArmor}/{a.pierceTolerance}/{a.blastTolerance}/{a.fireTolerance}");
                    }
                    bool distinct = aps.Select(p => afR5.GetValue(p)).Distinct().Count() == aps.Length;
                    R($"R5 armour (design 11): pierceArmor {RootPierceArmorR5} root / {NosePierceArmorR5} fus_nose / the (mirrored _L) template's elsewhere, fireArmor 0, template tolerances kept, every part its own instance (pierce armour / pierce tol / blast tol / fire tol)",
                        bad.Count == 0 && distinct && aps.Length > 0, (bad.Count > 0 ? "BAD " + string.Join(", ", bad) + "; " : "") + $"distinct {distinct}; " + string.Join(", ", tab));
                    var asym = new List<string>();
                    foreach (var p in aps.Where(p => p.name.EndsWith("_L")))
                    {
                        var q = aps.FirstOrDefault(x => x.name == p.name.Substring(0, p.name.Length - 2) + "_R");
                        var a = (ArmorProperties)afR5.GetValue(p); var b = q != null ? (ArmorProperties)afR5.GetValue(q) : null;
                        if (b == null || a.pierceArmor != b.pierceArmor || a.pierceTolerance != b.pierceTolerance || a.blastTolerance != b.blastTolerance || a.fireTolerance != b.fireTolerance) asym.Add(p.name);
                    }
                    R("R5 armour symmetric: every _L / _R pair identical (each _R part takes its _L template's values)", asym.Count == 0,
                        asym.Count == 0 ? $"{aps.Count(p => p.name.EndsWith("_L"))} pairs" : string.Join(", ", asym));
                    var imm = aps.Where(p => { var a = (ArmorProperties)afR5.GetValue(p); return (0.5f * 160f - a.pierceArmor) / Mathf.Max(a.pierceTolerance, 0.01f) <= 0f; }).Select(Nm).ToList();
                    R("R5 armour never makes a part immune: a 12.7 mm round (pierce 160) at half muzzle speed, square on (pierce 80), still damages every part",
                        imm.Count == 0, imm.Count > 0 ? "IMMUNE " + string.Join(", ", imm) : string.Join(", ", aps.Select(p => { var a = (ArmorProperties)afR5.GetValue(p); return $"{Nm(p)} {(80f - a.pierceArmor) / Mathf.Max(a.pierceTolerance, 0.01f):F1}"; })));
                }
                if (R5SelfSealing)
                {
                    var tanksR5 = inst.GetComponentsInChildren<FuelTank>(true);
                    float C0(string f) => coinTank.TryGetValue(f, out var v) ? v : float.NaN;
                    var bad = tanksR5.Where(t => new[] { ("leakPerHP", SealLeakR5), ("maxLeakRate", SealLeakR5), ("ignitionPierceMin", SealIgnitionR5), ("ignitionPierceMax", SealIgnitionR5),
                        ("ignitionBlastMin", SealIgnitionR5), ("ignitionBlastMax", SealIgnitionR5) }.Any(fk => !(Mathf.Abs((float)G(t, fk.Item1) - C0(fk.Item1) * fk.Item2) <= 1e-3f))).Select(t => t.name).ToList();
                    bool onPart = tanksR5.All(t => { var p = (AeroPart)G(t, "part"); return p != null && t.gameObject == p.gameObject; });
                    R($"R5 self-sealing root tank (MSB-17 SelfSealing190): leak x{SealLeakR5}, ignition x{SealIgnitionR5} on the cloned COIN values; one FuelTank per part, on the part's own transform (RpcFuelTankStatus TryGetComponent)",
                        tanksR5.Length == 1 && bad.Count == 0 && onPart,
                        $"{string.Join(", ", tanksR5.Select(t => $"{t.name} leakPerHP {G(t, "leakPerHP")} maxLeak {G(t, "maxLeakRate")} ignPierce {G(t, "ignitionPierceMin")}-{G(t, "ignitionPierceMax")}"))}; COIN leakPerHP {C0("leakPerHP")}, on part {onPart}" + (bad.Count > 0 ? "; BAD " + string.Join(", ", bad) : ""));
                }
                {   // ImpactDamage on every part, own instance
                    var idf = Fld(typeof(AeroPart), "impactDamage");
                    var ids = aps.Select(p => (n: Nm(p), id: idf.GetValue(p))).ToList();
                    var bad = ids.Where(x => x.id == null || (x.n == "rudder" ? !(Near((float)G(x.id, "threshold"), 0f) && Near((float)G(x.id, "multiplier"), 0f))
                        : !(Near((float)G(x.id, "threshold"), 30f) && Near((float)G(x.id, "multiplier"), 1f)))).Select(x => x.n).ToList();
                    bool distinctId = ids.Select(x => x.id).Distinct().Count() == ids.Count;
                    R("R5 ImpactDamage on every part (threshold 30, multiplier 1; rudder 0 / 0 as every stock rudder), each part its own instance", CrashImpactDamage && bad.Count == 0 && distinctId,
                        $"{ids.Count} parts, distinct {distinctId}" + (bad.Count > 0 ? ", BAD " + string.Join(", ", bad) : ""));
                }
                {   // the main gear goes with its wing
                    var lgs = inst.GetComponentsInChildren<LandingGear>(true).Where(g => g.name.StartsWith("gear_main_")).ToList();
                    bool ok = lgs.Count == 2 && lgs.All(g => { var ap = (UnitPart)G(g, "attachedPart"); var under = g.transform.GetComponentsInParent<AeroPart>(true).FirstOrDefault();
                        return ap != null && ap.name.StartsWith("wing_inner_") && under == ap && ap.name.EndsWith(g.name.Contains("main_L") ? "_L" : "_R"); });
                    R("R5 main gear goes with its wing: each main LandingGear attachedPart = wing_inner_L / _R and sits under that part (it leaves with the wing on break-up)", ok,
                        string.Join("; ", lgs.Select(g => $"{g.name}: attachedPart {((UnitPart)G(g, "attachedPart"))?.name}, under {g.transform.GetComponentsInParent<AeroPart>(true).FirstOrDefault()?.name}")));
                }
                if (R5r6cGearBox)
                {   // r5r6c: the box BreakWheel switches on starts outside every collider of ours (no PhysX push into the wing), disabled until the break
                    var lgAll = inst.GetComponentsInChildren<LandingGear>(true).ToList();
                    var det = new List<string>(); bool ok = lgAll.Count == 3;
                    foreach (var g in lgAll)
                    {
                        var bx = G(g, "gearCollider") as BoxCollider;
                        if (bx == null) { ok = false; det.Add($"{g.name}: no box"); continue; }
                        float cl = GearBoxClearance(bx);
                        bool okg = !bx.enabled && cl >= 0f && bx.size.y >= GearBoxMinHeight - 1e-4f;
                        ok &= okg; det.Add($"{g.name}: height {bx.size.y:F3} m, overlap {-cl * 1000:F0} mm, enabled {bx.enabled}");
                    }
                    R($"r5r6c broken-leg boxes clear of every own collider (R5r6cGearBox: clipped from the top, margin {GearBoxMargin} m, height >= {GearBoxMinHeight} m, disabled until BreakWheel)", ok,
                        string.Join("; ", det) + (gearBoxLog.Count > 0 ? " | build: " + string.Join(" | ", gearBoxLog) : ""));
                }
                if (R5r6cRocketThrow)
                {   // r5r6c: every R4M MountedMissile of the rack prefab throws the rocket up the rail; the sight data are the r5r6c fit
                    var rack = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/ME262_r4m_x12.prefab");
                    var mms = rack != null ? rack.GetComponentsInChildren<MountedMissile>(true).ToList() : new List<MountedMissile>();
                    bool ok = mms.Count == R4MPerRack && mms.All(m => (MountedMissile.RailDirection)G(m, "railDirection") == MountedMissile.RailDirection.Up
                        && Near((float)G(m, "railLength"), R4MRailThrowLength, 1e-6f) && Near((float)G(m, "railSpeed"), R4MRailThrow, 1e-4f) && Near((float)G(m, "railDelay"), 0f));
                    ok &= Near(R4MV0Used, R4MInfoV0R5r6c) && Near(R4MGravUsed, R4MInfoGravR5r6c, 1e-4f) && Near(R4MElevUsed, 0f);
                    R($"r5r6c R4M rail throw (R5r6cRocketThrow, tools/flightmodel/me262_r4m_r5r6c.py): {R4MPerRack} rails per rack railDirection Up, railLength {R4MRailThrowLength} m, railSpeed {R4MRailThrow} m/s, railDelay 0; sight v0 {R4MInfoV0R5r6c} / grav {R4MInfoGravR5r6c}, rails level",
                        ok, $"{mms.Count} MountedMissiles: " + string.Join(", ", mms.Take(2).Select(m => $"{m.name} {G(m, "railDirection")} {G(m, "railLength")} {G(m, "railSpeed")}")) + $"; v0 {R4MV0Used} grav {R4MGravUsed} elev {R4MElevUsed}");
                }
                if (R5Internals)
                {
                    var r5o = R5Objects();
                    var bad = new List<string>(); int n = 0;
                    if (r5o == null) bad.Add("contract has no r5.objects");
                    else foreach (var pr in r5o.Properties())
                    {
                        n++;
                        var t = T(pr.Name); string want = (string)pr.Value[1]; want = want == "root" ? "ME262" : want;
                        if (t == null) { bad.Add("missing " + pr.Name); continue; }
                        var owner = t.GetComponentsInParent<AeroPart>(true).FirstOrDefault();
                        if (owner == null || Nm(owner) != want) bad.Add($"{pr.Name} under {(owner == null ? "none" : Nm(owner))} (want {want})");
                        if (t.GetComponentsInChildren<Collider>(true).Length > 0) bad.Add(pr.Name + " has a collider");
                        if (t.GetComponent<MeshRenderer>() == null) bad.Add(pr.Name + " no renderer");
                    }
                    var allM5 = inst.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name).Distinct().ToList();
                    bool matsOk = allM5.Contains("ME262_structure") && allM5.Contains("ME262_tank");
                    R("R5 internals: every contract r5 object present under its own part (leaves with it on break-up), render only (no collider), structure + tank materials used",
                        bad.Count == 0 && matsOk && n >= 40, $"{n} objects, materials {matsOk}" + (bad.Count > 0 ? "; BAD " + string.Join(", ", bad.Take(8)) : ""));
                }
                // ---- R8 rows (user 12-11: rockets for ground targets, 250 kg bombs; design 6.4)
                if (R8GroundRockets || R8Bombs)
                {
                    var wm = inst.GetComponentInChildren<WeaponManager>(true);
                    var rs = wm?.hardpointSets?.FirstOrDefault(h => h.name == RocketSetName);
                    var bs = wm?.hardpointSets?.FirstOrDefault(h => h.name == "Bombs");
                    int ri = wm == null ? -1 : Array.IndexOf(wm.hardpointSets, rs), bi = wm == null ? -1 : Array.IndexOf(wm.hardpointSets, bs);
                    var mk = wm?.hardpointSets?.FirstOrDefault(h => h.name == "MK 108")?.weaponOptions?.FirstOrDefault(o => o != null);
                    if (R8GroundRockets)
                    {
                        var opts = rs?.weaponOptions ?? new List<WeaponMount>();
                        var keys = opts.Select(o => o?.jsonKey ?? "null").ToList();
                        bool ok = keys.SequenceEqual(new[] { "null", "ME262_r4m_x12", "ME262_pb2_x6", "ME262_pb3_x12" }) && rs.hardpoints.Count == 2
                            && rs.hardpoints.All(h => h.part != null && h.part.name.StartsWith("wing_outer_")) && opts[1].mountName == "R4M Orkan x12" && opts[1].info?.name == "ME262_r4m_info"
                            && opts.Skip(1).Select(o => o.mountName).Distinct().Count() == 3 && ri == 1;
                        R($"R8 rocket slot: ONE set '{RocketSetName}' (index 1) on the two wing racks, options [Empty, R4M Orkan x12 (unchanged, first: saved missions + sight plugin), Panzerblitz 2 (8.8 cm HL) x6, Panzerblitz 3 (5.5 cm HL) x12] (r8d: = the names the game writes), no gap after the leading null (SavedLoadout search)",
                            ok, string.Join(", ", opts.Skip(1).Select(o => $"{o?.jsonKey} '{o?.mountName}'")));
                        foreach (var (key, per, rackKg, v0, drag, grav, rail, pk, tier, aS, mass, fin, pierce, yld, len, zs) in new[] {
                            ("pb2", PB2PerRack, PB2RackMass, PB2InfoV0, PB2InfoDrag, PB2InfoGrav, PB2RailThrow, PB2PK, PB2ArmorTier, PB2AntiSurface * AiGroundScale, PB2Mass, PB2FinArea, PB2Pierce, PB2Yield, PB2Length, PB2RailShift),
                            ("pb3", PB3PerRack, PB3RackMass, PB3InfoV0, PB3InfoDrag, PB3InfoGrav, PB3RailThrow, PB3PK, PB3ArmorTier, PB3AntiSurface * AiGroundScale, PB3Mass, PB3FinArea, PB3Pierce, PB3Yield, PB3Length, 0f) })
                        {
                            var mnt = opts.FirstOrDefault(o => o != null && o.jsonKey == $"ME262_{key}_x{per}"); var info = mnt?.info; var bad = new List<string>();
                            if (info == null || info.name != $"ME262_{key}_info") bad.Add($"info {info?.name}");
                            else
                            {
                                if (!(info.boresight && info.missile && !info.gun && !info.laserGuided && !info.bomb)) bad.Add("flags");
                                if (!Near(info.muzzleVelocity, v0) || !Near(info.dragCoef, drag, 1e-4f) || !Near(info.gravMult, grav, 1e-4f) || !Near(info.fireInterval, R4MFireInterval, 1e-4f)) bad.Add("sight data");
                                if (!Near(info.pK, pk, 1e-4f) || info.blastDamage >= 500f || !Near(info.pierceDamage, pierce) || !Near(info.armorTierEffectiveness, tier, 1e-4f)) bad.Add($"pK {info.pK} blast {info.blastDamage} tier {info.armorTierEffectiveness}");
                                var tr = info.targetRequirements;
                                if (info.effectiveness.antiAir != 0f || !Near(info.effectiveness.antiSurface, aS, 1e-4f) || !Near(tr.maxAltitude, ATMaxAltitude) || !Near(tr.maxSpeed, ATMaxSpeed) || !Near(tr.maxRange, ATMaxRange) || !Near(tr.minRange, ATMinRange)
                                    || !Near(tr.minAlignment, ATMinAlignment, 1e-4f) || !tr.lineOfSight) bad.Add("AI / targetRequirements");
                                if (info.weaponIcon == null || !info.weaponIcon.name.StartsWith($"me262_icon_{key}")) bad.Add($"icon {info.weaponIcon?.name}");
                            }
                            var rp = info?.weaponPrefab; var mis = rp?.GetComponent<Missile>();
                            if (mis == null) bad.Add("no rocket prefab");
                            else
                            {
                                var so = new SerializedObject(mis); float F(string n) => so.FindProperty(n).floatValue;
                                if (!Near(F("mass"), mass, 1e-4f) || !Near(F("torque"), 0f) || !Near(F("finArea"), fin, 1e-5f) || !Near(F("pierceDamage"), pierce) || !Near(F("blastYield"), yld, 1e-4f) || F("impactFuseDelay") != 0f)
                                    bad.Add($"missile mass {F("mass")} fin {F("finArea")} pierce {F("pierceDamage")} yield {F("blastYield")} fuze {F("impactFuseDelay")}");
                                if (so.FindProperty("motors").arraySize != 1 || !Near(F("motors.Array.data[0].thrust"), R4MThrust) || !Near(F("motors.Array.data[0].burnTime"), R4MBurn, 1e-4f) || !Near(F("motors.Array.data[0].fuelMass"), R4MFuel, 1e-4f)) bad.Add("motor != R4M");
                                if (so.FindProperty("liftCurve").animationCurveValue.keys.Any(k => Mathf.Abs(k.value) > 1e-6f)) bad.Add("lift curve");
                                var sk = rp.GetComponent<MissileSeeker>(); if (sk == null || sk.triggerMissileWarning) bad.Add("seeker");
                                if (mis.definition == null || mis.definition.jsonKey != "ME262_" + key || mis.definition.unitPrefab != rp || !Near(((UnitDefinition)mis.definition).mass, mass, 1e-4f)) bad.Add("definition");
                                if (rp.GetComponent<Mirage.NetworkIdentity>() == null || rp.GetComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>() == null) bad.Add("network");
                                var b = rp.GetComponent<MeshFilter>()?.sharedMesh?.bounds; if (b == null || !Near(b.Value.size.z, len, 0.03f) || Mathf.Abs(b.Value.center.z) > 0.03f) bad.Add($"mesh {b?.size}");
                            }
                            var mms = mnt?.prefab != null ? mnt.prefab.GetComponentsInChildren<MountedMissile>(true) : new MountedMissile[0];
                            if (R8MountMass && (mnt == null || !Near(mnt.emptyMass, R8RackEmpty) || !Near(mnt.emptyMass + per * mass, rackKg))) bad.Add($"emptyMass {mnt?.emptyMass} (r8d F4: game mass = emptyMass + {per} x {mass})");
                            if (R8Names && mnt != null && (mnt.mountName != $"{info?.weaponName} x{per}" || !info.weaponName.StartsWith(key == "pb2" ? "Panzerblitz 2 (8.8 cm HL)" : "Panzerblitz 3 (5.5 cm HL)"))) bad.Add($"names '{mnt.mountName}' / '{info?.weaponName}' (r8d F3: WeaponMount.Initialize = weaponName x rails)");
                            if (mnt == null || mnt.ammo != per || !Near(mnt.mass, rackKg) || !Near(mnt.drag, R4MRackDrag, 1e-4f) || !mnt.GearSafety || !mnt.GroundSafety || mms.Length != per) bad.Add($"mount ammo {mnt?.ammo} mass {mnt?.mass} rails {mms.Length}");
                            if (mms.Any(m => m.info != info || Mathf.Abs(m.transform.localPosition.z - (R4MRailZ + zs)) > 1e-4f || !Near((float)G(m, "railSpeed"), rail, 1e-4f))) bad.Add("rails info / z / throw");
                            if (Mathf.Abs(mms.Sum(m => m.transform.localPosition.x)) > 1e-3f) bad.Add("rails not mirror-symmetric");
                            // paths: 40 m from every loaded rail on both racks clear our colliders
                            Physics.SyncTransforms(); var cols = inst.GetComponentsInChildren<Collider>(true).Where(c => c.enabled).ToList(); int hits = 0;
                            foreach (var hp in rs?.hardpoints ?? new List<Hardpoint>())
                                foreach (var m in mms) { var o = hp.transform.TransformPoint(m.transform.localPosition); foreach (var c in cols) if (c.Raycast(new Ray(o, hp.transform.forward), out _, 40f)) hits++; }
                            if (hits > 0) bad.Add($"{hits} rocket paths hit our colliders");
                            R($"R8 {key.ToUpper()} ({(key == "pb2" ? "8.8 cm Panzerschreck HL" : "5.5 cm HL")}): {per} per rack ({rackKg} kg, rails [{string.Join(",", R8RailIndices(per))}] mirror-symmetric, z +{zs}), rocket {mass} kg / {len} m, R4M motor, fin area {fin}, pierce {pierce} / yield {yld} / fuze 0 (shaped charge), " +
                              $"sight v0 {v0} / drag {drag} / grav {grav} + rail throw {rail} m/s (me262_r8_rockets FITTED), pK {pk}, armour tier {tier}, antiSurface {aS} / antiAir 0, target alt <= {ATMaxAltitude} / speed <= {ATMaxSpeed} / {ATMinRange}-{ATMaxRange} m / alignment {ATMinAlignment} deg / line of sight, own icon, paths clear",
                                bad.Count == 0, bad.Count == 0 ? $"{mnt.jsonKey}: {mms.Length} rails, prefab {rp.name}" : string.Join("; ", bad));
                        }
                    }
                    if (R8Bombs)
                    {
                        var bad = new List<string>();
                        var opts = bs?.weaponOptions ?? new List<WeaponMount>();
                        if (!opts.Select(o => o?.jsonKey ?? "null").SequenceEqual(new[] { "null", "ME262_sc250_x1", "ME262_sd250_x1" })) bad.Add("options " + string.Join(",", opts.Select(o => o?.jsonKey ?? "null")));
                        if (bs == null || bs.hardpoints.Count != 2 || bs.hardpoints.Any(h => h.part == null || (h.part.gameObject != inst && h.part.name != "fus_nose"))) bad.Add("hardpoints / part");
                        if (rs == null || bs == null || !rs.precludingHardpointSets.SequenceEqual(new[] { (byte)bi }) || !bs.precludingHardpointSets.SequenceEqual(new[] { (byte)ri })) bad.Add($"preclusion rockets [{string.Join(",", rs?.precludingHardpointSets ?? new List<byte>())}] bombs [{string.Join(",", bs?.precludingHardpointSets ?? new List<byte>())}]");
                        var mkSet = wm?.hardpointSets?.FirstOrDefault(h => h.name == "MK 108");
                        if (mkSet == null || mkSet.precludingHardpointSets.Count != 0) bad.Add("MK 108 must stay free");
                        // loadout-screen mirror (HardpointSet.BlockedByOtherHardpoint): rockets loaded -> bombs blocked; bombs loaded -> rockets blocked; guns only -> neither
                        bool Blocked(HardpointSet hs, List<WeaponMount> lo) => hs.precludingHardpointSets.Any(i => lo[i] != null);
                        if (rs != null && bs != null && rs.weaponOptions.Count > 1 && opts.Count > 1)
                        {
                            var loR = wm.hardpointSets.Select((h, i) => i == ri ? rs.weaponOptions[1] : null).ToList();
                            var loB = wm.hardpointSets.Select((h, i) => i == bi ? opts[1] : null).ToList();
                            var loG = wm.hardpointSets.Select(h => (WeaponMount)null).ToList();
                            if (!Blocked(bs, loR) || Blocked(rs, loR) || !Blocked(rs, loB) || Blocked(bs, loB) || Blocked(rs, loG) || Blocked(bs, loG)) bad.Add("block mirror");
                        }
                        var hpl = bs?.hardpoints?.Select(h => inst.transform.InverseTransformPoint(h.transform.position)).ToList() ?? new List<Vector3>();
                        var stJ = Stores()["stations"];
                        foreach (var (h, side) in hpl.Zip(new[] { "L", "R" }, (a, b) => (a, b)))
                        {
                            var u = stJ["bomb_" + side]["unity"].Select(x => (float)x).ToArray();
                            if ((h - new Vector3(u[0], u[1], u[2])).magnitude > 0.002f) bad.Add($"station {side} {h.ToString("F3")}");
                        }
                        if (hpl.Count == 2 && (Mathf.Abs(hpl[0].x + hpl[1].x) > 1e-3f || hpl.Any(h => h.z < 0.6f || h.z > 2.0f))) bad.Add("stations not mirrored / not under the forward fuselage");
                        R($"R8 bomb slot: set 'Bombs' (index {bi}) on two pylons under the FORWARD FUSELAGE (history: the A-2a nose racks; part {bs?.hardpoints?.FirstOrDefault()?.part?.name}), options [Empty, SC 250 bomb x1, SD 250 bomb x1]; " +
                          $"precludes '{RocketSetName}' and the reverse (both lists), MK 108 free; loadout-screen mirror: rockets -> bombs '-', bombs -> rockets '-'",
                            bad.Count == 0, bad.Count == 0 ? $"pylons {string.Join(" / ", hpl.Select(h => h.ToString("F3")))}; rockets [{string.Join(",", rs.precludingHardpointSets)}] bombs [{string.Join(",", bs.precludingHardpointSets)}]" : string.Join("; ", bad));
                        foreach (var (key, yld, pierce, fuse, aS, tier) in new[] { ("sc250", SC250Yield, SC250Pierce, SC250FuseDelay, SC250AntiSurface * AiGroundScale, SC250ArmorTier), ("sd250", SD250Yield, SD250Pierce, SD250FuseDelay, SD250AntiSurface * AiGroundScale, SD250ArmorTier) })
                        {
                            var b2 = new List<string>();
                            var mnt = opts.FirstOrDefault(o => o != null && o.jsonKey == $"ME262_{key}_x1"); var info = mnt?.info;
                            if (info == null || info.name != $"ME262_{key}_info" || !info.bomb || info.boresight || info.missile || info.gun || info.muzzleVelocity != 0f) b2.Add($"info {info?.name} flags / v0");
                            else
                            {
                                if (info.effectiveness.antiAir != 0f || !Near(info.effectiveness.antiSurface, aS, 1e-4f) || !Near(info.armorTierEffectiveness, tier, 1e-4f) || !Near(info.massPerRound, BombMass)) b2.Add("AI / mass");
                                if (info.weaponIcon == null || !info.weaponIcon.name.StartsWith($"me262_icon_{key}")) b2.Add($"icon {info.weaponIcon?.name}");
                            }
                            var bp = info?.weaponPrefab; var mis = bp?.GetComponent<Missile>(); var stockMis = AssetDatabase.LoadAssetAtPath<GameObject>($"{DNS}/GameObject/bomb_250_1_PLACEHOLDER.prefab")?.GetComponent<Missile>();
                            if (mis == null) b2.Add("no bomb prefab");
                            else
                            {
                                var so = new SerializedObject(mis); float F(string n) => so.FindProperty(n).floatValue;
                                if (!Near(F("mass"), BombMass) || !Near(F("blastYield"), yld) || !Near(F("pierceDamage"), pierce) || !Near(F("impactFuseDelay"), fuse, 1e-5f)) b2.Add($"missile mass {F("mass")} yield {F("blastYield")} pierce {F("pierceDamage")} fuze {F("impactFuseDelay")}");
                                if (stockMis != null && !Near(F("finArea"), new SerializedObject(stockMis).FindProperty("finArea").floatValue, 1e-5f)) b2.Add("finArea != stock bomb_250_1");
                                var sk = bp.GetComponent<OpticalSeekerBomb>(); if (sk == null || !Near((float)G(sk, "armDelay"), BombArmDelay) || sk.triggerMissileWarning) b2.Add("seeker / armDelay");
                                if (mis.definition == null || mis.definition.jsonKey != "ME262_" + key || mis.definition.unitPrefab != bp || !Near(mis.definition.length, BombLength)) b2.Add("definition");
                                var b = bp.GetComponent<MeshFilter>()?.sharedMesh?.bounds; if (b == null || !Near(b.Value.size.z, BombLength, 0.02f) || !Near(b.Value.size.y, 0.368f + 0.026f, 0.02f)) b2.Add($"mesh {b?.size}");
                                if (bp.GetComponent<Mirage.NetworkIdentity>() == null || bp.GetComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>() == null || bp.GetComponent<Rigidbody>() == null) b2.Add("network / rigidbody");
                            }
                            var mms = mnt?.prefab != null ? mnt.prefab.GetComponentsInChildren<MountedMissile>(true) : new MountedMissile[0];
                            float lug = (float)Stores()["hang"][key]["lug_below"];
                            if (R8MountMass && (mnt == null || !Near(mnt.emptyMass, PylonMass))) b2.Add($"emptyMass {mnt?.emptyMass} (r8d F4: the pylon)");
                            if (R8Names && mnt != null && (mnt.mountName != info?.weaponName || mnt.mountName != (key == "sc250" ? "SC 250 (250 kg GP)" : "SD 250 (250 kg SAP)"))) b2.Add($"names '{mnt.mountName}' / '{info?.weaponName}' (r8d F3)");
                            if (mnt == null || mnt.ammo != 1 || !Near(mnt.mass, BombMass + PylonMass) || !Near(mnt.drag, BombMountDrag, 1e-4f) || !mnt.GearSafety || !mnt.GroundSafety || mms.Length != 1
                                || mms[0].info != info || Mathf.Abs(mms[0].transform.localPosition.y + lug) > 1e-4f || mnt.prefab.transform.Find("rack")?.GetComponent<MeshFilter>()?.sharedMesh == null) b2.Add($"mount {mnt?.jsonKey} mass {mnt?.mass} MountedMissile {mms.Length}");
                            else
                            {   // r8c review fix 4: the fairing takes the livery (paint material on slot 0, registered skinnable, UVs on the atlas)
                                var rkR = mnt.prefab.transform.Find("rack").GetComponent<MeshRenderer>(); var cm = mnt.prefab.GetComponent<ColorableMount>();
                                var rkM = mnt.prefab.transform.Find("rack").GetComponent<MeshFilter>().sharedMesh;
                                var uvs = new List<Vector2>(); rkM.GetUVs(0, uvs); var tri0 = rkM.GetTriangles(0);
                                bool uvOk = tri0.Length > 0 && tri0.All(i => uvs[i].x >= 0f && uvs[i].x <= 1f && uvs[i].y >= 0f && uvs[i].y <= 1f) && tri0.Count(i => Mathf.Abs(uvs[i].x - 0.25f) < 1e-4f && Mathf.Abs(uvs[i].y - 0.96f) < 1e-4f) == 0;
                                if (R8PylonSkin && (rkR == null || rkR.sharedMaterials.Length != 2 || rkR.sharedMaterials[0] != mats["me262_skin"] || cm == null
                                    || !((Renderer[])G(cm, "skinnableRenderers")).SequenceEqual(new Renderer[] { rkR }) || ((Renderer[])G(cm, "colorableRenderers")).Length != 0 || !uvOk))
                                    b2.Add($"pylon livery: paint slot 0 {rkR?.sharedMaterials?.FirstOrDefault()?.name}, ColorableMount {(cm != null)}, atlas UVs {uvOk}");
                                if (!R8PylonSkin && (cm != null || rkR.sharedMaterials[0] == mats["me262_skin"])) b2.Add("pylon livery off but painted");
                            }
                            R($"R8 {key.ToUpper().Insert(2, " ")} bomb: {BombMass} kg, {BombLength} m, blast yield {yld}, pierce {pierce}, impact fuze delay {fuse} s ({(fuse > 0 ? "semi-armour-piercing: inside, then bursts" : "instant")}), stock PAB-250 fin area + OpticalSeekerBomb armDelay {BombArmDelay} s; " +
                              $"info bomb (stock CCIP), muzzleVelocity 0, antiSurface {aS} / antiAir 0, armour tier {tier}, own icon; mount {BombMass + PylonMass} kg on the faired pylon, lug {lug:F3} m below it, Gear + Ground safety; " +
                              (R8PylonSkin ? "pylon fairing = ME262_paint on slot 0, skinnable (ColorableMount), its UVs on the livery atlas" : "pylon plain RLM 76 (R8PylonSkin off)"),
                                b2.Count == 0, b2.Count == 0 ? $"{mnt.jsonKey} '{mnt.mountName}', prefab {bp.name}" : string.Join("; ", b2));
                        }
                        {   // the bombs on their pylons clear every collider of ours (the pylon top sits in the skin by design), the generator's gear / door sweep and the ground
                            Physics.SyncTransforms();
                            var cols = inst.GetComponentsInChildren<Collider>(true).Where(c => c.enabled && !(c is WheelCollider) && !(c is MeshCollider mc && !mc.convex)).ToList(); var inside = new List<string>();
                            foreach (var hp in bs?.hardpoints ?? new List<Hardpoint>())
                                foreach (var mnt in opts.Where(o => o != null))
                                {
                                    var child = mnt.prefab.GetComponentInChildren<MountedMissile>(true).transform; var mesh = child.GetComponent<MeshFilter>().sharedMesh;
                                    var vs = mesh.vertices;
                                    for (int i = 0; i < vs.Length; i += 7)
                                    {
                                        var w = hp.transform.TransformPoint(child.localPosition + vs[i]);
                                        foreach (var c in cols) if ((c.ClosestPoint(w) - w).sqrMagnitude < 1e-8f) { inside.Add($"{mnt.jsonKey}@{hp.transform.name} in {c.name}"); break; }
                                    }
                                }
                            var cl = Stores()["clearance"];
                            var gaps = new[] { "sc250", "sd250" }.Select(k => (k, gap: (float)cl[k]["min_gap"], ground: (float)cl[k]["ground"], where: (string)cl[k]["where"])).ToList();
                            bool ok = inside.Count == 0 && gaps.All(g => g.gap >= StoreClearMin && g.ground >= StoreGroundMin);
                            R($"R8 bomb clearance: no bomb point inside any collider of ours (both pylons, both bombs); generator sweep: >= {StoreClearMin * 1000:F0} mm to the gear legs / wheels / doors over the whole gear cycle, >= {StoreGroundMin} m above the wheel bottoms",
                                ok, (inside.Count > 0 ? string.Join("; ", inside.Distinct().Take(5)) + "; " : "") + string.Join("; ", gaps.Select(g => $"{g.k} gap {g.gap * 1000:F0} mm ({g.where}), ground {g.ground:F2} m")));
                        }
                        {   // CoM with the bombs: Hardpoint.ModifyMass adds the mount mass to the hardpoint's part (its PhysX collider centroid) - the same rule as the R1b CoM row
                            var cen = PhysXPartCentroids(prefab).ToDictionary(c => c.part, c => c.com);
                            var fuel = new List<(string part, float kg)>();
                            foreach (var t in inst.GetComponentsInChildren<FuelTank>(true)) { var p = (AeroPart)G(t, "part"); fuel.Add((p.gameObject == inst ? "ME262" : p.name, (float)G(t, "fuelCapacity"))); }
                            var nw = T("gear_nose_wheel"); var mw = T("gear_main_L_wheel");
                            float zN = inst.transform.InverseTransformPoint(nw.position).z, zM = inst.transform.InverseTransformPoint(mw.position).z;
                            string bpart = bs.hardpoints[0].part.gameObject == inst ? "ME262" : bs.hardpoints[0].part.name;
                            var cases = new List<string>(); bool okC = true;
                            foreach (var ff in new[] { 1.0f, DefaultFuel, 0.1f })
                            {
                                double m = 0; Vector3 sum = Vector3.zero;
                                foreach (var ap in aps) { var n = ap.gameObject == inst ? "ME262" : ap.name; m += ap.mass; sum += ap.mass * cen[n]; }
                                foreach (var (fp, kg) in fuel) { m += kg * ff; sum += kg * ff * cen[fp]; }
                                float ammoKg = (2 * RoundsUpper + 2 * RoundsLower) * Mk108Mass; m += ammoKg; sum += ammoKg * cen["fus_nose"];
                                float bombKg = 2 * (BombMass + PylonMass); m += bombKg; sum += bombKg * cen[bpart];
                                var com = sum / (float)m; float pct = (MacLeZ - com.z) / MacLen * 100f; float nose = (com.z - zM) / (zN - zM);
                                okC &= pct >= ComAnyPct.lo && pct <= ComAnyPct.hi && nose >= ComMinNoseShare;
                                cases.Add($"fuel {ff:P0} + ammo + 2 x {BombMass + PylonMass:F0} kg: {m:F0} kg, {pct:F1} % MAC, nose leg {nose:P1}");
                            }
                            R($"R8 CoM with 2 x 250 kg bombs (mount mass on the pylon part '{bpart}', the game's ModifyMass rule): full / 80 % / 10 % fuel inside {ComAnyPct.lo}-{ComAnyPct.hi} % MAC, nose leg >= {ComMinNoseShare:P0}",
                                okC, string.Join("; ", cases));
                        }
                    }
                    {   // standard loadouts: AI rejects one shorter than the set list (Loadout.AllowedByHQ); no preset carries rockets and bombs; [1] stays the player's default
                        var sl = prm?.StandardLoadouts ?? new StandardLoadout[0]; var bad = new List<string>();
                        if (sl.Length != StdLoadoutCount) bad.Add($"{sl.Length} presets");
                        foreach (var lo in sl)
                        {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                            var lw = Port035.W(lo.loadout);
                            if (lw.Count != wm.hardpointSets.Length) bad.Add($"{lo.Name} length {lw.Count}");
                            else if (ri >= 0 && bi >= 0 && lw[ri] != null && lw[bi] != null) bad.Add($"{lo.Name} carries rockets AND bombs");
                            for (int i = 0; i < lw.Count && i < wm.hardpointSets.Length; i++)
                                if (lw[i] != null && !wm.hardpointSets[i].weaponOptions.Contains(lw[i])) bad.Add($"{lo.Name}: {lw[i].jsonKey} not an option of set {i}");
#else
                            if (lo.loadout.weapons.Count != wm.hardpointSets.Length) bad.Add($"{lo.Name} length {lo.loadout.weapons.Count}");
                            else if (ri >= 0 && bi >= 0 && lo.loadout.weapons[ri] != null && lo.loadout.weapons[bi] != null) bad.Add($"{lo.Name} carries rockets AND bombs");
                            for (int i = 0; i < lo.loadout.weapons.Count && i < wm.hardpointSets.Length; i++)
                                if (lo.loadout.weapons[i] != null && !wm.hardpointSets[i].weaponOptions.Contains(lo.loadout.weapons[i])) bad.Add($"{lo.Name}: {lo.loadout.weapons[i].jsonKey} not an option of set {i}");
#endif
                        }
                        var names = sl.Select(x => x.Name).ToList();
                        if (R8GroundRockets && !names.Contains("Guns + Panzerblitz 2")) bad.Add("no Guns + Panzerblitz 2");
                        if (R8Bombs && !names.Contains("Guns + 2 x SC 250")) bad.Add("no Guns + 2 x SC 250");
                        if (R8StockPresets || R8JaboRole) { foreach (var lo in sl) if (lo.disabled) bad.Add($"{lo.Name} disabled (r8e user decision: no preset disabled)"); }
                        else foreach (var lo in sl) if (lo.disabled != (lo.Name == "Guns + Panzerblitz 2" || lo.Name == "Guns + 2 x SC 250")) bad.Add($"{lo.Name} disabled {lo.disabled}");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[1]
                        if (names.FirstOrDefault() != "Guns + R4M" || Port035.PlayerDefault(prm) == null || ri < 0 || Port035.W(Port035.PlayerDefault(prm))[ri]?.jsonKey != "ME262_r4m_x12" || Port035.W(Port035.PlayerDefault(prm)).Count != wm.hardpointSets.Length) bad.Add("default loadout");
#else
                        if (names.FirstOrDefault() != "Guns + R4M" || prm.loadouts.Count < 2 || ri < 0 || prm.loadouts[1].weapons[ri]?.jsonKey != "ME262_r4m_x12" || prm.loadouts[1].weapons.Count != wm.hardpointSets.Length) bad.Add("default loadout");
#endif
                        R($"R8 standard loadouts: {StdLoadoutCount} presets ({string.Join(" | ", names)}), each one entry per set and only options of that set, none with rockets AND bombs; loadouts[1] (player default) = Guns + R4M; " +
                          (R8StockPresets ? "every preset enabled for AI spawns, as on stock aircraft (r8e, user decision 12-11)" : $"the two ground presets {(R8JaboRole ? "enabled (R8JaboRole on)" : "disabled for AI spawns while R8JaboRole is off (AI split stays Guns + R4M / Guns)")}"),
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                            bad.Count == 0, bad.Count == 0 ? string.Join("; ", sl.Select(x => $"{x.Name}{(x.disabled ? " (disabled)" : "")}: {string.Join(" + ", Port035.W(x.loadout).Where(w => w != null).Select(w => w.jsonKey))}")) : string.Join("; ", bad));
#else
                            bad.Count == 0, bad.Count == 0 ? string.Join("; ", sl.Select(x => $"{x.Name}{(x.disabled ? " (disabled)" : "")}: {string.Join(" + ", x.loadout.weapons.Where(w => w != null).Select(w => w.jsonKey))}")) : string.Join("; ", bad));
#endif
                    }
                    {   // AI weapon choice (CombatAI.AnalyzeTarget / ChooseHQTarget: score ~ typeIdentity . effectiveness, 0 if armorTierEffectiveness < target armorTier)
                        var infos = (rs?.weaponOptions ?? new List<WeaponMount>()).Concat(bs?.weaponOptions ?? new List<WeaponMount>()).Where(o => o != null).ToDictionary(o => o.jsonKey, o => o.info);
                        var mki = mk?.info; bool ok = mki != null;
                        string Get(string k) => infos.ContainsKey(k) ? $"{infos[k].effectiveness.antiAir:F2}/{infos[k].effectiveness.antiSurface:F2}/{infos[k].armorTierEffectiveness:F1}" : "-";
                        if (ok && infos.ContainsKey("ME262_r4m_x12")) ok &= Near(infos["ME262_r4m_x12"].effectiveness.antiAir, R4MAntiAirUsed) && infos["ME262_r4m_x12"].effectiveness.antiAir < mki.effectiveness.antiAir;   // R4M rule unchanged
                        foreach (var k in new[] { "ME262_pb2_x6", "ME262_pb3_x12", "ME262_sc250_x1", "ME262_sd250_x1" })
                            if (infos.ContainsKey(k)) ok &= infos[k].effectiveness.antiAir == 0f && infos[k].effectiveness.antiSurface > mki.effectiveness.antiSurface;
                        if (infos.ContainsKey("ME262_pb2_x6")) ok &= infos["ME262_pb2_x6"].armorTierEffectiveness >= 6f;       // MBTs (armorTier 6) are PB 2 targets
                        if (infos.ContainsKey("ME262_pb3_x12")) ok &= infos["ME262_pb3_x12"].armorTierEffectiveness < 6f;      // PB 3 stops at IFV / SPAAG
                        ok &= Near(def.roleIdentity.antiSurface, R8JaboRole ? JaboAntiSurfaceR8 : 0.2f) && Near(def.roleIdentity.antiAir, 0.9f);
                        // r8g (2026-12-12, user decision): no AI tuning on the ground stores: R8AiGround off, each antiSurface the plain value (<= 0.6, stock range), PB range 1000 m / 3 deg
                        ok &= !R8AiGround && !R8JaboRole && Near(ATMaxRange, 1000f) && Near(ATMinAlignment, 3f);
                        foreach (var (k, plain) in new[] { ("ME262_pb2_x6", PB2AntiSurface), ("ME262_pb3_x12", PB3AntiSurface), ("ME262_sc250_x1", SC250AntiSurface), ("ME262_sd250_x1", SD250AntiSurface) })
                            if (infos.ContainsKey(k)) ok &= Near(infos[k].effectiveness.antiSurface, plain, 1e-4f) && infos[k].effectiveness.antiSurface <= 0.6f + 1e-4f;
                        R($"R8 AI weapon choice (r8g: plain stock-style values, no AI tuning, user decision 12-12): MK 108 (air/ground {mki?.effectiveness.antiAir:F1}/{mki?.effectiveness.antiSurface:F1}) beats the R4M at aircraft (R4b rule kept); Panzerblitz and bombs antiAir 0 (never at aircraft) and antiSurface above the MK 108's (chosen on ground targets); " +
                          $"PB 2 armour tier >= 6 (tanks), PB 3 < 6; aircraft role antiSurface {(R8JaboRole ? JaboAntiSurfaceR8 : 0.2f)} (R8JaboRole {(R8JaboRole ? "on" : "off")})",
                            ok, $"air/ground/tier R4M {Get("ME262_r4m_x12")}, PB2 {Get("ME262_pb2_x6")}, PB3 {Get("ME262_pb3_x12")}, SC250 {Get("ME262_sc250_x1")}, SD250 {Get("ME262_sd250_x1")}; role {def.roleIdentity.antiAir}/{def.roleIdentity.antiSurface}");
                    }
                }
                {   // the external model reference is visual only: this generator never names the reference folder (token built here so the row does not find itself)
                    var tok = "wt" + "_me262";
                    var src = Directory.GetFiles(@"C:\Users\User\Nuclear Option B-25\unity\Editor", "ME262Build.cs").Select(File.ReadAllText).FirstOrDefault() ?? "";
                    var assets = AssetDatabase.FindAssets("", new[] { Folder }).Select(AssetDatabase.GUIDToAssetPath).Where(p => p.ToLowerInvariant().Contains("wt_")).ToList();
                    R("no reference data: ME262Build.cs never names the reference folder; no asset in heritage_pairs/me262 comes from it", src.Length > 0 && !src.Contains(tok) && assets.Count == 0 && !RepoModel.Contains("refs") && !RepoTextures.Contains("refs"),
                        $"source {src.Length} chars, wt assets {assets.Count}");
                }
#if GAME035   // 2026-12-21 release 2.0.0 (game 0.35 only; RELEASE_CHECKLIST_2.0.0.md step 0; Me 262 lock entry release_2026_12_21 in tools/fi44_me262_lock.json): the gate row reversed
                R($"released 2.0.0: {JsonKey} is not ship-gated (FamilyBuild.ShipGated has no {JsonKey} entry; every 0.35 pack builds it)",
                    !FamilyBuild.ShipGated.Any(ga => ga.Key == JsonKey), $"gated: {FamilyBuild.ShipGated.Length}; dev {FamilyBuild.DevPackEnabled}");
#else
                R("ship gate: ME262 is listed in FamilyBuild.ShipGated (dev packs only; release packs remove the folder and refuse the definition)",
                    FamilyBuild.ShipGated.Any(ga => ga.Key == JsonKey && ga.Folder == "me262" && ga.Generator == typeof(ME262Build).FullName), $"gated: {string.Join(", ", FamilyBuild.ShipGated.Select(g => g.Key))}");
#endif
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1-3.8): the 0.35 rows (0.35 builds only; the 0.34.6 row count is unchanged)
                foreach (var r in Port035.Rows(inst, prm, new Port035.Expect { key = JsonKey, bankLimit = 180f, audioDonor = "trainer", jet = true, jointMax = 19,
                    jetBasePitch = TurbineMaxPitch * 0.3f, jetPitchRange = TurbineMaxPitch * 0.7f,
                    defaultLoadoutKeys = Port035.SerializedMountKeys(prm, "StandardLoadouts.Array.data[0].loadout").ToArray() }))   // the player default == the first preset
                    R(r.name, r.ok, r.detail);
                foreach (var r in Port035.WeaponRows(JsonKey, AssetDatabase.FindAssets("t:Prefab", new[] { Folder }).Select(AssetDatabase.GUIDToAssetPath)
                    .Where(p => !p.EndsWith("/" + JsonKey + ".prefab")).Select(AssetDatabase.LoadAssetAtPath<GameObject>))) R(r.name, r.ok, r.detail);
#endif
            }
            finally { Object.DestroyImmediate(inst); }
            bool all = rows.All(r => r.ok);
            foreach (var r in rows) L($"CHECK {(r.ok ? "PASS" : "FAIL")} {r.name}: {r.detail}");
            lastCheck = $"{rows.Count(r => r.ok)}/{rows.Count}";
            L($"CHECK {(all ? "ALL PASS" : "FAILED")} ({lastCheck})");
            return all;
        }

        // ------------------------------------------------------------------ from NimrodBuild.cs (outputs renamed): templates, reflection
        static void DestroyTemplates()
        {
            foreach (var g in tpl.Values) if (g != null) Object.DestroyImmediate(g);
            tpl.Clear(); tplRoots.Clear();
        }

        static Transform TplFind(string spec) // "CAS1:wing1_L"
        {
            var parts2 = spec.Split(':');
            var r = tpl[parts2[0]].transform;
            if (r.name == parts2[1] || parts2[1] == parts2[0]) return r;
            var t = r.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == parts2[1]);
            if (t == null) throw new Exception("template object not found " + spec);
            return t;
        }

        static T TplComp<T>(string spec) where T : Component
        {
            var c = TplFind(spec).GetComponent<T>();
            if (c == null) throw new Exception($"template {spec} has no {typeof(T).Name}");
            return c;
        }

        static AudioSource TplAudio(string spec, string clipName)
        {
            var srcs = TplFind(spec).GetComponents<AudioSource>();
            var a = srcs.FirstOrDefault(s => s.clip != null && s.clip.name.StartsWith(clipName)) ?? (clipName == "" ? srcs.FirstOrDefault() : null);
            if (a == null) throw new Exception($"template audio {spec}/{clipName} not found (have {string.Join(",", srcs.Select(s => s.clip ? s.clip.name : "null"))})");
            return a;
        }

        static T Asset<T>(string rel) where T : Object
        {
            var a = AssetDatabase.LoadAssetAtPath<T>($"{DNS}/{rel}");
            if (a == null) throw new Exception("missing placeholder asset " + rel);
            return a;
        }

        // Copy a stock component onto our object, then drop every reference that points into a stock prefab
        // (our singletons are re-wired; the rest is set explicitly by the caller).
        static T CloneComp<T>(T src, GameObject dst) where T : Component
        {
            var c = dst.AddComponent(src.GetType()) as T;
            EditorUtility.CopySerialized(src, c);
            if (c is Aircraft a) aircraft = a;            // our singletons replace their stock counterparts
            else if (c is ControlsFilter cf) controlsFilter = cf;
            else if (c is WeaponManager w) weaponManager = w;
            Remap(c);
            return c;
        }

        static void Remap(Object c)
        {
            var so = new SerializedObject(c);
            var it = so.GetIterator();
            bool enter = true, changed = false;
            while (it.Next(enter))
            {
                enter = true;
                if (it.propertyType != SerializedPropertyType.ObjectReference) continue;
                if (it.propertyPath == "m_Script" || it.propertyPath == "m_GameObject") continue;
                var v = it.objectReferenceValue;
                if (v == null || !IsTemplateObject(v)) continue;
                Object repl = null;
                if (v is Aircraft || v is Unit) repl = aircraft;
                else if (v is ControlsFilter) repl = controlsFilter;
                else if (v is WeaponManager) repl = weaponManager;
                it.objectReferenceValue = repl; changed = true;
            }
            if (changed) so.ApplyModifiedPropertiesWithoutUndo();
        }

        static bool IsTemplateObject(Object o)
        {
            Transform t = o is GameObject g ? g.transform : o is Component c ? c.transform : null;
            return t != null && tplRoots.Contains(t.root);
        }

        // =================================================================== reflection helpers
        static FieldInfo Fld(Type t, string n)
        {
            for (var x = t; x != null; x = x.BaseType)
            {
                var f = x.GetField(n, BF | BindingFlags.DeclaredOnly);
                if (f != null) return f;
            }
            throw new Exception($"field {t.Name}.{n} not found");
        }
        static void S(object o, string n, object v) => Fld(o.GetType(), n).SetValue(o, v);
        static object G(object o, string n) => Fld(o.GetType(), n).GetValue(o);
        // 1.8.8: the mains steer too now (castoring, GripGear.Castor), so "the tail wheel" = the steering gear that is not braked
        static bool IsTailW(object g) => (bool)G(g, "steering") && !(bool)G(g, "braked");
        static object New(Type t) => Activator.CreateInstance(t, true);
        static Type Elem(FieldInfo f) => f.FieldType.IsArray ? f.FieldType.GetElementType() : f.FieldType.GetGenericArguments()[0];
        static object NewElem(object owner, string field) => New(Elem(Fld(owner.GetType(), field)));
        static void SetSeq(object o, string n, IEnumerable items)
        {
            var f = Fld(o.GetType(), n);
            var list = items.Cast<object>().ToList();
            var et = Elem(f);
            if (f.FieldType.IsArray)
            {
                var a = Array.CreateInstance(et, list.Count);
                for (int i = 0; i < list.Count; i++) a.SetValue(list[i], i);
                f.SetValue(o, a);
            }
            else
            {
                var l = (IList)Activator.CreateInstance(f.FieldType);
                foreach (var x in list) l.Add(x);
                f.SetValue(o, l);
            }
        }

        static Material LitMat(Shader s, string name, Color c, float metal, float smooth)
        {
            var m = new Material(s) { name = name };
            m.SetColor("_BaseColor", c); m.SetColor("_Color", c);
            m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", smooth);
            return m;
        }

        static void Save(Material m, string key)
        {
            AssetDatabase.CreateAsset(m, $"{Folder}/Materials/{m.name}.mat");
            mats[key] = m;
        }


        static Mesh NewMesh(string name, Vector3[] v, int[] tri, Vector2[] uv = null)
        {
            var m = new Mesh { name = name, vertices = v, triangles = tri };
            if (uv != null) m.uv = uv;
            m.RecalculateNormals(); m.RecalculateBounds();
            generatedMeshes.Add(m);
            return m;
        }

        // Convex collider source: the part's own render mesh baked into the part's frame (no stock collider meshes).
        static Mesh BakeCollider(Transform part, string name, params MeshFilter[] mfs)
        {
            var v = new List<Vector3>(); var tri = new List<int>();
            foreach (var mf in mfs)
            {
                var sm = mf.sharedMesh; int b = v.Count;
                foreach (var p in sm.vertices) v.Add(part.InverseTransformPoint(mf.transform.TransformPoint(p)));
                for (int s = 0; s < sm.subMeshCount; s++) tri.AddRange(sm.GetTriangles(s).Select(i => i + b));
            }
            Mesh m;
            if (SupportHullColliders)
            {   // R1b (G0 defect 5: "fus_rear_col ... partial hull will be used"): the B-17G method (B17GBuild.HullSupportPoints): the support points
                // of the vertex cloud in ColliderHullDirs directions; their hull has <= 2n - 4 faces, under PhysX's 255-polygon cap, so the cooked
                // hull is the whole part (a partial hull also moved that part's CoM)
                var hull = HullSupportPoints(v, ColliderHullDirs, name.EndsWith("_R_col"));   // _R: the mirrored direction set, so L / R hulls stay mirror images
                var ht = new List<int>(); for (int i = 1; i + 1 < hull.Count; i++) ht.AddRange(new[] { 0, i, i + 1 });
                m = new Mesh { name = name };
                m.SetVertices(hull); m.SetTriangles(ht, 0); m.RecalculateBounds();
            }
            else
            {
                m = new Mesh { name = name, indexFormat = v.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
                m.SetVertices(v); m.SetTriangles(tri, 0); m.RecalculateBounds();
            }
            generatedMeshes.Add(m);
            return m;
        }

        public const bool SupportHullColliders = true;   // R1b; false = the R1 raw-mesh source (PhysX caps it at 255 polygons: partial hulls)
        public const int ColliderHullDirs = 96;
        static List<Vector3> HullSupportPoints(List<Vector3> v, int n, bool mirrorX = false)
        {
            var dirs = new List<Vector3> { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back };
            float ga = Mathf.PI * (3f - Mathf.Sqrt(5f));
            for (int i = 0; i < n - 6; i++) { float y = 1f - 2f * (i + 0.5f) / (n - 6), r = Mathf.Sqrt(1f - y * y), a = ga * i; dirs.Add(new Vector3((mirrorX ? -1f : 1f) * Mathf.Cos(a) * r, y, Mathf.Sin(a) * r)); }
            var pts = new List<Vector3>();
            foreach (var d in dirs)
            {
                var best = v[0]; float bd = float.MinValue;
                foreach (var p in v) { float x = Vector3.Dot(p, d); if (x > bd) { bd = x; best = p; } }
                if (!pts.Any(q => (q - best).sqrMagnitude < 1e-6f)) pts.Add(best);
            }
            return pts;
        }

        // The tac-screen UI renders to a 1024x512 texture: the map/radar fills u 0-0.79, and the strip u 0.79-1 holds the
        // side panels rotated +90 deg (tacScreen_cricket EngPanel/BasicFlightInstrument/propGauge). The CI-22's screen mesh
        // (COIN_targetScreen) shows the map on one quad and each panel on its own small quad with rotated UVs; a plain 0-1
        // quad shows the panels on their side. This rebuilds a 0-1 screen quad the same way: the map letterboxed on the
        // left, the three panels stacked upright on the right (prop/fuel, engines, attitude top to bottom), and a black
        // backing (submesh 1) behind the gaps.
        // ------------------------------------------------------------------ from A6M2Build.cs (R4 tac screen)
        static Mesh TacScreenMesh(Mesh src, string name)
        {
            var sv = src.vertices; var suv = src.uv;
            int Near(Vector2 q) { int b = 0; for (int i = 1; i < suv.Length; i++) if ((suv[i] - q).sqrMagnitude < (suv[b] - q).sqrMagnitude) b = i; return b; }
            Vector3 o = sv[Near(Vector2.zero)], ex = sv[Near(Vector2.right)] - o, ey = sv[Near(Vector2.up)] - o;
            float W = ex.magnitude, H = ey.magnitude;
            var st = src.GetTriangles(0);
            var n = Vector3.Cross(sv[st[1]] - sv[st[0]], sv[st[2]] - sv[st[0]]).normalized;   // the side the source triangles face
            bool flip = Vector3.Dot(Vector3.Cross(ex, ey), n) < 0;
            const float lift = 0.0006f;   // content sits just in front of the black backing
            // texture regions: (u lo, u hi, v lo, v hi); panels rotated: screen right -> +v, screen up -> -u
            var panels = new[] { (0.802f, 0.983f, 0.718f, 0.979f), (0.801f, 0.985f, 0.390f, 0.697f), (0.789f, 0.983f, 0.025f, 0.341f) };   // attitude u lo 0.802 -> 0.789: live RT dump (1.1.1 test) shows its frame and heading text from u 0.793
            float Aspect((float, float, float, float) r) => (r.Item4 - r.Item3) * 512f / ((r.Item2 - r.Item1) * 1024f);
            float g = 0.004f, sumInv = panels.Sum(p => 1f / Aspect(p));
            float ws = (H - 4 * g) / sumInv;                             // panel column width
            float wm = W - ws - 3 * g, hm = Mathf.Min(H - 2 * g, wm / (0.79f * 1024f / 512f));
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t0 = new List<int>(); var t1 = new List<int>();
            Vector3 P(float x, float y, float z) => o + ex * (x / W) + ey * (y / H) + n * z;
            void Quad(List<int> tris, float x0, float y0, float x1, float y1, float z, Vector2 a, Vector2 b, Vector2 c, Vector2 d)
            {
                int i = v.Count;
                v.Add(P(x0, y0, z)); v.Add(P(x1, y0, z)); v.Add(P(x1, y1, z)); v.Add(P(x0, y1, z));
                uv.Add(a); uv.Add(b); uv.Add(c); uv.Add(d);
                if (flip) tris.AddRange(new[] { i, i + 2, i + 1, i, i + 3, i + 2 }); else tris.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            Quad(t1, 0, 0, W, H, 0, Vector2.zero, Vector2.right, Vector2.one, Vector2.up);
            float my = (H - hm) / 2;
            Quad(t0, g, my, g + wm, my + hm, lift, new Vector2(0.001f, 0), new Vector2(0.791f, 0), new Vector2(0.791f, 1), new Vector2(0.001f, 1));
            float px = W - g - ws, y = H - g;
            foreach (var r in panels)
            {
                float h = ws / Aspect(r);
                // corners (x0,y0),(x1,y0),(x1,y1),(x0,y1) -> (u hi, v lo),(u hi, v hi),(u lo, v hi),(u lo, v lo)
                Quad(t0, px, y - h, px + ws, y, lift, new Vector2(r.Item2, r.Item3), new Vector2(r.Item2, r.Item4), new Vector2(r.Item1, r.Item4), new Vector2(r.Item1, r.Item3));
                y -= h + g;
            }
            var m = new Mesh { name = name };
            m.SetVertices(v); m.SetUVs(0, uv); m.subMeshCount = 2; m.SetTriangles(t0, 0); m.SetTriangles(t1, 1);
            m.RecalculateNormals(); m.RecalculateTangents(); m.RecalculateBounds();
            generatedMeshes.Add(m);
            return m;
        }

        static Mesh QuadMesh(string name, float w, float h)
        {
            return NewMesh(name, new[] { new Vector3(-w, -h, 0), new Vector3(w, -h, 0), new Vector3(w, h, 0), new Vector3(-w, h, 0) },
                new[] { 0, 2, 1, 0, 3, 2 }, new[] { Vector2.zero, Vector2.right, Vector2.one, Vector2.up });
        }

        // ------------------------------------------------------------------ from B25HBuild.cs: model lookup
        static Transform ContractFind(params string[] names)
        {
            var all = root.GetComponentsInChildren<Transform>(true);
            foreach (var n in names) { var t = all.FirstOrDefault(x => x.name == n); if (t != null) return t; }
            return null;
        }

        static Transform Find(string n)
        {
            var t = root.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == n);
            if (t == null) throw new Exception("model object not found: " + n);
            return t;
        }

        static GameObject NewGO(string name, Transform parent, Vector3 worldPos, Quaternion worldRot, int layer = 14)
        {
            var g = new GameObject(name) { layer = layer };
            g.transform.SetParent(parent, false);
            g.transform.SetPositionAndRotation(worldPos, worldRot);
            return g;
        }
        // ------------------------------------------------------------------ from B25HBuild.cs: part renderers
        static IEnumerable<MeshRenderer> PartRenderers(GameObject partGo)
        {
            var result = new List<MeshRenderer>();
            void Walk(Transform t)
            {
                if (t != partGo.transform && t.GetComponent<AeroPart>() != null) return;
                if (t != partGo.transform && partGO.Values.Contains(t.gameObject)) return;
                var r = t.GetComponent<MeshRenderer>(); if (r) result.Add(r);
                foreach (Transform c in t) Walk(c);
            }
            Walk(partGo.transform);
            return result;
        }
        // ------------------------------------------------------------------ from B25HBuild.cs: bounds
        static Bounds WorldBounds(MeshCollider c)
        {
            var b = c.sharedMesh.bounds; var t = c.transform;
            var wb = new Bounds(t.TransformPoint(b.center), Vector3.zero);
            for (int i = 0; i < 8; i++)
                wb.Encapsulate(t.TransformPoint(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1))));
            return wb;
        }

        // ------------------------------------------------------------------ from B25HBuild.cs: particles
        static ParticleSystem CopyParticle(ParticleSystem src, Transform parent, Vector3 pos, string name)
        {
            var g = NewGO(name, parent, pos, parent.rotation * Quaternion.Inverse(src.transform.parent ? src.transform.parent.rotation : Quaternion.identity) * src.transform.rotation);
            g.transform.rotation = src.transform.rotation; // keep the stock emitter's orientation (they are authored in aircraft space)
            var ps = g.AddComponent<ParticleSystem>();
            EditorUtility.CopySerialized(src, ps);
            Remap(ps);
            var psr = g.GetComponent<ParticleSystemRenderer>();
            EditorUtility.CopySerialized(src.GetComponent<ParticleSystemRenderer>(), psr);
            Remap(psr);
            ourParticles.Add(ps);
            return ps;
        }

        // ------------------------------------------------------------------ from B25HBuild.cs: blade damage
        static Mesh TruncatedBlade(Mesh src, float maxY, string name)
        {
            var m = Object.Instantiate(src); m.name = name;
            m.vertices = src.vertices.Select(v => new Vector3(v.x, Mathf.Min(v.y, maxY), v.z)).ToArray();
            m.RecalculateBounds(); generatedMeshes.Add(m);
            return m;
        }
        // ------------------------------------------------------------------ from B25HBuild.cs: mounts + muzzle particles
        // =================================================================== R4M Orkan (design 6.2; R0 tools/me262_ports.py; R2)
        // Unguided: a stock AGR-18 Rocket1 body (Missile + LaserSeeker + MissileNetworkTransform + motor effects) with our mesh, torque 0 and a
        // flat lift curve (Missile.cs:1272-1281: no steering), the LaserSeeker kept for the 20 m tangibility rule (LaserSeeker.Seek) but with no
        // missile warning. Two wooden racks of 12 MountedMissiles (RocketPod1_single:rocket1 copies) = one station of 24 (one WeaponInfo).
        public const float R4MMass = 3.85f, R4MThrust = 2250f, R4MBurn = 0.8f, R4MFuel = 0.815f, R4MFinArea = 0.0107f, R4MYield = 1.0f, R4MPierce = 50f;
        public const float R4MLength = 0.812f, R4MDia = 0.055f, R4MFinSpan = 0.242f, R4MNose = 0.13f, R4MFinChord = 0.11f;
        public const float R4MInfoV0 = 360f, R4MInfoDrag = 0.01f, R4MInfoGrav = 1.0f, R4MFireInterval = 0.03f;
        public const float R4MPK = 0.34f;          // AI salvo = max(floor(damageTolerance / pK), 1) (CombatAI / WeaponInfo.CalcAttacksNeeded): 2 at every fighter and our B-17G (1.0), 4 at AB-4 / SFB-81 / MSB-17 (1.5)
        public const float R4MMinRange = 200f, R4MMaxRange = 600f, R4MMaxAltitude = 15000f, R4MMaxSpeed = 400f, R4MMinAlignment = 3f, R4MInfoBlast = 0f;
        public const float R4MSelfDestructSpeed = 80f, R4MGuidanceDelay = 100f;
        public const int R4MPerRack = 12;
        public const float R4MRackMass = 67f;      // 12 x 3.85 + 21 kg rack (me262_spec.R4M_STORE)
        public const float R4MRackDrag = 0.06f, R4MRackEmptyDrag = 0.03f;   // WeaponMount drag -> part dragArea, which the game counts x0.25 rho V^2 (AeroJob_Math): 0.06 = 0.03 m^2 of q*CdA per rack (R0's 0.03 was q*CdA)
        public const float R4MRailSpan = 0.78f, R4MRailZ = -0.12f, R4MHanger = 0.02f;   // 12 rails across 0.78 m, mirror-symmetric about the hardpoint (one prefab serves L and R), toe 0
        public const float RackTop = 0.045f, RackBottom = -0.040f, RackFore = 0.40f, RackAft = 0.45f;   // board (hardpoint frame): top 4.5 cm into the skin covers the dihedral
        public static readonly (float t, float v, float tin, float tout)[] R4MDragCurve = { (0f, 0.10f, 0f, 0f), (0.35f, 0.60f, 2f, 2f), (1.0f, 1.20f, 0f, 0f) };   // me262_ports.R4M_DRAG_CURVE

        static float R4MRailY => RackBottom - R4MHanger - R4MDia / 2f;
        static float R4MRailX(int i) => -R4MRailSpan / 2f + R4MRailSpan * i / (R4MPerRack - 1);

        // two-sided helpers (no winding risk: airframe-build-lessons)
        static void Quad2(List<Vector3> v, List<int> t, Vector3 a, Vector3 b, Vector3 c, Vector3 d)
        {
            int i = v.Count; v.AddRange(new[] { a, b, c, d });
            t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3, i, i + 2, i + 1, i, i + 3, i + 2 });
            int j = v.Count; v.AddRange(new[] { a, b, c, d });   // own copy for the back face so the normals do not cancel
            for (int k = t.Count - 6; k < t.Count; k++) t[k] += j - i;
        }
        static void Box2(List<Vector3> v, List<int> t, Vector3 lo, Vector3 hi)
        {
            Vector3 P(int x, int y, int z) => new Vector3(x == 0 ? lo.x : hi.x, y == 0 ? lo.y : hi.y, z == 0 ? lo.z : hi.z);
            Quad2(v, t, P(0, 0, 0), P(1, 0, 0), P(1, 1, 0), P(0, 1, 0)); Quad2(v, t, P(0, 0, 1), P(1, 0, 1), P(1, 1, 1), P(0, 1, 1));
            Quad2(v, t, P(0, 0, 0), P(0, 0, 1), P(0, 1, 1), P(0, 1, 0)); Quad2(v, t, P(1, 0, 0), P(1, 0, 1), P(1, 1, 1), P(1, 1, 0));
            Quad2(v, t, P(0, 0, 0), P(1, 0, 0), P(1, 0, 1), P(0, 0, 1)); Quad2(v, t, P(0, 1, 0), P(1, 1, 0), P(1, 1, 1), P(0, 1, 1));
        }

        // R4M mesh, pivot = body centre (Missile linecasts from transform.position), nose +z: ogive nose, cylinder, 8 fins folded along the
        // body (on the rack) or open at the tail (in flight). design 6.2 "two mesh states, no animation".
        public static Mesh R4MMesh(bool finsOpen)
        {
            var v = new List<Vector3>(); var t = new List<int>();
            const int N = 12; float r = R4MDia / 2f, L = R4MLength;
            var prof = new List<(float z, float rr)>();
            for (int i = 0; i <= 6; i++) { float s = i / 6f; prof.Add((L / 2f - R4MNose * (1f - s), r * (1f - (1f - s) * (1f - s)))); }
            prof.Add((-L / 2f, r)); prof.Add((-L / 2f, 0f));
            for (int k = 0; k + 1 < prof.Count; k++)
                for (int j = 0; j < N; j++)
                {
                    float a0 = 2f * Mathf.PI * j / N, a1 = 2f * Mathf.PI * (j + 1) / N;
                    Vector3 R(float z, float rr, float a) => new Vector3(rr * Mathf.Cos(a), rr * Mathf.Sin(a), z);
                    Quad2(v, t, R(prof[k].z, prof[k].rr, a0), R(prof[k].z, prof[k].rr, a1), R(prof[k + 1].z, prof[k + 1].rr, a1), R(prof[k + 1].z, prof[k + 1].rr, a0));
                }
            for (int f = 0; f < 8; f++)
            {
                float a = Mathf.PI / 8f + f * Mathf.PI / 4f; var dir = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f);
                float zr = -L / 2f + R4MFinChord, zt = -L / 2f;
                if (finsOpen)
                    Quad2(v, t, dir * r + Vector3.forward * zr, dir * (R4MFinSpan / 2f) + Vector3.forward * (zt + 0.02f), dir * (R4MFinSpan / 2f) + Vector3.forward * (zt - 0.01f), dir * r + Vector3.forward * zt);
                else   // folded flat along the body, tips forward (the real fins hinge at the tail and lie along the motor tube)
                    Quad2(v, t, dir * r + Vector3.forward * zt, dir * (r + 0.006f) + Vector3.forward * zt, dir * (r + 0.006f) + Vector3.forward * (zt + R4MFinSpan / 2f - r), dir * r + Vector3.forward * (zt + R4MFinSpan / 2f - r));
            }
            return NewMesh(finsOpen ? "ME262_r4m_open" : "ME262_r4m_folded", v.ToArray(), t.ToArray());
        }

        // the wooden rack (R2 placeholder; R3 details it): a board under the hardpoint and one hanger block per rail
        public static Mesh R4MRackMesh()
        {
            var v = new List<Vector3>(); var t = new List<int>();
            float hx = R4MRailSpan / 2f + 0.06f;
            Box2(v, t, new Vector3(-hx, RackBottom, R4MRailZ - RackAft), new Vector3(hx, RackTop, R4MRailZ + RackFore));
            for (int i = 0; i < R4MPerRack; i++)
                Box2(v, t, new Vector3(R4MRailX(i) - 0.01f, R4MRailY + R4MDia / 2f - 0.002f, R4MRailZ - 0.25f), new Vector3(R4MRailX(i) + 0.01f, RackBottom, R4MRailZ + 0.25f));
            return NewMesh("ME262_r4m_rack", v.ToArray(), t.ToArray());
        }

        static AnimationCurve KeyCurve((float t, float v, float tin, float tout)[] k) => new AnimationCurve(k.Select(x => new Keyframe(x.t, x.v, x.tin, x.tout)).ToArray());

        // our rocket object: a fresh GameObject + NetworkIdentity (A6M2 BuildBombObject pattern) with the stock Rocket1 root components and its
        // effect children copied; every reference into the stock template is re-pointed at our copy by object identity (else dropped)
        static GameObject BuildR4MRocket(Mesh body, Material mat)
        {
            var t = tpl["Rocket1"];
            var go = new GameObject("ME262_r4m") { layer = t.layer };
            go.AddComponent<MeshFilter>().sharedMesh = body;
            go.AddComponent<MeshRenderer>().sharedMaterials = new[] { mat };
            var ni = go.AddComponent<Mirage.NetworkIdentity>();
            var map = new Dictionary<Object, Object> { { t, go }, { t.transform, go.transform } };
            var stockMesh = t.GetComponent<MeshFilter>()?.sharedMesh;
            foreach (var c in t.GetComponents<Component>())
            {
                if (c == null || c is Transform) continue;   // missing script
                if (c is MeshFilter) { map[c] = go.GetComponent<MeshFilter>(); continue; }
                if (c is MeshRenderer) { map[c] = go.GetComponent<MeshRenderer>(); continue; }
                if (c is Mirage.NetworkIdentity) { map[c] = ni; continue; }
                var nc = go.GetComponent(c.GetType()); if (nc == null) nc = go.AddComponent(c.GetType());   // RequireComponent may have added it already
                EditorUtility.CopySerialized(c, nc);
                map[c] = nc;
            }
            float zScale = stockMesh != null && stockMesh.bounds.min.z < -0.05f ? (R4MLength / 2f) / -stockMesh.bounds.min.z : 1f;
            foreach (Transform ch in t.transform)
            {
                var cc = Object.Instantiate(ch.gameObject, go.transform, false); cc.name = ch.name;
                var a = ch.GetComponentsInChildren<Component>(true); var b = cc.GetComponentsInChildren<Component>(true);
                for (int i = 0; i < Mathf.Min(a.Length, b.Length); i++) { if (a[i] == null || b[i] == null) continue; map[a[i]] = b[i]; if (a[i] is Transform) map[a[i].gameObject] = b[i].gameObject; }   // missing-script slots come back null
                if (ch.name != "missileCam" && ch.localPosition.z < 0f) cc.transform.localPosition = new Vector3(ch.localPosition.x, ch.localPosition.y, ch.localPosition.z * zScale);   // motor effects at OUR tail
            }
            int missing = 0;   // the Blueprinter export keeps stripped game scripts as missing-script slots; a prefab with one cannot be saved
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) missing += GameObjectUtility.RemoveMonoBehavioursWithMissingScript(tr.gameObject);
            if (missing > 0) L($"R4M rocket: removed {missing} missing-script slots copied from the stock template");
            int repointed = 0, dropped = 0;
            foreach (var c in go.GetComponentsInChildren<Component>(true))
            {
                if (c == null) continue;
                var so = new SerializedObject(c); var it = so.GetIterator(); bool enter = true, chg = false;
                while (it.Next(enter))
                {
                    enter = true;
                    if (it.propertyType != SerializedPropertyType.ObjectReference || it.propertyPath == "m_Script" || it.propertyPath == "m_GameObject") continue;
                    var ov = it.objectReferenceValue;
                    if (ov == null || !IsTemplateObject(ov)) continue;
                    if (map.TryGetValue(ov, out var nv)) { it.objectReferenceValue = nv; repointed++; } else { it.objectReferenceValue = null; dropped++; }
                    chg = true;
                }
                if (chg) so.ApplyModifiedPropertiesWithoutUndo();
            }
            var rb = go.GetComponent<Rigidbody>(); rb.mass = R4MMass;
            var cap = go.GetComponent<CapsuleCollider>();
            if (cap != null) { cap.center = Vector3.zero; cap.direction = 2; cap.radius = R4MDia / 2f; cap.height = R4MLength; }
            var mis = go.GetComponent<Missile>();
            var mso = new SerializedObject(mis);
            void MF(string pth, float val) { var sp = mso.FindProperty(pth); if (sp == null) throw new Exception("Missile has no " + pth); sp.floatValue = val; }
            MF("mass", R4MMass); MF("finArea", R4MFinArea); MF("torque", 0f); MF("blastYield", R4MYield); MF("pierceDamage", R4MPierce);
            var motors = mso.FindProperty("motors"); if (motors == null || !motors.isArray) throw new Exception("Missile has no motors[] (Rocket1 YAML: motors)");
            motors.arraySize = 1;   // one solid motor (Missile.Motor; Rocket1 has one stage)
            MF("motors.Array.data[0].thrust", R4MThrust); MF("motors.Array.data[0].burnTime", R4MBurn); MF("motors.Array.data[0].fuelMass", R4MFuel); MF("motors.Array.data[0].delayTimer", 0f);
            MF("motors.Array.data[0].thrustVectoring", 0f);
            mso.FindProperty("dragCurve").animationCurveValue = KeyCurve(R4MDragCurve);
            mso.FindProperty("liftCurve").animationCurveValue = new AnimationCurve(new Keyframe(0f, 0f, 0f, 0f), new Keyframe(1f, 0f, 0f, 0f));
            var imp = mso.FindProperty("impactFuse"); if (imp != null) imp.boolValue = true;
            mso.ApplyModifiedPropertiesWithoutUndo();
            mis.definition = r4mDef; S(mis, "info", r4mInfo);
            var seek = go.GetComponent<MissileSeeker>();
            if (seek == null) throw new Exception("Rocket1 copy has no seeker (Missile.cs:618: a seeker is mandatory)");
            S(seek, "triggerMissileWarning", false);
            S(seek, "selfDestructAtSpeed", R4MSelfDestructSpeed); S(seek, "guidanceDelay", R4MGuidanceDelay);
            L($"R4M rocket {go.name}: {go.GetComponentsInChildren<Component>(true).Length} components ({string.Join(", ", go.GetComponents<Component>().Select(c => c.GetType().Name))}), " +
              $"children {string.Join(", ", go.transform.Cast<Transform>().Select(c => c.name))}, refs re-pointed {repointed} dropped {dropped}, effects z x{zScale:F2}; " +
              $"mass {R4MMass} thrust {R4MThrust} x {R4MBurn} s fuel {R4MFuel}, torque 0, lift flat, seeker {seek.GetType().Name} warning off");
            return go;
        }

        static GameObject BuildR4MRack(Mesh rack, Mesh folded, Material wood, Material body)
        {
            var go = new GameObject("ME262_r4m_x12");
            var rk = new GameObject("rack"); rk.transform.SetParent(go.transform, false);
            rk.AddComponent<MeshFilter>().sharedMesh = rack; rk.AddComponent<MeshRenderer>().sharedMaterials = new[] { wood };
            var bc = go.AddComponent<BoxCollider>(); bc.center = rack.bounds.center; bc.size = rack.bounds.size;   // stock pods carry a root BoxCollider
            var tb = TplFind("RocketPod1_single:rocket1");
            var mmT = tb.GetComponent<MountedMissile>();
            for (int i = 0; i < R4MPerRack; i++)
            {
                var c = new GameObject($"r4m_{i + 1:00}"); c.transform.SetParent(go.transform, false);
                c.transform.localPosition = new Vector3(R4MRailX(i), R4MRailY, R4MRailZ); c.transform.localRotation = Quaternion.identity;   // toe 0 (design 6.2: symmetric, the pipper stays on the gun line)
                c.AddComponent<MeshFilter>().sharedMesh = folded; c.AddComponent<MeshRenderer>().sharedMaterials = new[] { body };
                var mm = (MountedMissile)c.AddComponent(mmT.GetType()); EditorUtility.CopySerialized(mmT, mm);
                S(mm, "info", r4mInfo); S(mm, "attachedUnit", null);
                try { S(mm, "railLength", 0f); } catch { } try { S(mm, "railDelay", 0f); } catch { }
                if (R5r6cRocketThrow)
                {   // r5r6c: MountedMissile.RailLaunch slides one frame up the rail, then spawns the rocket with + up x railSpeed (MountedMissile.cs:150-163)
                    S(mm, "railDirection", MountedMissile.RailDirection.Up); S(mm, "railLength", R4MRailThrowLength); S(mm, "railSpeed", R4MRailThrow);
                }
                Remap(mm);
            }
            L($"R4M rack {go.name}: {R4MPerRack} MountedMissiles at x {R4MRailX(0):F3}..{R4MRailX(R4MPerRack - 1):F3}, y {R4MRailY:F3}, z {R4MRailZ:F3} (hardpoint frame, toe 0); board {rack.bounds.size.ToString("F2")}");
            return go;
        }

        static void R4M()
        {
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            Save(LitMat(lit, "ME262_r4m", new Color(0.26f, 0.28f, 0.22f), 0.3f, 0.35f), "r4m");
            Save(LitMat(lit, "ME262_wood", new Color(0.40f, 0.29f, 0.17f), 0f, 0.20f), "wood");
            // info: boresight + missile (gun-style lead pipper for the player, the stock missile attack for the AI), never 'gun', fireInterval > 0
            r4mInfo = Object.Instantiate(Asset<WeaponInfo>("MonoBehaviour/info_rocket1_PLACEHOLDER.asset")); r4mInfo.name = "ME262_r4m_info";
            r4mInfo.weaponName = "R4M Orkan 55mm"; r4mInfo.shortName = "R4M";
            r4mInfo.description = "R4M Orkan 55 mm unguided rockets, twelve on a wooden rack under each wing. Held trigger ripples all 24 in under a second; one hit breaks a bomber.";
            r4mInfo.boresight = true; r4mInfo.missile = true; r4mInfo.gun = false; r4mInfo.laserGuided = false; r4mInfo.bomb = false;
            r4mInfo.fireInterval = R4MFireInterval; r4mInfo.massPerRound = R4MMass;
            r4mInfo.muzzleVelocity = R4MV0Used; r4mInfo.dragCoef = R4MDragUsed; r4mInfo.gravMult = R4MGravUsed;
            r4mInfo.pK = R4MPK; r4mInfo.blastDamage = R4MInfoBlast;
            r4mInfo.targetRequirements.minRange = R4MMinRange; r4mInfo.targetRequirements.maxRange = R4MMaxRange;
            r4mInfo.targetRequirements.maxAltitude = R4MMaxAltitude; r4mInfo.targetRequirements.maxSpeed = R4MMaxSpeedUsed; r4mInfo.targetRequirements.minAlignment = R4MMinAlignment;
            r4mInfo.effectiveness.antiAir = R4MAntiAirUsed; r4mInfo.effectiveness.antiSurface = 0.2f;
            var icon = Path.Combine(RepoUI, "me262_icon_r4m.png");
            if (File.Exists(icon)) S(r4mInfo, "weaponIcon", ImportRepoSprite(icon, "me262_icon_r4m"));
            AssetDatabase.CreateAsset(r4mInfo, Folder + "/ME262_r4m_info.asset");
            r4mDef = Object.Instantiate(Asset<MissileDefinition>("MonoBehaviour/Rocket1_PLACEHOLDER.asset")); r4mDef.name = "ME262_r4m";
            r4mDef.jsonKey = "ME262_r4m"; r4mDef.unitName = "R4M Orkan"; r4mDef.code = "R4M"; ((UnitDefinition)r4mDef).mass = R4MMass; r4mDef.unitPrefab = null;
            AssetDatabase.CreateAsset(r4mDef, Folder + "/ME262_r4m.asset");
            r4mRocketGO = BuildR4MRocket(R4MMesh(true), mats["r4m"]);
            r4mMountGO = BuildR4MRack(R4MRackMesh(), R4MMesh(false), mats["wood"], mats["r4m"]);
            r4mMount = Object.Instantiate(Mount("RocketPod1_single")); r4mMount.name = "ME262_r4m_x12";
            r4mMount.jsonKey = "ME262_r4m_x12"; r4mMount.info = r4mInfo; r4mMount.mountName = "R4M Orkan x12"; r4mMount.ammo = R4MPerRack;
            r4mMount.mass = R4MRackMass; r4mMount.drag = R4MRackDrag; r4mMount.emptyDrag = R4MRackEmptyDrag; r4mMount.RCS = 0.01f; r4mMount.emptyRCS = 0.005f;
            r4mMount.GearSafety = true; r4mMount.GroundSafety = true;      // no launch on the ground / gear down (stock pods)
            r4mMount.prefab = null;
            AssetDatabase.CreateAsset(r4mMount, Folder + "/ME262_r4m_x12.asset");
            var hl = Find("r4m_hardpoint_L"); var hr = Find("r4m_hardpoint_R");
            if (R2cR4MToe)
            {   // toe-in: the left rack turns its nose toward +x, the right toward -x (Unity: +angle about +y turns +z toward +x)
                hl.rotation = Quaternion.AngleAxis(Mathf.Sign(-hl.position.x) * R4MToeUsed, root.transform.up) * hl.rotation;
                hr.rotation = Quaternion.AngleAxis(Mathf.Sign(-hr.position.x) * R4MToeUsed, root.transform.up) * hr.rotation;
                if (R4RocketAim)
                {   // rails raised (nose up = negative angle about the aircraft's right axis; +angle about +x turns +z toward -y)
                    hl.rotation = Quaternion.AngleAxis(-R4MElevUsed, root.transform.right) * hl.rotation;
                    hr.rotation = Quaternion.AngleAxis(-R4MElevUsed, root.transform.right) * hr.rotation;
                }
                L($"R4M toe-in {R4MToeUsed} deg, elevation {R4MElevUsed} deg: left forward {hl.forward.ToString("F4")}, right forward {hr.forward.ToString("F4")}; rails cross the centreline {Mathf.Abs(hl.position.x) / Mathf.Tan(R4MToeUsed * Mathf.Deg2Rad):F0} m ahead (relative path)");
            }
            if (R8GroundRockets) R8RocketMounts();   // R8: Panzerblitz 2 / 3 info, definition, rocket, rack, mount (options 2 and 3 of the same slot)
            setRockets = sets.Count;
            Set(RocketSetName, new[] { r4mMount }.Concat(r8Rockets.Select(x => x.mount)).ToArray(), HP(hl, parts["wing_outer_L"]), HP(hr, parts["wing_outer_R"]));
            L($"R4M: info fireInterval {R4MFireInterval} pK {R4MPK} v0 {R4MV0Used} drag {R4MDragUsed} grav {R4MGravUsed} range {R4MMinRange}-{R4MMaxRange} alt {R4MMaxAltitude} spd {R4MMaxSpeedUsed} antiAir {R4MAntiAirUsed}; " +
              $"mount {r4mMount.ammo} x2, {R4MRackMass} kg, drag {R4MRackDrag} (empty {R4MRackEmptyDrag}), Gear/GroundSafety on; hardpoints {hl.position.ToString("F3")} / {hr.position.ToString("F3")}");
            if (R8Bombs) R8BombSet();                // R8: the 'Bombs' slot on two nose pylons; precludes the rocket slot and the reverse
        }

        static void SaveR4MPrefabs()
        {
            if (r4mRocketGO == null) return;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.6): R4M Missile: proxyFuse off (0.34.6: null fuse until a seeker arms it)
            { var pl = new List<string>(); Port035.PinOldBehaviour(r4mRocketGO, null, pl); Port035.PinOldBehaviour(r4mMountGO, null, pl); foreach (var x in pl) L("R4M " + x); }
#endif
            var bp = PrefabUtility.SaveAsPrefabAsset(r4mRocketGO, $"{Folder}/ME262_r4m_rocket.prefab");
            if (bp == null) throw new Exception("ME262_r4m_rocket.prefab was not saved (see the Unity error above)");
            Object.DestroyImmediate(r4mRocketGO); r4mRocketGO = null;
            r4mDef.unitPrefab = bp; EditorUtility.SetDirty(r4mDef);
            r4mInfo.weaponPrefab = bp; EditorUtility.SetDirty(r4mInfo);    // MountedMissile spawns info.weaponPrefab (MountedMissile.cs:163)
            var mp = PrefabUtility.SaveAsPrefabAsset(r4mMountGO, $"{Folder}/ME262_r4m_x12.prefab");
            if (mp == null) throw new Exception("ME262_r4m_x12.prefab was not saved");
            Object.DestroyImmediate(r4mMountGO); r4mMountGO = null;
            r4mMount.prefab = mp; EditorUtility.SetDirty(r4mMount);
        }

        // =================================================================== R8: ground-attack rockets + 250 kg bombs (design 6.4; docs/me262_r8_history.md, me262_r8_mechanics.md)
        // Game numbers; blender/me262/me262_stores_spec.py holds the same (tools/stub_tests_me262_r8.py keeps them equal). FACT / INF as in the spec.
        public const float PB2Mass = 5.0f, PB2Length = 0.96f, PB2HeadDia = 0.088f, PB2FinArea = 0.024f, PB2Pierce = 1150f, PB2Yield = 0.6f;
        // r8b (code review of r8a): PB2Pierce 550 -> 1150. The stock tank HULL plates are MBT1 950 / Type-12 MBT 600 (turrets 1450 / 700); the 350 / 375
        // values r8a read as side plates are the internal MBT_engine / mbt_turretAmmo boxes. DamageEffects.ArmorPenetrate: damage = (max(cos, 0.5) x pierce
        // - pierceArmor) / pierceTolerance on the FIRST collider hit. 1150: MBT1 hull ~50 HP square on (2-3 hits), Type-12 hull one hit, no turret front;
        // below the stock AGM-48 (1550) and the cluster submunition (1200), above the AGR-18 (800, armour tier 5.1). Mechanics doc 3.1 / 6.
        public const float PB3Mass = 4.0f, PB3Length = 0.85f, PB3HeadDia = 0.055f, PB3FinArea = 0.0107f, PB3Pierce = 300f, PB3Yield = 0.55f;   // r8d (F6): 0.35 -> 0.55, the card prints the yield F0 in kg ('HE 0kg' -> '1kg'); still < PB 2 0.6
        public const int PB2PerRack = 6, PB3PerRack = 12;
        public const float PB2RackMass = 51f, PB3RackMass = 69f, PB2RailShift = 0.32f;      // 6 x 5.0 + 21 / 12 x 4.0 + 21 kg; r8b: 0.12 -> 0.32 m, the 88 mm head + sleeve ahead of the
                                                                                         // hanger blocks and the board lip (at 0.12 they ran 16 mm into the blocks: me262_stores_spec.rack_clearance)
        // sight data + rail throw per rack: tools/flightmodel/me262_r8_rockets.py FITTED (ground attack, stationary target, 160-220 m/s, dive 0-20 deg, 300-600 m)
        public const float PB2InfoV0 = 340f, PB2InfoDrag = 0f, PB2InfoGrav = 1.0f, PB2RailThrow = 0.5f;
        public const float PB3InfoV0 = 400f, PB3InfoDrag = 0f, PB3InfoGrav = 0.8f, PB3RailThrow = 0f;
        // AI: never at aircraft (antiAir 0), beats the MK 108 (antiSurface 0.3) on ground targets; armour tier 6 = MBTs (PB 2), 4 = IFV / SPAAG (PB 3)
        public const float PB2PK = 0.75f, PB3PK = 0.5f, PB2ArmorTier = 6f, PB3ArmorTier = 4f, PB2AntiSurface = 0.6f, PB3AntiSurface = 0.5f;
        public const float ATMinRange = 200f, ATMaxRangeR8a = 1000f, ATMaxAltitude = 100f, ATMaxSpeed = 40f, ATMinAlignmentR8a = 3f;   // r8d: ATMaxRange / ATMinAlignment pick by R8AiGround
        public const float BombMass = 250f, BombLength = 1.64f, PylonMass = 25f, BombMountDrag = 0.08f, BombMountEmptyDrag = 0.03f, BombArmDelay = 1.0f;
        public const float SC250Yield = 200f, SC250Pierce = 350f, SC250FuseDelay = 0f, SC250AntiSurface = 0.5f, SC250ArmorTier = 7f;
        public const float SD250Yield = 120f, SD250Pierce = 1000f, SD250FuseDelay = 0.02f, SD250AntiSurface = 0.45f, SD250ArmorTier = 8f;   // r8b: 900 -> 1000 (Missile.PenetrateObject goes inside only if pierce >= pierceArmor: MBT1 hull 950)
        public const float StoreClearMin = 0.03f, StoreGroundMin = 0.40f;
        const string RepoStores = @"C:\Users\User\Nuclear Option B-25\assets\model_me262\me262_stores.json";

        class R8Rocket
        {
            public string key, label, code, mountName, weaponName, desc; public float mass, length, dia, finArea, pierce, yield, v0, drag, grav, rail, pk, tier, aSurf, rackMass, zShift; public int perRack;
            public WeaponInfo info; public MissileDefinition def; public WeaponMount mount; public GameObject rocketGO, rackGO;
        }
        class R8Bomb
        {
            public string key, label, code, mountName, weaponName, desc; public float yield, pierce, fuse, aSurf, tier, lugBelow;
            public WeaponInfo info; public MissileDefinition def; public WeaponMount mount; public GameObject bombGO, mountGO;
        }
        static readonly List<R8Rocket> r8Rockets = new List<R8Rocket>();
        static readonly List<R8Bomb> r8Bombs = new List<R8Bomb>();
        static readonly List<Transform> r8BombHps = new List<Transform>();
        static Newtonsoft.Json.Linq.JObject storesJson;
        static int setRockets = -1, setBombsR8 = -1;

        static Newtonsoft.Json.Linq.JObject Stores()
        {
            if (storesJson != null) return storesJson;
            if (!File.Exists(RepoStores)) throw new Exception("no store models " + RepoStores + " (run blender/me262/build_me262_stores.py)");
            storesJson = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(RepoStores));
            if ((string)storesJson["meta"]["round"] != "R8") throw new Exception("me262_stores.json is not the R8 store file");
            return storesJson;
        }

        // one Unity mesh from the store file (already in the Unity frame with per-corner normals and UVs; one submesh per material)
        static Mesh StoreMesh(string name)
        {
            var m = Stores()["meshes"][name] ?? throw new Exception("store mesh missing: " + name);
            float[] F(string k) => m[k].Select(x => (float)x).ToArray();
            var v = F("v"); var n = F("n"); var uv = F("uv");
            var mesh = new Mesh { name = name };
            mesh.vertices = Enumerable.Range(0, v.Length / 3).Select(i => new Vector3(v[3 * i], v[3 * i + 1], v[3 * i + 2])).ToArray();
            mesh.normals = Enumerable.Range(0, n.Length / 3).Select(i => new Vector3(n[3 * i], n[3 * i + 1], n[3 * i + 2])).ToArray();
            mesh.uv = Enumerable.Range(0, uv.Length / 2).Select(i => new Vector2(uv[2 * i], uv[2 * i + 1])).ToArray();
            var subs = (Newtonsoft.Json.Linq.JArray)m["sub"];
            mesh.subMeshCount = subs.Count;
            for (int i = 0; i < subs.Count; i++) mesh.SetTriangles(subs[i].Select(x => (int)x).ToArray(), i);
            mesh.RecalculateBounds(); mesh.RecalculateTangents();
            generatedMeshes.Add(mesh);
            return mesh;
        }

        static Material[] StoreMats(string meshName)
        {
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            var res = new List<Material>();
            foreach (var mn in Stores()["meshes"][meshName]["materials"].Select(x => (string)x))
            {
                var mdA = Stores()["materials"][mn];
                if (mdA?["airframe_paint"] != null && (bool)mdA["airframe_paint"])
                {   // r8c: the pylon fairing = the airframe paint (livery) when R8PylonSkin, else its plain fallback colour
                    if (R8PylonSkin) { res.Add(mats["me262_skin"]); continue; }
                }
                if (!mats.ContainsKey(mn))
                {
                    var md = Stores()["materials"][mn]; var rgb = md["rgb"].Select(x => (float)x).ToArray(); var texName = (string)md["texture"];
                    var mat = LitMat(lit, "ME262_" + mn, texName != null ? Color.white : new Color(rgb[0], rgb[1], rgb[2]), (float)md["metal"], (float)md["smooth"]);
                    if (texName != null)
                    {
                        var tx = ImportTex(Path.Combine(RepoTextures, texName + ".png"), texName);
                        mat.SetTexture("_BaseMap", tx); mat.SetTexture("_MainTex", tx);
                    }
                    Save(mat, mn);
                }
                res.Add(mats[mn]);
            }
            return res.ToArray();
        }

        // our rocket object for a Panzerblitz: the BuildR4MRocket recipe with this rocket's numbers (the R4M itself keeps its own builder untouched)
        static GameObject BuildR8Rocket(R8Rocket r, Mesh body, Material[] mt)
        {
            var t = tpl["Rocket1"];
            var go = new GameObject("ME262_" + r.key) { layer = t.layer };
            go.AddComponent<MeshFilter>().sharedMesh = body;
            go.AddComponent<MeshRenderer>().sharedMaterials = mt;
            var ni = go.AddComponent<Mirage.NetworkIdentity>();
            var map = new Dictionary<Object, Object> { { t, go }, { t.transform, go.transform } };
            var stockMesh = t.GetComponent<MeshFilter>()?.sharedMesh;
            foreach (var c in t.GetComponents<Component>())
            {
                if (c == null || c is Transform) continue;
                if (c is MeshFilter) { map[c] = go.GetComponent<MeshFilter>(); continue; }
                if (c is MeshRenderer) { map[c] = go.GetComponent<MeshRenderer>(); continue; }
                if (c is Mirage.NetworkIdentity) { map[c] = ni; continue; }
                var nc = go.GetComponent(c.GetType()); if (nc == null) nc = go.AddComponent(c.GetType());
                EditorUtility.CopySerialized(c, nc);
                map[c] = nc;
            }
            float zScale = stockMesh != null && stockMesh.bounds.min.z < -0.05f ? (r.length / 2f) / -stockMesh.bounds.min.z : 1f;
            foreach (Transform ch in t.transform)
            {
                var cc = Object.Instantiate(ch.gameObject, go.transform, false); cc.name = ch.name;
                var a = ch.GetComponentsInChildren<Component>(true); var b = cc.GetComponentsInChildren<Component>(true);
                for (int i = 0; i < Mathf.Min(a.Length, b.Length); i++) { if (a[i] == null || b[i] == null) continue; map[a[i]] = b[i]; if (a[i] is Transform) map[a[i].gameObject] = b[i].gameObject; }
                if (ch.name != "missileCam" && ch.localPosition.z < 0f) cc.transform.localPosition = new Vector3(ch.localPosition.x, ch.localPosition.y, ch.localPosition.z * zScale);
            }
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) GameObjectUtility.RemoveMonoBehavioursWithMissingScript(tr.gameObject);
            int repointed = 0, dropped = 0;
            foreach (var c in go.GetComponentsInChildren<Component>(true))
            {
                if (c == null) continue;
                var so = new SerializedObject(c); var it = so.GetIterator(); bool enter = true, chg = false;
                while (it.Next(enter))
                {
                    enter = true;
                    if (it.propertyType != SerializedPropertyType.ObjectReference || it.propertyPath == "m_Script" || it.propertyPath == "m_GameObject") continue;
                    var ov = it.objectReferenceValue;
                    if (ov == null || !IsTemplateObject(ov)) continue;
                    if (map.TryGetValue(ov, out var nv)) { it.objectReferenceValue = nv; repointed++; } else { it.objectReferenceValue = null; dropped++; }
                    chg = true;
                }
                if (chg) so.ApplyModifiedPropertiesWithoutUndo();
            }
            var rb = go.GetComponent<Rigidbody>(); rb.mass = r.mass;
            var cap = go.GetComponent<CapsuleCollider>();
            if (cap != null) { cap.center = Vector3.zero; cap.direction = 2; cap.radius = r.dia / 2f; cap.height = r.length; }
            var mis = go.GetComponent<Missile>();
            var mso = new SerializedObject(mis);
            void MF(string pth, float val) { var sp = mso.FindProperty(pth); if (sp == null) throw new Exception("Missile has no " + pth); sp.floatValue = val; }
            MF("mass", r.mass); MF("finArea", r.finArea); MF("torque", 0f); MF("blastYield", r.yield); MF("pierceDamage", r.pierce);
            MF("impactFuseDelay", 0f);                 // shaped charge: the jet goes in at impact (Missile.PenetrateObject -> DamageEffects.ArmorPenetrate)
            var motors = mso.FindProperty("motors"); if (motors == null || !motors.isArray) throw new Exception("Missile has no motors[]");
            motors.arraySize = 1;
            MF("motors.Array.data[0].thrust", R4MThrust); MF("motors.Array.data[0].burnTime", R4MBurn); MF("motors.Array.data[0].fuelMass", R4MFuel); MF("motors.Array.data[0].delayTimer", 0f);
            MF("motors.Array.data[0].thrustVectoring", 0f);
            mso.FindProperty("dragCurve").animationCurveValue = KeyCurve(R4MDragCurve);
            mso.FindProperty("liftCurve").animationCurveValue = new AnimationCurve(new Keyframe(0f, 0f, 0f, 0f), new Keyframe(1f, 0f, 0f, 0f));
            var imp = mso.FindProperty("impactFuse"); if (imp != null) imp.boolValue = true;
            mso.ApplyModifiedPropertiesWithoutUndo();
            mis.definition = r.def; S(mis, "info", r.info);
            var seek = go.GetComponent<MissileSeeker>();
            if (seek == null) throw new Exception("Rocket1 copy has no seeker (a seeker is mandatory)");
            S(seek, "triggerMissileWarning", false);
            S(seek, "selfDestructAtSpeed", R4MSelfDestructSpeed); S(seek, "guidanceDelay", R4MGuidanceDelay);
            L($"R8 rocket {go.name}: refs re-pointed {repointed} dropped {dropped}, effects z x{zScale:F2}; mass {r.mass} fin {r.finArea} pierce {r.pierce} yield {r.yield} fuze 0, motor = R4M");
            return go;
        }

        // the R4M wooden rack (same board mesh: one rack type took R4M, Panzerblitz and R 4 HL rounds, history 1) loaded on every (12 / perRack)-th rail
        static GameObject BuildR8Rack(R8Rocket r, Mesh rack, Mesh folded, Material wood, Material[] body)
        {
            var go = new GameObject($"ME262_{r.key}_x{r.perRack}");
            var rk = new GameObject("rack"); rk.transform.SetParent(go.transform, false);
            rk.AddComponent<MeshFilter>().sharedMesh = rack; rk.AddComponent<MeshRenderer>().sharedMaterials = new[] { wood };
            var bc = go.AddComponent<BoxCollider>(); bc.center = rack.bounds.center; bc.size = rack.bounds.size;
            var mmT = TplFind("RocketPod1_single:rocket1").GetComponent<MountedMissile>();
            int n = 0;
            foreach (var i in R8RailIndices(r.perRack))
            {
                var c = new GameObject($"{r.key}_{++n:00}"); c.transform.SetParent(go.transform, false);
                c.transform.localPosition = new Vector3(R4MRailX(i), R4MRailY, R4MRailZ + r.zShift); c.transform.localRotation = Quaternion.identity;
                c.AddComponent<MeshFilter>().sharedMesh = folded; c.AddComponent<MeshRenderer>().sharedMaterials = body;
                var mm = (MountedMissile)c.AddComponent(mmT.GetType()); EditorUtility.CopySerialized(mmT, mm);
                S(mm, "info", r.info); S(mm, "attachedUnit", null);
                try { S(mm, "railLength", 0f); } catch { } try { S(mm, "railDelay", 0f); } catch { }
                if (r.rail > 0f) { S(mm, "railDirection", MountedMissile.RailDirection.Up); S(mm, "railLength", R4MRailThrowLength); S(mm, "railSpeed", r.rail); }
                Remap(mm);
            }
            L($"R8 rack {go.name}: {go.GetComponentsInChildren<MountedMissile>(true).Length} MountedMissiles on rails [{string.Join(",", R8RailIndices(r.perRack))}] (z shift {r.zShift}), rail throw {r.rail} m/s");
            return go;
        }

        // rails that carry a rocket: mirror-symmetric about the rack centre (one prefab serves both wings; me262_stores_spec.rail_indices).
        // r8a's first build used every second rail (0..10) and its CHECK row failed it as lopsided.
        public static int[] R8RailIndices(int perRack)
        {
            int step = R4MPerRack / perRack;
            var half = Enumerable.Range(0, perRack / 2).Select(k => k * step).ToList();
            return half.Concat(half.Select(i => R4MPerRack - 1 - i)).Distinct().OrderBy(i => i).ToArray();
        }

        static void R8RocketMounts()
        {
            Stores();
            var specs = new[]
            {
                new R8Rocket { key = "pb2", label = "Panzerblitz 2", code = "PB2", mountName = "Panzerblitz 2 (8.8 cm HL) x6", weaponName = R8Names ? "Panzerblitz 2 (8.8 cm HL)" : "Panzerblitz 2 88mm HL",
                    desc = "Panzerblitz 2 anti-tank rockets: the R4M motor with the 8.8 cm Panzerschreck shaped-charge head under a ballistic cap, six on each wing rack. " +
                           "A late-war trial weapon (no record of Me 262 use): goes through a battle tank's hull on a square hit, not its turret front; small blast.",
                    mass = PB2Mass, length = PB2Length, dia = PB2HeadDia, finArea = PB2FinArea, pierce = PB2Pierce, yield = PB2Yield, v0 = PB2InfoV0, drag = PB2InfoDrag, grav = PB2InfoGrav,
                    rail = PB2RailThrow, pk = PB2PK, tier = PB2ArmorTier, aSurf = PB2AntiSurface * AiGroundScale, rackMass = PB2RackMass, zShift = PB2RailShift, perRack = PB2PerRack },
                new R8Rocket { key = "pb3", label = "Panzerblitz 3", code = "PB3", mountName = "Panzerblitz 3 (5.5 cm HL) x12", weaponName = R8Names ? "Panzerblitz 3 (5.5 cm HL)" : "Panzerblitz 3 55mm HL",
                    desc = "Panzerblitz 3 anti-tank rockets: the R4M with its 55 mm head made a shaped charge, twelve on each wing rack. A late-war prototype (no record of Me 262 use): " +
                           "goes through light armour (APCs, IFVs, AA vehicles), not a battle tank's.",
                    mass = PB3Mass, length = PB3Length, dia = PB3HeadDia, finArea = PB3FinArea, pierce = PB3Pierce, yield = PB3Yield, v0 = PB3InfoV0, drag = PB3InfoDrag, grav = PB3InfoGrav,
                    rail = PB3RailThrow, pk = PB3PK, tier = PB3ArmorTier, aSurf = PB3AntiSurface * AiGroundScale, rackMass = PB3RackMass, zShift = 0f, perRack = PB3PerRack },
            };
            foreach (var r in specs)
            {
                var info = Object.Instantiate(Asset<WeaponInfo>("MonoBehaviour/info_rocket1_PLACEHOLDER.asset")); info.name = $"ME262_{r.key}_info";
                info.weaponName = r.weaponName; info.shortName = r.code; info.description = r.desc;
                info.boresight = true; info.missile = true; info.gun = false; info.laserGuided = false; info.bomb = false;
                info.fireInterval = R4MFireInterval; info.massPerRound = r.mass;
                info.muzzleVelocity = r.v0; info.dragCoef = r.drag; info.gravMult = r.grav;
                info.pK = r.pk; info.blastDamage = R4MInfoBlast; info.pierceDamage = r.pierce; info.armorTierEffectiveness = r.tier;
                info.targetRequirements.minRange = ATMinRange; info.targetRequirements.maxRange = ATMaxRange; info.targetRequirements.minAltitude = 0f;
                info.targetRequirements.maxAltitude = ATMaxAltitude; info.targetRequirements.maxSpeed = ATMaxSpeed; info.targetRequirements.minAlignment = ATMinAlignment;
                info.targetRequirements.lineOfSight = true;
                info.effectiveness.antiAir = 0f; info.effectiveness.antiSurface = r.aSurf;
                var icon = Path.Combine(RepoUI, $"me262_icon_{r.key}.png");
                if (File.Exists(icon)) S(info, "weaponIcon", ImportRepoSprite(icon, $"me262_icon_{r.key}"));
                AssetDatabase.CreateAsset(info, $"{Folder}/ME262_{r.key}_info.asset");
                var def = Object.Instantiate(Asset<MissileDefinition>("MonoBehaviour/Rocket1_PLACEHOLDER.asset")); def.name = "ME262_" + r.key;
                def.jsonKey = "ME262_" + r.key; def.unitName = r.label; def.code = r.code; ((UnitDefinition)def).mass = r.mass; def.unitPrefab = null;
                AssetDatabase.CreateAsset(def, $"{Folder}/ME262_{r.key}.asset");
                r.info = info; r.def = def;
                r.rocketGO = BuildR8Rocket(r, StoreMesh($"ME262_{r.key}_open"), StoreMats($"ME262_{r.key}_open"));
                r.rackGO = BuildR8Rack(r, R4MRackMesh(), StoreMesh($"ME262_{r.key}_folded"), mats["wood"], StoreMats($"ME262_{r.key}_folded"));
                var mount = Object.Instantiate(Mount("RocketPod1_single")); mount.name = $"ME262_{r.key}_x{r.perRack}";
                mount.jsonKey = mount.name; mount.info = info; mount.mountName = r.mountName; mount.ammo = r.perRack;
                mount.mass = r.rackMass; if (R8MountMass) mount.emptyMass = R8RackEmpty; mount.drag = R4MRackDrag; mount.emptyDrag = R4MRackEmptyDrag; mount.RCS = 0.01f; mount.emptyRCS = 0.005f;
                mount.GearSafety = true; mount.GroundSafety = true; mount.prefab = null;
                AssetDatabase.CreateAsset(mount, $"{Folder}/{mount.name}.asset");
                r.mount = mount;
                r8Rockets.Add(r);
                L($"R8 {r.label}: mount {mount.jsonKey} '{mount.mountName}' {r.perRack} per rack, {r.rackMass} kg; info v0 {r.v0} drag {r.drag} grav {r.grav}, pK {r.pk}, armour tier {r.tier}, " +
                  $"antiSurface {r.aSurf} antiAir 0, range {ATMinRange}-{ATMaxRange}, target alt <= {ATMaxAltitude} speed <= {ATMaxSpeed}");
            }
        }

        // our bomb object: the A6M2 BuildBombObject recipe (stock PAB-250 Missile + OpticalSeekerBomb values, references dropped) with our mesh
        static GameObject BuildR8BombObject(R8Bomb b, Mesh mesh, Material[] mt)
        {
            var t = tpl["bomb_250_1"];
            var go = new GameObject("ME262_" + b.key) { layer = t.layer };
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = mt;
            go.AddComponent<Mirage.NetworkIdentity>();
            var rb = go.AddComponent<Rigidbody>(); EditorUtility.CopySerialized(t.GetComponent<Rigidbody>(), rb); rb.mass = BombMass;
            var cc = go.AddComponent<CapsuleCollider>(); EditorUtility.CopySerialized(t.GetComponent<CapsuleCollider>(), cc);
            var bb = mesh.bounds; cc.center = new Vector3(0f, 0f, bb.center.z); cc.direction = 2; cc.radius = 0.184f * 0.9f; cc.height = bb.size.z;
            var misT = t.GetComponent<Missile>();
            var mis = (Missile)go.AddComponent(misT.GetType());
            EditorUtility.CopySerialized(misT, mis);
            var so = new SerializedObject(mis); var it = so.GetIterator(); bool enter = true;
            while (it.Next(enter)) { enter = true; if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue != null && IsTemplateObject(it.objectReferenceValue)) it.objectReferenceValue = null; }
            so.ApplyModifiedPropertiesWithoutUndo();
            mis.definition = b.def;
            S(mis, "mass", BombMass); S(mis, "blastYield", b.yield); S(mis, "pierceDamage", b.pierce); S(mis, "info", b.info);
            var mso = new SerializedObject(mis); var fd = mso.FindProperty("impactFuseDelay");
            if (fd == null) throw new Exception("Missile has no impactFuseDelay"); fd.floatValue = b.fuse; mso.ApplyModifiedPropertiesWithoutUndo();
            var seekT = t.GetComponent<OpticalSeekerBomb>();
            var seek = (OpticalSeekerBomb)go.AddComponent(seekT.GetType()); EditorUtility.CopySerialized(seekT, seek); S(seek, "missile", mis);
            S(seek, "armDelay", BombArmDelay); S(seek, "altitudeFuseHeight", 0f); S(seek, "triggerMissileWarning", false);
            var mntT = t.GetComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>();
            var mnt = go.AddComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>(); EditorUtility.CopySerialized(mntT, mnt); S(mnt, "Missile", mis);
            L($"R8 bomb object {go.name}: {mesh.vertexCount} v, length {bb.size.z:F2} m, mass {BombMass}, yield {b.yield}, pierce {b.pierce}, fuze delay {b.fuse} s, finArea (stock) {G(mis, "finArea")}, armDelay {BombArmDelay}");
            return go;
        }

        static GameObject BuildR8BombMount(R8Bomb b, Mesh pylon, Material[] pm, Mesh bomb, Material[] bm)
        {
            var go = new GameObject($"ME262_{b.key}_x1");
            var rk = new GameObject("rack"); rk.transform.SetParent(go.transform, false);
            rk.AddComponent<MeshFilter>().sharedMesh = pylon; var rkR = rk.AddComponent<MeshRenderer>(); rkR.sharedMaterials = pm;
            if (R8PylonSkin)
            {   // r8c: the stock gun-pod pattern; WeaponManager puts the current livery on material[0] (the fairing) of every skinnable renderer
                var cm = go.AddComponent<ColorableMount>();
                S(cm, "colorableRenderers", new Renderer[0]); S(cm, "skinnableRenderers", new Renderer[] { rkR });
            }
            var c = new GameObject("bomb (1)"); c.transform.SetParent(go.transform, false);
            c.transform.localPosition = new Vector3(0f, -b.lugBelow, 0f); c.transform.localRotation = Quaternion.identity;
            c.AddComponent<MeshFilter>().sharedMesh = bomb; c.AddComponent<MeshRenderer>().sharedMaterials = bm;
            var bc = c.AddComponent<BoxCollider>(); bc.center = bomb.bounds.center; bc.size = bomb.bounds.size;
            var tb = TplFind("bomb_250_single:bomb");
            var src = tb.GetComponent<AudioSource>();
            if (src != null) { var au = c.AddComponent<AudioSource>(); EditorUtility.CopySerialized(src, au); }
            var mmT = tb.GetComponent<MountedMissile>();
            var mm = (MountedMissile)c.AddComponent(mmT.GetType()); EditorUtility.CopySerialized(mmT, mm);
            S(mm, "info", b.info); S(mm, "attachedUnit", null);
            Remap(mm);
            return go;
        }

        static void R8BombSet()
        {
            var st = Stores();
            var specs = new[]
            {
                new R8Bomb { key = "sc250", label = "SC 250", code = "SC250", mountName = R8Names ? "SC 250 (250 kg GP)" : "SC 250 bomb x1", weaponName = R8Names ? "SC 250 (250 kg GP)" : "SC 250 250kg GP",
                    desc = "SC 250 general-purpose bomb, 250 kg, about half of it explosive: one under each nose pylon, as the Me 262 A-2a carried them. Impact fuze, large blast.",
                    yield = SC250Yield, pierce = SC250Pierce, fuse = SC250FuseDelay, aSurf = SC250AntiSurface * AiGroundScale, tier = SC250ArmorTier },
                new R8Bomb { key = "sd250", label = "SD 250", code = "SD250", mountName = R8Names ? "SD 250 (250 kg SAP)" : "SD 250 bomb x1", weaponName = R8Names ? "SD 250 (250 kg SAP)" : "SD 250 250kg SAP",
                    desc = "SD 250 thick-walled fragmentation bomb, 250 kg: one under each nose pylon. Its heavy case punches into armour and bunkers and bursts a moment later; less blast than the SC 250.",
                    yield = SD250Yield, pierce = SD250Pierce, fuse = SD250FuseDelay, aSurf = SD250AntiSurface * AiGroundScale, tier = SD250ArmorTier },
            };
            foreach (var b in specs)
            {
                var pylon = StoreMesh("ME262_bomb_pylon_" + b.key); var pm = StoreMats("ME262_bomb_pylon_" + b.key);   // r8b: one pylon mesh per bomb (sway braces fitted to its case)
                b.lugBelow = (float)st["hang"][b.key]["lug_below"];
                var info = Object.Instantiate(Asset<WeaponInfo>("MonoBehaviour/info_bomb_250_1_PLACEHOLDER.asset")); info.name = $"ME262_{b.key}_info";
                info.weaponName = b.weaponName; info.shortName = b.code; info.description = b.desc;
                info.bomb = true; info.boresight = false; info.missile = false; info.gun = false; info.laserGuided = false;
                info.massPerRound = BombMass; info.muzzleVelocity = 0f;          // the stock CCIP drops it from the aircraft's own velocity (HUDBombingState)
                info.pierceDamage = b.pierce; info.armorTierEffectiveness = b.tier;
                info.effectiveness.antiAir = 0f; info.effectiveness.antiSurface = b.aSurf;
                var icon = Path.Combine(RepoUI, $"me262_icon_{b.key}.png");
                if (File.Exists(icon)) S(info, "weaponIcon", ImportRepoSprite(icon, $"me262_icon_{b.key}"));
                AssetDatabase.CreateAsset(info, $"{Folder}/ME262_{b.key}_info.asset");
                var def = Object.Instantiate(Asset<MissileDefinition>("MonoBehaviour/Bomb_250_1_PLACEHOLDER.asset")); def.name = "ME262_" + b.key;
                def.jsonKey = "ME262_" + b.key; def.unitName = b.label; def.code = b.code; ((UnitDefinition)def).mass = BombMass; def.length = BombLength; def.unitPrefab = null;
                AssetDatabase.CreateAsset(def, $"{Folder}/ME262_{b.key}.asset");
                b.info = info; b.def = def;
                var bmesh = StoreMesh("ME262_" + b.key); var bmat = StoreMats("ME262_" + b.key);
                b.bombGO = BuildR8BombObject(b, bmesh, bmat);
                b.mountGO = BuildR8BombMount(b, pylon, pm, bmesh, bmat);
                var mount = Object.Instantiate(Mount("bomb_250_single")); mount.name = $"ME262_{b.key}_x1";
                mount.jsonKey = mount.name; mount.info = info; mount.mountName = b.mountName; mount.ammo = 1;
                mount.mass = BombMass + PylonMass; if (R8MountMass) mount.emptyMass = PylonMass; mount.drag = BombMountDrag; mount.emptyDrag = BombMountEmptyDrag; mount.RCS = 0.03f; mount.emptyRCS = 0.01f;
                mount.GearSafety = true; mount.GroundSafety = true; mount.GunAmmo = false; mount.prefab = null;
                AssetDatabase.CreateAsset(mount, $"{Folder}/{mount.name}.asset");
                b.mount = mount;
                r8Bombs.Add(b);
            }
            var hps = new List<Hardpoint>();
            foreach (var side in new[] { "L", "R" })
            {
                var s = st["stations"]["bomb_" + side]; var u = s["unity"].Select(x => (float)x).ToArray(); var part = (string)s["part"];
                if (!parts.ContainsKey(part)) throw new Exception("bomb station part " + part + " is not an AeroPart");
                var hp = NewGO("bomb_hardpoint_" + side, parts[part].transform, root.transform.TransformPoint(new Vector3(u[0], u[1], u[2])), root.transform.rotation);
                r8BombHps.Add(hp.transform);
                hps.Add(HP(hp.transform, parts[part]));
            }
            setBombsR8 = sets.Count;
            Set("Bombs", r8Bombs.Select(x => x.mount).ToArray(), hps.ToArray());
            sets[setRockets].precludingHardpointSets.Add((byte)setBombsR8);    // rockets loaded -> the bomb slot is blocked ("-") and emptied
            sets[setBombsR8].precludingHardpointSets.Add((byte)setRockets);    // bombs loaded -> the rocket slot is blocked and emptied
            L($"R8 bombs: set {setBombsR8} 'Bombs' ({string.Join(", ", r8Bombs.Select(x => $"{x.mount.jsonKey} '{x.mount.mountName}' lug {x.lugBelow:F3} m below the pylon top"))}) on " +
              $"{string.Join(" / ", hps.Select(h => $"{h.transform.name} {h.transform.position.ToString("F3")} on {h.part.name}"))}; precludes set {setRockets} '{sets[setRockets].name}' and the reverse");
        }

        // r8b (code review of r8a) disabled the two ground presets while R8JaboRole was off. r8e (user decision 12-11, R8StockPresets): every preset stays
        // enabled, as on the stock aircraft; AircraftParameters.GetRandomStandardLoadout picks evenly among the presets that are not disabled (FactionHQ AI
        // spawns only), so about half of the AI Me 262s now take ground stores (stock behaviour). The player's loadout screen does not list presets.
        static IEnumerable<StandardLoadout> R8StandardLoadouts()
        {
            var pb2 = r8Rockets.FirstOrDefault(x => x.key == "pb2"); var sc = r8Bombs.FirstOrDefault(x => x.key == "sc250");
            if (pb2 != null)
                yield return new StandardLoadout { Name = "Guns + Panzerblitz 2", FuelRatio = DefaultFuel, disabled = !R8StockPresets && !R8JaboRole,
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                    loadout = Port035.Lo(sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == RocketSetName ? pb2.mount : null)) };
#else
                    loadout = new NuclearOption.SavedMission.Loadout { weapons = sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == RocketSetName ? pb2.mount : null).ToList() } };
#endif
            if (sc != null)
                yield return new StandardLoadout { Name = "Guns + 2 x SC 250", FuelRatio = DefaultFuel, disabled = !R8StockPresets && !R8JaboRole,
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1)
                    loadout = Port035.Lo(sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == "Bombs" ? sc.mount : null)) };
#else
                    loadout = new NuclearOption.SavedMission.Loadout { weapons = sets.Select(s => s.name == "MK 108" ? ammoMk108 : s.name == "Bombs" ? sc.mount : null).ToList() } };
#endif
        }

        static void SaveR8Prefabs()
        {
            foreach (var r in r8Rockets)
            {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.6): rocket Missile: proxyFuse off
                { var pl = new List<string>(); Port035.PinOldBehaviour(r.rocketGO, null, pl); Port035.PinOldBehaviour(r.rackGO, null, pl); foreach (var x in pl) L(r.key + " " + x); }
#endif
                var bp = PrefabUtility.SaveAsPrefabAsset(r.rocketGO, $"{Folder}/ME262_{r.key}_rocket.prefab");
                if (bp == null) throw new Exception($"ME262_{r.key}_rocket.prefab was not saved");
                Object.DestroyImmediate(r.rocketGO); r.rocketGO = null;
                r.def.unitPrefab = bp; EditorUtility.SetDirty(r.def); r.info.weaponPrefab = bp; EditorUtility.SetDirty(r.info);
                var mp = PrefabUtility.SaveAsPrefabAsset(r.rackGO, $"{Folder}/{r.mount.name}.prefab");
                if (mp == null) throw new Exception($"{r.mount.name}.prefab was not saved");
                Object.DestroyImmediate(r.rackGO); r.rackGO = null;
                r.mount.prefab = mp; EditorUtility.SetDirty(r.mount);
            }
            foreach (var b in r8Bombs)
            {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.6): bomb Missile: proxyFuse off
                { var pl = new List<string>(); Port035.PinOldBehaviour(b.bombGO, null, pl); Port035.PinOldBehaviour(b.mountGO, null, pl); foreach (var x in pl) L(b.key + " " + x); }
#endif
                var bp = PrefabUtility.SaveAsPrefabAsset(b.bombGO, $"{Folder}/ME262_{b.key}_bomb.prefab");
                if (bp == null) throw new Exception($"ME262_{b.key}_bomb.prefab was not saved");
                Object.DestroyImmediate(b.bombGO); b.bombGO = null;
                b.def.unitPrefab = bp; EditorUtility.SetDirty(b.def); b.info.weaponPrefab = bp; EditorUtility.SetDirty(b.info);
                var mp = PrefabUtility.SaveAsPrefabAsset(b.mountGO, $"{Folder}/{b.mount.name}.prefab");
                if (mp == null) throw new Exception($"{b.mount.name}.prefab was not saved");
                Object.DestroyImmediate(b.mountGO); b.mountGO = null;
                b.mount.prefab = mp; EditorUtility.SetDirty(b.mount);
            }
        }

        static WeaponMount Mount(string n) => Asset<WeaponMount>($"MonoBehaviour/{n}_PLACEHOLDER.asset");

        public const float EjectAft = 1.2f, EjectDrop = 0.30f;   // R2: case ejector under the nose, ~ the MK 108 breech (gun 1.06 m long) and below the bore
        static ParticleSystem[] CopyMuzzleParticles(Gun template, Transform muzzle)
        {
            var src = (ParticleSystem[])G(template, "muzzleParticles") ?? new ParticleSystem[0];
            if (!MuzzleFxStockPose)
                return src.Where(p => p != null).Select(p => CopyParticle(p, muzzle, muzzle.position, muzzle.name + "_" + p.name)).Select(p => { p.transform.rotation = muzzle.rotation; return p; }).ToArray();
            // R2 (G0b 5: no flash seen from the front, "only spent cases under the nose"): R1 put all four stock emitters AT the port with the port's
            // rotation. The 57 mm pod authors its flash 0.77 m and its smoke 1.07 m ahead of its muzzle, and its 4th emitter is the case ejector
            // (behind the breech, pointing down / sideways). Keep each emitter's pose relative to the stock gun's muzzle; emitters behind the
            // muzzle (the ejector) move to a chute EjectAft behind and EjectDrop below our port, keeping their stock rotation.
            var tm = ((Transform[])G(template, "muzzles"))?.FirstOrDefault(t => t != null) ?? template.transform;
            var outl = new List<ParticleSystem>();
            foreach (var p in src.Where(p => p != null))
            {
                var relPos = tm.InverseTransformPoint(p.transform.position);
                var relRot = Quaternion.Inverse(tm.rotation) * p.transform.rotation;
                bool eject = relPos.z < -0.05f;
                if (eject) relPos = new Vector3(0f, -EjectDrop, -EjectAft);
                var ps = CopyParticle(p, muzzle, muzzle.TransformPoint(relPos), muzzle.name + "_" + p.name);
                ps.transform.position = muzzle.TransformPoint(relPos);
                ps.transform.rotation = muzzle.rotation * relRot;
                L($"muzzle fx {ps.name}: {(eject ? "case ejector" : "muzzle")} at {relPos.ToString("F2")} from {muzzle.name} (stock {tm.InverseTransformPoint(p.transform.position).ToString("F2")}), space {p.main.simulationSpace}");
                outl.Add(ps);
            }
            return outl.ToArray();
        }

        // R2c: the copied 57 mm emitters cut to a 30 mm look; the case chute moves outside the nose hull
        static ParticleSystem[] Muzzle30mm(ParticleSystem[] src, Transform port)
        {
            var keep = new List<ParticleSystem>();
            foreach (var p in src)
            {
                var main = p.main; var em = p.emission;
                if (p.name.EndsWith("_muzzleSmoke2")) { ourParticles.Remove(p); Object.DestroyImmediate(p.gameObject); continue; }   // the 15/s smoke loop
                if (p.name.EndsWith("_muzzleFlash"))
                {
                    main.startSize3D = false; main.startSize = R4SmallFlash ? new ParticleSystem.MinMaxCurve(Mk108FlashMinR4, Mk108FlashMaxR4) : new ParticleSystem.MinMaxCurve(Mk108FlashMin, Mk108FlashMax);
                    SetFirstBurst(em, Mk108FlashCount);
                    p.transform.position = port.TransformPoint(new Vector3(0f, 0f, R4SmallFlash ? Mk108FlashAheadR4 : Mk108FlashAhead));
                }
                else if (p.name.EndsWith("_muzzleSmoke"))
                {
                    main.startSize3D = false; main.startSize = new ParticleSystem.MinMaxCurve(Mk108SmokeSize);
                    main.startLifetime = new ParticleSystem.MinMaxCurve(Mk108SmokeLifeMin, Mk108SmokeLifeMax);
                    main.startSpeed = new ParticleSystem.MinMaxCurve(Mk108SmokeSpeedMin, Mk108SmokeSpeedMax);
                    SetFirstBurst(em, Mk108SmokeCount);
                    var rot = em.rateOverTime; rot.constant = 0f; em.rateOverTime = rot;
                    p.transform.position = port.TransformPoint(new Vector3(0f, 0f, Mk108SmokeAhead));
                }
                else if (p.name.EndsWith("_ejection"))
                {
                    main.startSize3D = false; main.startSize = new ParticleSystem.MinMaxCurve(Mk108CaseSize);
                    main.startLifetime = new ParticleSystem.MinMaxCurve(Mk108CaseLife);
                    var sub = p.subEmitters; sub.enabled = false;              // no per-case smoke trail
                    p.transform.position = CaseChute(port);
                }
                if (R3MuzzleBillboard && !p.name.EndsWith("_ejection"))
                {
                    var pr = p.GetComponent<ParticleSystemRenderer>();
                    pr.renderMode = ParticleSystemRenderMode.Billboard; pr.velocityScale = 0f; pr.cameraVelocityScale = 0f; pr.lengthScale = 1f;
                    var lights = p.lights; lights.enabled = false;
                    if ((R3MuzzleSmokeLocal || R3bSmokeLocal) && p.name.EndsWith("_muzzleSmoke")) { var mm = p.main; mm.simulationSpace = ParticleSystemSimulationSpace.Local; }
                }
                L($"muzzle fx {p.name}: R2c 30 mm look, size {p.main.startSize.constantMin:F2}-{p.main.startSize.constantMax:F2}, life {p.main.startLifetime.constantMin:F2}-{p.main.startLifetime.constantMax:F2}, at {port.InverseTransformPoint(p.transform.position).ToString("F2")} from {port.name}");
                keep.Add(p);
            }
            var small = keep.FirstOrDefault(q => q.name.EndsWith("_muzzleFlash"));
            if (R5r6dExtFlash && small != null)
            {   // r5r6d: the outside flash (R3b size / place) on the exterior renderer list only (Aircraft.SetCockpitRenderers hides it in the cockpit view)
                var xg = Object.Instantiate(small.gameObject, small.transform.parent);
                xg.name = small.name + "X";
                var x = xg.GetComponent<ParticleSystem>();
                var xm = x.main; xm.startSize3D = false; xm.startSize = new ParticleSystem.MinMaxCurve(Mk108ExtFlashMin, Mk108ExtFlashMax);
                xm.simulationSpace = ParticleSystemSimulationSpace.Local;
                xg.transform.position = port.TransformPoint(new Vector3(0f, 0f, Mk108ExtFlashAhead)); xg.transform.rotation = small.transform.rotation;
                var xr = xg.GetComponent<ParticleSystemRenderer>();
                xr.renderMode = ParticleSystemRenderMode.Billboard; xr.velocityScale = 0f; xr.cameraVelocityScale = 0f; xr.lengthScale = 1f;
                var xl = x.lights; xl.enabled = false;
                ourParticles.Add(x); extFlashR.Add(xr); keep.Add(x);
                L($"muzzle fx {xg.name}: r5r6d outside flash, size {Mk108ExtFlashMin:F2}-{Mk108ExtFlashMax:F2}, at {port.InverseTransformPoint(xg.transform.position).ToString("F2")} from {port.name}, exterior renderer list only");
            }
            return keep.ToArray();
        }

        static void SetFirstBurst(ParticleSystem.EmissionModule em, int count)
        {
            if (em.burstCount == 0) { em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)count) }); return; }
            var b = em.GetBurst(0); b.count = new ParticleSystem.MinMaxCurve(count); b.cycleCount = 1; em.SetBurst(0, b);
            if (em.burstCount > 1) em.SetBursts(new[] { b });
        }

        // case chute: EjectAft behind the port on the bore line, then straight down (aircraft frame) until outside every convex collider of ours, + CaseChuteClear
        static Vector3 CaseChute(Transform port)
        {
            Physics.SyncTransforms();
            var cols = root.GetComponentsInChildren<MeshCollider>(true).Where(c => c.enabled && c.convex && c.sharedMesh != null).ToList();
            bool Inside(Vector3 q) => cols.Any(c => (c.ClosestPoint(q) - q).sqrMagnitude < 1e-8f);
            var p0 = port.TransformPoint(new Vector3(0f, 0f, -EjectAft)); var down = -root.transform.up; float d = 0f;
            while (d < 3f && Inside(p0 + down * d)) d += 0.01f;
            return p0 + down * (d + CaseChuteClear);
        }

        // ------------------------------------------------------------------ from B25HBuild.cs: lookups
        static Transform TryFind(string n) => n == null ? null : root.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == n);

        // Components that write localEulerAngles ABSOLUTELY (Cockpit.Throttle, HighLiftDevice moving parts) need the
        // driven transform to rest at identity in its parent. If the model object does not, insert a static frame
        // (same pose) and a driven child (identity) above it.
        static Transform DrivenFrame(Transform t)
        {
            if (Quaternion.Angle(t.localRotation, Quaternion.identity) < 0.01f) return t;
            var frame = NewGO(t.name + "_frame", t.parent, t.position, t.rotation, t.gameObject.layer);
            var drv = NewGO(t.name + "_drive", frame.transform, t.position, t.rotation, t.gameObject.layer);
            t.SetParent(drv.transform, true);
            return drv.transform;
        }
        // ------------------------------------------------------------------ from B25HBuild.cs: damage diagram + map icon
        // =================================================================== damage diagram + map icon (generated from our model)
        // Stock pattern (CAS1_statusDisplay.prefab, StatusDisplay.cs, PartStatusDisplay.cs): a 300x300 UI prefab parented to
        // FlightHud.statusAnchor; root Image = line-art background (StatusDisplay.aircraftBackground); one Image per part whose
        // GameObject NAME equals the UnitPart's GameObject name (PartStatusDisplay.FindPart); the game sets each part image's
        // green channel/alpha from part hit points (yellow -> red), and a detached part turns (0.7, 0, 0.25). Failure indicators
        // are GameObjects named after IReportDamage failure messages ("LEFT ENGINE FAILURE"...), shown on report.
        // Map icon (UnitDefinition.mapIcon, UnitMapIcon.cs:53): white silhouette on transparent, 256x256, nose up, tinted by IFF.
        const string RepoIcons = @"C:\Users\User\Nuclear Option B-25\assets\ui";       // weapon icons (round 2)
        const string RepoUI = @"C:\Users\User\Nuclear Option B-25\assets\ui_me262";   // no hand art: generated from the model
        static Rect diagramFrame;  // world XZ square drawn by the diagram/icon

        class Raster
        {
            public int n; public float[] depth; public short[] id;
            public Raster(int n) { this.n = n; depth = Enumerable.Repeat(float.NegativeInfinity, n * n).ToArray(); id = Enumerable.Repeat((short)-1, n * n).ToArray(); }
            public void Tri(Vector3 a, Vector3 b, Vector3 c, short pid)
            {
                Vector2 P(Vector3 w) => new Vector2((w.x - diagramFrame.xMin) / diagramFrame.width * n, (w.z - diagramFrame.yMin) / diagramFrame.height * n);
                Vector2 pa = P(a), pb = P(b), pc = P(c);
                float area = (pb.x - pa.x) * (pc.y - pa.y) - (pc.x - pa.x) * (pb.y - pa.y);
                if (Mathf.Abs(area) < 1e-6f) return;
                int x0 = Mathf.Max(0, Mathf.FloorToInt(Mathf.Min(pa.x, Mathf.Min(pb.x, pc.x)))), x1 = Mathf.Min(n - 1, Mathf.CeilToInt(Mathf.Max(pa.x, Mathf.Max(pb.x, pc.x))));
                int y0 = Mathf.Max(0, Mathf.FloorToInt(Mathf.Min(pa.y, Mathf.Min(pb.y, pc.y)))), y1 = Mathf.Min(n - 1, Mathf.CeilToInt(Mathf.Max(pa.y, Mathf.Max(pb.y, pc.y))));
                for (int y = y0; y <= y1; y++)
                    for (int x = x0; x <= x1; x++)
                    {
                        float px = x + 0.5f, py = y + 0.5f;
                        float w0 = ((pb.x - px) * (pc.y - py) - (pc.x - px) * (pb.y - py)) / area;
                        float w1 = ((pc.x - px) * (pa.y - py) - (pa.x - px) * (pc.y - py)) / area;
                        float w2 = 1f - w0 - w1;
                        if (w0 < 0f || w1 < 0f || w2 < 0f) continue;
                        float h = w0 * a.y + w1 * b.y + w2 * c.y;
                        int i = y * n + x;
                        if (h > depth[i]) { depth[i] = h; id[i] = pid; }
                    }
            }
        }

        // world-space (root frame) triangles of one part's own render meshes (not child parts, not cockpit-layer copies, not glass)
        static IEnumerable<(Vector3, Vector3, Vector3)> PartTriangles(AeroPart p)
        {
            foreach (var mr in PartRenderers(p.gameObject))
            {
                if (mr.gameObject.layer == 3) continue;
                var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                if (mr.sharedMaterials.Length > 0 && mats.TryGetValue("propdisc", out var pdm) && mr.sharedMaterials[0] == pdm) continue;
                var m = mf.sharedMesh; var v = m.vertices; var tr = mf.transform;
                var w = v.Select(x => root.transform.InverseTransformPoint(tr.TransformPoint(x))).ToArray();
                for (int s = 0; s < m.subMeshCount; s++)
                {
                    if (s < mr.sharedMaterials.Length && mr.sharedMaterials[s] == mats["glass"]) continue;
                    if (m.GetTopology(s) != MeshTopology.Triangles) continue;
                    var t = m.GetTriangles(s);
                    for (int i = 0; i + 2 < t.Length; i += 3) yield return (w[t[i]], w[t[i + 1]], w[t[i + 2]]);
                }
            }
        }

        // A PNG from the repo (texture worker's UI art) copied into the mod folder and imported as a sprite.
        static Sprite ImportRepoSprite(string src, string name)
        {
            var path = $"{Folder}/Textures/{name}.png";
            File.Copy(src, path, true);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.textureType = TextureImporterType.Sprite; ti.spriteImportMode = SpriteImportMode.Single; ti.alphaIsTransparency = true;
            ti.mipmapEnabled = false; ti.wrapMode = TextureWrapMode.Clamp; ti.spritePixelsPerUnit = 100;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        static Sprite SaveSprite(Color32[] px, int n, string name, bool compress)
        {
            var t = new Texture2D(n, n, TextureFormat.RGBA32, false); t.SetPixels32(px); t.Apply();
            var path = $"{Folder}/Textures/{name}.png";
            File.WriteAllBytes(path, t.EncodeToPNG());
            Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.textureType = TextureImporterType.Sprite; ti.spriteImportMode = SpriteImportMode.Single; ti.alphaIsTransparency = true;
            ti.mipmapEnabled = false; ti.wrapMode = TextureWrapMode.Clamp; ti.spritePixelsPerUnit = 100;
            ti.textureCompression = compress ? TextureImporterCompression.Compressed : TextureImporterCompression.Uncompressed;
            ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        // Supersampled mask -> white RGBA with coverage alpha
        static Color32[] Downsample(Func<int, bool> on, int big, int f)
        {
            int n = big / f; var px = new Color32[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    int c = 0;
                    for (int j = 0; j < f; j++) for (int i = 0; i < f; i++) if (on((y * f + j) * big + x * f + i)) c++;
                    px[y * n + x] = new Color32(255, 255, 255, (byte)(255 * c / (f * f)));
                }
            return px;
        }

        static Sprite statusBackground; static readonly Dictionary<string, Sprite> statusParts = new Dictionary<string, Sprite>(); static Sprite mapIconSprite;
        static readonly Dictionary<string, Vector2> diagramPos = new Dictionary<string, Vector2>(); // part centre in diagram units (-0.5..0.5)

        static void BuildDiagramSprites()
        {
            statusParts.Clear(); diagramPos.Clear();
            var plist = parts.Values.ToList();
            // frame: square around the aircraft's top-down bounds (+4 % margin), centred
            var all = plist.SelectMany(PartTriangles).SelectMany(t => new[] { t.Item1, t.Item2, t.Item3 }).ToList();
            float minX = all.Min(v => v.x), maxX = all.Max(v => v.x), minZ = all.Min(v => v.z), maxZ = all.Max(v => v.z);
            float S = Mathf.Max(maxX - minX, maxZ - minZ) * 1.04f;
            diagramFrame = new Rect((minX + maxX) / 2 - S / 2, (minZ + maxZ) / 2 - S / 2, S, S);
            L($"diagram frame: {S:F2} m square centred ({diagramFrame.center.x:F2}, {diagramFrame.center.y:F2}); aircraft span {maxX - minX:F2} m, length {maxZ - minZ:F2} m");

            // union (depth-sorted part ids) at 1024 -> outline at 512 (part boundaries + silhouette edge)
            const int BIG = 1024;
            var u = new Raster(BIG);
            for (short k = 0; k < plist.Count; k++) foreach (var (a, b, c) in PartTriangles(plist[k])) u.Tri(a, b, c, k);
            bool Edge(int i)
            {
                int x = i % BIG, y = i / BIG, me = u.id[i];
                if (me < 0) return false;
                for (int d = 1; d <= 2; d++)
                    foreach (var (dx, dy) in new[] { (d, 0), (-d, 0), (0, d), (0, -d) })
                    {
                        int xx = x + dx, yy = y + dy;
                        if (xx < 0 || yy < 0 || xx >= BIG || yy >= BIG) return true;
                        if (u.id[yy * BIG + xx] != me) return true;
                    }
                return false;
            }
            var bgPx = Downsample(Edge, BIG, 2);
            for (int i = 0; i < bgPx.Length; i++) bgPx[i].a = (byte)Mathf.Min(255, bgPx[i].a * 2);
            // texture worker's diagram art (assets/ui) when present: fitted bbox-to-bbox onto the same frame
            var art = Directory.Exists(RepoUI) && !File.Exists(Path.Combine(RepoUI, "me262_status_layout.json")) ? Directory.GetFiles(RepoUI, "*.png").FirstOrDefault(f => { var n = Path.GetFileName(f).ToLowerInvariant(); return n.Contains("diagram") || n.Contains("status") || n.Contains("damage"); }) : null;
            if (art != null)
            {
                var fitted = FitArt(art, 512, u, BIG);
                if (fitted != null) { bgPx = fitted; L($"status background: texture worker art {Path.GetFileName(art)} (bbox-fitted to the model frame)"); }
            }
            else L("status background: generated line art from the model (no assets/ui diagram art)");
            statusBackground = SaveSprite(bgPx, 512, "me262_status", false);

            // one filled sprite per part (256, 2x supersampled)
            const int PB = 512;
            for (short k = 0; k < plist.Count; k++)
            {
                var r = new Raster(PB);
                foreach (var (a, b, c) in PartTriangles(plist[k])) r.Tri(a, b, c, k);
                var px = Downsample(i => r.id[i] >= 0, PB, 2);
                statusParts[plist[k].name] = SaveSprite(px, 256, "me262_status_" + plist[k].name, true);
                // centre of the part's own silhouette, for failure indicators
                double sx = 0, sy = 0; int cnt = 0;
                for (int i = 0; i < r.id.Length; i++) if (r.id[i] >= 0) { sx += i % PB; sy += i / PB; cnt++; }
                diagramPos[plist[k].name] = cnt > 0 ? new Vector2((float)(sx / cnt / PB - 0.5), (float)(sy / cnt / PB - 0.5)) : Vector2.zero;
            }

            // map icon: filled silhouette, 256 (texture worker's icon when present)
            var icon = Path.Combine(RepoUI, "me262_map_icon.png");
            if (File.Exists(icon)) { mapIconSprite = ImportRepoSprite(icon, "me262_mapicon"); L("map icon: texture worker art me262_map_icon.png"); }
            else { mapIconSprite = SaveSprite(Downsample(i => u.id[i] >= 0, BIG, 4), 256, "me262_mapicon", false); L("map icon: generated silhouette from the model"); }
            L($"diagram: background + {statusParts.Count} part sprites + map icon");
        }

        // Load an art PNG, take its opaque bounding box and fit it onto the model silhouette's bounding box in an n x n frame.
        static Color32[] FitArt(string file, int n, Raster u, int big)
        {
            var src = new Texture2D(2, 2, TextureFormat.RGBA32, false);
            if (!src.LoadImage(File.ReadAllBytes(file))) return null;
            var sp = src.GetPixels32(); int w = src.width, h = src.height;
            int ax0 = w, ay0 = h, ax1 = -1, ay1 = -1;
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (sp[y * w + x].a > 20) { ax0 = Mathf.Min(ax0, x); ax1 = Mathf.Max(ax1, x); ay0 = Mathf.Min(ay0, y); ay1 = Mathf.Max(ay1, y); }
            int mx0 = big, my0 = big, mx1 = -1, my1 = -1;
            for (int i = 0; i < u.id.Length; i++) if (u.id[i] >= 0) { int x = i % big, y = i / big; mx0 = Mathf.Min(mx0, x); mx1 = Mathf.Max(mx1, x); my0 = Mathf.Min(my0, y); my1 = Mathf.Max(my1, y); }
            if (ax1 < 0 || mx1 < 0) { Object.DestroyImmediate(src); return null; }
            var px = new Color32[n * n];
            float f = (float)n / big;
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float cx = x + 0.5f, cy = y + 0.5f;
                    if (cx < mx0 * f || cx > (mx1 + 1) * f || cy < my0 * f || cy > (my1 + 1) * f) continue;
                    float fx = Mathf.InverseLerp(mx0 * f, (mx1 + 1) * f, cx), fy = Mathf.InverseLerp(my0 * f, (my1 + 1) * f, cy);
                    int sx = Mathf.Clamp(Mathf.RoundToInt(Mathf.Lerp(ax0, ax1, fx)), 0, w - 1), sy = Mathf.Clamp(Mathf.RoundToInt(Mathf.Lerp(ay0, ay1, fy)), 0, h - 1);
                    var c = sp[sy * w + sx];
                    px[y * n + x] = new Color32(255, 255, 255, c.a); // the game tints: keep white, alpha from the art
                }
            Object.DestroyImmediate(src);
            return px;
        }

        // Our StatusDisplay prefab, built from scratch with the stock CAS1 layout values (CAS1_statusDisplay.prefab: root 300x300,
        // anchor (1,0), pivot (1,-0.05), position (0,-30.1); part images colour (1,1,0,1), redStatusThreshold 30, material
        // Text_additive). The placeholder prefab itself cannot be copied: its UI Image components reference the game's
        // UnityEngine.UI.dll by fileID and are missing scripts in this editor project.
        static readonly string[] FailureIndicators = { FailLeft, FailRight }; // Turbojet.failureMessage of each engine (set in Engines())
        static GameObject BuildStatusDisplayPrefab()
        {
            var uiMat = Asset<Material>("Material/Text_additive_PLACEHOLDER.mat");
            UnityEngine.UI.Image Img(GameObject g, Sprite sp, Color c)
            {
                g.AddComponent<CanvasRenderer>();
                var im = g.AddComponent<UnityEngine.UI.Image>();
                im.sprite = sp; im.color = c; im.material = uiMat; im.raycastTarget = false; im.preserveAspect = true;
                return im;
            }
            var inst = new GameObject("ME262_statusDisplay", typeof(RectTransform)) { layer = 5 };
            var rt = (RectTransform)inst.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(1f, 0f); rt.pivot = new Vector2(1f, -0.05f); rt.sizeDelta = new Vector2(300f, 300f); rt.anchoredPosition = new Vector2(0f, -30.1f);
            var list = new List<PartStatusDisplay>();
            var failures = new List<GameObject>();
            UnityEngine.UI.Image rootImg;
            StatusDisplay sd;
            Vector2 V2(Newtonsoft.Json.Linq.JToken t) => new Vector2((float)t[0], (float)t[1]);
            var layoutPath = Path.Combine(RepoUI, "me262_status_layout.json");
            var covered = new HashSet<string>();
            if (File.Exists(layoutPath))
            {
                // texture worker's art + layout (assets/ui/me262_status_layout.json): stock-style per-part sprites, mirrored L/R
                var lay = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(layoutPath));
                var spriteCache = new Dictionary<string, Sprite>();
                Sprite Spr(string rel)
                {
                    if (rel == null) return null;
                    if (!spriteCache.TryGetValue(rel, out var sp)) spriteCache[rel] = sp = ImportRepoSprite(Path.Combine(RepoUI, rel), Path.GetFileNameWithoutExtension(rel));
                    return sp;
                }
                rootImg = Img(inst, Spr((string)lay["root"]["sprite"]), Color.white);
                sd = inst.AddComponent<StatusDisplay>();
                float thrL = lay["redStatusThreshold"] != null ? (float)lay["redStatusThreshold"] : 30f;
                foreach (var pj in (Newtonsoft.Json.Linq.JArray)lay["parts"])
                {
                    var pn = (string)pj["name"];
                    if (!statusParts.ContainsKey(pn)) { L($"WARN status layout part {pn} is not a part of this build, skipped"); continue; }
                    var g = new GameObject(pn, typeof(RectTransform)) { layer = 5 };
                    var grt = (RectTransform)g.transform; grt.SetParent(rt, false);
                    grt.anchorMin = grt.anchorMax = pj["anchor"] != null ? V2(pj["anchor"]) : new Vector2(0.5f, 0.5f);
                    grt.pivot = pj["pivot"] != null ? V2(pj["pivot"]) : new Vector2(0.5f, 0.5f);
                    grt.sizeDelta = V2(pj["sizeDelta"]); grt.anchoredPosition = V2(pj["anchoredPosition"]);
                    var sc = pj["localScale"]; grt.localScale = new Vector3((float)sc[0], (float)sc[1], (float)sc[2]);
                    var im = Img(g, Spr((string)pj["sprite"]), new Color(1f, 1f, 0f, 1f)); im.preserveAspect = false;
                    list.Add(new PartStatusDisplay { partImage = im, redStatusThreshold = thrL });
                    covered.Add(pn);
                }
                var fl = lay["failure_indicators"] as Newtonsoft.Json.Linq.JArray;
                if (fl != null)
                    foreach (var fj in fl)
                    {
                        var g = new GameObject((string)fj["name"], typeof(RectTransform)) { layer = 5 };
                        var grt = (RectTransform)g.transform; grt.SetParent(rt, false);
                        grt.anchorMin = grt.anchorMax = new Vector2(0.5f, 0.5f);
                        grt.sizeDelta = V2(fj["sizeDelta"]); grt.anchoredPosition = V2(fj["anchoredPosition"]);
                        if (fj["localScale"] != null) { var sc = fj["localScale"]; grt.localScale = new Vector3((float)sc[0], (float)sc[1], (float)sc[2]); }
                        Img(g, null, Color.red).preserveAspect = false;
                        failures.Add(g);
                    }
                L($"status display: texture worker layout ({covered.Count} parts, {failures.Count} failure indicators)");
            }
            else
            {
                rootImg = Img(inst, statusBackground, Color.white);
                sd = inst.AddComponent<StatusDisplay>();
            }
            S(sd, "aircraftBackground", rootImg);
            foreach (var kv in statusParts.Where(k => !covered.Contains(k.Key)).OrderBy(k => k.Key == "ME262" ? 0 : 1))
            {
                if (covered.Count > 0) L($"WARN status layout has no image for part {kv.Key}: using the generated full-frame sprite");
                var g = new GameObject(kv.Key, typeof(RectTransform)) { layer = 5 };
                var grt = (RectTransform)g.transform; grt.SetParent(rt, false);
                grt.anchorMin = Vector2.zero; grt.anchorMax = Vector2.one; grt.sizeDelta = Vector2.zero; grt.anchoredPosition = Vector2.zero; grt.pivot = new Vector2(0.5f, 0.5f);
                list.Add(new PartStatusDisplay { partImage = Img(g, kv.Value, new Color(1f, 1f, 0f, 1f)), redStatusThreshold = 30f });
            }
            SetSeq(sd, "statusDisplays", list);
            foreach (var fname in failures.Count > 0 ? new string[0] : FailureIndicators)
            {
                var g = new GameObject(fname, typeof(RectTransform)) { layer = 5 };
                var grt = (RectTransform)g.transform; grt.SetParent(rt, false);
                grt.anchorMin = grt.anchorMax = new Vector2(0.5f, 0.5f); grt.sizeDelta = new Vector2(10f, 18f);
                var part = fname.StartsWith("LEFT") ? "nacelle_L" : fname.StartsWith("RIGHT") ? "nacelle_R" : "ME262";   // ME262 R1: one indicator per Turbojet failureMessage, on its nacelle
                grt.anchoredPosition = diagramPos.TryGetValue(part, out var dp) ? dp * rt.sizeDelta.x : Vector2.zero;
                Img(g, null, Color.red).preserveAspect = false;
                failures.Add(g);
            }
            SetSeq(sd, "failureIndicators", failures);
            var fnames = string.Join(", ", failures.Select(f => f.name));
            var prefab = PrefabUtility.SaveAsPrefabAsset(inst, Folder + "/ME262_statusDisplay.prefab");
            Object.DestroyImmediate(inst);
            L($"status display prefab: {list.Count} part images, failure indicators {fnames}");
            return prefab;
        }
    }
}
