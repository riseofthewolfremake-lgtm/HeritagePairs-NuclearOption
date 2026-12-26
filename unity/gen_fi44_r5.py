"""FI-44 R5 (2026-12-20, damage round, dev only, ship-gated; docs/fi44_design.md 11, 13 R5): called once from unity/gen_fi44build.py generate()
after gen_fi44_r4.apply. The R5 art (blender/fi44/fi44_internals.py: turbofan cores, gun-pack bay, sensor head, hook beam, battery, stab spigot)
reaches the prefab through the reused Me 262 R5 path (contract r5.objects: render only, children of their part; R5Internals already on). The
armour and self-sealing values are the Me 262 R5 ones the copy already carries (root pierceArmor 30, fus_nose 20, template tolerances kept, tank
leak x0.5 / ignition x1.5; their CHECK rows pass since R0). This step adds the FI-44 R5 CHECK rows only: no component, value or plugin change.

The object list and the budgets are COPIED here as literals (the generator also runs on a temp copy of unity/ without the assets,
tools/stub_tests_035_port.py); tools/stub_tests_fi44_r5.py compares them with the model contract and the model check report.
"""

# (object, owning AeroPart as the CHECK names it: root = "FI44"), from assets/model_fi44/fi44_contract.json fi44.r5.objects (2026-12-20)
NEW_OBJECTS = [('turbofan_L', 'nacelle_L'), ('turbofan_R', 'nacelle_R'), ('int_fus_nose', 'fus_nose'), ('sensor_box', 'fus_nose'),
               ('hook_beam', 'fus_rear'), ('battery', 'fus_rear'), ('stab_spigot', 'fus_tail')]
TRI_BUDGET = 13000          # the seven objects (model 11,8xx tris; Unity counts the same triangles after the FBX import)
CONTRACT_R5_OBJECTS = 42    # contract r5.objects count after R5 (the Me 262 40 - 2 stab-root seams - 2 Jumo cores + 6 FI-44 objects)
MODEL_ROWS = 16             # check_fi44_r5.py rows on the R5 art (5 of them are the break-face rows C1 / C10 / C11 / C8 / C6)


def consts():
    objs = ', '.join(f'("{n}", "{p}")' for n, p in NEW_OBJECTS)
    return ('        // R5 numbers (copied by unity/gen_fi44_r5.py; tools/stub_tests_fi44_r5.py compares them with the model contract / check report)\n'
            f'        static readonly (string, string)[] R5NewObjects = {{ {objs} }};\n'
            f'        public const int R5TriBudget = {TRI_BUDGET}, R5ModelRows = {MODEL_ROWS};\n')


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R5: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    rep('        // R4 numbers (copied by unity/gen_fi44_r4.py; tools/stub_tests_fi44_r4.py compares them with the reports)\n',
        consts() + '        // R4 numbers (copied by unity/gen_fi44_r4.py; tools/stub_tests_fi44_r4.py compares them with the reports)\n')
    rep('                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n',
        rd('fi44_r5_check.cs') + '                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n')
    rep('$"{n} objects (R1: the Me 262 40 less the two stab-root seam strips the all-moving tail replaced), materials {matsOk}"',
        '$"{n} objects (R1: the Me 262 40 less the two stab-root seam strips the all-moving tail replaced; R5: the Jumo cores out, 6 FI-44 objects in = 42), materials {matsOk}"')
    # 2026-12-20 (R5 review): the old internals row (copied from the Me 262, n >= 38 after R1) asks for exactly the contract count since R5:
    # 38 R1 objects - the 2 Jumo cores + the 6 new FI-44 objects = 42 (int_fus_nose is rebuilt in place)
    rep('bad.Count == 0 && matsOk && n >= 38, $"{n} objects (R1:', f'bad.Count == 0 && matsOk && n == {CONTRACT_R5_OBJECTS}, $"{{n}} objects (R1:')
    for need in ('R5NewObjects', 'R5 FI-44 internals (design 11)', 'R5 probe D1 prep', 'R5 model check (blender/fi44/check_fi44_r5.py'):
        assert need in s, 'R5: missing ' + need
    return s
