"""blender -b file.blend -P bg.py -- job.json : render a list of stills off the live session."""
import bpy, sys, json, time, os, ctypes
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P)
ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x1)     # keep the PC awake while this process renders
cp = bpy.context.preferences.addons['cycles'].preferences
cp.compute_device_type = 'OPTIX'; cp.get_devices()
for d in cp.devices:
    d.use = d.type == 'OPTIX'
sc = bpy.context.scene; sc.cycles.device = 'GPU'
for j in json.load(open(sys.argv[sys.argv.index('--') + 1])):
    t = time.time()
    if 'loc' in j:
        import shot
        shot.cam('QA', j['loc'], j['tgt'], j.get('lens', 28)); j['cam'] = 'QA'
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and j.get('noshadow') and o.name.startswith(tuple(j['noshadow'])):
            o.data.use_shadow = False
    o = bpy.data.objects[j['cam']]; sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = j['res']; sc.render.resolution_percentage = 100
    sc.cycles.samples = j.get('spp', 32); sc.cycles.adaptive_threshold = j.get('noise', 0.02); sc.view_settings.exposure = j.get('exp', sc.view_settings.exposure)
    sc.frame_set(j.get('frame', 120)); sc.render.engine = j.get('engine', 'CYCLES')
    sc.render.use_motion_blur = bool(j.get('mb')); sc.render.motion_blur_shutter = j.get('mb') or 0.5
    for k, v in j.get('eevee', {}).items():
        setattr(sc.eevee, k, v)
    for k, v in j.get('ray', {}).items():
        setattr(sc.eevee.ray_tracing_options, k, v)
    if 'stars' in j:
        import numpy as np
        a = bpy.data.objects['ENV_Stars'].data.attributes['radius'].data; r = np.empty(len(a), np.float32); a.foreach_get('value', r); a.foreach_set('value', r * j['stars'])
    sc.render.use_compositing = j.get('comp', True)
    b = j.get('border'); sc.render.use_border = bool(b); sc.render.use_crop_to_border = bool(b)
    if b:
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b
    sc.render.image_settings.file_format = j.get('fmt', 'PNG'); sc.render.filepath = j['out']
    if 'anim' in j:
        a, b_ = j['anim']
        for f in range(a, b_ + 1, j.get('step', 1)):
            q = j['out'].replace('####', f'{f:04d}')
            if os.path.exists(q):
                continue
            sc.frame_set(f); sc.render.filepath = q; bpy.ops.render.render(write_still=True)
        print(f"DONE anim {j['cam']} {j['anim']} {time.time() - t:.1f}s", flush=True); continue
    bpy.ops.render.render(write_still=True); print(f"DONE {j['cam']} {j['res']} spp{sc.cycles.samples} {time.time() - t:.1f}s -> {j['out']}", flush=True)
