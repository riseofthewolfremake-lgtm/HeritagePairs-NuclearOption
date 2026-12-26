"""FI-44 round R6 livery bake (docs/fi44_design.md 9, 13 R6): every ready row of fi44_liv.SCHEMES painted on the FI-44's own livery atlas.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/build_textures_fi44.py -- [--tex <dir>] [--only k,k]

Every skin triangle (material me262_skin, the active UV layer = UV0 in Unity) is rasterised to 2048 x 2048 texels with its world position,
its interpolated corner normal and its part name; fi44_paint.paint() colours each texel from the PRE-SCALE position (me262_spec frame), never
from UV pixels. A geometry change (R4 hook recess, any atlas re-pack) only needs this script run again on the new blend (run_fi44_r6.py does
that with the skin maps first). The .blend is not saved.

Inputs:  the .blend; <tex>/fi44_skin_lines.png baked on the SAME atlas (bake_me262_maps.py through bake_alias_fi44.py; R lines, G fasteners,
         B walkways). Checked against this atlas (lines outside the islands => stale => abort).
Outputs (in <tex>, default assets/textures_fi44):
  fi44_livery_<key>.png          one per ready row (2048, sRGB)
  fi44_skin_m.png                metallic (RGB) + smoothness (A), full size, panel lines rougher
  fi44_liveries.json             menu table for FI44Build (ready rows in design order, then the R1 BDF placeholder row until the BDF step)
  fi44_atlas_manifest.json       atlas guard: per-part UV hash (the Unity object names) + sha of every texture painted on this atlas
  fi44_liveries_report.json      bake statistics (coverage, overlap, seams, mark texels, hinge ink) read by tools/stub_tests_fi44_r6.py
No reference file is opened. Marks: faction emblems (faction_marks / lf40_paint), tex_lib stroke font; national insignia of real states are not drawn.
"""
import os, sys, json, math, time
import numpy as np
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import fi44_liv as LV
import fi44_paint as FP
import tex_lib as T
import me262_liveries as ML
import me262_spec as S

F32 = np.float32
RES = 2048
SKIN_MAT = 'me262_skin'
SPLIT = {'port_plugs': 'port_plugs~sleeves'}     # faces flagged fi44_bake_part = 1 (port sleeves): own object for the bake (airframe paint, no soot)


def log(*a):
    print('[fi44 liv]', *a, flush=True)


def split_off(name, new_name):
    """bake_alias_fi44.split_off (copied: that file runs its alias on import): faces with fi44_bake_part = 1 of `name` -> object `new_name`"""
    import bmesh
    o = bpy.data.objects.get(name)
    if o is None or 'fi44_bake_part' not in o.data.attributes:
        return 0
    flag = [d.value for d in o.data.attributes['fi44_bake_part'].data]
    me2 = o.data.copy(); me2.name = new_name
    for me, keep in ((o.data, 0), (me2, 1)):
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if flag[f.index] != keep], context='FACES')
        bm.to_mesh(me); bm.free()
    o2 = bpy.data.objects.new(new_name, me2)
    for c in o.users_collection:
        c.objects.link(o2)
    o2.parent = o.parent; o2.matrix_parent_inverse = o.matrix_parent_inverse.copy(); o2.matrix_world = o.matrix_world.copy()
    return sum(flag)


def skin_objects():
    return [o for o in bpy.data.objects if o.type == 'MESH' and SKIN_MAT in [m.name for m in o.data.materials if m]]


