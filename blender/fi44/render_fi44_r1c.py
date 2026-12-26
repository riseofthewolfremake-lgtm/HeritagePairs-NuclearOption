"""FI-44 R1c close-ups (study only, nothing saved): livery x AO + normal map on the atlas, sun 50 deg up + sky light, back-face culling on
(as the game). One render per (livery, view); --pose opens the airbrake panels to that angle (stock Airbrake: rotation about the hinge empty's
local x, aft edge outward) and lowers nothing else.

  blender --background <fi44_r1.blend> --python-exit-code 1 --python blender/fi44/render_fi44_r1c.py -- --tex <dir> --out <dir> --tag before
          [--views a,b,...] [--pose 55] [--liveries pala_desert,bdf_mattegrey] [--mask]

--mask also writes <tag>_<livery>_<view>_mask.png: stab_*_visible red, wing_* green, everything else black (flat emission), for the
stab / wing underside brightness compare (item 4).
"""
import bpy, sys, os, math
from mathutils import Vector as V, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


TEX, OUT, TAG = os.path.abspath(arg('--tex')), os.path.abspath(arg('--out')), arg('--tag', 'r1c')
POSE = float(arg('--pose', '0'))
LIVS = arg('--liveries', 'pala_desert,bdf_mattegrey').split(',')
os.makedirs(OUT, exist_ok=True)
O = bpy.data.objects
sc = bpy.context.scene
eng = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in eng else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 640, 440
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.65, 0.80, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(40), 0, math.radians(-35))
HIDE = {'stab_L', 'stab_R', 'pack30_barrels'}
for o in O:
    if o.type == 'EMPTY' or o.name in HIDE:
        o.hide_render = True
for m in bpy.data.materials:
    m.use_backface_culling = True
skin = bpy.data.materials['me262_skin']; skin.use_nodes = True; nt = skin.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = 0.65
im = nt.nodes.new('ShaderNodeTexImage'); ao = nt.nodes.new('ShaderNodeTexImage'); nm = nt.nodes.new('ShaderNodeTexImage'); nmap = nt.nodes.new('ShaderNodeNormalMap')
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
ao.image = bpy.data.images.load(os.path.join(TEX, 'fi44_skin_ao.png')); ao.image.colorspace_settings.name = 'Non-Color'
nm.image = bpy.data.images.load(os.path.join(TEX, 'fi44_skin_n.png')); nm.image.colorspace_settings.name = 'Non-Color'
nt.links.new(im.outputs[0], mul.inputs[6]); nt.links.new(ao.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], bs.inputs['Base Color'])
nt.links.new(nm.outputs[0], nmap.inputs['Color']); nt.links.new(nmap.outputs[0], bs.inputs['Normal']); nt.links.new(bs.outputs[0], out.inputs[0])
PLAIN = {'gun_steel': (0.16, 0.16, 0.17), 'metal_dark': (0.05, 0.05, 0.055), 'stab_rib': (0.12, 0.12, 0.13), 'inner': (0.20, 0.21, 0.21),
         'structure': (0.36, 0.37, 0.31), 'light_off': (0.10, 0.22, 0.12), 'lens_red': (0.55, 0.04, 0.03), 'lens_green': (0.03, 0.45, 0.10),
         'lens_white': (0.85, 0.86, 0.80), 'lens_clear': (0.70, 0.72, 0.74)}
for n_, c in PLAIN.items():
    m = bpy.data.materials.get(n_)
    if m:
        m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        if b:
            b.inputs['Base Color'].default_value = (*c, 1)
            if n_.startswith('lens'):
                b.inputs['Roughness'].default_value = 0.15

if POSE:
    for o in O:
        if o.name.startswith('airbrake_') and o.name.endswith('_hinge'):
            # hinge frame x = hinge line, y = forward, z = outward (right-handed, Blender): the aft edge goes OUT for a NEGATIVE turn about x
            # (airbrake1912_fd32.open_local; the same motion is Unity Rotate(+maxAngle about local X) after the axis swap)
            o.matrix_world = o.matrix_world @ Matrix.Rotation(math.radians(-POSE), 4, 'X')
    bpy.context.view_layer.update()

