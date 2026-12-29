"""blender -b OrbitalElevator_Spaceport.blend -P iexport.py -- <out dir> [bake samples ext] [samples int] [set,... or -] [exterior meshes to bake,...] : build the walkable sets, bake light, write web data. A partial run is folded into the full one by imerge.py."""
import bpy, sys, os, json, math, time
import numpy as np
P_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P_)
import kit, imats, isets, traffic, pier, lights, env
from kit import *
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT = A_[0]; SE = int(A_[1]) if len(A_) > 1 else 48; SI = int(A_[2]) if len(A_) > 2 else 256; ONLY = A_[3].split(',') if len(A_) > 3 and A_[3] != '-' else None; PART = A_[4].split(',') if len(A_) > 4 else None
os.makedirs(OUT, exist_ok=True); T0 = time.time(); B = bpy.data.objects; sc = bpy.context.scene
say = lambda *a: print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
C3 = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])       # Blender axes -> three.js axes
NM = imats.NAMES; CLS = np.array(['ogap'.index(imats.T[n]['cls']) for n in NM]); LEAF = NM.index('ILeaf'); FLOW = NM.index('IFlow'); CARD = NM.index('ILeafC'); TWO = np.array([imats.T[n]['two'] for n in NM])


def grab(me, M=None):
    """Corner soup of a mesh: positions, normals, uv, per-face rnd and material, triangles by corner index."""
    nl = len(me.loops); nv = len(me.vertices); npz = len(me.polygons); V = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(np.float64); L = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', L); K = np.empty(npz, np.int32); me.polygons.foreach_get('loop_total', K); N = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    UV = np.zeros(nl * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', UV) if me.uv_layers.active else None; UV = UV.reshape(-1, 2); MI = np.empty(npz, np.int32); me.polygons.foreach_get('material_index', MI); lut = np.array([NM.index(imats.key(m)) if m else 0 for m in me.materials] or [0]); R = np.zeros(npz, np.float32); a = me.attributes.get('rnd'); a.data.foreach_get('value', R) if a else None
    P = V[L]
    if M is not None:
        P = P @ M[:3, :3].T + M[:3, 3]; q = np.linalg.inv(M[:3, :3]).T; N = unit(N @ q.T).astype(np.float32)
    return dict(P=P, N=N, UV=UV, K=K, MI=lut[MI], R=R)


def turn(d, mask):
    """Reverse the winding (and normals) of the masked faces."""
    if not mask.any():
        return d
    s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); n = len(d['P']); j = np.arange(n) - np.repeat(s, d['K']); i = np.where(np.repeat(mask, d['K']), np.repeat(s + d['K'] - 1, d['K']) - j, np.arange(n)); o = dict(d, P=d['P'][i], N=d['N'][i].copy(), UV=d['UV'][i]); o['N'][np.repeat(mask, d['K'])] *= -1; return o


def refine(d, Lm):
    """Split quads with an edge longer than Lm (a length, or a function of the face centre) into grids; normals and uv are interpolated."""
    s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); q = np.where((d['K'] == 4) & (CLS[d['MI']] == 0) & (d['MI'] != CARD))[0]; c = s[q][:, None] + np.arange(4); P = d['P'][c]; Lm = Lm(P.mean(1)) if callable(Lm) else Lm; e = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); nu = np.ceil(np.maximum(e[:, 0], e[:, 2]) / Lm).astype(int).clip(1, 160); nv = np.ceil(np.maximum(e[:, 1], e[:, 3]) / Lm).astype(int).clip(1, 160); big = (nu > 1) | (nv > 1)
    if not big.any():
        return d
    keep = np.ones(len(d['K']), bool); keep[q[big]] = False; kc = np.repeat(keep, d['K']); out = {k: [d[k][kc]] for k in ('P', 'N', 'UV')}; out.update({k: [d[k][keep]] for k in ('K', 'MI', 'R')}); nu, nv, q, c = nu[big], nv[big], q[big], c[big]
    for a, b in sorted(set(zip(nu.tolist(), nv.tolist()))):
        k = (nu == a) & (nv == b); cc = c[k]; u = np.linspace(0, 1, a + 1); v = np.linspace(0, 1, b + 1); I, J = np.meshgrid(np.arange(a), np.arange(b), indexing='ij'); I = I.ravel(); J = J.ravel(); U = np.stack([u[I], u[I + 1], u[I + 1], u[I]], 1); W = np.stack([v[J], v[J], v[J + 1], v[J + 1]], 1); w = np.stack([(1 - U) * (1 - W), U * (1 - W), U * W, (1 - U) * W], -1)       # cell, corner, weight
        for n in ('P', 'N', 'UV'):
            x = np.einsum('ckw,fwd->fckd', w, d[n][cc]); x = unit(x) if n == 'N' else x; out[n].append(x.reshape(-1, x.shape[-1]).astype(d[n].dtype))
        m = a * b; out['K'].append(np.full(len(cc) * m, 4, np.int32)); out['MI'].append(np.repeat(d['MI'][q[k]], m)); out['R'].append(np.repeat(d['R'][q[k]], m))
    return {k: np.concatenate(v) for k, v in out.items()}


def drop(d, mask):
    """Remove faces where mask(centroid) is true."""
    s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); cen = np.add.reduceat(d['P'], s, 0) / d['K'][:, None]; k = ~mask(cen); kc = np.repeat(k, d['K']); return {n: (d[n][kc] if n in ('P', 'N', 'UV') else d[n][k]) for n in d}


def tri(d):
    """Fan triangulation by corner index, with per-triangle material."""
    s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); out, mi = [], []
    for k in np.unique(d['K']):
        q = np.where(d['K'] == k)[0]
        for j in range(1, k - 1):
            out.append(np.stack([s[q], s[q] + j, s[q] + j + 1], 1)); mi.append(d['MI'][q])
    return np.concatenate(out), np.concatenate(mi)


