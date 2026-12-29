"""Mesh accumulator and parametric-surface helpers. 1 BU = 10 m."""
import bpy, math
import numpy as np

TAU = math.tau


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def trans(x=0, y=0, z=0):
    M = np.eye(4); M[:3, 3] = (x, y, z); return M


def rotz(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4)
    M[0, 0] = c; M[0, 1] = -s; M[1, 0] = s; M[1, 1] = c; return M


def rotx(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4)
    M[1, 1] = c; M[1, 2] = -s; M[2, 1] = s; M[2, 2] = c; return M


def roty(a):
    c, s = math.cos(a), math.sin(a); M = np.eye(4)
    M[0, 0] = c; M[0, 2] = s; M[2, 0] = -s; M[2, 2] = c; return M


def scl(x, y=None, z=None):
    M = np.eye(4); y = x if y is None else y; z = x if z is None else z
    M[0, 0] = x; M[1, 1] = y; M[2, 2] = z; return M


def grid_faces(nu, nv, wrap=False):
    i = np.arange(nu if wrap else nu - 1); j = np.arange(nv - 1)
    I, J = np.meshgrid(i, j, indexing='ij'); I = I.ravel(); J = J.ravel(); K = (I + 1) % nu
    return np.stack([I * nv + J, K * nv + J, K * nv + J + 1, I * nv + J + 1], 1)


def box_uv(V, F):
    p = V[F]; k = F.shape[1]
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3 if k > 3 else 1] - p[:, 1 if k > 3 else 0])
    ax = np.argmax(np.abs(n), axis=1)
    uv = np.empty((len(F), k, 2))
    for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
        s = ax == a
        uv[s, :, 0] = p[s][:, :, i]; uv[s, :, 1] = p[s][:, :, j]
    return uv


