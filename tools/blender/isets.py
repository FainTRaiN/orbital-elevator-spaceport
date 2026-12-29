"""The seven walkable sets. Local frames are in metres: +X right, +Y ahead, Z up."""
import math
import numpy as np
import kit, hub, pier, gallery
from kit import *
from iprops import *

HP = math.pi / 2; BLOBS = None          # exterior tree crowns (centre BU, radius BU) that the greenhouse replaces with leaves
CRAFT = None; LIFT = 2.6                # the hangar's shuttle as a BVH in hangar metres, raised so people can walk under it
BAY = lambda: outward(285, 350.0, 9.3)
GREEN = lambda: outward(-90, 188.0, 18.5)
BARE = 76.0                             # trees nearer than this to the middle of the greenhouse (m) are leaves all the way in; farther ones keep a dark heart
HOUSES, LAMPS = (), ()                  # what stands among the far trees of the greenhouse (garden metres), read back from the hub's generator: houses (frame, height of the roof) and lamps
DECK = lambda: np.array([[0, 0, -1, 131.4], [0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1.]]) @ scl(.1)          # the ring deck in rotor BU
CITY = None                             # what stands around that deck: houses, tree crowns, lamps (deck metres), read back from the ring's generator


class Set:
    def __init__(s, key, title, sub, M, seed, parent='station'):
        s.key, s.title, s.sub, s.M, s.parent = key, title, sub, M, parent; s.mb = MB(seed); s.gl = MB(seed + 1); s.lights = []; s.areas = []; s.solids = []; s.screens = []; s.info = []; s.belts = []; s.fields = []; s.portals = []; s.dock = None; s.sun = True; s.unshade = []; s.veil = None

    def circle(s, x, y, r):
        s.solids.append(dict(t='c', x=x, y=y, r=r))

    def box(s, x, y, hx, hy, a=0.0):
        s.solids.append(dict(t='b', x=x, y=y, hx=hx, hy=hy, a=a))

    def disc(s, x, y, r, z=0.0):
        s.areas.append(dict(t='disc', x=x, y=y, r=r, z=z))

    def rect(s, x0, x1, y0, y1, z=0.0):
        s.areas.append(dict(t='rect', x0=x0, x1=x1, y0=y0, y1=y1, z=z))

    def ring(s, cx, cy, r0, r1, a0=0.0, a1=TAU, z=0.0):
        """Annular sector; angles are measured from +Y towards -X."""
        s.areas.append(dict(t='ring', x=cx, y=cy, r0=r0, r1=r1, a0=a0, a1=a1, z=z))

    def line(s, P, w, arch=0.0, z=0.0):
        s.areas.append(dict(t='line', p=[[float(a), float(b)] for a, b in P], w=w, arch=arch, z=z))

    def light(s, loc, aim, sx, sy, E, area, col=(1, .93, .84)):
        """Bake-only fill. E = wanted mean irradiance over `area` square metres."""
        s.lights.append((loc, aim, sx, sy, E * area / 100, col))

    def screen(s, kind, x, y, z, yaw, w, h, glow=(.10, .35, .6)):
        """Live display facing -Y at yaw 0."""
        s.screens.append(dict(kind=kind, x=x, y=y, z=z, yaw=yaw, w=w, h=h)); s.mb.boxes([(np.array([x, y, z]) + rotz(yaw)[:3, :3] @ np.array([0, .10, 0]))], (w + .24, .16, h + .24), 'IDark', rotz(yaw)[None, :3, :3], ch=.04); s.lights.append(((np.array([x, y, z]) + rotz(yaw)[:3, :3] @ np.array([0, -.12, 0])).tolist(), (np.array([x, y, z]) + rotz(yaw)[:3, :3] @ np.array([0, -5., 0])).tolist(), w, h, .9 * w * h / 100, glow))

    def who(s, x, y, yaw=None, pose='stand', style=None, z=0.0, h=None, prop=None):
        r = s.mb.rng; yaw = r.uniform(0, TAU) if yaw is None else yaw; style = style or ('suit', 'navy', 'casual', 'light', 'coat', 'coat2', 'dress', 'dress2', 'teal', 'grey')[r.integers(10)]; person(s.mb, trans(x, y, z) @ rotz(yaw), pose, style, r.uniform(1.60, 1.86) if h is None else h, prop=prop); s.circle(x, y, .30)
        if prop == 'case':
            q = rotz(yaw)[:3, :3] @ np.array([-.34, -.36, 0]); s.circle(x + q[0], y + q[1], .26)

    def bot(s, x, y, yaw=0.0, h=1.58, warm=False, z=0.0):
        guide(s.mb, trans(x, y, z) @ rotz(yaw), h, warm); s.circle(x, y, .30)

    def group(s, x, y, n=3, R=.75, poses=('stand', 'fold', 'point', 'stand', 'phone', 'back')):
        r = s.mb.rng; a0 = r.uniform(0, TAU)
        for i in range(n):
            a = a0 + i * TAU / n + r.uniform(-.2, .2); q = R * r.uniform(.85, 1.15); s.who(x + q * math.cos(a), y + q * math.sin(a), a + math.pi + r.uniform(-.25, .25), poses[r.integers(len(poses))])

    def bed_ring(s, x, y, r):
        s.circle(x, y, r)

    def seatrow(s, x, y, yaw, n=5, fill=.4, tone=None):
        """Seat row with some sitters; yaw is where sitters look."""
        seats(s.mb, trans(x, y, 0) @ rotz(yaw), n, tone); r = s.mb.rng; c, q = math.cos(yaw), math.sin(yaw); s.box(x - .1 * c, y - .1 * q, .36, n * .33 + .05, yaw)
        for i in range(n):
            if r.random() < fill:
                o = (i - (n - 1) / 2) * .66; person(s.mb, trans(x - q * o, y + c * o, 0) @ rotz(yaw + r.uniform(-.2, .2)) @ trans(-.10, 0, 0), 'sit', ('suit', 'navy', 'casual', 'light', 'coat', 'teal', 'grey')[r.integers(7)], r.uniform(1.60, 1.84))
                if r.random() < .5:
                    suitcase(s.mb, trans(x - q * o + .75 * c, y + c * o + .75 * q, 0) @ rotz(yaw + HP)); s.circle(x - q * o + .75 * c, y + c * o + .75 * q, .28)

    def pod_dock(s, x, y, yaw, H=5.0, shaft=False):
        """yaw 0: door towards +Y."""
        dock(s.mb, s.gl, trans(x, y, 0) @ rotz(yaw), H, shaft); s.dock = dict(x=x, y=y, yaw=yaw)
        for a in np.linspace(HP + .60, HP + TAU - .60, 15):
            q = a + yaw; s.circle(x + (PR + .62) * math.cos(q), y + (PR + .62) * math.sin(q), .62)

    def hatch(s, c, n=(0, 0, 1), r=3.6, wall=.38, h=2.2, ties=()):
        """Round gate the pod flies through: a lit sleeve around axis n at c, closed by a film that holds the air."""
        q = unit(np.asarray(n, float)); a = unit(np.cross((0, 0, 1) if abs(q[2]) < .9 else (0, 1, 0), q)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = a, np.cross(q, a), q, c; mb = s.mb; st = mb.rng; mb.rng = np.random.default_rng(3); R = r + wall; mb.push(M)
        mb.lathe([(r, -h), (R, -h), (R, -h * .36), (R + .15, -h * .30), (R + .15, h * .30), (R, h * .36), (R, h), (r, h), (r, h * .72), (r, h * .60), (r, -h * .60), (r, -h * .72), (r, -h)], ['IWallG', 'IShell', 'IShell', 'IGold', 'IShell', 'IShell', 'IWallG', 'IShell', 'ILitC', 'IWallG', 'ILitC', 'IShell'], 72); mb.pop()
        for p in ties:
            v = np.asarray(p, float) - c; v = unit(v - q * (v @ q)); mb.tube(np.array([np.asarray(c) + v * (R - .05), p]), .20, 'IShell', 12, rnd=.5)
        mb.rng = st; s.fields.append(dict(c=[float(v) for v in c], n=[float(v) for v in q], r=r))


def outward(phi, r0, z):
    """Frame standing at hub azimuth phi (deg), radius r0 (m), height z (BU), looking away from the axis."""
    return rotz(rad(phi)) @ trans(0, 0, z) @ scl(.1) @ rotz(-HP) @ trans(0, r0, 0)


def polar(r0):
    return trans(0, -r0, 0) @ rotz(HP)


def punch(mb, X, mat, x, y, R):
    """mb.grid with a round hole (seen in plan) at (x, y)."""
    nu, nv = X.shape[:2]; F = grid_faces(nu, nv); V = X.reshape(-1, 3).copy(); U, W = (np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=i), axis=2).mean(1 - i))]) for i in (0, 1)); uv = np.stack(np.meshgrid(U, W, indexing='ij'), -1).reshape(-1, 2); c = V[F].mean(1); F = F[np.hypot(c[:, 0] - x, c[:, 1] - y) > R]; d = V[:, :2] - [x, y]; q = np.linalg.norm(d, axis=1); k = q < R; V[k, :2] = np.array([x, y]) + d[k] / q[k][:, None] * R; mb.add(V, F, mat, uv[F], mb.rng.random())


def path3(P, n):
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); q = np.linspace(0, s[-1], n); return np.stack([curve_interp(s, P[:, i])(q) for i in range(P.shape[1])], 1)


