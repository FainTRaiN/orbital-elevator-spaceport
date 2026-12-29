"""Human-scale interior kit for the walkable sets. Metres, Z up; people and robots face +X."""
import math
import numpy as np
import kit
from kit import *
from gallery import loft, egg

KO = 'malgunbd.ttf'
rad = math.radians


def wallM(x, y, z, yaw=0.0):
    """Frame of a vertical sign: text faces -Y at yaw 0 (read while looking along +Y)."""
    return trans(x, y, z) @ rotz(yaw) @ rotx(math.pi / 2)


# --- people ------------------------------------------------------------------
STYLES = {'suit': (.05, .05, 0), 'navy': (.05, .17, 0), 'casual': (.30, .02, 1), 'light': (.80, .17, 2), 'coat': (.92, .17, 3), 'coat2': (.30, .05, 3), 'dress': (.42, .42, 4), 'dress2': (.67, .67, 4), 'crew': (.02, .02, 5), 'teal': (.67, .17, 1), 'grey': (.55, .17, 2)}


def part(mb, k):
    """Marks which limb the next faces belong to (only walkers read it)."""
    mb.__dict__.setdefault('parts', []).append((sum(len(x) for x in mb.K), k))


def person(mb, M, pose='stand', style='casual', h=1.74, hair=None, skin=None, prop=None):
    r = mb.rng; top, leg, cut = STYLES[style]; hr = r.random() if hair is None else hair; sk = r.random() if skin is None else skin
    mb.push(M @ scl(h / 1.74)); sit = pose == 'sit'; dz = -.43 if sit else 0.0; female = cut == 4 or r.random() < .45
    st = 0.0 if pose in ('walk', 'pull') else r.uniform(-.03, .05)
    for s in (1, -1):
        part(mb, 1 if s > 0 else 2)
        if sit:
            P = [(.0, s * .085, .50), (.20, s * .10, .525), (.43, s * .105, .50), (.45, s * .105, .27), (.43, s * .105, .09)]; R = (.092, .085, .066, .052, .042)
        else:
            f = s * st; P = [(0, s * .082, .93), (.02 + f * .5, s * .092, .70), (.028 + f, s * .096, .48), (-.005 + f, s * .10, .27), (-.02 + f, s * .102, .085)]; R = (.094, .083, .062, .053, .044)
        if cut == 4 and not sit:
            mb.tube(P[2:], np.array(R[2:]) * .82, 'Skin', 10, rnd=sk)
        else:
            mb.tube(P, R, 'Cloth', 12, rnd=leg)
        fx, fy = P[-1][0], P[-1][1]
        mb.push(trans(0, fy, 0)); loft(mb, [(0, fx + .055, .132, .045), (.028, fx + .055, .136, .048), (.060, fx + .030, .098, .044), (.105, fx - .002, .052, .044)], 'IShoe', 14, r.random()); mb.pop()
    part(mb, 0); B = np.array([(.86, 0, .105, .158), (.94, 0, .122, .172), (1.03, .004, .110, .152), (1.12, .008, .108, .148), (1.23, .012, .120, .168), (1.34, .008, .124, .188), (1.42, -.002, .104, .196), (1.47, -.008, .078, .150), (1.51, -.006, .058, .078)]); B[:, 0] += dz
    if female:
        B[2:4, 2:] *= .92
    loft(mb, B, 'Cloth', 20, top)
    if cut in (2, 5):                       # open jacket over a shirt
        mb.boxes([[.118, 0, 1.33 + dz]], (.022, .075, .24), 'Cloth', ch=.008, rnd=.80 if cut == 2 else .67); mb.boxes([[.0, 0, .915 + dz]], (.252, .346, .035), 'IShoe', ch=.01, rnd=.2)
    if cut == 3:
        K = np.array([(.47, 0, .178, .225), (.70, 0, .160, .208), (.98, .002, .130, .175), (1.12, .006, .124, .166), (1.30, .008, .136, .200), (1.42, -.003, .116, .214), (1.50, -.008, .080, .110)]); K[:, 0] += dz; loft(mb, K if not sit else K[2:], 'Cloth', 20, top); mb.boxes([[.0, 0, 1.075 + dz]], (.262, .352, .045), 'Cloth', ch=.012, rnd=.17)
    if cut == 4 and not sit:
        loft(mb, [(.50, 0, .185, .215), (.68, 0, .165, .205), (.86, 0, .130, .180), (1.02, .004, .106, .148)], 'Cloth', 20, top)
    loft(mb, [(1.47 + dz, .0, .052, .056), (1.53 + dz, .006, .046, .050), (1.60 + dz, .014, .046, .050)], 'Skin', 12, sk)
    # head
    z = 1.655 + dz; egg(mb, (.022, 0, z), (.092, .073, .116), 'Skin', 18, 12, sk); egg(mb, (.112, 0, z - .010), (.015, .011, .022), 'Skin', 8, 6, sk)
    for s in (1, -1):
        egg(mb, (.012, s * .073, z - .004), (.019, .008, .030), 'Skin', 8, 6, sk); egg(mb, (.0985, s * .030, z + .016), (.0085, .0125, .0075), 'IEye', 8, 6, .5); mb.boxes([[.100, s * .031, z + .040]], (.012, .032, .006), 'Hair', ch=.002, rnd=hr)
    mb.boxes([[.1035, 0, z - .046]], (.008, .036, .007), 'ILip', ch=.002, rnd=sk)
    egg(mb, (.000, 0, z + .032), (.101, .084, .103), 'Hair', 18, 12, hr)
    if female:
        k = r.integers(3)
        if k == 0:
            loft(mb, [(z - .235, -.062, .035, .078), (z - .15, -.058, .048, .088), (z - .02, -.040, .066, .090), (z + .06, -.02, .078, .086)], 'Hair', 16, hr)
        elif k == 1:
            egg(mb, (-.105, 0, z + .055), (.045, .048, .045), 'Hair', 12, 8, hr)
        else:
            loft(mb, [(z - .115, -.042, .050, .088), (z - .02, -.034, .070, .092), (z + .06, -.016, .080, .087)], 'Hair', 16, hr)
    # arms
    for s in (1, -1):
        part(mb, 3 if s > 0 else 0 if pose == 'pull' else 4); sh = (-.004, s * .188, 1.415 + dz); mid = lambda a, b: tuple((np.array(a) + np.array(b)) / 2)
        E, W = {'stand': ((-.022, s * .238, 1.155), (.045, s * .235, .925)), 'fold': ((.010, s * .262, 1.165), (.185, -s * .055, 1.205 + .028 * s)), 'point': ((.17, s * .245, 1.28), (.42, s * .20, 1.36)) if s > 0 else ((-.03, s * .245, 1.15), (.05, s * .225, .925)),
                'type': ((.09, s * .240, 1.16), (.35, s * .145, 1.13)), 'sit': ((.07, s * .235, 1.16 + dz), (.33, s * .13, 1.10 + dz)), 'phone': ((.05, s * .235, 1.16), (.27, s * .055, 1.27)), 'back': ((-.09, s * .235, 1.17), (-.150, s * .040, .98)), 'case': ((-.012, s * .232, 1.155), (-.02, s * .245, .90)), 'walk': ((-.006, s * .232, 1.150), (.012, s * .238, .915)), 'pull': ((-.006, s * .232, 1.150), (.012, s * .238, .915)) if s > 0 else ((-.10, s * .236, 1.17), (-.26, s * .250, .99))}[pose]
        mb.tube([sh, mid(sh, E), E, mid(E, W), W], [.056, .050, .042, .037, .030], 'Cloth', 12, rnd=top if cut != 1 else top); d = unit(np.array(W) - np.array(E)); c = np.array(W) + d * .065
        a = np.array([0, 0, 1.]) if abs(d[2]) < .8 else np.array([1., 0, 0]); y = unit(np.cross(a, d)); R3 = np.stack([d, y, np.cross(d, y)], 1); mb.boxes([c], (.135, .045 if abs(d[2]) > .8 else .072, .072 if abs(d[2]) > .8 else .034), 'Skin', R3[None], ch=.012, rnd=sk)
    part(mb, 0)
    if pose == 'phone':
        mb.boxes([[.335, 0, 1.305]], (.012, .078, .155), 'IDark', roty(-.5)[None, :3, :3], ch=.004); mb.boxes([[.328, 0, 1.309]], (.004, .070, .142), 'ILitC', roty(-.5)[None, :3, :3])
    if prop == 'pack':
        mb.boxes([[-.185, 0, 1.22 + dz]], (.17, .30, .44), 'Cloth', ch=.05, rnd=r.random()); mb.boxes([[-.275, 0, 1.14 + dz]], (.05, .22, .20), 'Cloth', ch=.02, rnd=.17)
    if prop == 'case':
        part(mb, 5); suitcase(mb, trans(-.34, -.36, 0) @ rotz(.2)) if pose != 'pull' else suitcase(mb, trans(-.50, -.25, 0) @ roty(-.30))
    mb.pop()


