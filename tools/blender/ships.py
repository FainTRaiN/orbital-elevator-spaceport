"""Fleet: liner, freighter, deep-space explorer, shuttle, courier, tug, drone. Local +X is the bow."""
import bpy, math
import numpy as np
import kit
from kit import *

ZX = np.eye(4); ZX[:3, 0] = (0, 1, 0); ZX[:3, 1] = (0, 0, 1); ZX[:3, 2] = (1, 0, 0)      # local +Z -> +X
R_ = math.radians


class Hull:
    """Superelliptic body: half-width w, top/bottom half-heights and centreline over x."""
    def __init__(s, x, w, t, b, c=None, e=2.6):
        s.x0, s.x1 = x[0], x[-1]; s.w, s.t, s.b = (curve_interp(x, v) for v in (w, t, b)); s.c = curve_interp(x, c if c is not None else np.zeros(len(x))); s.p = 2 / e; s.m = float(np.mean([max(w), max(t), max(b)]))

    def pt(s, x, a, off=0.0):
        ca, sa = np.cos(a), np.sin(a); h = np.where(sa >= 0, s.t(x), s.b(x))
        return np.stack([x, (s.w(x) + off) * np.sign(ca) * np.abs(ca)**s.p, s.c(x) + (h + off) * np.sign(sa) * np.abs(sa)**s.p], -1)

    def surf(s):
        return Surf(lambda u, v: s.pt(u, v), 1.0, s.m, -1, eu=2e-3, ev=2e-3)

    def skin(s, mb, a0, a1, mat, nx=60, na=24, x0=None, x1=None, off=0.0, rnd=.5):
        x = np.linspace(s.x0 if x0 is None else x0, s.x1 if x1 is None else x1, nx); a = np.radians(np.linspace(a0, a1, na)); A, X = np.meshgrid(a, x, indexing='ij'); mb.grid(s.pt(X, A, off), mat, uv=np.stack([X, A * s.m], -1), rnd=rnd)


def nozzle(mb, x, y, z, r, L, lamp='LIon', body='HullD'):
    """Engine bell facing -X."""
    mb.push(trans(x, y, z) @ ZX); mb.revolve([(r * .62, 0), (r * .70, -L * .25), (r * .86, -L * .6), (r, -L)], body, 28); mb.lathe([(r * .96, -L), (r * .80, -L * .6), (r * .6, -L * .2)][::1], 'Mech', 28); mb.lathe([(0, -L * .22), (r * .6, -L * .22)], lamp, 28); mb.lathe([(r * 1.03, -L * .96), (r * 1.03, -L * .86)], 'Gold', 28); mb.pop()


def aft(mb, H, x, jets):
    """Closes the open tail of a hull at station x: lip, recess, heat shield, pipes, and a collar round each engine (y, z, r)."""
    a = np.linspace(0, TAU, 61); c = float(H.c(x)); q = H.pt(np.full(61, float(x)), a); ring = lambda d, k: np.stack([np.full(61, x + d), q[:, 1] * k, c + (q[:, 2] - c) * k], 1)
    for d0, k0, d1, k1, m in ((0, 1, 0, .93, 'HullG'), (0, .93, .10, .90, 'HullD'), (.10, .90, .10, .64, 'Mech'), (.10, .64, .13, .60, 'HullG'), (.13, .60, .13, 0, 'HullD')):
        mb.grid(np.stack([ring(d0, k0), ring(d1, k1)], 1), m, flip=True)
    i = np.arange(2, 60, 5); mb.cyls(ring(.095, .90)[i], ring(.095, .64)[i], .013, 'Titan', seg=8, caps=False); mb.tube(ring(.09, .775)[:-1], .016, 'Titan', 8, closed=True)
    for y, z, r in jets:
        mb.push(trans(x + .13, y, z) @ ZX); mb.lathe([(r * .72, -.12), (r * .98, -.02), (r * .98, .01)], ['HullG', 'Gold'], 28); mb.pop()


def pod(mb, x0, x1, y, z, r, mat='HullW', lamp='LIon'):
    L = x1 - x0; mb.push(trans(0, y, z) @ ZX); mb.revolve([(r * .72, x0), (r * .95, x0 + L * .08), (r, x0 + L * .3), (r * .98, x0 + L * .62), (r * .78, x0 + L * .88), (r * .3, x0 + L * .985), (0, x1)], mat, 32)
    s = cone(r, x0 + L * .3, r * .985, x0 + L * .62); mb.lathe([(r * 1.02, x0 + L * .34), (r * 1.02, x0 + L * .37)], 'Gold', 32); mb.lathe([(r * 1.02, x0 + L * .56), (r * 1.02, x0 + L * .60)], 'PaintN', 32); mb.pop(); nozzle(mb, x0 + .1, y, z, r * .92, r * 1.1, lamp)


