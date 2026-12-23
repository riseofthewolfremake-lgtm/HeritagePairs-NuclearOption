// LF-40 Zero (Heritage Pairs, the A6M2's modern twin, jsonKey LF40): builds the Blueprinter prefab + assets from our own model
// (blender/lf40/build_lf40.py, which IMPORTS the A6M2 r8o generator) into the family addon folder heritage_pairs/lf40. Design:
// docs/lf40_design.md (0 decisions, 5 systems, 6 weapons, 7 flight model, 8 ground / AI, 12 plugin keys, 13 ship gate, 15 rounds).
//
// Released in 1.9.16 (user approval 2026-12-04 after testing the r7b / r8 dev packs): FamilyBuild.BuildAll builds this aircraft in every build.
// From 2026-11-28 to 1.9.16 it was ship-gated (FamilyBuild.ShipGated, built only for dev packs; memory new-aircraft-ship-gate, design 13).
// The R1 .. R8 flags below keep the values of the r8 dev pack the user flew; "dev-only build" in their comments is that history.
//
//   powershell -File C:\Users\User\nuclearoption-ref\unity.ps1 FamilyBuild.BuildAll family_build          (all eight + pack)
//   powershell -File C:\Users\User\nuclearoption-ref\unity.ps1 LF40Build.BuildOnly lf40_build              (assets + check, no pack)
//
// THIS FILE IS A COPY OF unity/Editor/A6M2Build.cs (A6M2 r8o, released 1.9.15; design 0.1 #1). A6M2Build.cs is never edited (hash lock
// tools/lf40_a6m2_lock.json). Comments that name rounds r1 .. r8o, user reviews or game tests are the A6M2's history and are kept as they
// were; the LF-40 changes are marked "LF-40 R1" with the design section. Round R1 = skeleton (design 15): identity, systems block (5),
// propulsion (7: two TurbineEngines in ONE Transmission driving two ConstantSpeedProps, turnDirection +1 / -1), FBW / AI (7, 8), both
// 30 mm cannon (6.2), the stock TailHook (decision 0), placeholder livery. PLACEHOLDERS in R1, judged in their own rounds: the canopy and
// the cockpit are the A6M2's (R4 builds new ones), the front prop row is the A6M2 blades mirrored (R2), the 30 mm sits on the A6M2 Type 99
// barrels / bodies / empties (R3), the livery is flat (R6), no pylons / stores (R3).
// Round R3 (wings / gear / stores, design 3.5 / 6 / 15 R3): own 30 mm barrels (Blender gun30_*, muzzle / flash empties at the muzzle device)
// and our own HUD icon; four pylons + the centreline with the stock option lists of design 6.1 (hardpoints hp_* on the pylon bottom faces);
// the stock NavLights on flush LED tip lenses; 11 green gear-down strips (stock light_green_off -> slimelight_on with the gear down) and the
// 1.9.14 GearLight1914 lamp on each main strut; main / tail spring and damper scaled for maxWeight 3,900 kg. Every R3 item is behind an R3*
// flag (true in this ship-gated dev-only build for the R7 probes; false restores the R2 build).
// Round R4 (cockpit + canopy, design 3.6 / 4 / 15 R4): the new canopy (blender/lf40/lf40_canopy.py; same object names, hood slide 0.225 m)
// and the glass cockpit kitbashed with single stock parts (blender/lf40/lf40_cockpit.py): the stock pilot figure keeps its stock ejection
// seat (Pilot.ejectionSeat true, the seat that fires is the seat you see), the FS-12 fighter1_joystick / fighter1_throttle meshes (stock
// hotas material) on our cockpit_stick / cockpit_throttle empties (Cockpit.Joystick range 9, Cockpit.Throttle rotation range 6.5, the FS-12
// values), the stock tacScreenDisplay on our display quads (map + the three stock pages of the same render texture, one renderer =
// Cockpit.tacScreenRender = TargetCam.targetScreenRenderer). Flags R4Cockpit / R4Canopy (false restores the R3 build).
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
    public static class LF40Build
    {
        // ------------------------------------------------------------------ paths and identity
        const string ModName = "lf40";
        const string DisplayName = "LF-40 Zero";
        public const string Folder = FamilyBuild.FamilyRoot + "/lf40";
        const string RepoModel = @"C:\Users\User\Nuclear Option B-25\assets\model_lf40\lf40.fbx";
        const string RepoTextures = @"C:\Users\User\Nuclear Option B-25\assets\textures_lf40";
        const string RepoTilesNimrod = @"C:\Users\User\Nuclear Option B-25\assets\textures_nimrod";   // our own fal tiles (Nimrod 1.3.0), reused read-only
        // LF-40 R1: the model keeps the A6M2 r8o livery atlas unchanged (tools/lf40_outline_regression.py "atlas" row), so the A6M2 skin
        // normal / metallic / AO / damage maps, cockpit tiles / atlas / gauges and prop / blur textures are READ here (never written) and
        // imported under lf40_* names; only the liveries are the LF-40's own (flat placeholders; R6 paints the eight of design 9).
        const string RepoTexturesA6M2 = @"C:\Users\User\Nuclear Option B-25\assets\textures_a6m2";
        const string SrcDir = "Assets/LF40Source";
        const string DNS = "Assets/Blueprinter/_donotship";
        public const string JsonKey = "LF40";
        const string LogPath = @"C:\Users\User\nuclearoption-ref\unitylogs\lf40_check_table.txt";
        public static string lastCheck = "";

        // ------------------------------------------------------------------ round-1 flags (ON = in the build for the live probes; false restores a plainer variant)
        const bool SyncMuzzlesAhead = true;     // Type 97 bullet origins 0.19 m ahead of the blade plane (synchroniser; BulletSim linecasts hit our prop trigger otherwise)
        const bool OwnGunInfos = true;          // own WeaponInfo for the Type 97 and Type 99 (copies of Gun7.5mm / Gun20mm_Pod with our values); false = the stock infos
        const bool StockStructure = true;       // 'structure' submeshes drawn with the stock aircraft_structure look (NimrodBuild 1.8.3)
        const bool OwnTailHookMount = true;     // own hook mount with OUR A-frame (rendered: visible stowed in the belly recess)
        const bool AllHangarTypes = true;       // the Mk I hangar set (design 4)
        const bool KeepFlareEjector = true;
        const bool StockHUDExtras = true;       // COIN_HUDExtras
        const bool CrashImpactDamage = true;    // own ImpactDamage on every part (airframe-build-lessons)
        // 1.9.17 (user report on 1.9.16: "the LF-40 air brakes do not open when they should ... throttle can be at 0 and the air brakes still do
        // not pop out"): up to 1.9.16 the LF-40 carried the A6M2's invisible airbrake (a stock Airbrake on the root, drag only, NO transforms), so
        // nothing moved outside. Now two real flank panels on fus_rear, the FD-32 1.9.12 way (FD32Build AirbrakePanels1912): their own small FBX
        // (assets\model_lf40\lf40_airbrake.fbx + lf40_airbrake.json, blender/lf40/run_airbrake_lf40.py; the main model is not rebuilt, the livery atlas
        // is not re-packed), thin plates 4.2 mm proud of the uncut skin carrying the skin's own atlas texels, front-hinged on a vertical hinge line,
        // no collider, not parts; ONE stock Airbrake on the root turns both hinges (Airbrake.cs: opens at throttle exactly 0 - the stock rule; the
        // 1.9.12 - 1.9.16 plugin widening to < 5 % is gone in 1.9.17 - over 1 / openSpeed s, +maxAngle about each hinge's local X, force =
        // dragAmount x rho x V^2 on the root part). Site: y -3.58 .. -4.08 (Blender), z -0.22 .. +0.14: aft of the fuselage emblem, ahead of the
        // fus_rear | fus_tail break. Drag 0.4 = the 1.9.16 invisible value (flown in R7 / R8). false = the 1.9.16 invisible airbrake.
        public const bool AirbrakePanels1917 = true;
        public const float AirbrakeDrag1917 = 0.4f, AirbrakeMaxAngle1917 = 55f, AirbrakeOpenSpeed1917 = 1.0f, AirbrakeMinEdgeOut1917 = 0.15f;
        static readonly string[] AirbrakeSides1917 = { "L", "R" };
        public const bool InvisibleAirbrake = !AirbrakePanels1917;   // 1.9.12 - 1.9.16: stock Airbrake on the root, drag only (memory airbrake-works-on-landing)
        public const float InvisibleAirbrakeDrag = 0.4f, InvisibleAirbrakeOpenSpeed = 1.0f;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.4): 19 = the largest count that keeps AeroPart.CreateJoints on the rigid FixedJoint path (>= 20 = sprung HingeJoint)
        public const int WingSolverIterations = 19;
#else
        public const int WingSolverIterations = 100;  // memory multipart-wing-joint-solver: every joint OWNED by a wing_* part
#endif
        static bool WingSolverOwner(string part) => part.StartsWith("wing_");
        const bool RetractingMains = true;      // inward retraction about the measured axis (design 0.1 #7); false = fixed mains (0.5 deg)
        static readonly float[] WellAotakeDark = { 0.085f, 0.22f, 0.235f };   // r8l: the well ceiling panels (Blender 'well_dark')
        static readonly float[] WellAotake = { 0.17f, 0.42f, 0.44f };   // r8k (r6..r8j: 0.07 / 0.20 / 0.22 - near-black navy under the wing in game)
        const bool InnerWellDoors = true;       // LandingGear.gearDoors: the inner well doors (open 85 deg with the gear down, closed after retraction)
        const bool SplitFlaps = true;           // HighLiftDevice on flap_L/R: visual 60 deg, lift frame 15 deg, deployedArea 1.2 (design 5.3)
        const bool NoNavLights = !R3NavLights;  // A6M2: period tip lenses only (nimrod-user-review-2); LF-40 R3: stock NavLights on the LED lenses
        // ------------------------------------------------------------------ round-1b flags: fixes from the first in-game run of r1 (study\a6m2\r1_game, MODLOG 2026-11-18 09:30;
        // coordinator: speed first, FM changes allowed for these items only). false = the r1 value (each noted on its constant).
        const bool R1bLoads = true;        // spawn mass 1,985 kg vs design 2,350: the game counts only part masses + fuel + ammo (LandingGear.mass is not added,
                                           // LandingGear.cs:507 only subtracts it on a break; no pilot / oil). + pilot 80 (root), oil + engine accessories 150
                                           // (fus_engine), main gear 40 + 40 (wing_inner), tail wheel 8 (fus_tail): parts 1,641 -> 1,959 kg, spawn ~2,300 kg at 80 % fuel;
                                           // CoM 28.8 % MAC (check rule, 70 % fuel) / 29.3 % (80 %) / 30.4 % (full), r1 29.1 %
        const bool R1bTailGear = true;     // tail wheel lost after a 41 m/s grass run + brake 0.5 with no detach line = LandingGear.BreakWheel (compression >
                                           // maxCompression or grass drag > springRate, LandingGear.cs:620): spring 90k -> 150k, damper 7k -> 9k, break 0.20 -> 0.22 of 0.24
                                           // (break load 18 -> 33 kN = 14 x the static 2.4 kN, Nimrod 120k / 9k / 0.27 of 0.31), contactArea 0.02 -> 0.05 (B-25H 1.8.6F)
        const bool R1bTakeoff = true;      // tail up from 23 m/s, elevator full up from 33 m/s could not hold it (a6m2_ground.py): FBW takeoffSpeed 32 -> 15
                                           // (B-17G 1.6.5: the FBW holds the attitude from 15 m/s instead of a neutral elevator to 32) + elevator throw 28 -> 32
        const bool R1bTaxiThrust = true;   // taxi break-away at 33 % throttle: thrust at low throttle = throttle x targetAOA (ConstantSpeedProp.cs:654):
                                           // targetAOA 5 -> 8 (Nimrod / FD-32; COIN 7), bladeEfficiency 0.20 -> 0.24: T/W at 15 % 0.08 -> 0.15 (Nimrod 0.14);
                                           // level speed unchanged in the model (527 km/h at 4,550 m, rpm-limited), SL climb 19.7 -> 20.3 m/s (user Q2: speed wins, climb accepted)
        // ------------------------------------------------------------------ round 2 / 3 (design 2, 3; coordinator brief 2026-11-18)
        const bool Round2Stores = false;   // LF-40 R1: no A6M2 stores (the A6M2 store meshes are taken out of the model and dropped); R3 builds the pylons with stock stores (design 6)
        const bool Kamikaze = false;       // 250 kg special-attack charge, Event Content ("Special" set, precluding Bombs); needs Round2Stores
        const bool OwnWeaponIcons = true;  // own HUD icons for all four weapons (assets/ui/a6m2_icon_*.png, blender/a6m2/make_weapon_icons_a6m2.py)
        const bool OwnGunSounds = true;    // Type 97: the stock 12.7 mm set pitched x1.15 (the Nimrod Vickers keeps it at x1); Type 99: one source, one shot per round, x0.9
        public const float NO6Mass = 60f, NO6Yield = 48f;               // stock unguided rule blastYield = 0.8 x mass (NimrodBuild 1.4.0)
        public const float TokkoMass = 250f, TokkoYield = 200f, TokkoTimeFuse = 0.02f;   // design 3.4: yield 200 = the BlastFrag ceiling; 0.02 s fuse = bursts within ~4 m
        // ------------------------------------------------------------------ round 4 (design 8; coordinator brief 2026-11-18)
        const bool PeriodCockpit = !R4Cockpit;   // our period cockpit (blender/a6m2/a6m2_cockpit.py): dials on the gauge atlas, Type 98 sight, breeches, seat,
                                           // stick (Cockpit.Joystick), throttle (Cockpit.Throttle); every cockpit_* / gauge_* mesh copied onto the cockpit layer
        const bool SlidingHood = true;     // the hood is a stock Canopy: it slides aft (a hinge 8 m below the hood: 3.6 deg = 0.50 m, 16 mm drop) and is
                                           // jettisoned before the bail-out (Aircraft.EjectionSequence); r1-r3 bailed out through the glass (canopies empty)
        public const float HoodSlide = R4Canopy ? 0.225f : 0.50f, HoodPivotDrop = 8.0f;   // LF-40 R4: the R0 slide 0.225 m (design 0.1 #7, 20)
        // ------------------------------------------------------------------ r4b: fixes from the r1b flight test (MODLOG 2e5c376; coordinator brief; top speed untouched)
        const bool R4bPitch = true;   // full aft stick capped at AoA 6-7 deg at 40 m/s EAS, tail up on the roll, flat 178 km/h lift-off: the game's elevator does
                                      // 0.4 x the model's (fit, tools/flightmodel/a6m2_ground.py). Stab wingArea 0.96 -> 0.63 (tail_k 0.33), elevator 0.56 -> 1.12 per
                                      // side: model (game-calibrated) full aft trims to AoA 15 (> limiter 14.5) at 40 m/s EAS, static margin 16 % MAC, tail-low
                                      // lift-off 148 km/h. AeroPart drag of a surface is dragCoef x q x wingArea near zero AoA: the area swap is drag-neutral
        const bool R4bRoll = true;    // roll 89 / 109 / 108 deg/s at 430 / 514 / 596 km/h, no heaviness: the FBW rate loop (target maxRollAngularVel 6, unclamped
                                      // before the lerp, ControlsFilter.cs:287-297) drove full aileron at every speed. maxRollAngularVel 4, maxRollSpeed 1.0,
                                      // rollTightness 0.5: tools/flightmodel/a6m2_roll.py peaks 80 deg/s at 400 km/h, 59 at 600
        const bool R4bFlaps = true;   // flaps 0.39-0.45 at 40 m/s EAS at 4-5 km: HighLiftDevice schedules on aircraft.speed = TAS (HighLiftDevice.cs:84), 51 m/s
                                      // there. speedDeployed 45 -> 50, speedRetracted 55 -> 60 (TAS): full flap at the stall speed up to ~5 km
        public const float StabArea = R4bPitch ? 0.63f : 0.96f, ElevArea = R4bPitch ? 1.12f : 0.56f;
        public const float FbwMaxRollAngVel = R4bRoll ? 4f : 6f, FbwMaxRollSpeed = R4bRoll ? 1.0f : 1.92f, FbwRollTightness = R4bRoll ? 0.5f : 1f;
        const bool ZeroFlares = false;     // r8 (user review 1): every historical aircraft of the pack carries 48 flares (B-25H, Nimrod, B-17G); r1-r7 had 0
        // ------------------------------------------------------------------ r8 (user review 1 of r7b, 2026-11-19)
        // r8c cockpit atlas (coordinator r8c item 3: the cockpit read uniformly lit pale sage; the A6M2 reference is darker and grimier low down): the faces the
        // pilot can see carry a third UV set 'ckatlas' (UV2, blender/a6m2/a6m2_ck_atlas.py); they move to ONE material A6M2_ckatlas = URP Lit with
        // a baked base / normal / metallic-smoothness / occlusion set on UV0 = UV2, the exact form of every stock cockpit material (SFB_cockpit,
        // COIN_cockpit, smallFighter1_cockpit ...: _BaseMap, _BumpMap, _MetallicGlossMap, _OcclusionMap, keywords _METALLICSPECGLOSSMAP _NORMALMAP
        // _OCCLUSIONMAP; study/a6m2/r8c/ckmat.py). AO + grime + wear + frame rivets: blender/a6m2/textures/bake_ck_atlas_a6m2.py. false = r8b tiles.
        public const bool R8cCockpitAtlas = !R4Cockpit;   // LF-40 R4: the A6M2 bake belongs to the A6M2 cockpit (R6 bakes the LF-40's own); tiled materials meanwhile
        static readonly string[] CkAtlasMats = { "interior", "ck_dark", "ck_panel", "ck_gun", "gear", "ck_black", "ck_leather", "ck_blue", "ck_wood", "ck_white" };
        public const bool R8CockpitCanopy = true;  // cockpit view: the exterior canopy hidden (exteriorRenderers), the ck canopy (A6M2 reference cockpit-model stations, own
                                                   // mesh ckcanopy_fixed / ckcanopy_hood) on the cockpit layer; every cockpit-layer glass = faint glass_ck (B-25H 1.8.1
                                                   // lesson: COIN_glass_int darkens the view - the r7b 'opaque black square' sight)
        public const bool R8SightGlass = true;     // Type 98 reflector on its own faint tinted transparent material (A6M2_sightglass, alpha 0.12)
        public const bool R8WingFold = true;       // folding tips: wing_fold_L/R render under a hinge pivot (wing_fold_X_hinge, local X = fold axis, + = tip up);
                                                   // the plugin (A6M2WingFold.cs, config [A6M2] WingFold) folds them on a ground spawn and unfolds them as the stock
                                                   // RotorShaft does for rotor blades (RotorShaft.cs:383-466). No stock fixed-wing fold component exists in 0.34.6.
        public const float WingFoldDeg = 90f;

        // ------------------------------------------------------------------ numbers (design 5.3; tools/flightmodel/a6m2_fm.py)
        // LF-40 R1 propulsion (design 0.1 #2, C1, C5, 7; tools/flightmodel/lf40_fm.py keeps the same numbers - stub row): two TurbineEngines
        // (engine_L / engine_R empties in fus_engine) in the powerSources of ONE stock Transmission (Transmission.cs:44-55 shares the summed power
        // by request), driving two ConstantSpeedProps on prop_aft / prop_fwd with turnDirection +1 / -1 (contra rows; one engine out leaves
        // both rows turning at half power, torque-neutral). nominalPower = one engine's maxPower per row (sum = sum of maxPower).
        public const float EnginePower = 0.90e6f;     // W per engine (lore 2 x 1,000 kW; C5 start 2 x 0.90 MW; F1 settles it)
        public const int Engines = 2;
        public const float EngineRpm = 6000f;         // display rpm (TurbineEngine.maxRPM); power = rpmRatio x maxPower, so the value only scales the gauge
        public const float EngineMinRpm = 1500f, EngineSpoolUp = 3.0f, EngineStartup = 8.0f;
        public const float EngineFuelKgS = 0.10f;     // maxFuelConsumption per engine (quadratic law, design 7)
        public const float EngineIRMin = 0.30f, EngineIRMax = 0.45f;   // per engine: half the A6M2 single-engine 0.6 / 0.9 (design 3.3: two IR sources)
        public const float PropRpm = 1750f;           // rpmLimit per row (design 7)
        public const float RowNominalPower = EnginePower;   // per row: one engine's maxPower
        public const float PropTorqueLimit = 9000f;
        // design C10: two internal turbine UnitParts (per-engine failure); OFF until probe F4 passes - fallback: both engines critical on fus_engine.
        // LF-40 R5: the ON path is built (EngineSubParts): a plain UnitPart turbine_L / turbine_R on a capsule collider round each core inside the
        // cowl (bullets reach it through DamageEffects.ArmorPenetrate's 10-step pass), structuralThreshold -1e6 so it never drops out of the cowl,
        // each engine's criticalParts = { its turbine, fus_engine }, fus_engine mass less 2 x TurbineSubPartMass. Default OFF; env
        // HP_LF40_TURBINE_SUBPARTS=1 turns it on for an offline check build only (the dev pack is built with it off).
        public static readonly bool TurbineSubParts = Environment.GetEnvironmentVariable("HP_LF40_TURBINE_SUBPARTS") == "1";
        public const float TurbineSubPartMass = 90f, TurbineCapsuleR = 0.20f, TurbineCapsuleLen = 0.45f;
        // ------------------------------------------------------------------ LF-40 R5 internals / damage (design 11, 15 R5)
        // R5 finding (Fact, the user's AssetRipper export of COIN.prefab, the templates every LF-40 / A6M2 part is cloned from): CloneComp copies
        // the template's armorProperties, so the parts ALREADY carry the stock CI-22 armour - pierceArmor 20 (rudder / aileron / flap 10),
        // pierceTolerance 3-20 (root 8, fuselage / wings 5), blastTolerance 1-20, fireTolerance 1. Design 11's "tolerances default 1" (the class
        // default) and "the A6M2 sets none, 0" do not hold: with tolerance 1 a 12.7 mm round (pierce 160) would take 120-140 of 100 hp per hit.
        // R5 therefore KEEPS each template's tolerances and sets only what section 11 asks: pierceArmor 40 on the root, 20 on every other part
        // (rudder / aileron / flap 10 -> 20), fireArmor 0 everywhere, fireTolerance 1.4 (laser coating) on fus_engine / wing_inner / wing_mid.
        // Symmetry fix: the stock wing2_R template has pierceTolerance 50 (wing2_L 5); every _R part takes its _L template's tolerances.
        public const bool R5Armour = true;
        public const float RootPierceArmor = 40f, PartPierceArmor = 20f, LaserFireTolerance = 1.4f;
        public static readonly string[] LaserCoated = { "fus_engine", "wing_inner_L", "wing_inner_R", "wing_mid_L", "wing_mid_R" };
        public const bool R5SelfSealing = true;   // FuelTank leakPerHP / maxLeakRate x0.5, ignition pierce / blast thresholds x1.5 (MSB-17 SelfSealing190)
        public const float SealLeak = 0.5f, SealIgnition = 1.5f;
        public const bool R5PropImpact = true;    // design C2: each prop row part its own ImpactDamage (the hub colliders of R2 can now meet the ground)
        public const float PropPartMass = 85f, PropPartJoint = 20000f;   // design 3.2 (one row per part)
        // LF-40 R2: convex hub collider per prop row (design C2). ON in this dev-only (ship-gated) build because probe D4 (shoot one row off)
        // needs it; it is the switch to turn off if the R7 game test shows the rows colliding or jittering. hitPoints is NOT a tunable: the game
        // resets every UnitPart to 100 at spawn (UnitPart.cs:157); a row's shoot-off strength is its joint break force under the
        // structuralThreshold law (AeroPart.cs:555-561), so D4 tunes PropPartJoint (design 3.2 "hp start 150" corrected in R2).
        public static bool HubColliders = true;
        // LF-40 R2: strike trigger HALF thickness. CylinderMesh's third argument is the half thickness, so the A6M2's 0.06f is a 0.12 m
        // trigger (A6M2Build.cs:886); design 3.2 / R0 read it as 0.06 m. 0.12 m triggers stand only 53-60 mm from the other row's hub
        // collider (Unity CHECK, R2 first build); 0.03 gives the design's 0.06 m trigger (~83 / 90 mm, gate >= 80 mm).
        public const float StrikeHalfT = 0.03f;
        public const float RootDragArea = 0.06f, EngineDragArea = 0.04f;  // residual dragArea 0.12 in all (design 7: A6M2 0.10, the contra nose + sensor fairings +0.02)
        public const float AileronAreaScale = 1.35f;  // design C7 / 7: flaperon roll moment ~1.35 x the A6M2 aileron (same outline; area stands in for the moment)
        public const bool FlaperonDroop = false;     // design 7 flaperon droop below ~60 m/s: NOT in R1 / R3 (needs the both-end pivot check, FD-32 lesson, and the F2 probe); carried to R5
        // ------------------------------------------------------------------ LF-40 R3 (design 3.5, 6, 15 R3). Each flag true in this dev-only build (the R7 probes need them);
        // false restores the R2 build. Nothing here has been seen in game.
        public const bool R3Pylons = true;        // Centreline / Inner / Outer Pylons sets with the stock option lists (design 6.1), standard loadouts Escort / Helo hunter / Strike
        public const bool R3NavLights = true;     // stock NavLights on the flush LED tip lenses (navlight_L / _R, under the fold hinge so they fold with the tip)
        public const bool R3GearStrips = true;    // 11 gear-down strips: stock light_green_off, swapped to slimelight_on with the gear down (controlState Never)
        public const bool R3GearLamps = true;     // the 1.9.14 GearLight1914 lamp (stock CI-22 gear light) on each main strut
        public const bool R3GearSpring = true;    // main + tail spring / damper x maxWeight 3,900 / A6M2 2,796 kg (same sag and frequency at the heavier weight)
        public const bool R3OwnIcon = true;       // own 30 mm HUD icon (assets/ui/lf40_icon_30mm.png, blender/lf40/make_weapon_icons_lf40.py)
        public const float R3GearMassRatio = 3900f / 2796f;
        // ------------------------------------------------------------------ LF-40 R4 (cockpit + canopy, design 3.6 / 4 / 15 R4). Dev-only; nothing seen in game.
        public const bool R4Cockpit = true;       // glass cockpit + stock seat / stick / throttle / displays (above); false = the A6M2 period cockpit (R3 build)
        // R4 attempt 2 (visual review of 5c6a53b, "flat dark slab"): the cockpit's stock-art plates (lf40_cockpit.stock_art, Blender material
        // 'ck_art') are drawn with the stock FS-12 cockpit material fighter1_cockpit_interior, REFERENCED (placeholder resolved by the game at
        // load, never copied); their UV0 holds pixel rectangles of its base map. false = ck_art falls back to plain LF40_ck_black.
        public const bool R4bStockArt = true;
        public const bool R4Canopy = true;        // the new canopy (lf40_canopy.py) and its 0.225 m slide; false = the A6M2 hood travel 0.50 m
        public const float R4StickRange = 9f, R4ThrottleRange = 6.5f;   // FS-12 Cockpit values (Fighter1.prefab cockpit_interior: joysticks range 9, throttles rotation range 6.5)
        // design 6.1 option lists by stock jsonKey (no rating field exists; the lists enforce it). The stock pylon mounts keep GearSafety.
        public static readonly string[] CentreStores = { "nuclearBomb1_external", "bomb_500_single", "bomb_250_glide_single" };
        public static readonly string[] InnerStores = { "AAM1_single", "AAM3_double", "AGM1_triple", "Rocket2_4Pod", "bomb_glide1_double_line" };
        public static readonly string[] OuterStores = { "AAM3_single" };
        const float NavLightOutboard = 0.10f, NavLightRange = 0.55f;
        // systems (design 5)
        public const int LF40Flares = 60;
        public const float JammerIntensity = 8f, JammerPowerKW = 50f, JammerCapacitance = 100f;     // stock EW1 built-in jammer values
        public const float PowerMaxCharge = 300f;     // kJ; RadarJammer.Awake adds its capacitance 100 -> 400 kJ on the HUD
        public const float GeneratorKW = 75f;         // per engine at full rpm: chargePerRPM = 75 / maxRPM (PowerSupply: charge += chargePerRPM x rpm x dt)
        public const float PowerChargePerRPM = GeneratorKW / EngineRpm;
        public const float OpticsRange = 10000f, OpticsZoom = 2f;   // TargetDetector (COIN pattern, no radar)
        // FBW / AI / identity (design 1, 7, 8)
        public const float FbwG = 8f, FbwCorner = 110f, FbwRollAngVel = 2.5f, FbwRollSpeed = 70f, FbwRollTight = 1f;
        public const float AiGLimit = 9f, AiMaxSpeed = 192f, AiCorner = 110f, AiTakeoffSpeed = 43f, AiTakeoffDistance = 150f, AiTurningRadius = 250f;
        public const float AiApproachSpeed = 56f, AiLandingSpeed = 46f, AiShortLandingSpeed = 44f, AiCruiseThrottle = 0.6f, AiMinRadarAlt = 60f, AiGroundTurn = 8f;
        public const float MaxWeight = 3900f, EmptyWeight = 1950f, EncMaxSpeed = 690f, EncStall = 136f, Value = 12.5f, RadarSize = 0.3f;
        public const int Rank = 1;
        // design 1 (stock style, ~65 words)
        public const string Description = "A ground-up rebuild of the 1940 carrier fighter, the LF-40 keeps the Zero's lines but replaces the radial with two turboshafts " +
            "driving contra-rotating propellers. Lacking radar, it hunts with datalink, an infrared sensor and heat-seeking missiles, backed by two 30 mm wing " +
            "cannon. Cheap and rugged, it out-turns almost anything in the sky, but every jet can outrun it. It flies from revetments, short strips and carrier decks.";
        // 30 mm cannon (design 6.2): two Guns, one per wing_inner, own WeaponInfo copied from the stock Gun30mm_Chaingun_Turret
        public const float C30Rate = 1650f; public const int C30RoundsPerGun = 120; public const float C30AmmoMass = 204f;
        public const float C30V0 = 805f, C30Pierce = 650f, C30Blast = 0.1f;
        public const int C30TracerRatio = 3;
        public const float EnginePowerA6M2 = 650e3f;  // (the A6M2's, for the record only)
        public const float BladeLength = 1.45f, HubRadius = 0.20f;
        public const float BladeEfficiency = R1bTaxiThrust ? 0.24f : 0.20f, PropTargetAoA = R1bTaxiThrust ? 8f : 5f, PropMoI = 35f;
        public const float WingIncidence = 1.5f, TipIncidence = 1.0f, StabIncidence = 0f;
        public const float AlphaLimiter = 14.5f;     // limiter + incidence = CLmax angle 16 (airframe-build-lessons)
        const float FuelKg = 560f, FuelFusKg = 150f, FuelWingKg = 205f;   // LF-40 R1 (design 7): 700 L Jet-A = 560 kg: root 150 + wing_inner 2 x 205
        const float SpawnLift = 0.03f;
        public const float SpawnForward = 1.35f;     // LiftSpawn1911 check: 0.7 (Mk I) left the rudder 0.32 m short of the Annex backstop margin; probe C1 re-measures
        const float FlapVisualDeg = 60f, FlapLiftDeg = 15f, FlapDeployedArea = 1.2f, FlapSpeedDeployed = R4bFlaps ? 50f : 45f, FlapSpeedRetracted = R4bFlaps ? 60f : 55f;
        // Type 97 7.7 mm (design 2.2)
        public const float T97Rate = 650f; public const int T97Rounds = 500;
        // r8n (user, r8m in game: only ONE Type 97 ever showed fire, R for BDF / L for PALA): Gun.SpawnBullet (Gun.cs 609-634) fires every muzzle each shot
        // but steps ONE tracerSeed per muzzle (tracerSeed++; > tracerRatio -> tracer); Awake seeds it Random.Range(0, 6). Two muzzles + ratio 4 (even)
        // put every tracer on the same muzzle for the whole sortie (seed parity, which follows the map / faction draw order). The other gun fired
        // invisibly. An odd ratio (stock 12.7 mm / FD-32 = 5) alternates the tracers L, R, L, R: 1 tracer per 5 rounds on each barrel.
        public const int T97TracerRatio = 5;
        // Type 99-1 20 mm
        public const float T99Rate = 520f; public const int T99RoundsPerGun = 60;
        public static bool T99FireSoundFix = true;     // r6: see Weapons(); W1 in game: 0 rounds fired before this fix
        // r6 (AI take-off / landing vs the r4b figures): AircraftParameters.takeoffSpeed drives the AI rotation (pull from 0.7 x, AIPilotTakeoffState.cs:97 / 137)
        // and the AI landing speed (AIPilotCombatModes.cs:389 LandingSpeed = takeoffSpeed; AIPilotShortLandingState approach lerp). r4b model: tail-low
        // lift-off 148 km/h = 41 m/s, stall 120 km/h = 33 m/s. 36 m/s put the AI approach at 1.09 x stall; 41 m/s = 1.24 x stall, rotation from 29 m/s.
        public static bool R6AiSpeeds = true; public const float AiTakeoffSpeedR6 = 41f;
        public static bool HoodCanopyOnEject = true;   // r7: Canopy component on the ejection transform (hood centre), not on the 8 m slide hinge
        public static bool PropTipStripes = true;      // r7: red tip stripes painted through the blade's own UV (one material, one renderer per blade)
        // LF-40 R6 (design 9 / 10, docs/lf40_design.md 15 R6): the eight liveries + the LF-40's OWN skin maps (normal / metallic / AO / damage
        // baked on this model by blender/lf40/build_textures_lf40.py), the stock-sampled prop tips + blur, the hook finish (USER 2026-11-29:
        // modern, no yellow tip), the map icon / status display art + layout (blender/lf40/make_ui_lf40.py). false = the R5 build (A6M2 skin
        // maps read only, A6M2 prop tips / blur, yellow hook tip, generated icon / status, one 'ENGINE FAILURE' indicator).
        public static bool R6Liveries = true;
        // LF-40 R6 attempt 2 (visual review of 80b5f2b; memory: no period finish on the modern aircraft): the A6M2 'well' aotake teal (gear-door
        // insides, wheel wells, flap interiors, hook slot), 'well_dark', the 'interior' / 'ck_dark' Mitsubishi cockpit green (inner skin seen
        // through the breaks and bays) and the chrome 'spinner' become modern finishes = blender/lf40/lf40_liv.MODERN (smoothness = 1 - roughness).
        // Material colours only. false = attempt 1 (the A6M2 finishes).
        public static bool R6bFinishes = true;
        public static readonly Dictionary<string, (Color c, float met, float sm)> ModernFinishes = new Dictionary<string, (Color, float, float)> {
            { "well", (new Color(0.70f, 0.71f, 0.72f), 0.10f, 0.45f) }, { "well_dark", (new Color(0.26f, 0.265f, 0.27f), 0.10f, 0.35f) },
            { "interior", (new Color(0.20f, 0.205f, 0.21f), 0.10f, 0.40f) }, { "ck_dark", (new Color(0.14f, 0.145f, 0.15f), 0.10f, 0.40f) },
            { "spinner", (new Color(0.050f, 0.050f, 0.052f), 0.0f, 0.30f) } };   // R6 attempt 3: as dark as the blade composite (sRGB 21/17/13)
        public static readonly string[] R6LiveryNames = { "BDF Gray Camo", "BDF Matte Gray", "BDF Temperate Camo", "BDF Navy Hex",
                                                          "PALA Desert Splinter", "PALA Desert Digital Camo", "PALA Matte Black", "PALA Navy Splinter" };
        // ground stack (Mk I / FD-32 accepted values, design 6)
        const float TailAligning = 8f, TailSteeringLock = -40f;
        const float MainGearFriction = 0.8f, MainBrakeShare = 0.25f, GripFriction = 0.20f, BrakedRolling = 0.20f, GripRolling = 0f;
        const bool SplitMainGear = true, MainCastor = true;
        const float MainCastorRange = 6f, MainCastorAlign = 5f;
        const float GearSpringScale = R3GearSpring ? R3GearMassRatio : 1f;   // LF-40 R3 (design 3.5): same static sag / frequency at maxWeight 3,900 kg
        const float GearMainK = 200000f * GearSpringScale, GearMainC = 20000f * GearSpringScale, GearMainMaxComp = 0.35f, GearMainTravel = 0.40f;
        const float GearTailK = (R1bTailGear ? 150000f : 90000f) * GearSpringScale, GearTailC = (R1bTailGear ? 9000f : 7000f) * GearSpringScale, GearTailMaxComp = R1bTailGear ? 0.22f : 0.20f, GearTailTravel = 0.24f;
        const float GearTailContactArea = 0.05f;     // R1bTailGear (CAS1 gear_F template 0.02)
        public const float FbwTakeoffSpeed = R1bTakeoff ? 15f : 32f, ElevatorThrow = R1bTakeoff ? 32f : 28f;
        public const int FlareCount = LF40Flares;   // LF-40 R1: 60 IR flares (design 5; the A6M2 carries 48)
        const float MainGearDrag = 0.12f;            // per leg, extended (design 5.3: ~0.25 total)
        const float MetalImpactG = 30f, MetalImpactMult = 1f;

        static readonly BindingFlags BF = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        // ------------------------------------------------------------------ part table (design 5.3 areas; masses = a6m2_spec.MASSES)
        enum Lift { Own, Wing, Stab, Fin, Hinge }
        class PartSpec
        {
            public string name, parent, mesh, template; public float mass, wingArea, dragArea, dihedral, incidence; public int airfoil; public Lift lift; public float joint;
            public PartSpec(string n, string p, string m, string t, float mass, float wa, float da, int af, Lift l, float j, float dih = 0f, float inc = float.NaN)
            { name = n; parent = p; mesh = m; template = t; this.mass = mass; wingArea = wa; dragArea = da; airfoil = af; lift = l; joint = j; dihedral = dih; incidence = inc; }
        }
        // airfoils: 0 wing, 1 tail / body, 2 aileron, 3 elevator. Areas per side; wing total 22.47 m^2 (stub: a6m2_fm.py).
        // LF-40 R1 (design 3.2): masses = blender/lf40/lf40_spec.MASSES (the CoM row decides: 27-30 % MAC), two prop parts, residual drag 0.12,
        // flaperon area x1.35 (C7), wing / stab / engine joint break forces x1.5 for 9 g at 2.8 t (the engine joint carries ~1.1 t: 96 kN at 9 g
        // against the A6M2's 90 kN)
        public const float JointScale = 1.5f;
        static List<PartSpec> Parts()
        {
            var l = new List<PartSpec>
            {
                new PartSpec("LF40",       null,         "fus_center", "COIN:COIN",       240, 2.91f, RootDragArea, 0, Lift.Wing, 0, 0f),        // centre section on the root
                new PartSpec("fus_engine", "LF40",       "fus_engine", "COIN:fuselage",   920, 0.30f, EngineDragArea, 1, Lift.Own, 90000 * JointScale),
                new PartSpec("prop_aft",   "fus_engine", null,         "COIN:propHub",    PropPartMass, 0.00f, 0.00f, 1, Lift.Own, PropPartJoint),   // design C2: one row per part,
                new PartSpec("prop_fwd",   "fus_engine", null,         "COIN:propHub",    PropPartMass, 0.00f, 0.00f, 1, Lift.Own, PropPartJoint),   // both jointed to fus_engine
                new PartSpec("fus_rear",   "LF40",       "fus_rear",   "COIN:tailboom_L",  50, 0.40f, 0.01f, 1, Lift.Own, 50000),
                new PartSpec("fus_tail",   "fus_rear",   "fus_tail",   "COIN:tailboom_L",  40, 0.10f, 0.01f, 1, Lift.Own, 30000),
                new PartSpec("fin",        "fus_tail",   "fin",        "COIN:vstab1_L",    12, 0.70f, 0.00f, 1, Lift.Fin, 12000),
                new PartSpec("rudder",     "fin",        "rudder",     "COIN:rudder_L",     8, 0.55f, 0.00f, 1, Lift.Hinge, 8000),
            };
            foreach (var s in new[] { "L", "R" })
            {
                l.Add(new PartSpec("wing_inner_" + s, "LF40",           "wing_inner_" + s, "COIN:wing1_" + s, 190, 3.99f, 0.0f, 0, Lift.Wing, 60000 * JointScale, 5.6f));
                l.Add(new PartSpec("wing_mid_" + s,   "wing_inner_" + s, "wing_mid_" + s,   "COIN:wing2_" + s,  65, 2.78f, 0.0f, 0, Lift.Wing, 45000 * JointScale, 5.6f));
                l.Add(new PartSpec("wing_tip_" + s,   "wing_mid_" + s,   "wing_tip_" + s,   "COIN:wing3_" + s,  14, 0.54f, 0.0f, 0, Lift.Wing, 20000 * JointScale, 5.6f, TipIncidence));
                l.Add(new PartSpec("wing_fold_" + s,  "wing_tip_" + s,   "wing_fold_" + s,  "COIN:wing3_" + s,  12, 0.54f, 0.0f, 0, Lift.Wing, 15000 * JointScale, 5.6f, TipIncidence));
                l.Add(new PartSpec("aileron_" + s,    "wing_mid_" + s,   "aileron_" + s,    "COIN:aileron_" + s, 12, 1.19f * AileronAreaScale, 0.0f, 2, Lift.Hinge, 15000));
                l.Add(new PartSpec("flap_" + s,       "wing_inner_" + s, "flap_" + s,       "COIN:flap_" + s,    8, 0.74f, 0.0f, 0, Lift.Hinge, 12000));
                l.Add(new PartSpec("stab_" + s,       "fus_tail",        "stab_" + s,       "COIN:hstab",        12, StabArea, 0.0f, 1, Lift.Stab, 15000 * JointScale));
                l.Add(new PartSpec("elevator_" + s,   "stab_" + s,       "elevator_" + s,   "COIN:elevator",      5, ElevArea, 0.0f, 3, Lift.Hinge, 10000));
            }
            return l;
        }
        public const float PartsMassKg = 240 + 920 + 2 * PropPartMass + 50 + 40 + 12 + 8 + 2 * (190 + 65 + 14 + 12 + 12 + 8 + 12 + 5);   // 2,076 (design 3.2)
        static bool IsProp(string n) => n == "prop_aft" || n == "prop_fwd";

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
        static Aircraft aircraft; static ControlsFilter controlsFilter; static WeaponManager weaponManager;
        static Newtonsoft.Json.Linq.JObject contract;

        static void L(string s) { log.Add(s); Debug.Log("[B25H] LF40 " + s); }

        // =================================================================== entry points
        public static void BuildOnly() => BuildAssets();

        public static bool BuildAssets()
        {
            bool ok = false;
            log.Clear(); tpl.Clear(); tplRoots.Clear(); parts.Clear(); partGO.Clear(); aircraft = null; controlsFilter = null; weaponManager = null;
            ckAtlasTris = 0;
            liftNormals.Clear(); generatedMeshes.Clear(); mats.Clear(); ourParticles.Clear(); crew.Clear(); sets.Clear(); gearHinges.Clear();
            hookGO = null; hookMount = null; ammo97 = null; ammo99 = null; ammo30 = null; info30 = null;
            stores.Clear(); no6Mount = tokkoMount = null; no6Info = tokkoInfo = null; no6Def = tokkoDef = null; no6BombGO = no6MountGO = tokkoBombGO = tokkoMountGO = null; setBombs = setSpecial = -1;
            try
            {
                PrepareFolders();
                contract = LoadContract();
                var model = ImportModel();
                ImportTextures();
                LoadTemplates();
                BuildMaterials();
                root = (GameObject)Object.Instantiate(model);
                root.name = "LF40";
                AddAirbrakePanels1917();          // 1.9.17: before BuildPrefab (the panels get our meshes / materials and join fus_rear's livery list)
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
                DestroyTemplates(); if (hookGO) Object.DestroyImmediate(hookGO);
                foreach (var g in new[] { no6BombGO, no6MountGO, tokkoBombGO, tokkoMountGO }) if (g) Object.DestroyImmediate(g);
                File.AppendAllText(LogPath, string.Join("\n", log) + "\n");
            }
            return ok;
        }

        public static void Check()
        {
            log.Clear();
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/LF40.prefab");
            if (prefab == null) throw new Exception("prefab not built");
            RunCheck(prefab);
            File.WriteAllText(LogPath, string.Join("\n", log) + "\n");
        }

        // =================================================================== import
        static void PrepareFolders()
        {
            if (AssetDatabase.IsValidFolder(Folder)) AssetDatabase.DeleteAsset(Folder);
            foreach (var f in new[] { Folder, Folder + "/Textures", Folder + "/Materials", Folder + "/Generated", Folder + "/Liveries", SrcDir })
                Blueprinter.BlueprinterAssets.EnsureFolder(f);
            File.WriteAllText(LogPath, $"LF40 build {DateTime.Now:s}\n");
        }

        static Newtonsoft.Json.Linq.JObject LoadContract()
        {
            var p = Path.Combine(Path.GetDirectoryName(RepoModel), "lf40_contract.json");
            if (!File.Exists(p)) throw new Exception("no model contract " + p);
            return Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(p));
        }

        static GameObject ImportModel()
        {
            var dst = SrcDir + "/lf40.fbx";
            File.Copy(RepoModel, dst, true);
            AssetDatabase.ImportAsset(dst, ImportAssetOptions.ForceUpdate);
            var mi = (ModelImporter)AssetImporter.GetAtPath(dst);
            mi.isReadable = true; mi.importAnimation = false; mi.importCameras = false; mi.importLights = false;
            mi.globalScale = 1f; mi.useFileScale = true; mi.importBlendShapes = false;
            mi.SaveAndReimport();
            L($"model imported {dst} ({new FileInfo(RepoModel).Length} bytes)");
            airbrakeModel1917 = null; airbrakeJson1917 = null;
            if (AirbrakePanels1917)
            {   // 1.9.17 airbrake add-on: same exporter, same import settings as the main model (same frame, CG at the origin)
                var asrc = Path.Combine(Path.GetDirectoryName(RepoModel), "lf40_airbrake.fbx");
                var ajs = Path.Combine(Path.GetDirectoryName(RepoModel), "lf40_airbrake.json");
                if (!File.Exists(asrc) || !File.Exists(ajs)) throw new Exception("AirbrakePanels1917: " + asrc + " / .json missing (python blender/lf40/run_airbrake_lf40.py)");
                var adst = SrcDir + "/lf40_airbrake.fbx";
                File.Copy(asrc, adst, true);
                AssetDatabase.ImportAsset(adst, ImportAssetOptions.ForceUpdate);
                var ami = (ModelImporter)AssetImporter.GetAtPath(adst);
                ami.isReadable = true; ami.importAnimation = false; ami.importCameras = false; ami.importLights = false;
                ami.globalScale = 1f; ami.useFileScale = true; ami.importBlendShapes = false;
                ami.SaveAndReimport();
                airbrakeModel1917 = AssetDatabase.LoadAssetAtPath<GameObject>(adst);
                airbrakeJson1917 = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(ajs));
                L($"airbrake add-on imported {adst} ({new FileInfo(asrc).Length} bytes) + lf40_airbrake.json");
            }
            return AssetDatabase.LoadAssetAtPath<GameObject>(dst);
        }

        // ------------------------------------------------------------------ 1.9.17 airbrake panels (FD32Build 1.9.12 pattern)
        static GameObject airbrakeModel1917;
        static Newtonsoft.Json.Linq.JObject airbrakeJson1917;
        static AeroPart OwningPart1917(Transform t) { for (var x = t; x != null; x = x.parent) { var ap = x.GetComponent<AeroPart>(); if (ap != null) return ap; } return null; }
        static Vector3 V3Json1917(Newtonsoft.Json.Linq.JToken a) => new Vector3((float)a[0], (float)a[1], (float)a[2]);

        /// how far the panel's free (aft) edge moves away from the aircraft centre line when the hinge is turned by `deg` about its local X
        /// exactly as the stock Airbrake does (localEulerAngles = base, then Rotate(deg, 0, 0) in Space.Self). The hinge is restored.
        static float AirbrakeOpenGain1917(Transform hinge, Transform centre, float deg)
        {
            var mf = hinge.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => m.name == hinge.name.Replace("_hinge", ""));
            if (mf == null || mf.sharedMesh == null) return float.NaN;
            var pts = mf.sharedMesh.vertices.Select(v => hinge.InverseTransformPoint(mf.transform.TransformPoint(v))).ToList();
            float zmin = pts.Min(p => p.z);
            var edge = pts.Where(p => p.z < zmin + 0.01f).ToList();
            var free = new Vector3(edge.Average(p => p.x), edge.Max(p => p.y), zmin);
            var keep = hinge.localRotation;
            float shut = Mathf.Abs(centre.InverseTransformPoint(hinge.TransformPoint(free)).x);
            hinge.Rotate(new Vector3(deg, 0f, 0f), Space.Self);
            float open = Mathf.Abs(centre.InverseTransformPoint(hinge.TransformPoint(free)).x);
            hinge.localRotation = keep;
            return open - shut;
        }

        /// the panels of lf40_airbrake.fbx under the fus_rear model object, BEFORE BuildPrefab. The hinge frame comes from lf40_airbrake.json
        /// (the numbers the Blender checks and renders used): position, forward along the skin (Z), outward (Y); X = the vertical hinge line.
        static void AddAirbrakePanels1917()
        {
            if (!AirbrakePanels1917) return;
            var inst = (GameObject)Object.Instantiate(airbrakeModel1917);
            inst.transform.SetPositionAndRotation(root.transform.position, root.transform.rotation);
            var all = inst.GetComponentsInChildren<Transform>(true);
            Transform Get(string n) => all.FirstOrDefault(t => t.name == n) ?? throw new Exception("lf40_airbrake.fbx: no object " + n);
            var fusRear = Find("fus_rear");
            foreach (var s in AirbrakeSides1917)
            {
                var srcHinge = Get($"airbrake_{s}_hinge"); var panel = Get($"airbrake_{s}"); var tray = Get($"airbrake_tray_{s}");
                var js = airbrakeJson1917["sides"][s];
                var hl = V3Json1917(js["hinge_unity"]); var fwdL = V3Json1917(js["forward_unity"]); var outL = V3Json1917(js["outward_unity"]);
                var got = root.transform.InverseTransformPoint(srcHinge.position);
                if ((got - hl).magnitude > 0.001f) throw new Exception($"airbrake_{s}_hinge: FBX position {got.ToString("F4")} != lf40_airbrake.json {hl.ToString("F4")} (FBX and json from different runs?)");
                if (Mathf.Abs(Vector3.Dot(fwdL, outL)) > 1e-4f || outL.x * Mathf.Sign(hl.x) <= 0f) throw new Exception($"airbrake_{s}: json frame not orthogonal / not outward");
                var rot = root.transform.rotation * Quaternion.LookRotation(fwdL, outL);
                var hinge = NewGO($"airbrake_{s}_hinge", fusRear, root.transform.TransformPoint(hl), rot);
                panel.SetParent(hinge.transform, true);
                tray.SetParent(fusRear, true);
                float gain = AirbrakeOpenGain1917(hinge.transform, root.transform, AirbrakeMaxAngle1917);
                if (!(gain >= AirbrakeMinEdgeOut1917)) throw new Exception($"airbrake_{s}: +{AirbrakeMaxAngle1917} deg about the hinge X moves the free edge {gain:F3} m outward (>= {AirbrakeMinEdgeOut1917} expected): hinge frame wrong");
                var pmesh = panel.GetComponent<MeshFilter>().sharedMesh;
                L($"airbrake panel {s}: hinge {hl.ToString("F3")} (root frame), X {(Quaternion.Inverse(root.transform.rotation) * hinge.transform.right).ToString("F3")}, outward {outL.ToString("F3")}, " +
                  $"panel {pmesh.vertexCount} v / {pmesh.triangles.Length / 3} tris, free edge +{gain:F3} m outward at {AirbrakeMaxAngle1917} deg (Blender: +{(float)js["free_edge_gain_abs_x_m"]:F3})");
            }
            Object.DestroyImmediate(inst);
        }

        /// one stock Airbrake on the root: transforms = the two hinges, drag on the root part (FD32Build.AirbrakeComponent1912 with the LF-40 numbers)
        static void AirbrakeComponent1917()
        {
            if (!AirbrakePanels1917) return;
            var hinges = AirbrakeSides1917.Select(s => Find($"airbrake_{s}_hinge")).ToArray();
            var ab = root.AddComponent<global::Airbrake>();
            S(ab, "transforms", hinges); S(ab, "dragAmount", AirbrakeDrag1917); S(ab, "maxAngle", AirbrakeMaxAngle1917); S(ab, "openSpeed", AirbrakeOpenSpeed1917);
            S(ab, "part", parts["LF40"]); S(ab, "airbrakeSound", null); S(ab, "constraints", new UnityEngine.Animations.AimConstraint[0]);
            S(ab, "volumeMultiplier", 0f); S(ab, "aircraft", aircraft);
            L($"airbrake: stock Airbrake on the root, {hinges.Length} hinges, dragAmount {AirbrakeDrag1917} (rho V^2: {AirbrakeDrag1917 * 1.225f * 80f * 80f / 1000f:F1} kN at 80 m/s SL), maxAngle {AirbrakeMaxAngle1917}, opens at throttle exactly 0 in {1f / AirbrakeOpenSpeed1917:F1} s");
        }

        static readonly string[] SkinMaps = { "b", "n", "m", "ao", "dmg_b", "dmg_n" };
        // tiling materials of the model (blender/a6m2/build_a6m2.py MATERIALS) -> our Nimrod fal tile (texture name) or a plain colour
        static readonly Dictionary<string, (string tile, Color col, float met, float sm)> TileMats = new Dictionary<string, (string, Color, float, float)> {
            { "interior", ("ckgreen", Color.white, 0.05f, 0.3f) }, { "ck_dark", ("ckgreen", new Color(0.62f, 0.64f, 0.62f), 0.05f, 0.25f) }, { "ck_panel", ("ckpanel", Color.white, 0.1f, 0.5f) }, { "ck_gun", ("ckgun", new Color(2.35f, 2.35f, 2.42f), 0.75f, 0.66f) }, { "structure", ("structure", Color.white, 0.5f, 0.45f) },   // r4c: interior / ck_panel = our own A6M2 cockpit tiles (make_ck_tiles_a6m2.py)
            { "metal_dark", ("metal_dark", Color.white, 0.6f, 0.45f) }, { "engine", ("gunmetal", new Color(0.55f, 0.55f, 0.58f), 0.7f, 0.5f) },
            { "exhaust", ("exhaust", Color.white, 0.5f, 0.3f) }, { "gunmetal", ("gunmetal", Color.white, 0.8f, 0.55f) },
            { "gear", ("metal_dark", new Color(0.9f, 0.92f, 0.9f), 0.6f, 0.45f) }, { "rubber", ("rubber", Color.white, 0.0f, 0.2f) },
            { "alu", ("alu", Color.white, 0.85f, 0.6f) } };
        // r8o round 2 (review: the r8o tank was the near-black Nimrod gunmetal tile (mean 0.12) x 0.62 = albedo ~0.075, not the grey metal the
        // renders showed): the fuel / oil tank cells are a PLAIN lit mid-grey metal, no tile (no aircraft_structure pattern either)
        static readonly Color TankAlbedo = new Color(0.55f, 0.56f, 0.52f);
        static readonly List<(string file, string label, string faction, bool both)> Liveries = new List<(string, string, string, bool)>();
        static readonly Dictionary<string, Texture2D> tex = new Dictionary<string, Texture2D>();

        static void LoadLiveryTable()
        {
            Liveries.Clear();
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTextures, "lf40_liveries.json")));
            foreach (var kv in jo)
            {
                var e = (Newtonsoft.Json.Linq.JObject)kv.Value;
                Liveries.Add((Path.GetFileNameWithoutExtension((string)e["texture"]), (string)e["name"], ((string)e["faction"]).ToUpperInvariant().Contains("PALA") ? "PALA" : "BDF", e["both"] != null && (bool)e["both"]));
            }
        }

        static Texture2D ImportTex(string src, string name)
        {
            if (!File.Exists(src)) throw new Exception("missing texture " + src + " (run blender/lf40/run_lf40.py)");
            var dst = $"{Folder}/Textures/{name}.png";
            File.Copy(src, dst, true);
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

        static void ImportTextures()
        {
            tex.Clear();
            LoadLiveryTable();
            // LF-40 R1: lf40_skin_b (the default = BDF placeholder) is ours; n / m / ao / dmg_b / dmg_n are the A6M2 r8o maps on the SAME atlas (read only)
            foreach (var m in SkinMaps) tex["lf40_skin_" + m] = ImportTex(m == "b" || R6Liveries ? Path.Combine(RepoTextures, $"lf40_skin_{m}.png") : Path.Combine(RepoTexturesA6M2, $"a6m2_skin_{m}.png"), "lf40_skin_" + m);   // R6: all six maps are the LF-40's own
            foreach (var lv in Liveries) tex[lv.file] = ImportTex(Path.Combine(RepoTextures, lv.file + ".png"), lv.file);
            foreach (var t in TileMats.Values.Select(v => v.tile).Distinct())
            {
                foreach (var sfx in new[] { "b", "n" })
                {
                    var own = Path.Combine(RepoTexturesA6M2, $"a6m2_tile_{t}_{sfx}.png");      // LF-40 R1: the A6M2 cockpit tiles (read only; the A6M2 cockpit is the R1 placeholder), else our Nimrod tile
                    tex[$"lf40_tile_{t}_{sfx}"] = ImportTex(File.Exists(own) ? own : Path.Combine(RepoTilesNimrod, $"nimrod_tile_{t}_{sfx}.png"), $"lf40_tile_{t}_{sfx}");
                }
            }
            if (PeriodCockpit) tex["lf40_gauges"] = ImportTex(Path.Combine(RepoTexturesA6M2, "a6m2_gauges.png"), "lf40_gauges");
            if (R8cCockpitAtlas)
                foreach (var sfx in new[] { "b", "n", "m", "ao" }) tex["lf40_ck_" + sfx] = ImportTex(Path.Combine(RepoTexturesA6M2, $"a6m2_ck_{sfx}.png"), "lf40_ck_" + sfx);
            if (PropTipStripes)
            {
                var pdir = R6Liveries ? RepoTextures : RepoTexturesA6M2; var ppre = R6Liveries ? "lf40" : "a6m2";      // R6: dark composite + the stock CI-22 tip band
                tex["lf40_prop_tips"] = ImportTex(Path.Combine(pdir, $"{ppre}_prop_tips.png"), "lf40_prop_tips");
                tex["lf40_prop_tips_m"] = ImportTex(Path.Combine(pdir, $"{ppre}_prop_tips_m.png"), "lf40_prop_tips_m");   // r7b: linear (name ends _m)
            }
            L(R6Liveries ? $"textures: {tex.Count}: {RepoTextures} (8 liveries + the LF-40 skin maps b / n / m / ao / dmg_b / dmg_n + prop tips, R6) + {RepoTexturesA6M2} (cockpit tiles only, read only) + our Nimrod tiles"
                         : $"textures: {tex.Count} from {RepoTextures} (liveries) + {RepoTexturesA6M2} (skin maps / cockpit / prop, read only) + our Nimrod tiles");
        }

        // =================================================================== stock templates (starting values only)
        static void LoadTemplates()
        {
            foreach (var n in new[] { "COIN", "CAS1", "EW1", "gun_12.7mm_internal", "gun_20mm_pod", "gun_27mm_internal", "TailHook_Multirole1", "bomb_125_1", "bomb_125_single", "bomb_250_1", "bomb_250_single", "AIR-2_Genie" })   // LF-40 R1: + EW1 (jammer, power supply)
            {
                var p = AssetDatabase.LoadAssetAtPath<GameObject>($"{DNS}/GameObject/{n}_PLACEHOLDER.prefab");
                if (p == null) throw new Exception("missing placeholder " + n);
                var inst = (GameObject)Object.Instantiate(p);
                inst.name = "TEMPLATE_" + n;
                inst.SetActive(false);
                tpl[n] = inst; tplRoots.Add(inst.transform);
            }
        }

        // =================================================================== materials
        static void BuildMaterials()
        {
            var skin = Asset<Shader>("Shader/Shader Graphs_AircraftSkin_PLACEHOLDER.shader");
            var paint = new Material(skin) { name = "LF40_paint" };
            paint.SetTexture("_Basecolor", tex["lf40_skin_b"]); paint.SetTexture("_Normal", tex["lf40_skin_n"]);
            paint.SetTexture("_Metallic", tex["lf40_skin_m"]); paint.SetTexture("_AO", tex["lf40_skin_ao"]);
            paint.SetTexture("_BasecolorDmg", tex["lf40_skin_dmg_b"]); paint.SetTexture("_NormalDmg", tex["lf40_skin_dmg_n"]);
            paint.SetTexture("_Livery", tex["lf40_skin_b"]);
            paint.SetFloat("_Glossiness", 0.35f); paint.SetFloat("_HitPoints", 100f);
            Save(paint, "paint");
            var lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null) throw new Exception("URP Lit shader not found");
            foreach (var kv in TileMats)
                Save(Tiled(LitMat(lit, "LF40_" + kv.Key, kv.Value.col, kv.Value.met, kv.Value.sm), $"lf40_tile_{kv.Value.tile}_b", $"lf40_tile_{kv.Value.tile}_n"), kv.Key);
            Save(LitMat(lit, "LF40_tank", TankAlbedo, 0.35f, 0.40f), "tank");   // r8o round 2: plain mid-grey metal (see TankAlbedo)
            Save(LitMat(lit, "LF40_well", new Color(WellAotake[0], WellAotake[1], WellAotake[2]), 0.1f, 0.4f), "well");   // r8k: lighter aotake (game r8j: wells read near-black navy in the wing's shade; the A6M2 reference wells read mid teal)
            Save(LitMat(lit, "LF40_well_dark", new Color(WellAotakeDark[0], WellAotakeDark[1], WellAotakeDark[2]), 0.1f, 0.3f), "well_dark");   // r8l: well ceiling between the ribs (darker recesses)
            Save(LitMat(lit, "LF40_chrome", new Color(0.80f, 0.81f, 0.82f), 1.0f, 0.85f), "chrome");
            Save(LitMat(lit, "LF40_hub", new Color(0.55f, 0.56f, 0.54f), 0.5f, 0.5f), "hub");
            if (R6Liveries)
            {   // R6 (USER 2026-11-29): modern finish, no yellow tip = lf40_liv.HOOK_ARM / HOOK_TIP (Blender roughness r -> smoothness 1 - r)
                Save(LitMat(lit, "LF40_hook", new Color(0.29f, 0.30f, 0.31f), 0.15f, 0.55f), "hook");
                Save(LitMat(lit, "LF40_hook_tip", new Color(0.56f, 0.57f, 0.58f), 0.85f, 0.60f), "hook_tip");
            }
            else
            {
                Save(LitMat(lit, "LF40_hook", new Color(0.20f, 0.20f, 0.21f), 0.6f, 0.5f), "hook");
                Save(LitMat(lit, "LF40_hookyellow", new Color(0.80f, 0.62f, 0.08f), 0.1f, 0.5f), "hookyellow");
            }
            Save(LitMat(lit, "LF40_spinner", new Color(0.75f, 0.76f, 0.78f), 0.85f, 0.7f), "spinner");
            if (R6Liveries && R6bFinishes)
            {   // R6 attempt 2: modern finishes replace the A6M2 aotake / cockpit green / chrome (same material names, plain lit, no tile)
                foreach (var kv in ModernFinishes)
                {
                    var path = $"{Folder}/Materials/LF40_{kv.Key}.mat";
                    if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) AssetDatabase.DeleteAsset(path);
                    Save(LitMat(lit, "LF40_" + kv.Key, kv.Value.c, kv.Value.met, kv.Value.sm), kv.Key);
                }
                L("R6 attempt 2 modern finishes: " + string.Join(", ", ModernFinishes.Keys));
            }
            Save(LitMat(lit, "LF40_sensor_glass", new Color(0.16f, 0.13f, 0.06f), 0.8f, 0.90f), "sensor_glass");
            Save(LitMat(lit, "LF40_dielectric", new Color(0.10f, 0.105f, 0.11f), 0f, 0.5f), "dielectric");   // LF-40 R3: RWR windows on the tips
            Save(LitMat(lit, "LF40_navlight", new Color(0.3f, 0.3f, 0.3f), 0f, 0.8f), "navlight");           // LF-40 R3: GearLight1914 lens base (FD-32 pattern)
            mats["light_off"] = Asset<Material>("Material/light_green_off_PLACEHOLDER.mat");                   // LF-40 R3: gear-down strips unlit (stock)   // LF-40 R2 attempt 2: gold-coated EO / IR panes (design 3.3; was near-black, read as holes)
            {   // r7: tip stripes on the ONE blade material (texture on the blade's radial livery UV, build_a6m2.prop_tip_uvs)
                var pm = R6Liveries ? LitMat(lit, "LF40_prop", Color.white, 0f, 0.3f)          // R6: the texture carries the colour (dark composite, stock tip band)
                                    : LitMat(lit, "LF40_prop", new Color(0.58f, 0.59f, 0.60f), 0.8f, 0.45f);   // r8b: duller natural metal
                if (PropTipStripes)
                {
                    pm.SetTexture("_BaseMap", tex["lf40_prop_tips"]); pm.SetTexture("_MainTex", tex["lf40_prop_tips"]);
                    // r7b: the stripes are paint, not metal: per-texel metallic (R) / smoothness (A) map, else metallic 0.8 hides the red albedo
                    pm.SetTexture("_MetallicGlossMap", tex["lf40_prop_tips_m"]); pm.EnableKeyword("_METALLICSPECGLOSSMAP");
                    pm.SetFloat("_Smoothness", 1f); pm.SetFloat("_Metallic", 1f); pm.SetFloat("_SmoothnessTextureChannel", 0f);
                }
                Save(pm, "prop");
            }
            Save(LitMat(lit, "LF40_navred", new Color(0.85f, 0.08f, 0.06f), 0f, 0.9f), "navred");     // r8b: lens colours, not near-black
            Save(LitMat(lit, "LF40_navgreen", new Color(0.10f, 0.72f, 0.55f), 0f, 0.9f), "navgreen");
            Save(LitMat(lit, "LF40_wire", new Color(0.05f, 0.05f, 0.05f), 0.5f, 0.5f), "wire");
            Save(LitMat(lit, "LF40_ck_black", new Color(0.055f, 0.055f, 0.058f), 0.2f, 0.45f), "ck_black");   // r8b: dark grey
            if (R4Cockpit)
            {   // LF-40 R4 cockpit / canopy materials (lf40_spec.R4_MATERIALS; the R6 cockpit bake replaces them with an atlas)
                Save(LitMat(lit, "LF40_ck_grey", new Color(0.16f, 0.17f, 0.175f), 0.1f, 0.4f), "ck_grey");
                Save(LitMat(lit, "LF40_ck_console", new Color(0.075f, 0.078f, 0.082f), 0.1f, 0.3f), "ck_console");
                Save(LitMat(lit, "LF40_ck_frame", new Color(0.12f, 0.125f, 0.13f), 0.1f, 0.4f), "ck_frame");
                Save(LitMat(lit, "LF40_mdc", new Color(0.20f, 0.17f, 0.10f), 0.2f, 0.5f), "mdc");
            }
            Save(LitMat(lit, "LF40_ck_leather", new Color(0.13f, 0.08f, 0.05f), 0f, 0.35f), "ck_leather");     // r8b
            Save(LitMat(lit, "LF40_ck_blue", new Color(0.12f, 0.32f, 0.62f), 0.1f, 0.6f), "ck_blue");         // r8b
            Save(LitMat(lit, "LF40_bomb", new Color(0.16f, 0.17f, 0.16f), 0.3f, 0.45f), "bomb");           // round 2 stores
            if (PeriodCockpit)
            {
                var gm = LitMat(lit, "LF40_gauges", Color.white, 0f, 0.55f);
                gm.SetTexture("_BaseMap", tex["lf40_gauges"]); gm.SetTexture("_MainTex", tex["lf40_gauges"]);
                Save(gm, "gauges");
                var rt = LitMat(lit, "LF40_reticle", new Color(1f, 0.45f, 0.10f), 0f, 0.5f);
                rt.EnableKeyword("_EMISSION"); rt.SetColor("_EmissionColor", new Color(2.2f, 0.9f, 0.18f));
                rt.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                Save(rt, "reticle");
                Save(LitMat(lit, "LF40_ck_wood", new Color(0.26f, 0.13f, 0.06f), 0f, 0.5f), "ck_wood");   // r8b: dark-brown wood
                Save(LitMat(lit, "LF40_ck_white", new Color(0.82f, 0.80f, 0.74f), 0f, 0.5f), "ck_white");          // r6: lever knobs
            }
            Save(LitMat(lit, "LF40_bombband", new Color(0.62f, 0.08f, 0.05f), 0.1f, 0.5f), "bombband");
            Save(LitMat(lit, "LF40_screen", Color.black, 0f, 0.5f), "screen");
            Save(new Material(Asset<Material>("Material/COIN_glass_PLACEHOLDER.mat")) { name = "LF40_glass" }, "glass");
            Save(new Material(Asset<Material>("Material/COIN_glass_int_PLACEHOLDER.mat")) { name = "LF40_glass_int" }, "glass_int");
            {   // r8: cockpit-layer glass = faint transparent Lit (B25H_glass_ck / B17G pattern, a copy of the stock prop-disc material) and the Type 98 reflector
                var gck = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "LF40_glass_ck" };
                gck.SetTexture("_BaseMap", null); gck.SetTexture("_MainTex", null);
                gck.SetColor("_BaseColor", new Color(0.86f, 0.92f, 0.97f, 0.06f)); gck.SetColor("_Color", new Color(0.86f, 0.92f, 0.97f, 0.06f));
                gck.SetFloat("_Smoothness", 0.95f); gck.SetFloat("_Cull", 0f);
                gck.SetTexture("_OcclusionMap", null); gck.DisableKeyword("_OCCLUSIONMAP");
                Save(gck, "glass_ck");
                var sg = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "LF40_sightglass" };
                sg.SetTexture("_BaseMap", null); sg.SetTexture("_MainTex", null);
                sg.SetColor("_BaseColor", new Color(0.80f, 0.93f, 0.86f, 0.12f)); sg.SetColor("_Color", new Color(0.80f, 0.93f, 0.86f, 0.12f));
                sg.SetFloat("_Smoothness", 0.95f); sg.SetFloat("_Cull", 0f);
                sg.SetTexture("_OcclusionMap", null); sg.DisableKeyword("_OCCLUSIONMAP");
                Save(sg, "sightglass");
            }
            var disc = new Material(Asset<Material>("Material/COIN_propdisc1_PLACEHOLDER.mat")) { name = "LF40_propdisc" };
            var bp = $"{Folder}/Textures/lf40_propblur.png";
            File.Copy(R6Liveries ? Path.Combine(RepoTextures, "lf40_propblur.png") : Path.Combine(RepoTexturesA6M2, "a6m2_propblur.png"), bp, true); AssetDatabase.ImportAsset(bp, ImportAssetOptions.ForceUpdate);
            var bti = (TextureImporter)AssetImporter.GetAtPath(bp); bti.alphaIsTransparency = true; bti.wrapMode = TextureWrapMode.Clamp; bti.SaveAndReimport();
            var blur = AssetDatabase.LoadAssetAtPath<Texture2D>(bp);
            disc.SetTexture("_BaseMap", blur); disc.SetTexture("_MainTex", blur);
            disc.SetTexture("_OcclusionMap", null); disc.DisableKeyword("_OCCLUSIONMAP");
            disc.SetColor("_BaseColor", Color.white); disc.SetColor("_Color", Color.white);
            disc.SetFloat("_Smoothness", 0.15f); disc.SetFloat("_Glossiness", 0.15f); disc.SetFloat("_Cull", 0f);   // r8e: 0.63 gave a pale sky sheen (game r8d sheet_prop_zoom)
            Save(disc, "propdisc");
            if (R8cCockpitAtlas)
            {   // r8c: the stock cockpit material form (URP Lit, unique-UV base / normal / metallic-gloss / occlusion maps)
                var ck = new Material(lit) { name = "LF40_ckatlas" };
                ck.SetTexture("_BaseMap", tex["lf40_ck_b"]); ck.SetTexture("_MainTex", tex["lf40_ck_b"]);
                ck.SetColor("_BaseColor", Color.white); ck.SetColor("_Color", Color.white);
                ck.SetTexture("_BumpMap", tex["lf40_ck_n"]); ck.SetFloat("_BumpScale", 1f); ck.EnableKeyword("_NORMALMAP");
                ck.SetTexture("_MetallicGlossMap", tex["lf40_ck_m"]); ck.EnableKeyword("_METALLICSPECGLOSSMAP");
                ck.SetFloat("_SmoothnessTextureChannel", 0f); ck.SetFloat("_Metallic", 1f); ck.SetFloat("_Smoothness", 1f); ck.SetFloat("_GlossMapScale", 1f);
                ck.SetTexture("_OcclusionMap", tex["lf40_ck_ao"]); ck.SetFloat("_OcclusionStrength", 1f); ck.EnableKeyword("_OCCLUSIONMAP");
                ck.SetFloat("_WorkflowMode", 1f); ck.SetFloat("_Surface", 0f); ck.SetFloat("_Cull", 2f);
                Save(ck, "ckatlas");
            }
            if (StockStructure) mats["structure"] = B25HTools.StockStructure.LookMaterial(Asset<Material>("Material/aircraft_structure_PLACEHOLDER.mat"), Folder, "LF40");
            if (R4Cockpit) mats["ck_art"] = R4bStockArt ? Asset<Material>("Material/fighter1_cockpit_interior_PLACEHOLDER.mat") : mats["ck_black"];
            L("materials: " + string.Join(", ", mats.Keys));
        }

        // =================================================================== the prefab
        static void BuildPrefab()
        {
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                var mr = mf.GetComponent<MeshRenderer>();
                var names = mr.sharedMaterials.Select(m => m ? m.name.Replace(" (Instance)", "") : "null").ToArray();
                mf.sharedMesh = CopyMesh(mf.sharedMesh, mf.name, names, out var ordered);
                mr.sharedMaterials = ordered.Select(n => mats.TryGetValue(n, out var m) ? m : throw new Exception($"no material '{n}' for {mf.name}")).ToArray();
            }
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 14;
            TakeStores();                     // round 2 / 3: store meshes leave the aircraft before any part / collider is built

            GameObjectUtility.RemoveMonoBehavioursWithMissingScript(root);
            root.AddComponent<Mirage.NetworkIdentity>();
            var rb = root.AddComponent<Rigidbody>();
            EditorUtility.CopySerialized(tpl["COIN"].GetComponent<Rigidbody>(), rb);
            CloneComp(tpl["COIN"].GetComponent<Aircraft>(), root);

            var specs = Parts();
            foreach (var s in specs) MakePartObject(s);
            foreach (var s in specs) MakeAeroPart(s);
            AddJoints(specs);

            var cockpitGO = parts["LF40"].gameObject;
            controlsFilter = CloneComp(TplComp<ControlsFilter>("COIN:cockpit_F"), cockpitGO);
            weaponManager = CloneComp(TplComp<WeaponManager>("COIN:cockpit_F"), cockpitGO);
            CloneComp(TplComp<AutopilotPlane>("COIN:cockpit_F"), cockpitGO);
            Remap(aircraft); Remap(controlsFilter); Remap(weaponManager);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.3): the new Aircraft flight-audio sources, cloned from the A-19 (CAS1, our engine donor); no nozzles
            Port035.WireAircraftAudio(aircraft, tpl["CAS1"].GetComponent<Aircraft>(), null, null);
            foreach (var x in Port035.Notes) L(x); Port035.Notes.Clear();
#endif

            ControlSurfaces();
            if (SplitFlaps) Flaps();
            var gears = Gear();
            gearList = gears;
            Engine();
            Weapons();
            Cockpit();
            if (R8WingFold) WingFold();
            RootSystems();
            if (AirbrakePanels1917) AirbrakeComponent1917();   // 1.9.17: the panels
            else if (InvisibleAirbrake) AddInvisibleAirbrake(parts["LF40"], InvisibleAirbrakeDrag, InvisibleAirbrakeOpenSpeed);
            FlyByWire(gears[0]);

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

        // ------------------------------------------------------------------ parts
        static void MakePartObject(PartSpec s)
        {
            GameObject go;
            if (s.name == "LF40") go = root;
            else if (IsProp(s.name)) go = Find(s.name).gameObject;            // LF-40 R1: prop_aft / prop_fwd (empties from build_lf40)
            else if (s.lift == Lift.Hinge)
            {
                var mesh = Find(s.mesh);
                mesh.name = s.name + "_visible";
                Quaternion rot = s.name == "rudder" ? Quaternion.LookRotation(Vector3.forward, Vector3.left) : mesh.rotation;
                go = NewGO(s.name, mesh.parent, mesh.position, rot);
                var hinge = NewGO(s.name + "_hinge", go.transform, mesh.position, rot);
                mesh.SetParent(hinge.transform, true);
                liftNormals[s.name] = hinge.transform;
            }
            else go = Find(s.mesh).gameObject;
            go.name = s.name;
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
            ap.mass = s.mass;
            S(ap, "criticalPart", false);
            S(ap, "wingArea", s.wingArea);
            ap.dragArea = s.dragArea;
            S(ap, "airfoil", s.airfoil);
            S(ap, "disintegrateObjects", new GameObject[0]);
            S(ap, "centerOfMass", null);
            S(ap, "connectedAnchor", null);
            S(ap, "joints", new PartJoint[0]);
            if (R5Armour) Armour(ap, s);
            if (CrashImpactDamage && (!IsProp(s.name) || R5PropImpact))
            {
                var idf = Fld(ap.GetType(), "impactDamage");
                var id = System.Activator.CreateInstance(idf.FieldType);
                S(id, "threshold", MetalImpactG); S(id, "multiplier", MetalImpactMult);       // all-metal stressed skin
                if (s.name == "rudder") { S(id, "threshold", 0f); S(id, "multiplier", 0f); }  // as every stock rudder (1.9.11)
                idf.SetValue(ap, id);
            }
            // collider = own render meshes (the root also takes the wing centre section and the root fairings)
            var own = new List<MeshFilter>();
            if (s.name == "LF40") own.AddRange(new[] { "fus_center", "wing_C", "fillet_L", "fillet_R" }.Select(n => TryFind(n)).Where(t => t != null).Select(t => t.GetComponent<MeshFilter>()).Where(m => m != null));   // r8e: wing_C / fillets are unified into fus_center
            else if (s.lift == Lift.Hinge) own.Add(Find(s.name + "_visible").GetComponent<MeshFilter>());
            else if (s.mesh != null) own.Add(go.GetComponent<MeshFilter>());
            if (own.Count > 0)
            {
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = BakeCollider(go.transform, s.name + "_col", own.ToArray());
                mc.convex = true;
            }
            if (IsProp(s.name))
            {   // LF-40 R2 (design C2, 3.2, 15 R2): the row's convex hub collider from its own spinner piece (blender: <part>_colmesh, a child of the
                // PART, not of the spinning hub; never a blade or disc collider), so gunfire can damage and shoot off one row (AeroPart.ApplyDamage
                // scales the joint break force by (hitPoints - structuralThreshold), AeroPart.cs:555-561). The colmesh renderer never ships.
                var cm = Find(s.name + "_colmesh");
                if (HubColliders)
                {
                    var mc = go.AddComponent<MeshCollider>();
                    mc.sharedMesh = BakeCollider(go.transform, s.name + "_col", cm.GetComponent<MeshFilter>());
                    mc.convex = true;
                }
                Object.DestroyImmediate(cm.gameObject);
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
            // lift point: the quarter chord of the part's lifting mesh (root: the centre section), as a centerOfLift offset from the collider centroid
            Vector3 col = Vector3.zero;
            var liftMesh = s.name == "LF40" ? TryFind("wing_C")?.GetComponent<MeshFilter>() : own.FirstOrDefault();
            var qcMark = s.name == "LF40" ? TryFind("wing_C_qc") : null;            // r8e: the unified root marks the centre-section quarter chord
            if (s.wingArea > 0.5f && (liftMesh != null || qcMark != null) && ln != null && go.GetComponent<MeshCollider>() != null)
            {
                Vector3 qc;
                if (liftMesh != null)
                {
                    var b = liftMesh.sharedMesh.bounds;
                    var lePt = liftMesh.transform.TransformPoint(new Vector3(b.center.x, b.center.y, b.max.z));
                    var tePt = liftMesh.transform.TransformPoint(new Vector3(b.center.x, b.center.y, b.min.z));
                    qc = Vector3.Lerp(lePt, tePt, 0.25f);
                }
                else qc = qcMark.position;
                var centroid = go.transform.TransformPoint(go.GetComponent<MeshCollider>().sharedMesh.bounds.center);
                col = ln.InverseTransformVector(qc - centroid);
            }
            S(ap, "centerOfLift", col);
            L($"part {s.name}: mass {s.mass} wingArea {s.wingArea} drag {s.dragArea} airfoil {s.airfoil} lift {(ln ? ln.name : "own")} col {col.ToString("F2")}");
            var rends = PartRenderers(go).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == mats["paint"]).Cast<Renderer>().ToList();
            S(G(ap, "damageMaterial"), "renderers", rends);
        }

        // LF-40 R5 (design 11): a NEW ArmorProperties per part (never the template's instance): the template's pierce / blast tolerances (an _R
        // part takes its _L template's, the wing2_R 50 vs wing2_L 5 asymmetry), blastArmor and overpressureLimit; pierceArmor 40 root / 20 others,
        // fireArmor 0, fireTolerance 1.4 on the laser-coated parts, else the template's.
        public static string MirrorTemplate(string t) => t.EndsWith("_R") ? t.Substring(0, t.Length - 2) + "_L" : t;
        static readonly Dictionary<string, ArmorProperties> tplArmour = new Dictionary<string, ArmorProperties>();   // part -> its (mirrored) template's armour, for the CHECK
        static readonly Dictionary<string, float> coinTank = new Dictionary<string, float>();                          // the stock COIN FuelTank values, for the CHECK
        static void Armour(AeroPart ap, PartSpec s)
        {
            var af = Fld(typeof(UnitPart), "armorProperties");
            var tpl = (ArmorProperties)af.GetValue(TplComp<AeroPart>(MirrorTemplate(s.template)));
            tplArmour[s.name] = new ArmorProperties { pierceArmor = tpl.pierceArmor, blastArmor = tpl.blastArmor, fireArmor = tpl.fireArmor, pierceTolerance = tpl.pierceTolerance,
                blastTolerance = tpl.blastTolerance, fireTolerance = tpl.fireTolerance, overpressureLimit = tpl.overpressureLimit };
            var a = new ArmorProperties
            {
                pierceArmor = s.name == "LF40" ? RootPierceArmor : PartPierceArmor, blastArmor = tpl.blastArmor, fireArmor = 0f,
                pierceTolerance = tpl.pierceTolerance, blastTolerance = tpl.blastTolerance,
                fireTolerance = LaserCoated.Contains(s.name) ? LaserFireTolerance : tpl.fireTolerance, overpressureLimit = tpl.overpressureLimit
            };
            af.SetValue(ap, a);
        }

        static void AddJoints(List<PartSpec> specs)
        {
            var bySpec = specs.ToDictionary(s => s.name);
            var joined = new HashSet<(string, string)>();
            var jl = specs.ToDictionary(s => s.name, s => new List<PartJoint>());
            var breakSnd = TplComp<AeroPart>("CAS1:wing2_L").Joints[0].breakSound;
            PartJoint J(string owner, string to, string tensor, float force) => new PartJoint { connectedPart = parts[to], tensor = tensor == null ? null : parts[tensor],
                solverIterations = WingSolverOwner(owner) ? WingSolverIterations : 6, breakForce = force, breakTorque = force, breakSound = breakSnd };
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
                    Add(owner, other, other == "LF40" ? bySpec[owner].parent : other, Mathf.Min(bySpec[a].joint == 0 ? 1e6f : bySpec[a].joint, bySpec[b].joint == 0 ? 1e6f : bySpec[b].joint) * 0.3f);
                    extra++; L($"overlap joint {owner} -> {other}");
                }
            foreach (var s in specs) S(parts[s.name], "joints", jl[s.name].ToArray());
            L($"joints: {jl.Values.Sum(x => x.Count)} total, {extra} anti-overlap");
        }
        static int Depth(Dictionary<string, PartSpec> by, string n) { int d = 0; while (by[n].parent != null) { n = by[n].parent; d++; } return d; }

        // ------------------------------------------------------------------ control surfaces (NimrodBuild sign conventions; probe F2 verifies the sense)
        static void ControlSurfaces()
        {
            foreach (var side in new[] { "L", "R" })
            {
                float sgn = side == "L" ? -1f : 1f;
                CS("aileron_" + side, "COIN:aileron_" + side, 0, 18f * sgn, 0, 70f);
                CS("elevator_" + side, "CAS1:elevator_" + side, -ElevatorThrow, 0, 0, 60f);
            }
            CS("rudder", "CAS1:rudder_L", 0, 0, -25f, 60f);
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

        // ------------------------------------------------------------------ split flaps: HighLiftDevice (B17GBuild pattern) moving the plate 60 deg and a separate lift frame 15 deg
        static readonly Dictionary<string, float> flapSign = new Dictionary<string, float>();
        static void Flaps()
        {
            foreach (var side in new[] { "L", "R" })
            {
                var f = "flap_" + side; var ap = parts[f];
                var hinge = liftNormals[f];                                 // parent of the visible plate, identity local rotation
                var vis = Find(f + "_visible");
                // the plate must swing DOWN: pick the sign of the hinge's local-X rotation that lowers the plate's centre
                var c0 = vis.GetComponent<MeshFilter>().sharedMesh.bounds.center;
                Vector3 Centre(float deg) { hinge.localRotation = Quaternion.Euler(deg, 0, 0); var w = vis.TransformPoint(c0); hinge.localRotation = Quaternion.identity; return w; }
                float sg = Centre(30f).y < Centre(-30f).y ? 1f : -1f;
                flapSign[f] = sg;
                var lf = NewGO(f + "_liftFrame", ap.transform, hinge.position, hinge.rotation);          // the flap's lift normal (rotates 15 deg, not 60)
                S(ap, "liftNormal", lf.transform); liftNormals[f + "_lift"] = lf.transform;
                var h = CloneComp(TplComp<HighLiftDevice>("COIN:flap_L"), ap.gameObject);
                S(h, "aeroPart", ap); S(h, "swingWingController", null);
                S(h, "speedDeployed", FlapSpeedDeployed); S(h, "speedRetracted", FlapSpeedRetracted);
                S(h, "alphaMin", 0f); S(h, "alphaFactor", 0f);
                S(h, "deployedArea", FlapDeployedArea);
                var mpV = NewElem(h, "movingParts");
                S(mpV, "move", false); S(mpV, "rotate", true); S(mpV, "transform", hinge);
                S(mpV, "positionRetracted", Vector3.zero); S(mpV, "positionDeployed", Vector3.zero);
                S(mpV, "anglesRetracted", Vector3.zero); S(mpV, "anglesDeployed", new Vector3(sg * FlapVisualDeg, 0, 0));
                var mpL = NewElem(h, "movingParts");
                S(mpL, "move", false); S(mpL, "rotate", true); S(mpL, "transform", lf.transform);
                S(mpL, "positionRetracted", Vector3.zero); S(mpL, "positionDeployed", Vector3.zero);
                S(mpL, "anglesRetracted", Vector3.zero); S(mpL, "anglesDeployed", new Vector3(sg * FlapLiftDeg, 0, 0));
                SetSeq(h, "movingParts", new[] { mpV, mpL });
                L($"flap {f}: HighLiftDevice plate {sg * FlapVisualDeg} / lift frame {sg * FlapLiftDeg} deg (local X), deployedArea {FlapDeployedArea}, down below {FlapSpeedDeployed} m/s, up above {FlapSpeedRetracted}");
            }
        }

        // ------------------------------------------------------------------ landing gear: two retracting mains (inward, measured axis) + doors; fixed castoring tail wheel
        class GearSpec { public string strut, wheel, part; public float fold, travel, k, c, maxComp, mass, drag; public bool steer, brake; public float diff; public Vector3 axis; }
        static readonly Dictionary<LandingGear, Transform> gearHinges = new Dictionary<LandingGear, Transform>();

        static List<LandingGear> Gear()
        {
            var list = new List<LandingGear>();
            foreach (var s in new[] { "L", "R" })
            {
                var gm = contract["gear"]["main"][s];
                var ax = new Vector3((float)gm["axis_unity"][0], (float)gm["axis_unity"][1], (float)gm["axis_unity"][2]);
                float deg = (float)gm["retract_deg"];
                list.Add(MakeGear(new GearSpec { strut = $"gear_main_{s}_strut", wheel = $"gear_main_{s}_wheel", part = "wing_inner_" + s, fold = RetractingMains ? deg : 0.5f,
                    travel = GearMainTravel, k = GearMainK, c = GearMainC, maxComp = GearMainMaxComp, mass = 40f, drag = MainGearDrag, steer = false, brake = true, diff = s == "L" ? -1f : 1f, axis = ax },
                    "CAS1:gear_" + s + "_sprung", "COIN:wheel_" + s));
            }
            list.Add(MakeGear(new GearSpec { strut = "gear_tail_strut", wheel = "gear_tail_wheel", part = "fus_tail", fold = 0.5f, travel = GearTailTravel, k = GearTailK, c = GearTailC,
                maxComp = GearTailMaxComp, mass = 8f, drag = 0f, steer = true, brake = false, diff = 0f, axis = Vector3.right }, "CAS1:gear_F_sprung", "COIN:wheel_F"));
            return list;
        }

        static LandingGear MakeGear(GearSpec g, string tplGear, string tplWheel)
        {
            var strut = Find(g.strut); var wheel = Find(g.wheel); var part = parts[g.part];
            float r = wheel.GetComponent<MeshFilter>().sharedMesh.bounds.extents.y;
            Vector3 axle = wheel.position;
            // frame: local X = the retraction axis; hinge = identity child, so LandingGear's (fold, 0, 0) euler is a pure rotation about that axis
            var frame = NewGO(g.strut.Replace("_strut", "_frame"), part.transform, strut.position, Quaternion.FromToRotation(Vector3.right, g.axis.normalized));
            var hinge = NewGO(g.strut.Replace("_strut", "_hinge"), frame.transform, strut.position, frame.transform.rotation);
            strut.SetParent(hinge.transform, true);
            var sprung = NewGO(g.strut.Replace("_strut", "_leg"), hinge.transform, strut.position, part.transform.rotation);
            var unsprung = NewGO(g.strut.Replace("_strut", "_unsprung"), sprung.transform, axle, part.transform.rotation);
            wheel.SetParent(unsprung.transform, true);
            var bump = NewGO(g.strut.Replace("_strut", "_bumpstop"), sprung.transform, axle + Vector3.up * (g.travel - r), part.transform.rotation);
            var dust = CopyParticle(TplFind(tplWheel).GetComponent<ParticleSystem>(), unsprung.transform, axle - Vector3.up * r, g.strut + "_dust");
            var tw = TplFind(tplWheel).GetComponents<AudioSource>();
            var a0 = CloneComp(tw[0], wheel.gameObject); var a1 = CloneComp(tw[1], wheel.gameObject);
            var box = sprung.AddComponent<BoxCollider>();
            var sb = strut.GetComponent<MeshFilter>().sharedMesh.bounds;
            box.center = sprung.transform.InverseTransformPoint(strut.TransformPoint(sb.center)); box.size = sb.size; box.enabled = false;
            var lg = CloneComp(TplComp<LandingGear>(tplGear), sprung);
            S(lg, "attachedPart", part); S(lg, "aircraft", aircraft);
            S(lg, "extendedDrag", part.dragArea + g.drag);       // LandingGear.Start takes retractedDrag = the part's own dragArea
            S(lg, "bumpStop", bump); S(lg, "unsprung", unsprung);
            S(lg, "suspensionTravel", g.travel); S(lg, "springRate", g.k); S(lg, "dampingRate", g.c);
            S(lg, "castPoint", bump.transform); S(lg, "wheelRadius", r);
            S(lg, "wheels", new[] { wheel }); S(lg, "axle", unsprung.transform);
            SetSeq(lg, "joints", new object[0]);
            S(lg, "tireNoiseSound", a0); S(lg, "tireSkidSound", a1);
            S(lg, "maxCompression", g.maxComp); S(lg, "mass", g.mass); S(lg, "gearCollider", box);
            S(lg, "gearHinge", hinge.transform); S(lg, "hingeFoldMotion", Vector3.zero);
            // fold sign: the one that takes the wheel to the contract's stowed position
            float fold = g.fold;
            if (g.brake && RetractingMains)
            {
                var side = g.strut.Contains("_L_") ? "L" : "R";
                var up = UnityPos(contract["gear"]["main"][side]["wheel_up"]);
                float Err(float f) { hinge.transform.localRotation = Quaternion.Euler(f, 0, 0); var w = wheel.position; hinge.transform.localRotation = Quaternion.identity; return (w - up).magnitude; }
                fold = Err(g.fold) <= Err(-g.fold) ? g.fold : -g.fold;
                L($"gear {g.strut}: fold {fold:F1} deg puts the wheel {Err(fold) * 1000:F0} mm from the stowed target (other sense {Err(-fold) * 1000:F0} mm)");
            }
            S(lg, "foldDegrees", fold); S(lg, "foldSpeed", 30f);
            S(lg, "strutRotationTransform", null); S(lg, "strutRotation", 0f);
            SetSeq(lg, "movingParts", new object[0]);
            S(lg, "steering", g.steer); S(lg, "braked", g.brake);
            S(lg, "steeringLock", g.steer ? TailSteeringLock : 0f);
            if (g.brake) { S(lg, "frictionCoef", MainGearFriction); S(lg, "response", 1f); }
            if (!g.brake && R1bTailGear) S(lg, "contactArea", GearTailContactArea);
            S(lg, "steeringSpeed", g.steer ? 60f : 0f); S(lg, "aligningStrength", g.steer ? TailAligning : 0f);
            S(lg, "differentialBrakeFactor", g.diff);
            S(lg, "dust", dust);
            var doors = new List<LandingGear.GearDoor>();
            if (g.brake && InnerWellDoors)
            {
                var side = g.strut.Contains("_L_") ? "L" : "R";
                var hb = DoorHinge(Find($"gear_door_{side}"), contract["gear"]["main"][side]["door"]);
                doors.Add(new LandingGear.GearDoor { transform = hb.Item1, closedAngle = Vector3.zero, openAngle = new Vector3(0, 0, hb.Item2) });
            }
            S(lg, "gearDoors", doors);
            gearHinges[lg] = hinge.transform;
            L($"gear {g.strut}: r={r:F3} axle={axle.ToString("F3")} travel={g.travel} k={g.k} fold={fold} steer={g.steer} brake={g.brake} part={part.name} doors={doors.Count}");
            if (g.brake && SplitMainGear) GripGear.Add(lg, MainBrakeShare, MainGearFriction, GripFriction, BrakedRolling, GripRolling, L);
            if (g.brake && MainCastor) GripGear.Castor(lg, MainCastorRange, MainCastorAlign, L);
            return lg;
        }

        // door modelled OPEN in the file (gear down): hingeA local Z = hinge axis, hingeB animated (localEulerAngles.z); the door re-posed CLOSED under hingeB.
        // Blender +a about b = Unity AngleAxis(-a, u(b)), so the file's open pose is AngleAxis(-open, axis) from closed.
        static (Transform, float) DoorHinge(Transform door, Newtonsoft.Json.Linq.JToken dj)
        {
            var axisW = new Vector3((float)dj["axis_unity"][0], (float)dj["axis_unity"][1], (float)dj["axis_unity"][2]).normalized;
            float open = (float)dj["open_deg"];
            var parent = door.parent;
            var perp = Vector3.Cross(axisW, Vector3.right).sqrMagnitude > 0.01f ? Vector3.Cross(axisW, Vector3.right).normalized : Vector3.up;
            var qa = Quaternion.LookRotation(axisW, perp);
            var ha = NewGO(door.name + "_hingeA", parent, door.position, qa);
            var hb = NewGO(door.name + "_hingeB", ha.transform, door.position, qa);
            var mf = door.GetComponent<MeshFilter>(); var c0 = mf.sharedMesh.bounds.center;
            float openSigned = -open;
            // verify the closed pose is the higher one (flush in the well); flip the sense if the conversion assumption is wrong
            var w0 = door.TransformPoint(c0);
            var closedRot = Quaternion.AngleAxis(-openSigned, axisW);
            var w1 = door.position + closedRot * (w0 - door.position);
            var w2 = door.position + Quaternion.AngleAxis(openSigned, axisW) * (w0 - door.position);
            if (w2.y > w1.y) { openSigned = -openSigned; closedRot = Quaternion.AngleAxis(-openSigned, axisW); }
            door.rotation = closedRot * door.rotation;
            door.SetParent(hb.transform, true);
            hb.transform.localEulerAngles = new Vector3(0, 0, openSigned);
            L($"door {door.name}: axis {axisW.ToString("F3")} open {openSigned:F1} deg about local Z; closed centre y {Mathf.Max(w1.y, w2.y):F3} vs open {w0.y:F3}");
            return (hb.transform, openSigned);
        }

        static Vector3 UnityPos(Newtonsoft.Json.Linq.JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);

        // ------------------------------------------------------------------ LF-40 R1 propulsion (design 0.1 #2-3, C1, C2, 3.4, 7)
        // Two TurbineEngines on the engine_L / engine_R empties (children of fus_engine), both in the powerSources of ONE Transmission on fus_engine;
        // two ConstantSpeedProps (prop_aft turnDirection +1, prop_fwd -1, pitchDirection -1 on both: SetPitch multiplies by turnDirection,
        // ConstantSpeedProp.cs:732, the MSB1780Build contra pattern) on their own UnitParts, both outputs of that Transmission. oppositeCorner
        // null on both (ConstantSpeedProp.cs:227 / 422-424 chain blade damage between props). criticalParts = fus_engine only (never a prop part:
        // losing a row must not kill an engine; TurbineSubParts off, design C10).
        static readonly List<TurbineEngine> engines = new List<TurbineEngine>();
        static readonly List<ConstantSpeedProp> rows = new List<ConstantSpeedProp>();
        static void Engine()
        {
            engines.Clear(); rows.Clear();
            var startup = CloneComp(TplAudio("COIN:cockpit_F", "cricket_startup"), parts["LF40"].gameObject);
            var eng = parts["fus_engine"].gameObject;
            var engGOs = new List<GameObject>();
            foreach (var side in new[] { "L", "R" })
            {
                var eg = Find("engine_" + side).gameObject;
                CloneComp(TplAudio("COIN:COIN", "cricket_turbine"), eg);
                var te = CloneComp(TplComp<TurbineEngine>("CAS1:engine_L"), eg);
                te.maxRPM = EngineRpm; te.minRPM = EngineMinRpm; te.maxPower = EnginePower; te.spoolUpTime = EngineSpoolUp; S(te, "startupTime", EngineStartup);
                S(te, "pitch", 0.16f); S(te, "volume", 0.06f);
                S(te, "startupAudio", startup); te.aircraft = aircraft;
                S(te, "heatHazeParticles", new ParticleSystem[0]);
                S(te, "maxFuelConsumption", EngineFuelKgS); S(te, "IRMin", EngineIRMin); S(te, "IRMax", EngineIRMax);
                S(te, "IRSourceTransform", Find("exhaust_point_" + side));
                S(te, "criticalParts", TurbineSubParts ? new UnitPart[] { EngineSubPart(side, eg.transform), parts["fus_engine"] } : new UnitPart[] { parts["fus_engine"] });
                S(te, "criticalDamageThreshold", 40f);
                try { S(te, "failureMessage", side == "L" ? "LEFT ENGINE FAILURE" : "RIGHT ENGINE FAILURE"); S(te, "failureMessageAudio", null); } catch { }
                S(te, "failureTransform", NewGO("engine_fail_" + side, eg.transform, eg.transform.position + new Vector3(0, 0.3f, 0.2f), Quaternion.identity).transform);
                engines.Add(te); engGOs.Add(eg);
            }
            var tr = CloneComp(TplComp<Transmission>("COIN:COIN"), eng);
            S(tr, "powerSources", engGOs.ToArray());
            Row("prop_aft", "prop_hub_aft", 1, tr);
            Row("prop_fwd", "prop_hub_fwd", -1, tr);
            L($"propulsion: {engines.Count} TurbineEngines x {EnginePower / 1000f} kW at {EngineRpm} rpm in one Transmission (powerSources {string.Join(", ", engGOs.Select(g => g.name))}) -> {rows.Count} props, turn +1 / -1");
        }

        // LF-40 R5 (design C10, flag TurbineSubParts, default OFF): the turbine core as its own plain UnitPart under fus_engine (Awake attaches it to
        // fus_engine, UnitPart.cs:141-152); a capsule collider round the core inside the cowl; it never detaches (TakeDamage detaches a non-AeroPart
        // only below structuralThreshold, UnitPart.cs:326); the engine dies when this part's condition reaches 0 (TurbineEngine.cs:180-189) or when
        // fus_engine is shot off (fus_engine stays in criticalParts: onPartDetached, TurbineEngine.cs:105-109).
        static UnitPart EngineSubPart(string side, Transform core)
        {
            var go = NewGO("turbine_" + side, parts["fus_engine"].transform, core.position, parts["fus_engine"].transform.rotation);
            var cap = go.AddComponent<CapsuleCollider>();
            cap.direction = 2; cap.radius = TurbineCapsuleR; cap.height = TurbineCapsuleLen + 2f * TurbineCapsuleR; cap.center = Vector3.zero;
            var up = go.AddComponent<UnitPart>();
            S(up, "parentUnit", aircraft);
            up.mass = TurbineSubPartMass;
            var tpl = (ArmorProperties)Fld(typeof(UnitPart), "armorProperties").GetValue(TplComp<AeroPart>("COIN:fuselage"));
            S(up, "armorProperties", new ArmorProperties { pierceArmor = PartPierceArmor, blastArmor = tpl.blastArmor, fireArmor = 0f, pierceTolerance = tpl.pierceTolerance,
                blastTolerance = tpl.blastTolerance, fireTolerance = LaserFireTolerance, overpressureLimit = tpl.overpressureLimit });
            S(up, "structuralThreshold", -1e6f);
            S(up, "integrityThreshold", float.MinValue);
            var dmf = Fld(typeof(UnitPart), "damageMaterial");
            var dm = System.Activator.CreateInstance(dmf.FieldType); S(dm, "renderers", new List<Renderer>()); dmf.SetValue(up, dm);
            S(up, "damageEffects", new List<DamageEffect>());
            S(up, "disintegrateObjects", new GameObject[0]);
            parts["fus_engine"].mass -= TurbineSubPartMass;
            L($"R5 TurbineSubParts: {go.name} UnitPart {TurbineSubPartMass} kg, capsule r {TurbineCapsuleR} len {TurbineCapsuleLen}, never detaches");
            return up;
        }

        static void Row(string partName, string hubName, int turn, Transmission tr)
        {
            var propGO = parts[partName].gameObject;
            var hubVis = Find(hubName);
            var pa = CloneComp(TplAudio("COIN:propHub", "cricket_exterior"), propGO);
            var csp = CloneComp(TplComp<ConstantSpeedProp>("COIN:propHub"), propGO);
            S(csp, "unitPart", parts[partName]); S(csp, "transmission", tr); S(csp, "oppositeCorner", null);
            var fTurn = Fld(typeof(ConstantSpeedProp), "turnDirection"); fTurn.SetValue(csp, Enum.ToObject(fTurn.FieldType, turn));
            var fPitch = Fld(typeof(ConstantSpeedProp), "pitchDirection"); fPitch.SetValue(csp, Enum.ToObject(fPitch.FieldType, -1));
            var blades = new List<object>(); var dmg = new List<Mesh>(); float R = 0f;
            foreach (var bmf in hubVis.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.Contains("_blade")).OrderBy(m => m.name).ToList())
            {
                var radial = bmf.transform.up;
                float tip = bmf.sharedMesh.bounds.max.y; R = Mathf.Max(R, tip);
                var F = propGO.transform.forward;
                var broot = NewGO(bmf.name + "_root", hubVis, hubVis.position, Quaternion.LookRotation(radial, Vector3.Cross(radial, -F)));
                bmf.transform.SetParent(broot.transform, true);
                var tang = Vector3.Cross(-F, radial) * turn;   // along the blade motion (MSB1780Build.cs:1383); without * turn the front row read AoA near +-180 deg (sound 0/1, overspeed, no thrust)
                var lt = NewGO(bmf.name + "_lift", broot.transform, hubVis.position + radial * tip, Quaternion.LookRotation(tang, F));
                var b = New(typeof(ConstantSpeedProp.PropBlade));
                S(b, "transform", broot.transform); S(b, "liftTransform", lt.transform); S(b, "mass", 14f);
                ((ConstantSpeedProp.PropBlade)b).renderer = bmf.GetComponent<MeshRenderer>();
                ((ConstantSpeedProp.PropBlade)b).bladeMeshFilter = bmf;
                blades.Add(b);
                if (dmg.Count == 0) foreach (var f in new[] { 0.25f, 0.5f, 0.75f, 0.95f }) dmg.Add(TruncatedBlade(bmf.sharedMesh, tip * f, $"{bmf.name}_dmg{(int)(f * 100)}"));
            }
            SetSeq(csp, "blades", blades);
            S(csp, "hubVisible", hubVis.gameObject);
            var disc = NewGO(partName + "_disc", hubVis, hubVis.position + hubVis.forward * 0.01f, hubVis.rotation);
            disc.AddComponent<MeshFilter>(); var dr = disc.AddComponent<MeshRenderer>(); dr.sharedMaterial = mats["propdisc"]; dr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            S(csp, "propDisc", disc.GetComponent<MeshFilter>());
            S(csp, "bladeDamageMeshes", dmg.ToArray());
            S(csp, "fragmentPrefab", null);
            SetSeq(csp, "propDiscMeshes", new Mesh[] { null, BlurStageMesh(partName + "_blur1", R * 1.01f, 0.5f), BlurStageMesh(partName + "_blur2", R * 1.01f, 0f) });
            S(csp, "propDiskThicknessMin", 1f); S(csp, "propDiskThicknessMax", 1f);
            S(csp, "propBlurLightsMaterial", null);
            var strikeGO = NewGO(partName + "_strike", propGO.transform, hubVis.position, propGO.transform.rotation, 15);
            var smc = strikeGO.AddComponent<MeshCollider>(); smc.sharedMesh = CylinderMesh(partName + "_strike", R, StrikeHalfT, 24); smc.convex = true; smc.isTrigger = true;
            var psd = CloneComp(TplComp<PropStrikeDetector>("COIN:propDiscCollider"), strikeGO);
            S(psd, "currentRadius", R); S(psd, "propCollider", smc);
            S(csp, "propDiscCollider", smc); S(csp, "propStrikeDetector", psd);
            S(csp, "momentOfInertia", PropMoI); S(csp, "bladeLength", BladeLength); S(csp, "hubRadius", HubRadius);
            S(csp, "rpmLimit", PropRpm); S(csp, "nominalPower", RowNominalPower); S(csp, "propTorqueLimit", PropTorqueLimit);
            S(csp, "bladeEfficiency", BladeEfficiency); S(csp, "targetAOA", PropTargetAoA);
            S(csp, "propAudio", pa);
            rows.Add(csp);
            L($"prop {partName}: turn {turn}, mesh tip radius {R:F3} m, {blades.Count} blades, bladeLength {BladeLength}, rpmLimit {PropRpm}, nominal {RowNominalPower / 1000f} kW, hub {hubVis.position.ToString("F3")}");
        }

        static Mesh BlurStageMesh(string name, float R, float vBase, int seg = 64)
        {
            var v = new List<Vector3> { Vector3.zero }; var uv = new List<Vector2> { new Vector2(0.5f, vBase + 0.25f) }; var t = new List<int>();
            for (int i = 0; i <= seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                v.Add(new Vector3(Mathf.Cos(a) * R, Mathf.Sin(a) * R, 0));
                uv.Add(new Vector2(0.5f + 0.5f * Mathf.Cos(a), vBase + 0.25f + 0.25f * Mathf.Sin(a)));
            }
            for (int i = 1; i <= seg; i++) t.AddRange(new[] { 0, i + 1, i });
            return NewMesh(name, v.ToArray(), t.ToArray(), uv.ToArray());
        }

        // ------------------------------------------------------------------ weapons (design 2.2 / 2.4): Type 97 x2 (one Gun, 2 muzzles), Type 99 x2 (one Gun per wing), tail hook
        static WeaponMount ammo97, ammo99, hookMount; static WeaponInfo info97, info99;
        static GameObject hookGO;
        static List<LandingGear> gearList = new List<LandingGear>();   // LF-40 R3: [main L, main R, tail] for the gear lamps / strip entries
        static readonly List<HardpointSet> sets = new List<HardpointSet>();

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
            var wi = Asset<WeaponInfo>($"MonoBehaviour/{stock}_PLACEHOLDER.asset");
            if (!OwnGunInfos) return wi;
            wi = Object.Instantiate(wi); wi.name = name;
            wi.weaponName = wname; wi.shortName = sname; wi.description = desc;
            wi.muzzleVelocity = v0; wi.maxSpeed = v0; wi.dragCoef = drag; wi.pierceDamage = pierce; wi.blastDamage = blast;
            wi.massPerRound = mass; wi.boresight = true; wi.targetRequirements.maxRange = range;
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

        static int Gcd(int a, int b) { a = Math.Abs(a); b = Math.Abs(b); while (b != 0) { int t = a % b; a = b; b = t; } return a; }
        static Gun MakeGun(string name, Gun template, Transform parent, Vector3 at, Transform[] muzzles, Transform[] flashes, WeaponInfo info, float rate, int rounds, int tracerRatio, float tracerSize, Color tracer, float spread)
        {
            var go = NewGO(name, parent, at, Quaternion.identity);
            foreach (var a in template.GetComponents<AudioSource>()) CloneComp(a, go).loop = false;   // Gun.Awake makes source[1] its sustained loop
            var gun = CloneComp(template, go);
            gun.attachedUnit = aircraft; gun.info = info;
            S(gun, "magazineCapacity", rounds); S(gun, "magazines", 0); S(gun, "startLoaded", true);
            S(gun, "fireRate", rate); S(gun, "muzzles", muzzles);
            S(gun, "tracerRatio", tracerRatio); S(gun, "tracerSize", tracerSize); S(gun, "tracerColor", tracer);
            S(gun, "bulletSpread", spread);
            S(gun, "recoilTransform", null); S(gun, "spinTransform", null);
            try { S(gun, "heatEnabled", false); } catch { }
            var ps = new List<ParticleSystem>();
            foreach (var fl in flashes) ps.AddRange(CopyMuzzleParticles(template, fl));
            S(gun, "muzzleParticles", ps.ToArray());
            return gun;
        }

        // LF-40 R1 weapons (design 6, 6.2; decision 0): our own 30 mm cannon x2 (one Gun per wing_inner, one HardpointSet, own ammo mount, no
        // gear safety) + the A6M2 tail hook (stock TailHook, our A-frame, a real visible working hook). No nose guns (the troughs hold the sensors,
        // design 3.3): the A6M2 Type 97 muzzle / flash empties stay in the model unused. Stores / pylons: R3. The 30 mm sits on the A6M2 Type 99
        // cannon bodies / muzzles / flashes in R1 (R3 models the 30 mm barrels and belt boxes); the HUD icon is a PLACEHOLDER (the A6M2 Type 99
        // icon under an lf40_ name; R3 draws our own from the 30 mm model, never a stock icon).
        static WeaponMount ammo30; static WeaponInfo info30;
        static void Weapons()
        {
            sets.Clear();
            var g20 = tpl["gun_20mm_pod"].GetComponentInChildren<Gun>(true);
            var stock30 = Asset<WeaponInfo>("MonoBehaviour/Gun30mm_Chaingun_Turret_PLACEHOLDER.asset");
            info30 = OwnInfo("Gun30mm_Chaingun_Turret", "LF40_30mm_info", "30mm Cannon", "GUN 30MM",
                "Two single-barrel 30 mm cannon in the wing gun bays, belt-fed, 120 rounds each.", C30V0, stock30.dragCoef, C30Pierce, C30Blast, stock30.massPerRound,
                1500f, stock30.effectiveness.antiSurface, stock30.effectiveness.antiAir);
            if (OwnWeaponIcons)
            {
                S(info30, "weaponIcon", R3OwnIcon ? ImportRepoSprite(Path.Combine(RepoIcons, "lf40_icon_30mm.png"), "lf40_icon_30mm")
                    : ImportRepoSprite(Path.Combine(RepoIcons, "a6m2_icon_type99.png"), "lf40_icon_30mm_placeholder")); EditorUtility.SetDirty(info30);
            }
            // ---- 30 mm x2: one Gun per wing_inner (each leaves with its wing), one set, one ammo mount (2 x 120)
            var hps = new List<Hardpoint>();
            foreach (var s in new[] { "L", "R" })
            {
                var w = parts["wing_inner_" + s];
                var g = MakeGun("cannon_30mm_" + s, g20, w.transform, Find("cannon_body_" + s).position, new[] { Find("muzzle_cannon_" + s) },
                    new[] { Find("flash_cannon_" + s) }, info30, C30Rate, C30RoundsPerGun, C30TracerRatio, 1.8f, new Color(32f, 10f, 1f), 1.6f);
                if (R8GunSound) StockGunSound(g);
                else if (OwnGunSounds)
                {   // one AudioSource => Gun.Awake sets no sustained loop: one fire sound per round (the A6M2 Type 99 / B-25H T13E1 pattern)
                    foreach (var a in g.GetComponents<AudioSource>().Skip(1).ToList()) Object.DestroyImmediate(a);
                    S(g, "pitch", (float)G(g, "pitch") * 0.8f);
                    if (T99FireSoundFix) S(g, "fireSounds", new[] { (AudioClip)G(g, "fireStart") });   // the A6M2 r6 fix (Gun.ShotSound indexes fireSounds)
                }
                hps.Add(HP(g.transform, w, new Weapon[] { g }));
            }
            ammo30 = AmmoMount("LF40_ammo_30", "30mm Cannon x2 (120 rpg)", info30, 2 * C30RoundsPerGun, C30AmmoMass);
            Set("30mm Cannons", new[] { ammo30 }, hps.ToArray());
            if (R3Pylons)
            {   // LF-40 R3 (design 6.1): HUD order 30 mm, Centreline, Inner, Outer, Tail Hook; stock mounts by jsonKey; hardpoints = the pylon bottom faces
                WeaponMount M_(string k) { var m = Mount(k); if (m == null) throw new Exception("no stock mount " + k); return m; }
                Set("Centreline", CentreStores.Select(M_), HP(Find("hp_centre"), parts["LF40"]));
                Set("Inner Pylons", InnerStores.Select(M_), HP(Find("hp_inner_L"), parts["wing_inner_L"]), HP(Find("hp_inner_R"), parts["wing_inner_R"]));
                Set("Outer Pylons", OuterStores.Select(M_), HP(Find("hp_outer_L"), parts["wing_mid_L"]), HP(Find("hp_outer_R"), parts["wing_mid_R"]));
            }
            // ---- tail hook (decision 0: the A6M2's own mount, our A-frame rendered, visible stowed in the belly recess; stock TailHook)
            var hookT = Find("tailhook");
            hookMount = Object.Instantiate(Mount("TailHook_Multirole1")); hookMount.name = "LF40_tailhook";
            hookMount.jsonKey = "LF40_tailhook"; hookMount.mountName = "Arrestor Hook"; hookMount.tailHook = true; hookMount.prefab = null;
            AssetDatabase.CreateAsset(hookMount, Folder + "/LF40_tailhook.asset");
            hookGO = BuildTailHookObject(hookT);
            Set("Tail Hook", new[] { hookMount }, HP(Find("hp_tailhook"), parts["fus_rear"]));      // R8: hinged in fus_rear (user test of r7b)
            foreach (var n in new[] { "hp_bomb_L", "hp_bomb_R", "hp_special" }) { var t = TryFind(n); if (t != null) Object.DestroyImmediate(t.gameObject); }
            var all = sets.SelectMany(x => x.hardpoints).OrderByDescending(h => h.transform.position.x).ThenByDescending(h => h.transform.position.z).ToList();
            for (int i = 0; i < all.Count; i++) all[i].HardpointIndex = i;
            weaponManager.hardpointSets = sets.ToArray();
            S(weaponManager, "aircraft", aircraft);
            L($"hardpoint sets: {string.Join(" | ", sets.Select(x => $"{x.name} ({x.hardpoints.Count} hp, {x.weaponOptions.Count - 1} options)"))}");
            L($"guns: 30 mm muzzles {Find("muzzle_cannon_L").position.ToString("F3")} / {Find("muzzle_cannon_R").position.ToString("F3")}; prop planes z {Find("prop_hub_aft").position.z:F3} / {Find("prop_hub_fwd").position.z:F3}");
        }

        // =================================================================== round 2 / 3 stores (design 2.2-2.4, 3.3-3.4)
        // Store models come in the FBX (blender/a6m2/a6m2_parts.build_stores, once at the right / centre hardpoint) and are taken OUT of the
        // aircraft before the parts are built: the bomb and rack meshes go into our own mount prefabs (NimrodBuild Cooper pattern).
        class StoreMesh { public Mesh mesh; public Material[] mats; public Vector3 localPos; public Quaternion localRot; }
        static readonly Dictionary<string, StoreMesh> stores = new Dictionary<string, StoreMesh>();
        static WeaponMount no6Mount, tokkoMount; static WeaponInfo no6Info, tokkoInfo; static MissileDefinition no6Def, tokkoDef;
        static GameObject no6BombGO, no6MountGO, tokkoBombGO, tokkoMountGO;
        static int setBombs = -1, setSpecial = -1;

        static void TakeStores()
        {
            stores.Clear();
            foreach (var (n, hp) in new[] { ("store_no6_bomb", "hp_bomb_R"), ("store_no6_rack", "hp_bomb_R"), ("store_tokko_bomb", "hp_special"), ("store_tokko_rack", "hp_special") })
            {
                var t = Find(n); var h = Find(hp);
                var mesh = t.GetComponent<MeshFilter>().sharedMesh;
                if (n.EndsWith("_bomb"))
                {   // pivot = the bomb's bounds centre (= its capsule centre): Missile.DetectCollisions linecasts from transform.position (Nimrod 1.4.0)
                    var c = mesh.bounds.center;
                    var mc = Object.Instantiate(mesh); mc.name = mesh.name + "_centred";
                    mc.vertices = mesh.vertices.Select(v => v - c).ToArray(); mc.RecalculateBounds();
                    generatedMeshes.Add(mc);
                    stores[n] = new StoreMesh { mesh = mc, mats = t.GetComponent<MeshRenderer>().sharedMaterials, localPos = h.InverseTransformPoint(t.TransformPoint(c)), localRot = Quaternion.Inverse(h.rotation) * t.rotation };
                }
                else stores[n] = new StoreMesh { mesh = mesh, mats = t.GetComponent<MeshRenderer>().sharedMaterials, localPos = h.InverseTransformPoint(t.position), localRot = Quaternion.Inverse(h.rotation) * t.rotation };
            }
            foreach (var n in stores.Keys.ToList()) Object.DestroyImmediate(Find(n).gameObject);
            L($"stores taken out of the aircraft: {string.Join(", ", stores.Select(kv => $"{kv.Key} {kv.Value.mesh.vertexCount} v at {kv.Value.localPos.ToString("F3")}"))}");
        }

        // Our bomb object: our mesh + the stock bomb's component values (Missile, seeker, MissileNetworkTransform), references re-wired.
        // seekerFrom = null keeps the stock OpticalSeekerBomb; else an OpticalSeeker copied from that template (the Genie's, design 3.4).
        static GameObject BuildBombObject(string name, string tplName, StoreMesh sm, MissileDefinition def, WeaponInfo info, float mass, float yield, float pierce, float finArea,
            float armDelay, string seekerFrom, float timeFuse)
        {
            var t = tpl[tplName];
            var go = new GameObject(name) { layer = t.layer };
            go.AddComponent<MeshFilter>().sharedMesh = sm.mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = sm.mats;
            go.AddComponent<Mirage.NetworkIdentity>();
            var rb = go.AddComponent<Rigidbody>(); EditorUtility.CopySerialized(t.GetComponent<Rigidbody>(), rb); rb.mass = mass;
            var cc = go.AddComponent<CapsuleCollider>(); EditorUtility.CopySerialized(t.GetComponent<CapsuleCollider>(), cc);
            var b = sm.mesh.bounds; cc.center = b.center; cc.direction = 2; cc.radius = Mathf.Min(b.extents.x, b.extents.y) * 0.85f; cc.height = b.size.z;
            var mis = (Missile)go.AddComponent(t.GetComponent<Missile>().GetType());
            EditorUtility.CopySerialized(t.GetComponent<Missile>(), mis);
            var so = new SerializedObject(mis); var it = so.GetIterator(); bool enter = true;
            while (it.Next(enter)) { enter = true; if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue != null && IsTemplateObject(it.objectReferenceValue)) it.objectReferenceValue = null; }
            so.ApplyModifiedPropertiesWithoutUndo();
            mis.definition = def;
            S(mis, "mass", mass); S(mis, "blastYield", yield); S(mis, "pierceDamage", pierce); S(mis, "finArea", finArea); S(mis, "info", info);
            if (seekerFrom == null)
            {
                var seekT = t.GetComponent<OpticalSeekerBomb>();
                var seek = (OpticalSeekerBomb)go.AddComponent(seekT.GetType()); EditorUtility.CopySerialized(seekT, seek); S(seek, "missile", mis);
                S(seek, "armDelay", armDelay); S(seek, "altitudeFuseHeight", 0f); S(seek, "triggerMissileWarning", false);
            }
            else
            {
                var seekT = tpl[seekerFrom].GetComponentInChildren<OpticalSeeker>(true);
                if (seekT == null) throw new Exception("no OpticalSeeker on template " + seekerFrom);
                var seek = (OpticalSeeker)go.AddComponent(seekT.GetType()); EditorUtility.CopySerialized(seekT, seek);
                var so3 = new SerializedObject(seek); var it3 = so3.GetIterator(); bool en3 = true;
                while (it3.Next(en3)) { en3 = true; if (it3.propertyType == SerializedPropertyType.ObjectReference && it3.objectReferenceValue != null && IsTemplateObject(it3.objectReferenceValue)) it3.objectReferenceValue = null; }
                so3.ApplyModifiedPropertiesWithoutUndo();
                S(seek, "missile", mis);
                S(seek, "timeFuse", timeFuse); S(seek, "armDelay", 0f); S(seek, "tangibleDelay", 5f); S(seek, "proximityFuse", false); S(seek, "triggerMissileWarning", false);
            }
            var mntT = t.GetComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>();
            var mnt = go.AddComponent<NuclearOption.NetworkTransforms.MissileNetworkTransform>(); EditorUtility.CopySerialized(mntT, mnt); S(mnt, "Missile", mis);
            L($"bomb object {name}: {sm.mesh.vertexCount} v, length {b.size.z:F2} m (bounds {b.size.ToString("F2")}), mass {mass}, yield {yield}, pierce {pierce}, " +
              (seekerFrom == null ? $"OpticalSeekerBomb armDelay {armDelay}" : $"OpticalSeeker ({seekerFrom}) timeFuse {timeFuse}"));
            return go;
        }

        // Single-store mount object: our rack at the hardpoint, one child with the bomb mesh + the stock single mount's MountedMissile / AudioSource.
        static GameObject BuildSingleMountObject(string name, StoreMesh rack, StoreMesh bomb, string tplChild, WeaponInfo info)
        {
            var go = new GameObject(name);
            var rk = new GameObject("rack"); rk.transform.SetParent(go.transform, false);
            rk.transform.localPosition = rack.localPos; rk.transform.localRotation = rack.localRot;
            rk.AddComponent<MeshFilter>().sharedMesh = rack.mesh; rk.AddComponent<MeshRenderer>().sharedMaterials = rack.mats;
            var tb = TplFind(tplChild);
            var c = new GameObject("bomb (1)"); c.transform.SetParent(go.transform, false);
            c.transform.localPosition = bomb.localPos; c.transform.localRotation = bomb.localRot;
            c.AddComponent<MeshFilter>().sharedMesh = bomb.mesh; c.AddComponent<MeshRenderer>().sharedMaterials = bomb.mats;
            var bc = c.AddComponent<BoxCollider>(); bc.center = bomb.mesh.bounds.center; bc.size = bomb.mesh.bounds.size;
            var src = tb.GetComponent<AudioSource>();
            if (src != null) { var au = c.AddComponent<AudioSource>(); EditorUtility.CopySerialized(src, au); }
            var mmT = tb.GetComponent<MountedMissile>();
            var mm = (MountedMissile)c.AddComponent(mmT.GetType()); EditorUtility.CopySerialized(mmT, mm);
            S(mm, "info", info); S(mm, "attachedUnit", null);
            Remap(mm);
            return go;
        }

        static void Stores()
        {
            // ---- Type 97 No.6 60 kg (design 2.2): own info / definition / bomb / single mount with our rack, one per wing_inner
            no6Info = Object.Instantiate(Asset<WeaponInfo>("MonoBehaviour/info_bomb_125_1_PLACEHOLDER.asset")); no6Info.name = "LF40_no6_info";
            no6Info.weaponName = "Type 97 No.6 60 kg"; no6Info.shortName = "NO.6 60KG";
            no6Info.description = "Type 97 No.6 60 kg land bomb, one under each wing on the Zero's own rack: impact fuze, light blast for strafing-run targets.";
            no6Info.massPerRound = NO6Mass; no6Info.costPerRound = no6Info.costPerRound * 0.5f;
            S(no6Info, "weaponIcon", ImportRepoSprite(Path.Combine(RepoIcons, "lf40_icon_no6.png"), "lf40_icon_no6"));
            AssetDatabase.CreateAsset(no6Info, Folder + "/LF40_no6_info.asset");
            no6Def = Object.Instantiate(Asset<MissileDefinition>("MonoBehaviour/Bomb_125_1_PLACEHOLDER.asset")); no6Def.name = "LF40_no6";
            no6Def.jsonKey = "LF40_no6"; no6Def.unitName = "Type 97 No.6 60 kg"; no6Def.code = "NO.6"; ((UnitDefinition)no6Def).mass = NO6Mass; no6Def.unitPrefab = null;
            AssetDatabase.CreateAsset(no6Def, Folder + "/LF40_no6.asset");
            no6BombGO = BuildBombObject("LF40_no6", "bomb_125_1", stores["store_no6_bomb"], no6Def, no6Info, NO6Mass, NO6Yield, 120f, 0.05f, 2.0f, null, 0f);
            no6MountGO = BuildSingleMountObject("LF40_no6_x1", stores["store_no6_rack"], stores["store_no6_bomb"], "bomb_125_single:bomb (1)", no6Info);
            no6Mount = Object.Instantiate(Mount("bomb_125_single")); no6Mount.name = "LF40_no6_x1";
            no6Mount.jsonKey = "LF40_no6_x1"; no6Mount.info = no6Info; no6Mount.mountName = "Type 97 No.6 60 kg"; no6Mount.ammo = 1;
            no6Mount.mass = NO6Mass + 4f; no6Mount.drag = 0.08f; no6Mount.RCS = 0.015f; no6Mount.prefab = null;
            AssetDatabase.CreateAsset(no6Mount, Folder + "/LF40_no6_x1.asset");
            setBombs = sets.Count;
            Set("Bombs", new[] { no6Mount }, HP(Find("hp_bomb_L"), parts["wing_inner_L"]), HP(Find("hp_bomb_R"), parts["wing_inner_R"]));

            // ---- 250 kg special-attack charge (design 3.3-3.4): Event Content on the mount AND the definition; never in a loadout list
            if (Kamikaze)
            {
                tokkoInfo = Object.Instantiate(Asset<WeaponInfo>("MonoBehaviour/info_bomb_250_1_PLACEHOLDER.asset")); tokkoInfo.name = "LF40_tokko_info";
                tokkoInfo.weaponName = "250 kg Special Attack"; tokkoInfo.shortName = "250KG SA";
                tokkoInfo.description = "Event Content. A 250 kg charge fixed under the centre section: it bursts when triggered with the gear up in flight, and when the aircraft crashes or is shot down (plugin).";
                tokkoInfo.massPerRound = TokkoMass;
                tokkoInfo.bomb = false; tokkoInfo.missile = false; tokkoInfo.gun = false; tokkoInfo.nuclear = false; tokkoInfo.boresight = true;
                tokkoInfo.effectiveness = new RoleIdentity { antiSurface = 1f };
                tokkoInfo.targetRequirements.maxAltitude = -1f;          // CombatAI.AnalyzeTarget scores every target zero: the AI never picks or fires it
                S(tokkoInfo, "weaponIcon", ImportRepoSprite(Path.Combine(RepoIcons, "lf40_icon_tokko.png"), "lf40_icon_tokko"));
                AssetDatabase.CreateAsset(tokkoInfo, Folder + "/LF40_tokko_info.asset");
                tokkoDef = Object.Instantiate(Asset<MissileDefinition>("MonoBehaviour/Bomb_250_1_PLACEHOLDER.asset")); tokkoDef.name = "LF40_tokko_charge";
                tokkoDef.jsonKey = "LF40_tokko_charge"; tokkoDef.unitName = "250 kg Special Attack Charge"; tokkoDef.code = "250SA"; ((UnitDefinition)tokkoDef).mass = TokkoMass;
                tokkoDef.unitPrefab = null; tokkoDef.dontAutomaticallyAddToEncyclopedia = true; S(tokkoDef, "isEventContent", true);
                AssetDatabase.CreateAsset(tokkoDef, Folder + "/LF40_tokko_charge.asset");
                tokkoBombGO = BuildBombObject("LF40_tokko_charge", "bomb_250_1", stores["store_tokko_bomb"], tokkoDef, tokkoInfo, TokkoMass, TokkoYield, 350f, 0.08f, 0f, "AIR-2_Genie", TokkoTimeFuse);
                tokkoMountGO = BuildSingleMountObject("LF40_tokko_x1", stores["store_tokko_rack"], stores["store_tokko_bomb"], "bomb_250_single:bomb", tokkoInfo);
                foreach (var mm in tokkoMountGO.GetComponentsInChildren<MountedMissile>(true)) { try { S(mm, "railLength", 0f); } catch { } try { S(mm, "railDelay", 0f); } catch { } }
                tokkoMount = Object.Instantiate(Mount("bomb_250_single")); tokkoMount.name = "LF40_tokko_x1";
                tokkoMount.jsonKey = "LF40_tokko_x1"; tokkoMount.info = tokkoInfo; tokkoMount.mountName = "250 kg Special Attack (Event)"; tokkoMount.ammo = 1;
                tokkoMount.mass = TokkoMass + 12f; tokkoMount.drag = 0.12f; tokkoMount.RCS = 0.03f; tokkoMount.prefab = null;
                tokkoMount.GearSafety = true; tokkoMount.GroundSafety = true; tokkoMount.dontAutomaticallyAddToEncyclopedia = true;
                S(tokkoMount, "isEventContent", true);
                AssetDatabase.CreateAsset(tokkoMount, Folder + "/LF40_tokko_x1.asset");
                setSpecial = sets.Count;
                Set("Special", new[] { tokkoMount }, HP(Find("hp_special"), parts["LF40"]));
                sets[setBombs].precludingHardpointSets.Add((byte)setSpecial);
                sets[setSpecial].precludingHardpointSets.Add((byte)setBombs);
            }
            L($"stores: Bombs set {setBombs} (No.6 x1 per wing, yield {NO6Yield}), Special set {setSpecial} (charge yield {TokkoYield}, event content, precluding each other)");
        }

        static void SaveStorePrefabs()
        {
            foreach (var (go, def, info) in new[] { (no6BombGO, no6Def, no6Info), (tokkoBombGO, tokkoDef, tokkoInfo) })
            {
                if (go == null) continue;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.6): our bomb Missile: proxyFuse off until a seeker arms it (0.34.6: null fuse)
                { var pl = new List<string>(); Port035.PinOldBehaviour(go, null, pl); foreach (var x in pl) L(go.name + " " + x); }
#endif
                var bp = PrefabUtility.SaveAsPrefabAsset(go, $"{Folder}/{go.name}_bomb.prefab");
                Object.DestroyImmediate(go);
                def.unitPrefab = bp; EditorUtility.SetDirty(def);
                info.weaponPrefab = bp; EditorUtility.SetDirty(info);       // MountedMissile.RailLaunch spawns info.weaponPrefab (MountedMissile.cs:163)
            }
            no6BombGO = tokkoBombGO = null;
            foreach (var (go, mount) in new[] { (no6MountGO, no6Mount), (tokkoMountGO, tokkoMount) })
            {
                if (go == null) continue;
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.8)
                { var pl = new List<string>(); Port035.PinOldBehaviour(go, null, pl); foreach (var x in pl) L(go.name + " " + x); }
#endif
                var mp = PrefabUtility.SaveAsPrefabAsset(go, $"{Folder}/{go.name}.prefab");
                Object.DestroyImmediate(go);
                mount.prefab = mp; EditorUtility.SetDirty(mount);
            }
            no6MountGO = tokkoMountGO = null;
        }

        // R8 (user test of r7b: the 30 mm "sounds like an engine knocking"): r4 .. r7b played the burst-START clip once per round from one source.
        // Stock way (Gun.Awake / ShotSound / LoopSounds): two AudioSources on the gun, [0] plays fireStart / fireEnd, [1] loops fireSustained from the
        // second round until the trigger is let go. Clips and source settings of the stock 27 mm (1,700 rpm), pitched to our 1,650 rpm.
        public static bool R8GunSound = true;
        const float C30SoundPitch = 1650f / 1700f;
        static readonly string[] C30Clips = { "27mmAutocannon_begin_PLACEHOLDER", "27mmAutocannon_loop_1700rpm_PLACEHOLDER", "27mmAutocannon_stop_PLACEHOLDER" };
        static void StockGunSound(Gun g)
        {
            var src = tpl["gun_27mm_internal"].GetComponentsInChildren<Gun>(true).First(x => x.GetComponents<AudioSource>().Length == 2);
            foreach (var a in g.GetComponents<AudioSource>().ToList()) Object.DestroyImmediate(a);
            foreach (var a in src.GetComponents<AudioSource>()) CloneComp(a, g.gameObject).loop = false;      // Gun.Awake sets [1].loop and its clip
            foreach (var n in new[] { "fireStart", "fireSustained", "fireEnd", "volume" }) S(g, n, G(src, n));
            S(g, "fireSounds", new AudioClip[0]);
            S(g, "pitch", C30SoundPitch); S(g, "pitchVariation", 0f); S(g, "modifyPitch", false); S(g, "recoilSound", null);
        }

        static GameObject BuildTailHookObject(Transform hookT)
        {
            var th = contract["tailhook"];
            float len = (float)th["length"], stow = (float)th["stowed_up_deg"], dep = (float)th["deployed_deg"];
            var go = new GameObject("LF40_tailhook_mount");
            var hinge = new GameObject("hinge"); hinge.transform.SetParent(go.transform, false);
            var hook = new GameObject("hook"); hook.transform.SetParent(hinge.transform, false);
            var mesh = new GameObject("hook_mesh"); mesh.transform.SetParent(hook.transform, false);
            mesh.transform.localRotation = Quaternion.Euler(-stow, 0, 0);
            mesh.AddComponent<MeshFilter>().sharedMesh = hookT.GetComponent<MeshFilter>().sharedMesh;
            mesh.AddComponent<MeshRenderer>().sharedMaterials = hookT.GetComponent<MeshRenderer>().sharedMaterials;
            var end = new GameObject("hookEnd"); end.transform.SetParent(hook.transform, false); end.transform.localPosition = new Vector3(0, 0, -len);
            var cast = new GameObject("castPoint"); cast.transform.SetParent(end.transform, false);
            cast.transform.localPosition = new Vector3(0, 0, 0.887f * len); cast.transform.localRotation = Quaternion.Euler(180f, 0, 0);
            var t = go.AddComponent<TailHook>();
            EditorUtility.CopySerialized(TplComp<TailHook>("TailHook_Multirole1:TailHook_Multirole1"), t);
            Remap(t);
            // R8: TailHook.hinge is only the Linecast origin. From the visible pivot (fus_rear) the stowed line would hit the fus_tail collider: the hook
            // would be pushed up at every step and never come down. The origin stands inside the fus_tail hull; the hook turns about its own pivot.
            var castO = new GameObject("castOrigin"); castO.transform.SetParent(go.transform, false);
            castO.transform.localPosition = UnityPos(th["cast"]) - UnityPos(th["pivot"]);
            S(t, "hinge", castO.transform); S(t, "hook", hook.transform); S(t, "castPoint", cast.transform); t.hookEnd = end.transform;
            S(t, "stowedAngle", stow); S(t, "deployedAngle", dep);
            hook.transform.localEulerAngles = new Vector3(stow, 0, 0);
            Object.DestroyImmediate(hookT.gameObject);
            foreach (var pp in parts.Values) ((List<Renderer>)G(G(pp, "damageMaterial"), "renderers")).RemoveAll(r => r == null);
            L($"tail hook mount: length {len:F2} m, stowed {stow} deg, deployed {dep} deg, our A-frame rendered");
            return go;
        }

        // ------------------------------------------------------------------ cockpit (round 1 placeholder: stock pilot figure, bail-out; the real cockpit is round 4)
        static readonly List<Pilot> crew = new List<Pilot>();
        static Transform helmetCam;
        static void Cockpit()
        {
            var cp = parts["LF40"];
            var eye = Find("cockpit_eye");
            var fig = (GameObject)Object.Instantiate(TplFind("COIN:pilot").gameObject);
            fig.SetActive(true); fig.name = "pilot";
            foreach (var t in fig.GetComponentsInChildren<Transform>(true).ToList())
            {
                if (t == null || t.name != "EjectionSeat") continue;
                if (!R4Cockpit) { Object.DestroyImmediate(t.gameObject); continue; }
                // LF-40 R4 (GA-25X 0.3.1 / FD-32 pattern): the figure keeps its stock seat (mesh ejectionSeat, material Seats, COIN offset): the
                // seat that fires is the seat you see
                t.GetComponent<MeshFilter>().sharedMesh = Asset<Mesh>("Mesh/ejectionSeat_PLACEHOLDER.asset");
                t.GetComponent<MeshRenderer>().sharedMaterials = new[] { Asset<Material>("Material/Seats_PLACEHOLDER.mat") };
                var scol = t.GetComponent<MeshCollider>(); if (scol != null) scol.sharedMesh = Asset<Mesh>("Mesh/ejectionSeat_PLACEHOLDER.asset");
                L($"R4 stock EjectionSeat kept at {t.localPosition.ToString("F4")} in the figure");
            }
            fig.transform.SetParent(eye.parent, false);
            var cam = fig.GetComponentsInChildren<Transform>(true).First(t => t.name == "helmetCamPoint");
            fig.transform.rotation = Quaternion.LookRotation(Vector3.forward, Vector3.up);
            fig.transform.position += eye.position - cam.position;
            foreach (var comp in fig.GetComponentsInChildren<Component>(true)) if (comp != null) Remap(comp);
            var pc = fig.GetComponent<Pilot>();
            S(pc, "aircraft", aircraft); S(pc, "unitPart", cp); S(pc, "ejectionSeat", R4Cockpit); S(pc, "autoTrimmer", controlsFilter);
            S(pc, "pilotCollider", fig.GetComponent<CapsuleCollider>());
            pc.exitDirection = Pilot.ExitDirection.Left;
            helmetCam = cam; crew.Add(pc);
            if (SlidingHood) BuildHood(cp);
            else S(aircraft, "canopies", new Canopy[0]);
            L($"pilot eye {cam.position.ToString("F3")} vs cockpit_eye {eye.position.ToString("F3")}");

            // cockpit-layer copies (exterior originals hidden in cockpit view); glass copies use the stock cockpit-side glass
            var cockpitR = new List<Renderer>(); var exteriorR = new List<Renderer>();
            var copyNames = new List<string> { "fus_center", "fus_engine", "wing_C" };
            if (!R8CockpitCanopy) copyNames.AddRange(new[] { "canopy_windscreen", "canopy_hood", "canopy_rear" });
            if (R4Cockpit)
            {   // LF-40 R4: the stock FS-12 stick / throttle meshes on our empties (identity frames, the stock pivots), then every cockpit_* mesh on the cockpit layer
                foreach (var (n, mesh) in new[] { ("cockpit_stick", "fighter1_joystick"), ("cockpit_throttle", "fighter1_throttle") })
                {
                    var t = Find(n);
                    // Unity fake-null: GetComponent on an empty returns a "null" object that ?? does not catch (R4 attempt 1 MissingComponentException)
                    var mf = t.GetComponent<MeshFilter>(); if (mf == null) mf = t.gameObject.AddComponent<MeshFilter>(); mf.sharedMesh = Asset<Mesh>($"Mesh/{mesh}_PLACEHOLDER.asset");
                    var mr = t.GetComponent<MeshRenderer>(); if (mr == null) mr = t.gameObject.AddComponent<MeshRenderer>(); mr.sharedMaterials = new[] { Asset<Material>("Material/hotas_PLACEHOLDER.mat") };
                    mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    L($"R4 stock part {n}: {mesh} [hotas] at {t.position.ToString("F3")} rot {t.rotation.eulerAngles.ToString("F1")}");
                }
                var scr = Find("cockpit_screen_c").GetComponent<MeshRenderer>();
                scr.sharedMaterials = Enumerable.Repeat(Asset<Material>("Material/tacScreenDisplay_PLACEHOLDER.mat"), scr.sharedMaterials.Length).ToArray();
                scr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                copyNames.AddRange(root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.StartsWith("cockpit_") && !m.name.EndsWith("_int")).Select(m => m.name));
            }
            if (PeriodCockpit)
            {
                copyNames.AddRange(root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.StartsWith("gauge_")).Select(m => m.name));
                copyNames.AddRange(root.GetComponentsInChildren<MeshFilter>(true).Where(m => m.name.StartsWith("cockpit_") && !m.name.EndsWith("_int")).Select(m => m.name));
            }
            foreach (var n in copyNames.Distinct())
            {
                var orig = TryFind(n);
                if (orig == null || orig.GetComponent<MeshRenderer>() == null) continue;
                var src = orig.GetComponent<MeshRenderer>();
                var copy = NewGO(n + "_int", orig, orig.position, orig.rotation, 3);
                copy.AddComponent<MeshFilter>().sharedMesh = orig.GetComponent<MeshFilter>().sharedMesh;
                var cr = copy.AddComponent<MeshRenderer>();
                cr.sharedMaterials = src.sharedMaterials.Select(m => m == mats["glass"] ? (R8CockpitCanopy ? mats["glass_ck"] : mats["glass_int"]) : m).ToArray();
                if (R4Cockpit && n == "cockpit_screen_c") cr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                cr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                cr.enabled = false;
                cockpitR.Add(cr); exteriorR.Add(src);
                if (src.sharedMaterials[0] == mats["paint"])
                {
                    var owner = parts.Values.First(p => PartRenderers(p.gameObject).Contains(src));
                    ((List<Renderer>)G(G(owner, "damageMaterial"), "renderers")).Add(cr);
                }
            }
            if (R8CockpitCanopy)
            {   // r8: exterior canopy hidden in the cockpit view; the cockpit-view canopy (A6M2 reference cockpit-model stations) shown there only
                foreach (var n in new[] { "canopy_windscreen", "canopy_hood", "canopy_rear" })
                { var r = TryFind(n)?.GetComponent<MeshRenderer>(); if (r != null && !exteriorR.Contains(r)) exteriorR.Add(r); }
                foreach (var n in new[] { "ckcanopy_fixed", "ckcanopy_hood" })
                {
                    var t = TryFind(n); var r = t?.GetComponent<MeshRenderer>();
                    if (r == null) throw new Exception("r8 cockpit canopy missing: " + n);
                    t.gameObject.layer = 3;
                    r.sharedMaterials = r.sharedMaterials.Select(m => m == mats["glass"] ? mats["glass_ck"] : m).ToArray();
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.enabled = false;
                    cockpitR.Add(r);
                    foreach (var pp in parts.Values) ((List<Renderer>)G(G(pp, "damageMaterial"), "renderers")).Remove(r);
                }
            }
            S(aircraft, "cockpitRenderers", cockpitR.ToArray());
            S(aircraft, "exteriorRenderers", exteriorR.ToArray());
            MeshRenderer sr;
            if (R4Cockpit) sr = Find("cockpit_screen_c").GetComponent<MeshRenderer>();   // LF-40 R4: the displays (GA-25X mfd_center pattern: the original renderer)
            else
            {
                var screen = NewGO("screen_dummy", cp.transform, eye.position + new Vector3(0, -0.6f, 0.5f), Quaternion.identity, 3);
                screen.AddComponent<MeshFilter>().sharedMesh = QuadMesh("screen_dummy", 0.01f, 0.01f);
                sr = screen.AddComponent<MeshRenderer>(); sr.sharedMaterial = mats["screen"]; sr.enabled = false;
            }
            var ckGO = NewGO("cockpit", cp.transform, eye.position, Quaternion.identity);
            var ck = CloneComp(TplComp<global::Cockpit>("COIN:cockpit_F_interior"), ckGO);
            S(ck, "tacScreenRender", sr); S(ck, "aircraft", aircraft);
            S(ck, "engineSources", new[] { Find("engine_L").gameObject, Find("engine_R").gameObject });   // LF-40 R1: the two TurbineEngines (Cockpit reads IEngine from each)
            if (PeriodCockpit)
            {   // NimrodBuild 1102-1105: stick = Cockpit.Joystick (range 14), throttle lever = Cockpit.Throttle (rotation, range 40)
                var js = NewElem(ck, "joysticks"); S(js, "transform", DrivenFrame(Find("cockpit_stick"))); S(js, "range", 14f);
                SetSeq(ck, "joysticks", new[] { js });
                var th = NewElem(ck, "throttles"); S(th, "rotation", true); S(th, "motion", false); S(th, "transform", DrivenFrame(Find("cockpit_throttle"))); S(th, "range", 40f);
                SetSeq(ck, "throttles", new[] { th });
            }
            else if (R4Cockpit)
            {   // LF-40 R4: the FS-12 values on the stock meshes (Cockpit.cs:18 / :41: localEulerAngles = (pitch, 0, -roll) x range; throttle x range about local x)
                var js = NewElem(ck, "joysticks"); S(js, "transform", DrivenFrame(Find("cockpit_stick"))); S(js, "range", R4StickRange);
                SetSeq(ck, "joysticks", new[] { js });
                var th = NewElem(ck, "throttles"); S(th, "rotation", true); S(th, "motion", false); S(th, "transform", DrivenFrame(Find("cockpit_throttle"))); S(th, "range", R4ThrottleRange);
                SetSeq(ck, "throttles", new[] { th });
            }
            else { SetSeq(ck, "joysticks", new object[0]); SetSeq(ck, "throttles", new object[0]); }
            L($"cockpit: {(PeriodCockpit ? "period cockpit (dials, sight, breeches, seat, stick, throttle)" : R4Cockpit ? "LF-40 R4 glass cockpit (stock seat, FS-12 stick + throttle, tac screen on the displays)" : "placeholder")}, {cockpitR.Count} cockpit-layer copies");

            var nose = parts["fus_engine"];
            var tcF = NewGO("targetCamForward", nose.transform, Find("sensor_cam").position, Quaternion.identity, 0);   // LF-40 R1: the right cowl trough window (design 3.3, R0: near clip hides the blur discs)
            var tcR = NewGO("targetCamRear", parts["fus_tail"].transform, new Vector3(0, 0.30f, -5.8f), Quaternion.LookRotation(Vector3.back), 0);
            var tcL = NewGO("landingCamPoint", nose.transform, new Vector3(0, -0.80f, 1.30f), Quaternion.LookRotation(new Vector3(0, -0.3f, 1f)), 0);
            var tc = CloneComp(TplComp<TargetCam>("COIN:nose"), nose.gameObject);
            S(tc, "currentMount", tcF.transform); S(tc, "camMountForward", tcF.transform); S(tc, "camMountRear", tcR.transform); S(tc, "camMountLanding", tcL.transform);
            S(tc, "attachedPart", nose); S(tc, "targetScreenRenderer", sr);
            var ldGO = NewGO("laser_designator", nose.transform, Find("sensor_laser").position, Quaternion.identity, 0);   // LF-40 R1: right cowl trough window
            var ld = CloneComp(TplComp<LaserDesignator>("COIN:nose"), ldGO);
            S(ld, "unitPart", nose); S(ld, "aircraft", aircraft);
            aircraft.cockpitViewPoint = helmetCam;
            aircraft.pilots = crew.ToArray();
            aircraft.targetCam = tc;
            aircraft.weaponManager = weaponManager;
            aircraft.cockpit = cp;
            S(aircraft, "controlsFilter", controlsFilter);
            S(aircraft, "groundEquipment", new GameObject[0]);
        }

        // Sliding hood (design 8 C10) with stock code only: Canopy.CanopyHinge sets localEulerAngles = right * hingeAngle * openAmount, so the hood hangs
        // under a hinge HoodPivotDrop below it; HoodSlide / HoodPivotDrop rad of rotation moves it ~HoodSlide aft with a drop of D(1 - cos) = 16 mm.
        // The hinge hangs under an 'eject' frame AT the hood (FD-32 pattern) that Canopy.EjectionSequence detaches and pushes (4000 N on 40 kg): the hood leaves
        // before the bail-out, so the pilot no longer goes through the glass.
        static Canopy hood;
        // r8: folding tips (user review 1). The game has no fixed-wing fold component (decompile of the installed 0.34.6 Assembly-CSharp:
        // only RotorShaft.RotorHinge folds anything at spawn, and SwingWingController sweeps by Mach). The part keeps its collider and
        // joints; its RENDER mesh moves under wing_fold_X_hinge (on the fold line, local X = fold axis, + angle = tip up) so the plugin can
        // turn it without fighting the physics joint. Contract 'wing_fold' gives the hinge line (Blender a6m2_parts.build_wings).
        static void WingFold()
        {
            foreach (var side in new[] { "L", "R" })
            {
                var part = parts["wing_fold_" + side];
                var go = part.gameObject;
                var mf = go.GetComponent<MeshFilter>(); var mr = go.GetComponent<MeshRenderer>();
                if (mf == null || mr == null) throw new Exception("wing fold: no mesh on " + go.name);
                var j = contract["wing_fold"][side];
                var a = root.transform.TransformPoint(UnityPos(j["hinge_le"])); var b = root.transform.TransformPoint(UnityPos(j["hinge_te"]));
                var axis = (b - a).normalized;
                var tip = mr.bounds.center;
                var mid = (a + b) * 0.5f;
                if ((Quaternion.AngleAxis(WingFoldDeg, axis) * (tip - mid)).y < (tip - mid).y) axis = -axis;    // + angle must lift the tip
                var hinge = NewGO(go.name + "_hinge", go.transform, mid, Quaternion.identity);
                hinge.transform.rotation = Quaternion.FromToRotation(Vector3.right, axis);
                var vis = NewGO(go.name + "_vis", hinge.transform, go.transform.position, go.transform.rotation);
                vis.AddComponent<MeshFilter>().sharedMesh = mf.sharedMesh;
                var vr = vis.AddComponent<MeshRenderer>(); vr.sharedMaterials = mr.sharedMaterials;
                var dl = (List<Renderer>)G(G(part, "damageMaterial"), "renderers");
                int i = dl.IndexOf(mr); if (i >= 0) dl[i] = vr; else if (mr.sharedMaterials.Length > 0 && mr.sharedMaterials[0] == mats["paint"]) dl.Add(vr);
                Object.DestroyImmediate(mr); Object.DestroyImmediate(mf);
                var lensT = go.transform.Find("navlight_" + side);                       // LF-40 R3: the LED lens folds with the tip
                if (lensT != null) lensT.SetParent(vis.transform, true);
                L($"wing fold {side}: hinge {hinge.transform.localPosition.ToString("F3")} axis {go.transform.InverseTransformDirection(axis).ToString("F3")} (part local), {WingFoldDeg} deg up");
            }
        }

        static void BuildHood(AeroPart cp)
        {
            var hoodT = Find("canopy_hood");
            var hmf = hoodT.GetComponent<MeshFilter>();
            var hc = hoodT.TransformPoint(hmf.sharedMesh.bounds.center);
            var ej = NewGO("canopy_eject", hoodT.parent, hc, Quaternion.LookRotation(Vector3.forward, Vector3.up));            // rb + push at the hood
            var hinge = NewGO("canopy_slide_hinge", ej.transform, hc + Vector3.down * HoodPivotDrop, Quaternion.LookRotation(Vector3.forward, Vector3.up));
            hoodT.SetParent(hinge.transform, true);
            float deg = HoodSlide / HoodPivotDrop * Mathf.Rad2Deg;
            float sgn = (Quaternion.AngleAxis(deg, hinge.transform.right) * (hc - hinge.transform.position)).z < (Quaternion.AngleAxis(-deg, hinge.transform.right) * (hc - hinge.transform.position)).z ? 1f : -1f;
            var box = hoodT.gameObject.AddComponent<BoxCollider>(); box.center = hmf.sharedMesh.bounds.center; box.size = hmf.sharedMesh.bounds.size; box.enabled = false;
            // r7 (game: the bail-out went through the closed glass): Canopy.EjectionSequence moves the ejection rigidbody to the CANOPY COMPONENT's
            // own position (rb.MovePosition(TransformPoint(InverseTransformPoint(base.transform.position))), Canopy.cs 100-123). r4-r6 had the
            // component on the slide hinge 8 m below the hood, so the jettisoned hood was teleported 8 m down into / under the fuselage.
            // Now the component sits on the ejection transform at the hood centre; the hinge stays in canopyHinges (the slide is unchanged).
            hood = CloneComp(TplComp<Canopy>("COIN:canopyFrame_F"), HoodCanopyOnEject ? ej : hinge);
            hood.ejectionTransform = ej.transform; hood.attachedPart = cp; hood.mass = 40f; hood.ejectionCollider = box;
            S(hood, "ejectionForce", new Vector3(0f, 4000f, 0f)); S(hood, "forcePosition", new Vector3(0f, 0f, 0.2f));
            var hh = NewElem(hood, "canopyHinges"); S(hh, "transform", hinge.transform); S(hh, "hingeAngle", sgn * deg);
            SetSeq(hood, "canopyHinges", new[] { hh });
            S(hood, "fireTime", 0.2f); S(hood, "openSpeed", 0.6f);
            S(hood, "glassRenderers", new Renderer[] { hoodT.GetComponent<MeshRenderer>() });
            S(aircraft, "canopies", new[] { hood });
            L($"hood: Canopy, hinge {HoodPivotDrop} m below the hood centre {hc.ToString("F3")}, hingeAngle {sgn * deg:F2} deg (= {HoodSlide} m aft), jettison 4000 N on 40 kg");
        }

        static void AddInvisibleAirbrake(AeroPart rootPart, float drag, float openSpeed)
        {
            var ab = root.AddComponent<global::Airbrake>();
            S(ab, "transforms", new Transform[0]); S(ab, "dragAmount", drag); S(ab, "maxAngle", 0f); S(ab, "openSpeed", openSpeed);
            S(ab, "part", rootPart); S(ab, "airbrakeSound", null); S(ab, "constraints", new UnityEngine.Animations.AimConstraint[0]);
            S(ab, "volumeMultiplier", 0f); S(ab, "aircraft", aircraft);
            L($"invisible airbrake: stock Airbrake on the root, dragAmount {drag}, no transforms (opens at throttle exactly 0, stock)");
        }

        // ------------------------------------------------------------------ root systems
        static void RootSystems()
        {
            var coin = tpl["COIN"]; var ew1 = tpl["EW1"];
            // LF-40 R1 systems (design 5): no Radar (CI-22 / T/A-30 / A-19 precedent); EOTS = TargetDetector 10 km x2 with the scanner in the left
            // cowl trough (sensor_irst); capacitor 300 kJ (+100 from the jammer = 400 on the HUD) charged by both engines at 75 kW each at full rpm;
            // the stock EW1 built-in RadarJammer (intensity 8, powerUsage 50, capacitance 100) draws from it (the HUD capacitor line is live, S1)
            var detector = CloneComp(coin.GetComponent<TargetDetector>(), root);
            S(detector, "attachedUnit", aircraft); S(detector, "scanner", Find("sensor_irst"));
            S(detector, "visualRange", OpticsRange); S(detector, "magnification", OpticsZoom);
            aircraft.EOTS = detector;
            var cap = CloneComp(TplAudio("COIN:COIN", "capacitor"), root);
            var power = CloneComp(ew1.GetComponent<PowerSupply>(), root);
            S(power, "powerSources", new[] { Find("engine_L").gameObject, Find("engine_R").gameObject });
            S(power, "maxCharge", PowerMaxCharge); S(power, "chargePerRPM", PowerChargePerRPM); S(power, "maxPower", 2f * GeneratorKW);
            S(power, "source", cap); S(power, "aircraft", aircraft);
            S(aircraft, "powerSupply", power);
            var jam = CloneComp(ew1.GetComponent<RadarJammer>(), root);
            S(jam, "aircraft", aircraft); S(jam, "powerUsage", JammerPowerKW); S(jam, "jammingIntensity", JammerIntensity); S(jam, "capacitance", JammerCapacitance);
            L($"systems: TargetDetector {OpticsRange} m x{OpticsZoom} at sensor_irst; PowerSupply {PowerMaxCharge} kJ (+{JammerCapacitance} jammer), {GeneratorKW} kW per engine (chargePerRPM {PowerChargePerRPM:F5}); RadarJammer {JammerIntensity} / {JammerPowerKW} kW; no Radar");
            CloneComp(coin.GetComponent<NuclearOption.NetworkTransforms.AircraftNetworkTransform>(), root);
            // LF-40 R1 (design 7): root tank 150 kg, one wet-wing tank 205 kg in each wing_inner; linked so both engines draw from all three
            var tanks = new List<FuelTank>();
            foreach (var (pn, kg) in new[] { ("LF40", FuelFusKg), ("wing_inner_L", FuelWingKg), ("wing_inner_R", FuelWingKg) })
            {
                var ft = CloneComp(coin.GetComponent<FuelTank>(), parts[pn].gameObject);
                S(ft, "fuelCapacity", kg); S(ft, "fuelMass", kg); S(ft, "part", parts[pn]);
                if (R5SelfSealing)          // LF-40 R5 (design 11): self-sealing cells, the MSB-17 SelfSealing190 factors on the cloned COIN values
                    foreach (var f0 in new[] { "leakPerHP", "maxLeakRate", "ignitionPierceMin", "ignitionPierceMax", "ignitionBlastMin", "ignitionBlastMax" }) coinTank[f0] = (float)G(ft, f0);
                if (R5SelfSealing)
                    foreach (var (f, k) in new[] { ("leakPerHP", SealLeak), ("maxLeakRate", SealLeak), ("ignitionPierceMin", SealIgnition), ("ignitionPierceMax", SealIgnition),
                                                   ("ignitionBlastMin", SealIgnition), ("ignitionBlastMax", SealIgnition) })
                        S(ft, f, (float)G(ft, f) * k);
                tanks.Add(ft);
            }
            foreach (var ft in tanks) SetSeq(ft, "connectedTanks", tanks.Where(t => t != ft).Cast<object>());
            var nl = CloneComp(coin.GetComponent<NavLights>(), root);
            var navEntries = new List<object>();
            AeroPart OwnPart(Transform t) { for (var x = t; x != null; x = x.parent) { var ap = x.GetComponent<AeroPart>(); if (ap != null) return ap; } return parts["LF40"]; }
            void Ctl(object e, int state) { var fcs = Fld(e.GetType(), "controlState"); fcs.SetValue(e, Enum.ToObject(fcs.FieldType, state)); }
            if (R3NavLights)
            {   // LF-40 R3 (design 3.5): the flush LED lenses (our meshes, under the fold hinge), a point light outboard of each; controlState Auto (the
                // pilot's nav-light key; on with the gear down, NavLights.NavLight OnSetGear)
                foreach (var (sd, col, lit) in new[] { ("L", Color.red, "navlight_L"), ("R", Color.green, "navlight_R") })
                {
                    var lens = Find("navlight_" + sd); var r = lens.GetComponent<MeshRenderer>();
                    var lg = NewGO("navlight_" + sd + "_light", lens, lens.position + new Vector3((sd == "L" ? -1f : 1f) * NavLightOutboard, 0f, 0f), Quaternion.identity);
                    var li = lg.AddComponent<Light>(); li.type = LightType.Point; li.color = col; li.range = NavLightRange; li.intensity = 2f; lg.SetActive(false);
                    var e = NewElem(nl, "navLights");
                    S(e, "renderer", r); S(e, "objects", new[] { lg }); S(e, "litMaterial", Asset<Material>($"Material/{lit}_PLACEHOLDER.mat"));
                    S(e, "part", parts["wing_fold_" + sd]); S(e, "gear", null); Ctl(e, 1);
                    navEntries.Add(e);
                }
            }
            if (R3GearStrips)
            {   // LF-40 R3 (design 3.5, bug-fix review 11-07 #8): 11 strips, the renderer swapped to the stock slimelight_on with the gear down only (Never);
                // part = the AeroPart the strip sits on (it goes dark when that part leaves); leg / door strips also name their LandingGear (dark on a gear break)
                var slimeOn = Asset<Material>("Material/slimelight_on_PLACEHOLDER.mat");
                foreach (var nm in contract["lights"]["gear"].Select(x => (string)x))
                {
                    var t = Find(nm); var r = t.GetComponent<MeshRenderer>();
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    var e = NewElem(nl, "navLights");
                    S(e, "renderer", r); S(e, "objects", new GameObject[0]); S(e, "litMaterial", slimeOn);
                    S(e, "part", OwnPart(t));
                    LandingGear lgx = nm.Contains("_leg_") || nm.Contains("_door_") ? gearList[nm.EndsWith("_L") ? 0 : 1] : null;
                    S(e, "gear", lgx); Ctl(e, 0);
                    navEntries.Add(e);
                }
            }
            if (R3GearLamps && GearLight1914.Enabled)
            {   // 1.9.14 gear light (stock CI-22 lamp + glow + spot that skips aircraft layers) on each main strut, tail-wheel ground pitch
                float gp = GearLight1914.GroundPitch(root.transform, new[] { gearList[0], gearList[1] }, gearList[2]);
                foreach (var (mg, sd) in new[] { (gearList[0], "L"), (gearList[1], "R") })
                {
                    var b = GearLight1914.Make(DNS, mg, Find($"gear_main_{sd}_strut"), root.transform, "main_" + sd, gp, mats["metal_dark"], mats["navlight"], generatedMeshes);
                    var e1 = NewElem(nl, "navLights"); var e2 = NewElem(nl, "navLights");
                    GearLight1914.Entries(e1, e2, b, (UnitPart)G(mg, "attachedPart"), mg, DNS);
                    navEntries.Add(e1); navEntries.Add(e2);
                    L($"gear light: lamp {b.lamp.name} on {b.lamp.transform.parent.name}, lens at {b.lensCentre.ToString("F3")}, ground pitch {gp:F1}, tyre gap {GearLight1914.TyreGap(b, mg, root.transform):F3} m");
                }
            }
            SetSeq(nl, "navLights", navEntries);      // R2 and before: empty (period tip lenses); the list stays (the nav-light key looks it up)
            S(nl, "aircraft", aircraft);
            L($"nav lights: {navEntries.Count} entries (LED lenses {(R3NavLights ? 2 : 0)}, strips {(R3GearStrips ? contract["lights"]["gear"].Count() : 0)}, gear lamps {(R3GearLamps ? 4 : 0)})");
            if (KeepFlareEjector)
            {
                var fe = CloneComp(coin.GetComponent<FlareEjector>(), root);
                var pts = new List<object>();
                foreach (var sx in new[] { -1f, 1f })
                {
                    var part = parts["fus_rear"];
                    var g = NewGO("flareEjector_" + (sx < 0 ? "L" : "R"), part.transform, new Vector3(sx * 0.2f, -0.45f, -3.2f), Quaternion.LookRotation(Vector3.down));
                    var a = CloneComp(TplAudio("COIN:flareEjector_L", "flare"), g);
                    var ep = NewElem(fe, "ejectionPoints");
                    S(ep, "part", part); S(ep, "transform", g.transform); S(ep, "sound", a);
                    pts.Add(ep);
                }
                SetSeq(fe, "ejectionPoints", pts);
                foreach (var f in new[] { "doors", "flareDoors" }) { try { SetSeq(fe, f, new object[0]); } catch { } }
                S(fe, "aircraft", aircraft);
                if (FlareCount >= 0) fe.ammo = FlareCount;
            }
            var sparks = CopyParticle(TplFind("COIN:contactSparks").GetComponent<ParticleSystem>(), root.transform, root.transform.position, "contactSparks");
            S(aircraft, "sparksEmitter", sparks);
            var sgp = root.AddComponent<SetGlobalParticles>();
            S(sgp, "systems", ourParticles.ToList());
            S(aircraft, "dopplerSounds", new List<AudioSource> { Find("engine_L").GetComponent<AudioSource>(), Find("engine_R").GetComponent<AudioSource>(), parts["prop_aft"].GetComponent<AudioSource>(), parts["prop_fwd"].GetComponent<AudioSource>() });
            aircraft.maxRadius = 6.3f;
            aircraft.obstacleTop = 1.5f;
        }

        static void FlyByWire(LandingGear mainGear)
        {
            var so = new SerializedObject(controlsFilter);
            void F(string p, float v) { var sp = so.FindProperty("flyByWire." + p); if (sp == null) throw new Exception("no flyByWire." + p); sp.floatValue = v; }
            F("gLimitPositive", FbwG); F("cornerSpeed", FbwCorner); F("postStallManeuverSpeed", 0f); F("maxRollSpeed", FbwRollSpeed); F("maxRollAngularVel", FbwRollAngVel); F("rollTightness", FbwRollTight);   // LF-40 R1 (design 7)
            F("takeoffSpeed", FbwTakeoffSpeed); F("pidTransitionSpeed", 70f); F("alphaLimiter", AlphaLimiter);
            int n = 0; var it = so.GetIterator();
            while (it.Next(true)) if (it.name == "noseGear" && it.propertyType == SerializedPropertyType.ObjectReference) { it.objectReferenceValue = mainGear; n++; }
            so.ApplyModifiedPropertiesWithoutUndo();
            var ap = parts["LF40"].GetComponent<AutopilotPlane>();
            var so2 = new SerializedObject(ap);
            var rs = so2.FindProperty("forwardFlightController.referenceAirspeed"); if (rs != null) rs.floatValue = AiCorner;
            var pi = so2.FindProperty("preventInvertedFlight"); if (pi != null) pi.boolValue = false;
            so2.ApplyModifiedPropertiesWithoutUndo();
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.5): bankLimit replaces preventInvertedFlight (false = 180 = no limit)
            Port035.SetBankLimit(ap, 180f);
#endif
            L($"FBW: g {FbwG}, corner {FbwCorner}, maxRollSpeed {FbwRollSpeed}, maxRollAngularVel {FbwRollAngVel}, rollTightness {FbwRollTight}, alpha limiter {AlphaLimiter}, takeoff {FbwTakeoffSpeed}; noseGear refs -> {mainGear.name} ({n})");
        }

        // =================================================================== aero curves (tools/flightmodel/a6m2_fm.py: WING_CL / WING_CD / AIL_CL / TAIL_CL / ELEV_CL)
        public static readonly (float t, float v)[] WingCL = { (-3.142f, 0f), (-1.571f, 0f), (-0.785f, -0.95f), (-0.36f, -0.80f), (-0.27f, -1.00f), (0f, 0.17f), (0.1473f, 0.91f), (0.2454f, 1.40f),
            (0.2793f, 1.45f), (0.3142f, 1.42f), (0.40f, 1.28f), (0.6f, 1.10f), (0.785f, 0.95f), (1.571f, 0f), (3.142f, 0f) };
        public static readonly (float, float)[] WingCD = { (0f, 0.0070f), (0.06f, 0.020f), (0.1f, 0.036f), (0.2f, 0.085f), (0.28f, 0.14f), (0.35f, 0.26f), (0.5f, 0.5f), (1.51f, 1.7f), (3.14159f, 0f) };
        public static readonly (float t, float v)[] AileronCL = { (-3.142f, 0f), (-1.571f, 0f), (-0.785f, -1.10f), (-0.62f, -1.30f), (-0.52f, -1.40f), (-0.40f, -1.30f), (-0.2945f, -1.0f), (0f, 0.17f), (0.1473f, 0.91f),
            (0.2454f, 1.40f), (0.2945f, 1.50f), (0.40f, 1.72f), (0.52f, 1.85f), (0.62f, 1.80f), (0.785f, 1.40f), (1.571f, 0f), (3.142f, 0f) };
        public static readonly (float t, float v)[] TailCL = { (-3.142f, 0f), (-1.571f, 0f), (-0.785f, -0.9f), (-0.45f, -0.8f), (-0.3f, -1.1f), (0f, 0f), (0.3f, 1.1f), (0.45f, 0.8f), (0.785f, 0.9f), (1.571f, 0f), (3.142f, 0f) };
        public static readonly (float t, float v)[] ElevCL = { (-3.142f, 0f), (-1.571f, 0f), (-0.785f, -1.2f), (-0.6f, -1.5f), (-0.45f, -1.55f), (-0.3f, -1.2f), (0f, 0f), (0.3f, 1.2f), (0.45f, 1.55f), (0.6f, 1.5f),
            (0.785f, 1.2f), (1.571f, 0f), (3.142f, 0f) };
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
        static GameObject SaveEverything()
        {
            var bank = Folder + "/Generated/LF40_meshes.asset";
            AssetDatabase.CreateAsset(generatedMeshes[0], bank);
            foreach (var m in generatedMeshes.Skip(1)) AssetDatabase.AddObjectToAsset(m, bank);
            if (hookGO != null)
            {
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.8): pin the new stock fields before each weapon prefab save
                { var pl = new List<string>(); Port035.PinOldBehaviour(hookGO, null, pl); foreach (var x in pl) L("hook mount " + x); }
#endif
                var hp = PrefabUtility.SaveAsPrefabAsset(hookGO, Folder + "/LF40_tailhook_mount.prefab");
                Object.DestroyImmediate(hookGO); hookGO = null;
                hookMount.prefab = hp; EditorUtility.SetDirty(hookMount);
            }
            SaveStorePrefabs();
            var coinParams = Asset<AircraftParameters>("MonoBehaviour/COINParameters_PLACEHOLDER.asset");
            var tdrag = coinParams.airfoils[0].dragCoef;
            var wing = new Airfoil { name = "LF40_wing", liftCoef = Mirror(WingCL), dragCoef = DragCurve(WingCD) };
            var tail = new Airfoil { name = "LF40_tail", liftCoef = Mirror(TailCL), dragCoef = new AnimationCurve(tdrag.keys) };
            var ail = new Airfoil { name = "LF40_aileron", liftCoef = Mirror(AileronCL), dragCoef = DragCurve(WingCD) };
            var elev = new Airfoil { name = "LF40_elevator", liftCoef = Mirror(ElevCL), dragCoef = new AnimationCurve(tdrag.keys) };

            var facBDF = coinParams.liveries[0].faction; var facPALA = coinParams.liveries[2].faction;
            var livs = new List<AircraftParameters.Livery>(); var livGuid = new Dictionary<string, string>();
            foreach (var (file, label, fac, _) in Liveries)
            {
                var ld = ScriptableObject.CreateInstance<LiveryData>();
                var (gloss, cols) = LiveryJson(file);
                ld.Texture = tex[file]; ld.Glossiness = gloss; ld.Colors = cols;
                var p = $"{Folder}/Liveries/{file}.asset";
                AssetDatabase.CreateAsset(ld, p);
                livGuid[file] = AssetDatabase.AssetPathToGUID(p);
            }
            foreach (var side in new[] { "BDF", "PALA" })
                foreach (var (file, label, fac, both) in Liveries.Where(x => x.both || x.faction == side))
                    livs.Add(new AircraftParameters.Livery { name = label, faction = side == "BDF" ? facBDF : facPALA, assetReference = new AssetReferenceLiveryData(livGuid[file]) });

            var prm = Object.Instantiate(coinParams);
            prm.HUDExtras = StockHUDExtras ? Asset<GameObject>("GameObject/COIN_HUDExtras_PLACEHOLDER.prefab") : null;
            prm.name = "LF40_Parameters";
            BuildDiagramSprites();
            prm.StatusDisplay = BuildStatusDisplayPrefab();
            prm.aircraftName = DisplayName; prm.rankRequired = Rank;     // LF-40 R1 (design 1): rank 1
            prm.airfoils = new[] { wing, tail, ail, elev };
            prm.liveries = livs;
            int nSets = sets.Count;
            NuclearOption.SavedMission.Loadout LO(bool hook, string centre = null, string inner = null, string outer = null)
            {
                WeaponMount MK(string k) => k == null ? null : Mount(k);
                var w = new List<WeaponMount>();
                foreach (var s in sets) w.Add(s.name == "30mm Cannons" ? ammo30 : s.name == "Tail Hook" ? (hook ? hookMount : null)
                    : s.name == "Centreline" ? MK(centre) : s.name == "Inner Pylons" ? MK(inner) : s.name == "Outer Pylons" ? MK(outer) : null);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): Loadout keeps its mounts in _mounts (Port035.Lo copies them into the saved list)
                return Port035.Lo(w);
#else
                return new NuclearOption.SavedMission.Loadout { weapons = w };
#endif
            }
            // loadouts[1] is read unvetted as the fallback / first default (A6M2 design 3.2). LF-40 R3 (design 6.1): the default is Escort.
            var escort = R3Pylons ? LO(true, null, "AAM3_double", "AAM3_single") : LO(true);
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[1] (same content: Escort)
            Port035.SetPlayerDefault(prm, escort);
#else
            prm.loadouts = new List<NuclearOption.SavedMission.Loadout> { new NuclearOption.SavedMission.Loadout { weapons = Enumerable.Repeat<WeaponMount>(null, nSets).ToList() }, escort };
#endif
            prm.StandardLoadouts = R3Pylons ? new[] {
                new StandardLoadout { Name = "Escort (IRM-S2 x6)", loadout = escort, FuelRatio = 0.8f },
                new StandardLoadout { Name = "Helo hunter (AGM-48 x6, IRM-S2 x2)", loadout = LO(true, null, "AGM1_triple", "AAM3_single"), FuelRatio = 0.8f },
                new StandardLoadout { Name = "Strike (PAB-250LR, AGR-24 x8, IRM-S2 x2)", loadout = LO(true, "bomb_250_glide_single", "Rocket2_4Pod", "AAM3_single"), FuelRatio = 0.7f } }
                : new[] { new StandardLoadout { Name = "Fighter", loadout = LO(true), FuelRatio = 0.8f } };
            prm.DefaultFuelLevel = 0.8f;
            // LF-40 R1 AI / limits (design 1, 8; C4: takeoffDistance 150 < the Annex Takeoff Runway 157.8 m, Airbase.cs:1082). R6 AI speeds rule kept:
            // takeoffSpeed drives the AI rotation and the AI landing speed (AIPilotCombatModes.cs:389); R7 tunes the touchdown (msb1780_touchdown logic)
            prm.aircraftGLimit = AiGLimit; prm.PIDReferenceAirspeed = AiCorner; prm.maxSpeed = AiMaxSpeed; prm.takeoffSpeed = AiTakeoffSpeed; prm.takeoffDistance = AiTakeoffDistance;
            prm.turningRadius = AiTurningRadius; prm.cornerSpeed = AiCorner; prm.approachSpeed = AiApproachSpeed; prm.landingSpeed = AiLandingSpeed; prm.shortLandingSpeed = AiShortLandingSpeed;
            prm.cruiseThrottle = AiCruiseThrottle; prm.minimumRadarAlt = AiMinRadarAlt; prm.groundTurningRadius = AiGroundTurn;
            AssetDatabase.CreateAsset(prm, Folder + "/LF40_Parameters.asset");

            // R5 technical review 1 (2026-11-29): the game sums EVERY UnitPart (Unit.GetPrefabMass / GetMass, Unit.cs:638-672), so the plain
            // UnitParts of the TurbineSubParts ON path (turbine_L / _R, 2 x 90 kg moved out of fus_engine) count too; OFF: none, total unchanged
            float total = parts.Values.Sum(p => p.mass) + root.GetComponentsInChildren<UnitPart>(true).Where(u => !(u is AeroPart)).Sum(u => u.mass);
            var def = Object.Instantiate(Asset<AircraftDefinition>("MonoBehaviour/CI-22_PLACEHOLDER.asset"));
            def.name = "LF40";
            def.jsonKey = JsonKey; def.WorkshopTag = DisplayName; def.unitName = DisplayName; def.code = "LF-40"; def.bogeyName = "";
            def.description = Description;
            def.length = 9.30f; def.width = 12.0f; def.height = 3.05f; ((UnitDefinition)def).mass = total;   // +0.24 m contra nose (design 0.1 #3)
            def.value = Value; def.radarSize = RadarSize; def.visibleRange = 3500f; def.manpower = 1;
            def.roleIdentity.antiAir = 0.8f; def.roleIdentity.antiSurface = 0.4f;
            float contactH = (float)contract["level_wheel_contact_height"];
            def.spawnOffset = new Vector3(0f, contactH + SpawnLift, SpawnForward);
            def.restRotation = new Vector3(-(float)contract["three_point_deg"], 0f, 0f);
            def.aircraftParameters = prm;
            def.mapIcon = mapIconSprite; def.mapIconSize = 0.85f; def.mapOrient = true;
            def.aircraftInfo = new AircraftInfo { emptyWeight = EmptyWeight, maxSpeed = EncMaxSpeed, stallSpeed = EncStall, maneuverability = 9f, maxWeight = MaxWeight };
            def.unitPrefab = null;
            AssetDatabase.CreateAsset(def, Folder + "/LF40.asset");
            foreach (var u in root.GetComponentsInChildren<Unit>(true)) u.definition = def;
            root.GetComponent<Rigidbody>().mass = total;
            {   // r8e (game r8d: a light-grey slab under the tailplane on the dark liveries): the game sets _Livery only on the renderers in
                // each part's damageMaterial.renderers (UnitPart.SetLivery). A paint renderer left out of every list keeps the default
                // texture (a6m2_skin_b, light grey). Every paint renderer joins the list of its nearest part ancestor.
                var listed = new HashSet<Renderer>();
                var aps_ = root.GetComponentsInChildren<AeroPart>(true);
                foreach (var pp in aps_) foreach (var r in (List<Renderer>)G(G(pp, "damageMaterial"), "renderers")) if (r != null) listed.Add(r);
                var added = new List<string>();
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (r.sharedMaterials.Length == 0 || r.sharedMaterials[0] != mats["paint"] || listed.Contains(r) || r.gameObject.layer == 3) continue;
                    var owner = r.GetComponentInParent<AeroPart>(true);
                    if (owner == null) continue;
                    ((List<Renderer>)G(G(owner, "damageMaterial"), "renderers")).Add(r); added.Add(r.name + "->" + owner.name);
                }
                L($"r8e livery renderers: {added.Count} paint renderers added to their part's damageMaterial list: {string.Join(", ", added)}");
            }
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.2, 3.8): new stock fields back to the 0.34.6 behaviour (flat engine power curve, gear, flaps, airbrake, guns, loadout, HUD)
            { var pl = new List<string>(); Port035.PinOldBehaviour(root, prm, pl); EditorUtility.SetDirty(prm); foreach (var x in pl) L(x); }
#endif
            var prefab = PrefabUtility.SaveAsPrefabAsset(root, Folder + "/LF40.prefab");
            def.unitPrefab = prefab;
            EditorUtility.SetDirty(def);

            var op = ScriptableObject.CreateInstance<Blueprinter.OpAddAircraftToHangars>();
            op.aircraftJsonKey = JsonKey;
            foreach (var (unit, names) in HangarTargets())
                op.hangars.Add(new Blueprinter.OpAddAircraftToHangars.HangarTarget { hangarUnitJsonKey = unit, hangarNames = names.ToList() });
            AssetDatabase.CreateAsset(op, Folder + "/OpAddAircraftToHangars.asset");
            AssetDatabase.SaveAssets();
            L($"saved prefab, definition (parts {total} kg), {livs.Count} livery entries, {generatedMeshes.Count} meshes, hangar targets {op.hangars.Sum(h => h.hangarNames.Count)}");
            return prefab;
        }

        static IEnumerable<(string, string[])> HangarTargets()
        {
            yield return ("hangar_med", new[] { "hangar_med" });
            yield return ("revetment1", new[] { "revetment1" });
            if (!AllHangarTypes) yield break;
            yield return ("shelter1", new[] { "shelter1" });
            // LF-40 R1 (design 8, brief): no SmallCarrier1 (Cursor LFD) - 10 names
            yield return ("AssaultCarrier1", new[] { "hangar_R1", "hangar_R2", "hangar_R3", "hangar_M" });
            yield return ("FleetCarrier1", new[] { "hangar_R1", "hangar_R2", "hangar_R3" });
        }

        static (float, LiveryData.TextureColor[]) LiveryJson(string file)
        {
            var jo = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(Path.Combine(RepoTextures, "lf40_liveries.json")));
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
            return (0.3f, new LiveryData.TextureColor[0]);
        }

        // =================================================================== LF-40 R1 CHECK ALL (design 15 R1 rows + the A6M2 rows that still apply)
        // LF-40 R5 CHECK rows (design 11, 15 R5): armour per part, symmetry, no immunity, self-sealing tanks, gear with its wing (D5), the R5
        // internals renderers, the turbine sub-parts when TurbineSubParts is on
        static void R5Checks(GameObject inst, AeroPart[] aps, Action<string, bool, string> R)
        {
            var af = Fld(typeof(UnitPart), "armorProperties");
            string Nm(AeroPart p) => p.gameObject == inst ? "LF40" : p.name;
            var specs = Parts().ToDictionary(s => s.name);
            if (R5Armour)
            {
                var bad = new List<string>(); var tab = new List<string>();
                foreach (var p in aps)
                {
                    var a = (ArmorProperties)af.GetValue(p); var n = Nm(p);
                    var tpl = tplArmour.TryGetValue(n, out var tq) ? tq : new ArmorProperties { pierceTolerance = -1f };
                    float wantP = n == "LF40" ? RootPierceArmor : PartPierceArmor, wantF = LaserCoated.Contains(n) ? LaserFireTolerance : tpl.fireTolerance;
                    if (a == null || Mathf.Abs(a.pierceArmor - wantP) > 1e-4f || a.fireArmor != 0f || Mathf.Abs(a.fireTolerance - wantF) > 1e-4f
                        || Mathf.Abs(a.pierceTolerance - tpl.pierceTolerance) > 1e-4f || Mathf.Abs(a.blastTolerance - tpl.blastTolerance) > 1e-4f) bad.Add(n);
                    if (a != null) tab.Add($"{n} {a.pierceArmor}/{a.pierceTolerance}/{a.blastTolerance}/{a.fireTolerance}");
                }
                bool distinct = aps.Select(p => af.GetValue(p)).Distinct().Count() == aps.Length;
                R($"R5 armour (design 11, template tolerances kept): pierceArmor {RootPierceArmor} root / {PartPierceArmor} others, fireArmor 0, fireTolerance {LaserFireTolerance} on {string.Join(" / ", LaserCoated)}, every part its own instance (pierce armour / pierce tol / blast tol / fire tol)",
                    bad.Count == 0 && distinct, (bad.Count > 0 ? "BAD " + string.Join(", ", bad) + "; " : "") + string.Join(", ", tab));
                var asym = new List<string>();
                foreach (var p in aps.Where(p => p.name.EndsWith("_L")))
                {
                    var q = aps.FirstOrDefault(x => x.name == p.name.Substring(0, p.name.Length - 2) + "_R");
                    var a = (ArmorProperties)af.GetValue(p); var b = q != null ? (ArmorProperties)af.GetValue(q) : null;
                    if (b == null || a.pierceArmor != b.pierceArmor || a.pierceTolerance != b.pierceTolerance || a.blastTolerance != b.blastTolerance || a.fireTolerance != b.fireTolerance) asym.Add(p.name);
                }
                R("R5 armour symmetric: every _L / _R pair identical (the stock wing2_R pierceTolerance 50 vs wing2_L 5 is not copied)", asym.Count == 0, asym.Count == 0 ? $"{aps.Count(p => p.name.EndsWith("_L"))} pairs" : string.Join(", ", asym));
                // never immune: a 12.7 mm round (pierce 160, Gun12.7mm) at half its muzzle speed, square on (DamageEffects.ArmorPenetrate: pierce x v / v0)
                var imm = aps.Where(p => { var a = (ArmorProperties)af.GetValue(p); return (0.5f * 160f - a.pierceArmor) / Mathf.Max(a.pierceTolerance, 0.01f) <= 0f; }).Select(Nm).ToList();
                var per = aps.Select(p => { var a = (ArmorProperties)af.GetValue(p); return $"{Nm(p)} {(160f - a.pierceArmor) / Mathf.Max(a.pierceTolerance, 0.01f):F1}"; });
                R("R5 armour never makes a part immune: 12.7 mm at half muzzle speed, square on, still damages every part (hp per hit at the muzzle listed)", imm.Count == 0,
                    (imm.Count > 0 ? "IMMUNE " + string.Join(", ", imm) + "; " : "") + string.Join(", ", per));
            }
            if (R5SelfSealing)
            {
                var tanks = inst.GetComponentsInChildren<FuelTank>(true);
                float C0(string f) => coinTank.TryGetValue(f, out var v) ? v : float.NaN;
                var bad = tanks.Where(t => !(Mathf.Abs((float)G(t, "leakPerHP") - C0("leakPerHP") * SealLeak) <= 1e-5f) || !(Mathf.Abs((float)G(t, "maxLeakRate") - C0("maxLeakRate") * SealLeak) <= 1e-5f)
                    || !(Mathf.Abs((float)G(t, "ignitionPierceMin") - C0("ignitionPierceMin") * SealIgnition) <= 1e-3f) || !(Mathf.Abs((float)G(t, "ignitionBlastMax") - C0("ignitionBlastMax") * SealIgnition) <= 1e-3f)).Select(t => t.name).ToList();
                R($"R5 self-sealing tanks (design 11, MSB-17 SelfSealing190): leak x{SealLeak}, ignition x{SealIgnition} on all 3 tanks", tanks.Length == 3 && bad.Count == 0,
                    $"tanks {string.Join(", ", tanks.Select(t => $"{t.name} leakPerHP {G(t, "leakPerHP")} ignPierce {G(t, "ignitionPierceMin")}-{G(t, "ignitionPierceMax")}"))}; COIN leakPerHP {C0("leakPerHP")}" + (bad.Count > 0 ? "; BAD " + string.Join(", ", bad) : ""));
            }
            {   // D5: the main gear goes with its wing
                var lgs = inst.GetComponentsInChildren<LandingGear>(true).Where(g => (bool)G(g, "braked")).ToList();
                var det = lgs.Select(g => { var ap = (UnitPart)G(g, "attachedPart"); var under = g.transform.GetComponentsInParent<AeroPart>(true).FirstOrDefault(); return $"{g.name}: attachedPart {ap?.name}, under {under?.name}"; }).ToList();
                bool ok = lgs.Count >= 2 && lgs.All(g => { var ap = (UnitPart)G(g, "attachedPart"); var under = g.transform.GetComponentsInParent<AeroPart>(true).FirstOrDefault();
                    return ap != null && ap.name.StartsWith("wing_inner_") && under == ap; });
                R("R5 gear goes with its wing (design 11 D5, bug-fix review 11-07 #3): every braked main LandingGear's attachedPart is its wing_inner and its transform lives under it", ok, string.Join("; ", det));
            }
            {   // the R5 internals ship as renderers on their part, no paint (the livery atlas is unchanged), in no collider
                var want = new Dictionary<string, string> { { "avionics_rear", "fus_rear" }, { "armour_seat", "LF40" }, { "engine_accessories", "fus_engine" }, { "bolts_fus_center_fwd", "LF40" },
                    { "bolts_fus_center_aft", "LF40" }, { "bolts_fus_engine_aft", "fus_engine" }, { "bolts_fus_rear_fwd", "fus_rear" }, { "fairing_back_L", "fus_engine" }, { "fairing_back_R", "fus_engine" } };
                var allT = inst.GetComponentsInChildren<Transform>(true);
                var det = new List<string>(); bool ok = true;
                foreach (var kv in want)
                {
                    var t = allT.FirstOrDefault(x => x.name == kv.Key);
                    var r = t != null ? t.GetComponent<MeshRenderer>() : null;
                    var owner = t != null ? t.GetComponentsInParent<AeroPart>(true).FirstOrDefault() : null;
                    bool good = r != null && owner != null && (owner.gameObject == inst ? "LF40" : owner.name) == kv.Value && r.sharedMaterials.All(m => m != null && m != mats["paint"]) && t.GetComponent<Collider>() == null;
                    ok &= good; if (!good) det.Add($"{kv.Key}: renderer {r != null}, owner {owner?.name}");
                }
                R("R5 internals in the prefab: avionics bay, armour plate, starter-generators, 4 bolted frames, 2 fairing back layers - each a renderer on its part, no paint material, no collider",
                    ok, ok ? $"{want.Count} objects" : string.Join("; ", det));
            }
            {
                var subs = inst.GetComponentsInChildren<UnitPart>(true).Where(u => !(u is AeroPart) && u.name.StartsWith("turbine_")).ToList();
                if (TurbineSubParts)
                {
                    var fe = aps.First(p => p.name == "fus_engine");
                    bool ok = subs.Count == 2 && subs.All(u => u.transform.parent == fe.transform && (float)G(u, "structuralThreshold") <= -1e5f && u.GetComponent<CapsuleCollider>() != null
                        && Mathf.Abs(u.mass - TurbineSubPartMass) < 0.01f && fe.GetComponent<MeshCollider>().bounds.Contains(u.GetComponent<CapsuleCollider>().bounds.center));
                    R("R5 TurbineSubParts ON: turbine_L / turbine_R plain UnitParts under fus_engine, capsule inside the cowl collider, never detach (structuralThreshold -1e6), 90 kg each", ok,
                        string.Join("; ", subs.Select(u => $"{u.name} {u.mass} kg thr {G(u, "structuralThreshold")}")));
                }
                else R("R5 TurbineSubParts OFF (default until probe F4): no turbine sub-part in the prefab", subs.Count == 0, $"{subs.Count}");
            }
        }

        static bool RunCheck(GameObject prefab)
        {
            var rows = new List<(string name, bool ok, string detail)>();
            void R(string n, bool ok, string d) => rows.Add((n, ok, d));
            var inst = (GameObject)Object.Instantiate(prefab);
            try
            {
                {   // 1.9.17: the airbrake panels are not atlas parts (they borrow fus_rear's texels; own rows below): the guard sees the model without them
                    var agInst = inst;
                    if (AirbrakePanels1917)
                    {
                        agInst = (GameObject)Object.Instantiate(inst);
                        foreach (var zt in agInst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("airbrake_") && (t.name.EndsWith("_hinge") || t.name.StartsWith("airbrake_tray_"))).ToList()) if (zt != null) Object.DestroyImmediate(zt.gameObject);
                    }
                    var ag = AtlasGuard1816.Check(agInst, mats["paint"], Path.Combine(RepoTextures, "lf40_atlas_manifest.json"), new Dictionary<string, string> { { "wing_fold_L_vis", "wing_fold_L" }, { "wing_fold_R_vis", "wing_fold_R" } });
                    if (agInst != inst) Object.DestroyImmediate(agInst);
                    R("livery atlas guard: UV0 of the paint meshes == the LF-40 texture manifest (the A6M2 r8o atlas, mast removed)", ag.Item1, ag.Item2);
                }
                var ac = inst.GetComponent<Aircraft>();
                var aps = inst.GetComponentsInChildren<AeroPart>(true);
                {
                    var lst = new HashSet<Renderer>(aps.SelectMany(pp => ((List<Renderer>)G(G(pp, "damageMaterial"), "renderers")).Where(r => r != null)));
                    var miss = inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterials.Length > 0 && r.sharedMaterials[0] == mats["paint"]
                        && r.gameObject.layer != 3 && !lst.Contains(r)).Select(r => r.name).ToArray();
                    R("liveries reach every exterior paint renderer", miss.Length == 0, miss.Length == 0 ? $"{lst.Count} renderers listed" : "missing: " + string.Join(", ", miss));
                }
                Transform T(string n) => inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == n);
                AeroPart P(string n) => aps.FirstOrDefault(p => (p.gameObject == inst ? "LF40" : p.name) == n);
                float x0 = inst.transform.position.x;
                // ---- propulsion (design 0.1 #2-3, C1, C2, 7): CHECK row "contra"
                var props = inst.GetComponentsInChildren<ConstantSpeedProp>(true).OrderBy(p => p.name).ToArray();
                var tes = inst.GetComponentsInChildren<TurbineEngine>(true).OrderBy(e => e.name).ToArray();
                var trs = inst.GetComponentsInChildren<Transmission>(true);
                {
                    var tr = trs.Length == 1 ? trs[0] : null;
                    var src = tr != null ? (GameObject[])G(tr, "powerSources") : new GameObject[0];
                    var pAft = props.FirstOrDefault(p => p.name == "prop_aft"); var pFwd = props.FirstOrDefault(p => p.name == "prop_fwd");
                    int tA = pAft != null ? Convert.ToInt32(G(pAft, "turnDirection")) : 0, tF = pFwd != null ? Convert.ToInt32(G(pFwd, "turnDirection")) : 0;
                    float sumNom = props.Sum(p => (float)G(p, "nominalPower")), sumMax = tes.Sum(e => e.maxPower);
                    bool ok = tes.Length == 2 && tes.Select(e => e.name).SequenceEqual(new[] { "engine_L", "engine_R" }) && tes.All(e => Mathf.Abs(e.maxPower - EnginePower) < 1f && Mathf.Abs(e.maxRPM - EngineRpm) < 1f)
                        && tr != null && tr.gameObject.name == "fus_engine" && src.Length == 2 && src.Select(g => g.name).OrderBy(x => x).SequenceEqual(new[] { "engine_L", "engine_R" })
                        && props.Length == 2 && pAft != null && pFwd != null && tA == 1 && tF == -1
                        && props.All(p => (Transmission)G(p, "transmission") == tr && G(p, "oppositeCorner") == null && ((UnitPart)G(p, "unitPart")).name == p.name)
                        && Mathf.Abs(sumNom - sumMax) < 1f;
                    R($"contra: 2 TurbineEngines ({EnginePower / 1000f} kW each, {EngineRpm} rpm) in ONE Transmission (fus_engine) driving 2 ConstantSpeedProps on prop_aft (+1) / prop_fwd (-1), oppositeCorner null, sum nominalPower = sum maxPower",
                        ok, $"engines [{string.Join(", ", tes.Select(e => $"{e.name} {e.maxPower / 1000f} kW"))}], transmissions {trs.Length} sources [{string.Join(", ", src.Select(g => g.name))}], props [{string.Join(", ", props.Select(p => $"{p.name} turn {G(p, "turnDirection")} nominal {G(p, "nominalPower")}"))}], sum {sumNom / 1000f} / {sumMax / 1000f} kW");
                    var crit = tes.Select(e => string.Join("+", ((UnitPart[])G(e, "criticalParts")).Select(p => p.name))).ToList();
                    R(TurbineSubParts ? "engines: criticalParts = its own turbine sub-part + fus_engine (TurbineSubParts ON, design C10 / R5; never a prop part), own IR source exhaust_point_L / _R"
                                      : "engines: criticalParts = fus_engine only (never a prop part; TurbineSubParts off, design C10), own IR source exhaust_point_L / _R, failure messages per side",
                        tes.Length == 2 && (TurbineSubParts ? tes.All(e => crit[Array.IndexOf(tes, e)] == "turbine_" + e.name.Substring(7) + "+fus_engine") : crit.All(c => c == "fus_engine")) && tes.All(e => ((Transform)G(e, "IRSourceTransform")) != null && ((Transform)G(e, "IRSourceTransform")).name == "exhaust_point_" + e.name.Substring(7)),
                        string.Join(" | ", tes.Select((e, i) => $"{e.name}: critical {crit[i]}, IR {((Transform)G(e, "IRSourceTransform"))?.name}")));
                    var joints = props.Select(p => { var js = (PartJoint[])G(p.GetComponent<AeroPart>(), "joints"); return (p.name, js.Length > 0 ? js[0].connectedPart?.name : "none", js.Length); }).ToList();
                    R("prop rows: two UnitParts (design C2), each jointed to fus_engine (never to each other)", joints.Count == 2 && joints.All(j => j.Item2 == "fus_engine")
                        && props.All(p => ((PartJoint[])G(p.GetComponent<AeroPart>(), "joints")).All(j => j.connectedPart == null || !IsProp(j.connectedPart.name))),
                        string.Join(" | ", joints.Select(j => $"{j.Item1} -> {j.Item2} ({j.Item3} joints)")));
                    R($"props: rpmLimit {PropRpm}, bladeLength {BladeLength}, efficiency {BladeEfficiency}, targetAOA {PropTargetAoA}, torque limit {PropTorqueLimit}, nominal {RowNominalPower / 1000f} kW per row",
                        props.Length == 2 && props.All(p => Mathf.Abs((float)G(p, "rpmLimit") - PropRpm) < 1f && Mathf.Abs((float)G(p, "bladeLength") - BladeLength) < 1e-4f
                        && Mathf.Abs((float)G(p, "bladeEfficiency") - BladeEfficiency) < 1e-4f && Mathf.Abs((float)G(p, "targetAOA") - PropTargetAoA) < 1e-4f && Mathf.Abs((float)G(p, "nominalPower") - RowNominalPower) < 1f),
                        string.Join(" | ", props.Select(p => $"{p.name} rpm {G(p, "rpmLimit")} nominal {G(p, "nominalPower")}")));
                }
                var bl = props.SelectMany(p => ((IList)G(p, "blades")).Cast<ConstantSpeedProp.PropBlade>()).ToList();
                {   // memory prop-blade-one-renderer
                    var bad = new List<string>();
                    foreach (var b in bl)
                    {
                        var bt = (Transform)G(b, "transform");
                        var rs = bt.GetComponentsInChildren<Renderer>(true);
                        if (rs.Length != 1 || rs[0] != b.renderer) bad.Add($"{bt.name}: {rs.Length} renderers");
                        if (b.renderer != null && b.renderer.sharedMaterials.Any(m => B25HTools.StockStructure.IsStructMat(m) || m.name != "LF40_prop")) bad.Add($"{bt.name}: material {string.Join(",", b.renderer.sharedMaterials.Select(m => m?.name))}");
                    }
                    R("blades: 2 rows x 3, each blade transform holds exactly ONE renderer (the blade's own), material LF40_prop only", bl.Count == 6 && bad.Count == 0 && props.All(p => ((IList)G(p, "blades")).Count == 3),
                        bad.Count == 0 ? $"{bl.Count} x 1 renderer" : string.Join("; ", bad));
                    // the front row is the mirror image of the aft row (handed for turnDirection -1): its blade meshes are x-mirrored (determinant of the
                    // mesh-to-world map flips) - R1 placeholder geometry, R2 builds the real rows
                    var fwdB = bl.Where(b => b.renderer.name.Contains("_fwd_")).ToList(); var aftB = bl.Where(b => b.renderer.name.Contains("_aft_")).ToList();
                    {
                        var badLift = new List<string>(); int nLift = 0;
                        foreach (var lp in props)
                            foreach (var lb in (IList)G(lp, "blades"))
                            {
                                nLift++;
                                var liftBt = (Transform)G(lb, "transform"); var liftLt = (Transform)G(lb, "liftTransform");
                                var liftMotion = Vector3.Cross(-lp.transform.forward, liftBt.forward).normalized * Convert.ToInt32(G(lp, "turnDirection"));
                                if (Vector3.Dot(liftLt.forward, liftMotion) < 0.98f) badLift.Add(lp.name + "/" + liftBt.name);
                            }
                        R("blade lift transforms along their motion in BOTH rows (first game test: the front row was reversed)", nLift > 0 && badLift.Count == 0, $"{nLift} blades, bad [{string.Join(", ", badLift)}]");
                    }
                    R("front row = mirrored blades (R2: mirror-handed A6M2 lofts for turnDirection -1, design 3.4), 0.23 m ahead of the aft row on the same axis",
                        fwdB.Count == 3 && aftB.Count == 3 && Mathf.Abs(T("prop_hub_fwd").position.z - T("prop_hub_aft").position.z - 0.23f) < 0.005f
                        && Mathf.Abs(T("prop_hub_fwd").position.x - T("prop_hub_aft").position.x) < 1e-3f && Mathf.Abs(T("prop_hub_fwd").position.y - T("prop_hub_aft").position.y) < 1e-3f,
                        $"hubs aft {T("prop_hub_aft")?.position.ToString("F3")} fwd {T("prop_hub_fwd")?.position.ToString("F3")}");
                    if (PropTipStripes)
                    {
                        var spans = bl.Select(bb => { var mf = bb.renderer.GetComponent<MeshFilter>(); var uv = mf != null && mf.sharedMesh != null ? mf.sharedMesh.uv : new Vector2[0];
                            return uv.Length > 0 ? (uv.Min(q => q.x), uv.Max(q => q.x)) : (1f, 0f); }).ToList();
                        var pmat = bl.Count > 0 ? bl[0].renderer.sharedMaterial : null;
                        R("prop tip stripes: one material with the stripe texture + metallic map, every blade's UV0 u runs hub -> tip (max >= 0.95, min <= 0.35)",
                            pmat != null && pmat.GetTexture("_BaseMap") != null && pmat.GetTexture("_MetallicGlossMap") != null && spans.All(t => t.Item2 >= 0.95f && t.Item1 <= 0.35f),
                            string.Join("; ", spans.Select(t => $"u {t.Item1:F2}..{t.Item2:F2}")));
                    }
                }
                {
                    var trig = props.Select(p => (Collider)G(p, "propDiscCollider")).ToList();
                    R("prop strike detectors: one trigger per row on layer 15, its own PropStrikeDetector, 0.23 m apart",
                        props.Length == 2 && props.All(p => G(p, "propStrikeDetector") is PropStrikeDetector d && d.gameObject.layer == 15) && trig.All(c => c != null && c.isTrigger)
                        && Mathf.Abs(Mathf.Abs(trig[0].transform.position.z - trig[1].transform.position.z) - 0.23f) < 0.005f,
                        string.Join(" | ", trig.Select(c => $"{c?.name} z {c?.transform.position.z:F3}")));
                }
                {   // LF-40 R2 (design 15 R2): hub colliders, trigger clearance, hub axis on the thrust line, sensor windows
                    var pa = P("prop_aft"); var pf = P("prop_fwd"); var pe = P("fus_engine");
                    MeshCollider Hc(AeroPart ap) => ap == null ? null : ap.GetComponents<MeshCollider>().FirstOrDefault(c => !c.isTrigger);
                    var ca = Hc(pa); var cf = Hc(pf); var ce = Hc(pe);
                    var leftover = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.EndsWith("_colmesh")).Select(t => t.name).ToList();
                    bool sep = ca != null && cf != null && ce != null && ca.convex && cf.convex && ca.bounds.max.z < cf.bounds.min.z && ce.bounds.max.z < ca.bounds.min.z
                        && Mathf.Max(ca.bounds.extents.x, ca.bounds.extents.y, cf.bounds.extents.x, cf.bounds.extents.y) <= 0.26f;
                    R("prop hub colliders (R2, design C2): one convex MeshCollider per prop part from its own spinner piece (r <= 0.26), fus_engine < aft < front along the axis (no overlap), no colmesh object left",
                        HubColliders && sep && leftover.Count == 0,
                        $"aft z {ca?.bounds.min.z:F3}..{ca?.bounds.max.z:F3}, fwd z {cf?.bounds.min.z:F3}..{cf?.bounds.max.z:F3}, fus_engine max z {ce?.bounds.max.z:F3}, leftover [{string.Join(", ", leftover)}], structuralThreshold aft {(pa != null ? G(pa, "structuralThreshold") : "-")} fwd {(pf != null ? G(pf, "structuralThreshold") : "-")}");
                    var tA = props.FirstOrDefault(p => p.name == "prop_aft"); var tF = props.FirstOrDefault(p => p.name == "prop_fwd");
                    var gA = tA != null ? (Collider)G(tA, "propDiscCollider") : null; var gF = tF != null ? (Collider)G(tF, "propDiscCollider") : null;
                    float dAF = (gA != null && cf != null) ? cf.bounds.min.z - gA.bounds.max.z : -1f, dFA = (gF != null && ca != null) ? gF.bounds.min.z - ca.bounds.max.z : -1f;
                    R("strike triggers >= 0.08 m clear of the other row's hub collider (R2, design 3.2)", dAF >= 0.08f && dFA >= 0.08f, $"aft trigger -> fwd collider {dAF:F3} m, fwd trigger -> aft collider {dFA:F3} m");
                    var ha = T("prop_hub_aft"); var hf = T("prop_hub_fwd");
                    bool axis = ha != null && hf != null && Mathf.Abs(ha.position.x - x0) < 1e-3f && Mathf.Abs(hf.position.x - x0) < 1e-3f && Mathf.Abs(ha.position.y - hf.position.y) < 1e-3f
                        && Vector3.Angle(ha.forward, inst.transform.forward) < 0.1f && Vector3.Angle(hf.forward, inst.transform.forward) < 0.1f;
                    R("prop hubs on the thrust line (R2, B-17G 2): both hubs on the centreline at the same height, spin axes along the aircraft's forward axis", axis,
                        $"aft {ha?.position.ToString("F4")} fwd {hf?.position.ToString("F4")} angles {(ha != null ? Vector3.Angle(ha.forward, inst.transform.forward) : -1f):F3} / {(hf != null ? Vector3.Angle(hf.forward, inst.transform.forward) : -1f):F3}");
                    var sg = inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("sensor_fairing_") && r.sharedMaterials.Any(m => m == mats["sensor_glass"]))
                        .Select(r => r.name + " on " + r.GetComponentInParent<AeroPart>().name).ToList();
                    R("sensor fairings (R2, design 3.3): sensor_fairing_L / _R on fus_engine with the LF40_sensor_glass windows", sg.Count == 2 && sg.All(x => x.EndsWith("fus_engine")), string.Join("; ", sg));
                }
                // ---- guns (design 6.2)
                var guns = inst.GetComponentsInChildren<Gun>(true);
                var g30 = guns.Where(g => g.name.StartsWith("cannon_30mm_")).ToList();
                R($"30 mm: two Guns, one per wing_inner part (each leaves with its wing), {C30Rate} rpm, {C30RoundsPerGun} rounds each, info '30mm Cannon' (v0 {C30V0}, pierce {C30Pierce}, blast {C30Blast}), no other gun (no nose guns)",
                    g30.Count == 2 && guns.Length == 2 && g30.Select(g => g.GetComponentInParent<AeroPart>().name).OrderBy(x => x).SequenceEqual(new[] { "wing_inner_L", "wing_inner_R" })
                    && g30.All(g => Mathf.Abs((float)G(g, "fireRate") - C30Rate) < 1 && (int)G(g, "magazineCapacity") == C30RoundsPerGun && (int)G(g, "tracerRatio") == C30TracerRatio
                    && g.info.weaponName == "30mm Cannon" && g.info.shortName == "GUN 30MM" && Mathf.Abs(g.info.muzzleVelocity - C30V0) < 0.1f && Mathf.Abs(g.info.pierceDamage - C30Pierce) < 0.1f && Mathf.Abs(g.info.blastDamage - C30Blast) < 1e-4f),
                    string.Join(" | ", guns.Select(g => $"{g.name} on {g.GetComponentInParent<AeroPart>().name} rate {G(g, "fireRate")} mag {G(g, "magazineCapacity")} {g.info?.weaponName} v0 {g.info?.muzzleVelocity}")));
                var badSound = guns.Where(g => g.GetComponents<AudioSource>().Length < 2 && (((AudioClip[])G(g, "fireSounds")) == null || ((AudioClip[])G(g, "fireSounds")).Length == 0
                    || ((AudioClip[])G(g, "fireSounds")).Any(c => c == null))).Select(g => g.name).ToList();
                R("every Gun can play its shot sound (single-source guns: fireSounds non-empty; the A6M2 W1 lesson)", badSound.Count == 0, $"bad [{string.Join(", ", badSound)}]");
                var hubA = T("prop_hub_aft");
                float tipR = bl.Count > 0 ? bl.Max(b => b.renderer.GetComponent<MeshFilter>().sharedMesh.bounds.max.y) : 1.5f;
                var m30 = g30.SelectMany(g => (Transform[])G(g, "muzzles")).ToList();
                var wingCols = new[] { "wing_inner_L", "wing_inner_R" }.Select(n => P(n)?.GetComponent<MeshCollider>()).Where(c => c != null).ToList();
                Physics.SyncTransforms();
                bool InsideCol(MeshCollider c, Vector3 p) => (c.ClosestPoint(p) - p).sqrMagnitude < 1e-8f;
                R("30 mm origins outside the wing colliders and > 0.3 m outside the prop disc",
                    m30.Count == 2 && m30.All(m => wingCols.All(c => !InsideCol(c, m.position)) && new Vector2(m.position.x - hubA.position.x, m.position.y - hubA.position.y).magnitude > tipR + 0.3f),
                    string.Join(" ", m30.Select(m => $"{m.name} r {new Vector2(m.position.x - hubA.position.x, m.position.y - hubA.position.y).magnitude:F3} (disc {tipR:F3})")));
                {   // FireClear (fixed guns): from every bullet origin, 60 m along the bore, nothing of ours is hit (BulletSim casts include triggers)
                    var ours = new HashSet<Collider>(inst.GetComponentsInChildren<Collider>(true));
                    var hits = new List<string>();
                    foreach (var m in m30)
                        foreach (var h in Physics.RaycastAll(m.position, m.forward, 60f, ~0, QueryTriggerInteraction.Collide))
                            if (ours.Contains(h.collider)) hits.Add($"{m.name} -> {h.collider.name} at {h.distance:F2} m");
                    R("FireClear: every gun's bore line (60 m, triggers included) hits nothing of the aircraft", hits.Count == 0 && m30.Count == 2, hits.Count == 0 ? "2 bores clear" : string.Join("; ", hits.Take(6)));
                }
                var wm = inst.GetComponentInChildren<WeaponManager>(true);
                var wantSets = R3Pylons ? new List<string> { "30mm Cannons", "Centreline", "Inner Pylons", "Outer Pylons", "Tail Hook" } : new List<string> { "30mm Cannons", "Tail Hook" };
                R($"hardpoint sets (design 6.1 HUD order; R3 pylons): {string.Join(" | ", wantSets)}", wm.hardpointSets.Select(s => s.name).SequenceEqual(wantSets),
                    string.Join(" | ", wm.hardpointSets.Select(s => $"{s.name}: {string.Join(",", s.weaponOptions.Where(o => o != null).Select(o => $"{o.jsonKey} x{o.ammo}"))}")));
                R($"ammo mount: LF40_ammo_30 {2 * C30RoundsPerGun} (2 x {C30RoundsPerGun}), {C30AmmoMass} kg, gun ammo, no gear safety (FD-32 v1 lesson)",
                    wm.hardpointSets[0].weaponOptions.Last() is WeaponMount a30 && a30.jsonKey == "LF40_ammo_30" && a30.ammo == 2 * C30RoundsPerGun && a30.GunAmmo && !a30.GearSafety
                    && Mathf.Abs(a30.mass - C30AmmoMass) < 0.1f && wm.hardpointSets[0].hardpoints.Count == 2, "");
                // ---- hook (decision 0, user 2026-11-28: a real, visible, working hook)
                var hookSet = wm.hardpointSets.First(s => s.name == "Tail Hook");
                var hk = hookSet.weaponOptions.LastOrDefault();
                var hookTH = hk != null && hk.prefab != null ? hk.prefab.GetComponent<TailHook>() : null;
                R("a stock TailHook (decision 0): own mount LF40_tailhook (tailHook), the A6M2 A-frame rendered (visible stowed), stowed > 0 > deployed, the stock TailHook values",
                    hk != null && hk.tailHook && hk.jsonKey == "LF40_tailhook" && hookTH != null && (float)G(hookTH, "stowedAngle") > 0f && (float)G(hookTH, "deployedAngle") < 0f
                    && hookTH.GetComponentsInChildren<MeshRenderer>(true).Length == 1 && hookTH.hookEnd != null,
                    hookTH != null ? $"stowed {G(hookTH, "stowedAngle")} deployed {G(hookTH, "deployedAngle")}, renderers {hookTH.GetComponentsInChildren<MeshRenderer>(true).Length}" : "missing");
                {   // R8 (user test of r7b: 3 of 3 landings missed): geometry, own colliders, sound
                    var hpT = hookSet.hardpoints.FirstOrDefault()?.transform;
                    var th8 = contract["tailhook"];
                    Vector3 pv = UnityPos(th8["pivot"]), ca = UnityPos(th8["cast"]);
                    float len8 = (float)th8["length"], st8 = (float)th8["stowed_up_deg"], dp8 = (float)th8["deployed_deg"];
                    var go8 = hk != null && hk.prefab != null && hpT != null ? (GameObject)Object.Instantiate(hk.prefab, hpT) : null;
                    var t8 = go8 != null ? go8.GetComponent<TailHook>() : null;
                    Transform org = t8 != null ? (Transform)G(t8, "hinge") : null, hkT = t8 != null ? (Transform)G(t8, "hook") : null;
                    var root8 = inst.transform;
                    bool geo = t8 != null && hookSet.hardpoints[0].part.name == "fus_rear" && Vector3.Distance(root8.InverseTransformPoint(hkT.position), pv) < 0.002f
                        && Vector3.Distance(root8.InverseTransformPoint(org.position), ca) < 0.002f && Mathf.Abs(Vector3.Distance(hkT.position, t8.hookEnd.position) - len8) < 0.002f
                        && Mathf.Abs((float)G(t8, "stowedAngle") - st8) < 0.01f && Mathf.Abs((float)G(t8, "deployedAngle") - dp8) < 0.01f;
                    R("R8 hook: hinged in fus_rear, arm, angles and Linecast origin of the built mount = the contract (tools/flightmodel/lf40_hook.py judges the contract)", geo,
                        t8 != null ? $"hook {root8.InverseTransformPoint(hkT.position).ToString("F3")} origin {root8.InverseTransformPoint(org.position).ToString("F3")} length {Vector3.Distance(hkT.position, t8.hookEnd.position):F3} part {hookSet.hardpoints[0].part.name}" : "missing");
                    // the line at every deployed amount against every collider of the aircraft, as Physics.Linecast would (a convex hull is not hit from inside)
                    Physics.SyncTransforms();
                    var own = new List<string>(); var fromPivot = new List<string>(); float tipMin = 9f; int nc = 0;
                    if (t8 != null)
                        for (int k = 0; k <= 50; k++)
                        {
                            hkT.localEulerAngles = new Vector3(Mathf.Lerp(st8, dp8, k / 50f), 0f, 0f);
                            Vector3 e = t8.hookEnd.position; tipMin = Mathf.Min(tipMin, root8.InverseTransformPoint(e).y); nc = 0;
                            foreach (var c in inst.GetComponentsInChildren<Collider>(true))
                            {
                                if (!c.enabled || c.isTrigger) continue; nc++;
                                if (c.Raycast(new Ray(org.position, (e - org.position).normalized), out var hi, Vector3.Distance(org.position, e))) own.Add($"{k}:{c.name}");
                                if (c.Raycast(new Ray(hkT.position, (e - hkT.position).normalized), out hi, Vector3.Distance(hkT.position, e))) fromPivot.Add($"{k}:{c.name}");
                            }
                        }
                    bool had8 = t8 != null; if (go8 != null) Object.DestroyImmediate(go8);
                    R("R8 hook: the Linecast (origin -> hook end) meets no collider of the aircraft itself at any of 51 positions; FAILURE PATH: from the visible pivot the stowed line hits fus_tail",
                        had8 && nc > 10 && own.Count == 0 && fromPivot.Any(x => x == "0:fus_tail"), $"{nc} colliders, own hits [{string.Join(" ", own.Take(8))}], from the pivot {fromPivot.Count} [{string.Join(" ", fromPivot.Take(3))}]");
                    var tailC = P("fus_tail")?.GetComponent<MeshCollider>();
                    R("tail hook Linecast origin inside the fus_tail collider bounds", tailC != null && tailC.sharedMesh.bounds.Contains(tailC.transform.InverseTransformPoint(root8.TransformPoint(ca))), ca.ToString("F3"));
                    bool SoundOk(Gun g) { var au = g.GetComponents<AudioSource>(); var cl = new[] { "fireStart", "fireSustained", "fireEnd" }.Select(n => ((AudioClip)G(g, n))?.name).ToArray();
                        return au.Length == 2 && cl.SequenceEqual(C30Clips) && au.All(a => !a.playOnAwake && !a.loop && a.clip == null && a.outputAudioMixerGroup != null)
                            && au[0].outputAudioMixerGroup == au[1].outputAudioMixerGroup && Mathf.Abs((float)G(g, "pitch") - C30SoundPitch) < 1e-4f && Mathf.Approximately((float)G(g, "volume"), 1f)
                            && !(bool)G(g, "modifyPitch") && ((AudioClip[])G(g, "fireSounds")).Length == 0 && G(g, "recoilSound") as Object == null; }
                    var old8 = g30.Count > 0 ? Object.Instantiate(g30[0].gameObject) : null; bool oldFails = false;
                    if (old8 != null)
                    {   // the r7b gun: one source, the start clip as the shot sound, pitch 0.8
                        var og = old8.GetComponent<Gun>(); Object.DestroyImmediate(og.GetComponents<AudioSource>().Last());
                        S(og, "fireSounds", new[] { (AudioClip)G(og, "fireStart") }); S(og, "pitch", 0.8f); oldFails = !SoundOk(og); Object.DestroyImmediate(old8);
                    }
                    R("R8 30 mm sound (user test of r7b): stock burst start + loop + stop of the 27 mm through Gun's own two sources, 2 guns, same mixer group, pitch 1650 / 1700; FAILURE PATH: the r7b gun (one source)",
                        g30.Count == 2 && g30.All(SoundOk) && oldFails, string.Join(" | ", g30.Select(g => $"{g.name}: {g.GetComponents<AudioSource>().Length} sources, {((AudioClip)G(g, "fireStart"))?.name}, {((AudioClip)G(g, "fireSustained"))?.name}, {((AudioClip)G(g, "fireEnd"))?.name}, pitch {G(g, "pitch")}")));
                }
                // ---- LF-40 R3 rows (design 6.1 / 3.5 / 15 R3)
                if (R3Pylons)
                {
                    var want = new Dictionary<string, (string[] keys, string[] hps, string[] parts)> {
                        { "Centreline", (CentreStores, new[] { "hp_centre" }, new[] { "LF40" }) },
                        { "Inner Pylons", (InnerStores, new[] { "hp_inner_L", "hp_inner_R" }, new[] { "wing_inner_L", "wing_inner_R" }) },
                        { "Outer Pylons", (OuterStores, new[] { "hp_outer_L", "hp_outer_R" }, new[] { "wing_mid_L", "wing_mid_R" }) } };
                    bool ok = true; var det = new List<string>();
                    foreach (var kv in want)
                    {
                        var hs = wm.hardpointSets.FirstOrDefault(s => s.name == kv.Key);
                        if (hs == null) { ok = false; det.Add(kv.Key + " missing"); continue; }
                        var keys = hs.weaponOptions.Where(o => o != null).Select(o => o.jsonKey).ToArray();
                        ok &= keys.SequenceEqual(kv.Value.keys) && hs.weaponOptions[0] == null && hs.weaponOptions.Where(o => o != null).All(o => o.GearSafety && !o.tailHook);
                        for (int i = 0; i < kv.Value.hps.Length; i++)
                        {
                            var h = hs.hardpoints.ElementAtOrDefault(i);
                            var cp = contract["r3"]["hardpoints"][kv.Value.hps[i]];
                            var wantPos = inst.transform.TransformPoint(new Vector3((float)cp[0], (float)cp[1], (float)cp[2]));
                            float err = h != null && h.transform != null ? (h.transform.position - wantPos).magnitude : 99f;
                            string pn = h?.part == null ? "null" : (h.part.gameObject == inst ? "LF40" : h.part.name);
                            ok &= h != null && h.transform.name == kv.Value.hps[i] && err < 0.002f && pn == kv.Value.parts[i];
                            det.Add($"{kv.Value.hps[i]} on {pn} {err * 1000:F1} mm");
                        }
                        det.Add($"{kv.Key}: {string.Join(",", keys)}");
                    }
                    R("R3 pylon sets (design 6.1): the stock option lists by jsonKey (empty first, GearSafety kept: arms gear-up), hardpoints at the contract's pylon bottoms (<= 2 mm) on their parts", ok, string.Join("; ", det));
                    var pyl = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("pylon_")).ToList();
                    bool pok = pyl.Count == 5 && pyl.All(t => t.GetComponent<MeshRenderer>() != null && t.GetComponent<Collider>() == null && t.GetComponent<MeshRenderer>().sharedMaterials.All(m => m == mats["paint"]));
                    var colNames = inst.GetComponentsInChildren<MeshCollider>(true).Select(c => c.sharedMesh != null ? c.sharedMesh.name : "").ToList();
                    pok &= !colNames.Any(n => n.StartsWith("pylon_") || n.StartsWith("gun30") || n.StartsWith("slimelight") || n.StartsWith("navlight"));
                    R("R3 pylons: 5 render-only objects in the livery paint, in no collider (not in any part's MeshCollider mesh)", pok, $"{pyl.Count} pylons: {string.Join(", ", pyl.Select(t => t.parent.name + "/" + t.name))}");
                    var los = ((AircraftDefinition)ac.definition).aircraftParameters?.StandardLoadouts;
                    R("R3 standard loadouts (design 6.1): Escort (default), Helo hunter, Strike", los != null && los.Length == 3 && los[0].Name.StartsWith("Escort") && los[1].Name.StartsWith("Helo") && los[2].Name.StartsWith("Strike"),
                        los != null ? string.Join(" | ", los.Select(l => l.Name)) : "none");
                }
                {   // R3 own 30 mm icon + barrel geometry: the muzzle (bullet origin) and flash at the gun30 device exit
                    var info = wm.hardpointSets[0].weaponOptions.Last()?.info;
                    var icon = info != null ? (Sprite)G(info, "weaponIcon") : null;
                    var m30t = new[] { "L", "R" }.Select(sd => (T("muzzle_cannon_" + sd), T("flash_cannon_" + sd), T("gun30_" + sd))).ToList();
                    bool bok = m30t.All(x => x.Item1 != null && x.Item2 != null && x.Item3 != null && x.Item1.position.z > x.Item2.position.z + 0.02f
                        && Mathf.Abs(x.Item2.position.z - x.Item3.GetComponent<MeshRenderer>().bounds.max.z) < 0.003f);
                    R("R3 30 mm: own HUD icon (lf40_icon_30mm, drawn from our gun), bullet origins 30 mm ahead of the muzzle device, flashes at its exit (gun30_L / _R)",
                        (!R3OwnIcon || (icon != null && icon.name.Contains("lf40_icon_30mm") && !icon.name.Contains("placeholder"))) && bok, $"icon {(icon != null ? icon.name : "none")}");
                }
                {   // R3 nav lights / strips / lamps
                    var nlc = inst.GetComponentInChildren<NavLights>(true);
                    var ents = nlc != null ? ((IEnumerable)G(nlc, "navLights")).Cast<object>().ToList() : new List<object>();
                    string Rn(object e) => G(e, "renderer") is Renderer rr ? rr.name : "";
                    int State(object e) => Convert.ToInt32(G(e, "controlState"));
                    var strips = ents.Where(e => Rn(e).StartsWith("slimelight_")).ToList();
                    var want = contract["lights"]["gear"].Select(x => (string)x).ToList();
                    bool sok = strips.Count == want.Count && want.Count >= 9 && strips.All(e => State(e) == 0 && AssetDatabase.GetAssetPath((Material)G(e, "litMaterial")).Contains("slimelight_on")
                        && ((Renderer)G(e, "renderer")).sharedMaterials.All(m => AssetDatabase.GetAssetPath(m).Contains("light_green_off")));
                    var sdet = new List<string>();
                    foreach (var e in strips)
                    {
                        var r = (Renderer)G(e, "renderer"); var part = (UnitPart)G(e, "part");
                        string pn = part == null ? "null" : (part.gameObject == inst ? "LF40" : part.name);
                        string wantPart = (string)contract["r3"]["strips"][r.name];
                        wantPart = wantPart == "fus_center" ? "LF40" : wantPart.StartsWith("gear_main_") ? "wing_inner_" + wantPart.Substring(10, 1) : wantPart;
                        bool under = part != null && r.transform.IsChildOf(part.transform);
                        sok &= pn == wantPart && under && (!(r.name.Contains("_leg_") || r.name.Contains("_door_")) || G(e, "gear") != null);
                        sdet.Add($"{r.name}->{pn}");
                    }
                    R("R3 gear-down strips (bug-fix review 11-07 #8: 9+ in visible places): every contract strip a NavLights entry, controlState Never (gear down only), stock light_green_off -> slimelight_on, "
                      + "part = the AeroPart it sits on and a child of it (leg / door strips: wing_inner, with their LandingGear)", !R3GearStrips || sok, $"{strips.Count}/{want.Count}: {string.Join(", ", sdet)}");
                    var navs = ents.Where(e => Rn(e).StartsWith("navlight_")).ToList();
                    bool nok = navs.Count == 2 && navs.All(e => State(e) == 1 && ((Renderer)G(e, "renderer")).transform.parent.name.StartsWith("wing_fold_") && ((Renderer)G(e, "renderer")).transform.parent.name.EndsWith("_vis")
                        && ((GameObject[])G(e, "objects")).Length == 1 && ((GameObject[])G(e, "objects"))[0].GetComponent<Light>() != null);
                    R("R3 nav lights (design 3.5): LED lenses L / R are NavLights entries (Auto), each under its wing_fold_X_vis (folds with the tip), one point light each",
                        !R3NavLights || nok, string.Join(", ", navs.Select(e => $"{Rn(e)} under {((Renderer)G(e, "renderer")).transform.parent.name}")));
                    bool glOk = GearLight1914.Check(inst, R3GearLamps && GearLight1914.Enabled ? 2 : 0, out var glMsg);
                    R("R3 gear lamps (1.9.14): the stock CI-22 gear light on each main strut (spot + glow, on with the gear)", glOk, glMsg);
                }
                {   // R3 gear springs (design 3.5)
                    // the split mains (GripGear) share each leg's k / c between the braked leg and its grip twin: their sum is the leg's value
                    var allLg = inst.GetComponentsInChildren<LandingGear>(true).ToList();
                    var mg_ = allLg.Where(g => !g.name.EndsWith(GripGear.Suffix) && (bool)G(g, "braked")).ToList();
                    float Sum(LandingGear g, string f) => (float)G(g, f) + allLg.Where(x => x.name == g.name + GripGear.Suffix).Sum(x => (float)G(x, f));
                    bool kok = mg_.Count == 2 && mg_.All(g => Mathf.Abs(Sum(g, "springRate") - GearMainK) < 2f && Mathf.Abs(Sum(g, "dampingRate") - GearMainC) < 2f);
                    R($"R3 gear spring / damper x {GearSpringScale:F3} for maxWeight 3,900 kg (main k {GearMainK:F0} c {GearMainC:F0}, tail k {GearTailK:F0} c {GearTailC:F0})", kok,
                        string.Join(", ", mg_.Select(g => $"{g.name} + grip k {Sum(g, "springRate"):F0} c {Sum(g, "dampingRate"):F0}")));
                }
                // ---- gear (the A6M2's, design 3.5; strengthening in R3)
                var lgs = inst.GetComponentsInChildren<LandingGear>(true).Where(g => !g.name.EndsWith(GripGear.Suffix)).ToArray();
                var mains = lgs.Where(g => (bool)G(g, "braked")).ToList();
                var tailG = lgs.FirstOrDefault(g => IsTailW(g));
                {
                    var det = new List<string>(); bool ok = mains.Count == 2 && tailG != null;
                    foreach (var g in mains)
                    {
                        var side = g.name.Contains("_L_") ? "L" : "R";
                        var hinge = (Transform)G(g, "gearHinge"); float f = (float)G(g, "foldDegrees");
                        var wheel = ((Transform[])G(g, "wheels"))[0];
                        var save = hinge.localRotation; hinge.localRotation = Quaternion.Euler(f, 0, 0);
                        var up = wheel.position; hinge.localRotation = save;
                        var want = UnityPos(contract["gear"]["main"][side]["wheel_up"]);
                        float err = (up - want).magnitude;
                        ok &= Mathf.Abs(Mathf.Abs(f) - (float)contract["gear"]["main"][side]["retract_deg"]) < 0.5f && err < 0.03f && Mathf.Abs(Quaternion.Angle(hinge.localRotation, Quaternion.identity)) < 0.01f;
                        var doors = (List<LandingGear.GearDoor>)G(g, "gearDoors");
                        ok &= !InnerWellDoors || (doors.Count == 1 && doors[0].transform != null && Mathf.Abs(Mathf.Abs(doors[0].openAngle.z) - 85f) < 0.5f);
                        det.Add($"{g.name} fold {f:F1} stowed wheel {err * 1000:F0} mm from target");
                    }
                    ok &= tailG != null && (float)G(tailG, "foldDegrees") < 1f;
                    R("gear: two retracting mains (the A6M2's inward retraction), inner well doors 85 deg; fixed castoring tail wheel", ok, string.Join(" | ", det));
                }
                {
                    bool gok = GripGear.Verify(inst, MainBrakeShare, MainGearFriction, GripFriction, BrakedRolling, GripRolling, GearMainK, out string gd);
                    R($"split mains (taildragger stack, design 8): braked leg {MainGearFriction} share {MainBrakeShare} + grip leg {GripFriction}", gok, gd);
                    bool cok = GripGear.VerifyCastor(inst, MainCastorRange, MainCastorAlign, out string cdet);
                    R($"castoring mains +-{MainCastorRange} align {MainCastorAlign}; tail wheel lock {TailSteeringLock}, aligning {TailAligning}",
                        cok && tailG != null && Mathf.Abs((float)G(tailG, "steeringLock") - TailSteeringLock) < 1e-4f && Mathf.Abs((float)G(tailG, "aligningStrength") - TailAligning) < 1e-4f, cdet);
                }
                // ---- mass, CoM (parts at collider-bounds centres + fuel at its tank, the NimrodBuild rule), MAC
                // LF-40 R5: plain UnitParts (the TurbineSubParts cores, flag ON only) count too - the game sums every UnitPart (Unit.GetMass,
                // Aircraft.CalcCenterOfMass over partLookup); placed at their own transform (the core centre)
                var subParts = inst.GetComponentsInChildren<UnitPart>(true).Where(u => !(u is AeroPart) && u.name.StartsWith("turbine_")).ToList();
                float mass = aps.Sum(p => p.mass) + subParts.Sum(u => u.mass);
                Vector3 com = Vector3.zero; float mt = 0f;
                foreach (var p in aps) { var mc = p.GetComponent<MeshCollider>(); var c = mc != null ? p.transform.TransformPoint(mc.sharedMesh.bounds.center) : p.transform.position; com += c * p.mass; mt += p.mass; }
                foreach (var u in subParts) { com += u.transform.position * u.mass; mt += u.mass; }
                foreach (var ft in inst.GetComponentsInChildren<FuelTank>(true)) { float fm = (float)G(ft, "fuelCapacity") * 0.7f; var pc = ft.GetComponent<MeshCollider>(); var c = pc != null ? ft.transform.TransformPoint(pc.sharedMesh.bounds.center) : ft.transform.position; com += c * fm; mt += fm; }
                com /= mt;
                L("CoM rows (part, kg, collider-bounds centre z / y): " + string.Join("; ", aps.Select(p => { var mc = p.GetComponent<MeshCollider>(); var c = mc != null ? p.transform.TransformPoint(mc.sharedMesh.bounds.center) : p.transform.position; return $"{(p.gameObject == inst ? "LF40" : p.name)} {p.mass} {c.z:F3} {c.y:F3}"; })));
                {   // GroundGrip189 IzzFor(LF40): the root rigidbody's yaw inertia of the built prefab with every collider on it (the Nimrod / A6M2 method)
                    var rbi = inst.GetComponent<Rigidbody>(); Physics.SyncTransforms();
                    L($"Izz (root rigidbody inertiaTensor, all colliders, mass {rbi.mass:F0} kg): {rbi.inertiaTensor.ToString("F0")} rotation {rbi.inertiaTensorRotation.eulerAngles.ToString("F1")}");
                }
                float macLe = (float)contract["mac"]["le_z"], mac = (float)contract["mac"]["len"];
                float pct = (macLe - com.z) / mac;
                R("CoM 27-30 % MAC (parts at collider-bounds centres + fuel 70 % in its tank's part; masses moved forward, never friction)", pct >= 0.27f && pct <= 0.30f, $"CoM z {com.z:F3} y {com.y:F3}, MAC LE z {macLe:F3} len {mac:F3}: {pct * 100:F1} % MAC; total {mt:F0} kg");
                R($"parts mass {PartsMassKg} kg (design 3.2 ~2,076; + fuel {FuelKg} + ammo {C30AmmoMass} at spawn = ~2,840 combat)", Mathf.Abs(mass - PartsMassKg) < 1f, $"{mass} kg");
                {
                    var mainAx = mains.Select(g => ((Transform)G(g, "axle")).position).ToList();
                    float mz = mainAx.Average(v => v.z);
                    var cps = mains.Select(g => ((Transform)G(g, "castPoint")).position).ToList();
                    float wr = (float)G(mains[0], "wheelRadius");
                    float cy = cps.Average(v => v.y) - ((float)G(mains[0], "suspensionTravel") - wr) - wr;
                    float muB = MainGearFriction * MainBrakeShare;
                    float ang = Mathf.Atan2(cps.Average(v => v.z) - com.z, com.y - cy) * Mathf.Rad2Deg, muDeg = Mathf.Atan(muB) * Mathf.Rad2Deg;
                    R($"brake nose-over: CoM angle over the main contact {ang:F1} deg >= atan(braking friction {muB:F2}) {muDeg:F1} + 3.5; CoM aft of the mains", ang - muDeg >= 3.5f && mz > com.z,
                        $"main axle z {mz:F3}, CoM ({com.z:F3}, {com.y:F3}), ground y {cy:F3}");
                }
                float wingA = aps.Where(p => p.gameObject == inst || p.name.StartsWith("wing_") || p.name.StartsWith("aileron_") || p.name.StartsWith("flap_")).Sum(p => (float)G(p, "wingArea"));
                float wantWing = 2.91f + 2f * (3.99f + 2.78f + 0.54f + 0.54f + 1.19f * AileronAreaScale + 0.74f);
                R($"wing area {wantWing:F2} m^2 (the A6M2's 22.47 with the flaperons x{AileronAreaScale}, design C7) +- 0.1; residual dragArea {RootDragArea + EngineDragArea + 0.02f:F2}",
                    Mathf.Abs(wingA - wantWing) < 0.1f && Mathf.Abs(aps.Sum(p => p.dragArea) - (RootDragArea + EngineDragArea + 0.02f)) < 1e-3f, $"wing {wingA:F2}, dragArea {aps.Sum(p => p.dragArea):F3}");
                {
                    var bad = new List<string>(); int nj = 0, n100 = 0;
                    foreach (var p in aps)
                    {
                        var owner = p.gameObject == inst ? "LF40" : p.name;
                        var js = (PartJoint[])G(p, "joints"); nj += js.Length;
                        if (owner != "LF40" && js.Length == 0) bad.Add(owner + " unjoined");
                        foreach (var j in js) { int want = WingSolverOwner(owner) ? WingSolverIterations : 6; if (j.solverIterations != want) bad.Add($"{owner}->{j.connectedPart?.name} {j.solverIterations}"); if (j.solverIterations == WingSolverIterations) n100++; }
                    }
                    R($"joints: every part joined; every joint owned by a wing_* part solverIterations {WingSolverIterations} (memory multipart-wing-joint-solver), others 6", bad.Count == 0 && n100 > 0,
                        bad.Count == 0 ? $"{nj} joints, {n100} at {WingSolverIterations}" : string.Join(", ", bad.Take(8)));
                    var wi = P("wing_inner_L"); var wj = wi != null ? ((PartJoint[])G(wi, "joints")).FirstOrDefault(j => j.connectedPart != null && (j.connectedPart.gameObject == inst)) : null;
                    var fe = P("fus_engine"); var fj = fe != null ? ((PartJoint[])G(fe, "joints")).FirstOrDefault(j => j.connectedPart != null && j.connectedPart.gameObject == inst) : null;
                    R($"9 g joints: wing / stab / engine break forces x{JointScale} (design 3.2)", wj != null && Mathf.Abs(wj.breakForce - 60000f * JointScale) < 1f && fj != null && Mathf.Abs(fj.breakForce - 90000f * JointScale) < 1f,
                        $"wing_inner_L -> root {wj?.breakForce}, fus_engine -> root {fj?.breakForce}");
                }
                {
                    Func<AeroPart, bool> withImpact = p => !IsProp(p.name) || R5PropImpact;
                    R($"crash impact damage: every airframe part has its own ImpactDamage (rudder off, as stock; the prop parts {(R5PropImpact ? "their own too (R5, design C2)" : "none")})",
                        aps.Where(p => withImpact(p) && p.name != "rudder").All(p => { var d = G(p, "impactDamage"); return d != null && (float)G(d, "threshold") > 0f; })
                        && aps.Where(withImpact).Select(p => G(p, "impactDamage")).Distinct().Count() == aps.Count(withImpact), "");
                }
                R5Checks(inst, aps, R);
                {
                    var hl = inst.GetComponentsInChildren<HighLiftDevice>(true);
                    var det = new List<string>(); bool ok = !SplitFlaps || hl.Length == 2;
                    foreach (var h in hl)
                    {
                        var mps = ((IList)G(h, "movingParts")).Cast<object>().ToList();
                        var vis = (Transform)G(mps[0], "transform"); var ang = (Vector3)G(mps[0], "anglesDeployed");
                        var plate = vis.GetComponentInChildren<MeshRenderer>(true);
                        var c0 = plate.bounds.center.y; vis.localEulerAngles = ang; var c1 = plate.bounds.center.y; vis.localEulerAngles = Vector3.zero;
                        ok &= c1 < c0 - 0.05f && Mathf.Abs((float)G(h, "deployedArea") - FlapDeployedArea) < 1e-4f && mps.Count == 2;
                        det.Add($"{h.name}: plate {ang.x:F0} deg lowers its centre {(c0 - c1) * 1000:F0} mm");
                    }
                    R("split flaps (the A6M2's): HighLiftDevice per side, the plate swings DOWN 60 deg, lift frame 15 deg, deployedArea 1.2; flaperon droop not in R1 (R3)", ok && !FlaperonDroop, string.Join(" | ", det));
                }
                // ---- systems block (design 5): CHECK rows runtime capacitor 400, flares 60, jammer 8/50/100, no Radar, TargetDetector 10,000 / 2
                {
                    var radars = inst.GetComponentsInChildren<Radar>(true);
                    R("no Radar (design 0.1 #4: CI-22 / T/A-30 / A-19 precedent)", radars.Length == 0, $"{radars.Length} Radar components");
                    var td = inst.GetComponentsInChildren<TargetDetector>(true).Where(t => !(t is Radar)).ToList();
                    var sc = td.Count == 1 ? (Transform)G(td[0], "scanner") : null;
                    R($"TargetDetector (EOTS) visualRange {OpticsRange}, magnification {OpticsZoom}, scanner sensor_irst (left cowl trough)", td.Count == 1 && ac.EOTS == td[0]
                        && Mathf.Abs((float)G(td[0], "visualRange") - OpticsRange) < 0.1f && Mathf.Abs((float)G(td[0], "magnification") - OpticsZoom) < 1e-4f && sc != null && sc.name == "sensor_irst",
                        td.Count == 1 ? $"range {G(td[0], "visualRange")} x{G(td[0], "magnification")} scanner {sc?.name}" : $"{td.Count} detectors");
                    var ps = inst.GetComponentsInChildren<PowerSupply>(true);
                    var jams = inst.GetComponentsInChildren<RadarJammer>(true);
                    float baseCharge = ps.Length == 1 ? (float)G(ps[0], "maxCharge") : 0f;
                    float runtime = baseCharge + jams.Sum(j => (float)G(j, "capacitance"));      // RadarJammer.Awake -> PowerSupply.ModifyCapacitance(+capacitance)
                    var psrc = ps.Length == 1 ? (GameObject[])G(ps[0], "powerSources") : new GameObject[0];
                    R($"runtime capacitor 400 kJ: PowerSupply maxCharge {PowerMaxCharge} + the jammer's capacitance {JammerCapacitance} (RadarJammer.Awake), charged by engine_L / engine_R at {GeneratorKW} kW each at full rpm",
                        ps.Length == 1 && (PowerSupply)G(ac, "powerSupply") == ps[0] && Mathf.Abs(runtime - 400f) < 0.1f && psrc.Select(g => g.name).OrderBy(x => x).SequenceEqual(new[] { "engine_L", "engine_R" })
                        && Mathf.Abs((float)G(ps[0], "chargePerRPM") * EngineRpm - GeneratorKW) < 0.01f,
                        $"base {baseCharge} + jammer {jams.Sum(j => (float)G(j, "capacitance"))} = {runtime} kJ; sources [{string.Join(", ", psrc.Select(g => g.name))}]; chargePerRPM {(ps.Length == 1 ? G(ps[0], "chargePerRPM") : "-")}");
                    R($"RadarJammer: jammingIntensity {JammerIntensity}, powerUsage {JammerPowerKW}, capacitance {JammerCapacitance} (the stock EW1 built-in jammer)", jams.Length == 1
                        && Mathf.Abs((float)G(jams[0], "jammingIntensity") - JammerIntensity) < 1e-4f && Mathf.Abs((float)G(jams[0], "powerUsage") - JammerPowerKW) < 1e-4f && Mathf.Abs((float)G(jams[0], "capacitance") - JammerCapacitance) < 1e-4f,
                        jams.Length == 1 ? $"intensity {G(jams[0], "jammingIntensity")}, usage {G(jams[0], "powerUsage")}, capacitance {G(jams[0], "capacitance")}" : $"{jams.Length} jammers");
                    var fe = inst.GetComponentInChildren<FlareEjector>(true);
                    R($"flares {LF40Flares} (design 5, brief 60 IR flares)", fe != null && fe.ammo == LF40Flares, $"flares {(fe != null ? fe.ammo.ToString() : "none")}");
                    var tc = ac.targetCam; var ld = inst.GetComponentInChildren<LaserDesignator>(true);
                    var tcF = tc != null ? (Transform)G(tc, "camMountForward") : null;
                    R("TargetCam forward mount at sensor_cam, LaserDesignator at sensor_laser (right cowl trough, design 3.3)", tcF != null && T("sensor_cam") != null && (tcF.position - T("sensor_cam").position).magnitude < 1e-3f
                        && ld != null && T("sensor_laser") != null && (ld.transform.position - T("sensor_laser").position).magnitude < 1e-3f, $"cam {tcF?.position.ToString("F3")} laser {ld?.transform.position.ToString("F3")}");
                    var ck = inst.GetComponentInChildren<global::Cockpit>(true);
                    var es = ck != null ? (GameObject[])G(ck, "engineSources") : new GameObject[0];
                    R("Cockpit.engineSources = the two TurbineEngines (Cockpit reads IEngine from each)", es.Length == 2 && es.All(g => g != null && g.GetComponent<TurbineEngine>() != null), string.Join(", ", es.Select(g => g?.name)));
                }
                // ---- crew, cockpit, HUD (R1 placeholder: the A6M2 cockpit and bail-out; R4 the glass cockpit + stock ejection seat)
                if (!R4Cockpit) R("1 pilot (bail-out through the jettisoned hood; R4 fits the stock ejection seat), cockpit view point set", ac.pilots.Length == 1 && !(bool)G(ac.pilots[0], "ejectionSeat") && ac.cockpitViewPoint != null, $"eye {ac.cockpitViewPoint?.position.ToString("F3")}");
                else
                {   // LF-40 R4 cockpit rows
                    var pl = ac.pilots.Length == 1 ? ac.pilots[0] : null;
                    var seatT = pl != null ? pl.transform.Find("EjectionSeat") : null;
                    bool seatOk = pl != null && (bool)G(pl, "ejectionSeat") && seatT != null && seatT.GetComponent<MeshFilter>() != null
                        && AssetDatabase.GetAssetPath(seatT.GetComponent<MeshFilter>().sharedMesh).Contains("ejectionSeat_PLACEHOLDER") && AssetDatabase.GetAssetPath(seatT.GetComponent<MeshRenderer>().sharedMaterial).Contains("Seats_PLACEHOLDER");
                    R("R4 1 pilot on the stock ejection seat (Pilot.ejectionSeat true; the figure's stock EjectionSeat child, mesh ejectionSeat, material Seats), cockpit view point at the eye", seatOk && ac.cockpitViewPoint != null,
                        $"eye {ac.cockpitViewPoint?.position.ToString("F3")}, seat {(seatT != null ? seatT.localPosition.ToString("F4") : "none")}");
                    var ckc = inst.GetComponentInChildren<global::Cockpit>(true);
                    var jsl = (IList)G(ckc, "joysticks"); var thl = (IList)G(ckc, "throttles");
                    string MeshOf(object e) { var tr = (Transform)G(e, "transform"); var mf = tr.GetComponentsInChildren<MeshFilter>(true).FirstOrDefault(m => !m.name.EndsWith("_int")); return mf != null ? AssetDatabase.GetAssetPath(mf.sharedMesh) : ""; }
                    bool ctl = jsl.Count == 1 && thl.Count == 1 && MeshOf(jsl[0]).Contains("fighter1_joystick_PLACEHOLDER") && MeshOf(thl[0]).Contains("fighter1_throttle_PLACEHOLDER")
                        && Mathf.Approximately((float)G(jsl[0], "range"), R4StickRange) && (bool)G(thl[0], "rotation") && !(bool)G(thl[0], "motion") && Mathf.Approximately((float)G(thl[0], "range"), R4ThrottleRange);
                    R($"R4 controls: stock FS-12 fighter1_joystick on the Cockpit.Joystick (range {R4StickRange}), fighter1_throttle on the Cockpit.Throttle (rotation, range {R4ThrottleRange}), hotas material; no pedals",
                        ctl && !inst.GetComponentsInChildren<Transform>(true).Any(t => t.name.ToLowerInvariant().Contains("pedal")), $"{jsl.Count} sticks, {thl.Count} throttles");
                    var tacR = ckc != null ? (Renderer)G(ckc, "tacScreenRender") : null;
                    bool tacOk = tacR != null && tacR.name == "cockpit_screen_c" && tacR.sharedMaterials.All(m => AssetDatabase.GetAssetPath(m).Contains("tacScreenDisplay")) && (Renderer)G(ac.targetCam, "targetScreenRenderer") == tacR
                        && inst.GetComponentsInChildren<Transform>(true).Any(t => t.name == "cockpit_screen_c_int" && t.gameObject.layer == 3);
                    R("R4 displays: cockpit_screen_c (map + the three stock pages, one renderer) = Cockpit.tacScreenRender = TargetCam.targetScreenRenderer, stock tacScreenDisplay, cockpit-layer copy", tacOk, tacR != null ? tacR.name : "none");
                if (R4Cockpit && R4bStockArt)
                {   // R4 attempt 2: the stock-art plates (lf40_cockpit.stock_art) on cockpit_details and its cockpit-layer copy use the stock FS-12 material
                    var det = inst.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("cockpit_details")).ToList();
                    bool artOk = det.Count >= 1 && det.All(r => r.sharedMaterials.Any(m => m != null && AssetDatabase.GetAssetPath(m).Contains("fighter1_cockpit_interior_PLACEHOLDER")));
                    R("R4 stock-art plates: cockpit_details (and its cockpit-layer copy) draw the ck_art submesh with the stock FS-12 fighter1_cockpit_interior material (referenced, not copied)",
                        artOk, string.Join(", ", det.Select(r => r.name + ":" + string.Join("/", r.sharedMaterials.Select(m => m != null ? m.name : "null")))));
                }
                    var period = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("gauge_") || t.name.StartsWith("cockpit_sight") || t.name.StartsWith("cockpit_breech") || t.name == "cockpit_seat").Select(t => t.name).ToList();
                    R("R4 no period cockpit part (gauges, Type 98 sight, breeches, period seat)", period.Count == 0, string.Join(",", period.Take(6)));
                }
                if (R4Cockpit)
                {   // R7b (first game test: black displays, the left wall see-through): the cockpit view of the BUILT prefab, with each material's own culling
                    var cv = new CockpitView(ac);
                    foreach (var en in CockpitView.Eyes)
                    {
                        var r7 = cv.Sphere(en.offset);
                        R($"R7b cockpit view, eye {en.name}: every ray first meets a surface that faces the eye (no culled back face) and leaves the aircraft only through glass", r7.rays > 45000 && r7.back == 0 && r7.leak == 0, r7.text);
                    }
                    foreach (var en in CockpitView.Eyes.Where(e => e.name == "centre" || e.name == "4 cm lower, 3 cm forward"))
                    {
                        var s7 = cv.Screens(en.offset);
                        R($"R7b displays, eye {en.name}: every cockpit_screen_c triangle faces the eye and >= 95 % of it is the first thing seen (panel, bezel, every other cockpit surface drawn)", s7.tris == 8 && s7.facing == 8 && s7.minSeen >= 0.95f, s7.text);
                    }
                }
                var cr = (Renderer[])G(ac, "cockpitRenderers");
                R("cockpit-layer copies on layer 3", cr.Length >= 5 && cr.All(r => r.gameObject.layer == 3), $"{cr.Length} renderers");
                var prm = ((AircraftDefinition)ac.definition).aircraftParameters;
                R("HUD extras (COIN_HUDExtras), status display, map icon", prm.HUDExtras != null && prm.StatusDisplay != null && ac.definition.mapIcon != null, "");
                R($"AI parameters (design 8): takeoffDistance {AiTakeoffDistance} (< Annex 157.8 m, C4), takeoffSpeed {AiTakeoffSpeed}, landing {AiLandingSpeed}, maxSpeed {AiMaxSpeed}, corner / PIDref {AiCorner}, cruise {AiCruiseThrottle}, g {AiGLimit}, rank {Rank}",
                    Mathf.Abs(prm.takeoffDistance - AiTakeoffDistance) < 0.01f && prm.takeoffDistance < 157.8f && Mathf.Abs(prm.takeoffSpeed - AiTakeoffSpeed) < 0.01f && Mathf.Abs(prm.landingSpeed - AiLandingSpeed) < 0.01f
                    && Mathf.Abs(prm.maxSpeed - AiMaxSpeed) < 0.01f && Mathf.Abs(prm.cornerSpeed - AiCorner) < 0.01f && Mathf.Abs(prm.PIDReferenceAirspeed - AiCorner) < 0.01f && Mathf.Abs(prm.cruiseThrottle - AiCruiseThrottle) < 1e-4f
                    && Mathf.Abs(prm.aircraftGLimit - AiGLimit) < 1e-4f && prm.rankRequired == Rank,
                    $"takeoffDistance {prm.takeoffDistance}, takeoffSpeed {prm.takeoffSpeed}, landing {prm.landingSpeed}, approach {prm.approachSpeed}, maxSpeed {prm.maxSpeed}, corner {prm.cornerSpeed}, g {prm.aircraftGLimit}, rank {prm.rankRequired}");
                if (R6Liveries)
                {   // R6 (design 9): 8 rows, 4 per faction in menu order (the default first), the exact names, none shared, each its own texture
                    var got = prm.liveries.Select(l => l.name).ToArray();
                    var facs = prm.liveries.Select(l => l.faction).ToArray();
                    var bdfF = facs.Length > 0 ? facs[0] : null; var palaF = facs.Length > 4 ? facs[4] : null;
                    var texs = prm.liveries.Select(l => { var ld = AssetDatabase.LoadAssetAtPath<LiveryData>(AssetDatabase.GUIDToAssetPath(l.assetReference.AssetGUID)); var tx = ld != null ? G(ld, "Texture") as Texture : null; return tx != null ? tx.name : "?"; }).ToArray();
                    bool ok6 = got.SequenceEqual(R6LiveryNames) && bdfF != null && palaF != null && bdfF != palaF && facs.Take(4).All(f => f == bdfF) && facs.Skip(4).All(f => f == palaF)
                        && Liveries.All(l => !l.both) && texs.Distinct().Count() == 8 && !texs.Contains("?");
                    R("liveries (R6, design 9): 8 rows, BDF Gray Camo / Matte Gray / Temperate Camo / Navy Hex then PALA Desert Splinter / Desert Digital Camo / Matte Black / Navy Splinter, none shared, 8 own textures (memory liveries-both-factions)",
                        ok6, string.Join(", ", got.Select((g, i) => $"{g} [{texs[i]}]")));
                    // the visible hook lives in the hook mount prefab (BuildTailHookObject: hook_mesh carries the FBX tailhook's materials)
                    var hookP = AssetDatabase.LoadAssetAtPath<GameObject>(Folder + "/LF40_tailhook_mount.prefab");
                    var hookR = (hookP != null ? hookP.GetComponentsInChildren<Renderer>(true) : new Renderer[0]).Concat(ac.GetComponentsInChildren<Renderer>(true).Where(r => r.name.Contains("hook")))
                        .SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name).Distinct().ToArray();
                    R("R6 hook (USER 2026-11-29): the tail hook's renderers use LF40_hook + LF40_hook_tip, nothing yellow", hookR.Contains("LF40_hook") && hookR.Contains("LF40_hook_tip") && !hookR.Any(n => n.ToLowerInvariant().Contains("yellow")),
                        string.Join(", ", hookR));
                    var words = Description.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries).Length;
                    R("R6 description: stock style, 50-75 words (GA-25X review), no AFTERBURNER / BOOST claim, names the carrier decks", words >= 50 && words <= 75 && !Description.ToUpperInvariant().Contains("AFTERBURNER") && !Description.ToUpperInvariant().Contains("BOOST") && Description.Contains("carrier"),
                        $"{words} words");
                    var sdp = prm.StatusDisplay.GetComponent<StatusDisplay>();
                    var sdl = (System.Collections.IList)G(sdp, "statusDisplays"); var fil = (List<GameObject>)G(sdp, "failureIndicators");
                    var pnames = new HashSet<string>(ac.GetComponentsInChildren<UnitPart>(true).Select(u => u.gameObject == inst ? "LF40" : u.gameObject.name));   // the root is 'LF40' in the saved prefab
                    var imgs = new List<string>(); foreach (var o in sdl) { var im = G(o, "partImage") as UnityEngine.UI.Image; imgs.Add(im != null ? im.gameObject.name : "?"); }
                    var msgs = ac.GetComponentsInChildren<TurbineEngine>(true).Select(t => G(t, "failureMessage") as string).ToArray();
                    R("R6 status display (design 10): the layout art (one sprite per UnitPart, names equal), failure indicators named after the engines' failureMessage (each one can light)",
                        imgs.Count == 24 && imgs.All(n => pnames.Contains(n)) && imgs.Distinct().Count() == imgs.Count && fil.Count == msgs.Distinct().Count() && fil.All(f => msgs.Contains(f.name)),
                        $"{imgs.Count} part images (not a UnitPart: [{string.Join(", ", imgs.Where(n => !pnames.Contains(n)))}]), indicators [{string.Join(", ", fil.Select(f => f.name))}], engine messages [{string.Join(", ", msgs)}]");
                    if (R6bFinishes)
                    {   // R6 attempt 2: no period finish seen from outside (aotake teal / cockpit green: a green cast; chrome: metallic > 0.5 and bright)
                        var fin = ac.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name).Distinct()
                            .Where(n => ModernFinishes.Keys.Any(k => n == "LF40_" + k)).ToArray();
                        var bad = new List<string>();
                        foreach (var k in ModernFinishes.Keys)
                        {
                            var m = mats.ContainsKey(k) ? mats[k] : null;
                            if (m == null) { bad.Add(k + " missing"); continue; }
                            var c = m.GetColor("_BaseColor"); var met = m.GetFloat("_Metallic");
                            float sat = Mathf.Max(c.r, Mathf.Max(c.g, c.b)) - Mathf.Min(c.r, Mathf.Min(c.g, c.b));
                            bool period = (c.g - (c.r + c.b) / 2 > 0.03f && sat > 0.04f) || (c.g - c.r > 0.10f && c.b - c.r > 0.10f) || (met > 0.5f && (c.r + c.g + c.b) / 3 > 0.5f)
                                || m.GetTexture("_BaseMap") != null;
                            if (period) bad.Add($"{k} {c} met {met}");
                        }
                        float spl = mats.ContainsKey("spinner") ? (mats["spinner"].GetColor("_BaseColor").r + mats["spinner"].GetColor("_BaseColor").g + mats["spinner"].GetColor("_BaseColor").b) / 3 : 1f;
                        R("R6 attempt 2 modern finishes: well / well_dark / interior / ck_dark / spinner are lf40_liv.MODERN (no aotake teal, no cockpit green tile, no chrome spinner) and the aircraft's renderers use all five (R6 attempt 3: was >= 4)",
                            bad.Count == 0 && spl <= 0.25f && fin.Length == ModernFinishes.Count, $"used {fin.Length}/{ModernFinishes.Count} [{string.Join(", ", fin)}]; period [{string.Join("; ", bad)}]; spinner luminance {spl:F2}");
                    }
                    R("R6 map icon: assets/ui_lf40/lf40_map_icon.png (top-view silhouette, props left out, glazing half alpha), mapIconSize 0.85, mapOrient",
                        ac.definition.mapIcon != null && File.Exists(Path.Combine(RepoUI, "lf40_map_icon.png")) && Mathf.Abs(ac.definition.mapIconSize - 0.85f) < 1e-4f && ac.definition.mapOrient,
                        ac.definition.mapIcon != null ? ac.definition.mapIcon.name : "none");
                }
                else
                {   // R1 placeholder liveries: one row per faction, none shared (design 9: R6 paints 4 per faction)
                    var got = prm.liveries.Select(l => l.name).ToArray();
                    var facs = prm.liveries.Select(l => l.faction).ToArray();
                    R("liveries (R1 placeholder): 2 rows, BDF then PALA, none shared (memory liveries-both-factions; R6: 8)", got.Length == 2 && facs[0] != facs[1] && Liveries.All(l => !l.both), string.Join(", ", got));
                }
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1): DefaultPlayerLoadout replaces loadouts[1]
                R("loadouts: DefaultPlayerLoadout (0.35 name of the old loadouts[1]) = 30 mm + hook" + (R3Pylons ? " + the Escort stores (IRM-S2 x2 inner, IRM-S2 outer); StandardLoadouts[0] Escort" : "; StandardLoadouts[0] 'Fighter'"),
                    Port035.PlayerDefault(prm) != null && Port035.W(Port035.PlayerDefault(prm)).Count(w => w != null) == (R3Pylons ? 4 : 2) && prm.StandardLoadouts.Length >= 1 && Port035.W(Port035.PlayerDefault(prm)).Count == wm.hardpointSets.Length
                    && prm.StandardLoadouts.All(sl => Port035.W(sl.loadout).Count == wm.hardpointSets.Length),
                    $"default {Port035.W(Port035.PlayerDefault(prm)).Count(w => w != null)} mounts, {prm.StandardLoadouts.Length} standard");
#else
                R("loadouts: loadouts[0] empty, loadouts[1] (read unvetted as the fallback) = 30 mm + hook" + (R3Pylons ? " + the Escort stores (IRM-S2 x2 inner, IRM-S2 outer); StandardLoadouts[0] Escort" : "; StandardLoadouts[0] 'Fighter'"),
                    prm.loadouts.Count >= 2 && prm.loadouts[1].weapons.Count(w => w != null) == (R3Pylons ? 4 : 2) && prm.StandardLoadouts.Length >= 1 && prm.loadouts.All(l => l.weapons.Count == wm.hardpointSets.Length)
                    && prm.StandardLoadouts.All(sl => sl.loadout.weapons.Count == wm.hardpointSets.Length),
                    $"{prm.loadouts.Count} loadouts, {prm.StandardLoadouts.Length} standard");
#endif
                if (OwnWeaponIcons)
                {
                    var infos = wm.hardpointSets.SelectMany(h => h.weaponOptions).Where(o => o != null && o.info != null && !o.tailHook && o.jsonKey.StartsWith("LF40_")).Select(o => o.info).Distinct().ToList();   // R3: the stock stores keep stock icons
                    var bad = infos.Where(i => i.weaponIcon == null || !i.weaponIcon.name.StartsWith("lf40_icon_") || i.weaponIcon.rect.width != 512 || i.weaponIcon.rect.height != 256).Select(i => i.name).ToList();
                    R("HUD icon on the 30 mm (512 x 256, ours, never stock; R3: drawn from our 30 mm, blender/lf40/make_weapon_icons_lf40.py)", bad.Count == 0 && infos.Count == 1,
                        string.Join(", ", infos.Select(i => $"{i.name}:{i.weaponIcon?.name}")) + (bad.Count > 0 ? " BAD " + string.Join(",", bad) : ""));
                }
                if (!AirbrakePanels1917)
                {
                    string abBad = InvisibleAirbrakeProblems(inst, InvisibleAirbrake, InvisibleAirbrakeDrag, InvisibleAirbrakeOpenSpeed, out string abDet);
                    R($"invisible airbrake (1.9.16; AirbrakePanels1917 off): one stock Airbrake on the root, drag {InvisibleAirbrakeDrag}, no transforms", abBad == "", abDet + (abBad == "" ? "" : "; WRONG: " + abBad));
                }
                else
                {   // ---- 1.9.17 airbrake panels (replace the 1.9.16 invisible-airbrake row; FD32Build 1.9.12 rows)
                    var zAbs = inst.GetComponentsInChildren<global::Airbrake>(true);
                    var zHinges = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("airbrake_") && t.name.EndsWith("_hinge")).OrderBy(t => t.name).ToList();
                    var zTrays = inst.GetComponentsInChildren<Transform>(true).Where(t => t.name == "airbrake_tray_L" || t.name == "airbrake_tray_R").ToList();
                    var zAb = zAbs.FirstOrDefault();
                    var zTr = zAb != null ? ((Transform[])G(zAb, "transforms")).ToList() : new List<Transform>();
                    var zCon = zAb != null ? (UnityEngine.Animations.AimConstraint[])G(zAb, "constraints") : null;
                    R($"1.9.17 airbrake (user: 'throttle at 0 and the air brakes do not pop out'): ONE stock Airbrake on the root, part = the root part, dragAmount {AirbrakeDrag1917}, maxAngle {AirbrakeMaxAngle1917}, openSpeed {AirbrakeOpenSpeed1917} (opens at throttle exactly 0 in {1f / AirbrakeOpenSpeed1917:F0} s, stock rule), transforms = airbrake_L_hinge + airbrake_R_hinge, no sound (as GA-25X / FD-32), constraints empty (not null), aircraft set",
                        zAbs.Length == 1 && zAb.gameObject == inst && (G(zAb, "part") as UnitPart) == inst.GetComponent<AeroPart>() && Mathf.Approximately((float)G(zAb, "dragAmount"), AirbrakeDrag1917)
                            && Mathf.Approximately((float)G(zAb, "maxAngle"), AirbrakeMaxAngle1917) && Mathf.Approximately((float)G(zAb, "openSpeed"), AirbrakeOpenSpeed1917)
                            && zTr.Count == 2 && zTr.All(t => t != null) && zTr.Select(t => t.name).OrderBy(n => n).SequenceEqual(new[] { "airbrake_L_hinge", "airbrake_R_hinge" })
                            && (G(zAb, "airbrakeSound") as AudioSource) == null && zCon != null && zCon.Length == 0 && (G(zAb, "aircraft") as Aircraft) == ac,
                        zAb == null ? $"{zAbs.Length} Airbrake components" : $"{zAbs.Length} on {zAb.name}: drag {G(zAb, "dragAmount")}, maxAngle {G(zAb, "maxAngle")}, openSpeed {G(zAb, "openSpeed")}, transforms [{string.Join(", ", zTr.Select(t => t ? t.name : "null"))}], part {(G(zAb, "part") as UnitPart)?.name}");
                    var zBad = new List<string>();
                    foreach (var zh in zHinges)
                    {
                        var zp = zh.Find(zh.name.Replace("_hinge", ""));
                        var zmr = zp ? zp.GetComponent<MeshRenderer>() : null; var zmf = zp ? zp.GetComponent<MeshFilter>() : null;
                        if (zmr == null || zmf == null || zmf.sharedMesh == null) { zBad.Add(zh.name + ": no panel mesh child"); continue; }
                        if (zmr.sharedMaterials.Length == 0 || zmr.sharedMaterials[0] != mats["paint"]) zBad.Add(zp.name + ": paint is not material 0");
                        if (!AssetDatabase.GetAssetPath(zmf.sharedMesh).StartsWith(Folder)) zBad.Add(zp.name + ": mesh not ours");
                        if (!zmr.enabled || zp.gameObject.layer != 14 || zh.gameObject.layer != 14 || !zp.gameObject.activeSelf) zBad.Add(zp.name + $": not drawn in the exterior view (enabled {zmr.enabled}, layer {zp.gameObject.layer}, active {zp.gameObject.activeSelf})");
                        var zOwn = OwningPart1917(zh);
                        if (zOwn == null || zOwn.name != "fus_rear") zBad.Add(zh.name + ": owning part " + zOwn?.name);
                        if (zh.GetComponentsInChildren<Collider>(true).Length > 0) zBad.Add(zh.name + ": collider under the hinge");
                        if (zh.GetComponentsInChildren<UnitPart>(true).Length > 0) zBad.Add(zh.name + ": UnitPart under the hinge");
                        foreach (var zc in zh.GetComponentsInChildren<Component>(true))
                            if (zc == null || !(zc is Transform || zc is MeshFilter || zc is MeshRenderer)) zBad.Add(zh.name + ": extra component " + (zc == null ? "missing script" : zc.GetType().Name));
                        if (Mathf.Abs(Vector3.Dot(zh.right, inst.transform.up)) < 0.9999f) zBad.Add(zh.name + ": hinge line (local X) not vertical");
                        if (Vector3.Dot(zh.up, inst.transform.right) * Mathf.Sign(inst.transform.InverseTransformPoint(zh.position).x) < 0.99f) zBad.Add(zh.name + ": local Y does not point outboard");
                        if (zOwn != null && !((IList)G(G(zOwn, "damageMaterial"), "renderers")).Cast<Object>().Contains(zmr)) zBad.Add(zp.name + ": not in fus_rear's livery / damage renderer list");
                        // seen from outside: the paint triangles face away from the centre line (back faces are culled in the game)
                        var zm = zmf.sharedMesh; var zv = zm.vertices; var zt0 = zm.GetTriangles(0); int zIn = 0;
                        for (int i = 0; i + 2 < zt0.Length; i += 3)
                        {
                            Vector3 a = inst.transform.InverseTransformPoint(zp.TransformPoint(zv[zt0[i]])), b = inst.transform.InverseTransformPoint(zp.TransformPoint(zv[zt0[i + 1]])), c = inst.transform.InverseTransformPoint(zp.TransformPoint(zv[zt0[i + 2]]));
                            if (Vector3.Cross(b - a, c - a).x * Mathf.Sign(a.x) <= 0f) zIn++;   // Unity winding is clockwise = front: the left-handed cross product points out of the front face
                        }
                        if (zIn > 0) zBad.Add($"{zp.name}: {zIn} of {zt0.Length / 3} paint triangles face inboard");
                    }
                    foreach (var zt in zTrays)
                    {
                        if (zt.GetComponentsInChildren<Collider>(true).Length > 0) zBad.Add(zt.name + ": collider");
                        if (zt.GetComponentsInChildren<MeshRenderer>(true).Any(r => r.sharedMaterials.Contains(mats["paint"]))) zBad.Add(zt.name + ": paint on the well");
                        var zOwnT = OwningPart1917(zt);
                        if (zOwnT == null || zOwnT.name != "fus_rear" || zt.parent != zOwnT.transform) zBad.Add(zt.name + ": not a direct child of fus_rear");
                    }
                    R("1.9.17 airbrake panels visible from outside: two hinges under fus_rear, hinge line (local X) vertical, local Y outboard; each with one panel mesh child (our mesh, paint = material 0 facing outboard, in fus_rear's livery list, renderer on, exterior layer 14), only Transform / MeshFilter / MeshRenderer under a hinge, no collider, no part; two fixed wells under fus_rear without paint or collider",
                        zHinges.Count == 2 && zTrays.Count == 2 && zBad.Count == 0, zBad.Count == 0 ? string.Join(", ", zHinges.Select(t => t.name).Concat(zTrays.Select(t => t.name))) : string.Join("; ", zBad.Take(8)));
                    {
                        var zfr = P("fus_rear"); var zmc = zfr != null ? zfr.GetComponents<MeshCollider>().FirstOrDefault(c => !c.isTrigger) : null; var zfmr = zfr != null ? zfr.GetComponent<MeshFilter>() : null;
                        var zcb = zmc != null && zmc.sharedMesh != null ? zmc.sharedMesh.bounds : new Bounds(); var zmb = zfmr != null && zfmr.sharedMesh != null ? zfmr.sharedMesh.bounds : new Bounds();
                        R("1.9.17 airbrake panels leave fus_rear alone: its collider bounds lie inside its own mesh bounds (the panels stand 4 mm proud and open 0.43 m outward: they are not in the hull)",
                            zmc != null && zfmr != null && zcb.min.x >= zmb.min.x - 0.002f && zcb.max.x <= zmb.max.x + 0.002f && zcb.min.z >= zmb.min.z - 0.002f && zcb.max.z <= zmb.max.z + 0.002f,
                            zmc != null ? $"collider x {zcb.min.x:F3}..{zcb.max.x:F3}, mesh x {zmb.min.x:F3}..{zmb.max.x:F3}" : "no collider");
                    }
                    var zGain = zHinges.Select(zh => AirbrakeOpenGain1917(zh, inst.transform, AirbrakeMaxAngle1917)).ToList();
                    R($"1.9.17 airbrake panels open: the stock rotation (+{AirbrakeMaxAngle1917} deg about the hinge's local X) moves each free edge outward by >= {AirbrakeMinEdgeOut1917} m, left = right",
                        zGain.Count == 2 && zGain.All(g => g >= AirbrakeMinEdgeOut1917) && Mathf.Abs(zGain[0] - zGain[1]) < 0.01f, string.Join(" / ", zGain.Select(g => g.ToString("F3") + " m")));
                    {   // paint texels: every panel paint vertex takes the atlas texel of the fus_rear skin point 3-5 mm under it
                        var zfm = P("fus_rear").GetComponent<MeshFilter>(); var zsm = zfm.sharedMesh;
                        var zsv = zsm.vertices.Select(v => zfm.transform.TransformPoint(v)).ToArray(); var zsu = zsm.uv; var zst = zsm.GetTriangles(0);
                        int zn = 0, zmiss = 0; float zdMin = float.MaxValue, zdMax = 0f;
                        foreach (var zh in zHinges)
                        {
                            var zp = zh.Find(zh.name.Replace("_hinge", "")); if (zp == null) continue;
                            var zpm = zp.GetComponent<MeshFilter>().sharedMesh; var zpu = zpm.uv; var zpv = zpm.vertices;
                            foreach (var zi in zpm.GetTriangles(0).Distinct())
                            {
                                zn++; var zu = zpu[zi]; var zw = zp.TransformPoint(zpv[zi]); float best = float.MaxValue;
                                for (int k = 0; k < zst.Length; k += 3)
                                {
                                    Vector2 a = zsu[zst[k]], b = zsu[zst[k + 1]], c = zsu[zst[k + 2]];
                                    float den = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y); if (Mathf.Abs(den) < 1e-12f) continue;
                                    float l0 = ((b.y - c.y) * (zu.x - c.x) + (c.x - b.x) * (zu.y - c.y)) / den, l1 = ((c.y - a.y) * (zu.x - c.x) + (a.x - c.x) * (zu.y - c.y)) / den, l2 = 1f - l0 - l1;
                                    if (l0 < -0.02f || l1 < -0.02f || l2 < -0.02f) continue;
                                    best = Mathf.Min(best, Vector3.Distance(zw, l0 * zsv[zst[k]] + l1 * zsv[zst[k + 1]] + l2 * zsv[zst[k + 2]]));
                                }
                                if (best == float.MaxValue) { zmiss++; continue; }
                                zdMin = Mathf.Min(zdMin, best); zdMax = Mathf.Max(zdMax, best);
                            }
                        }
                        R("1.9.17 airbrake panels carry the livery: every panel paint vertex has the atlas UV0 of the fus_rear skin point 3-5 mm under it (same texels as the skin beneath on every livery; the atlas is not re-packed, the guard row above is checked without the panels)",
                            zn > 0 && zmiss == 0 && zdMin >= 0.003f && zdMax <= 0.005f, $"{zn} paint vertices, {zmiss} with a UV outside fus_rear's paint triangles, skin point {zdMin * 1000f:F2}..{zdMax * 1000f:F2} mm away");
                    }
                    {   // the opening sweep: panels clear of every other renderer of the aircraft (bounds in the aircraft frame) except fus_rear and the wells
                        Bounds zB(MeshFilter m) { var vs = m.sharedMesh.vertices; var bb = new Bounds(inst.transform.InverseTransformPoint(m.transform.TransformPoint(vs[0])), Vector3.zero); foreach (var v in vs) bb.Encapsulate(inst.transform.InverseTransformPoint(m.transform.TransformPoint(v))); return bb; }
                        var zOther = inst.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null && m.gameObject.layer != 3 && !m.name.StartsWith("airbrake_") && (m.name.StartsWith("stab_") || m.name.StartsWith("elevator_") || m.name.StartsWith("slimelight_") || m.name == "fin" || m.name.StartsWith("rudder") || m.name.StartsWith("fus_tail") || m.name.StartsWith("tailhook"))).Select(m => (m.name, zB(m))).ToList();
                        var zKeep = zHinges.Select(t => t.localRotation).ToList(); var zHit = new List<string>();
                        try
                        {
                            for (int zdeg = 0; zdeg <= (int)AirbrakeMaxAngle1917; zdeg += 5)
                            {
                                for (int zi = 0; zi < zHinges.Count; zi++) { zHinges[zi].localRotation = zKeep[zi]; zHinges[zi].Rotate(new Vector3(zdeg, 0f, 0f), Space.Self); }
                                foreach (var zh in zHinges) foreach (var zmf in zh.GetComponentsInChildren<MeshFilter>(true))
                                {
                                    var zb = zB(zmf);
                                    foreach (var (zon, zob) in zOther) if (zb.Intersects(zob) && !zon.StartsWith("fus_tail")) zHit.Add($"{zmf.name} x {zon} at {zdeg} deg");
                                }
                            }
                        }
                        finally { for (int zi = 0; zi < zHinges.Count; zi++) zHinges[zi].localRotation = zKeep[zi]; }
                        R("1.9.17 airbrake panels clear of the tailplane, elevators, fin, rudder, hook and the gear-down strips, shut and at every 5 deg of the opening (bounds in the aircraft frame; the Blender check sweeps the real meshes)",
                            zOther.Count > 0 && zHit.Count == 0, zHit.Count == 0 ? $"{zOther.Count} objects swept" : string.Join("; ", zHit.Take(4)));
                    }
                }
                // R4: the stock kit (memory kitbash-stock-parts) is referenced, not copied: only the fighter1_joystick / fighter1_throttle / ejectionSeat PLACEHOLDER meshes
                var stockKit = new HashSet<string> { "fighter1_joystick_PLACEHOLDER", "fighter1_throttle_PLACEHOLDER", "ejectionSeat_PLACEHOLDER" };
                var kitUsed = inst.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null && R4Cockpit && (stockKit.Contains(m.sharedMesh.name) || stockKit.Contains(System.IO.Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(m.sharedMesh))))).Select(m => m.name).ToList();
                var stockMesh = inst.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh != null && !AssetDatabase.GetAssetPath(m.sharedMesh).StartsWith(Folder) && !(R4Cockpit && (stockKit.Contains(m.sharedMesh.name) || stockKit.Contains(System.IO.Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(m.sharedMesh)))))).Select(m => m.name).ToList();
                R(R4Cockpit ? "every mesh is ours (mesh bank in the mod folder) except the R4 stock kit (FS-12 stick / throttle, stock ejection seat)" : "every mesh is ours (mesh bank in the mod folder)", stockMesh.Count == 0,
                    string.Join(", ", stockMesh.Take(6)) + (R4Cockpit ? $" | stock kit on {string.Join(", ", kitUsed)}" : ""));
                {
                    var bad = new List<string>();
                    foreach (var o in inst.GetComponentsInChildren<Component>(true).Where(c => c != null))
                    {
                        var so = new SerializedObject(o); var it = so.GetIterator();
                        while (it.NextVisible(true)) if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue != null)
                            { var p = AssetDatabase.GetAssetPath(it.objectReferenceValue); if (p.ToLowerInvariant().Contains("/refs/") || p.ToLowerInvariant().Contains("/a6m2/")) bad.Add(p); }
                    }
                    R("no reference into nuclearoption-ref\\refs nor into the A6M2's mod folder anywhere in the prefab (own textures / materials / meshes)", bad.Count == 0, bad.Count == 0 ? "none" : string.Join(", ", bad.Distinct().Take(5)));
                }
                var def = (AircraftDefinition)ac.definition;
                {   // R5 technical review 1 (2026-11-29): definition mass = root rigidbody mass = the sum over every UnitPart (the game's own sum,
                    // Unit.GetPrefabMass, Unit.cs:638-647), so the TurbineSubParts ON build (2 x 90 kg in plain UnitParts) cannot drift from it again
                    var ups = inst.GetComponentsInChildren<UnitPart>(true);
                    float upSum = ups.Sum(u => u.mass), plain = ups.Where(u => !(u is AeroPart)).Sum(u => u.mass), rbm = inst.GetComponent<Rigidbody>().mass;
                    R("R5 definition mass = root rigidbody mass = sum over every UnitPart (Unit.GetPrefabMass; turbine sub-parts counted when TurbineSubParts is ON)",
                        Mathf.Abs(((UnitDefinition)def).mass - upSum) < 0.5f && Mathf.Abs(rbm - upSum) < 0.5f,
                        $"definition {((UnitDefinition)def).mass:F1} kg, rigidbody {rbm:F1} kg, UnitParts {upSum:F1} kg (plain UnitParts {plain:F1} kg, {ups.Count(u => !(u is AeroPart))})");
                }
                R($"definition: LF40 / 'LF-40 Zero' / LF-40, 12.0 x 9.30 m, value {Value}, radarSize {RadarSize}, spawn offset = level wheel contact + 0.03, rest rotation = 3-point attitude",
                    def.jsonKey == JsonKey && def.unitName == DisplayName && def.code == "LF-40" && Mathf.Abs(def.width - 12f) < 0.01f && Mathf.Abs(def.length - 9.30f) < 0.01f && Mathf.Abs(def.value - Value) < 1e-4f && Mathf.Abs(def.radarSize - RadarSize) < 1e-4f
                    && Mathf.Abs(def.spawnOffset.y - ((float)contract["level_wheel_contact_height"] + SpawnLift)) < 0.001f && Mathf.Abs(def.restRotation.x + (float)contract["three_point_deg"]) < 0.01f
                    && def.aircraftInfo.maxWeight == MaxWeight && def.description == Description,
                    $"spawnOffset {def.spawnOffset.ToString("F3")}, restRotation {def.restRotation.ToString("F2")}, mass {((UnitDefinition)def).mass}, value {def.value}, rcs {def.radarSize}");
                {
                    var rud = aps.FirstOrDefault(p => p.name == "rudder");
                    var ls = LiftSpawn1911.Check(inst.transform, rud != null ? rud.transform : null, def.spawnOffset, def.restRotation);
                    R($"carrier-lift spawn: rudder aft end >= {LiftSpawn1911.MinMargin} m ahead of the stock lift backstops (Annex / Hyperion hangar_R1)", ls.Item1, ls.Item2);
                }
                var op = AssetDatabase.LoadAssetAtPath<Blueprinter.OpAddAircraftToHangars>(Folder + "/OpAddAircraftToHangars.asset");
                R("hangar list without SmallCarrier1: medium hangar, revetment, shelter, Annex R1-R3 + M, Hyperion R1-R3 (10 names; design 8)", op != null && op.hangars.Sum(h => h.hangarNames.Count) == 10
                    && op.hangars.All(h => h.hangarUnitJsonKey != "SmallCarrier1"),
                    op != null ? string.Join("; ", op.hangars.Select(h => h.hangarUnitJsonKey + ":" + string.Join(",", h.hangarNames))) : "missing");
                {
                    var so = new SerializedObject(inst.GetComponentInChildren<ControlsFilter>(true));
                    float Fv(string n) => so.FindProperty("flyByWire." + n).floatValue;
                    R($"FBW: g {FbwG}, corner {FbwCorner}, alpha limiter {AlphaLimiter}, maxRollSpeed {FbwRollSpeed}, maxRollAngularVel {FbwRollAngVel}, rollTightness {FbwRollTight}, takeoff {FbwTakeoffSpeed}",
                        Mathf.Abs(Fv("gLimitPositive") - FbwG) < 0.01f && Mathf.Abs(Fv("cornerSpeed") - FbwCorner) < 0.01f && Mathf.Abs(Fv("alphaLimiter") - AlphaLimiter) < 0.01f && Mathf.Abs(Fv("maxRollSpeed") - FbwRollSpeed) < 0.001f
                        && Mathf.Abs(Fv("maxRollAngularVel") - FbwRollAngVel) < 0.001f && Mathf.Abs(Fv("rollTightness") - FbwRollTight) < 0.001f && Mathf.Abs(Fv("takeoffSpeed") - FbwTakeoffSpeed) < 0.01f,
                        $"g {Fv("gLimitPositive")} corner {Fv("cornerSpeed")} alpha {Fv("alphaLimiter")} roll {Fv("maxRollAngularVel")} / {Fv("maxRollSpeed")} / {Fv("rollTightness")} takeoff {Fv("takeoffSpeed")}");
                }
                if (SlidingHood)
                {   // R1 placeholder: the A6M2 hood and its 0.50 m slide (R4: the new canopy, slide 0.225 m, design 0.1 #7)
                    var cans = (Canopy[])G(ac, "canopies");
                    var cn = cans != null && cans.Length == 1 ? cans[0] : null;
                    string det = "no canopy"; bool ok = false;
                    if (cn != null)
                    {
                        var hgs = (Array)G(cn, "canopyHinges");
                        var hg = hgs.Length == 1 ? (Transform)G(hgs.GetValue(0), "transform") : null;
                        float ang = hgs.Length == 1 ? (float)G(hgs.GetValue(0), "hingeAngle") : 0f;
                        var hoodR = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "canopy_hood")?.GetComponent<MeshRenderer>();
                        if (hg != null && hoodR != null)
                        {
                            var c0 = hoodR.bounds.center; var save = hg.localEulerAngles;
                            hg.localEulerAngles = Vector3.right * ang; var c1 = hoodR.bounds.center; hg.localEulerAngles = save;
                            float aft = c0.z - c1.z, drop = c0.y - c1.y;
                            ok = aft > HoodSlide - 0.05f && aft < HoodSlide + 0.05f && Mathf.Abs(drop) < 0.03f && cn.ejectionTransform != null && cn.attachedPart != null && cn.ejectionCollider != null && !cn.ejectionCollider.enabled
                                 && cn.transform == cn.ejectionTransform;
                            det = $"open: {aft * 1000:F0} mm aft, {drop * 1000:F0} mm down; eject frame {cn.ejectionTransform.name}";
                        }
                    }
                    R(R4Canopy ? $"R4 sliding hood (the new canopy, {HoodSlide} m on the hinge arc) = stock Canopy on the ejection transform, jettisoned before the ejection" : $"sliding hood (R1 placeholder = the A6M2 hood, {HoodSlide} m) = stock Canopy on the ejection transform, jettisoned before the bail-out", ok, det);
                }
                {
                    var stabs = aps.Where(p => p.name.StartsWith("stab_")).ToList(); var elevs = aps.Where(p => p.name.StartsWith("elevator_")).ToList();
                    var hlds = inst.GetComponentsInChildren<HighLiftDevice>(true);
                    bool ok = stabs.Count == 2 && elevs.Count == 2 && stabs.All(p => Mathf.Abs((float)G(p, "wingArea") - StabArea) < 1e-4f) && elevs.All(p => Mathf.Abs((float)G(p, "wingArea") - ElevArea) < 1e-4f)
                        && hlds.Length == 2 && hlds.All(h => Mathf.Abs((float)G(h, "speedDeployed") - FlapSpeedDeployed) < 1e-4f && Mathf.Abs((float)G(h, "speedRetracted") - FlapSpeedRetracted) < 1e-4f);
                    R($"tail areas (the A6M2 r4b values): stab {StabArea} / elevator {ElevArea} m^2 per side, flaps full below {FlapSpeedDeployed} m/s TAS, up above {FlapSpeedRetracted}", ok, "");
                }
                {
                    var det = new List<string>(); bool ok = true;
                    var tg = inst.GetComponentsInChildren<LandingGear>(true).FirstOrDefault(g => !g.name.EndsWith(GripGear.Suffix) && IsTailW(g));
                    if (tg != null)
                    {
                        ok &= Mathf.Approximately((float)G(tg, "springRate"), GearTailK) && Mathf.Approximately((float)G(tg, "dampingRate"), GearTailC)
                            && Mathf.Approximately((float)G(tg, "maxCompression"), GearTailMaxComp) && Mathf.Approximately((float)G(tg, "contactArea"), GearTailContactArea);
                        det.Add($"tail k {G(tg, "springRate")} c {G(tg, "dampingRate")} break {G(tg, "maxCompression")}");
                    }
                    else { ok = false; det.Add("no tail wheel"); }
                    var els = inst.GetComponentsInChildren<ControlSurface>(true).Where(c => c.name.StartsWith("elevator_")).ToList();
                    ok &= els.Count == 2 && els.All(c => Mathf.Abs(Mathf.Abs((float)G(c, "pitchRange")) - ElevatorThrow) < 0.01f);
                    var tanks = inst.GetComponentsInChildren<FuelTank>(true);
                    ok &= tanks.Length == 3 && Mathf.Abs(tanks.Sum(t => (float)G(t, "fuelCapacity")) - FuelKg) < 0.1f;
                    det.Add($"elevator throw {string.Join("/", els.Select(c => G(c, "pitchRange")))}, fuel {tanks.Sum(t => (float)G(t, "fuelCapacity"))} kg in {tanks.Length} tanks");
                    R($"ground / fuel: tail wheel {GearTailK}/{GearTailC}/{GearTailMaxComp} (the A6M2 150000 / 9000 x {GearSpringScale:F3} for 3,900 kg; break = the A6M2's), elevator {ElevatorThrow} deg, fuel {FuelKg} kg (700 L) in root + 2 wet wings", ok, string.Join("; ", det));
                }
                {   // A6M2 r8 rows that still apply to the R1 model (cockpit / canopy placeholders, tanks, fold)
                    var allT8 = inst.GetComponentsInChildren<Transform>(true);
                    var ckR = (Renderer[])G(ac, "cockpitRenderers"); var exR = (Renderer[])G(ac, "exteriorRenderers");
                    Renderer RT(string n) => allT8.FirstOrDefault(t => t.name == n)?.GetComponent<MeshRenderer>();
                    var ckf = RT("ckcanopy_fixed"); var ckh = RT("ckcanopy_hood");
                    var hoodT = allT8.FirstOrDefault(t => t.name == "canopy_hood");
                    bool canOk = !R8CockpitCanopy || (ckf != null && ckh != null && hoodT != null && ckR.Contains(ckf) && ckR.Contains(ckh) && !ckf.enabled && !ckh.enabled
                        && ckf.gameObject.layer == 3 && ckh.gameObject.layer == 3 && ckh.transform.IsChildOf(hoodT)
                        && new[] { "canopy_windscreen", "canopy_hood", "canopy_rear" }.All(n => exR.Contains(RT(n)))
                        && ckR.All(r => r.sharedMaterials.All(m => m != mats["glass_int"] && m != mats["glass"])));
                    R("cockpit view (A6M2 pattern): exterior canopy in exteriorRenderers, ckcanopy_fixed / ckcanopy_hood on layer 3 in cockpitRenderers, every cockpit-layer glass the faint LF40_glass_ck", canOk,
                        $"ck fixed {ckf != null}, ck hood {ckh != null}, cockpit renderers {ckR.Length}, exterior renderers {exR.Length}");
                    var eyeT = allT8.FirstOrDefault(t => t.name == "cockpit_eye"); var stickT = allT8.FirstOrDefault(t => t.name == "cockpit_stick");
                    R(R4Cockpit ? "centreline: eye on x = 0 (+-5 mm); R4 side stick in the right console well (x +0.335 +-0.01, lf40_cockpit stick well 0.28..0.39)" : "centreline: eye and stick pivot on x = 0 (+-5 mm)", eyeT != null && stickT != null && Mathf.Abs(eyeT.position.x - x0) < 0.005f && (R4Cockpit ? Mathf.Abs(stickT.position.x - x0 - 0.335f) < 0.01f : Mathf.Abs(stickT.position.x - x0) < 0.005f),
                        $"eye x {(eyeT != null ? eyeT.position.x - x0 : 99):F3}, stick x {(stickT != null ? stickT.position.x - x0 : 99):F3}");
                    var tk = mats.TryGetValue("tank", out var tk_) ? tk_ : null;
                    var tkUsers = allT8.Select(t => t.GetComponent<MeshRenderer>()).Where(r => r != null && tk != null && r.sharedMaterials.Contains(tk)).Select(r => r.name).Distinct().OrderBy(n => n).ToList();
                    R("tanks on LF40_tank (plain metal) in fus_center, fus_engine and both wing_inner (A6M2 r8o rule)", tk != null && tk.name == "LF40_tank" && !B25HTools.StockStructure.IsStructMat(tk)
                        && new[] { "fus_center", "fus_engine", "wing_inner_L", "wing_inner_R" }.All(n => tkUsers.Contains(n)), $"[{string.Join(", ", tkUsers)}]");
                    string mtxt = File.ReadAllText(Path.Combine(RepoTextures, "lf40_atlas_manifest.json"));
                    var mj = Newtonsoft.Json.Linq.JObject.Parse(mtxt);
                    string ah = (string)mj["atlas_hash"]; var bad9 = new List<string>(); int n9 = 0;
                    using (var sha = System.Security.Cryptography.SHA256.Create())
                        foreach (var kv in (Newtonsoft.Json.Linq.JObject)mj["textures"])
                        {
                            var f9 = Path.Combine(RepoTextures, kv.Key); n9++;
                            string h9 = File.Exists(f9) ? BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(f9))).Replace("-", "").ToLowerInvariant().Substring(0, 12) : "missing";
                            if (h9 != (string)kv.Value["sha"] || (string)kv.Value["atlas"] != ah) bad9.Add(kv.Key);
                        }
                    R("liveries: every LF-40 livery / skin texture is the file the atlas manifest names, all on one atlas (R1: 2 placeholders + the default skin; R6: 8 liveries + 6 skin maps)",
                        n9 >= (R6Liveries ? 14 : 3) && bad9.Count == 0 && !string.IsNullOrEmpty(ah), $"atlas {ah}, {n9} textures, mismatched [{string.Join(", ", bad9)}]");
                    bool wf = true; var wdet = new List<string>();
                    foreach (var sd in new[] { "L", "R" })
                    {
                        var h = allT8.FirstOrDefault(t => t.name == $"wing_fold_{sd}_hinge"); var v = allT8.FirstOrDefault(t => t.name == $"wing_fold_{sd}_vis");
                        var vr = v != null ? v.GetComponent<MeshRenderer>() : null;
                        if (h == null || vr == null) { wf = false; wdet.Add($"{sd}: rig missing"); continue; }
                        var c0 = vr.bounds.center; var save = h.localRotation;
                        h.localRotation = save * Quaternion.AngleAxis(WingFoldDeg, Vector3.right); var c1 = vr.bounds.center; h.localRotation = save;
                        float rise = c1.y - c0.y, inb = Mathf.Abs(c0.x - x0) - Mathf.Abs(c1.x - x0);
                        bool ok = rise > 0.15f && inb > 0.15f && h.parent.name == $"wing_fold_{sd}" && h.parent.GetComponent<MeshRenderer>() == null && h.parent.GetComponent<MeshCollider>() != null;
                        wf &= ok; wdet.Add($"{sd}: +{WingFoldDeg} deg lifts the tip {rise:F2} m, inboard {inb:F2} m");
                    }
                    R("folding tips (A6M2WingFold keyed LF40, design 12): wing_fold_L/R render under a hinge on the fold line; the part keeps its collider / joints", !R8WingFold || wf, string.Join("; ", wdet));
                    R("no radio mast (design 3.5): no 'aerial' object", !allT8.Any(t => t.name.StartsWith("aerial")), "");
                }
                {   // R7b (first game test: the r6c install folder carried the release plugin): the DLL FamilyBuild.Pack will copy must hold the LF-40 keys.
                    // 1.9.16: released; a release build copies FamilyBuild.InstrumentsDll (the 1.9.16 release DLL, LF-40 keys in it), a dev build its dev DLL.
                    var dllF = (string)typeof(FamilyBuild).GetProperty("DevInstrumentsDll", BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
                    var dllP = FamilyBuild.DevPackEnabled && File.Exists(dllF) ? dllF : FamilyBuild.InstrumentsDll;
                    var dllB = File.Exists(dllP) ? File.ReadAllBytes(dllP) : new byte[0]; var dllK = Encoding.Unicode.GetBytes("LF40");
                    bool dllOk = Enumerable.Range(0, Math.Max(0, dllB.Length - dllK.Length + 1)).Any(i => !dllK.Where((x, k) => dllB[i + k] != x).Any());
                    R("plugin: the DLL this build will put in the install folder carries the LF-40 keys (release: FamilyBuild.InstrumentsDll 1.9.16; dev: HP_DEV_DLL)", dllOk, dllP);
                }
                R("released 1.9.16: the LF-40 is not ship-gated (FamilyBuild.ShipGated has no LF40 entry; every pack builds it)",
                    !FamilyBuild.ShipGated.Any(ga => ga.Key.StartsWith("LF40")), $"gated: {FamilyBuild.ShipGated.Length}; dev {FamilyBuild.DevPackEnabled}");
#if GAME035   // 2026-12-18 game 0.35 port (docs/game035_port_plan.md 3.1-3.8): the 0.35 rows (0.35 builds only; the 0.34.6 row count is unchanged)
                foreach (var r in Port035.Rows(inst, prm, new Port035.Expect { key = "LF40", bankLimit = 180f, audioDonor = "CAS1", jointMax = 19,
                    defaultLoadoutKeys = wm.hardpointSets.Select(s => s.name == "30mm Cannons" ? "LF40_ammo_30" : s.name == "Tail Hook" ? "LF40_tailhook"
                        : R3Pylons && s.name == "Inner Pylons" ? Mount("AAM3_double").jsonKey : R3Pylons && s.name == "Outer Pylons" ? Mount("AAM3_single").jsonKey : "-").ToArray() }))
                    R(r.name, r.ok, r.detail);
                foreach (var r in Port035.WeaponRows("LF40", new[] { "LF40_tailhook_mount", "LF40_no6_bomb", "LF40_no6_x1", "LF40_tokko_charge_bomb", "LF40_tokko_x1" }
                    .Select(n => AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}/{n}.prefab")))) R(r.name, r.ok, r.detail);
#endif
            }
            finally { Object.DestroyImmediate(inst); }
            bool all = rows.All(r => r.ok);
            foreach (var r in rows) L($"CHECK {(r.ok ? "PASS" : "FAIL")} {r.name}: {r.detail}");
            lastCheck = $"{rows.Count(r => r.ok)}/{rows.Count}";
            L($"CHECK {(all ? "ALL PASS" : "FAILED")} ({lastCheck})");
            return all;
        }

        static string InvisibleAirbrakeProblems(GameObject inst, bool on, float drag, float openSpeed, out string detail)
        {
            var abs = inst.GetComponentsInChildren<global::Airbrake>(true);
            detail = $"{abs.Length} Airbrake component(s)";
            if (!on) return abs.Length == 0 ? "" : "flag off but an Airbrake is present";
            if (abs.Length != 1) return "expected exactly one Airbrake";
            var ab = abs[0]; var bad = new List<string>();
            var tr = G(ab, "transforms") as Transform[]; var part = G(ab, "part") as UnitPart;
            detail = $"on {ab.name}, part {(part != null ? part.name : "null")}, dragAmount {G(ab, "dragAmount")}, transforms {(tr == null ? "null" : tr.Length.ToString())}";
            if (ab.gameObject != inst) bad.Add("not on the root object");
            if (part != inst.GetComponent<AeroPart>()) bad.Add("part is not the root part");
            if (!Mathf.Approximately((float)G(ab, "dragAmount"), drag)) bad.Add("dragAmount");
            if (tr == null || tr.Length != 0) bad.Add("transforms");
            if (G(ab, "constraints") == null) bad.Add("constraints null");
            return string.Join(", ", bad);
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

        // ------------------------------------------------------------------ from B25HBuild.cs: materials + meshes
        static Material Tiled(Material m, string b, string n = null)
        {
            m.SetTexture("_BaseMap", tex[b]); m.SetTexture("_MainTex", tex[b]);
            if (n != null) { m.SetTexture("_BumpMap", tex[n]); m.EnableKeyword("_NORMALMAP"); }
            return m;
        }

        // r8o round 2: effective albedo luminance of a lit material = mean of its base-map PNG (read from the source file, sRGB) x _BaseColor
        static float EffLuma(Material m)
        {
            if (m == null) return -1f;
            Color c = m.HasProperty("_BaseColor") ? m.GetColor("_BaseColor") : Color.white;
            var t = m.HasProperty("_BaseMap") ? m.GetTexture("_BaseMap") : null;
            Color mean = Color.white;
            if (t != null)
            {
                string tn = t.name;                                  // a6m2_tile_<tile>_b -> own A6M2 tile or our Nimrod tile (ImportTextures)
                string src = tn.StartsWith("lf40_") ? Path.Combine(RepoTexturesA6M2, "a6m2_" + tn.Substring(5) + ".png") : Path.Combine(RepoTextures, tn + ".png");   // LF-40 R1: A6M2 tiles (read only)
                if (!File.Exists(src) && tn.StartsWith("lf40_tile_")) src = Path.Combine(RepoTilesNimrod, "nimrod_tile_" + tn.Substring(10) + ".png");
                if (!File.Exists(src)) return -1f;
                var tx = new Texture2D(2, 2);
                ImageConversion.LoadImage(tx, File.ReadAllBytes(src));
                var px = tx.GetPixels32(); double r = 0, g = 0, b = 0;
                foreach (var p in px) { r += p.r; g += p.g; b += p.b; }
                mean = new Color((float)(r / px.Length / 255.0), (float)(g / px.Length / 255.0), (float)(b / px.Length / 255.0));
                Object.DestroyImmediate(tx);
            }
            return 0.2126f * mean.r * c.r + 0.7152f * mean.g * c.g + 0.0722f * mean.b * c.b;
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

        // =================================================================== meshes
        static Mesh CopyMesh(Mesh src, string name, string[] matNames, out string[] orderedNames)
        {
            var m = Object.Instantiate(src);
            m.name = name;
            orderedNames = matNames;
            int paintIdx = Array.IndexOf(matNames, "paint");
            if (paintIdx > 0)
            {
                // The game applies liveries to material[0] of each part renderer: move the paint submesh first.
                var order = new List<int> { paintIdx };
                order.AddRange(Enumerable.Range(0, matNames.Length).Where(i => i != paintIdx));
                var subs = order.Select(i => src.GetIndices(i)).ToArray();
                var topo = order.Select(i => src.GetTopology(i)).ToArray();
                m.subMeshCount = subs.Length;
                for (int i = 0; i < subs.Length; i++) m.SetIndices(subs[i], topo[i], i);
                orderedNames = order.Select(i => matNames[i]).ToArray();
            }
            // URP Lit samples UV0; our tiling textures are laid out on UV1 ('detail'). Vertices not used by the paint
            // submesh get UV0 = UV1 (paint keeps the livery atlas on UV0).
            var uv1 = new List<Vector2>(); m.GetUVs(1, uv1);
            if (uv1.Count == m.vertexCount)
            {
                var uv0 = new List<Vector2>(); m.GetUVs(0, uv0);
                var paintV = new HashSet<int>();
                int pi = Array.IndexOf(orderedNames, "paint"), gi = Array.IndexOf(orderedNames, "gauges"), gl = Array.IndexOf(orderedNames, "glass"), sc = Array.IndexOf(orderedNames, "screen");
                if (pi >= 0) foreach (var i in m.GetIndices(pi)) paintV.Add(i);
                if (gi >= 0) foreach (var i in m.GetIndices(gi)) paintV.Add(i);   // gauges use their own 0-1 cells on UV0
                if (gl >= 0) foreach (var i in m.GetIndices(gl)) paintV.Add(i);
                if (sc >= 0) foreach (var i in m.GetIndices(sc)) paintV.Add(i);   // MFD quads keep their 0-1 screen UVs
                for (int k = 0; k < orderedNames.Length; k++)                    // 2026-11-01 cockpit art atlas + fal props keep their own UVs
                    if (orderedNames[k] == "bk_art" || orderedNames[k] == "ck_art" || orderedNames[k].StartsWith("pr_") || (PropTipStripes && orderedNames[k] == "prop")) foreach (var i in m.GetIndices(k)) paintV.Add(i);
                if (uv0.Count == m.vertexCount)
                {
                    for (int i = 0; i < uv0.Count; i++) if (!paintV.Contains(i)) uv0[i] = uv1[i];
                    m.SetUVs(0, uv0);
                }
                // 1.8.3: stock aircraft_structure tints by vertex colour (stock exterior structure submeshes: 92/92/92, smallFighter1 fuselage /
                // intake); stock texel scale ~1.2-2 m per UV unit, our detail UV is 2 m per unit -> x 1.25 (GA-25X 0.3.1 cabin precedent)
                int ks = Array.IndexOf(orderedNames, "structure");
                if (StockStructure && ks >= 0 && uv0.Count == m.vertexCount)
                {
                    var cols = Enumerable.Repeat(new Color32(255, 255, 255, 255), m.vertexCount).ToArray();
                    foreach (var i in new HashSet<int>(m.GetIndices(ks))) { cols[i] = new Color32(92, 92, 92, 255); if (!paintV.Contains(i)) uv0[i] = uv1[i] * 1.25f; }
                    m.colors32 = cols; m.SetUVs(0, uv0);
                }
            }
            // r8c cockpit atlas: triangles of the cockpit materials whose UV2 ('ckatlas') lies in the atlas move to one submesh drawn with
            // A6M2_ckatlas, with UV0 = UV2 on their vertices (FBX import splits the vertices there: UV2 differs from the faces outside, (-1, -1))
            var uv2 = new List<Vector2>(); m.GetUVs(2, uv2);
            if (R8cCockpitAtlas && uv2.Count == m.vertexCount)
            {
                var uv0b = new List<Vector2>(); m.GetUVs(0, uv0b);
                var atlasTris = new List<int>();
                var subs = new List<int[]>(); var names = new List<string>();
                for (int k = 0; k < orderedNames.Length; k++)
                {
                    var tri = m.GetTriangles(k);
                    if (Array.IndexOf(CkAtlasMats, orderedNames[k]) < 0) { subs.Add(tri); names.Add(orderedNames[k]); continue; }
                    var keep = new List<int>();
                    for (int i = 0; i < tri.Length; i += 3)
                    {
                        bool inA = uv2[tri[i]].x >= 0f && uv2[tri[i + 1]].x >= 0f && uv2[tri[i + 2]].x >= 0f;
                        (inA ? atlasTris : keep).AddRange(new[] { tri[i], tri[i + 1], tri[i + 2] });
                    }
                    if (keep.Count > 0) { subs.Add(keep.ToArray()); names.Add(orderedNames[k]); }
                }
                if (atlasTris.Count > 0)
                {
                    foreach (var i in atlasTris) uv0b[i] = uv2[i];
                    m.SetUVs(0, uv0b);
                    subs.Add(atlasTris.ToArray()); names.Add("ckatlas");
                    m.subMeshCount = subs.Count;
                    for (int k = 0; k < subs.Count; k++) m.SetTriangles(subs[k], k);
                    orderedNames = names.ToArray();
                    ckAtlasTris += atlasTris.Count / 3;
                }
            }
            generatedMeshes.Add(m);
            return m;
        }
        static int ckAtlasTris;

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
            var m = new Mesh { name = name, indexFormat = v.Count > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16 };
            m.SetVertices(v); m.SetTriangles(tri, 0); m.RecalculateBounds();
            generatedMeshes.Add(m);
            return m;
        }

        static Mesh DiscMesh(string name, float r, int seg)
        {
            var v = new List<Vector3> { Vector3.zero }; var uv = new List<Vector2> { new Vector2(0.5f, 0.5f) }; var t = new List<int>();
            for (int i = 0; i <= seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                v.Add(new Vector3(Mathf.Cos(a) * r, Mathf.Sin(a) * r, 0)); uv.Add(new Vector2(0.5f + Mathf.Cos(a) * 0.5f, 0.5f + Mathf.Sin(a) * 0.5f));
            }
            for (int i = 1; i <= seg; i++) { t.AddRange(new[] { 0, i, i + 1 }); t.AddRange(new[] { 0, i + 1, i }); }
            return NewMesh(name, v.ToArray(), t.ToArray(), uv.ToArray());
        }

        static Mesh CylinderMesh(string name, float r, float halfT, int seg)
        {
            var v = new List<Vector3>(); var t = new List<int>();
            for (int i = 0; i < seg; i++)
            {
                float a = i * Mathf.PI * 2f / seg;
                v.Add(new Vector3(Mathf.Cos(a) * r, Mathf.Sin(a) * r, -halfT)); v.Add(new Vector3(Mathf.Cos(a) * r, Mathf.Sin(a) * r, halfT));
            }
            for (int i = 0; i < seg; i++)
            {
                int a = 2 * i, b = 2 * ((i + 1) % seg);
                t.AddRange(new[] { a, b, a + 1, b, b + 1, a + 1 });
                if (i > 0 && i < seg - 1) { t.AddRange(new[] { 0, b, 2 * (i + 2) % (2 * seg) }); }
            }
            return NewMesh(name, v.ToArray(), t.ToArray());
        }

        static Mesh OctaMesh(string name, float r)
        {
            var v = new[] { new Vector3(r, 0, 0), new Vector3(-r, 0, 0), new Vector3(0, r, 0), new Vector3(0, -r, 0), new Vector3(0, 0, r), new Vector3(0, 0, -r) };
            var t = new[] { 0, 2, 4, 2, 1, 4, 1, 3, 4, 3, 0, 4, 2, 0, 5, 1, 2, 5, 3, 1, 5, 0, 3, 5 };
            return NewMesh(name, v, t);
        }

        // The tac-screen UI renders to a 1024x512 texture: the map/radar fills u 0-0.79, and the strip u 0.79-1 holds the
        // side panels rotated +90 deg (tacScreen_cricket EngPanel/BasicFlightInstrument/propGauge). The CI-22's screen mesh
        // (COIN_targetScreen) shows the map on one quad and each panel on its own small quad with rotated UVs; a plain 0-1
        // quad shows the panels on their side. This rebuilds a 0-1 screen quad the same way: the map letterboxed on the
        // left, the three panels stacked upright on the right (prop/fuel, engines, attitude top to bottom), and a black
        // backing (submesh 1) behind the gaps.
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
        static WeaponMount Mount(string n) => Asset<WeaponMount>($"MonoBehaviour/{n}_PLACEHOLDER.asset");

        static ParticleSystem[] CopyMuzzleParticles(Gun template, Transform muzzle)
        {
            var src = (ParticleSystem[])G(template, "muzzleParticles") ?? new ParticleSystem[0];
            return src.Where(p => p != null).Select(p => CopyParticle(p, muzzle, muzzle.position, muzzle.name + "_" + p.name)).Select(p => { p.transform.rotation = muzzle.rotation; return p; }).ToArray();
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
        const string RepoUI = @"C:\Users\User\Nuclear Option B-25\assets\ui_lf40";   // no hand art: generated from the model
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
                if (mr.name.StartsWith("airbrake_")) continue;   // 1.9.17: the damage diagram and the map icon are drawn from the 1.9.16 meshes only (the panels / wells are 2-5 mm proud plates on fus_rear)
                var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                if (mr.sharedMaterials.Length > 0 && mr.sharedMaterials[0] == mats["propdisc"]) continue;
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
            var art = Directory.Exists(RepoUI) && !File.Exists(Path.Combine(RepoUI, "lf40_status_layout.json")) ? Directory.GetFiles(RepoUI, "*.png").FirstOrDefault(f => { var n = Path.GetFileName(f).ToLowerInvariant(); return n.Contains("diagram") || n.Contains("status") || n.Contains("damage"); }) : null;
            if (art != null)
            {
                var fitted = FitArt(art, 512, u, BIG);
                if (fitted != null) { bgPx = fitted; L($"status background: texture worker art {Path.GetFileName(art)} (bbox-fitted to the model frame)"); }
            }
            else L("status background: generated line art from the model (no assets/ui diagram art)");
            statusBackground = SaveSprite(bgPx, 512, "lf40_status", false);

            // one filled sprite per part (256, 2x supersampled)
            const int PB = 512;
            for (short k = 0; k < plist.Count; k++)
            {
                var r = new Raster(PB);
                foreach (var (a, b, c) in PartTriangles(plist[k])) r.Tri(a, b, c, k);
                var px = Downsample(i => r.id[i] >= 0, PB, 2);
                statusParts[plist[k].name] = SaveSprite(px, 256, "lf40_status_" + plist[k].name, true);
                // centre of the part's own silhouette, for failure indicators
                double sx = 0, sy = 0; int cnt = 0;
                for (int i = 0; i < r.id.Length; i++) if (r.id[i] >= 0) { sx += i % PB; sy += i / PB; cnt++; }
                diagramPos[plist[k].name] = cnt > 0 ? new Vector2((float)(sx / cnt / PB - 0.5), (float)(sy / cnt / PB - 0.5)) : Vector2.zero;
            }

            // map icon: filled silhouette, 256 (texture worker's icon when present)
            var icon = Path.Combine(RepoUI, "lf40_map_icon.png");
            if (File.Exists(icon)) { mapIconSprite = ImportRepoSprite(icon, "lf40_mapicon"); L("map icon: texture worker art lf40_map_icon.png"); }
            else { mapIconSprite = SaveSprite(Downsample(i => u.id[i] >= 0, BIG, 4), 256, "lf40_mapicon", false); L("map icon: generated silhouette from the model"); }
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
        // TurbineEngine.failureMessage (set in Engine()): StatusDisplay lights the indicator whose GameObject NAME equals the message
        // (StatusDisplay.cs:37-40, 78-80). R6 finding: the R1-R5 indicator 'ENGINE FAILURE' matched neither 'LEFT ENGINE FAILURE' nor
        // 'RIGHT ENGINE FAILURE', so it never lit. R6 names one per engine (the layout json places them on the engines).
        static readonly string[] FailureIndicators = R6Liveries ? new[] { "LEFT ENGINE FAILURE", "RIGHT ENGINE FAILURE" } : new[] { "ENGINE FAILURE" };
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
            var inst = new GameObject("LF40_statusDisplay", typeof(RectTransform)) { layer = 5 };
            var rt = (RectTransform)inst.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(1f, 0f); rt.pivot = new Vector2(1f, -0.05f); rt.sizeDelta = new Vector2(300f, 300f); rt.anchoredPosition = new Vector2(0f, -30.1f);
            var list = new List<PartStatusDisplay>();
            var failures = new List<GameObject>();
            UnityEngine.UI.Image rootImg;
            StatusDisplay sd;
            Vector2 V2(Newtonsoft.Json.Linq.JToken t) => new Vector2((float)t[0], (float)t[1]);
            var layoutPath = Path.Combine(RepoUI, "lf40_status_layout.json");
            var covered = new HashSet<string>();
            if (File.Exists(layoutPath))
            {
                // texture worker's art + layout (assets/ui/a6m2_status_layout.json): stock-style per-part sprites, mirrored L/R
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
            foreach (var kv in statusParts.Where(k => !covered.Contains(k.Key)).OrderBy(k => k.Key == "B25H" ? 0 : 1))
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
                var part = "fus_engine";
                grt.anchoredPosition = diagramPos.TryGetValue(part, out var dp) ? dp * rt.sizeDelta.x : Vector2.zero;
                Img(g, null, Color.red).preserveAspect = false;
                failures.Add(g);
            }
            SetSeq(sd, "failureIndicators", failures);
            var fnames = string.Join(", ", failures.Select(f => f.name));
            var prefab = PrefabUtility.SaveAsPrefabAsset(inst, Folder + "/LF40_statusDisplay.prefab");
            Object.DestroyImmediate(inst);
            L($"status display prefab: {list.Count} part images, failure indicators {fnames}");
            return prefab;
        }

        // =================================================================== R7b: what the pilot's eye sees on the built prefab
        // The renderers as Aircraft.cs:1445-1451 leaves them in the cockpit view (cockpitRenderers on, exteriorRenderers off, the rest as built; the
        // skinned pilot figure off, Pilot.TogglePilotVisibility), their world triangles, and each material's _Cull (2 = back faces not drawn).
        // Unity front face: Cross(b - a, c - a) points at the viewer. Glass = a material named *glass*. Eyes: CameraCockpitState.cs: pan +-165 deg,
        // tilt +-65 deg, and the eye moves sideways 0 .. 0.2 m towards the side looked at (num2): +-0.1 / +-0.2 m from az 7 / 40 deg back.
        sealed class CockpitView
        {
            public static readonly (string name, Vector3 offset)[] Eyes = {
                ("centre", Vector3.zero), ("4 cm lower, 3 cm forward", new Vector3(0, -0.04f, 0.03f)),
                ("0.15 m up, 0.075 m forward (view offset key)", new Vector3(0, 0.15f, 0.075f)),
                ("0.1 m left (looking left)", new Vector3(-0.1f, 0, 0)), ("0.1 m right (looking right)", new Vector3(0.1f, 0, 0)),
                ("0.2 m left (looking back left)", new Vector3(-0.2f, 0, 0)), ("0.2 m right (looking back right)", new Vector3(0.2f, 0, 0)) };
            readonly List<Vector3> A = new List<Vector3>(), B = new List<Vector3>(), C = new List<Vector3>();
            readonly List<int> tag = new List<int>();
            readonly List<(string name, bool inside, bool glass, bool twoSided)> tags = new List<(string, bool, bool, bool)>();
            readonly Vector3 eye; readonly Quaternion rot;
            readonly int[] ord; readonly List<(Bounds b, int l, int r, int from, int n)> nodes = new List<(Bounds, int, int, int, int)>();
            struct Hit { public float t; public int tri; public bool front; }

            public CockpitView(Aircraft ac)
            {
                var inR = new HashSet<Renderer>((Renderer[])G(ac, "cockpitRenderers")); var off = new HashSet<Renderer>((Renderer[])G(ac, "exteriorRenderers"));
                eye = ac.cockpitViewPoint.position; rot = ac.transform.rotation;
                foreach (var r in ac.GetComponentsInChildren<MeshRenderer>(true))
                {
                    var mf = r.GetComponent<MeshFilter>();
                    bool inside = inR.Contains(r);
                    if (mf == null || mf.sharedMesh == null || off.Contains(r) || (!inside && (!r.enabled || !r.gameObject.activeInHierarchy))) continue;
                    bool seat = r.GetComponentsInParent<Pilot>(true).Length > 0 || r.name.StartsWith("armour_");      // the stock ejection seat; the R5 armour plates behind it
                    var m = mf.sharedMesh; var v = m.vertices.Select(x => r.transform.TransformPoint(x)).ToArray();
                    bool mirrored = r.transform.localToWorldMatrix.determinant < 0;   // Unity turns the winding of a mirrored renderer
                    for (int sm = 0; sm < m.subMeshCount; sm++)
                    {
                        if (m.GetTopology(sm) != MeshTopology.Triangles) continue;
                        var mat = r.sharedMaterials.Length > 0 ? r.sharedMaterials[Mathf.Min(sm, r.sharedMaterials.Length - 1)] : null;
                        bool two = mat != null && (mat.HasProperty("_Cull") ? mat.GetFloat("_Cull") == 0f : mat.HasProperty("_CullMode") && mat.GetFloat("_CullMode") == 0f);
                        tags.Add((r.name + "|" + (mat != null ? mat.name : "none"), inside || seat, mat != null && mat.name.ToLowerInvariant().Contains("glass"), two));
                        var t = m.GetTriangles(sm);
                        for (int i = 0; i < t.Length; i += 3) { A.Add(v[t[i]]); B.Add(v[t[i + (mirrored ? 2 : 1)]]); C.Add(v[t[i + (mirrored ? 1 : 2)]]); tag.Add(tags.Count - 1); }
                    }
                }
                ord = Enumerable.Range(0, A.Count).ToArray();
                Build(0, ord.Length);
            }

            int Build(int from, int n)
            {
                var b = new Bounds(A[ord[from]], Vector3.zero);
                for (int i = from; i < from + n; i++) { b.Encapsulate(A[ord[i]]); b.Encapsulate(B[ord[i]]); b.Encapsulate(C[ord[i]]); }
                b.Expand(1e-4f);
                int id = nodes.Count; nodes.Add((b, -1, -1, from, n));
                if (n <= 8) return id;
                int ax = b.size.x >= b.size.y && b.size.x >= b.size.z ? 0 : b.size.y >= b.size.z ? 1 : 2;
                var part = new int[n]; Array.Copy(ord, from, part, 0, n);
                var keys = part.Select(i => A[i][ax] + B[i][ax] + C[i][ax]).ToArray();
                Array.Sort(keys, part); Array.Copy(part, 0, ord, from, n);
                int l = Build(from, n / 2), r = Build(from + n / 2, n - n / 2);
                nodes[id] = (b, l, r, from, 0);
                return id;
            }

            readonly List<Hit> hits = new List<Hit>(); readonly Stack<int> st = new Stack<int>();
            List<Hit> Cast(Vector3 o, Vector3 d)
            {
                hits.Clear(); st.Push(0); var ray = new Ray(o, d);
                while (st.Count > 0)
                {
                    var nd = nodes[st.Pop()];
                    if (!nd.b.Contains(o) && !nd.b.IntersectRay(ray)) continue;
                    if (nd.n == 0) { st.Push(nd.l); st.Push(nd.r); continue; }
                    for (int k = nd.from; k < nd.from + nd.n; k++)
                    {
                        int i = ord[k]; Vector3 e1 = B[i] - A[i], e2 = C[i] - A[i], p = Vector3.Cross(d, e2);
                        double det = Vector3.Dot(e1, p); if (Math.Abs(det) < 1e-13) continue;
                        Vector3 s = o - A[i]; double u = Vector3.Dot(s, p) / det; if (u < -1e-4 || u > 1.0001) continue;
                        Vector3 q = Vector3.Cross(s, e1); double v = Vector3.Dot(d, q) / det; if (v < -1e-4 || u + v > 1.0001) continue;
                        float t = (float)(Vector3.Dot(e2, q) / det);
                        if (t > 0.01f) hits.Add(new Hit { t = t, tri = i, front = Vector3.Dot(Vector3.Cross(e1, e2), d) < 0 });
                    }
                }
                hits.Sort((x, y) => x.t.CompareTo(y.t));
                return hits;
            }

            // one ray: 0 = fine, 1 = a culled back face of the cockpit came first, 2 = left the aircraft without meeting glass or a drawn cockpit surface
            int Judge(Vector3 o, Vector3 d, out string who)
            {
                var h = Cast(o, d); bool glass = false; who = "";
                for (int i = 0; i < h.Count; i++)
                {
                    var tg = tags[tag[h[i].tri]]; bool drawn = h[i].front || tg.twoSided;
                    if (tg.glass) { glass |= drawn; continue; }
                    if (glass) return 0;
                    if (drawn) { if (tg.inside) return 0; who = tg.name; return 2; }
                    if (!tg.inside) continue;
                    bool twin = false;          // a culled face is no fault where a drawn cockpit face lies on the same point (within 0.1 mm)
                    for (int j = i + 1; j < h.Count && h[j].t - h[i].t < 1e-4f; j++) { var t2 = tags[tag[h[j].tri]]; twin |= t2.inside && !t2.glass && (h[j].front || t2.twoSided); }
                    if (twin) return 0;
                    who = tg.name; return 1;
                }
                if (glass) return 0;
                who = "open"; return 2;
            }

            public (int rays, int back, int leak, string text) Sphere(Vector3 off)
            {
                int n = 0, nb = 0, nl = 0, seat = 0; var grazed = new List<string>(); var cnt = new SortedDictionary<string, (int n, Vector2 lo, Vector2 hi)>();
                var o = eye + rot * off;
                float step = off.x == 0f ? 1f : 0.7f;            // half a sphere at the finer step: the same order of rays
                for (float el = -89.4f; el < 90f; el += step)
                    for (float az = -179.63f; az < 180f; az += step)
                    {
                        if (off.x != 0f && az * Mathf.Sign(off.x) < (Mathf.Abs(off.x) > 0.15f ? 40f : 7f)) continue;   // what that eye can look at: pan 100 / 66.7 deg, 60 deg to each side of it
                        var d = rot * (Quaternion.Euler(-el, az, 0) * Vector3.forward);
                        n++; int j = Judge(o, d, out var who);
                        if (j == 0) continue;
                        // a ray along an edge can report the face behind it (the 1e-4 edge tolerance of Cast). Classified by a jittered bundle of 24 rays within
                        // 0.06 deg (0.5 mm at 0.5 m; a 1920 px wide 90 deg view has 0.047 deg per pixel, so the bundle is ~2.5 pixels across): an edge hit is a
                        // line of no width, the bundle passes; a visible patch fails >= 6 of 24. Found holes of 0.8 x 0.5 deg failed all of them
                        int nbr = 0; var rnd = new System.Random(n);
                        for (int jr = 0; jr < 24; jr++)
                        {
                            double ra = 0.06 * Math.Sqrt(rnd.NextDouble()), ph = rnd.NextDouble() * 2 * Math.PI;
                            if (Judge(o, rot * (Quaternion.Euler(-el - (float)(ra * Math.Sin(ph)), az + (float)(ra * Math.Cos(ph)), 0) * Vector3.forward), out _) != 0) nbr++;
                        }
                        if (nbr < 6) { grazed.Add($"{(j == 1 ? "BACK" : "LEAK")} {who} at az {az:0.0} el {el:0.0} ({nbr}/24)"); continue; }
                        if (who.StartsWith("EjectionSeat|")) { seat++; continue; }      // the stock seat's own mesh is not ours: exempt by name, counted
                        if (j == 1) nb++; else nl++;
                        var k = (j == 1 ? "BACK " : "LEAK ") + who; var p = new Vector2(az, el);
                        cnt[k] = cnt.TryGetValue(k, out var c) ? (c.n + 1, Vector2.Min(c.lo, p), Vector2.Max(c.hi, p)) : (1, p, p);
                    }
                return (n, nb, nl, $"{n} rays, {A.Count} triangles drawn, back faces first {nb}, out without glass {nl}, stock seat (exempt) {seat}, edge hits {grazed.Count}{(grazed.Count > 0 ? " [" + string.Join("; ", grazed.Take(6)) + "]" : "")}; " + string.Join("; ", cnt.OrderByDescending(c => c.Value.n).Take(14)
                    .Select(c => $"{c.Key} {c.Value.n} (az {c.Value.lo.x:0.0}..{c.Value.hi.x:0.0}, el {c.Value.lo.y:0.0}..{c.Value.hi.y:0.0})")));
            }

            public (int tris, int facing, float minSeen, string text) Screens(Vector3 off)
            {
                var o = eye + rot * off; int n = 0, f = 0; float min = 1f; var txt = new List<string>();
                for (int i = 0; i < A.Count; i++)
                {
                    if (!tags[tag[i]].name.StartsWith("cockpit_screen_c_int|")) continue;
                    n++; bool face = Vector3.Dot(Vector3.Cross(B[i] - A[i], C[i] - A[i]), (A[i] + B[i] + C[i]) / 3f - o) < 0; if (face) f++;
                    int seen = 0, tot = 0; var block = new SortedSet<string>();
                    for (int a = 1; a < 20; a++)
                        for (int b = 1; a + b < 20; b++)
                        {
                            var p = A[i] + (B[i] - A[i]) * (a / 20f) + (C[i] - A[i]) * (b / 20f); tot++; bool ok = false;
                            foreach (var h in Cast(o, (p - o).normalized))
                            {
                                var tg = tags[tag[h.tri]];
                                if (tg.glass || (!h.front && !tg.twoSided)) continue;
                                ok = tg.name.StartsWith("cockpit_screen_c_int|"); if (!ok) block.Add(tg.name);
                                break;
                            }
                            if (ok) seen++;
                        }
                    min = Mathf.Min(min, seen / (float)tot);
                    txt.Add($"{(face ? "faces" : "AWAY")} {seen}/{tot}{(block.Count > 0 ? " behind " + string.Join("+", block) : "")}");
                }
                return (n, f, min, $"{n} triangles, {f} face the eye, least seen {min:0.000}: " + string.Join(", ", txt));
            }
        }
    }
}
