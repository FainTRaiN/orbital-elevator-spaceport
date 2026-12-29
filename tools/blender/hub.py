"""Hub: root collar, hangar tier, port deck, garden dome, terminal core and control spire."""
import bpy, math
import numpy as np
import kit
from kit import *

RD = 54.0; ZD = 17.4            # deck radius / deck level
DOCKS = [math.radians(a) for a in range(0, 360, 45)]


def collar(c, root):
    mb = MB(41)
    P = [(9.0, -13.2), (24, -17.2), (33.8, -17.2), (37.4, -14.4), (37.4, -10.0), (35.2, -7.7), (27, -7.7)]
    mb.lathe(P, ['HullD', 'HullD', 'HullG', 'HullD', 'HullG', 'HullD'], 144)
    s0 = cone(*P[0], *P[1]); s1 = cone(*P[1], *P[2]); s2 = cone(*P[2], *P[3]); s3 = cone(*P[3], *P[4]); s4 = cone(*P[4], *P[5])
    mb.plates(s0, split(mb.rng, 0, TAU, 5, s0.vmax - .3, s0.lu, 1, 4.2, 3.6), 'HullG', (.08, .35), .12, .1)
    for i in range(48):
        a = i * TAU / 48; mb.push(rotz(a)); mb.boxes([[28.6, 0, -17.5]], (9.6, .5, .9), 'HullW' if i % 3 == 0 else 'Mech', ch=.12); mb.pop()
    mb.greeble(s1, 0, TAU, .4, s1.vmax - .4, 700, 'Mech', (.25, 1.0), (.1, .7)); mb.runs(s1, 0, TAU, .6, s1.vmax - .6, 7, .13, 'Titan', 'u', 3.0, .1)
    mb.patches(s1, rows(0, TAU, 4.4, 4.9, 48, 1), 'LWarm', .55)
    mb.plates(s2, rows(0, TAU, .1, s2.vmax - .1, 48, 1), 'HullW', (.12, .22), .08, .1, 2.6)
    n = 32
    mb.plates(s3, rows(0, TAU, .06, 1.35, n, 1), 'HullW', (.15, .28), .06, .08, 2.5); mb.plates(s3, split(mb.rng, 0, TAU, 2.5, s3.vmax - .06, s3.lu, 1, 4.5, 1.6), 'HullW', (.12, .3), .05, .08)
    mb.patch(s3, 0, TAU, 1.5, 2.36, 'Win', 144, 1, .1)
    mb.plates(s4, rows(0, TAU, .1, s4.vmax - .1, 48, 1), 'HullG', (.1, .2), .08, .1, 2.6)
    for i in range(16):
        mb.push(rotz(i * TAU / 16)); mb.boxes([[37.3, 0, -13.4]], (2.2, 2.9, 6.6), 'HullG', ch=.4); mb.boxes([[38.5, 0, -13.2]], (.4, 1.5, 4.6), 'Gold', ch=.1)
        mb.boxes([[38.45, 0, -16.2]], (.4, .9, .5), 'LCyan'); mb.pop()
    # magnetic bearing glow seams (rotor turns between them)
    for z in (-7.55, 7.45):
        mb.lathe([(30.6, z - .16), (30.6, z + .16)], 'LCyan', 144); mb.lathe([(27, z - .4), (30.4, z - .4), (30.4, z + .4), (27, z + .4)], 'HullD', 96)
    obj('HUB_Collar', mb.mesh('HUB_Collar'), c, np.eye(4), root)


