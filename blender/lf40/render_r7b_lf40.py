"""R7b cockpit views with backface culling ON, as Unity draws them (the R4 POV renders had Blender's default, culling off: that is why they passed).

  blender --background X.blend --python blender/lf40/render_r7b_lf40.py -- --out DIR --tag before|after
"""
import bpy, sys, os, math
from mathutils import Vector as V
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG = argv[argv.index('--out') + 1], argv[argv.index('--tag') + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling, sh.show_cavity, sh.show_shadows = 'STUDIO', 'MATERIAL', True, True, False
sc.render.resolution_x, sc.render.resolution_y = 1200, 700
sc.view_settings.view_transform = 'Standard'
for m in bpy.data.materials:
    g = 'glass' in m.name
    m.diffuse_color = (0.15, 0.8, 0.95, 1) if m.name == 'screen' else (0.55, 0.65, 0.5, 1) if m.name == 'paint' else (0.5, 0.5, 0.52, 1) if m.name == 'ck_grey' else (0.25, 0.25, 0.28, 1)
for o in bpy.data.objects:
    if o.type == 'MESH':
        n = o.name
        if n.startswith(('canopy_', 'store_', 'prop_blade')) or n.endswith('_colmesh'):
            o.hide_render = True
        if n.startswith('ckcanopy_') or n == 'cockpit_combiner_glass':      # glass faces left out (two-sided, faint in game)
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            gi = {i for i, m in enumerate(o.data.materials) if m and 'glass' in m.name}
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gi], context='FACES'); bm.to_mesh(o.data); bm.free()
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.95, 0.45, 0.85)          # magenta sky: a see-through place shows
sh.background_type = 'WORLD'
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_start, cam.angle = 0.02, math.radians(90)
E = V((0, -0.85, 0.74))
for nm, off, az, el in (('fwd', (0, 0, 0), 0, -18), ('left', (0, 0, 0), -80, -15), ('right', (0, 0, 0), 80, -15), ('back_left', (-0.2, 0, 0), -140, -10), ('back_right', (0.2, 0, 0), 140, -10)):
    co.location = E + V(off)
    a, e = math.radians(az), math.radians(el)
    co.rotation_euler = V((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{nm}.png'); bpy.ops.render.render(write_still=True)
