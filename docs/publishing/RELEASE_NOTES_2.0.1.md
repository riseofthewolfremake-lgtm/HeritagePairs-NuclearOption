# Heritage Pairs 2.0.1

Text for the GitHub release `v2.0.1`. Attach only `HeritagePairs_2.0.1.zip` to the release.

---

> This project is an unofficial community modification and is not affiliated with, sponsored by, or endorsed by Shockfront Studios Pty Ltd. Original Nuclear Option assets, vehicle designs, audio, and code are Copyright (c) 2026 Shockfront Studios Pty Ltd. All rights reserved. Nuclear Option and Shockfront Studios are trademarks or registered trademarks of Shockfront Studios Pty Ltd. Original mod content and all other trademarks belong to their respective owners.

**Made with AI.** The models, textures, liveries, flight models and all code in this mod were made with Claude Code (an AI coding
agent), directed and tested by a human. Part of the art was generated with AI image and 3D models on fal.ai. Details are in the
README ("AI assistance") and in CREDITS.md.

## Fixed: "error flood" and frame drops in multiplayer

If you **joined** someone else's game and flew the **B-17G** with "12.7mm Flexible Guns" selected in cockpit view, the game began to throw
several errors every frame, Blueprinter showed "Error flood detected", and the frame rate could drop. It did not stop until you left the
game, not even after a respawn.

**Cause:** the station has five guns that follow your view, and each reported its direction to the host by itself. Together that is more
than the game allows one player to send, and from then on the game refused the reports and logged an error for each.

**Now** the station sends one direction for all of its guns, about five times a second, like the game's own turrets. The guns still aim and
fire as before. Hits from long bursts of many guns at once (the B-25H's nose guns, for example) are kept under the game's limit in the same
way.

Single player and the player who hosts were never affected, and nothing changes for them. All ten aircraft, their weapons, looks and
handling are the same as in 2.0.0, the Me 262 and the FI-44 included.

**You do not need the same version as the host this time:** 2.0.1 carries the same aircraft file as 2.0.0 (it is still called
`Heritage Pairs_2.0.0.nobp`), so players on 2.0.0 and 2.0.1 should be able to play together. The player who joins is the one who needs the
fix.

**Still getting errors with 2.0.1?** Please report it with the files `BepInEx\LogOutput.log` and
`%USERPROFILE%\AppData\LocalLow\Shockfront\NuclearOption\Player.log`, copied right after it happened, and say which aircraft you flew and
whether you hosted, joined or played alone. Look through the files for anything private before you post them.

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
3. Unpack `HeritagePairs_2.0.1.zip` into that folder, so that it holds `Heritage Pairs_2.0.0.nobp` and `B25H.Instruments.dll`.

Your settings are kept. The download is about 340 MB.

## File

`HeritagePairs_2.0.1.zip`, 339,124,793 bytes

sha256: `07e67ab5211bdbf51df1de60797df277005e06122430cebfea88db5bdcd9c1df`

It holds two files: `Heritage Pairs_2.0.0.nobp` (the aircraft pack, unchanged) and `B25H.Instruments.dll` (the companion plugin, 2.0.1; its
source is in this repository under `src/B25H.Instruments`, MIT).

## Known issues

- **A hard crash as a joined player can still log a short burst of errors** (the crew's injuries, worst in the B-17G). It stops by itself.
- **Tested only on one PC:** a host and one joined player, game 0.35.4, Blueprinter 2.2.2. In 2.0.0 the B-17G station logged 12,686 errors
  in about a minute; in 2.0.1 none, and none of the ten aircraft logged an error for the joined player (on the ground, in flight, firing,
  leaving the aircraft). Not tested: play over the internet, a dedicated server, more players, 2.0.1 and 2.0.0 in one game. The limit on gun
  hits was only checked offline. The errors did not lower the frame rate on the test PC, so other causes of frame drops are possible.
- The known issues of 2.0.0 still apply; the full list is in the README.

## Licence

Code: MIT. Art and pack content made for this mod: CC0 1.0; LICENSE-ASSETS and the README say what that
does not cover (the game and settings copied from its stock parts, real maker names) and how the faction emblems and national
insignia on the liveries are treated (free to use and share on the liveries; the designs remain their owners'). The mod is free and
non-commercial, as the game's EULA requires.