def rotor_drum(c, rotor):
    mb = MB(42)
    P = [(26.5, -7.1), (31.2, -7.1), (33.0, -5.6), (33.0, 5.6), (31.2, 7.1), (26.5, 7.1)]
    mb.lathe(P, ['HullD', 'HullG', 'HullD', 'HullG', 'HullD'], 144)
    s = cone(*P[2], *P[3]); lo = cone(*P[1], *P[2]); hi = cone(*P[3], *P[4])
    for q in (lo, hi):
        mb.plates(q, rows(0, TAU, .1, q.vmax - .1, 36, 1), 'HullW', (.1, .2), .08, .1, 2.6)
    for v0, v1, m in ((.1, 2.2, 'HullW'), (3.5, 5.0, 'HullG'), (6.2, 7.7, 'HullG'), (9.0, 11.1, 'HullW')):
        mb.plates(s, split(mb.rng, 0, TAU, v0, v1, s.lu, 1, 5.0, 2.2), m, (.12, .4), .06, .08)
    mb.patch(s, 0, TAU, 2.35, 3.35, 'Win', 144, 1, .1); mb.patch(s, 0, TAU, 7.85, 8.85, 'Win', 144, 1, .1); mb.patch(s, 0, TAU, 5.45, 5.75, 'LCyan', 144, 1, .04)
    for i in range(36):
        if i % 6 == 0:
            continue
        mb.push(rotz(i * TAU / 36)); mb.boxes([[33.4, 0, 0]], (1.1, .7, 11.6), 'HullD' if i % 2 else 'HullG', ch=.2); mb.pop()
    obj('RING_Drum', mb.mesh('RING_Drum'), c, np.eye(4), rotor)


def bay_mesh(open_, seed):
    mb = MB(seed); H = math.radians(15); g = math.radians(8.3); R = 40.0; z0, z1, za, zb = 7.7, 16.2, 9.3, 14.7
    mb.lathe([(30, z0), (R - 1.2, z0), (R, z0 + .8)], ['HullD', 'HullG'], 12, -H, H)
    for a, b, v0, v1 in ((-H, H, z0 + .8, za), (-H, H, zb, z1), (-H, -g, za, zb), (g, H, za, zb)):
        mb.lathe([(R, v0), (R, v1)], 'HullD', max(3, int((b - a) / H * 8)), a, b)
    w = cone(R, 0, R, 20)
    mb.plates(w, rows(-H, H, z0 + .85, za - .1, 4, 1), 'HullG', (.1, .25), .06, .08, 2.6); mb.plates(w, rows(-H, H, zb + .5, z1 - .05, 3, 1), 'HullW', (.15, .3), .06, .08, 2.6)
    for a, b in ((-H, -g - .012), (g + .012, H)):
        mb.plates(w, split(mb.rng, a, b, za, zb, R, 1, 2.4, 2.0), 'HullW', (.15, .4), .05, .08)
    y = R * math.sin(g); xo = R * math.cos(g)
    # portal frame
    mb.boxes([[xo + .1, 0, zb + .15], [xo + .1, 0, za - .15]], (1.3, 2 * y + 1.6, .55), 'HullW', ch=.12); mb.boxes([[xo + .1, y + .35, (za + zb) / 2], [xo + .1, -y - .35, (za + zb) / 2]], (1.3, .7, zb - za + .7), 'HullW', ch=.12)
    mb.boxes([[xo + .78, 0, zb + .15]], (.1, 2 * y, .16), 'LWhite'); mb.boxes([[xo + .78, y + .35, 12], [xo + .78, -y - .35, 12]], (.1, .16, zb - za), 'LWhite')
    mb.boxes([[xo + 2.0, 0, za - .45]], (3.4, 2 * y + .8, .5), 'HullG', ch=.15)
    k = 12; yy = np.linspace(-y, y, k + 1); mb.boxes(np.stack([np.full(k, xo + 3.3), (yy[1:] + yy[:-1]) / 2, np.full(k, za - .19)], 1), np.tile([.6, 2 * y / k, .05], (k, 1)), 'PaintY')
    for i in range(0, k, 2):
        mb.boxes([[xo + 3.3, (yy[i] + yy[i + 1]) / 2, za - .17]], (.62, 2 * y / k, .05), 'PaintK')
    if open_:
        xb = 30.6; L = xo - xb; xm = (xo + xb) / 2; hz = zb - za
        mb.grid(np.array([[[xb, -y, za], [xb, y, za]], [[xo, -y, za], [xo, y, za]]], float), 'Deck')
        mb.grid(np.array([[[xb, y, zb], [xb, -y, zb]], [[xo, y, zb], [xo, -y, zb]]], float), 'HullD')
        mb.grid(np.array([[[xb, -y, za], [xb, -y, zb]], [[xb, y, za], [xb, y, zb]]], float), 'HullG')
        mb.grid(np.array([[[xo, -y, za], [xo, -y, zb]], [[xb, -y, za], [xb, -y, zb]]], float), 'HullG'); mb.grid(np.array([[[xb, y, za], [xb, y, zb]], [[xo, y, za], [xo, y, zb]]], float), 'HullG')
        for i in range(4):
            mb.boxes([[xb + 1.2 + i * (L - 2) / 3.2, 0, zb - .12]], (.8, 2 * y - 1.2, .14), 'LBay')
        bw = plane((xb + .02, 0, za), (0, 1, 0), (0, 0, 1)); mb.patch(bw, -y + .5, y - .5, hz * .55, hz * .86, 'Win', 1, 1, .02); mb.boxes([[xb + .1, 0, za + 1.2]], (.25, 3.4, 2.4), 'PaintY', ch=.08); mb.boxes([[xb + .22, 0, za + 1.2]], (.1, 2.9, 2.0), 'HullD')
        for s in (-1, 1):
            mb.boxes(np.stack([np.linspace(xb + 1, xo - 1, 5), np.full(5, s * (y - .25)), np.full(5, (za + zb) / 2)], 1), (.35, .5, hz), 'Mech'); mb.boxes([[xm, s * (y - .5), za + .5]], (L - 3, .7, .9), 'Mech', ch=.1); mb.boxes([[xb + 1.6, s * (y - 1.3), za + .6], [xb + 3.0, s * (y - 1.2), za + .45]], (1.1, 1.1, 1.1), 'Cont', ch=.05)
            mb.boxes([[xm + 1, s * 2.4, za + .02]], (L - 1, .14, .03), 'PaintY')
        mb.boxes([[xm + 1, 0, za + .02]], (L - 1, .1, .03), 'PaintW')
        mb.boxes(np.stack([np.linspace(xb + 1.5, xo + 3, 8), np.full(8, 3.2), np.full(8, za + .05)], 1), (.16, .16, .06), 'LGreen'); mb.boxes(np.stack([np.linspace(xb + 1.5, xo + 3, 8), np.full(8, -3.2), np.full(8, za + .05)], 1), (.16, .16, .06), 'LGreen')
    else:
        d = plane((xo - .5, 0, za), (0, 1, 0), (0, 0, 1)); mb.patch(d, -y, y, 0, zb - za, 'HullD')
        mb.plates(d, rows(-y, y, .05, zb - za - .05, 6, 2), 'HullG', (.15, .3), .06, .1); mb.boxes([[xo - .2, 0, 12]], (.2, .2, zb - za), 'LAmber')
        mb.text('SEALED', 1.0, 'PaintY', trans(xo - .13, 3.4, 13.4) @ rotz(math.pi / 2) @ rotx(math.pi / 2))
    return mb.mesh(f'HUB_Bay{"Open" if open_ else "Shut"}')