def mesh_of(name, ds, only=None, smooth=False):
    """One Blender mesh from several corner soups (already in world BU)."""
    P, K, MI, sel = [], [], [], []
    for d in ds:
        k = np.ones(len(d['K']), bool) if only is None else only(d); kc = np.repeat(k, d['K']); P.append(d['P'][kc]); K.append(d['K'][k]); MI.append(d['MI'][k]); sel.append(np.where(kc)[0])
    P = np.concatenate(P).astype(np.float32); K = np.concatenate(K); MI = np.concatenate(MI)
    if len(K) == 0:
        return None, sel
    me = bpy.data.meshes.new(name); n = len(P); me.vertices.add(n); me.vertices.foreach_set('co', P.ravel()); me.loops.add(n); me.loops.foreach_set('vertex_index', np.arange(n, dtype=np.int32)); me.polygons.add(len(K)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(K)[:-1]]).astype(np.int32)); me.polygons.foreach_set('material_index', MI.astype(np.int32)); me.update(calc_edges=True); [me.materials.append(kit_mat(n_)) for n_ in NM]; o = bpy.data.objects.new(name, me); COL.objects.link(o)
    if smooth:
        N = np.concatenate([d['N'][s] for d, s in zip(ds, sel)]); me.normals_split_custom_set(N.astype(float).tolist())
    return o, sel


def kit_mat(n):
    import mats
    return mats.get(n)


# ------------------------------------------------------------------ build
sc.frame_set(120); bpy.context.view_layer.update()
ORI = np.load(os.path.join(P_, 'orient.npz')); outer = lambda me: (lambda d: turn(d, np.concatenate([ORI[me.name], np.zeros(len(d['K']) - len(ORI[me.name]), bool)])) if me.name in ORI.files else d)(grab(me)); FOL = NM.index('Foliage')


def crowns(o):
    """Centre and radius (world BU) of the icosphere trees in a mesh, with the faces of each."""
    d = grab(o.data, np.array(o.matrix_world)); f = np.where(d['MI'] == FOL)[0].reshape(-1, 80); s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); P = d['P'][(s[f][:, :, None] + np.arange(3)).reshape(len(f), -1)]; c = P.mean(1); return np.column_stack([c, np.linalg.norm(P - c[:, None], axis=2).mean(1)]), f


def islands(P, K):
    """Connected piece of every face, corners welded by position."""
    s = np.concatenate([[0], np.cumsum(K)[:-1]]); _, v = np.unique(np.round(P * 400).astype(np.int64), axis=0, return_inverse=True); v = v.ravel(); lab = np.arange(v.max() + 1)
    while True:
        m = np.minimum.reduceat(lab[v], s); new = lab.copy(); np.minimum.at(new, v, np.repeat(m, K))
        while not (new[new] == new).all():
            new = new[new]
        if (new == lab).all():
            return np.unique(lab[v[s]], return_inverse=True)[1].ravel()
        lab = new


def parked(o):
    """The shuttle that stands inside the hangar: raised on its gear, engines cold, wing lights dimmed. Its only HullD are the engine bells, thin sheets that people see from both sides."""
    from mathutils.bvhtree import BVHTree
    d = outer(o.data); d = dict(d, P=d['P'] + [0, 0, isets.LIFT * .1], MI=np.select([d['MI'] == NM.index(a) for a in ('LIon', 'HullD', 'PaintK', 'LGreen', 'LRed')], [NM.index(a) for a in ('IDark', 'Nozzle', 'HeatK', 'LensG', 'LensR')], d['MI'])); W = np.linalg.inv(isets.BAY()) @ np.array(o.matrix_world); s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); isets.CRAFT = BVHTree.FromPolygons((d['P'] @ W[:3, :3].T + W[:3, 3]).tolist(), [tuple(range(a, a + k)) for a, k in zip(s.tolist(), d['K'].tolist())])
    k = np.isin(d['MI'], [NM.index('Nozzle'), NM.index('Mech')]); kc = np.repeat(k, d['K']); b = turn({n: d[n][kc if n in ('P', 'N', 'UV') else k] for n in d}, np.ones(k.sum(), bool)); return refine({n: np.concatenate([d[n], b[n]]) for n in d}, .16)


CRAFT_D = parked(B['BAY_10_Craft'])
isets.BLOBS, BF = crowns(B['HUB_DomeInside']); say('far trees', len(BF), 'radius', isets.BLOBS[:, 3].min().round(2), isets.BLOBS[:, 3].max().round(2))
NEAR = {}


def survey(name, kind, seed):
    """Houses, trees and lamps of one ring sector as its generator placed them, each with the faces it owns; the ones near the deck are rebuilt in its set."""
    import ring
    blocks, trees = [], []; b0, t0 = ring.bldgs, ring.blobs; M = np.linalg.inv(isets.DECK()) @ np.array(B[name].matrix_local); count = lambda mb: sum(len(k) for k in mb.K)

    def bldgs(mb, u, z, w, d, h, side='WinCity', roof='HullG', base=0.0, setback=True):
        f, n = count(mb), len(u); lv = np.broadcast_to(base, (n,)); kind_ = 'tower' if setback else 'top' if np.ndim(base) else 'terrace'
        for i in range(n):
            A = np.eye(4); A[:3, :3] = ring.frame_at(u[i])[0]; A[:3, 3] = ring.put(u[i:i + 1], z[i:i + 1], lv[i])[0]; F = M @ A; F[:3, :3] /= 10; blocks.append(dict(F=F, size=(w[i] * 10, d[i] * 10, h[i] * 10), base=lv[i] * 10, kind=kind_, at=(u[i], z[i]), faces=np.concatenate([np.arange(5) + f + 5 * i, np.arange(5) + f + 5 * (n + i)])))
        return b0(mb, u, z, w, d, h, side, roof, base, setback)

    def blobs(mb, C, R, *a, **k):
        f = count(mb); trees.extend((c, q, f + 20 * i) for i, (c, q) in enumerate(zip(C, np.broadcast_to(R, len(C))))); t0(mb, C, R, *a, **k)
    ring.bldgs, ring.blobs = bldgs, blobs; mb, gm = MB(seed), MB(seed + 1); ring.shell(mb); ring.glazing(mb, gm); ring.valley(mb, kind); ring.bldgs, ring.blobs = b0, t0; assert count(mb) == len(B[name].data.polygons), name
    near, gone = [], set()
    for b in blocks:
        x, y = abs(b['F'][0, 3]), abs(b['F'][1, 3]); q = math.hypot(max(x - b['size'][0] / 2, 0), max(y - b['size'][1] / 2, 0)); b['topped'] = b['kind'] == 'tower' and any(o['kind'] == 'top' and o['at'] == b['at'] for o in blocks)
        if math.hypot(x, y) < 155:
            near.append(b)
            if q < 41 or (q < 56 and b['base'] + b['size'][2] > 30):         # would stand in the deck, or right in front of its rail
                gone.add(b['at'])
    pos = lambda c: (M @ np.append(c, 1))[:3]; tr = [(pos(c), q * 10, c, f) for c, q, f in trees]; tr = [t for t in tr if math.hypot(*t[0][:2]) < 155]; g = np.linspace(-ring.HA, ring.HA, 27)[:-1]; per = np.sin((g + ring.HA) / (2 * ring.HA) * TAU + 1.0); lamps = [p for z0 in (3.35, -3.35) for p in map(pos, ring.put(g, z0 + .35 * per, .32)) if math.hypot(*p[:2]) < 155]
    NEAR[name] = dict(faces=np.concatenate([b['faces'] for b in near]), crowns=[(f, c) for _, _, c, f in tr]); C = isets.CITY = isets.CITY or dict(blocks=[], trees=[], lamps=[], stream=stream); C['blocks'] += [b for b in near if b['at'] not in gone]; C['trees'] += [(*p, q) for p, q, _, _ in tr]; C['lamps'] += lamps; say(name, 'near houses', len(near), 'removed', len(gone), 'trees', len(tr))