# ==============================================================================================
def terminal():
    R0 = 200.0; S = Set('terminal', '승강 터미널', '지상에서 35,786 km · 도착 홀', outward(-35.625, R0, -25.45), 701); mb, gl = S.mb, S.gl; T = polar(R0); A = rad(13.125); at = lambda r, a: (-r * math.sin(a), r * math.cos(a) - R0)
    mb.push(T); gl.M = T
    for r0, r1, m in ((148, 164, 'IFloor'), (164, 165, 'IFloorD'), (165, 196, 'IFloor'), (196, 197, 'IFloorD'), (197, 226.6, 'IFloor'), (226.6, 229.4, 'IFloorD')):
        mb.lathe([(r1, 0), (r0, 0)], m, 60, -A, A)
    for r in (164.5, 196.5):
        mb.lathe([(r + .05, .012), (r - .05, .012)], 'ILitC', 60, -A, A)
    # glass floor over 35,786 km of nothing
    gl.lathe([(252.2, 0), (229.4, 0)], 'IGlassF', 48, -A, A); n = 24
    for i in range(n + 1):
        a = -A + 2 * A * i / n; mb.boxes([[240.8 * math.cos(a), 240.8 * math.sin(a), -.36]], (22.9, .14, .62), 'IShell', rotz(a)[None, :3, :3], ch=.03, rnd=.5); mb.boxes([[240.8 * math.cos(a), 240.8 * math.sin(a), -.028]], (22.6, .05, .02), 'ILitC' if i % 4 == 0 else 'IMetal', rotz(a)[None, :3, :3])
    for r in (229.6, 236.9, 244.5, 252.0):
        mb.lathe([(r - .10, -.66), (r + .10, -.66), (r + .10, -.02), (r - .10, -.02), (r - .10, -.66)], 'IShell', 48, -A, A, .5)
    mb.lathe([(229.3, -9), (229.3, -.02)], 'IWallG', 48, -A, A); mb.lathe([(229.36, -1.6), (229.36, -1.3)], 'ILitW', 48, -A, A)
    # vault: grown ribs, timber between them, glass towards space
    V = path3([(150.4, 0), (150.4, 14), (151.6, 22), (156.5, 28.6), (167, 33), (182, 35.6), (200, 36.2), (216, 34.8), (231, 30.6), (242.5, 23.4), (249.6, 14.4), (253.2, 5.5), (253.8, 0), (253.4, -7)], 90); tp = np.interp(np.arange(90), [0, 22, 55, 80, 89], [1.35, 1.1, .85, 1.0, 1.2]); jg = int(np.argmin(np.abs(V[:, 0] - 213))); jw = int(np.argmin(np.abs(V[:, 1] - 25.5) + (V[:, 0] > 180) * 99)); j0 = int(np.argmin(np.hypot(V[:, 0] - 253.8, V[:, 1])))
    ang = np.linspace(-A, A, 9); pl = lambda a, P, o=0.0: np.stack([P[:, 0] * math.cos(a) - o * math.sin(a), P[:, 0] * math.sin(a) + o * math.cos(a), P[:, 1]], 1)
    foot = 4                                  # the ribs spring from above the gate passages, behind the wall
    for a in ang:
        rib(mb, pl(a, V[foot:]), 1.15, .74, 'Grown', (-math.sin(a), math.cos(a), 0), tp[foot:], (12 - foot, jg - foot, 74 - foot)); q = V[jw:jg]
        for o in (.52, -.52):
            c = pl(a, q + [0, .10], o); mb.grid(np.stack([c - np.array([-math.sin(a), math.cos(a), 0]) * .16 * np.sign(o) * -1, c], 1), 'ILitN', flip=o < 0)
    o_ = V[jw:jg + 1] + [0, .55]; u = np.linspace(-A, A, 49); punch(mb, np.stack([pl(a, o_) for a in u]), 'IWood', R0 - 13.5, -27.5, 3.9)
    Q = V[jg:j0 + 1]; gl.grid(np.stack([pl(a, Q + [.25, .25]) for a in u]), 'IGlass')
    for i in range(25):
        if i % 3:
            a = -A + 2 * A * i / 24; mb.tube(pl(a, Q), .085, 'IShell', 8, rnd=.5)
    for j in range(jg, j0, 5):
        P = V[j]; mb.tube(np.stack([P[0] * np.cos(u), P[0] * np.sin(u), np.full(49, P[1])], 1), .07 if (j - jg) % 10 else .13, 'IShell', 7, up=(0, 0, 1), rnd=.5)
    # end walls: closed to the glass line, then glazed
    for s in (1, -1):
        a = s * A; k = np.linspace(0, 1, 13)
        for m_, q, b in ((mb, V[:jg + 1], 'IWall'), (gl, V[jg:j0 + 1], 'IGlass')):
            X = np.stack([np.stack([q[:, 0] * math.cos(a), q[:, 0] * math.sin(a), q[:, 1] * t], 1) for t in k], 1); m_.grid(X, b, flip=s < 0)
        mb.boxes([[213 * math.cos(a), 213 * math.sin(a), 17.4]], (.6, .7, 34.8), 'IShell', rotz(a)[None, :3, :3], ch=.1, rnd=.5)
    # gate wall and portals
    pa = (rad(-7.5), 0.0, rad(7.5)); hw = 3.55 / 152; cut = [-A] + sum([[p - hw, p + hw] for p in pa], []) + [A]
    for a0, a1 in zip(cut[::2], cut[1::2]):
        mb.lathe([(152, 0), (152, 5.7)], 'IWallG', max(3, int((a1 - a0) * 152 / 1.2)), a0, a1)
        for a in np.arange(a0 + .004, a1 - .003, .0062):
            mb.boxes([[152.16 * math.cos(a), 152.16 * math.sin(a), 2.85]], (.34, .11, 5.5), 'IWoodP', rotz(a)[None, :3, :3], ch=.02)
    mb.lathe([(152, 5.7), (152, 26)], 'IWall', 60, -A, A); mb.lathe([(152.30, 5.62), (152.42, 5.72), (152.42, 6.02), (152.0, 6.10)], ['ILitW', 'IShell', 'IShell'], 60, -A, A); mb.lathe([(152.0, 18.9), (152.5, 19.1), (152.5, 19.35), (152.0, 19.5)], ['ILitW', 'IShell', 'IShell'], 60, -A, A)
    mb.pop(); gl.M = None
    y0 = 152 - R0
    for i, a in enumerate(pa):
        x, y = at(152, a); M = trans(x, y, 0) @ rotz(a) @ rotz(math.pi); portal(mb, M @ trans(0, .15, 0), 6.2, 4.7, 1.0, None, 'ILitC' if i == 1 else 'ILitW'); mb.push(M); w = 3.5; D = 7.6                       # +y runs into the wall
        mb.grid(np.array([[[-w, .3, .012], [-w, D, .012]], [[w, .3, .012], [w, D, .012]]], float), 'IFloorD'); mb.grid(np.array([[[-w, D, 5.2], [-w, .3, 5.2]], [[w, D, 5.2], [w, .3, 5.2]]], float), 'IWall')
        for s in (-1, 1):
            mb.grid(np.array([[[s * w, .3, 0], [s * w, .3, 5.2]], [[s * w, D, 0], [s * w, D, 5.2]]], float), 'IWall', flip=s > 0); mb.boxes([[s * (w - .05), D / 2, 1.1]], (.05, D - 1.2, .10), 'IWoodP', ch=.02); mb.boxes([[s * (w - .03), D / 2, 4.6]], (.03, D - .6, .07), 'ILitC')
        mb.boxes([[0, 1.6 + 1.9 * k, 5.17] for k in range(3)], (5.4, .5, .05), 'ILitN')
        if i != 1:
            mb.boxes([[-1.62, D, 2.4], [1.62, D, 2.4]], (3.2, .24, 4.8), 'IShell', ch=.06, rnd=.5); mb.boxes([[0, D - .13, 2.4]], (.05, .04, 4.6), 'ILitA'); mb.push(trans(0, D - .14, 3.5) @ rotx(HP)); mb.text('다음 도착 38분' if i == 0 else '점검 중', .30, 'ILitA', np.eye(4), KO); mb.pop()
        mb.pop(); mb.push(trans(x, y, 7.05) @ rotz(a + math.pi) @ rotx(HP)); mb.text(f'도착 {i + 1:02d}', .78, 'ILitN', trans(0, 0, .5), KO); mb.pop()
    S.rect(-2.75, 2.75, -56.2, -44); S.circle(*at(152 - .3, pa[1] + hw * 1.12), .5); S.circle(*at(152 - .3, pa[1] - hw * 1.12), .5)
    # arrival car behind gate 02
    mb.push(trans(0, -63.2, 0)); w, d, h = 5.2, 6.6, 3.3; mb.grid(np.array([[[-w, -d, 0], [-w, d, 0]], [[w, -d, 0], [w, d, 0]]], float), 'ICarpet'); mb.grid(np.array([[[-w, d, h], [-w, -d, h]], [[w, d, h], [w, -d, h]]], float), 'IWall')
    for s in (-1, 1):
        mb.grid(np.array([[[s * w, -d, 0], [s * w, -d, 1.05]], [[s * w, d, 0], [s * w, d, 1.05]]], float), 'IWood', flip=s > 0); mb.grid(np.array([[[s * w, -d, 2.45], [s * w, -d, h]], [[s * w, d, 2.45], [s * w, d, h]]], float), 'IWall', flip=s > 0); mb.grid(np.array([[[s * (w + .1), -d, 1.05], [s * (w + .1), -d, 2.45]], [[s * (w + .1), d, 1.05], [s * (w + .1), d, 2.45]]], float), 'IVisor', flip=s > 0); mb.boxes([[s * w, y, 1.75] for y in np.linspace(-d, d, 6)], (.16, .22, 1.5), 'IShell', ch=.04, rnd=.5); mb.boxes([[s * (w - .04), 0, 2.52]], (.06, 2 * d - .4, .05), 'ILitW'); mb.boxes([[s * (w + .06), y, 1.75] for y in np.linspace(-d + 1.4, d - 1.4, 5)], (.02, .08, 1.1), 'ILitC'); mb.boxes([[s * 2.6, 0, h - .03]], (.5, 2 * d - .8, .05), 'ILitN')
    mb.grid(np.array([[[-w, -d, 0], [-w, -d, h]], [[w, -d, 0], [w, -d, h]]], float), 'IWood', flip=True); mb.grid(np.array([[[-w, d, 0], [-w, d, h]], [[-3.1, d, 0], [-3.1, d, h]]], float), 'IWall'); mb.grid(np.array([[[3.1, d, 0], [3.1, d, h]], [[w, d, 0], [w, d, h]]], float), 'IWall')
    # gangway between the car and the gate, 1 m of floor, cheeks and lintel
    mb.boxes([[s * 3.42, d + .52, 2.6] for s in (-1, 1)], (.62, 1.10, 5.3), 'IShell', ch=.03, rnd=.5); mb.boxes([[0, d + .52, 4.32]], (6.3, 1.10, 1.98), 'IShell', ch=.03, rnd=.5); mb.boxes([[0, d + .50, -.02]], (6.4, 1.16, .05), 'IMetal', ch=.01); mb.boxes([[0, d + 1.09, 3.5]], (5.9, .04, .05), 'ILitC'); mb.pop()
    S.rect(-4.9, 4.9, -69.3, -56.8); S.rect(-2.75, 2.75, -57.2, -55.6)
    for s in (-1, 1):
        for y in (-67.2, -63.2, -59.2):
            seats(mb, trans(s * 4.55, y, 0) @ rotz(0 if s < 0 else math.pi), 5, .12); S.box(s * 4.55, y, .40, 1.68)
            if y != -63.2:
                person(mb, trans(s * 4.65, y + s * .66, 0) @ rotz(0 if s < 0 else math.pi), 'sit', 'casual' if s > 0 else 'navy')
    S.screen('car', 0, -69.66, 1.95, math.pi, 4.4, 1.5); S.bot(2.6, -57.6, rad(200)); S.door = dict(x=0, y=-56.35, w=6.0, h=3.3)
    # the board
    S.screen('board', 0, y0 + 1.35, 12.6, math.pi, 25.0, 7.4, (.45, .55, .65)); mb.push(trans(0, y0 + 1.1, 21.7) @ rotz(math.pi) @ rotx(HP)); mb.text('제1우주공항', 3.0, 'ILitW', np.eye(4), KO); mb.pop(); mb.push(trans(0, y0 + 1.1, 18.0) @ rotz(math.pi) @ rotx(HP)); mb.text('ORBITAL ELEVATOR 01', .86, 'ILitN', np.eye(4)); mb.pop()
    # identity arches
    for x in np.linspace(-7.6, 7.6, 5):
        scan_arch(mb, trans(x, -31, 0) @ rotz(math.pi)); S.box(x - 1.07, -31, .20, .30); S.box(x + .82, -31, .10, .30)
    for s in (-1, 1):
        rail(mb, gl, [(s * 8.9, -31), (s * 17.5, -31)], 1.15); S.box(s * 13.2, -31, 4.3, .12); planter(mb, trans(s * 19.6, -31, 0), 2.0, .55, 'tree', 11 + s, 5.2, None, 1300); S.circle(s * 19.6, -31, 2.05)
    hang_sign(mb, trans(0, -26, 0), [('걸어서 지나가면 입국 심사가 끝납니다', .40, 'ILitN', 0, .12), ('WALK THROUGH · IDENTITY CHECK', .20, 'ILitC', 0, -.30)], 12.0, 5.9, 35)
    hang_sign(mb, trans(-15, -17, 0), [('↑ 지구 전망창', .42, 'ILitN', 0, .14), ('EARTH VIEW', .20, 'ILitC', 0, -.30)], 6.0, 5.2, 35); hang_sign(mb, trans(15, -17, 0), [('캡슐 승강기 →', .42, 'ILitN', 0, .14), ('PODS TO ALL LEVELS', .20, 'ILitC', 0, -.30)], 6.4, 5.2, 35, False)
    # centre
    planter(mb, trans(0, -4, 0), 4.3, .60, 'trio', 5, 9.5, (rad(-250), rad(70)), 2300); S.circle(0, -4, 5.0)
    for i, (x, y, k) in enumerate(((-21, 12, 7), (21, 13, 8))):
        planter(mb, trans(x, y, 0), 2.7, .55, 'tree', k, 7.4, (rad(-60), rad(200)), 2000); S.circle(x, y, 3.42)
    desk(mb, trans(-17, -9, 0) @ rotz(rad(-20)), 2.7); S.circle(-17, -9, 2.9); S.bot(-17, -9, rad(-20), warm=True); S.bot(-17.9, -7.6, rad(60)); mb.push(trans(-17, -9, 4.4)); mb.lathe([(1.5, .0), (1.5, .55)], 'IDark', 48); mb.lathe([(1.52, -.02), (1.40, -.02)][::-1], 'ILitC', 48); mb.cyls([[0, 0, .5]], [[0, 0, 31]], .02, 'IMetal', seg=6, caps=False)
    for k in range(3):
        mb.push(rotz(k * TAU / 3) @ trans(0, -1.53, .27) @ rotx(HP)); mb.text('안내', .42, 'ILitN', np.eye(4), KO); mb.pop()
    mb.pop()
    # tea bar
    bar(mb, trans(-39.5, 2, 0), 9.0); S.box(-39.5, 2, .5, 4.6); S.box(-41.6, 2, .4, 4.7); pendant(mb, [(-39.1, y, 2.9) for y in (-1.2, .6, 2.4, 4.2, 6)], 8.5, .24, .22); mb.boxes([[-40.3, 2, 8.6]], (3.6, 9.6, .16), 'IWood', ch=.03)
    for y in (-.6, 1.0, 2.6, 4.2, 5.6):
        stool(mb, trans(-38.4, y, 0)); S.circle(-38.4, y, .24)
    for i, (x, y) in enumerate(((-34.6, -4), (-33.4, .8), (-34.8, 5.6), (-30.4, -2.0), (-30.2, 4.6), (-33.0, 10.0))):
        table(mb, trans(x, y, 0), .42, .74, 3); S.circle(x, y, .95)
        if i % 2 == 0:
            a = i * 1.1; person(mb, trans(x, y, 0) @ rotz(a) @ trans(-.80, 0, .03), 'sit', ('light', 'coat2', 'teal')[i // 2])
    S.bot(-40.7, 2.6, 0, 1.6, True); S.who(-38.0, 7.2, math.pi, 'stand', 'coat')
    for x in (-27, -16.2, -5.4, 5.4, 16.2, 27):
        S.seatrow(x, 21.2 - .0022 * x * x, HP, 6, .38, .12 if abs(x) < 20 else .42)
    S.pod_dock(27.5, -13.5, rad(45), 34.0, True); S.hatch((27.5, -13.5, 36.6), h=2.6); totem(mb, trans(21.8, -14.2, 0) @ rotz(rad(38)), '캡슐 승강기', ['온실 정원', '관제 갤러리', 'AI 코어 전망대', '격납고 10', '여객 부두 E', '링 도시']); S.box(21.8, -14.2, .5, .2, rad(38))
    # living wall on the left flank, history wall on the right
    r = mb.rng; n = 5600; q = r.uniform(171.2, 206.8, n); z = r.uniform(.7, 11.9, n); a = A - .16 / q; mb.push(T); f = np.sin(q * .55) * np.sin(z * .8 + q * .2); o = np.array([math.sin(A), -math.cos(A), 0]); sprays(mb, np.stack([q * np.cos(a), q * np.sin(a), z], 1) + o * (.05 + .30 * np.clip(.5 + .5 * f, 0, 1)[:, None] * r.random((n, 1))), o + [0, 0, .35] + r.normal(size=(n, 3)) * .42, r.uniform(.30, .62, n), np.clip(.26 + .24 * f + r.uniform(-.06, .06, n), 0, .999), .8); k = np.array([171.0, 189.0, 207.0]); X = np.stack([np.stack([k * math.cos(A), k * math.sin(A), 0 * k + h_], 1) + o * .10 for h_ in (.5, 12.1)], 1); mb.grid(X, 'IGrass', flip=True, uv=np.stack([np.stack([k, 0 * k + h_], -1) for h_ in (.5, 12.1)], 1)); mb.boxes([[189 * math.cos(A - .0012), 189 * math.sin(A - .0012), .3]], (37, .5, .6), 'IStone', rotz(A)[None, :3, :3], ch=.04); mb.pop()
    x, y = at(189, -A); S.screen('scale', x - .55, y, 6.4, -HP - A + math.pi * 0, 30.0, 9.6, (.12, .30, .5))
    # travellers
    for x, y, yaw, p, st, pr in ((-7.6, -36.5, HP, 'case', 'coat', 'case'), (-3.6, -38.2, HP, 'case', 'suit', 'case'), (3.9, -34.6, HP, 'stand', 'casual', 'pack'), (7.4, -37.0, HP, 'phone', 'dress', None), (-3.4, -27.4, 1.2, 'case', 'navy', 'case'), (3.6, -24.2, 1.8, 'point', 'teal', 'pack'), (8.8, -22.4, 2.4, 'phone', 'coat2', None), (-10.5, -13, 3.0, 'fold', 'light', None), (-12.8, -11.4, 2.7, 'point', 'grey', None), (19.6, -9.0, -.5, 'stand', 'suit', 'case'), (21.6, -7.2, -.9, 'phone', 'dress2', None)):
        S.who(x, y, yaw, p, st, prop=pr)
    for x, y, n in ((8.5, 5.5, 3), (-9.5, 7.5, 4), (12, 24.8, 3), (-20.5, 25.6, 2), (0, 26.5, 3), (30, 6, 3), (31.5, 19, 2)):
        S.group(x, y, n)
    for x, y, yaw, p in ((-4.2, 40.5, 1.4, 'stand'), (-3.2, 40.9, 1.7, 'point'), (9.5, 47.5, 1.2, 'back'), (-14.5, 46.0, 1.8, 'fold'), (-15.6, 45.6, 1.4, 'stand'), (20.5, 41.8, 1.5, 'phone'), (28, 38, 1.1, 'back')):
        S.who(x, y, yaw, p)
    S.who(-3.7, 41.3, 1.5, 'stand', 'casual', h=1.18); S.bot(4.4, 34.0, -1.2); S.bot(-26, 31, -.4); S.bot(11.4, -20, -1.9)
    for x, y, a in ((-9, -20.5, .5), (24, -1.5, 2.2), (-26.5, -14, 1.2)):
        porter(mb, trans(x, y, 0) @ rotz(a), 3); S.box(x, y, .7, .45, a)
    S.ring(0, -R0, 153.0, 251.3, -A + .0045, A - .0045); S.box(-41.6, 2, .5, 5)
    S.light((0, -10, 33), (0, -10, 0), 60, 55, 1.9, 6500); S.light((0, 27, 27), (0, 24, 0), 60, 12, .6, 2600, (.82, .90, 1.0)); S.light((0, -63.2, 3.2), (0, -63.2, 0), 8, 11, 1.6, 130); S.light((0, -52, 5.0), (0, -52, 0), 5, 6, 1.8, 60); S.light((-38, 2, 7.5), (-37, 2, 0), 5, 9, 1.5, 150, (1, .72, .44)); S.light((-189 * math.sin(A) + 5.5, 189 * math.cos(A) - R0 + 1.3, 15), (-189 * math.sin(A), 189 * math.cos(A) - R0, 4.5), 36, 2.2, 3.4, 440, (1, .96, .88))
    S.spawn = (0, -65.5, HP); S.start = (0, -40.5, HP)
    S.info += [dict(x=0, y=46.5, r=9, t='발밑의 지구', d='바닥 유리 아래로 35,786 km를 내려가면 지구입니다. 가운데 검은 줄기가 적도까지 이어지는 테더입니다.'), dict(x=17, y=-8.5, r=6, t='캡슐 승강기', d='캡슐에 타서 E 키를 누르면 일곱 곳 어디로든 갈 수 있습니다.'), dict(x=35, y=-11, r=8, t='정지궤도의 높이', d='벽의 그림은 지구와 역의 거리를 실제 비율로 그린 것입니다. 국제우주정거장은 지표에 붙어 보일 만큼 낮습니다.')]
    S.probe = (0, 4, 7.0); S.pbox = (46, 53, 36)
    return S


# ==============================================================================================
def garden():
    R0 = 188.0; ZG = 18.5; S = Set('garden', '온실 정원', '중앙 항만 상부 · 숲이 만드는 공기', GREEN(), 711); mb, gl = S.mb, S.gl; r = mb.rng

    def hub_uv(x, y):
        return rad(-90) + np.arctan2(-x, y + R0), np.hypot(x, y + R0) / 10

    GU, GV = np.meshgrid(np.linspace(0, TAU, 161), np.linspace(28.1, 14.1, 19), indexing='ij'); GH = (.35 + .45 * np.sin(3 * GU + GV * .4) * np.sin(GV * .55) + .5 * np.exp(-((GV - 24.5) / 1.6)**2) * (1 + np.sin(5 * GU)) * .7) * np.clip(np.minimum(GV - 14.1, 28.1 - GV) / 1.2, 0, 1)

    def old(x, y):                            # the ground of the exterior model, facet for facet, so that ours runs into it
        U, V = hub_uv(x, y); i = (U % TAU) * 160 / TAU; j = np.clip((28.1 - V) * 18 / 14, 0, 17.999); a, b = np.floor(i).astype(int) % 160, np.floor(j).astype(int); f, g = i - np.floor(i), j - b; return (hub.ZD + .3 + (1 - g) * ((1 - f) * GH[a, b] + f * GH[a + 1, b]) + g * ((1 - f) * GH[a, b + 1] + f * GH[a + 1, b + 1]) - ZG) * 10
    rc = lambda U: 210 + 13 * np.sin(4 * U)
    canal = lambda x, y: hub_uv(x, y)[1] * 10 - rc(hub_uv(x, y)[0])
    sst = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1))
    aa = np.linspace(rad(-10.5), rad(10.5), 40); near = np.stack([-(rc(rad(-90) + aa) - 11.0) * np.sin(aa), (rc(rad(-90) + aa) - 11.0) * np.cos(aa) - R0], 1); far = np.stack([-(rc(rad(-90) + aa) + 11.5) * np.sin(aa), (rc(rad(-90) + aa) + 11.5) * np.cos(aa) - R0], 1)
    PL = [(0.0, -7.0, 13.5), (0.0, 41.0, 9.0)]; loop = [(-10, -14), (-22, -18), (-32, -10), (-34, 2), (-32.6, 9), (-31.6, 14.8)]; loop2 = [(11, -13), (22, -17), (31, -11), (33.9, -2.4)]

    def dline(P, x, y):
        P = np.asarray(P, float); d = np.full(np.shape(x), 1e9)
        for a, b in zip(P[:-1], P[1:]):
            v = b - a; t = np.clip(((x - a[0]) * v[0] + (y - a[1]) * v[1]) / (v @ v), 0, 1); d = np.minimum(d, np.hypot(x - a[0] - v[0] * t, y - a[1] - v[1] * t))
        return d

    def walk(x, y):
        d = np.minimum(dline(near, x, y) - 1.7, dline(far, x, y) - 1.7); d = np.minimum(d, np.minimum(dline(loop, x, y), dline(loop2, x, y)) - 1.5); d = np.minimum(d, dline([(0, 0), (0, 50)], x, y) - 2.4)
        for a, b, q in PL:
            d = np.minimum(d, np.hypot(x - a, y - b) - q)
        return d

    def height(x, y):
        w = walk(x, y); hill = 2.4 * sst(2, 13, w) * (.6 + .4 * np.sin(x * .21 + 1.3) * np.cos(y * .17)) + .22 * np.sin(x * .9 + y * .7) * sst(.4, 3, w); c = np.abs(canal(x, y)); h = -3.4 + (3.4 + hill * sst(9, 14, c) - .06) * sst(6.4, 9.0, c); e = np.hypot(x, y - 8); return h + (old(x, y) - h) * sst(41, 52, e) - .06 * sst(50, 52, e)          # and dips under it at the seam
    n = 73; gx = np.linspace(-54, 54, n); gy = np.linspace(-47, 62, n); X, Y = np.meshgrid(gx, gy, indexing='ij'); Z = height(X, Y); F = grid_faces(n, n); c = np.stack([X, Y], -1).reshape(-1, 2)[F].mean(1); F = F[np.hypot(c[:, 0], c[:, 1] - 8) < 53.0]; Vt = np.stack([X, Y, Z], -1).reshape(-1, 3); mb.add(Vt, F, 'IGrass', Vt[F][:, :, :2], r.random(len(F)))
    S.cut = lambda P: np.hypot(P[:, 0], P[:, 1] - 8) < 52.0
    a = np.linspace(rad(-15.5), rad(15.5), 80); rr = rc(rad(-90) + a); X = np.stack([np.stack([-(rr + d) * np.sin(a), (rr + d) * np.cos(a) - R0, np.full(80, -1.5)], 1) for d in np.linspace(8.6, -8.6, 14)], 1); X[..., 2] -= .04 * sst(50, 52, np.hypot(X[..., 0], X[..., 1] - 8)); mb.grid(X, 'IWater')
    # paving
    for px, py, q in PL:
        mb.push(trans(px, py, 0)); mb.lathe([(q, -.5), (q, .02), (q - .45, .02)], 'IStone', 72); mb.lathe([(q - .45, .02), (q - .62, .02)], 'ILitW', 72) if q > 10 else None; mb.lathe([(q - (.62 if q > 10 else .45), .02), (2.6, .02)], 'IStoneP', 72); mb.lathe([(2.6, .02), (0, .02)], 'IWoodP', 48); mb.pop()

    def deck(P, w, z=.03, step=.155, rnd=None, zf=None):
        P = path3(np.asarray(P, float), 400); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); k = int(s[-1] / step); q = (np.arange(k) + .5) * step; C = np.stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], 1); t = np.gradient(C, axis=0); yaw = np.arctan2(t[:, 1], t[:, 0]); zz = np.full(k, z) if zf is None else zf(q / s[-1]); sl = np.gradient(zz) / step; R = np.stack([(rotz(b) @ roty(-math.atan(g)))[:3, :3] for b, g in zip(yaw, sl)]); mb.boxes(np.column_stack([C, zz - .03]), (step - .012, 2 * w, .06), 'IPlank', R, ch=.008, bottom=False); return C, yaw, zz
    deck(near, 1.9); deck(far, 1.9); arch = lambda t: .03 + 1.5 * np.sin(np.pi * np.clip(t, 0, 1)); C, yaw, zz = deck([(0, 12.2), (0, 22), (0, 32.0)], 1.9, zf=arch)
    for s in (-1, 1):
        t = np.linspace(0, 1, 30); P = np.stack([np.full(30, s * 1.86), 12.2 + 19.8 * t, arch(t)], 1); mb.tube(P + [0, 0, -.16], .13, 'IShell', 10, rnd=.5); mb.tube(P + [0, 0, 1.05], .035, 'IWoodP', 8); mb.cyls(P[::2], P[::2] + [0, 0, 1.03], .014, 'IMetal', seg=6, caps=False); mb.tube(P + [0, 0, .10], .012, 'ILitW', 5); b = np.stack([np.full(24, s * 1.6), 12.2 + 19.8 * np.linspace(0, 1, 24), -1.9 + 3.0 * np.sin(np.pi * np.linspace(0, 1, 24))**.8 - .1], 1); mb.tube(b, .17, 'Grown', 10)
    for L in (loop, loop2):
        P = path3(np.array(L, float), 60); t = np.gradient(P, axis=0); q = unit(np.stack([-t[:, 1], t[:, 0]], 1)); mb.grid(np.stack([np.column_stack([P + q * 1.45, np.full(60, .015)]), np.column_stack([P - q * 1.45, np.full(60, .015)])], 1), 'IStoneP', flip=True)
        for i in range(3, 58, 9):
            for s in (-1, 1):
                p = P[i] + q[i] * s * 1.75; mb.cyls([[*p, 0]], [[*p, .42]], .045, 'IDark', seg=8); mb.cyls([[*p, .30]], [[*p, .40]], .052, 'ILitW', seg=8, caps=False)
    # planting
    k = 0; trees = [(-13.5, -21.5, 8.5), (14.5, -21.5, 9.0), (-20.5, -9, 7.0), (21.5, -8.0, 7.5), (-24, 1.5, 9.5), (24.5, -1.5, 8.0), (-15.5, 5.5, 6.0), (16.0, 3.2, 6.4), (-38, -15, 10.5), (38.5, -13, 11), (-40, 8, 9), (41, 4, 9), (-27, -26, 10), (27, -26, 10.5), (-7, -28, 9.5), (8, -29, 9), (-13.5, 44, 7.5), (13.5, 40.5, 8), (-22, 50, 9.5), (20, 49, 10), (0, 55, 11), (-33, 44, 9), (32, 34, 9.5), (-9, 53, 8), (10, 54, 9), (36.8, 27.2, 10), (-44, 24, 10), (-44, -4, 11), (45, -6, 10), (30, 42, 11)]
    for i, (x, y, h) in enumerate(trees):
        tree(mb, trans(x, y, float(height(np.array(x), np.array(y))) - .1), h, 40 + i, 2100 if math.hypot(x, y) < 32 else 1300, .74, .20 if h > 8 else .17, kind='round' if i % 4 else 'tall', tone=.86 if i in (6, 7, 16) else None); S.circle(x, y, .45)
    if BLOBS is not None:                     # leaf crowns over the far trees of the exterior model
        c = (np.column_stack([BLOBS[:, :3], np.ones(len(BLOBS))]) @ np.linalg.inv(S.M).T)[:, :3]; R_ = BLOBS[:, 3] * 10; e = np.hypot(c[:, 0], c[:, 1] - 8)
        G_ = np.interp(e, [60, 160], [1, 1.6])

        def crown(i, n_, bare, tint=None):
            r = mb.rng; q = R_[i]; d = unit(r.normal(size=(n_, 3))); d[:, 2] = np.where(d[:, 2] < (-.7 if bare else -.35), -d[:, 2], d[:, 2]); C = c[i] + d * q * [1, 1, 1.12] * r.uniform(.34 if bare else .74, 1.04, (n_, 1)); N = unit(d + r.normal(size=(n_, 3)) * .35 + [0, 0, .25]); Z = r.uniform(.8, 1.25, n_) * float(G_[i]) * min(1.0, .35 + q * .25)
            if tint is None:
                tint = np.clip(r.random() * .7 + r.uniform(-.08, .08, n_), 0, .999) if r.random() < .93 else np.clip(.88 + r.uniform(-.03, .08, n_), 0, .999)
            else:
                tint = r.choice(tint, n_)
            sprays(mb, C, N, Z, tint, .3); return tint
        first = {i: crown(i, int(np.clip((30 if e[i] < 62 else 13) * R_[i]**2, 24, 420 if e[i] < 62 else 170) / float(G_[i])**2), e[i] < 62) for i in np.where((e > 51) & (e < 165))[0]}; st = mb.rng; mb.rng = np.random.default_rng(406)
        for i in np.where((e >= 62) & (e < 110))[0]:         # a second coat where the ends of the boardwalks look closely
            more = int(min(30 * R_[i]**2, 520) if e[i] < BARE else 18 * R_[i]**2 / G_[i]**2) - len(first[i])
            if more > 0:
                crown(i, more, e[i] < BARE, first[i])
        mb.rng = st
    st = mb.rng, gl.rng; mb.rng, gl.rng = np.random.default_rng(404), np.random.default_rng(405)
    for k, (F_, top) in enumerate(HOUSES):
        if 62 < math.hypot(F_[0, 3], F_[1, 3] - 8) < 170:
            q = F_[:2, 3] + np.array([(a, b) for a in (-8.5, 0, 8.5) for b in (-9.5, 0, 9.5)]) @ F_[:2, :2].T; A = F_.copy(); A[2, 3] = old(q[:, 0], q[:, 1]).min() - .3; mb.push(A); gl.push(A); tower(mb, gl, 17, 19, top - A[2, 3], mb.rng, (2, 0)[k % 2], False); mb.pop(); gl.pop()
    for x, y in LAMPS:
        if 53 < math.hypot(x, y - 8) < 120:
            lamp(mb, trans(x, y, float(old(np.array(x), np.array(y)))), 3.8)
    mb.rng, gl.rng = st
    P = r.uniform((-46, -40), (46, 58), (3400, 2)); w = walk(P[:, 0], P[:, 1]); c = np.abs(canal(P[:, 0], P[:, 1])); e = np.hypot(P[:, 0], P[:, 1] - 8); ok = (w > .25) & (c > 8.4) & (e < 48); near_ = ok & (w < 5.5); P1 = P[near_][:560]; bed(mb, np.column_stack([P1, height(P1[:, 0], P1[:, 1])]), .9)
    P2 = P[ok & (w >= 5.5)][:420]
    for p, z in zip(P2, height(P2[:, 0], P2[:, 1])):
        frond(mb, trans(*p, z), 11, r.uniform(.5, .9), .03, .5, tone=r.uniform(.05, .6)) if r.random() < .6 else shrub(mb, trans(*p, z), r.uniform(.4, .9), 150, .13)
    P3 = P[(c > 7.2) & (c < 8.6) & (e < 48) & (np.abs(P[:, 0]) > 3.2)][:150]
    for p in P3:
        frond(mb, trans(*p, -1.7), 13, r.uniform(1.0, 1.7), .022, .22, tone=r.uniform(.15, .5), up=1.5) if r.random() < .62 else rock(mb, trans(*p, -1.6) @ rotz(r.uniform(0, 6)), r.uniform(.35, 1.0), 2)
    P4 = P[(c < 6.2) & (e < 46) & (np.abs(P[:, 0]) > 3.4)][:190]; m = len(P4); th = np.linspace(.25, TAU - .25, 12)
    for p in P4:
        q = r.uniform(.16, .36); g = r.uniform(0, TAU); mb.add(np.concatenate([[[0, 0, 0]], np.stack([q * np.cos(th + g), q * np.sin(th + g), 0 * th], 1)]) + [*p, -1.485 + r.uniform(0, .006)], [[0, i + 1, i + 2] for i in range(11)], 'ILily', None, r.random())
    for p in P4[::7]:
        flowers(mb, [[*p, -1.49]], .1, .16, .05)
    # tea house
    M = trans(-6.8, -7.8, 0) @ rotz(rad(8)); mb.push(M); bar(mb, trans(-2.6, 0, .02), 5.4); mb.lathe([(5.4, 3.55), (5.45, 3.7), (5.1, 3.95), (.4, 4.5)], ['IWood', 'IWoodP', 'IWoodP'], 64); mb.lathe([(.4, 3.75), (5.4, 3.5)], 'IWood', 64); mb.lathe([(5.30, 3.50), (5.18, 3.505)][::-1], 'ILitW', 64)
    for i in range(6):
        a = i * TAU / 6 + .3; mb.tube([(4.3 * math.cos(a), 4.3 * math.sin(a), 0), (4.3 * math.cos(a), 4.3 * math.sin(a), 2.3), (4.9 * math.cos(a), 4.9 * math.sin(a), 3.55)], [.075, .06, .05], 'IWoodP', 9)
    pendant(mb, [(-2.4, y, 2.35) for y in (-1.6, 0, 1.6)], 3.7, .17, .17); mb.pop()
    q = lambda x, y: tuple((M @ np.array([x, y, 0, 1]))[:2]); S.box(*q(-2.6, 0), .5, 2.8, rad(8)); S.box(*q(-4.6, 0), .3, 2.8, rad(8)); S.bot(*q(-3.7, .4), rad(8), 1.6, True)
    for i in range(6):
        a = i * TAU / 6 + .3; S.circle(*q(4.3 * math.cos(a), 4.3 * math.sin(a)), .16)
    for i, (x, y) in enumerate(((5.6, -9.5), (8.8, -5.6), (7.4, -1.2), (-3.0, -1.6), (-8.4, -14.8))):
        table(mb, trans(x, y, .02), .45, .74, 3); S.circle(x, y, .98); a = i * 1.7
        for b in ((0,) if i % 2 else (0, TAU / 3)):
            person(mb, trans(x, y, .04) @ rotz(a + b) @ trans(-.82, 0, 0), 'sit', ('light', 'dress', 'casual', 'coat', 'teal', 'navy')[(i + int(b)) % 6])
    for x, y, a in ((-4.5, 47.6, -HP - .3), (4.5, 47.6, -HP + .3), (-7.4, 38, 0.1), (20, 8.6, HP + .1), (-19, 13.2, HP - .4), (-31.6, -14.6, .7), (31.4, -14.6, 2.4)):
        bench(mb, trans(x, y, .02) @ rotz(a)); S.box(x, y, .35, 1.1, a)
    for x, y in ((-12.2, 2.0), (12.2, 2.0), (-8.6, 34.6), (8.6, 34.6), (13, -16), (-13, -15.5)):
        lamp(mb, trans(x, y, 0)); S.circle(x, y, .14)
    zc = (hub.ZD + .7 + 9 * .997 - ZG) * 10; pg = lambda g, q, z: (-q * math.sin(rad(g)), q * math.cos(rad(g)) - R0, z); S.hatch(GATE_G(zc), ties=(pg(0, 211, zc + .3), pg(-3.75, 211, zc + .3), pg(-1.875, 192.4, zc - 2.7)))
    S.pod_dock(0, -17.3, 0, 4.6); S.disc(0, -7, 13.2); S.line([(0, 0), (0, 13)], 2.2); S.line([(0, 12.2), (0, 32)], 1.55, 1.5); S.line([(0, 31.5), (0, 40)], 2.2); S.disc(0, 41, 8.7)
    for P, a, b in ((near, -35.9, 33.2), (far, -33.6, 34.6)):          # the boardwalks close with a gate where the planting turns wild
        P = P[(P[:, 0] > a) & (P[:, 0] < b)]; S.line(P.tolist(), 1.6)
        for p, q in ((P[0], P[1]), (P[-1], P[-2])):
            t = unit(p - q); n = np.array([-t[1], t[0]]); g = p + t * 2.1; rail(mb, gl, [g + n * 1.84, g - n * 1.84], 1.1, 1.2); X = np.eye(4); X[:3, 0] = t[1], -t[0], 0; X[:3, 1] = 0, 0, 1; X[:3, 2] = -t[0], -t[1], 0; X[:3, 3] = *(g - t * .05), .80; mb.push(X); mb.boxes([[0, 0, -.02]], (1.15, .32, .03), 'IDark', ch=.01); mb.text('관리 구역', .17, 'ILitN', trans(0, 0, .006), KO); mb.pop()
    S.line(loop, 1.3); S.line(loop2, 1.3)
    for x, y, a, p in ((1.2, 20.5, 2.8, 'point'), (.7, 22.0, 3.0, 'fold'), (-24, 17.8, 1.5, 'back'), (25, 5.2, 1.4, 'stand'), (3.4, 42, 2.0, 'phone'), (-2.6, 43.5, .6, 'stand'), (-2.0, 40.8, 1.2, 'fold'), (17.5, 26.5, -1.6, 'back'), (-28.5, 6.8, .9, 'stand'), (31.2, -7, 2.6, 'point')):
        S.who(x, y, a, p, z=1.5 * math.sin(math.pi * (y - 12.2) / 19.8) if abs(x) < 2 and 12 < y < 32 else .03)
    S.group(4.4, -13.2, 3); S.bot(10.6, -8.8, 2.6); S.bot(-22.5, -16.8, .2)
    S.light((0, 5, 62), (0, 5, 0), 90, 90, 1.7, 11000, (1, .95, .86)); S.light((-6.5, -7.8, 3.4), (-6.5, -7.8, 0), 6, 6, 1.2, 50, (1, .72, .44))
    S.spawn = (0, -11.4, HP); S.start = S.spawn; S.probe = (0, 2, 5.0); S.pbox = (60, 60, 60)
    S.info += [dict(x=0, y=22, r=5, t='숲이 만드는 공기', d='온실의 나무와 물길은 역에 사는 사람들이 마시는 공기와 물을 정화합니다.'), dict(x=0, y=42, r=6, t='머리 위의 관제탑', d='유리 돔 위로 솟은 기둥이 관제탑입니다. 그 위 둥근 유리가 관제 갤러리, 맨 위 빛나는 구가 AI 코어입니다.')]
    return S


