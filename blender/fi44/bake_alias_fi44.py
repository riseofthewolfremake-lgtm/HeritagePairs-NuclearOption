"""Run one of the Me 262 bake scripts (blender/me262/bake_me262_maps.py or me262_liveries.py, read only, never edited) on the FI-44 blend with
the FI-44 add-on SKIN objects renamed IN MEMORY to a name under the fuselage part they sit on. Nothing is saved.

Why (R1b game test, sheet study\\fi44\\r1b\\ingame_r1b.png): both bake scripts key their paint rules on the object name prefix (fus_nose / root /
fus_rear / fus_tail = fuselage: panel lines + rivets, gun-port soot, panel tone). The R1b trough patches (port_plugs) matched none, so they got no
soot and no lines and showed as clean flat rectangles cut out of the sooted, lined camouflage round them. With the alias they are painted as
the fuselage skin under them. The Unity names stay port_plugs / pack57_collar / airbrake_L / airbrake_R (the blend and FBX are not touched). The port sleeves (faces of
port_plugs flagged fi44_bake_part = 1 by fi44_art.gun_packs) are split off first into an un-aliased object: the MK 108 soot law peaks right on
the port axis, so as 'fus_nose' skin the sleeves came out dark (R1c first bake).

  blender --background <fi44_r1.blend> --python-exit-code 1 --python blender/fi44/bake_alias_fi44.py -- --script <bake script> [its own args]
"""
import bpy, sys, os, runpy

ALIAS = {'port_plugs': 'fus_nose~port_plugs', 'pack57_collar': 'fus_nose~pack57_collar',
         'airbrake_L': 'fus_rear~airbrake_L', 'airbrake_R': 'fus_rear~airbrake_R'}

SPLIT = {'port_plugs': 'port_plugs~sleeves'}     # faces with fi44_bake_part = 1 go to an un-aliased object of this name (plain airframe paint)


def split_off(name, new_name):
    """move the faces flagged fi44_bake_part = 1 of object `name` into a new object `new_name` (same matrix, parent, materials, UVs)"""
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


argv = sys.argv[sys.argv.index('--') + 1:]
i = argv.index('--script')
script = os.path.abspath(argv[i + 1])
rest = argv[:i] + argv[i + 2:]
done = {}
for a, b in SPLIT.items():
    done[b] = split_off(a, b)
for a, b in ALIAS.items():
    o = bpy.data.objects.get(a)
    if o is not None:
        o.name = b
        done[a] = o.name
print('[fi44 alias]', os.path.basename(script), done)
d = os.path.dirname(script)
if d not in sys.path:
    sys.path.insert(0, d)
sys.argv = [sys.argv[0], '--'] + rest
runpy.run_path(script, run_name='__main__')
