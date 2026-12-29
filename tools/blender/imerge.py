"""py imerge.py <full dir> <partial dir> <out dir> <geo,...> <set,...> : take the named geometries and rooms from a partial iexport run, everything else from the full one."""
import json, os, sys
import numpy as np
full, part, out, geos, sets = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(','), sys.argv[5].split(',')
load = lambda d: json.load(open(os.path.join(d, 'world.json'), encoding='utf-8')); A, B = load(full), load(part); assert B['names'][:len(A['names'])] == A['names'], 'material order changed'
missing = [k for k in geos if k not in B['geos']] + [k for k in sets if k not in [s['key'] for s in B['sets']]]; assert not missing, missing
fa, fb = (open(os.path.join(d, 'world.bin'), 'rb') for d in (full, part)); os.makedirs(out, exist_ok=True); w = open(os.path.join(out, 'world.bin.tmp'), 'wb'); pos = 0


def move(f, o, n):
    global pos
    f.seek(o); b = f.read(n); assert len(b) == n; w.write(b + b'\0' * (-n % 16)); o = pos; pos += n + (-n % 16); return o


def keep(b):
    global pos
    w.write(b + b'\0' * (-len(b) % 16)); o = pos; pos += len(b) + (-len(b) % 16); return o


TWO = np.array([m['two'] for m in B['mats']])


def single(f, g):
    """Older runs drew leaves as two mirrored copies inside 'o'; keep one, as part 't'."""
    if 'o' not in g['parts'] or 't' in g['parts']:
        return {}
    o, m = g['parts']['o']; f.seek(o); I = np.frombuffer(f.read(m * 4), np.uint32).reshape(-1, 3); f.seek(g['a']); a = np.frombuffer(f.read(g['n'] * 4), np.uint8)[::4]; two = TWO[a[I[:, 0]]]
    if not two.any():
        return {}
    L = I[two]; h = len(L) // 2; assert len(L) == 2 * h and (L[h:, ::-1] == L[:h]).all(); return {c: [keep(q.tobytes()), int(q.size)] for c, q in (('o', I[~two]), ('t', L[:h]))}


G = {}
for k in list(A['geos']) + [k for k in geos if k not in A['geos']]:
    f, g = (fb, B['geos'][k]) if k in geos else (fa, A['geos'][k]); n = g['n']; one = single(f, g); g = dict(g, p=move(f, g['p'], n * (8 if g['q'] else 12)), nm=move(f, g['nm'], n * 8), uv=move(f, g['uv'], n * 8), a=move(f, g['a'], n * 4), l=move(f, g['l'], n * 4), parts={**{c: [move(f, o, m * 4), m] for c, (o, m) in g['parts'].items() if c not in one}, **one}); G[k] = g
w.close(); J = dict(A, names=B['names'], mats=B['mats'], geos=G, sets=[next(s for s in B['sets'] if s['key'] == a['key']) if a['key'] in sets else a for a in A['sets']])
json.dump(J, open(os.path.join(out, 'world.json.tmp'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
fa.close(); fb.close(); [os.replace(os.path.join(out, n + '.tmp'), os.path.join(out, n)) for n in ('world.bin', 'world.json')]
print('merged', geos, sets, round(pos / 1e6, 1), 'MB', sum(m for g in G.values() for _, m in g['parts'].values()) // 3, 'tris')
