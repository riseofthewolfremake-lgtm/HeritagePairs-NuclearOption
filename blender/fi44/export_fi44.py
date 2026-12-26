"""Export the FI-44 art blend to FBX for Unity, the parts table and the model contract FI44Build.cs reads (round R1, art into the build).

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/export_fi44.py -- \
      --fbx assets/model_fi44/fi44.fbx --table assets/model_fi44/fi44_parts --art assets/model_fi44/fi44_art_r1.json

Same conversion as the Me 262 exporter (blender/me262/export_me262.py, read only, its method copied): Blender (x, y, z) -> FBX (-x, z, y),
every object translated by -CoM (FI44_root becomes the origin), use_space_transform False. The .blend is not modified.

Contract (fi44_contract.json next to the FBX): the Me 262 r8h contract (assets/model_me262/me262_contract.json, read only; the FI-44 art is
built from that exact blend and moves no kept object) with
  - meta.jsonKey FI44 and this generator;
  - every object the FI-44 art removed taken out of every name list / table (elevators, shrouds, stab root seams, Jumo faces, starter
    bullets, exhaust cones, FuG parts, R4M rails); the elevator AeroParts / controls / joints gone (all-moving stab, design 2.3);
  - 'fi44': the art contract (stab pivots, nacelle exits, sensor points, rack rails, gun-pack points, atlas) for the FI-44 code.
"""
import bpy, sys, os, json
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
fbx = os.path.abspath(argv[argv.index('--fbx') + 1])
table = os.path.abspath(argv[argv.index('--table') + 1]) if '--table' in argv else None
art = os.path.abspath(argv[argv.index('--art') + 1])
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
os.makedirs(os.path.dirname(fbx), exist_ok=True)
ROOT_OBJ = 'FI44_root'
C = bpy.data.objects[ROOT_OBJ].matrix_world.translation.copy()


def u(v):
    return (round(v[0], 4), round(v[2], 4), round(v[1], 4))


def up(v):
    return u(Vector(v) - C)