def suitcase(mb, M, h=.66):
    c = mb.rng.random(); mb.push(M); mb.boxes([[0, 0, h / 2 + .06]], (.27, .44, h), 'ICase', ch=.035, rnd=c)
    for k in (-.14, -.05, .05, .14):
        mb.boxes([[.137, k, h / 2 + .06], [-.137, k, h / 2 + .06]], (.010, .022, h * .84), 'ICase', ch=.003, rnd=c)
    mb.cyls([[-.09, y, h + .06] for y in (-.09, .09)], [[-.09, y, h + .42] for y in (-.09, .09)], .009, 'IMetal', seg=6); mb.boxes([[-.09, 0, h + .43]], (.03, .22, .028), 'IDark', ch=.008); mb.cyls([[x, y - .015, .032] for x in (-.09, .09) for y in (-.17, .17)], [[x, y + .015, .032] for x in (-.09, .09) for y in (-.17, .17)], .032, 'IDark', seg=10); mb.pop()


def guide(mb, M, h=1.58, warm=False):
    """AI attendant: one seamless grown shell, a black visor and a ring of light."""
    L = 'ILitA' if warm else 'ILitC'; mb.push(M @ scl(h / 1.62)); s = [(.035, 0, .155, .185), (.075, 0, .172, .205), (.16, 0, .150, .182), (.40, 0, .112, .142), (.66, .002, .098, .126), (.88, .004, .100, .134), (1.04, .006, .118, .164), (1.18, .008, .130, .196), (1.27, .004, .118, .192), (1.33, -.002, .080, .120), (1.365, -.004, .045, .052), (1.41, 0, .040, .044)]
    q = np.linspace(0, len(s) - 1, 34); S = np.array(s); k = np.arange(len(s)); loft(mb, np.stack([curve_interp(k, S[:, i])(q) for i in range(4)], 1), 'IShell', 36, .5)
    egg(mb, (.012, 0, 1.515), (.112, .098, .125), 'IShell', 30, 18, .5); egg(mb, (.030, 0, 1.520), (.100, .083, .092), 'IVisor', 26, 14, .5)
    for y in (.032, -.032):
        egg(mb, (.127, y, 1.524), (.0050, .0145, .0145), L, 12, 6, .5)
    loft(mb, [(1.045, .006, .1215, .1675), (1.057, .006, .1225, .1695)], L, 40, .5); mb.lathe([(.205, .010), (.150, .008)], L, 36); mb.push(trans(.138, 0, 1.165) @ roty(math.pi / 2)); mb.lathe([(.030, .0), (.022, .002), (0, .002)], L, 20); mb.pop()
    for y in (1, -1):
        egg(mb, (.0, y * .205, 1.225), (.052, .046, .056), 'IShell', 16, 10, .5); mb.tube([(0, y * .222, 1.21), (.006, y * .245, 1.10), (.022, y * .246, .98)], [.036, .034, .030], 'IShell', 12, rnd=.5); egg(mb, (.024, y * .246, .965), (.034, .032, .034), 'IDark', 12, 8, .3); mb.tube([(.026, y * .245, .95), (.080, y * .225, .86), (.150, y * .200, .80)], [.029, .026, .022], 'IShell', 12, rnd=.5); egg(mb, (.185, y * .195, .782), (.045, .020, .028), 'IShell', 12, 8, .5)
    mb.pop()


