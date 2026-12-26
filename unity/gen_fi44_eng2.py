"""FI-44 ENG2 (2026-12-24 user review: static fans, poor engine rear; dev only, ship-gated): called once from unity/gen_fi44build.py generate()
after gen_fi44_r7.apply. The art is blender/fi44/fi44_engine2.py on its own atlas (build_textures_fi44_engine.py); this step adds the FI44_engine
material and the two fading fan materials, sets up the blurred fan layers (off in the prefab) and adds one CHECK row. No component, value or flight change: the Turbojets, JetNozzles
and nozzle_exit points are untouched. The spinning is the plugin piece src/B25H.Instruments/FI44Fans.cs (Auto = On).

BLADES / TIP_R / FAN_U / FAN_V are copied literals (the generator also runs without the art folder); tools/stub_tests_fi44_eng2.py compares them with fi44_spec / fi44_engine2.
"""
BLADES = 22
FAN_U, FAN_V = (0.34, 0.22), 0.21      # fi44_engine2.FAN_U / FAN_V: where the fan_blur UVs lie; the materials map them onto half of fi44_fan_b
AHEAD = 0.022          # m: the layers in front of the blades (leading edges at +0.058, disc rim at +0.039 of the fan origin)
TIP_R = 0.2300          # built metres: ENG2_FAN tip_r 0.2262 x K 1.017 = 0.23005


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'ENG2: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    rep('        static void R3Materials(Shader lit)\n', rd('fi44_eng2_methods.cs')
        + f'        public const int Eng2Blades = {BLADES}; public const float Eng2TipR = {TIP_R:.4f}f, Eng2BlurAhead = {AHEAD}f;   // tools/stub_tests_fi44_eng2.py: == fi44_spec.ENG2_FAN\n'
        + f'        static readonly Vector2 Eng2FanScale = new Vector2(1f / {FAN_U[1]}f, 0.5f / {FAN_V}f); static Vector2 Eng2FanOffset(int row) => new Vector2(-{FAN_U[0]}f / {FAN_U[1]}f, 0.5f * row);   // == fi44_engine2.fan_st\n\n'
        + '        static void R3Materials(Shader lit)\n')
    rep('            R3Materials(lit);   // FI-44 R3\n', '            R3Materials(lit);   // FI-44 R3\n            Eng2Materials(lit);   // FI-44 ENG2\n')
    rep('            // FI-44 R3: no dial atlas\n', '            // FI-44 R3: no dial atlas\n            Eng2Textures();   // FI-44 ENG2: engine atlas\n')
    rep('            AddJoints(specs);\n', '            AddJoints(specs);\n            Eng2FanBlur();   // FI-44 ENG2\n')
    rep('                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n',
        rd('fi44_eng2_check.cs') + '                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names\n')
    return s
