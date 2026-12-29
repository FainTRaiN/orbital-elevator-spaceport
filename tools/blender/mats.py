"""Procedural material library. get(name) builds lazily; rebuild() refreshes node trees in place."""
import bpy, math

PRE = 'SP_'


class G:
    def __init__(s, mat):
        s.mat = mat; s.t = mat.node_tree; s.t.nodes.clear(); s.out = s.n('ShaderNodeOutputMaterial')

    def n(s, typ, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def link(s, a, b):
        s.t.links.new(a, b)

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.link(v, sock)
        elif v is not None:
            if sock.type == 'RGBA' and len(v) == 3:
                v = (*v, 1.0)
            sock.default_value = v

    def m(s, op, a, b=None, c=None, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is not None:
                s.put(nd.inputs[i], x)
        return nd.outputs[0]

    def vm(s, op, a, b=None, scale=None):
        nd = s.n('ShaderNodeVectorMath', operation=op); s.put(nd.inputs[0], a)
        if b is not None:
            s.put(nd.inputs[1], b)
        if scale is not None:
            s.put(nd.inputs['Scale'], scale)
        return nd.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else nd.outputs[0]

    def mix(s, f, a, b, blend='MIX'):
        nd = s.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        c = [i for i in nd.inputs if i.type == 'RGBA']; s.put(nd.inputs[0], f); s.put(c[0], a); s.put(c[1], b)
        return next(o for o in nd.outputs if o.type == 'RGBA')

    def lerp(s, f, a, b):
        return s.m('ADD', a if isinstance(a, bpy.types.NodeSocket) else float(a),
                   s.m('MULTIPLY', f, (s.m('SUBTRACT', b, a) if any(isinstance(x, bpy.types.NodeSocket) for x in (a, b)) else float(b - a))))

    def ss(s, x, lo, hi, a=0.0, b=1.0):
        nd = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP', clamp=True)
        for i, v in enumerate((x, lo, hi, a, b)):
            s.put(nd.inputs[i], v)
        return nd.outputs[0]

    def ramp(s, f, stops, interp='LINEAR'):
        nd = s.n('ShaderNodeValToRGB'); cr = nd.color_ramp; cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p; e.color = (*c, 1.0) if len(c) == 3 else c
        s.put(nd.inputs[0], f); return nd.outputs[0]

    def rnd(s):
        return s.n('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']

    def uv(s):
        return s.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]

    def xyz(s, v):
        nd = s.n('ShaderNodeSeparateXYZ'); s.put(nd.inputs[0], v); return nd.outputs[0], nd.outputs[1], nd.outputs[2]

    def cxyz(s, x, y, z=0.0):
        nd = s.n('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            s.put(nd.inputs[i], v)
        return nd.outputs[0]

    def noise(s, vec, scale, detail=3.0, rough=0.5, out=0):
        nd = s.n('ShaderNodeTexNoise'); s.put(nd.inputs['Vector'], vec); nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail; nd.inputs['Roughness'].default_value = rough
        return nd.outputs[out]

    def bsdf(s, **kw):
        nd = s.n('ShaderNodeBsdfPrincipled')
        for k, v in kw.items():
            s.put(nd.inputs[k.replace('_', ' ')], v)
        return nd

    def done(s, shader):
        s.link(shader.outputs[0] if hasattr(shader, 'outputs') else shader, s.out.inputs[0])


# ---------------------------------------------------------------------------
def hull(base, rough=0.42, metal=0.0, var=0.10, brick=(1.7, 0.85), mortar=0.6, coat=0.0, bump=0.35, odd=0.12, oddc=0.72, **extra):
    def f(g):
        r = g.rnd(); uv = g.uv()
        br = g.n('ShaderNodeTexBrick', offset=0.37, squash=1.6, squash_frequency=3)
        g.put(br.inputs['Vector'], uv)
        for k, v in {'Color1': (1, 1, 1), 'Color2': (0.93, 0.935, 0.945), 'Mortar': (mortar,) * 3}.items():
            g.put(br.inputs[k], v)
        for k, v in {'Scale': 1.0, 'Mortar Size': 0.012, 'Mortar Smooth': 0.0, 'Bias': 0.0, 'Brick Width': brick[0], 'Row Height': brick[1]}.items():
            br.inputs[k].default_value = v
        tone = g.m('ADD', 1 - var, g.m('MULTIPLY', r, 2 * var))
        tone = g.m('MULTIPLY', tone, g.m('ADD', oddc, g.m('MULTIPLY', g.m('GREATER_THAN', g.m('FRACT', g.m('MULTIPLY', r, 17.31)), odd), 1 - oddc)))
        oc = g.n('ShaderNodeTexCoord').outputs['Object']; big = g.noise(oc, 0.045, 4.0, 0.6)
        tone = g.m('MULTIPLY', tone, g.ss(big, 0.25, 0.75, 0.84, 1.07))
        # access hatches: a finer brick grid where only the odd cell is picked out
        b2 = g.n('ShaderNodeTexBrick', offset=0.5); g.put(b2.inputs['Vector'], uv); g.put(b2.inputs['Color1'], (0, 0, 0)); g.put(b2.inputs['Color2'], (1, 1, 1)); g.put(b2.inputs['Mortar'], (0, 0, 0))
        for k, v in {'Scale': 1.0, 'Mortar Size': 0.03, 'Mortar Smooth': 0.0, 'Bias': 0.0, 'Brick Width': brick[0] * 0.27, 'Row Height': brick[1] * 0.25}.items():
            b2.inputs[k].default_value = v
        q = g.xyz(b2.outputs[0])[0]; h1 = g.m('GREATER_THAN', q, 0.90); h2 = g.m('MULTIPLY', g.m('GREATER_THAN', q, 0.80), g.m('LESS_THAN', q, 0.84))
        tone = g.m('MULTIPLY', tone, g.m('SUBTRACT', g.m('ADD', 1.0, g.m('MULTIPLY', h2, 0.10)), g.m('MULTIPLY', h1, 0.24)))
        c = g.mix(1.0, base, br.outputs[0], 'MULTIPLY')
        c = g.mix(1.0, c, g.mix(g.ss(g.noise(oc, 0.16, 2.0), 0.35, 0.65), (0.965, 0.99, 1.03), (1.03, 1.0, 0.955)), 'MULTIPLY')
        c = g.vm('SCALE', c, scale=tone)
        rg = g.m('ADD', rough - 0.11, g.m('MULTIPLY', g.m('FRACT', g.m('MULTIPLY', r, 7.77)), 0.22))
        bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
        g.put(bp.inputs['Height'], g.m('ADD', g.m('SUBTRACT', 1.0, br.outputs[1]), g.m('MULTIPLY', h1, 0.6)))
        g.done(g.bsdf(Base_Color=c, Roughness=rg, Metallic=metal, Coat_Weight=coat, Normal=bp.outputs[0], **extra))
    return f


def flat(base, rough=0.5, metal=0.0, var=0.12, **extra):
    def f(g):
        t = g.m('ADD', 1 - var, g.m('MULTIPLY', g.rnd(), 2 * var))
        g.done(g.bsdf(Base_Color=g.vm('SCALE', base if isinstance(base, bpy.types.NodeSocket) else _rgb(g, base), scale=t), Roughness=rough, Metallic=metal, **extra))
    return f


def _rgb(g, c):
    nd = g.n('ShaderNodeRGB'); nd.outputs[0].default_value = (*c, 1.0); return nd.outputs[0]


def light(col, strength, gi=False):
    def f(g):
        e = g.n('ShaderNodeEmission'); g.put(e.inputs[0], col); e.inputs[1].default_value = strength
        g.mat.cycles.emission_sampling = 'AUTO' if gi else 'NONE'
        g.done(e)
    return f


def windows(cw, ch, mx, my, lit, strength, warm=(1.0, 0.60, 0.28), cool=(0.55, 0.78, 1.0), coolp=0.12, frame=(0.30, 0.31, 0.33), zone=(7, 1), inner=False):
    def f(g):
        u, v, _ = g.xyz(g.uv()); cu = g.m('DIVIDE', u, cw); cv = g.m('DIVIDE', v, ch)
        iu, iv = g.m('FLOOR', cu), g.m('FLOOR', cv)
        fu = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cu), 0.5)); fv = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cv), 0.5))
        mask = g.m('MULTIPLY', g.m('LESS_THAN', fu, 0.5 - mx), g.m('LESS_THAN', fv, 0.5 - my))
        oi = g.n('ShaderNodeObjectInfo').outputs['Random']
        w1 = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); g.put(w1.inputs[0], g.cxyz(iu, iv, g.m('MULTIPLY', oi, 91.7)))
        w2 = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
        g.put(w2.inputs[0], g.cxyz(g.m('FLOOR', g.m('DIVIDE', iu, zone[0])), g.m('FLOOR', g.m('DIVIDE', iv, zone[1])), g.m('MULTIPLY', oi, 37.1)))
        a, b, c = g.xyz(w1.outputs['Color'])
        p = g.m('MULTIPLY', g.m('ADD', 0.45, g.m('MULTIPLY', w2.outputs['Value'], 1.1)), lit)
        on = g.m('LESS_THAN', w1.outputs['Value'], p)
        br = g.m('ADD', 0.05, g.m('MULTIPLY', on, g.m('ADD', 0.18, g.m('MULTIPLY', g.m('POWER', a, 1.7), 0.95))))
        br = g.m('MULTIPLY', br, g.m('ADD', 0.55, g.m('MULTIPLY', g.m('FRACT', cv), 0.65)))
        if inner:       # suggest furnished depth behind big panes
            nz = g.noise(g.cxyz(g.m('MULTIPLY', u, 0.9), g.m('MULTIPLY', v, 1.3), g.m('MULTIPLY', oi, 13.0)), 1.0, 1.0, 0.4)
            fl = g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', cv, 3.0)), 0.12)
            br = g.m('MULTIPLY', g.m('MULTIPLY', br, g.ss(nz, 0.32, 0.68, 0.45, 1.1)), g.m('SUBTRACT', 1.0, g.m('MULTIPLY', fl, 0.55)))
        col = g.mix(g.m('LESS_THAN', b, coolp), g.mix(c, warm, (min(1, warm[0] + .1), warm[1] + .20, warm[2] + .26)), cool)
        es = g.m('MULTIPLY', g.m('MULTIPLY', mask, br), strength)
        g.mat.cycles.emission_sampling = 'NONE'
        g.done(g.bsdf(Base_Color=g.mix(mask, frame, (0.018, 0.026, 0.038)), Roughness=g.lerp(mask, 0.45, 0.07), Emission_Color=col, Emission_Strength=es))
    return f


