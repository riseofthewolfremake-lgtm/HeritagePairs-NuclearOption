"""LF-40 round R6: the eight liveries + the LF-40's own skin maps, baked onto the LF-40 livery atlas from the built model (numpy
rasteriser, the A6M2 r5 / Nimrod method; design 9). Replaces the R1 placeholders (make_placeholder_textures_lf40.py is no longer run).

  blender --background assets/model_lf40/lf40.blend --python-exit-code 1 --python blender/lf40/build_textures_lf40.py -- \
      [--out assets/textures_lf40] [--cache <study dir>] [--order borrowers-first|borrowers-last] [--only <key>]

Writes (assets/textures_lf40): lf40_livery_<key>.png x 8 (2048), lf40_skin_b (= the BDF default, the material's default texture), _n
(panel lines), _m, _ao, _dmg_b, _dmg_n (hole-order damage, hole_damage189), lf40_liveries.json (menu order, 4 per faction, none shared),
lf40_prop_tips.png / _m (matte dark composite blades + a tip band whose colours are read from the stock CI-22 blade texture in the
user's AssetRipper export at run time), lf40_propblur.png, lf40_atlas_manifest.json (atlas_guard: the hash of THIS model's atlas).
--cache: the rasterised texels (npz) + the geometry tables (json) for check_r6_lf40.py and the stubs (study folder, outside the repo).

Texels that two paint faces share (faces built after the livery pack borrow UV from the skin they sit on: sensor fairings, pylons, gun
fairings): the rasteriser writes those borrowers FIRST and the skin last, so a fitting carries the paint of the skin it is mounted on
(its own faces share texels among themselves, up to 0.25 m apart on the gun fairing: borrowers-last made the gun fairing show 77 % of its
faces wrong in try 2, measured); the new canopy borrows the removed A6M2 canopy's islands, several frame faces per texel and many with a
zero-area UV, and is painted one frame colour per scheme (lf40_paint.frame_colour). Faces whose UV covers no texel centre (zero-area or
sub-texel UV triangles: canopy frames, aileron end ribs) write the texel under their UV corners / centroid when no other face has
(else the game showed the 24-texel padding there). check_r6_lf40.py measures what every face displays.
"""
import bpy, os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'blender', 'v2', 'textures'), os.path.join(ROOT, 'blender'), HERE]
import tex_lib as T
import atlas_guard as AG
import lf40_liv as LV
import lf40_paint as LP
F32 = np.float32
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = 2048
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'textures_lf40')
CACHE = os.path.abspath(argv[argv.index('--cache') + 1]) if '--cache' in argv else None
ORDER_MODE = argv[argv.index('--order') + 1] if '--order' in argv else 'borrowers-first'
ONLY = argv[argv.index('--only') + 1] if '--only' in argv else None
STOCK_BLADE = r'C:\Users\User\nuclearoption-ref\tools\assetripper\NUCLEAROPTIONEXPORTS\ExportedProject\Assets\Texture2D\coin_prop_b.png'
BORROWERS = ('sensor_fairing_', 'pylon_', 'gun30_')     # built after the pack on the skin they cover: their UV = that skin's texels
if os.path.normcase(OUT).endswith(os.path.normcase(os.path.join('assets', 'textures_a6m2'))):
    raise SystemExit('refusing to write into assets/textures_a6m2')
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print('[lf40tex]', *a)


# ============================================================================================ rasteriser
def paint_objects():
    obs = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        mats = [m.name if m else '' for m in ob.data.materials]
        if 'paint' in mats and 'livery' in ob.data.uv_layers:
            obs.append(ob)
    first = [o for o in obs if o.name.startswith(BORROWERS)]
    rest = [o for o in obs if not o.name.startswith(BORROWERS)]
    return first + rest if ORDER_MODE == 'borrowers-first' else rest + first


