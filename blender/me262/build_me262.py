"""Me 262 A-1a round R1: SKELETON exterior model (docs/me262_design.md 4.1-4.6, 13, 14 R1). Outline quality, correct proportions.

  blender --background --factory-startup --python-exit-code 1 --python blender/me262/build_me262.py -- --out assets/model_me262/me262.blend

Builds the 23 AeroParts (design 4.3) with their break lines, nacelles (intake lip, starter cone, duct to a dark compressor face, jet pipe,
exhaust cone), tricycle gear on the spec retraction axes with belly / nose well cut-outs and liners, the side-hinged hood (hoodMount
local X along the right sill > hoodHinge identity > hood: design 4.6), an R1 cockpit box with pilot_eye / pilot_seat empties, gun ports
and muzzle empties at the spec positions, R4M hardpoint + rail empties, thrust empties, simple internals behind every split, two-sided
skin (solidified, inner paint slot), every left part mirrored exactly to the right, one shared skin UV atlas (2048, placeholder),
the contract JSON for the checks and the Unity builder. Reads only me262_spec numbers (no reference file).
"""
import bpy, sys, os, json, math
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for m in [k for k in list(sys.modules) if k.startswith('me262_')]:
    del sys.modules[m]
import me262_spec as S
import me262_geom as G
import me262_fuselage as FU
import me262_wing as W
import me262_nacelle as NA
import me262_gear as GR
import me262_cockpit as CK
import me262_internals as IN
import me262_details as DT
import me262_r5 as R5

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(HERE, '..', '..', 'assets', 'model_me262', 'me262.blend')
MODEL = os.path.dirname(OUT)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEX = os.path.abspath(argv[argv.index('--tex') + 1]) if '--tex' in argv else os.path.join(ROOT, 'assets', 'textures_me262')   # R5: --tex for scratch builds
os.makedirs(MODEL, exist_ok=True); os.makedirs(TEX, exist_ok=True)


def log(*a):
    print('[me262]', *a)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
SK = ['me262_skin', 'inner']                       # outer + inner skin slots (solidify material offset 1)
GL = ['glass', 'glass']
P = G.P
OBJ = {}


def reg(o, kind, info=None):
    OBJ[o.name] = o
    o['me262_kind'] = kind
    if info is not None:
        o['b25_info'] = json.dumps(info)
    return o


# ================================================================================================= CoM root
items = S.mass_items(fuel_frac=0.8, ammo_frac=1.0, racks=False)
M_spawn, cg_pre = S.com(items)
ROOTE = G.empty('ME262_root', P(cg_pre), size=0.3, info=dict(note=f'CoM at spawn (fuel 80 %, full ammo, no racks), {M_spawn:.0f} kg'))
OBJ['ME262_root'] = ROOTE

# ================================================================================================= cutters (removed at the end)
cut = {}
cut['main'] = G.make_obj('cut_main', GR.main_cutter(), ['metal_dark'])
for side, L in ((-1, 'L'), (1, 'R')):
    cut['slot_' + L] = G.make_obj('cut_slot_' + L, GR.slot_cutter(side), ['metal_dark'])
cut['nose'] = G.make_obj('cut_nose', GR.nose_cutter(), ['metal_dark'])
cut['trough'] = G.make_obj('cut_trough', GR.trough_cutter(), ['metal_dark'], merge=None)
for c in cut.values():
    c.hide_render = True; c.hide_viewport = True

# ================================================================================================= fuselage parts
root = G.make_obj('root', FU.fus_segment(FU.BREAKS['nose_root'], FU.BREAKS['root_rear'], opening=True), SK, solid=True)
G.boolean_cut(root, [cut['main'], cut['slot_L'], cut['slot_R']])
stubs = []
for side, L in ((-1, 'L'), (1, 'R')):
    st = G.make_obj('stub_' + L, W.wing_panel(W.X_STUB_IN, W.X_ROOT, side), SK, solid=True)
    G.boolean_cut(st, [cut['main'], cut['slot_' + L]])
    stubs.append(st)


def join(target, others):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in [target] + others:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


join(root, stubs)
G.set_origin(root, None)
G.set_parent(root, ROOTE)
reg(root, 'aeropart')

nose = G.make_obj('fus_nose', FU.fus_segment(4.1, FU.BREAKS['nose_root']), SK, solid=True)
G.boolean_cut(nose, [cut['nose'], cut['trough']])
G.set_origin(nose, None); G.set_parent(nose, root); reg(nose, 'aeropart')
rear = G.make_obj('fus_rear', FU.fus_segment(FU.BREAKS['root_rear'], FU.BREAKS['rear_tail']), SK, solid=True, parent=root)
reg(rear, 'aeropart')
tail = G.make_obj('fus_tail', FU.fus_segment(FU.BREAKS['rear_tail'], -6.5), SK, solid=True)
fin = G.make_obj('fin_tmp', W.fin_body(), SK)
join(tail, [fin])
G.set_origin(tail, None); G.set_parent(tail, rear); reg(tail, 'aeropart')
FIN_SHELL = None
if S.R5_INTERNALS:                                  # R5: the fin is a closed one-sided shell (not solidified): inward inner shell, as the nacelles
    fin_t = G.make_obj('fin_tmp2', W.fin_body(), SK)
    FIN_SHELL = R5.inner_shell(fin_t, 'fin_inner', depth=0.003, thin=getattr(S, 'R8H_TIPS', False))     # r8h: thin-tip clamp
    G.set_parent(FIN_SHELL, tail)
    bpy.data.objects.remove(fin_t)
    reg(FIN_SHELL, 'inner_shell')

# rudder (hinge local X = +z world, i.e. up the hinge line)
mb, p0, p1 = W.rudder()
ax = (p1 - p0).normalized()
xr = ax; zr = V((0, -1, 0)); yr = zr.cross(xr)
rud = G.make_obj('rudder', mb, ['me262_skin'], origin=P(p0), rot=Matrix((xr, yr, zr)).transposed(), parent=tail)
reg(rud, 'control', dict(kind='control', hinge_axis=list(xr), hinge_p0=list(P(p0)), hinge_p1=list(P(p1))))


def hinge_frame(p0, p1, up=V((0, 0, 1))):
    x = (P(p1) - P(p0)).normalized()
    if x.x < 0:
        x = -x
    z = (up - x * up.dot(x)).normalized()
    y = z.cross(x)
    return x, Matrix((x, y, z)).transposed()


