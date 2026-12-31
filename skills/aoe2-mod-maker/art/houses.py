"""Buildings: laid stone, timber, shingles, thatch, domes, doors, windows, banners, ivy, paving, props. b=House('name') then b.box(...), b.cone(...), b.door(...)...
One tile is 1.0, z is up, and the camera looks from the corner (-x,-y): only the walls called 'R' (towards -y) and 'L' (towards -x) and round towers near angle -135 are seen, so put the detail there.
blk=(x,y,half width,half depth) names a wall for door, window, banner, ivy; for a round tower face is an angle and blk=(x,y,radius,radius)."""

from core import *
from geo import *

EM = '#1f9a55'
EMD = '#0f5b36'
GOLD = '#e9b83c'
CREAM = '#f1ead6'
SKIN = '#e8b48c'
COPPER = '#c8743a'
TIN = '#b9c4cc'
STRAW = '#e6c25a'
WOOD = '#8a5a30'
WOODD = '#5a3a20'
IRON = '#565d66'
STEEL = '#c5ced6'
ROCK = '#8f867a'
ROCKD = '#5f574e'
ORE = '#ff9c33'
NSKIN = '#a08c78'
BROWN = '#6b4428'
WHITE = '#f3f1ea'
BLU = '#3f7fd6'
YEL = '#f0c62f'
RED = '#d2323c'
PUR = '#8a4fc0'
from scipy.spatial import ConvexHull

GM = Mats()
F = -135
HEX = lambda h: np.array([int(h.lstrip('#')[i : i + 2], 16) / 255 for i in (0, 2, 4)])


def dark(h, k=0.62):
    return tuple(HEX(h) * k)


def M(col, noise=0.1, scale=38.0, tex=None, col2=None, metal=0.0, rough=0.7, emit=0.0, spec=0.3, alpha=1.0, pc=0, **k):
    kw = dict(
        noise=min(0.34, noise * 0.75),
        freq=max(2.2, min(14, scale * 0.30)),
        rough=rough,
        spec=spec,
        metal=1.0 if metal > 0.4 else 0.0,
        emit=min(1.6, emit * 0.45) if emit > 1 else emit * 0.5,
        rim=0.5,
    )
    if metal > 0.4:
        kw.update(rough=max(0.18, rough * 0.9), spec=1.0)
    if tex:
        kd, ts = tex[0], float(tex[1])
        c2 = col2
        if kd == 'brick':
            kw.update(pat='brick', scale=ts * 4.0, col2=c2, bump=0.5)
        elif kd == 'voro':
            kw.update(pat='cracks', scale=ts * 1.05, col2=c2, bump=0.35)
        elif kd == 'spot':
            kw.update(pat='spots', scale=ts * 0.9, q=0.24, col2=c2)
        elif kd == 'stripe':
            d = tex[3] if len(tex) > 3 else 'Z'
            kw.update(
                pat='boards' if d == 'Z' and ts < 8 else 'bands' if d == 'Z' else 'planks', scale=ts * (3.2 if ts < 8 else 2.2), col2=c2, bump=0.4
            )
    return GM(col, **kw)


def PC(v=0.72, **k):
    return GM.pc(min(0.62, max(0.40, v * 0.76)), noise=0.05)


def gold():
    return GM.metal(GOLD, rough=0.24)


def steel():
    return GM.metal(STEEL, rough=0.28)


def iron():
    return GM.metal(IRON, rough=0.42)


def glow(c, e=4.0):
    return GM(c, emit=0.42 + 0.09 * min(e, 5), noise=0.04)


def rz_(a):
    return rz(a)


def rnd(n, seed):
    return np.random.RandomState(seed).uniform(0, 1, n)


def archp(w, h, n=9, flat=False, point=0.0):
    if flat:
        return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    r = w / 2
    b = max(0, h - r * (1 + point))
    return [(-r, 0), (r, 0)] + [(r * math.cos(a), b + r * (1 + point) * math.sin(a) ** (1 if not point else 0.8)) for a in np.linspace(0, math.pi, n)]


def slab(poly, d):
    return move(prism(poly, d), rot=(90, 0, 0))


def hull(P):
    h = ConvexHull(P)
    T = h.simplices.copy()
    c = P.mean(0)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    bad = ((P[T].mean(1) - c) * n).sum(1) < 0
    T[bad] = T[bad][:, ::-1]
    return P, T


def boulder(r, seed, sc=(1, 1, 0.8), n=16):
    g = np.random.RandomState(abs(int(seed)) % 99999)
    d = g.normal(0, 1, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return hull(d * r * g.uniform(0.82, 1.08, (n, 1)) * np.array(sc))


def rocky(r=1, seed=0, amp=0.25, fr=1.6, seg=26, rings=16, zmin=-0.15, sc=(1, 1, 1), ter=0):
    """a crag: ridged noise with chiselled ledges instead of a smooth mound"""
    n, m = 52, 30
    a0 = math.asin(max(-1, zmin))
    ph = np.linspace(a0, math.pi / 2 - 0.02, m)[:, None]
    th = np.arange(n) / n * 2 * math.pi
    D_ = np.stack([np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th), np.sin(ph) * np.ones(n)], -1).reshape(-1, 3)
    q = D_ * fr
    k = 1 + amp * (
        nz(q, 1.0, seed * 3.7) * 0.9 + 0.55 * crease(nz(q, 1.7, seed * 1.3) * 1.6 + D_[:, 2] * 1.1, 0.7) * 0.6 + 0.35 * nz(q, 3.4, seed + 9.0)
    )
    v = D_ * k[:, None] * r * np.array(sc, float)
    if ter:
        z = v[:, 2]
        st_ = r * sc[2] / ter
        f_ = z / st_
        v[:, 2] = (np.floor(f_) + sst(0.35, 0.75, f_ - np.floor(f_))) * st_ * 0.72 + z * 0.28
    T = quads_(m, n)
    T = np.concatenate([T, np.array([((m - 1) * n + i, (m - 1) * n + (i + 1) % n, m * n) for i in range(n)])])
    return np.concatenate([v, [[v[-n:, 0].mean(), v[-n:, 1].mean(), v[-n:, 2].max()]]]), T


def quads_(n, m, wrap=True):
    i = np.arange(n - 1)[:, None]
    j = np.arange(m if wrap else m - 1)[None]
    k = (j + 1) % m
    a, b, c, d = [np.broadcast_to(x, (n - 1, j.shape[1])).reshape(-1) for x in (i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j)]
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def leaves(R, n, sz, seed, up=0.3):
    g = np.random.default_rng(seed)
    V = []
    T = []
    ti = []
    for i in range(n):
        d = g.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        d[2] = abs(d[2]) * 0.9
        p = d * np.array(R) * g.uniform(0.72, 1.06)
        t1 = unit(np.cross(d, g.normal(0, 1, 3)))
        t2 = np.cross(d, t1)
        dn = unit(d * 0.5 + t1 * 0.8 + np.array([0, 0, -up]))
        s = sz * g.uniform(0.75, 1.3)
        o = len(V)
        V += [p, p + dn * s * 0.55 + t2 * s * 0.42, p + dn * s * 1.25, p + dn * s * 0.55 - t2 * s * 0.42, p + dn * s * 0.55 + d * s * 0.2]
        T += [(o, o + 1, o + 4), (o + 1, o + 2, o + 4), (o + 2, o + 3, o + 4), (o + 3, o, o + 4)]
        ti += [0.62 + 0.62 * max(0, d[2]) + g.uniform(-0.1, 0.1)] * 5
    return np.array(V), np.array(T), np.array(ti)


class RigShim:
    """lets the old layouts add parts and joints to the new figure"""

    def __init__(s, f):
        s.f = f
        s.geo = {}

    def add(s, j, g, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1), flat=False):
        s.f.add(j, g, m, loc, rot, sc if not np.isscalar(sc) else float(sc), hard=18 if flat else 34)
        return s

    def joint(s, n, parent, off):
        s.f.joint(n, parent, off)
        return s