def grown(g):
    uv = g.n('ShaderNodeTexCoord').outputs['Object']
    n = g.noise(uv, 0.35, 5.0, 0.55); w = g.noise(uv, 1.8, 3.0, 0.6)
    c = g.ramp(n, [(0.25, (0.60, 0.63, 0.67)), (0.55, (0.80, 0.81, 0.82)), (0.8, (0.88, 0.87, 0.84))])
    bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.inputs['Distance'].default_value = 0.05; g.put(bp.inputs['Height'], w)
    g.done(g.bsdf(Base_Color=c, Roughness=0.27, Coat_Weight=0.35, Coat_Roughness=0.12, Thin_Film_Thickness=420.0, Thin_Film_IOR=1.38, Normal=bp.outputs[0]))


def gold(g):
    uv = g.uv(); v = g.n('ShaderNodeTexVoronoi', feature='F1'); g.put(v.inputs['Vector'], uv); v.inputs['Scale'].default_value = 3.0
    bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.03; g.put(bp.inputs['Height'], v.outputs[0])
    g.done(g.bsdf(Base_Color=g.mix(g.rnd(), (0.86, 0.55, 0.22), (0.95, 0.68, 0.36)), Metallic=1.0, Roughness=0.26, Normal=bp.outputs[0]))


def solar(g):
    u, v, _ = g.xyz(g.uv()); r = g.rnd()
    def lines(x, p, w):
        return g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', x, p)), w)
    k = g.m('MAXIMUM', lines(u, 0.6, 0.05), lines(v, 0.6, 0.05)); k2 = g.m('MAXIMUM', lines(u, 0.12, 0.10), lines(v, 0.6 / 3, 0.05))
    c = g.mix(r, (0.010, 0.022, 0.070), (0.020, 0.030, 0.105)); c = g.mix(g.m('MULTIPLY', k2, 0.35), c, (0.10, 0.13, 0.20)); c = g.mix(k, c, (0.45, 0.46, 0.48))
    g.done(g.bsdf(Base_Color=c, Roughness=0.17, Metallic=0.35, Coat_Weight=0.6, Coat_Roughness=0.05))


