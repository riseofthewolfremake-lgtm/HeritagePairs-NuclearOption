"""Me 262 cockpit rebuild (2026-12-24 user review): bake the cockpit atlas (material 'ckatlas', UV0) into the stock cockpit map set, the A6M2
method (a6m2 bake_ck_atlas) with procedural paint, wear and fasteners.

  blender --background <me262.blend> --python-exit-code 1 --python blender/me262/textures/bake_ck_atlas_me262.py -- [--out assets/textures_me262] [--res 4096] [--samples 64]

Writes me262_ck_b.png (sRGB), me262_ck_n.png (tangent normal, OpenGL), me262_ck_m.png (R metallic, A smoothness), me262_ck_ao.png and
me262_ck_atlas.json. Everything is computed from our own mesh and noise: no reference image is read. The .blend is not saved.
"""
import bpy, os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'blender', 'v2', 'textures'), os.path.join(ROOT, 'blender', 'v2'), os.path.join(ROOT, 'blender'), os.path.join(HERE, '..')]
import tex_lib as T
import me262_ck2_atlas as CA
import me262_ck2 as CK2
import me262_spec as S
F = np.float32
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
OUT = os.path.abspath(arg('--out', os.path.join(ROOT, 'assets', 'textures_me262'))); RES = int(arg('--res', CA.RES)); SMP = int(arg('--samples', 64))
log = lambda *a: print('[me262]', 'ck atlas:', *a, flush=True)
K = S.K
objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == CA.MAT]
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices:
        d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU'
except Exception as e:
    log('CPU bake', e)
sc.cycles.use_denoising = False; sc.render.bake.margin = 0; sc.render.bake.use_clear = True
if sc.world is None:
    sc.world = bpy.data.worlds.new('w')
# occluders: the cockpit view only (exterior canopy, glass and the movers' lamps do not shade)
for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name.startswith(('canopy_', 'ck_armour', 'gauge_')) or o.name in ('ck_revi_glass', 'ck_revi_reticle', 'ck_dial_glass')):
        o.hide_render = True
for m in bpy.data.materials:
    if m.name == 'glass':
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(b.outputs[0], a.inputs[0])
mat = bpy.data.materials[CA.MAT]; mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); geo = nt.nodes.new('ShaderNodeNewGeometry'); tgt = nt.nodes.new('ShaderNodeTexImage')
att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_name = 'ck_paint'; bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
bev = nt.nodes.new('ShaderNodeBevel'); bev.samples = 8; bev.inputs['Radius'].default_value = 0.0016
bev2 = nt.nodes.new('ShaderNodeBevel'); bev2.samples = 8; bev2.inputs['Radius'].default_value = 0.0035
aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value = 0.012; aon.samples = 16
dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; nt.links.new(bev2.outputs[0], dot.inputs[0]); nt.links.new(geo.outputs['Normal'], dot.inputs[1])
comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(dot.outputs['Value'], comb.inputs[0]); nt.links.new(aon.outputs['AO'], comb.inputs[1]); nt.links.new(att.outputs['Fac'], comb.inputs[2])
nt.links.new(em.outputs[0], out.inputs[0]); nt.links.new(bev.outputs[0], bsdf.inputs['Normal'])
for o in bpy.data.objects:
    o.select_set(False)
for o in objs:
    o.hide_set(False); o.hide_render = False; o.select_set(True); o.data.uv_layers.active = o.data.uv_layers[0]
    for i, s_ in enumerate(o.material_slots):                 # other slots of the object bake into a throw-away image
        m = s_.material
        if m and m.name != CA.MAT:
            m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.get('junk') or bpy.data.images.new('junk', 8, 8); m.node_tree.nodes.active = t
bpy.context.view_layer.objects.active = objs[0]


def bake(kind, samples, src=None):
    im = bpy.data.images.new('b', RES, RES, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.zeros(RES * RES * 4, F))
    tgt.image = im; nt.nodes.active = tgt; sc.cycles.samples = samples
    if src is not None:
        nt.links.new(src, em.inputs['Color'])
    nt.links.new((bsdf if kind == 'NORMAL' else em).outputs[0], out.inputs[0])
    bpy.ops.object.bake(type=kind, margin=0, use_clear=True)
    a = np.empty(RES * RES * 4, F); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(RES, RES, 4)