class _House:
    def __init__(s, n):
        s.f = Fig(human_=False)
        s.f.M = GM
        s.f.p = dict(head=1.0)
        s.r = RigShim(s.f)
        s.n = n
        s.an = {}
        s.k = 0

    def rs(s):
        s.k += 1
        return np.random.RandomState(hash((s.n, s.k)) % 99991 if 0 else (sum(map(ord, str(s.n))) * 131 + s.k * 17) % 99991)

    def add(s, g, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1), flat=False, j='root', tint=None):
        s.f.add(j, g, m, loc, rot, sc, hard=18 if flat else 34, tint=tint)
        return s

    def joint(s, n, loc):
        s.f.joint(n, 'root', loc)
        return n

    def pat(s, m):
        return int(GM[m][8])

    # ---- volumes
    def box(s, m, x, y, z, sx, sy, sz, rz=0, bev=0.012, j='root', **k):
        big = min(sx, sy) > 0.42 and sz > 0.26
        loc = (x, y, z)
        rt = (0, 0, rz)
        if not big:
            return s.add(box(sx, sy, sz, min(bev, 0.006 if min(sx, sy, sz) < 0.08 else 0.012)), m, (x, y, z + sz / 2), rt, flat=True, j=j)
        g = s.rs()
        nx, ny, nz_ = max(3, int(sx / 0.22)), max(3, int(sy / 0.22)), max(3, int(sz / 0.22))
        b = 0.030
        a, c = sx / 2, sy / 2
        ring = (
            [(-a + b, -c)]
            + [(-a + b + (sx - 2 * b) * i / nx, -c) for i in range(1, nx)]
            + [(a - b, -c), (a, -c + b)]
            + [(a, -c + b + (sy - 2 * b) * i / ny) for i in range(1, ny)]
            + [(a, c - b), (a - b, c)]
            + [(a - b - (sx - 2 * b) * i / nx, c) for i in range(1, nx)]
            + [(-a + b, c), (-a, c - b)]
            + [(-a, c - b - (sy - 2 * b) * i / ny) for i in range(1, ny)]
            + [(-a, -c + b)]
        )
        ring = np.array(ring)
        n = len(ring)
        V = []
        for i in range(nz_ + 1):
            u = i / nz_
            k_ = 1.022 - 0.034 * u
            V.append(np.c_[ring * k_ * (1 + 0.0035 * g.uniform(-1, 1, (n, 1))), np.full(n, sz * u)])
        V = np.concatenate(V)
        T = quads_(nz_ + 1, n)
        top = (nz_) * n
        T = np.concatenate([T, np.array([(top, top + i, top + i + 1) for i in range(1, n - 1)])])
        s.add((V, T), m, loc, rt, flat=True, j=j)
        p = s.pat(m)
        c1 = HEX_of(m)
        stone = p in (11, 4)
        if stone:  # corner blocks laid long and short, a plinth and a string course
            lt = GM(tuple(np.clip(c1 * 1.16 + 0.02, 0, 1)), noise=0.16, freq=6, rough=0.8)
            nq = max(3, int(sz / 0.115))
            h = sz / nq
            for ix in (-1, 1):
                for iy in (-1, 1):
                    for i in range(nq):
                        L = (0.17, 0.10) if i % 2 else (0.10, 0.17)
                        k_ = 1.022 - 0.034 * (i + 0.5) / nq
                        q = box(L[0], L[1], h * 0.90, 0.010)
                        s.add(
                            q,
                            lt,
                            tuple(
                                np.array(loc)
                                + rz_(rz) @ np.array([ix * (a * k_ - L[0] / 2 + 0.013), iy * (c * k_ - L[1] / 2 + 0.013), h * (i + 0.5)])
                            ),
                            rt,
                            flat=True,
                            j=j,
                            tint=lambda v, t=g.uniform(0.82, 1.12): np.full(len(v), t),
                        )
            s.add(
                box(sx * 1.045 + 0.02, sy * 1.045 + 0.02, min(0.09, sz * 0.14), 0.016),
                GM(tuple(c1 * 0.80), noise=0.2, freq=6, rough=0.85),
                (x, y, z + min(0.09, sz * 0.14) / 2),
                rt,
                flat=True,
                j=j,
            )
        return s

    def cyl(s, m, x, y, z, r, h, r2=None, seg=24, j='root', **k):
        return s.lathe(
            m,
            x,
            y,
            z,
            [(r * (1.03 if r2 is None and h > 0.4 else 1.0), 0), ((r * 0.965 if h > 0.4 else r) if r2 is None else r2, h)],
            seg,
            j=j,
            wall=h > 0.3 and r > 0.16,
        )

    def lathe(s, m, x, y, z, prof, seg=24, j='root', wall=False, **k):
        R = max(p[0] for p in prof)
        H_ = max(p[1] for p in prof) - min(p[1] for p in prof)
        n = min(seg, 16 if R > 0.5 else 13 if R > 0.2 else 10)
        if s.pat(m) in (11, 13) and R > 0.12:
            row = list(GM[m])
            row[10] = R
            GM_ = tuple(row)
            m = GM.index(GM_) if GM_ in GM else (GM.append(GM_) or len(GM) - 1)
        if wall:  # subdivide tall faces so stone courses and light follow the shape
            p2 = [prof[0]]
            for a, b in zip(prof, prof[1:]):
                k_ = max(1, int(abs(b[1] - a[1]) / 0.3))
                p2 += [(a[0] + (b[0] - a[0]) * i / k_, a[1] + (b[1] - a[1]) * i / k_) for i in range(1, k_ + 1)]
            prof = p2
        s.f.add(j, lathe(prof, n), m, (x, y, z), (0, 0, s.k * 7 % 30), hard=22)
        return s

    def ring(s, m, x, y, z, R, r=0.03, h=1.0, j='root', **k):
        n = 16 if R > 0.5 else 13 if R > 0.2 else 10
        w = r * 0.92
        hh = r * h * 0.92
        return s.add(
            lathe([(R - w, -hh), (R + w * 0.75, -hh), (R + w, -hh * 0.4), (R + w, hh * 0.55), (R + w * 0.6, hh), (R - w, hh)], n),
            m,
            (x, y, z),
            flat=True,
            j=j,
        )

    def dome(s, m, x, y, z, r, h=None, onion=0, seg=28, ribs=None, nr=10, j='root', **k):
        """a ribbed, faceted dome: every panel is its own plane"""
        h = r if h is None else h
        p = (
            [(r * math.cos(a), h * math.sin(a)) for a in np.linspace(0, math.pi / 2 * 0.97, 8)]
            if not onion
            else [
                (r, 0),
                (r * 1.09, h * 0.10),
                (r * 1.13, h * 0.22),
                (r * 1.05, h * 0.38),
                (r * 0.80, h * 0.55),
                (r * 0.47, h * 0.70),
                (r * 0.20, h * 0.83),
                (r * 0.07, h * 0.94),
            ]
        )
        n = (nr if r > 0.24 else 8) * 2
        th = np.arange(n) / n * 2 * math.pi
        k_ = np.where(np.arange(n) % 2 == 0, 1.035, 0.955)
        V = np.concatenate([np.stack([q * k_ * np.cos(th), q * k_ * np.sin(th), np.full(n, zz)], 1) for q, zz in p] + [np.array([[0, 0, h * 1.02]])])
        T = np.concatenate([quads_(len(p), n), np.array([((len(p) - 1) * n + i, (len(p) - 1) * n + (i + 1) % n, len(p) * n) for i in range(n)])])
        s.add((V, T), m, (x, y, z), flat=True, j=j)
        if ribs is not None:
            for i in range(0, n, 2 if n <= 20 else 4):
                a = th[i]
                s.add(
                    tube(
                        [(q * 1.045 * math.cos(a), q * 1.045 * math.sin(a), zz) for q, zz in p] + [(0, 0, h * 1.03)],
                        [0.017 * max(0.35, q / r) for q, _ in p] + [0.008],
                        4,
                    ),
                    ribs,
                    (x, y, z),
                    flat=True,
                    j=j,
                )
        return s

    def cone(s, m, x, y, z, r, h, bend=0, br=None, flare=0.12, seg=22, j='root', **k):
        """a roof laid in overlapping courses, with ragged edges and an optional lean"""
        g = s.rs()
        n = 22 if r > 0.4 else 16 if r > 0.18 else 9
        rows = max(3, min(13, int(math.hypot(r, h) / 0.095))) if r > 0.15 else 1
        ax = np.array([math.cos(R_(br or 0)), math.sin(R_(br or 0))])
        pr = lambda u: r * ((1 - u) ** (1 + flare) + 0.05 * (1 - u) ** 8) + 0.004
        off = lambda u: bend * h * u**2.2 * ax
        if rows == 1:
            U = np.linspace(0, 1, 6)
            s.add(tube([(*off(u), h * u) for u in U], [pr(u) for u in U], n), m, (x, y, z), flat=True, j=j)
            return s
        th = np.arange(n) / n * 2 * math.pi
        V = []
        T = []
        ti = []
        tk = 0.020 * (1.4 if r > 0.5 else 1.0)
        for i in range(rows):
            u0, u1 = i / rows, min(1.0, (i + 1.25) / rows)
            ph = (i % 2) * math.pi / n
            jt = g.uniform(-0.35, 0.35, n) * h / rows * 0.35
            tone = 1 + g.uniform(-0.15, 0.13, n)
            for q in range(n):  # each shingle is its own slightly lifted plate
                a, b = th[q] + ph, th[q] + ph + 2 * math.pi / n * 0.985
                w0 = pr(u0) * 1.03 + tk
                w1 = pr(u1) + 0.004
                o0, o1 = off(u0), off(u1)
                z0 = h * u0 - 0.012 + jt[q] * (i > 0) - (0.02 if i == 0 else 0)
                o = len(V)
                V += [
                    (w0 * math.cos(a) + o0[0], w0 * math.sin(a) + o0[1], z0),
                    (w0 * math.cos(b) + o0[0], w0 * math.sin(b) + o0[1], z0),
                    (w1 * math.cos(b) + o1[0], w1 * math.sin(b) + o1[1], h * u1),
                    (w1 * math.cos(a) + o1[0], w1 * math.sin(a) + o1[1], h * u1),
                    ((w0 - tk * 1.5) * math.cos(a) + o0[0], (w0 - tk * 1.5) * math.sin(a) + o0[1], z0 + 0.004),
                    ((w0 - tk * 1.5) * math.cos(b) + o0[0], (w0 - tk * 1.5) * math.sin(b) + o0[1], z0 + 0.004),
                ]
                T += [(o, o + 1, o + 2), (o, o + 2, o + 3), (o + 1, o, o + 4), (o + 1, o + 4, o + 5)]
                ti += [tone[q]] * 6
        o = len(V)
        wb = pr(0) * 1.0
        V += [(wb * math.cos(a), wb * math.sin(a), 0.0) for a in th] + [(0, 0, 0.02)]
        T += [(o + (q + 1) % n, o + q, o + n) for q in range(n)]
        ti += [0.5] * (n + 1)
        vi = np.array(V)
        s.f.add(j, (vi, np.array(T)), m, (x, y, z), hard=0, tint=np.array(ti))
        s._flat()
        return s

    def _flat(s):
        """give the last part one normal per face"""
        p = s.f.parts[-1]
        T = p['T']
        i = T.reshape(-1)
        p['V'] = p['V'][i]
        p['C'] = p['V']
        p['rs'] = p['rs'][i]
        p['tint'] = p['tint'][i]
        p['wi'] = p['wi'][i]
        p['ww'] = p['ww'][i]
        p['T'] = np.arange(len(i)).reshape(-1, 3)

    def finial(s, m, x, y, z, r=0.045, ball_=None, h=0.22, j='root', **k):
        s.add(tube([(0, 0, 0), (0, 0, h)], [r * 0.35, r * 0.12], 5), m, (x, y, z), flat=True, j=j)
        return s.add(
            (
                np.array([(0, 0, -r)] + [(r * math.cos(a), r * math.sin(a), 0) for a in np.arange(6) * math.pi / 3] + [(0, 0, r * 1.15)]),
                [(0, 1 + (i + 1) % 6, 1 + i) for i in range(6)] + [(7, 1 + i, 1 + (i + 1) % 6) for i in range(6)],
            ),
            ball_ if ball_ is not None else m,
            (x, y, z + h * 0.45),
            flat=True,
            j=j,
        )

    def tiles(s, m, A_, B_, C_, D_, rows, cols, j='root', th=0.030, rag=0.35, seed=None):
        """shingle a slope: A,B along the eave, C,D along the ridge (D above A)"""
        g = s.rs()
        A_, B_, C_, D_ = [np.array(q, float) for q in (A_, B_, C_, D_)]
        nr = unit(np.cross(B_ - A_, D_ - A_))
        nr = nr if nr[2] > 0 else -nr
        V = []
        T = []
        ti = []
        P = lambda u, v: (A_ * (1 - u) + B_ * u) * (1 - v) + (D_ * (1 - u) + C_ * u) * v
        for i in range(rows):
            v0, v1 = i / rows, min(1.0, (i + 1.3) / rows)
            sh = 0.5 * (i % 2)
            for c in range(cols + (i % 2)):
                u0, u1 = max(0, (c - sh) / cols), min(1, (c + 1 - sh) / cols * 1.0)
                if u1 - u0 < 0.004:
                    continue
                d = u1 - u0
                u1_ = u0 + d * 0.97
                dv = g.uniform(-rag, rag * 0.4) / rows * 0.55 if i > 0 else g.uniform(-0.25, 0.05) / rows
                lift = th * g.uniform(0.8, 1.3)
                a, b = P(u0, v0 + dv) + nr * lift, P(u1_, v0 + dv + g.uniform(-0.06, 0.06) / rows) + nr * lift
                c_, d_ = P(u1_, v1) + nr * 0.003, P(u0, v1) + nr * 0.003
                o = len(V)
                V += [a, b, c_, d_, a - nr * lift * 1.2, b - nr * lift * 1.2]
                q = [(o, o + 1, o + 2), (o, o + 2, o + 3), (o + 1, o, o + 4), (o + 1, o + 4, o + 5)]
                nn = np.cross(V[o + 1] - V[o], V[o + 2] - V[o])
                T += q if nn @ nr > 0 else [t[::-1] for t in q]
                tn = 1 + g.uniform(-0.30, 0.26)
                ti += [tn, tn, tn * 0.80, tn * 0.80, 0.35, 0.35]
        s.f.add(j, (np.array(V), np.array(T)), m, hard=0, tint=np.array(ti))
        s._flat()
        return s

    def gable(s, m, x, y, z, L, W, H, axis='x', ov=0.08, end=None, th=0.05, j='root', **k):
        """pitched roof with a tired ridge, shingled both sides, bargeboards and a ridge beam"""
        R = rz_(0 if axis == 'x' else 90)
        t = lambda p: tuple(np.array([x, y, z]) + R @ np.array(p, float))
        nb = max(2, int((L + 2 * ov) / 0.40))
        xs = np.linspace(-L / 2 - ov, L / 2 + ov, nb + 1)
        sag = lambda q: -0.045 * min(1.0, L) * (1 - (2 * q / (L + 2 * ov)) ** 2)
        ow = W / 2 + ov
        dz = -H * ov / (W / 2) * 0.9
        rows = max(4, int(math.hypot(ow, H) / 0.098))
        for a, b in zip(xs, xs[1:]):
            for sd in (1, -1):
                s.tiles(
                    m,
                    t((a, sd * ow, dz)),
                    t((b, sd * ow, dz)),
                    t((b, 0, H + sag(b) + 0.02)),
                    t((a, 0, H + sag(a) + 0.02)),
                    rows,
                    max(2, int((b - a) / 0.10)),
                    j=j,
                )
        body = []
        for q in xs:
            body += [t((q, -ow + 0.02, dz - 0.02)), t((q, ow - 0.02, dz - 0.02)), t((q, 0, H + sag(q) - 0.02))]
        fc = (
            [(0, 1, 2), ((nb) * 3 + 1, (nb) * 3, (nb) * 3 + 2)]
            + [(i * 3 + 0, i * 3 + 2, i * 3 + 5, i * 3 + 3) for i in range(nb)]
            + [(i * 3 + 2, i * 3 + 1, i * 3 + 4, i * 3 + 5) for i in range(nb)]
            + [(i * 3 + 1, i * 3, i * 3 + 3, i * 3 + 4) for i in range(nb)]
        )
        dk = GM(tuple(HEX_of(m) * 0.55), noise=0.1)
        s.add((np.array(body), [f[::-1] for f in fc] if axis == 'x' else fc), end if end is not None else dk, flat=True, j=j)
        s.add((np.array(body), fc if axis == 'x' else [f[::-1] for f in fc]), end if end is not None else dk, flat=True, j=j) if 0 else None
        wd = GM(WOODD, noise=0.14, freq=5)
        [
            s.add(tube([t((e, sd * (ow + 0.012), dz - 0.005)), t((e, 0, H + sag(e) + 0.028))], [0.024, 0.024], 4), wd, flat=True, j=j)
            for e in (xs[0] - 0.012, xs[-1] + 0.012)
            for sd in (1, -1)
        ]
        s.add(tube([t((q, 0, H + sag(q) + 0.030)) for q in [xs[0] - 0.05] + list(xs) + [xs[-1] + 0.05]], 0.024, 4), wd, flat=True, j=j)
        return s

    def hip(s, m, x, y, z, sx, sy, h, ov=0.08, rx_=0.0, j='root', **k):
        a, b = sx / 2 + ov, sy / 2 + ov
        tx = rx_ * sx / 2 if sx >= sy else 0.0
        ty = rx_ * sy / 2 if sx < sy else 0.0
        e = 0.05
        P = lambda p: (x + p[0], y + p[1], z + p[2])
        c = [(-a, -b, -e), (a, -b, -e), (a, b, -e), (-a, b, -e)]
        r = [(-tx, -ty, h), (tx, -ty, h), (tx, ty, h), (-tx, ty, h)]
        for i in range(4):
            p0, p1, r1, r0 = c[i], c[(i + 1) % 4], r[(i + 1) % 4], r[i]
            w = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            s.tiles(m, P(p0), P(p1), P(r1), P(r0), max(4, int(math.hypot(min(a, b), h) / 0.098)), max(4, int(w / 0.105)), j=j)
        V = np.array([P((q[0] * 0.97, q[1] * 0.97, q[2] - 0.012)) for q in c] + [P((q[0], q[1], q[2] - 0.03)) for q in r])
        s.add(
            (V, [(3, 2, 1, 0)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]), GM(tuple(HEX_of(m) * 0.5), noise=0.1), flat=True, j=j
        )
        wd = GM(tuple(HEX_of(m) * 0.70), noise=0.12)
        [
            s.add(
                tube(
                    [P(c[i]), P((c[i][0] * 0.5 + r[i][0] * 0.5, c[i][1] * 0.5 + r[i][1] * 0.5, h * 0.5 - 0.010)), P((r[i][0], r[i][1], h + 0.02))],
                    0.024,
                    4,
                ),
                wd,
                flat=True,
                j=j,
            )
            for i in range(4)
        ]
        if tx or ty:
            s.add(tube([P((-tx, -ty, h + 0.018)), P((tx, ty, h + 0.018))], 0.026, 4), wd, flat=True, j=j)
        return s

    # ---- things on walls
    def at(s, blk, face, u, z, d=0.0):
        x, y, hx, hy = blk
        if face == 'R':
            return (x + u, y - hy - d - 0.006, z), 0
        if face == 'L':
            return (x - hx - d - 0.006, y + u, z), -90
        a = R_(face)
        q = math.sqrt(max(hx * hx - u * u, 0.05 * hx * hx)) + d
        return (x + q * math.cos(a) - u * math.sin(a), y + q * math.sin(a) + u * math.cos(a), z), face + 90

    def put(s, blk, face, u, z, g, m, d=0.0, j='root', **k):
        loc, rz_q = s.at(blk, face, u, z, d)
        return s.add(g, m, loc, (0, 0, rz_q), flat=True, j=j)

    def window(s, blk, face, u, z, w=0.16, h=0.28, fr=None, gl=None, flat=False, bars=True, d=0.0, point=0.0):
        s.put(blk, face, u, z - 0.03, slab(archp(w + 0.075, h + 0.075, flat=flat, point=point), 0.034), fr, d)
        s.put(blk, face, u, z, slab(archp(w, h, flat=flat, point=point), 0.038), gl, d)
        s.put(blk, face, u, z - 0.045, box(w + 0.13, 0.085, 0.036, 0.006), fr, d + 0.030)
        if bars:
            s.put(blk, face, u, z + h * 0.45, box(w, 0.014, 0.017), fr, d + 0.042)
            s.put(blk, face, u, z + h * 0.45, box(0.017, 0.014, h * 0.85), fr, d + 0.042)
        return s

    def door(s, blk, face, u, z, w=0.34, h=0.52, fr=None, m=None, flat=False, d=0.0, step=None, knob=None, point=0.0):
        s.put(blk, face, u, z, slab(archp(w + 0.15, h + 0.10, flat=flat, point=point), 0.062), fr, d)
        s.put(blk, face, u, z, slab(archp(w, h, flat=flat, point=point), 0.068), m, d)
        dk = GM(tuple(HEX_of(m) * 0.55), noise=0.1)
        ir = iron()
        for i in range(-1, 2):
            s.put(blk, face, u + i * w * 0.25, z + h * 0.42, box(0.010, 0.010, h * 0.80), dk, d + 0.071)
        for q in (0.26, 0.62):
            s.put(blk, face, u, z + h * q, box(w * 0.88, 0.012, 0.022, 0.003), ir, d + 0.073)
        if not flat:
            s.put(blk, face, u, z + h + 0.045, slab([(-0.035, -0.045), (0.035, -0.045), (0.048, 0.045), (-0.048, 0.045)], 0.03), fr, d + 0.050)
        if knob is not None:
            s.put(blk, face, u + w * 0.28, z + h * 0.42, ball(0.020, seg=6, rings=4), knob, d + 0.085)
        if step is not None:
            s.put(blk, face, u, z, box(w + 0.24, 0.16, 0.06), step, d + 0.07)
            s.put(blk, face, u, z - 0.03, box(w + 0.36, 0.28, 0.05), step, d + 0.12)
        return s

    def cloth(s, w, h, n=9, m_=8, folds=1.6, amp=0.018, pt=0.09, seed=0):
        U = np.linspace(-1, 1, n)
        Vv = np.linspace(0, 1, m_)
        V = np.array(
            [
                (
                    u * w / 2 * (1 - 0.03 * v),
                    -(0.012 + amp * crease(u * folds + seed + 0.15 * v) * v + 0.02 * v),
                    -h * v - pt * (1 - abs(u)) * (v > 0.98),
                )
                for v in Vv
                for u in U
            ]
        )
        T = quads_(m_, n, False)
        return np.concatenate([V, V + [0, 0.010, 0]]), np.concatenate([T[:, ::-1], T + len(V)]), T

    def banner(s, blk, face, u, z, w=0.20, h=0.46, rod=None, d=0.03, mark=None, v=0.74):
        V, T, T0 = s.cloth(w, h, seed=s.k * 0.37)
        loc, rz_q = s.at(blk, face, u, z, d + 0.01)
        tr = gold()
        c = T0.min(1) % 9
        r = T0.min(1) // 9
        ml = np.where((r >= 6) | (c < 1) | (c >= 7), tr, PC(v)) if w > 0.16 else np.full(len(T0), PC(v))
        s.add((V, T), 0, loc, (0, 0, rz_q))
        s.f.parts[-1]['m'] = np.tile(ml, 2)[: len(s.f.parts[-1]['T'])]
        if rod is not None:
            s.put(blk, face, u, z, tube([(-w / 2 - 0.05, -0.022, 0.01), (w / 2 + 0.05, -0.022, 0.01)], 0.015, 5), rod, d)
        if mark is not None:
            s.put(blk, face, u, z - h * 0.52, slab([(0, -0.07), (0.050, 0), (0, 0.07), (-0.050, 0)], 0.010), mark, d + 0.045)
        return s

    LIVE = False

    def flag(s, m, x, y, z, h=0.5, w=0.30, fh=0.19, v=0.76, dirn=135, ball_=None, j='root'):
        s.add(tube([(0, 0, 0), (0, 0, h)], [0.019, 0.012], 5), m, (x, y, z), flat=True, j=j)
        if s.LIVE:
            s.flags = getattr(s, 'flags', []) + [(x, y, z + h - 0.02, w)]
            return s.finial(ball_ if ball_ is not None else m, x, y, z + h - 0.02, 0.030, h=0.07, j=j)
        if 1:
            pass
        n = 10
        mm = 5
        U = np.linspace(0, 1, n)
        V = np.array(
            [
                (
                    u * w,
                    0.030 * crease(u * 1.7 + 0.1 * q) * u + 0.012 * math.sin(u * 5),
                    h
                    - 0.015
                    - 0.03 * u
                    - fh * (1 - 0.30 * u) * q / (mm - 1)
                    - (0.0 if u < 0.99 else (0.045 * (1 - abs(2 * q / (mm - 1) - 1)) if 0 else 0)),
                )
                for q in range(mm)
                for u in U
            ]
        )
        V[n - 1 :: n, 0] -= np.array([0, 0.03, 0.075, 0.03, 0])[:mm] * w / 0.30
        T = quads_(mm, n, False)
        s.add((np.concatenate([V, V + [0, 0.010, 0]]), np.concatenate([T, T[:, ::-1] + len(V)])), PC(v), (x, y, z), (0, 0, dirn), j=j)
        s.f.parts[-1]['tint'][:] = (1 + 0.18 * crease(s.f.parts[-1]['rs'][:, 0] / max(w, 0.01) * 1.7))[:, None]
        return s.finial(ball_ if ball_ is not None else m, x, y, z + h - 0.02, 0.030, h=0.07, j=j)

    def band(s, blk, z, h=0.10, v=0.72, d=0.012, m=None):
        x, y, hx, hy = blk
        g = m if m is not None else PC(v)
        s.add(box(2 * (hx + d + 0.012), 2 * (hy + d + 0.012), h, 0.008), g, (x, y, z + h / 2), flat=True)
        return s

    def crenel(s, m, blk, z, n=6, w=0.10, h=0.13, th=0.10):
        x, y, hx, hy = blk
        g = s.rs()
        mk = lambda a, b: hull(
            np.array(
                [
                    (p * a / 2 * (1 if q < 0 else 0.86), r * b / 2 * (1 if q < 0 else 0.86), 0 if q < 0 else h * g.uniform(0.92, 1.1))
                    for p in (-1, 1)
                    for r in (-1, 1)
                    for q in (-1, 1)
                ]
            )
        )
        for i in range(n):
            u = -1 + 2 * (i + 0.5) / n
            [s.add(mk(w, th), m, (x + u * hx, y + q * (hy - th / 2 + 0.012), z), flat=True) for q in (-1, 1)]
            [s.add(mk(th, w), m, (x + q * (hx - th / 2 + 0.012), y + u * hy, z), flat=True) for q in (-1, 1)]
        return s

    def rcren(s, m, x, y, z, r, n=9, w=0.10, h=0.12, th=0.08):
        [
            s.add(
                hull(
                    np.array(
                        [
                            (p * th / 2 * (1 if q < 0 else 0.84), b * w / 2 * (1 if q < 0 else 0.84), 0 if q < 0 else h)
                            for p in (-1, 1)
                            for b in (-1, 1)
                            for q in (-1, 1)
                        ]
                    )
                ),
                m,
                (x + (r - th / 2 + 0.012) * math.cos(a), y + (r - th / 2 + 0.012) * math.sin(a), z),
                (0, 0, math.degrees(a)),
                flat=True,
            )
            for a in np.linspace(0, 2 * math.pi, n, endpoint=False)
        ]
        return s

    def awning(s, blk, face, u, z, w=0.8, d=0.34, drop=0.16, cols=None, n=8):
        cols = cols or (PC(0.76), M(CREAM, noise=0.1))
        for i in range(n):
            a = -w / 2 + w * i / n
            b = a + w / n
            mid = (a + b) / 2
            sg = 0.018
            v = np.array(
                [
                    (a, 0, 0),
                    (mid, 0, 0.008),
                    (b, 0, 0),
                    (a, -d * 0.5, -drop * 0.5 - sg),
                    (mid, -d * 0.5, -drop * 0.5 - sg + 0.012),
                    (b, -d * 0.5, -drop * 0.5 - sg),
                    (a, -d, -drop),
                    (mid, -d, -drop + 0.010),
                    (b, -d, -drop),
                    (a + 0.006, -d - 0.004, -drop - 0.050),
                    (mid, -d - 0.004, -drop - 0.082),
                    (b - 0.006, -d - 0.004, -drop - 0.050),
                ],
                float,
            )
            f = [(0, 3, 4, 1), (1, 4, 5, 2), (3, 6, 7, 4), (4, 7, 8, 5), (6, 9, 10, 7), (7, 10, 11, 8)]
            k = len(v)
            g = (np.concatenate([v, v - [0, -0.0, 0.012]]), f + [tuple(q + k for q in t[::-1]) for t in f])
            s.put(blk, face, u, z, g, cols[i % len(cols)])
        return s

    # ---- props
    def crate(s, x, y, z=0, q=0.20, rz=20, m=None):
        m = m if m is not None else M(WOOD, noise=0.25)
        s.add(box(q, q, q, 0.006), m, (x, y, z + q / 2), (0, 0, rz), flat=True)
        dk = M(WOODD, noise=0.2)
        R = rz_(rz)
        for sx in (-1, 1):
            for sy in (-1, 1):
                s.add(
                    box(0.026, 0.026, q * 1.02),
                    dk,
                    tuple(np.array([x, y, z + q / 2]) + R @ np.array([sx * q / 2, sy * q / 2, 0])),
                    (0, 0, rz),
                    flat=True,
                )
        for zz in (0.06, 0.94):
            s.add(box(q * 1.05, q * 1.05, 0.026), dk, (x, y, z + q * zz), (0, 0, rz), flat=True)
        [
            s.add(tube([tuple(np.array([x, y, z]) + R @ np.array(a)), tuple(np.array([x, y, z]) + R @ np.array(b))], 0.013, 4), dk, flat=True)
            for a, b in (
                ((-q / 2 - 0.006, -q / 2 - 0.006, 0.02), (q / 2 + 0.006, -q / 2 - 0.006, q - 0.02)),
                ((-q / 2 - 0.006, -q / 2 - 0.006, 0.02), (-q / 2 - 0.006, q / 2 + 0.006, q - 0.02)),
            )
        ]
        return s

    def barrel(s, x, y, z=0, r=0.10, h=0.24, m=None):
        wd = m if m is not None else M(WOOD, noise=0.25, tex=('stripe', 11, 0, 'X'), col2=WOODD)
        s.add(
            lathe(
                [(r * 0.80, 0), (r * 0.97, h * 0.28), (r * 1.02, h * 0.5), (r * 0.97, h * 0.72), (r * 0.80, h), (r * 0.74, h * 0.96), (0, h * 0.96)],
                11,
            ),
            wd,
            (x, y, z),
            flat=True,
        )
        [
            s.add(
                lathe([(r * q_ * 0.98, -0.012), (r * q_ * 1.05, -0.010), (r * q_ * 1.05, 0.010), (r * q_ * 0.98, 0.012)], 11),
                iron(),
                (x, y, z + h * q),
                flat=True,
            )
            for q, q_ in ((0.20, 0.93), (0.80, 0.93))
        ]
        return s

    def logs(s, x, y, z=0, n=3, L=0.7, r=0.075, rz=0, m=None):
        m = m if m is not None else GM('#7a5230', pat='grain', scale=14, col2='#4a2f18', noise=0.2)
        e = GM('#e0ba80', noise=0.10)
        g = s.rs()
        R = rz_(rz)
        for row in range(n):
            for i in range(n - row):
                o = (i - (n - row - 1) / 2) * r * 2.02
                l = L * g.uniform(0.94, 1.06)
                q = r * g.uniform(0.9, 1.08)
                c = np.array([x, y, z + r + row * r * 1.72]) + R @ np.array([g.uniform(-0.03, 0.03), o, 0])
                s.add(tube([(-l / 2, 0, 0), (0, 0.006, 0.004), (l / 2, 0, 0)], [q, q * 0.96, q * 0.93], 8), m, tuple(c), (0, 0, rz), flat=True)
                [s.add(tube([(k * (l / 2), 0, 0), (k * (l / 2 + 0.006), 0, 0)], q * 0.86, 8), e, tuple(c), (0, 0, rz), flat=True) for k in (-1, 1)]
        return s

    def gems(s, x, y, z=0, n=7, r=0.075, c='#22c46a', sp=0.16, seed=1, e=0.8):
        g = np.random.RandomState(seed)
        m = GM(c, emit=0.30 + 0.12 * e, spec=1.8, rough=0.08, noise=0.05)
        for k in range(n):
            q = r * g.uniform(0.75, 1.35)
            P = np.array(
                [(q * 0.62 * math.cos(a), q * 0.62 * math.sin(a), zz) for zz in (-q * 0.5, q * 0.45) for a in np.arange(6) * math.pi / 3]
                + [(0, 0, q * 1.15), (0, 0, -q)]
            )
            s.add(
                hull(P),
                m,
                (x + g.uniform(-sp, sp), y + g.uniform(-sp, sp), z + r * 0.6 + 0.05 * (k % 3 == 0)),
                (g.uniform(-35, 35), g.uniform(-35, 35), g.uniform(0, 90)),
                flat=True,
            )
        return s

    def crystal(s, x, y, z=0, n=5, h=0.35, r=0.05, c='#b48cff', e=2.0, seed=1, sp=0.10):
        g = np.random.RandomState(seed)
        m = GM(c, emit=min(1.1, 0.35 + 0.25 * e), spec=1.8, rough=0.08, noise=0.05)
        for q in g.uniform(0.5, 1.05, n):
            P = np.array(
                [
                    (r * q * w * math.cos(a), r * q * w * math.sin(a), zz)
                    for zz, w in ((-0.05, 0.8), (h * q * 0.70, 1.05))
                    for a in np.arange(6) * math.pi / 3
                ]
                + [(r * q * 0.25, 0, h * q)]
            )
            s.add(
                hull(P), m, (x + g.uniform(-sp, sp), y + g.uniform(-sp, sp), z), (g.uniform(-26, 26), g.uniform(-26, 26), g.uniform(0, 60)), flat=True
            )
        return s

    def rock(s, x, y, z=0, r=0.14, c=ROCK, seed=1, sc=(1, 1, 0.75)):
        return s.add(boulder(r * 1.08, seed, sc), GM(c, noise=0.22, freq=6, rough=0.9), (x, y, z + r * sc[2] * 0.45), flat=True)

    def bush(s, x, y, z=0, r=0.13, c='#4f9a45', fl=None, seed=1):
        V, T, ti = leaves((r * 1.15, r * 1.15, r * 1.0), int(70 * (r / 0.13) ** 1.2), r * 0.42, seed)
        s.add(ball(r * 0.92, r * 0.92, r * 0.72, seg=9, rings=6, zmin=-0.4), GM(tuple(HEX(c) * 0.45), noise=0.2), (x, y, z + r * 0.42), flat=True)
        s.f.add('root', (V, T), GM(c, noise=0.2, freq=7), (x, y, z + r * 0.42), hard=0, tint=ti)
        g = np.random.RandomState(seed)
        if fl:
            m = GM(fl, noise=0, emit=0.12)
            [
                s.add(
                    hull(np.array([(0.030 * math.cos(a), 0.030 * math.sin(a), 0) for a in np.arange(5) * 1.257] + [(0, 0, 0.022)])),
                    m,
                    (x + r * 1.12 * math.cos(a) * math.cos(b), y + r * 1.12 * math.sin(a) * math.cos(b), z + r * 0.45 + r * 1.0 * math.sin(b)),
                    (g.uniform(-40, 40), g.uniform(-40, 40), 0),
                    flat=True,
                )
                for a, b in zip(g.uniform(0, 6.28, 11), g.uniform(0.15, 1.4, 11))
            ]
        return s

    def chimney(s, m, x, y, z, h=0.4, w=0.13, cap=None, smoke=None):
        g = s.rs()
        n = max(2, int(h / 0.075))
        c1 = HEX_of(m)
        [
            s.add(
                box(w * g.uniform(0.96, 1.06), w * g.uniform(0.96, 1.06), h / n * 0.94, 0.008),
                GM(tuple(np.clip(c1 * q, 0, 1)), noise=0.14),
                (x + g.uniform(-0.004, 0.004), y + g.uniform(-0.004, 0.004), z + h * (i + 0.5) / n),
                (0, 0, g.uniform(-3, 3)),
                flat=True,
            )
            for i, q in enumerate(np.round(g.uniform(0.85, 1.12, n), 1))
        ]
        s.add(box(w * 1.32, w * 1.32, 0.045, 0.008), cap if cap is not None else m, (x, y, z + h + 0.02), flat=True)
        s.add(box(w * 0.62, w * 0.62, 0.05, 0.004), GM('#1a1512', noise=0), (x, y, z + h + 0.035), flat=True)
        if smoke is not None:
            s.smoke(smoke, x, y, z + h + 0.06)
        return s

    def smoke(s, m, x, y, z, n=3):
        if s.LIVE:
            s.smokes = getattr(s, 'smokes', []) + [(x, y, z)]
            return s
        for k in range(n):
            r = 0.055 + 0.030 * k
            s.add(boulder(r, k + 7, (1, 1, 0.9), 22), m, (x - 0.05 * k, y + 0.05 * k, z + 0.06 + 0.12 * k))
        return s

    def gear(s, m, x, y, z, r=0.2, rot=(90, 0, 0), th=0.05, n=10, j='root'):
        P = []
        for i in range(n):
            a = i / n * 2 * math.pi
            d = math.pi / n
            P += [
                (r * 0.84 * math.cos(a - d * 0.55), r * 0.84 * math.sin(a - d * 0.55)),
                (r * 1.06 * math.cos(a - d * 0.34), r * 1.06 * math.sin(a - d * 0.34)),
                (r * 1.06 * math.cos(a + d * 0.34), r * 1.06 * math.sin(a + d * 0.34)),
                (r * 0.84 * math.cos(a + d * 0.55), r * 0.84 * math.sin(a + d * 0.55)),
            ]
        k = len(P)
        I = [(r * 0.56 * math.cos(q), r * 0.56 * math.sin(q)) for q in (np.arange(k) / k * 2 * math.pi)]
        V = np.array([(a, b, z_) for z_ in (0, th) for a, b in P] + [(a, b, z_) for z_ in (0, th) for a, b in I])
        T = []
        for i in range(k):
            q = (i + 1) % k
            T += [
                (i, q, k + q, k + i),
                (2 * k + q, 2 * k + i, 3 * k + i, 3 * k + q),
                (k + i, k + q, 3 * k + q, 3 * k + i),
                (q, i, 2 * k + i, 2 * k + q),
            ]
        s.add((V, T), m, (x, y, z), rot, flat=True, j=j)
        [s.add(move(box(r * 1.25, r * 0.13, th * 0.8), (0, 0, th / 2), (0, 0, a)), m, (x, y, z), rot, flat=True, j=j) for a in (0, 60, 120)]
        s.add(lathe([(r * 0.20, -0.006), (r * 0.20, th + 0.012), (0, th + 0.02)], 7), m, (x, y, z), rot, flat=True, j=j)
        return s

    def lamp_post(s, x, y, z=0, h=0.55, m=None, c='#ffe98a'):
        m = m if m is not None else iron()
        s.add(lathe([(0.045, 0), (0.040, 0.03), (0.020, 0.05), (0.015, h * 0.9), (0.024, h * 0.92), (0.024, h)], 6), m, (x, y, z), flat=True)
        s.add(
            hull(
                np.array(
                    [
                        (q * math.cos(a), q * math.sin(a), zz)
                        for q, zz in ((0.028, 0), (0.050, 0.055), (0.040, 0.085))
                        for a in np.arange(6) * math.pi / 3
                    ]
                )
            ),
            glow(c, 4.0),
            (x, y, z + h),
            flat=True,
        )
        return s.add(lathe([(0.060, 0), (0.030, 0.03), (0.010, 0.055), (0, 0.075)], 6), m, (x, y, z + h + 0.085), flat=True)

    def target(s, x, y, z=0, r=0.20, rz=-45):
        for k, (q, c) in enumerate(((1, '#e6cf94'), (0.80, '#f7f2e2'), (0.58, '#c8323a'), (0.36, '#f7f2e2'), (0.17, '#c8323a'))):
            s.add(
                move(lathe([(r * q, 0), (r * q, 0.045 + 0.007 * k), (0, 0.045 + 0.007 * k)], 14), rot=(90, 0, 0)),
                M(c, noise=0.08),
                (x, y, z + r + 0.12),
                (0, 0, rz),
                flat=True,
            )
        wd = M(WOODD, noise=0.2)
        [s.add(tube([(q * r * 0.75, 0.02, 0), (q * r * 0.35, 0.03, r * 2.2)], 0.017, 4), wd, (x, y, z), (0, 0, rz), flat=True) for q in (-1, 1)]
        s.add(tube([(0, 0.30, 0), (0, 0.03, r * 2.0)], 0.016, 4), wd, (x, y, z), (0, 0, rz), flat=True)
        g = s.rs()
        [
            s.add(
                tube(
                    [
                        (g.uniform(-0.5, 0.5) * r, -0.05, r + 0.12 + g.uniform(-0.5, 0.5) * r),
                        (g.uniform(-0.5, 0.5) * r + 0.03, -0.20, r + 0.16 + g.uniform(-0.5, 0.5) * r),
                    ],
                    0.006,
                    3,
                ),
                wd,
                (x, y, z),
                (0, 0, rz),
            )
            for _ in range(2)
        ]
        return s

    def fence(s, m, x0, y0, x1, y1, h=0.2, n=6, z=0, cap=None):
        g = s.rs()
        a = math.degrees(math.atan2(y1 - y0, x1 - x0))
        L = math.hypot(x1 - x0, y1 - y0)
        for i in range(n + 1):
            t = i / n
            hh = h * g.uniform(0.92, 1.12)
            s.add(
                hull(
                    np.array(
                        [(p * 0.019, q * 0.019, 0) for p in (-1, 1) for q in (-1, 1)]
                        + [(p * 0.018, q * 0.018, hh) for p in (-1, 1) for q in (-1, 1)]
                        + [(0, 0, hh + 0.030)]
                    )
                ),
                m,
                (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z),
                (g.uniform(-4, 4), g.uniform(-4, 4), a + g.uniform(-9, 9)),
                flat=True,
            )
            cap is not None and s.finial(cap, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z + hh, 0.026, h=0.06)
        [
            s.add(box(L, 0.018, 0.030, 0.003), m, ((x0 + x1) / 2, (y0 + y1) / 2, z + h * q), (0, g.uniform(-0.8, 0.8), a), flat=True)
            for q in (0.35, 0.75)
        ]
        return s