def slab(mb, P, t, mat, mat_edge=None):
    """Convex planform polygon P (n,3) extruded by thickness t along its normal."""
    P = np.asarray(P, float); n = len(P); k = unit(np.cross(P[1] - P[0], P[2] - P[0])) * t / 2; V = np.concatenate([P + k, P - k]); i = np.arange(n)
    mb.add(V, i[None], mat); mb.add(V, (i[::-1] + n)[None], mat); j = (i + 1) % n; mb.add(V, np.stack([i + n, j + n, j, i], 1), mat_edge or mat)


def liner():
    mb = MB(401); H = Hull([-23, -20, -14, -4, 6, 14, 19, 22, 23.4], [1.5, 2.2, 2.9, 3.15, 3.1, 2.7, 1.9, .9, .02], [1.2, 1.7, 2.1, 2.3, 2.3, 2.0, 1.4, .65, .02], [1.2, 1.6, 2.0, 2.2, 2.1, 1.7, 1.1, .5, .02], [.3, .2, 0, 0, 0, .05, .1, .15, .2])
    H.skin(mb, -24, 204, 'HullW', 90, 44); H.skin(mb, 204, 336, 'PaintN', 90, 26); sf = H.surf()
    for a in (-24, 204):
        mb.patch(sf, -22.5, 22.2, R_(a - 1.6), R_(a + 1.6), 'Gold', 70, 1, .035)
    for a0, a1, x0, x1 in ((3, 10, -15, 16), (15, 22, -14.5, 15.5), (27, 34, -14, 15), (39, 46, -12, 13)):
        mb.patch(sf, x0, x1, R_(a0), R_(a1), 'WinS', 50, 1, .03); mb.patch(sf, x0, x1, R_(180 - a1), R_(180 - a0), 'WinS', 50, 1, .03)
    mb.plates(sf, split(mb.rng, -21, 18, R_(50), R_(130), 1, H.m, 4.0, 1.4), 'HullW', (.03, .07), .05, .04, 1.2, .6); mb.plates(sf, split(mb.rng, -21, 19, R_(212), R_(328), 1, H.m, 5.0, 1.6), 'PaintN', (.02, .05), .05, .04, 1.2, .6)
    # atrium roof
    A = Hull([-12, -9, -2, 6, 11, 14], [.5, 1.35, 1.75, 1.6, 1.0, .2], [.3, .95, 1.35, 1.2, .7, .15], [.1] * 6, [1.95, 2.0, 2.1, 2.1, 1.95, 1.75], 2.2); A.skin(mb, 0, 180, 'WinBig', 60, 24)
    for x in np.linspace(-11, 13, 17):
        a = np.linspace(0, math.pi, 15); mb.tube(A.pt(np.full(15, x), a, .02), .055, 'HullW', 5, caps=False)
    mb.tube(A.pt(np.linspace(-12, 14, 40), np.full(40, math.pi / 2), .03), .09, 'HullW', 6)
    # bridge brow
    mb.patch(sf, 18.2, 20.4, R_(28), R_(152), 'WinBig', 4, 24, .05); mb.sphere((23.35, 0, .2), .22, 'LWhite', 12, 6)
    for y in (3.75, -3.75):
        for z in (1.7, -1.5):
            pod(mb, -24.5, -13.0, y, z, 1.12); s = 1 if y > 0 else -1; slab(mb, [(-20.5, y - s * .7, z), (-15.5, y - s * .7, z), (-14.0, s * 1.8, z * .45), (-19.5, s * 1.6, z * .45)][::s], .34, 'HullW', 'HullG')
    for s in (1, -1):
        slab(mb, [(-22.5, s * .9, 1.7), (-15.5, s * .7, 2.2), (-19.5, s * 2.0, 6.3), (-22.8, s * 2.2, 6.6)][::s], .2, 'Radiator', 'HullW'); slab(mb, [(-22.3, s * .8, -1.5), (-16.5, s * .7, -2.0), (-20.0, s * 1.7, -5.0), (-22.6, s * 1.8, -5.2)][::-s], .2, 'Radiator', 'HullW'); mb.boxes([[-21.2, s * 2.13, 6.5]], (3.2, .24, .16), 'LRed' if s > 0 else 'LGreen')
    nozzle(mb, -22.6, 0, .3, 1.35, 1.5)
    for x in (-18, -6, 6, 18):
        for s in (1, -1):
            y = float(H.w(x)); mb.boxes([[x, s * (y + .03), .05]], (1.7, .22, 1.5), 'HullG', ch=.06); mb.boxes([[x, s * (y + .15), .05]], (1.1, .06, 1.0), 'PaintO')
    for x in np.linspace(-13, 15, 8):
        mb.boxes([H.pt(np.array(x), np.array(R_(a)), .05) for a in (-15, 195)], (.3, .16, .12), 'LWarm')
    return mb.mesh('SHIP_Liner', 38)


