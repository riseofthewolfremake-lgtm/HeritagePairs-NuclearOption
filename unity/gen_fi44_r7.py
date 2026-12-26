"""FI-44 R7 AI round (2026-12-20, offline, dev only, ship-gated; docs/fi44_design.md 13 R7). Called once from unity/gen_fi44build.py
generate() after gen_fi44_r5.apply.

Why (game 0.35.2, pack 035g, study\\fi44_0352_test\\logs\\LogOutput_s2_end.log, MEASURED):
- H3 AI landing at Agrapol (heavy custom load, t 1516.1): both mains broke at touchdown, compression 0.3027 / 0.3022 > maxCompression 0.30,
  61.3 m/s, sink 6.8 m/s at ralt 1 m ("BUG BREAKWHEEL ... gear_main_L_sprung / _R_sprung").
- H3 AI launches from hangar_R1 (Hyperion lift, t 1581.5 and 1803.3): a main leg broke on the lift at 2.4 / 2.7 m/s taxi, compression
  0.313 / 0.3027 > 0.30 (contact elevator_R); the AI then sat stuck and bailed out (AIPilotTaxiState.Disembark).
Game rule (decompile 0.35 LandingGear.cs:599-626): compression = suspensionTravel - ray hit distance; the leg breaks when compression >
maxCompression. Stock jets (0.35 export, LandingGear): maxCompression 0.4-0.75 m on 0.53-1.0 m travel; the FI-44 legs (Me 262-derived art)
have 0.35 m main / 0.32 m nose travel and broke at 0.30 / 0.28.

Flag (generator level; default False until 2026-12-21, then ON for the dev packs fi44_r7 / 035j, FI-44 being ship-gated): with it off this step returns the text UNCHANGED, so FI44Build.cs, the 0.34.6 view and every
pack-evidence row stay byte-identical. With it on:
  GEAR_MARGIN  main maxCompression 0.30 -> 0.34, nose 0.28 -> 0.31 (1 cm under the travel each), plus one CHECK row.
What it cannot do (INFERRED, tools/flightmodel/fi44_drop.py, lift 1 g): it moves the break sink rate from 6.7 to 7.5 m/s at 6,600 kg and
from 5.8 to 6.5 m/s at 8,100 kg; the 6.8 m/s H3 touchdown at ~8 t would still break a leg. A longer stroke needs the bump stop /
cast point moved up in the art (not done). No visual change: maxCompression is only the break threshold.

    tools/stub_tests_fi44_r7.py tests both paths (off = identity, on = the two constants + the row) and the failure path (moved anchor).
"""

GEAR_MARGIN = True                     # 2026-12-21 integrator: ON for dev packs fi44_r7 / 035j (FI-44 is ship-gated, dev only); its live probe is the
                                       # H3 / hangar_R1 rerun (stub header). Set back to False if that probe fails.
MAIN_MAXCOMP, NOSE_MAXCOMP = 0.34, 0.31
MAIN_TRAVEL, NOSE_TRAVEL = 0.35, 0.32  # FI44Build GearMainTravel / GearNoseTravel (R1e / R4 values; the CHECK row re-reads the prefab)

MAIN_OLD = ('        public const float GearMainK = 600000f, GearMainC = 35000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   '
            '// R1e: back to R1c (R1d 800k / 50k, R1b 450k / 30k; gen_fi44_r1e.py 3)\n')
NOSE_OLD = ('        public const float GearNoseK = 310000f, GearNoseC = 19000f, GearNoseTravel = 0.32f, GearNoseMaxComp = 0.28f;   '
            '// R4 (design 8): was 250k / 15k; arrest slap-down 0.29 -> 0.25 m (fi44_hook.py)\n')
ROW_ANCHOR = '                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n'

ROW = ('                {   // FI-44 R7 gear margin (unity/gen_fi44_r7.py GEAR_MARGIN; 035g H3: legs broke at 0.3027 / 0.313 > 0.30)\n'
       '                    var lgR7 = inst.GetComponentsInChildren<LandingGear>(true);\n'
       '                    var badR7 = lgR7.Where(l => { float mc = (float)G(l, "maxCompression"), tr = (float)G(l, "suspensionTravel"); '
       'bool nz = !(bool)G(l, "braked"); return !Near(mc, nz ? GearNoseMaxComp : GearMainMaxComp) || !(mc < tr); }).Select(l => l.name).ToList();\n'
       '                    R($"R7 gear margin: maxCompression main {GearMainMaxComp} (travel {GearMainTravel}), nose {GearNoseMaxComp} (travel {GearNoseTravel}); '
       'each under its travel (stock jets 0.4-0.75 m)",\n'
       '                        lgR7.Length == 3 && badR7.Count == 0,\n'
       '                        string.Join(", ", lgR7.Select(l => $"{l.name} maxComp {G(l, "maxCompression")} travel {G(l, "suspensionTravel")}")));\n'
       '                }\n')


def apply(s, rd=None, gear_margin=None):
    """the FI44Build text after the R7 AI step; gear_margin overrides the module flag (stub only)"""
    on = GEAR_MARGIN if gear_margin is None else gear_margin
    if not on:
        return s

    def rep(a, b):
        nonlocal s
        assert s.count(a) == 1, f'R7: expected 1 x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    assert MAIN_MAXCOMP < MAIN_TRAVEL and NOSE_MAXCOMP < NOSE_TRAVEL, 'R7: maxCompression must stay under the travel'
    rep(MAIN_OLD, MAIN_OLD.replace('GearMainMaxComp = 0.30f;', f'GearMainMaxComp = {MAIN_MAXCOMP:.2f}f;').rstrip('\n')
        + '; R7 (2026-12-20): maxCompression 0.30 -> 0.34 (gen_fi44_r7.py)\n')
    rep(NOSE_OLD, NOSE_OLD.replace('GearNoseMaxComp = 0.28f;', f'GearNoseMaxComp = {NOSE_MAXCOMP:.2f}f;').rstrip('\n')
        + '; R7 (2026-12-20): maxCompression 0.28 -> 0.31 (gen_fi44_r7.py)\n')
    rep(ROW_ANCHOR, ROW + ROW_ANCHOR)
    return s