class Surf:
    """Vectorised P(u,v). lu/lv = BU per unit parameter (for UVs and splitting)."""
    def __init__(s, f, lu=1.0, lv=1.0, flip=1, vmax=1.0, eu=1e-3, ev=1e-3):
        s.f, s.lu, s.lv, s.flip, s.vmax, s.eu, s.ev = f, lu, lv, flip, vmax, eu, ev

    def P(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); return s.f(u, v)

    def frame(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        du = s.f(u + s.eu, v) - s.f(u - s.eu, v); dv = s.f(u, v + s.ev) - s.f(u, v - s.ev)
        tu = unit(du); n = unit(np.cross(du, dv)) * s.flip
        return tu, np.cross(n, tu), n

    def N(s, u, v):
        return s.frame(u, v)[2]


def cone(r0, z0, r1, z1, cx=0.0, cy=0.0):
    """Surface of revolution of one straight profile segment. u = angle, v = length along it."""
    l = math.hypot(r1 - r0, z1 - z0)

    def f(u, v):
        t = v / l; r = r0 + (r1 - r0) * t
        return np.stack([cx + r * np.cos(u), cy + r * np.sin(u), z0 + (z1 - z0) * t], -1)
    return Surf(f, lu=max(0.5 * (r0 + r1), 1e-3), vmax=l)


def plane(o, ex, ey):
    o, ex, ey = (np.asarray(a, float) for a in (o, ex, ey))
    return Surf(lambda u, v: o + u[..., None] * ex + v[..., None] * ey)


def offset(sf, d):
    return Surf(lambda u, v: sf.f(u, v) + sf.N(u, v) * d, sf.lu, sf.lv, sf.flip, sf.vmax, sf.eu, sf.ev)


def curve_interp(xs, ys):
    """Monotone-ish smooth interpolation (cubic Hermite with finite-difference tangents)."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    m = np.gradient(ys, xs)
    d = np.diff(ys) / np.diff(xs)
    for i in range(len(d)):
        if d[i] == 0:
            m[i] = m[i + 1] = 0

    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
        return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i]
                + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1])
    return f


def split(rng, u0, u1, v0, v1, lu, lv, su, sv, stop=0.35):
    """Recursive random rectangle subdivision; su/sv = target panel size in BU."""
    out = []; st = [(u0, u1, v0, v1)]
    C = (0.5, 0.5, 0.5, 0.36, 0.64)
    while st:
        a, b, c, d = st.pop(); ru = (b - a) * lu / su; rv = (d - c) * lv / sv; m = max(ru, rv)
        if m <= 1.0 or (m < 1.7 and rng.random() < stop):
            out.append((a, b, c, d)); continue
        t = C[rng.integers(5)]
        if ru >= rv:
            x = a + (b - a) * t; st += [(a, x, c, d), (x, b, c, d)]
        else:
            x = c + (d - c) * t; st += [(a, b, c, x), (a, b, x, d)]
    return np.array(out)


def rows(u0, u1, v0, v1, nu, nv):
    U = np.linspace(u0, u1, nu + 1); V = np.linspace(v0, v1, nv + 1)
    return np.array([(U[i], U[i + 1], V[j], V[j + 1]) for i in range(nu) for j in range(nv)])


class MB:
    def __init__(s, seed=1):
        s.V = []; s.nv = 0; s.L = []; s.K = []; s.MI = []; s.UV = []; s.RN = []
        s.mats = []; s.rng = np.random.default_rng(seed); s.M = None; s.stack = []

    def push(s, M):
        s.stack.append(s.M); s.M = M if s.M is None else s.M @ M

    def pop(s):
        s.M = s.stack.pop()

    def mi(s, name):
        if name not in s.mats:
            s.mats.append(name)
        return s.mats.index(name)

    def add(s, V, F, mat, uv=None, rnd=None):
        F = np.asarray(F, np.int64)
        if F.size == 0:
            return
        V = np.asarray(V, float).reshape(-1, 3); m, k = F.shape
        uv = box_uv(V, F) if uv is None else np.asarray(uv, float).reshape(m, k, 2)
        if s.M is not None:
            V = V @ s.M[:3, :3].T + s.M[:3, 3]
            if np.linalg.det(s.M[:3, :3]) < 0:
                F = F[:, ::-1]; uv = uv[:, ::-1]
        s.V.append(V.astype(np.float32)); s.L.append((F + s.nv).ravel().astype(np.int32)); s.nv += len(V)
        s.K.append(np.full(m, k, np.int32))
        s.MI.append(np.full(m, s.mi(mat), np.int32) if isinstance(mat, str) else np.asarray(mat, np.int32))
        s.UV.append(uv.reshape(-1, 2).astype(np.float32))
        r = s.rng.random(m) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (m,))
        s.RN.append(r.astype(np.float32))

    # ---- primitives -------------------------------------------------------
    def boxes(s, C, S, mat, R=None, ch=0.0, rnd=None, bottom=True, taper=1.0):
        C = np.atleast_2d(np.asarray(C, float)); n = len(C)
        if n == 0:
            return
        S = np.broadcast_to(np.asarray(S, float), (n, 3)).copy(); H = S / 2
        sx = np.array([-1, 1, 1, -1.]); sy = np.array([-1, -1, 1, 1.])
        lv = [(-1, 0.0, 1.0)]
        if ch > 0:
            lv += [(1, ch, 1.0), (1, 0.0, taper)]
        else:
            lv += [(1, 0.0, taper)]
        P = []
        for i, (sz, dz, tp) in enumerate(lv):
            c = np.minimum(ch, 0.45 * np.minimum(S[:, 0], S[:, 1])) if (ch > 0 and i == 2) else np.zeros(n)
            dzz = np.minimum(dz, 0.45 * S[:, 2])
            x = sx * (H[:, 0:1] * tp - c[:, None]); y = sy * (H[:, 1:2] * tp - c[:, None])
            z = np.repeat((sz * H[:, 2] - (dzz if i == 1 else 0))[:, None], 4, 1)
            P.append(np.stack([x, y, z], -1))
        P = np.concatenate(P, 1); m = P.shape[1]
        if R is not None:
            R = np.broadcast_to(np.asarray(R, float), (n, 3, 3)); W = np.einsum('nij,nkj->nki', R, P)
        else:
            W = P
        W = W + C[:, None]
        F = []
        for l in range(len(lv) - 1):
            a = 4 * l
            F += [(a + i, a + (i + 1) % 4, a + 4 + (i + 1) % 4, a + 4 + i) for i in range(4)]
        a = 4 * (len(lv) - 1); F.append((a, a + 1, a + 2, a + 3))
        if bottom:
            F.append((3, 2, 1, 0))
        F = np.array(F); nf = len(F)
        uv = box_uv(P.reshape(-1, 3), (F[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 4))
        uv = uv + s.rng.random((n, 1, 2)).repeat(nf, 1).reshape(-1, 1, 2) * 40
        rn = s.rng.random(n) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (n,))
        s.add(W.reshape(-1, 3), (F[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 4), mat, uv, np.repeat(rn, nf))

    def cyls(s, A, B, r, mat, r2=None, seg=6, caps=True, rnd=None):
        A = np.atleast_2d(np.asarray(A, float)); B = np.atleast_2d(np.asarray(B, float)); n = len(A)
        if n == 0:
            return
        A, B = np.broadcast_arrays(A, B); n = len(A)
        r = np.broadcast_to(np.asarray(r, float), (n,)); r2 = r if r2 is None else np.broadcast_to(np.asarray(r2, float), (n,))
        d = B - A; L = np.linalg.norm(d, axis=1); d = unit(d)
        h = np.where(np.abs(d[:, 2:3]) < 0.9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]]))
        x = unit(np.cross(h, d)); y = np.cross(d, x)
        a = np.arange(seg) / seg * TAU + TAU / (2 * seg)
        ring = np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]
        V = np.concatenate([A[:, None] + ring * r[:, None, None], B[:, None] + ring * r2[:, None, None]], 1)
        i = np.arange(seg); j = (i + 1) % seg
        F = np.stack([i, j, seg + j, seg + i], 1); off = (np.arange(n) * 2 * seg)[:, None, None]
        rn = s.rng.random(n) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (n,))
        uu = np.stack([i, i + 1, i + 1, i], 1) / seg * TAU; vv = np.tile([0, 0, 1, 1], (seg, 1))
        uv = np.stack([uu[None] * r[:, None, None], vv[None] * L[:, None, None]], -1)
        FF = (F[None] + off).reshape(-1, 4)
        s.add(V.reshape(-1, 3), FF, mat, uv, np.repeat(rn, seg))
        if caps:
            T = (np.arange(seg) + seg)[None, None] + off; Bt = np.arange(seg)[::-1][None, None] + off
            G = np.concatenate([T, Bt], 1).reshape(-1, seg)
            s.add(V.reshape(-1, 3), G, mat, None, np.repeat(rn, 2))

    def tube(s, P, r, mat, seg=8, caps=True, closed=False, rnd=None, up=None, vscale=1.0):
        P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,))
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        if not closed:
            T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
        T = unit(T)
        X = np.empty_like(P)
        h = np.asarray(up, float) if up is not None else (np.array([0, 0, 1.]) if abs(T[0, 2]) < 0.9 else np.array([1., 0, 0]))
        x = unit(np.cross(h, T[0])); X[0] = x
        for i in range(1, n):
            if up is not None:
                x = unit(np.cross(h, T[i]))
            else:
                x = x - T[i] * np.dot(x, T[i]); x = x / max(np.linalg.norm(x), 1e-9)
            X[i] = x
        Y = np.cross(T, X)
        a = np.arange(seg) / seg * TAU
        V = P[:, None] + (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None]) * r[:, None, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        ni = n if closed else n - 1
        I, J = np.meshgrid(np.arange(ni), np.arange(seg), indexing='ij'); I = I.ravel(); J = J.ravel()
        I2 = (I + 1) % n; J2 = (J + 1) % seg
        F = np.stack([I * seg + J, I * seg + J2, I2 * seg + J2, I2 * seg + J], 1)
        rm = float(np.mean(r)); Lx = np.append(L, L[-1] + np.linalg.norm(P[0] - P[-1]))
        uv = np.stack([np.stack([J, J + 1, J + 1, J], 1) / seg * TAU * rm,
                       np.stack([Lx[I], Lx[I], Lx[I + 1], Lx[I + 1]], 1) * vscale], -1)
        rn = s.rng.random() if rnd is None else rnd
        s.add(V.reshape(-1, 3), F, mat, uv, rn)
        if caps and not closed:
            s.add(V[0], np.arange(seg)[::-1][None], mat, None, rn)
            s.add(V[-1], np.arange(seg)[None], mat, None, rn)

    def grid(s, X, mat, wrap=False, uv=None, rnd=None, flip=False):
        """X: (nu,nv,3)."""
        nu, nv = X.shape[:2]; F = grid_faces(nu, nv, wrap)
        if uv is None:
            du = np.linalg.norm(np.diff(np.concatenate([X, X[:1]]) if wrap else X, axis=0), axis=2).mean(1)
            dv = np.linalg.norm(np.diff(X, axis=1), axis=2).mean(0)
            U = np.concatenate([[0], np.cumsum(du)]); W = np.concatenate([[0], np.cumsum(dv)])
            I = F[:, 0] // nv; J = F[:, 0] % nv
            uvf = np.stack([np.stack([U[I], U[I + 1], U[I + 1], U[I]], 1), np.stack([W[J], W[J], W[J + 1], W[J + 1]], 1)], -1)
        else:
            uvf = uv.reshape(-1, 2)[F]
        if flip:
            F = F[:, ::-1]; uvf = uvf[:, ::-1]
        s.add(X.reshape(-1, 3), F, mat, uvf, s.rng.random() if rnd is None else rnd)

    def lathe(s, prof, mat, seg=96, a0=0.0, a1=TAU, rnd=None):
        """prof: [(r,z)...] traversed bottom->out->up->in. mat: str or list per segment. Each segment is separate (hard corners)."""
        full = abs((a1 - a0) - TAU) < 1e-6
        a = np.linspace(a0, a1, seg + 1)
        for i in range(len(prof) - 1):
            m = mat if isinstance(mat, str) else mat[i]
            if m is None:
                continue
            sf = cone(*prof[i], *prof[i + 1]); U, V = np.meshgrid(a, [0, sf.vmax], indexing='ij')
            X = sf.P(U, V); uv = np.stack([U * sf.lu, V], -1)
            s.grid(X, m, False, uv, rnd)

    def revolve(s, prof, mat, seg=64, a0=0.0, a1=TAU, rnd=None, c=(0, 0, 0)):
        """Smooth surface of revolution through all profile points (shared rings)."""
        prof = np.asarray(prof, float); a = np.linspace(a0, a1, seg + 1)
        L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
        X = np.stack([prof[None, :, 0] * np.cos(a)[:, None], prof[None, :, 0] * np.sin(a)[:, None],
                      np.broadcast_to(prof[None, :, 1], (seg + 1, len(prof)))], -1) + np.asarray(c, float)
        rm = max(prof[:, 0].max(), 1e-3)
        uv = np.stack([np.repeat((a * rm)[:, None], len(prof), 1), np.repeat(L[None], seg + 1, 0)], -1)
        s.grid(X, mat, False, uv, rnd)

    def sphere(s, c, r, mat, seg=24, rings=12, rnd=None):
        t = np.linspace(-math.pi / 2, math.pi / 2, rings + 1)
        s.revolve(np.stack([np.cos(t) * r, np.sin(t) * r], 1), mat, seg, rnd=rnd, c=c)

    def torus(s, R, r, mat, seg=96, sub=8, z=0.0, a0=0.0, a1=TAU, rnd=None):
        n = seg if abs(a1 - a0 - TAU) < 1e-6 else seg + 1
        a = np.linspace(a0, a1, seg + 1)[:n]
        P = np.stack([R * np.cos(a), R * np.sin(a), np.full(n, z)], 1)
        s.tube(P, r, mat, sub, caps=n > seg, closed=n == seg, rnd=rnd, up=(0, 0, 1))

    def sweep(s, prof, P, mat, up=(0, 0, 1), closed_prof=True, closed_path=False, caps=True, rnd=None):
        """Sweep 2D profile (x = right, y = up) along path P with a fixed up vector. mat may be a list per profile edge."""
        P = np.asarray(P, float); prof = np.asarray(prof, float); n = len(P); m = len(prof)
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        if not closed_path:
            T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
        T = unit(T); U = np.broadcast_to(np.asarray(up, float), P.shape)
        X = unit(np.cross(T, U)); Y = np.cross(X, T)
        V = P[:, None] + prof[None, :, 0:1] * X[:, None] + prof[None, :, 1:2] * Y[:, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([prof, prof[:1]]), axis=0), axis=1))])
        ne = m if closed_prof else m - 1; ni = n if closed_path else n - 1
        Lx = np.append(L, L[-1] + np.linalg.norm(P[0] - P[-1]))
        rn = s.rng.random() if rnd is None else rnd
        I = np.arange(ni); I2 = (I + 1) % n
        for e in range(ne):
            mm = mat if isinstance(mat, str) else mat[e]
            if mm is None:
                continue
            j, k = e, (e + 1) % m
            F = np.stack([I * m + j, I * m + k, I2 * m + k, I2 * m + j], 1)[:, ::-1]
            uv = np.stack([np.stack([Lx[I + 1], Lx[I + 1], Lx[I], Lx[I]], 1),
                           np.tile([q[j], q[e + 1], q[e + 1], q[j]], (ni, 1))], -1)
            s.add(V.reshape(-1, 3), F, mm, uv, rn)
        if caps and closed_prof and not closed_path:
            c = mat if isinstance(mat, str) else next(x for x in mat if x)
            s.add(V[0], np.arange(m)[None], c, None, rn); s.add(V[-1], np.arange(m)[::-1][None], c, None, rn)

    # ---- parametric-surface dressing ---------------------------------------
    def patch(s, sf, u0, u1, v0, v1, mat, nu=1, nv=1, off=0.0, rnd=None):
        U, V = np.meshgrid(np.linspace(u0, u1, nu + 1), np.linspace(v0, v1, nv + 1), indexing='ij')
        X = sf.P(U, V)
        if off:
            X = X + sf.N(U, V) * off
        s.grid(X, mat, False, np.stack([U * sf.lu, V * sf.lv], -1), rnd, flip=sf.flip < 0)

    def patches(s, sf, R, mat, off=0.0, rnd=None):
        """Flat single-quad patches for each rect."""
        R = np.asarray(R, float)
        U = R[:, [0, 1, 1, 0]]; V = R[:, [2, 2, 3, 3]]
        X = sf.P(U, V) + sf.N(U, V) * off
        F = np.arange(len(R) * 4).reshape(-1, 4); uv = np.stack([U * sf.lu, V * sf.lv], -1)
        if sf.flip < 0:
            F = F[:, ::-1]; uv = uv[:, ::-1]
        s.add(X.reshape(-1, 3), F, mat, uv, rnd)

    def plates(s, sf, R, mat, h=(0.05, 0.15), gap=0.03, ch=0.05, maxu=3.0, maxv=1e9, lift=0.0, rnd=None, skirt=0.05):
        R = np.asarray(R, float)
        if len(R) == 0:
            return
        gu, gv, cu, cv = gap / sf.lu, gap / sf.lv, ch / sf.lu, ch / sf.lv
        R = R + np.array([gu, -gu, gv, -gv])
        ok = (R[:, 1] - R[:, 0] > 2.4 * cu) & (R[:, 3] - R[:, 2] > 2.4 * cv)
        R = R[ok]; n = len(R)
        if n == 0:
            return
        H = s.rng.uniform(h[0], h[1], n); rn = s.rng.random(n) if rnd is None else np.broadcast_to(np.asarray(rnd, float), (n,))
        nu = np.maximum(1, np.ceil((R[:, 1] - R[:, 0]) * sf.lu / maxu)).astype(int)
        nv = np.maximum(1, np.ceil((R[:, 3] - R[:, 2]) * sf.lv / maxv)).astype(int)
        for a, b in sorted(set(zip(nu.tolist(), nv.tolist()))):
            q = np.where((nu == a) & (nv == b))[0]; k = len(q); r = R[q]
            uu = np.concatenate([r[:, 0:1], (r[:, 0] + cu)[:, None] + (r[:, 1] - r[:, 0] - 2 * cu)[:, None] * np.linspace(0, 1, a + 1), r[:, 1:2]], 1)
            vv = np.concatenate([r[:, 2:3], (r[:, 2] + cv)[:, None] + (r[:, 3] - r[:, 2] - 2 * cv)[:, None] * np.linspace(0, 1, b + 1), r[:, 3:4]], 1)
            A, B = a + 3, b + 3
            U = np.repeat(uu[:, :, None], B, 2); V = np.repeat(vv[:, None, :], A, 1)
            hh = np.full((k, A, B), -skirt); hh[:, 1:-1, 1:-1] = H[q][:, None, None]
            X = sf.P(U, V) + sf.N(U, V) * (hh + lift)[..., None]
            F = grid_faces(A, B); FF = (F[None] + (np.arange(k) * A * B)[:, None, None]).reshape(-1, 4)
            uv = np.stack([U * sf.lu, V * sf.lv], -1).reshape(-1, 2)[FF]
            if sf.flip < 0:
                FF = FF[:, ::-1]; uv = uv[:, ::-1]
            s.add(X.reshape(-1, 3), FF, mat, uv, np.repeat(rn[q], len(F)))

    def greeble(s, sf, u0, u1, v0, v1, n, mat, size=(0.15, 0.7), h=(0.05, 0.4), ch=0.02, lift=0.0, asp=2.5):
        """Boxes on a jittered grid, aligned to the surface frame."""
        W = (u1 - u0) * sf.lu; H = (v1 - v0) * sf.lv
        if W <= 0 or H <= 0 or n < 1:
            return
        nx = max(1, int(round(math.sqrt(n * W / H)))); ny = max(1, int(round(n / nx)))
        I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij'); m = nx * ny
        u = u0 + (I.ravel() + s.rng.uniform(0.25, 0.75, m)) / nx * (u1 - u0); v = v0 + (J.ravel() + s.rng.uniform(0.25, 0.75, m)) / ny * (v1 - v0)
        a = size[0] + (size[1] - size[0]) * s.rng.random(m)**2; q = s.rng.uniform(1, asp, m); f = s.rng.random(m) < 0.5
        sx = np.where(f, a * q, a); sy = np.where(f, a, a * q)
        sx = np.minimum(sx, 2 * 0.98 * np.minimum(u - u0, u1 - u) * sf.lu); sy = np.minimum(sy, 2 * 0.98 * np.minimum(v - v0, v1 - v) * sf.lv)
        sz = h[0] + (h[1] - h[0]) * s.rng.random(m)**2
        k = (sx > 0.02) & (sy > 0.02); u, v, sx, sy, sz = u[k], v[k], sx[k], sy[k], sz[k]
        if len(u) == 0:
            return
        tu, tv, nn = sf.frame(u, v)
        s.boxes(sf.P(u, v) + nn * (sz / 2 + lift - 0.01)[:, None], np.stack([sx, sy, sz], 1), mat, np.stack([tu, tv, nn], -1), ch=ch, bottom=False)

    def runs(s, sf, u0, u1, v0, v1, n, r, mat, along='u', step=1.0, lift=0.0, seg=6, jog=0.25):
        """Pipe runs that travel along one parameter and jog sideways now and then."""
        rng = s.rng; L = (u1 - u0) * sf.lu if along == 'u' else (v1 - v0) * sf.lv
        for i in range(n):
            k = max(2, int(L / step)); t = np.linspace(0, 1, k + 1)
            w = (i + rng.uniform(0.2, 0.8)) / n; cur = w; ww = [w]
            for _ in range(k):
                if rng.random() < jog:
                    cur = np.clip(cur + rng.uniform(-0.6, 0.6) / n, 0.02, 0.98)
                ww.append(cur)
            ww = np.array(ww)
            tt = np.repeat(t, 2)[1:-1]; wp = np.repeat(ww[1:], 2)
            if along == 'u':
                U = u0 + (u1 - u0) * tt; V = v0 + (v1 - v0) * wp
            else:
                V = v0 + (v1 - v0) * tt; U = u0 + (u1 - u0) * wp
            keep = np.ones(len(U), bool)
            P = sf.P(U, V) + sf.N(U, V) * (r + lift)
            keep[1:] = np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-4
            P = P[keep]
            if len(P) > 1:
                s.tube(P, r, mat, seg)

    def truss(s, rails, rl, rb, mat, seg=6, bseg=5, diag=True, closed=True, mat2=None):
        """rails: (nr, ns, 3) longeron positions at each station."""
        rails = np.asarray(rails, float); nr, ns = rails.shape[:2]; m2 = mat2 or mat
        s.cyls(rails[:, :-1].reshape(-1, 3), rails[:, 1:].reshape(-1, 3), rl, mat, seg=seg, caps=False)
        pairs = [(i, (i + 1) % nr) for i in range(nr if (closed and nr > 2) else nr - 1)]
        A = np.concatenate([rails[i] for i, _ in pairs]); B = np.concatenate([rails[j] for _, j in pairs])
        s.cyls(A, B, rb, m2, seg=bseg, caps=False)
        if diag:
            A, B = [], []
            for q, (i, j) in enumerate(pairs):
                k = np.arange(ns - 1); e = (k + q) % 2 == 0
                A.append(np.where(e[:, None], rails[i][:-1], rails[j][:-1])); B.append(np.where(e[:, None], rails[j][1:], rails[i][1:]))
            s.cyls(np.concatenate(A), np.concatenate(B), rb, m2, seg=bseg, caps=False)

    def text(s, body, size, mat, M, font='bahnschrift.ttf', depth=0.0):
        V, FS = text_polys(body, size, font)
        s.push(M)
        for F in FS:
            s.add(V, F, mat, None, 0.5)
        s.pop()

    def merge(s, o, Ms):
        """Bake copies of another builder with (n,4,4) matrices."""
        Ms = np.asarray(Ms, float).reshape(-1, 4, 4)
        if not o.V or len(Ms) == 0:
            return
        V = np.concatenate(o.V).astype(float); L = np.concatenate(o.L); K = np.concatenate(o.K); UV = np.concatenate(o.UV); RN = np.concatenate(o.RN)
        lut = np.array([s.mi(m) for m in o.mats]); MI = lut[np.concatenate(o.MI)]
        for M in Ms:
            if s.M is not None:
                M = s.M @ M
            s.V.append((V @ M[:3, :3].T + M[:3, 3]).astype(np.float32))
            s.L.append(L + s.nv); s.nv += len(V); s.K.append(K); s.MI.append(MI); s.UV.append(UV); s.RN.append(RN)

    # ---- output ---------------------------------------------------------------
    def mesh(s, name, sharp=33.0):
        from importlib import import_module
        mats = import_module('mats')
        old = bpy.data.meshes.get(name)
        me = bpy.data.meshes.new(name + '_new' if old else name)
        V = np.concatenate(s.V); L = np.concatenate(s.L); K = np.concatenate(s.K)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L)
        me.polygons.add(len(K)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(K)[:-1]]).astype(np.int32))
        me.polygons.foreach_set('material_index', np.concatenate(s.MI))
        me.update(calc_edges=True)
        me.uv_layers.new(name='UVMap').uv.foreach_set('vector', np.concatenate(s.UV).ravel())
        me.attributes.new('rnd', 'FLOAT', 'FACE').data.foreach_set('value', np.concatenate(s.RN))
        me.polygons.foreach_set('use_smooth', np.ones(len(K), bool))
        me.set_sharp_from_angle(angle=math.radians(sharp))
        for m in s.mats:
            me.materials.append(mats.get(m))
        if old:
            old.user_remap(me); bpy.data.meshes.remove(old); me.name = name
        return me


def ico(sub=1):
    t = (1 + 5**0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [tuple(unit(np.array(v, float))) for v in V]
    for _ in range(sub):
        cache = {}; G_ = []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                V.append(tuple(unit((np.array(V[a]) + np.array(V[b])) / 2))); cache[k] = len(V) - 1
            return cache[k]
        for a, b, c in F:
            x, y, z = mid(a, b), mid(b, c), mid(c, a); G_ += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = G_
    return np.array(V), np.array(F)


def blobs(mb, C, R, mat, sub=0, jitter=0.22, squash=1.0, rnd=None):
    """Many irregular low-poly spheres baked into one builder."""
    C = np.atleast_2d(np.asarray(C, float)); n = len(C); V, F = ico(sub); R = np.broadcast_to(np.asarray(R, float), (n,))
    a = mb.rng.uniform(0, TAU, n); c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    P = V[None] * (1 + mb.rng.uniform(-jitter, jitter, (n, len(V), 1)))
    P = np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c, P[..., 2] * squash], -1) * R[:, None, None] + C[:, None]
    rn = mb.rng.random(n) if rnd is None else rnd
    mb.add(P.reshape(-1, 3), (F[None] + (np.arange(n) * len(V))[:, None, None]).reshape(-1, 3), mat, None, np.repeat(rn, len(F)))


def ringline(mb, r, w, z, mat, a0=0.0, a1=TAU, seg=128):
    mb.lathe([(r + w / 2, z), (r - w / 2, z)], mat, seg, a0, a1)


def arc_text(mb, body, r, ang, size, z, mat, font='bahnschrift.ttf', inward=True, track=1.0):
    """Letters along an arc centred on ang; inward=True puts letter tops towards the axis."""
    adv = [size * (0.42 if ch == ' ' else 0.98 if ord(ch) > 0x2E80 else 0.62) * track for ch in body]; tot = sum(adv); x = -tot / 2
    for ch, w in zip(body, adv):
        t = (x + w / 2) / r; a = ang + t if inward else ang - t; x += w
        if ch == ' ':
            continue
        M = np.eye(4); c, s = math.cos(a), math.sin(a)
        M[:3, 0] = (-s, c, 0) if inward else (s, -c, 0); M[:3, 1] = (-c, -s, 0) if inward else (c, s, 0); M[:3, 3] = (r * c, r * s, z)
        mb.text(ch, size, mat, M, font)


_TXT = {}


def text_polys(body, size, font):
    key = (body, size, font)
    if key in _TXT:
        return _TXT[key]
    cu = bpy.data.curves.new('_txt', 'FONT'); cu.body = body; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 3
    f = bpy.data.fonts.load('C:\\Windows\\Fonts\\' + font, check_existing=True); cu.font = f
    ob = bpy.data.objects.new('_txt', cu); bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float)
    by = {}
    for p in me.polygons:
        by.setdefault(p.loop_total, []).append(tuple(p.vertices))
    ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    _TXT[key] = (V, [np.array(x) for x in by.values()]); return _TXT[key]


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c


def obj(name, data, c, M=None, parent=None):
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, data); c.objects.link(o)
    elif o.data is not data:
        o.data = data
    if parent is not None:
        o.parent = parent
    if M is not None:
        from mathutils import Matrix
        o.matrix_local = Matrix(np.asarray(M).tolist())
    return o


def clear(prefix):
    """Remove objects whose name starts with prefix, and their now-unused meshes."""
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix)]:
        bpy.data.objects.remove(o)
    for coll_ in (bpy.data.meshes, bpy.data.curves, bpy.data.lights):
        for d in [d for d in coll_ if d.users == 0]:
            coll_.remove(d)


def tris(me):
    n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', n); return int((n - 2).sum())