def rasterise(objs):
    """-> POS (RES,RES,3) world, NRM (interpolated corner normals), OBJ index, names, metres per texel, cross-part overlap texels"""
    POS = np.zeros((RES, RES, 3), F32); NRM = np.zeros((RES, RES, 3), F32); OBJ = np.full((RES, RES), -1, np.int32)
    names, a_w, a_uv, overlap = [], 0.0, 0.0, 0
    bpy.context.view_layer.update()
    for oi, o in enumerate(objs):
        names.append(o.name)
        me = o.data
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        si = [m.name if m else '' for m in me.materials].index(SKIN_MAT)
        Mw = o.matrix_world; Nw = Mw.to_3x3().inverted().transposed()
        co = np.array([tuple(Mw @ v.co) for v in me.vertices], np.float64)
        cn = np.array([tuple((Nw @ c.vector).normalized()) for c in me.corner_normals], np.float64)
        for t in me.loop_triangles:
            if t.material_index != si:
                continue
            uvs = np.array([tuple(uv[l].uv) for l in t.loops], np.float64) * RES
            ps = co[list(t.vertices)]
            ns = cn[list(t.loops)]
            a_w += 0.5 * np.linalg.norm(np.cross(ps[1] - ps[0], ps[2] - ps[0]))
            a_uv += 0.5 * abs((uvs[1, 0] - uvs[0, 0]) * (uvs[2, 1] - uvs[0, 1]) - (uvs[2, 0] - uvs[0, 0]) * (uvs[1, 1] - uvs[0, 1]))
            x0, y0 = np.floor(uvs.min(0)).astype(int); x1, y1 = np.ceil(uvs.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, RES - 1), min(y1, RES - 1)
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax_, ay_), (bx_, by_), (cx_, cy_) = uvs
            den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
            if abs(den) < 1e-12:
                continue
            l0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den
            l1 = ((cy_ - ay_) * (gx - cx_) + (ax_ - cx_) * (gy - cy_)) / den
            l2 = 1 - l0 - l1
            m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
            if not m.any():
                continue
            yy, xx = np.nonzero(m)
            prev = OBJ[yy + y0, xx + x0]
            strict = (l0[m] >= 0) & (l1[m] >= 0) & (l2[m] >= 0)
            overlap += int(((prev >= 0) & (prev != oi) & strict).sum())
            POS[yy + y0, xx + x0] = l0[m, None] * ps[0] + l1[m, None] * ps[1] + l2[m, None] * ps[2]
            nn = l0[m, None] * ns[0] + l1[m, None] * ns[1] + l2[m, None] * ns[2]
            NRM[yy + y0, xx + x0] = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
            OBJ[yy + y0, xx + x0] = oi
    return POS, NRM, OBJ, names, math.sqrt(a_w / max(a_uv, 1e-9)), overlap


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    tex = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else os.path.join(ROOT, 'assets', 'textures_fi44')
    only = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
    os.makedirs(tex, exist_ok=True)
    t0 = time.time()
    # atlas manifest parts = the Unity objects (port_plugs whole), taken BEFORE the bake-only split
    objs0 = skin_objects()
    parts_manifest = {k: v for k, v in ML.atlas_parts(objs0).items() if k not in LV.MOUNT_PARTS}
    log('sleeve faces split off:', split_off('port_plugs', SPLIT['port_plugs']))
    objs = skin_objects()
    POS, NRM, OBJ, names, mpt, overlap = rasterise(objs)
    cov = OBJ >= 0
    K = float(S.K)
    P = (POS[cov] / K).astype(F32); N = NRM[cov].astype(F32)
    part = np.array(names)[OBJ[cov]]
    G = FP.groups(part, P, N)
    aa = mpt / K * 0.7
    log(f'{len(names)} skin objects, {cov.mean() * 100:.1f} % of the atlas covered, {mpt * 1000:.2f} mm per texel, {overlap} cross-part overlap texels')
    lines_png = os.path.join(tex, 'fi44_skin_lines.png')
    Lm = ML.load_png(lines_png)
    if Lm.shape[:2] != (RES, RES):
        raise SystemExit(f'{lines_png}: size {Lm.shape[:2]}')
    hit = (Lm[..., 0] > 0.5) | (Lm[..., 1] > 0.5)
    out_frac = ML.stale_fraction(cov, hit)
    log(f'lines: {int(hit.sum())} line texels, {out_frac * 100:.2f} % outside this atlas')
    if out_frac > 0.01:
        raise SystemExit('fi44_skin_lines.png was baked on another atlas: run_fi44_r6.py --maps (skin maps first)')
    lines = Lm[cov][:, :3]
    old_tab = json.load(open(os.path.join(tex, 'fi44_liveries.json'), encoding='utf-8')) if os.path.exists(os.path.join(tex, 'fi44_liveries.json')) else {}
    rep_path = os.path.join(tex, 'fi44_liveries_report.json')
    old_rep = json.load(open(rep_path, encoding='utf-8')) if os.path.exists(rep_path) else {}
    report = dict(atlas_cover=float(cov.mean()), mm_per_texel=mpt * 1000, n_texels=int(cov.sum()), parts=sorted(set(names)),
                  overlap=dict(texels=int(cov.sum()), overlap=int(overlap)), group_texels={k: int(v.sum()) for k, v in G.items()},
                  schemes=dict(old_rep.get('schemes', {})))
    written = []
    table = {}
    keys = [k for k in LV.BUILT if only is None or k in only]
    for key in keys:
        t1 = time.time()
        col, rep, base = FP.paint(key, P, N, part, aa, lines, G=G)
        img = np.zeros((RES, RES, 3), F32); img[cov] = col
        img = T.fill_outside(img, cov, 24)
        fn = f'fi44_livery_{key}.png'
        T.save_png(img, os.path.join(tex, fn))
        rep['seam'] = FP.seam_stats(P, N, part, base,                    # pattern + lower colour across part breaks
                                    recolour=lambda p_, n_, nm_, k_=key: FP.scheme_colour(k_, p_, n_, FP.groups(nm_, p_, n_), aa))
        rep['mean_rgb'] = [float(v) for v in col.mean(0)]
        rep['colors'] = ML.top_colors(col)
        report['schemes'][key] = rep
        log(key, f'{time.time() - t1:.0f} s', rep['colors'][:2], json.dumps(rep['marks']), 'hinge', rep['hinge_ink'],
            'seam', rep['seam']['pairs'], rep['seam']['jumps'])
    for key in LV.BUILT:                                              # table: ready rows (design order) + the R1 placeholder until the BDF step
        fn = f'fi44_livery_{key}.png'
        if not os.path.exists(os.path.join(tex, fn)):
            if only is None:
                raise SystemExit(f'{fn} missing')
            log(f'WARNING: {fn} not baked yet (--only run): row left out of the table')
            continue
        sc = LV.SCHEMES[key]
        cols = report['schemes'][key]['colors'] if key in report['schemes'] else old_tab.get(key, {}).get('colors', [])
        table[key] = dict(texture=fn, name=sc['name'], label=sc['name'], faction=sc['faction'], both=False, glossiness=sc['gloss'], colors=cols)
        written.append(os.path.join(tex, fn))
    for key, ph in LV.PLACEHOLDER.items():
        if key in table:
            continue
        e = dict(old_tab.get(key, {}))
        e.update(texture=ph['texture'], name=ph['name'], label=ph['name'], faction=ph['faction'], both=False)
        e.setdefault('glossiness', 0.0); e.setdefault('colors', [])
        table[key] = e
        written.append(os.path.join(tex, ph['texture']))           # the R1 re-bake on this atlas (fi44_atlas_r1.json)
    json.dump(table, open(os.path.join(tex, 'fi44_liveries.json'), 'w', encoding='utf-8'), indent=1)
    # metal / smoothness, full size (design 9: skin _m at full size)
    line = lines[:, 0]
    met = np.full(len(P), 0.22, F32)
    sm = (0.38 * (1 - 0.3 * line)).astype(F32)
    mimg = np.zeros((RES, RES, 3), F32); mimg[cov] = met[:, None]
    aimg = np.zeros((RES, RES), F32); aimg[cov] = sm
    T.save_png(T.fill_outside(mimg, cov, 24), os.path.join(tex, 'fi44_skin_m.png'), alpha=T.fill_outside(aimg, cov, 24))
    written.append(os.path.join(tex, 'fi44_skin_m.png'))
    for extra in ('fi44_skin_n.png', 'fi44_skin_ao.png', 'fi44_skin_lines.png'):
        if os.path.exists(os.path.join(tex, extra)):
            written.append(os.path.join(tex, extra))
    import atlas_guard as AG
    mp = os.path.join(tex, 'fi44_atlas_manifest.json')
    if os.path.exists(mp):
        os.remove(mp)
    m = AG.write_manifest(mp, 'FI44', parts_manifest, bpy.data.filepath, written, written_by='blender/fi44/build_textures_fi44.py',
                          note=f'material {SKIN_MAT}, active UV layer (UV0 in Unity); part names = the Unity objects (port_plugs whole)')
    report['atlas_hash'] = m['atlas_hash']
    report['table'] = list(table)
    import hashlib
    report['blend_sha256'] = hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest()
    json.dump(report, open(rep_path, 'w', encoding='utf-8'), indent=1)
    log('atlas manifest', m['atlas_hash'], len(m['parts']), 'parts,', len(m['textures']), 'textures; rows', list(table), f'{time.time() - t0:.0f} s')
    log('BAKE OK')


main()
