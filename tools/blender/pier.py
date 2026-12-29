"""Six cable-stayed docking piers: passenger liners (L), cargo (C), shuttles (S)."""
import bpy, math
import numpy as np
import kit
from kit import *

L = 66.0; X0 = 52.6; Z0 = 16.7; TILT = math.radians(5.5)
PIERS = ((45, 'S', 'A'), (90, 'L', 'B'), (135, 'C', 'C'), (225, 'S', 'D'), (270, 'L', 'E'), (315, 'C', 'F'))
BASE = trans(X0, 0, Z0) @ roty(-TILT)


def hw(x):
    return 2.75 - .75 * x / L


def pside(s, z0=-.3, off=0.0):
    """Tapered side wall; u runs along the pier, v up. s = +1/-1."""
    if s > 0:
        return Surf(lambda u, v: np.stack([L - u, hw(L - u) + off + 0 * v, z0 + v], -1), vmax=1.05)
    return Surf(lambda u, v: np.stack([u, -hw(u) - off + 0 * v, z0 + v], -1), vmax=1.05)


def ux(s, x0, x1):
    return (L - x1, L - x0) if s > 0 else (x0, x1)


def common(kind):
    mb = MB({'L': 201, 'C': 202, 'S': 203}[kind]); r = mb.rng
    x = np.linspace(0, L, 23); w = hw(x)
    # concourse body, one ring per station so the taper is exact
    prof = lambda h: np.array([(-h + .5, -.95), (h - .5, -.95), (h, -.3), (h, .75), (h - .75, 1.5), (-h + .75, 1.5), (-h, .75), (-h, -.3)])
    G_ = np.stack([np.stack([np.full(8, xi), -prof(wi)[:, 0], prof(wi)[:, 1]], 1) for xi, wi in zip(x, w)])
    for e, m in enumerate(('HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD')):
        mb.grid(G_[:, [e, (e + 1) % 8]], m, flip=True)
    roof = Surf(lambda u, v: np.stack([u, v * (hw(u) - .75), np.full_like(u, 1.5)], -1), lv=1.7, vmax=1)
    mb.plates(roof, split(r, .2, L - 1, -.97, -.24, 1, 1.7, 3.4, 1.2), 'HullW', (.07, .14), .05, .05); mb.plates(roof, split(r, .2, L - 1, .24, .97, 1, 1.7, 3.4, 1.2), 'HullW', (.07, .14), .05, .05)
    mb.patch(roof, 1, L - 1.5, -.16, .16, 'WinBig', 22, 1, .05)
    for s in (1, -1):
        sl = Surf(lambda u, v: np.stack([(L - u) if s > 0 else u, s * (hw((L - u) if s > 0 else u) - .75 * v), .75 + .75 * v], -1), lv=1.06, vmax=1)
        mb.plates(sl, rows(.2, L - .2, .05, .95, 20, 1), 'HullW', (.06, .1), .06, .06); lo = Surf(lambda u, v: np.stack([(L - u) if s > 0 else u, s * (hw((L - u) if s > 0 else u) - .5 + .5 * v), -.95 + .65 * v], -1), lv=.8, vmax=1)
        mb.plates(lo, rows(.2, L - .2, .06, .94, 22, 1), 'HullG', (.05, .12), .06, .05); sd = pside(s); mb.patch(sd, .3, L - .3, .10, .92, 'Win', 22, 1, .03)
        q = np.linspace(1.5, L - 1.5, 23); mb.boxes(np.stack([q, s * (hw(q) + .06), np.full(23, .22)], 1), (.22, .24, 1.15), 'HullW', ch=.04); mb.boxes(np.stack([q, s * (hw(q) - .55), np.full(23, 1.62)], 1), (.12, .12, .14), 'LCool')
    # grown keel
    n = 12; xs = np.linspace(-1.5, L - 1, 90); dep = lambda t: 1.3 + 6.6 * np.clip(1 - (t + 1.5) / (L + 6), 0, 1)**1.35
    mb.tube(np.stack([xs, 0 * xs, -.95 - dep(xs)], 1), .55 - .32 * (xs + 1.5) / L, 'Grown', 10)
    for s in (1, -1):
        mb.tube(np.stack([xs, s * (hw(xs) - .55), np.full(90, -1.1)], 1), .26, 'Grown', 8)
        for i in range(n):
            a = i * L / n; b = a + L / n; m = (a + b) / 2
            for xa in (a, b):
                t = np.linspace(0, 1, 9); P = np.stack([xa + (m - xa) * t, s * (hw(xa) - .55) * (1 - t)**.8, -1.1 + (-.95 - dep(m) + 1.1) * t**1.15], 1); mb.tube(P, (.13 + .17 * (np.abs(t - .5) * 2)**2) * (1.15 - .4 * xa / L), 'Grown', 7, caps=False)
            mb.boxes([[m, 0, -.95 - dep(m) - .45 + .2 * m / L]], (.55, .18, .18), 'LCyan', ch=.03)
    mb.runs(Surf(lambda u, v: np.stack([L - u, v, np.full_like(u, -.97)], -1), vmax=1), 2, L - 2, -1.6, 1.6, 6, .08, 'Titan', 'u', 4.0, .02)
    # root gate
    mb.boxes([[.4, 0, 2.3]], (1.7, 9.4, .9), 'HullW', ch=.25); mb.boxes([[.4, 4.4, .4], [.4, -4.4, .4]], (2.0, 1.1, 4.8), 'HullW', ch=.25); mb.boxes([[1.32, 0, 2.3]], (.08, 7.4, .3), 'LCyan'); mb.boxes([[-.5, 0, 2.3]], (.08, 7.4, .3), 'LCyan'); mb.boxes([[.4, 4.4, -2.2], [.4, -4.4, -2.2]], (1.3, 1.3, 1.0), 'Gold', ch=.15)
    # tip: observation bulb and axial port
    t = np.linspace(-1.35, 1.35, 15); mb.push(trans(L + .4, 0, .25) @ roty(math.pi / 2)); mb.revolve(np.stack([2.45 * np.cos(t), 2.9 * np.sin(t)], 1), 'WinBig', 40); mb.lathe([(2.5, -.25), (2.75, -.1), (2.75, .1), (2.5, .25)], 'HullW', 40)
    for i in range(10):
        a = i * TAU / 10; mb.tube(np.stack([2.5 * np.cos(t) * math.cos(a), 2.5 * np.cos(t) * math.sin(a), 2.95 * np.sin(t)], 1), .07, 'HullW', 5)
    mb.lathe([(1.25, 2.6), (1.45, 2.8), (1.45, 3.9), (1.1, 4.1), (.8, 4.1), (.8, 3.4), (0, 3.4)], ['HullG', 'HullW', 'HullG', 'Gold', 'HullD', 'HullD'], 32); mb.lathe([(1.47, 3.3), (1.47, 3.5)], 'LGreen', 32); mb.pop()
    mb.cyls([[L - 3, 0, 1.5]], [[L - 3, 0, 5.5]], .09, 'Titan', r2=.05, seg=6); mb.sphere((L - 3, 0, 5.6), .2, 'LRed', 10, 5)
    q = np.linspace(4, L - 6, 26); mb.boxes(np.stack([q, r.uniform(-1.1, 1.1, 26), np.full(26, 1.78)], 1), np.stack([r.uniform(.3, 1.2, 26), r.uniform(.3, .7, 26), r.uniform(.2, .55, 26)], 1), 'HullG', ch=.05)
    return mb