def freighter():
    mb = MB(402); xs = np.linspace(-13.5, 14.5, 15); r = mb.rng
    mb.truss(np.stack([np.stack([xs, np.full(15, y), np.full(15, z)], 1) for y, z in ((.8, .8), (-.8, .8), (-.8, -.8), (.8, -.8))]), .14, .07, 'HullG', 6, 5, mat2='Titan'); mb.cyls([[-13.5, 0, 0]], [[14.5, 0, 0]], .42, 'Gold', seg=12, caps=False)
    C, S_ = [], []
    for ix in range(10):
        x = -12.1 + ix * 2.75
        for y in (-3.05, -1.75, -.45, .85, 2.15, 3.45):
            for z in (-3.0, -1.7, 1.7, 3.0):
                if r.random() < .93:
                    C.append((x, y - .2, z)); S_.append((2.6, 1.22, 1.22))
        for y in (-3.0, -1.75, 1.75, 3.0):
            C.append((x, y, 0)); S_.append((2.6, 1.22, 1.9))
    mb.boxes(C, S_, 'Cont', ch=.03)
    for x in np.linspace(-13.5, 14.5, 6):
        for z in (4.0, -4.0):
            mb.boxes([[x, 0, z]], (.32, 8.6, .32), 'PaintO')
        for y in (4.25, -4.25):
            mb.boxes([[x, y, 0]], (.32, .32, 8.3), 'PaintO'); mb.boxes([[x, y * 1.03, 3.9]], (.2, .16, .2), 'LAmber')
    H = Hull([14.5, 16, 19, 21.5, 23], [3.4, 3.6, 3.2, 2.0, .7], [3.4, 3.5, 2.7, 1.2, .4], [3.2, 3.3, 2.7, 1.6, .5], [0, 0, 0, -.2, -.3], 4.0); H.skin(mb, 0, 360, 'HullW', 30, 60); mb.push(trans(14.5, 0, 0) @ roty(-math.pi / 2)); mb.lathe([(4.2, 0), (0, 0)], 'HullD', 32); mb.pop(); sf = H.surf()
    mb.plates(sf, split(r, 14.8, 20, 0, TAU, 1, 3.2, 2.2, 1.8), 'HullW', (.05, .14), .05, .05, 1, .5); mb.patch(sf, 19.2, 21.0, R_(25), R_(155), 'WinBig', 5, 20, .1); mb.patch(sf, 15.5, 18.5, R_(4), R_(9), 'WinS', 6, 1, .16); mb.patch(sf, 15.5, 18.5, R_(171), R_(176), 'WinS', 6, 1, .16)
    mb.cyls([[17, 1.2, 3.2], [17.6, -1.4, 3.2]], [[17, 1.2, 5.6], [17.6, -1.4, 5.0]], .06, 'Titan', seg=5); mb.sphere((17, 1.2, 5.7), .16, 'LRed', 8, 4)
    # drive section
    mb.push(ZX); mb.lathe([(0, -21.0), (3.0, -21.0), (3.9, -20.0), (3.9, -15.6), (3.2, -14.4), (0, -14.4)], ['HullD', 'HullG', 'HullD', 'HullG', 'HullD'], 8, TAU / 16, TAU + TAU / 16); c = cone(3.9, -20, 3.9, -15.6); mb.pop()
    for i in range(8):
        mb.push(rotx(i * TAU / 8)); w = plane((-17.8, 3.62, 0), (-1, 0, 0), (0, 0, 1)); mb.plates(w, rows(-2.0, 2.0, -1.35, 1.35, 2, 2), 'HullW' if i % 2 else 'PaintO', (.08, .16), .06, .06); mb.pop()
    for y, z in ((0, 1.75), (1.55, -.95), (-1.55, -.95)):
        nozzle(mb, -20.8, y, z, 1.45, 2.2)
    for s in (1, -1):
        slab(mb, [(-20, s * 3.6, 0), (-15.2, s * 3.6, 0), (-15.8, s * 9.5, 0), (-19.4, s * 9.5, 0)][::s], .18, 'Radiator', 'HullG'); mb.boxes([[-17.6, s * 9.6, 0]], (3.4, .16, .24), 'LRed' if s > 0 else 'LGreen'); mb.sphere((-13.9, s * 2.5, -4.6), 1.35, 'Gold', 24, 12); mb.sphere((-13.9, s * 2.5, 4.6), 1.35, 'Gold', 24, 12)
    return mb.mesh('SHIP_Freighter', 38)