# ================================================================================================= left wing, tail, nacelle, gear (mirrored to R)
LEFT = []
wi = G.make_obj('wing_inner_L', W.wing_panel(W.X_ROOT, W.X_IO, -1), SK, solid=True)
G.boolean_cut(wi, [cut['slot_L']])
G.set_origin(wi, None); G.set_parent(wi, root); reg(wi, 'aeropart'); LEFT.append(wi)
wo = G.make_obj('wing_outer_L', W.wing_panel(W.X_IO, W.X_TIP, -1), SK, solid=True, parent=wi); reg(wo, 'aeropart'); LEFT.append(wo)
wt = G.make_obj('wing_tip_L', W.wing_panel(W.X_TIP, S.HALF_SPAN, -1), SK, solid=True, parent=wo, thin=W.R8H); reg(wt, 'aeropart'); LEFT.append(wt)
for name in ('flap_in', 'flap_out', 'aileron'):
    mb, p0, p1, part = W.control_surface(name, -1)
    x, R = hinge_frame(p0, p1)
    o = G.make_obj(name + '_L', mb, ['me262_skin'], origin=P(p0), rot=R, parent=OBJ[part + '_L'])
    reg(o, 'control', dict(kind='control', hinge_axis=list(x), hinge_p0=list(P(p0)), hinge_p1=list(P(p1))))
    LEFT.append(o)
stab = G.make_obj('stab_L', W.stab_panel(-1), SK, solid=True, parent=tail, thin=W.R8H); reg(stab, 'aeropart'); LEFT.append(stab)
mb, p0, p1 = W.elevator(-1)
x, R = hinge_frame(p0, p1)
el = G.make_obj('elevator_L', mb, ['me262_skin'], origin=P(p0), rot=R, parent=stab)
reg(el, 'control', dict(kind='control', hinge_axis=list(x), hinge_p0=list(P(p0)), hinge_p1=list(P(p1)))); LEFT.append(el)

nac = G.make_obj('nacelle_L', NA.nacelle(-1), ['me262_skin', 'metal_dark'] + (['heat'] if S.R3_DETAIL else []), parent=wi); reg(nac, 'aeropart'); LEFT.append(nac)
sb = G.make_obj('starter_L', NA.starter_bullet(-1), ['frame'], parent=nac); reg(sb, 'detail'); LEFT.append(sb)
ec = G.make_obj('exhaust_cone_L', NA.exhaust_cone(-1), [NA.HEAT], parent=nac); reg(ec, 'detail'); LEFT.append(ec)

mb, g = GR.main_leg(-1)
if S.R3_DETAIL:
    mb.extend(DT.leg_cover(-1))                      # R3: leg cover, flush in the belly slot when stowed
    if S.R3A_ART:
        mb.extend(DT.wheel_cover(-1))                # R3a: wheel cover on the leg (outboard lower half of the wheel)
leg = G.make_obj('gear_main_L_leg', mb, ['gear_metal'] + (['me262_skin'] if S.R3_DETAIL else []), origin=P(g['pivot']), parent=wi, merge=None)
reg(leg, 'gear', dict(pivot=list(P(g['pivot'])), retract_axis_world=list(g['axis']), retract_deg=g['deg'],
                      wheel_down=list(P(g['wheel_down'])), wheel_up=list(P(g['wheel_up'])), axis_mirror='pseudo'))
LEFT.append(leg)
whl = G.make_obj('gear_main_L_wheel', GR.main_wheel(-1), ['tyre', 'gear_metal'], origin=P(g['wheel_down']), parent=leg)
reg(whl, 'wheel', dict(radius=g['r'] * S.K)); LEFT.append(whl)
sl_in = G.make_obj('well_slot_root_L', GR.slot_liner(-1), ['metal_dark'], merge=None, parent=root); reg(sl_in, 'liner')
if S.R3_DETAIL:
    G.boolean_cut(sl_in, [cut['main']])                         # R3 gear travel: no slot wall inside the wheel well
LEFT.append(sl_in)
wl = G.make_obj('well_main', GR.main_liner(), ['metal_dark'], parent=root, merge=None); reg(wl, 'liner')
if S.R3_DETAIL:
    G.boolean_cut(wl, [cut['slot_L'], cut['slot_R']])          # R3 gear travel: the leg enters the well through the slot (no wall across it)

for part in ('wing_inner', 'wing_outer', 'wing_tip'):
    mb_ = R5.int_wing(part, -1) if S.R5_INTERNALS else IN.int_wing(part, -1)
    io = G.make_obj(f'int_{part}_L', mb_, R5.mats_of(mb_) if S.R5_INTERNALS else ['metal_dark'], merge=None, parent=OBJ[part + '_L']); reg(io, 'internal'); LEFT.append(io)
    if S.R3_DETAIL and part == 'wing_inner':
        G.boolean_cut(io, [cut['slot_L']])                      # R3 gear travel: rib / spar cut-outs where the leg swings through

# ================================================================================================= R5 left-side internals / seam backing (mirrored with the rest)
R5OBJ = {} if FIN_SHELL is None else {'fin_inner': ('inner_shell', 'fus_tail')}      # name -> (kind, owning part)
DARK = {}
if S.R5_INTERNALS:
    K_ = S.K
    mb_ = R5.int_stab(-1)
    o = G.make_obj('int_stab_L', mb_, R5.mats_of(mb_), merge=None, parent=stab); reg(o, 'internal'); LEFT.append(o); R5OBJ[o.name] = ('internal', 'stab_L')
    o = R5.inner_shell(nac, 'nacelle_inner_L'); reg(o, 'inner_shell'); LEFT.append(o); R5OBJ[o.name] = ('inner_shell', 'nacelle_L')
    mb_ = R5.jumo(-1)
    o = G.make_obj('jumo_L', mb_, R5.mats_of(mb_), merge=None, parent=nac); reg(o, 'internal'); LEFT.append(o); R5OBJ[o.name] = ('internal', 'nacelle_L')
    mb_ = R5.nacelle_ceiling(-1)
    if mb_ is not None:
        o = G.make_obj('nacelle_ceiling_L', mb_, ['metal_dark'], merge=None, parent=nac); reg(o, 'internal'); LEFT.append(o); R5OBJ[o.name] = ('internal', 'nacelle_L')
    # seam backing on the left wing / stab break ends (x < 0: inward = -1 toward the tip, +1 toward the root)
    ends_L = {'wing_inner_L': [(W.X_ROOT, -1, 'root'), (W.X_IO, 1, 'out')], 'wing_outer_L': [(W.X_IO, -1, 'root'), (W.X_TIP, 1, 'out')],
              'wing_tip_L': [(W.X_TIP, -1, 'root')], 'stab_L': [(W.STAB_X_IN, -1, 'root')]}
    for pn, ends in ends_L.items():
        DARK[pn] = R5.darken_inner(OBJ[pn], [(0, -x * K_, s_) for x, s_, e in ends])
        for x, s_, e in ends:
            b_ = R5.seam_band(OBJ[pn], f'seam_{pn}_{e}', 0, -x * K_, s_, xz_filter=True)
            if b_ is not None:
                reg(b_, 'seam'); LEFT.append(b_); R5OBJ[b_.name] = ('seam', pn)