aP = bake('EMIT', 1, geo.outputs['Position']); mask = aP[..., 3] > 0.5
posn = nt.nodes.new('ShaderNodeVectorMath'); posn.operation = 'MULTIPLY_ADD'; nt.links.new(geo.outputs['Normal'], posn.inputs[0]); posn.inputs[1].default_value = (0.5,) * 3; posn.inputs[2].default_value = (0.5,) * 3
aN = bake('EMIT', 1, posn.outputs[0]); aE = bake('EMIT', 24, comb.outputs[0]); aI = bake('EMIT', 1, att.outputs['Fac'])
sc.world.light_settings.distance = 0.22; aO = bake('AO', SMP); aT = bake('NORMAL', 24)
P = aP[mask][:, :3] / K; N = aN[mask][:, :3] * 2 - 1; pid = np.clip(np.rint(aI[mask][:, 0]), 0, len(CA.NAMES) - 1).astype(int)
bevd = np.clip(aE[mask][:, 0], 0, 1); lao = np.clip(aE[mask][:, 1], 0, 1); ao = np.clip(aO[mask][:, 0], 0, 1); tn = aT[mask][:, :3] * 2 - 1
del aP, aN, aE, aI, aO, aT
n = len(P); log(f'{len(objs)} objects, {n} texels ({n / RES / RES:.3f})')
a3 = sum(p.area for o in objs for p in o.data.polygons if p.material_index == 0); ts = math.sqrt(a3 / n)          # built metres per texel
col = np.array([CA.PAINTS[k][0] for k in CA.NAMES], F)[pid]; met = np.array([CA.PAINTS[k][1] for k in CA.NAMES], F)[pid]
smo = np.array([CA.PAINTS[k][2] for k in CA.NAMES], F)[pid]; wear = np.array([CA.PAINTS[k][3] for k in CA.NAMES], F)[pid]; kind = np.array([CA.PAINTS[k][4] for k in CA.NAMES])[pid]
s2l = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4).astype(F); l2s = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055).astype(F)
noise = lambda fr, oc, sd: T.fbm(P.astype(F), fr, oc, seed=sd); ss = T.smoothstep
val = np.ones(n, F); hgt = np.zeros(n, F)
paint = np.isin(kind, ['paint'])
# paint tone: large soft stains, a brown-violet cast in patches, fine orange peel
n1 = noise(7.0, 4, 11); n2 = noise(28.0, 3, 23); n3 = noise(420.0, 2, 37)
val *= np.where(paint, 0.90 + 0.20 * n1 + 0.10 * (n2 - 0.5), 1.0); warm = ss(0.52, 0.78, noise(5.0, 3, 71)) * paint * 0.55
col = col * (1 - warm[:, None] * np.array([0.02, 0.09, 0.13], F)); hgt += np.where(paint, (n3 - 0.5) * 0.00009 + (n2 - 0.5) * 0.00055 + (n1 - 0.5) * 0.0016, 0)      # orange peel, hammered and pressed sheet
# grime in the corners and towards the floor, dust on level faces low down
gr = (1 - ao) ** 1.2; low = 1 - ss(0.02, 0.55, P[:, 2]); hood = P[:, 2] > 0.565
val *= 1 - np.where(hood, 0.10, 0.34) * gr * (0.6 + 0.8 * n2); val *= 1 - 0.16 * low * paint; val *= 1 - 0.46 * (1 - lao) * (0.6 + 0.8 * n2)                      # dirt line round every raised plate, rivet and flange
stain = ss(0.60, 0.80, noise(14.0, 4, 91)) * paint * wear; val *= 1 - 0.19 * stain
# convex edges: worn to primer, then bare metal; a few larger chips and scratches on open faces
edge = ss(0.004, 0.06, 1 - bevd) * ss(0.80, 0.97, lao); w1 = noise(34.0, 4, 57); w2 = noise(210.0, 3, 61)
f = wear * edge * ss(0.36, 0.62, w1 * 0.62 + w2 * 0.38); rub = wear * edge * 0.55
chip = (f > 0.485) & (wear > 0.05)
patch = noise(11.0, 3, 131); c2 = (ss(0.715, 0.75, noise(120.0, 4, 133)) * ss(0.60, 0.72, patch) * wear) > 0.5; chip |= c2 & paint
hal = np.zeros((RES, RES), F); hal[mask] = chip; hal = T.blur(hal, 2)[mask]                         # soft primer halo round every chip
lin = s2l(col) * val[:, None] ** 1.6
lin = lin * (1 + 0.55 * rub[:, None]) ; prim = s2l(np.array([0.50, 0.475, 0.47], F)); h_ = np.clip(hal * 1.3, 0, 1)[:, None] * 0.45 * (paint[:, None]); lin = lin * (1 - h_) + prim * h_
metal = s2l(np.array([0.60, 0.595, 0.585], F)) * (0.75 + 0.5 * w2)[:, None]; dark = np.isin(pid, [CA.NAMES.index(k) for k in ('k_black', 'k_gun', 'k_knurl')])
metal = metal * np.where(dark, 0.55, 1.0)[:, None]
lin = np.where(chip[:, None], metal, lin); met = np.where(chip, 0.55, met); smo = np.where(chip, 0.46, smo); hgt -= chip * 0.00016
# hair scratches: thin iso-lines of stretched noise
Q = P * np.array([9.0, 60.0, 26.0], F) + noise(9.0, 2, 15)[:, None] * 1.5; sc1 = np.abs(T.vnoise(Q.astype(F), 1.0, 141) - 0.5)
scr = (sc1 < 0.0030) & (noise(30.0, 2, 143) > 0.66) & paint & (wear > 0.5); lin[scr] = lin[scr] * 1.45 + 0.012
# materials with their own surface
le = kind == 'leather'
if le.any():
    g = 1 - np.abs(noise(230.0, 3, 201) - 0.5) * 2; g2 = noise(45.0, 3, 203); lin[le] *= (0.72 + 0.45 * (1 - g) + 0.30 * (g2 - 0.5))[le, None]; hgt[le] -= (ss(0.80, 1.0, g) * 0.00035)[le]
    lin[le] *= (1 + 0.9 * edge * w1)[le, None]
