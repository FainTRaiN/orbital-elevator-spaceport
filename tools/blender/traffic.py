"""Berthed ships, flights with exhaust, approach buoys and the drone halo."""
import bpy, math
import numpy as np
import kit, pier, rail, ships
from kit import *

m_ = lambda n: bpy.data.meshes[n]


def ship(name, mesh, c, M, root, plume=None, px=0.0, ps=1.0, fx=None):
    o = obj(name, m_(mesh), c, M, root)
    if plume:
        p = obj(name + '_Plume', m_(plume), fx or c, trans(px, 0, 0) @ scl(ps), o)
    return o


def hull_name(ship_o, text, c, x=16.9, y=2.42, z=.75, size=.95):
    mb = MB(1)
    for s in (1, -1):
        mb.push(trans(x, s * y, z) @ rotz((-.24 if s > 0 else .24) + (math.pi if s > 0 else 0)) @ rotx(math.pi / 2)); mb.text(text, size, 'PaintN', np.eye(4)); mb.pop()
    obj(ship_o.name + '_Name', mb.mesh(ship_o.name + '_Name'), c, np.eye(4), ship_o)


def catmull(P, n=200):
    P = np.asarray(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        t = np.linspace(0, 1, n)[:, None]; a, b, c, d = P[i - 1:i + 3]; out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (-a + 3 * b - 3 * c + d) * t**3))
    X = np.concatenate(out); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]); q = np.linspace(0, s[-1], n * 2); return np.stack([np.interp(q, s, X[:, k]) for k in range(3)], 1), s[-1]


def pose(P, d, bank=0.0):
    x = unit(np.asarray(d, float)); y = unit(np.cross([0, 0, 1.], x)); z = np.cross(x, y); M = np.eye(4); M[:3, 0] = x; M[:3, 1] = y; M[:3, 2] = z; M[:3, 3] = P; return M @ rotx(bank)


LANES = {
    'arrive': [(-1050, -330, 210), (-640, -150, 100), (-400, -45, 45), (-250, 0, rail.ZR + 2.4)],
    'depart': [(262, 0, rail.ZR + 2.4), (430, 14, 34), (720, 110, 95), (1200, 330, 240)],
    'south': [(28, -52, 40), (70, -110, 48), (150, -205, 30), (330, -330, -30)],
    'loop': [(-60, -60, 52), (-135, -130, 58), (-190, -40, 50), (-175, 90, 60), (-60, 160, 70), (90, 140, 62), (170, 60, 55)],
    'under': [(-20, -43, 12), (-48, -96, -14), (-95, -170, -80), (-180, -300, -260)],
}


def flights(c, fx, root):
    r = np.random.default_rng(77); k = 0
    plan = {'arrive': ((.12, 'S'), (.30, 'S'), (.52, 'L'), (.74, 'S'), (.90, 'S')), 'depart': ((.10, 'S'), (.36, 'F'), (.66, 'S')), 'south': ((.12, 'S'), (.42, 'S'), (.75, 'S')),
            'loop': ((.06, 'S'), (.21, 'T'), (.37, 'S'), (.55, 'S'), (.71, 'T'), (.9, 'S')), 'under': ((.16, 'S'), (.42, 'S'), (.72, 'S'))}
    for ln, items in plan.items():
        X, _ = catmull(LANES[ln])
        for t, kind in items:
            i = int(t * (len(X) - 2)); P = X[i] + r.uniform(-1.5, 1.5, 3); d = X[i + 1] - X[i]; b = r.uniform(-.25, .25); k += 1; n = f'FLIGHT_{ln}_{k:02d}'
            if kind == 'S':
                ship(n, 'SHIP_Shuttle_A' if k % 2 else 'SHIP_Shuttle_B', c, pose(P, d, b), root, 'FX_PlumeSmall', -3.8, 1.0, fx)
            elif kind == 'T':
                ship(n, 'SHIP_Tug', c, pose(P, d, b) @ scl(1.3), root, 'FX_PlumeWarm', -.6, .6, fx)
            else:
                o = ship(n, 'SHIP_Liner' if kind == 'L' else 'SHIP_Freighter', c, pose(P, d, 0), root, 'FX_PlumeLarge', -24.0 if kind == 'L' else -23, 1.0, fx)
                if kind == 'L':
                    hull_name(o, 'POLARIS', c)
                    for a, y in enumerate((3.75, -3.75)):
                        for b_, z in enumerate((1.7, -1.5)):
                            obj(f'{n}_Plume_{a}{b_}', m_('FX_PlumeLarge'), fx, trans(-25.6, y, z) @ scl(.62), o)