# ================================================================================================= R3 left-side details (mirrored with the rest)
R3OBJ = []
if S.R3_COVES:
    for name in ('flap_in', 'flap_out', 'aileron'):
        mb, part = W.shroud(name, -1)
        o = G.make_obj(f'shroud_{name}_L', mb, [W.SHROUD_MAT], parent=OBJ[part + '_L']); reg(o, 'detail'); LEFT.append(o); R3OBJ.append(o.name)
    o = G.make_obj('shroud_elevator_L', W.shroud_elevator(-1), [W.SHROUD_MAT], parent=stab); reg(o, 'detail'); LEFT.append(o); R3OBJ.append(o.name)
if S.R3_DETAIL:
    for nm, fn, mats in (('compressor', DT.compressor, ['metal_dark', 'gear_metal']), ('oil_ring', DT.oil_ring, ['me262_skin']),
                         ('starter_handle', DT.starter_handle, ['metal_dark', 'frame'])):
        o = G.make_obj(f'{nm}_L', fn(-1), mats, parent=sb if nm == 'starter_handle' else nac, merge=None); reg(o, 'detail'); LEFT.append(o); R3OBJ.append(o.name)

# mirror every left object to the right; parents mapped by name
for o in LEFT:
    rn = o.name.replace('_L', '_R') if o.name.endswith('_L') or '_L_' in o.name else o.name + '_R'
    if o.name.endswith('_L'):
        rn = o.name[:-2] + '_R'
    else:
        rn = o.name.replace('_L_', '_R_')
    par = o.parent.name if o.parent else None
    if par and (par.endswith('_L') or '_L_' in par):
        par = par[:-2] + '_R' if par.endswith('_L') else par.replace('_L_', '_R_')
    r = G.mirror_obj(o, rn, parent=OBJ.get(par) or bpy.data.objects.get(par))
    r['me262_kind'] = o['me262_kind']
    OBJ[rn] = r
R3OBJ += [n[:-2] + '_R' for n in list(R3OBJ) if n.endswith('_L')]
# mirrored retraction: same angle about the pseudo-vector-mirrored axis -> recompute from the geometry module (exact)
for side, L in ((-1, 'L'), (1, 'R')):
    g = GR.main_geom(side)
    o = OBJ[f'gear_main_{L}_leg']
    o['b25_info'] = json.dumps(dict(pivot=list(P(g['pivot'])), retract_axis_world=list(g['axis']), retract_deg=g['deg'],
                                    wheel_down=list(P(g['wheel_down'])), wheel_up=list(P(g['wheel_up']))))

# nose gear
mb, g = GR.nose_leg()
if S.R3_DETAIL:
    mb.extend(DT.landing_light(g))                   # R3: nose-leg landing light (lamp + plain lens, no LED)
nleg = G.make_obj('gear_nose_leg', mb, ['gear_metal'] + (['metal_dark', 'lens_white' if S.R4_EXTERIOR else 'glass'] if S.R3_DETAIL else []), origin=P(g['pivot']), parent=nose, merge=None)
reg(nleg, 'gear', dict(pivot=list(P(g['pivot'])), retract_axis_world=list(g['axis']), retract_deg=g['deg'],
                       wheel_down=list(P(g['wheel_down'])), wheel_up=list(P(g['wheel_up']))))
nwh = G.make_obj('gear_nose_wheel', GR.nose_wheel(), ['tyre', 'gear_metal'], origin=P(g['wheel_down']), parent=nleg)
reg(nwh, 'wheel', dict(radius=g['r'] * S.K))
nl = G.make_obj('well_nose', GR.nose_liner(), ['metal_dark'], merge=None, parent=nose); reg(nl, 'liner')

def dark_inner_faces(o):
    """r5r6c: faces of a canopy frame that the pilot can see (from the eye and four head positions round it) -> 'ck_grey' (RLM 66 interior);
    the rest keep 'frame'. Visibility, not the normal: the bows / sills are open lofts, so their normals do not say which side faces in."""
    if not getattr(S, 'R5R6C_FRAME_DARK', False):
        return 0
    from mathutils.bvhtree import BVHTree
    me = o.data
    if 'ck_grey' not in [m_.name for m_ in me.materials]:
        me.materials.append(G.mat('ck_grey'))
    k = [m_.name for m_ in me.materials].index('ck_grey')
    mw = o.matrix_world
    wv = [mw @ v_.co for v_ in me.vertices]
    bvh = BVHTree.FromPolygons(wv, [pl.vertices[:] for pl in me.polygons], epsilon=0.0)
    e0 = P(S.EYE); d_ = 0.08 * S.K
    eyes = [e0] + [e0 + V(q) * d_ for q in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0))]
    n_ = 0
    for pl in me.polygons:
        c = mw @ pl.center
        for e in eyes:
            dv = c - e; L_ = dv.length
            if L_ < 1e-6:
                continue
            hit = bvh.ray_cast(e, dv / L_, L_ + 1e-4 * S.K)
            if hit[2] == pl.index or (hit[3] is not None and hit[3] >= L_ - 2e-4 * S.K):
                pl.material_index = k; n_ += 1
                break
    return n_


# ================================================================================================= canopy (design 4.6)
if S.R3A_ART:                                        # R3a: flat armoured front panel + flat side panes, sloping corner posts, top frame
    ws = G.make_obj('canopy_windscreen', FU.windscreen_glass(), GL, solid=True)
    frm = G.MB(); frm.extend(FU.windscreen_frame()); frm.extend(FU.bow(0.175))
else:
    wsm = G.MB(); wsm.extend(FU.canopy_glass(0.597, 0.175))
    ws = G.make_obj('canopy_windscreen', wsm, GL, solid=True)
    frm = G.MB(); frm.extend(FU.bow(0.585)); frm.extend(FU.bow(0.175))
wsf = G.make_obj('canopy_windscreen_frame', frm, ['frame']); dark_inner_faces(wsf)
join(ws, [wsf]); G.set_origin(ws, None); G.set_parent(ws, root); reg(ws, 'canopy')

