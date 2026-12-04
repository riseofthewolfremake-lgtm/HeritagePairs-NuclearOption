"""Heritage Pairs 1.9.17: LF-40 airbrake panels (two flank panels on fus_rear), built as an ADD-ON to the shipped model.

Why: up to 1.9.16 the LF-40 carried the A6M2's invisible airbrake (a stock Airbrake on the root with drag only and no transforms), so at
throttle 0 nothing moved on the outside (user report on 1.9.16: "throttle can be at 0 and the air brakes still do not pop out"). The other
modern aircraft of the pack have real panels: GA-25X and FD-32 (two flank panels each, 1.9.12) and MSB-17 (six wing spoilers). The LF-40
follows the FD-32 one exactly: the same pure-python core (blender/fd32/airbrake1912_fd32.py, imported, never edited), the same frame and
the same stock Airbrake wiring in LF40Build.cs; only the site, the owner model and the two non-livery materials are the LF-40's.

The main model (assets/model_lf40/lf40.blend / lf40.fbx) is only READ: the panels go into their own small FBX (lf40_airbrake.fbx) that
LF40Build.cs adds under fus_rear when AirbrakePanels1917 is true. So the main model, its livery atlas and every texture stay byte for byte
the 1.9.16 ones (no re-pack, so no re-bake): the panel's paint faces carry the atlas UV of the fus_rear skin point under each vertex, so
every livery (and a player's own skin painted on the same atlas) is on the panel as it is on the skin beneath.

Site (Blender frame: nose +Y, up +Z, right wing +X; measured on the model, see check_airbrake_lf40.py):
  rejected  ahead of the fuselage emblem: the emblem of both factions is painted on the fus_rear flank at y -3.15 +- 0.36 (lf40_liv.EMBLEM_FUS,
            lf40_paint: 0.72 m wide), and fus_rear starts at y -2.715: no room for a panel between the fus_center | fus_rear break and the emblem.
  rejected  on the emblem: the panel would carry the emblem's texels and cut it in two when it opens.
  rejected  belly / ventral brake: the hook slot runs along the belly centre line through fus_rear (R8) and the flare ejectors sit at the belly
            (LF40Build: +-0.2, Unity y -0.45, z -3.2); a ventral panel would also be the first thing to touch the deck.
  rejected  wing panels (upper-surface spoilers, the MSB-17 way): the wings fold (R8 wing fold), carry the cannons, the flaps and the gear;
            a flank panel needs none of that.
  built     flank y -3.58 (hinge, front edge) .. -4.08, z -0.22 .. +0.14: 70 mm aft of the emblem's aft edge, 63 mm ahead of the
            fus_rear | fus_tail break (y -4.143), around the fuselage's widest line (z ~ 0), 0.4 m above the flare ejectors, clear of the
            spine strip (z >= 0.54) and of the avionics bay (aft end y -3.51); the open free edge stays 0.3 m ahead of the tailplane.

Objects per side (L / R), as the FD-32 ones (see airbrake1912_fd32.py for the geometry):
  airbrake_<S>_hinge  EMPTY on the hinge line (vertical). Unity local X = hinge line, Y = outward, Z = forward: the stock Airbrake rotation
                      (+maxAngle about local X) swings the aft (-Z) edge outward (+Y).
  airbrake_<S>        MESH child of the hinge: paint face 4.2 mm proud of the skin with the skin's livery UVs, a 5 mm dark seam band, rim
                      and two hinge knuckles in `dielectric` (the LF-40's dark matte, non-metallic: Unity LF40_dielectric), inner face and
                      stiffeners `structure`, hinge arms `metal_dark`.
  airbrake_tray_<S>   MESH, fixed (child of fus_rear in Unity): the well floor in `well` (the LF-40's light-grey bay finish, R6 attempt 2:
                      gear bays, door insides, wheel wells and the hook slot are light grey) with `structure` stringers; seen only open.
No collider, no part: fus_rear's own mesh (= its collider source) is not changed.

  blender --background assets/model_lf40/lf40.blend --python blender/lf40/lf40_airbrake.py -- --out <dir>
      -> <dir>/lf40_airbrake.blend (LF40_root + the six objects), <dir>/lf40_airbrake.json (frames + numbers: LF40Build.cs, the checks,
         the stubs read it)
  blender/lf40/run_airbrake_lf40.py runs this, the FBX export, the checks and the renders.

Pure-python part first (no bpy): tools/stub_tests_1917.py imports it.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fd32'))
import airbrake1912_fd32 as FD          # the FD-32 core (pure functions, numbers: PROUD, SEAM, DEPTH, MAX_ANGLE 55, OPEN_SPEED 1)

AIRBRAKE_PANELS_1917 = True             # the Unity switch is LF40Build.AirbrakePanels1917; this one only stops the add-on being built

# ---------------------------------------------------------------- design numbers (Blender frame)
SITE = dict(y_hinge=-3.58, y_aft=-4.08, z_lo=-0.22, z_hi=0.14)
MAX_ANGLE = FD.MAX_ANGLE                # 55 deg (FS-20 / T/A-30, FD-32, GA-25X)
OPEN_SPEED = FD.OPEN_SPEED              # 1 / s (every stock aircraft)
DRAG_AMOUNT = 0.4                       # Airbrake.dragAmount: the LF-40's 1.9.16 invisible-airbrake value, flown in R7 / R8 (landing roll 410 m)
MIN_FREE_EDGE_OUT = FD.MIN_FREE_EDGE_OUT
# the FD-32 core names its dark matte 'cove' (FD32_cove); the LF-40 has no such material. Seam band / rim / knuckles -> 'dielectric' (Unity
# LF40_dielectric: (0.10, 0.105, 0.11), non-metallic: the dark panels of the LF-40), the well floor -> 'well' (the LF-40 bay finish).
PANEL_MAT = {'cove': 'dielectric'}
TRAY_MAT = {'cove': 'well'}
MATERIALS = ('paint', 'structure', 'metal_dark', 'dielectric', 'well')
OUTER_MATS = ('paint', 'dielectric')    # materials allowed on anything visible with the panel shut

# things the outline must stay clear of (design numbers; check_airbrake_lf40.py measures the real objects)
EMBLEM = dict(y=-3.15, size=0.72)       # lf40_liv.EMBLEM_FUS (both factions)
PART_SPLIT_FWD_Y = -2.715               # fus_center | fus_rear
PART_SPLIT_AFT_Y = -4.143               # fus_rear | fus_tail
AVIONICS_AFT_Y = -3.51                  # avionics_rear (R5), aft end
STAB_LE_Y = -4.173                      # stab_L / stab_R leading edge at the root
SPINE_STRIP_Z = 0.541                   # slimelight_spine, lowest point
FLARE_Z = -0.45 - 0.0877                # LF40Build flareEjector_L/R: Unity y -0.45 from the CG; the CG (LF40_root) is at Blender z -0.0877


def outline_clearances(site=SITE):
    """distances (m, > 0 = clear) from the outline to the fixed things round it, from the design numbers alone (stubs); the check
    script repeats them on the real objects."""
    y0, y1, z0, z1 = site['y_hinge'], site['y_aft'], site['z_lo'], site['z_hi']
    return dict(emblem=(EMBLEM['y'] - EMBLEM['size'] / 2) - y0,
                part_split_aft=y1 - PART_SPLIT_AFT_Y,
                avionics=AVIONICS_AFT_Y - y0,
                spine_strip=SPINE_STRIP_Z - z1,
                flare_z=z0 - FLARE_Z)


def remap(faces, table):
    return [(f[0], f[1], table.get(f[2], f[2])) + tuple(f[3:]) for f in faces]


def build_side(skin_tris, side, site=SITE):
    """the FD-32 core on the LF-40 site, with the LF-40 materials"""
    r = FD.build_side(skin_tris, side, site)
    r['panel'] = remap(r['panel'], PANEL_MAT)
    r['tray'] = remap(r['tray'], TRAY_MAT)
    return r


# ============================================================================================ Blender side
_HINGES = {}


def build_objects(site=SITE, collection=None):
    """in the open scene (the LF-40 model): creates the six objects; returns (objects by name, report dict)"""
    import bpy
    from mathutils import Matrix
    O = bpy.data.objects
    fus = O['fus_rear']; root = O['LF40_root']
    mats = {n: bpy.data.materials[n] for n in MATERIALS}
    coll = collection or fus.users_collection[0]
    C = tuple(root.matrix_world.translation)
    objs = {}
    rep = dict(generator='blender/lf40/lf40_airbrake.py (core blender/fd32/airbrake1912_fd32.py)', aircraft='LF-40', site=site, proud=FD.PROUD,
               tray=FD.TRAY, stringer=FD.STRINGER, seam=FD.SEAM, depth=FD.DEPTH, max_angle=MAX_ANGLE, open_speed=OPEN_SPEED,
               drag_amount=DRAG_AMOUNT, cg_blender=[round(a, 4) for a in C], owner='fus_rear',
               frame='Unity: x right, y up, z forward, origin = LF40_root (CG)', design_clearances=outline_clearances(site),
               materials=dict(panel=PANEL_MAT, tray=TRAY_MAT), sides={})
    FD._HINGES.clear(); _HINGES.clear()
    for side in (-1, 1):
        S = 'L' if side < 0 else 'R'
        r = build_side(FD._skin_tris(fus, side, site), side, site)
        o, x, y, z = r['frame']
        Mh = Matrix(((x[0], y[0], z[0], o[0]), (x[1], y[1], z[1], o[1]), (x[2], y[2], z[2], o[2]), (0, 0, 0, 1)))
        h = O.new(f'airbrake_{S}_hinge', None); h.empty_display_size = 0.1
        coll.objects.link(h); h.parent = fus; h.matrix_world = Mh
        h['b25_info'] = json.dumps(dict(kind='airbrake_hinge', note='1.9.17: Unity local X = hinge line, Y = outward, Z = forward; the stock Airbrake rotates +maxAngle about local X (LF40Build builds this frame from lf40_airbrake.json)'))
        p = O.new(f'airbrake_{S}', FD._mesh(f'airbrake_{S}', r['panel'], mats, (1, 0)))
        coll.objects.link(p); p.parent = h; p.matrix_parent_inverse = Matrix.Identity(4); p.matrix_world = Mh
        p['b25_info'] = json.dumps(dict(kind='airbrake_panel', note='1.9.17 flank airbrake panel: paint = the atlas texels of the fus_rear skin under it; no collider, not a part'))
        t = O.new(f'airbrake_tray_{S}', FD._mesh(f'airbrake_tray_{S}', r['tray'], mats, (1, 2)))
        coll.objects.link(t); t.parent = fus; t.matrix_parent_inverse = Matrix.Identity(4); t.matrix_world = Matrix.Identity(4)
        t['b25_info'] = json.dumps(dict(kind='airbrake_tray', note='1.9.17 fixed well floor under the panel (child of fus_rear); seen only when the panel is open'))
        objs.update({h.name: h, p.name: p, t.name: t})
        _HINGES[h.name] = Mh.copy(); FD._HINGES[h.name] = Mh.copy()
        st = dict(r['stats'])
        st['tris'] = dict(panel=FD.tri_count(r['panel']), tray=FD.tri_count(r['tray']))
        st['hinge_blender'] = [round(a, 5) for a in o]
        st['hinge_unity'] = [round(a, 5) for a in FD.unity(FD.sub(o, C))]
        st['hinge_x_unity'] = [round(a, 6) for a in FD.unity(x)]
        st['forward_unity'] = [round(a, 6) for a in FD.unity(y)]
        st['outward_unity'] = [round(a, 6) for a in FD.unity(z)]
        fc = FD.to_world(tuple(st['free_edge_local']), r['frame']); fo = FD.to_world(tuple(st['free_edge_open_local']), r['frame'])
        st['free_edge_closed_blender'] = [round(a, 4) for a in fc]
        st['free_edge_open_blender'] = [round(a, 4) for a in fo]
        st['free_edge_gain_abs_x_m'] = round(abs(fo[0]) - abs(fc[0]), 4)
        fu = FD.unity_rotate_x((st['free_edge_local'][0], st['free_edge_local'][2], st['free_edge_local'][1]), MAX_ANGLE)
        st['free_edge_open_local_unity_xyz'] = [round(a, 5) for a in fu]
        pv = {}
        for poly in r['paint']:
            for q, uv in poly:
                pv[FD.key(q)] = (q, uv)
        st['paint_vertices'] = len(pv)
        st['paint_uv_box'] = [round(min(v[1][0] for v in pv.values()), 5), round(min(v[1][1] for v in pv.values()), 5),
                              round(max(v[1][0] for v in pv.values()), 5), round(max(v[1][1] for v in pv.values()), 5)]
        st['materials'] = sorted({f[2] for f in r['panel']}), sorted({f[2] for f in r['tray']})
        rep['sides'][S] = st
    return objs, rep


def pose(deg):
    """turn both hinges to Airbrake angle `deg` (0 = shut) exactly as the stock component does"""
    FD.pose(deg)


def main():
    import bpy
    from mathutils import Matrix
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = os.path.abspath(argv[argv.index('--out') + 1])
    os.makedirs(out, exist_ok=True)
    if not AIRBRAKE_PANELS_1917:
        print('[lf40-airbrake] AIRBRAKE_PANELS_1917 is off: nothing built'); return
    src = bpy.data.filepath
    objs, rep = build_objects()
    keep = set(objs) | {'LF40_root'}
    for o in list(bpy.data.objects):
        if o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects['LF40_root']
    for nme in ('airbrake_L_hinge', 'airbrake_R_hinge', 'airbrake_tray_L', 'airbrake_tray_R'):      # the owner (fus_rear) is gone: hang them on the root, world pose kept
        ob = objs[nme]; mw = _HINGES.get(nme, Matrix.Identity(4))
        ob.parent = root; ob.matrix_parent_inverse = root.matrix_world.inverted(); ob.matrix_world = mw
    bpy.context.view_layer.update()
    for blk in (bpy.data.meshes, bpy.data.images, bpy.data.materials):
        for d in list(blk):
            if d.users == 0:
                blk.remove(d)
    rep['source_model'] = os.path.basename(src)
    rep['tris_total'] = sum(v for s in rep['sides'].values() for v in s['tris'].values())
    with open(os.path.join(out, 'lf40_airbrake.json'), 'w') as f:
        json.dump(rep, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'lf40_airbrake.blend'), compress=True, copy=True)
    print('[lf40-airbrake] ' + json.dumps({k: {a: b for a, b in v.items() if a in ('length', 'height', 'front_edge_bow_mm', 'tris', 'hinge_unity', 'free_edge_outward_m', 'inner_depth_mm', 'materials')} for k, v in rep['sides'].items()}))
    print('[lf40-airbrake] saved', os.path.join(out, 'lf40_airbrake.blend'))


if __name__ == '__main__':
    main()