kn = kind == 'knurl'
if kn.any():
    a = np.arctan2(P[:, 1] - CK2.L.STICK['pivot'][1], P[:, 0]); u = a * 0.0175; p_ = 0.0032                       # diamond knurl round the stick axis
    far = np.abs(P[:, 0]) > 0.1; u = np.where(far, np.arctan2(P[:, 1] + 0.300, P[:, 0] - 0.343) * 0.0125, u)         # lamp grip
    k1 = np.abs(np.mod((u + P[:, 2]) / p_, 1.0) - 0.5) * 2; k2 = np.abs(np.mod((u - P[:, 2]) / p_, 1.0) - 0.5) * 2; d_ = np.minimum(1 - k1, 1 - k2)
    hgt[kn] += (ss(0.0, 0.7, d_) * 0.0005)[kn]; lin[kn] *= (0.55 + 0.75 * ss(0.0, 0.7, d_))[kn, None]
lm = kind == 'lam'
if lm.any():                                                 # glass / film layers of the armoured pane, parallel to it
    fr, H = CK2.ws_frame(); d_ = (P[lm] - np.array(fr[0], F)) @ np.array(fr[3], F); s_ = 0.5 + 0.5 * np.sin(2 * np.pi * d_ / 0.0105); b_ = ss(0.35, 0.75, s_)
    lin[lm] = s2l(np.array([0.24, 0.205, 0.15], F)) * (1 - b_[:, None]) + s2l(np.array([0.60, 0.535, 0.40], F)) * b_[:, None]; lin[lm] *= (0.80 + 0.35 * n2[lm])[:, None]
wb = kind == 'web'
if wb.any():                                                 # woven belt: twill ribs across both directions
    q_ = P / 0.0026; w_ = np.sin(2 * np.pi * (q_[:, 0] + q_[:, 1])) * np.sin(2 * np.pi * (q_[:, 0] - q_[:, 1])); hgt[wb] += (0.00018 * w_)[wb]; lin[wb] *= (0.86 + 0.16 * w_ + 0.22 * (n2 - 0.5))[wb, None]
wd = pid == CA.NAMES.index('k_wood')
if wd.any():
    lin[wd] *= (0.82 + 0.36 * T.vnoise((P * np.array([40, 40, 620], F)).astype(F), 1.0, 301))[wd, None]
