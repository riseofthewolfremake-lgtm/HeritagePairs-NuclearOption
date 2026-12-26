# Credits

## The game

**Nuclear Option** is made by Shockfront Studios Pty Ltd. This mod needs a legally acquired copy of the game.

No game mesh, texture, audio clip, shader, prefab file, game DLL or decompiled game code is in this repository or in the
released pack. The pack names the game's own parts (stock weapons, mounts, ejection seats, sticks, throttles, displays,
materials, sounds) through Blueprinter placeholders, and the game supplies them when it loads the mod.

**The pack does contain component settings that were copied from the game's stock prefabs.** The build scripts make each of
our aircraft by copying the settings of stock components onto our own objects (`EditorUtility.CopySerialized` in
`unity/Editor/*Build.cs`, from the Blueprinter placeholder copies of the stock prefabs) and then changing what our aircraft
needs. What stays in the released pack from those copies:

- **Particle effects:** 157 of the pack's 183 particle systems (2.0.0) are byte-identical to stock ones (`CopyParticle` in the build
  scripts): muzzle flash, muzzle smoke, contact sparks, wheel dust, sabots, ejection smoke, laser muzzle. They are parameter
  blocks of about 7 kB each, about 1.2 MB together; they hold no texture or mesh.
- **Audio-source settings and material parameter blocks:** largely the stock values (among the materials, the glass and
  propeller-disc materials are value copies of stock ones). The sounds and the stock materials themselves are not in the pack.
- **Starting values of other game components** on our aircraft and weapons (weapon and missile components of the guns and
  the 20 lb bomb, control surfaces, rigid bodies, the tail hook): copied from a stock part and then overwritten for the most
  part by our own numbers.

These settings remain Shockfront's. They are not covered by this repository's MIT or CC0 terms.

The asset inventory of the released file is in `docs/publishing/pack_asset_report_<version>.txt`. It lists every object in the
pack by type, name and size and shows that the meshes, textures, sprites and materials are ours; it does not compare component
settings, which is why the paragraph above is stated here.

**Faction emblems.** The BDF and PALA faction emblems on the liveries are Shockfront Studios' designs, redrawn here
(`blender/v2/textures/faction_marks.py`: shapes re-entered as coordinates, no game image copied) and used as Shockfront allows
for custom liveries, the same way Steam Workshop liveries use them. You may use and share these liveries freely with the
emblems on them. The emblem designs themselves remain Shockfront's, so our CC0 dedication covers our paintwork, not ownership
of the emblems.

## Tools this mod depends on

