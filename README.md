# Heritage Pairs

Ten new flyable aircraft for [Nuclear Option](https://store.steampowered.com/app/2168680/Nuclear_Option/): five pairs of a
historical aircraft and its rebuild with the game's 2080s technology. Version 1.9.18 and later need game 0.35.x (tested on 0.35.4); on
game 0.34.6 use 1.9.17.

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in
[AI assistance](#ai-assistance) and [CREDITS.md](CREDITS.md).

## The aircraft

| Historical | Rebuilt |
|---|---|
| **B-25H Mitchell** (1944): twin-engine gunship with a 75 mm nose cannon, eight forward .50 guns, bombs and rockets | **GA-25X**: heavy gunship with a guided 76 mm nose gun, a belly laser turret against missiles, tail hook |
| **Hawker Nimrod Mk I** (1932): carrier biplane fighter with two Vickers guns, four 20 lb bombs, arrester hook | **FD-32 Nimrod**: fleet-defence biplane with electric drive, retracting gear, light missiles and guided bombs |
| **B-17G Flying Fortress** (1944): four-engine heavy bomber with thirteen .50 guns in turrets and flexible mounts | **MSB-17**: four-turboshaft heavy strike aircraft with a weapons bay, wing pylons, two 20 mm turrets, two lasers |
| **Mitsubishi A6M2 Zero Model 21** (1941, new in 1.9.15): carrier fighter with two 7.7 mm guns, two 20 mm cannons, two 60 kg bombs and an Event-Content special-attack charge, arrester hook, folding wing tips | **LF-40 Zero** (new in 1.9.16): BDF light fighter on the Zero's lines with two turboshafts and contra-rotating propellers, two 30 mm cannons, four pylons and a centreline station, glass cockpit, ejection seat, arrester hook, folding wing tips |
| **Messerschmitt Me 262 A-1a** (1944, new in 2.0.0): twin-jet fighter with four 30 mm MK 108 cannon, R4M air-to-air rockets or Panzerblitz anti-tank rockets, or two 250 kg bombs | **FI-44 Schwalbe** (new in 2.0.0): PALA interceptor on the Me 262's lines with two turbofans, a 30 mm or 57 mm nose gun pack, a 12-rail IRM-S1 rack, glass cockpit, ejection seat, arrester hook |

Every aircraft is a new unit added beside the stock aircraft; nothing in the game is replaced. Each has its own model, cockpit with
working instruments or screens, damage model, flight model and liveries for both factions; the carrier aircraft (Nimrod Mk I, FD-32,
A6M2 Zero and LF-40 Zero), the Me 262 and the FI-44 also have a naval livery for each faction. Weapons are the game's own, except the
75 mm cannon, the Vickers guns, the 20 lb bomb, the twin 20 mm turret, the four weapons of the Zero, the 30 mm cannons of the LF-40, the
cannon, rockets and bombs of the Me 262, and the gun packs and the 12-missile rack of the FI-44, which are defined by this mod from
stock parts.

### A6M2 Zero (1.9.15)

- **Weapons:** two Type 97 7.7 mm machine guns in the cowl (500 rounds each, tracers), two Type 99 20 mm cannons in the wings (60
  rounds each), two Type 97 No.6 60 kg bombs on the underwing racks, and a fixed 250 kg special-attack charge on the centreline.
- **The special-attack charge is Event Content**, like the game's UFO and AIR-2 Genie: its "Special" loadout row shows only when the
  mission's Event Content box is ticked, and no standard loadout carries it, so computer-flown Zeros never take it unless a mission
  gives it to them. It goes off when fired, when the aircraft crashes, is shot down or is abandoned, and not when it is parked. It
  is fixed to the aircraft and is not dropped.
- **Liveries (seven):** IJN Grey-White (1941) for both factions; BDF Temperate Camo, BDF Matte Gray and BDF Navy; PALA Desert Camo,
  PALA Matte Black and PALA Navy Splinter.
- Period cockpit with working dials, retracting main gear and tail wheel, arrester hook, wing tips that are folded when it spawns on the ground and unfold a few seconds later (visual only), open
  break ends and internals when it is shot apart. Settings for its plugin pieces are in the `[A6M2]` section of the settings file
  (`Auto` = on).

### LF-40 Zero (1.9.16)

- **Weapons:** two 30 mm cannons in the wing gun bays (120 rounds each, with the game's 27 mm gun sounds); a centreline station
  (GPO-N, GPO-500, PAB-250LR), two inner pylons (MMR-S3, IRM-S2 x2, AGM-48 x3, AGR-24 x4, PAB-80LR x2) and two outer pylons
  (IRM-S2), all stores the game's own. Standard loadouts: Escort, Helo hunter, Strike.
- **Systems:** no radar; an infrared sensor (10 km, x2) in the cowl gun troughs, 60 IR flares, a built-in radar jammer (the same kind
  as the GA-25X and MSB-17), armour and self-sealing tanks.
- **Liveries (eight):** BDF Gray Camo, BDF Matte Gray, BDF Temperate Camo, BDF Navy Hex; PALA Desert Splinter, PALA Desert Digital
  Camo, PALA Matte Black, PALA Navy Splinter.
- Glass cockpit made from the game's own FS-12 stick, throttle and screens, the game's ejection seat (the canopy has detonating
  cords), retracting main gear and tail wheel, a working arrester hook, wing tips that fold like the Zero's, open break ends and
  internals when it is shot apart. It uses the Zero's plugin pieces (air brake, wing fold, taxi speed cap, runway line-up).

### Me 262 A-1a (2.0.0)

- The mod's first jet: two jet engines that take about ten seconds to reach full thrust, so add power early. No ejection seat (the pilot
  bails out), no radar, no arrester hook; it flies from land bases of both factions (medium hangars, shelters, revetments).
- **Weapons:** four MK 108 30 mm cannon in the nose (100 / 100 / 80 / 80 rounds). One rocket slot on two wooden underwing racks: 24 R4M
  55 mm air-to-air rockets (default), 12 Panzerblitz 2 (88 mm anti-tank) or 24 Panzerblitz 3 (55 mm anti-tank). A bomb slot with two
  SC 250 or two SD 250 (250 kg each) under the nose. Rockets and bombs cannot be carried together.
- All of its rockets are unguided. The anti-tank rockets have an aiming mark for the player that shows where they will hit.
- Period cockpit with working dials, gear lamps and a gun sight, no map screen; 48 flares; an air brake without visible parts.
- **Speed and take-off (measured in the game):** about 800 km/h at 1 km and 840-880 km/h at 6 km. Above about Mach 0.84 the nose gets
  heavy. Lift-off at about 205 km/h after roughly 700-870 m, depending on load: use a long runway, not a highway strip.
- **Liveries (seven):** Luftwaffe JG 7 (1945) for both factions; BDF Temperate Camo, BDF Matte Gray and BDF Navy Gray; PALA Desert Camo,
  PALA Matte Black and PALA Navy Splinter.
- Settings for its plugin pieces are in the `[ME262]` section of `b25h.instruments.cfg` (`Auto` = the tested default).

### FI-44 Schwalbe (2.0.0)

- The Me 262's modern twin, a fictional design: a PALA interceptor on its lines with two turbofans, against helicopters, attack
  aircraft and bombers, with light strike loads.
- **Weapons:** a nose gun pack, either four 30 mm cannon (90 rounds each) or one 57 mm cannon (50 rounds); two fuselage stations
  (IRM-S2 x2, AGM-48 x3, AGR-18 rocket pod, GPO-500, PAB-250LR, PAB-125 x2; GPO-N on the left station only, where the mission allows
  it) and two wing pylons (a rack of twelve IRM-S1, IRM-S2, PAB-80LR x2). Standard loadouts: Pulk (default), Pulkzerstoerer, Sturmvogel,
  New Sun.
- **Systems:** no radar; an infrared sensor and a target camera in the nose, a built-in radar jammer, 72 flares.
- Glass cockpit with the game's own jet screens and HUD, an ejection seat that fits under the canopy (hood and rear glazing go first),
  turning engine fans, visible air brake panels, armour, self-sealing tanks, open break ends and internals when it is shot apart.
- **Carrier:** it spawns on the Hyperion, takes off from the ski-jump and lands with its arrester hook (9 of 9 landings caught a wire in
  the main test).
- **Speed and take-off (measured in the game):** about 1,015 km/h low down, 9,000 m in about two minutes, a little over 7 g. Lift-off at
  about 210 km/h after roughly 200-300 m, with the stick pulled back.
- **Liveries (eight):** PALA Desert Splinter, PALA Desert Digital, PALA Matte Black, PALA Navy Splinter; BDF Gray Camo, BDF Matte Gray,
  BDF Temperate Camo, BDF Navy Gray.
- Settings for its plugin pieces are in the files `b25h.fi44*.cfg` in `BepInEx\config`.

## Requirements

- **Nuclear Option 0.35.x** (2.0.0 and 2.0.1 were tested on 0.35.4, Steam build 27635720). They do not work on 0.34.6; players on 0.34.6
  keep 1.9.17. 1.9.17 does not work on 0.35 (no engine power, empty loadouts, a flood of errors).
- All ten aircraft spawn in game 0.35.4 with no errors from the mod. Measured on 0.35.3: top speed is within 4 % of game 0.34.6 on all ten;
  climb was compared on nine (not the MSB-17): the B-17G climbs about 10 % slower and the LF-40 about 5-15 % faster than on 0.34.6.
  Ejection or bail-out was checked on all ten on 0.35.2 or 0.35.3.
- [BepInEx 5](https://github.com/BepInEx/BepInEx) (5.4.x, Windows x64; tested with 5.4.23.5)
- [Blueprinter](https://github.com/nikkorap/NOBlueprinter-Releases) 2.2.0 or newer by nikkorap (`com.nikkorap.blueprinter`); tested
  with 2.2.2. The companion plugin carries a fix for a Blueprinter 2.2.0 loader fault on 0.35 (the game's own weapons missing from
  the saved loadouts of Blueprinter aircraft; Blueprinter 2.2.1 fixes it itself) and lets Blueprinter find the game's "Metal" physics
  material, which Unity 6 renamed. With the setting `Auto` both switch on whenever the game is 0.35 (they look at the game, not at
  the Blueprinter version), so on Blueprinter 2.2.1 and newer the loadout part repeats what Blueprinter already does, with no effect on the
  result in our test. Settings in `BepInEx\config\b25h.port035.blueprinter.cfg` (`Auto` / `On` / `Off`).

The download is about 340 MB.

## Install

**With NOMM (Nuclear Option Mod Manager):** find "Heritage Pairs" in the list and install it. NOMM installs Blueprinter with it.
(NOMM's own install of this mod has not been tested yet; the manual install below is the tested one.)

**By hand:**

1. Install BepInEx 5 and Blueprinter 2.2.0 or newer.
2. Download `HeritagePairs_<version>.zip` from the
   [Releases page](https://github.com/riseofthewolfremake-lgtm/HeritagePairs-NuclearOption/releases).
3. Unpack it into `Nuclear Option\BepInEx\plugins\com.nikkorap.blueprinter\addons\HeritagePairs\`, so that the folder holds
   `Heritage Pairs_<version>.nobp` (2.0.1 carries the unchanged `Heritage Pairs_2.0.0.nobp`) and `B25H.Instruments.dll`. Remove the files of an older version from that folder first.
4. Start the game. The aircraft appear in the aircraft selection of airbases, shelters and carriers.

To remove the mod, delete that folder. Settings are in `BepInEx\config\b25h.instruments.cfg` and, for some pieces, in the
other `b25h.*.cfg` files beside it. The plugin shows in the BepInEx log as "Heritage Pairs Instruments".

**Air brake.** Every aircraft of the mod has an air brake that works like the game's own aircraft: it opens when the throttle is
at exactly 0, on the ground as well as in the air, and the throttle gauge then reads AIRBRAKE. Any throttle above 0 closes it. The
B-25H, Nimrod Mk I, B-17G, A6M2 and Me 262 brake without visible parts; the GA-25X opens a panel on each upper shoulder of the rear
fuselage, the FD-32, (from 1.9.17) the LF-40 and the FI-44 a panel on each side of the rear fuselage, the MSB-17 six spoiler panels on the
wing. 1.9.12 - 1.9.16 opened the brake below 5 % throttle; that rule and its `[Airbrake]` settings were removed in 1.9.17 (old
entries left in the settings file are ignored).

**Computer-flown aircraft on the ground (1.9.15).** The plugin watches computer-flown aircraft while they taxi: one that circles, makes
no progress or is stuck against another aircraft is re-routed, sent on to take off, or made to park or bail out; one that loses a part
or is damaged on the ground bails out. Player-flown aircraft are never touched. The taxi fixes for circling apply to every
computer-flown aircraft, the game's own included (the circling is a bug of the game). The settings are in `[Ground]`
(`AiGroundWatch1915`, `AiGroundWatchScope`, `AiTaxiDeadEnd1915`, `AiLineUp1915`, `DeckAircraft1915`), `[Physics]` (`OverlapJoint1915`,
`NoseJoint1915`, `GrandJoint1915`) and `[Weapons]` (`BombArmor1915`); `Off` gives the 1.9.14 behaviour of each piece. On game 0.35
`BombArmor1915` no longer changes the armour of the No. 6 and Cooper bombs (they keep the game's own 0.35 values);
`[Weapons] BombArmor1915On035 = On` brings the 1.9.15 values back on 0.35.

## Multiplayer

**Multiplayer has been tested only lightly:** on 2026-12-27 a host and one joined player on the same PC (game 0.35.4) tested 2.0.1: the joined
player spawned the aircraft of the mod and aimed their gun turrets, but only the Nimrod was also flown and fired. It has not been tested over the internet, on a dedicated server or with more players. Every player in a lobby and the
host need the mod with the same aircraft pack: 2.0.0 and 2.0.1 share one and are expected to work together, all other versions differ. A
player without it is not expected to be able to join. The mod is not meant to give an advantage over players of the same lobby: the
aircraft and weapons exist for everyone who has the mod.

2.0.1 fixes an error flood in multiplayer: with 2.0.0 a player who had joined a game and used the B-17G's "Flexible Guns" from the cockpit
sent more gun reports than the game allows, and the game then logged several errors every frame ("Error flood detected"). The setting is
`[Network] RateGuard201` (`Auto` / `On` / `Off`) in `BepInEx\config\b25h.instruments.cfg`; it changes nothing in single player or for the
host.

## Known issues

- **Not tested:** multiplayer over the internet or on a dedicated server; placing these aircraft in the mission editor; NOMM's own install of the zip.
- Multiplayer: a hard crash as a joined player can log a short burst of errors (the crew's injuries, worst in the B-17G); it stops by itself.
- 2.0.0 Me 262: **the cockpit is dark at night**: the dials have no lighting of their own (only the gear lamps and the gun sight light
  up). Use night vision to read them.
- 2.0.0 Me 262: **rockets that miss blow up in mid-air** once they slow below 80 m/s. Fired in level flight, the Panzerblitz 2 does so
  after about 11-13 s and the R4M after 17-22 s; in an attack dive they reach the ground first. Now and then a rocket bursts early (in one
  test 2 of 12 Panzerblitz 2, at about 240 m from the aircraft). R4M hits on a bomber fall off beyond about 250-300 m.
- 2.0.0 Me 262: **computer pilots seldom fire the anti-tank rockets** and seldom hit with them; the bombs and guns they use normally.
  Against ground targets a computer pilot with guns only does not attack, like the game's own A-19.
- 2.0.0 Me 262: with one engine out and hands off the stick it slowly noses down. The pilot figure is the game's modern one.
- 2.0.0 FI-44: **a computer-flown FI-44 lands ashore, not on its carrier**: when it returns, the game's pilot picks the nearest airbase,
  which is often on land. Computer-flown launches from the Hyperion's hangar R2 can be lost (the game's own KR-67 too; from hangar
  R1, 3 of 3 launched in the last test), and with the carrier under way 4 of 5 deck launches got off (one hit the island while taxiing).
- 2.0.0 FI-44: **a computer-flown FI-44 rarely ejects** when it is shot down.
- 2.0.0 FI-44: **the cockpit screens go dark after you climb out on the ground**: the game removes the parked jet's screens about two
  seconds after you leave it (the game's own behaviour).
- 1.9.18 (game 0.35): **a computer-flown B-25H can hit hills**: in combat it can fly into rising ground when it turns uphill at full
  throttle and slows to 50-70 m/s; the game's terrain warning reacts only in the last seconds. (Its landings were fixed for 0.35: in the
  test it landed at Maris and on the K92 highway strip every time.)
- 1.9.18: **an aircraft spawned in a hangar can start with its engines off**; press ignition. In our tests this happened to the GA-25X,
  the FI-44 and the game's own EW-25, so it looks like the game's own spawn behaviour.
- 1.9.18: game 0.35 changed how loadouts are saved, so loadouts saved for these aircraft before 0.35 are expected to be reset (not
  checked in the game).
- 1.9.18: **the GA-25X and MSB-17 lasers do less damage than before.** They now use the values of the game's own 0.35 laser: a hit
  every 0.5 s (before: every 0.2 s), no fire when the aircraft's charge is below 50 kJ, and a range loss that depends on air density.
  In our 0.35.3 test a driving truck took about 25 % less damage than with a test build that hit every 0.2 s; 1.9.17 was not measured
  against the same target. They still destroy incoming missiles and damage moving ground vehicles. Two rules of game 0.35 apply to
  every laser in the game: **no damage to parked vehicles** and other units that the game's physics does not move, and against
  anything that is not a missile the strength drops twice as fast with range. The GA-25X laser keeps one setting of its own: it turns
  at most 1 degree off its mount, so the beam cannot sweep across its own aircraft (since 1.9.7).
- 1.9.18: the light bombs of the A6M2 and the Nimrod Mk I and the A6M2's charge have the armour of the game's own 0.35 bombs. The
  special thin-case armour from 1.9.15 is not used on 0.35; `[Weapons] BombArmor1915On035 = On` brings it back.
- 1.9.18: **the tail hook can drop by itself** on a low, slow descent (below about 120 m and 100 m/s); this is the game's own hook
  behaviour, on every aircraft that has one.
- 1.9.18: **wheel brakes do not hold full throttle** on the propeller aircraft (as on 0.34.6); the Nimrod Mk I can lift off
  while braked at full throttle.
- 1.9.17 air brakes: **computer-flown aircraft open and shut their air brakes several times on the final approach**, because the
  game's own pilot moves the throttle on and off 0 there and the air brake follows the throttle. The game's own FS-12 Revoker does
  the same; landings still complete. The `[Airbrake]` entries of 1.9.12 - 1.9.16 are no longer read: if they are still in
  `b25h.instruments.cfg` they are ignored. The 1.9.17 final download was installed from the release zip and checked in the game (all
  eight aircraft load with no errors; the LF-40 panels open at 0 throttle and stay shut at 2 %; an LF-40 and an A6M2 flew off the runway).
- 1.9.16 LF-40 Zero: the final download was installed from the release zip and checked in the game (all eight aircraft load with
  no errors; an LF-40 and an A6M2 flew off the runway). **Computer-flown LF-40s often fail carrier landings on the Hyperion** (2 of 2
  crashed on the approach in the last test): the game's AI has trouble landing modded aircraft on carriers, and in some cases stock
  aircraft too. Player landings with the hook work (7 of 7 wires caught in the last test). **A computer-flown LF-40 spawned in the
  Hyperion's hangar R3 can roll off the deck.** A faint second copy of the seat's side plates can show behind the seat in the
  cockpit view.
- 1.9.15 A6M2 Zero: tried in the game on test builds with the same plugin code and aircraft as release 1.9.15 (the version number is the
  only difference); the final download itself was not flown. Not tested: a carrier landing of the Zero by a computer pilot, a mission
  saved with the special-attack charge and then loaded with Event Content off.
- 1.9.15 ground fixes, from the test builds: no B-17G lost its tail while taxiing; no aircraft circled without being caught in the last
  48-minute test. Not seen in the game yet: the "give up after a second circle" step, the two-circles-in-90-seconds check and the
  "stuck against another aircraft for 10 seconds" rule (each was covered by an earlier rule in the tests). A computer-flown aircraft
  that is caught circling or stuck may bail out and leave its aircraft on the taxiway for the game to clear. A computer-flown aircraft
  whose taxi path runs out right after its landing roll heads straight for its exit point, at 17-27 m/s in the last test; one
  FD-32 hit a road that way and its crew bailed out.
- Carrier landings: the FD-32 catches a wire and stops (tested with a scripted approach). The Nimrod Mk I catches a wire but
  tipped onto its nose in the one scripted test, in which the stick was held back; a hand-flown landing has not been tested.
  The arrester hook is an item of the loadout (Tail Hook slot): an aircraft spawned with an empty loadout has no hook. Parking,
  riding the lift, taxiing and deck take-offs work.
- The B-25H needs back stick to lift off; it does not fly itself off the runway at full throttle.
- 1.9.12 air brakes: tried in the game on the six aircraft of 1.9.12 (on below 5 %, off from 5 %, panels, braking in flight, a GA-25X
  landing roll, FD-32 and Nimrod Mk I idling on a moving carrier, which hold their place). Not tried: landings of the B-17G
  and MSB-17 with the brake. Holding the throttle exactly at 5 % makes the brake open and close about once a second.
- 1.9.13 upper wing of the FD-32 and Nimrod Mk I: the wing joints are solved 100 times per physics step (was 6), and the
  joints have a dark seam backing (dark cut ends and a hidden dark band under the skin) so a small opening in a hard pull
  shows dark. The in-game figures so far come from test builds with the setting changed during flight: on 1.9.12 an 8.3 g
  pull bent the FD-32's right upper panel 2.21 degrees with a 99 mm step; 20 solves 0.41 degrees / 18 mm; 60 solves under
  about 0.04 degrees / 1.2 mm, with a thin light hairline still showing in the green "BDF Temperate Camo" livery; 100 solves
  0.00 degrees / 0 mm. The Mk I went from 0.5-0.7 degrees to under 0.05 at 20; on the final download (100) it reads 0.0019 degrees or less at 6.5 g. Frame
  time showed no measurable cost with one aircraft; a mission with many FD-32s or Mk Is has not been measured. Tried in the game on the final download (pack sha256 db92912e41ed...,
  one aircraft): 100 solves read on the wing parts of both aircraft; FD-32 full pull at 8.07-8.10 g in BDF Temperate Camo and
  BDF Navy Hex: right upper panel 0.0072 degrees / 0.24 mm, closed seam in the chase pictures; Mk I at 6.5 g 0.0019 degrees
  or less; a panel shot off at 122 m/s takes its aileron along and leaves a grey end face with no dark strip; take-off FD-32
  5.3 s / 65 m, Mk I 6.2 s / 88 m. The previous candidate with the same wing joints added straight taxi and no frame-time
  cost (4.07 vs 4.06 ms); its two scripted landings did not reach the runway (our approach script), so landings and
  carrier traps were not re-tested; nor were a Mk I panel shot off, PALA liveries at the joint or a mission with many
  FD-32s or Mk Is. The fix applies to
  an aircraft simulated in full detail (your own aircraft, and computer-flown aircraft on the host).
- FD-32 / Mk I wing seam: offline pictures with the joint opened or stepped 1.2 mm or 5 mm show a dark line, without the
  light specks of the earlier test build, where 1.9.12 showed a light one. If an outer upper panel is shot off, the outer half
  of the dark seam band goes with it; the centre section keeps its short spar stubs at the broken end (as in 1.9.12), now dark
  instead of light grey. In the game on the final download the broken end showed a grey ribbed face with no dark strip.
- 1.9.14 gear lights (GA-25X nose leg, FD-32 and MSB-17 main legs): tried in the game on the ground by day and night. Switching
  off with the gear up was last checked in the air on a test build before the final lamp design; the final download was not
  flown with the gear up. The lights are the game's own CI-22 gear light; the GA-25X beam is a little stronger near the
  aircraft than the CI-22's at noon, the FD-32 and MSB-17 beams reach a little further ahead.
- GA-25X cockpit art: the IFF MODE dial on the radio panel reads OFF twice (a painting slip in the panel art).
- MSB-17: a thin bright line can show on the right upper wing near the inner engine, at the joint of two wing parts (already
  in 1.9.11).
- Computer-flown aircraft change the throttle between about 1 % and 50 % while taxiing, so their air-brake panels are
  expected to open and close repeatedly during taxi (GA-25X, FD-32, MSB-17). Not watched in the game.
- FD-32 naval liveries: the texture has little room beside the cockpit, at the wing, tail and rudder tips and on part of the
  belly, so there the pattern fades to a plain colour (blue-grey on BDF Navy Hex, mid-grey on PALA Navy Splinter). Both naval
  patterns have one straight seam along the belly centreline.
- Computer-flown tail-wheel aircraft (B-17G, MSB-17, both Nimrods) push the stick forward while taxiing, so the tail can lift
  during AI taxi.
- The MSB-17 has not been tested at its heaviest take-off weight (42 t), with its bays open in flight, or with one engine out
  below 75 m/s.
- The GA-25X belly laser only looks downward: it does not engage missiles that come in level or from above.
- The MSB-17 lasers hold their beam whenever the aircraft's own structure is in the way, so some missiles from directly
  behind the fin are not engaged.
- The small backlit labels in the MSB-17 cockpit are lit bars, not readable text.
- The MSB-17 was called MSB-17/80 in private pre-release builds, with the key `MSB1780`. Missions and saves made with those
  builds are expected not to find the aircraft (the key is `MSB17` now; this was not tried). Place it again.

## AI assistance

This mod is declared AI-assisted.

- **Code:** the plugin, the Unity build scripts, the Blender model scripts and the test scripts were written by Claude Code
  (Anthropic), working from a human's instructions and reviews.
- **Models:** the airframes are built by Python scripts in Blender (procedural geometry). Some detail parts (propellers, wheels,
  turrets, engines, cockpit props) started as AI-generated 3D models and were cleaned up and fitted by script.
- **Textures and liveries:** painted by script; tiling surface textures and cockpit panel art were generated with AI image models.
- **AI models used through fal.ai:** `fal-ai/nano-banana-2`, `fal-ai/nano-banana-2/edit`, `google/nano-banana-2.1`,
  `google/nano-banana-2.1/edit`, `fal-ai/z-image/turbo/tiling`, `tripo3d/h3.1/image-to-3d`, `tripo3d/tripo/remesh`,
  `fal-ai/hunyuan-3d/v3.1/pro/image-to-3d`. Every call is logged in `assets/fal_manifest.jsonl` and the `fal_manifest.jsonl`
  files in the per-aircraft folders.
- **1.9.12:** the four naval liveries are painted by script; each pair has one AI-generated tiling dirt texture
  (`fal-ai/z-image/turbo/tiling`) mixed in faintly as weathering. The two tiles used are recorded in
  `assets/textures_fd32/fal_raw/fal_manifest.jsonl` and `assets/textures_nimrod/fal_raw/fal_manifest_1912.jsonl`; eight
  further trial tiles were discarded and are not in the repository.
- A human chose what to build, flew every aircraft in the game and accepted or rejected each version.

## Build from source

You need your own copy of the game; no game file is in this repository.

1. **Plugin:** `bash tools/build_instruments.sh <out_dir>` compiles `src/B25H.Instruments` with the C# compiler that ships with
   Unity 2022.3.62f2, against the game's own `Managed` DLLs and BepInEx 5 on your PC (read-only references). This script is
   the supported build. The `B25H.Instruments.csproj` beside the source is a convenience for IDEs; it has not been built with
   a .NET SDK and is not expected to give the same bytes.
   The build is deterministic: the same source, compiler and reference DLLs give the same DLL bytes. The released
   `B25H.Instruments.dll` 2.0.1 has sha256 `f801627e3c8203e306677bf4044f74aa419767392d349488925c10d4699f0aaf` and was built with:
   - Nuclear Option 0.35, Steam build id 27635720 (`Assembly-CSharp.dll` sha256 `675e0dc4bcfb...3468e55c`);
   - BepInEx 5.4.23.5 (`BepInEx.dll` sha256 `8255b2890288...ef14ce70`, `0Harmony.dll` sha256 `1a21cc03424f...285c1031`);
   - Unity 2022.3.62f2: its Roslyn `csc.dll` 4.3.1-3.22526.13 (41a5af9d), run by its bundled .NET runtime 6.0.21.

   With another game build, BepInEx version or compiler the DLL works the same but its hash differs. (1.9.17, for game 0.34.6:
   sha256 `8608667de0dde9bf329279ea472724b8c5a2d308c11b6ee9cfa701da81b6527e`, built against Steam build 26327221.)
2. **Models and textures:** the `blender/` scripts build each aircraft in Blender 5.2 (`build_*.py`, `build_textures_*.py`,
   `export_*.py`, `check_*_model.py`). The built models and textures are in `assets/`.
3. **Pack:** set up the Blueprinter editor project (Unity 2022.3.62f2, Blueprinter editor package, your game's assemblies
   imported by Blueprinter's setup window), copy `unity/Editor/*.cs` into its `Assets/Editor`, and run
   `Unity -batchmode -executeMethod B25HTools.FamilyBuild.BuildAll`. It builds the aircraft, runs their checks and writes the
   `.nobp`. For game 0.35 (1.9.18 and later) the project is fed the 0.35 game assemblies and compiles the builders with the symbol
   `GAME035` (`Assets/csc.rsp` with `-define:GAME035`); `tools/build_release_pack_035.sh` does this and checks the result. Without
   the symbol the builders produce the 0.34.6 build of 1.9.17.
4. **Tests:** the plugin's offline tests are `src/B25H.Instruments/stub_test.py`, `nimrod_stub_test.py`, `fd32_stub_test.py`,
   `fd32tac_stub_test.py` and `b17g_stub_test.py` (run each with `python`). Rows that compare against earlier private builds
   are skipped when that history is not on your PC.

The build scripts contain the paths of the PC they were written on (`C:\Users\User\...`, and the default Unity and Steam install
folders under `C:\Program Files`); change them to yours. Folders and scripts named `msb1780` belong to the MSB-17 (its former
working name). Some comments mention design notes and study folders that are private and not published.

## Licence

- **Code** (everything under `src/`, `unity/`, `blender/`, `tools/`): MIT, see [LICENSE](LICENSE).
- **Art and pack content we made** (models, textures, liveries, cockpit art, the built `.nobp` content that is ours): CC0 1.0,
  see [LICENSE-ASSETS](LICENSE-ASSETS). You may repackage it, change it, and publish your own versions and updates without asking.
  Files generated by AI models (listed in the `fal_manifest.jsonl` files) are offered as-is: the dedication applies to whatever
  rights the author holds in them, which may be none, and their use also falls under fal.ai's terms and the terms of each
  model's provider.
- **Not ours to license, and not covered by either file:**
  - the game Nuclear Option, its assets and its code (Shockfront Studios Pty Ltd);
  - **component settings copied from the game's stock prefabs.** The pack contains no game mesh, texture, audio clip, shader
    or code, but its build copies the settings of some stock components onto our own objects (see
    [CREDITS.md](CREDITS.md), "The game"): above all the particle effects (muzzle flash and smoke, sparks, wheel dust, sabots,
    ejection smoke, laser muzzle), which are in the pack unchanged. These settings remain Shockfront's;
  - the names of real aircraft, engines, weapons, instruments and their manufacturers, on placards and elsewhere, which are
    used only to describe historical subjects and remain the trademarks of their owners;
  - Blueprinter (nikkorap), BepInEx and Harmony.
- **Emblems on the liveries:** the BDF and PALA faction emblems are Shockfront Studios' designs, redrawn here and used as
  Shockfront allows for custom liveries (the same way Steam Workshop liveries use them). You may use and share these liveries
  freely with the emblems on them; the emblem designs themselves remain Shockfront's, so our CC0 dedication covers our
  paintwork, not ownership of the emblems. In the same way, the national insignia of real air forces on the historical
  liveries (for example the RAF roundel and fin flash, the US star-and-bar, the Japanese hinomaru and the German national crosses) remain their owners'; our dedication covers our paintwork.

  The pack refers to the game's own parts (stock weapons, seats, displays, materials, sounds) by name and the game supplies
  them at load; they are not contained in it.

Mods of Nuclear Option are also subject to the game's EULA: they must stay free and non-commercial.

## Credits

See [CREDITS.md](CREDITS.md). Version history: [CHANGELOG.md](CHANGELOG.md).