def rasterise():
    R = RES
    pos = np.zeros((R, R, 3), F32); nrm = np.zeros((R, R, 3), F32); pid = np.full((R, R), -1, np.int16)
    nwrite = np.zeros((R, R), np.uint8); conflict = np.zeros((R, R), F32)
    names = []
    tiny = []                                        # UV triangles that cover no texel centre (zero-area / sub-texel)
    for ob in paint_objects():
        me = ob.data
        mats = [m.name if m else '' for m in me.materials]
        pi = mats.index('paint')
        names.append(ob.name); k0 = len(names) - 1
        srcA = me.attributes.get('src')
        src_k = {}
        if srcA is not None:                         # the unified root (A6M2 r8e): wing centre / fillet faces keep their group names
            for nm_ in ('wing_C', 'fillet_R', 'fillet_L'):
                names.append(nm_); src_k[nm_] = len(names) - 1
        uv = me.uv_layers['livery'].data
        M = ob.matrix_world; N3 = M.to_3x3().inverted().transposed()
        me.calc_loop_triangles()
        cn = me.corner_normals if hasattr(me, 'corner_normals') else None
        for lt in me.loop_triangles:
            if lt.material_index != pi:
                continue
            P = [M @ me.vertices[v].co for v in lt.vertices]
            U = [uv[l].uv for l in lt.loops]
            if cn is not None:
                NS = [(N3 @ cn[l].vector).normalized() for l in lt.loops]
            else:
                NS = [(N3 @ lt.normal).normalized()] * 3
            k = k0
            if srcA is not None:
                sv = srcA.data[lt.polygon_index].value
                if sv == 1:
                    k = src_k['wing_C']
                elif sv == 2:
                    k = src_k['fillet_R'] if sum(p_.x for p_ in P) > 0 else src_k['fillet_L']
            px = np.array([[u.x * R - 0.5, u.y * R - 0.5] for u in U], F32)
            x0, x1 = int(max(math.floor(px[:, 0].min()) - 1, 0)), int(min(math.ceil(px[:, 0].max()) + 1, R - 1))
            y0, y1 = int(max(math.floor(px[:, 1].min()) - 1, 0)), int(min(math.ceil(px[:, 1].max()) + 1, R - 1))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1, dtype=F32), np.arange(y0, y1 + 1, dtype=F32))
            (ax, ay), (bx, by), (cx, cy) = px
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                tiny.append((px, P, NS, k))
                continue
            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            w2 = 1 - w0 - w1
            e = -0.6 / max(abs(den), 1.0) ** 0.5
            ins = (w0 >= e) & (w1 >= e) & (w2 >= e)
            if not ins.any():
                tiny.append((px, P, NS, k))
                continue
            Pa = np.array([tuple(p) for p in P], F32)
            Na = np.array([tuple(n_) for n_ in NS], F32)
            W = np.stack([w0[ins], w1[ins], w2[ins]], -1)
            yy, xx = gy[ins].astype(int), gx[ins].astype(int)
            newp = W @ Pa
            had = pid[yy, xx] >= 0
            if had.any():
                conflict[yy[had], xx[had]] = np.maximum(conflict[yy[had], xx[had]], np.linalg.norm(pos[yy[had], xx[had]] - newp[had], axis=1))
            pos[yy, xx] = newp
            nn = W @ Na
            nrm[yy, xx] = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
            pid[yy, xx] = k
            nwrite[yy, xx] = np.minimum(nwrite[yy, xx].astype(int) + 1, 255)
    nt = 0
    for px, P, NS, k in tiny:                        # second pass: the texel under each corner / the centroid, where no face wrote one
        Pa = np.array([tuple(p) for p in P], F32); Na = np.array([tuple(n_) for n_ in NS], F32)
        for w_ in ((1 / 3, 1 / 3, 1 / 3), (1, 0, 0), (0, 1, 0), (0, 0, 1)):
            w_ = np.array(w_, F32)
            u_ = w_ @ px
            xx, yy = int(round(float(u_[0]))), int(round(float(u_[1])))
            if 0 <= xx < R and 0 <= yy < R and pid[yy, xx] < 0:
                pos[yy, xx] = w_ @ Pa; nn = w_ @ Na; nrm[yy, xx] = nn / max(float(np.linalg.norm(nn)), 1e-9); pid[yy, xx] = k; nt += 1
    log(f'{len(tiny)} UV triangles cover no texel centre: {nt} texels written for them')
    mask = pid >= 0
    log(f'{len(names)} paint groups, atlas coverage {mask.mean():.3f}, texels written twice {int((nwrite > 1).sum())}, '
        f'with > 10 mm between the two writers {int((conflict > 0.010).sum())}, worst {conflict.max() * 1000:.1f} mm')
    return pos, nrm, pid, names, mask, conflict


