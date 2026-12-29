"""reload everything, run builders, report timing and errors."""
import sys, importlib, time, traceback, bpy
import os
P = os.path.dirname(os.path.abspath(__file__))
if P not in sys.path:
    sys.path.insert(0, P)
ORDER = ['kit', 'mats', 'env', 'shot', 'tether', 'hub', 'gallery', 'crown', 'ring', 'pier', 'rail', 'ships', 'traffic', 'lights', 'cams', 'comp', 'anim']


def load():
    out = {}
    for n in ORDER:
        try:
            out[n] = importlib.reload(sys.modules[n]) if n in sys.modules else importlib.import_module(n)
        except ModuleNotFoundError as e:
            if e.name != n:
                raise
    return out


def go(*names, fn='build'):
    M = load()
    for n in names:
        t = time.time()
        try:
            getattr(M[n], fn)(); print(f'{n}.{fn} ok {time.time() - t:.1f}s')
        except Exception:
            print(f'{n}.{fn} FAILED\n' + traceback.format_exc()[-2500:])
    import kit
    u = sum(kit.tris(m) for m in bpy.data.meshes if m.users); i = sum(kit.tris(o.data) for o in bpy.context.scene.objects if o.type == 'MESH')
    print(f'unique tris {u:,}  instanced tris {i:,}  objects {len(bpy.context.scene.objects)}')
    return M