def porter(mb, M, n=3):
    """Low luggage robot."""
    mb.push(M); mb.boxes([[0, 0, .24]], (1.25, .74, .22), 'IShell', ch=.06, rnd=.5); mb.boxes([[0, 0, .115]], (1.05, .60, .07), 'IDark', ch=.02); mb.boxes([[.628, 0, .25]], (.012, .52, .035), 'ILitC'); mb.boxes([[-.628, 0, .25]], (.012, .52, .035), 'ILitR'); mb.cyls([[x, y, .10] for x in (-.38, .38) for y in (-.33, .27)], [[x, y + .06, .10] for x in (-.38, .38) for y in (-.33, .27)], .10, 'IDark', seg=14); mb.cyls([[-.55, 0, .35]], [[-.55, 0, .95]], .02, 'IMetal', seg=8); mb.boxes([[-.55, 0, 1.0]], (.05, .26, .14), 'IVisor', ch=.02); mb.boxes([[-.522, 0, 1.0]], (.004, .20, .08), 'ILitC')
    for i in range(n):
        mb.push(trans(-.30 + .30 * i, .0, .35)); mb.boxes([[0, 0, .24 + .04 * (i % 2)]], (.26, .58, .48 + .08 * (i % 2)), 'ICase', ch=.035, rnd=mb.rng.random()); mb.pop()
    mb.pop()


# --- planting ------------------------------------------------------------------
def leaves(mb, C, N, L, W, mat='ILeaf', rnd=None, droop=.0):
    """Diamond leaves at C facing N (rows). The shading direction travels in the UV channel."""
    C = np.atleast_2d(C); n = len(C); r = mb.rng; N = unit(np.atleast_2d(N)); a = r.normal(size=(n, 3)); a[:, 2] -= droop; T = unit(a - N * (a * N).sum(1, keepdims=True)); B = np.cross(N, T); L = np.broadcast_to(L, (n,))[:, None]; W = np.broadcast_to(W, (n,))[:, None]
    V = np.stack([C - T * L * .5, C + B * W * .5 + T * L * .08, C + T * L * .5 - N * L * .10, C - B * W * .5 + T * L * .08], 1); F = np.arange(n * 4).reshape(-1, 4)[:, ::-1]
    uv = np.repeat(np.stack([np.arctan2(N[:, 1], N[:, 0]), np.arccos(np.clip(N[:, 2], -1, 1))], 1)[:, None], 4, 1); mb.add(V.reshape(-1, 3), F, mat, uv, r.random(n) if rnd is None else rnd)


def sprays(mb, C, N, S, rnd=None, droop=.0):
    """Twig cards of edge S at C: the web shader draws a cluster of leaves on each. Corner order is the card's own uv; the shading direction travels in the uv channel."""
    C = np.atleast_2d(C); n = len(C); r = mb.rng; N = unit(np.atleast_2d(N)); a = r.normal(size=(n, 3)); a[:, 2] -= droop; T = unit(a - N * (a * N).sum(1, keepdims=True)); B = np.cross(T, N); S = np.broadcast_to(S, (n,))[:, None] * .5
    V = np.stack([C - B * S - T * S, C + B * S - T * S, C + B * S + T * S - N * S * .35, C - B * S + T * S - N * S * .35], 1); F = np.arange(n * 4).reshape(-1, 4)
    uv = np.repeat(np.stack([np.arctan2(N[:, 1], N[:, 0]), np.arccos(np.clip(N[:, 2], -1, 1))], 1)[:, None], 4, 1); mb.add(V.reshape(-1, 3), F, 'ILeafC', uv, r.random(n) if rnd is None else rnd)


def tree(mb, M, h=6.0, seed=1, n=1500, crown=.62, leaf=.16, tone=None, kind='round'):
    r = np.random.default_rng(seed); keep = mb.rng; mb.rng = r; mb.push(M); t0 = h * (.30 if kind != 'tall' else .22); lean = r.uniform(-.05, .05, 2) * h
    P = np.array([[0, 0, -.1], [lean[0] * .2, lean[1] * .2, t0 * .5], [lean[0] * .5, lean[1] * .5, t0], [lean[0], lean[1], h * .62], [lean[0] * 1.2, lean[1] * 1.2, h * .86]]); rr = h * np.array([.030, .021, .018, .010, .003]); mb.tube(P, rr, 'IBark', 9, rnd=r.random())
    k = 9 if kind == 'round' else 13; tips = []; R = h * crown * .5
    for i in range(k):
        z = t0 * .92 + (h * .80 - t0) * ((i + .5) / k)**(.9); a = i * 2.4 + r.uniform(-.3, .3); f = z / h; w = R * (math.sin(math.pi * min(max((f - .18) / .86, 0.02), .98))**.75 if kind == 'round' else (1.05 - f)); b = np.array([np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1]), z]); e = b + np.array([math.cos(a) * w, math.sin(a) * w, w * r.uniform(.30, .62)]); m = (b + e) / 2 + [0, 0, -.05 * w]
        mb.tube([b, m, e], [h * .0095, h * .006, h * .0028], 'IBark', 6, rnd=r.random()); tips += [e, (m + e) / 2 + r.normal(size=3) * .08 * w, m + r.normal(size=3) * .10 * w]
        for q in range(2):
            g = m + (e - m) * r.uniform(.2, .8); d = r.normal(size=3); d[2] = abs(d[2]) * .6; d = unit(d) * w * .42; mb.tube([g, g + d], [h * .0035, h * .0015], 'IBark', 5, rnd=r.random()); tips.append(g + d)
    tips.append(P[-1]); T = np.array(tips); n = int(n * .40); q = r.integers(0, len(T), n); s = R * (.30 if kind == 'round' else .22); o = r.normal(size=(n, 3)); o = unit(o) * (r.random((n, 1))**.45) * s * np.array([1, 1, .72]); C = T[q] + o
    cen = np.array([lean[0], lean[1], h * .58]); N = unit(unit(o) * .8 + unit(C - cen) * .9 + np.array([0, 0, .35]) + r.normal(size=(n, 3)) * .28); tn = r.random() * .6 if tone is None else tone
    sprays(mb, C, N, leaf * 3.3 * r.uniform(.75, 1.25, n), np.clip(tn + r.uniform(-.09, .09, n), 0, .999), .5); mb.pop(); mb.rng = keep


