"""FI-44 R1 livery compare renders (study only, written outside the repo): the re-baked FI-44 placeholder liveries (assets/textures_fi44)
on the R1 atlas, the same four views per livery, plus the bare panel-line map, so a mis-packed atlas (smeared paint, lines across
the new stab / fairing / rack) shows at once. Nothing is saved.

  blender --background assets/model_fi44/fi44_r1.blend --python-exit-code 1 --python blender/fi44/render_fi44_r1.py -- --tex assets/textures_fi44 --out <dir>
"""
import bpy, sys, os
from mathutils import Vector as V

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEX = os.path.abspath(argv[argv.index('--tex') + 1])
OUT = os.path.abspath(argv[argv.index('--out') + 1])
os.makedirs(OUT, exist_ok=True)
O = bpy.data.objects
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.resolution_x, sc.render.resolution_y = 900, 560
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
sh.background_type = 'VIEWPORT'; sh.background_color = (0.80, 0.82, 0.84)
sc.view_settings.view_transform = 'Standard'
for o in O:
    if o.type == 'EMPTY' or o.name.startswith('cut_'):
        o.hide_render = True

skin = bpy.data.materials['me262_skin']
skin.use_nodes = True
nt = skin.node_tree
img_node = nt.nodes.new('ShaderNodeTexImage')
nt.nodes.active = img_node


def cam(loc, at, lens=45):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = 0.02
    o = bpy.data.objects.new('c', c); sc.collection.objects.link(o)
    o.location = V(loc); o.rotation_euler = (V(at) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o


VIEWS = {'top': ((0.0, -1.0, 16.0), (0.0, -1.0, 0.0), 30), 'under': ((0.0, -1.0, -16.0), (0.0, -1.01, 0.0), 30),
         'side34': ((-9.5, 6.5, 2.8), (0.0, -0.8, 0.0), 35), 'tail34': ((-3.2, -8.6, 2.4), (-0.6, -5.3, 0.8), 40),
         'rack': ((-5.4, 2.6, -1.6), (-3.2, 0.0, -0.4), 40)}
for tex in ('fi44_livery_pala_desert', 'fi44_livery_bdf_mattegrey', 'fi44_skin_lines'):
    img_node.image = bpy.data.images.load(os.path.join(TEX, tex + '.png'), check_existing=True)
    for v, (loc, at, lens) in VIEWS.items():
        cam(loc, at, lens)
        sc.render.filepath = os.path.join(OUT, f'{tex}_{v}.png')
        bpy.ops.render.render(write_still=True)
        print('[fi44 r1 render]', tex, v)