rgm = FU.canopy_glass(-0.767, -1.385)
rg = G.make_obj('canopy_rear', rgm, GL, solid=True)
frm = G.MB(); frm.extend(FU.bow(-0.767)); frm.extend(FU.bow(-1.375))
rgf = G.make_obj('canopy_rear_frame', frm, ['frame']); dark_inner_faces(rgf)
join(rg, [rgf]); G.set_origin(rg, None); G.set_parent(rg, root); reg(rg, 'canopy')

hp = V(S.HOOD_HINGE['point'])
hy = (FU.HOOD_Y[0] + FU.HOOD_Y[1]) / 2
# hinge line on the RIGHT sill: x = canopy base half-width, z = the sill height at mid hood (the spec point's y / x kept)
hinge_pt = V((FU.canopy_w(hy), hp.y, FU.upper_z(FU.body_row(hy), FU.canopy_w(hy))))
Rm = Matrix(((0, 1, 0), (-1, 0, 0), (0, 0, 1))).transposed()        # local X = +y (nose-ward), local Y = -x, local Z = +z
mount = G.empty('hoodMount', P(hinge_pt), parent=root, rot=Rm, size=0.12,
                info=dict(note='local X along the right sill, nose-ward (design 4.6)', hinge_axis_world=[0, 1, 0]))
OBJ['hoodMount'] = mount
hinge = G.empty('hoodHinge', P(hinge_pt), parent=mount, rot=Rm, size=0.1,
                info=dict(note='identity rest pose under hoodMount; opens +90 deg about local X (world +y) = to the RIGHT', open_deg=90.0,
                          hinge_axis=[0.0, 1.0, 0.0], opens='right'))
OBJ['hoodHinge'] = hinge
hm = G.MB(); hm.extend(FU.canopy_glass(0.157, -0.749))
hood = G.make_obj('canopy_hood', hm, GL, solid=True)
frm = G.MB(); frm.extend(FU.bow(0.145)); frm.extend(FU.bow(-0.737)); frm.extend(FU.sill_rail(0.157, -0.749, 1)); frm.extend(FU.sill_rail(0.157, -0.749, -1))
hf = G.make_obj('canopy_hood_frame', frm, ['frame']); dark_inner_faces(hf)
join(hood, [hf]); G.set_origin(hood, P(hinge_pt), Rm); G.set_parent(hood, hinge); reg(hood, 'canopy', dict(hinge='hoodHinge'))

# ================================================================================================= cockpit box (R1) + pilot empties
R4OBJ = []
CK2OBJ = []
if S.R4_COCKPIT and CK.L.CK2:       # 2026-12-24 user review: the rebuilt cockpit (me262_ck2.py), one atlas material + dial and placard sheets
    import me262_ck2 as CK2
    import me262_ck2_atlas as CA
    CA.register(G)
    RPANEL = Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))).transposed()
    for d in CK2.objects():
        n_ = d['name']; own = not (n_.startswith(('gauge_', 'ck_armour')) or n_ in ('ck_revi_glass', 'ck_revi_reticle'))     # own: winding made by me262_ck2
        o = G.make_obj(n_, d['mb'], list(dict.fromkeys(d['mb'].m)), merge=None, fix_winding=not own)
        if own:
            CA.finish(o, G)
            if any(m_.name == CA.MAT for m_ in o.data.materials):
                CK2OBJ.append(o)
        if 'dial_shadow' in o.data.materials:                  # open sheets: the closed-shell winding fix may turn them away from the pilot (culled in the game)
            ks = o.data.materials.find('dial_shadow'); fl_ = [p_ for p_ in o.data.polygons if p_.material_index == ks and p_.normal.y > 0]
            for p_ in fl_:
                p_.flip()
            o.data.update()
        if d['origin'] == 'parent':
            G.set_origin(o, P(hinge_pt), Rm)
        else:
            G.set_origin(o, P(d['origin']) if d['origin'] is not None else None, RPANEL if d['rot'] == 'panel' else None)
        G.set_parent(o, root if d['parent'] == 'root' else OBJ[d['parent']])
        reg(o, 'cockpit', d['info']); R4OBJ.append(o.name)
    OBJ['pilot_seat'] = G.empty('pilot_seat', P((0.0, (CK.L.SEAT['y_front'] + CK.L.SEAT['y_back']) / 2, CK.L.SEAT['pan_z'])), parent=root,
                                info=dict(note='seat pan centre, centreline'))
elif S.R4_COCKPIT:                  # R4: the period cockpit (me262_cockpit.r4_objects; design 5)
    RPANEL = Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))).transposed()   # local X toward the pilot (-y), local Z up (gauge movers)
    for d in CK.r4_objects():
        o = G.make_obj(d['name'], d['mb'], d['mats'], merge=None, origin=P(d['origin']) if d['origin'] is not None else None,
                       rot=RPANEL if d['rot'] == 'panel' else None)
        G.set_parent(o, root if d['parent'] == 'root' else OBJ[d['parent']])
        reg(o, 'cockpit', d['info']); R4OBJ.append(o.name)
    c_, w_, h_ = CK.tac_screen_frame()
    OBJ['tac_screen'] = G.empty('tac_screen', P(c_), parent=OBJ['ck_tub'], rot=RPANEL, size=0.03,
                                info=dict(note='compact retrofit tac screen quad (ME262Build makes it): faces the pilot (-y)', w=w_ * S.K, h=h_ * S.K))
    OBJ['pilot_seat'] = G.empty('pilot_seat', P((0.0, (CK.L.SEAT['y_front'] + CK.L.SEAT['y_back']) / 2, CK.L.SEAT['pan_z'])), parent=root,
                                info=dict(note='seat pan centre, centreline'))
else:
    for name, fn in (('ck_tub', CK.tub), ('ck_seat', CK.seat), ('ck_stick', CK.stick), ('ck_throttles', CK.throttles), ('ck_revi', CK.revi)):
        o = G.make_obj(name, fn(), ['interior', 'metal_dark'], parent=root, merge=None); reg(o, 'cockpit')
    OBJ['pilot_seat'] = G.empty('pilot_seat', P((0.0, (CK.SEAT_Y[0] + CK.SEAT_Y[1]) / 2, CK.SEAT_PAN_Z)), parent=root,
                                info=dict(note='seat pan centre, centreline'))