def frond(mb, M, n=14, l=.7, w=.05, arch=.55, mat='ILeaf', tone=.35, up=.9):
    """Tuft of arching blades."""
    r = mb.rng; a = r.uniform(0, TAU, n); L = l * r.uniform(.65, 1.15, n); t = np.linspace(0, 1, 5); el = r.uniform(.45, up, n)
    hx = (np.cos(el)[:, None] * t + arch * .35 * t**2) * L[:, None]; hz = (np.sin(el)[:, None] * t * 1.25 - arch * t**2.2) * L[:, None]; ww = w * np.array([.55, 1, .85, .5, .04])[None] * r.uniform(.8, 1.2, n)[:, None]
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]; X = np.stack([np.stack([hx * c - ww * s * k, hx * s + ww * c * k, hz], -1) for k in (-1, 1)], 2); V = X.reshape(-1, 3); F = []
    for i in range(n):
        for j in range(4):
            b = i * 10 + j * 2; F.append((b + 2, b + 3, b + 1, b))
    N = np.stack([np.cos(a) * .45, np.sin(a) * .45, np.full(n, .9)], 1); uv = np.repeat(np.repeat(np.stack([np.arctan2(N[:, 1], N[:, 0]), np.arccos(N[:, 2] / np.linalg.norm(N, axis=1))], 1), 4, 0)[:, None], 4, 1)
    mb.push(M); mb.add(V, F, mat, uv, np.repeat(np.clip(tone + r.uniform(-.08, .08, n), 0, .999), 4)); mb.pop()


def shrub(mb, M, R=.6, n=420, leaf=.085, tone=None):
    r = mb.rng; n = max(14, int(n * .30)); d = unit(r.normal(size=(n, 3))); d[:, 2] = np.abs(d[:, 2]) * .95; p = d * R * (.55 + .45 * r.random((n, 1))**.4) * np.array([1, 1, .85]); tn = r.random() * .6 if tone is None else tone
    mb.push(M); sprays(mb, p + [0, 0, .02], unit(d + r.normal(size=(n, 3)) * .3 + [0, 0, .3]), leaf * 3.5 * r.uniform(.75, 1.25, n), np.clip(tn + r.uniform(-.08, .08, n), 0, .999), -.6); mb.pop()


def flowers(mb, C, tone=None, size=.055, stem=.28):
    C = np.atleast_2d(C); n = len(C); r = mb.rng; h = stem * r.uniform(.7, 1.25, n); T = C + np.stack([r.uniform(-.05, .05, n), r.uniform(-.05, .05, n), h], 1); mb.cyls(C, T, .004, 'ILeaf', seg=3, caps=False, rnd=np.full(n, .3)); tn = r.random(n) if tone is None else np.clip(tone + r.uniform(-.06, .06, n), 0, .999)
    for i in range(5):
        a = i * TAU / 5; leaves(mb, T + np.array([math.cos(a), math.sin(a), 0]) * size * .42, np.tile([math.cos(a) * .3, math.sin(a) * .3, 1.0], (n, 1)), size, size * .8, 'IFlow', tn)


def bed(mb, P, dens=1.0, z=0.0, tall=.0):
    """Mixed understory at the points P (n,2 or 3)."""
    r = mb.rng; P = np.asarray(P, float); P = np.column_stack([P, np.full(len(P), z)]) if P.shape[1] == 2 else P
    for p in P:
        k = r.random()
        if k < .30:
            frond(mb, trans(*p), int(12 * dens) + 4, r.uniform(.5, .95) + tall, .035, .55, 'ILeaf', r.uniform(.05, .5))
        elif k < .55:
            shrub(mb, trans(*p), r.uniform(.28, .55), int(240 * dens), .075)
        elif k < .80:
            frond(mb, trans(*p), int(16 * dens) + 4, r.uniform(.35, .6) + tall * .5, .013, .35, 'ILeaf', r.uniform(.1, .7), 1.35)
        else:
            flowers(mb, p + np.column_stack([r.normal(size=(9, 2)) * .20, np.zeros(9)]), r.random(), .06, .30)


def planter(mb, M, R=2.2, h=.52, kind='tree', seed=1, th=6.0, sofa=None, tn=1500):
    """Round planter with a light joint; sofa=(a0,a1) wraps an upholstered bench around part of it."""
    mb.push(M); mb.lathe([(R - .06, 0), (R - .06, .05), (R, .07), (R, h - .03), (R - .03, h), (R - .20, h), (R - .20, h - .10), (0, h - .10)], ['IDark', 'ILitW', 'IPot', 'IPot', 'IPot', 'IPot', 'ISoil'], 56)
    r = np.random.default_rng(seed); keep = mb.rng; mb.rng = r; n = int(11 * R * R); a = r.uniform(0, TAU, n); q = np.sqrt(r.random(n)) * (R - .42); bed(mb, np.stack([q * np.cos(a), q * np.sin(a)], 1), .8, h - .10); mb.rng = keep
    if kind == 'tree':
        tree(mb, trans(0, 0, h - .1), th, seed, tn)
    elif kind == 'trio':
        for i in range(3):
            a = i * TAU / 3 + seed; tree(mb, trans(R * .48 * math.cos(a), R * .48 * math.sin(a), h - .1), th * (1 - .16 * i), seed * 7 + i, tn)
    if sofa:
        ring_sofa(mb, R + .12, *sofa)
    mb.pop()


# --- furniture -------------------------------------------------------------------
def ring_sofa(mb, r0, a0, a1, tone=None, seg=None):
    """Upholstered bench facing outwards from a circle of radius r0."""
    t = mb.rng.random() if tone is None else tone; seg = seg or max(8, int(abs(a1 - a0) * r0 / .22)); mb.lathe([(r0 + .62, .14), (r0 + .66, .17), (r0 + .66, .40), (r0 + .61, .45), (r0 + .20, .43), (r0 + .13, .50), (r0 + .10, .82), (r0 + .06, .86), (r0 - .02, .86), (r0 - .04, .82), (r0 - .04, .14)], 'IFab', seg, a0, a1, t); mb.lathe([(r0 + .02, .02), (r0 + .54, .02), (r0 + .54, .14)][::-1][::-1], 'IDark', seg, a0, a1); mb.lathe([(r0 + .56, .05), (r0 + .56, .09)], 'ILitW', seg, a0, a1)
    for a, s in ((a0, 1), (a1, -1)):
        P = np.array([(r0 + .66, .14), (r0 + .66, .42), (r0 + .15, .46), (r0 + .10, .86), (r0 - .04, .86), (r0 - .04, .14)]); V = np.stack([P[:, 0] * math.cos(a), P[:, 0] * math.sin(a), P[:, 1]], 1); mb.add(V, [tuple(range(6))[::s]], 'IFab', None, t)