def hangars(c, root):
    A, B = bay_mesh(True, 51), bay_mesh(False, 52)
    for i in range(12):
        obj(f'HUB_Bay_{i + 1:02d}', B if i in (4, 7) else A, c, rotz((i + .5) * TAU / 12), root)
    mb = MB(53)
    for i in range(12):
        a = (i + .5) * TAU / 12
        for s in (-1, 1):
            q = a + s * math.radians(11.6); mb.text(f'H{i + 1:02d}', 1.35, 'PaintN', rotz(q) @ trans(40.48, 0, 12) @ rotz(math.pi / 2) @ rotx(math.pi / 2))
    obj('HUB_BayText', mb.mesh('HUB_BayText'), c, np.eye(4), root)


def pad(mb, r, num):
    """Landing pad at the origin, facing +Z."""
    mb.lathe([(r, -.1), (r, .06), (r - .15, .12), (0, .12)], ['HullD', 'HullG', 'Deck'], 48)
    for q, w, m in ((r * .93, .14, 'PaintW'), (r * .80, .26, 'PaintY'), (r * .34, .09, 'PaintW')):
        ringline(mb, q, w, .135, m, seg=48)
    for i in range(4):
        mb.push(rotz(i * TAU / 4)); mb.boxes([[r * .57, 0, .13]], (r * .36, .16, .015), 'PaintW'); mb.pop()
    mb.text(num, r * .42, 'PaintW', trans(0, 0, .14))
    n = 16; a = np.arange(n) * TAU / n; mb.boxes(np.stack([r * .985 * np.cos(a), r * .985 * np.sin(a), np.full(n, .16)], 1), (.16, .16, .12), 'LGreen' if num[-1] in '1357' else 'LWhite')