def stream(y):
    """Centre and half width of the water below the deck, metres along the arc."""
    import ring
    u = y / 1350 + np.where(y > 0, -ring.HA, ring.HA); return 10 * np.sin((u + ring.HA) / (2 * ring.HA) * TAU), 5.5 + np.where(y > 0, 0, 21 * np.exp(-(u / (ring.HA * .45))**4))


PIECE = {}; SMALL = 2.0          # BU: a house, a tree or a lamp reaches no further from its middle


def pieces(o):
    """Connected piece of every face of a mesh, with the centre and reach of each piece (its own BU)."""
    if o.name not in PIECE:
        d = outer(o.data); isl = islands(d['P'], d['K']); c = np.add.reduceat(d['P'], np.concatenate([[0], np.cumsum(d['K'])[:-1]]), 0) / d['K'][:, None]; m = np.stack([np.bincount(isl, c[:, i]) / np.bincount(isl) for i in range(3)], 1); q = np.zeros(len(m)); np.maximum.at(q, isl, np.linalg.norm(c - m[isl], axis=1)); PIECE[o.name] = isl, m, q
    return PIECE[o.name]


def lots(o):
    """The 26 building plots under the glass dome: number of the house every face belongs to (or -1), frame of each plot in garden metres, height of each roof."""
    import hub
    d = outer(o.data); isl, m, q = pieces(o); a = np.arctan2(m[:, 1], m[:, 0]); i = np.round((a - .06) * 26 / TAU); t = a - i * TAU / 26 - .06; r = np.hypot(m[:, 0], m[:, 1]); i = i.astype(int) % 26; R = lambda i: np.where(i % 2, 23.2, 18.9); on = (q < SMALL) & (m[:, 2] < hub.ZD + 3.6) & (np.abs(r * np.cos(t) - R(i)) < 1.05) & (np.abs(r * np.sin(t)) < 1.1); house = np.where(on, i, -1)[isl]; house[~np.isin(d['MI'], [NM.index(k) for k in ('HullW', 'WinCity', 'Ground')])] = -1; house[(d['MI'] == NM.index('HullW')) & (m[isl][:, 2] > hub.ZD + 2.6)] = -1          # those are struts of the dome
    solid = np.bincount(isl)[isl] >= 9; z = np.maximum.reduceat(d['P'][:, 2], np.concatenate([[0], np.cumsum(d['K'])[:-1]])); inv = np.linalg.inv(isets.GREEN()); H = []
    for k in range(26):
        F = inv @ rotz(k * TAU / 26 + .06) @ trans(float(R(np.array(k))), 0, 0); F[:3, :3] /= 10; H.append((F, float(z[(house == k) & solid & (d['MI'] == NM.index('HullW'))].max() * 10 - isets.GREEN()[2, 3] * 10)))
    return house, H


if ONLY is None or 'garden' in ONLY:
    LOT, isets.HOUSES = lots(B['HUB_DomeInside']); a = np.arange(72) * TAU / 72; isets.LAMPS = [tuple((np.linalg.inv(isets.GREEN()) @ np.array([q * math.cos(t), q * math.sin(t), 0, 1]))[:2]) for q in (19.0, 23.2) for t in a]; say('garden roofs', [round(h, 1) for _, h in isets.HOUSES])
if ONLY is None or 'ringcity' in ONLY:
    survey('RING_Sector_01', 'city', 125); survey('RING_Sector_24', 'lake', 130)
SETS = [f() for f in isets.ALL if ONLY is None or f.__name__ in ONLY or f.__name__.split('_')[0] in ONLY]; say('sets', [(S.key, sum(len(x) for x in S.mb.K)) for S in SETS])


def fall(p):
    """Points (station metres) that would stand between the terminal's glass floor and the Earth."""
    a = np.arctan2(p[:, 1], p[:, 0]) + math.radians(35.625); q = np.hypot(p[:, 0], p[:, 1]); dz = -254.5 - p[:, 2]; return (np.abs(q * np.sin(a)) < 60 + .2 * dz) & (np.cos(a) > 0) & (dz > 9) & (dz < 900) & (q > 252 - .135 * dz)


LAT = {}