OBJ['pilot_eye'] = G.empty('pilot_eye', P(S.EYE), parent=root, info=dict(note='eye point for the stock CI-22 pilot figure (spec EYE, centreline)'))
# R4 slats (design 3.2): separate leading-edge shells on the wing parts, moved by the ME262Cockpit plugin piece
SLATOBJ = {}
if S.R4_SLATS:
    for nm, part, a_, b_ in W.SLATS:
        for side, L_ in ((-1, 'L'), (1, 'R')):
            mb_, org, (X_, Y_, Z_) = W.slat(nm, side)
            Rs = Matrix((X_, Y_, Z_)).transposed()
            o = G.make_obj(f'{nm}_{L_}', mb_, ['me262_skin'], merge=None, origin=P(org), rot=Rs)
            G.set_parent(o, OBJ[f'{part}_{L_}'])
            info = dict(kind='slat', part=f'{part}_{L_}', travel=W.SLAT_TRAVEL * S.K, dip_deg=W.SLAT_DIP_DEG, deg=W.SLAT_DEG,
                        note='retracted pose; deploy (Unity local): pos += travel (0, -sin dip, cos dip), rot x AngleAxis(+deg, X) = nose down')
            reg(o, 'slat', info); SLATOBJ[o.name] = info

# ================================================================================================= internals, gun ports, markers
_INT = (('fus_nose', R5.int_fus_nose), ('root', R5.int_root), ('fus_rear', R5.int_fus_rear), ('fus_tail', R5.int_fus_tail)) if S.R5_INTERNALS else \
    (('fus_nose', IN.int_fus_nose), ('root', IN.int_root), ('fus_rear', IN.int_fus_rear), ('fus_tail', IN.int_fus_tail))
for part, fn in _INT:
    mb_ = fn()
    o = G.make_obj('int_' + part, mb_, R5.mats_of(mb_) if S.R5_INTERNALS else ['metal_dark'], parent=OBJ[part], merge=None); reg(o, 'internal')
    if S.R3_DETAIL and part == 'root':
        G.boolean_cut(o, [cut['slot_L'], cut['slot_R'], cut['main']])   # R3 gear travel: frames / ribs cut where the legs and wheels pass
    if S.R5_INTERNALS:
        R5OBJ[o.name] = ('internal', part)
if S.R5_INTERNALS:
    mb_ = R5.radio()
    o = G.make_obj('radio_fug16', mb_, R5.mats_of(mb_), parent=OBJ['fus_rear'], merge=None); reg(o, 'internal'); R5OBJ[o.name] = ('internal', 'fus_rear')
gp = G.make_obj('gun_ports', DT.blast_tubes() if S.R3_DETAIL else IN.gun_ports(), ['metal_dark'], parent=nose, merge=None); reg(gp, 'detail')

# ================================================================================================= R3 centre / per-side details, doors
DOORS = {}
if S.R3_COVES:
    o = G.make_obj('shroud_rudder', W.shroud_rudder(), [W.SHROUD_MAT], parent=OBJ['fus_tail']); reg(o, 'detail'); R3OBJ.append(o.name)
if S.R3_DETAIL:
    for nm, fn, mats, par in (('chutes', DT.chutes, ['frame', 'metal_dark'], 'fus_nose'), ('fug16_mast', DT.fug16_mast, ['frame'], 'root'),
                              ('fug16_wire', DT.fug16_wire, ['metal_dark'], 'fus_tail'), ('fug25_rod', DT.fug25_rod, ['frame'], 'fus_rear'),
                              ('pitot', DT.pitot, ['frame', 'gear_metal'], 'wing_outer_L'), ('tail_light', DT.tail_lens, ['lens_white'], 'rudder'),
                              ('well_ribs', DT.well_ribs, ['metal_dark'], 'well_main'), ('nose_ribs', DT.nose_ribs, ['metal_dark'], 'well_nose')):
        o = G.make_obj(nm, fn(), mats, parent=OBJ[par], merge=None); reg(o, 'detail'); R3OBJ.append(o.name)
    for side, L in ((-1, 'L'), (1, 'R')):
        o = G.make_obj('nav_light_' + L, DT.nav_lens(side), ['lens_red' if side < 0 else 'lens_green'], parent=OBJ['wing_tip_' + L], merge=None)
        reg(o, 'detail'); R3OBJ.append(o.name)
if S.R3_DOORS:
    from mathutils import Quaternion as Q
    door_set = [('main', DT.main_door, 85.0, 'root', ((-1, '_L'), (1, '_R')))]
    if S.R3A_ART:                                     # R3a: one full-width nose-bay door, hinged on the LEFT bay edge, hangs down 90 deg
        door_set.append(('nose', DT.nose_door_r3a, 90.0, 'fus_nose', ((-1, ''),)))
    else:
        door_set.append(('nose', DT.nose_door, 95.0, 'fus_nose', ((-1, '_L'), (1, '_R'))))
    for kind, fn, deg, par, sides in door_set:
        for side, L in sides:
            mb, p0, p1 = fn(side)
            o = G.make_obj(f'door_{kind}{L}', mb, ['me262_skin'] + (['metal_dark'] if (S.R3A_ART and kind == 'nose') else []), merge=None)
            hp0, hp1 = P(p0), P(p1)
            ax = (hp1 - hp0).normalized()
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            cen = sum(vs, V((0, 0, 0))) / len(vs)
            best = None
            for sg in (1, -1):
                q = Q(ax, math.radians(sg * deg))
                z = (hp0 + q @ (cen - hp0)).z
                if best is None or z < best[1]:
                    best = (sg, z)
            G.set_origin(o, (hp0 + hp1) / 2)
            G.set_parent(o, OBJ[par])
            info = dict(kind='door', door=kind, hinge_p0=list(hp0), hinge_p1=list(hp1), hinge_axis_world=list(ax), open_deg=best[0] * deg,
                        note='modelled CLOSED (flush); open = rotate open_deg about hinge_axis_world through hinge_p0 (Blender sense)')
            reg(o, 'door', info); R3OBJ.append(o.name); DOORS[o.name] = info
for k, (x, y, z) in S.MK108_MUZZLES.items():
    OBJ['muzzle_' + k] = G.empty('muzzle_' + k, P((x, y, z)), parent=nose, info=dict(rounds=S.MK108_ROUNDS[k], forward=[0, 1, 0]))
for i, c in enumerate(S.CASE_CHUTES):
    G.empty(f'case_chute_{"LR"[i]}', P(c), parent=nose)
