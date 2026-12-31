import numpy as np, math
from core import *


# ---------------------------------------------------------------- geometry: (verts, faces)
def lathe(prof, seg=16, cap=True):
    v = []
    f = []
    for r, z in prof:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            v.append((r * math.cos(a), r * math.sin(a), z))
    n = len(prof)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    if cap:
        if prof[0][0] > 1e-5:
            f.append(tuple(range(seg))[::-1])
        if prof[-1][0] > 1e-5:
            f.append(tuple((n - 1) * seg + k for k in range(seg)))
    return np.array(v, float), f


def ball(r=1, ry_=None, rz_=None, seg=14, rings=9, zmin=-1, zmax=1):
    ry_ = r if ry_ is None else ry_
    rz_ = r if rz_ is None else rz_
    a0, a1 = math.asin(max(-1, zmin)), math.asin(min(1, zmax))
    p = [(max(1e-4, math.cos(a0 + (a1 - a0) * i / rings)), math.sin(a0 + (a1 - a0) * i / rings)) for i in range(rings + 1)]
    v, f = lathe(p, seg)
    return v * np.array([r, ry_, rz_]), f


def tube(pts, rad, seg=8, cap=True):
    pts = np.array(pts, float)
    n = len(pts)
    rad = [rad] * n if np.isscalar(rad) else list(rad)
    v = []
    f = []
    t0 = pts[1] - pts[0]
    up = np.array([0, 0, 1.0]) if abs(t0[2]) < 0.9 * np.linalg.norm(t0) else np.array([1.0, 0, 0])
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t = t / (np.linalg.norm(t) + 1e-9)
        a = np.cross(t, up)
        a /= np.linalg.norm(a) + 1e-9
        b = np.cross(a, t)
        up = b
        for k in range(seg):
            q = 2 * math.pi * k / seg
            v.append(pts[i] + rad[i] * (math.cos(q) * a + math.sin(q) * b))
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            f.append((i * seg + k, i * seg + k2, (i + 1) * seg + k2, (i + 1) * seg + k))
    if cap:
        f.append(tuple(range(seg))[::-1])
        f.append(tuple((n - 1) * seg + k for k in range(seg)))
    return np.array(v), f


def limb(a, b, r1, r2, seg=10):
    a = np.array(a, float)
    b = np.array(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d = d / L
    return tube(
        [a - d * r1 * 0.75, a - d * r1 * 0.35, a, b, b + d * r2 * 0.35, b + d * r2 * 0.75], [r1 * 0.45, r1 * 0.85, r1, r2, r2 * 0.85, r2 * 0.45], seg
    )


def box(sx, sy, sz, bev=0.0):
    x, y, z = sx / 2, sy / 2, sz / 2
    b = min(bev, x * 0.9, y * 0.9, z * 0.9)
    if b <= 0:
        v = np.array([(i, j, k) for k in (-z, z) for j in (-y, y) for i in (-x, x)], float)
        return v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    v = []
    f = []
    for zz, q in ((-z, b), (-z + b, 0), (z - b, 0), (z, b)):
        X, Y = x - q, y - q
        v += [(-X + b, -Y, zz), (X - b, -Y, zz), (X, -Y + b, zz), (X, Y - b, zz), (X - b, Y, zz), (-X + b, Y, zz), (-X, Y - b, zz), (-X, -Y + b, zz)]
    for i in range(3):
        for k in range(8):
            k2 = (k + 1) % 8
            f.append((i * 8 + k, i * 8 + k2, i * 8 + 8 + k2, i * 8 + 8 + k))
    f.append(tuple(range(8))[::-1])
    f.append(tuple(24 + k for k in range(8)))
    return np.array(v, float), f


def prism(poly, h, z0=0):  # polygon in xy extruded in z
    n = len(poly)
    v = [(x, y, z0) for x, y in poly] + [(x, y, z0 + h) for x, y in poly]
    return np.array(v, float), [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)]


def torus(R, r, seg=18, s2=8, a0=0, a1=360):
    full = abs(a1 - a0) >= 360
    n = seg + (0 if full else 1)
    pts = [(R * math.cos(R_(a0 + (a1 - a0) * k / seg)), R * math.sin(R_(a0 + (a1 - a0) * k / seg)), 0) for k in range(n)]
    v = []
    f = []
    for k, (x, y, _) in enumerate(pts):
        a = math.atan2(y, x)
        for j in range(s2):
            q = 2 * math.pi * j / s2
            v.append(((R + r * math.cos(q)) * math.cos(a), (R + r * math.cos(q)) * math.sin(a), r * math.sin(q)))
    for k in range(n if full else n - 1):
        for j in range(s2):
            f.append((k * s2 + j, ((k + 1) % n) * s2 + j, ((k + 1) % n) * s2 + (j + 1) % s2, k * s2 + (j + 1) % s2))
    return np.array(v), f


def move(g, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    v, f = g
    sc = (sc,) * 3 if np.isscalar(sc) else sc
    v = (np.asarray(v) * np.array(sc, float)) @ eul(rot).T + np.array(loc, float)
    if sc[0] * sc[1] * sc[2] < 0:
        f = [t[::-1] for t in f]
    return v, f


def join(*gs):
    v = []
    f = []
    n = 0
    for a, b in gs:
        v.append(np.asarray(a))
        f += [tuple(i + n for i in t) for t in b]
        n += len(a)
    return np.concatenate(v), f
