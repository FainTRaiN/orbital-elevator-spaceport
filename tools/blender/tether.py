"""Tether shaft, grown root lattice, climber terminal, climbers."""
import bpy, math
import numpy as np
import kit, env
from kit import *

ZR = np.array([-156, -132, -102, -72, -46, -28, -16.0]); RR = np.array([10.4, 10.9, 12.9, 17.0, 23.0, 29.5, 35.0])
rf = curve_interp(ZR, RR)
ZT = -156.0


def seg_mesh():
    L = 20.0; mb = MB(11)
    for i in range(8):
        a = (i + 0.5) * TAU / 8; mb.push(rotz(a))
        mb.boxes([[4.3, 0, -L / 2]], (0.16, 1.7, L), 'Ribbon', bottom=False)
        mb.boxes([[4.3, 0.92, -L / 2], [4.3, -0.92, -L / 2]], (0.3, 0.14, L), 'Titan', bottom=False)
        mb.pop()
    for i in range(4):
        mb.push(rotz(i * TAU / 4))
        mb.boxes([[5.25, 0, -L / 2]], (0.5, 0.26, L), 'HullW', bottom=False); mb.boxes([[5.52, 0, -L / 2]], (0.1, 0.62, L), 'Titan', bottom=False)
        mb.pop()
    mb.cyls([[0, 0, -L]], [[0, 0, 0]], 1.25, 'Gold', seg=14, caps=False); mb.cyls([[0, 0, -L * .97]], [[0, 0, -L * .03]], 1.45, 'HullD', seg=14, caps=False)
    for k, (z, w) in enumerate(((0, 1.1), (-L / 2, 0.45))):
        mb.lathe([(4.75, z - w / 2), (5.05, z - w / 2), (5.05, z + w / 2), (4.75, z + w / 2), (4.75, z - w / 2)], 'HullW' if k == 0 else 'Mech', 32)
        for i in range(8):
            a = i * TAU / 8; c, s = math.cos(a), math.sin(a)
            mb.cyls([[1.2 * c, 1.2 * s, z]], [[4.8 * c, 4.8 * s, z]], 0.13, 'Mech', seg=6, caps=False)
    a = np.arange(8) * TAU / 8
    p = lambda t, z, r=4.85: np.stack([r * np.cos(t), r * np.sin(t), np.full(len(t), float(z))], 1)
    d = TAU / 8
    mb.cyls(np.concatenate([p(a, 0), p(a, -10)]), np.concatenate([p(a + d, -10), p(a + d, -20)]), 0.07, 'Titan', seg=5, caps=False)
    mb.cyls(np.concatenate([p(a, 0), p(a, -10)]), np.concatenate([p(a - d, -10), p(a - d, -20)]), 0.07, 'Titan', seg=5, caps=False)
    q = p(a + d / 2, 0, 5.12); mb.boxes(q, (0.26, 0.26, 0.42), 'LCool', np.stack([kit.rotz(x)[:3, :3] for x in a + d / 2]))
    return mb.mesh('TETHER_Segment')


def shaft(c, root):
    me = seg_mesh()
    for i in range(75):
        obj(f'TETHER_Seg_{i:03d}', me, c, trans(0, 0, -52 - 20 * i), root)
    z0 = -52 - 20 * 75; ze = -(env.D - env.RE)
    mb = MB(12)
    for i in range(8):
        a = (i + .5) * TAU / 8; mb.cyls([[4.3 * math.cos(a), 4.3 * math.sin(a), z0]], [[2.0 * math.cos(a), 2.0 * math.sin(a), ze]], 0.95, 'Ribbon', r2=0.8, seg=5, caps=False)
    mb.cyls([[0, 0, z0]], [[0, 0, ze]], 2.6, 'HullD', r2=1.5, seg=8, caps=False)
    zz = []; z = z0
    while z > ze + 40:
        zz.append(z); z -= 46 + 0.030 * abs(z)
    zz = np.array(zz); s = np.maximum(0.9, np.abs(zz) * 2.0e-4)
    n = len(zz); C = np.zeros((n, 3)); C[:, 2] = zz
    mb.boxes(C, np.stack([s * 5.4, s * 5.4, s * 1.3], 1), 'LCool', np.repeat(kit.rotz(0.6)[None, :3, :3], n, 0))
    obj('TETHER_Far', mb.mesh('TETHER_Far'), c, np.eye(4), root)