def under(S):
    """Opens the lattice below the glass floor and finishes every cut end: collars, a ring beam, two hoop heads."""
    import tether
    mb = S.mb; inv = np.linalg.inv(S.M); z = np.linspace(-156, -16, 1500); r = tether.rf(z); w = np.concatenate([[0], np.cumsum(.5 * (1 / r[1:] + 1 / r[:-1]) * np.diff(z))]) * .56; w = w - w[-1]; N = 16; dn = math.pi / N; K = int(-w[0] / dn); ws = np.linspace(w[0], 0, 8 * K + 1); w2 = np.linspace(w[0], 0, 5 * K + 1); loc = lambda P: (P @ inv[:3, :3].T + inv[:3, 3])
    for i in (0, 6, 7):
        o = B[f'ROOT_Lattice_{i}']; d = outer(o.data); W = np.array(o.matrix_world); s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); cen = np.add.reduceat(d['P'], s, 0) / d['K'][:, None]; gone = np.zeros(len(cen), bool)
        for mat, q, lines in (('Grown', ws, [(j * TAU / N, e, 0) for j in range(2) for e in (1, -1)]), ('Titan', w2, [((j + .5) * TAU / 48, e, 1) for j in range(6) for e in (1, -1)])):
            zs = np.interp(q, w, z); rs = tether.rf(zs); rs = rs - .9 - .012 * rs if lines[0][2] else rs; f = np.where(d['MI'] == NM.index(mat))[0]; mids, mask = [], []
            for a0, e, thin in lines:
                a = a0 + e * q; C = np.stack([rs * np.cos(a), rs * np.sin(a), zs], 1); m = (C[1:] + C[:-1]) / 2; k = fall((m @ W[:3, :3].T + W[:3, 3]) * 10); mids.append(m); mask.append(k); Cw = loc(C @ W[:3, :3].T + W[:3, 3]); T = unit(np.gradient(Cw, axis=0)); R = (.075 + .0042 * rs if thin else (.17 + .0255 * rs) * (1 + .75 * np.exp(-(np.abs(((q / dn) + .5) % 1.0 - .5) / .17)**2))) * 10
                for j in np.where(k[1:] != k[:-1])[0] + 1:
                    u = T[j] * (1 if k[j - 1] else -1); h = float(R[j]); p = Cw[j]; mb.cyls([p - u * h * .30], [p + u * h * 1.5], h * 1.16, 'IShell', seg=28, rnd=.5); mb.cyls([p + u * h * .55], [p + u * h * .72], h * 1.20, 'IGold' if thin else 'ILitC', seg=28); mb.cyls([p - u * h * .55], [p - u * h * .28], h * .80, 'IGold', seg=24)
            M_ = np.concatenate(mids); g = np.concatenate(mask); near = np.array([np.argmin(((M_ - c)**2).sum(1)) for c in cen[f]]); gone[f] = g[near]
        rest = ~np.isin(d['MI'], [NM.index('Grown'), NM.index('Titan')]); gone[rest] = fall((cen[rest] @ W[:3, :3].T + W[:3, 3]) * 10); LAT[o.name] = gone
    mb.push(isets.polar(200.0)); rb = float(tether.rf(-26.4)) * 10; h0 = -9.0; b = math.radians(15); mb.lathe([(rb - 3.6, h0 - 1.6), (rb + 3.0, h0 - 1.6), (rb + 3.6, h0 - 1.0), (rb + 3.6, h0 + 1.0), (rb + 3.0, h0 + 1.6), (rb - 3.6, h0 + 1.6), (rb - 4.2, h0 + 1.0), (rb - 4.2, h0 - 1.0), (rb - 3.6, h0 - 1.6)], 'IShell', 60, -b, b, .5); mb.lathe([(rb - 4.24, h0 + .22), (rb - 4.24, h0 - .22)], 'ILitC', 60, -b, b)
    R = float(tether.rf(-37)) * 10; zc = -370 + 254.5; ra, rb = R - 18, R + 13
    for deg_ in (-15.1 + 35.625, -53.1 + 35.625):
        a = math.radians(deg_); c, q = math.cos(a), math.sin(a); rm = (ra + rb) / 2; X = rotz(a)[None, :3, :3]; mb.boxes([[rm * c, rm * q, zc]], (rb - ra + 7, 10.4, 30), 'IShell', X, ch=1.4, rnd=.5); mb.boxes([[rm * c, rm * q, zc]], (rb - ra + 7.5, .9, 30.5), 'ILitC', X); mb.boxes([[rm * c, rm * q, zc]], (rb - ra - 6, 11.4, 20), 'IGold', X, ch=.6)
    mb.pop()


[under(S) for S in SETS if S.key == 'terminal']
bpy.context.view_layer.update(); rotor = B['RING_ROTOR']; RM = np.array(rotor.matrix_world); WM = lambda o: np.array(o.matrix_world)
for S in SETS:
    S.W = RM @ S.M if S.parent == 'rotor' else S.M
skip = {'GALLERY_Interior'} | ({'GALLERY_Glass'} if any(S.key == 'gallery' for S in SETS) else set())
soup = {}                       # set key -> opaque soup in local metres
for S in SETS:
    me = S.mb.mesh('W_' + S.key, 38); d = grab(me)
    if S.key == 'gallery':
        inv = np.linalg.inv(S.M); G = [grab(B[n].data, inv) for n in ('GALLERY_Interior', 'GALLERY_Glass')]; d = {k: np.concatenate([d[k]] + [g[k] for g in G]) for k in d}
    if S.gl.V:
        g = grab(S.gl.mesh('WG_' + S.key, 60)); d = {k: np.concatenate([d[k], g[k]]) for k in d}
    for idx in (LEAF, FLOW, CARD):           # foliage shades with the direction stored in its uv
        f = np.repeat(d['MI'] == idx, d['K']); t, p = d['UV'][f, 0], d['UV'][f, 1]; d['N'][f] = np.stack([np.cos(t) * np.sin(p), np.sin(t) * np.sin(p), np.cos(p)], 1)
    d = refine(d, {'gallery': 1.6, 'ring': lambda c: np.where(np.hypot(c[:, 0], c[:, 1]) < 40, 1.35, 4.5)}.get(S.key, 1.35)); soup[S.key] = d; say(S.key, 'corners', len(d['P']), 'faces', len(d['K']))
# the travel pod is its own little set
pm, pg = MB(790), MB(791); isets.pod(pm, pg); pd = grab(pm.mesh('W_pod', 38)); g = grab(pg.mesh('WG_pod', 60)); pd = refine({k: np.concatenate([pd[k], g[k]]) for k in pd}, .8)

# ------------------------------------------------------------------ exterior, with openings cut for the sets
root = B['PORT_ROOT']; ext = [o for o in B if o.type == 'MESH' and any(c.name in ('10_TETHER', '20_HUB', '25_CROWN', '30_RING', '40_PIERS', '50_RAILS', '60_SHIPS', '70_TRAFFIC_FX') for c in o.users_collection) and o.name not in skip]
uniq, nodes, have = {}, [], {S.key: S for S in SETS}; CUTS = dict(ROOT_Terminal='terminal', HUB_DomeInside='garden', HUB_Bay_10='hangar', RING_Sector_01='ring', RING_Sector_24='ring', CROWN_Cage='core', ROOT_Hoops='terminal', ROOT_Lattice_0='terminal', ROOT_Lattice_6='terminal', ROOT_Lattice_7='terminal', BAY_10_Craft='hangar')


