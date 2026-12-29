"""Rotating habitat ring: 24 glazed city sectors, 6 braided spokes, tension cables. 0.83 rpm gives 1 g at the valley floor."""
import bpy, math
import numpy as np
import kit
from kit import *

HA = math.radians(7.5); RF = 135.0
OUTER = [(126.5, -10.2), (127.5, -11.4), (133.5, -11.4), (137.2, -8.6), (138.6, -5.5), (138.6, 5.5), (137.2, 8.6), (133.5, 11.4), (127.5, 11.4), (126.5, 10.2)]
RING_RPM = 0.83
INNER = [(126.9, 9.9), (131.0, 9.6), (134.4, 7.4), (RF, 5.6), (RF, -5.6), (134.4, -7.4), (131.0, -9.6), (126.9, -9.9)]


def gl(t):
    """Glazing arc: t 0..1 from upper to lower rim."""
    a = (t - .5) * 2; return 122.4 + 4.4 * np.abs(a)**2.2, -10.0 * a


def frame_at(u):
    u = np.atleast_1d(u); c, s = np.cos(u), np.sin(u); o = np.zeros_like(u)
    return np.stack([np.stack([o, o, o + 1], -1), np.stack([-s, c, o], -1), np.stack([-c, -s, o], -1)], -1)        # columns: z, tangent, inward


def put(u, z, h):
    r = RF - h; return np.stack([r * np.cos(u), r * np.sin(u), np.broadcast_to(z, np.shape(u))], -1)


def bldgs(mb, u, z, w, d, h, side='WinCity', roof='HullG', base=0.0, setback=True):
    """w along Z, d along the arc, h towards the axis. Returns the height of every top."""
    R = frame_at(u); top = np.array(np.broadcast_to(base + h, np.shape(u)), float); mb.boxes(put(u, z, base + h / 2), np.stack([w, d, h], -1), side, R, bottom=False)
    mb.boxes(put(u, z, base + h + .03), np.stack([w * 1.03, d * 1.03, np.full(len(u), .1)], -1), roof, R, bottom=False)
    if setback:
        k = h > 2.4; f = mb.rng.uniform(.45, .7, k.sum()); h2 = h[k] * mb.rng.uniform(.25, .55, k.sum())
        if k.any():
            top[k] = bldgs(mb, u[k], z[k], w[k] * f, d[k] * f, h2, side, 'HullW', base + h[k], False)
    return top