def lattice(c, root):
    z = np.linspace(-156, -16, 1500); r = rf(z)
    w = np.concatenate([[0], np.cumsum(0.5 * (1 / r[1:] + 1 / r[:-1]) * np.diff(z))]) * 0.56; w = w - w[-1]
    N = 16; dn = math.pi / N; K = int(-w[0] / dn)
    ws = np.linspace(w[0], 0, 8 * K + 1); zs = np.interp(ws, w, z); rs = rf(zs)
    d = np.abs(((ws / dn) + 0.5) % 1.0 - 0.5)          # distance to a crossing, in node spacings
    fl = 1 + 0.75 * np.exp(-(d / 0.17)**2)
    th = (0.17 + 0.0255 * rs)
    mb = MB(21)
    for i in range(2):
        for s in (1, -1):
            a = i * TAU / N + s * ws
            mb.tube(np.stack([rs * np.cos(a), rs * np.sin(a), zs], 1), th * fl, 'Grown', 12, rnd=0.5)
    w2 = np.linspace(w[0], 0, 5 * K + 1); z2 = np.interp(w2, w, z); r2 = rf(z2) - 0.9 - 0.012 * rf(z2)
    for i in range(6):
        for s in (1, -1):
            a = (i + 0.5) * TAU / 48 + s * w2
            mb.tube(np.stack([r2 * np.cos(a), r2 * np.sin(a), z2], 1), 0.075 + 0.0042 * r2, 'Titan', 5)
    k = np.arange(1, K + 1); wn = -k * dn; zn = np.interp(wn, w, z); rn = rf(zn); tn = 0.17 + 0.0255 * rn
    P, S_, R_ = [], [], []
    for j in range(len(k)):
        for i in range(2):
            a = i * TAU / N + (k[j] % 2) * dn; q = rn[j] + tn[j] * 1.62
            P.append((q * math.cos(a), q * math.sin(a), zn[j])); S_.append((0.14, tn[j] * 0.62, tn[j] * 1.5)); R_.append(kit.rotz(a)[:3, :3])
    mb.boxes(P, S_, 'LCyan', np.array(R_), ch=0.05)
    me = mb.mesh('ROOT_Lattice', 40)
    for i in range(8):
        obj(f'ROOT_Lattice_{i}', me, c, rotz(i * TAU / 8), root)
    # clamp hoops
    mb = MB(22)
    for j, (zz, h, t) in enumerate(((-124, 1.6, .5), (-90, 1.8, .6), (-60, 2.0, .7), (-37, 2.2, .8))):
        R = float(rf(zz)); a, b = R - 1.0 - t, R + 0.9 + t * .5
        mb.lathe([(a, zz - h / 2), (b - .3, zz - h / 2), (b, zz - h / 2 + .3), (b, zz + h / 2 - .3), (b - .3, zz + h / 2), (a, zz + h / 2), (a, zz - h / 2)], ['HullD', 'HullW', 'HullW', 'HullW', 'HullD', 'Mech'], 128)
        mb.lathe([(b + .03, zz - .12), (b + .03, zz + .12)], 'LCyan', 128)
        sf = cone(b, zz - h / 2 + .3, b, zz + h / 2 - .3); mb.plates(sf, rows(0, TAU, 0.05, (h - .6) * .32, 48, 1), 'HullG', (.05, .1), .05, .05); mb.plates(sf, rows(0, TAU, (h - .6) * .68, h - .65, 48, 1), 'HullW', (.05, .14), .05, .05)
        n = 16; ang = np.arange(n) * TAU / n; mb.boxes(np.stack([(b - .1) * np.cos(ang), (b - .1) * np.sin(ang), np.full(n, zz)], 1), (.9, 1.5 + j * .3, h * 1.35), 'Gold', np.stack([kit.rotz(x)[:3, :3] for x in ang]), ch=.12)
    obj('ROOT_Hoops', mb.mesh('ROOT_Hoops'), c, np.eye(4), root)