def cutter(o):
    n = o.name
    if n == 'ROOT_Terminal' and 'terminal' in have:
        def f(c):
            az = lambda p: (np.degrees(np.arctan2(p[:, 1], p[:, 0])) + 35.625 + 180) % 360 - 180; r = np.hypot(c[:, 0], c[:, 1]); d = outer(o.data); isl = islands(d['P'], d['K']); n_ = np.bincount(isl); m = np.stack([np.bincount(isl, c[:, i]) / n_ for i in range(3)], 1); strut = (d['MI'] == NM.index('Grown')) & ((np.abs(az(m)) < 14.5) & (m[:, 2] > -31) & (m[:, 2] < -20))[isl]; return strut | ((np.abs(az(c)) < 13.1) & (r > 14.7) & (r < 26.2) & (c[:, 2] > -27.1) & (c[:, 2] < -21.0))
        return f
    if n in LAT:                      # a clear fall to the Earth under the glass floor
        return lambda c: LAT[n]
    if n == 'ROOT_Hoops' and 'terminal' in have:
        return lambda c: (lambda a: (a > -52.6) & (a < -15.6) & (c[:, 2] > -39) & (c[:, 2] < -35))(np.degrees(np.arctan2(c[:, 1], c[:, 0])))
    if n == 'BAY_10_Craft' and 'hangar' in have:
        return lambda c: np.zeros(len(c), bool)
    if n == 'HUB_DomeInside' and 'garden' in have:      # the ground opens for the room; a tree, lamp or house goes or stays as a whole, and goes from as far as the room brings its own
        inv = np.linalg.inv(have['garden'].M); inside = lambda c, r: (lambda p: (np.hypot(p[:, 0], p[:, 1] - 8) < r) & (p[:, 2] > -25) & (p[:, 2] < 45))(c @ inv[:3, :3].T + inv[:3, 3])

        def f(c):
            mi = outer(o.data)['MI']; isl, m, q = pieces(o); small = q[isl] < SMALL; return np.where(small, inside(m, 52)[isl], inside(c, 52)) | (mi == FOL) & inside(m, isets.BARE)[isl] | small & (mi == NM.index('LWarm')) & inside(m, 120)[isl] | np.isin(LOT, [i for i, (F, _) in enumerate(isets.HOUSES) if math.hypot(F[0, 3], F[1, 3] - 8) < 170])
        return f
    if n == 'CROWN_Cage' and 'core' in have:            # axle and counterweight would hide the core from the deck below it, and the two hoops would run through that deck
        return lambda c: (lambda r, z: (r < 1.6) & (z > 71.3) & (z < 84) | (r < 3.86) & (z > 71.05) & (z < 73))(np.hypot(c[:, 0], c[:, 1]), c[:, 2])
    if n == 'HUB_Bay_10' and 'hangar' in have:          # with the raised sill, for which the room lays a flush threshold
        sill = outer(o.data)['MI'] == NM.index('HullW'); return lambda c: (c[:, 0] < 39.3) & (np.abs(c[:, 1]) < 5.9) & (c[:, 2] > 9.0) & (c[:, 2] < 15.0) | sill & (c[:, 0] > 39.0) & (c[:, 0] < 40.4) & (np.abs(c[:, 1]) < 6.6) & (c[:, 2] > 8.85) & (c[:, 2] < 9.45)
    if n in ('RING_Sector_01', 'RING_Sector_24') and 'ring' in have:
        q = np.array(o.matrix_local); mi = outer(o.data)['MI']; k = np.zeros(len(mi), bool); k[NEAR[n]['faces']] = True; mast = np.isin(mi, [NM.index('Titan'), NM.index('LRed')])
        return lambda c: k | (lambda p, r: (np.hypot(p[:, 1], p[:, 2]) < 5.3) & (r < 134.55) & (mast | (r > 126.9) & (mi != FOL)))(c @ q[:3, :3].T + q[:3, 3], np.hypot(*(c @ q[:3, :3].T + q[:3, 3])[:, :2].T))
    return None


plain = {o.data.name for o in ext if cutter(o) is None}
BACK = {}


def from_valley(d):
    """Faces of a ring sector that show their back to the people inside it: water, paths, rail and lamps are single sheets."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    import ring
    s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); b = BVHTree.FromPolygons(d['P'].tolist(), [tuple(range(a, a + k)) for a, k in zip(s.tolist(), d['K'].tolist())]); r = np.random.default_rng(6); vote = np.zeros(len(d['K'])); k = np.arange(4000) + .5; ph = np.arccos(1 - k / 2000); th = k * TAU / ((1 + 5**.5) / 2); D = [Vector(v) for v in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist()]
    for _ in range(48):
        o = Vector(ring.put(np.array([r.uniform(-ring.HA, ring.HA)]), np.array([r.uniform(-3.8, 3.8)]), r.uniform(1.9, 6.0))[0].tolist())
        for v in D:
            _, n, j, _ = b.ray_cast(o, v)
            if j is not None:
                vote[j] += 1 if n.dot(v) > 0 else -1
    return vote > 0


def dressed(o):
    """Outward-wound soup of an exterior mesh; the ring's glazing bars become shadowless."""
    d = outer(o.data); k = o.data.name
    if k.startswith('RING_Sector'):
        if k not in BACK:
            BACK[k] = from_valley(d); say(k, 'turned', {NM[i]: int(n) for i, n in enumerate(np.bincount(d['MI'][BACK[k]], minlength=len(NM))) if n})
        d = turn(d, BACK[k])
        s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); c = np.add.reduceat(d['P'], s, 0) / d['K'][:, None]; d = dict(d, MI=np.where((d['MI'] == NM.index('HullG')) & (np.hypot(c[:, 0], c[:, 1]) < 126.8), NM.index('HullT'), d['MI']))
    return d