def shell(mb):
    S = [cone(*OUTER[i], *OUTER[i + 1]) for i in range(9)]
    mb.lathe(OUTER, ['HullW', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullD', 'HullW'], 12, -HA, HA)
    e = math.radians(.32); a, b = -HA + e, HA - e; r = mb.rng
    for i in (3, 2, 5, 6):
        s = S[i]; v = s.vmax
        if i in (2, 6):
            mb.plates(s, rows(a, b, .12, v * .40, 8, 1), 'HullW', (.14, .22), .05, .08, 2.4); mb.plates(s, split(r, a, b, v * .62, v - .12, s.lu, 1, 4.6, 1.4), 'HullW', (.12, .28), .05, .08, 2.4); mb.patch(s, a, b, v * .43, v * .59, 'Win', 12, 1, .06)
        else:
            mb.plates(s, split(r, a, b, .1, v - .1, s.lu, 1, 4.4, 1.8), 'HullG', (.1, .26), .05, .08, 2.4)
    for i, solar in ((1, False), (7, True)):
        s = S[i]
        for k in range(4):
            x0 = a + (b - a) * k / 4 + .0035; x1 = a + (b - a) * (k + 1) / 4 - .0035
            for v0, v1 in ((.35, 2.65), (3.35, 5.65)):
                mb.plates(s, [(x0, x1, v0, v1)], 'HullW', (.12, .12), .0, .05, 2.4); mb.patch(s, x0 + .0018, x1 - .0018, v0 + .16, v1 - .16, 'Solar' if solar else 'Radiator', 4, 1, .135)
        mb.plates(s, rows(a, b, 2.72, 3.28, 14, 1), 'HullG', (.05, .16), .06, .05, 2.4)
        q = np.linspace(a, b, 15)[1:-1]; mb.boxes(s.P(q, np.full(13, 3.0)) + s.N(q, np.full(13, 3.0)) * .22, (.14, .14, .14), 'LWhite')
    # outward rim wall: decks, ports and thrusters
    s = S[4]; v = s.vmax
    for v0, v1, m in ((.15, 1.7, 'HullW'), (3.0, 4.6, 'HullG'), (6.4, 8.0, 'HullG'), (9.3, v - .15, 'HullW')):
        mb.plates(s, split(r, a, b, v0, v1, s.lu, 1, 5.0, 1.7), m, (.14, .36), .05, .08, 2.4)
    for v0, v1 in ((1.85, 2.85), (8.15, 9.15)):
        mb.patch(s, a, b, v0, v1, 'Win', 12, 1, .06)
    mb.plates(s, rows(a, b, 4.75, 6.25, 7, 1), 'HullD', (.05, .12), .15, .08, 2.4); q = np.linspace(a, b, 8); mb.cyls(s.P(q, np.full(8, 5.5)) - s.N(q, np.full(8, 5.5)) * .1, s.P(q, np.full(8, 5.5)) + s.N(q, np.full(8, 5.5)) * .8, .42, 'Mech', r2=.62, seg=14)
    mb.greeble(s, a, b, 4.8, 6.2, 26, 'Mech', (.2, .6), (.1, .5))
    # sector joint collar
    for i in range(9):
        w = .0042; mb.plates(S[i], [(HA - w, HA + w, 0, S[i].vmax)], 'HullW', (.34, .34), 0, .1, 9); mb.plates(S[i], [(HA - w * .3, HA + w * .3, .1, S[i].vmax - .1)], 'Gold' if i in (3, 4, 5) else 'HullG', (.42, .42), 0, .05, 9)
    for z in (11.95, -11.95):
        mb.boxes([[131.0 * math.cos(HA), 131.0 * math.sin(HA), z]], (.4, .4, .3), 'LRed' if z > 0 else 'LAmber', kit.rotz(HA)[None, :3, :3])


def glazing(mb, gm):
    t = np.linspace(0, 1, 21); r, z = gl(t); u = np.linspace(-HA, HA, 13)
    X = np.stack([r[None] * np.cos(u)[:, None], r[None] * np.sin(u)[:, None], np.broadcast_to(z, (13, 21))], -1); gm.grid(X, 'Glass')
    for i in range(6):
        a = -HA + (i + .5) * 2 * HA / 6; mb.tube(np.stack([(r - .06) * math.cos(a), (r - .06) * math.sin(a), z], 1), .15 if i % 3 else .24, 'HullW', 6)
    for a in np.linspace(-HA, HA, 19)[1:-1]:
        mb.tube(np.stack([(r - .03) * math.cos(a), (r - .03) * math.sin(a), z], 1)[::2], .038, 'HullG', 4, caps=False)
    for q in (.10, .20, .30, .40, .5, .60, .70, .80, .90):
        rr, zz = gl(q); rr = float(rr) - .04; X = np.stack([rr * np.cos(u), rr * np.sin(u), np.full(13, float(zz))], 1); mb.tube(X, .045 if q != .5 else .15, 'HullG' if q != .5 else 'HullW', 4 if q != .5 else 6, caps=False, up=(0, 0, 1))
    for s in (1, -1):
        prof = [(127.25, 9.50), (126.98, 9.28)]; prof = [(p, q * s) for p, q in prof][::s]; mb.lathe(prof, 'LRingSun', 12, -HA, HA)
        rr = 126.6; X = np.stack([rr * np.cos(u), rr * np.sin(u), np.full(13, 10.15 * s)], 1); mb.tube(X, .32, 'HullW', 8, caps=False, up=(0, 0, 1)); q = u[1::2]; mb.boxes(np.stack([126.25 * np.cos(q), 126.25 * np.sin(q), np.full(len(q), 10.35 * s)], 1), (.16, .16, .16), 'LCool')


def valley(mb, kind):
    r = mb.rng; mb.lathe(INNER, ['HullG', 'Ground', 'Ground', 'Ground', 'Ground', 'Ground', 'HullG'], 24, -HA, HA)
    for i in (0, 6):        # lit galleries along both side walls
        s = cone(*INNER[i], *INNER[i + 1]); v = s.vmax; mb.plates(s, split(r, -HA, HA, v * .06, v * .30, s.lu, 1, 3.6, 1.2), 'HullG', (.04, .12), .05, .05, 2.4); mb.plates(s, split(r, -HA, HA, v * .74, v * .94, s.lu, 1, 3.6, 1.2), 'HullG', (.04, .12), .05, .05, 2.4); mb.patch(s, -HA, HA, v * .34, v * .70, 'Win', 12, 1, .04)
    L = RF * 2 * HA; per = lambda u, k, ph=0: np.sin(k * (u + HA) / (2 * HA) * TAU + ph)          # periodic so neighbours always line up
    u = np.linspace(-HA, HA, 61); wv = 1.0 * per(u, 1); ww = .55 if kind != 'lake' else .55 + 2.1 * np.exp(-((u) / (HA * .45))**4)
    ww = np.broadcast_to(ww, u.shape)
    mb.grid(np.stack([put(u, wv + ww, .05), put(u, wv - ww, .05)], 1), 'Water', flip=True)
    for z0, k, w in ((3.05, 1, .16), (-3.05, 1, .16)):
        zz = z0 + .35 * per(u, k, 1.0); mb.grid(np.stack([put(u, zz + w, .06), put(u, zz - w, .06)], 1), 'Path', flip=True)
    for uu in (-HA * .5, HA * .5):
        zz = np.linspace(-5.4, 5.4, 12); mb.grid(np.stack([put(np.full(12, uu - .0011), zz, .09), put(np.full(12, uu + .0011), zz, .09)], 1), 'Path', flip=True)
    q = np.linspace(-HA, HA, 27)[:-1]
    for z0 in (3.35, -3.35):
        mb.boxes(put(q, z0 + .35 * per(q, 1, 1.0), .32), (.09, .09, .12), 'LWarm')
    # monorail on slender pylons
    for z0 in (6.1,):
        mb.grid(np.stack([put(u, np.full(61, z0 + .2), 1.6), put(u, np.full(61, z0 - .2), 1.6)], 1), 'HullW', flip=True); mb.grid(np.stack([put(u, np.full(61, z0 + .22), 1.5), put(u, np.full(61, z0 + .22), 1.62)], 1), 'LCyan')
        mb.boxes(put(q[::4], z0, .75), (.12, .14, 1.5), 'HullW', frame_at(q[::4])); mb.boxes(put(np.array([-.045, -.0385, -.032]), z0, 1.82), (.34, .8, .36), 'HullW', frame_at(np.array([-.045, -.0385, -.032])), ch=.06); mb.boxes(put(np.array([-.045, -.0385, -.032]), z0, 1.86), (.36, .7, .14), 'LWarm', frame_at(np.array([-.045, -.0385, -.032])))
    # terraced housing on both flanks
    for s in (1, -1):
        for tier, (zc, hb, dep) in enumerate(((7.35, 1.15, 1.5), (8.55, 2.7, 1.3), (9.3, 4.5, .9))):
            n = 13 - tier; uu = -HA + (np.arange(n) + .5) / n * 2 * HA; k = r.random(n) < (.93 if kind != 'park' else .75); uu = uu[k]; n = len(uu); d = np.full(n, L / 14.5) * r.uniform(.82, 1.0, n); h = np.full(n, hb) * r.uniform(.8, 1.2, n)
            bldgs(mb, uu, np.full(n, s * zc), np.full(n, dep), d, h, 'WinCity', 'Ground' if tier < 2 else 'HullW', .1 if tier else -.1, False)
            m = 3 * n; ut = uu.repeat(3) + r.uniform(-.4, .4, m) * L / 14.5 / RF; zt = s * (zc - .3) + r.uniform(-.2, .2, m); rt = r.uniform(.10, .2, m); blobs(mb, put(ut, zt, (.1 if tier else -.1) + h.repeat(3) + .08 + rt * .85), rt, 'Foliage', 0)
    # towers
    cfg = {'park': (7, 1.2, 3.2), 'city': (34, 1.6, 7.2), 'lake': (12, 1.2, 4.2)}[kind]; n = cfg[0]; uu = r.uniform(-HA * .95, HA * .95, n * 6); zz = r.uniform(1.9, 5.3, n * 6) * np.where(r.random(n * 6) < .5, 1, -1)
    keep = []; pts = np.stack([uu * RF, zz], 1)
    for i in range(len(uu)):
        if len(keep) >= n:
            break
        if (kind == 'lake' and abs(uu[i]) < HA * .5 and abs(zz[i]) < 3.4) or abs(abs(uu[i]) - HA * .5) < .008 or abs(abs(zz[i]) - 3.05) < .75 or abs(zz[i] - 6.1) < .9:
            continue
        if all(np.hypot(*(pts[i] - pts[j])) > 1.75 for j in keep):
            keep.append(i)
    uu, zz = uu[keep], zz[keep]; n = len(uu); w = r.uniform(.75, 1.25, n); h = cfg[1] + (cfg[2] - cfg[1]) * r.random(n)**1.8
    top = bldgs(mb, uu, zz, w, r.uniform(.8, 1.4, n), h, 'WinCity', 'HullG'); tall = h > np.percentile(h, 70); mb.boxes(put(uu[tall], zz[tall], top[tall] + .55), (.05, .05, 1.0), 'Titan', frame_at(uu[tall])); mb.boxes(put(uu[tall], zz[tall], top[tall] + 1.10), (.12, .12, .12), 'LRed')
    if kind == 'park':
        mb.push(np.vstack([np.column_stack([frame_at(0.0)[0], put(np.array([0.0]), np.array([-3.9]), .1)[0]]), [0, 0, 0, 1]])); mb.lathe([(2.0, 0), (2.0, .5), (1.75, .6), (1.3, .12), (0, .12)], ['HullW', 'HullW', 'WinCity', 'Foliage'], 40); mb.torus(2.05, .06, 'LCyan', 40, 5, .62); mb.pop()
    if kind == 'city':
        mb.push(np.vstack([np.column_stack([frame_at(.012)[0], put(np.array([.012]), np.array([4.6]), 0)[0]]), [0, 0, 0, 1]])); mb.revolve([(1.3, 0), (.95, 1.5), (.7, 4), (.62, 7), (.5, 8.6), (0, 9.6)], 'WinCity', 24); mb.torus(.98, .07, 'LCyan', 24, 5, 4.0); mb.torus(.8, .07, 'LCyan', 24, 5, 7.0); mb.pop()
    # planting
    n = {'park': 2100, 'city': 900, 'lake': 1500}[kind]; ut = r.uniform(-HA, HA, n); zt = r.uniform(-6.6, 6.6, n); wt = np.interp(ut, u, ww); c = 1.0 * per(ut, 1)
    dens = .5 + .5 * np.sin(ut * 260 + zt * .9) * np.sin(zt * 1.7 + 1.3 + ut * 90); k = (np.abs(zt - c) > wt + .18) & (np.abs(np.abs(zt) - 3.05 - .35 * per(ut, 1, 1.0) * np.sign(zt)) > .32) & (dens + r.uniform(-.3, .3, n) > .42)
    ut, zt = ut[k], zt[k]; s = r.uniform(.12, .34, len(ut)); blobs(mb, put(ut, zt, s * .85), s, 'Foliage', 0, .25)


def sector(kind, seed):
    mb = MB(seed); gm = MB(seed + 1); shell(mb); glazing(mb, gm); valley(mb, kind); return mb.mesh(f'RING_Sector_{kind}'), gm.mesh('RING_Glass', 60)


def spoke_mesh():
    mb = MB(140); x0, x1 = 32.6, 134.5
    K_ = [32.6, 37, 44, 56, 70, 84, 98, 110, 118, 123.5]; f = curve_interp(K_, [6.3, 5.3, 4.1, 3.2, 2.85, 2.85, 3.2, 4.2, 5.6, 7.4])
    ax = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]).T        # local z -> +x
    M = np.eye(4); M[:3, 0] = (0, 1, 0); M[:3, 1] = (0, 0, 1); M[:3, 2] = (1, 0, 0); mb.push(M)
    rr = 1.55; mb.cyls([[0, 0, x0]], [[0, 0, x1]], rr, 'HullD', seg=24, caps=False); sf = cone(rr, x0, rr, 123); q = 4
    for k in range(q):
        u0, u1 = k * TAU / q + .16, (k + 1) * TAU / q - .16; mb.plates(sf, rows(u0, u1, .5, 89.5, 1, 20), 'HullW', (.16, .22), .12, .08, .8); mb.patch(sf, k * TAU / q - .11, k * TAU / q + .11, .5, 89.5, 'WinS', 2, 1, .1)
    z = np.linspace(33.2, 123.4, 1200); r = f(z); w = np.concatenate([[0], np.cumsum(.5 * (1 / r[1:] + 1 / r[:-1]) * np.diff(z))]) * .62; N = 4; dn = math.pi / N; K = int(w[-1] / dn)
    ws = np.linspace(0, w[-1], 9 * K + 1); zs = np.interp(ws, w, z); rs = f(zs); d = np.abs((ws / dn + .5) % 1 - .5); th = (.16 + .062 * rs) * (1 + .6 * np.exp(-(d / .16)**2))
    for i in range(N):
        for s in (1, -1):
            a = i * TAU / N + s * ws; mb.tube(np.stack([rs * np.cos(a), rs * np.sin(a), zs], 1), th, 'Grown', 9, rnd=.5)
    for j in range(1, K + 1):
        zz = float(np.interp(j * dn, w, z)); rz = float(f(zz)); a = np.arange(N) * TAU / N + (j % 2) * dn; c, s = np.cos(a), np.sin(a); t = .16 + .062 * rz
        mb.boxes(np.stack([(rz + t * 1.45) * c, (rz + t * 1.45) * s, np.full(N, zz)], 1), (.12, t * .7, t * 1.7), 'LCyan', np.stack([kit.rotz(q)[:3, :3] for q in a]), ch=.04)
        if j % 2 == 0:
            mb.cyls(np.stack([1.6 * c, 1.6 * s, np.full(N, zz)], 1), np.stack([rz * c, rz * s, np.full(N, zz)], 1), .12, 'Grown', r2=.24, seg=6, caps=False)
    for zz in (56, 78, 100):
        mb.lathe([(1.7, zz - .9), (2.35, zz - .7), (2.35, zz + .7), (1.7, zz + .9)], ['HullG', 'HullW', 'HullG'], 32); mb.lathe([(2.37, zz - .1), (2.37, zz + .1)], 'LWarm', 32)
    mb.pop()
    # root on the drum and arrival tower inside the ring
    mb.boxes([[33.6, 0, 0]], (2.2, 13.2, 12.4), 'HullW', ch=.9); mb.boxes([[34.3, 0, 0]], (1.6, 11.6, 10.8), 'HullG', ch=.6); mb.boxes([[34.75, 6.2, 0], [34.75, -6.2, 0]], (.5, .3, 9.0), 'LCyan')
    for y in (-1, 1):
        mb.boxes([[33.9, y * 6.7, 5.9], [33.9, y * 6.7, -5.9]], (2.6, 1.2, 1.4), 'Gold', ch=.2)
    mb.push(M); mb.lathe([(2.6, 122.0), (3.5, 122.6), (3.5, 124.2), (2.4, 125.2), (2.4, 134.9)], ['HullW', 'HullW', 'HullW', 'WinCity'], 40); mb.lathe([(3.55, 123.3), (3.55, 123.6)], 'LWarm', 40); mb.torus(2.5, .12, 'LCyan', 40, 6, 128.5); mb.pop()
    # saddle on the outer rim
    e = math.radians(2.1)
    for i in range(9):
        s = cone(*OUTER[i], *OUTER[i + 1]); mb.plates(s, [(-e, e, 0, s.vmax)], 'HullW', (.62, .62), 0, .2, 2.4); mb.plates(s, rows(-e * .82, e * .82, s.vmax * .06, s.vmax * .94, 3, 1), 'HullG' if i % 2 else 'HullW', (.8, .95), .1, .1, 2.4)
        mb.patch(s, -e * .10, e * .10, s.vmax * .1, s.vmax * .9, 'Gold', 1, 1, 1.0)
    for y in (-1, 1):
        mb.boxes([[131, y * 5.0, 12.35], [131, y * 5.0, -12.35]], (4.2, .22, .22), 'LCool')
    return mb.mesh('RING_Spoke', 38)


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('30_RING', sp); rotor = kit.obj('RING_ROTOR', None, c, np.eye(4), root)
    K = {}
    for i, k in enumerate(('park', 'city', 'lake')):
        K[k], g = sector(k, 120 + 5 * i)
    seq = ['city', 'park', 'city', 'lake']
    for i in range(24):
        M = rotz((i + .5) * TAU / 24); obj(f'RING_Sector_{i + 1:02d}', K[seq[i % 4]], c, M, rotor); obj(f'RING_Glass_{i + 1:02d}', g, c, M, rotor)
    rotor.rotation_euler = (0, 0, math.radians(-7.5)); s = spoke_mesh()
    for i in range(6):
        obj(f'RING_Spoke_{i + 1}', s, c, rotz(i * TAU / 6), rotor)
    mb = MB(150); n = 72; a = np.arange(n) * TAU / n; k = np.arange(n) % 12 != 0; a = a[k]; c_, s_ = np.cos(a), np.sin(a)
    for z0, z1 in ((6.6, -9.9), (-6.6, 9.9), (6.6, 10.4), (-6.6, -10.4)):
        q = a if z0 * z1 < 0 else a[::2]; d = .0436 if z0 > 0 else -.0436; mb.cyls(np.stack([32.6 * np.cos(q), 32.6 * np.sin(q), np.full(len(q), z0)], 1), np.stack([126.6 * np.cos(q + d), 126.6 * np.sin(q + d), np.full(len(q), z1)], 1), .085, 'Cable', seg=5, caps=False)
    mb.boxes(np.concatenate([np.stack([126.7 * np.cos(a + d), 126.7 * np.sin(a + d), np.full(len(a), z)], 1) for d, z in ((.0436, -10.0), (-.0436, 10.0))]), (.7, .7, .7), 'HullD', ch=.1)
    obj('RING_Cables', mb.mesh('RING_Cables'), c, np.eye(4), rotor)
    mb = MB(151)
    for i in range(24):
        t = (i + .5) * TAU / 24; mb.push(rotz(t) @ trans(139.05, 0, 0) @ rotz(math.pi / 2) @ rotx(math.pi / 2)); mb.text(f'S{i + 1:02d}', 1.7, 'PaintW', trans(-4.4, 1.72, 0)); mb.pop()
    obj('RING_Text', mb.mesh('RING_Text'), c, np.eye(4), rotor)