# ==============================================================================================
def gallery_set():
    S = Set('gallery', '관제 갤러리', '사람과 AI가 함께 보는 하늘', trans(0, 0, gallery.ZF) @ rotz(math.pi) @ scl(.1), 721); mb = S.mb; inv = np.linalg.inv(S.M); q = lambda M: inv @ M; seen = []

    def human(m, M, pose='stand', coat=False, h=1.75):
        r = m.rng; person(m, M @ scl(.1), pose, ('coat', 'coat2')[r.integers(2)] if coat else ('crew', 'crew', 'suit', 'navy', 'light', 'grey', 'dress', 'teal')[r.integers(8)], h); seen.append((q(M)[:3, 3], .30))

    def robot(m, M, h=1.62):
        guide(m, M @ scl(.1), h, m.rng.random() < .25); seen.append((q(M)[:3, 3], .30))
    kit.obj('PORT_ROOT', None, coll('SPACEPORT')); old = gallery.human, gallery.robot, gallery.console; gallery.human, gallery.robot = human, robot
    cons = gallery.console

    def console(m, M, w=1.9, lit='LHolo'):
        cons(m, M, w, lit); P = q(M @ scl(.1)); S.box(P[0, 3], P[1, 3], .42, w / 2 + .05, math.atan2(P[1, 0], P[0, 0]))
    gallery.console = console; gallery.build(); gallery.human, gallery.robot, gallery.console = old
    for p, a in seen:
        if p[2] < 1:
            S.circle(float(p[0]), float(p[1]), a)
    pl = lambda d, r: (r * math.sin(rad(d)), r * math.cos(rad(d)))
    x, y = pl(-24, 71.0); S.pod_dock(x, y, rad(24 - 90), 5.0); x, y = pl(-19.3, 76.0); totem(mb, trans(x, y, 0) @ rotz(rad(-35)), '관제 갤러리', ['→ 남쪽 전망창', '항만 관제', '항로 관제', '지구 통신'], 2.3); S.box(x, y, .5, .2, rad(-35))
    S.hatch((*pl(-21, 121.6), 17.0), (*pl(-21, 1.0), 0), 4.15, .40, 1.7, ties=((*pl(-24, 121.3), 17.0), (*pl(-18, 121.3), 17.0)))
    hx, hy = 5.0, 93.8; S.circle(hx, hy, 3.1)
    for d in (8, 15, -9, 40, 62, 95, 130, 165, 200, 240, 285, 318):
        x, y = pl(d, 73.5); a = -rad(d); planter(mb, trans(x, y, 0), 1.35, .5, 'tree' if d % 2 else 'bed', 60 + abs(d), 4.2, None, 900); S.circle(x, y, 1.4)
    for d in (4, 11.5, -4.5, 30, 50, 80, 110, 148, 182, 220, 262, 300, 335):
        x, y = pl(d, 76.2); S.seatrow(x, y, HP - rad(d), 4, .35, .62)
    for d in range(0, 360, 30):
        x, y = pl(d + 6, 64.35); mb.boxes([[x, y, 1.7]], (.2, 3.0, 2.0), 'IDark', rotz(HP - rad(d + 6))[None, :3, :3], ch=.05); mb.push(trans(x, y, 0) @ rotz(-rad(d + 6))); mb.text(('항만 관제', '항로 관제', '지구 통신', '테더 장력', '링 도시', '우주 기상')[(d // 30) % 6], .42, 'ILitN', trans(0, .12, 2.1) @ rotz(math.pi) @ rotx(HP), KO); mb.text(('PORT', 'ROUTES', 'EARTH LINK', 'TETHER', 'RING CITY', 'WEATHER')[(d // 30) % 6], .20, 'ILitC', trans(0, .12, 1.45) @ rotz(math.pi) @ rotx(HP)); mb.pop()
    S.ring(0, 0, 65.2, 105.4); S.light((0, 74, 26), (0, 80, 0), 30, 12, .7, 1500, (1, .86, .70))
    S.spawn = (*pl(-10, 84.0), rad(66)); S.start = S.spawn; S.probe = (0, 86, 6.0); S.pbox = (123, 123, 34)
    S.info += [dict(x=5, y=93.8, r=6.5, t='역을 그린 홀로그램', d='지금 이 역의 모습입니다. 주황색 점은 부두에 붙은 배입니다.'), dict(x=0, y=103, r=5, t='여객 부두 E', d='난간 너머 정면으로 뻗은 길이 660 m의 부두입니다. 양쪽에 오로라호와 메리디안호가 붙어 있습니다.')]
    return S


# ==============================================================================================
def core():
    S = Set('core', 'AI 코어 전망대', '관제탑 꼭대기 · 역의 심장', trans(0, 0, 71.35) @ rotz(math.pi) @ scl(.1), 731); mb, gl = S.mb, S.gl; r = mb.rng
    mb.lathe([(34, 0), (24.4, 0)], 'IFloorD', 96); mb.lathe([(24.4, .0), (24.2, .0)], 'ILitC', 96); mb.lathe([(24.2, 0), (15.2, 0)], 'IFloorD', 96); mb.lathe([(15.2, 0), (15.0, 0)], 'ILitC', 96); mb.lathe([(15.0, 0), (6.2, 0)], 'IFloorD', 96); mb.lathe([(6.2, 0), (6.0, 0)], 'ILitC', 96); mb.lathe([(6.0, 0), (4.1, 0)], 'IStone', 64)
    mb.lathe([(28, -3.2), (33.4, -2.0), (34.6, -.5), (34.6, .06), (34.2, .14), (34.0, .14), (34.0, 0)], ['IWallG', 'IShell', 'IShell', 'IGold', 'IShell', 'IShell'], 120); mb.lathe([(34.62, -.40), (34.62, -.30)], 'ILitC', 120); a = np.linspace(0, TAU, 121)[:-1]; rail(mb, gl, np.stack([33.8 * np.sin(a), 33.8 * np.cos(a)], 1), 1.15, 2.2, True, 0, True)
    mb.lathe([(4.2, 0), (4.2, 3.0), (4.6, 3.3), (4.6, 3.8), (4.25, 4.1), (3.5, 4.75), (2.2, 5.1), (1.25, 5.2), (1.05, 5.05), (0, 5.05)], ['IVisor', 'IShell', 'ILitC', 'IShell', 'IShell', 'IShell', 'IShell', 'IDark', 'ILitH'], 64); mb.cyls([[0, 0, 5.1]], [[0, 0, 149]], .30, 'LHolo2', seg=14, caps=False); mb.cyls([[0, 0, 5.1]], [[0, 0, 149]], .85, 'LHolo', seg=18, caps=False)
    for i in range(12):
        t = i * TAU / 12; mb.push(rotz(t)); mb.tube([(6.4, 0, 0), (5.3, 0, 1.6), (4.75, 0, 3.4), (4.2, 0, 4.4), (2.6, 0, 5.15)], [.22, .16, .12, .10, .05], 'Grown', 9); mb.grid(np.array([[[6.6, -.05, .014], [6.6, .05, .014]], [[33.0, -.05, .014], [33.0, .05, .014]]], float), 'ILitC' if i % 3 == 0 else 'IGold'); mb.pop()
    F = [(34.75, -5.0), (39.3, -5.0), (39.3, 4.0), (38.7, 4.6), (37.3, 4.6), (34.95, 1.7), (34.75, 1.3)]; b = rad(20.5); on = lambda k: (37.3 - 2.35 * k - .016, 4.6 - 2.9 * k + .013)          # on: a point on the sloping front, just proud of it

    def carve(body, t, size):                 # letters on that front, read from inside the ring
        adv = [size * (.42 if ch == ' ' else .98 if ord(ch) > 0x2E80 else .62) for ch in body]; q, z = on(.5); x = -sum(adv) / 2
        for ch, w in zip(body, adv):
            a = t - (x + w / 2) / q; x += w; c, s = math.cos(a), math.sin(a)
            if ch != ' ':
                X = np.eye(4); X[:3, 0] = s, -c, 0; X[:3, 1] = .6296 * c, .6296 * s, .7769; X[:3, 2] = -.7769 * c, -.7769 * s, .6296; X[:3, 3] = q * c, q * s, z; mb.text(ch, size, 'IDark', X, KO)
    for i in range(4):                        # the two great hoops of the cage land beside the deck
        t = (i + .5) * HP; mb.lathe(F + F[:1], ['IWallG'] + ['IShell'] * 6, 40, t - b, t + b); mb.lathe([on(.05), on(.09)], 'ILitC', 40, t - b, t + b); mb.lathe([on(.90), on(.94)], 'IGold', 40, t - b, t + b); mb.lathe([on(.09), on(.90)], 'ILitC', 2, t - .0157, t + .0157); carve(f'제{i % 2 + 1}고리 지름 460 m', t - rad(10.4), .86); carve(f'GREAT HOOP {i % 2 + 1}', t + rad(10.4), .86)
        for k in (-17.4, -3.5, 3.5, 17.4):    # panel seams, clear of the letters
            mb.lathe([on(.09), on(.90)], 'IDark', 1, t + rad(k) - .0005, t + rad(k) + .0005)
        for s in (-1, 1):
            a = t + s * b; mb.add([(q * math.cos(a), q * math.sin(a), z) for q, z in F], np.arange(7)[None, ::-s], 'IShell'); mb.boxes([[37.0 * math.cos(a), 37.0 * math.sin(a), -.1]], (5.2, .9, 10.4), 'IShell', rotz(a)[None, :3, :3], ch=.18, rnd=.5); mb.boxes([[37.0 * math.cos(a), 37.0 * math.sin(a), 4.2]], (5.3, 1.0, .12), 'IGold', rotz(a)[None, :3, :3])
    # eight attendants in a listening circle
    for i in range(8):
        t = (i + .5) * TAU / 8; x, y = 19.4 * math.sin(t), 19.4 * math.cos(t); mb.push(trans(x, y, 0)); mb.lathe([(1.25, 0), (1.25, .10), (1.15, .18), (0, .18)], ['ILitC', 'IShell', 'IStone'], 48); mb.pop(); S.bot(x, y, math.atan2(-y, -x), 1.7, i % 2 == 1, .18); S.circle(x, y, 1.1)
    for i in range(8):
        t = i * TAU / 8 + .0; x, y = 28.6 * math.sin(t), 28.6 * math.cos(t)
        if i == 0:
            continue
        planter(mb, trans(x, y, 0), 1.5, .45, 'bed', 80 + i, 4, None); S.circle(x, y, 1.55); mb.push(trans(x, y, 0)); ring_sofa(mb, 1.62, math.atan2(-y, -x) - 1.1, math.atan2(-y, -x) + 1.1, .55); mb.pop(); S.circle(x * .96, y * .96, 2.0)
        if i % 2:
            tree(mb, trans(x, y, .35), 4.0, 90 + i, 900, .7, .15, .86)
    S.screen('core', 0, 6.9, 2.0, 0.0 + math.pi, 3.4, 1.5); S.box(0, 6.9, 1.8, .25); S.circle(0, 0, 6.0)
    for x, y, a in ((-9, 12.5, 4.0), (-8.2, 11.6, 3.9), (10, 9.5, 3.6), (14, -9, 2.4), (-13, -8.5, .8), (-12.3, -9.6, .9), (3.0, -14, 1.7)):
        S.who(x, y, math.atan2(-y, -x), ('stand', 'point', 'back', 'fold')[r.integers(4)])
    S.who(24.4, 6.0, .2, 'back'); S.who(-24.8, 4.6, 2.9, 'stand'); S.who(-24.2, 3.4, 3.1, 'fold')
    S.pod_dock(0, 27.6, math.pi, 4.6); S.ring(0, 0, 6.9, 33.2)
    S.light((0, 0, 60), (0, 0, 0), 40, 40, .55, 3600, (.35, .62, 1.0))
    S.spawn = (0, 21.8, -HP, rad(38)); S.start = S.spawn; S.probe = (0, 12, 5.0); S.pbox = (400, 400, 400); S.veil = dict(r=34.0, h=30.0)
    S.info += [dict(x=0, y=9, r=5, t='AI 코어', d='고개를 들어 보세요. 지름 100 m의 빛나는 구가 역 전체를 돌봅니다. 둘레의 고리 셋은 돌면서 테더의 흔들림을 잡습니다.'), dict(x=0, y=19, r=3, t='듣는 자리', d='안내 로봇 여덟이 코어의 상태를 듣고 사람의 말로 옮겨 줍니다. 머리 위 푸른 막이 공기를 붙잡아 둡니다.')]
    S.dynamic = True
    return S


# ==============================================================================================
def hangar():
    R0 = 350.0; S = Set('hangar', '격납고 10', '셔틀을 고치고 다시 띄우는 곳', BAY(), 741); mb, gl = S.mb, S.gl; r = mb.rng; W = 57.0; Y0, Y1 = -43.0, 45.5; H = 53.0
    pt = lambda *a: np.array(a, float)
    mb.grid(pt([[-W, Y0, 0], [-W, Y1, 0]], [[W, Y0, 0], [W, Y1, 0]]), 'IFloorH'); mb.grid(pt([[-W, Y1, H], [-W, Y0, H]], [[W, Y1, H], [W, Y0, H]]), 'IDarkW'); mb.grid(pt([[-W, Y0, 0], [-W, Y0, H]], [[W, Y0, 0], [W, Y0, H]]), 'IWallG', flip=True)
    for s in (-1, 1):
        mb.grid(pt([[s * W, Y0, 0], [s * W, Y0, H]], [[s * W, Y1, 0], [s * W, Y1, H]]), 'IWallG', flip=s > 0)
        for y in np.linspace(Y0 + 6, Y1 - 5, 8):
            mb.boxes([[s * (W - .9), y, H / 2]], (1.8, 1.5, H), 'IWall', ch=.2); mb.boxes([[s * (W - 1.85), y, 3.0]], (.05, .16, 5.2), 'ILitC'); mb.boxes([[s * (W - 1.86), y, 1.2]], (.06, 1.52, 1.1), 'IHaz')
        for z in (6.2, 7.1, 12, 24):
            mb.cyls([[s * (W - .35), Y0, z]], [[s * (W - .35), Y1, z]], .24 if z > 7 else .16, 'IMetal' if z < 12 else 'PaintO', seg=10, caps=False)
        mb.boxes([[s * (W - 1.4), 2, 15.0]], (2.6, 80, .30), 'IDarkW', ch=.05); rail(mb, gl, [(s * (W - 2.6), -36), (s * (W - 2.6), 40)], 1.1, 2.0, True, 15.15)
    # roof trusses and high-bay light
    for y in np.linspace(-34, 38, 7):
        n = 24; x = np.linspace(-W, W, n + 1); top = np.stack([x, np.full(n + 1, y), np.full(n + 1, H - .8)], 1); lo = top - [0, 0, 3.2]; mb.cyls(np.concatenate([top[:-1], lo[:-1]]), np.concatenate([top[1:], lo[1:]]), .16, 'IDarkW', seg=6, caps=False); mb.cyls(np.concatenate([top[:-1:2], lo[1::2]]), np.concatenate([lo[1::2], top[2::2]]), .10, 'IDarkW', seg=5, caps=False)
    for y in (-28, -16, -4, 8, 20, 32):
        for x in (-42, -21, 0, 21, 42):
            mb.boxes([[x, y, H - 4.6]], (9.0, 1.6, .25), 'IDark', ch=.05); mb.boxes([[x, y, H - 4.75]], (8.6, 1.25, .06), 'ILitH')
    # travelling crane
    for y in (-9.5, -6.5):
        mb.boxes([[0, y, 41]], (2 * W - 3, 1.0, 1.8), 'PaintY', ch=.08)
    mb.boxes([[17, -8, 42.4]], (5, 4.6, 1.5), 'IWallG', ch=.15); mb.cyls([[17 + d, -8, 25] for d in (-.4, .4)], [[17 + d, -8, 41] for d in (-.4, .4)], .05, 'IMetal', seg=6, caps=False); mb.boxes([[17, -8, 24.4]], (1.7, .9, 1.3), 'PaintY', ch=.15); mb.tube([(17, -8, 23.8), (17, -8, 22.7), (17.5, -8, 22.1), (18.0, -8, 22.6)], [.16, .16, .14, .08], 'IMetal', 9)
    # floor marking
    for x in (-24, 24):
        mb.boxes([[x, 3, .012]], (.30, 80, .02), 'PaintY')
    mb.boxes([[0, 3, .012]], (.18, 80, .02), 'PaintW')
    for i in range(40):
        mb.boxes([[-W + 1.4 + i * 2.85, Y1 - 1.1, .014]], (1.42, 1.5, .02), 'PaintY' if i % 2 else 'PaintK')
    mb.boxes([[0, Y1 - .1, .10]], (2 * W, .16, .2), 'ILitC'); mb.boxes([[0, Y1 + 2.65, -1.0]], (2 * W + 1, 5.3, 2.0), 'IShell', ch=.22, rnd=.5); mb.boxes([[0, Y1 + 4.7, .01]], (2 * W, .10, .03), 'ILitC'); mb.push(trans(0, -29, .02)); mb.text('H10', 11, 'PaintW', np.eye(4)); mb.pop()
    for q, w in ((10.4, .22), (9.7, .10)):
        mb.push(trans(0, 14, .013)); mb.lathe([(q + w, 0), (q, 0)], 'PaintY', 72); mb.pop()
    # back wall: control booth, doors, sign
    mb.boxes([[0, Y0 + 2.6, 11.5]], (36, 5.2, 6.2), 'IWall', ch=.25); mb.boxes([[0, Y0 + 5.24, 11.9]], (33, .06, 3.2), 'IVisor'); mb.boxes([[x, Y0 + 5.3, 11.9] for x in np.linspace(-16.5, 16.5, 12)], (.14, .10, 3.3), 'IShell'); mb.boxes([[0, Y0 + 5.22, 13.9]], (33, .10, .10), 'ILitC'); mb.push(trans(0, Y0 + .12, 22) @ rotz(math.pi) @ rotx(HP)); mb.text('격납고 10', 5.0, 'PaintW', np.eye(4), KO); mb.pop()
    for x in (-26, 26):
        portal(mb, trans(x, Y0 + .4, 0) @ rotz(math.pi), 7, 6.5, .9, None, 'ILitA', 'IWall'); mb.boxes([[x, Y0 + .3, 3.2]], (6.9, .2, 6.4), 'IDarkW'); mb.boxes([[x, Y0 + .42, 3.2]], (.10, .04, 6.2), 'ILitA')
    S.screen('hangar', 0, Y0 + .35, 4.6, math.pi, 11, 4.4)
    # service gear around the ship
    def stair(x, y, a, h=6.0):
        mb.push(trans(x, y, 0) @ rotz(a)); n = 20; k = (np.arange(n) + .5) / n
        mb.boxes(np.stack([np.zeros(n), -k * h * 1.05, h * (1 - k)], 1), (2.0, .34, .06), 'IMetal', ch=.01); mb.boxes([[0, .9, h]], (2.2, 1.8, .10), 'IMetal')
        for s in (-1, 1):
            mb.cyls([[s * 1.05, 0, h - .1], [s * 1.05, 0, h + 1.0], [s * 1.05, 1.7, h]], [[s * 1.05, -h * 1.05, -.0], [s * 1.05, -h * 1.05, 1.0], [s * 1.05, 1.7, h + 1.0]], .05, 'PaintY', seg=8); mb.cyls([[s * 1.0, .4, 0], [s * 1.0, 1.6, 0]], [[s * 1.0, .4, h], [s * 1.0, 1.6, h]], .07, 'PaintY', seg=8)
        mb.pop(); c, q = math.cos(a), math.sin(a); S.box(x + q * h * .45, y - c * h * .45, 1.2, h * .62, a)

    def arm(x, y, a, up=.9, el=-1.1):
        mb.push(trans(x, y, 0) @ rotz(a)); mb.lathe([(1.5, 0), (1.5, .35), (1.1, .6), (.95, 2.0), (0, 2.0)], ['IHaz', 'PaintY', 'PaintY', 'PaintY'], 40); mb.push(trans(0, 0, 2.6)); mb.boxes([[0, 0, 0]], (1.6, 1.5, 1.4), 'PaintY', ch=.2); L1, L2 = 6.4, 5.2; p = np.array([math.cos(up) * L1, 0, math.sin(up) * L1]); q = p + [math.cos(up + el) * L2, 0, math.sin(up + el) * L2]
        rib(mb, path3([(0, 0, 0), p * .5, p], 8), 1.05, .8, 'PaintY', (0, 1, 0), np.linspace(1.1, .8, 8)); mb.cyls([p + [0, -.75, 0]], [p + [0, .75, 0]], .62, 'IDark', seg=20); rib(mb, path3([p, (p + q) / 2, q], 8), .80, .62, 'PaintY', (0, 1, 0), np.linspace(1, .6, 8)); mb.cyls([q + [0, -.4, 0]], [q + [0, .4, 0]], .36, 'IDark', seg=16); mb.cyls([q], [q + [.5, 0, -1.3]], .20, 'IMetal', r2=.12, seg=12); mb.cyls([q + [.5, 0, -1.3]], [q + [.56, 0, -1.55]], .05, 'ILitC', seg=8); mb.tube([(0, .5, .6), p * .5 + [0, .62, .5], p + [0, .6, .2], q + [0, .3, .2]], .07, 'IDark', 7); mb.pop(); mb.pop(); S.circle(x, y, 1.7); w = (trans(x, y, 2.6) @ rotz(a) @ np.append(q + [.56, 0, -1.55], 1))[:3]; return [float(v) for v in w]
    from mathutils import Vector
    hit = lambda p, d, f: (lambda q: f if q is None else q)(CRAFT.ray_cast(Vector(p), Vector(d))[0] if CRAFT else None)

    def reach(bx, by, tx, ty):
        """Arm at (bx, by) whose torch rests on the hull above (tx, ty)."""
        z = hit((tx, ty, 60), (0, 0, -1), Vector((0, 0, 6.5))).z + .06; D = math.hypot(tx - bx, ty - by) - .56; Z = z + 1.55 - 2.6; c = min(.98, max(-.98, (D * D + Z * Z - 6.4**2 - 5.2**2) / (2 * 6.4 * 5.2))); el = -math.acos(c); return arm(bx, by, math.atan2(ty - by, tx - bx), math.atan2(Z, D) - math.atan2(5.2 * math.sin(el), 6.4 + 5.2 * math.cos(el)), el)
    S.sparks = [reach(-22.8, 17.5, -17.6, 9.5), reach(22.8, 17.5, 17.6, 9.5)]; reach(22.5, -19.5, 17.5, -11.5)
    stair(9.4, 36, HP, 6.6); stair(-13.5, 21.7, math.pi, hit((-13.5, 19.7, 60), (0, 0, -1), Vector((0, 0, 6.6))).z + .06)
    hx = hit((40, 36, 7.8), (-1, 0, 0), Vector((7.5, 0, 0))).x; mb.boxes([[hx, 36, 7.75]], (.30, 1.75, 2.45), 'IShell', ch=.06, rnd=.5); mb.boxes([[hx + .14, 36, 7.72]], (.08, 1.35, 2.1), 'ILitN'); mb.boxes([[hx + .20, 36 + s * .72, 7.72] for s in (-1, 1)], (.10, .10, 2.2), 'ILitC')
    for x, y in ((0, 35.0), (-6.2, -3.0), (6.2, -3.0)):                 # landing gear down to the floor
        h = hit((x, y, -2), (0, 0, 1), Vector((0, 0, 4.0))).z + .30; main = y < 10; ys = (-.88, .88) if main else (0.0,)
        mb.cyls([[x, y, 1.75]], [[x, y, h]], .36, 'IShell', seg=26, rnd=.5); mb.cyls([[x, y, .72]], [[x, y, 2.4]], .23, 'IMetal', seg=22); mb.lathe([(0, 0), (.1, 0)], 'IDark', 8) if False else None; mb.cyls([[x, y - .95, .74]], [[x, y + .95, .74]], .15, 'IShell', seg=14, rnd=.5) if main else None; mb.tube([(x, y + 2.7, h), (x, y + .30, 1.95)], .13, 'IShell', 10, rnd=.5); mb.boxes([[x, y, 2.3]], (.95, .95, .26), 'IGold', ch=.05)
        mb.cyls([[x - .92, y + v, .74] for v in ys], [[x + .92, y + v, .74] for v in ys], .12, 'IMetal', seg=14)
        for sx in (-1, 1):
            mb.cyls([[x + sx * .34, y + v, .74] for v in ys], [[x + sx * .88, y + v, .74] for v in ys], .74, 'IDark', seg=34); mb.cyls([[x + sx * .30, y + v, .74] for v in ys], [[x + sx * .91, y + v, .74] for v in ys], .34, 'IMetal', seg=20); mb.boxes([[x + sx * 1.35, y + .2, h - .95]], (.09, 3.2, 1.7), 'HullW', roty(sx * .20)[None, :3, :3], ch=.03)
        S.box(x, y, 1.05, 1.75 if main else .85)
    for x, y, a, s, t in ((-34, 30, .1, (2.4, 1.6, 1.5), .15), (-34, 27.8, .1, (2.4, 1.6, 1.5), .45), (-33.8, 29.2, .2, (1.6, 1.2, 1.0), .75), (-37, 29, 0, (2.2, 2.0, 1.9), .30), (36, 14, .3, (2.4, 1.6, 1.4), .05), (38.4, 15, .1, (1.6, 1.4, 1.2), .6), (37, 12, -.2, (1.4, 1.2, .9), .9), (33, -24, .5, (1.8, 1.4, 1.2), .35), (35.4, -23, .2, (2.4, 1.8, 1.6), .15), (34, -20.8, 0, (1.2, 1.2, 1.0), .7), (-44, 6, 0, (2.4, 1.8, 1.7), .5), (-44, 3.6, .1, (2.0, 1.6, 1.3), .2)):
        crate(mb, trans(x, y, 0) @ rotz(a), s, t); S.box(x, y, s[0] / 2 + .05, s[1] / 2 + .05, a)
    crate(mb, trans(-34, 29, 1.56) @ rotz(.3), (1.6, 1.2, .9), .85); crate(mb, trans(35.4, -23, 1.66) @ rotz(-.2), (1.4, 1.1, .8), .5)
    for x, y, a in ((-27.5, -8, .2), (28, 6, 2.8), (-28, 14, -.4), (27, -17, 1.2), (12.5, -21, .4)):          # tool trolleys
        mb.push(trans(x, y, 0) @ rotz(a)); mb.boxes([[0, 0, .55]], (.62, 1.15, .82), 'PaintO', ch=.03); mb.boxes([[.318, 0, .25 + .17 * k] for k in range(4)], (.02, 1.02, .13), 'IDark', ch=.005); mb.boxes([[0, 0, .985]], (.60, 1.10, .03), 'IMetal'); mb.cyls([[u, v, .07] for u in (-.22, .22) for v in (-.45, .40)], [[u, v + .05, .07] for u in (-.22, .22) for v in (-.45, .40)], .07, 'IDark', seg=10); mb.boxes([[-.1, .2, 1.06], [.12, -.25, 1.04]], (.22, .30, .12), 'ICase', ch=.02); mb.pop(); S.box(x, y, .36, .62, a)
    for x, y, a in ((-26, 20, .3), (25.5, 15, 2.9)):                      # ground power
        mb.push(trans(x, y, 0) @ rotz(a)); mb.boxes([[0, 0, 1.05]], (3.4, 1.8, 1.5), 'PaintY', ch=.12); mb.boxes([[0, 0, 1.86]], (2.6, 1.3, .14), 'IDark', ch=.04); mb.boxes([[1.72, 0, 1.2]], (.03, 1.2, .5), 'ILitG'); mb.boxes([[0, -.91, 1.1 + .16 * k] for k in range(4)], (2.4, .02, .07), 'IDark'); mb.cyls([[u, v, .34] for u in (-1.1, 1.1) for v in (-.95, .7)], [[u, v + .25, .34] for u in (-1.1, 1.1) for v in (-.95, .7)], .34, 'IDark', seg=16); mb.tube([(1.7, .3, .8), (4.0, .8, .10), (7.0, -.6, .09), (10.5, .5, .09), (14.0, -.3, .10), (16.4, 0, .5), (17.2, 0, 2.2), (17.4, 0, 4.9)], .085, 'IDark', 8); mb.pop(); S.box(x, y, 1.8, 1.0, a)
    # work lights on the engines
    for s in (-1, 1):
        x, y = s * 14.0, -29.5; a = math.atan2(-20 - y, -x); q = trans(x, y, 0) @ rotz(a); st = mb.rng; mb.rng = np.random.default_rng(5); mb.push(q); mb.boxes([[0, 0, .56]], (1.9, 1.15, .60), 'PaintY', ch=.06); mb.boxes([[-.2, 0, .92]], (1.2, .85, .14), 'IDark', ch=.03); mb.boxes([[-.97, 0, .58]], (.03, .80, .26), 'IDark'); mb.boxes([[.97, 0, .72]], (.03, .70, .05), 'ILitG')
        mb.cyls([[u, v, .24] for u in (-.62, .62) for v in (-.62, .48)], [[u, v + .14, .24] for u in (-.62, .62) for v in (-.62, .48)], .24, 'IDark', seg=16); mb.cyls([[u, v, .62] for u in (-.7, .7) for v in (-.55, .55)], [[u * 1.75, v * 2.2, .03] for u in (-.7, .7) for v in (-.55, .55)], .05, 'IMetal', seg=8); mb.cyls([[u * 1.75, v * 2.2, 0] for u in (-.7, .7) for v in (-.55, .55)], [[u * 1.75, v * 2.2, .05] for u in (-.7, .7) for v in (-.55, .55)], .16, 'IDark', seg=14)
        mb.cyls([[.25, 0, .9], [.25, 0, 2.5], [.25, 0, 4.0]], [[.25, 0, 2.6], [.25, 0, 4.1], [.25, 0, 5.7]], [.13, .10, .07], 'IMetal', seg=14); mb.boxes([[.25, 0, 5.05], [.25, 0, 5.80]], (.10, 2.5, .10), 'IMetal'); R = roty(-.14)[None, :3, :3]
        for u in (-.64, .64):
            for v in (5.05, 5.80):
                mb.boxes([[.42, u, v]], (.18, 1.16, .64), 'IDark', R, ch=.03); mb.boxes([[.52, u, v + .014]], (.03, 1.04, .52), 'ILitN', R)
        mb.pop(); mb.rng = st; S.box(x, y, 1.35, 1.30, a); S.light((q @ np.array([.9, 0, 5.5, 1]))[:3].tolist(), (0, -19, 8.6), 2.4, 1.4, 3.0, 620, (.93, .97, 1.0))
    mb.boxes([[0, Y0 + 4.75, 8.37]], (33, .40, .06), 'ILitN', rnd=.5); S.light((0, Y0 + 4.75, 8.1), (0, -25, 3.0), 33, .5, 1.2, 620, (1.0, .95, .88))
    # crew
    for x, y, a, p in ((-14, 5.6, .1, 'point'), (-13.4, 8.2, -.3, 'stand'), (14.2, 25.5, 3.0, 'fold'), (13.6, 22.4, 2.8, 'phone'), (-26.4, -7.4, 0, 'type'), (27.4, 6.8, 3.3, 'type'), (5.5, -18, 1.9, 'point'), (4.2, -18.6, 1.4, 'fold'), (3.0, -17.6, .4, 'stand'), (-31.8, 24.5, 1.6, 'phone'), (31, -20.6, .2, 'stand'), (-6.5, 36.5, 2.2, 'point'), (-7.6, 37.2, 1.9, 'back'), (22, 38, 1.0, 'back'), (-40, -10, 1.1, 'stand')):
        S.who(x, y, a, p, 'crew')
    for x, y, a in ((-15.6, 10.4, -.4), (8.0, -14.6, 1.4), (30, 9.6, 2.9), (-20, -24, .8)):
        S.bot(x, y, a, 1.62, True)
    porter(mb, trans(-31, 10, 0) @ rotz(1.3), 3); S.box(-31, 10, .7, .45, 1.3); porter(mb, trans(20, -25, 0) @ rotz(.2), 3); S.box(20, -25, .7, .45, .2)
    S.pod_dock(-36, -27, -HP + .35, 5.0); S.rect(-W + 3.2, W - 3.2, Y0 + 1.4, Y1 - .5); S.fields.append(dict(x=0, y=Y1, z=H / 2, w=2 * W, h=H))
    S.light((0, 0, 46), (0, 0, 0), 95, 70, 1.25, 10000, (.92, .96, 1.0)); S.light((0, 46, 26), (0, 0, 10), 100, 40, .30, 6000, (.55, .75, 1.0)); S.light((0, 12, 3.2), (0, 12, 0), 34, 56, .75, 2200, (.92, .96, 1.0))
    S.spawn = (-29.5, -24.6, .80); S.start = S.spawn; S.probe = (36, -8, 9.0); S.pbox = (57, 45, 53); S.sun = False
    S.info += [dict(x=0, y=40, r=9, t='열린 문', d='문이 열려 있지만 공기는 새지 않습니다. 푸른 막은 이온을 붙잡아 공기를 가두는 자기 커튼입니다.'), dict(x=0, y=-20, r=7, t='셔틀 정비', d='로봇 팔이 외피를 갈고 기관을 점검합니다. 한 대를 돌려보내는 데 6시간이 걸립니다.')]
    return S


# ==============================================================================================
def lounge():
    M = rotz(rad(270)) @ pier.BASE @ trans(11, 0, -.30) @ scl(.1) @ rotz(-HP); S = Set('lounge', '여객 부두 E', '달과 화성으로 떠나는 탑승구', M, 751); mb, gl = S.mb, S.gl; r = mb.rng; Y0, Y1 = -62.0, 66.0; w = lambda y: 26.25 - .01136 * np.asarray(y, float) - .35
    ys = np.linspace(Y0, Y1, 65)

    def slab(x0, x1, m, z=0.0, up=True, mb_=None):
        (mb_ or mb).grid(np.stack([np.stack([np.broadcast_to(x0(ys) if callable(x0) else x0, ys.shape), ys, np.full(65, z)], 1), np.stack([np.broadcast_to(x1(ys) if callable(x1) else x1, ys.shape), ys, np.full(65, z)], 1)], 1), m, flip=up)
    slab(lambda y: -w(y), -13.0, 'ICarpet'); slab(-13.0, -12.8, 'ILitC'); slab(-12.8, 12.8, 'IFloor'); slab(12.8, 13.0, 'ILitC'); slab(13.0, w, 'ICarpet')
    # frames every 12.8 m, glass flanks, timber haunches, skylight
    fy = np.linspace(Y0, Y1, 11)
    for y in fy:
        W = float(w(y)); P = path3([(-W, 0), (-W - .05, 5), (-W + .25, 9.2), (-W + 2.2, 12.8), (-W + 7.4, 16.4), (-W + 14, 17.6), (0, 17.9), (W - 14, 17.6), (W - 7.4, 16.4), (W - 2.2, 12.8), (W - .25, 9.2), (W + .05, 5), (W, 0)], 70); k = np.interp(np.linspace(0, 1, 70), [0, .15, .5, .85, 1], [1.3, 1.1, .75, 1.1, 1.3]); rib(mb, np.stack([P[:, 0], np.full(70, y), P[:, 1]], 1), .95, .62, 'Grown', (0, 1, 0), k, (9, 60))
    q = path3([(0, 9.4), (.35, 10.8), (2.2, 13.0), (7.4, 16.6), (14, 17.8), (18.4, 18.0)], 26)
    for s in (-1, 1):
        X = np.stack([np.stack([s * (w(ys) - p[0]), ys, np.full(65, p[1] + .25)], 1) for p in q], 1); mb.grid(X, 'IWood', flip=s > 0); m_ = 40; yy = np.linspace(Y0, Y1, 129)
        for p, m in ((q[7], 'ILitN'), (q[-2], 'ILitN')):
            mb.grid(np.stack([np.stack([s * (w(yy) - p[0] - d), yy, np.full(129, p[1] + .14 - d * .1)], 1) for d in (0, .55)], 1), m, flip=s > 0)
        for ya, yb, za in ((Y0, 7.1, 0), (12.9, Y1, 0), (7.1, 12.9, 4.4)):          # the glass line opens at the gate
            v = np.linspace(ya, yb, max(3, int((yb - ya) / 2) + 1)); f_ = lambda o, zz: np.stack([np.stack([s * (w(v) - o), v, np.full(len(v), z)], 1) for z in zz], 1); gl.grid(f_(0, (max(.35, za), 9.4)), 'IGlass')
            if za == 0:
                mb.grid(f_(.02, (0, .35)), 'IStone', flip=s > 0); mb.grid(f_(.06, (.10, .16)), 'ILitW', flip=s > 0)
        u = np.linspace(Y0, Y1, 41); u = u[np.abs(u - 10) > 3.1]; mb.boxes(np.stack([s * w(u), u, np.full(len(u), 4.9)], 1), (.12, .10, 9.2), 'IShell', ch=.02, rnd=.5)
        for z in (4.6, 9.4):
            mb.tube(np.stack([s * w(ys), ys, np.full(65, z)], 1), .06, 'IShell', 6, rnd=.5)
    sk = lambda y: w(y) - 18.4; hy = -56.0; pane = lambda q, a, b: gl.grid(np.stack([np.stack([np.broadcast_to(x, q.shape), q, np.full(len(q), 18.3)], 1) for x in (a, b)], 1), 'IGlass')
    for q_ in (ys[ys < hy - 3.9], ys[ys > hy + 3.9]):
        pane(q_, -sk(q_), sk(q_))
    q_ = ys[np.abs(ys - hy) < 4.1]; pane(q_, -sk(q_), -4.6); pane(q_, 4.6, sk(q_))
    st = mb.rng; mb.rng = np.random.default_rng(6); u = np.linspace(Y0, Y1, 33); u = u[np.abs(u - hy) > 3.9]; mb.boxes(np.stack([0 * u, u, 0 * u + 18.25], 1), np.stack([2 * sk(u), 0 * u + .10, 0 * u + .16], 1), 'IShell', rnd=.5)
    t = np.linspace(0, TAU, 97); k = np.minimum(4.6 / np.maximum(np.abs(np.cos(t)), 1e-6), 4.0 / np.maximum(np.abs(np.sin(t)), 1e-6)); rim = lambda q, z: np.stack([q * np.cos(t), hy + q * np.sin(t), np.full(97, z)], 1)          # the gate sits in a square plate in the skylight
    mb.grid(np.stack([rim(np.full(97, 3.9), 18.12), rim(k, 18.12)], 1), 'IWallG', rnd=.5); mb.grid(np.stack([rim(np.full(97, 3.9), 18.42), rim(k, 18.42)], 1), 'IWallG', rnd=.5, flip=True); mb.grid(np.stack([rim(k, 18.12), rim(k, 18.42)], 1), 'IShell', rnd=.5); mb.rng = st; mb.rng.random((33, 1, 2)); S.hatch((0, hy, 18.6), h=1.5)
    for y, s in ((Y0, 1), (Y1, -1)):                    # end walls
        W = float(w(y)); k = np.linspace(-W, W, 41); hh = np.interp(np.abs(k), [0, W - 14, W - 7.4, W - 2.2, W - .2, W], [18.2, 18.0, 16.9, 13.2, 9.6, 9.2]); mb.grid(np.stack([np.stack([k, np.full(41, y), hh * t], 1) for t in np.linspace(0, 1, 9)], 1), 'IWall', flip=s > 0)
    S.screen('gates', 0, Y0 + .4, 9.2, math.pi, 20, 5.0, (.4, .5, .6)); S.screen('film', 0, Y1 - .4, 8.4, 0, 22, 9.4, (.3, .4, .55)); mb.push(trans(0, Y0 + .16, 13.6) @ rotz(math.pi) @ rotx(HP)); mb.text('여객 부두 E', 1.7, 'ILitW', np.eye(4), KO); mb.pop()
    # moving walkways
    for x, v in ((-5.0, 1.0), (5.0, -1.0)):
        mb.boxes([[x, 4, .03]], (1.7, 44, .05), 'IBelt'); mb.boxes([[x + s * .95, 4, .5] for s in (-1, 1)], (.10, 44, .9), 'IShell', ch=.03, rnd=.5); mb.boxes([[x + s * .95, 4, .985] for s in (-1, 1)], (.12, 44.2, .07), 'IDark', ch=.03); mb.boxes([[x + s * .88, 4, .12] for s in (-1, 1)], (.02, 43.6, .05), 'ILitC'); mb.boxes([[x, y, .035] for y in (-18.4, 26.4)], (1.7, .9, .06), 'IHaz')
        for s in (-1, 1):
            S.box(x + s * .95, 4, .10, 22.0)
        S.belts.append(dict(x0=x - .85, x1=x + .85, y0=-18, y1=26, v=v * 1.3))
    # gates
    for s, nm, to, tm in ((1, 'E1', '메리디안호 · 달 게이트웨이', '탑승 중'), (-1, 'E2', '오로라호 · 화성 궤도', '18:20 출발')):
        for y in (10.0,):
            W = float(w(y)); Q = trans(s * W, y, 0) @ rotz(-s * HP); portal(mb, Q @ trans(0, .1, 0), 5.4, 4.2, 1.1, None, 'ILitG' if s > 0 else 'ILitA'); mb.push(trans(s * (W - 1.1), y, 6.4) @ rotz(-s * HP)); mb.boxes([[0, 0, 0]], (9.2, .22, 1.9), 'IDark', ch=.06); mb.text(nm, 1.25, 'ILitW', wallM(-3.3, -.14, 0)); mb.text(to, .42, 'ILitN', wallM(1.1, -.14, .32), KO); mb.text(tm, .42, 'ILitG' if s > 0 else 'ILitA', wallM(1.1, -.14, -.42), KO); mb.pop()
            desk(mb, trans(s * (W - 5.0), y - 5.4, 0) @ rotz(math.pi if s > 0 else 0), 1.55, 1.2); S.circle(s * (W - 5.0), y - 5.4, 1.75); S.bot(s * (W - 5.0), y - 5.4, math.pi if s > 0 else 0, 1.6, s < 0)
            for k in range(5):
                a, b = (s * (W - 2.6 - 1.7 * k), y + 3.3), (s * (W - 4.3 - 1.7 * k), y + 3.3); mb.cyls([[*a, 0]], [[*a, .98]], .03, 'IMetal', seg=10); mb.lathe([(.17, 0), (.17, .02), (.03, .04)], 'IMetal', 16) if False else None; S.circle(*a, .12); mb.boxes([[(a[0] + b[0]) / 2, a[1], .90]], (1.68, .012, .05), 'PaintN') if k < 4 else None
            # boarding bridge you can walk into
            mb.push(Q); L = 26.0 if s > 0 else 3.0; bw = 2.7; c = .64; mb.grid(np.array([[[-bw, -.06, -.004], [-bw, L, -.004]], [[bw, -.06, -.004], [bw, L, -.004]]], float), 'ICarpet'); mb.grid(np.array([[[-bw, L, 3.6], [-bw, c, 3.6]], [[bw, L, 3.6], [bw, c, 3.6]]], float), 'IWall')          # c: where the doorway's own cheeks end
            for e in (-1, 1):
                n = int(L / 2.6); yy = np.linspace(.6, L, n + 1); mb.grid(np.array([[[e * bw, c, 0], [e * bw, c, .9]], [[e * bw, L, 0], [e * bw, L, .9]]], float), 'IWood', flip=e > 0); mb.grid(np.array([[[e * bw, c, 2.7], [e * bw, c, 3.6]], [[e * bw, L, 2.7], [e * bw, L, 3.6]]], float), 'IWall', flip=e > 0); gl.push(Q); gl.grid(np.array([[[e * bw, c, .9], [e * bw, c, 2.7]], [[e * bw, L, .9], [e * bw, L, 2.7]]], float), 'IGlass'); gl.pop(); mb.boxes(np.stack([np.full(n + 1, e * bw), yy, np.full(n + 1, 1.8)], 1), (.14, .16, 1.9), 'IShell', ch=.03, rnd=.5); mb.boxes([[e * (bw - .05), L / 2 + .3, .95]], (.10, L - .6, .05), 'IWoodP', ch=.015); mb.boxes([[e * (bw - .3), L / 2 + .3, 3.56]], (.12, L - .6, .05), 'ILitN')
            mb.boxes([[0, L + .1, 1.8]], (5.5, .3, 3.7), 'IShell', ch=.05, rnd=.5); mb.boxes([[0, L - .07, 1.35]], (1.9, .06, 2.5), 'IWall', ch=.02); mb.boxes([[0, L - .11, 1.35]], (.04, .03, 2.4), 'ILitG' if s > 0 else 'ILitA'); mb.push(trans(0, L - .08, 3.05) @ rotx(HP)); mb.text('MERIDIAN' if s > 0 else 'AURORA', .42, 'PaintN', np.eye(4)); mb.pop(); mb.pop()
            if s > 0:
                S.rect(W - 2.0, W + L - .5, y - bw + .35, y + bw - .35); S.bot(W + L - 1.6, y + 1.7, math.pi, 1.6); S.who(W + L - 1.6, y - 1.7, math.pi, 'stand', 'crew')
    # seating bays facing the ships
    for s in (-1, 1):
        for y in (-44, -36, -28, -20, -12, 22, 30, 38, 46, 54):
            for k, x in enumerate((16.2, 20.4)):
                S.seatrow(s * x, y, 0 if s > 0 else math.pi, 7, .30 if y < 30 else .18, (.12, .42, .30)[(k + (y > 0)) % 3])
        for y in (-48, -8, 18, 58):
            planter(mb, trans(s * 14.6, y, 0), 1.7, .5, 'tree', int(90 + y + s * 3), 5.6, None, 1300); S.circle(s * 14.6, y, 1.75)
    for y in (-30, 34, 48):
        planter(mb, trans(0, y, 0), 2.6, .55, 'trio' if y == 34 else 'tree', 30 + abs(y), 7.6, (rad(-150), rad(-30)), 1900); S.circle(0, y, 3.35)
    # island bar
    mb.push(trans(0, 4, 0)); mb.lathe([(2.1, 0), (2.5, 0), (2.42, .10), (2.56, 1.03), (2.72, 1.08), (2.72, 1.13), (1.9, 1.13), (1.9, 0)], ['IDark', 'ILitW', 'IWood', 'IDark', 'IStone', 'IStone', 'IWallG'], 64); mb.lathe([(2.9, 3.2), (2.95, 3.35), (2.6, 3.5), (0, 3.7)], ['IWood', 'IWoodP', 'IWoodP'], 64); mb.lathe([(0, 3.18), (2.9, 3.18)], 'IWood', 64); mb.lathe([(2.72, 3.165), (2.60, 3.165)][::-1], 'ILitW', 64); mb.cyls([[0, 0, 0]], [[0, 0, 3.2]], .55, 'IWood', seg=28)
    for i in range(10):
        a = i * TAU / 10; stool(mb, trans(3.25 * math.cos(a), 3.25 * math.sin(a), 0))
    for z in (1.5, 2.0, 2.5):
        a = np.linspace(0, TAU, 25)[:-1]; mb.lathe([(.56, z - .03), (.78, z - .03), (.78, z), (.56, z)], 'IDark', 32); hh = r.uniform(.16, .30, 24); mb.cyls(np.stack([.68 * np.cos(a), .68 * np.sin(a), 0 * a + z], 1), np.stack([.68 * np.cos(a), .68 * np.sin(a), z + hh], 1), .034, 'IBottle', r2=.018, seg=9)
    pendant(mb, [(2.3 * math.cos(a), 2.3 * math.sin(a), 2.3) for a in np.arange(8) * TAU / 8], 3.2, .13, .14); mb.pop(); S.circle(0, 4, 3.5); guide(mb, trans(1.35, 4.2, 0) @ rotz(.3), 1.6, True); person(mb, trans(3.3, 4.0, .30) @ rotz(math.pi), 'sit', 'suit'); person(mb, trans(-2.62, 5.95, .30) @ rotz(-.65), 'sit', 'dress')
    # duty free
    for s, y in ((1, -55), (-1, -55)):
        for k in range(3):
            x = s * (17.5 + 3.0 * (k - 1)); mb.push(trans(x, y, 0)); mb.boxes([[0, 0, .95]], (.70, 5.2, 1.9), 'IWood', ch=.03)
            for e in (-1, 1):
                for z in (.45, .95, 1.45):
                    mb.boxes([[e * .33, 0, z - .06]], (.36, 4.9, .03), 'IStone'); mb.boxes([[e * .36, 0, z + .40]], (.03, 4.7, .014), 'ILitW'); n = 22; q = np.linspace(-2.25, 2.25, n); hh = r.uniform(.12, .32, n); mb.boxes(np.stack([np.full(n, e * .38), q, z - .045 + hh / 2], 1), np.stack([np.full(n, .12), np.full(n, .14), hh], 1), 'ICase', ch=.008)
            mb.pop(); S.box(x, y, .62, 2.7)
        mb.push(trans(s * 17.5, y + 3.6, 3.5)); mb.boxes([[0, 0, 0]], (7.6, .16, .8), 'IDark', ch=.04); mb.boxes([[0, 0, -.42]], (7.4, .05, .02), 'ILitC'); mb.push(rotz(math.pi)); mb.text('기념품 · 우주 특산품' if s > 0 else '서점 · 필름', .40, 'ILitN', wallM(0, -.095, 0), KO); mb.pop(); mb.cyls([[-3.4, 0, .4], [3.4, 0, .4]], [[-3.4, 0, 12.6], [3.4, 0, 12.6]], .012, 'IMetal', seg=6, caps=False); mb.pop()
    hang_sign(mb, trans(0, -24, 0), [('← E2 오로라호', .40, 'ILitA', -2.9, .10), ('E1 메리디안호 →', .40, 'ILitG', 2.7, .10), ('MARS ORBIT', .19, 'ILitC', -2.9, -.30), ('LUNAR GATEWAY', .19, 'ILitC', 2.7, -.30)], 11.4, 5.6, 17.6, False)
    for x, y, n in ((9.4, -16, 3), (-9.6, -6, 2), (10.2, 17.5, 4), (-9.0, 28, 3), (8.6, 40, 2), (-8.8, -38, 3), (9.2, -42, 2)):
        S.group(x, y, n)
    for x, y, a, p, st, pr in ((19.8, 13.4, 0, 'case', 'coat', 'case'), (21.4, 11.2, 0, 'phone', 'navy', None), (18.2, 11.6, .1, 'case', 'light', 'case'), (24.6, 24, .1, 'back', 'coat2', None), (24.4, -24, 0, 'stand', 'dress', None), (-24.6, -16, 3.1, 'back', 'suit', None), (-24.4, 34, 3.2, 'point', 'teal', None), (-23.8, 35.2, 3.0, 'stand', 'casual', 'pack'), (3.6, -36, 2, 'case', 'grey', 'case'), (-3.2, 15.5, 1.5, 'phone', 'light', None)):
        S.who(x, y, a, p, st, prop=pr)
    for x, y, a in ((9.8, 6, 1.5), (-10.4, -22, -1.4), (10.6, -30, 1.7)):
        porter(mb, trans(x, y, 0) @ rotz(a), 3); S.box(x, y, .7, .45, a)
    S.bot(3.0, -40.5, 2.0); S.bot(-3.8, 41, -.8)
    S.pod_dock(0, hy, 0, 5.0); S.rect(-25.0, 25.0, Y0 + .7, Y1 - .9)
    S.light((0, 2, 17), (0, 2, 0), 26, 122, 1.9, 6600); S.light((38, 10, 3.5), (38, 10, 0), 22, 4, 1.5, 140)
    S.spawn = (0, -50.1, HP); S.start = S.spawn; S.probe = (0, 2, 6.0); S.pbox = (26, 64, 18); S.unshade = ['PIER_E']
    S.info += [dict(x=22, y=11, r=5, t='E1 · 메리디안호', d='달 게이트웨이로 가는 여객선입니다. 탑승교를 따라 문 앞까지 걸어 들어갈 수 있습니다.'), dict(x=-22, y=8, r=6, t='E2 · 오로라호', d='화성 궤도까지 138일이 걸리는 장거리 여객선입니다. 길이가 500 m에 이릅니다.')]
    return S


# ==============================================================================================
def facade(mb, r, a, b, z0, z1, nb, nf):
    """Wall of lit rooms from a to b, seen from its right; whole bays and floors always end on its edges."""
    px, py = 3.2, 3.4; u, v = r.integers(0, 40, 2); mb.add([[*a, z0], [*b, z0], [*b, z1], [*a, z1]], [[0, 1, 2, 3]], 'IRoom', [[u * px, v * py], [(u + nb) * px, v * py], [(u + nb) * px, (v + nf) * py], [u * px, (v + nf) * py]], r.random())


def spill(mb, r, a, b, z, out, n, size, tone, drop=.30):
    """Planting along an edge from a to b that leans over it."""
    a, b, out = (np.asarray(v, float) for v in (a, b, out)); t = r.random((n, 1)); k = r.uniform(-.20, .42, n); C = np.column_stack([a + (b - a) * t + out * k[:, None], z + .42 - np.maximum(k, 0) * (drop / .3) * r.uniform(.4, 2.2, n) + r.uniform(-.10, .32, n)]); sprays(mb, C, np.column_stack([np.tile(out, (n, 1)) * .7, np.full(n, .7)]) + r.normal(size=(n, 3)) * .35, size * r.uniform(.75, 1.25, n), np.clip(tone + r.uniform(-.08, .08, n), 0, .999), .5)


def roof_garden(mb, r, x0, x1, y0, y1, z, tone):
    x0, x1 = sorted((x0, x1)); A = (x1 - x0) * (y1 - y0); mb.boxes([[(x0 + x1) / 2, (y0 + y1) / 2, z + .05]], (x1 - x0, y1 - y0, .10), 'IGrass')
    for _ in range(int(A / 16)):
        shrub(mb, trans(r.uniform(x0 + .7, x1 - .7), r.uniform(y0 + .7, y1 - .7), z + .1), r.uniform(.45, 1.05), 46, .20, float(np.clip(tone + r.uniform(-.25, .25), .02, .72)))
    if x1 - x0 > 5 and y1 - y0 > 8:
        x, y = (x0 + x1) / 2, r.uniform(y0 + 3.4, y1 - 3.4); k = r.random()
        if k < .45:                       # pergola
            mb.boxes([[x + a * 1.6, y + b * 2.3, z + 1.35] for a in (-1, 1) for b in (-1, 1)], (.16, .16, 2.7), 'IWoodP'); mb.boxes([[x + a * 1.6, y, z + 2.72] for a in (-1, 1)], (.14, 5.4, .20), 'IWoodP'); mb.boxes([[x, y + v, z + 2.88] for v in np.linspace(-2.5, 2.5, 10)], (4.0, .10, .16), 'IWoodP'); mb.boxes([[x, y, z + 2.58]], (.10, 4.4, .05), 'ILitW'); mb.boxes([[x, y, z + .16]], (3.6, 5.0, .14), 'IPlankP'); mb.boxes([[x - .9, y, z + .45], [x + .9, y, z + .45]], (.7, 2.4, .45), 'IFab', ch=.06, rnd=r.random())
        elif k < .75:                     # plant room
            mb.boxes([[x, y, z + 1.2]], (3.2, 2.6, 2.4), 'IWall', ch=.08); mb.boxes([[x + 1.62, y, z + .5 + .28 * q] for q in range(6)], (.06, 2.1, .16), 'IDark'); mb.boxes([[x, y, z + 2.46]], (2.2, 1.7, .22), 'IMetal', ch=.05)
        else:                             # rooflight
            mb.boxes([[x, y, z + .45]], (2.6, 6.0, .7), 'IShell', ch=.06); a, b, c = 1.1, 2.8, z + .815; mb.add([[x - a, y - b, c], [x + a, y - b, c], [x + a, y + b, c], [x - a, y + b, c]], [[0, 1, 2, 3]], 'IRoom', [[0, 0], [3.2, 0], [3.2, 6.8], [0, 6.8]], .02)


def terrace(mb, gl, w, d, h, f, r):
    """Stepped housing with deep planted balconies towards the valley (f: +-X)."""
    n = max(2, round(h / 3.4)); nb = max(4, round(d / 3.3)); fh = h / n; bw = d / nb; skin = ('IShell', 'IStone', 'IWall', 'IShell')[r.integers(4)]; fin = 'IWood' if r.random() < .6 else skin; xe, xw, xb = f * (w / 2 + .55), f * (w / 2 - 1.75), -f * w / 2; Y = d / 2; tone = r.uniform(.04, .62); dens = r.uniform(.30, .62); side = max(2, round(abs(xw - xb) / 3.3)); xm = (xe + xb) / 2; D = abs(xe - xb)
    facade(mb, r, (xw, -f * Y), (xw, f * Y), 0, h, nb, n); lo, hi = sorted((xw, xb)); facade(mb, r, (hi, Y), (lo, Y), 0, h, side, n); facade(mb, r, (lo, -Y), (hi, -Y), 0, h, side, n)
    z = np.arange(n + 1) * fh; o = np.zeros(n + 1); mb.boxes(np.stack([o + xm, o, z], 1), (D, d + .5, .34), skin, rnd=.5); y = -Y + np.arange(0, nb + 1, 1 if r.random() < .4 else 2) * bw; mb.boxes(np.stack([0 * y + (xw + xe) / 2 - f * .22, y, 0 * y + h / 2], 1), (abs(xe - xw) - .50, .16, h), fin)
    if r.random() < .45:
        mb.boxes(np.stack([o[1:] + xe - f * .22, o[1:], z[1:] - .20], 1), (.09, d - .2, .05), 'ILitW')
    k = z[1:-1]; q = 0 * k; mb.boxes(np.stack([q + xe - f * .08, q, k + 1.17], 1), (.08, d + .36, .06), 'IMetal')
    for v in k:
        gl.grid(np.array([[[xe - f * .08, -Y, v + .17], [xe - f * .08, -Y, v + 1.14]], [[xe - f * .08, Y, v + .17], [xe - f * .08, Y, v + 1.14]]]), 'IGlass')
        for j in np.where(r.random(nb) < dens)[0]:
            yc = -Y + (j + .5) * bw; mb.boxes([[xe - f * .24, yc, v + .43]], (.60, bw - .22, .56), 'IPot', ch=.03); spill(mb, r, (xe - f * .20, yc - bw * .42), (xe - f * .20, yc + bw * .42), v + .45, (f, 0), int(r.integers(12, 20)), 1.05, tone)
    mb.boxes([[xe - f * .16, 0, h + .55], [xm, Y + .10, h + .55], [xm, -Y - .10, h + .55]], np.array([(.30, d + .5, .78), (D, .30, .78), (D, .30, .78)]), skin, rnd=.5); roof_garden(mb, r, xe - f * .32, xb, -Y + .06, Y - .06, h + .17, tone); spill(mb, r, (xe, -Y), (xe, Y), h + .62, (f, 0), int(d * 2.2), 1.1, tone, .55)


def tower(mb, gl, w, d, h, r, style, crown):
    """Free-standing tower: floors and fins stand clear of a glass core."""
    n = max(2, round(h / 3.5)); fh = h / n; e = .60; x, y = w / 2 - e, d / 2 - e; nx, ny = max(2, round(2 * x / 2.7)), max(2, round(2 * y / 2.7)); band, fin, ft = (('IShell', 'IMetal', .10), ('IStone', 'IGold', .12), ('IDarkW', 'IWood', .16))[style]; z = np.arange(n + 1) * fh; z[0] += .05; o = np.zeros(n + 1); tone = r.uniform(.05, .6)          # .05: clear of the roof it may stand on
    facade(mb, r, (x, -y), (x, y), 0, h, ny, n); facade(mb, r, (-x, y), (-x, -y), 0, h, ny, n); facade(mb, r, (x, y), (-x, y), 0, h, nx, n); facade(mb, r, (-x, -y), (x, -y), 0, h, nx, n); mb.boxes(np.stack([o, o, z], 1), (w, d, .30 if style != 1 else .20), band, rnd=.5)
    m = 2 if style == 1 else 1; v = np.linspace(-y, y, ny * m + 1); u = np.linspace(-x, x, nx * m + 1); g = e - .10 if style else .22
    for s in (-1, 1):
        mb.boxes(np.stack([0 * v + s * (x + g / 2 + .02), v, 0 * v + h / 2], 1), (g, ft, h), fin); mb.boxes(np.stack([u, 0 * u + s * (y + g / 2 + .02), 0 * u + h / 2], 1), (ft, g, h), fin)
    if style != 1:                       # planted corners on every other floor
        for k in range(1, n, 2):
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                if r.random() < .7:
                    mb.boxes([[sx * (w / 2 - .22), sy * (d / 2 - .95), z[k] + .42]], (.50, 1.9, .55), 'IPot', ch=.03); spill(mb, r, (sx * (w / 2 - .1), sy * (d / 2 - 1.8)), (sx * (w / 2 - .1), sy * d / 2), z[k] + .5, (sx, 0), 13, 1.05, tone)
    mb.boxes([[0, s * (d / 2 - .13), h + .62] for s in (-1, 1)], (w, .26, .95), band, rnd=.5); mb.boxes([[s * (w / 2 - .13), 0, h + .62] for s in (-1, 1)], (.26, d, .95), band, rnd=.5); mb.boxes([[0, 0, h - .26]], (w - .5, d - .5, .06), 'ILitW')
    if crown:
        mb.boxes([[0, 0, h + .80]], (w * .55, d * .55, 1.3), 'IWall', ch=.1); mb.boxes([[0, 0, h + 1.50]], (w * .55 + .1, d * .55 + .1, .10), 'ILitC'); mb.boxes([[0, 0, h + 1.61]], (w * .55 + .4, d * .55 + .4, .13), 'IWall', ch=.03)
    else:
        spill(mb, r, (-w / 2, d / 2), (w / 2, d / 2), h + .75, (0, 1), int(w * 1.2), .95, tone, .5); spill(mb, r, (w / 2, -d / 2), (-w / 2, -d / 2), h + .75, (0, -1), int(w * 1.2), .95, tone, .5); spill(mb, r, (w / 2, d / 2), (w / 2, -d / 2), h + .75, (1, 0), int(d * 1.2), .95, tone, .5); spill(mb, r, (-w / 2, -d / 2), (-w / 2, d / 2), h + .75, (-1, 0), int(d * 1.2), .95, tone, .5)


def near_city(S):
    """The houses, trees and lamps within sight of the deck, built for eyes instead of a camera a kilometre away."""
    mb, gl = S.mb, S.gl; keep = mb.rng, gl.rng; mb.rng = r = np.random.default_rng(77); gl.rng = np.random.default_rng(78); inside = []; floor = lambda x: np.interp(np.abs(x), [56, 74, 96], [0, 6, 40])
    for b in CITY['blocks']:
        F = b['F'].copy(); x, y = F[0, 3], F[1, 3]; q = np.random.default_rng(int(abs(x * 13 + y * 71)) + 5); w, d, h = b['size']; inside.append((x, y, w / 2 + 1.6, d / 2 + 1.6))
        if b['kind'] == 'terrace':           # nothing is built below the slope it stands in
            up = max(0.0, float(floor(abs(x) - w / 2 - .6)) - b['base'] - .8); F[:3, 3] += F[:3, 2] * up; h -= up
        mb.push(F); gl.push(F); terrace(mb, gl, w, d, h, -math.copysign(1, x), q) if b['kind'] == 'terrace' else tower(mb, gl, w, d, h, q, int(q.integers(3)), b['kind'] == 'top' or not b['topped']); mb.pop(); gl.pop()
    for x, y, z, R in CITY['trees']:
        g = float(np.interp(math.hypot(x, y), [50, 150], [.85, 1.45])); n = int(np.clip(12 * R * R, 20, 130) / g**2); v = unit(r.normal(size=(n, 3))); v[:, 2] = np.where(v[:, 2] < -.30, -v[:, 2], v[:, 2]); pink = r.random() < .10; sprays(mb, np.array([x, y, z]) + v * R * [1, 1, 1.12] * r.uniform(.74, 1.05, (n, 1)), unit(v + r.normal(size=(n, 3)) * .35 + [0, 0, .25]), r.uniform(.9, 1.45, n) * g * min(1.0, .35 + R * .30), np.clip((.90 if pink else r.random() * .7) + r.uniform(-.07, .07, n), 0, .999), .3)
    L = np.array(CITY['lamps']); mb.cyls(L - [0, 0, 3.2], L - [0, 0, .55], .07, 'IDark', seg=8, caps=False)
    P = r.uniform((-94, -135), (94, 135), (2600, 2)); c = CITY['stream'](P[:, 1]); ok = (np.abs(P[:, 0] - c[0]) > c[1] + 1.4) & (np.hypot(P[:, 0], P[:, 1]) > 27) & (np.hypot(P[:, 0], P[:, 1]) < 138) & (np.abs(np.abs(P[:, 0]) - 32) > 6) & (np.abs(np.abs(P[:, 1]) - 88.4) > 3); P = P[ok & np.all([(np.abs(P[:, 0] - x) > a) | (np.abs(P[:, 1] - y) > b) for x, y, a, b in inside], 0)][:760]; t = P[:, 1] / 1350; H = floor(P[:, 0]); Q = np.stack([P[:, 0], (1350 - H) * np.sin(t), 1314 - (1350 - H) * np.cos(t)], 1)
    for p in Q:
        shrub(mb, trans(*p), r.uniform(.6, 1.7), int(r.integers(46, 80)), .26, .92 if r.random() < .06 else None)
    mb.rng, gl.rng = keep


def ringcity():
    S = Set('ring', '링 도시 전망대', '스스로 도는 도시 · 중력 1g', DECK(), 761, 'rotor'); mb, gl = S.mb, S.gl; r = mb.rng; R1 = 38.5
    mb.lathe([(R1, 0), (31.2, 0)], 'IPlankP', 96); mb.lathe([(31.2, 0), (31.0, 0)], 'ILitW', 96); mb.lathe([(31.0, 0), (24.2, 0)], 'IStoneP', 96); mb.lathe([(25, -3.0), (36.5, -1.5), (39.0, -.35), (39.0, .10), (38.6, .14), (R1, .14), (R1, 0)], ['IWallG', 'IShell', 'IShell', 'IGold', 'IShell', 'IShell'], 120); mb.lathe([(39.02, -.26), (39.02, -.16)], 'ILitW', 120)
    for i in range(16):
        a = i * TAU / 16; mb.push(rotz(a)); mb.tube([(38.0, 0, -.8), (31, 0, -3.4), (25, 0, -9.5), (24.3, 0, -16)], [.28, .42, .55, .5], 'Grown', 9); mb.pop()
    mb.lathe([(24.1, 0), (24.1, 4.6), (24.9, 5.0), (24.9, 5.4), (24.1, 5.8), (24.1, 14)], ['IWood', 'ILitW', 'IShell', 'IShell', 'IWall'], 96)
    for i in range(12):
        a = (i + .5) * TAU / 12; mb.push(rotz(a)); mb.boxes([[24.18, 0, 2.2]], (.16, 5.6, 3.6), 'IVisor', ch=.04); mb.boxes([[24.24, 0, .35]], (.12, 5.6, .5), 'IStone', ch=.03); mb.boxes([[24.28, 0, 4.12]], (.08, 5.4, .05), 'ILitW'); mb.pop()
    a = np.linspace(0, TAU, 121)[:-1]; rail(mb, gl, np.stack([38.1 * np.sin(a), 38.1 * np.cos(a)], 1), 1.12, 2.0, True, 0, True)
    pl = lambda d, q: (q * math.sin(rad(d)), q * math.cos(rad(d)))
    for i, d in enumerate(range(24, 360, 24)):
        x, y = pl(d, 35.4); planter(mb, trans(x, y, 0), 1.6, .5, 'tree' if i % 2 else 'bed', 120 + i, 5.2, None, 1300); S.circle(x, y, 1.65); th = math.atan2(-y, -x)
        if i % 2 == 0:
            mb.push(trans(x, y, 0)); ring_sofa(mb, 1.72, th - 1.2, th + 1.2, .30 if i % 4 else .05); mb.pop(); S.circle(x * .985, y * .985, 2.25)
    for i, d in enumerate((36, 62, 86, 108, 134, 158, 182, 206, 230, 254, 278, 302, 326)):
        x, y = pl(d, 28.3 if i % 2 else 34.6)
        if i % 3 != 2:
            table(mb, trans(x, y, 0), .45, .74, 3); S.circle(x, y, .98)
            for b in ((0,) if i % 2 else (0, TAU / 3)):
                person(mb, trans(x, y, .03) @ rotz(i * 1.3 + b) @ trans(-.82, 0, 0), 'sit', ('light', 'dress', 'casual', 'coat2', 'teal', 'grey', 'dress2')[(i + int(b)) % 7])
        else:
            S.group(x, y, 3)
    for d in (12, 48, 98, 146, 194, 242, 290, 338):
        x, y = pl(d, 37.3); S.who(x, y, HP - rad(d) + r.uniform(-.3, .3), ('back', 'stand', 'point', 'fold')[r.integers(4)])
    for d in (20, 120, 220, 310):
        x, y = pl(d, 30.2); S.bot(x, y, rad(200 - d))
    x, y = pl(180, 26.0); bar(mb, trans(x, y, 0) @ rotz(-HP), 6.0, .7, 1.1, 'IWood', False); S.box(x, y, .5, 3.2, -HP); S.bot(x, y + 1.1, -HP, 1.6, True)
    S.pod_dock(0, 33.6, -HP, 4.6); S.ring(0, 0, 24.9, 37.5)
    S.light((0, 0, 60), (0, 0, 0), 70, 70, 2.1, 4600, (1.0, .88, .70))
    if CITY is not None:
        near_city(S)
    S.spawn = (8.6, 30.6, rad(80)); S.start = S.spawn; S.probe = (29.9, 17.2, 5.5); S.pbox = (300, 400, 90)
    S.info += [dict(x=0, y=36, r=0, t='', d='')][:0] + [dict(x=37 * math.sin(rad(60)), y=37 * math.cos(rad(60)), r=9, t='하늘로 휘어 오르는 도시', d='링이 1분에 0.83바퀴 돌면서 바깥쪽으로 1g의 중력을 만듭니다. 그래서 땅이 양쪽 하늘로 휘어 올라갑니다.'), dict(x=37 * math.sin(rad(240)), y=37 * math.cos(rad(240)), r=9, t='돌고 있는 것은 우리', d='유리 천장 너머 별과 항만이 도는 것처럼 보이지만, 실제로 도는 쪽은 이 도시입니다. 그래서 햇빛도 72초마다 한 번씩 도시를 훑고 지나갑니다.')]
    return S


ALL = (terminal, garden, gallery_set, core, hangar, lounge, ringcity)
GATE_G = lambda z: (205.3 * math.sin(rad(1.875)), 205.3 * math.cos(rad(1.875)) - 188.0, z)          # a free cell of the dome lattice next to its crown

# Pod approaches, station metres (rotor metres for the ring), far end first; the last point is the dock itself.
def approaches(sets):
    out = {}
    for S in sets:
        d = S.dock; D = (S.M @ np.array([d['x'], d['y'], 0, 1]))[:3] * 10; up = unit(S.M[:3, 2]); loc = lambda x, y, z: (S.M @ np.array([x, y, z, 1]))[:3] * 10
        X, Y = d['x'], d['y']; gx, gy, gz = GATE_G((hub.ZD + .7 + 9 * .997 - 18.5) * 10)
        P = {'terminal': [loc(X, Y, 78), loc(X, Y, 60), loc(X, Y, 40), loc(X, Y, 20), loc(X, Y, 6)],
             'garden': [loc(gx, -96, 110), loc(gx, -62, 111), loc(gx, -20, 113), loc(gx, 4, 113), loc(gx, gy - 2.4, 109), loc(gx, gy, 100), loc(gx, gy, gz - 1.6), loc(gx, gy, gz - 11), loc(6, 12, 58), loc(3, -3, 40), loc(.4, Y + 1.6, 22), loc(X, Y, 9)],
             'core': [loc(X + 30, Y + 30, -118), loc(X + 22, Y + 34, -80), loc(X + 8, Y + 30, -36), loc(X, Y + 26, -4), loc(X, Y + 13, 15), loc(X, Y + 2, 14), loc(X, Y, 7)],
             'hangar': [loc(-6, 40, -150), loc(10, 90, -120), loc(16, 128, -50), loc(6, 112, 10), loc(-8, 74, 24), loc(-26, 30, 24), loc(-36, -8, 20), loc(X, Y, 13), loc(X, Y, 6)],
             'lounge': [(-112, -560, 64), (-92, -560, 84), (-60, -560, 116), (-42, -560, 142), (-40, -560, 174), (-30, -561, 196), (-13, -574, 206), loc(X, Y, 32), loc(X, Y, 20), loc(X, Y, 6)],
             'ring': [loc(6, 47, 62), loc(6, 45, 48), loc(3, 41, 32), loc(1, 36, 18), loc(X, Y, 8)]}.get(S.key)
        if S.key == 'gallery':
            g = math.atan2(X, Y); q = lambda r_, z: loc(r_ * math.sin(g), r_ * math.cos(g), z); w = lambda r_, z, g_=rad(-21): loc(r_ * math.sin(g_), r_ * math.cos(g_), z); P = [q(58, -104), q(100, -92), w(138, -58), w(151, -16), w(148, 8), w(136, 15.8), w(121.6, 15.4), w(106, 14.8), w(88, 13.4, rad(-22.5)), q(74, 11), loc(X, Y, 6)]
        out[S.key] = np.array([*P, D]).tolist()
    return out
