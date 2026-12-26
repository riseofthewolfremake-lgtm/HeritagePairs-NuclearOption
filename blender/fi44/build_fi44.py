"""Build the FI-44 Schwalbe R0 art model from the ACCEPTED Me 262 r8h build (docs/fi44_design.md 0.2 #1, 2.1; R0 art start).

  blender --background assets/model_me262/me262.blend --python-exit-code 1 --python blender/fi44/build_fi44.py -- --out assets/model_fi44/fi44_r0.blend

Derivation: the r8h blend is opened READ ONLY (its sha256 must equal fi44_spec.ME262_BLEND_SHA256; it is never saved: the result goes
to --out with save_as, and run_fi44.py checks the Me 262 file hashes before and after). The Me 262 generator modules (me262_spec,
me262_nacelle, me262_geom) are imported read-only for the nacelle axis law and the object helpers. Why not re-run build_me262.py in
memory (the LF-40 import pattern): build_me262.py is a top-level script that deletes and re-imports its own modules at import
(build_me262.py:16-17) and builds the elevators, nacelle front and stores in top-level code, so builder swaps cannot reach it without an
import hook; the r8h blend IS that script's output at the locked commit, so the derivation is the same geometry and stays rebuildable.

R0 art changes (each one a function in fi44_art.py):
  - period parts removed (fi44_spec.REMOVE): starter bullets + handles, Jumo compressor faces, oil rings, exhaust cones, FuG mast / wire /
    rod, elevators + their shrouds and root seams, the 24 R4M rail empties; r4m_hardpoint_* renamed wing_hardpoint_* (same place);
  - nacelles: thin modern lip and a shorter duct (front ring vertices moved, outline aft of the lip unchanged), fan face (spinner,
    18 blades, 11 static radar-blocker vanes), fixed convergent 14-petal nozzle with a sawtooth edge and a recessed plug, nozzle_exit_*;
  - nose: faceted dark sensor window on the tip below the gun line, sensor_tip / sensor_cam / sensor_laser empties;
  - tail: all-moving stab per side (stab + elevator merged, cut at the swept-clear root, pivot on the 25 % MAC line) as stab_*_visible
    under the stab_* AeroPart, root boss on the fuselage side;
  - 12-rail IRM-S1 rack per wing (two tiers of six, stock round sized) with irm_rail_*_01..12 mount empties;
  - gun packs: 4 x 30 mm barrels in the existing ports, faired port plugs, 57 mm skin collar + the stock-barrel placement empty.
R1 (fi44_spec.R1, 2026-12-13): the stab is one loft of full sections (no elevator gap line), the root boss is a rounded painted fairing,
rack / plugs / sensor skirt take the airframe paint, and the livery atlas is re-packed over every skin face (fi44_art.atlas_repack) so the
liveries are re-baked on it. Run with --out assets/model_fi44/fi44_r1.blend.
R4 (fi44_spec.R4, fi44_hook.py): arrestor hook arm (tailhook, hinged in fus_rear) in a closed two-sided belly recess (hook_bay) with its
structure; the skin opening is cut after the atlas pack so no livery island moves.
R3 (fi44_spec.R3, fi44_cockpit.py): the Me 262 period cockpit is replaced by a fitted ejection seat (with a recess in the main-well roof) and a
glass cockpit kitbashed from stock parts; canopy_eject / canopy_rear_eject frames for the stock jettison sequence. The canopy meshes stay.
Writes --out (.blend) and fi44_art_<rN>.json (the art contract for FI44Build.cs; rN from the --out name) next to it. The ME262 cockpit, liveries and the period
lights stay as they are until R1 / R3 / R6 (design 13).
"""
import bpy, sys, os, json, hashlib
from mathutils import Vector as V
HERE = os.path.dirname(os.path.abspath(__file__))
ME = os.path.abspath(os.path.join(HERE, '..', 'me262'))
for p in (HERE, ME):
    if p not in sys.path:
        sys.path.insert(0, p)
import fi44_spec as F
import me262_geom as G
import fi44_art as A

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else os.path.join(ROOT, 'assets', 'model_fi44', 'fi44_r0.blend')
SRC = bpy.data.filepath


def log(*a):
    print('[fi44 art]', *a)


h = hashlib.sha256(open(SRC, 'rb').read()).hexdigest()
if h != F.ME262_BLEND_SHA256:
    raise SystemExit(f'[fi44 art] input blend {SRC} sha256 {h[:12]} != locked r8h {F.ME262_BLEND_SHA256[:12]}: the Me 262 changed, re-baseline first')
