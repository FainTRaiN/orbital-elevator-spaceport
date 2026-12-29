"""py relight.py <lit dir> <new dir> <geo,... or * for all the lit run has> [but not these,...] : after a small change of shape, give the new export the light already baked for the old one. Corners that did not move match exactly; the rest take the nearest corner of the same material that faces the same way."""
import json, os, sys
import numpy as np
lit, new, geos = sys.argv[1], sys.argv[2], sys.argv[3].split(','); load = lambda d: json.load(open(os.path.join(d, 'world.json'), encoding='utf-8')); A, B = load(lit), load(new); fa = open(os.path.join(lit, 'world.bin'), 'rb'); fb = open(os.path.join(new, 'world.bin'), 'r+b'); rd = lambda f, o, m, t: (f.seek(o), np.frombuffer(f.read(m), t))[1]
geos = [k for k in B['geos'] if k in A['geos'] and k not in (sys.argv[4].split(',') if len(sys.argv) > 4 else ())] if geos == ['*'] else geos; quiet = 0; like = np.arange(256, dtype=np.uint8)
for n, o in (('HeatK', 'PaintK'),):          # split off after the bake: lit like the paint it was
    if n in B['names'] and n not in A['names']:
        like[B['names'].index(n)] = B['names'].index(o)
for k in geos:
    def part(f, g):
        n = g['n']; return rd(f, g['p'], n * 12, np.float32).reshape(-1, 3), rd(f, g['nm'], n * 8, np.int16).reshape(-1, 4)[:, :3], rd(f, g['a'], n * 4, np.uint8).reshape(-1, 4), rd(f, g['l'], n * 4, np.uint8).reshape(-1, 4)
    a, b = A['geos'][k], B['geos'][k]; Pa, Na, Ma, La = part(fa, a); Pb, Nb, Mb, _ = part(fb, b); Mb = np.column_stack([like[Mb[:, 0]], Mb[:, 1:]]); key = lambda P, N, M: np.concatenate([np.round(P * 500).astype(np.int64), np.round(N / 1200).astype(np.int64), M[:, :1].astype(np.int64)], 1).view([('', np.int64)] * 7).ravel(); ka, kb = key(Pa, Na, Ma), key(Pb, Nb, Mb); s = np.argsort(ka); j = np.searchsorted(ka[s], kb).clip(0, len(ka) - 1); same = ka[s][j] == kb; L = La[s[j]].copy(); far = 0.0
    new_ = np.where(~same)[0]
    for m in np.unique(Mb[new_, 0]):          # by cells of 3 m: what lies further away is no light for this place
        c = np.where(Ma[:, 0] == m)[0]; assert len(c), (k, B['names'][m], 'was never lit'); cell = lambda P: (lambda q: (q[:, 0] << 42) + (q[:, 1] << 21) + q[:, 2])(np.floor(P / 3).astype(np.int64) + 2**20); ca = cell(Pa[c]); c = c[np.argsort(ca, kind='stable')]; ca = np.sort(ca); i_ = new_[Mb[new_, 0] == m]; cb = cell(Pb[i_]); i_ = i_[np.argsort(cb, kind='stable')]; u, n = np.unique(cb, return_counts=True)
        for h, i in zip(u, np.split(i_, np.cumsum(n)[:-1])):
            w = np.concatenate([c[np.searchsorted(ca, h + d):np.searchsorted(ca, h + d, 'right')] for d in [(x << 42) + (y << 21) + z for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]])
            for i in np.array_split(i, len(i) // 200 + 1):
                q = ((Pa[w][None] - Pb[i][:, None])**2).sum(2) + 1e6 * (Na[w].astype(np.float32) @ Nb[i].T.astype(np.float32) < .8 * 32767**2).T if len(w) else np.full((len(i), 1), 1e6); j = q.argmin(1); q = q[np.arange(len(i)), j]; ok = q < 1e6
                if ok.any():
                    L[i[ok]] = La[w[j[ok]]]; far = max(far, float(q[ok].max())**.5)
                for p in i[~ok]:
                    q = ((Pa[c] - Pb[p])**2).sum(1); L[p] = La[c[q.argmin()]]; far = max(far, float(q.min())**.5)
    fb.seek(b['l']); fb.write(L.tobytes()); quiet += same.all()
    if not same.all():
        print(k, 'corners', len(Pb), 'moved', int((~same).sum()), 'farthest source %.2f m' % far, flush=True)
print(len(geos), 'lit,', quiet, 'of them unchanged')
