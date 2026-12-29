"""Control gallery: the glazed deck on the spire, staffed by people and AI attendants, at true human scale."""
import bpy, math
import numpy as np
import kit
from kit import *

ZF = 52.6                                   # main floor
GLASS = [(10.4, 50.75), (11.45, 51.2), (12.05, 52.0), (12.3, 53.0), (12.25, 54.0), (11.85, 55.0), (11.1, 55.85), (10.1, 56.35)]
M_ = .1                                     # metres -> BU


def loft(mb, S, mat, n=14, rnd=None):
    """S: (z, cx, rx, ry) ellipse stack, metres."""
    S = np.asarray(S, float); a = np.linspace(0, TAU, n + 1); X = np.stack([S[None, :, 1] + S[None, :, 2] * np.cos(a)[:, None], S[None, :, 3] * np.sin(a)[:, None], np.broadcast_to(S[None, :, 0], (n + 1, len(S)))], -1)
    mb.grid(X, mat, rnd=rnd); mb.add(X[:n, -1], np.arange(n)[None], mat, None, rnd); mb.add(X[:n, 0], np.arange(n)[::-1][None], mat, None, rnd)


def egg(mb, c, r, mat, n=14, k=8, rnd=None):
    t = np.linspace(-math.pi / 2 + .12, math.pi / 2 - .12, k); loft(mb, np.stack([c[2] + r[2] * np.sin(t), np.full(k, c[0]), r[0] * np.cos(t), r[1] * np.cos(t)], 1), mat, n, rnd)


def human(mb, M, pose='stand', coat=False, h=1.75):
    r = mb.rng; c1, c2 = r.random(), r.random(); mb.push(M @ scl(M_ * h / 1.75)); sit = pose == 'sit'; dz = -.42 if sit else 0
    for s in (1, -1):
        if sit:
            leg = [(0, s * .09, .50), (.42, s * .10, .52), (.40, s * .10, .10)]
        else:
            leg = [(0, s * .085, .92), (.025, s * .095, .49), (-.02, s * .10, .07)]
        mb.tube(leg, [.088, .064, .046], 'Cloth', 10, rnd=c2); mb.boxes([[leg[2][0] + .06, leg[2][1], .045]], (.27, .10, .09), 'PaintK', ch=.03)
    T = [(.84, 0, .10, .15), (.95, 0, .125, .175), (1.08, .005, .105, .145), (1.22, .01, .118, .168), (1.36, .005, .124, .195), (1.44, -.005, .102, .205), (1.49, -.01, .07, .125), (1.525, -.003, .054, .058)]
    T = np.array(T); T[:, 0] += dz; loft(mb, T, 'Cloth', 18, c1)
    if coat:
        K = np.array([(.52, 0, .185, .235), (.80, 0, .165, .215), (1.06, 0, .13, .175), (1.30, 0, .14, .205), (1.42, -.005, .12, .222), (1.50, -.01, .078, .11)]); K[:, 0] += dz; loft(mb, K, 'Cloth', 18, c1)
    loft(mb, [(1.51 + dz, .004, .047, .05), (1.585 + dz, .012, .045, .05)], 'Skin', 12, .5); egg(mb, (.022, 0, 1.655 + dz), (.094, .074, .118), 'Skin', rnd=c2); egg(mb, (.002, 0, 1.685 + dz), (.100, .083, .104), 'Hair', rnd=c1)
    if r.random() < .4:
        egg(mb, (-.085, 0, 1.62 + dz), (.055, .06, .10), 'Hair', rnd=c1)
    for s in (1, -1):
        sh = (-.005, s * .205, 1.425 + dz); P = {'stand': [sh, (-.025, s * .255, 1.15), (.05, s * .245, .90)], 'fold': [sh, (.02, s * .27, 1.16), (.19, -s * .07, 1.21 + .03 * s)], 'point': [sh, (.17, s * .26, 1.27), (.42, s * .20, 1.33)] if s > 0 else [sh, (-.03, s * .27, 1.15), (.07, s * .22, .92)], 'type': [sh, (.10, s * .25, 1.16), (.36, s * .15, 1.12)], 'sit': [sh, (.08, s * .24, .74), (.38, s * .14, .74)]}[pose]
        mb.tube(P, [.056, .044, .033], 'Cloth', 10, rnd=c1); w = P[2]; mb.boxes([[w[0] + (.03 if pose != 'stand' else 0), w[1], w[2] - (.0 if pose != 'stand' else .05)]], (.09, .05, .05) if pose != 'stand' else (.05, .05, .11), 'Skin', ch=.02)
    mb.pop()


