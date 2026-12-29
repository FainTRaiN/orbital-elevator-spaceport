"""blender -b station.blend -P ipath.py -- <world.json> : clearance of every pod approach against the station outside and the room inside."""
import bpy, sys, os, json, math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imats, isets
J = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8')); B = bpy.data.objects; bpy.context.scene.frame_set(120); bpy.context.view_layer.update()
RM = np.array(B['RING_ROTOR'].matrix_world); ext = [o for o in B if o.type == 'MESH' and any(c.name in ('10_TETHER', '20_HUB', '25_CROWN', '30_RING', '40_PIERS', '50_RAILS', '60_SHIPS') for c in o.users_collection) and not o.name.startswith(('CLIMBER', 'FLIGHT'))]
V, F, own, n0 = [], [], [], 0
for o in ext:
    me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = (v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 10; V.append(v); solid = np.array([imats.T[imats.key(m)]['cls'] in 'og' if m else True for m in me.materials] or [True]); f = [tuple(n0 + i for i in p.vertices) for p in me.polygons if solid[p.material_index]]; F += f; own += [o.name + ':' + imats.key(me.materials[p.material_index]) for p in me.polygons if solid[p.material_index]]; n0 += len(v)
bvh = BVHTree.FromPolygons(np.concatenate(V).tolist(), F); print('bvh', len(F), flush=True)


def curve(P, n):
    """Centripetal Catmull-Rom through P, like three.js."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1:i + 3]; t = [0.0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)):
            t.append(t[-1] + max(np.linalg.norm(b - a)**.5, 1e-4))
        for u in np.linspace(t[1], t[2], n, endpoint=i == len(Q) - 3):
            A1 = (t[1] - u) / (t[1] - t[0]) * p0 + (u - t[0]) / (t[1] - t[0]) * p1; A2 = (t[2] - u) / (t[2] - t[1]) * p1 + (u - t[1]) / (t[2] - t[1]) * p2; A3 = (t[3] - u) / (t[3] - t[2]) * p2 + (u - t[2]) / (t[3] - t[2]) * p3; B1 = (t[2] - u) / (t[2] - t[0]) * A1 + (u - t[0]) / (t[2] - t[0]) * A2; B2 = (t[3] - u) / (t[3] - t[1]) * A2 + (u - t[1]) / (t[3] - t[1]) * A3; out.append((t[2] - u) / (t[2] - t[1]) * B1 + (u - t[1]) / (t[2] - t[1]) * B2)
    return np.array(out)


for S in J['sets']:
    P = np.array(S['path']); P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); C = curve(P, 40); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); print(f"== {S['key']} length {L[-1]:.0f} m, knots", [[round(float(v), 1) for v in p] for p in P])
    if S['parent'] == 'rotor':
        C = C @ RM[:3, :3].T
    run = None
    for p, l in zip(C, L):
        c = Vector((p[0], p[1], p[2])) ; best = (1e9, None)
        for dz in (.4, 1.7, 3.0):                  # the pod is 6.2 m wide and 3.4 m tall
            loc, n, i, d = bvh.find_nearest(c + Vector((0, 0, dz)), 12)
            if i is not None and d < best[0]:
                best = (d, own[i] + ' at ' + str([round(v) for v in loc]))
        hit = best[0] < 3.3
        if hit and run is None:
            run = [l, l, best[0], best[1]]
        elif hit:
            run[1] = l
            if best[0] < run[2]:
                run[2:] = best
        elif run:
            print(f'   {run[0] / L[-1]:.2f}-{run[1] / L[-1]:.2f} min {run[2]:.1f} m {run[3]}'); run = None
    if run:
        print(f'   {run[0] / L[-1]:.2f}-{run[1] / L[-1]:.2f} min {run[2]:.1f} m {run[3]}')