def seats(mb, M, n=5, tone=None, arms=True):
    """Gate seating; sitters face +X. Row runs along Y, centred."""
    t = mb.rng.random() if tone is None else tone; w = .66; y = (np.arange(n) - (n - 1) / 2) * w; o = np.ones(n); mb.push(M)
    mb.boxes(np.stack([.02 * o, y, .43 * o], 1), (.54, .60, .085), 'IFab', roty(-.07)[None, :3, :3].repeat(n, 0), ch=.03, rnd=t); mb.boxes(np.stack([-.285 * o, y, .76 * o], 1), (.085, .60, .62), 'IFab', roty(-.20)[None, :3, :3].repeat(n, 0), ch=.03, rnd=t); mb.boxes(np.stack([-.335 * o, y, .755 * o], 1), (.030, .62, .66), 'IShell', roty(-.20)[None, :3, :3].repeat(n, 0), ch=.01, rnd=.5); mb.boxes(np.stack([.015 * o, y, .385 * o], 1), (.56, .62, .035), 'IShell', roty(-.07)[None, :3, :3].repeat(n, 0), ch=.01, rnd=.5)
    mb.boxes([[-.02, 0, .33]], (.09, n * w - .1, .07), 'IMetal', ch=.015); e = np.array([-(n * w) / 2 + .3, (n * w) / 2 - .3] + ([0.] if n > 5 else [])); mb.boxes(np.stack([0 * e - .02, e, 0 * e + .16], 1), (.07, .07, .32), 'IMetal', ch=.012); mb.boxes(np.stack([0 * e - .02, e, 0 * e + .018], 1), (.52, .09, .030), 'IMetal', ch=.01)
    if arms:
        a = (np.arange(n + 1) - n / 2) * w; mb.boxes(np.stack([0 * a - .02, a, 0 * a + .635], 1), (.42, .045, .028), 'IDark', ch=.008); mb.boxes(np.stack([0 * a - .20, a, 0 * a + .50], 1), (.035, .03, .26), 'IMetal')
    mb.pop()


def table(mb, M, r=.42, h=.74, chairs=3, top='IWoodP', cups=True):
    q = mb.rng; mb.push(M); mb.lathe([(.24, 0), (.24, .018), (.05, .03), (.035, .06), (.035, h - .05), (.10, h - .03), (r - .02, h - .03), (r, h - .015), (r - .008, h), (0, h)], ['IDark', 'IDark', 'IDark', 'IMetal', 'IMetal', 'IDark', top, top, top], 32)
    for i in range(chairs):
        a = i * TAU / max(chairs, 1) + q.uniform(-.25, .25); mb.push(rotz(a) @ trans(-(r + .32), 0, 0)); chair(mb, np.eye(4), q.random()); mb.pop()
        if cups:
            mb.push(rotz(a) @ trans(-r * .55, .08, h)); mb.lathe([(.022, 0), (.034, .06), (.030, .06), (.02, .012), (0, .012)], ['IPot', 'IPot', 'IPot', 'IBark'], 14); mb.lathe([(.055, .002), (.058, .008), (0, .004)], 'IPot', 16); mb.pop()
    mb.pop()


def chair(mb, M, tone=.4):
    """Shell chair, sitter faces +X."""
    mb.push(M); t = np.linspace(-1.15, 1.15, 13); X = np.stack([np.stack([-.21 * np.cos(t * .95) + .02 - .05 * k - .02, .235 * np.sin(t) * (1 + .06 * k), np.full(13, .46 + .36 * k) - .10 * k * np.abs(t / 1.15)**2.2], 1) for k in np.linspace(0, 1, 6)], 1); mb.grid(X, 'IFab', rnd=tone); mb.grid(X * [1.05, 1.05, 1] + [-.012, 0, .003], 'IShell', flip=True, rnd=.5); mb.push(trans(.02, 0, 0)); mb.lathe([(.225, .415), (.24, .44), (.235, .465), (0, .475)], ['IShell', 'IFab', 'IFab'], 22, rnd=tone); mb.pop(); mb.cyls([[.13, .13, .42], [.13, -.13, .42], [-.12, .13, .42], [-.12, -.13, .42]], [[.20, .20, 0], [.20, -.20, 0], [-.20, .20, 0], [-.20, -.20, 0]], .013, 'IWoodP', r2=.009, seg=7); mb.pop()


def stool(mb, M, h=.72):
    mb.push(M); mb.lathe([(.20, 0), (.20, .015), (.03, .03), (.024, h - .05), (.12, h - .04), (.17, h - .03), (.175, h), (.15, h + .035), (0, h + .04)], ['IMetal', 'IMetal', 'IMetal', 'IMetal', 'IMetal', 'IFab', 'IFab', 'IFab'], 22); mb.torus(.13, .009, 'IMetal', 22, 6, .24); mb.pop()


def bar(mb, M, L=7.0, D=.72, h=1.10, front='IWood', shelf=True):
    """Straight counter along Y; customers on +X."""
    r = mb.rng; mb.push(M); mb.boxes([[0, 0, h / 2]], (D, L, h - .06), front, ch=.01); mb.boxes([[.03, 0, h - .02]], (D + .16, L + .12, .05), 'IStone', ch=.012); mb.boxes([[D / 2 + .012, 0, .07]], (.02, L - .1, .05), 'ILitW'); mb.boxes([[D / 2 + .10, 0, h - .062]], (.03, L - .1, .012), 'ILitW'); mb.boxes([[-.05, -L * .30, h + .23]], (.46, .62, .44), 'IMetal', ch=.05); mb.boxes([[-.05, -L * .30, h + .50]], (.42, .56, .08), 'IDark', ch=.02); mb.cyls([[.12, -L * .30 + d, h + .10] for d in (-.14, .14)], [[.20, -L * .30 + d, h + .10] for d in (-.14, .14)], .028, 'IDark', seg=10)
    for i in range(4):
        mb.push(trans(.0, L * .10 + i * .26, h)); mb.lathe([(.11, 0), (.12, .02), (.09, .09), (.115, .10), (0, .10)], ['IPot', 'IPot', 'IPot', 'IFlow'], 18, rnd=.55 + .1 * i); mb.pop()
    if shelf:
        mb.boxes([[-2.0, 0, 1.45]], (.34, L, 2.9), 'IWood', ch=.02)
        for z in (1.25, 1.75, 2.25):
            mb.boxes([[-1.80, 0, z - .02]], (.12, L - .5, .03), 'IDark'); mb.boxes([[-1.835, 0, z - .045]], (.02, L - .6, .012), 'ILitW'); n = int(L / .17); y = np.linspace(-L / 2 + .4, L / 2 - .4, n); k = r.random(n) < .82; y = y[k]; hh = r.uniform(.16, .31, len(y)); o = np.zeros(len(y)); mb.cyls(np.stack([o - 1.79, y, o + z], 1), np.stack([o - 1.79, y, z + hh * .68], 1), .034, 'IBottle', seg=10); mb.cyls(np.stack([o - 1.79, y, z + hh * .68], 1), np.stack([o - 1.79, y, z + hh], 1), .032, 'IBottle', r2=.012, seg=10)
    mb.pop()


