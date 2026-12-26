"""FI-44 R5 review renders (internals with the breaks visible), run on the FI-44 blend AND on the Me 262 r8h blend so the sheet shows the
two side by side (compose_fi44_r5.py). Workbench solid shading in the material colours. Neither .blend is saved; output outside the repo.

  blender --background <fi44_r1.blend | me262.blend> --python-exit-code 1 --python blender/fi44/render_fi44_r5.py -- --out <dir>

Views (same cameras on both aircraft; skins hidden = the named part meshes only, their internals / children stay):
  explode     every AeroPart moved out from the CoM (x1.0 of its centre offset): break faces, seam bands, internals at every end
  nacelle     left nacelle cowl + inner shell hidden: the engine core (Jumo 004 / turbofan) and mounts, from outboard-below
  nose        fus_nose skin hidden: the nose bay (MK 108 bay / gun-pack interface + sensor head), from the left
  belly       fus_rear skin hidden, from below-left: fuel cell, battery, hook recess + hook beam (FI-44)
  tail        fus_tail skin + fin shell hidden: frames, longerons, the stab pivot (FI-44 spigot), from behind-left
  nose_end    fus_nose alone (root and everything aft hidden), looking forward at its open aft break end
  root_end    fus_rear alone, looking forward at its front break end
"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
O = bpy.data.objects
PARTS = ['fus_nose', 'root', 'fus_rear', 'fus_tail', 'rudder', 'stab_L', 'stab_R', 'elevator_L', 'elevator_R', 'wing_inner_L', 'wing_inner_R',
         'nacelle_L', 'nacelle_R', 'wing_outer_L', 'wing_outer_R', 'wing_tip_L', 'wing_tip_R', 'aileron_L', 'aileron_R', 'flap_in_L', 'flap_in_R',
         'flap_out_L', 'flap_out_R']
PARTS = [p for p in PARTS if p in O]

eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_object_outline = True; sh.show_cavity = True
sh.background_type = 'VIEWPORT'; sh.background_color = (0.55, 0.56, 0.58)
sc.render.film_transparent = False
for m in bpy.data.materials:                       # the paint reads as a light grey; glass faint
    if m.name.startswith('me262_skin'):
        m.diffuse_color = (0.72, 0.73, 0.72, 1)
    if 'glass' in m.name:
        m.diffuse_color = (0.75, 0.85, 0.9, 0.25)
REST = {o.name: o.matrix_world.copy() for o in O}
HID0 = {o.name: o.hide_render for o in O}


def restore():
    for o in O:
        o.matrix_world = REST[o.name]
        o.hide_render = HID0[o.name]
    bpy.context.view_layer.update()


def depth(o):
    d = 0
    while o.parent:
        d += 1; o = o.parent
    return d


def part_of(o):
    p = o
    while p is not None and p.name not in PARTS:
        p = p.parent
    return p.name if p is not None else None


def centre(o):
    if o.type != 'MESH' or not o.data.vertices:
        return o.matrix_world.translation.copy()
    M = o.matrix_world
    ps = [M @ v.co for v in o.data.vertices]
    return sum(ps, V()) / len(ps)


def explode(k=1.0):
    c0 = centre(O['root'])
    D = {p: (centre(O[p]) - c0) * k if p != 'root' else V() for p in PARTS}
    for p in sorted(PARTS, key=lambda n: depth(O[n])):
        par = part_of(O[p].parent) if O[p].parent else None
        O[p].matrix_world = Matrix.Translation(D[p]) @ REST[p] if par is None else Matrix.Translation(D[p] - D.get(par, V())) @ O[p].matrix_world
        bpy.context.view_layer.update()


def visible_pts():
    out = []
    for o in O:
        if o.type == 'MESH' and not o.hide_render and o.data.vertices:
            M = o.matrix_world
            out += [M @ v.co for i, v in enumerate(o.data.vertices) if i % 7 == 0]
    return out


def shoot(name, view_dir, focus=None, ortho=False, up=(0, 0, 1), margin=1.12, lens=50):
    cam_d = bpy.data.cameras.new('c'); cam = O.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    d = V(view_dir).normalized()
    pts = focus if focus is not None else visible_pts()
    lo = V(tuple(min(p[i] for p in pts) for i in range(3))); hi = V(tuple(max(p[i] for p in pts) for i in range(3)))
    c = (lo + hi) / 2
    rad = max((p - c).length for p in pts)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()          # camera looks along d, its up toward +z
    if ortho:
        cam_d.type = 'ORTHO'; cam_d.ortho_scale = 2 * rad * margin
        cam.location = c - d * (rad * 4)
    else:
        cam_d.lens = lens
        cam_d.sensor_fit = 'HORIZONTAL'; cam_d.sensor_width = 36
        vfov = 2 * math.atan(36 / 1.5 / 2 / lens)                   # 1200 x 800: vertical half-angle decides
        cam.location = c - d * (rad * margin / math.sin(vfov / 2))
    cam_d.clip_end = 500
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('[fi44 r5 render]', name)
    O.remove(cam, do_unlink=True)


def hide(names):
    for n in names:
        if n in O:
            O[n].hide_render = True


def only(part):
    keep = set()
    for o in O:
        if part_of(o) == part:
            keep.add(o.name)
    for o in O:
        if o.type == 'MESH' and o.name not in keep:
            o.hide_render = True


def focus_of(names):
    pts = []
    for n in names:
        if n in O and O[n].type == 'MESH':
            M = O[n].matrix_world
            pts += [M @ v.co for v in O[n].data.vertices]
    return pts or None


ENGINE = 'turbofan_L' if 'turbofan_L' in O else 'jumo_L'
# 1 exploded
explode(1.0)
shoot('explode', (0.9, -0.9, -0.55), margin=0.75)
restore()
# 2 nacelle cut-away
hide(['nacelle_L', 'nacelle_inner_L', 'nacelle_ceiling_L', 'fan_face_L', 'nozzle_L', 'intake_L'])
shoot('nacelle', (0.8, 0.45, 0.35), focus=focus_of([ENGINE]), margin=1.25)
restore()
# 3 nose bay
hide(['fus_nose', 'door_nose', 'gun_ports', 'port_plugs', 'pack30_barrels', 'pack57_collar', 'sensor_window', 'chutes', 'well_nose', 'nose_ribs'])
shoot('nose', (1.0, 0.15, -0.30), focus=focus_of(['int_fus_nose', 'sensor_box']), margin=1.15)
restore()
# 4 belly / fus_rear
hide(['fus_rear', 'airbrake_L', 'airbrake_R', 'airbrake_tray_L', 'airbrake_tray_R'] + [o.name for o in O if o.name.startswith('airbrake')])
shoot('belly', (0.75, 0.25, 0.65), focus=focus_of(['int_fus_rear', 'hook_bay', 'hook_beam', 'battery', 'radio_fug16']), margin=1.1)
restore()
# 5 tail
hide(['fus_tail', 'fin_inner', 'rudder', 'stab_boss_L', 'stab_boss_R', 'stab_L_visible', 'stab_R_visible', 'stab_L', 'stab_R', 'elevator_L', 'elevator_R',
      'int_stab_L', 'int_stab_R'] + [o.name for o in O if o.name.startswith('shroud_')])
shoot('tail', (0.85, -0.55, -0.2), focus=focus_of(['int_fus_tail', 'stab_spigot']), margin=1.2)
restore()
# 6 break ends (part alone)
only('fus_nose')
shoot('nose_end', (0.25, 1.0, 0.15), margin=1.1)
restore()
only('fus_rear')
shoot('root_end', (0.25, -1.0, 0.15), margin=1.1)
restore()
