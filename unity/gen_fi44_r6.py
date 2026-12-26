"""FI-44 R6 (2026-12-18, liveries; docs/fi44_design.md 9, 13 R6): called once from unity/gen_fi44build.py generate() after gen_fi44_r3.apply.

The livery rows come from blender/fi44/fi44_liv.py (read at generation time): the ready rows (fi44_liv.BUILT, PALA first, PALA Desert Splinter =
the default and the paint material's base texture) + any R1 placeholder rows (fi44_liv.PLACEHOLDER; empty since the BDF step 2026-12-18:
all eight design 9 rows, 4 PALA then 4 BDF). The
textures / table / atlas manifest are written by `python blender/fi44/run_fi44_r6.py --install` into assets/textures_fi44 (fi44_livery_<key>.png,
fi44_liveries.json, fi44_skin_m.png, fi44_atlas_manifest.json). BDF step: set the BDF rows ready in fi44_liv.py, run run_fi44_r6.py --install,
then `python unity/gen_fi44build.py` (the rows here follow; the placeholder row drops out when PLACEHOLDER is emptied).

  1 R0Liveries = the R6 rows (file keys keep the me262_ prefix: in-pack names are fi44_ through Own(), as R0 / R1)
  2 one LiveryData asset per row ({Own(file)}.asset; the R0 path named them per faction, which four PALA rows would overwrite)
  3 the baked fi44_skin_m (metal / smoothness, full size) instead of the flat 90-alpha map
  4 R1 review shots: the BDF row = the last row; CHECK rows that counted 2 placeholder rows count the table; new R6 rows (fi44_r6_check.cs)
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FI44 = os.path.join(os.path.dirname(HERE), 'blender', 'fi44')


def rows():
    if FI44 not in sys.path:
        sys.path.insert(0, FI44)
    import fi44_liv as LV
    out = [(f'me262_livery_{k}', LV.SCHEMES[k]['name'], LV.SCHEMES[k]['faction']) for k in LV.BUILT]
    out += [(ph['texture'][:-4].replace('fi44_', 'me262_', 1), ph['name'], ph['faction']) for k, ph in LV.PLACEHOLDER.items()]
    return out, sum(1 for k in LV.BUILT if LV.SCHEMES[k]['faction'] == 'PALA'), sum(1 for k in LV.BUILT if LV.SCHEMES[k]['faction'] == 'BDF')


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R6: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    R, npala, nbdf = rows()
    a = s.index('        public static readonly (string file, string label, string side)[] R0Liveries = {')
    b = s.index('};', a) + 2
    body = ',\n'.join(f'            ("{f}", "{l}", "{sd}")' for f, l, sd in R)
    s = (s[:a] + '        // R6 (2026-12-18, unity/gen_fi44_r6.py): the liveries baked on the FI-44 atlas (blender/fi44/run_fi44_r6.py), rows from blender/fi44/fi44_liv.py:\n'
         '        // design 9 order: the PALA rows (PALA Desert Splinter = the default), then the BDF rows (BDF Gray Camo = the BDF default)\n'
         '        public static readonly (string file, string label, string side)[] R0Liveries = {\n' + body + ' };\n'
         f'        public const int R6PalaRows = {npala};                                  // R6: baked PALA rows (fi44_liv.BUILT)\n'
         f'        public const int R6BdfRows = {nbdf};                                   // R6 BDF step: baked BDF rows (fi44_liv.BUILT)' + s[b:])
    rep('                var p = $"{Folder}/Liveries/fi44_placeholder_{side.ToLowerInvariant()}.asset";\n',
        '                var p = $"{Folder}/Liveries/{Own(file)}.asset";   // R6: one asset per row (four PALA rows)\n')
    rep('            tex["me262_skin_m"] = FlatTex("me262_skin_m", new Color32(0, 0, 0, 90));\n',
        '            tex["me262_skin_m"] = ImportTex(FiTex("me262_skin_m"), "me262_skin_m");   // R6: baked metal / smoothness, full size (build_textures_fi44.py)\n')
    rep('            foreach (var (lv, tag) in new[] { (R0Liveries[0].file, "pala"), (R0Liveries[1].file, "bdf") })',
        '            foreach (var (lv, tag) in new[] { (R0Liveries[0].file, "pala"), (R0Liveries[R0Liveries.Length - 1].file, "bdf") })   // R6: BDF = the last row')
    rep('                        if (!R6Liveries && (prm.liveries.Count != 2 || fac.Distinct().Count() != 2)) bad.Add($"liveries {prm.liveries.Count} [{string.Join(",", fac)}]");',
        '                        if (!R6Liveries && (prm.liveries.Count != R0Liveries.Length || fac.Distinct().Count() != 2)) bad.Add($"liveries {prm.liveries.Count} [{string.Join(",", fac)}]");   // R6: the table')
    rep('{(R6Liveries ? "liveries: see the R6 rows" : "2 placeholder liveries (one BDF, one PALA)")}',
        '{(R6Liveries ? "liveries: see the R6 rows" : $"{R0Liveries.Length} liveries, both factions (FI-44 R6 rows)")}')
    rep('                    foreach (var f in new[] { "fi44_skin_n", "fi44_skin_ao", "fi44_skin_lines", "fi44_livery_pala_desert", "fi44_livery_bdf_mattegrey" })',
        '                    foreach (var f in new[] { "fi44_skin_n", "fi44_skin_ao", "fi44_skin_lines", "fi44_skin_m" }.Concat(R0Liveries.Select(x => Own(x.file))))   // R6: the baked rows')
    rep('''                    R("R1e livery names: PALA Desert first, BDF Matte Gray, no 'Placeholder'",
                        R0Liveries.Length == 2 && R0Liveries[0].label == "PALA Desert" && R0Liveries[1].label == "BDF Matte Gray", string.Join(", ", R0Liveries.Select(x => x.label)));''',
        '''                    R("R1e livery names (R6: the baked rows, PALA Desert Splinter first, a BDF row last), no 'Placeholder'",
                        R0Liveries[0].label == "PALA Desert Splinter" && R0Liveries.Last().label.StartsWith("BDF") && !R0Liveries.Any(x => x.label.Contains("Placeholder")), string.Join(", ", R0Liveries.Select(x => x.label)));''')
    rep('                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n',
        rd('fi44_r6_check.cs') + '                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n')
    for gone in ('"PALA Desert", "PALA")', 'fi44_placeholder_', 'fi44_livery_pala_desert"'):
        assert gone not in s, 'R6: placeholder code left: ' + gone
    return s
