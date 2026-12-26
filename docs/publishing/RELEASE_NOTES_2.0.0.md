# Heritage Pairs 2.0.0

Text for the GitHub release `v2.0.0`. Attach only `HeritagePairs_2.0.0.zip` to the release.

---

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in the
README ("AI assistance") and in CREDITS.md.

## What is new

**Two new aircraft, the fifth pair: the Messerschmitt Me 262 A-1a and its modern twin, the FI-44 Schwalbe.** They are the mod's first
jets. The mod now has ten aircraft. The other eight are the same as in 1.9.18.

### Messerschmitt Me 262 A-1a

The first operational jet fighter (1944), a fast bomber hunter with a slow throttle.

- **Guns:** four 30 mm MK 108 cannon in the nose (100 / 100 / 80 / 80 rounds).
- **Rockets or bombs, not both:** 24 R4M air-to-air rockets (default), 12 Panzerblitz 2 or 24 Panzerblitz 3 anti-tank rockets; or two
  250 kg bombs, SC 250 or SD 250.
- **Rocket aiming:** all of its rockets are unguided. The anti-tank rockets get an aiming mark that shows where they will hit.
- **Cockpit:** period dials that work, a gun sight, no map screen and no radar. 48 flares. No ejection seat: the pilot bails out.
- **Seven liveries:** Luftwaffe JG 7 (1945) for both factions; BDF Temperate Camo, Matte Gray and Navy Gray; PALA Desert Camo, Matte
  Black and Navy Splinter.
- **Speed:** about 800 km/h low down, 840-880 km/h at 6 km. In a dive past about Mach 0.84 the nose gets heavy: throttle back and pull.
- **Where:** medium hangars, shelters and revetments of both factions. It has no arrester hook and does not fly from carriers.

**Take-off:** pick a long runway, not a highway strip. Open the throttle fully; the engines need about ten seconds to reach full
thrust. Pull the stick back gently; it lifts off at about 205 km/h after roughly 700-870 m. In flight, add power early.

### FI-44 Schwalbe

A fictional PALA interceptor: the Me 262's shape rebuilt with the game's 2080s technology. It hunts helicopters, attack aircraft and
bombers and can carry light strike loads.

- **Gun pack:** four 30 mm cannon (90 rounds each) or one 57 mm cannon (50 rounds).
- **Fuselage stations (two):** IRM-S2 x2, AGM-48 x3, an AGR-18 rocket pod, GPO-500, PAB-250LR or PAB-125 x2; GPO-N on the left station
  only, where the mission allows it.
- **Wing pylons (two):** a rack of twelve IRM-S1 missiles, IRM-S2, or PAB-80LR x2.
- **Standard loadouts:** Pulk (default), Pulkzerstoerer, Sturmvogel, New Sun.
- **Systems:** glass cockpit with the game's own screens and HUD, infrared sensor and target camera in the nose, radar jammer, 72
  flares, ejection seat, air brake panels, arrester hook. No radar.
- **Eight liveries:** PALA Desert Splinter, Desert Digital, Matte Black and Navy Splinter; BDF Gray Camo, Matte Gray, Temperate Camo and
  Navy Gray.
- **Speed:** about 1,015 km/h low down, to 9,000 m in about two minutes, a little over 7 g in a hard pull.
- **Where:** medium hangars, shelters and revetments of both factions, and the Hyperion carrier.

**Take-off:** full throttle, then pull the stick back; it lifts off at about 210 km/h after roughly 200-300 m. It also takes off from the
Hyperion's ski-jump and lands there with the hook.

## Requirements

- Nuclear Option 0.35.x (tested on 0.35.4). It does not work on 0.34.6; players there stay on 1.9.17.
- BepInEx 5 (5.4.x, Windows x64)
- Blueprinter 2.2.0 or newer by nikkorap (`com.nikkorap.blueprinter`)

## Install or update

With NOMM (Nuclear Option Mod Manager): install or update "Heritage Pairs".

By hand:

1. Close the game.
2. Delete the older Heritage Pairs files from
   `Nuclear Option\BepInEx\plugins\com.nikkorap.blueprinter\addons\HeritagePairs\`. Two packs in that folder load the mod twice.
3. Unpack `HeritagePairs_2.0.0.zip` into that folder, so that it holds `Heritage Pairs_2.0.0.nobp` and `B25H.Instruments.dll`.

Your settings are kept. In multiplayer, everyone in the lobby and the host are expected to need the same version.

The download is about 340 MB.

## File

`HeritagePairs_2.0.0.zip`, 339,123,450 bytes

sha256: `793549f81f777a929b78fe04885ad0e27ab7805a2d4f8ddb6c8b1ce80778228a`

It holds two files: `Heritage Pairs_2.0.0.nobp` (the aircraft pack) and `B25H.Instruments.dll` (the companion plugin; its
source is in this repository under `src/B25H.Instruments`, MIT).

## Known issues

The full list is in the README. The ones to know:

- **The Me 262's cockpit is dark at night.** Its dials have no lighting, so use night vision to read them.
- **Me 262 rockets that miss blow up in mid-air** when they have slowed down. Now and then one bursts early. Get within about 250 m of a
  bomber before you fire the R4M.
- **Computer-flown Me 262s seldom fire the anti-tank rockets** and seldom hit with them.
- **Computer-flown FI-44s land ashore, not on their carrier**, and rarely eject when shot down. Some of their launches from the Hyperion
  fail.
- **The FI-44's screens go dark after you climb out on the ground.** This is the game's own behaviour.
- **An aircraft spawned in a hangar can start with its engines off.** Press ignition. The game's own EW-25 did it too.
- **Computer-flown B-25Hs can hit hills** in combat when they turn uphill at low speed.
- **The tail hook can drop by itself** on a low, slow descent. This is the game's own behaviour.
- **Wheel brakes do not hold full throttle** on the propeller aircraft.
- Multiplayer and mission-editor placement have not been tested.

Tried on game 0.35.4 with Blueprinter 2.2.2: updating from 1.9.18 loaded every part of the mod, with no errors from it. All ten
aircraft took off, climbed, fired guns and used a bomb, rocket or missile. Both jets were landed on a runway without damage, by a test
autopilot and by the game's own pilot. All their liveries loaded, and one ejection or bail-out from each worked. Not tried with this
file: landings flown by hand, landings of the other eight aircraft, carrier landings, combat between computer pilots, multiplayer, the
mission editor and an install through NOMM.

## Licence

Code: MIT. Art and pack content made for this mod: CC0 1.0; LICENSE-ASSETS and the README say what that
does not cover (the game and settings copied from its stock parts, real maker names) and how the faction emblems and national
insignia on the liveries are treated (free to use and share on the liveries; the designs remain their owners'). The mod is free and
non-commercial, as the game's EULA requires.
