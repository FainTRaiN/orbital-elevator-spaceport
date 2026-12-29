"""blender -b --factory-startup -P walkcheck.py -- <data dir> [set,...] : for every room, (1) surfaces that lie in the same plane and flicker against each other, (2) things a visitor can walk through, (3) holes in the floor."""
import json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a_ = sys.argv[sys.argv.index('--') + 1:]; d = a_[0]; J = json.load(open(os.path.join(d, 'world.json'), encoding='utf-8')); f = open(os.path.join(d, 'world.bin'), 'rb'); names = J['names']; only = a_[1].split(',') if len(a_) > 1 else [s['key'] for s in J['sets']]
rd = lambda o, m, t: (f.seek(o), np.frombuffer(f.read(m), t))[1]; mat = lambda a: np.array(a, float).reshape(4, 4).T; RM = mat(J['rotor']); SOFT = {i for i, n in enumerate(names) if n in ('ILeaf', 'ILeafC', 'IFlow', 'Foliage')}
W_ = {n['name']: (RM if n['parent'] == 'RING_ROTOR' else np.eye(4)) @ mat(n['M']) for n in J['nodes']}


def soup(geo, X, parts='og'):
    q = J['geos'][geo]; n = q['n']; P = rd(q['p'], n * 12, np.float32).reshape(-1, 3).astype(float) @ X[:3, :3].T + X[:3, 3]; A = rd(q['a'], n * 4, np.uint8)[::4]; I = np.concatenate([rd(q['parts'][k][0], q['parts'][k][1] * 4, np.uint32).reshape(-1, 3) for k in parts if k in q['parts']] or [np.zeros((0, 3), np.uint32)]); I = I[:, ::-1] if np.linalg.det(X[:3, :3]) < 0 else I; return P[I], A[I[:, 0]]


def free(s, x, y, r):
    return all((math.hypot(x - q['x'], y - q['y']) > q['r'] + r) if q['t'] == 'c' else math.hypot(max(abs((x - q['x']) * math.cos(q['a']) + (y - q['y']) * math.sin(q['a'])) - q['hx'], 0), max(abs(-(x - q['x']) * math.sin(q['a']) + (y - q['y']) * math.cos(q['a'])) - q['hy'], 0)) > r for q in s['solids'])


def spots(s, step):
    """Grid of standing places: x, y and the height of the floor there."""
    out = {}
    for a in s['areas']:
        z = a.get('z', 0) or 0
        if a['t'] == 'rect':
            G = [(x, y) for x in np.arange(a['x0'], a['x1'] + .01, step) for y in np.arange(a['y0'], a['y1'] + .01, step)]
        elif a['t'] == 'disc':
            G = [(a['x'] + x, a['y'] + y) for x in np.arange(-a['r'], a['r'] + .01, step) for y in np.arange(-a['r'], a['r'] + .01, step) if x * x + y * y < a['r']**2]
        elif a['t'] == 'ring':
            G = [(a['x'] - r * math.sin(t), a['y'] + r * math.cos(t)) for r in np.arange(a['r0'], a['r1'] + .01, step) for t in np.arange(a['a0'], a['a1'], step / r)]
        else:
            G = []; L = a['p']; w = a.get('w', 1.0)
            for p, q in zip(L[:-1], L[1:]):
                n = max(1, int(math.dist(p, q) / step)); u = np.array(q) - p; m = np.array([-u[1], u[0]]) / max(np.linalg.norm(u), 1e-6)
                G += [tuple(np.array(p) + u * (i / n) + m * v) for i in range(n) for v in np.arange(-w, w + .01, step)]
        for x, y in G:
            if free(s, x, y, .3):
                out[(round(x / step), round(y / step))] = (x, y, z + (a.get('arch', 0) or 0) * 0)
    return list(out.values())


