"""Armillary crown: gyroscopic rings that damp the tether, with the AI core suspended at the centre."""
import bpy, math
import numpy as np
import kit
from kit import *

ZC = 94.0; R0 = 23.0


def band(mb, R, w, t, mats, seg=180, ticks=0, tick_mat='Gold', lamp=None):
    """Flat ring band in the XY plane: width w along Z, thickness t, chamfered."""
    c = min(t, w) * .25; a, b = R - t / 2, R + t / 2; h = w / 2
    P = [(a + c, -h), (b - c, -h), (b, -h + c), (b, h - c), (b - c, h), (a + c, h), (a, h - c), (a, -h + c), (a + c, -h)]
    mb.lathe(P, [mats[1], mats[1], mats[0], mats[1], mats[1], mats[1], mats[2], mats[1]], seg)
    if lamp:
        mb.lathe([(a - .015, .055), (a - .015, -.055)], lamp, seg); mb.lathe([(b + .015, -.04), (b + .015, .04)], lamp, seg)
        for z in (.17, -.17):
            mb.lathe([(b + .02, z - .03), (b + .02, z + .03)], 'Gold', seg)
    if ticks:
        q = np.arange(ticks) * TAU / ticks; long_ = np.arange(ticks) % 5 == 0; L = np.where(long_, w * .30, w * .15)
        for r in (b + .02, a - .02):
            for s in (-1, 1):
                mb.boxes(np.stack([r * np.cos(q), r * np.sin(q), s * (h * .92 - L / 2)], 1), np.stack([np.full(ticks, .06), np.where(long_, .14, .07), L], 1), tick_mat, np.stack([kit.rotz(x)[:3, :3] for x in q]))


def meridian(c, root):
    """Fixed cage: two crossed vertical rings on a four-pronged cradle."""
    mb = MB(91)
    for i, a in enumerate((math.pi / 4, 3 * math.pi / 4)):
        mb.push(trans(0, 0, ZC) @ rotz(a) @ rotx(math.pi / 2)); band(mb, R0 + i * .02, 2.3, .85, ('HullW', 'HullW', 'HullG'), 220, 180, 'Gold', 'LCool'); mb.pop()
    mb.push(trans(0, 0, ZC)); band(mb, R0 + 1.0, 1.7, .7, ('HullW', 'HullG', 'HullG'), 220, 360, 'Gold', 'LWarm'); mb.pop()
    for i in range(24):
        mb.push(trans(0, 0, ZC) @ rotz(i * TAU / 24)); mb.boxes([[R0 + 1.45, 0, 0]], (.5, .5, 1.1), 'Gold' if i % 6 else 'HullD', ch=.08); mb.pop()
    # cradle: spire flares into prongs that cup the cage
    q = np.linspace(0, 1, 30)
    for i in range(8):
        a = (i + .5) * TAU / 8 if i % 2 else (i + .5) * TAU / 8
        el = -math.pi / 2 + .95 * q; k = (R0 + .9); X = np.stack([k * np.cos(el), 0 * q, ZC + k * np.sin(el)], 1); X[:, 0] = np.where(q < .2, 2.4 + (X[6, 0] - 2.4) * (q / q[6])**1.3 if X[6, 0] > 2.4 else X[:, 0], X[:, 0])
        X[:, 2] = np.where(q < .2, 66 + (X[6, 2] - 66) * (q / q[6]), X[:, 2])
        mb.push(rotz(a)); mb.tube(X, .95 * (1 - q)**.7 + .16, 'Grown', 10); mb.pop()
    mb.revolve([(3.1, 66.4), (3.6, 67.6), (4.2, 69.0), (3.4, 70.2), (1.6, 70.9), (0, 71.1)], 'HullW', 64); mb.lathe([(4.22, 68.7), (4.22, 69.1)], 'LCyan', 64)
    # polar axle and mast
    for s in (-1, 1):
        mb.cyls([[0, 0, ZC + s * 10.6]], [[0, 0, ZC + s * (R0 - .4)]], .42, 'Titan', seg=16); mb.cyls([[0, 0, ZC + s * 12.4]], [[0, 0, ZC + s * 13.6]], 1.0, 'Gold', seg=24); mb.cyls([[0, 0, ZC + s * 19.2]], [[0, 0, ZC + s * 21.8]], 1.3, 'HullW', seg=24)
    zt = ZC + R0; mb.revolve([(2.2, zt + .3), (2.4, zt + 1.4), (1.5, zt + 2.6), (.7, zt + 5), (.42, zt + 10), (.22, zt + 19), (0, zt + 24)], 'HullW', 32)
    for h, r in ((4.5, 2.6), (8.2, 1.9), (11.5, 1.3)):
        mb.torus(r, .09, 'Gold', 48, 6, zt + h)
        for i in range(4):
            mb.push(rotz(i * TAU / 4)); mb.cyls([[.3, 0, zt + h]], [[r, 0, zt + h]], .05, 'Titan', seg=5); mb.pop()
    mb.sphere((0, 0, zt + 24), .32, 'LRed', 12, 6)
    obj('CROWN_Cage', mb.mesh('CROWN_Cage'), c, np.eye(4), root)


