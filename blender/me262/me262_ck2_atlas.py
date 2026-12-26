"""Me 262 cockpit rebuild: paint table and the step from paint names to one atlas material (same idea as a6m2_ck_atlas.py: every stock cockpit
is one URP Lit material on a unique UV set with base / normal / metallic-smoothness / occlusion maps).

PAINTS: name -> (sRGB colour, metallic, smoothness, wear 0..1, kind). kind: paint | bare | leather | knurl | lam | web | plain. The texture bake
(textures/bake_ck_atlas_me262.py) reads the face attribute 'ck_paint' (index into NAMES).
"""
import bpy, bmesh, math

RES = 4096
PAINTS = {
    'k_grey':   ((0.408, 0.422, 0.448), 0.05, 0.34, 1.00, 'paint'),      # blue-grey interior paint
    'k_dark':   ((0.235, 0.250, 0.275), 0.05, 0.30, 0.70, 'paint'),
    'k_panel':  ((0.170, 0.182, 0.202), 0.05, 0.34, 0.85, 'paint'),      # instrument panel
    'k_black':  ((0.085, 0.086, 0.090), 0.10, 0.42, 0.30, 'paint'),
    'k_bezel':  ((0.120, 0.121, 0.126), 0.35, 0.60, 0.25, 'paint'),      # turned bezel rings: semi-gloss, a few worn spots
    'k_well':   ((0.050, 0.050, 0.053), 0.0, 0.22, 0.0, 'plain'),         # matt black inside the instrument wells
    'k_plate':  ((0.105, 0.105, 0.108), 0.10, 0.40, 0.90, 'paint'),      # placard plates
    'k_gun':    ((0.200, 0.203, 0.206), 0.45, 0.46, 0.65, 'paint'),
    'k_steelp': ((0.400, 0.415, 0.435), 0.40, 0.42, 0.90, 'paint'),
    'k_steel':  ((0.520, 0.525, 0.530), 0.75, 0.48, 0.35, 'bare'),
    'k_copper': ((0.560, 0.330, 0.200), 0.70, 0.50, 0.0, 'bare'),
    'k_leather': ((0.400, 0.310, 0.200), 0.0, 0.36, 0.0, 'leather'),
    'k_leathb': ((0.205, 0.135, 0.090), 0.0, 0.34, 0.0, 'leather'),
    'k_red':    ((0.640, 0.135, 0.085), 0.0, 0.46, 0.55, 'paint'),
    'k_yellow': ((0.800, 0.580, 0.130), 0.0, 0.46, 0.45, 'paint'),
    'k_blue':   ((0.150, 0.235, 0.370), 0.0, 0.46, 0.45, 'paint'),
    'k_green':  ((0.140, 0.290, 0.170), 0.0, 0.46, 0.20, 'paint'),
    'k_bluep':  ((0.110, 0.165, 0.235), 0.05, 0.42, 0.90, 'paint'),
    'k_o2':     ((0.070, 0.400, 0.540), 0.05, 0.50, 0.60, 'paint'),
    'k_cream':  ((0.780, 0.755, 0.665), 0.0, 0.42, 0.10, 'plain'),
    'k_lgrey':  ((0.540, 0.585, 0.600), 0.0, 0.44, 0.60, 'paint'),
    'k_web':    ((0.430, 0.400, 0.300), 0.0, 0.22, 0.0, 'web'),           # belt webbing
    'k_wood':   ((0.520, 0.310, 0.150), 0.0, 0.42, 0.25, 'plain'),
    'k_rubber': ((0.095, 0.095, 0.098), 0.0, 0.32, 0.0, 'plain'),
    'k_knurl':  ((0.115, 0.116, 0.120), 0.15, 0.42, 0.60, 'knurl'),
    'k_lam':    ((0.430, 0.360, 0.250), 0.0, 0.60, 0.0, 'lam'),          # laminated edge of the armoured glass
    'k_void':   ((0.055, 0.057, 0.062), 0.0, 0.10, 0.0, 'plain'),
    'k_lens':   ((0.120, 0.160, 0.170), 0.0, 0.88, 0.0, 'plain'),
    'k_lred':   ((0.620, 0.060, 0.050), 0.0, 0.85, 0.0, 'plain'),
    'k_lgreen': ((0.080, 0.420, 0.120), 0.0, 0.85, 0.0, 'plain'),
    'k_wred':   ((0.300, 0.110, 0.085), 0.0, 0.34, 0.0, 'plain'),        # cable colours, dulled
    'k_wgreen': ((0.110, 0.165, 0.120), 0.0, 0.34, 0.0, 'plain'),
    'k_wdark':  ((0.090, 0.105, 0.140), 0.0, 0.34, 0.0, 'plain'),
    'k_wochre': ((0.330, 0.250, 0.110), 0.0, 0.34, 0.0, 'plain'),
}
NAMES = list(PAINTS)
MAT, DECAL = 'ckatlas', 'ck_decals'