if os.path.abspath(OUT) == os.path.abspath(SRC):
    raise SystemExit('[fi44 art] refusing to overwrite the Me 262 blend')

# ------------------------------------------------------------------ identity
c = bpy.data.collections.get('ME262')
c.name = F.COLLECTION
G.COLL = c
root = bpy.data.objects['ME262_root']
root.name = F.ROOT_NAME
for o in bpy.data.objects:
    if 'me262_kind' in o.keys():
        o['fi44_kind'] = o['me262_kind']

contract = dict(meta=dict(generator='blender/fi44/build_fi44.py', aircraft='FI-44 Schwalbe', jsonKey=F.KEY, round=('R1 art into build (R1c: airbrake panels, LED lights, R1b leftovers)' if getattr(F, 'R1C', False) else 'R1 art into build') if getattr(F, 'R1', False) else 'R0 art start',
                          source=dict(blend='assets/model_me262/me262.blend', sha256=F.ME262_BLEND_SHA256),
                          frame='Blender x right, y nose, z up; Unity = (x, z, y); positions WORLD of the blend (origin = Me 262 spawn CoM = FI44_root)'))

# ------------------------------------------------------------------ all-moving tail first (it merges the elevators, removed below)
contract['stab'] = {}
for side, L in ((-1, 'L'), (1, 'R')):
    vis, boss, info = A.stab_all_moving(side)
    contract['stab'][L] = dict(info, visible=vis.name, boss=boss.name, part='stab_' + L, parent_of_visible='stab_' + L, boss_parent='fus_tail')
    log('stab', L, json.dumps(info))

# ------------------------------------------------------------------ period parts out, renames
removed = []
for n in F.REMOVE:
    removed += A.remove(n)
for o in list(bpy.data.objects):
    if any(o.name.startswith(p) for p in F.REMOVE_PREFIX):
        removed += A.remove(o.name)
for a, b in F.RENAME.items():
    bpy.data.objects[a].name = b
contract['removed'] = removed
contract['renamed'] = dict(F.RENAME, **{'ME262_root': F.ROOT_NAME, 'collection ME262': F.COLLECTION})
log('removed', len(removed), 'objects')

# ------------------------------------------------------------------ nacelles
contract['nacelle'] = {}
for side, L in ((-1, 'L'), (1, 'R')):
    r = A.reshape_nacelle_front(side)
    fan, vanes = A.fan_face(side)
    noz, ex = A.nozzle(side)
    contract['nacelle'][L] = dict(r, fan=fan.name, vanes=vanes.name if vanes else None, nozzle=noz.name, nozzle_exit=list(map(lambda c: round(c, 4), ex.matrix_world.translation)),
                                  old_thrust_point=list(map(lambda c: round(c, 4), bpy.data.objects['thrust_' + L].matrix_world.translation)),
                                  intake=list(map(lambda c: round(c, 4), bpy.data.objects['intake_' + L].matrix_world.translation)))
if getattr(F, 'ENG2', False):                          # 2026-12-24: spinning fan + new engine rear (fi44_engine2.py)
    for L in 'LR':
        contract['nacelle'][L].update(fan_blur='fan_blur_' + L, nozzle_ring='nozzle_ring_' + L)
log('nacelles', json.dumps(contract['nacelle']['L']))

# ------------------------------------------------------------------ nose sensor
win, sem, sinfo = A.sensor_window()
contract['sensor'] = dict(sinfo, window=win.name, empties={e.name: [round(c, 4) for c in e.matrix_world.translation] for e in sem}, parent='fus_nose')
log('sensor', json.dumps(contract['sensor']))

# ------------------------------------------------------------------ rack
contract['rack'] = {}
for side, L in ((-1, 'L'), (1, 'R')):
    rack, em, info = A.irm_rack(side)
    contract['rack'][L] = dict(info, mesh=rack.name, hardpoint='wing_hardpoint_' + L, part='wing_outer_' + L, rails=[e.name for e in em])
log('rack L', json.dumps({k: v for k, v in contract['rack']['L'].items() if 'rails' not in k}))

# ------------------------------------------------------------------ gun packs
objs, em, pinfo = A.gun_packs()
contract['gunpack'] = dict(pinfo, meshes=[o.name for o in objs], empties=[e.name for e in em], hardpoint='gunpack_hardpoint', part='fus_nose',
                           hardpoint_pos=list(F.PACK_HP))
