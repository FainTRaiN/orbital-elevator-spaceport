"""Space environment: scaled Earth at true GEO angular size, real star catalogue, Milky Way, sun, twin elevator."""
import bpy, math, os
import numpy as np
from mathutils import Vector
import kit, mats
from kit import MB, coll, obj, TAU

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'textures', '')
D = 12000.0                         # station -> Earth centre, BU
RE = D * 6378.0 / 42164.0           # true angular size from geostationary orbit
LON0 = math.radians(126.0)          # sub-station longitude
LST = math.radians(61.0)
S = np.array([0.894, 0.309, 0.325]); S = S / np.linalg.norm(S)      # towards the sun (x east, y north, z zenith)
MW = 0.20                           # Milky Way brightness
B_ANG = math.radians(150.0)         # second elevator, degrees of longitude to the east


def img(name, cs):
    im = bpy.data.images.load(TEX + name, check_existing=True); im.colorspace_settings.name = cs; return im


def setup():
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 10.0
    sc.render.engine = 'CYCLES'; c = sc.cycles
    c.device = 'GPU'; c.samples = 128; c.preview_samples = 32
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    c.use_denoising = True; c.use_preview_denoising = True
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = 16; c.volume_bounces = 0
    c.sample_clamp_indirect = 4.0; c.blur_glossy = 1.0; c.caustics_reflective = False; c.caustics_refractive = False
    c.use_light_tree = True
    sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.render.resolution_percentage = 100
    vs = sc.view_settings; vs.view_transform = 'AgX'
    looks = [i.identifier for i in vs.bl_rna.properties['look'].enum_items] or []
    for k in ('AgX - Medium High Contrast', 'AgX - Base Contrast'):
        try:
            vs.look = k; break
        except TypeError:
            continue
    vs.exposure = 0.0; vs.gamma = 1.0
    sc.render.fps = 24


def milkyway_clean(force=False):
    """Remove the catalogue grain with a median, keep dust-lane detail; crisp stars come from the point cloud."""
    import os
    p = TEX + 'milkyway_clean_4k.exr'
    if os.path.exists(p) and not force:
        return
    im = bpy.data.images.load(TEX + 'src_milkyway_2020_4k.exr'); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[..., :3].copy(); H, W = h, w; b = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'wrap')
    for y in range(0, H, 128):
        n = min(128, H - y); a[y:y + n] = np.median(np.stack([b[y + i:y + i + n, j:j + W] for i in range(3) for j in range(3)]), axis=0)
    k = np.exp(-0.5 * (np.arange(-6, 7) / 1.15)**2); k /= k.sum()
    b = np.pad(a, ((6, 6), (0, 0), (0, 0)), 'edge'); a = sum(k[i] * b[i:i + H] for i in range(13))
    dec = (np.arange(H) + .5) / H * math.pi - math.pi / 2; sg = np.minimum(1.15 / np.maximum(np.cos(dec), 1e-3), W / 5)      # constant angular blur
    f = np.fft.rfftfreq(W)[None, :, None]; a = np.fft.irfft(np.fft.rfft(a, axis=1) * np.exp(-2 * (math.pi * f * sg[:, None, None])**2), W, axis=1)
    o = bpy.data.images.new('mw', w, h, float_buffer=True); o.colorspace_settings.name = im.colorspace_settings.name
    o.pixels.foreach_set(np.concatenate([a, np.ones((*a.shape[:2], 1), np.float32)], 2).astype(np.float32).ravel()); o.filepath_raw = p; o.file_format = 'OPEN_EXR'; o.save()
    print('milkyway max/median', float(a.max()), float(np.median(a))); bpy.data.images.remove(o); bpy.data.images.remove(im)