GIM = ((20.6, 1.9, .7, (0.62, 0.15), 'LCyan'), (18.0, 1.7, .65, (-0.75, 1.1), 'LCool'), (15.5, 1.5, .6, (1.18, 2.3), 'LCyan'))


def gimbals(c, root):
    par = root
    for i, (R, w, t, (tilt, node), lamp) in enumerate(GIM):
        mb = MB(92 + i); band(mb, R, w, t, (('HullG', 'HullW', 'HullD'), ('Gold', 'HullD', 'HullD'), ('HullD', 'Gold', 'HullG'))[i], 200, 144, 'Gold' if i != 1 else 'HullD', lamp)
        for s in (-1, 1):
            mb.boxes([[s * (R + .1), 0, 0]], (1.7, 2.6, w + .9), 'HullD', ch=.25); mb.boxes([[s * (R + .1), 0, 0]], (1.9, 1.5, w * .5), 'Gold', ch=.1); mb.cyls([[s * (R + .3), 0, 0]], [[s * (R + 2.0), 0, 0]], .35, 'Titan', seg=12)
        for k in range(8):
            if k % 4:
                mb.push(rotz(k * TAU / 8)); mb.boxes([[R, 0, 0]], (1.15, 3.4, w + .35), 'HullW', ch=.2); mb.boxes([[R - .62, 0, 0]], (.08, 2.2, .25), lamp); mb.pop()
        o = obj(f'CROWN_Gimbal_{i + 1}', mb.mesh(f'CROWN_Gimbal_{i + 1}'), c, trans(0, 0, ZC) @ rotz(node) @ rotx(tilt), root)


def ai_core(c, root):
    mb = MB(96); mb.sphere((0, 0, 0), 5.0, 'Core', 48, 24); obj('CROWN_Core', mb.mesh('CROWN_Core', 180), c, trans(0, 0, ZC), root)
    # geodesic shell: struts, nodes and a scatter of dark compute tiles that never touches the core
    mb = MB(97); V, F = ico(2); R = 7.6; E = set()
    for t in F:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            E.add((min(t[a], t[b]), max(t[a], t[b])))
    E = np.array(sorted(E)); mb.cyls(V[E[:, 0]] * R, V[E[:, 1]] * R, .10, 'Grown', seg=6, caps=False); V0, F0 = ico(0); blobs(mb, V * R, .23, 'Grown', 1, 0.0)
    cen = V[F].mean(1); cu = unit(cen); pick = mb.rng.random(len(F)) < .30
    for k in np.where(pick)[0]:
        T = V[F[k]] * R; m = T.mean(0); q = m + (T - m) * .80; n = unit(m)
        P = np.concatenate([q + n * .16, q - n * .10]); mb.add(P, [[0, 1, 2]], 'Solar' if mb.rng.random() < .75 else 'Gold'); mb.add(P, [[5, 4, 3]], 'HullD'); mb.add(P, [[3, 4, 1, 0], [4, 5, 2, 1], [5, 3, 0, 2]], 'HullW')
    obj('CROWN_Shell', mb.mesh('CROWN_Shell', 25), c, trans(0, 0, ZC), root)
    # filaments from the shell to the inner axle and outward points: a frozen spark of thought
    mb = MB(98); r = mb.rng; N = 72; g = (1 + 5**.5) / 2; k = np.arange(N) + .5; ph = np.arccos(1 - 2 * k / N); th = TAU * k / g
    D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); L = r.uniform(9.6, 13.0, N)
    mb.cyls(D * 7.7, D * L[:, None], .035, 'Titan', seg=4, caps=False); blobs(mb, D * L[:, None], .15, 'LCyan', 0, 0.0)
    obj('CROWN_Filaments', mb.mesh('CROWN_Filaments'), c, trans(0, 0, ZC), root)


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('25_CROWN', sp); meridian(c, root); gimbals(c, root); ai_core(c, root)
