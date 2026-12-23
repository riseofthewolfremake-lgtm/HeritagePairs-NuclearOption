# Heritage Pairs 1.9.18

Text for the GitHub release `v1.9.18`. Attach only `HeritagePairs_1.9.18.zip` to the release.

---

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in the
README ("AI assistance") and in CREDITS.md.

## What changed

**All eight aircraft work on game 0.35.** Players on game 0.34.6 stay on 1.9.17.

- **Game 0.35 port:** loadouts, engines, sounds and autopilot of all eight aircraft are rebuilt for the new game version. They fly much as
  before: top speed is within 4 % of 0.34.6; the B-17G climbs about 10 % slower and the LF-40 about 5-15 % faster.
- **Lasers do less damage than before.** The GA-25X and MSB-17 lasers now follow the game's own 0.35 laser: a hit every 0.5 seconds
  (before: every 0.2) and no fire when the aircraft's charge is nearly empty. They still destroy incoming missiles. In game 0.35 no
  laser damages parked vehicles.
- **Light bombs follow the game's own 0.35 bombs.** This is about how easily the A6M2's and the Nimrod's bombs can be shot down, not
  about their effect on the target.
- **Computer-flown B-25Hs land properly on 0.35.**
- **MSB-17:** the turret error caused by 0.35 is gone.

## Requirements

- Nuclear Option 0.35.x (tested on 0.35.3). 1.9.18 does not work on 0.34.6, and 1.9.17 does not work on 0.35.
- BepInEx 5 (5.4.x, Windows x64)
- Blueprinter 2.2.0 or newer by nikkorap (`com.nikkorap.blueprinter`)

## Install

With NOMM (Nuclear Option Mod Manager): update "Heritage Pairs".

By hand: unpack `HeritagePairs_1.9.18.zip` into
`Nuclear Option\BepInEx\plugins\com.nikkorap.blueprinter\addons\HeritagePairs\`, so that the folder holds
`Heritage Pairs_1.9.18.nobp` and `B25H.Instruments.dll`. Remove the 1.9.17 files from that folder first: two packs in the folder
load the mod twice.

The download is about 284 MB.

## File

`HeritagePairs_1.9.18.zip`, 297,278,154 bytes

sha256: `8b8e5e98485e94ce3761d1e71535cd78aca64a892ed68d49258750d085322368`

It holds two files: `Heritage Pairs_1.9.18.nobp` (the aircraft pack) and `B25H.Instruments.dll` (the companion plugin; its
source is in this repository under `src/B25H.Instruments`, MIT).

## Known issues

The full list is in the README. The ones to know:

- **Computer-flown B-25Hs can hit hills.** In combat they can fly into rising ground when they turn uphill at low speed.
- **An aircraft spawned in a hangar can start with its engines off.** Press ignition. The game's own EW-25 did it too.
- **The tail hook can drop by itself** on a low, slow descent. This is the game's own behaviour.
- **Wheel brakes do not hold full throttle.**
- Loadouts saved before game 0.35 are expected to be reset.
- Multiplayer and mission-editor placement have not been tested.

Tried in game 0.35.3 with Blueprinter 2.2.2: all eight aircraft spawned, took off, climbed and used weapons, with no errors from the mod.

## Licence

Code: MIT. Art and pack content made for this mod: CC0 1.0; LICENSE-ASSETS and the README say what that
does not cover (the game and settings copied from its stock parts, real maker names) and how the faction emblems and national
insignia on the liveries are treated (free to use and share on the liveries; the designs remain their owners'). The mod is free and
non-commercial, as the game's EULA requires.