def mouth(c, root):
    mb = MB(23); z = ZT
    prof = [(9.2, z - 5), (11.4, z - 6.2), (12.9, z - 4.4), (13.2, z + 1.0), (12.2, z + 3.2), (9.6, z + 3.4), (9.2, z + 2.4), (9.2, z - 5)]
    mb.lathe(prof, ['HullG', 'HullW', 'HullW', 'HullW', 'HullG', 'HullD', 'HullD'], 128)
    sf = cone(*prof[2], *prof[3]); mb.plates(sf, split(mb.rng, 0, TAU, .1, sf.vmax * .42, sf.lu, 1, 3.4, 1.2), 'HullW', (.06, .2), .05, .06); mb.plates(sf, split(mb.rng, 0, TAU, sf.vmax * .62, sf.vmax - .1, sf.lu, 1, 2.6, 1.0), 'HullG', (.06, .2), .05, .06)
    mb.patch(sf, 0, TAU, sf.vmax * .45, sf.vmax * .59, 'Win', 128, 1, .05)
    s2 = cone(*prof[1], *prof[2]); mb.patches(s2, rows(0, TAU, .5, 1.9, 48, 1)[::2], 'PaintY', .03); mb.patches(s2, rows(0, TAU, .5, 1.9, 48, 1)[1::2], 'PaintK', .03)
    s3 = cone(*prof[0], *prof[1]); mb.patches(s3, rows(0, TAU, .7, 1.2, 96, 1)[::3], 'LWhite', .05)
    mb.lathe([(9.15, z + 1.6), (9.15, z + 0.9)], 'LCyan', 96); mb.lathe([(9.15, z - 3.2), (9.15, z - 3.9)], 'LCyan', 96)
    for i in range(8):
        mb.push(rotz((i + .5) * TAU / 8)); mb.boxes([[13.6, 0, z - 1.4]], (1.5, 2.3, 5.6), 'HullD', ch=.3); mb.boxes([[14.4, 0, z - 1.4]], (.3, 1.2, 3.8), 'Gold', ch=.08); mb.boxes([[14.2, 0, z - 4.5]], (.7, .7, .5), 'LRed' if i % 2 else 'LWhite'); mb.pop()
    obj('ROOT_Mouth', mb.mesh('ROOT_Mouth'), c, np.eye(4), root)


def terminal(c, root):
    """Lit concourse levels inside the lattice."""
    mb = MB(24)
    lv = [(-26.0, 10.0, 25.5), (-38.5, 9.6, 19.2), (-50.5, 9.3, 15.2)]
    for z, ri, ro in lv:
        mb.lathe([(ri, z - .9), (ro - 1.2, z - .9), (ro, z - .2), (ro, z + .3), (ro - .3, z + .55), (ri, z + .55), (ri, z - .9)], ['HullG', 'HullW', 'HullW', 'HullW', 'Deck', 'HullD'], 96)
        mb.lathe([(ro + .03, z - .12), (ro + .03, z + .2)], 'LWarm', 96)
        mb.lathe([(ro - 2.6, z + .55), (ro - 2.6, z + 3.9)], 'WinBig', 96); mb.lathe([(ro - 1.9, z + 3.9), (ro - 1.9, z + 4.3), (ri, z + 4.7)], ['HullW', 'HullW'], 96); mb.lathe([(ro - 2.6, z + 3.9), (ro - 1.9, z + 3.9)], 'HullD', 96)
        mb.lathe([(ri + .2, z - .95), (ro - 2.4, z - .95)], 'LBayWarm', 96)
        n = 24; a = np.arange(n) * TAU / n; mb.cyls(np.stack([(ro - 2.45) * np.cos(a), (ro - 2.45) * np.sin(a), np.full(n, z + .5)], 1), np.stack([(ro - 2.45) * np.cos(a), (ro - 2.45) * np.sin(a), np.full(n, z + 4)], 1), .13, 'HullW', seg=6, caps=False)
        n = 60; a = np.sort(mb.rng.uniform(0, TAU, n)); q = mb.rng.uniform(ro - 1.9, ro - .5, n); mb.boxes(np.stack([q * np.cos(a), q * np.sin(a), np.full(n, z + .65)], 1), (.12, .12, .2), 'HullW')
        for i in range(8):
            mb.push(rotz(i * TAU / 8)); mb.boxes([[(6.4 + ri) / 2 + .2, 0, z + 1.6]], (ri - 5.6, 1.9, 1.9), 'HullW', ch=.25); mb.boxes([[(6.4 + ri) / 2 + .2, 0, z + 1.7]], (ri - 6.2, 1.96, .6), 'LWarm'); mb.pop()
            mb.push(rotz((i + .5) * TAU / 8)); R = float(rf(z)); mb.cyls([[ro - .6, 0, z]], [[R - .2, 0, z + 1.8]], .35, 'Grown', r2=.7, seg=8); mb.cyls([[ro - .6, 0, z]], [[R - .2, 0, z - 2.8]], .3, 'Grown', r2=.6, seg=8); mb.pop()
    # guide sleeve between levels
    for z0, z1 in ((-62, -51.8), (-49, -39.8), (-37, -27.3), (-24, -14)):
        sf = cone(8.9, z0, 8.9, z1); mb.lathe([(8.9, z0), (8.9, z1)], 'HullD', 64); mb.lathe([(8.5, z1), (8.5, z0)], 'Mech', 64)
        mb.plates(sf, split(mb.rng, 0, TAU, .1, sf.vmax - .1, sf.lu, 1, 2.8, 2.6), 'HullW', (.08, .3), .1, .08)
        for i in range(8):
            mb.patch(sf, (i + .43) * TAU / 8, (i + .57) * TAU / 8, .4, sf.vmax - .4, 'LWarm', 2, 1, .34)
    obj('ROOT_Terminal', mb.mesh('ROOT_Terminal'), c, np.eye(4), root)


