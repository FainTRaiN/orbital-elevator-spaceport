"""Prograde launch rail (east) and retrograde capture rail (west): the port's runway."""
import bpy, math
import numpy as np
import kit
from kit import *

ZR = 19.6; XE = 238.0; XW = 200.0


def hoop(mb, x, R, zc, w, t, lamp, gap=0.0, n=8, gold=True):
    """Octagonal accelerator hoop around the track axis (normal = +X)."""
    a = np.arange(n + 1) * TAU / n + TAU / (2 * n); p = lambda r, d: np.stack([np.full(n + 1, x + d), r * np.cos(a), zc + r * np.sin(a)], 1)
    A, B, C, D_ = p(R - t / 2, -w / 2), p(R + t / 2, -w / 2), p(R + t / 2, w / 2), p(R - t / 2, w / 2)
    for i in range(n):
        for q0, q1, m in ((A, B, 'HullG'), (B, C, 'HullW'), (C, D_, 'HullG'), (D_, A, 'HullD')):
            mb.add(np.stack([q0[i], q1[i], q1[i + 1], q0[i + 1]]), [[0, 1, 2, 3]], m, None, .5)
    ri = R - t / 2 - .02; I, J = p(ri, -.09 * w - .05), p(ri, .09 * w + .05)
    for i in range(n):
        mb.add(np.stack([J[i], I[i], I[i + 1], J[i + 1]]), [[0, 1, 2, 3]], lamp, None, .5)
    F = np.stack([np.stack([np.full(n, 0.0), np.cos(a[:-1]), np.sin(a[:-1])], 1)], 0)[0]
    Rm = np.stack([np.broadcast_to([1., 0, 0], (n, 3)), np.stack([np.zeros(n), -np.sin(a[:-1]), np.cos(a[:-1])], 1), np.stack([np.zeros(n), np.cos(a[:-1]), np.sin(a[:-1])], 1)], -1)
    mb.boxes(np.stack([np.full(n, x), R * np.cos(a[:-1]), zc + R * np.sin(a[:-1])], 1), (w * 1.5, t * 1.5, t * 1.5), 'Gold' if gold else 'HullD', Rm, ch=.1)


def track(mb, x0, x1, step=6.0, taper=True):
    """Twin magnet girders on a tapering truss; symmetric in the sign of travel."""
    n = int(round((x1 - x0) / step)); x = np.linspace(x0, x1, n + 1); L = x1 - x0
    for s in (1, -1):
        mb.boxes([[(x0 + x1) / 2, s * 2.3, ZR - .55]], (L, 1.0, 1.15), 'HullD'); top = plane((0, s * 2.3, ZR + .03), (1, 0, 0), (0, 1, 0)); mb.plates(top, rows(x0 + .1, x1 - .1, -.48, .48, int(L / 3.2), 1), 'HullW', (.06, .10), .06, .05)
        out = plane((0, s * 2.8, ZR - 1.1), (-s, 0, 0), (0, 0, 1)); u0, u1 = sorted((-s * x0, -s * x1)); mb.plates(out, rows(u0 + .1, u1 - .1, .06, .52, int(L / 3.2), 1), 'HullG', (.05, .1), .06, .05); mb.plates(out, rows(u0 + .1, u1 - .1, .72, 1.08, int(L / 3.2), 1), 'HullW', (.05, .1), .06, .05)
        mb.boxes([[(x0 + x1) / 2, s * 2.86, ZR - .48]], (L - 1, .05, .10), 'LCyan'); mb.boxes([[(x0 + x1) / 2, s * 1.74, ZR - .2]], (L - 1, .16, .28), 'LCyan'); mb.boxes([[(x0 + x1) / 2, s * 1.68, ZR - .75]], (L, .3, .5), 'Gold')
        q = np.arange(x0 + 1, x1, 2.0); mb.boxes(np.stack([q, np.full(len(q), s * 3.05), np.full(len(q), ZR + .12)], 1), (.16, .16, .16), 'LWhite')
    q = np.arange(x0 + 1.5, x1, 3.0); mb.boxes(np.stack([q, 0 * q, np.full(len(q), ZR - .85)], 1), (1.1, 3.4, .16), 'Mech'); mb.boxes(np.stack([q, 0 * q, np.full(len(q), ZR - .75)], 1), (.9, .16, .08), 'LAmber')
    dep = 2.6 + (4.6 * (1 - (x - x0) / L)**1.2 if taper else 0 * x)
    rails = np.stack([np.stack([x, np.full(n + 1, 2.3), np.full(n + 1, ZR - 1.2)], 1), np.stack([x, np.full(n + 1, -2.3), np.full(n + 1, ZR - 1.2)], 1), np.stack([x, 0 * x, ZR - 1.2 - dep], 1)])
    mb.truss(rails, .22, .11, 'HullG', 7, 5, mat2='Titan'); mb.boxes(rails[2] + [0, 0, -.3], (.4, .16, .16), 'LCool')