def glass(tint=(0.93, 0.97, 1.0), refl=(0.75, 0.88, 1.0), rough=0.03, base=0.04, graze=0.75):
    def f(g):
        fr = g.n('ShaderNodeLayerWeight'); fr.inputs[0].default_value = 0.32
        t = g.n('ShaderNodeBsdfTransparent'); g.put(t.inputs[0], tint)
        q = g.n('ShaderNodeBsdfAnisotropic' if 'ShaderNodeBsdfAnisotropic' in dir(bpy.types) else 'ShaderNodeBsdfGlossy'); g.put(q.inputs[0], refl); q.inputs['Roughness'].default_value = rough
        mx = g.n('ShaderNodeMixShader'); g.put(mx.inputs[0], g.m('ADD', base, g.m('MULTIPLY', fr.outputs[0], graze), clamp=True))
        g.link(t.outputs[0], mx.inputs[1]); g.link(q.outputs[0], mx.inputs[2])
        g.mat.surface_render_method = 'BLENDED'
        g.done(mx)
    return f


def cloth(g):
    pal = [(0.018, 0.030, 0.070), (0.045, 0.048, 0.055), (0.42, 0.40, 0.36), (0.16, 0.035, 0.04), (0.30, 0.31, 0.33), (0.05, 0.085, 0.10), (0.55, 0.55, 0.54), (0.22, 0.15, 0.09)]
    c = g.ramp(g.rnd(), [(i / len(pal), p) for i, p in enumerate(pal)], 'CONSTANT'); g.done(g.bsdf(Base_Color=c, Roughness=0.8))