def world():
    milkyway_clean()
    w = bpy.data.worlds.get('SP_Space') or bpy.data.worlds.new('SP_Space'); bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    g = mats.G.__new__(mats.G); g.mat = w; g.t = t; g.out = g.n('ShaderNodeOutputWorld')
    x, y, z = g.xyz(g.n('ShaderNodeTexCoord').outputs['Generated']); c, s = math.cos(LST), math.sin(LST)
    e = g.cxyz(g.m('ADD', g.m('MULTIPLY', x, -s), g.m('MULTIPLY', z, c)), g.m('ADD', g.m('MULTIPLY', x, c), g.m('MULTIPLY', z, s)), y)
    env = g.n('ShaderNodeTexEnvironment'); env.image = img('milkyway_clean_4k.exr', 'Linear Rec.709'); g.put(env.inputs[0], e)
    hs = g.n('ShaderNodeHueSaturation'); g.put(hs.inputs['Color'], env.outputs[0]); hs.inputs['Saturation'].default_value = 1.15
    gm = g.n('ShaderNodeGamma'); g.put(gm.inputs[0], hs.outputs[0]); gm.inputs[1].default_value = 1.6
    a = g.n('ShaderNodeBackground'); g.put(a.inputs[0], g.mix(1.0, gm.outputs[0], (0.86, 0.94, 1.12), 'MULTIPLY')); a.inputs[1].default_value = MW
    b = g.n('ShaderNodeBackground'); g.put(b.inputs[0], (0.35, 0.55, 1.0)); b.inputs[1].default_value = 0.018
    mx = g.n('ShaderNodeMixShader'); g.link(g.n('ShaderNodeLightPath').outputs['Is Camera Ray'], mx.inputs[0]); g.link(b.outputs[0], mx.inputs[1]); g.link(a.outputs[0], mx.inputs[2])
    g.link(mx.outputs[0], g.out.inputs[0])
    w.cycles.sampling_method = 'NONE'
    return w