def explorer():
    """The deep-space flagship: dish shield, spin habitat, tank cluster, radiators, magnetic nozzle."""
    mb = MB(403); xs = np.linspace(-22, 20, 22)
    a = np.arange(3) * TAU / 3 + math.pi / 6; mb.truss(np.stack([np.stack([xs, np.full(22, 1.5 * math.cos(q)), np.full(22, 1.5 * math.sin(q))], 1) for q in a]), .17, .08, 'HullW', 7, 5, mat2='Titan'); mb.cyls([[-22, 0, 0]], [[20, 0, 0]], .55, 'Gold', seg=14, caps=False)
    mb.push(ZX)
    mb.revolve([(0, 31.2), (2.2, 31.0), (4.2, 30.2), (5.6, 28.9), (6.2, 27.4)], 'HullD', 64); mb.revolve([(6.2, 27.4), (5.4, 28.6), (4.0, 29.7), (2.1, 30.4), (0, 30.6)], 'HullW', 64); mb.torus(6.2, .16, 'Gold', 64, 8, 27.4); mb.torus(6.36, .05, 'LCyan', 64, 5, 27.4)
    mb.lathe([(0, 19.5), (2.4, 19.5), (3.0, 20.4), (3.0, 24.6), (2.2, 25.8), (1.2, 26.4), (1.2, 30.2)], ['HullD', 'HullG', 'HullD', 'HullW', 'HullW', 'HullG'], 48); c = cone(3.0, 20.4, 3.0, 24.6); mb.plates(c, split(mb.rng, 0, TAU, .1, 1.5, 3, 1, 2.0, 1.4), 'HullW', (.05, .14), .05, .05, 1); mb.plates(c, split(mb.rng, 0, TAU, 2.5, 4.1, 3, 1, 2.0, 1.4), 'HullW', (.05, .14), .05, .05, 1); mb.patch(c, 0, TAU, 1.65, 2.35, 'WinS', 48, 1, .03)
    for i in range(6):
        q = i * TAU / 6; mb.cyls([[1.4 * math.cos(q), 1.4 * math.sin(q), 26.2]], [[4.4 * math.cos(q), 4.4 * math.sin(q), 29.3]], .1, 'HullW', seg=6)
    # tanks
    for zz in (6.2, 1.4, -3.4):
        for i in range(6):
            q = (i + .5 * (zz == 1.4)) * TAU / 6; p = (4.1 * math.cos(q), 4.1 * math.sin(q), zz); mb.sphere(p, 1.95, 'Gold' if zz == 1.4 else 'HullW', 28, 14); mb.cyls([[1.2 * math.cos(q), 1.2 * math.sin(q), zz]], [[2.4 * math.cos(q), 2.4 * math.sin(q), zz]], .18, 'Titan', seg=6)
        mb.torus(4.1, .16, 'HullG', 48, 6, zz)
    # magnetic nozzle
    for i in range(6):
        t = i / 5; mb.torus(2.0 + 3.0 * t**1.5, .24 - .05 * t, 'Gold' if i % 2 else 'HullW', 48, 8, -24.5 - 6.5 * t)
    for i in range(8):
        q = i * TAU / 8; t = np.linspace(0, 1, 12); mb.tube(np.stack([(2.0 + 3.0 * t**1.5) * math.cos(q), (2.0 + 3.0 * t**1.5) * math.sin(q), -24.5 - 6.5 * t], 1), .09, 'HullW', 5)
    mb.lathe([(1.4, -25.0), (2.8, -24.0), (3.0, -22.4), (1.6, -21.4)], ['HullG', 'HullD', 'HullG'], 40); mb.sphere((0, 0, -25.4), 1.0, 'LCyan', 20, 10)
    mb.pop()
    for i in range(4):
        mb.push(rotx(i * TAU / 4 + TAU / 8)); mb.boxes([[-13.0, 8.6, 0]], (15.5, 13.0, .12), 'Radiator'); mb.boxes([[-13.0, 2.0, 0], [-13.0, 15.1, 0]], (15.7, .3, .34), 'HullW', ch=.06); mb.boxes([[-20.8, 8.6, 0], [-5.2, 8.6, 0], [-13.0, 8.6, 0]], (.24, 13.2, .3), 'HullW'); mb.boxes([[-13.0, 15.3, 0]], (.5, .3, .4), 'LRed'); mb.pop()
    return mb.mesh('SHIP_Explorer', 38)