for o in ext:
    f = cutter(o); k = o.data.name; par = o.parent if o.parent and o.parent.name != 'PORT_ROOT' else None; nd = dict(name=o.name, geo=k, parent=par.name if par else None, M=np.array(o.matrix_parent_inverse @ o.matrix_basis) if par else WM(o), show=None, hide=None)
    if f is None:
        uniq.setdefault(k, dict(d=None, rep=o)); uniq[k]['rep'] = o if uniq[k]['d'] is None else uniq[k]['rep']
        if uniq[k]['d'] is None:
            uniq[k]['d'] = dressed(o)
        nodes.append(nd); continue
    d = dressed(o); s = np.concatenate([[0], np.cumsum(d['K'])[:-1]]); kc = o.name + '_cut'; gone = f(np.add.reduceat(d['P'], s, 0) / d['K'][:, None]); e = d         # whole while its room is closed, opened while you are in it
    if o.name == 'HUB_DomeInside':
        c = (np.column_stack([isets.BLOBS[:, :3], np.ones(len(BF))]) @ np.linalg.inv(have['garden'].M).T)[:, :3]; q = np.hypot(c[:, 0], c[:, 1] - 8); P = d['P'].copy(); R = d['R'].copy(); L_ = np.linalg.inv(np.array(o.matrix_world))
        for i in np.where((q > 51) & (q < 165))[0]:          # dark hearts inside the leaf crowns
            j = (s[BF[i]][:, None] + np.arange(3)).ravel(); m = L_[:3, :3] @ isets.BLOBS[i, :3] + L_[:3, 3]; P[j] = m + (P[j] - m) * .66 + [0, 0, .08 * isets.BLOBS[i, 3]]; R[BF[i]] = .04
        # ground that straddles the edge of the room is cut along it
        G = np.linalg.inv(have['garden'].M); away = lambda P: np.hypot(*((P @ G[:3, :3].T + G[:3, 3])[:, :2] - [0, 8]).T); t = away(d['P']); edge = np.isin(d['MI'], [NM.index(k) for k in ('Ground', 'Water', 'Path')]) & (d['K'] == 4) & (pieces(o)[2][pieces(o)[0]] >= SMALL) & (np.minimum.reduceat(t, s) < 52) & (np.maximum.reduceat(t, s) > 52); kc_ = np.repeat(edge, d['K'])
        rim = drop(refine({n: d[n][kc_ if n in ('P', 'N', 'UV') else edge] for n in d}, .11), lambda c: away(c) < 52); gone = gone | edge; e = dict(d, P=P, R=R)
    if o.name in NEAR:                # seen from the deck: rooms behind the far windows, dark hearts for the leaf crowns
        P = d['P'].copy(); R = d['R'].copy()
        for f, c in NEAR[o.name]['crowns']:
            j = (s[f:f + 20][:, None] + np.arange(3)).ravel(); P[j] = c + (P[j] - c) * .74; R[f:f + 20] = .04
        UV = d['UV'].copy(); UV[np.repeat(d['MI'] == NM.index('Win'), d['K']) & (d['P'][:, 2] > 0), 1] *= -1          # one wall is laid out downwards; its rooms must stand upright
        e = dict(d, P=P, R=R, UV=UV, MI=np.select([d['MI'] == NM.index(a) for a in ('WinCity', 'Win')], [NM.index('WinCityR'), NM.index('WinR')], d['MI']))
    if o.name == 'BAY_10_Craft':
        e = CRAFT_D; gone = np.zeros(len(e['K']), bool)
    e = drop(e, lambda _: gone); e = {n: np.concatenate([e[n], rim[n]]) for n in e} if o.name == 'HUB_DomeInside' else e; uniq[kc] = dict(d=e, rep=o); nodes.append(dict(nd, geo=kc, name=kc, show=CUTS[o.name])); nodes.append(dict(nd, hide=CUTS[o.name]))
    if k not in plain and k not in uniq:
        uniq[k] = dict(d=d, rep=o, src=kc, kept=~gone)
say('exterior meshes', len(uniq), 'nodes', len(nodes), 'corners', sum(len(u['d']['P']) for u in uniq.values()))
lanes = {n: dict(zip(('p', 'len'), (lambda X, L: ((X * 10 @ C3[:3, :3].T).round(2).tolist(), float(L * 10)))(*traffic.catmull(P, 60)))) for n, P in traffic.LANES.items()}