# panel joints (grey paint): lines on the tub sheets
gy = np.isin(pid, [CA.NAMES.index(k) for k in ('k_grey', 'k_dark')]); tub = gy & (P[:, 2] < 0.57)
def joint(sel, d, w=0.0008):
    w = max(w, ts * 0.8); m_ = sel & (np.abs(d) < w * 2.2); g = np.exp(-(d[m_] / w) ** 2); hgt[m_] -= 0.0004 * g; lin[m_] *= (1 - 0.55 * g)[:, None]
joint(tub & (np.abs(P[:, 2] + 0.055) < 0.004), P[:, 1] + 0.20)
# flush fasteners collected by the geometry (me262_ck2.SCREWS)
CK2.tub(); nsc = 0; order = np.argsort(P[:, 1]); Ys = P[order, 1]
for (p, nn, r) in CK2.SCREWS:
    a, b = np.searchsorted(Ys, (p[1] - 0.007, p[1] + 0.007)); ix = order[a:b]; d = P[ix] - np.array(p, F); d2 = np.sqrt((d ** 2).sum(1)); q = d2 < 0.007
    if not q.any():
        continue
    nsc += 1; ix = ix[q]; d2 = d2[q]; d = d[q]; nv = np.array(nn, F); nv /= np.linalg.norm(nv); t1 = np.cross(nv, (0.3, 0.5, 0.81)); t1 /= np.linalg.norm(t1); sl = np.abs(d @ t1)
    ringm = np.exp(-((d2 - r) / 0.0005) ** 2); head = d2 < r - 0.0003
    hgt[ix] -= 0.00035 * ringm; hgt[ix[head]] += 0.00025 * np.sqrt(np.clip(1 - (d2[head] / r) ** 2, 0, 1)); slot = head & (sl < max(0.00055, ts * 0.45)); hgt[ix[slot]] -= 0.0004
    lin[ix] *= (1 - 0.35 * ringm)[:, None]; lin[ix[head]] = lin[ix[head]] * 0.80 + s2l(np.array([0.42, 0.42, 0.42], F)) * 0.20; lin[ix[slot]] *= 0.45
smo = np.clip(smo * (0.86 + 0.22 * n2) * (0.82 + 0.18 * ao) - 0.05 * stain, 0.04, 0.95)
Hm = np.zeros((RES, RES), F); Hm[mask] = hgt; Hm = T.fill_outside(Hm[..., None], mask, 4)[..., 0]; nr = T.normal_from_height(Hm, ts, 1.25)[mask]
nn = np.stack([tn[:, 0] + nr[:, 0], tn[:, 1] + nr[:, 1], np.maximum(tn[:, 2], 0.05) * nr[:, 2]], 1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)


def img(v, ch, fill):
    a = np.full((RES, RES, ch), fill, F); a[mask] = v.reshape(-1, ch); return T.fill_outside(a, mask, 6)


os.makedirs(OUT, exist_ok=True); base = np.clip(l2s(np.clip(lin, 0, 1)), 0, 1)
T.save_png(img(base, 3, 0.3), os.path.join(OUT, 'me262_ck_b.png')); T.save_png(img(T.encode_normal(nn), 3, 0.5), os.path.join(OUT, 'me262_ck_n.png'))
M = img(np.stack([met, met, met, smo], 1), 4, 0.0); T.save_png(M[..., :3], os.path.join(OUT, 'me262_ck_m.png'), alpha=M[..., 3])
T.save_png(img(np.where(hood, 0.35 + 0.65 * ao, 0.12 + 0.88 * ao), 1, 1.0)[..., 0], os.path.join(OUT, 'me262_ck_ao.png'))
g = pid == 0
st = dict(res=RES, coverage=round(n / RES / RES, 4), texel_mm=round(ts * 1000, 3), objects=sorted(o.name for o in objs), samples=SMP, ao_mean=round(float(ao.mean()), 3), chips=int(chip.sum()), fasteners=nsc,
          grey_base_mean=[round(float(v), 3) for v in base[g].mean(0)], paints={k: int((pid == i).sum()) for i, k in enumerate(CA.NAMES)})
json.dump(st, open(os.path.join(OUT, 'me262_ck_atlas.json'), 'w'), indent=1); log(json.dumps(st))
