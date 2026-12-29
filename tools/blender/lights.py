"""Sun split by light linking (port vs Earth), cinematic fill, and practical lamps."""
import bpy, math
import numpy as np
from mathutils import Vector
import kit, env, pier, rail
from kit import *

EL, AZ = math.radians(23.0), math.atan2(env.S[1], env.S[0])
SP = np.array([math.cos(EL) * math.cos(AZ), math.cos(EL) * math.sin(AZ), math.sin(EL)])      # sun as staged on the port


def lamp(name, typ, c, loc, aim=None, power=100.0, color=(1, 1, 1), root=None, **kw):
    l = bpy.data.lights.get(name)
    if l is None or l.type != typ:
        l = bpy.data.lights.new(name, typ)
    l.energy = power; l.color = color
    for k, v in kw.items():
        setattr(l, k, v)
    o = obj(name, l, c, np.eye(4), root); o.location = tuple(loc)
    if aim is not None:
        o.rotation_euler = (Vector(loc) - Vector(aim)).to_track_quat('Z', 'Y').to_euler()
    return o


def link(o, col):
    o.light_linking.receiver_collection = col


def build():
    sp = coll('SPACEPORT'); root = kit.obj('PORT_ROOT', None, sp); c = coll('80_LIGHTS'); e = coll('00_ENV')
    LE = coll('LL_Earth', c); LP = coll('LL_Port', c)
    for n in ('ENV_Earth',):
        if n not in LE.objects:
            LE.objects.link(bpy.data.objects[n])
    if 'SPACEPORT' not in LP.children:
        LP.children.link(sp)
    k = bpy.data.objects['SUN_Key']; k.data.energy = 8.2; k.data.color = (1.0, 0.94, 0.865); k.rotation_euler = Vector(SP.tolist()).to_track_quat('Z', 'Y').to_euler(); link(k, LP)
    s = lamp('SUN_Earth', 'SUN', c, env.S * 300, None, 5.6, (1.0, 0.97, 0.93), angle=math.radians(.53)); s.rotation_euler = Vector(env.S.tolist()).to_track_quat('Z', 'Y').to_euler(); link(s, LE)
    x = bpy.data.objects['SUN_Earthshine']; x.data.energy = 0.26; link(x, LP)
    f = lamp('SUN_Fill', 'SUN', c, (-250, -170, 160), None, 0.09, (0.40, 0.58, 1.0), angle=math.radians(40)); f.rotation_euler = Vector((-.72, -.48, .5)).to_track_quat('Z', 'Y').to_euler(); link(f, LP)
    lamp('KEY_Core', 'POINT', c, (0, 0, 94), None, 30000, (0.24, 0.56, 1.0), root, shadow_soft_size=5.2)
    for i in range(8):
        a = (i + .5) * TAU / 8; u = np.array([math.cos(a), math.sin(a), 0]); lamp(f'DECK_Flood_{i}', 'SPOT', c, u * 12.6 + [0, 0, 50.6], u * 41 + [0, 0, 17], 15000, (1.0, .94, .86), root, spot_size=math.radians(52), spot_blend=.7, shadow_soft_size=.5)
    for a, kd, n in pier.PIERS:
        A = rotz(math.radians(a)) @ pier.BASE
        for i, xx in enumerate((14, 34, 54)):
            for s_ in (1, -1):
                p = (A @ np.array([xx, s_ * 6.0, 9.5, 1]))[:3]; q = (A @ np.array([xx, s_ * 9.0, 0, 1]))[:3]; lamp(f'PIER_{n}_Flood_{i}{"LR"[s_ > 0]}', 'AREA', c, p, q, 240, (.90, .95, 1.0) if kd != 'C' else (1.0, .84, .62), root, shape='RECTANGLE', size=9.0, size_y=1.2)
    for i, z in enumerate((-31, -43.5, -56)):
        for j in range(4):
            a = j * TAU / 4 + i * .5; r = (20, 15.5, 12.4)[i]; lamp(f'ROOT_Glow_{i}{j}', 'POINT', c, (r * math.cos(a), r * math.sin(a), z), None, 3800, (1.0, .70, .40), root, shadow_soft_size=.8)
    for i, (px, sx) in enumerate(((150, 1), (95, 1), (205, 1), (-90, -1), (-150, -1))):
        lamp(f'RAIL_Glow_{i}', 'AREA', c, (px, 0, rail.ZR + 7.5), (px, 0, 0), 420, (.55, .82, 1.0) if sx > 0 else (.75, 1.0, .85), root, shape='RECTANGLE', size=40, size_y=3)
    for i in range(10):
        a = (i + .5) * TAU / 10; lamp(f'GALLERY_Down_{i}', 'AREA', c, (7.9 * math.cos(a), 7.9 * math.sin(a), 55.8), (8.8 * math.cos(a), 8.8 * math.sin(a), 0), 60, (1.0, .84, .66), root, shape='DISK', size=1.4)
    lamp('GALLERY_Holo', 'POINT', c, (-.50, -9.38, 53.0), None, 2.5, (.25, .7, 1.0), root, shadow_soft_size=.25)
    for i in range(12):
        if i not in (4, 7):
            a = (i + .5) * TAU / 12; lamp(f'BAY_Light_{i + 1:02d}', 'AREA', c, (36.5 * math.cos(a), 36.5 * math.sin(a), 14.4), (36.6 * math.cos(a), 36.6 * math.sin(a), 0), 420, (.92, .96, 1.0), root, shape='SQUARE', size=6.5)
    rotor = bpy.data.objects['RING_ROTOR']         # valley daylight, one panel per sector, turning with the ring
    for i in range(24):
        a = (i + .5) * TAU / 24; l = bpy.data.lights.get('RING_Day') or bpy.data.lights.new('RING_Day', 'AREA'); l.shape = 'RECTANGLE'; l.size = 1.6; l.size_y = 30.0; l.energy = 2600; l.color = (1.0, .84, .62)
        o = obj(f'RING_Day_{i + 1:02d}', l, c, rotz(a) @ trans(123.6, 0, 0) @ roty(-math.pi / 2), rotor)
    for o in c.objects:
        if o.type == 'LIGHT':
            o.visible_camera = False; o.visible_glossy = False