# ---------------------------------------------------------------- contract
ART = json.load(open(art, encoding='utf-8'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fi44_me262_base      # the pinned r8h contract (2026-12-24)
ME = json.load(open(fi44_me262_base.base('me262_contract.json'), encoding='utf-8'))
gone = set(ART['removed'])
have = {o.name for o in bpy.data.objects}


def prune(x):
    """drop every removed object name from lists / dict keys (recursively); keeps numbers and other strings."""
    if isinstance(x, dict):
        return {k: prune(v) for k, v in x.items() if k not in gone}
    if isinstance(x, list):
        out = []
        for v in x:
            if isinstance(v, str) and v in gone:
                continue
            if isinstance(v, list) and any(isinstance(e, str) and e in gone for e in v):
                continue
            out.append(prune(v))
        return out
    return x


con = prune(ME)
con['meta'] = dict(generator='blender/fi44/export_fi44.py', aircraft='FI-44 Schwalbe', jsonKey='FI44', round=ART['meta']['round'],
                   source='assets/model_me262/me262_contract.json (r8h, read only) pruned + the FI-44 art contract ' + os.path.basename(art),
                   frame=ME['meta']['frame'].replace('ME262_root', ROOT_OBJ))
# 2026-12-20 (R5 review): the sha256 of the blend this contract and fi44.fbx are exported from (same run); the Unity "R5 model check" row
# and tools/stub_tests_fi44_r5.py compare it with the blend_sha256 of fi44_r5_check.json (proves the report belongs to this model)
import hashlib
con['meta']['blend_sha256'] = hashlib.sha256(open(bpy.data.filepath, 'rb').read()).hexdigest()
con['parents'] = {k: (ROOT_OBJ if v == 'ME262_root' else v) for k, v in con['parents'].items()}
con.pop('r4m', None)                                     # R4M rack replaced (D1): the FI-44 rack rails are in fi44.rack
con['thrust'] = {L: ART['nacelle'][L]['nozzle_exit'] for L in 'LR'}
con['muzzles_30'] = {k[len('muzzle30_'):]: ART['objects'][k]['pos'] for k in ART['objects'] if k.startswith('muzzle30_')}
con['fi44'] = {k: ART[k] for k in ('stab', 'nacelle', 'sensor', 'rack', 'gunpack', 'atlas', 'removed', 'renamed', 'new_objects',
                                   'airbrake', 'lights', 'internals') if k in ART}       # R1c: airbrake panels + modern lights for FI44Build
if 'r3' in ART:                                          # R3: fitted seat + glass cockpit (fi44.cockpit; the top-level 'r3' key is the Me 262 gear round)
    con['fi44']['cockpit'] = ART['r3']
    con['r4']['cockpit'] = list(ART['r3']['cockpit'])
    con['r4'].pop('tac_screen', None)                    # the period retrofit quad; the display is the ck_screen mesh now
    con['canopy'].update(eject='canopy_eject', rear_eject='canopy_rear_eject', rear='canopy_rear')
if 'tailhook' in ART:                                    # R4: arrestor hook (fi44_hook.py); top-level block in the LF-40 contract shape (Unity frame, CoM origin)
    th = ART['tailhook']
    con['fi44']['tailhook'] = th
    con['tailhook'] = dict(pivot=th['pivot_unity'], cast=th['cast_unity'], length=th['length'], stowed_up_deg=th['stowed_up_deg'],
                           deployed_deg=th['deployed_deg'], end_stowed=th['end_stowed_unity'], end_deployed=th['end_deployed_unity'],
                           objects=th['objects'], parent=th['parent'], mass_kg=th['mass_kg'],
                           frame='Unity x right, y up, z forward relative to FI44_root (the CoM); angles: above the aft horizontal, deployed negative = down')
if 'r5' in ART:                                          # R5 (2026-12-20): damage internals (fi44_internals.py); the Jumo cores are pruned above
    con['r5']['objects'].update(ART['r5']['objects'])
    # 2026-12-20 (R5 review): rebuilt names int_fus_rear too when the battery slabs were cut out of it (fi44_internals.battery_out; an art
    # json from before that fix lists int_fus_nose only, so the export derives it from the logged vertex count)
    _rb = list(ART['r5']['rebuilt']) + (['int_fus_rear'] if ART['r5']['log'].get('battery_verts_removed') and 'int_fus_rear' not in ART['r5']['rebuilt'] else [])
    con['fi44']['r5'] = dict(objects=ART['r5']['objects'], removed=ART['r5']['removed'], rebuilt=_rb, log=ART['r5']['log'])
    for n in ART['r5']['objects']:
        assert n in have, f'R5 object {n} missing in the blend'
missing = [n for n in con['parents'] if n not in have and n != ROOT_OBJ]
assert not missing, f'contract names objects the blend does not have: {missing[:8]}'
for L in 'LR':
    assert 'elevator_' + L not in con['parents'] and 'elevator_' + L not in con.get('controls', {}), 'elevator left in the contract'
with open(os.path.join(os.path.dirname(fbx), 'fi44_contract.json'), 'w', encoding='utf-8') as f:
    json.dump(con, f, indent=1)
print('[export fi44] contract', len(con['parents']), 'parents,', len(con.get('controls', {})), 'controls, pruned', len(gone), 'removed names')


# ---------------------------------------------------------------- parts table (export_me262 method)
def write_table(path):
    rows = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type not in ('MESH', 'EMPTY'):
            continue
        info = json.loads(o['b25_info']) if o.get('b25_info') else {}
        mw = o.matrix_world
        row = dict(name=o.name, parent=o.parent.name if o.parent else None, type=o.type, pivot_unity=up(mw.translation),
                   tris=(sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == 'MESH' else 0))
        R = mw.to_3x3().normalized()
        row['local_axes_unity'] = dict(x=u(R.col[0]), y=u(R.col[2]), z=u(R.col[1]))
        if o.get('fi44_kind'):
            info['kind'] = o['fi44_kind']
        row['info'] = info
        rows.append(row)
    with open(path + '.json', 'w') as f:
        json.dump(rows, f, indent=1)
    with open(path + '.md', 'w') as f:
        f.write('# FI-44 parts table (generated by blender/fi44/export_fi44.py)\n\nUnity coordinates: x right, y up, z forward; pivot relative to '
                'FI44_root = the CoM at spawn (the FBX origin).\n\n| object | parent | pivot (x, y, z) | tris | kind |\n|---|---|---|---|---|\n')
        for r in rows:
            f.write(f"| {r['name']} | {r['parent']} | {r['pivot_unity']} | {r['tris']} | {r['info'].get('kind', '')} |\n")
    print('[export fi44] table', path + '.md', len(rows), 'rows')


if table:
    write_table(table)

# ---------------------------------------------------------------- FBX (export_me262 method)
M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
M = M3.to_4x4()
Mi = M.inverted()
objs = [o for o in bpy.data.objects if o.type in ('MESH', 'EMPTY')]
world = {o.name: o.matrix_world.copy() for o in objs}
for me in {o.data for o in objs if o.type == 'MESH'}:
    me.transform(M)
    me.update()


def depth(o):
    d = 0
    while o.parent:
        d += 1
        o = o.parent
    return d


for o in sorted(objs, key=depth):
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_world = M @ Matrix.Translation(-C) @ world[o.name] @ Mi
    bpy.context.view_layer.update()
for o in bpy.context.view_layer.objects:
    o.select_set(o.type in ('MESH', 'EMPTY'))
bpy.ops.export_scene.fbx(
    filepath=fbx, use_selection=True, object_types={'MESH', 'EMPTY'},
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', global_scale=1.0,
    axis_forward='-Z', axis_up='Y', use_space_transform=False, bake_space_transform=False,
    mesh_smooth_type='FACE', use_mesh_modifiers=True, use_tspace=False,
    use_custom_props=False, add_leaf_bones=False, bake_anim=False,
    path_mode='AUTO', embed_textures=False)
print('[export fi44] wrote', fbx, os.path.getsize(fbx), 'bytes')
