"""blender -b --factory-startup -P ipath2.py -- <world.json> : what each pod approach touches inside its own room."""
import bpy, sys, os, json, math
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
P_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P_)
import imats, isets
src = open(os.path.join(P_, 'ipath.py'), encoding='utf-8').read(); exec(src[src.index('def curve'):src.index("for S in J['sets']")])
J = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf-8')); paths = {s['key']: np.array(s['path']) for s in J['sets']}
for f in isets.ALL:
    S = f(); P = paths[S.key]; P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1); C = curve(P, 60); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); iv = np.linalg.inv(S.M); C = (C / 10) @ iv[:3, :3].T + iv[:3, 3]
    T = []
    for name, mb in (('solid', S.mb), ('glass', S.gl)):
        if not mb.V:
            continue
        me = mb.mesh('CK_' + name); T.append((name, me, BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])))
    print(f'== {S.key}', 'dock', [round(v, 1) for v in (S.dock['x'], S.dock['y'])]); seen = {}
    for p, l in zip(C, L):
        for name, me, b in T:
            for dz in (.2, 1.7, 3.2):
                for a in range(9):
                    r = 0 if a == 8 else 2.9; o = Vector((p[0] + r * math.cos(a * math.pi / 4), p[1] + r * math.sin(a * math.pi / 4), p[2] + dz)); loc, n, i, d = b.find_nearest(o, .55)
                    if i is not None:
                        k = (name, imats.key(me.materials[me.polygons[i].material_index])); e = seen.setdefault(k, [l, l, loc.z, loc.z]); e[1] = l; e[2] = min(e[2], loc.z); e[3] = max(e[3], loc.z)
    for k, e in sorted(seen.items(), key=lambda kv: kv[1][0]):
        print(f'   {k[0]} {k[1]:8s} u {e[0] / L[-1]:.2f}-{e[1] / L[-1]:.2f}  z {e[2]:.1f}..{e[3]:.1f}')
