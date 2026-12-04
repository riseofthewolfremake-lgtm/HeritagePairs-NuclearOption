# Heritage Pairs 1.9.17

Text for the GitHub release `v1.9.17`. Attach only `HeritagePairs_1.9.17.zip` to the release.

---

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in the
README ("AI assistance") and in CREDITS.md.

## What changed

- **Air brakes now work like the game's own aircraft.** Every aircraft of the mod opens its air brake when the throttle is at
  exactly 0, on the ground and in the air, and closes it at any throttle above 0. Before (1.9.12 - 1.9.16) the mod's plugin opened
  it already below 5 % throttle; that rule is gone. The throttle gauge reads AIRBRAKE at 0 only. The three `[Airbrake]` settings
  of the plugin are removed; if they are still in your `b25h.instruments.cfg` they are simply ignored.
- **LF-40 Zero: you can now see its air brakes.** It opens a hinged panel on each side of the rear fuselage, behind the national
  marking. The braking force is the same as before; before, nothing moved.
- **MSB-17: metal and shine look restored.** The MSB-17 had a flat placeholder instead of its own metal map since its first
  release; it now uses its own. Shape and paint are unchanged.

Nothing else changed: the aircraft, weapons and flight models are those of 1.9.16. The companion plugin is the tested build with
only its version number changed.

## Requirements

- Nuclear Option 0.34.6 (the version this release was built and tested against)
- BepInEx 5 (5.4.x, Windows x64)
- Blueprinter 2.1.1 by nikkorap (`com.nikkorap.blueprinter`); tested with 2.1.2

## Install

With NOMM (Nuclear Option Mod Manager): update "Heritage Pairs".

By hand: unpack `HeritagePairs_1.9.17.zip` into
`Nuclear Option\BepInEx\plugins\com.nikkorap.blueprinter\addons\HeritagePairs\`, so that the folder holds
`Heritage Pairs_1.9.17.nobp` and `B25H.Instruments.dll`. Remove the 1.9.16 files from that folder first: two packs in the folder
load the mod twice.

The download is about 284 MB.

## File

`HeritagePairs_1.9.17.zip`, 297,639,557 bytes

sha256: `96764db4b79d13a4863b54899fd8a529db138c4946172da7405b014d46f0329d`

It holds two files: `Heritage Pairs_1.9.17.nobp` (the aircraft pack) and `B25H.Instruments.dll` (the companion plugin; its
source is in this repository under `src/B25H.Instruments`, MIT).

## Known issues

See "Known issues" in the README. New in 1.9.17:

- **Computer-flown aircraft open and shut their air brakes several times on the final approach.** The game's own pilot moves
  the throttle on and off 0 there, and the air brake follows the throttle. The game's own FS-12 Revoker does the same. Landings
  still complete.
- The changes were tried in the game on a test build with the same aircraft and plugin code as this release (only the version
  number differs): all eight aircraft load with no errors, the air brakes open at 0 throttle and not at 1-4 %, the LF-40 panels
  open on both sides, and the MSB-17 carries its metal map. The final download was then installed from this zip and checked in the
  game before release: all eight aircraft load with no errors, the LF-40 panels open at 0 throttle and stay shut at 2 %, the MSB-17
  carries its metal map, and an LF-40 and an A6M2 were flown off the runway. Multiplayer and mission-editor placement have not been tested.

## Licence

Code: MIT. Art and pack content made for this mod: CC0 1.0; LICENSE-ASSETS and the README say what that
does not cover (the game and settings copied from its stock parts, real maker names) and how the faction emblems and national
insignia on the liveries are treated (free to use and share on the liveries; the designs remain their owners'). The mod is free and
non-commercial, as the game's EULA requires.