def explorer_ring():
    mb = MB(404); mb.push(ZX); mb.torus(9.6, 1.35, 'HullW', 120, 14); c = Surf(lambda u, v: np.stack([(9.6 + 1.37 * np.cos(v)) * np.cos(u), (9.6 + 1.37 * np.cos(v)) * np.sin(u), 1.37 * np.sin(v)], -1), 9.6, 1.37, 1)
    for a in (55, 100, 235, 280):
        mb.patch(c, 0, TAU, R_(a), R_(a + 16), 'WinS', 120, 1, .02)
    mb.plates(c, rows(0, TAU, R_(-35), R_(35), 36, 1), 'HullG', (.05, .12), .06, .05, .8, .5)
    for i in range(3):
        q = i * TAU / 3; mb.cyls([[2.2 * math.cos(q), 2.2 * math.sin(q), 0]], [[8.4 * math.cos(q), 8.4 * math.sin(q), 0]], .42, 'HullW', seg=14, caps=False); mb.cyls([[5 * math.cos(q), 5 * math.sin(q), 0]], [[5.6 * math.cos(q), 5.6 * math.sin(q), 0]], .5, 'LCyan', seg=14)
    mb.lathe([(1.7, -1.1), (2.4, -1.1), (2.4, 1.1), (1.7, 1.1)], 'HullG', 40); mb.pop(); return mb.mesh('SHIP_ExplorerRing', 38)


def shuttle(var):
    mb = MB(405 + var); acc = ('PaintN', 'PaintO')[var]
    H = Hull([-3.4, -2.4, -.6, 1.2, 2.6, 3.4, 3.85], [.95, 1.1, 1.08, .92, .62, .30, .02], [.72, .82, .80, .70, .44, .20, .02], [.30, .34, .34, .30, .22, .12, .02], [.05, 0, 0, 0, -.02, -.05, -.07], 2.7)
    H.skin(mb, -14, 194, 'HullW', 44, 30); H.skin(mb, 194, 346, 'PaintK', 44, 20); sf = H.surf()
    mb.patch(sf, 2.05, 2.75, R_(38), R_(142), 'WinBig', 5, 14, .015); mb.patch(sf, -1.8, 1.4, R_(16), R_(24), 'WinS', 12, 1, .012); mb.patch(sf, -1.8, 1.4, R_(156), R_(164), 'WinS', 12, 1, .012); mb.patch(sf, -2.6, -2.0, R_(-10), R_(190), acc, 2, 30, .012)
    for s in (1, -1):
        slab(mb, [(1.4, s * .80, -.12), (-1.3, s * 2.55, -.06), (-2.9, s * 2.75, -.04), (-3.2, s * .85, -.12)][::s], .12, 'HullW', acc); slab(mb, [(1.35, s * .80, -.185), (-1.3, s * 2.5, -.125), (-2.85, s * 2.7, -.105), (-3.15, s * .85, -.185)][::-s], .03, 'PaintK')
        slab(mb, [(-1.9, s * .78, .55), (-3.3, s * .80, .50), (-3.9, s * 1.35, 1.95), (-3.15, s * 1.32, 1.95)][::-s], .09, 'HullW', acc); mb.boxes([[-2.2, s * 2.68, -.02]], (.9, .10, .14), 'LRed' if s > 0 else 'LGreen'); nozzle(mb, -3.25, s * .45, .12, .36, .55)
    nozzle(mb, -3.25, 0, .48, .28, .5); mb.boxes([[3.72, 0, -.07]], (.12, .16, .1), 'LWhite'); mb.boxes([[.2, 0, .82]], (1.9, .5, .05), 'HullG', ch=.02)
    aft(mb, H, -3.4, ((.45, .12, .36), (-.45, .12, .36), (0, .48, .28)))
    return mb.mesh(f'SHIP_Shuttle_{"AB"[var]}', 38)