for side, L in ((-1, 'L'), (1, 'R')):
    hpt, rails = IN.r4m_points(side)
    OBJ['r4m_hardpoint_' + L] = G.empty('r4m_hardpoint_' + L, P(hpt), parent=OBJ['wing_outer_' + L],
                                         info=dict(note='R4M rack top face on the lower skin (design 6.2)'))
    for i, rp in enumerate(rails):
        G.empty(f'r4m_rail_{L}_{i + 1:02d}', P(rp), parent=OBJ['wing_outer_' + L], size=0.02)
    OBJ['thrust_' + L] = G.empty('thrust_' + L, P((side * 2.206, S.NOZZLE_EXIT[0], S.NOZZLE_EXIT[1])), parent=OBJ['nacelle_' + L],
                                 info=dict(note='nozzle exit on the engine axis, thrust along +y (forward)'))
    OBJ['intake_' + L] = G.empty('intake_' + L, P((side * S.NACELLE_X, S.INTAKE_LIP_Y, NA.axis_z(S.INTAKE_LIP_Y))), parent=OBJ['nacelle_' + L])

# ================================================================================================= R5 fuselage / root seam backing (centre parts, both root wing ends)
if S.R5_INTERNALS:
    K_ = S.K
    yN, yR, yT = FU.BREAKS['nose_root'] * K_, FU.BREAKS['root_rear'] * K_, FU.BREAKS['rear_tail'] * K_
    xr = W.X_ROOT * K_
    fends = {'fus_nose': [(1, yN, 1, 'aft')], 'root': [(1, yN, -1, 'front'), (1, yR, 1, 'aft'), (0, -xr, 1, 'wing_L'), (0, xr, -1, 'wing_R')],
             'fus_rear': [(1, yR, -1, 'front'), (1, yT, 1, 'aft')], 'fus_tail': [(1, yT, -1, 'front')]}
    for pn, ends in fends.items():
        DARK[pn] = R5.darken_inner(OBJ[pn], [(a_, c_, s_) for a_, c_, s_, e in ends])
        for a_, c_, s_, e in ends:
            b_ = R5.seam_band(OBJ[pn], f'seam_{pn}_{e}', a_, c_, s_, xz_filter=(a_ == 0))
            if b_ is not None:
                reg(b_, 'seam'); R5OBJ[b_.name] = ('seam', pn)
    for n_ in [n_ for n_ in list(R5OBJ) if n_.endswith('_L') or '_L_' in n_]:
        tw = n_[:-2] + '_R' if n_.endswith('_L') else n_.replace('_L_', '_R_')
        k_, pn_ = R5OBJ[n_]
        R5OBJ[tw] = (k_, pn_[:-2] + '_R' if pn_.endswith('_L') else pn_)
    for L_ in 'LR':
        for pn_ in ('wing_inner', 'wing_outer', 'wing_tip'):
            R5OBJ[f'int_{pn_}_{L_}'] = ('internal', f'{pn_}_{L_}')
    log('R5: internals / seam objects', len(R5OBJ), '; inner faces darkened per part', DARK)

for c in cut.values():
    bpy.data.objects.remove(c)

# ================================================================================================= UV atlas (skin faces of every object, one shared 0..1 layout)
skin_objs = [o for o in bpy.data.objects if o.type == 'MESH' and 'me262_skin' in [m.name for m in o.data.materials]]
for o in bpy.data.objects:
    o.select_set(False)
    if o.type == 'MESH' and not o.data.uv_layers:
        o.data.uv_layers.new(name='UVMap')
for o in skin_objs:
    si = [m.name for m in o.data.materials].index('me262_skin')
    for p in o.data.polygons:
        p.select = (p.material_index == si)
    for v in o.data.vertices:
        v.select = False
    for e in o.data.edges:
        e.select = False
    for p in o.data.polygons:
        if p.select:
            for vi in p.vertices:
                o.data.vertices[vi].select = True
    o.select_set(True)