def extra_geometry():
    """gear-down strip points (keep-out for markings) and the exhaust recess centres (heat tint)."""
    strips = {}
    ex = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        mats = [m.name if m else '' for m in ob.data.materials]
        M = ob.matrix_world
        if ob.name.startswith('slimelight_'):
            strips[ob.name] = [tuple(M @ v.co) for v in ob.data.vertices]
        if 'exhaust' in mats:
            ei = mats.index('exhaust')
            pts = [M @ ob.data.vertices[v].co for p in ob.data.polygons if p.material_index == ei for v in p.vertices]
            for sgn in (-1, 1):
                q = [p for p in pts if p.x * sgn > 0]
                if q:
                    ex.append(tuple(sum(c[i] for c in q) / len(q) for i in range(3)))
    return dict(strips=strips, exhaust=ex)


def top_colors(img, mask):
    q = (np.clip(img[mask], 0, 1) * 15).round().astype(int) * 16
    keys, cnt = np.unique(q[:, 0] * 65536 + q[:, 1] * 256 + q[:, 2], return_counts=True)
    order = np.argsort(-cnt)[:5]
    return [dict(color='#%02X%02X%02XFF' % ((k >> 16) & 255, (k >> 8) & 255, k & 255), count=int(c)) for k, c in zip(keys[order], cnt[order])]


def to_img(mask, vals, fill=0.0):
    ch = 1 if vals.ndim == 1 else vals.shape[1]
    img = np.full((RES, RES, ch), fill, F32)
    img[mask] = vals.reshape(-1, ch)
    return img if ch > 1 else img[..., 0]