def bridge(mb, x, s, y1, z=.2, num=None, w=1.3):
    """Telescoping boarding bridge with a clamp head."""
    y0 = hw(x) - .1; n = 3; e = np.linspace(y0, y1, n + 1)
    for i in range(n):
        k = 1 - .12 * i; mb.boxes([[x, s * (e[i] + e[i + 1]) / 2, z]], (w * k, e[i + 1] - e[i] + .15, 1.15 * k), 'HullW' if i % 2 == 0 else 'HullG', ch=.1); mb.boxes([[x, s * (e[i] + e[i + 1]) / 2, z + .08]], (w * k + .03, (e[i + 1] - e[i]) * .7, .3), 'LWarm')
    mb.boxes([[x, s * (y1 + .12), z]], (w * 1.35, .35, 1.6), 'HullD', ch=.08); mb.boxes([[x + d, s * (y1 + .2), z + h] for d in (-w * .55, w * .55) for h in (-.62, .62)], (.14, .3, .14), 'LAmber' if num is None else 'LGreen')
    mb.cyls([[x, s * y0, -1.5]], [[x, s * (y1 - .3), z - .55]], .12, 'Grown', r2=.09, seg=6)


def liner_pier():
    mb = common('L')
    for s in (1, -1):
        for i, x in enumerate((12, 24, 36, 48)):
            bridge(mb, x, s, 6.7 if i in (1, 2) else 7.7, .2, i)
        for x in (18, 42):
            for d in (-1.2, 1.2):
                t = np.linspace(0, 1, 9); mb.tube(np.stack([x + d * (1 - t * .6), s * (hw(x) + (7.2 - hw(x)) * t), -.8 - 2.6 * np.sin(t * math.pi * .55)], 1), .24 - .1 * t, 'Grown', 8)
            mb.boxes([[x, s * 7.1, -3.2]], (3.4, .5, .8), 'PaintO', ch=.1)
        for x in (8, 30, 54):
            mb.cyls([[x, s * (hw(x) - .4), 1.4]], [[x, s * (hw(x) - .4), 4.4]], .07, 'HullW', seg=6); mb.boxes([[x, s * (hw(x) - .1), 4.4]], (1.2, .5, .18), 'HullG'); mb.boxes([[x, s * (hw(x) - .05), 4.29]], (1.05, .4, .06), 'LWhite')
    return mb