def _mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def stars(c, size=1.0):
    A = np.load(TEX + 'stars_hyg.npy').astype(float); A = A[A[:, 3] < 7.3]
    cl, sl = math.cos(LST), math.sin(LST); e = A[:, :3]
    P = np.stack([-e[:, 0] * sl + e[:, 1] * cl, e[:, 2], e[:, 0] * cl + e[:, 1] * sl], 1) * 19000.0
    mag = A[:, 3]; b = np.clip(10.0 * 10**(-0.4 * 0.72 * (mag - 2.2)), 0.02, 90)
    r = 4.6 * size * np.clip(1 + (3.0 - mag) * 0.14, 0.85, 1.9)
    ci = np.clip(A[:, 4], -0.3, 1.8); t = (ci + 0.3) / 2.1
    K = np.array([[0.62, 0.75, 1.0], [0.92, 0.95, 1.0], [1.0, 0.93, 0.82], [1.0, 0.78, 0.54], [1.0, 0.62, 0.36]]); xs = np.linspace(0, 1, 5)
    col = np.stack([np.interp(t, xs, K[:, i]) for i in range(3)], 1)
    old = bpy.data.objects.get('ENV_Stars')
    if old:
        bpy.data.objects.remove(old)
    pc = bpy.data.pointclouds.get('ENV_Stars')
    if pc:
        bpy.data.pointclouds.remove(pc)
    pc = bpy.data.pointclouds.new('ENV_Stars'); pc.resize(len(P))
    pc.attributes['position'].data.foreach_set('vector', P.astype(np.float32).ravel())
    ra = pc.attributes.get('radius') or pc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', r.astype(np.float32))
    pc.attributes.new('b', 'FLOAT', 'POINT').data.foreach_set('value', b.astype(np.float32))
    pc.attributes.new('tint', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', col.astype(np.float32).ravel())
    m = _mat('SP_Star'); g = mats.G(m); em = g.n('ShaderNodeEmission')
    g.link(g.n('ShaderNodeAttribute', attribute_name='tint').outputs['Color'], em.inputs[0]); g.link(g.n('ShaderNodeAttribute', attribute_name='b').outputs['Fac'], em.inputs[1])
    g.done(em); m.cycles.emission_sampling = 'NONE'; pc.materials.append(m)
    o = obj('ENV_Stars', pc, c); cam_only(o); return o


def cam_only(o):
    for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow', 'visible_volume_scatter'):
        setattr(o, k, False)


def earth(c):
    mb = MB(); mb.sphere((0, 0, 0), RE, 'HullW', 256, 128); me = mb.mesh('ENV_Earth', 180)
    o = obj('ENV_Earth', me, c); o.location = (0, 0, -D)
    m = _mat('SP_Earth'); g = mats.G(m)
    n = g.vm('NORMALIZE', g.n('ShaderNodeTexCoord').outputs['Object'])
    c0, s0 = math.cos(LON0), math.sin(LON0)

    def geo(v):
        x, y, z = g.xyz(v)
        return g.cxyz(g.m('SUBTRACT', g.m('MULTIPLY', z, c0), g.m('MULTIPLY', x, s0)), g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', z, s0), g.m('MULTIPLY', x, c0)), -1.0), y)

    def tex(im, v):
        nd = g.n('ShaderNodeTexEnvironment', interpolation='Cubic'); nd.image = im; g.put(nd.inputs[0], v); return nd.outputs[0]
    e = geo(n); mu = g.vm('DOT_PRODUCT', n, tuple(S))
    day = tex(img('earth_day_8k.jpg', 'sRGB'), e); ngt = tex(img('earth_night_8k.png', 'Non-Color'), e)
    ci = img('earth_clouds_8k.png', 'Non-Color'); cl = tex(ci, e)
    sh = tex(ci, geo(g.vm('NORMALIZE', g.vm('ADD', n, tuple(S * 0.006)))))
    clm = g.ss(cl, 0.10, 0.85); shm = g.ss(sh, 0.15, 0.9)
    r, gg, b = g.xyz(day); sea = g.ss(g.m('SUBTRACT', b, g.m('MULTIPLY', r, 1.25)), 0.0, 0.03)
    hs = g.n('ShaderNodeHueSaturation'); g.put(hs.inputs['Color'], day); hs.inputs['Saturation'].default_value = 0.92; hs.inputs['Value'].default_value = 1.35
    alb = g.mix(sea, hs.outputs[0], g.mix(0.45, hs.outputs[0], (0.012, 0.050, 0.120)))
    alb = g.mix(g.m('MULTIPLY', shm, 0.55), alb, (0.004, 0.008, 0.016))
    alb = g.mix(clm, alb, (0.86, 0.88, 0.90))
    bp = g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = RE * 0.004; g.put(bp.inputs['Height'], cl)
    night = g.ss(mu, 0.06, -0.10)
    es = g.m('MULTIPLY', g.m('MULTIPLY', g.m('POWER', ngt, 1.15), night), g.m('MULTIPLY', g.m('SUBTRACT', 1.0, g.m('MULTIPLY', clm, 0.75)), 5.5))
    bs = g.bsdf(Base_Color=alb, Roughness=g.lerp(sea, 0.95, 0.36), Specular_IOR_Level=g.m('MULTIPLY', g.m('MULTIPLY', sea, g.m('SUBTRACT', 1.0, clm)), 0.55),
                Normal=bp.outputs[0], Emission_Color=g.mix(ngt, (1.0, 0.50, 0.17), (1.0, 0.80, 0.52)), Emission_Strength=es)
    g.done(bs); m.cycles.emission_sampling = 'NONE'
    me.materials.clear(); me.materials.append(m)
    # atmosphere shell
    K = 1.03
    mb = MB(); mb.sphere((0, 0, 0), RE * K, 'HullW', 256, 128); ma = mb.mesh('ENV_Atmosphere', 180)
    a = obj('ENV_Atmosphere', ma, c); a.location = (0, 0, -D); cam_only(a)
    m = _mat('SP_Atmosphere'); g = mats.G(m); ge = g.n('ShaderNodeNewGeometry')
    cv = g.vm('DOT_PRODUCT', ge.outputs['Normal'], ge.outputs['Incoming']); bb = g.m('MULTIPLY', g.m('SQRT', g.m('SUBTRACT', 1.0, g.m('MULTIPLY', cv, cv), clamp=True)), K)
    mu = g.vm('DOT_PRODUCT', ge.outputs['Normal'], tuple(S))
    ins = g.m('ADD', 0.035, g.m('MULTIPLY', g.m('POWER', bb, 9.0), 0.40))
    out = g.m('MULTIPLY', g.m('EXPONENT', g.m('DIVIDE', g.m('SUBTRACT', bb, 1.0), -0.0055)), 0.95)
    k = g.lerp(g.ss(bb, 0.9985, 1.0005), ins, out)
    lit = g.ss(mu, -0.16, 0.34); warm = g.ss(mu, -0.05, 0.13)
    col = g.mix(g.m('MAXIMUM', warm, g.ss(bb, 0.985, 0.93)), (1.0, 0.40, 0.16), g.mix(g.ss(bb, 1.0, 1.02), (0.22, 0.50, 1.0), (0.10, 0.28, 1.0)))
    st = g.m('MULTIPLY', g.m('MULTIPLY', k, lit), g.m('MULTIPLY', g.m('SUBTRACT', 1.0, ge.outputs['Backfacing']), 1.35))
    em = g.n('ShaderNodeEmission'); g.put(em.inputs[0], col); g.put(em.inputs[1], st)
    ad = g.n('ShaderNodeAddShader'); g.link(em.outputs[0], ad.inputs[0]); g.link(g.n('ShaderNodeBsdfTransparent').outputs[0], ad.inputs[1])
    g.done(ad); m.cycles.emission_sampling = 'NONE'; m.surface_render_method = 'BLENDED'
    ma.materials.clear(); ma.materials.append(m)
    return o


def sun(c):
    for n, d, e, col, ang in (('SUN_Key', S, 5.2, (1.0, 0.955, 0.90), 0.53), ('SUN_Earthshine', np.array([0.05, 0, -1.0]), 0.42, (0.42, 0.64, 1.0), 17.4)):
        l = bpy.data.lights.get(n) or bpy.data.lights.new(n, 'SUN'); l.energy = e; l.color = col; l.angle = math.radians(ang)
        o = obj(n, l, c); o.rotation_euler = Vector(d.tolist()).to_track_quat('Z', 'Y').to_euler(); o.location = (Vector(d.tolist()) * 260)
    mb = MB(); mb.sphere((0, 0, 0), 19500 * math.tan(math.radians(0.27)), 'HullW', 32, 16); me = mb.mesh('ENV_SunDisc', 180)
    m = _mat('SP_SunDisc'); g = mats.G(m); em = g.n('ShaderNodeEmission'); g.put(em.inputs[0], (1.0, 0.93, 0.82)); em.inputs[1].default_value = 900.0; g.done(em); m.cycles.emission_sampling = 'NONE'
    me.materials.clear(); me.materials.append(m)
    o = obj('ENV_SunDisc', me, c); o.location = tuple(S * 19500); cam_only(o)


def twin(c):
    """The second elevator: a lit thread rising from beyond the limb, ending in its own port."""
    E = np.array([0, 0, -D]); u = np.array([math.sin(B_ANG), 0, math.cos(B_ANG)])
    top = E + u * D; mb = MB(3)
    mb.cyls([E + u * RE], [top], 2.6, 'HullW', r2=4.6, seg=8)
    m = _mat('SP_TwinThread'); g = mats.G(m); em = g.n('ShaderNodeEmission'); g.put(em.inputs[0], (1.0, 0.86, 0.66)); em.inputs[1].default_value = 0.55; g.done(em); m.cycles.emission_sampling = 'NONE'
    me = mb.mesh('ENV_TwinThread'); me.materials.clear(); me.materials.append(m); cam_only(obj('ENV_TwinThread', me, c))
    mb = MB(4); mb.sphere((0, 0, 0), 15, 'HullW', 24, 12); me = mb.mesh('ENV_TwinPort'); m = _mat('SP_TwinPort'); g = mats.G(m); em = g.n('ShaderNodeEmission')
    g.put(em.inputs[0], (1.0, 0.90, 0.74)); em.inputs[1].default_value = 26.0; g.done(em); m.cycles.emission_sampling = 'NONE'
    me.materials.clear(); me.materials.append(m); o = obj('ENV_TwinPort', me, c); o.location = tuple(top); cam_only(o)


def build():
    c = coll('00_ENV'); setup(); world(); stars(c); earth(c); sun(c); twin(c)
