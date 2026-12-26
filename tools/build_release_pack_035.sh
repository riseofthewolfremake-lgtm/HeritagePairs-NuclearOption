#!/usr/bin/env bash
# build_release_pack_035.sh <version> <0.35 Blueprinter project dir> <Unity.exe>
# Builds the plugin and the pack for game 0.35 (GAME035 symbol) and stops on the first thing that is wrong:
#   - <version> must be set in FamilyBuild.cs (0.35 view: FamilyVersion, InstrumentsDll), Plugin.cs, AssemblyInfo.cs and the two companion plugins;
#   - the plugin is built from the PUBLIC view of the source (tools/make_public_tree.py --src), so the published source gives the same DLL;
#   - no dev switch (HP_DEV*): the pack goes to nuclearoption-ref\build\heritage_pairs and its FAMILY PACK line must not say DEV;
#   - ship gate (2026-12-24, 1.9.18; no aircraft is gated since 2.0.0): an aircraft in FamilyBuild.ShipGated is allowed only when FAMILY CHECKS says "<key> not built (release: ship
#     gate)" for it; every released aircraft must say CHECK ALL PASS; the pack must list exactly FamilyBuild.ReleasedKeys;
#   - FI44Build.cs == unity/gen_fi44build.py output, with the gear margin 0.34 / 0.31;
#   - every plugin of the source (each BepInPlugin GUID) is in the DLL, the wing solver piece on by default; meta.json says gameVersion 0.35.
# On the author's PC it also saves the 0.35 check tables to $HP_STUDY/t035 and puts the 0.34.6 tables back into unitylogs (the offline tests read
# them); skipped where those private inputs do not exist. Installs nothing, never touches the game. Evidence: unitylogs/release_pack_<version>_evidence.txt.
# The EditorPrefs dev switch (FamilyBuild.EnableDevPack) cannot be seen from here: the FAMILY PACK line without DEV is the check for it.
set -e
VER=${1:?version, e.g. 2.0.0}; BPROJ=${2:?0.35 Blueprinter project dir}; UEXE=${3:?Unity.exe}
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REF=/c/Users/User/nuclearoption-ref
PROJ="$BPROJ/Assets"
DLLD="$REF/build/instruments_$VER"; OUT="$REF/build/heritage_pairs"
LOG="$REF/unitylogs/family_build_release_$VER.log"; EV="$REF/unitylogs/release_pack_${VER}_evidence.txt"; UO="$REF/unitylogs/release_pack_${VER}_out.txt"
die() { echo "FAILED: $*"; echo "FAILED: $*" >> "$EV"; exit 1; }
say() { echo "$*" | tee -a "$EV"; }
h() { sha256sum "$1" | cut -c1-12; }
eds() { for f in "$ROOT"/unity/Editor/*.cs; do echo "$(basename "$f") $(h "$f")"; done; }
: > "$EV"
RCNOTE=""
# (2026-12-23) 0.34.6 check-table restore after the 0.35 Unity run (header note)
STUDY="${HP_STUDY:-$REF/study/release_pack_$VER}"; T0346_REF=""; T0346_LOG=""
TABLES_PENDING=0
restore_one() {   # <key> <log prefix> <builder>: rebuild one 0.34.6 table, compare with the reference, copy into unitylogs, compare again
  local f="${1}_check_table.txt"
  [ -f "$T0346_REF/$f" ] || { echo "0.34.6 table reference missing: $T0346_REF/$f" | tee -a "$EV"; return 1; }
  python "$REF/tools/unity035/table_from_log.py" "$T0346_LOG" "$2" "$(head -1 "$T0346_REF/$f")" "$3" > "$STUDY/t0346/$f" 2>> "$EV" || return 1
  cmp -s "$STUDY/t0346/$f" "$T0346_REF/$f" || { echo "0.34.6 table rebuild differs from the reference: $f" | tee -a "$EV"; return 1; }
  cp "$STUDY/t0346/$f" "$REF/unitylogs/$f"
  cmp -s "$REF/unitylogs/$f" "$T0346_REF/$f" || { echo "unitylogs/$f is not the 0.34.6 table" | tee -a "$EV"; return 1; }
}
restore_0346_tables() {
  TABLES_PENDING=0
  [ -n "$T0346_REF" ] || return 0
  local bad=0 f
  mkdir -p "$STUDY/t035" "$STUDY/t0346"
  for f in "$REF"/unitylogs/*_check_table.txt; do cp "$f" "$STUDY/t035/"; done
  restore_one a6m2 "[B25H] A6M2 " A6M2Build || bad=$((bad+1))
  restore_one b17g "[B25H] B17G " B17GBuild || bad=$((bad+1))
  restore_one b25h "[B25H] " B25HBuild || bad=$((bad+1))
  restore_one fd32 "[B25H] FD32 " FD32Build || bad=$((bad+1))
  restore_one fi44 "[B25H] FI44 " FI44Build || bad=$((bad+1))
  restore_one ga25x "[GA25X] " GA25XBuild || bad=$((bad+1))
  restore_one lf40 "[B25H] LF40 " LF40Build || bad=$((bad+1))
  restore_one me262 "[B25H] ME262 " ME262Build || bad=$((bad+1))
  restore_one msb1780 "[B25H] MSB17 " MSB1780Build || bad=$((bad+1))
  restore_one nimrod "[B25H] NIMROD " NimrodBuild || bad=$((bad+1))
  if [ "$bad" = 0 ]; then echo "0.34.6 TABLES RESTORED: unitylogs check tables byte-identical to $T0346_REF; 0.35 tables saved in $STUDY/t035" | tee -a "$EV"; return 0; fi
  echo "0.34.6 TABLES NOT RESTORED ($bad failed, see above); 0.35 tables in $STUDY/t035" | tee -a "$EV"; return 1
}
on_exit() { if [ "$TABLES_PENDING" = 1 ]; then restore_0346_tables || true; fi; }
trap on_exit EXIT
[ -d "$PROJ" ] || die "no Assets folder in $BPROJ"
[ -f "$UEXE" ] || die "no Unity editor at $UEXE"
case "$(cd "$BPROJ" && pwd)" in "$REF/BlueprinterProject/Blueprinter-Editor") die "that is the 0.34.6 project";; esac
# version in all four places (2026-12-21: FamilyBuild.cs read through its 0.35 view, see the header)
FB="$REF/build/familybuild_view035_$VER.cs"
python "$ROOT/tools/game035_view.py" view035 "$ROOT/unity/Editor/FamilyBuild.cs" > "$FB" || die "FamilyBuild.cs 0.35 view"
grep -q "public const string FamilyVersion = \"$VER\";" "$FB" || die "FamilyBuild FamilyVersion is not $VER"
grep -q "build\\\\instruments_$VER\\\\B25H.Instruments.dll\"" "$FB" || die "FamilyBuild InstrumentsDll does not name build\\instruments_$VER"
grep -q "BepInPlugin(\"b25h.instruments\", \"Heritage Pairs Instruments\", \"$VER\")" "$ROOT/src/B25H.Instruments/Plugin.cs" || die "Plugin.cs version is not $VER"
grep -q "AssemblyInformationalVersion(\"$VER\")" "$ROOT/src/B25H.Instruments/AssemblyInfo.cs" || die "AssemblyInfo.cs version is not $VER"
grep -q "AssemblyVersion(\"$VER.0\")" "$ROOT/src/B25H.Instruments/AssemblyInfo.cs" || die "AssemblyVersion is not $VER.0"
for f in Port035Blueprinter WingSolver035; do grep -qE "BepInPlugin\(.*\"$VER\"\)" "$ROOT/src/B25H.Instruments/$f.cs" || die "$f.cs version is not $VER"; done
# ship gate: the gated keys of FamilyBuild.cs (none, or aircraft that must report "not built")
GATED=$(grep -v '^ *//' "$FB" | sed 's#   // .*##' | grep -oE 'new GatedAircraft\("[A-Z0-9]+"' | sed 's/.*"\(.*\)"/\1/' | sort -u)
RELEASED=$(grep 'ReleasedKeys = {' "$FB" | sed 's/.*{//;s/}.*//;s/[" ]//g' | tr ',' '\n' | sort)
[ -n "$RELEASED" ] || die "no ReleasedKeys in FamilyBuild.cs"
# FI-44 generator output and gear-break margin (2026-12-21)
grep -qE '^GEAR_MARGIN = True\b' "$ROOT/unity/gen_fi44_r7.py" || die "unity/gen_fi44_r7.py GEAR_MARGIN is not True (FI-44 gear-break margin)"
python "$ROOT/unity/gen_fi44build.py" --check > /dev/null || die "FI44Build.cs differs from unity/gen_fi44build.py output"
grep -q 'GearMainMaxComp = 0.34f' "$ROOT/unity/Editor/FI44Build.cs" && grep -q 'GearNoseMaxComp = 0.31f' "$ROOT/unity/Editor/FI44Build.cs" || die "FI44Build.cs lacks the gear margin 0.34 / 0.31"
# 0.35 wing solver fix (2026-12-21; WingSolver035.cs, live probes P1-P4 in its handover)
WS="$ROOT/src/B25H.Instruments/WingSolver035.cs"
[ -f "$WS" ] && [ -f "$ROOT/src/B25H.Instruments/FI44WingSolverKey.cs" ] || die "WingSolver035.cs / FI44WingSolverKey.cs missing (0.35 wing solver passes)"
# (2026-12-22) HP_RC=1 builds a release CANDIDATE for the live probes while AutoOn is still false: the guard is
# recorded in the evidence instead of stopping, and the last line says RELEASE CANDIDATE, NOT FOR UPLOAD. The real release run (no HP_RC)
# keeps the guard: a pack built with HP_RC=1 must never be frozen as the release; rebuild after AutoOn = true.
if ! grep -q 'public const bool AutoOn = true;' "$WS"; then
  [ "${HP_RC:-}" = 1 ] || die "WingSolver035Math.AutoOn is not true: the 0.35 wing solver fix is Off by default (set it only after its live probes P1-P4 pass)"
  RCNOTE="RC: WingSolver035Math.AutoOn is false (probes P1-P4 pending); the wing solver piece is Off unless its cfg says On"
fi
# one Unity on this project only
BPW=$(cygpath -w "$BPROJ" | tr '[:upper:]' '[:lower:]')
if powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='Unity.exe'\" | ForEach-Object { \$_.CommandLine }" | tr '[:upper:]' '[:lower:]' | tr '/' '\\' | grep -qF "$BPW"; then die "a Unity editor has this project open"; fi
# (2026-12-23, "Follow 0.35 stock") the editor must load the same Assembly-CSharp as Packages/nuclearoption: a stale read-only copy in
# Library/ScriptAssemblies (0.35.1, 0ecddbfa09f8, found 2026-12-23) has no Laser.damageTickRate, so the 0.5 s stock tick cannot be saved and
# the laser rows fail. Fix: chmod u+w that file, copy the Packages one over it, chmod a-w (as in the 0.34.6 project, where the two are equal).
SA="$BPROJ/Library/ScriptAssemblies/Assembly-CSharp.dll"; PA="$BPROJ/Packages/nuclearoption/Assembly-CSharp.dll"
if [ -f "$SA" ] && ! cmp -s "$SA" "$PA"; then die "Library/ScriptAssemblies/Assembly-CSharp.dll ($(sha256sum "$SA" | cut -c1-12)) is not Packages/nuclearoption/Assembly-CSharp.dll ($(sha256sum "$PA" | cut -c1-12)): stale game types in the editor"; fi
RSP="$PROJ/csc.rsp"
if [ -f "$RSP" ] && [ "$(tr -d '\r' < "$RSP")" != "-define:GAME035" ]; then die "$RSP exists with other content"; fi
printf -- '-define:GAME035\n' > "$RSP"
# (2026-12-22) only this version's pack: $OUT holds every older release pack (1.0.0 on), most of them frozen nowhere else
rm -f "$LOG" "$OUT/Heritage Pairs_$VER.nobp" "$OUT"/install/HeritagePairs/*.nobp "$OUT/install/HeritagePairs/B25H.Instruments.dll" "$OUT/install/HeritagePairs/meta.json"
PUBSRC="$REF/build/public_src_$VER"; rm -rf "$PUBSRC"
python "$ROOT/tools/make_public_tree.py" --src "$PUBSRC" || die "public source view"
bash "$PUBSRC/tools/build_instruments.sh" "$DLLD"
grep -aq 'b25h.port035.wingsolver' "$DLLD/B25H.Instruments.dll" || die "the built DLL has no WingSolver035 plugin (GUID b25h.port035.wingsolver)"
grep -aq 'FI44WingSolverKey' "$DLLD/B25H.Instruments.dll" || die "the built DLL has no FI44WingSolverKey class"
# (2026-12-26, 2.0.0) every plugin the source declares is in the DLL (the ME262* pieces have no GUID of their own: ScanME262 is their entry)
GUIDS=$(grep -hoE '^ *\[BepInPlugin\("[^"]+"' "$ROOT"/src/B25H.Instruments/*.cs | sed 's/.*"\(.*\)"/\1/' | sort -u)
for g in $GUIDS ScanME262; do grep -aqF "$g" "$DLLD/B25H.Instruments.dll" || die "the built DLL lacks $g"; done
say "plugins in the DLL: $(echo $GUIDS)"
for k in $GATED; do
  if grep -aqi "$k" "$DLLD/B25H.Instruments.dll" || tr -d '\000' < "$DLLD/B25H.Instruments.dll" | grep -aqi "$k"; then die "the built DLL names the gated aircraft $k"; fi
done
mkdir -p "$PROJ/Editor"
cp "$ROOT"/unity/Editor/*.cs "$ROOT"/unity/Editor/B25HTools.Editor.asmdef "$PROJ/Editor/"
E0=$(eds)
[ -n "$RCNOTE" ] && say "$RCNOTE"
say "game 0.35 RELEASE pack $VER; project $BPROJ; editor $UEXE; git $(git -C "$ROOT" rev-parse --short HEAD) $(git -C "$ROOT" status --porcelain | wc -l) uncommitted"
say "builders: $(echo "$E0" | tr '\n' ' ')"
say "dll $(h "$DLLD/B25H.Instruments.dll"); start $(date '+%F %T')"
if [ -n "$T0346_REF" ]; then [ -f "$REF/tools/unity035/table_from_log.py" ] && [ -f "$T0346_LOG" ] && [ -d "$T0346_REF" ] || die "0.34.6 table restore inputs missing (table_from_log.py, $T0346_LOG, $T0346_REF)"; fi
TABLES_PENDING=1
set +e
env -u HP_DEV -u HP_DEV_A6M2 -u HP_DEV_OUT -u HP_DEV_A6M2_OUT -u HP_DEV_DLL -u HP_DEV_A6M2_DLL -u HP_RELEASE_OUT \
  "$UEXE" -batchmode -nographics -quit -projectPath "$(cygpath -w "$BPROJ")" -logFile "$(cygpath -w "$LOG")" -executeMethod B25HTools.FamilyBuild.BuildAll
echo "exit: $?" > "$UO"
set -e
say "end $(date '+%F %T'), unity $(head -1 "$UO")"
grep -E "error CS|CHECK FAIL|FAMILY|GAME035|SHIP GATE" "$LOG" | cut -c1-900 | tee -a "$EV" || true
head -1 "$UO" | grep -q 'exit: 0' || die "Unity exit code"
[ "$(grep -c '^COMMAND LINE ARGUMENTS:' "$LOG")" = 1 ] || die "the log holds more than one Unity instance"
grep -qE "error CS|Scripts have compiler errors|another Unity instance" "$LOG" && die "compile error or overlap"
grep -q 'script compilation time' "$LOG" || die "no script compilation in this run"
grep -q '\[B25H\] GAME035 build: game 0.35 data names' "$LOG" || die "no GAME035 marker"
[ "$(eds)" = "$E0" ] || die "a builder changed during the build"
for f in "$ROOT"/unity/Editor/*.cs; do cmp -s "$f" "$PROJ/Editor/$(basename "$f")" || die "project holds another $(basename "$f")"; done
FAM=$(grep 'FAMILY CHECKS' "$LOG" | tail -1 | sed 's/.*FAMILY CHECKS//')
for k in $GATED; do   # each gated aircraft must be reported as not built; its entry is then taken out of the line
  echo "$FAM" | grep -qF "$k not built (release: ship gate)" || die "FAMILY CHECKS does not say '$k not built (release: ship gate)'"
  FAM=${FAM//"$k not built (release: ship gate)"/}
done
echo "$FAM" | grep -qiE 'FAIL|dev|not built' && die "FAMILY CHECKS holds a FAIL, a dev entry or an unbuilt aircraft"
AIRCRAFT="B25H GA25X NIMROD FD32 B17G MSB17 A6M2 LF40 ME262 FI44"; NWANT=10
for k in $AIRCRAFT; do echo "$FAM" | grep -qE "(^| )$k CHECK ALL PASS" || die "FAMILY CHECKS: $k is not CHECK ALL PASS"; done
[ "$(echo "$FAM" | grep -o 'CHECK ALL PASS' | wc -l)" = "$NWANT" ] || die "FAMILY CHECKS: not $NWANT CHECK ALL PASS"
PK=$(grep 'FAMILY PACK' "$LOG" | tail -1)
echo "$PK" | grep -q 'DEV' && die "FAMILY PACK line says DEV"
echo "$PK" | grep -q "FAMILY PACK heritage_pairs $VER:" || die "FAMILY PACK line is not version $VER"
LISTED=$(echo "$PK" | sed -n 's/.*definitions \[\([^]]*\)\].*/\1/p' | tr -d ' ' | tr ',' '\n' | sort)
[ "$LISTED" = "$RELEASED" ] || die "the pack's definitions are not exactly ReleasedKeys: $(echo $LISTED)"
say "definitions: $(echo $LISTED); gated and absent: $(echo $GATED)"
INST="$OUT/install/HeritagePairs"
cmp "$INST/B25H.Instruments.dll" "$DLLD/B25H.Instruments.dll" || die "install folder DLL"
grep -q "\"version\": \"$VER\"" "$INST/meta.json" || die "meta.json version"
grep -q '"gameVersion": "0.35"' "$INST/meta.json" || die "meta.json gameVersion is not 0.35"
sha256sum "$INST"/* | tee -a "$EV"
restore_0346_tables || die "0.34.6 check tables not restored after the 0.35 build"
if [ -n "$RCNOTE" ]; then say "RELEASE CANDIDATE OK $VER (HP_RC=1, NOT FOR UPLOAD: $RCNOTE)"; else
say "RELEASE PACK OK $VER (not yet tried in the game: freeze it, zip it, install the zip and run the smoke test)"
fi