def screenwall(g):
    """Traffic plots on the core wall: grids, arcs and drifting blips."""
    u, v, _ = g.xyz(g.uv()); r = g.rnd()
    gu = g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', u, 9.0)), 0.05); gv = g.m('LESS_THAN', g.m('FRACT', g.m('MULTIPLY', v, 9.0)), 0.05)
    d = g.m('SQRT', g.m('ADD', g.m('POWER', g.m('SUBTRACT', g.m('FRACT', u), 0.5), 2.0), g.m('POWER', g.m('SUBTRACT', v, 1.1), 2.0)))
    ring = g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', d, 5.0)), 0.5)), 0.06)
    w = g.n('ShaderNodeTexVoronoi', feature='F1'); g.put(w.inputs['Vector'], g.cxyz(u, v, r)); w.inputs['Scale'].default_value = 7.0; dot = g.m('LESS_THAN', w.outputs[0], 0.09)
    k = g.m('ADD', g.m('MULTIPLY', g.m('MAXIMUM', gu, gv), 0.18), g.m('ADD', g.m('MULTIPLY', ring, 0.55), g.m('MULTIPLY', dot, 1.6)))
    g.mat.cycles.emission_sampling = 'NONE'
    g.done(g.bsdf(Base_Color=(0.006, 0.010, 0.018), Roughness=0.2, Emission_Color=g.mix(dot, (0.10, 0.50, 1.0), (1.0, 0.62, 0.22)), Emission_Strength=g.m('ADD', 0.10, g.m('MULTIPLY', k, 1.8))))