def deck_(c, root):
    mb = MB(61); z = ZD
    P = [(39.5, 16.2), (51.5, 15.5), (54, 16.2), (54, 17.0), (53.5, z), (28.6, z)]
    mb.lathe(P, ['HullD', 'HullG', 'HullW', 'HullW', 'HullD'], 180)
    un = cone(*P[0], *P[1]); mb.greeble(un, 0, TAU, .5, un.vmax - 1, 420, 'Mech', (.3, 1.3), (.1, .5))
    for i in range(72):
        mb.push(rotz(i * TAU / 72)); mb.boxes([[46.5, 0, 15.6]], (13, .35, .9 if i % 3 else 1.5), 'HullG' if i % 3 else 'HullW', ch=.08); mb.pop()
    mb.patches(un, rows(0, TAU, 9.4, 9.8, 72, 1)[::2], 'LWhite', .5)
    ed = cone(*P[2], *P[3]); mb.patches(ed, rows(0, TAU, .28, .52, 180, 1)[::2], 'LAmber', .03)
    top = Surf(lambda u, v: np.stack([(54 - v) * np.cos(u), (54 - v) * np.sin(u), np.full_like(u, z)], -1), lu=42, vmax=26)
    mb.plates(top, split(mb.rng, 0, TAU, 4.6, 25.2, 42, 1, 4.0, 3.4, .25), 'Deck', (.015, .05), .035, .02, 2.0, skirt=.0)
    mb.plates(top, rows(0, TAU, .7, 4.4, 90, 1), 'Deck', (.02, .035), .03, .02, 2.2, skirt=.0)
    zz = z + .075
    for r, w, m in ((53.1, .16, 'PaintW'), (49.4, .12, 'PaintY'), (33.2, .16, 'PaintW'), (32.7, .08, 'PaintY')):
        ringline(mb, r, w, zz, m, seg=180)
    rr_ = rows(0, TAU, 2.65, 2.78, 144, 1)[::2]; mid = np.degrees(rr_[:, :2].mean(1)); clear_ = np.min(np.abs((mid[:, None] - np.array([67.5, 112.5, 247.5, 292.5]) + 180) % 360 - 180), 1) > 17
    mb.patches(Surf(lambda u, v: np.stack([(54 - v) * np.cos(u), (54 - v) * np.sin(u), np.full_like(u, zz)], -1), lu=42), rr_[clear_], 'PaintW')
    a = np.arange(180) * TAU / 180; mb.boxes(np.stack([53.55 * np.cos(a), 53.55 * np.sin(a), np.full(180, z + .1)], 1), (.18, .18, .16), 'LCool'); mb.boxes(np.stack([33.5 * np.cos(a), 33.5 * np.sin(a), np.full(180, z + .1)], 1), (.12, .12, .12), 'LAmber')
    D_ = math.radians
    arc_text(mb, '궤도 엘리베이터 01', 51.25, D_(-112.5), 2.35, zz + .01, 'PaintW', 'malgunbd.ttf', True, 1.12); arc_text(mb, '제1우주공항', 51.25, D_(-67.5), 2.35, zz + .01, 'PaintW', 'malgunbd.ttf', True, 1.3)
    arc_text(mb, 'ORBITAL ELEVATOR 01', 51.25, D_(112.5), 2.5, zz + .01, 'PaintW', inward=False, track=1.05); arc_text(mb, 'SKYPORT', 51.25, D_(67.5), 2.5, zz + .01, 'PaintW', inward=False, track=1.5)
    # taxi lanes: each dock spur gets a guideline into the ring road
    for t in DOCKS:
        mb.push(rotz(t))
        for y, m, w in ((-2.6, 'PaintW', .12), (2.6, 'PaintW', .12), (0, 'PaintY', .16)):
            mb.boxes([[43.5, y, zz]], (20, w, .02), m)
        x = np.arange(34.5, 53, 1.5); mb.boxes(np.concatenate([np.stack([x, np.full(len(x), s * 2.95), np.full(len(x), z + .1)], 1) for s in (-1, 1)]), (.16, .16, .12), 'LGreen'); mb.pop()
    for i in range(8):
        t = (i + .5) * TAU / 8; mb.push(rotz(t) @ trans(42.2, 0, z)); mb.push(rotz(-t)); pad(mb, 5.4, f'{i + 1:02d}'); mb.pop(); mb.pop()
        for s in (-1, 1):
            q = t + s * math.radians(12.3); mb.push(rotz(q) @ trans(46.4, 0, z)); mb.push(rotz(-q)); pad(mb, 2.3, 'AB'[s > 0] + '13579'[i % 5]); mb.pop(); mb.pop()
            q = t + s * math.radians(11.3); mb.push(rotz(q) @ trans(37.3, 0, z))
            mb.boxes([[0, 0, .75], [-.3, 1.1, .5], [.8, -.9, .4]], [[2.2, 1.4, 1.5], [1.2, .8, 1.0], [.7, .7, .8]], 'HullW', ch=.12); mb.boxes([[1.12, 0, .9]], (.06, 1.1, .4), 'LWarm')
            mb.cyls([[-.9, -1.0, 0], [-.9, -1.7, 0]], [[-.9, -1.0, 1.3], [-.9, -1.7, 1.3]], .32, 'HullW', seg=12); mb.pop()
    # ground crews, carts, stacks
    r = mb.rng; n = 260; an = r.uniform(0, TAU, n); rr = r.uniform(34.2, 49, n); off = np.abs(((an / (TAU / 16)) + .5) % 1 - .5)
    mb.boxes(np.stack([rr * np.cos(an), rr * np.sin(an), np.full(n, z + .14)], 1), np.stack([r.uniform(.15, .55, n), r.uniform(.15, .3, n), r.uniform(.12, .32, n)], 1), 'PaintO', np.stack([kit.rotz(x)[:3, :3] for x in r.uniform(0, TAU, n)]), ch=.02)
    for i in range(16):
        t = (i + .5) * TAU / 16 + .02; mb.push(rotz(t) @ trans(49.0, 0, z)); mb.cyls([[0, 0, 0]], [[0, 0, 4.2]], .09, 'HullW', seg=6); mb.boxes([[-.3, 0, 4.2]], (.8, 1.3, .16), 'HullG'); mb.boxes([[-.3, 0, 4.1]], (.6, 1.1, .06), 'LWhite'); mb.pop()
    obj('HUB_Deck', mb.mesh('HUB_Deck'), c, np.eye(4), root)