for key in only:
    s = next(s for s in J['sets'] if s['key'] == key); D0 = (RM if s['parent'] == 'rotor' else np.eye(4)) @ mat(s['M']); inv = np.linalg.inv(D0); T, M = soup('set_' + key, np.eye(4)); e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; w = np.cross(e1, e2); ar = np.linalg.norm(w, axis=1) / 2; ok = ar > 1e-7; T, M, w, ar = T[ok], M[ok], w[ok], ar[ok]; N = w / (2 * ar[:, None])
    b = BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist()); r = np.random.default_rng(3); k = np.minimum((ar / .05).astype(int) + 1, 12); i = np.repeat(np.arange(len(T)), k); u, v = r.random(len(i)), r.random(len(i)); fl = u + v > 1; u[fl], v[fl] = 1 - u[fl], 1 - v[fl]; C = T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, None] + (T[i, 2] - T[i, 0]) * v[:, None]; share = (ar / k)[i]; bad = {}
    for j, c, sh in zip(i.tolist(), C.tolist(), share.tolist()):
        n = N[j]; o = Vector(c); g = b.ray_cast(o + Vector((n * .003).tolist()), Vector((-n).tolist()), .0045)
        for loc, nn, q, dist in ([g] if g[2] is not None else []) + [b.ray_cast(o + Vector((n * -.003).tolist()), Vector(n.tolist()), .0045)]:
            if q is not None and q != j and abs((loc - o).dot(Vector(n.tolist()))) < .0012 and float(N[q] @ n) > .98 and M[q] != M[j]:
                e = bad.setdefault(tuple(sorted((names[M[j]], names[M[q]]))) + (tuple(int(round(v / 4)) for v in c),), [0, None]); e[0] += sh; e[1] = e[1] or [round(v, 2) for v in c]; break
    rows = sorted(bad.items(), key=lambda x: -x[1][0]); print(f'== {key}: coplanar overlaps {sum(e[0] for _, e in rows):.2f} m2 in {len(rows)} places', flush=True)
    for (a, c, _), e in rows[:14]:
        print(f'     {a:9s}/{c:9s} {e[0]:7.3f} m2 at x {e[1][0]} y {-e[1][2]} height {e[1][1]}')
    for n in J['nodes']:
        g = J['geos'][n['geo']]; c = (inv @ W_[n['name']] @ np.array([*((np.array(g['lo']) + g['hi']) / 2), 1]))[:3]; R = np.linalg.norm(np.array(g['hi']) - g['lo']) / 2
        if n['show'] in (None, key) and n['hide'] != key and np.linalg.norm(c) - R < 90 and not n['name'].startswith(('FLIGHT', 'HALO', 'CLIMBER')):
            t, m = soup(n['geo'], inv @ W_[n['name']]); near = (np.abs(t).max(1) < 110).all(1); T = np.concatenate([T, t[near]]); M = np.concatenate([M, m[near]])
    b = BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist()); hit = {}; P = spots(s, .5); dirs = [Vector((math.cos(t), 0, math.sin(t))) for t in np.arange(8) * math.pi / 4]
    for x, y, z in P:
        fl = b.ray_cast(Vector((x, z + 2.2, -y)), Vector((0, -1, 0)), 6); z = fl[0].y if fl[2] is not None and fl[0].y < z + 1.2 else z
        for h in (.45, 1.0, 1.62):
            for v in dirs:
                p, n, q, dist = b.ray_cast(Vector((x, z + h, -y)), v, .26)
                if q is not None and M[q] not in SOFT:
                    e = hit.setdefault((names[M[q]], round(p.x / 2.5), round(-p.z / 2.5)), [0, [round(p.x, 1), round(-p.z, 1), round(p.y, 1)]]); e[0] += 1
    hole = {}
    for x, y, z in spots(s, .2):
        p, n, q, dist = b.ray_cast(Vector((x, z + 1.6, -y)), Vector((0, -1, 0)), 12)
        if q is None or p.y < z - .5:
            e = hole.setdefault((round(x / 3), round(y / 3)), [0, [round(x, 1), round(y, 1)], None if q is None else round(p.y - z, 1)]); e[0] += 1
    print(f'   floor holes: {sum(e[0] for e in hole.values()) * .04:.1f} m2 in {len(hole)} places', *[f'\n     {e[0] * .04:.2f} m2 near x {e[1][0]} y {e[1][1]}, next surface {e[2]}' for e in sorted(hole.values(), key=lambda e: -e[0])[:12]], flush=True)
    rows = sorted(hit.items(), key=lambda x: -x[1][0]); print(f'   walk-through: {len(P)} standing places, {len(rows)} spots touch something solid', flush=True)
    for (m, _, _), e in rows[:16]:
        print(f'     {m:9s} {e[0]:4d} touches near x {e[1][0]} y {e[1][1]} height {e[1][2]}')