def holo(col, strength):
    def f(g):
        e = g.n('ShaderNodeEmission'); g.put(e.inputs[0], col); e.inputs[1].default_value = strength
        t = g.n('ShaderNodeBsdfTransparent'); a = g.n('ShaderNodeAddShader'); g.link(e.outputs[0], a.inputs[0]); g.link(t.outputs[0], a.inputs[1])
        g.mat.cycles.emission_sampling = 'NONE'; g.mat.surface_render_method = 'BLENDED'; g.done(a)
    return f


def radiator(g):
    u, v, _ = g.xyz(g.uv())
    k = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', u, 0.22)), 0.12)
    c = g.mix(k, (0.62, 0.63, 0.64), (0.22, 0.23, 0.25))
    g.done(g.bsdf(Base_Color=c, Roughness=0.38, Metallic=0.15))


def deck(g):
    r = g.rnd(); uv = g.uv(); u, v, _ = g.xyz(uv)
    n = g.noise(g.n('ShaderNodeTexCoord').outputs['Object'], 0.12, 5.0, 0.65)
    c = g.vm('SCALE', _rgb(g, (0.135, 0.142, 0.155)), scale=g.m('MULTIPLY', g.lerp(r, 0.78, 1.22), g.ss(n, 0.3, 0.7, 0.85, 1.12)))
    k = g.m('MAXIMUM', g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', u, 0.5)), 0.035), g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', v, 0.5)), 0.035))
    g.done(g.bsdf(Base_Color=g.mix(g.m('MULTIPLY', k, 0.5), c, (0.04, 0.042, 0.046)), Roughness=g.lerp(n, 0.36, 0.62), Metallic=0.1))


def ground(g):
    o = g.n('ShaderNodeTexCoord').outputs['Object']; u, v, _ = g.xyz(g.uv())
    n = g.noise(o, 0.55, 6.0, 0.62); n2 = g.noise(o, 3.0, 4.0, 0.6)
    c = g.ramp(n, [(0.32, (0.030, 0.085, 0.018)), (0.46, (0.050, 0.135, 0.028)), (0.62, (0.095, 0.165, 0.040)), (0.78, (0.21, 0.19, 0.09))])
    c = g.mix(g.m('MULTIPLY', n2, 0.5), c, (0.03, 0.055, 0.018))
    g.done(g.bsdf(Base_Color=c, Roughness=0.9))


def water(g):
    bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; bp.inputs['Distance'].default_value = 0.05
    g.put(bp.inputs['Height'], g.noise(g.n('ShaderNodeTexCoord').outputs['Object'], 6.0, 3.0))
    g.done(g.bsdf(Base_Color=(0.012, 0.06, 0.075), Roughness=0.08, Normal=bp.outputs[0]))


def foliage(g):
    c = g.ramp(g.rnd(), [(0.0, (0.035, 0.085, 0.018)), (0.45, (0.07, 0.15, 0.03)), (0.8, (0.14, 0.20, 0.045)), (0.93, (0.42, 0.20, 0.20)), (1.0, (0.55, 0.30, 0.30))])
    g.done(g.bsdf(Base_Color=c, Roughness=0.8))