def pendant(mb, P, z1, r=.22, h=.20, mat='IGold'):
    for x, y, z in P:
        mb.push(trans(x, y, z)); mb.revolve([(r, 0), (r * .92, h * .55), (r * .45, h * .95), (.03, h * 1.05)], mat, 28); mb.lathe([(r * .86, .012), (0, .012)][::-1], 'ILitW', 24); mb.cyls([[0, 0, h]], [[0, 0, z1 - z]], .006, 'IDark', seg=5, caps=False); mb.pop()


# --- fittings ----------------------------------------------------------------------
def rail(mb, gl, P, h=1.12, step=1.6, light='ILitW', z=0.0, closed=False):
    """Glass balustrade along the polyline P (n,2)."""
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(round(s[-1] / step)) + 1); q = np.linspace(0, s[-1], n); X = np.stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])], 1); f = np.linspace(0, s[-1], max(2, int(s[-1] / .8) + 1)); Y = np.stack([np.interp(f, s, P[:, 0]), np.interp(f, s, P[:, 1]), np.full(len(f), z + h)], 1)
    mb.sweep([(-.032, -.022), (.032, -.022), (.036, 0), (.024, .022), (-.024, .022), (-.036, 0)], Y, ['ILitW' if light else 'IMetal', 'IMetal', 'IWoodP', 'IWoodP', 'IWoodP', 'IMetal'], closed_path=False); mb.cyls(np.column_stack([X, np.full(n, z)]), np.column_stack([X, np.full(n, z + h - .02)]), .016, 'IMetal', seg=8, caps=False); mb.boxes(np.column_stack([X, np.full(n, z + .02)]), (.09, .09, .04), 'IMetal', ch=.012)
    Z = Y.copy(); Z[:, 2] = z; gl.grid(np.stack([Z + [0, 0, .06], Z + [0, 0, h - .07]], 1), 'IGlass')


def rib(mb, P, w, d, mat='Grown', up=(1, 0, 0), taper=None, node=None):
    """Structural rib: rounded section w (in plane) x d (across) along P, tapering by the array taper."""
    P = np.asarray(P, float); n = len(P); T = unit(np.gradient(P, axis=0)); U = np.broadcast_to(np.asarray(up, float), P.shape); X = unit(np.cross(T, U)); a = np.linspace(0, TAU, 17)[:-1]; e = .55; cx = np.sign(np.cos(a)) * np.abs(np.cos(a))**e; cy = np.sign(np.sin(a)) * np.abs(np.sin(a))**e; k = np.ones(n) if taper is None else np.asarray(taper, float); V = P[:, None] + (cx[None, :, None] * X[:, None] * w / 2 + cy[None, :, None] * U[:, None] * d / 2) * k[:, None, None]
    mb.grid(V.transpose(1, 0, 2), mat, wrap=True, rnd=.5, flip=True)
    if node:
        for i in node:
            mb.boxes([P[i]], (d * k[i] * 1.22, w * k[i] * 1.16, .5), 'IGold', np.stack([U[i], X[i], T[i]], 1)[None], ch=.05)


def portal(mb, M, w=6.0, h=4.6, d=.9, label=None, light='ILitC', mat='IWall'):
    """Rounded doorway frame, opening along Y, centred on x."""
    mb.push(M); r = .9; t = np.linspace(0, math.pi / 2, 9); A = np.concatenate([[[w / 2, 0]], np.stack([w / 2 - r + r * np.cos(t), h - r + r * np.sin(t)], 1), np.stack([-w / 2 + r - r * np.sin(t), h - r + r * np.cos(t)], 1), [[-w / 2, 0]]]); B = np.concatenate([[[w / 2 + .55, 0]], np.stack([w / 2 - r + (r + .55) * np.cos(t), h - r + (r + .55) * np.sin(t)], 1), np.stack([-w / 2 + r - (r + .55) * np.sin(t), h - r + (r + .55) * np.cos(t)], 1), [[-w / 2 - .55, 0]]])
    lay = lambda Q, y: np.stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]], 1); C = A * .985 + [0, 0]
    for p, q, m in ((lay(A, -d / 2), lay(B, -d / 2), mat), (lay(B, -d / 2), lay(B, d / 2), mat), (lay(B, d / 2), lay(A, d / 2), mat), (lay(A, d / 2), lay(A, .06), 'IWallG'), (lay(A, .06), lay(A, -.06), light), (lay(A, -.06), lay(A, -d / 2), 'IWallG')):
        mb.grid(np.stack([p, q], 1), m, flip=True)
    mb.grid(np.stack([lay(A + (B - A) * .42, -d / 2 - .012), lay(A + (B - A) * .50, -d / 2 - .012)], 1), light, flip=True)
    if label:
        mb.boxes([[0, -d / 2 - .05, h + 1.05]], (max(2.4, len(label) * .52), .10, .78), 'IDark', ch=.03); mb.text(label, .46, 'ILitN', wallM(0, -d / 2 - .115, h + 1.05), KO)
    mb.pop()


def hang_sign(mb, M, lines, w=5.2, z=5.0, z1=9.0, both=True, dark=True):
    """Overhead wayfinding board. lines: [(text, size, mat, x, dz)]."""
    n = len(lines); mb.push(M); H = 1.05; mb.boxes([[0, 0, z]], (w, .14, H), 'IDark' if dark else 'IWall', ch=.04); mb.boxes([[0, 0, z - H / 2 - .02]], (w - .3, .05, .02), 'ILitC'); mb.cyls([[x, 0, z + H / 2] for x in (-w * .38, w * .38)], [[x, 0, z1] for x in (-w * .38, w * .38)], .012, 'IMetal', seg=6, caps=False)
    for yaw in ((0, math.pi) if both else (0,)):
        mb.push(rotz(yaw))
        for tx, sz, m, x, dz in lines:
            mb.text(tx, sz, m, wallM(x, -.078, z + dz), KO)
        mb.pop()
    mb.pop()