def robot(mb, M, h=1.62):
    mb.push(M @ scl(M_ * h / 1.62)); loft(mb, [(.10, 0, .10, .13), (.22, 0, .135, .17), (.52, 0, .115, .145), (.86, 0, .10, .13), (1.02, 0, .12, .165), (1.20, 0, .135, .20), (1.30, 0, .11, .185), (1.36, 0, .05, .06), (1.41, 0, .045, .05)], 'Grown', 24, .5); egg(mb, (.01, 0, 1.51), (.105, .095, .125), 'Grown', 20, 12, .5)
    mb.boxes([[.092, 0, 1.52]], (.035, .13, .085), 'PaintK', ch=.012); mb.boxes([[.112, .035, 1.525], [.112, -.035, 1.525]], (.006, .03, .012), 'LCyan'); mb.lathe([(.148, .215), (.150, .24)], 'LCyan', 24); mb.boxes([[.132, 0, 1.16]], (.012, .05, .05), 'LCyan')
    for s in (1, -1):
        mb.tube([(0, s * .215, 1.24), (.02, s * .25, 1.0), (.12, s * .22, .80)], [.038, .032, .026], 'Grown', 10, rnd=.5); mb.boxes([[0, s * .212, 1.25]], (.09, .05, .09), 'HullD', ch=.015)
    mb.pop()


def console(mb, M, w=1.9, lit='LHolo'):
    """Curved-front desk with two raked displays (metres)."""
    mb.push(M @ scl(M_)); mb.boxes([[0, 0, .52]], (.62, w, 1.04), 'HullD', ch=.05); mb.boxes([[-.02, 0, 1.06]], (.78, w * 1.03, .05), 'HullW', ch=.02); mb.boxes([[.32, 0, .4]], (.02, w * .9, .04), 'LCyan')
    for s in (-1, 1):
        mb.push(trans(.12, s * w * .24, 1.34) @ rotz(s * .16) @ roty(-.28)); mb.boxes([[0, 0, 0]], (.025, w * .43, .46), 'PaintK', ch=.01); mb.boxes([[-.018, 0, 0]], (.008, w * .40, .42), lit); mb.pop()
    mb.boxes([[-.16, 0, 1.09]], (.24, w * .7, .012), 'LHolo2'); mb.pop()