def container(g):
    pal = [(0.72, 0.73, 0.72), (0.55, 0.10, 0.035), (0.72, 0.30, 0.05), (0.045, 0.16, 0.24), (0.10, 0.12, 0.14), (0.62, 0.62, 0.58), (0.035, 0.22, 0.20), (0.75, 0.52, 0.12)]
    c = g.ramp(g.rnd(), [(i / len(pal), p) for i, p in enumerate(pal)], 'CONSTANT')
    u, v, _ = g.xyz(g.uv()); w = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', u, 5.0)), 0.5))
    bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.04; g.put(bp.inputs['Height'], g.ss(w, 0.15, 0.3))
    g.done(g.bsdf(Base_Color=c, Roughness=0.5, Metallic=0.1, Normal=bp.outputs[0]))


def plume(col, core, strength):
    """Additive exhaust: UV v runs 0 at the nozzle to 1 at the tip (mesh supplies it)."""
    def f(g):
        _, v, _ = g.xyz(g.uv()); lw = g.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
        fc = g.m('POWER', g.m('SUBTRACT', 1.0, lw.outputs[1]), 2.2)
        ax = g.m('POWER', g.m('SUBTRACT', 1.0, v, clamp=True), 2.4)
        s = g.m('MULTIPLY', g.m('MULTIPLY', fc, ax), strength)
        e = g.n('ShaderNodeEmission'); g.put(e.inputs[0], g.mix(ax, col, core)); g.put(e.inputs[1], s)
        t = g.n('ShaderNodeBsdfTransparent'); a = g.n('ShaderNodeAddShader'); g.link(e.outputs[0], a.inputs[0]); g.link(t.outputs[0], a.inputs[1])
        g.mat.cycles.emission_sampling = 'NONE'; g.mat.surface_render_method = 'BLENDED'
        g.done(a)
    return f


def core(g):
    o = g.n('ShaderNodeTexCoord').outputs['Object']
    v = g.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); g.put(v.inputs['Vector'], o); v.inputs['Scale'].default_value = 0.85
    v2 = g.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); g.put(v2.inputs['Vector'], o); v2.inputs['Scale'].default_value = 3.2
    k = g.m('MAXIMUM', g.ss(v.outputs[0], 0.0, 0.09, 1.0, 0.0), g.m('MULTIPLY', g.ss(v2.outputs[0], 0.0, 0.10, 1.0, 0.0), 0.35))
    e = g.n('ShaderNodeEmission'); g.put(e.inputs[0], g.mix(k, (0.015, 0.19, 1.0), (0.42, 0.80, 1.0))); g.put(e.inputs[1], g.lerp(k, 1.5, 11.0))
    g.done(e)


def ribbon(g):
    """Carbon tether ribbon: near-black, tight anisotropic sheen."""
    u, v, _ = g.xyz(g.uv())
    n = g.noise(g.cxyz(g.m('MULTIPLY', u, 14.0), g.m('MULTIPLY', v, 0.15)), 1.0, 4.0)
    g.done(g.bsdf(Base_Color=g.ramp(n, [(0.3, (0.012, 0.013, 0.016)), (0.7, (0.05, 0.053, 0.06))]), Metallic=0.7, Roughness=0.3, Anisotropic=0.7))


