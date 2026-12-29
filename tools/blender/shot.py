"""Cameras and quick preview renders to disk."""
import bpy, math, os, time
from mathutils import Vector, Quaternion, Matrix
from kit import coll

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview')


def cam(name, loc, target, lens=35, roll=0.0, sensor=36.0, up=(0, 0, 1), res=None, fstop=None, focus=None):
    c = coll('90_CAMERAS'); d = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, d); c.objects.link(o)
    d.lens = lens; d.sensor_width = sensor; d.sensor_fit = 'AUTO'; d.clip_start = 0.05; d.clip_end = 60000
    L = Vector(loc); z = (L - Vector(target)).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = L
    o.matrix_world = M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    if fstop:
        d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.focus_distance = focus or (L - Vector(target)).length
    else:
        d.dof.use_dof = False
    if res:
        o['res_x'], o['res_y'] = res
    return o


def render(name, w=960, h=540, spp=24, path=None, hide=(), border=None):
    sc = bpy.context.scene; os.makedirs(OUT, exist_ok=True); o = bpy.data.objects[name]
    keep = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples, sc.render.filepath, sc.render.use_border)
    hid = [(bpy.data.objects[n], bpy.data.objects[n].hide_render) for n in hide]
    for q, _ in hid:
        q.hide_render = True
    sc.camera = o; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.cycles.samples = spp
    sc.render.image_settings.file_format = 'PNG'; p = path or os.path.join(OUT, name + '.png'); sc.render.filepath = p
    if border:
        sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = border
    else:
        sc.render.use_border = False
    t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
    sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples, sc.render.filepath, sc.render.use_border = keep
    for q, v in hid:
        q.hide_render = v
    print(f'{name} {w}x{h} spp{spp} {dt:.1f}s -> {p}')
    return p