| Tool | Author | Used for | Licence / terms |
|---|---|---|---|
| [Blueprinter](https://github.com/nikkorap/NOBlueprinter-Releases) (`com.nikkorap.blueprinter`) 2.2.0 or newer (1.9.17 and earlier: 2.1.1) | nikkorap | Loads the `.nobp` pack into the game; its Unity editor package builds the pack. Required at run time, not included. | MIT |
| [BepInEx](https://github.com/BepInEx/BepInEx) 5 | BepInEx contributors | Plugin loader. Required at run time, not included. | LGPL-2.1 |
| [Harmony](https://github.com/pardeike/Harmony) (ships with BepInEx) | Andreas Pardeike | Method patches in the plugin. Not included. | MIT |
| Unity 2022.3 editor, Blender 5.2 | Unity Technologies, Blender Foundation | Build tools only. The pack carries three compiled shaders of Unity's Universal Render Pipeline (Lit and two fallback shaders), as any Unity asset bundle does; nothing else of them is included. | Their own licences |

## AI tools

- **Claude Code** (Anthropic) wrote the code and the model, texture and build scripts, and ran the builds and tests.
- **fal.ai** hosted the generative models used for part of the art. Each of these endpoints was labelled "Commercial use" on its
  fal.ai model page when checked on 2026-11-13; outputs were generated under fal.ai's terms of service and the terms of each
  model's provider. Every call (endpoint, prompt, output file) is logged in the `fal_manifest.jsonl` files in `assets/`.
  Two generated placard images were edited by hand-written script afterwards to remove logo-like marks
  (`tools/paint_out_marks1910.py`).

| fal endpoint | Provider | Used for |
|---|---|---|
| `fal-ai/nano-banana-2`, `fal-ai/nano-banana-2/edit` | Google | Concept images for detail parts, cockpit panel art |
| `google/nano-banana-2.1`, `google/nano-banana-2.1/edit` | Google | Cockpit panel and texture art (B-25H, GA-25X) |
| `fal-ai/z-image/turbo/tiling` | Tongyi-MAI (Z-Image) | Tiling surface textures (metal, fabric, interior, tyres) |
| `tripo3d/h3.1/image-to-3d` | Tripo | 3D detail parts from concept images (propellers, wheels, engines, turrets, cockpit props) |
| `tripo3d/tripo/remesh` | Tripo | Reducing those parts to game-size meshes |
| `fal-ai/hunyuan-3d/v3.1/pro/image-to-3d` | Tencent Hunyuan | Two trial parts (GA-25X throttle study) |

The MSB-17 uses no new generated art: it reuses the B-17G's tiles and is otherwise procedural.
The A6M2 Zero (1.9.15) uses no new generated art either: its model, liveries, markings, cockpit art and its own cockpit tiles are
made by script; where it has no tile of its own it reuses the Nimrod Mk I's fal tiles (`assets/textures_nimrod`).
The LF-40 Zero (1.9.16) uses no new generated art: its model, liveries, markings, propellers and weapon icon are made by script, and
its surface tiles are the A6M2's script-made tiles or, where the A6M2 has none, the Nimrod Mk I's fal tiles (`assets/textures_nimrod`). Its
propeller blade colours (one dark blade colour and one tip-band colour) are two median colours read as numbers, on the author's PC,
from the game's own CI-22 propeller texture (`blender/lf40/build_textures_lf40.py`); no pixel of a game texture is in the repository
or the pack.
The Me 262 A-1a and the FI-44 Schwalbe (2.0.0) use no new generated art: their models, liveries, markings, cockpit dial faces and
placards, engine art, store paint and weapon icons are made by script (`blender/me262`, `blender/fi44`), with lettering from the mod's own
stroke fonts, except the type names on the Me 262's bombs (see Fonts).
The 1.9.12 additions: the air-brake panels and the MSB-17 light strips are built by script and use no generated art. The four
naval liveries are painted by script (pattern, colours, markings); the naval colours were taken as numbers from the colour
statistics of the game's own naval liveries, and no pixel of a game texture is in them. Two AI-generated tiling dirt textures
are mixed in faintly as weathering:

| File | fal endpoint | Request, seed | Used for |
|---|---|---|---|
| `assets/textures_fd32/fal_raw/naval_grunge.png` | `fal-ai/z-image/turbo/tiling` | `01a1db35-f949-7d73-82d8-c776d797a4a4`, seed 1665911485 | FD-32 "BDF Navy Hex" and "PALA Navy Splinter": weathering at 5 % strength under the pattern |
| `assets/textures_nimrod/fal_raw/naval_grime_d.png` | `fal-ai/z-image/turbo/tiling` | `01a1dbec-9a40-7001-afe4-41618a651a9c`, seed 191204 | Nimrod Mk I "BDF Navy Gray" and "PALA Navy": grime at 5.5 % strength under the pattern and markings |

The prompts are in `assets/textures_fd32/fal_raw/fal_manifest.jsonl` and `assets/textures_nimrod/fal_raw/fal_manifest_1912.jsonl`.
Eight further trial tiles from the same endpoint were generated and discarded; they are not in the repository or the pack.

## Fonts

The text on the Nimrod Mk I cockpit placards and dial faces is drawn by script with Windows system fonts: Arial, Arial Bold,
Bahnschrift, Courier New, Courier New Bold and Consolas Bold; the A6M2 Zero dial faces use Arial and Arial Bold; the type names
on the Me 262's SC 250 / SD 250 bombs use Bahnschrift. The GA-25X surface
tiles use Pillow's built-in default font. No
font file is in this repository or in the pack, only the rendered text.

## References

- **Photographs and public documentation** of the real aircraft were used as visual reference.
- **War Thunder models (Gaijin Entertainment)** of the B-25J, Nimrod Mk I, B-17G and the .50 calibre AN/M2 gun, obtained by the
  mod's author and kept outside this repository, were used as a private reference for shape and proportion. They were looked
  at, measured and in places traced as 2D outlines: fuselage station widths and heights, nose and nacelle profiles, tail and
  fin planform outline tables, window positions, gun mount positions. **No mesh, UV layout, texture or file from War Thunder
  is in this repository or in the pack**; the reference files were never committed.
  - Files that hold numbers taken from those models: `blender/v2/b25h_spec.py`, `blender/nimrod/nimrod_spec.py`,
    `blender/nimrod/nimrod_v140.py`, `blender/b17g/b17g_spec.py`, `blender/b17g/b17g_nacelle.py`,
    `blender/b17g/b17g_nose1817.py`, `blender/b17g/b17g_detail.py`, `blender/b17g/textures/build_textures_b17g.py` (the
    outline of the anti-glare panel), `blender/anm2/anm2_model.py`, `unity/Editor/ANM2Gun.cs`.
  - Scripts that read such a model to measure it or to render it beside ours: `blender/nimrod/measure_wt.py`,
    `blender/anm2/measure_wt_mounts.py`, `blender/b17g/measure_nacelles.py`, `blender/msb1780/outline_msb1780.py`,
    `blender/v2/compare_ref.py`, and the comparison render scripts `blender/render_r180.py`, `blender/nimrod/render_nimrod.py`,
    `blender/nimrod/render_review.py`, `blender/nimrod/render_v140.py`, `blender/anm2/render_anm2.py`,
    `blender/b17g/render_b17g.py`, `blender/b17g/render_nacelles.py`, `blender/b17g/render_proof188.py`. They are included so
    this can be checked; they need a reference file that is not provided, and their output is not in this repository.
- **War Thunder A6M2 model and cockpit (Gaijin Entertainment)** (1.9.15), extracted by the mod's author from their own install and
  kept outside this repository, were looked at and measured (positions, sizes, outlines, a few colours of the cockpit green) as a
  visual and dimensional reference for the A6M2 Zero. No mesh, UV layout, texture or other data of it is in this repository or in
  the pack: every A6M2 shape, texture and marking is generated by the scripts below from our own numbers.
  - Files that name War Thunder or hold numbers measured on that reference: `blender/a6m2/a6m2_spec.py`,
    `blender/a6m2/a6m2_parts.py`, `blender/a6m2/a6m2_fillet_ball.py` (minimum fillet radius from the reference's wing-root bead),
    `blender/a6m2/a6m2_canopy.py`, `blender/a6m2/a6m2_cockpit.py`, `blender/a6m2/a6m2_ck_layout.py`, `blender/a6m2/a6m2_ck_atlas.py`,
    `blender/a6m2/build_a6m2.py`, `blender/a6m2/checks_r8.py` (the sight check compares the reflector edges with the reference's
    collimator glass), `blender/a6m2/textures/build_textures_a6m2.py`, `blender/a6m2/textures/bake_ck_atlas_a6m2.py`,
    `blender/a6m2/textures/make_cockpit_art_a6m2.py`, `blender/a6m2/textures/make_prop_tips_a6m2.py`, `unity/Editor/A6M2Build.cs`.
  - Scripts that render our model at the reference's camera angles or put the two side by side: `blender/a6m2/render_a6m2.py`,
    `blender/a6m2/render_liveries_a6m2.py`, `blender/a6m2/compose_r1.py`. They need the reference renders, which are not provided.
- **LF-40 Zero (1.9.16).** The LF-40 is built on the A6M2's model: `blender/lf40/build_lf40.py` imports the A6M2 generators listed
  above and changes the nose, propellers, canopy, cockpit, wings, gear details and stores, and `unity/Editor/LF40Build.cs` began as a
  copy of `unity/Editor/A6M2Build.cs`. So the A6M2 entry above (the War Thunder A6M2 model and cockpit as a measured reference)
  applies to the LF-40's outer shape as well. The LF-40's own files add no War Thunder numbers: no file under `blender/lf40` or
  `LF40Build.cs` names War Thunder or opens a reference file. Its new shapes are our own, checked against the game's own aircraft
  (FS-12, FS-20, CI-22, KR-67, T/A-30: shapes and colours measured at run time from the author's export of the game; nothing of
  them is in the repository).

- **Me 262 A-1a and FI-44 Schwalbe (2.0.0).** A 3D model of the Me 262 and its cockpit from another game, extracted by the mod's author
  from their own install and kept outside this repository, was looked at and measured as a visual and dimensional reference, as for the
  earlier aircraft above. Files that hold numbers measured on it (station tables, hinge positions, cockpit positions and sizes):
  `blender/me262/me262_spec.py`, `blender/me262/me262_ck_layout.py`, `blender/me262/me262_ck2.py`. No mesh, UV layout, texture or other
  data of it is in this repository or in the pack, and no file of the generators opens it. The FI-44 is built on the Me 262's model
  (`blender/fi44` imports the Me 262 generators, and `unity/Editor/FI44Build.cs` is generated from `unity/Editor/ME262Build.cs` by
  `unity/gen_fi44build.py`), so the same applies to its outer shape; its own changes add no reference numbers.

## Game parts used by name (kitbashed)

As for the other aircraft, the pack names these stock parts through Blueprinter placeholders and the game supplies them at load
(listed here for the LF-40, the Me 262 and the FI-44):

- **LF-40 Zero (1.9.16):** the FS-12 control stick and throttle meshes (`fighter1_joystick`, `fighter1_throttle`) and the FS-12
  cockpit panel art on our panels, the stock pilot and ejection seat, the stock tactical screen display (`tacScreenDisplay`), the
  stock tail hook, the stock flare ejector and the stock EW-1 built-in radar jammer settings, the game's 30 mm round (Gun30mm) for
  its cannon with the game's own 27 mm gun start / loop / stop sounds, stock navigation lights and gear lights, and the game's own
  pylon stores (GPO-N, GPO-500, PAB-250LR, MMR-S3, IRM-S2, AGM-48, AGR-24, PAB-80LR).

- **Me 262 A-1a (2.0.0):** the CI-22's aircraft settings and pilot figure, the T/A-30's jet engine settings, engine sounds and HUD
  extras, stock glass and propeller-disc materials, the game's rocket and 250 kg bomb definitions as the starting point of our own R4M,
  Panzerblitz, SC 250 and SD 250 (our numbers and models replace theirs), a stock gun mount as the starting point of our MK 108 mount.
- **FI-44 Schwalbe (2.0.0):** the FS-12 control stick, throttle and cockpit interior parts, the stock ejection seat material and seat
  settings, the game's twin-jet tactical screen (`tacScreen_Multirole1`) and its HUD, the T/A-30's jet engine settings and sounds, the
  game's 30 mm rotary and 57 mm pod gun data in our gun packs, stock navigation, gear and beacon lights, the stock tail hook, and the
  game's own stores on its stations (IRM-S1, IRM-S2, AGM-48, AGR-18, GPO-500, GPO-N, PAB-250LR, PAB-125, PAB-80LR).

## Names and insignia

B-25 Mitchell, B-17 Flying Fortress, Hawker Nimrod, Mitsubishi A6M Zero (also behind the LF-40 Zero's name and description),
Messerschmitt Me 262 (also behind the FI-44 Schwalbe's name and description), Junkers Jumo, Rheinmetall-Borsig MK 108, R4M, Panzerblitz,
Revi, Nakajima Sakae, North American Aviation, Boeing, Wright, Curtiss-Wright, Rolls-Royce,
Vickers, Hamilton Standard, Bendix, Sperry, Pioneer, Kollsman, Weston, Smiths and other names of real aircraft, engines,
weapons, instruments and manufacturers are used only to identify historical subjects, in the documents, in source comments
and as text on cockpit placards and dial faces. Historical serials and unit markings on the liveries are there for period accuracy, and so are the
national insignia of real air forces on the historical liveries and instrument faces (RAF roundel and fin flash, US
star-and-bar, the US Army Air Forces crest, the Japanese hinomaru on the A6M2's IJN Grey-White livery, the German
national crosses on the Me 262's JG 7 livery). You may use and share the liveries with them; the names and insignia themselves
remain their owners', and this mod is not affiliated with or endorsed by any of them.