def totem(mb, M, title, rows_, h=2.5, w=.95):
    mb.push(M); mb.boxes([[0, 0, h / 2]], (w, .16, h), 'IDark', ch=.04); mb.boxes([[0, 0, .03]], (w + .24, .42, .06), 'IMetal', ch=.02); mb.boxes([[-w / 2 - .006, 0, h / 2]], (.014, .10, h - .2), 'ILitC'); mb.boxes([[w / 2 + .006, 0, h / 2]], (.014, .10, h - .2), 'ILitC')
    for yaw in (0, math.pi):
        mb.push(rotz(yaw)); mb.text(title, .135, 'ILitC', wallM(0, -.088, h - .28), KO)
        for i, t in enumerate(rows_):
            mb.text(t, .088, 'ILitN', wallM(0, -.088, h - .58 - i * .19), KO)
        mb.pop()
    mb.pop()


def scan_arch(mb, M, w=1.5, h=2.35):
    """Walk-through identity arch: no gates, only light."""
    mb.push(M); t = np.linspace(0, math.pi, 25); e = .5; x = np.sign(np.cos(t)) * np.abs(np.cos(t))**e * w / 2; z = np.abs(np.sin(t))**e * h; P = np.stack([x, 0 * x, z], 1); P[0, 2] = P[-1, 2] = 0; rib(mb, P, .12, .52, 'IShell', (0, 1, 0)); Q = P * [.945, 1, .974]
    mb.grid(np.stack([Q + [0, -.035, 0], Q + [0, .035, 0]], 1), 'ILitC'); mb.grid(np.stack([Q + [0, .035, 0], Q + [0, -.035, 0]], 1), 'ILitC'); mb.boxes([[w / 2 + .32, -.05, .55]], (.30, .36, 1.10), 'IShell', ch=.05, rnd=.5); mb.boxes([[w / 2 + .32, -.05, 1.13]], (.28, .34, .03), 'IVisor', rotx(.35)[None, :3, :3], ch=.008); mb.boxes([[w / 2 + .32, -.06, 1.15]], (.20, .22, .006), 'ILitC', rotx(.35)[None, :3, :3]); mb.pop()


def desk(mb, M, R=2.6, gap=1.0):
    """Ring information desk with an opening at the back (-X)."""
    mb.push(M); a0, a1 = -math.pi + gap / 2, math.pi - gap / 2; mb.lathe([(R - .55, 0), (R - .02, 0), (R - .10, .10), (R + .06, 1.02), (R + .10, 1.08), (R + .10, 1.13), (R - .42, 1.13), (R - .42, 1.08), (R - .55, 1.02), (R - .55, 0)], ['IDark', 'ILitC', 'IWood', 'IDark', 'IStone', 'IStone', 'IStone', 'IWallG', 'IWallG'], 72, a0, a1); mb.lathe([(R + .105, 1.095), (R + .105, 1.112)], 'ILitW', 72, a0, a1)
    for a in (-.9, 0, .9):
        mb.push(rotz(a) @ trans(R - .22, 0, 1.13)); mb.boxes([[0, 0, .20]], (.02, .62, .36), 'IVisor', roty(-.25)[None, :3, :3], ch=.008); mb.boxes([[-.018, 0, .205]], (.006, .57, .31), 'ILitC', roty(-.25)[None, :3, :3]); mb.boxes([[0, 0, .015]], (.18, .22, .03), 'IMetal', ch=.01); mb.pop()
    mb.pop()


def crate(mb, M, s=(1.2, .9, .8), tone=None):
    t = mb.rng.random() if tone is None else tone; x, y, z = s; mb.push(M); mb.boxes([[0, 0, z / 2 + .06]], (x, y, z), 'ICase', ch=.045, rnd=t); mb.boxes([[0, 0, z * .5 + .06]], (x + .03, y * .22, z + .03), 'IDark', ch=.02); mb.boxes([[0, 0, z + .072]], (x * .6, y * .6, .02), 'ICase', ch=.01, rnd=t); mb.boxes([[x / 2 + .008, y * .30, z * .72 + .06]], (.01, y * .22, z * .16), 'PaintW'); mb.boxes([[sx * x * .36, sy * y * .36, .03] for sx in (-1, 1) for sy in (-1, 1)], (.14, .14, .06), 'IDark'); mb.pop()


def lamp(mb, M, h=3.4):
    mb.push(M); mb.cyls([[0, 0, 0]], [[0, 0, h]], .045, 'IDark', r2=.03, seg=10); mb.lathe([(.14, 0), (.14, .05), (.05, .09)], 'IDark', 16); mb.lathe([(.05, h - .02), (.20, h + .02), (.23, h + .10), (.20, h + .30), (.05, h + .36)], ['IDark', 'ILitW', 'ILitW', 'IDark'], 20); mb.lathe([(0, h + .37), (.26, h + .33)][::-1], 'IDark', 20); mb.pop()


def bench(mb, M, L=2.2):
    """Slatted garden bench; sitters face +X."""
    mb.push(M); mb.boxes([[x, 0, .45] for x in np.linspace(-.2, .2, 5)], (.085, L, .035), 'IWoodP', ch=.008); mb.boxes([[-.27 - .035 * i, 0, .60 + .12 * i] for i in range(3)], (.03, L, .095), 'IWoodP', roty(-.25)[None, :3, :3].repeat(3, 0), ch=.008); mb.boxes([[0, s * (L / 2 - .25), .21] for s in (-1, 1)], (.46, .06, .42), 'IStone', ch=.015); mb.boxes([[-.30, s * (L / 2 - .25), .62] for s in (-1, 1)], (.035, .05, .46), 'IMetal', roty(-.25)[None, :3, :3].repeat(2, 0)); mb.pop()


def rock(mb, M, R=.8, sub=2):
    r = mb.rng; V, F = ico(sub); s = r.uniform(.65, 1.15, 3); k = 1 + .16 * np.sin(V @ r.normal(size=(3, 3)) * 2.6 + r.uniform(0, 6, 3)).sum(1) / 1.5 + r.uniform(-.03, .03, len(V)); mb.push(M); mb.add(V * k[:, None] * R * s, F, 'IRock', None, r.random()); mb.pop()


