"""Finishing grade: bloom, faint glare, dispersion, vignette, split tone."""
import bpy


def build():
    sc = bpy.context.scene; ng = bpy.data.node_groups.get('SP_Finish') or bpy.data.node_groups.new('SP_Finish', 'CompositorNodeTree'); ng.nodes.clear()
    if not any(i.name == 'Image' and i.in_out == 'OUTPUT' for i in ng.interface.items_tree):
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = ng.nodes.new; L = ng.links.new
    rl = N('CompositorNodeRLayers'); src = rl.outputs['Image']

    def glare(img, typ, thr, strength, size=None, mx=60.0, sat=1.0, tint=None, **kw):
        g = N('CompositorNodeGlare'); g.inputs['Type'].default_value = typ; g.inputs['Quality'].default_value = 'High'; g.inputs['Threshold'].default_value = thr; g.inputs['Smoothness'].default_value = .4
        g.inputs['Clamp'].default_value = True; g.inputs['Maximum'].default_value = mx; g.inputs['Strength'].default_value = strength; g.inputs['Saturation'].default_value = sat
        if size is not None:
            g.inputs['Size'].default_value = size
        if tint:
            g.inputs['Tint'].default_value = (*tint, 1)
        for k, v in kw.items():
            g.inputs[k.replace('_', ' ')].default_value = v
        L(img, g.inputs['Image']); return g.outputs['Image']
    a = glare(src, 'Bloom', 2.2, .10, .30, 12.0, 1.2)
    a = glare(a, 'Bloom', 8.0, .045, .70, 40.0, 1.0, (.85, .93, 1.0))
    a = glare(a, 'Streaks', 60.0, .04, None, 400.0, .7, (.75, .88, 1.0), Streaks=6, Streaks_Angle=.26, Iterations=3, Fade=.92, Color_Modulation=.1)
    d = N('CompositorNodeLensdist'); d.inputs['Dispersion'].default_value = .0014; d.inputs['Distortion'].default_value = 0.0; L(a, d.inputs['Image'])
    # vignette from normalised image coordinates
    ic = N('CompositorNodeImageCoordinates'); L(d.outputs[0], ic.inputs[0]); v = N('ShaderNodeVectorMath'); v.operation = 'DISTANCE'; L(ic.outputs['Normalized'], v.inputs[0]); v.inputs[1].default_value = (.5, .5, 0)
    m = N('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'; L(v.outputs['Value'], m.inputs[0]); m.inputs[1].default_value = .30; m.inputs[2].default_value = .80; m.inputs[3].default_value = 1.0; m.inputs[4].default_value = .52
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; c = [i for i in mx.inputs if i.type == 'RGBA']; L(d.outputs[0], c[0]); L(m.outputs[0], c[1])
    cb = N('CompositorNodeColorBalance'); col = {}
    for i in cb.inputs:
        if i.type == 'RGBA':
            col[i.name] = i
    col['Lift'].default_value = (1, 1, 1, 1); col['Gamma'].default_value = (.985, 1.0, 1.02, 1); col['Gain'].default_value = (1.035, 1.0, .965, 1); L(next(o for o in mx.outputs if o.type == 'RGBA'), cb.inputs['Image'])
    out = N('NodeGroupOutput'); L(cb.outputs[0], out.inputs[0])
    sc.compositing_node_group = ng; sc.render.use_compositing = True
    vs = sc.view_settings; vs.exposure = .0; vs.look = 'AgX - Medium High Contrast'