def HEX_of(m):
    c = np.array(GM[m][:3])
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - 0.055)


class _N:  # stands in for Blender's noise module
    @staticmethod
    def noise(q):
        return float(nz(np.array([q], float), 1.0)[0])


MN = _N
Vector = lambda q: np.array(q, float)
GRASS = ('#5e7a2c', '#48661f', '#7a8a3a')


def tone(m, k):
    return GM(tuple(np.clip(HEX_of(m) * k, 0, 1)), noise=0.16, freq=7, rough=0.85, spec=0.2)


def smooth_prof(p, n):
    p = np.array(p, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.linspace(0, d[-1], n)
    return np.c_[np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])]


class House(_House):
    STY = dict(ivy=0.5, weeds=1.0, ivyc='#4f7a2e', flower=None)

    # ---- roofs laid course by course over any profile
    def laid(
        s, m, x, y, z, prof, bend=0, br=135, step=0.088, wd=0.100, j='root', rag=0.5, tk=0.020, sides=0, skip=0.02, squash=(1, 1), rot=0.0, trim=None
    ):
        g = s.rs()
        P = np.array(prof, float)
        H = P[-1, 1] - P[0, 1]
        L = np.hypot(*np.diff(P, axis=0).T).sum()
        rows = max(3, int(L / step))
        Q = smooth_prof(P, rows + 1)
        ax = np.array([math.cos(R_(br)), math.sin(R_(br))])
        off = lambda zz: bend * H * max(0, (zz - P[0, 1]) / H) ** 2.0 * ax
        V = []
        T = []
        ti = []

        def pol(a, r):
            if sides:
                k = math.pi / sides
                q = (a - R_(rot) + k) % (2 * k) - k
                r = r * math.cos(k) / math.cos(q) * 1.03
            return np.array([r * math.cos(a) * squash[0], r * math.sin(a) * squash[1]])

        for i in range(rows):
            r0, z0 = Q[i]
            r1, z1 = Q[min(rows, i + 1)]
            z1b = z1 + (z1 - z0) * 0.35
            r1b = max(0.003, r1 + (r1 - r0) * 0.35)
            n = max(5, int(2 * math.pi * max(r0, 0.03) / wd))
            ph = g.uniform(0, 1)
            dr, dz = r1 - r0, z1 - z0
            nl = math.hypot(dr, dz) + 1e-9
            nr, nz_ = dz / nl, -dr / nl
            for q in range(n):
                if i > 0 and g.uniform() < skip:
                    continue
                a = (q + ph) * 2 * math.pi / n
                b = a + 2 * math.pi / n * 0.97
                mid = (a + b) / 2
                if nr * 0.866 * math.cos(mid + math.pi * 0.75) + nz_ * 0.5 < -0.12:
                    continue  # far side is never seen
                t = tk * g.uniform(0.7, 1.5)
                d = g.uniform(-rag, rag * 0.35) * (z1 - z0 if abs(dz) > 0.3 * nl else nl) * 0.5 * (1 if i else 0.6)
                o0, o1 = off(z0), off(z1b)
                A = lambda an, r, zz, o, li: np.r_[pol(an, r + nr * li) + o, zz + nz_ * li]
                o_ = len(V)
                V += [
                    A(a, r0, z0 + d, o0, t),
                    A(b, r0, z0 + d + g.uniform(-0.2, 0.2) * nl * 0.3, o0, t),
                    A(b, r1b, z1b, o1, 0.002),
                    A(a, r1b, z1b, o1, 0.002),
                    A(a, r0, z0 + d + 0.004, o0, -t * 0.6),
                    A(b, r0, z0 + d + 0.004, o0, -t * 0.6),
                ]
                T += [(o_, o_ + 1, o_ + 2), (o_, o_ + 2, o_ + 3), (o_ + 1, o_, o_ + 4), (o_ + 1, o_ + 4, o_ + 5)]
                ti += [1 + g.uniform(-0.24, 0.20)] * 6
        V = np.array(V)
        T = np.array(T)
        s.f.add(j, (V, T), m, (x, y, z), hard=0, tint=np.array(ti))
        s._flat()
        n = max(8, sides * 2 or 14)
        th = np.arange(n) / n * 2 * math.pi
        W = np.concatenate([np.array([np.r_[pol(a, max(0.002, r - 0.012)) + off(zz), zz - 0.004] for a in th]) for r, zz in Q[::2]])
        k = len(Q[::2])
        TT = np.concatenate([quads_(k, n), np.array([(0, (i + 1) % n, i) for i in range(1, n - 1)])])
        s.add((W, TT), tone(m, 0.42), (x, y, z), flat=True, j=j)
        if trim is not None:
            r0, z0 = Q[0]
            s.add(
                tube([tuple(np.r_[pol(a, r0 + 0.012), z0 - 0.012]) for a in np.linspace(0, 2 * math.pi, (sides * 3 or 24) + 1)], 0.022, 4, False),
                trim,
                (x, y, z),
                flat=True,
                j=j,
            )
        return s

    def cone(s, m, x, y, z, r, h, bend=0, br=None, flare=0.12, seg=22, j='root', **k):
        if r < 0.12:
            return _House.cone(s, m, x, y, z, r, h, bend, br, flare, seg, j)
        pr = [(r * ((1 - u) ** (1 + flare) + 0.07 * (1 - u) ** 7) + 0.004, h * u - 0.02 * (1 - u)) for u in np.linspace(0, 1, 9)]
        return s.laid(
            m,
            x,
            y,
            z,
            pr,
            bend,
            br if br is not None else 135,
            step=0.082 if r < 0.5 else 0.092,
            wd=0.085 if r < 0.3 else 0.105,
            j=j,
            sides=8 if r > 0.2 else 0,
            rot=22.5,
            **{q: v for q, v in k.items() if q in ('skip', 'rag', 'trim')}
        )

    def shag(s, m, x, y, z, r, h, j='root', tip=0.0, bend=0.05, sides=0, **k):
        """bell shaped roof: flared eave, full shoulder, drawn up to a point"""
        pr = [
            (r * 1.10, -0.03),
            (r * 1.02, h * 0.06),
            (r * 0.97, h * 0.18),
            (r * 0.89, h * 0.34),
            (r * 0.74, h * 0.52),
            (r * 0.52, h * 0.68),
            (r * 0.30, h * 0.80),
            (r * 0.14, h * 0.91),
            (r * 0.05, h * 1.02),
            (0.004, h * (1.12 + tip)),
        ]
        return s.laid(m, x, y, z, pr, bend, 135, j=j, sides=sides, **k)

    def dome(s, m, x, y, z, r, h=None, onion=0, seg=28, ribs=None, nr=10, j='root', cut=1, **k):
        """gem cut: girdle, crown and star facets, each catching the light by itself, leaded in metal"""
        h = (r if h is None else h) * 1.12
        n = max(6, min(10, int(nr * 0.8))) if r > 0.24 else 6
        g = s.rs()
        th = np.arange(n) / n * 2 * math.pi + math.pi / n
        pr = (
            [(1.0, 0, 0), (1.05, 0.16, 0.5), (0.93, 0.42, 0), (0.68, 0.66, 0.5), (0.36, 0.85, 0), (0, 1.06, 0)]
            if not onion
            else [(0.92, 0, 0), (1.16, 0.16, 0.5), (1.08, 0.36, 0), (0.70, 0.56, 0.5), (0.32, 0.74, 0), (0.12, 0.90, 0.5), (0, 1.10, 0)]
        )
        R = []
        for q, zz, sh in pr[:-1]:
            a = th + sh * 2 * math.pi / n
            R.append(np.stack([q * r * np.cos(a), q * r * np.sin(a), np.full(n, zz * h)], 1))
        V = np.concatenate(R + [np.array([[0, 0, pr[-1][1] * h]])])
        T = []
        E = set()
        for i in range(len(R) - 1):
            s0, s1 = pr[i][2], pr[i + 1][2]
            for q in range(n):
                a, b = i * n + q, i * n + (q + 1) % n
                c, d = (i + 1) * n + q, (i + 1) * n + (q + 1) % n
                if s1 > s0:
                    T += [(a, b, c), (b, d, c)]
                    E |= {(a, c), (b, c)}
                else:
                    T += [(a, b, d), (a, d, c)]
                    E |= {(a, c), (a, d)}
        L = (len(R) - 1) * n
        T += [(L + q, L + (q + 1) % n, len(V) - 1) for q in range(n)]
        E |= {(L + q, len(V) - 1) for q in range(n)}
        s.f.add(j, (V, np.array(T)), m, (x, y, z), hard=0, tint=None)
        s._flat()
        p = s.f.parts[-1]
        p['tint'][:] = np.repeat(g.uniform(0.62, 1.28, len(T)), 3)[:, None]
        if ribs is not None and r > 0.10:
            w = 0.013 if r < 0.5 else 0.017
            for a, b in E:
                s.add(tube([tuple(V[a] * 1.012), tuple(V[b] * 1.012)], w, 4), ribs, (x, y, z), flat=True, j=j)
        return s

    # ---- stone and timber volumes
    def box(s, m, x, y, z, sx, sy, sz, rz=0, bev=0.012, j='root', plain=False, **k):
        if not plain and sz <= 0.11 and z <= 0.065 and min(sx, sy) > 0.85 and not rz:  # old square plinths become broken paving
            st = s.pat(m) in (11, 16, 4) or GM[m][6] < 0.16
            return s.ground(m, x, y, z, sx / 2, sy / 2, sz, st)
        _House.box(s, m, x, y, z, sx, sy, sz, rz, bev, j)
        if plain or min(sx, sy) < 0.42 or sz < 0.30 or rz or s.pat(m) not in (11, 4, 14):
            return s
        g = s.rs()
        a, c = sx / 2, sy / 2
        lt, dk = tone(m, 1.10), tone(m, 0.78)
        for face, w in (('R', a), ('L', c)):  # stones that stand proud, and a battered foot
            blk = (x, y, a, c)
            n = int(w * 2 * sz * 9)
            for _ in range(n):
                u = g.uniform(-w + 0.12, w - 0.12)
                zz = g.uniform(0.12, sz - 0.10)
                ww, hh = g.uniform(0.05, 0.10), g.uniform(0.028, 0.045)
                k_ = 1.022 - 0.034 * zz / sz
                q = np.array(
                    [
                        (p * ww * (1 if d < 0.01 else 0.82), -d, r * hh * (1 if d < 0.01 else 0.78))
                        for d in (0, 0.020)
                        for p in (-1, 1)
                        for r in (-1, 1)
                    ]
                ) / [1.8, 1, 1.6]
                s.put((x, y, a * k_, c * k_), face, u, z + zz, hull(q), (lt, dk)[g.randint(2)], -0.004, j)
            for i in range(max(3, int(w * 2 / 0.17))):
                nn = max(3, int(w * 2 / 0.17))
                u = -w + (i + 0.5) * 2 * w / nn
                hh = 0.10 + 0.05 * g.uniform()
                ww = w / nn * 0.94
                s.put(
                    blk,
                    face,
                    u,
                    z,
                    hull(
                        np.array(
                            [(p * ww, -d, zz) for p in (-1, 1) for d, zz in ((0.060, 0), (0.060, hh * 0.45), (0.012, hh), (-0.02, 0), (-0.02, hh))]
                        )
                    ),
                    tone(m, round(g.uniform(0.72, 1.0), 1)),
                    0.004,
                    j,
                )
        if z < 0.12:
            for face, w in (('R', a), ('L', c)):
                for _ in range(int(w * 2 / 0.30 * s.STY['weeds'])):
                    u = g.uniform(-w, w)
                    (px, py, _z), _r = s.at((x, y, a, c), face, u, 0, 0.07)
                    s.weed(px, py, z, g.uniform(0.6, 1.15))
            if s.STY['ivy'] > g.uniform():
                f_ = ('R', 'L')[g.randint(2)]
                w = a if f_ == 'R' else c
                s.ivy(
                    (x, y, a * 1.0, c * 1.0),
                    f_,
                    (w - 0.10) * (1 if f_ == 'L' else -1) * (1 if g.uniform() < 0.7 else -1),
                    z,
                    min(sz * 0.85, 0.35 + 0.5 * g.uniform()),
                    0.20,
                )
        return s

    def crystal(s, x, y, z=0, n=5, h=0.35, r=0.05, c='#b48cff', e=2.0, seed=1, sp=0.10, j='root'):
        g = np.random.RandomState(abs(int(seed)) % 9999)
        m = GM(c, emit=0.12 + 0.05 * min(2.5, e), spec=1.7, rough=0.08, noise=0.06)
        for i in range(n):
            a = g.uniform(0, 6.28)
            q = sp * math.sqrt((i + 0.3) / n) * 1.2
            k = 1.1 - 0.6 * (i / n) + g.uniform(-0.1, 0.1)
            xtal(
                s,
                m,
                x + q * math.cos(a),
                y + q * math.sin(a),
                z - 0.03,
                r * 1.35 * max(0.6, k),
                h * 1.2 * k,
                int(g.randint(999)),
                a,
                g.uniform(4, 24) if i else g.uniform(0, 6),
                j=j,
            )
        return s

    def cyl(s, m, x, y, z, r, h, r2=None, seg=24, j='root', **k):
        if h <= 0.045 and r > 0.55 and z < 0.05:
            return s.ground(m, x, y, z, r * 0.90, r * 0.90, 0.03, s.pat(m) in (11, 14, 16, 4) or GM[m][6] < 0.16 or 1)
        if r < 0.16 or h < 0.30 or s.pat(m) not in (11, 4, 14):
            return _House.cyl(s, m, x, y, z, r, h, r2, seg, j=j)
        g = s.rs()
        rt = r * 0.95 if r2 is None else r2
        s.lathe(m, x, y, z, [(r * 1.13, 0), (r * 1.10, 0.05), (r * 1.0, 0.17), (r * 0.985, h * 0.5), (rt, h - 0.10), (rt, h)], 20, j=j, wall=True)
        lt, dk = tone(m, 1.10), tone(m, 0.78)
        for _ in range(int(r * h * 34)):
            a = R_(-135 + g.uniform(-88, 88))
            zz = g.uniform(0.16, h - 0.14)
            rr = r + (rt - r) * zz / h
            ww, hh = g.uniform(0.03, 0.055), g.uniform(0.018, 0.028)
            s.add(
                hull(
                    np.array(
                        [
                            (d, p * ww * (1 if d < 0.012 else 0.8), q * hh * (1 if d < 0.012 else 0.75))
                            for d in (0, 0.024)
                            for p in (-1, 1)
                            for q in (-1, 1)
                        ]
                    )
                ),
                (lt, dk)[g.randint(2)],
                (x + (rr - 0.006) * math.cos(a), y + (rr - 0.006) * math.sin(a), z + zz),
                (0, 0, math.degrees(a)),
                flat=True,
                j=j,
            )
        n = max(8, int(2 * math.pi * r / 0.115))
        [
            s.add(
                hull(
                    np.array([(d, p * 0.026, zz) for p in (-1, 1) for d, zz in ((0, -0.10), (0, 0.0), (0.050, 0), (0.050, -0.035), (0.020, -0.10))])
                ),
                lt,
                (x + rt * 0.98 * math.cos(a), y + rt * 0.98 * math.sin(a), z + h - 0.015),
                (0, 0, math.degrees(a)),
                flat=True,
                j=j,
            )
            for a in np.arange(n) / n * 2 * math.pi
            if math.cos(a + math.pi * 0.75) > -0.4
        ]
        s.lathe(
            tone(m, 1.04), x, y, z + h - 0.018, [(rt * 0.9, 0), (rt + 0.062, 0), (rt + 0.066, 0.028), (rt + 0.050, 0.050), (rt * 0.8, 0.052)], 14, j=j
        )
        if z < 0.15:
            [
                s.weed(x + (r * 1.16) * math.cos(a), y + (r * 1.16) * math.sin(a), z, g.uniform(0.6, 1.1))
                for a in R_(1.0) * (-135 + g.uniform(-85, 85, int(3 * s.STY['weeds'])))
            ]
        return s

    # ---- green things and broken ground
    def weed(s, x, y, z=0, k=1.0, c=None):
        g = s.rs()
        n = g.randint(6, 11)
        V = []
        T = []
        ti = []
        for i in range(n):
            a = g.uniform(0, 6.28)
            l = 0.085 * k * g.uniform(0.6, 1.4)
            q = g.uniform(0.25, 0.9)
            w = 0.010 * k
            d = np.array([math.cos(a), math.sin(a), 0])
            p = np.array([g.uniform(-0.03, 0.03) * k, g.uniform(-0.03, 0.03) * k, 0])
            sd = np.array([-d[1], d[0], 0]) * w
            o = len(V)
            V += [p - sd, p + sd, p + d * l * q * 0.5 + [0, 0, l * 0.75] + sd * 0.6, p + d * l * q + [0, 0, l * (1.15 - q * 0.5)]]
            T += [(o, o + 1, o + 2), (o + 2, o + 1, o), (o, o + 2, o + 3), (o + 3, o + 2, o)]
            ti += [0.55, 0.55, 1.0, 1.25]
        s.f.add('root', (np.array(V), np.array(T)), GM(c or GRASS[g.randint(3)], noise=0.12), (x, y, z), hard=0, tint=np.array(ti))
        fl = s.STY.get('flower')
        if fl and g.uniform() < 0.45:
            m = GM(fl[g.randint(len(fl))], noise=0, emit=0.12)
            [
                s.add(
                    hull(np.array([(0.017 * math.cos(a), 0.017 * math.sin(a), 0) for a in np.arange(5) * 1.257] + [(0, 0, 0.016)])),
                    m,
                    (x + g.uniform(-0.05, 0.05), y + g.uniform(-0.05, 0.05), z + 0.07 * k + g.uniform(0, 0.04)),
                    (g.uniform(-40, 40), g.uniform(-40, 40), 0),
                    flat=True,
                )
                for _ in range(3)
            ]
        return s

    def ivy(s, blk, face, u, z, h, w=0.2, c=None):
        g = s.rs()
        n = int(h * w * 900)
        V = []
        T = []
        ti = []
        pts = [(u + g.normal(0, 1) * w * 0.42 * (1 - 0.55 * q) + 0.10 * w * math.sin(q * 7), q) for q in g.uniform(0, 1, n) ** 1.25]
        for uu, q in pts:
            (px, py, pz), r = s.at(blk, face, uu, z + q * h, g.uniform(0.004, 0.034))
            R = rz_(r)
            sz = 0.030 * g.uniform(0.7, 1.35)
            a = g.uniform(-0.9, 0.9)
            dn = np.array([math.sin(a), -0.55, -math.cos(a) * 0.9])
            sd = np.array([math.cos(a), -0.1, math.sin(a)])
            o = len(V)
            P = np.array([px, py, pz])
            V += [P, P + R @ (dn * sz * 0.5 + sd * sz * 0.55), P + R @ (dn * sz * 1.2), P + R @ (dn * sz * 0.5 - sd * sz * 0.55)]
            T += [(o, o + 1, o + 2), (o, o + 2, o + 3), (o + 2, o + 1, o), (o + 3, o + 2, o)]
            ti += [g.uniform(0.55, 1.35)] * 4
        s.f.add('root', (np.array(V), np.array(T)), GM(c or s.STY['ivyc'], noise=0.15, freq=9), hard=0, tint=np.array(ti))
        return s

    def ground(s, m, x, y, z, rx_, ry_, h, stone=True):
        g = s.rs()
        sz = 0.15 if stone else 0.19
        c = [tone(m, q) for q in ((0.70, 0.82, 0.92, 1.0) if stone else (0.62, 0.72, 0.8, 0.88))]
        nx, ny = int(2 * rx_ / sz) + 1, int(2 * ry_ / sz) + 1
        e0, e1 = g.uniform(0, 9, 2)
        for i in range(nx + 1):
            for k_ in range(ny + 1):
                px, py = -rx_ + (i + 0.5 * (k_ % 2) + g.uniform(-0.13, 0.13)) * sz, -ry_ + (k_ + g.uniform(-0.13, 0.13)) * sz
                ex, ey = (rx_ - abs(px)) / sz, (ry_ - abs(py)) / sz
                e = min(ex, ey)
                if e < -0.3:
                    continue
                keep = 0.30 + 0.36 * e + 0.30 * math.sin(px * 4.1 + e0) * math.sin(py * 3.7 + e1)
                if g.uniform() > keep:
                    if stone and g.uniform() < 0.10 * s.STY['weeds']:
                        s.weed(x + px, y + py, 0, g.uniform(0.4, 0.8))
                    continue
                n = g.randint(5, 8)
                a0 = g.uniform(0, 6.28)
                t = np.arange(n) / n * 2 * math.pi
                q = sz * 0.60 * g.uniform(0.84, 1.12, n)
                P = np.c_[q * np.cos(a0 + t), q * np.sin(a0 + t)]
                hh = (max(0.018, min(h, 0.045)) * g.uniform(0.55, 1.2)) if stone else 0.008 + 0.006 * g.uniform()
                s.add(
                    hull(np.array([(a, b, 0) for a, b in P * 1.02] + [(a, b, hh) for a, b in P * 0.93])),
                    c[g.randint(4)],
                    (x + px, y + py, max(0, z - 0.03)),
                    flat=True,
                )
        return s

    def paving(s, m, r, z=0, sq=1.0, dens=1.0, seed=None, th=0.022, sz=0.13, door=None, hole=0.0):
        """loose slabs that thin out toward the edge, so the yard melts into the land"""
        g = s.rs()
        n = int((2 * r / sz))
        c = [tone(m, q) for q in (0.78, 0.9, 1.0, 1.1)]
        for i in range(n + 1):
            for j_ in range(n + 1):
                x, y = -r + (i + 0.5 * (j_ % 2) + g.uniform(-0.12, 0.12)) * sz, -r + (j_ + g.uniform(-0.12, 0.12)) * sz * 0.95
                q = max(abs(x), abs(y)) / r if sq > 0.5 else math.hypot(x, y) / r
                if q > 1 or q < hole or g.uniform() > dens * (1.25 - 1.25 * q**4 + 0.15 * math.sin(x * 5 + y * 3)):
                    continue
                k = g.randint(5, 7)
                a0 = g.uniform(0, 6.28)
                P = np.array(
                    [
                        (sz * 0.56 * g.uniform(0.86, 1.1) * math.cos(a0 + t), sz * 0.54 * g.uniform(0.86, 1.1) * math.sin(a0 + t))
                        for t in np.arange(k) / k * 2 * math.pi
                    ]
                )
                h = th * g.uniform(0.6, 1.3)
                s.add(hull(np.array([(a, b, 0) for a, b in P * 1.03] + [(a, b, h) for a, b in P * 0.92])), c[g.randint(4)], (x, y, z), flat=True)
        return s

    def rubble(s, m, x, y, z=0, n=6, r=0.2, sz=0.06):
        g = s.rs()
        [
            s.add(
                boulder(sz * g.uniform(0.5, 1.3), g.randint(999), (1, 1, 0.8), 10),
                tone(m, round(g.uniform(0.7, 1.05), 1)),
                (x + g.uniform(-r, r), y + g.uniform(-r, r), z + sz * 0.3),
                flat=True,
            )
            for _ in range(n)
        ]
        return s

    def corbels(s, m, blk, z, n=9, d=0.075, h=0.12, faces='RL'):
        """a machicolated overhang: brackets carrying a wall head"""
        x, y, hx, hy = blk
        for f_ in faces:
            w = hx if f_ == 'R' else hy
            for i in range(n + 1):
                u = -w + 0.03 + (2 * w - 0.06) * i / n
                s.put(
                    blk,
                    f_,
                    u,
                    z,
                    hull(
                        np.array([(p * 0.026, -q, zz) for p in (-1, 1) for q, zz in ((0, -h), (0, 0), (d, 0), (d, -h * 0.35), (d * 0.45, -h * 0.9))])
                    ),
                    tone(m, 1.08),
                    -0.004,
                )
        s.add(box(2 * (hx + d), 2 * (hy + d), 0.05, 0.012), tone(m, 1.02), (x, y, z + 0.025), flat=True)
        return s

    def buttress(s, m, blk, face, u, z, h, w=0.13, d=0.14):
        s.put(
            blk,
            face,
            u,
            z,
            hull(np.array([(p * w / 2, -q, zz) for p in (-1, 1) for q, zz in ((-0.02, 0), (d * 1.15, 0), (d, h * 0.52), (-0.02, h))])),
            m,
            0,
        )
        s.put(
            blk,
            face,
            u,
            z + h * 0.54,
            hull(
                np.array([(p * w * 0.62, -q, zz) for p in (-1, 1) for q, zz in ((-0.02, -0.02), (d * 1.14, -0.03), (d * 1.10, 0.01), (-0.02, 0.12))])
            ),
            tone(m, 1.12),
            0,
        )
        return s

    def thatch(s, m, x, y, z, L, W, H, axis='x', ov=0.12, end=None, j='root', th=0.09):
        """heavy straw roof, ragged at the eaves, with a sewn ridge"""
        g = s.rs()
        R = rz_(0 if axis == 'x' else 90)
        tr = lambda p: np.array([x, y, z]) + R @ np.array(p, float)
        ow = W / 2 + ov
        dz = -H * ov / (W / 2) * 0.85
        nx, ns = max(6, int((L + 2 * ov) / 0.07)), 9
        hl = L / 2 + ov
        V = []
        T = []
        sag = lambda q: -0.05 * min(1.2, L) * (1 - (q / hl) ** 2) + 0.012 * math.sin(q * 9)
        for sd in (1, -1):
            o = len(V)
            for i in range(nx + 1):
                q = -hl + 2 * hl * i / nx
                for k in range(ns + 1):
                    u = k / ns
                    b = 0.05 * math.sin(u * math.pi) * 1.1
                    V.append(tr((q * (1 - 0.03 * u), sd * (ow * (1 - u) + 0.0) + 0, dz * (1 - u) + (H + sag(q)) * u + b + g.uniform(-0.008, 0.008))))
            for i in range(nx):
                for k in range(ns):
                    a = o + i * (ns + 1) + k
                    t = [(a, a + ns + 1, a + ns + 2), (a, a + ns + 2, a + 1)]
                    T += t if (sd < 0) == (True) else [q[::-1] for q in t]
        s.f.add(j, (np.array(V), np.array(T)), m, hard=0)
        s.f.parts[-1]['N'] = None if 0 else s.f.parts[-1].get('N')
        V = []
        T = []
        ti = []

        def blade(p, d, l, w):
            o = len(V)
            d = unit(np.array(d, float))
            sd = unit(np.cross(d, [0, 0, 1.0])) * w
            V.extend([p - sd, p + sd, p + d * l])
            T.extend([(o, o + 1, o + 2), (o + 2, o + 1, o)])
            ti.extend([g.uniform(0.6, 1.25)] * 3)

        e = R @ np.array([1.0, 0, 0])
        for sd in (1, -1):
            o_ = R @ np.array([0, sd * 1.0, 0])
            for u in np.r_[np.zeros(int(L * 46)), g.uniform(0.10, 0.95, int(L * W * 70))]:
                q = g.uniform(-hl, hl)
                p = tr((q, sd * ow * (1 - u) * 1.0, dz * (1 - u) + (H + sag(q)) * u + 0.05 * math.sin(u * math.pi) + 0.012))
                sl = np.array([0, 0, -(H - dz) / ow])
                blade(
                    p,
                    o_ + sl + e * g.uniform(-0.16, 0.16) + np.array([0, 0, 0.10 if u > 0 else -0.25]),
                    g.uniform(0.09, 0.17) if u > 0 else g.uniform(0.06, 0.13),
                    0.011,
                )
            for side in (-1, 1):
                for u in g.uniform(0, 1, int(W * 30)):
                    p = tr((side * hl, sd * ow * (1 - u), dz * (1 - u) + (H + sag(hl)) * u + 0.05 * math.sin(u * math.pi)))
                    blade(p, side * e * 0.7 + o_ * 0.5 + np.array([0, 0, -0.9]), g.uniform(0.05, 0.10), 0.011)
        s.f.add(j, (np.array(V), np.array(T)), m, hard=0, tint=np.array(ti))
        rp = GM('#6b4a26', noise=0.2)
        n = max(3, int(L / 0.16))
        s.add(tube([tuple(tr((q, 0, H + sag(q) + 0.03))) for q in np.linspace(-hl - 0.02, hl + 0.02, 8)], 0.040, 6), tone(m, 0.86), flat=True, j=j)
        [
            s.add(
                tube(
                    [tuple(tr((q - 0.05 * k, sd * 0.22 * ow, (H + sag(q)) * 0.80 + 0.045))) for sd, k in ((-1, 1), (0, 0))]
                    + [tuple(tr((q, 0, H + sag(q) + 0.075)))]
                    + [tuple(tr((q + 0.05, 0.22 * ow, (H + sag(q)) * 0.80 + 0.045)))],
                    0.011,
                    4,
                ),
                rp,
                flat=True,
                j=j,
            )
            for q in np.linspace(-hl + 0.08, hl - 0.08, n)
        ]
        if end is not None:
            for side in (-1, 1):
                q = side * (L / 2 + 0.005)
                P = [tr((q, -W / 2, 0)), tr((q, W / 2, 0)), tr((q, 0, H - 0.03))]
                o = np.array(P)
                s.add((np.concatenate([o, o]), [(0, 1, 2), (5, 4, 3)]), end, flat=True, j=j)
        return s

    # ---- openings
    def slit(s, blk, face, u, z, h=0.20, fr=None, d=0.0):
        s.put(blk, face, u, z - 0.02, slab([(-0.040, 0), (0.040, 0), (0.040, h + 0.04), (-0.040, h + 0.04)], 0.018), fr, d)
        return s.put(blk, face, u, z, slab([(-0.014, 0), (0.014, 0), (0.014, h), (-0.014, h)], 0.022), GM('#15110e', noise=0), d)

    def flag(s, m, *a, **k):
        return _House.flag(s, m, *a, **k)


