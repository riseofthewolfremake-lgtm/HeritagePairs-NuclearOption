                {   // FI-44 R6 (unity/gen_fi44_r6.py): the eight liveries baked on the FI-44 atlas (blender/fi44/run_fi44_r6.py), design 9
                    var livR6 = prm != null && prm.liveries != null ? prm.liveries.ToList() : new List<AircraftParameters.Livery>();
                    var namesR6 = livR6.Select(l => l.name).ToArray();
                    var wantR6 = R0Liveries.Select(x => x.label).ToArray();
                    var facR6 = livR6.Select(l => l.faction).ToList();
                    // design 9 check row: 8 entries, 4 per faction, PALA Desert Splinter first (BDF step 2026-12-18)
                    bool palaFirst = wantR6.Length == 8 && R6PalaRows == 4 && R6BdfRows == 4 && wantR6[0] == "PALA Desert Splinter"
                        && R0Liveries.Take(R6PalaRows).All(x => x.side == "PALA") && R0Liveries.Skip(R6PalaRows).All(x => x.side == "BDF");
                    R($"R6 liveries: 8 entries, 4 per faction ({R6PalaRows} PALA then {R6BdfRows} BDF, design 9 order), PALA Desert Splinter first = default; menu = the table, one faction per row, no shared row",
                        palaFirst && namesR6.SequenceEqual(wantR6) && facR6.Count == wantR6.Length && facR6.Take(R6PalaRows).All(f => f == facR6[0]) && facR6.Skip(R6PalaRows).All(f => f != facR6[0])
                        && facR6.Distinct().Count() == 2,
                        string.Join(", ", namesR6) + " | " + string.Join(", ", facR6));
                    var ltR6 = R0Liveries.Select(x => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Folder}/Textures/{Own(x.file)}.png")).ToArray();
                    var mR6 = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Folder}/Textures/fi44_skin_m.png");
                    R("R6 livery textures: one per row, 2048 px, mipmapped; the baked fi44_skin_m (full size) on the paint material",
                        ltR6.All(t => t != null && t.width == 2048 && t.mipmapCount > 1) && ltR6.Distinct().Count() == ltR6.Length && mR6 != null && mR6.width == 2048,
                        string.Join(", ", ltR6.Select(t => t == null ? "null" : $"{t.name} {t.width}")) + $"; skin_m {mR6?.width}");
                    var paintR6 = AssetDatabase.LoadAssetAtPath<Material>($"{Folder}/Materials/FI44_paint.mat");
                    // part names = the Blender skin objects of fi44_atlas_manifest.json (the mount-held rack / 57 mm collar are not in it: fi44_liv.MOUNT_PARTS)
                    var agR6 = AtlasGuard1816.Check(inst, paintR6, Path.Combine(RepoTexturesFI44, "fi44_atlas_manifest.json"), new Dictionary<string, string> { { "FI44", "root" } });
                    R("R6 livery atlas guard: UV0 of the paint meshes == fi44_atlas_manifest.json (after any model change: python blender/fi44/run_fi44_r6.py --maps --install)", agR6.Item1, agR6.Item2);
                }
