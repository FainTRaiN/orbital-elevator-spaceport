"""blender -b station.blend -P echeck.py : exterior surfaces whose first visible side, seen from free space, is a back face."""
import bpy, sys, os, math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, imats, isets
B = bpy.data.objects; bpy.context.scene.frame_set(120); bpy.context.view_layer.update()
ext = [o for o in B if o.type == 'MESH' and any(c.name in ('10_TETHER', '20_HUB', '25_CROWN', '30_RING', '40_PIERS', '50_RAILS', '60_SHIPS') for c in o.users_collection) and not o.name.startswith('GALLERY')]
V, P, tag, n0 = [], [], [], 0
for o in ext:
    me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; V.append(v); flip = np.linalg.det(M[:3, :3]) < 0; keys = [imats.key(m) if m else '?' for m in me.materials]
    for p in me.polygons:
        t = tuple(n0 + i for i in p.vertices); P.append(t[::-1] if flip else t); tag.append((o.name, keys[p.material_index] if keys else '?'))
    n0 += len(v)
V = np.concatenate(V); print('polygons', len(P), flush=True); b = BVHTree.FromPolygons(V.tolist(), P)
r = np.random.default_rng(1); O = []
for i in range(240):          # free space around the station
    a, q, z = r.uniform(0, 6.28), r.uniform(60, 210), r.uniform(-60, 120); O.append((q * math.cos(a), q * math.sin(a), z))
k = np.arange(500) + .5; ph = np.arccos(1 - 2 * k / 500); th = 2 * math.pi * k / ((1 + 5**.5) / 2); D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); bad = {}; tot = 0
for o in O:
    for d in D:
        loc, n, i, dist = b.ray_cast(Vector(o), Vector(d))
        if i is None:
            continue
        tot += 1; c = bad.setdefault((tag[i][0].rsplit('_', 1)[0] if tag[i][0][-1].isdigit() else tag[i][0], tag[i][1]), [0, 0]); c[1] += 1; c[0] += n.dot(Vector(d)) > .03
print('hits', tot, 'back', sum(c[0] for c in bad.values()))
for k_, c in sorted(bad.items(), key=lambda x: -x[1][0])[:40]:
    print('  ', k_, f'{c[0]} / {c[1]}', flush=True)