log('gunpack', json.dumps(pinfo))

# ------------------------------------------------------------------ R1c: visible airbrake panels, modern lights, internals inside the skin
if getattr(F, 'R1C', False):
    for n in F.LIGHTS_REMOVE:                          # period nav / tail lenses out (design 0.1 #5)
        contract['removed'] += A.remove(n)
    contract['airbrake'] = A.airbrake_panels()
    log('airbrake', json.dumps({k: {a: b for a, b in v.items() if a in ('length', 'height', 'hinge_unity', 'free_edge_gain_abs_x_m', 'tris')} for k, v in contract['airbrake']['sides'].items()}))
    contract['lights'] = A.lights_r1c()
    log('lights', json.dumps(contract['lights']['objects']))
    contract['internals'] = A.internals_inside()
    log('internals', json.dumps(contract['internals']), 'fan tips clamped', json.dumps(A.log_fan))
    contract['fan_tips_clamped'] = dict(A.log_fan)

# ------------------------------------------------------------------ R3: fitted ejection seat, glass cockpit, canopy jettison frames
if getattr(F, 'R3', False):
    import fi44_cockpit as CP
    gone_, contract['r3'] = CP.build(A.remove)
    contract['removed'] = [n for n in contract['removed'] + gone_ if n not in bpy.data.objects]      # ck_tub / ck_stick / ck_throttles exist again
    contract['meta']['round'] = 'R3 (R1c art + fitted ejection seat, glass cockpit, jettison frames)'
    log('r3', json.dumps(contract['r3']['log']))

# ------------------------------------------------------------------ R4: arrestor hook arm, closed belly recess + structure, internals cut (no livery on any of it)
if getattr(F, 'R4', False):
    import fi44_hook as HK
    contract['tailhook'] = HK.build()
    contract['meta']['round'] = 'R4 (R3 art + arrestor hook arm and belly recess under fus_rear)'
    log('r4 hook', json.dumps({k: v for k, v in contract['tailhook'].items() if k in ('length', 'stowed_up_deg', 'deployed_deg', 'pivot_blender', 'end_deployed_blender', 'internals_cut')}))

# ------------------------------------------------------------------ R5 (2026-12-20): damage internals (turbofan cores, gun-pack bay, sensor head, hook beam,
# battery, stab spigot); after the hook (the recess walls exist) and before the atlas pack (no skin face is touched)
if getattr(F, 'R5', False):
    import fi44_internals as FI
    contract['r5'] = FI.build(A.remove)
    contract['removed'] = [n for n in contract['removed'] + contract['r5']['removed'] if n not in bpy.data.objects]
    contract['meta']['round'] = 'R5 (R4 art + damage internals: turbofan cores, gun-pack bay, sensor head, hook beam, stab spigot)'
    log('r5', json.dumps(contract['r5']['log']))

# ------------------------------------------------------------------ object table (name, parent, kind, world position) for the code side
bpy.context.view_layer.update()
contract['objects'] = {o.name: dict(parent=o.parent.name if o.parent else None, type=o.type, kind=o.get('fi44_kind', ''),
                                    pos=[round(c, 4) for c in o.matrix_world.translation])
                       for o in sorted(bpy.data.objects, key=lambda o: o.name) if o.name in bpy.data.collections[F.COLLECTION].all_objects}
contract['new_objects'] = sorted(n for n, d in contract['objects'].items() if bpy.data.objects[n].get('fi44_new'))
if getattr(F, 'R1B', False):
    contract['smooth'] = A.smooth_r1b()                # R1b: smooth-by-angle normals on the new skin meshes (normals only)
    log('smooth', json.dumps(contract['smooth']))
if getattr(F, 'R1', False):
    contract['atlas'] = A.atlas_repack()
    log('atlas re-packed', json.dumps(contract['atlas']))
if getattr(F, 'R4', False):                          # R4: the recess opening is cut AFTER the pack (UVs interpolated on the cut, no island moves)
    contract['tailhook']['skin_cut'] = HK.cut_skin()
    log('r4 skin cut', json.dumps(contract['tailhook']['skin_cut']))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
_tag = os.path.splitext(os.path.basename(OUT))[0].replace('fi44_', '')          # fi44_r1.blend -> r1
with open(os.path.join(os.path.dirname(OUT), 'fi44_art_%s.json' % _tag), 'w') as f:
    json.dump(contract, f, indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
log('saved', OUT, len(bpy.data.objects), 'objects')