# (camera, look-at, lens) in the blend's world frame (x right, y nose, z up)
VIEWS = {
    'ab_L': ((-2.3, -2.2, 0.55), (-0.42, -3.62, 0.04), 38), 'ab_R': ((2.3, -2.2, 0.55), (0.42, -3.62, 0.04), 38),
    'ab_L_aft': ((-1.9, -5.4, 0.45), (-0.42, -3.62, 0.04), 38),
    'tip_L': ((-6.95, 0.15, 0.55), (-6.2, -0.75, 0.22), 45), 'tip_R': ((6.95, 0.15, 0.55), (6.2, -0.75, 0.22), 45),
    'tail_light': ((-0.75, -7.35, 1.45), (0.0, -6.42, 1.02), 50),
    'beacon_top': ((-1.3, -1.2, 1.35), (0.0, -2.35, 0.60), 40), 'beacon_bot': ((-1.2, -1.4, -1.25), (0.0, -2.6, -0.42), 40),
    'spine_fin': ((-0.9, -3.3, 1.55), (0.0, -4.7, 0.65), 38), 'spine_close': ((-0.45, -3.85, 1.05), (0.0, -4.55, 0.55), 40),
    'spine_close_R': ((0.45, -3.85, 1.05), (0.0, -4.55, 0.55), 40), 'fin_L': ((-3.1, -5.25, 1.35), (0.0, -5.35, 1.30), 40),
    'fin_R': ((3.1, -5.25, 1.35), (0.0, -5.35, 1.30), 40),
    'ports': ((-0.55, 3.55, 0.80), (-0.20, 3.0, 0.37), 50), 'ports_R': ((0.55, 3.55, 0.80), (0.20, 3.0, 0.37), 50),
    'troughs': ((-0.75, 3.75, 0.95), (-0.15, 3.1, 0.3), 40), 'port_UL_close': ((-0.36, 3.24, 0.52), (-0.167, 3.0, 0.346), 50),
    'port_LL_close': ((-0.58, 3.24, 0.30), (-0.336, 3.0, 0.183), 50), 'ports_lo': ((-0.75, 3.6, 0.05), (-0.25, 3.0, 0.25), 45),
    'intake_L': ((-2.75, 3.25, -0.25), (-2.21, 2.03, -0.55), 45), 'intake_L_front': ((-2.21, 3.6, -0.55), (-2.21, 2.0, -0.55), 45),
    'under_cmp': ((-3.2, -9.0, -2.4), (-1.6, -2.6, 0.2), 32),
    # item 4: the stab and the outer-wing underside from the SAME offset / angle (camera = target + (-0.9, -1.4, -1.9)), same sun + sky
    'und_stab': ((-0.75 - 0.9, -5.35 - 1.4, 0.85 - 1.9), (-0.75, -5.35, 0.85), 40), 'und_wing': ((-4.7 - 0.9, -0.5 - 1.4, 0.15 - 1.9), (-4.7, -0.5, 0.15), 40),
    'legs': ((-2.6, 1.6, -1.2), (-1.0, -0.2, -0.9), 35), 'legs_R': ((2.6, 1.6, -1.2), (1.0, -0.2, -0.9), 35),
    'fus_side': ((-2.6, 1.8, 0.6), (-0.5, 0.6, 0.25), 35), 'root_top': ((-2.4, 1.4, 1.6), (-1.1, -0.3, 0.1), 38),
    'side34': ((-9.5, 6.5, 2.8), (0.0, -0.8, 0.0), 35), 'tail34': ((-3.2, -8.6, 2.4), (-0.6, -5.3, 0.8), 40),
}
sel = arg('--views', ','.join(VIEWS)).split(',')


def cam(loc, at, lens):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = 0.02
    o = bpy.data.objects.new('c', c); sc.collection.objects.link(o)
    o.location = V(loc); o.rotation_euler = (V(at) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o


for L in LIVS:
    im.image = bpy.data.images.load(os.path.join(TEX, 'fi44_livery_' + L + '.png'), check_existing=True)
    for v in sel:
        loc, at, lens = VIEWS[v]
        if 'pack57_collar' in O:
            O['pack57_collar'].hide_render = v not in ('troughs57',)
        cam(loc, at, lens)
        sc.render.filepath = os.path.join(OUT, '%s_%s_%s.png' % (TAG, L, v))
        bpy.ops.render.render(write_still=True)
        print('[fi44 r1c render]', TAG, L, v)

if '--mask' in argv:
    red = bpy.data.materials.new('m_red'); grn = bpy.data.materials.new('m_grn'); blk = bpy.data.materials.new('m_blk')
    for m_, c in ((red, (1, 0, 0, 1)), (grn, (0, 1, 0, 1)), (blk, (0, 0, 0, 1))):
        m_.use_nodes = True; t = m_.node_tree
        for n in list(t.nodes):
            t.nodes.remove(n)
        e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = c; oo = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], oo.inputs[0])
        m_.use_backface_culling = True
    for o in O:
        if o.type != 'MESH':
            continue
        mm = red if o.name.startswith('stab_') and o.name.endswith('_visible') else grn if o.name.startswith(('wing_inner', 'wing_outer')) else blk
        for i in range(len(o.material_slots)):
            o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mm
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
    sun.data.energy = 0.0
    sc.view_settings.view_transform = 'Standard'
    for v in sel:
        loc, at, lens = VIEWS[v]
        cam(loc, at, lens)
        sc.render.filepath = os.path.join(OUT, '%s_%s_mask.png' % (TAG, v))
        bpy.ops.render.render(write_still=True)