# --- pod ------------------------------------------------------------------------------
PR = 3.1; PH = 3.3


def pod(mb, gl):
    """Glass travel pod: 6.2 m drum, door on +Y."""
    g = .36; a0, a1 = math.pi / 2 + g, math.pi / 2 + TAU - g; mb.lathe([(PR + .16, -.34), (PR + .20, -.20), (PR + .20, -.02), (PR + .04, 0)], ['IWallG', 'IShell', 'IMetal'], 72); mb.lathe([(PR + .04, 0), (PR - .55, .0), (PR - .60, .0)], ['IFloorD', 'ILitC'], 72); mb.lathe([(PR - .60, 0), (0, 0)], ['IWoodP'], 72); mb.lathe([(0, -.34), (PR + .16, -.34)], 'IDark', 72)
    mb.lathe([(0, PH), (PR * .52, PH - .02), (PR * .56, PH - .06), (PR * .62, PH - .06), (PR * .66, PH - .02), (PR + .04, PH - .10)][::-1], ['IWall', 'IWall', 'ILitN', 'IWall', 'IWall'], 72); mb.lathe([(PR + .04, PH - .10), (PR + .20, PH - .04), (PR + .20, PH + .16), (PR + .02, PH + .38), (0, PH + .50)], ['IMetal', 'IShell', 'IShell', 'IWallG'], 72)
    gl.revolve([(PR, .02), (PR + .05, PH * .5), (PR, PH - .10)], 'IGlass', 60, a0, a1); n = 12
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n; c, s = math.cos(a), math.sin(a); w = .035 if 0 < i < n else .085; mb.tube([(PR * c, PR * s, 0), ((PR + .05) * c, (PR + .05) * s, PH * .5), (PR * c, PR * s, PH - .08)], w, 'IShell', 8, rnd=.5)
    b0, b1 = math.pi / 2 + .72, math.pi / 2 + TAU - .72; k = np.linspace(b0, b1, 60); mb.tube(np.stack([(PR - .16) * np.cos(k), (PR - .16) * np.sin(k), np.full(60, 1.05)], 1), .022, 'IWoodP', 8); q = np.linspace(b0 + .1, b1 - .1, 9); mb.cyls(np.stack([(PR - .16) * np.cos(q), (PR - .16) * np.sin(q), 0 * q + 1.05], 1), np.stack([PR * np.cos(q), PR * np.sin(q), 0 * q + 1.0], 1), .012, 'IMetal', seg=6)
    ring_sofa_in(mb, PR - .24, -math.pi / 2 - .95, -math.pi / 2 + .95, .12)
    mb.push(trans(1.95, 1.75, 0) @ rotz(rad(222))); mb.boxes([[0, 0, .55]], (.16, .42, 1.1), 'IShell', ch=.04, rnd=.5); mb.boxes([[.03, 0, 1.16]], (.40, .60, .035), 'IVisor', roty(.45)[None, :3, :3], ch=.012); mb.pop()


def ring_sofa_in(mb, R, a0, a1, tone):
    """Bench along the inside of a circular wall, facing the centre."""
    mb.lathe([(R - .02, .10), (R - .02, .84), (R - .10, .86), (R - .16, .48), (R - .58, .46), (R - .62, .42), (R - .62, .20), (R - .55, .10)], 'IFab', 24, a0, a1, tone); mb.lathe([(R - .50, .10), (R - .50, .02)], 'IDark', 24, a0, a1); mb.lathe([(R - .515, .05), (R - .515, .02)], 'ILitW', 24, a0, a1)
    for a, s in ((a0, -1), (a1, 1)):
        P = np.array([(R - .02, .10), (R - .02, .84), (R - .10, .86), (R - .16, .48), (R - .60, .46), (R - .62, .20), (R - .55, .10)]); mb.add(np.stack([P[:, 0] * math.cos(a), P[:, 0] * math.sin(a), P[:, 1]], 1), [tuple(range(7))[::s]], 'IFab', None, tone)


def dock(mb, gl, M, H=8.0, shaft=True, label='캡슐 승강기'):
    """Landing for the pod: the pod sits at the origin, its door opens on +Y. Ring frame, sill and glazed shaft."""
    R = PR + .55; mb.push(M); gl.M = mb.M; g = .52; a0, a1 = math.pi / 2 + g, math.pi / 2 + TAU - g; mb.lathe([(R + .30, 0), (R + .26, .10), (R, .10), (R, 0)], ['IStone', 'IStone', 'ILitC'], 64, a0, a1); mb.lathe([(R + .34, H - .5), (R + .34, H), (R - .02, H), (R - .02, H - .5), (R + .34, H - .5)], ['IShell', 'IShell', 'ILitC', 'IWallG'], 64)
    if shaft:
        gl.revolve([(R + .05, .10), (R + .05, H - .5)], 'IGlass', 48, a0, a1); gl.revolve([(R + .05, 4.7), (R + .05, H - .5)], 'IGlass', 10, a1 - TAU, a0)
    for a in np.linspace(a0, a1, 9):
        c, s = math.cos(a), math.sin(a); mb.boxes([[(R + .05) * c, (R + .05) * s, H / 2]], (.16, .10, H), 'IShell', rotz(a)[None, :3, :3], ch=.03, rnd=.5)
    y = math.sin(a0) * R; w = 2 * abs(math.cos(a0)) * R; top = 4.7 if shaft else H; mb.boxes([[0, y + .06, (3.35 + top) / 2]], (w + .3, .22, top - 3.35), 'IWall', ch=.04); mb.boxes([[s * (w / 2 + .10), y + .06, 1.7] for s in (-1, 1)], (.34, .40, 3.4), 'IShell', ch=.06, rnd=.5); mb.boxes([[0, y + .19, 3.22]], (w - .1, .06, .06), 'ILitC'); mb.boxes([[0, y - .15, .02]], (w - .1, .95, .05), 'IMetal', ch=.012); mb.push(trans(0, y + .175, 3.95) @ rotz(math.pi) @ rotx(math.pi / 2)); mb.text(label, .34, 'ILitN', np.eye(4), KO); mb.pop(); mb.pop(); gl.M = None
