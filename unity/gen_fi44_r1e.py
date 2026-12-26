"""FI-44 R1e (2026-12-13, dev only, ship-gated; docs/fi44_design.md 7.2): called once from unity/gen_fi44build.py generate() after
gen_fi44_r1d.apply. FI-44 aircraft values only (no stock AI code, no Harmony patch). Evidence: tools/flightmodel/fi44_r1e_fm.py +
tools/stub_tests_fi44_r3.py (section R1e).

1 Beacon glow 0.53 -> 2.46 m across: the stock glare picture is a small point, and at 0.53 m its bright core (8 mm) hides inside the lit red
  lens (36 mm). 0.28 is the smallest scale whose core covers the lens from every side (game: 2.11 m already blinked, 0.53 m never).
2 Taxi lean on soft ground: main-wheel contactArea 0.04 (CAS1 template) -> 0.30. The stock sink is wheel load / contactArea, so 60-100 mm
  becomes 8-13 mm and the worst logged corner cut 2.89 -> under 2.0 deg (stock bail-out 2.87). Nothing else in the wheel law reads contactArea.
3 Main springs back to the R1c pair 600 / 35: 800 / 50 bought 0.3 deg of lean, not the sink, for 40 % more touchdown load (model: joint 220 kN
  reached at 6.2 m/s sink, before the wheel gives way; with 600 / 35 the wheel gives way first).
The livery names ("PALA Desert" / "BDF Matte Gray" until the R6 liveries) are in fi44_sections/fi44_head.cs.
"""


def apply(s, rd):
    def rep(a, b, count=1):
        nonlocal s
        assert s.count(a) == count, f'R1e: expected {count} x: {a[:110]} (found {s.count(a)})'
        s = s.replace(a, b)

    rep('        public const float GearMainK = 800000f, GearMainC = 50000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   // R1d (R1c 600k / 35k, R1b 450k / 30k): taxi roll (gen_fi44_r1d.py 3)',
        '        public const float GearMainK = 600000f, GearMainC = 35000f, GearMainTravel = 0.35f, GearMainMaxComp = 0.30f;   // R1e: back to R1c (R1d 800k / 50k, R1b 450k / 30k; gen_fi44_r1e.py 3)\n'
        '        public const float MainContactAreaR1e = 0.30f;                              // R1e: soft-ground sink ~ load / contactArea (template 0.04; gen_fi44_r1e.py 2)')
    rep('            if (g.steer) S(lg, "contactArea", NoseContactArea);\n',
        '            S(lg, "contactArea", g.steer ? NoseContactArea : MainContactAreaR1e);\n')
    rep('        public const float BeaconGlowScaleR1d = 0.06f;                              // stock PointLight mesh is 8.8 m across (carrier) -> 0.53 m\n',
        '        public const float BeaconGlowScaleR1d = 0.28f;                              // R1e (R1d 0.06): stock PointLight mesh is 8.8 m across (carrier) -> 2.46 m, bright core as wide as the lens\n')
    # CHECK row (before the R1d rows)
    rep('                {   // FI-44 R1d (unity/gen_fi44_r1d.py 1):', rd('fi44_r1e_check.cs') + '                {   // FI-44 R1d (unity/gen_fi44_r1d.py 1):')
    return s