def courier():
    mb = MB(410); H = Hull([-7, -5.5, -2, 2, 5, 7.2, 8.2], [.8, 1.1, 1.25, 1.05, .65, .25, .02], [.7, .9, .95, .8, .5, .2, .02], [.6, .8, .85, .7, .42, .18, .02], None, 2.4); H.skin(mb, -10, 190, 'HullW', 50, 30); H.skin(mb, 190, 350, 'PaintN', 50, 20); sf = H.surf()
    mb.patch(sf, 3.6, 5.2, R_(45), R_(135), 'WinBig', 6, 12, .02); mb.patch(sf, -5.0, -4.2, R_(-10), R_(190), 'Gold', 2, 30, .015); mb.patch(sf, -3, 2.5, R_(12), R_(18), 'WinS', 14, 1, .015); mb.patch(sf, -3, 2.5, R_(162), R_(168), 'WinS', 14, 1, .015)
    for s in (1, -1):
        slab(mb, [(1, s * .9, 0), (-3.5, s * 3.0, -.1), (-5.6, s * 3.1, -.1), (-6.2, s * .9, 0)][::s], .16, 'HullW', 'PaintN'); pod(mb, -7.4, -2.6, s * 2.0, -.15, .52); slab(mb, [(-3.8, s * .4, .8), (-6.2, s * .4, .75), (-7.2, s * .9, 2.5), (-6.0, s * .9, 2.5)][::-s], .1, 'HullW', 'PaintN')
    nozzle(mb, -6.8, 0, 0, .75, .9); return mb.mesh('SHIP_Courier', 38)


def tug():
    mb = MB(411); mb.boxes([[0, 0, 0]], (1.1, .8, .7), 'PaintY', ch=.12); mb.boxes([[.52, 0, .1]], (.16, .6, .3), 'WinBig'); mb.boxes([[-.65, 0, 0]], (.3, .95, .85), 'HullD', ch=.05)
    for y in (.5, -.5):
        for z in (.4, -.4):
            mb.boxes([[-.3, y, z]], (.5, .22, .22), 'HullG', ch=.03); mb.boxes([[-.58, y, z]], (.05, .14, .14), 'LCyan')
        mb.tube([[.5, y * .8, -.2], [1.0, y * 1.3, -.25], [1.45, y * .7, -.2]], .05, 'Mech', 5); mb.boxes([[.62, y * .6, .32]], (.08, .12, .1), 'LWhite')
    mb.boxes([[0, 0, .42]], (.12, .12, .14), 'LAmber'); return mb.mesh('SHIP_Tug', 38)


def drone():
    mb = MB(412); mb.push(scl(1, 1, .55)); blobs(mb, [[0, 0, 0]], .28, 'HullW', 0, 0.0); mb.pop(); mb.torus(.4, .045, 'Titan', 16, 5); mb.boxes([[0, 0, .2], [0, 0, -.2]], (.2, .2, .14), 'LCyan'); return mb.mesh('SHIP_Drone', 38)


def plume_mesh(name, r0, r1, L, mat):
    mb = MB(420); n = 20; t = np.linspace(0, 1, n); a = np.linspace(0, TAU, 25); r = r0 * (1 - t) + r1 * t + .35 * r0 * np.sin(t * math.pi) * (1 - t); A, T = np.meshgrid(a, t, indexing='ij')
    X = np.stack([-L * T, r * np.cos(A), r * np.sin(A)], -1); mb.grid(X, mat, uv=np.stack([A, T], -1), flip=True); return mb.mesh(name, 180)


NAMES = {}


def build():
    f = {'liner': liner(), 'freighter': freighter(), 'explorer': explorer(), 'explorer_ring': explorer_ring(), 'shuttle_a': shuttle(0), 'shuttle_b': shuttle(1), 'courier': courier(), 'tug': tug(), 'drone': drone()}
    f['plume_s'] = plume_mesh('FX_PlumeSmall', .42, .06, 7.5, 'PlumeBlue'); f['plume_l'] = plume_mesh('FX_PlumeLarge', 1.25, .2, 26, 'PlumeBlue'); f['plume_w'] = plume_mesh('FX_PlumeWarm', .30, .05, 4.5, 'PlumeWarm')
    for m in f.values():
        m.use_fake_user = True
    return f