# ============================================================================================ props
def stock_blade_colours():
    """dark blade and tip-band colours read from the stock CI-22 blade texture (the user's export; nothing copied into the repo)."""
    im = bpy.data.images.load(STOCK_BLADE, check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, F32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    px = a.reshape(-1, 4)[:, :3]
    lum = px.mean(1)
    dark = np.median(px[lum < 0.10], axis=0)
    yel = np.median(px[(px[:, 0] > 0.80) & (px[:, 1] > 0.55) & (px[:, 2] < 0.45)], axis=0)
    return dark, yel


def props():
    dark, yel = stock_blade_colours()
    log('stock CI-22 blade: dark #%02X%02X%02X, tip #%02X%02X%02X' % tuple(int(round(c * 255)) for c in (*dark, *yel)))
    W, H = 512, 8
    u = (np.arange(W) + 0.5) / W
    tip = u >= 0.915                                   # one tip band, as the stock CI-22 blade (no A6M2 red bands)
    img = np.tile(dark, (H, W, 1)).astype(F32)
    img[:, tip] = yel
    met = np.zeros((H, W, 3), F32)                     # R = metallic 0 (composite / paint), A = smoothness
    sm = np.where(tip, 0.35, 0.25)[None, :].repeat(H, 0).astype(F32)
    T.save_png(img[::-1], os.path.join(OUT, 'lf40_prop_tips.png'))
    T.save_png(met, os.path.join(OUT, 'lf40_prop_tips_m.png'), alpha=sm)
    # blur: dark disc, one tip ring in the stock tip colour (A6M2 r8e alpha law, measured on the stock CI-22 blur)
    Wb = 512
    out = np.zeros((1024, Wb, 4), F32)
    for half, smear in ((0, False), (1, True)):
        yy, xx = np.mgrid[0:512, 0:Wb].astype(F32)
        cx, cy = (xx + 0.5 - 256) / 250, (yy + 0.5 - 256) / 250
        r = np.sqrt(cx * cx + cy * cy)
        edge = np.clip((1 - r) * 60, 0, 1) * np.clip((r - 0.17) * 30, 0, 1)
        ra = np.clip(r, 0, 1)
        if smear:
            th = np.degrees(np.arctan2(cy, cx))
            d = np.min(np.stack([np.abs(((th - a_ + 180) % 360) - 180) for a_ in (90, 210, 330)]), axis=0)
            lobe = np.exp(-(d / (10 + 24 * r)) ** 2)
            al = (0.10 + 0.18 * ra + 0.30 * lobe) * edge
        else:
            lobe = np.zeros_like(r)
            al = (0.10 + 0.25 * T.smoothstep(0.17, 0.80, ra) - 0.05 * T.smoothstep(0.85, 1.0, ra) + 0.015 * np.sin(r * 50)) * edge
        col = np.zeros((512, Wb, 3), F32) + np.maximum(dark, 0.10)
        ring = (r > 0.925) & (r < 0.975)
        col[ring] = yel * 0.7
        out[half * 512:(half + 1) * 512, :, :3] = col
        out[half * 512:(half + 1) * 512, :, 3] = al
    T.save_png(out[..., :3], os.path.join(OUT, 'lf40_propblur.png'), alpha=out[..., 3])


# ============================================================================================ main
def main():
    for f in os.listdir(OUT):                          # the R1 placeholders go (before the manifest globs the folder)
        if f.startswith('lf40_livery_placeholder'):
            os.remove(os.path.join(OUT, f))
    pos, nrm, pid, names, mask, conflict = rasterise()
    P = pos[mask].astype(F32); N = nrm[mask].astype(F32)
    nm = np.array(names + [''])[pid[mask]]
    ex = extra_geometry()
    TB = LP.tables(P, N, nm, ex)
    stats = json.loads(bpy.context.scene.get('b25_build_stats', '{}'))
    mpu = stats.get('metres_per_uv', 12.0)
    ts = mpu / RES
    aa = ts * 0.7
    TB['texel_m'] = ts; TB['aa'] = aa
    log('tables: fold |x| %.3f tip %.3f fin top %.3f cowl front %.3f serial %s emblem fus z %.3f exhaust %s' % (
        TB['fold_x'], TB['tip_x'], TB['fin_top'], TB['cowl_front'], TB['serial'], TB['emblem_fus_z'], TB['exhaust']))
    if CACHE:
        os.makedirs(CACHE, exist_ok=True)
        np.savez_compressed(os.path.join(CACHE, 'raster.npz'), pos=pos, nrm=nrm, pid=pid, conflict=conflict, names=np.array(names))
        json.dump(TB, open(os.path.join(CACHE, 'tables.json'), 'w'), indent=1)
    table = {}
    written = []
    marks_any = np.zeros(len(P), bool)
    for key in LV.ORDER:
        if ONLY and key != ONLY:
            continue
        col, parts = LP.colour(key, P, N, nm, TB, aa, return_parts=True)
        marks_any |= parts['marks']
        img = T.fill_outside(to_img(mask, col), mask, 24)
        fn = f'lf40_livery_{key}.png'
        T.save_png(img, os.path.join(OUT, fn)); written.append(os.path.join(OUT, fn))
        sc = LV.SCHEMES[key]
        table[key] = dict(texture=fn, name=sc['name'], label=sc['name'], faction=sc['faction'], both=False, glossiness=sc['gloss'],
                          colors=top_colors(img, mask))
        if key == LV.SKIN_DEFAULT:
            T.save_png(img, os.path.join(OUT, 'lf40_skin_b.png')); written.append(os.path.join(OUT, 'lf40_skin_b.png'))
        log('livery', key, table[key]['colors'][:2])
    if ONLY:
        # R6fix: re-bake ONE livery: its row of lf40_liveries.json (top colours) and the atlas manifest (sha of every texture in the folder,
        # the others unchanged) are rewritten; nothing else is touched
        jp = os.path.join(OUT, 'lf40_liveries.json')
        tab = json.load(open(jp))
        assert list(tab) == LV.ORDER and ONLY in tab, 'lf40_liveries.json does not hold the eight rows'
        tab[ONLY] = table[ONLY]
        json.dump(tab, open(jp, 'w'), indent=1)
        man = os.path.join(OUT, 'lf40_atlas_manifest.json')
        old = json.load(open(man))
        os.remove(man)
        m = AG.write_manifest(man, 'LF40', AG.scene_parts(), bpy.data.filepath, AG.atlas_textures(OUT, 'lf40'),
                              written_by=old.get('written_by', 'blender/lf40/build_textures_lf40.py'), note=old.get('note', ''))
        log('only', ONLY, 'atlas manifest', m['atlas_hash'], 'textures', len(m['textures']))
        return
    json.dump(table, open(os.path.join(OUT, 'lf40_liveries.json'), 'w'), indent=1)
    G = LP.groups(nm)
    H, _ = LP.heights(P, N, G, TB, marks_any)
    line = np.clip(-H / 0.0007, 0, 1)
    Hd = T.fill_outside(to_img(mask, H), mask, 8)
    T.save_png(T.encode_normal(T.normal_from_height(Hd, ts, 2.5)), os.path.join(OUT, 'lf40_skin_n.png'))
    cowl = G['engine'] & ~G['sensor'] & (P[:, 1] > TB['cowl_front'] - LV.LE_BAND_W)
    met = np.where(cowl, 0.30, 0.18).astype(F32)
    sm = np.where(cowl, 0.40, 0.34).astype(F32) * (1 - 0.3 * line)
    T.save_png(T.fill_outside(to_img(mask, np.stack([met] * 3, -1)), mask, 24), os.path.join(OUT, 'lf40_skin_m.png'),
               alpha=T.fill_outside(to_img(mask, sm), mask, 24))
    T.save_png(T.fill_outside(to_img(mask, np.clip(1 - 0.35 * line, 0, 1)), mask, 24), os.path.join(OUT, 'lf40_skin_ao.png'))
    import hole_damage189 as HD
    rgb, alpha, Hh, st = HD.build(T, P, scale=0.6, seed=1940, log=log)
    T.save_png(T.fill_outside(to_img(mask, rgb), mask, 24), os.path.join(OUT, 'lf40_skin_dmg_b.png'), alpha=to_img(mask, alpha, fill=HD.FILL_ALPHA))
    Hdm = T.fill_outside(to_img(mask, Hh), mask, 8)
    T.save_png(T.encode_normal(T.normal_from_height(Hdm, ts, 3.0)), os.path.join(OUT, 'lf40_skin_dmg_n.png'))
    props()
    man = os.path.join(OUT, 'lf40_atlas_manifest.json')
    if os.path.exists(man):
        os.remove(man)
    m = AG.write_manifest(man, 'LF40', AG.scene_parts(), bpy.data.filepath, AG.atlas_textures(OUT, 'lf40'),
                          written_by='blender/lf40/build_textures_lf40.py',
                          note='R6: eight liveries + the LF-40 skin maps baked on this model (the A6M2 r8o pack order, mast / canopy / R3 objects after it)')
    log('damage', json.dumps(st))
    log('atlas manifest', m['atlas_hash'], 'liveries', len(table), 'textures', len(m['textures']))


main()