WARM = (1.0, 0.66, 0.36); COOL = (0.66, 0.86, 1.0); CYAN = (0.22, 0.72, 1.0)
DEF = {
    'HullW': hull((0.68, 0.685, 0.68), 0.38, var=0.13, odd=0.16, oddc=0.66),
    'HullG': hull((0.34, 0.355, 0.38), 0.42, metal=0.15, var=0.16),
    'HullD': hull((0.135, 0.145, 0.16), 0.46, metal=0.2, mortar=0.45),
    'Graphite': flat((0.040, 0.043, 0.049), 0.46, 0.35, 0.3),
    'Mech': flat((0.24, 0.25, 0.265), 0.42, 0.55, 0.35),
    'Titan': flat((0.52, 0.53, 0.55), 0.30, 1.0, 0.15), 'Cable': flat((0.13, 0.135, 0.145), 0.5, 0.2, 0.1),
    'Grown': grown,
    'Gold': gold,
    'Solar': solar,
    'Radiator': radiator,
    'Glass': glass(),
    'GlassDome': glass((0.90, 0.97, 0.98), (0.7, 0.9, 1.0), 0.02, 0.05),
    'GlassClear': glass((0.97, 0.99, 1.0), (0.8, 0.9, 1.0), 0.01, 0.008, 0.30),
    'FloorGloss': flat((0.055, 0.058, 0.066), 0.13, 0.0, 0.05), 'Cloth': cloth, 'Skin': flat((0.46, 0.28, 0.19), 0.6, 0.0, 0.35), 'Hair': flat((0.030, 0.021, 0.016), 0.55, 0.0, 0.6),
    'ScreenWall': screenwall, 'LHolo': holo((0.12, 0.62, 1.0), 1.5), 'LHolo2': holo((0.45, 0.85, 1.0), 2.2), 'LHoloA': holo((1.0, 0.55, 0.16), 2.0), 'LGal': light((1.0, 0.86, 0.70), 5.0, True),
    'Deck': deck,
    'Ground': ground,
    'Water': water,
    'Foliage': foliage,
    'Path': flat((0.42, 0.39, 0.34), 0.8, 0.0, 0.15),
    'Cont': container,
    'Ribbon': ribbon,
    'PaintW': flat((0.82, 0.82, 0.80), 0.5, 0.0, 0.05),
    'PaintY': flat((0.80, 0.47, 0.035), 0.5, 0.0, 0.08),
    'PaintO': flat((0.78, 0.17, 0.025), 0.45, 0.0, 0.08),
    'PaintN': flat((0.022, 0.048, 0.14), 0.4, 0.0, 0.1),
    'PaintK': flat((0.02, 0.021, 0.024), 0.5, 0.0, 0.1),
    'Win': windows(0.42, 0.40, 0.07, 0.13, 0.80, 4.4),
    'WinS': windows(0.22, 0.26, 0.13, 0.20, 0.72, 4.6),
    'WinCity': windows(0.28, 0.30, 0.16, 0.22, 0.60, 5.0, coolp=0.14, frame=(0.33, 0.32, 0.30), zone=(3, 2), warm=(1.0, 0.54, 0.22)),
    'WinBig': windows(1.2, 1.5, 0.03, 0.04, 1.0, 3.2, coolp=0.06, zone=(1, 1), inner=True),
    'LWarm': light(WARM, 14.0), 'LWhite': light((0.92, 0.96, 1.0), 14.0), 'LCool': light(COOL, 14.0), 'LCyan': light(CYAN, 12.0),
    'LAmber': light((1.0, 0.45, 0.08), 14.0), 'LRed': light((1.0, 0.04, 0.02), 16.0), 'LGreen': light((0.08, 1.0, 0.30), 12.0),
    'LSun': light((1.0, 0.88, 0.70), 9.0, True), 'LRingSun': light((1.0, 0.74, 0.44), 20.0, True), 'LHalo': light((0.30, 0.66, 1.0), 7.0), 'LIon': light((0.10, 0.42, 1.0), 3.0), 'LBay': light((0.93, 0.97, 1.0), 4.0, True), 'LBayWarm': light(WARM, 6.0, True),
    'Core': core,
    'PlumeBlue': plume((0.10, 0.32, 1.0), (0.80, 0.92, 1.0), 14.0),
    'PlumeWarm': plume((1.0, 0.30, 0.08), (1.0, 0.85, 0.65), 12.0),
}


def get(name, force=False):
    m = bpy.data.materials.get(PRE + name)
    if m is None or force:
        if m is None:
            m = bpy.data.materials.new(PRE + name)
        if m.node_tree is None:
            m.use_nodes = True
        DEF[name](G(m))
    return m


def rebuild(names=None):
    for m in list(bpy.data.materials):
        n = m.name[len(PRE):] if m.name.startswith(PRE) else None
        if n in DEF and (names is None or n in names):
            get(n, True)
