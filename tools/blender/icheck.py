"""blender -b --factory-startup -P icheck.py [-- set,...] : from eye height, find surfaces whose first visible side is a culled back face."""
import bpy, sys, os, math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, imats, isets
only = sys.argv[sys.argv.index('--') + 1].split(',') if '--' in sys.argv else None
g = (1 + 5**.5) / 2; N = 900; k = np.arange(N) + .5; ph = np.arccos(1 - 2 * k / N); th = 2 * math.pi * k / g; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)


def points(S, r, n=60):
    out = []
    while len(out) < n:
        a = S.areas[r.integers(len(S.areas))]
        if a['t'] == 'disc':
            t, q = r.uniform(0, 6.28), a['r'] * r.random()**.5; x, y = a['x'] + q * math.cos(t), a['y'] + q * math.sin(t)
        elif a['t'] == 'rect':
            x, y = r.uniform(a['x0'], a['x1']), r.uniform(a['y0'], a['y1'])
        elif a['t'] == 'ring':
            t, q = r.uniform(a['a0'], a['a1']), r.uniform(a['r0'], a['r1']); x, y = a['x'] - q * math.sin(t), a['y'] + q * math.cos(t)
        else:
            P = a['p']; i = r.integers(len(P) - 1); t = r.random(); x, y = P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t
        if all((math.hypot(x - s['x'], y - s['y']) > s['r'] + .4) if s['t'] == 'c' else (math.hypot(x - s['x'], y - s['y']) > math.hypot(s['hx'], s['hy']) + .3 or max(abs((x - s['x']) * math.cos(s['a']) + (y - s['y']) * math.sin(s['a'])) - s['hx'], abs(-(x - s['x']) * math.sin(s['a']) + (y - s['y']) * math.cos(s['a'])) - s['hy']) > .4) for s in S.solids):
            out.append((x, y, a.get('z', 0) + (a.get('arch', 0) or 0) + 1.66))
    return out


for f in isets.ALL:
    if only and f.__name__ not in only:
        continue
    S = f(); me = S.mb.mesh('CK'); V = [v.co for v in me.vertices]; P = [tuple(p.vertices) for p in me.polygons]; M = [me.materials[p.material_index].name for p in me.polygons]; b = BVHTree.FromPolygons(V, P); r = np.random.default_rng(3); bad = {}; tot = 0
    for o in points(S, r):
        for d in D:
            loc, n, i, dist = b.ray_cast(Vector(o), Vector(d))
            if i is None:
                continue
            tot += 1
            if n.dot(Vector(d)) > .02:
                m = imats.key(me.materials[me.polygons[i].material_index]); q = tuple(round(v, 1) for v in n) + (round(n.dot(loc), 1),)
                if not imats.T[m]['two']:
                    e = bad.setdefault((m, q), [0, loc.copy(), 1e9]); e[0] += 1
                    if dist < e[2]:
                        e[1], e[2] = loc.copy(), dist
    n_ = sum(e[0] for e in bad.values()); print(f'== {S.key}: back faces {n_} of {tot} ({100 * n_ / max(tot, 1):.2f}%)')
    by = {}
    for (m, q), e in bad.items():
        by.setdefault(m, []).append((e[0], q, [round(v, 1) for v in e[1]], round(e[2], 1)))
    for m, L in sorted(by.items(), key=lambda kv: -sum(x[0] for x in kv[1]))[:14]:
        L.sort(key=lambda x: -x[0]); print('  ', m, sum(x[0] for x in L), L[:3], flush=True)