def cargo_pier():
    mb = common('C'); r = mb.rng; s = 1; x0, x1, y0, y1, z = 7.0, 58.0, 3.4, 13.4, -.6
    mb.boxes([[(x0 + x1) / 2, (y0 + y1) / 2, z - .35]], (x1 - x0, y1 - y0, .7), 'HullG', ch=.1); mb.patch(plane((0, 0, z + .01), (1, 0, 0), (0, 1, 0)), x0 + .1, x1 - .1, y0 + .1, y1 - .1, 'Deck', 1, 1); mb.boxes([[(x0 + x1) / 2, y1 + .03, z - .3]], (x1 - x0 - 1, .06, .16), 'LAmber')
    for x in np.linspace(x0 + 2, x1 - 2, 8):
        mb.tube([[x, y1 - .4, z - .7], [x, y0 + 4, z - 1.7], [x, 1.2, -3.6]], [.16, .22, .3], 'Grown', 7)
    C, S_ = [], []
    for ix in range(17):
        for iy in range(6):
            cx = x0 + 2.2 + ix * 2.85; cy = y0 + 1.5 + iy * 1.42
            if ix in (5, 11):
                continue
            for k in range(int(r.integers(0, 5)) if iy != 3 else 0):
                C.append((cx + r.uniform(-.05, .05), cy, z + .35 + .66 * k)); S_.append((2.5, .62, .62) if r.random() < .8 else (1.2, .62, .62))
                C.append((cx + r.uniform(-.05, .05), cy + .68, z + .35 + .66 * k)); S_.append((2.5, .62, .62))
    mb.boxes(C, S_, 'Cont', ch=.02)
    for x in (22.5, 40.0):
        for y in (y0 + .4, y1 - .4):
            mb.boxes([[x - 1.6, y, z + 2.6], [x + 1.6, y, z + 2.6]], (.35, .35, 5.2), 'PaintO'); mb.boxes([[x, y, z + .5]], (4.2, .5, .5), 'HullD'); mb.boxes([[x, y, z + 3.4]], (3.2, .2, .25), 'PaintO')
        mb.boxes([[x - 1.6, (y0 + y1) / 2 + 2.5, z + 5.3], [x + 1.6, (y0 + y1) / 2 + 2.5, z + 5.3]], (.45, y1 - y0 + 5.5, .55), 'PaintO'); mb.boxes([[x, y0 + 5.5, z + 5.2]], (3.4, 1.6, .7), 'HullW', ch=.1); mb.cyls([[x - .5, y0 + 5.5, z + 2.9], [x + .5, y0 + 5.5, z + 2.9]], [[x - .5, y0 + 5.5, z + 5], [x + .5, y0 + 5.5, z + 5]], .04, 'Titan', seg=4); mb.boxes([[x, y0 + 5.5, z + 2.6]], (2.5, .62, .62), 'Cont', ch=.02); mb.boxes([[x, y0 + 5.5, z + 5.65]], (.3, .3, .2), 'LAmber'); mb.boxes([[x - 1.6, y1 - 1, z + 4.95], [x + 1.6, y1 - 3, z + 4.95]], (.3, .8, .1), 'LWhite')
    for i, x in enumerate((13, 27, 41, 53)):
        bridge(mb, x, -1, 6.4, -.1, None, 1.0)
    for x in (20, 34, 48):
        mb.boxes([[x, -4.8, -2.0]], (1.6, 5.0, .7), 'PaintO', ch=.12); mb.boxes([[x, -7.0, -1.5]], (2.6, .5, 1.8), 'HullD', ch=.1)
    for i in range(3):
        c = (60.5, 5.2 + 3.1 * i, .5); mb.sphere(c, 1.35, 'HullW', 24, 12); mb.cyls([[c[0], c[1], -1.2]], [[c[0], c[1], -.6]], .7, 'Mech', seg=12); mb.boxes([[59, c[1], -.95]], (4.6, 2.9, .5), 'HullG', ch=.1)
    return mb


