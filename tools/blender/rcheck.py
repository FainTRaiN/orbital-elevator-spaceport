"""blender -b --factory-startup -P rcheck.py -- <data dir> [set,...] : standing in each room, which surfaces would be culled although they are the first thing in view. Reads the exported data, so it sees exactly what the browser draws."""
import json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a_ = sys.argv[sys.argv.index('--') + 1:]; d = a_[0]; J = json.load(open(os.path.join(d, 'world.json'), encoding='utf-8')); f = open(os.path.join(d, 'world.bin'), 'rb'); names = J['names']; two = [m['two'] for m in J['mats']]; only = a_[1].split(',') if len(a_) > 1 else [s['key'] for s in J['sets']]
rd = lambda o, m, t: (f.seek(o), np.frombuffer(f.read(m), t))[1]; mat = lambda a: np.array(a, float).reshape(4, 4).T; RM = mat(J['rotor']); W_ = {}
for n in J['nodes']:
    W_[n['name']] = (RM if n['parent'] == 'RING_ROTOR' else W_[n['parent']] if n['parent'] in W_ else np.eye(4)) @ mat(n['M'])
W_ = {n['name']: (RM if n['parent'] == 'RING_ROTOR' else W_.get(n['parent'], np.eye(4))) @ mat(n['M']) for n in J['nodes']}


def points(s, r, n):
    out = []
    while len(out) < n:
        a = s['areas'][r.integers(len(s['areas']))]
        if a['t'] == 'disc':
            t, q = r.uniform(0, 6.28), a['r'] * r.random()**.5; x, y = a['x'] + q * math.cos(t), a['y'] + q * math.sin(t)
        elif a['t'] == 'rect':
            x, y = r.uniform(a['x0'], a['x1']), r.uniform(a['y0'], a['y1'])
        elif a['t'] == 'ring':
            t, q = r.uniform(a['a0'], a['a1']), r.uniform(a['r0'], a['r1']); x, y = a['x'] - q * math.sin(t), a['y'] + q * math.cos(t)
        else:
            P = a['p']; i = r.integers(len(P) - 1); t = r.random(); x, y = P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t
        if all((math.hypot(x - q['x'], y - q['y']) > q['r'] + .4) if q['t'] == 'c' else max(abs((x - q['x']) * math.cos(q['a']) + (y - q['y']) * math.sin(q['a'])) - q['hx'], abs(-(x - q['x']) * math.sin(q['a']) + (y - q['y']) * math.cos(q['a'])) - q['hy']) > .4 for q in s['solids']):
            out.append((x, a.get('z', 0) + (a.get('arch', 0) or 0) + 1.66, -y, 1))
    return np.array(out)


k = np.arange(2500) + .5; ph = np.arccos(1 - 2 * k / 2500); th = 2 * math.pi * k / ((1 + 5**.5) / 2); D = [Vector(v) for v in np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1).tolist()]
for key in only:
    s = next(s for s in J['sets'] if s['key'] == key); D0 = (RM if s['parent'] == 'rotor' else np.eye(4)) @ mat(s['M']); here = D0[:3, 3]; V, T, M, G, base = [], [], [], [], 0; todo = [('set_' + key, D0)]
    for n in J['nodes']:
        g = J['geos'][n['geo']]; c = (W_[n['name']] @ np.array([*((np.array(g['lo']) + g['hi']) / 2), 1]))[:3]; R = np.linalg.norm(np.array(g['hi']) - g['lo']) / 2 * np.linalg.norm(W_[n['name']][:3, 0])
        if (n['show'] in (None, key)) and n['hide'] != key and np.linalg.norm(c - here) - R < 1500 and 'o' in g['parts'] and not n['name'].startswith(('FLIGHT', 'HALO', 'CLIMBER')):
            todo.append((n['geo'], W_[n['name']]))
    for g, W in todo:
        q = J['geos'][g]; n = q['n']; P = rd(q['p'], n * 12, np.float32).reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3]; A = rd(q['a'], n * 4, np.uint8)[::4]; I = rd(q['parts']['o'][0], q['parts']['o'][1] * 4, np.uint32).reshape(-1, 3); I = I[:, ::-1] if np.linalg.det(W[:3, :3]) < 0 else I; V.append(P); T.append(I.astype(np.int64) + base); M.append(A[I[:, 0]]); G.append((base, g)); base += n
    V = np.concatenate(V); T = np.concatenate(T); M = np.concatenate(M); starts = np.array([b for b, _ in G]); b = BVHTree.FromPolygons(V.tolist(), T.tolist()); bad, tot = {}, 0; back = np.linalg.inv(D0)
    for o in (D0 @ points(s, np.random.default_rng(4), 40).T).T:
        for v in D:
            p, n, j, t = b.ray_cast(Vector(o[:3]), v)
            if j is None:
                continue
            tot += 1
            if n.dot(v) > .01 and not two[M[j]]:
                nl = back[:3, :3] @ np.array(n); nl /= np.linalg.norm(nl); e = bad.setdefault((G[int(np.searchsorted(starts, T[j, 0], 'right')) - 1][1], names[M[j]], 'up' if nl[1] > .8 else 'down' if nl[1] < -.8 else 'side'), [0, 1e9, None, set()]); e[0] += 1; e[3].add(j)
                if t < e[1]:
                    e[1], e[2] = t, [round(x, 1) for x in (back @ np.array([*p, 1]))[:3]]
    print(f'== {key}: {len(T) // 1000}k tris, rays {tot}, culled first hits {sum(e[0] for e in bad.values())} ({100 * sum(e[0] for e in bad.values()) / tot:.2f}%)')
    for (g, m, w), e in sorted(bad.items(), key=lambda x: -x[1][0])[:12]:
        q = (back[:3, :3] @ V[T[sorted(e[3])]].mean(1).T).T + back[:3, 3]; print(f'     {g:20s} {m:9s} faces {w:4s} {e[0]:5d} hits on {len(e[3])}  nearest {e[1]:.0f} m at {[float(v) for v in e[2]]}  height {q[:, 1].min():.1f}..{q[:, 1].max():.1f}  radius {np.hypot(q[:, 0], q[:, 2]).min():.0f}..{np.hypot(q[:, 0], q[:, 2]).max():.0f}', flush=True)