def berths(c, fx, root):
    r = np.random.default_rng(5); names = iter(('ARIRANG', 'HALLASAN', 'AURORA', 'MERIDIAN'))
    for a, k, n in pier.PIERS:
        A = rotz(math.radians(a)) @ pier.BASE
        if k == 'L':
            for s in (1, -1):
                o = ship(f'BERTH_{n}_Liner{"L" if s > 0 else "R"}', 'SHIP_Liner', c, A @ trans(30, s * 9.85, .1) @ rotz(0 if s < 0 else math.pi), root); hull_name(o, next(names), c)
        elif k == 'C':
            ship(f'BERTH_{n}_Freighter', 'SHIP_Freighter', c, A @ trans(33, -11.2, -.2), root)
            for i, (x, y, z, w) in enumerate(((58, -13, 3.5, 2.5), (8, -14.5, 1.0, .9), (30, 9, 7.2, .3))):
                ship(f'BERTH_{n}_Tug{i}', 'SHIP_Tug', c, A @ trans(x, y, z) @ rotz(w) @ scl(1.25), root, 'FX_PlumeWarm', -.6, .45, fx)
        else:
            for s in (1, -1):
                for i, x in enumerate(pier.GATES):
                    if r.random() < .80:
                        ship(f'BERTH_{n}_G{2 * i + (1 if s > 0 else 2):02d}', 'SHIP_Shuttle_A' if r.random() < .6 else 'SHIP_Shuttle_B', c, A @ trans(x + .35, s * (pier.hw(x) + 5.7), -.48) @ rotz(-s * math.pi / 2), root)
    for i in (0, 2, 3, 5, 6):
        t = (i + .5) * TAU / 8; ship(f'PAD_{i + 1:02d}_Shuttle', 'SHIP_Shuttle_A' if i % 2 else 'SHIP_Shuttle_B', c, trans(42.2 * math.cos(t), 42.2 * math.sin(t), 17.9) @ rotz(t + r.uniform(-.6, .6) + math.pi / 2), root)
    for i in range(16):
        if r.random() < .6:
            s = 1 if i % 2 else -1; t = (i // 2 + .5) * TAU / 8 + s * math.radians(12.3); ship(f'PAD_S{i:02d}_Tug', 'SHIP_Tug', c, trans(46.4 * math.cos(t), 46.4 * math.sin(t), 17.92) @ rotz(r.uniform(0, TAU)), root)
    for i, q in ((0, 36), (1, 35), (3, 37.5), (6, 35.5), (8, 39), (9, 36.5), (10, 35)):
        ship(f'BAY_{i + 1:02d}_Craft', 'SHIP_Shuttle_A' if i % 3 else 'SHIP_Shuttle_B', c, rotz((i + .5) * TAU / 12) @ trans(q, 0, 9.72), root)


def rails(c, fx, root):
    ship('RAIL_Courier', 'SHIP_Courier', c, trans(156, 0, rail.ZR + 2.2), root, 'FX_PlumeLarge', -7.4, .8, fx)
    for i, y in enumerate((2.0, -2.0)):
        obj(f'RAIL_Courier_Plume_{i}', m_('FX_PlumeLarge'), fx, trans(-7.9, y, -.15) @ scl(.42), bpy.data.objects['RAIL_Courier'])
    ship('RAIL_CourierNext', 'SHIP_Courier', c, trans(60.5, 0, rail.ZR + 1.6), root); ship('RAIL_Arrival', 'SHIP_Shuttle_A', c, trans(-118, 0, rail.ZR + 1.3), root)


def flagship(c, fx, root):
    """Deep-space explorer easing away from the port, tugs still in attendance."""
    M = trans(-128, -152, -60) @ rotz(math.radians(211)) @ roty(math.radians(17)) @ rotx(.5); o = ship('FLAGSHIP_Explorer', 'SHIP_Explorer', c, M, root, 'FX_PlumeLarge', -31.5, 1.5, fx)
    obj('FLAGSHIP_SpinRing', m_('SHIP_ExplorerRing'), c, trans(12.2, 0, 0), o)
    for i, (x, y, z, w) in enumerate(((22, 7, 3, 2.9), (-6, -8.5, -3, .4), (2, 9, -5, -2.0))):
        ship(f'FLAGSHIP_Tug{i}', 'SHIP_Tug', c, trans(x, y, z) @ rotz(w) @ scl(1.3), o, 'FX_PlumeWarm', -.6, .5, fx)


def buoys(c, root):
    mb = MB(501)
    for ln, m, w in (('arrive', 'LAmber', 9.0), ('depart', 'LCyan', 8.0)):
        X, L = catmull(LANES[ln]); n = int(L / 11); i = np.linspace(0, len(X) - 2, n).astype(int); d = unit(X[i + 1] - X[i]); y = unit(np.cross([0, 0, 1.], d)); z = np.cross(d, y); sz = .34 + np.linspace(0, .9, n) if ln == 'depart' else .34 + np.linspace(.9, 0, n); fl = np.linspace(1, 1.8, n) if ln == 'depart' else np.linspace(1.8, 1, n)
        for a in (.25, .75, 1.25, 1.75):
            P = X[i] + (y * math.cos(a * math.pi) + z * math.sin(a * math.pi)) * (w * fl)[:, None]; mb.boxes(P, np.stack([sz, sz, sz], 1), m, None)
    obj('FX_Buoys', mb.mesh('FX_Buoys'), c, np.eye(4), root)
    mb = MB(502); n = 144; a = np.arange(n) * TAU / n; big = np.arange(n) % 6 == 0; R = 181.0; mb.boxes(np.stack([R * np.cos(a), R * np.sin(a), 0 * a], 1), np.where(big, .5, .22)[:, None] * np.ones(3), 'LHalo', np.stack([kit.rotz(x)[:3, :3] for x in a]))
    halo = obj('FX_DroneHalo', mb.mesh('FX_DroneHalo'), c, np.eye(4), root)
    for i in range(24):
        t = i * TAU / 24; obj(f'HALO_Drone_{i:02d}', m_('SHIP_Drone'), c, trans(R * math.cos(t), R * math.sin(t), .9) @ scl(2.2), halo)


def build():
    kit.clear('TMP_'); sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('60_SHIPS', sp); fx = coll('70_TRAFFIC_FX', sp)
    for p in ('BERTH_', 'FLIGHT_', 'PAD_', 'BAY_', 'RAIL_Courier', 'RAIL_Arrival', 'FLAGSHIP_', 'HALO_'):
        for o in [o for o in bpy.data.objects if o.name.startswith(p)]:
            bpy.data.objects.remove(o)
    berths(c, fx, root); rails(c, fx, root); flights(c, fx, root); flagship(c, fx, root); buoys(fx, root)
    t = bpy.data.collections.get('TEMP')
    if t:
        bpy.data.collections.remove(t)