# ---- crystals, building site, rubble
def flatface(b, V, T, m, loc=(0, 0, 0), j='root', lo=0.70, hi=1.28, seed=0, keep=0):
    V = np.array(V, float)
    T = np.array(T)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    g = np.random.RandomState(seed)
    d = {}
    tv = [d.setdefault(tuple(np.round(q * 5).astype(int)), g.uniform(lo, hi)) for q in n]
    b.f.add(j, (V, T), m, loc, hard=0)
    b._flat()
    b.f.parts[-1]['tint'][:] = np.repeat(tv, 3)[:, None]
    return b


def leanm(a, t):
    return rz(math.degrees(a)) @ ry(t) @ rz(-math.degrees(a))


def xtal(b, m, x, y, z, r, h, seed=0, az=0, t=0, n=6, j='root', tip=0.34, sink=0.0):
    """one crystal: six uneven faces, a chisel tip"""
    g = np.random.RandomState(seed * 7 + 3)
    a0 = g.uniform(0, 6.28)
    an = a0 + np.arange(n) * 2 * math.pi / n + g.uniform(-0.14, 0.14, n)
    P = [(r * q * math.cos(a), r * q * math.sin(a), h * u - sink) for u, q in ((0, 0.88), (0.10, 1.04)) for a in an] + [
        (r * 0.90 * math.cos(a), r * 0.90 * math.sin(a), h * (1 - tip) + g.uniform(-0.09, 0.10) * h) for a in an
    ]
    q = g.uniform(-0.30, 0.30, 4) * r
    P += [(q[0], q[1], h), (q[0] + q[2] * 1.2, q[1] + q[3] * 1.2, h * 0.965)]
    V, T = hull(np.array(P))
    return flatface(b, V @ leanm(az, t).T, T, m, (x, y, z), j, seed=seed)