def holo_port(mb, c, s):
    """Miniature of the port itself, drawn in light."""
    mb.push(trans(*c) @ scl(s)); L = 'LHolo'
    for R, z, t in ((130, 0, 1.6), (122.5, 0, .5), (138, 9, .5), (138, -9, .5), (54, 17, .9), (40, 9, .6), (28, 18, .5), (28, 26, .5), (12, 54, .7)):
        mb.torus(R, t, L, 96, 5, z)
    for i in range(6):
        a = i * TAU / 6 - .13; mb.cyls([[33 * math.cos(a), 33 * math.sin(a), 0]], [[122 * math.cos(a), 122 * math.sin(a), 0]], .8, L, seg=5)
    for a in (45, 90, 135, 225, 270, 315):
        t = math.radians(a); d = np.array([math.cos(t), math.sin(t), 0]); mb.cyls([d * 53 + [0, 0, 17]], [d * 119 + [0, 0, 23]], .9, L, seg=5)
        for k in (72, 88, 104):
            n = np.array([-d[1], d[0], 0]); mb.boxes([d * k + n * 7 + [0, 0, 19], d * k - n * 7 + [0, 0, 19]], (3.5, 3.5, 2), 'LHoloA', np.repeat(kit.rotz(t)[None, :3, :3], 2, 0))
    mb.cyls([[52, 0, 19]], [[238, 0, 19]], .9, L, seg=5); mb.cyls([[-52, 0, 19]], [[-200, 0, 19]], .9, L, seg=5)
    zz = np.linspace(-156, -16, 9); from tether import rf
    for z in zz:
        mb.torus(float(rf(z)), .5, L, 32, 4, z)
    for i in range(12):
        a = i * TAU / 12; q = np.linspace(-156, -16, 14); mb.tube(np.stack([rf(q) * np.cos(a + q * .012), rf(q) * np.sin(a + q * .012), q], 1), .45, L, 4)
    mb.cyls([[0, 0, 20]], [[0, 0, 70]], 1.6, L, seg=6); mb.sphere((0, 0, 94), 6, 'LHolo2', 16, 8); mb.torus(23, .7, L, 48, 5, 94)
    for a in (0, math.pi / 2):
        mb.push(trans(0, 0, 94) @ rotz(a) @ rotx(math.pi / 2)); mb.torus(23, .7, L, 48, 5); mb.pop()
    mb.pop()


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('20_HUB', sp)
    # --- envelope ---
    mb = MB(601); mb.lathe([(3.6, 47.2), (6.8, 48.5), (9.6, 49.9), (10.4, 50.6)], ['HullG', 'HullW', 'HullW'], 120); mb.lathe([(10.4, 50.6), (10.55, 50.75), (10.4, 50.85), (10.1, 50.75)], ['HullW', 'HullW', 'HullD'], 120)
    s = cone(6.8, 48.5, 9.6, 49.9); mb.plates(s, rows(0, TAU, .2, s.vmax - .2, 32, 2), 'HullW', (.06, .14), .06, .07, 1.6); mb.patches(s, rows(0, TAU, 1.4, 1.62, 64, 1)[::2], 'LWarm', .18); mb.lathe([(10.60, 50.68), (10.52, 50.80)], 'LCyan', 120)
    mb.lathe([(10.1, 56.25), (10.3, 56.4), (10.0, 56.6), (6.6, 57.3), (3.2, 58.8)], ['HullD', 'HullW', 'HullW', 'HullG'], 120); s = cone(10.0, 56.6, 6.6, 57.3); mb.greeble(s, 0, TAU, .3, s.vmax - .3, 110, 'HullG', (.2, .7), (.1, .5)); mb.lathe([(10.32, 56.38), (10.24, 56.46)], 'LCyan', 120)
    G_ = np.array(GLASS); f = curve_interp(np.arange(len(G_)), G_[:, 0]); g = curve_interp(np.arange(len(G_)), G_[:, 1]); q = np.linspace(0, len(G_) - 1, 29); pr = np.stack([f(q), g(q)], 1)
    for i in range(60):
        a = i * TAU / 60; w = .022 if i % 5 else .045; mb.tube(np.stack([(pr[:, 0] - .03) * math.cos(a), (pr[:, 0] - .03) * math.sin(a), pr[:, 1]], 1), w, 'HullW', 6)
    for k in (4, 22):
        mb.torus(pr[k, 0] - .03, .03, 'HullW', 120, 6, pr[k, 1])
    for i in range(6):
        mb.push(rotz(i * TAU / 6 + .3)); mb.cyls([[8.8, 0, 56.8]], [[8.8, 0, 59.4 + (i % 3) * .9]], .05, 'Titan', seg=5); mb.sphere((8.8, 0, 59.5 + (i % 3) * .9), .12, 'LRed', 8, 4); mb.pop()
    obj('GALLERY_Shell', mb.mesh('GALLERY_Shell'), c, np.eye(4), root)
    gm = MB(602); gm.revolve(pr, 'GlassClear', 120); obj('GALLERY_Glass', gm.mesh('GALLERY_Glass', 60), c, np.eye(4), root)
    # --- interior ---
    mb = MB(603)
    mb.lathe([(3.6, ZF - .3), (8.2, ZF - .3), (8.35, ZF - .15), (8.35, ZF), (4.0, ZF)], ['HullD', 'HullW', 'HullW', 'FloorGloss'], 120); mb.lathe([(8.34, ZF + .002), (8.30, ZF + .002)], 'LCyan', 120)
    mb.lathe([(10.7, ZF - .002), (8.35, ZF - .002)], 'GlassClear', 120); mb.lathe([(10.68, ZF - .02), (10.7, ZF - .02), (10.7, ZF), (10.68, ZF), (10.68, ZF - .02)], 'HullW', 180); mb.lathe([(10.703, ZF - .014), (10.703, ZF - .008)], 'LCyan', 180)
    a = (np.arange(40) + .5) * TAU / 40; J = np.stack([np.cos(a), np.sin(a), 0 * a], 1); mb.boxes(J * 9.52 + [0, 0, ZF - .012], (2.36, .0045, .016), 'HullW', np.stack([kit.rotz(x)[:3, :3] for x in a]))
    for q in (9.13, 9.92):
        mb.lathe([(q - .002, ZF - .018), (q + .002, ZF - .018), (q + .002, ZF - .003), (q - .002, ZF - .003), (q - .002, ZF - .018)], 'HullW', 180)
    mb.lathe([(4.0, ZF), (4.0, 55.9)], 'HullD', 96)
    mb.lathe([(3.8, 55.85), (10.0, 56.2)], 'HullD', 120)          # ceiling and its light rings look down
    for r_, m in ((9.6, 'LGal'), (7.6, 'LGal'), (5.4, 'LGal')):
        mb.lathe([(r_ - .05, 56.2 - (10 - r_) * .056 - .03), (r_ + .05, 56.2 - (10 - r_) * .056 - .03)], m, 120)
    for i in range(30):
        a = i * TAU / 30; mb.push(rotz(a)); mb.tube([[4.0, 0, 55.4], [6.0, 0, 55.75], [8.2, 0, 55.9], [10.05, 0, 56.1]], [.10, .07, .055, .05], 'Grown', 6); mb.pop()
    core_ = cone(4.02, ZF, 4.02, 55.9); mb.patches(core_, rows(0, TAU, .35, 1.9, 24, 1), 'ScreenWall', .02); mb.patches(core_, rows(0, TAU, 2.2, 2.9, 24, 1), 'HullG', .03)
    # inner terrace
    mb.lathe([(6.4, ZF), (6.4, ZF + .32), (4.0, ZF + .32)], ['HullW', 'FloorGloss'], 120); mb.lathe([(6.42, ZF + .06), (6.42, ZF + .10)], 'LGal', 120)
    # balustrades
    for rr, z0, h in ((10.6, ZF, .115), (6.3, ZF + .32, .11)):
        mb.torus(rr, .0065, 'HullW', 180, 6, z0 + h); mb.lathe([(rr, z0 + .01), (rr, z0 + h - .012)], 'GlassClear', 120); a = np.arange(180) * TAU / 180; k = np.stack([rr * np.cos(a), rr * np.sin(a), np.full(180, z0)], 1); mb.cyls(k, k + [0, 0, h], .004, 'Titan', seg=5, caps=False)
    r = mb.rng; S0 = -math.pi / 2
    n = 30; posn = ['type', 'type', 'sit', 'point', 'type']
    for i in range(n):
        a = (i + .5) * TAU / n
        if abs((a - S0 + math.pi) % TAU - math.pi) < .2:       # keep the south rail open for the view
            continue
        console(mb, rotz(a) @ trans(8.05, 0, ZF), 1.35 if i % 3 else 1.7, 'LHolo' if i % 4 else 'LHoloA')
        if i % 3 == 1:
            robot(mb, rotz(a) @ trans(7.89, .02, ZF))
        elif r.random() < .85:
            human(mb, rotz(a + r.uniform(-.004, .004)) @ trans(7.93, 0, ZF) @ rotz(r.uniform(-.25, .25)), posn[r.integers(5)] if i % 2 else 'type', r.random() < .3, r.uniform(1.62, 1.86))
    # visitors and officers near the south rail, where the hero camera looks out
    for da, rr, yaw, p, ct, h in ((.004, 10.44, .15, 'stand', True, 1.80), (.015, 10.46, -.1, 'fold', False, 1.68), (.052, 10.42, -.35, 'point', False, 1.78), (.062, 10.45, .3, 'stand', False, 1.70), (.070, 10.46, .1, 'stand', True, 1.22), (.108, 10.0, .5, 'fold', True, 1.83), (.116, 10.02, -.9, 'stand', False, 1.74), (-.020, 10.46, .1, 'stand', True, 1.66), (.155, 10.44, .2, 'stand', False, 1.77), (.022, 9.35, .5, 'stand', True, 1.72)):
        human(mb, rotz(S0 + da) @ trans(rr, 0, ZF) @ rotz(yaw), p, ct, h)
    robot(mb, rotz(S0 + .032) @ trans(10.43, 0, ZF) @ rotz(.25)); robot(mb, rotz(S0 + .031) @ trans(9.33, 0, ZF) @ rotz(-.6)); robot(mb, rotz(S0 + .140) @ trans(9.3, 0, ZF) @ rotz(.4))
    for i in range(26):
        a = r.uniform(0, TAU); q = r.uniform(4.6, 6.1); human(mb, rotz(a) @ trans(q, 0, ZF + .32) @ rotz(r.uniform(0, TAU)), ('stand', 'fold', 'stand')[r.integers(3)], r.random() < .5, r.uniform(1.55, 1.88))
    # hologram table
    p = trans(-.50, -9.38, ZF); mb.push(p); mb.lathe([(.12, 0), (.15, .02), (.15, .07), (.29, .080), (.29, .092), (0, .092)], ['HullD', 'HullD', 'HullW', 'HullW', 'PaintK'], 48)
    for q in (.28, .21, .14, .07):
        mb.lathe([(q, .0935), (q - .004, .0935)], 'LHolo', 48)
    k = np.arange(36) * TAU / 36; mb.boxes(np.stack([.245 * np.cos(k), .245 * np.sin(k), 0 * k + .0935], 1), (.05, .0015, .0005), 'LHolo', np.stack([kit.rotz(x)[:3, :3] for x in k])); mb.pop(); holo_port(mb, (-.50, -9.38, ZF + .41), .0019)
    for k, (b, w) in enumerate(((-2.7, 'h'), (-2.15, 'h'), (-1.45, 'r'), (-.95, 'h'), (2.9, 'h'))):
        q = p @ trans(.40 * math.cos(b), .40 * math.sin(b), 0) @ rotz(b + math.pi); robot(mb, q) if w == 'r' else human(mb, q, ('fold', 'point', 'stand', 'stand', 'fold')[k], k % 2 == 0, 1.66 + .04 * k)
    obj('GALLERY_Interior', mb.mesh('GALLERY_Interior', 40), c, np.eye(4), root)