def east():
    mb = MB(301); x0 = 52.0; track(mb, x0, XE)
    xs = []; x = 74.0; d = 9.0
    while x < XE - 6:
        xs.append(x); x += d; d *= 1.055
    for i, xx in enumerate(xs):
        hoop(mb, xx, 6.2, ZR + 2.4, 1.0, .75, 'LCyan'); mb.boxes([[xx, 3.6, ZR - 1.2], [xx, -3.6, ZR - 1.2]], (1.4, 2.6, .9), 'HullD', ch=.1)
    # breech housing
    mb.boxes([[59, 5.0, ZR + 1.6], [59, -5.0, ZR + 1.6]], (15, 1.6, 7.2), 'HullW', ch=.5); mb.boxes([[59, 0, ZR + 5.7]], (15, 10.4, 1.4), 'HullW', ch=.4)
    for s in (1, -1):
        w = plane((59, s * 5.82, ZR + 1.6), (-s, 0, 0), (0, 0, 1)); mb.plates(w, split(mb.rng, -7, 7, -3.2, 3.0, 1, 1, 3.6, 1.8), 'HullW', (.06, .2), .06, .06); mb.patch(w, -6.6, 6.6, .3, 1.1, 'Win', 1, 1, .24)
        mb.push(trans(59, s * 6.1, ZR - .7) @ rotz(0 if s < 0 else math.pi) @ rotx(math.pi / 2)); mb.text('LAUNCH 01', 1.5, 'PaintN', np.eye(4)); mb.pop(); mb.boxes([[66.55, s * 4.0, ZR + 2]], (.1, .22, 5.6), 'LCyan')
    t = plane((59, 0, ZR + 6.42), (1, 0, 0), (0, 1, 0)); mb.plates(t, split(mb.rng, -7.2, 7.2, -4.9, 4.9, 1, 1, 3.6, 2.6), 'HullW', (.06, .2), .06, .06); mb.greeble(t, -6, 6, -3.5, 3.5, 40, 'Mech', (.3, 1.2), (.2, .8), .04, .15); mb.boxes([[66.55, 0, ZR + 4.9]], (.1, 7.8, .22), 'LCyan'); mb.boxes([[60, 0, ZR + 4.96]], (12, 5, .08), 'LBay')
    # muzzle
    for i in range(4):
        a = (i + .5) * TAU / 4; mb.push(trans(XE, 0, ZR + 2.4) @ rotx(a)); q = np.linspace(0, 1, 14); mb.tube(np.stack([-3 + 15 * q, 0 * q, 6.3 + 2.8 * q**2.2], 1), .5 * (1 - q)**.6 + .06, 'HullW', 8); mb.boxes([[12.1, 0, 9.1]], (.4, .4, .4), 'LRed' if i % 2 else 'LWhite'); mb.pop()
    for k in range(6):
        mb.boxes([[XE - 22 + 3 * k, 0, ZR - .55]], (.7, 3.2, .06), 'PaintY')
    return mb.mesh('RAIL_East', 35)


def west():
    """Mirrored track whose outer half opens into a capture funnel."""
    mb = MB(302); mb.push(scl(-1, 1, 1)); x0 = 52.0; track(mb, x0, XW)
    n = 11
    for i in range(n):
        t = i / (n - 1); xx = 92 + (XW + 34 - 92) * t**.92; R = 6.2 + 12.5 * t**1.9; hoop(mb, xx, R, ZR + 2.4, 1.0 + .3 * t, .7 + .2 * t, 'LGreen' if t < .35 else 'LAmber', n=8 if t < .5 else 12, gold=t < .5)
    q = np.linspace(0, 1, 40); xx = 92 + (XW + 34 - 92) * q**.92; R = 6.5 + 12.5 * q**1.9
    for k in range(4):
        a = (k + .5) * TAU / 4; mb.tube(np.stack([xx, R * np.cos(a) * 1.0, ZR + 2.4 + R * np.sin(a)], 1), .34 - .12 * q, 'Grown', 8)
    mb.boxes([[58, 5.0, ZR + 1.2], [58, -5.0, ZR + 1.2]], (12, 1.6, 6.2), 'HullW', ch=.5); mb.boxes([[58, 0, ZR + 5.0]], (12, 10.4, 1.3), 'HullW', ch=.4); mb.boxes([[64.05, 0, ZR + 4.2]], (.1, 7.8, .2), 'LGreen'); mb.boxes([[58, 0, ZR + 4.3]], (10, 5, .08), 'LBay')
    mb.pop()
    for s in (1, -1):
        mb.push(trans(-58, s * 5.85, ZR - .4) @ rotz(0 if s < 0 else math.pi) @ rotx(math.pi / 2)); mb.text('ARRIVAL 02', 1.4, 'PaintN', np.eye(4)); mb.pop()
    return mb.mesh('RAIL_West', 35)


def rail_stays():
    mb = MB(303)
    for sx, xs in ((1, (78, 100, 122, 146, 170, 196, 222)), (-1, (76, 96, 118, 140, 164, 190))):
        for i, x in enumerate(xs):
            for s in (1, -1):
                q = np.array([sx * 3.0, s * .6, 61.5 - .45 * i]); p = np.array([sx * x, s * 2.9, ZR + .1]); mb.cyls([q], [p], .06, 'Cable', seg=5, caps=False); mb.boxes([p], (.7, .4, .5), 'HullD', ch=.05); mb.boxes([q + (p - q) * k for k in (.25, .45, .65, .85)], (.1, .1, .1), 'LCool')
    return mb.mesh('RAIL_Stays')


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('50_RAILS', sp)
    obj('RAIL_East', east(), c, np.eye(4), root); obj('RAIL_West', west(), c, np.eye(4), root); obj('RAIL_Stays', rail_stays(), c, np.eye(4), root)