# ------------------------------------------------------------------ bake
if SE or SI:
    COL = bpy.data.collections.new('BAKE'); keep = [o for o in B if o.type == 'LIGHT' and o.name not in ('SUN_Earth',) and not o.name.startswith('GALLERY_Down')]
    for o in keep:
        try:
            o.light_linking.receiver_collection = None
        except Exception:
            pass
    full = {k: u for k, u in uniq.items() if 'src' in u}; baked = {k: u for k, u in uniq.items() if 'src' not in u}; reps = {u['rep'].name for u in uniq.values()}; dele = [o for o in B if o.type in ('MESH', 'POINTCLOUD') and (o.name in reps or o.name in skip or o.name.startswith('ENV_') or o.name in ('PIER_E',))]
    WMr = {k: WM(u['rep']) for k, u in baked.items()}; pe = grab(B['PIER_E'].data, WM(B['PIER_E'])) if 'lounge' in have else None
    for S in SETS:
        for loc, aim, sx, sy, E, col in S.lights:
            l = bpy.data.lights.new('WL', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx * .1; l.size_y = sy * .1; l.energy = E; l.color = col; o = bpy.data.objects.new('WL_' + S.key, l); COL.objects.link(o); p = (S.W @ np.array([*loc, 1]))[:3]; q = (S.W @ np.array([*aim, 1]))[:3]
            from mathutils import Vector
            o.location = p.tolist(); o.rotation_euler = Vector((p - q).tolist()).to_track_quat('Z', 'Y').to_euler(); o.visible_camera = False
    sc.collection.children.link(COL); wd = {k: dict(u['d'], P=u['d']['P'] @ WMr[k][:3, :3].T + WMr[k][:3, 3]) for k, u in baked.items()}
    if pe is not None:                       # the pier shell must let daylight into the lounge
        iv = np.linalg.inv(have['lounge'].M); inside = lambda c: (lambda p: (np.abs(p[:, 0]) < 29.5) & (p[:, 1] > -64) & (p[:, 1] < 68) & (p[:, 2] > -3) & (p[:, 2] < 19.5))(c @ iv[:3, :3].T + iv[:3, 3])
        if uniq['PIER_Liner']['rep'].name == 'PIER_E':
            uniq['PIER_Liner']['rep'] = B['PIER_B']; WMr['PIER_Liner'] = WM(B['PIER_B']); wd['PIER_Liner'] = dict(uniq['PIER_Liner']['d'], P=uniq['PIER_Liner']['d']['P'] @ WMr['PIER_Liner'][:3, :3].T + WMr['PIER_Liner'][:3, 3]); dele.append(B['PIER_B'])
        mesh_of('BK_PierE', [drop(pe, inside)])
    for o in set(dele):
        bpy.data.objects.remove(o)
    op = lambda d: (CLS[d['MI']] == 0) & (np.array([imats.T[n]['t'] for n in NM])[d['MI']] != imats.LIT); no = lambda d: ~op(d)
    ek = [k for k in wd if PART is None or k in PART]; eo, esel = mesh_of('BK_Ext', [wd[k] for k in ek], op); mesh_of('BK_ExtLit', list(wd.values()), no); mesh_of('BK_ExtRest', [wd[k] for k in wd if k not in ek], op) if PART else None
    sk = list(soup); sw = [dict(soup[k], P=soup[k]['P'] @ have[k].W[:3, :3].T + have[k].W[:3, 3], N=unit(soup[k]['N'] @ have[k].W[:3, :3].T)) for k in sk]; so, ssel = mesh_of('BK_Set', sw, op, True); mesh_of('BK_SetLit', sw, no)
    imats.bake_nodes(True); say('bake scene ready')
    c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.use_denoising = False; c.max_bounces = 5; c.diffuse_bounces = 4; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 3.0; c.sample_clamp_direct = 0.0; c.use_light_tree = True; c.use_adaptive_sampling = False; bk = sc.render.bake; bk.target = 'VERTEX_COLORS'; bk.use_pass_color = False; bk.margin = 0; bk.use_selected_to_active = False; bk.use_clear = True
    sun = B['SUN_Key']; sun.data.energy = 8.2

    def bake(o, spp, direct, indirect):
        me = o.data; a = me.color_attributes.get('b') or me.color_attributes.new('b', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = a; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; c.samples = spp; bk.use_pass_direct = direct; bk.use_pass_indirect = indirect
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={k for k, v in (('DIRECT', direct), ('INDIRECT', indirect)) if v}, target='VERTEX_COLORS'); x = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', x); return x.reshape(-1, 4)[:, :3].copy()
    lit = [o for o in B if o.type == 'LIGHT']; sun.hide_render = True; le = bake(eo, SE, True, True); say('exterior practicals', le.mean(0)); li = bake(so, SI, True, True); say('interior practicals', li.mean(0))
    imats.bake_nodes(False)
    for o in lit:
        o.hide_render = True
    sun.hide_render = False; le += bake(eo, max(16, SE // 2), False, True); li += bake(so, max(32, SI // 2), False, True); say('sun bounce done', le.mean(0), li.mean(0)); p = 0
    for k, s in zip(ek, esel):
        L = np.zeros((len(uniq[k]['d']['P']), 3), np.float32); L[s] = le[p:p + len(s)]; p += len(s); uniq[k]['d']['L'] = L
    for k, u in full.items():               # the uncut twin borrows its light; what the cut removed takes the mean of its material
        if 'L' not in uniq[u['src']]['d']:
            continue
        d = u['d']; kc = np.repeat(u['kept'], d['K']); L = np.zeros((len(d['P']), 3), np.float32); L[kc] = uniq[u['src']]['d']['L'][:kc.sum()]; mi = np.repeat(d['MI'], d['K'])
        for m in np.unique(mi[~kc]):
            a = kc & (mi == m); L[~kc & (mi == m)] = L[a].mean(0) if a.any() else L[kc].mean(0)
        d['L'] = L
    p = 0
    for k, s in zip(sk, ssel):
        L = np.zeros((len(soup[k]['P']), 3), np.float32); L[s] = li[p:p + len(s)]; p += len(s); soup[k]['L'] = L

# ------------------------------------------------------------------ write
buf = []; pos = 0; geos = {}


def put_(a):
    global pos
    b = np.ascontiguousarray(a).tobytes(); pad = (-len(b)) % 16; o = pos; buf.append(b + b'\0' * pad); pos += len(b) + pad; return o


def smooth_light(P, N, L, T_, it):
    """Weld light across coincident, equally oriented corners, then relax it along edges."""
    k = np.concatenate([np.round(P * 400).astype(np.int64), np.round(N * 6).astype(np.int64)], 1); h = (k * np.array([73856093, 19349663, 83492791, 2654435761, 97531, 7919])).sum(1); _, g = np.unique(h, return_inverse=True); n = g.max() + 1; cnt = np.bincount(g, minlength=n); X = np.stack([np.bincount(g, L[:, i], n) for i in range(3)], 1) / cnt[:, None]; e = np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]); a, b = g[e[:, 0]], g[e[:, 1]]; w = np.bincount(np.concatenate([a, b]), minlength=n)
    for _ in range(it):
        S_ = np.stack([np.bincount(np.concatenate([a, b]), np.concatenate([X[b, i], X[a, i]]), n) for i in range(3)], 1) / np.maximum(w, 1)[:, None]; X = np.where(w[:, None] > 0, .5 * X + .5 * S_, X)
    return X[g]


def write(name, d, scale, quant, it, idle=None):
    """scale: local units -> metres. Parts: opaque, glass, additive, plume, two-sided leaves, and leaves too far (idle) to throw a shadow."""
    T_, mi = tri(d); P = d['P'] * scale; N = unit(d['N'].astype(float)); L = d.get('L'); L = np.full((len(P), 3), .5, np.float32) if L is None else smooth_light(P, N, L, T_, it); P = P @ C3[:3, :3].T; N = N @ C3[:3, :3].T; lo, hi = P.min(0), P.max(0); ex = float(max((hi - lo).max(), 1e-6)); fm = np.repeat(d['MI'], d['K']); fr = np.repeat(d['R'], d['K']); m = np.maximum(L.max(1), 1e-5); ee = np.ceil(np.log2(m) * 4) / 4; e8 = np.clip(np.round((ee + 12) * 8), 0, 255); q = np.clip(np.round(L / (2.0**(e8 / 8 - 12))[:, None] * 255), 0, 255)
    pq = np.round((P - lo) / ex * 65535).astype(np.uint16) if quant else P.astype(np.float32); nq = np.round(np.clip(N, -1, 1) * 32767).astype(np.int16); uq = d['UV'].astype(np.float32); co = (np.arange(len(fm)) - np.repeat(np.concatenate([[0], np.cumsum(d['K'])[:-1]]), d['K'])) * (fm == CARD); at = np.stack([fm, np.round(fr * 255), 255 * ((co == 1) | (co == 2)), 255 * (co >= 2)], 1).astype(np.uint8); at[:, 2] = np.repeat(d['limb'], d['K']) if 'limb' in d else at[:, 2]; lq = np.column_stack([q, e8]).astype(np.uint8)
    row = np.concatenate([np.ascontiguousarray(x).view(np.uint8).reshape(len(P), -1) for x in (pq, nq, uq, at, lq)], 1); r = np.ascontiguousarray(row).view(np.dtype((np.void, row.shape[1]))).ravel(); _, first, inv = np.unique(r, return_index=True, return_inverse=True); g = dict(n=int(len(first)), q=int(quant), lo=lo.tolist(), hi=hi.tolist(), ex=ex, parts={})
    pw = np.column_stack([pq[first], np.zeros(len(first), np.uint16)]) if quant else pq[first]; g['p'] = put_(pw); g['nm'] = put_(np.column_stack([nq[first], np.zeros(len(first), np.int16)])); g['uv'] = put_(uq[first]); g['a'] = put_(at[first]); g['l'] = put_(lq[first]); I = inv[T_].astype(np.uint32); part = np.where(TWO[mi], 4, CLS[mi]); part = part if idle is None else np.where((part == 4) & idle(P[T_[:, 0]]), 5, part)
    for i, k in enumerate('ogaptn'):
        s = part == i
        if s.any():
            g['parts'][k] = [put_(I[s].ravel()), int(s.sum() * 3)]
    geos[name] = g; return g


for k, u in uniq.items():
    write(k, u['d'], 10.0, False, 3 if k == 'BAY_10_Craft_cut' else 1)
for S in SETS:
    write('set_' + S.key, soup[S.key], 1.0, False, 3, (lambda p: np.hypot(p[:, 0], p[:, 2]) > 45) if S.key == 'ring' else None)
write('pod', pd, 1.0, False, 0)
from iprops import person, guide, porter
CAST = (('walk', 'suit', None), ('pull', 'navy', 'case'), ('walk', 'casual', 'pack'), ('pull', 'light', 'case'), ('walk', 'coat', None), ('pull', 'coat2', 'case'), ('walk', 'dress', None), ('walk', 'teal', 'pack'), ('walk', 'grey', None), ('walk', 'dress2', None), ('walk', 'crew', None), ('walk', 'crew', None))
for i in range(len(CAST) + 3):                # people who walk, and the robots that glide
    m = MB(1200 + i * 7); person(m, np.eye(4), CAST[i][0], CAST[i][1], (1.70, 1.80, 1.76, 1.66, 1.78, 1.68, 1.64, 1.72, 1.82, 1.67, 1.77, 1.69)[i], prop=CAST[i][2]) if i < len(CAST) else guide(m, np.eye(4), 1.58, i % 2 == 0) if i < len(CAST) + 2 else porter(m, np.eye(4), 3)
    d = grab(m.mesh(f'W_walk{i}', 38)); limb = np.zeros(len(d['K']), np.int64)
    for a, k in m.__dict__.get('parts', []):
        limb[a:] = k
    write(f'walk_{i}', dict(d, limb=limb), 1.0, False, 0)
say('geometry', len(buf), 'MB', round(pos / 1e6, 1), 'tris', sum(p[1] for g in geos.values() for p in g['parts'].values()) // 3)
S10 = np.diag([10, 10, 10, 1.]); mat3 = lambda M, s=1.0: (C3 @ np.diag([10 * s, 10 * s, 10 * s, 1.]) @ M @ np.diag([1 / (10 * s)] * 3 + [1]) @ C3.T).T.ravel().round(6).tolist()


def node_m(M):          # BU matrix -> metre matrix in three axes
    Q = M.copy(); Q[:3, 3] *= 10; return (C3 @ Q @ C3.T).T.ravel().round(6).tolist()


def set_m(M):           # local metres -> parent metres
    Q = M.copy(); Q[:3, :] *= 10; return (C3 @ Q @ C3.T).T.ravel().round(6).tolist()


ap = isets.approaches(SETS); xf = lambda p: (C3[:3, :3] @ np.asarray(p, float)).round(3).tolist(); js = []
for S in SETS:
    k = ('key', 'title', 'sub', 'parent', 'areas', 'solids', 'screens', 'info', 'belts', 'fields', 'dock', 'sun', 'spawn', 'start', 'probe', 'pbox'); o = {n: getattr(S, n) for n in k}; o['M'] = set_m(S.M); o['path'] = [xf(p) for p in ap[S.key]]; o['dynamic'] = bool(getattr(S, 'dynamic', False)); o['door'] = getattr(S, 'door', None); o['sparks'] = getattr(S, 'sparks', None); o['unshade'] = S.unshade; o['veil'] = S.veil; js.append(o)
A = np.load(env.TEX + 'stars_hyg.npy').astype(float) if os.path.exists(env.TEX + 'stars_hyg.npy') else np.zeros((0, 5)); pc = B.get('ENV_Stars'); r = lambda v: np.asarray(v, float).round(5).tolist()
json.dump(dict(names=NM, mats=[dict(n=n, s=imats.SHOWN.get(n, imats.T[n]['s']), **{k: imats.T[n][k] for k in ('t', 'c', 'r', 'm', 'e', 'p', 'q', 'cls', 'two')}) for n in NM], geos=geos, nodes=[dict(name=n['name'], geo=n['geo'], parent=n['parent'], M=node_m(n['M']), show=n['show'], hide=n['hide'], inside=n['name'] in ('BAY_10_Craft_cut', 'HUB_DomeInside_cut')) for n in nodes], rotor=node_m(RM), sets=js, lanes=lanes, sun=xf(lights.SP), sunEarth=xf(env.S), earth=dict(D=env.D * 10, R=env.RE * 10, lon=env.LON0), lst=env.LST), open(os.path.join(OUT, 'world.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
open(os.path.join(OUT, 'world.bin'), 'wb').write(b''.join(buf)); say('DONE', OUT, round(pos / 1e6, 1), 'MB')