GATES = [6.5 + 7.6 * i for i in range(7)]


def shuttle_pier():
    mb = common('S')
    for s in (1, -1):
        for i, x in enumerate(GATES):
            y0 = hw(x); mb.boxes([[x, s * (y0 + 4.6), -1.05]], (5.6, 8.6, .35), 'HullG', ch=.1); mb.patch(plane((x, s * (y0 + 4.6), -.865), (1, 0, 0), (0, 1, 0)), -2.7, 2.7, -4.2, 4.2, 'Deck'); q = s * (y0 + 4.6)
            mb.boxes([[x, q, -.85]], (.1, 7.6, .02), 'PaintY'); mb.boxes([[x - 2.55, q, -.85], [x + 2.55, q, -.85]], (.12, 8.2, .02), 'PaintW'); mb.boxes([[x + a, s * (y0 + .6 + 2 * k), -.8] for a in (-2.7, 2.7) for k in range(5)], (.12, .12, .1), 'LGreen' if (i + s) % 3 else 'LAmber')
            mb.text(f'{2 * i + (1 if s > 0 else 2):02d}', 1.3, 'PaintW', trans(x + 1.65, s * (y0 + 7.7), -.85) @ rotz(0 if s < 0 else math.pi)); mb.tube([[x, s * (y0 + 6.5), -1.2], [x, s * (y0 + 2.5), -1.9], [x, s * .8, -3.0]], [.14, .2, .28], 'Grown', 7)
            bridge(mb, x - 1.7, s, y0 + 1.9, .15, 1, .8)
    return mb


def stays():
    """Cable stays from the spire to the pier, built in hub space for angle 0."""
    mb = MB(210); R = BASE
    for i, x in enumerate((9, 18, 27, 36, 45, 54, 62)):
        zt = 60.6 - .55 * i
        for s in (1, -1):
            p = R @ np.array([x, s * (hw(x) - .35), 1.6, 1]); mb.cyls([[3.1, s * .5, zt]], [p[:3]], .055, 'Cable', seg=5, caps=False); mb.boxes([p[:3]], (.5, .3, .4), 'HullD', ch=.05)
            q = np.array([3.1, s * .5, zt]); d = p[:3] - q; mb.boxes([q + d * k for k in (.35, .65, .9)], (.09, .09, .09), 'LCool')
    return mb.mesh('PIER_Stays')


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('40_PIERS', sp)
    me = {'L': liner_pier().mesh('PIER_Liner', 35), 'C': cargo_pier().mesh('PIER_Cargo', 35), 'S': shuttle_pier().mesh('PIER_Shuttle', 35)}; st = stays()
    for a, k, n in PIERS:
        A = rotz(math.radians(a)); obj(f'PIER_{n}', me[k], c, A @ BASE, root); obj(f'PIER_{n}_Stays', st, c, A, root)
        mb = MB(1); flip = rotz(math.pi / 2 if math.cos(math.radians(a - 270)) > -.1 else -math.pi / 2)
        mb.boxes([[3.6, 0, 1.68]], (3.2, 3.0, .10), 'PaintN'); mb.push(trans(3.6, 0, 1.76) @ flip); mb.text(n, 3.4, 'PaintW', np.eye(4)); mb.pop()
        for s in (1, -1):
            mb.push(trans(1.33, s * 4.4, 1.2) @ rotz(math.pi / 2) @ rotx(math.pi / 2)); mb.text(n, 1.1, 'PaintN', np.eye(4)); mb.pop()
        obj(f'PIER_{n}_Sign', mb.mesh(f'PIER_{n}_Sign'), c, A @ BASE, root)
