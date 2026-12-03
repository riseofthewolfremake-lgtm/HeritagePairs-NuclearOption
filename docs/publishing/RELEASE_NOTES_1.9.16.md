# Heritage Pairs 1.9.16

Text for the GitHub release `v1.9.16`. Attach only `HeritagePairs_1.9.16.zip` to the release.

---

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in the
README ("AI assistance") and in CREDITS.md.

## What changed

**New aircraft: LF-40 Zero** (key `LF40`), the rebuilt 2080s twin of the A6M2 Zero. With it the fourth pair is complete: eight
aircraft, four pairs.

- A BDF light fighter built on the Zero's own model: two turboshafts in the cowling driving contra-rotating propellers, a glass
  cockpit made from the game's own FS-12 stick, throttle and screens, an ejection seat, retracting gear and tail wheel, folding wing
  tips, armour, self-sealing tanks, open break ends and internals when it is shot apart.
- **Working arrester hook:** in the last game test it caught a wire on the Hyperion in 7 of 7 hand-flown landings and stopped the
  aircraft in 55 to 65 m without damage.
- Two 30 mm cannons in the wings (120 rounds each); a centreline station and four pylons for the game's own bombs, rockets and
  missiles (GPO-N, GPO-500, PAB-250LR, MMR-S3, IRM-S2, AGM-48, AGR-24, PAB-80LR). No radar: an infrared sensor, 60 IR flares and a
  built-in radar jammer.
- Eight liveries: BDF Gray Camo, BDF Matte Gray, BDF Temperate Camo, BDF Navy Hex; PALA Desert Splinter, PALA Desert Digital Camo,
  PALA Matte Black, PALA Navy Splinter.

Nothing else changed: the seven aircraft of 1.9.15 are those of 1.9.15. The companion plugin only adds the LF-40 to the Zero's
plugin pieces (air brake, wing fold, taxi speed cap, runway line-up, ground handling).

## Requirements

- Nuclear Option 0.34.6 (the version this release was built and tested against)
- BepInEx 5 (5.4.x, Windows x64)
- Blueprinter 2.1.1 by nikkorap (`com.nikkorap.blueprinter`); tested with 2.1.2

## Install

With NOMM (Nuclear Option Mod Manager): update "Heritage Pairs".

By hand: unpack `HeritagePairs_1.9.16.zip` into
`Nuclear Option\BepInEx\plugins\com.nikkorap.blueprinter\addons\HeritagePairs\`, so that the folder holds
`Heritage Pairs_1.9.16.nobp` and `B25H.Instruments.dll`. Remove the 1.9.15 files from that folder first: two packs in the folder
load the mod twice.

The download is about 284 MB.

## File

`HeritagePairs_1.9.16.zip`, 297,631,241 bytes

sha256: `f07bb10dbd96bd809aa25ed12d8d476fb77f256ace900e15ae9fa21bad3607df`

It holds two files: `Heritage Pairs_1.9.16.nobp` (the aircraft pack) and `B25H.Instruments.dll` (the companion plugin; its
source is in this repository under `src/B25H.Instruments`, MIT).

## Known issues

See "Known issues" in the README. New in 1.9.16:

- **Computer-flown LF-40s often fail carrier landings on the Hyperion.** The game's AI has trouble landing modded aircraft on
  carriers, and in some cases stock aircraft too. Player landings with the hook work.
- **A computer-flown LF-40 spawned in the Hyperion's hangar R3 can roll off the deck.**
- A faint second copy of the seat's side plates can show behind the seat in the cockpit view.
- The final download was installed from this zip and checked in the game before release: all eight aircraft load with no errors,
  and an LF-40 and an A6M2 were spawned and flown off the runway. Multiplayer and mission-editor placement have not been tested.

## Licence

Code: MIT. Art and pack content made for this mod: CC0 1.0; LICENSE-ASSETS and the README say what that
does not cover (the game and settings copied from its stock parts, real maker names) and how the faction emblems and national
insignia on the liveries are treated (free to use and share on the liveries; the designs remain their owners'). The mod is free and
non-commercial, as the game's EULA requires.