def dome(c, root):
    """Glazed garden ring around the spire."""
    a0, b0 = 13.8, 28.4; rc, ra, hh = (a0 + b0) / 2, (b0 - a0) / 2, 9.0; z = ZD
    prof = lambda t: (rc + ra * np.cos(t), z + .7 + hh * np.sin(t))
    mb = MB(71)
    t = np.linspace(0, math.pi, 25); R, Z = prof(t); mb.revolve(np.stack([R, Z], 1), 'GlassDome', 144)
    obj('HUB_DomeGlass', mb.mesh('HUB_DomeGlass', 60), c, np.eye(4), root)
    mb = MB(72); n, m = 96, 12; tt = np.linspace(.03, math.pi - .03, m + 1); G = np.empty((m + 1, n, 3))
    for j in range(m + 1):
        r, zz = prof(tt[j]); a = (np.arange(n) + .5 * (j % 2)) * TAU / n; G[j] = np.stack([(r) * np.cos(a), (r) * np.sin(a), np.full(n, zz)], 1)
    A, B = [], []
    for j in range(m + 1):
        A.append(G[j]); B.append(np.roll(G[j], -1, 0))
        if j < m:
            A += [G[j], G[j]]; B += ([G[j + 1], np.roll(G[j + 1], 1, 0)] if j % 2 == 0 else [np.roll(G[j + 1], -1, 0), G[j + 1]])
    mb.cyls(np.concatenate(A), np.concatenate(B), .055, 'HullW', seg=4, caps=False)
    q = np.linspace(0, math.pi, 25); R, Z = prof(q)
    for i in range(24):
        a = i * TAU / 24; mb.tube(np.stack([(R + .05 * np.cos(q)) * math.cos(a), (R + .05 * np.cos(q)) * math.sin(a), Z + .05], 1), .17, 'HullW', 6)
    for r0, r1, s in ((b0 - .3, b0 + .9, 1), (a0 + .3, a0 - .7, -1)):
        pr = [(r1, z), (r1, z + .75), (r1 - s * .25, z + 1.0), (r0, z + 1.0)]; pr = pr if s > 0 else pr[::-1]
        mb.lathe(pr, 'HullW', 144); mb.lathe([(r1 + s * .02, z + .3), (r1 + s * .02, z + .5)][::s], 'LWarm', 144)
    # terrain
    na, nr = 160, 18; u = np.linspace(0, TAU, na + 1); v = np.linspace(b0 - .3, a0 + .3, nr + 1); U, V = np.meshgrid(u, v, indexing='ij')
    hgt = .35 + .45 * np.sin(3 * U + V * .4) * np.sin(V * .55) + .5 * np.exp(-((V - 24.5) / 1.6)**2) * (1 + np.sin(5 * U)) * .7
    edge = np.clip(np.minimum(V - a0 - .3, b0 - .3 - V) / 1.2, 0, 1); hgt *= edge
    mb.grid(np.stack([V * np.cos(U), V * np.sin(U), z + .3 + hgt], -1), 'Ground')
    a = np.linspace(0, TAU, 241); rr = 21 + 1.3 * np.sin(4 * a); X = np.stack([np.stack([(rr + d) * np.cos(a), (rr + d) * np.sin(a), np.full(241, z + .95)], 1) for d in (.75, -.75)], 1); mb.grid(X, 'Water')
    for f, w in ((lambda a: 25.6 + .5 * np.sin(6 * a), .28), (lambda a: 17.2 + .5 * np.sin(6 * a + 1), .28)):
        rr = f(a); hg = .35 + .45 * np.sin(3 * a + rr * .4) * np.sin(rr * .55) + .5 * np.exp(-((rr - 24.5) / 1.6)**2) * (1 + np.sin(5 * a)) * .7
        mb.grid(np.stack([np.stack([(rr + d) * np.cos(a), (rr + d) * np.sin(a), z + .36 + hg], 1) for d in (w, -w)], 1), 'Path')
    mb.torus(rc, .11, 'LSun', 96, 6, z + .7 + hh - .55)
    for q in (.62, math.pi - .62):
        R_, Z_ = prof(q); mb.torus(float(R_) + (-.35 if q < 1.5 else .35), .07, 'LSun', 96, 5, float(Z_) - .2)
    r = mb.rng; n = 3600; an = r.uniform(0, TAU, n); rr = r.uniform(a0 + 1.0, b0 - 1.0, n); wv = 21 + 1.3 * np.sin(4 * an)
    k = (np.abs(rr - wv) > 1.0) & (np.abs(rr - 25.6 - .5 * np.sin(6 * an)) > .45) & (np.abs(rr - 17.2 - .5 * np.sin(6 * an + 1)) > .45) & (np.sin(an * 7 + rr) + r.uniform(-1, 1, n) > -.6); an, rr = an[k], rr[k]
    hg = .35 + .45 * np.sin(3 * an + rr * .4) * np.sin(rr * .55) + .5 * np.exp(-((rr - 24.5) / 1.6)**2) * (1 + np.sin(5 * an)) * .7
    s = r.uniform(.22, .62, len(an)) * (.7 + .5 * r.random(len(an))); blobs(mb, np.stack([rr * np.cos(an), rr * np.sin(an), z + .3 + hg + s * .9], 1), s, 'Foliage', 1, .2, 1.15)
    n = 26
    for i in range(n):
        q = i * TAU / n + .06; mb.push(rotz(q) @ trans(23.2 if i % 2 else 18.9, 0, z + .8)); h = 1.0 + 1.5 * r.random()
        w = plane((.9, 0, 0), (0, 1, 0), (0, 0, 1)); mb.boxes([[0, 0, h / 2]], (1.7, 1.9, h), 'HullW', ch=.12); mb.patch(w, -.8, .8, .15, h - .2, 'WinCity', 1, 1, -.03); mb.push(rotz(math.pi)); mb.patch(w, -.8, .8, .15, h - .2, 'WinCity', 1, 1, -.03); mb.pop(); mb.boxes([[0, 0, h + .05]], (1.2, 1.4, .12), 'Ground'); mb.pop()
    a = np.arange(72) * TAU / 72; mb.boxes(np.concatenate([np.stack([q * np.cos(a), q * np.sin(a), np.full(72, z + 1.35)], 1) for q in (19.0, 23.2)]), (.13, .13, .13), 'LWarm')
    obj('HUB_DomeInside', mb.mesh('HUB_DomeInside'), c, np.eye(4), root)