bpy.context.view_layer.objects.active = skin_objs[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.context.tool_settings.mesh_select_mode = (False, False, True)
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
log('uv atlas over', len(skin_objs), 'objects')


def skin_hash():
    """R5: face count + hash of every skin face's UV and world position (the livery atlas; R5 must leave it as R4b built it)."""
    import hashlib
    tot, nf = hashlib.sha256(), 0
    for o in sorted(skin_objs, key=lambda o: o.name):
        names = [m.name.split('.')[0] if m else '' for m in o.data.materials]
        si = names.index('me262_skin')
        me = o.data; uv = me.uv_layers.active.data; M = o.matrix_world
        h = hashlib.sha256()
        for p in me.polygons:
            if p.material_index != si:
                continue
            nf += 1
            for li in p.loop_indices:
                u = uv[li].uv; v = M @ me.vertices[me.loops[li].vertex_index].co
                h.update(('%.5f,%.5f,%.4f,%.4f,%.4f;' % (u[0], u[1], v.x, v.y, v.z)).encode())
        tot.update((o.name + h.hexdigest()).encode())
    return [nf, tot.hexdigest()[:12]]


SKIN_HASH = skin_hash()
log('skin atlas hash', SKIN_HASH, '(R4b', list(S.R4B_SKIN), ')')

if CK2OBJ:
    CA.pack(CK2OBJ, log)
# placeholder skin texture (2048, plain light grey with a faint 128 px grid; R6 replaces it with the liveries)
img = bpy.data.images.new('me262_skin_placeholder', 2048, 2048, alpha=False)
import numpy as np
a = np.full((2048, 2048, 4), 1.0, dtype=np.float32)
g = np.zeros((2048, 2048), dtype=bool)
g[(np.arange(2048) % 128) < 2, :] = True
g[:, (np.arange(2048) % 128) < 2] = True
val = np.where(g, 0.50, 0.58).astype(np.float32)
a[..., 0] = val; a[..., 1] = val + 0.01; a[..., 2] = val
img.pixels.foreach_set(a.ravel())
img.filepath_raw = os.path.join(TEX, 'me262_skin_placeholder.png'); img.file_format = 'PNG'; img.save()
m = bpy.data.materials['me262_skin']
m.use_nodes = True
nt = m.node_tree
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
bsdf = nt.nodes.get('Principled BSDF')
nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.55
for mn, rough, metal in (('inner', 0.8, 0.0), ('metal_dark', 0.85 if S.R3A_ART else 0.6, 0.05 if S.R3A_ART else 0.3), ('interior', 0.8, 0.0), ('tyre', 0.9, 0.0), ('gear_metal', 0.4, 0.6),
                         ('frame', 0.5, 0.2), ('heat', 0.45, 0.7), ('lens_red', 0.15, 0.0), ('lens_green', 0.15, 0.0), ('lens_white', 0.15, 0.0)):
    if mn not in bpy.data.materials:
        continue
    mm = bpy.data.materials[mn]; mm.use_nodes = True
    b = mm.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = G.MAT_RGBA[mn]; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
gm = bpy.data.materials['glass']; gm.use_nodes = True
b = gm.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value = (0.85, 0.92, 0.95, 1); b.inputs['Alpha'].default_value = 0.15; b.inputs['Roughness'].default_value = 0.05
try:
    gm.surface_render_method = 'BLENDED'
except Exception:
    pass
# R4 cockpit materials (render look; Unity makes its own: ME262Build R4 materials)
for mn, rough, metal in (('ck_black', 0.85, 0.05), ('ck_alu', 0.45, 0.7), ('ck_leather', 0.7, 0.0), ('lamp_red_knob', 0.4, 0.0), ('ck_grey', 0.75, 0.05),
                         ('ck_yellow', 0.5, 0.0), ('ck_blue', 0.5, 0.0), ('ck_red', 0.45, 0.0)):   # R4a handle paints
    if mn in bpy.data.materials:
        mm = bpy.data.materials[mn]; mm.use_nodes = True
        b = mm.node_tree.nodes.get('Principled BSDF')
        c_ = G.MAT_RGBA[mn]
        if mn == 'ck_grey':      # MAT_RGBA holds the Unity (sRGB) colour; Blender base colour is linear: RLM 66 renders as in the game
            c_ = tuple(((q / 12.92) if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4) for q in c_[:3]) + (1,)
        b.inputs['Base Color'].default_value = c_; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
if 'gauges' in bpy.data.materials:
    mm = bpy.data.materials['gauges']; mm.use_nodes = True
    gp = os.path.join(TEX, 'me262_gauges.png')
    b = mm.node_tree.nodes.get('Principled BSDF'); b.inputs['Roughness'].default_value = 0.72 if CK2OBJ else 0.5
    if os.path.exists(gp):
        tx = mm.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(gp, check_existing=True)
        mm.node_tree.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    else:
        log('WARNING: no dial atlas', gp, '(run blender/me262/textures/make_cockpit_art_me262.py first)')
if CK2OBJ:
    CA.material_nodes(TEX, log)
for mn in ('revi_glass', 'armour_glass'):
    if mn in bpy.data.materials:
        mm = bpy.data.materials[mn]; mm.use_nodes = True
        b = mm.node_tree.nodes.get('Principled BSDF')
        c_ = G.MAT_RGBA[mn]
        b.inputs['Base Color'].default_value = (c_[0], c_[1], c_[2], 1); b.inputs['Alpha'].default_value = c_[3]; b.inputs['Roughness'].default_value = 0.05
        try:
            mm.surface_render_method = 'BLENDED'
        except Exception:
            pass
for mn, st in (('reticle', 6.0), ('lamp_red_on', 4.0), ('lamp_green_on', 4.0)):
    if mn in bpy.data.materials:
        mm = bpy.data.materials[mn]; mm.use_nodes = True
        b = mm.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = G.MAT_RGBA[mn]; b.inputs['Emission Color'].default_value = G.MAT_RGBA[mn]
        b.inputs['Emission Strength'].default_value = st

# ================================================================================================= R3a: smooth-by-angle normals (as FD-32 / LF-40 / A6M2)
if S.R3A_ART:
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.set_sharp_from_angle(angle=math.radians(38))
    log('normals: smooth by angle 38 deg on', len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes')
    if getattr(W, 'R8H_FIX', False):
        # r8h review fix (2026-12-12, nit 4 'notch where the leading edge meets the tip cap'): the stab's 12-point NACA nose meets at ~60-85 deg,
        # so the 38 deg rule shaded the stab LE as a crease, and the crease switched off at |x| ~1.807 where the tip section gets blunter: a
        # visible step in the LE highlight. The stab LE edges (both sides, the whole span) are shaded smooth instead (normals only).
        n_le = 0
        for on in ('stab_L', 'stab_R'):
            o = bpy.data.objects[on]; me = o.data; Mw = o.matrix_world
            sh = me.attributes.get('sharp_edge')
            if sh is None:
                continue
            wv = [Mw @ v.co for v in me.vertices]

            def is_le(q):
                ax = abs(q.x) / S.K
                return ax > W.STAB_X_IN + 1e-4 and abs(q.z / S.K - S.STAB_Z) < 2e-4 and abs(q.y / S.K - S.lin(S.STAB, ax, 1)) < 2e-4
            le = [is_le(q) for q in wv]
            for e in me.edges:
                a_, b_ = e.vertices
                if le[a_] and le[b_] and sh.data[e.index].value:
                    sh.data[e.index].value = False; n_le += 1
        log('r8h fix: stab leading edge shaded smooth,', n_le, 'edges')

# ================================================================================================= contract
def wpos(n):
    return [round(c, 5) for c in OBJ[n].matrix_world.translation] if n in OBJ else [round(c, 5) for c in bpy.data.objects[n].matrix_world.translation]


AEROPARTS = ['fus_nose', 'root', 'fus_rear', 'fus_tail', 'rudder', 'stab_L', 'stab_R', 'elevator_L', 'elevator_R', 'wing_inner_L', 'wing_inner_R',
             'nacelle_L', 'nacelle_R', 'wing_outer_L', 'wing_outer_R', 'wing_tip_L', 'wing_tip_R', 'aileron_L', 'aileron_R', 'flap_in_L',
             'flap_in_R', 'flap_out_L', 'flap_out_R']
JOINTS = [('fus_nose', 'root'), ('fus_rear', 'root'), ('fus_tail', 'fus_rear'), ('rudder', 'fus_tail'), ('canopy_windscreen', 'root'),
          ('canopy_rear', 'root'), ('canopy_hood', 'root'), ('gear_nose_leg', 'well_nose'), ('gear_nose_wheel', 'gear_nose_leg'),
          ('well_nose', 'fus_nose'), ('well_main', 'root'), ('gun_ports', 'fus_nose'), ('ck_tub', 'root'), ('ck_seat', 'ck_tub'),
          ('ck_stick', 'ck_stick_base' if S.R4_COCKPIT else 'ck_tub'),
          ('ck_throttles', 'ck_tub'), ('ck_revi', 'ck_tub')] + ([('ck_stick_base', 'ck_tub'), ('ck_revi_glass', 'ck_revi')] if S.R4_COCKPIT else []) + [('int_fus_nose', 'fus_nose'), ('int_root', 'root'), ('int_fus_rear', 'fus_rear'),
          ('int_fus_tail', 'fus_tail')]
for L in 'LR':
    JOINTS += [(f'wing_inner_{L}', 'root'), (f'wing_outer_{L}', f'wing_inner_{L}'), (f'wing_tip_{L}', f'wing_outer_{L}'),
               (f'nacelle_{L}', f'wing_inner_{L}'), (f'stab_{L}', 'fus_tail'), (f'elevator_{L}', f'stab_{L}'), (f'aileron_{L}', f'wing_outer_{L}'),
               (f'flap_in_{L}', f'wing_inner_{L}'), (f'flap_out_{L}', f'wing_outer_{L}'), (f'gear_main_{L}_leg', f'int_wing_inner_{L}'),
               (f'gear_main_{L}_wheel', f'gear_main_{L}_leg'), (f'starter_{L}', f'nacelle_{L}'), (f'exhaust_cone_{L}', f'nacelle_{L}'),
               (f'well_slot_root_{L}', f'wing_inner_{L}' if S.R3_DETAIL else 'root'), (f'int_wing_inner_{L}', f'wing_inner_{L}'),
               (f'int_wing_outer_{L}', f'wing_outer_{L}'), (f'int_wing_tip_{L}', f'wing_tip_{L}')]

JOINTS += [(n, OBJ[n].parent.name) for n in R3OBJ if n in OBJ and OBJ[n].parent is not None and not n.startswith('door_')]
JOINTS += [(n, info['part']) for n, info in SLATOBJ.items()]
JOINTS += [(n, OBJ[n].parent.name if n in OBJ else bpy.data.objects[n].parent.name) for n in sorted(R5OBJ) if n in bpy.data.objects and not n.startswith('int_')]
mass_rows = []
for n, kg, c, mir in S.MASSES:
    if mir:
        for L, s in (('L', -1), ('R', 1)):
            mass_rows.append([f'{n}_{L}', kg, [round(v, 4) for v in P((s * c[0], c[1], c[2]))]])
    else:
        mass_rows.append([n, kg, [round(v, 4) for v in P(c)]])
contract = dict(
    meta=dict(generator='blender/me262/build_me262.py', aircraft='Messerschmitt Me 262 A-1a', jsonKey='ME262', round='R1 skeleton',
              frame='Blender x right, y nose, z up; export: Unity x right, y up, z forward; origin = ME262_root = CoM at spawn'),
    scale=S.K, cg_blender=[round(v, 5) for v in P(cg_pre)], spawn_mass_kg=round(M_spawn, 1), parts_mass_kg=S.parts_mass(), mass_rows=mass_rows,
    aeroparts=AEROPARTS, parents={n: (OBJ[n].parent.name if OBJ[n].parent else None) for n in AEROPARTS},
    joints=[list(j) for j in JOINTS],
    breaks=dict(fuselage_y={k: round(v * S.K, 4) for k, v in FU.BREAKS.items()},
                wing_abs_x=dict(root=round(W.X_ROOT * S.K, 4), inner_outer=round(W.X_IO * S.K, 4), tip=round(W.X_TIP * S.K, 4))),
    controls={n: json.loads(OBJ[n]['b25_info']) for n in OBJ if OBJ[n].get('me262_kind') == 'control'},
    gear={n: json.loads(OBJ[n]['b25_info']) for n in ('gear_main_L_leg', 'gear_main_R_leg', 'gear_nose_leg')},
    wheels={n: dict(centre=wpos(n), radius=json.loads(OBJ[n]['b25_info'])['radius']) for n in ('gear_main_L_wheel', 'gear_main_R_wheel', 'gear_nose_wheel')},
    canopy=dict(mount='hoodMount', hinge='hoodHinge', hood='canopy_hood', hinge_point=list(P(hinge_pt)), hinge_axis_world=[0, 1, 0], open_deg=90.0,
                opens='right', rule='CanopyHinge turns about LOCAL X only (design 4.6): hoodMount local X = +y world, hoodHinge identity'),
    eye=wpos('pilot_eye'), seat=wpos('pilot_seat'),
    muzzles={k: wpos('muzzle_' + k) for k in S.MK108_MUZZLES}, rounds=S.MK108_ROUNDS,
    r4m=dict(hardpoints={L: wpos('r4m_hardpoint_' + L) for L in 'LR'},
             rails={L: [list(bpy.data.objects[f'r4m_rail_{L}_{i:02d}'].matrix_world.translation) for i in range(1, 13)] for L in 'LR'}),
    thrust={L: wpos('thrust_' + L) for L in 'LR'},
    spec=dict(span=S.SPAN, length=S.LENGTH, height=S.HEIGHT, track=S.TRACK, wheelbase=S.WHEELBASE_BUILT, wing_area=S.wing_area_pre() * S.K ** 2,
              le_sweep_deg=S.LE_SWEEP_DEG, tailplane_span=3.646 * S.K),
    r5=dict(flags=dict(internals=S.R5_INTERNALS), objects={n: list(v) for n, v in sorted(R5OBJ.items())}, darkened=DARK, skin=SKIN_HASH,
            r4b_skin=list(S.R4B_SKIN), tanks=[dict(name=t[0], part=t[1], y=[round(t[2] * S.K, 4), round(t[3] * S.K, 4)], litres=t[4]) for t in R5.TANKS],
            setback=S.R5_SETBACK * S.K, rib_setback=S.R5_RIB_SETBACK * S.K, stub=S.R5_STUB * S.K, seam=list(S.R5_SEAM)),
    r4=dict(cockpit=sorted(R4OBJ), slats=SLATOBJ, flags=dict(cockpit=S.R4_COCKPIT, slats=S.R4_SLATS, exterior=S.R4_EXTERIOR),
            tac_screen=(json.loads(OBJ['tac_screen']['b25_info']) if 'tac_screen' in OBJ else None), ck2=bool(CK2OBJ)),
    r3=dict(objects=sorted(R3OBJ), doors=DOORS, flags=dict(coves=S.R3_COVES, detail=S.R3_DETAIL, doors=S.R3_DOORS, maps=S.R3_MAPS),
            gap=S.GAP_R3 * S.K, nose_bay_half_width=GR.NOSE_BAY['x'] * S.K),
    deviations=['wing tip break at |x| 5.90 pre-scale (design 4.3: 5.2) so the aileron does not span a break',
                'flap_in 0.92-1.75 (spec 0.834-1.859: root break / nacelle), flap_out 2.67-3.77 (spec 2.473-3.797: inner / outer break)',
                'wheel radii = flight-model radii (0.385 / 0.303 pre-scale) so the stowed main wheels clear each other',
                'no gear doors, no slats, no under-seat tank in R1'],
)
with open(os.path.join(MODEL, 'me262_contract.json'), 'w') as f:
    json.dump(contract, f, indent=1)
for o in bpy.data.objects:
    o.hide_viewport = False
bpy.context.preferences.filepaths.save_version = 0          # no .blend1 backup next to the output
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log('saved', OUT, len([o for o in bpy.data.objects if o.type == 'MESH']), 'meshes',
    sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'faces')
