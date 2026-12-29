"""Motion. Stills are staged at frame F0; everything passes through its placed pose there."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
import kit, traffic, tether, cams, shot
from kit import *

FPS = 24; F0 = 120; F1, FN = 1, 360


def curves(o):
    a = o.animation_data and o.animation_data.action
    if not a:
        return []
    return [fc for la in a.layers for st in la.strips for bag in st.channelbags for fc in bag.fcurves]


def smooth(o, interp='LINEAR', extra='LINEAR'):
    for fc in curves(o):
        fc.extrapolation = extra
        for k in fc.keyframe_points:
            k.interpolation = interp


def spin(o, axis, dps, rest=None):
    """Constant angular rate through the placed angle at F0."""
    o.animation_data_clear(); o.rotation_mode = 'XYZ'; a0 = o.rotation_euler[axis] if rest is None else rest
    for f in (F1, FN + 1):
        v = a0 + math.radians(dps) * (f - F0) / FPS; e = list(o.rotation_euler); e[axis] = v; o.rotation_euler = e; o.keyframe_insert('rotation_euler', index=axis, frame=f)
    smooth(o); e = list(o.rotation_euler); e[axis] = a0; o.rotation_euler = e


def slide(o, fn, step=12, **kw):
    """fn(seconds from F0) -> 4x4 parent-space matrix."""
    o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; prev = None
    for f in list(range(F1, FN + 1, step)) + [FN + 1]:
        L, q, s = Matrix(np.asarray(fn((f - F0) / FPS)).tolist()).decompose()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q; o.location = L; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    smooth(o, 'LINEAR', 'LINEAR')


def ease(t):
    t = min(max(t, 0), 1); return t * t * (3 - 2 * t)


def build():
    sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = F1, FN; sc.frame_set(F0); B = bpy.data.objects
    spin(B['RING_ROTOR'], 2, 0.83 * 6, math.radians(-7.5))
    from crown import GIM, ZC
    for i, w in enumerate((9.0, -14.0, 21.0)):
        o = B[f'CROWN_Gimbal_{i + 1}']; o.rotation_euler = (GIM[i][3][0], 0, GIM[i][3][1]); spin(o, 0, w, GIM[i][3][0])
    for n, w in (('CROWN_Core', 6.0), ('CROWN_Shell', -4.0), ('CROWN_Filaments', -4.0), ('FX_DroneHalo', 1.2)):
        B[n].rotation_euler = (0, 0, 0); spin(B[n], 2, w, 0.0)
    B['FLAGSHIP_SpinRing'].rotation_euler = (0, 0, 0); spin(B['FLAGSHIP_SpinRing'], 0, 13.0, 0.0)
    for i, (z, v) in enumerate(zip(tether.CLIMB_Z, (1.4, 5.5, -9.0, 12.0))):
        o = B[f'CLIMBER_{i + 1}']; o.animation_data_clear(); o.location = (0, 0, z)
        for f in (F1, FN + 1):
            t = (f - F0) / FPS; o.location[2] = z + v * t if i else min(z + v * t, -66.0); o.keyframe_insert('location', index=2, frame=f)
        smooth(o); o.location[2] = z
    # flights keep to their lanes
    pose = traffic.pose; r = np.random.default_rng(9)
    for ln, P in traffic.LANES.items():
        X, L = traffic.catmull(P)
        for o in [o for o in B if o.name.startswith(f'FLIGHT_{ln}_') and o.parent and o.parent.name == 'PORT_ROOT']:
            M = np.array(o.matrix_local); p0 = M[:3, 3]; i0 = int(np.argmin(((X - p0)**2).sum(1))); off = p0 - X[i0]; d0 = unit(X[min(i0 + 1, len(X) - 1)] - X[max(i0 - 1, 0)]); sc_ = np.linalg.norm(M[:3, 0]); v = {'arrive': 9, 'depart': 11, 'loop': 7, 'south': 8, 'under': 9}[ln] * r.uniform(.85, 1.15) * (.6 if 'Liner' in o.data.name or 'Freighter' in o.data.name else 1)
            R0 = pose((0, 0, 0), d0)[:3, :3].T @ (M[:3, :3] / sc_); ds = L / (len(X) - 1)

            def fn(t, i0=i0, off=off, v=v, R0=R0, sc_=sc_, X=X, ds=ds):
                q = i0 + v * t / ds; k = int(np.clip(math.floor(q), 0, len(X) - 2)); w = q - k; p = X[k] + (X[k + 1] - X[k]) * w; a, b = X[max(k - 2, 0)], X[min(k + 3, len(X) - 1)]; N = pose((0, 0, 0), b - a); N[:3, :3] = N[:3, :3] @ R0 * sc_; N[:3, 3] = p + off; return N
            slide(o, fn)
    c = B['RAIL_Courier']; M0 = np.array(c.matrix_local)
    slide(c, lambda t: trans(M0[0, 3] + 16 * t + 1.5 * t * t, M0[1, 3], M0[2, 3]), 6)
    a = B['RAIL_Arrival']; A0 = np.array(a.matrix_local); slide(a, lambda t: trans(A0[0, 3] + 6.5 * t - .32 * t * t, A0[1, 3], A0[2, 3]), 12)
    e = B['FLAGSHIP_Explorer']; E0 = np.array(e.matrix_local); slide(e, lambda t: trans(*(E0[:3, 0] * 1.6 * t)) @ E0, 60)
    # beacons: short flash every two seconds, lit at F0
    m = bpy.data.materials['SP_LRed']; em = next(n for n in m.node_tree.nodes if n.type == 'EMISSION'); s = em.inputs['Strength']; s.driver_remove('default_value'); d = s.driver_add('default_value').driver; d.expression = f'16*(0.12+0.88*(((frame-{F0 - 6})%48)<13))'
    flythrough(); sc.frame_set(F0)


KEYS = [  # frame, camera position, look-at
    (1, (30, -52, -262), (6, 0, -96)),
    (70, (74, -128, -176), (4, -6, -44)),
    (140, (128, -186, -20), (0, -14, 14)),
    (210, (112, -196, 108), (-4, -26, 24)),
    (285, (26, -178, 208), (-8, -47, 2)),
    (360, (-40, -154, 268), (-16, -59, 0))]


def flythrough():
    o = shot.cam('CAM_00_Flythrough', KEYS[0][1], KEYS[0][2], 21, res=(1920, 1080)); o.animation_data_clear(); o.data.animation_data_clear(); o.rotation_mode = 'QUATERNION'
    for fr, mm in ((F1, 21.0), (190, 21.0), (345, 16.6)):
        o.data.lens = mm; o.data.keyframe_insert('lens', frame=fr)
    f = np.array([k[0] for k in KEYS], float); P = np.array([k[1] for k in KEYS], float); T = np.array([k[2] for k in KEYS], float); C = [curve_interp(f, P[:, i]) for i in range(3)] + [curve_interp(f, T[:, i]) for i in range(3)]; prev = None
    for fr in range(F1, FN + 1, 4):
        u = (fr - F1) / (FN - F1); q = F1 + (FN - F1) * (.62 * u + .38 * ease(u)); L = Vector([float(c(q)) for c in C[:3]]); z = (L - Vector([float(c(q)) for c in C[3:]])).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x); R = Matrix((x, y, z)).transposed().to_quaternion()
        if prev is not None and R.dot(prev) < 0:
            R.negate()
        prev = R; o.location = L; o.rotation_quaternion = R; o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr)
    for fc in curves(o):
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