def spire(c, root):
    mb = MB(81); z = ZD
    P = [(13.0, z), (13.0, 26.4), (12.2, 27.4), (10.2, 28.0), (10.2, 31.6), (9.4, 32.4), (7.6, 33.2), (7.0, 36.5)]
    mb.lathe(P, ['HullG', 'HullW', 'HullW', 'HullD', 'HullW', 'HullW', 'HullG'], 96)
    s = cone(*P[0], *P[1]); mb.patch(s, 0, TAU, 1.2, 8.4, 'WinCity', 96, 1, .02)
    for i in range(24):
        mb.push(rotz(i * TAU / 24)); mb.boxes([[13.15, 0, 22]], (.6, .5, 9), 'HullW', ch=.1); mb.pop()
    s = cone(*P[3], *P[4]); mb.patch(s, 0, TAU, .3, 3.3, 'Win', 96, 1, .02)
    # tower shaft: smooth fluted taper
    zz = np.linspace(33.5, 68, 60); rr = curve_interp([33.5, 38, 44, 50, 58, 64, 68], [6.6, 5.1, 4.1, 3.6, 3.0, 2.7, 3.1])(zz); a = np.linspace(0, TAU, 97)
    A, Z = np.meshgrid(a, zz, indexing='ij'); R = rr[None] * (1 + .075 * np.abs(np.cos(4 * A))**.7); mb.grid(np.stack([R * np.cos(A), R * np.sin(A), Z], -1), 'HullW')
    f = curve_interp([33.5, 38, 44, 50, 58, 64, 68], [6.6, 5.1, 4.1, 3.6, 3.0, 2.7, 3.1])
    for i in range(8):
        mb.push(rotz((i + .5) * TAU / 8))
        q = np.linspace(37, 64, 28); mb.tube(np.stack([f(q) * 1.005 + .02, 0 * q, q], 1), .10, 'LCool' if i % 2 else 'Gold', 6); mb.pop()
        # swept buttress blades
        mb.push(rotz(i * TAU / 8)); q = np.linspace(0, 1, 26); zb = 27.6 + q * 26.4; xo = 6.0 * (1 - q)**1.9 + f(np.maximum(zb, 33.5)) + .55 * (1 - q); xi = f(np.maximum(zb, 33.5)) * .8
        for y, fl in ((.26, 1), (-.26, -1)):
            X = np.stack([np.stack([xi, np.full(26, y), zb], 1), np.stack([xo, np.full(26, y * .35), zb], 1)], 0); mb.grid(X, 'HullW', flip=fl > 0)
        X = np.stack([np.stack([xo, np.full(26, -.26 * .35), zb], 1), np.stack([xo, np.full(26, .26 * .35), zb], 1)], 0); mb.grid(X, 'Gold')
        mb.tube(np.stack([xo + .04, 0 * q, zb], 1), .075, 'Gold', 6); mb.pop()
    # service discs
    for zc, r0, r1 in ((42.5, 4.0, 6.0), (61.5, 2.6, 5.2)):
        mb.lathe([(r0, zc - .7), (r1 - .5, zc - .35), (r1, zc), (r1 - .2, zc + .35), (r0, zc + .7)], ['HullG', 'HullW', 'HullW', 'HullG'], 72); mb.lathe([(r1 + .02, zc - .02), (r1 - .06, zc + .13)], 'LWarm', 72)
    obj('HUB_Spire', mb.mesh('HUB_Spire'), c, np.eye(4), root)


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); rotor = kit.obj('RING_ROTOR', None, coll('30_RING', sp), np.eye(4), root)
    c = coll('20_HUB', sp); collar(c, root); rotor_drum(coll('30_RING', sp), rotor); hangars(c, root); deck_(c, root); dome(c, root); spire(c, root)