def climber_mesh():
    """Ring-shaped express car: eight decks around the tether."""
    mb = MB(31); prof = [(6.1, -11.2), (6.9, -11.4), (8.0, -8.8), (8.7, -5.6), (8.9, -2.0), (8.9, 3.4), (8.6, 6.6), (7.8, 9.6), (6.9, 11.6), (6.1, 11.3)]
    for i in range(len(prof) - 1):
        a, b = prof[i], prof[i + 1]; sf = cone(*a, *b); mb.lathe([a, b], 'HullG' if i in (0, 8) else 'HullD', 96)
        if 1 <= i <= 7:
            n = 24; h = sf.vmax
            mb.plates(sf, rows(0, TAU, .04, h * .30, n, 1), 'HullW', (.12, .16), .03, .06, 1.4); mb.plates(sf, rows(0, TAU, h * .62, h - .04, n, 1), 'HullW', (.12, .16), .03, .06, 1.4)
            mb.patch(sf, 0, TAU, h * .31, h * .61, 'Win' if i in (2, 3, 4, 5) else 'HullD', 96, 1, .07)
    mb.lathe([(6.1, 11.3), (6.1, -11.2)], 'Mech', 64)
    s = cone(8.9, -2, 8.9, 3.4); mb.lathe([(9.10, 2.5), (9.10, 3.0)], 'PaintN', 96); mb.lathe([(9.11, 2.2), (9.11, 2.32)], 'Gold', 96)
    mb.lathe([(7.05, 11.62), (6.55, 11.75)], 'LWhite', 64); mb.lathe([(6.5, -11.5), (7.0, -11.55)], 'LAmber', 64)
    for i in range(8):
        mb.push(rotz((i + .5) * TAU / 8))
        mb.boxes([[9.1, 0, -.2]], (1.0, 1.3, 13.5), 'HullG', ch=.3); mb.boxes([[9.65, 0, -.2]], (.16, .5, 11.5), 'Gold' if i % 2 else 'HullW', ch=.05); mb.boxes([[9.3, 0, 7.1]], (.7, .8, 1.0), 'HullD', ch=.15)
        mb.boxes([[9.45, 0, 7.75]], (.4, .5, .3), 'LWhite'); mb.boxes([[9.45, 0, -7.2]], (.4, .5, .3), 'LRed'); mb.pop()
    for i in range(4):
        mb.push(rotz(i * TAU / 4 + .32) @ trans(9.13, 0, -3.8) @ rotz(math.pi / 2) @ rotx(math.pi / 2)); mb.text('01', 2.2, 'PaintN', np.eye(4)); mb.pop()
    return mb.mesh('CLIMBER_Car')


CLIMB_Z = (-78.0, -196.0, -430.0, -900.0)


def climbers(c, root):
    me = climber_mesh()
    for i, z in enumerate(CLIMB_Z):
        obj(f'CLIMBER_{i + 1}', me, c, trans(0, 0, z) @ rotz(.2 * i), root)


def build():
    root = kit.obj('PORT_ROOT', None, coll('SPACEPORT')); c = coll('10_TETHER', coll('SPACEPORT'))
    shaft(c, root); lattice(c, root); mouth(c, root); terminal(c, root); climbers(c, root)
