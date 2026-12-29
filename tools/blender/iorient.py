"""blender -b station.blend -P iorient.py : decide which exterior shells are wound inside out (harmless in Blender, invisible with back-face culling). Writes orient.npz."""
import bpy, sys, os, math, time
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P_)
import imats
T0 = time.time(); B = bpy.data.objects; bpy.context.scene.frame_set(120); bpy.context.view_layer.update(); r = np.random.default_rng(4)
ext = [o for o in B if o.type == 'MESH' and any(c.name in ('10_TETHER', '20_HUB', '25_CROWN', '30_RING', '40_PIERS', '50_RAILS', '60_SHIPS', '70_TRAFFIC_FX') for c in o.users_collection) and not o.name.startswith('GALLERY')]
V, F, n0, rep = [], [], 0, {}
for o in ext:
    me = o.data; rep.setdefault(me.name, o); M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    solid = np.array([imats.T[imats.key(m)]['cls'] == 'o' if m else True for m in me.materials] or [True]); V.append(v); F += [tuple(n0 + i for i in p.vertices) for p in me.polygons if solid[p.material_index]]; n0 += len(v)
bvh = BVHTree.FromPolygons(np.concatenate(V).tolist(), F); print(f'[{time.time() - T0:.0f}s] bvh', len(F), flush=True); del V, F
KEEP = {'Ground', 'Water', 'Path', 'WinCity', 'WinBig', 'Win', 'WinS', 'Foliage', 'ScreenWall', 'LRingSun', 'LBay', 'LBayWarm', 'LSun'}; out = {}


def spill(p, n):
    """How many rays leave for open space from just above p on side n."""
    k = 0
    for _ in range(9):
        d = r.normal(size=3); d /= np.linalg.norm(d); d = d + n * 1.05; k += bvh.ray_cast(Vector(p + n * .012), Vector(d / np.linalg.norm(d)), 160.0)[0] is None
    return k


for name, o in rep.items():
    me = o.data; nl = len(me.loops); nf = len(me.polygons); K = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', K); s = np.concatenate([[0], np.cumsum(K)[:-1]]); L = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', L); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(float); MI = np.empty(nf, np.int32); me.polygons.foreach_get('material_index', MI); mats = [imats.key(m) if m else 'HullG' for m in me.materials] or ['HullG']; P = co[L]
    _, vid = np.unique(np.round(P * 400).astype(np.int64), axis=0, return_inverse=True); vid = vid.ravel(); lab = np.arange(vid.max() + 1)
    while True:
        m = np.minimum.reduceat(lab[vid], s); new = lab.copy(); np.minimum.at(new, vid, np.repeat(m, K))
        while True:
            q = new[new]
            if (q == new).all():
                break
            new = q
        if (new == lab).all():
            break
        lab = new
    fc = lab[vid[s]]; _, fc = np.unique(fc, return_inverse=True); nc = fc.max() + 1; nxt = np.arange(nl) + 1; nxt[s + K - 1] = s; Pn = P[nxt]; A = np.add.reduceat(np.cross(P, Pn), s, 0) / 2; ar = np.linalg.norm(A, axis=1); cen = np.add.reduceat(P, s, 0) / K[:, None]; W = np.bincount(fc, ar, nc) + 1e-12; C = np.stack([np.bincount(fc, cen[:, i] * ar, nc) / W for i in range(3)], 1); vol = np.bincount(fc, ((cen - C[fc]) * A).sum(1) / 3, nc)
    a, b = np.minimum(vid, vid[nxt]), np.maximum(vid, vid[nxt]); e = a.astype(np.int64) * (vid.max() + 1) + b; _, ie, ce = np.unique(e, return_inverse=True, return_counts=True); open_ = np.bincount(fc.repeat(K), (ce[ie.ravel()] != 2).astype(float), nc) > 0; flat = np.abs(vol) < 2e-3 * W**1.5; flip = np.zeros(nc, bool); flip[~open_ & (vol < 0) & ~flat] = True
    M = np.array(o.matrix_world); sg = np.sign(np.linalg.det(M[:3, :3])); ask = np.where((open_ | flat) & ((vol <= 0) | (flat & (W > .8))) & (W > .05))[0]; ask = ask[np.argsort(-W[ask])][:900]; order = np.argsort(fc, kind='stable'); st = np.searchsorted(fc[order], np.arange(nc)); en = np.searchsorted(fc[order], np.arange(nc), 'right'); asked = 0
    for c in ask:
        f = order[st[c]:en[c]]; f = f[~np.isin(np.array(mats, object)[MI[f]], list(KEEP))]
        if len(f) == 0:
            continue
        asked += 1; pick = r.choice(f, min(26, len(f)), p=ar[f] / ar[f].sum() if ar[f].sum() > 0 else None); fr = bk = 0
        for i in pick:
            n = np.linalg.inv(M[:3, :3]).T @ A[i]; n = n / max(np.linalg.norm(n), 1e-12) * sg; p = M[:3, :3] @ cen[i] + M[:3, 3]; fr += spill(p, n); bk += spill(p, -n)
        flip[c] = bk > 1.4 * fr + 2
    ff = flip[fc] & ~np.isin(np.array(mats, object)[MI], list(KEEP)); out[name] = ff
    if ff.any():
        print(f'[{time.time() - T0:.0f}s] {name}: comps {nc} asked {asked} flipped faces {ff.sum()}/{nf}', {m: int(ff[MI == i].sum()) for i, m in enumerate(mats) if ff[MI == i].any()}, flush=True)
np.savez_compressed(os.path.join(P_, 'orient.npz'), **out); print(f'[{time.time() - T0:.0f}s] saved')