def register(G):
    """preview colours for the pseudo materials (they never reach the file)."""
    for n, p in PAINTS.items():
        G.MAT_RGBA[n] = (*p[0], 1)
    G.MAT_RGBA.update({'p_del': (1, 0, 1, 1), MAT: (0.42, 0.44, 0.475, 1), DECAL: (0.1, 0.1, 0.1, 1), 'dial_glass': (0.86, 0.92, 0.97, 0.10), 'dial_shadow': (0.0, 0.0, 0.0, 0.5)})


def finish(o, G):
    """drop p_del faces, collapse the paints to MAT and record them per face."""
    me = o.data; names = [m.name for m in me.materials]
    keep = [n for n in names if n not in PAINTS and n != 'p_del']
    if not any(n in PAINTS for n in names):
        if 'p_del' not in names:
            return False
    new = [MAT] + keep
    bm = bmesh.new(); bm.from_mesh(me); lay = bm.faces.layers.int.new('ck_paint')
    dead = []
    for f in bm.faces:
        n = names[f.material_index]
        if n == 'p_del':
            dead.append(f); continue
        f[lay] = NAMES.index(n) if n in PAINTS else -1
        f.material_index = new.index(MAT if n in PAINTS else n)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    for i, n in enumerate(new):                 # slots first: Mesh.materials.clear() would reset every face index
        if i < len(me.materials):
            me.materials[i] = G.mat(n)
        else:
            me.materials.append(G.mat(n))
    while len(me.materials) > len(new):
        me.materials.pop(index=len(me.materials) - 1)
    bm.to_mesh(me); bm.free()
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    return True


def pack(objs, log):
    """unique islands for every ckatlas face over all objects (UV0; dial and placard faces keep their own coordinates)."""
    for o in bpy.data.objects:
        o.select_set(False)
    n = 0; keep = {}
    for o in objs:
        me = o.data; me.uv_layers.active = me.uv_layers[0]
        sel = [p.material_index == 0 for p in me.polygons]; n += sum(sel)
        me.vertices.foreach_set('select', [False] * len(me.vertices)); me.edges.foreach_set('select', [False] * len(me.edges))
        me.polygons.foreach_set('select', sel); vs = {v for p, s in zip(me.polygons, sel) if s for v in p.vertices}
        for v in vs:
            me.vertices[v].select = True
        hide = [not x for x in sel]; me.polygons.foreach_set('hide', hide)          # the packer must not see dial and placard faces
        keep[o.name] = [(i, tuple(me.uv_layers[0].data[i].uv)) for p, h in zip(me.polygons, hide) if h for i in p.loop_indices]
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0006, area_weight=0.6, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=0.0006, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    a3 = auv = 0.0
    for o in objs:
        me = o.data; uv = me.uv_layers[0].data
        me.polygons.foreach_set('hide', [False] * len(me.polygons)); me.edges.foreach_set('hide', [False] * len(me.edges)); me.vertices.foreach_set('hide', [False] * len(me.vertices))
        for i, q in keep[o.name]:
            uv[i].uv = q
        for p in me.polygons:
            if p.material_index == 0:
                a3 += p.area; q = [uv[i].uv for i in p.loop_indices]
                auv += abs(sum(q[i - 1].x * q[i].y - q[i].x * q[i - 1].y for i in range(len(q)))) / 2
        me.update()
    log(f'ckatlas: {n} faces on {len(objs)} objects, {a3:.2f} m2, coverage {auv:.3f}, texel {math.sqrt(a3 / max(auv, 1e-9)) / RES * 1000:.2f} mm at {RES}')
    return n


def material_nodes(tex_dir, log):
    """Blender look of the finished maps (Unity builds its own URP Lit materials, ME262Build)."""
    import os
    for mn, rough in (('dial_glass', 0.08), ('dial_shadow', 1.0)):       # one sheet: glass left, contact shadow of the hands right
        m = bpy.data.materials.get(mn); p = os.path.join(tex_dir, 'me262_ck_dglass.png')
        if m is None or not os.path.exists(p):
            continue
        m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); b.inputs['Roughness'].default_value = rough
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    for name, stem in ((MAT, 'me262_ck'), (DECAL, 'me262_ck_decals')):
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        def tex(sfx, data):
            p = os.path.join(tex_dir, stem + sfx + '.png')
            if not os.path.exists(p):
                log('WARNING: missing', p); return None
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True)
            if data:
                t.image.colorspace_settings.name = 'Non-Color'
            return t
        if name == DECAL:
            t = tex('', False); b.inputs['Roughness'].default_value = 0.6
            if t:
                nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
            continue
        t = tex('_b', False); q = tex('_m', True); n = tex('_n', True); a = tex('_ao', True)
        if t and a:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.6
            nt.links.new(t.outputs['Color'], mx.inputs[6]); nt.links.new(a.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        if q:
            nt.links.new(q.outputs['Color'], b.inputs['Metallic'])
            inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            nt.links.new(q.outputs['Alpha'], inv.inputs[1]); nt.links.new(inv.outputs[0], b.inputs['Roughness'])
        if n:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
