                {   // FI-44 R1e (unity/gen_fi44_r1e.py): soft-ground sink, springs, livery names
                    var lgE = inst.GetComponentsInChildren<LandingGear>(true).ToList();
                    var badE = new List<string>();
                    foreach (var l in lgE)
                    {
                        float aE = (float)G(l, "contactArea"), wantE = (bool)G(l, "braked") ? MainContactAreaR1e : NoseContactArea;
                        if (!Near(aE, wantE)) badE.Add($"{l.name} contactArea {aE}");
                    }
                    R($"R1e soft ground: main contactArea {MainContactAreaR1e} (stock sink = wheel load / contactArea), nose {NoseContactArea}, mains {GearMainK / 1000f:F0} kN/m / {GearMainC / 1000f:F0} kN s/m",
                        lgE.Count == 3 && badE.Count == 0 && Near(GearMainK, 600000f, 1f) && Near(GearMainC, 35000f, 1f), string.Join("; ", badE));
                    R("R1e livery names: PALA Desert first, BDF Matte Gray, no 'Placeholder'",
                        R0Liveries.Length == 2 && R0Liveries[0].label == "PALA Desert" && R0Liveries[1].label == "BDF Matte Gray", string.Join(", ", R0Liveries.Select(x => x.label)));
                }