def chunk(g, s, kind):
    if kind == 0:
        return boulder(s, g.randint(9999), (1, 1, 0.75), 11)
    if kind == 1:
        return box(s * g.uniform(2.6, 4.4), s * 0.55, s * 0.45, 0.004)
    if kind == 2:
        return box(s * 1.8, s * 1.1, s * 0.7, 0.008)
    return box(s * 1.7, s * 1.7, s * 0.22, 0.004)


def foundation(n, k):
    """pegs and string, then timber and dressed stone, then a scaffold"""
    b = House('fd%d%d' % (n, k))
    h = n / 2 - 0.10
    wd = GM(WOOD, pat='grain', scale=14, col2='#4a2f18', noise=0.2)
    dk = GM(WOODD, noise=0.2)
    br = GM('#d9a62a', noise=0.18, freq=7)
    st = GM('#a9a494', noise=0.18, freq=7)
    rp = GM('#e6dcc0', noise=0.05)
    g = np.random.RandomState(n * 7 + 3)
    P = [(-h, -h), (h, -h), (h, h), (-h, h)]
    H = 0.34
    b.ground(GM('#8a7448', noise=0.3), 0, 0, 0, h * 0.96, h * 0.96, 0.02, False) if n > 1 else None
    for x, y in P:
        b.add(tube([(x, y, 0), (x + 0.01, y, H)], 0.030, 5), wd, flat=True)
        b.lathe(PC(0.84), x, y, H - 0.10, [(0.030, 0), (0.042, 0), (0.042, 0.06), (0.030, 0.06)], 7)
    for (a, c), (d, e) in zip(P, P[1:] + P[:1]):
        b.add(tube([(a, c, H - 0.14), ((a + d) / 2, (c + e) / 2, H - 0.19), (d, e, H - 0.14)], 0.007, 3), rp, flat=True)
    q = h * 0.62
    m_ = 2 + k * 2 + n
    for i in range(m_):
        x, y = g.uniform(-q, q), g.uniform(-q, q)
        (
            [
                b.box(
                    (br, st)[(i + j) % 2], x + 0.10 * (j % 3) - 0.10, y + 0.02 * (j // 3), 0.055 * (j // 3), 0.095, 0.055, 0.050, rz=g.uniform(-9, 9)
                )
                for j in range(3 + k * 3)
            ]
            if i % 2
            else b.logs(x, y, 0, 2, 0.36 + 0.05 * n, 0.035, g.uniform(0, 180))
        )
    if k >= 1:
        for _ in range(2 * n):
            x, y = g.uniform(-q, q), g.uniform(-q, q)
            b.add(box(0.45 + 0.08 * n, 0.05, 0.022), wd, (x, y, 0.03 + g.uniform(0, 0.04)), (0, 0, g.uniform(0, 180)), flat=True)
        for i, s in enumerate(((0, -1), (-1, 0))):
            L = h * 1.2
            [
                b.box(
                    (st, br)[(j + r) % 2],
                    s[0] * h * 0.72 + (0 if s[0] else -L / 2 + (j + 0.5 * (r % 2)) * 0.14),
                    s[1] * h * 0.72 + (0 if s[1] else -L / 2 + (j + 0.5 * (r % 2)) * 0.14),
                    0.06 * r,
                    0.13 if s[1] else 0.07,
                    0.07 if s[1] else 0.13,
                    0.056,
                )
                for r in range(2 + k)
                for j in range(int(L / 0.14))
            ]
    if k >= 2:
        T = 0.55 + 0.10 * n
        pq = [(-h * 0.8, -h * 0.8), (h * 0.8, -h * 0.8), (h * 0.8, h * 0.8), (-h * 0.8, h * 0.8)]
        [b.add(tube([(x, y, 0), (x, y, T)], 0.024, 5), dk, flat=True) for x, y in pq]
        for (a, c), (d, e) in zip(pq, pq[1:] + pq[:1]):
            b.add(tube([(a, c, T * 0.9), (d, e, T * 0.9)], 0.020, 4), wd, flat=True)
            b.add(tube([(a, c, 0.05), (d, e, T * 0.85)], 0.014, 4), wd, flat=True)
        [b.add(box(h * 1.6, 0.07, 0.02), wd, (0, -h * 0.8 + 0.08 * i, T * 0.92), flat=True) for i in range(3)]
    return b


def ruin(mats, n):
    """what is left of a building n tiles wide: a heap of its own materials (3 to 5 of them), for the rubble picture"""
    b = House('ruin%d' % n)
    g = np.random.RandomState(n * 11 + 3)
    r = n / 2 - 0.12
    for i in range(int(16 + 20 * n * n * 0.55)):
        a = g.uniform(0, 6.28)
        q = r * math.sqrt(g.uniform())
        s = g.uniform(0.035, 0.095) * (1.15 if n > 2 else 1)
        kd = g.choice([0, 0, 1, 2, 3])
        z = max(0, (1 - q / r) * 0.16 * n * 0.35) * g.uniform(0, 1)
        b.add(
            chunk(g, s, kd),
            mats[g.randint(len(mats))],
            (q * math.cos(a), q * math.sin(a), z + s * 0.3),
            (g.uniform(-30, 30), g.uniform(-30, 30), g.uniform(0, 180)),
            flat=True,
        )
    for _ in range(n * 2):
        a = g.uniform(0, 6.28)
        b.weed(r * 0.95 * math.cos(a), r * 0.95 * math.sin(a), 0, g.uniform(0.5, 1.0))
    b.ground(GM('#6a6052', noise=0.3), 0, 0, 0, r * 0.9, r * 0.9, 0.015, False)
    return b
