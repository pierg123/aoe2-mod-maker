"""Figures: bodies sculpted from simple shapes or grown from a human base, jointed, and painted in the game's view.
Everything is measured in tiles: 1.0 is the edge of a tile, a soldier is about 0.95 high. x points forward, y to the left, z up. Angles are in degrees.
"""

import numpy as np, ctypes, math, gzip, json, os, functools, subprocess, sys, tempfile, hashlib, stat, platform
from concurrent.futures import ThreadPoolExecutor
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))


def own_folder(name):
    """A folder for what these scripts keep, which only this user can write to: ~/.cache/<name>, or a folder of this user's own in the temp folder.
    Not the temp folder itself: on a computer with several users somebody else could put a file of theirs there under the name that is looked for."""
    me = os.getuid() if hasattr(os, 'getuid') else None
    temp = os.path.join(tempfile.gettempdir(), f'aoe2_{me}')
    for base in (os.path.join(os.path.expanduser('~'), '.cache'), temp):
        d = os.path.join(base, name)
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            for x in [d, temp] if base == temp else [d]:
                s = os.lstat(x)
                if not stat.S_ISDIR(s.st_mode) or (me is not None and s.st_uid != me):
                    raise OSError(x + ' is not a folder of this user')
                if s.st_mode & 0o022:
                    os.chmod(x, 0o700)
            return d
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=f'aoe2_{name}_')


BODIES = os.environ.get('AOE2_BODIES') or own_folder('aoe2_bodies')
BUILT = own_folder('aoe2_build')
PX = 96 / math.sqrt(2)
R_ = math.radians
VP = ctypes.c_void_p
MPFB = 'https://raw.githubusercontent.com/makehumancommunity/mpfb2/894957c40086d0751655c05fd75554014d186503/src/mpfb/data/'


def data(p):
    """a file of MakeHuman's body data (free of rights, CC0). Fetched from GitHub the first time a person is drawn, then kept in BODIES"""
    f = os.path.join(BODIES, p)
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        t = f + f'.{os.getpid()}'
        try:
            subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', t, MPFB + p], check=True)
        except (OSError, subprocess.CalledProcessError):
            import urllib.request

            urllib.request.urlretrieve(MPFB + p, t)
        os.replace(t, f)
    return f


def cpu():
    """a word for this processor. What -march=native has built must not be loaded on another kind, and BUILT can outlive the machine"""
    try:
        with open('/proc/cpuinfo') as f:
            t = next(l for l in f if l.startswith(('flags', 'Features')))
    except (OSError, StopIteration):
        t = platform.machine() + platform.processor()
    return hashlib.md5(t.encode()).hexdigest()[:6]


def lib(n):
    """compiles a C++ file of this folder once and loads it. The result lies in BUILT, a folder of this user's own, because this folder may be read-only"""
    f = f'{HERE}/{n}.cpp'
    o = os.path.join(BUILT, f'{n}_{hashlib.md5(open(f, "rb").read()).hexdigest()[:10]}_{cpu()}.so')
    if not os.path.exists(o):
        subprocess.run(['g++', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', o + f'.{os.getpid()}', f], check=True)
        os.replace(o + f'.{os.getpid()}', o)
    return ctypes.CDLL(o)


LP, LF = lib('paint'), lib('fast')
SUN_SH = np.array([-0.40, 0.25])


def cp(a):
    return a.ctypes.data_as(VP)


def rx(a):
    c, s = math.cos(R_(a)), math.sin(R_(a))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(R_(a)), math.sin(R_(a))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(R_(a)), math.sin(R_(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def eul(r):
    return rz(r[2]) @ ry(r[1]) @ rx(r[0])


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


def rmin(a, b):  # smallest rotation taking direction a to b
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float))
    v = np.cross(a, b)
    c = a @ b
    if c < -0.9999:
        return rx(180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def sst(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(h):
    if isinstance(h, str):
        h = h.lstrip('#')
        h = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in h)


# ---------------------------------------------------------------- materials: one row of 24 numbers each
PAT = dict(
    plain=0,
    bands=1,
    panels=2,
    spots=3,
    cracks=4,
    grain=5,
    tiger=6,
    mail=7,
    quilt=8,
    stripes=9,
    split=10,
    brick=11,
    planks=12,
    boards=13,
    rubble=14,
    thatch=15,
    flags=16,
)
LV = [2]  # rank being drawn: 0 raw, 1 trained, 2 as designed, 3 elite


class Mats(list):
    def __call__(
        s,
        col,
        col2=None,
        pat='plain',
        scale=10,
        q=0,
        noise=0.10,
        freq=9,
        metal=0,
        rough=0.7,
        spec=0.3,
        pc=0,
        emit=0,
        bump=0,
        rim=1,
        wrap=0.15,
        stretch=1.0,
    ):
        c = lin(col)
        c2 = lin(col2) if col2 else tuple(x * 0.45 for x in c)
        r = (*c, *c2, noise, freq, PAT[pat], scale, q, metal, rough, spec, pc, emit, bump, rim, wrap, stretch, 0, 0, 0, 0)
        if r in s:
            return s.index(r)
        s.append(r)
        return len(s) - 1

    def pc(s, v=0.56, **k):
        return s((v, v, v), **{'pc': 1, 'noise': 0.06, 'rough': 0.75, 'spec': 0.15, 'col2': (v * 0.72, v * 0.72, v * 0.72), **k})

    def metal(s, col, **k):
        if LV[0] < 2 and not k.pop('keep', 0):
            q = (0.66, 0.86)[LV[0]]
            h = col.lstrip('#') if isinstance(col, str) else None
            col = tuple((int(h[i : i + 2], 16) / 255 if h else col[i // 2]) * q for i in (0, 2, 4))
            k = {**k, 'rough': min(0.6, k.get('rough', 0.38) + (0.16, 0.06)[LV[0]])}
        k.pop('keep', 0)
        return s(col, **{'metal': 1, 'rough': 0.38, 'spec': 1.0, 'noise': 0.10, 'freq': 14, **k})


# ---------------------------------------------------------------- human base mesh (MakeHuman, CC0)
J = ['root', 'hips', 'spine', 'chest', 'neck', 'head', 'shL', 'elL', 'haL', 'shR', 'elR', 'haR', 'hpL', 'knL', 'ftL', 'hpR', 'knR', 'ftR']
PAR = dict(
    root=None,
    hips='root',
    spine='hips',
    chest='spine',
    neck='chest',
    head='neck',
    shL='chest',
    elL='shL',
    haL='elL',
    shR='chest',
    elR='shR',
    haR='elR',
    hpL='hips',
    knL='hpL',
    ftL='knL',
    hpR='hips',
    knR='hpR',
    ftR='knR',
)


def _b2j(b):
    s = b[-1].upper() if b[-2:] in ('_l', '_r') else ''
    n = b[:-2] if s else b
    return {
        'Root': 'hips',
        'pelvis': 'hips',
        'spine_01': 'spine',
        'spine_02': 'spine',
        'spine_03': 'chest',
        'clavicle': 'chest',
        'neck_01': 'neck',
        'head': 'head',
        'upperarm': 'sh' + s,
        'lowerarm': 'el' + s,
        'thigh': 'hp' + s,
        'calf': 'kn' + s,
        'foot': 'ft' + s,
        'ball': 'ft' + s,
    }.get(n, 'ha' + s)


@functools.lru_cache(None)
def base():
    f = os.path.join(BODIES, 'base.npz')
    if not os.path.exists(f):
        V = []
        G = {}
        g = None
        for l in open(data('3dobjs/base.obj')):
            if l[:2] == 'v ':
                V.append([float(x) for x in l.split()[1:4]])
            elif l[:2] == 'g ':
                g = l.split()[1]
            elif l[:2] == 'f ':
                G.setdefault(g, []).append([int(t.split('/')[0]) - 1 for t in l.split()[1:]])
        tri = lambda q: np.array([(p[0], p[i], p[i + 1]) for p in q for i in range(1, len(p) - 1)], int)
        o = {'V': np.array(V)}
        for g, q in G.items():
            if g.startswith('joint'):
                o[g] = np.unique(np.array([i for p in q for i in p]))
            elif g in ('body', 'helper-tights', 'helper-skirt', 'helper-hair', 'helper-l-eye', 'helper-r-eye'):
                o['F_' + g] = tri(q)
        w = json.load(open(data('rigs/standard/weights.game_engine.json')))['weights']
        names = sorted(w)
        W = np.zeros((len(V), len(names)), np.float32)
        for i, n in enumerate(names):
            for a, b in w[n]:
                W[a, i] = b
        o['W'] = W
        o['names'] = np.array(names)
        np.savez_compressed(f, **o)
    return dict(np.load(f, allow_pickle=False))


@functools.lru_cache(None)
def target(n):
    r = np.array([[float(x) for x in l.split()] for l in gzip.open(data('targets/' + n + '.target.gz'), 'rt') if l.strip() and l[0] != '#']).reshape(
        -1, 4
    )
    return r[:, 0].astype(int), r[:, 1:4]


def human(male=1.0, age='young', muscle=0.6, weight=0.5, ideal=0.6, extra=()):
    B = base()
    V = B['V'].copy()

    def add(n, k):
        if abs(k) > 1e-3:
            i, d = target(n)
            V[i] += d * k

    mu = [('minmuscle', max(0, 1 - 2 * muscle)), ('averagemuscle', 1 - abs(2 * muscle - 1)), ('maxmuscle', max(0, 2 * muscle - 1))]
    we = [('minweight', max(0, 1 - 2 * weight)), ('averageweight', 1 - abs(2 * weight - 1)), ('maxweight', max(0, 2 * weight - 1))]
    for g, gk in (('male', male), ('female', 1 - male)):
        add(f'macrodetails/caucasian-{g}-{age}', gk)
        for a, x in mu:
            for b, y in we:
                add(f'macrodetails/universal-{g}-{age}-{a}-{b}', gk * x * y)
                if ideal and age != 'baby':
                    add(f'macrodetails/proportions/{g}-{age}-{a}-{b}-idealproportions', gk * x * y * ideal)
    for n, k in dict(extra).items():
        add(n, k)
    return V


def tnorm(V, T):
    N = np.zeros_like(V, dtype=np.float32)
    v = np.ascontiguousarray(V, np.float32)
    t = np.ascontiguousarray(T, np.int32)
    LP.vnormals(cp(v), len(v), cp(t), len(t), cp(N))
    return N.astype(float)


def smooth(V, T, n=3, lam=0.5, mask=None):
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    E = np.concatenate([E, E[:, ::-1]])
    c = np.bincount(E[:, 0], minlength=len(V))[:, None]
    V = V.copy()
    for _ in range(n):
        s = np.stack([np.bincount(E[:, 0], V[E[:, 1], k], len(V)) for k in range(3)], 1)
        m = np.where(c > 0, s / np.maximum(c, 1), V)
        d = lam * (m - V)
        V += d if mask is None else d * mask[:, None]
    return V


def loops(T):  # ordered boundary loops
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    s = set(map(tuple, E.tolist()))
    nx = {a: b for a, b in s if (b, a) not in s}
    out = []
    while nx:
        a, b = nx.popitem()
        L = [a]
        while b in nx:
            L.append(b)
            b = nx.pop(b)
        if b == a:
            out.append(L)
    return out


def clip(V, T, A, f):
    """cut a mesh where field f crosses 0, keeping f<=0; A = dict of per-vertex arrays"""
    ins = f <= 0
    c = ins[T].sum(1)
    keep = [T[c == 3]]
    nv = len(V)
    ek = {}
    new = []

    def ev(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in ek:
            ek[k] = nv + len(new)
            new.append((a, b, f[a] / (f[a] - f[b])))
        return ek[k]

    ex = []
    for t in T[(c == 1) | (c == 2)].tolist():
        q = [ins[i] for i in t]
        if sum(q) == 1:
            i = q.index(True)
            a, b, c_ = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            ex.append((a, ev(a, b), ev(a, c_)))
        else:
            i = q.index(False)
            a, b, c_ = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            p, r = ev(b, a), ev(c_, a)
            ex += [(b, c_, p), (p, c_, r)]
    T2 = np.concatenate(keep + ([np.array(ex, int)] if ex else []))
    if new:
        n = np.array(new)
        a, b, u = n[:, 0].astype(int), n[:, 1].astype(int), n[:, 2][:, None]
        cat = lambda X: np.concatenate([X, X[a] * (1 - u) + X[b] * u]) if X.ndim > 1 else np.concatenate([X, X[a] * (1 - u[:, 0]) + X[b] * u[:, 0]])
    else:
        cat = lambda X: X
    A = {k: cat(x) for k, x in {**A, 'V': V}.items()}
    us = np.unique(T2)
    mp = -np.ones(nv + len(new), int)
    mp[us] = np.arange(len(us))
    return {k: x[us] for k, x in A.items()}, mp[T2]


def top4(W):
    i = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, i, 1)
    return i, w / np.maximum(w.sum(1, keepdims=True), 1e-9)


def tris(F):
    return np.array([(p[0], p[i], p[i + 1]) for p in F for i in range(1, len(p) - 1)], int).reshape(-1, 3)


def sharpen(V, T, ang=42):
    """split vertices along hard edges so flat faces shade flat"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    m = len(T)
    cid = lambda t, k: t * 3 + k
    ed = {}
    I = []
    Jx = []
    ca = math.cos(R_(ang))
    for t in range(m):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]
            key = (min(a, b), max(a, b))
            if key in ed:
                t2, k2 = ed[key]
                if n[t] @ n[t2] > ca:
                    for v in (a, b):
                        I.append(cid(t, k if T[t, k] == v else (k + 1) % 3))
                        Jx.append(cid(t2, k2 if T[t2, k2] == v else (k2 + 1) % 3))
            else:
                ed[key] = (t, k)
    c = connected_components(coo_matrix((np.ones(len(I)), (I, Jx)), (m * 3, m * 3)), False)[1]
    u, first, inv = np.unique(c, return_index=True, return_inverse=True)
    vi = T.reshape(-1)[first]
    return vi, inv.reshape(-1, 3)


def nz(V, f=8.0, seed=0.0, sz=1.0):
    v = np.ascontiguousarray(V, np.float32)
    o = np.zeros(len(v), np.float32)
    LP.noise3(cp(v), len(v), ctypes.c_float(f), ctypes.c_float(sz), ctypes.c_float(seed), cp(o))
    return o.astype(float)


# ---------------------------------------------------------------- figure
class Fig:
    def __init__(s, body=None, prop=None, grip=(1, 1), height=1.0, human_=True):
        s.M = Mats()
        s.parts = []
        s.jn = list(J)
        s.par = dict(PAR)
        s.pose_fix = {}
        p = dict(head=1.18, hand=1.28, foot=1.12, leg=0.96, torso=1.0, arm=1.0, shoulder=1.06, girth=1.0, limb=1.08)
        p.update(prop or {})
        s.p = p
        s.hidden = None
        if not human_:
            s.P = {'root': np.zeros(3)}
            s.O = {'root': np.zeros(3)}
            s.jn = ['root']
            s.par = {'root': None}
            s.Bi = {}
            return
        B = base()
        V = human(**(body or {}))[:, [2, 0, 1]]
        b = V[:13380]
        k = height / (b[:, 2].max() - b[:, 2].min())
        V = V * k
        V[:, 2] -= V[:13380, 2].min()
        g = lambda n: V[B['joint-' + n]].mean(0)
        s.k = k
        s.V0 = V
        Q = {}
        Q['hips'] = (g('l-upper-leg') + g('r-upper-leg')) / 2
        Q['spine'] = g('spine-3')
        Q['chest'] = g('spine-2')
        Q['neck'] = g('neck')
        Q['head'] = g('head')
        for a, c in (('L', 'l-'), ('R', 'r-')):
            Q['sh' + a] = g(c + 'shoulder')
            Q['el' + a] = g(c + 'elbow')
            Q['ha' + a] = g(c + 'hand')
            Q['hp' + a] = g(c + 'upper-leg')
            Q['kn' + a] = g(c + 'knee')
            Q['ft' + a] = g(c + 'ankle')
        W = np.zeros((len(V), len(J)))
        for i, n in enumerate(B['names']):
            W[:, J.index(_b2j(str(n)))] += B['W'][:, i]
        W /= W.sum(1, keepdims=True)
        s.jw = W
        if grip:
            s._fist(B, V, g, grip)
        Rb = {n: np.eye(3) for n in J}
        dn = np.array([0, 0, -1.0])
        for a, c in (('L', 'l-'), ('R', 'r-')):
            d1, d2, d3 = Q['el' + a] - Q['sh' + a], Q['ha' + a] - Q['el' + a], g(c + 'finger-3-1') - Q['ha' + a]
            Rb['sh' + a] = rmin(dn, d1)
            Rb['el' + a] = rmin(d1, d2) @ Rb['sh' + a]
            Rb['ha' + a] = rmin(d2, d3) @ Rb['el' + a]
            d1, d2 = Q['kn' + a] - Q['hp' + a], Q['ft' + a] - Q['kn' + a]
            Rb['hp' + a] = rmin(dn, d1)
            Rb['kn' + a] = rmin(d1, d2) @ Rb['hp' + a]
        S = {n: np.ones(3) for n in J}
        t, L, ar, sw, gi, li = p['torso'], p['leg'], p['arm'], p['shoulder'], p['girth'], p['limb']
        S['hips'] = np.array([gi, gi, 1])
        S['spine'] = np.array([gi, gi, t])
        S['chest'] = np.array([gi * (1 + (sw - 1) * 0.6), sw * gi, t])
        S['neck'] = np.array([li, li, 1]) * 1.04
        S['head'] = np.ones(3) * p['head']
        for a in 'LR':
            S['sh' + a] = np.array([li, li, ar]) * 1.0
            S['el' + a] = np.array([li * 1.06, li * 1.06, ar])
            S['ha' + a] = np.ones(3) * p['hand']
            S['hp' + a] = np.array([li, li, L])
            S['kn' + a] = np.array([li, li, L])
            S['ft' + a] = np.ones(3) * p['foot']
        s.S = S
        d = lambda a, b: np.linalg.norm(Q[a] - Q[b])
        O = {'root': np.zeros(3)}
        O['spine'] = (Q['spine'] - Q['hips']) * np.array([1, 1, 1])
        O['chest'] = (Q['chest'] - Q['spine']) * np.array([1, 1, t])
        O['neck'] = (Q['neck'] - Q['chest']) * np.array([1, 1, t])
        O['head'] = Q['head'] - Q['neck']
        for a in 'LR':
            O['sh' + a] = (Q['sh' + a] - Q['chest']) * np.array([1, sw * gi, t])
            O['el' + a] = np.array([0, 0, -d('el' + a, 'sh' + a) * ar])
            O['ha' + a] = np.array([0, 0, -d('ha' + a, 'el' + a) * ar])
            O['hp' + a] = (Q['hp' + a] - Q['hips']) * np.array([1, gi, 1])
            O['kn' + a] = np.array([0, 0, -d('kn' + a, 'hp' + a) * L])
            O['ft' + a] = np.array([0, 0, -d('ft' + a, 'kn' + a) * L])
        an = Q['ftL'][2] * p['foot']
        O['hips'] = np.array([0, 0, an - O['ftL'][2] - O['knL'][2] - O['hpL'][2]])
        s.O = O
        s.P = {}
        for n in s.jn:
            s.P[n] = O[n] + (s.P[s.par[n]] if s.par[n] else 0)
        s.Bi = {}
        for n in J:
            q = Q.get(n, np.zeros(3))
            A = np.eye(4)
            A[:3, :3] = np.diag(S[n]) @ Rb[n].T
            A[:3, 3] = -A[:3, :3] @ q
            s.Bi[n] = A
        s.C = s._skin_np(V, W, {n: np.eye(3) for n in J})
        s.NR = tnorm(V, B['F_body'])
        s.H = s.C[:13380, 2].max()
        P = s.P
        C = s.C
        s.aw = {a: W[:, [J.index(x + a) for x in ('sh', 'el', 'ha')]].sum(1) for a in 'LR'}
        s.lw = {a: W[:, [J.index(x + a) for x in ('hp', 'kn', 'ft')]].sum(1) for a in 'LR'}
        s.hw = W[:, [J.index('neck'), J.index('head')]].sum(1)
        s.headw = W[:, J.index('head')]

        def param(top, mid, end, z, l3):
            d1 = top - z
            a1 = top - mid
            a2 = mid - end
            return np.where(d1 < a1, d1 / a1, np.where(d1 < a1 + a2, 1 + (d1 - a1) / a2, 2 + (d1 - a1 - a2) / l3))

        s.ua = np.maximum(
            np.where(s.aw['L'] > 0.05, param(P['shL'][2], P['elL'][2], P['haL'][2], C[:, 2], 0.09), -3),
            np.where(s.aw['R'] > 0.05, param(P['shR'][2], P['elR'][2], P['haR'][2], C[:, 2], 0.09), -3),
        )
        s.ul = np.maximum(
            np.where(s.lw['L'] > 0.05, param(P['hpL'][2], P['knL'][2], P['ftL'][2], C[:, 2], an), -3),
            np.where(s.lw['R'] > 0.05, param(P['hpR'][2], P['knR'][2], P['ftR'][2], C[:, 2], an), -3),
        )
        s.arm = np.maximum(s.aw['L'], s.aw['R'])
        s.leg = np.maximum(s.lw['L'], s.lw['R'])
        s.bf = np.full(len(V), 9.0)
        e = B['F_helper-l-eye']
        s.eyeL = C[np.unique(e)].mean(0)
        s.eyer = np.ptp(C[np.unique(e)], 0).max() / 2
        s.gr = {
            a: np.mean(
                [
                    s.C[:13380][(B['W'][:13380, [str(n) for n in B['names']].index(f + a.lower())] > 0.6)].mean(0)
                    for f in ('middle_02_', 'ring_02_', 'middle_03_', 'index_02_')
                ],
                0,
            )
            - P['ha' + a]
            + np.array([0, -0.006 if a == 'L' else 0.006, 0.010])
            for a in 'LR'
        }
        hd = s.headw[:13380] > 0.6
        h = C[:13380][hd] - P['head']
        s.hd = dict(
            top=h[:, 2].max(), front=h[:, 0].max(), back=h[:, 0].min(), side=np.abs(h[:, 1]).max(), chin=h[:, 2].min(), eye=s.eyeL - P['head']
        )
        q = np.abs(h[:, 2] - (s.hd['eye'][2] + 0.03 * k * 10 * p['head'])) < 0.012
        s.hd['brow'] = (h[q][:, 0].max(), h[q][:, 0].min(), np.abs(h[q][:, 1]).max())

    def _fist(s, B, V, g, grip):
        W = B['W']
        nm = [str(n) for n in B['names']]
        for a, c, on in (('l', 'l-', grip[0]), ('r', 'r-', grip[1])):
            if not on:
                continue
            kn = g(c + 'finger-2-1') - g(c + 'finger-5-1')
            ax = unit(kn) * (-1 if a == 'l' else 1)
            w0 = V.copy()
            for f, fn in ((2, 'index'), (3, 'middle'), (4, 'ring'), (5, 'pinky'), (1, 'thumb')):
                M = np.eye(4)
                for j, an in enumerate((58, 82, 55) if f > 1 else (18, 30, 30)):
                    q = g0(B, w0, f'{c}finger-{f}-{j+1}')
                    axx = (
                        ax
                        if f > 1
                        else unit(
                            np.cross(
                                g0(B, w0, f'{c}finger-1-3') - g0(B, w0, f'{c}finger-1-1'), g0(B, w0, f'{c}finger-3-1') - g0(B, w0, f'{c}finger-1-1')
                            )
                        )
                    )
                    K = np.array([[0, -axx[2], axx[1]], [axx[2], 0, -axx[0]], [-axx[1], axx[0], 0]])
                    th = R_(an * on)
                    Rr = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
                    A = np.eye(4)
                    A[:3, :3] = Rr
                    A[:3, 3] = q - Rr @ q
                    Mp = M
                    M = M @ A
                    w = W[:, nm.index(f'{fn}_0{j+1}_{a}')][:, None]
                    V += w * ((w0 @ M[:3, :3].T + M[:3, 3]) - w0)

    def fk(s, pose, scale=1.0):
        G = {}
        for n in s.jn:
            q = pose.get(n)
            R = np.eye(3)
            t = s.O[n].copy() if n in s.O else np.zeros(3)
            k = 1.0
            if q is not None:
                if isinstance(q, dict):
                    R = q.get('R', R)
                    t = t + np.array(q.get('t', (0, 0, 0)), float)
                    k = q.get('s', 1.0)
                else:
                    R = q
            M = np.eye(4)
            M[:3, :3] = R * k
            M[:3, 3] = t
            p = s.par[n]
            if p is None:
                M[:3, :] *= scale
                G[n] = M
            else:
                G[n] = G[p] @ M
        return G

    def mats(s, G):
        n = len(s.jn)
        M = np.zeros((2 * n, 3, 4), np.float32)
        for i, j in enumerate(s.jn):
            if j in s.Bi:
                M[i] = (G[j] @ s.Bi[j])[:3]
            A = G[j].copy()
            A[:3, 3] -= G[j][:3, :3] @ s.P[j]
            M[n + i] = A[:3]
        return M

    def _skin_np(s, V, W, pose):
        G = s.fk(pose)
        o = np.zeros_like(V)
        for i, j in enumerate(J):
            A = G[j] @ s.Bi[j]
            o += W[:, i : i + 1] * (V @ A[:3, :3].T + A[:3, 3])
        return o

    def joint(s, n, parent, off):
        s.jn.append(n)
        s.par[n] = parent
        s.O[n] = np.array(off, float)
        s.P[n] = s.P[parent] + s.O[n]
        return s

    # ---- parts
    def put(s, V, T, m, W=None, wi=None, ww=None, space=1, tint=None, rs=None, rn=None, C=None):
        if W is not None:
            wi, ww = top4(W)
            wi = wi + (space * len(s.jn) if False else 0)
        n = len(V)
        s.parts.append(
            dict(
                V=np.asarray(V, float),
                T=np.asarray(T, int),
                m=np.full(len(T), m) if np.isscalar(m) else np.asarray(m),
                wi=wi,
                ww=ww,
                space=space,
                tint=(
                    np.ones((n, 3))
                    if tint is None
                    else (np.repeat(np.asarray(tint, float)[:, None], 3, 1) if np.ndim(tint) == 1 else np.asarray(tint, float))
                ),
                rs=np.asarray(V if rs is None else rs, float),
                rn=rn,
                C=V if C is None else C,
            )
        )
        return s.parts[-1]

    def add(s, joint, g, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0, hard=42, tint=None, W=None):
        from geo import move

        v, f = g
        v = np.asarray(v, float)
        T = np.asarray(f) if isinstance(f, np.ndarray) else tris(f)
        v0 = v
        v, _ = move((v, []), loc, rot, sc)
        q = np.prod([sc] * 3 if np.isscalar(sc) else sc)
        if q < 0:
            T = T[:, ::-1]
        if hard:
            vi, T = sharpen(v, T, hard)
            v = v[vi]
            v0 = v0[vi]
            tint = None if tint is None or callable(tint) else np.asarray(tint)[vi]
        if callable(tint):
            tint = tint(v0)
        i = s.jn.index(joint)
        wi = np.zeros((len(v), 4), int)
        wi[:, 0] = i
        ww = np.zeros((len(v), 4))
        ww[:, 0] = 1
        w = v + s.P[joint]
        return s.put(w, T, m, wi=wi, ww=ww, space=1, tint=tint, rs=v0)

    def sym(s, j, g, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=1.0, **k):
        """mirror across y: joint name ending in L is mirrored to R, others mirror in place"""
        s.add(j, g, m, loc, rot, sc, **k)
        from geo import move

        v, f = move(g, loc, rot, sc)
        f = f if not isinstance(f, np.ndarray) else f
        T = f if isinstance(f, np.ndarray) else tris(f)
        q = np.prod([sc] * 3 if np.isscalar(sc) else sc)
        T = T[:, ::-1] if q > 0 or not isinstance(f, np.ndarray) else T
        j2 = j[:-1] + 'R' if j[-1] == 'L' and j[:-1] + 'R' in s.jn else j
        return s.add(j2, (np.asarray(v) * np.array([1, -1, 1]), T), m, **k)

    def shell(s, f, t, m, sm=3, disp=None, lip=0.012, hide=0.012, tint=None, under=()):
        """garment cut from the body: f(field)<=0 is covered, t = thickness or per-vertex array"""
        fo = f
        for u in under:
            f = np.maximum(f, -(u + 0.008))
        T = base()['F_body']
        V = smooth(s.V0, T, sm)
        N = tnorm(V, T)
        t = np.full(len(V), t) if np.isscalar(t) else t
        if disp is not None:
            t = t + disp
        A, T2 = clip(V, T, dict(N=N, W=s.jw, C=s.C, t=t, ua=s.ua, ul=s.ul), np.where(np.arange(len(V)) < 13380, f, 9.0))
        n = A['N'] / (np.linalg.norm(A['N'], axis=1, keepdims=True) + 1e-9)
        v = A['V'] + n * A['t'][:, None] / 1.0
        Lp = loops(T2)
        nv = len(v)
        W = A['W']
        c = A['C'] + n * A['t'][:, None]
        tn = np.ones(nv) if tint is None else tint(A)
        if lip:
            for L in Lp:
                L = np.array(L)
                k = len(v)
                v = np.concatenate([v, v[L] - n[L] * lip])
                W = np.concatenate([W, W[L]])
                c = np.concatenate([c, c[L] - n[L] * lip])
                tn = np.concatenate([tn, tn[L] * 0.35])
                q = np.arange(len(L))
                q2 = np.roll(q, -1)
                T2 = np.concatenate([T2, np.stack([L[q2], L[q], k + q], 1), np.stack([L[q2], k + q, k + q2], 1)])
        if hide is not None:
            s.bf = np.minimum(s.bf, fo + hide)
        p = s.put(v, T2, m, W=W, space=0, tint=tn, rs=c, C=c)
        p.update(loops=Lp, N=np.concatenate([n] + [n[np.array(L)] for L in Lp]) if lip else n, W=W, A=A)
        return p

    def wrap(s, p, f, t, m, lip=0.014, disp=None, tint=None, sm=0):
        """plate or cloth cut out of a sculpted part p: f = per vertex field, f<=0 is covered"""
        T = p['T'][: p['nT']] if 'nT' in p else p['T']
        V = smooth(p['V'], T, sm) if sm else p['V']
        N = tnorm(V, T)
        Wd = np.zeros((len(V), len(s.jn)))
        np.add.at(Wd, (np.arange(len(V))[:, None], p['wi']), p['ww'])
        tt = np.full(len(V), t, float) if np.isscalar(t) else t
        tt = tt if disp is None else tt + disp
        A, T2 = clip(V, T, dict(N=N, W=Wd, C=V, t=tt), f)
        n = A['N'] / (np.linalg.norm(A['N'], axis=1, keepdims=True) + 1e-9)
        v = A['V'] + n * A['t'][:, None]
        Lp = loops(T2)
        W = A['W']
        tn = np.ones(len(v)) if tint is None else tint(A['V'])
        n0 = n
        for L in Lp:
            L = np.array(L)
            k = len(v)
            v = np.concatenate([v, v[L] - n0[L] * lip])
            W = np.concatenate([W, W[L]])
            tn = np.concatenate([tn, tn[L] * 0.3])
            q = np.arange(len(L))
            q2 = np.roll(q, -1)
            T2 = np.concatenate([T2, np.stack([L[q2], L[q], k + q], 1), np.stack([L[q2], k + q, k + q2], 1)])
            n = np.concatenate([n, n0[L]])
        r = s.put(v, T2, m, W=W, space=1, tint=tn, rs=v, C=v)
        r.update(loops=Lp, N=n, W=W)
        return r

    def trim(s, p, r, m, sel=None, push=0.3, seg=4):
        from geo import tube

        if s.M[m][14] < 0.5 and LV[0] in (0, 3):
            m = s.M('#3a2718', noise=0.12, rough=0.6) if LV[0] == 0 else s.M.metal('#f4c542', rough=0.16)
        for L in p['loops']:
            L = np.array(L)
            c = p['C'][L]
            if len(L) < 8 or (sel is not None and not sel(c.mean(0), c)):
                continue
            q = p['V'][L] + p['N'][L] * r * push
            t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
            t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
            n = p['N'][L]
            b = np.cross(t, n)
            b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9
            a = np.arange(seg) * 2 * math.pi / seg
            v = (q[:, None] + r * (np.cos(a)[None, :, None] * n[:, None] + np.sin(a)[None, :, None] * b[:, None])).reshape(-1, 3)
            K = len(L)
            i = np.arange(K)[:, None]
            j = np.arange(seg)[None]
            A = i * seg + j
            B_ = i * seg + (j + 1) % seg
            Cx = ((i + 1) % K) * seg + (j + 1) % seg
            Dx = ((i + 1) % K) * seg + j
            T = np.concatenate([np.stack([A, Dx, Cx], -1).reshape(-1, 3), np.stack([A, Cx, B_], -1).reshape(-1, 3)])
            cc = (p['C'][L][:, None] + 0 * v.reshape(K, seg, 3)).reshape(-1, 3)
            s.put(v, T, m, W=np.repeat(p['W'][L], seg, 0), space=p['space'], rs=cc, C=cc)

    def skin(s, m, tint=None):
        """the visible body itself"""
        T = base()['F_body']
        f = np.where(np.arange(len(s.V0)) < 13380, -s.bf, 9.0)
        tn = np.ones((len(s.V0), 3)) if tint is None else tint
        A, T2 = clip(s.V0, T, dict(W=s.jw, C=s.C, tn=tn), f)
        return s.put(A['V'], T2, m, W=A['W'], space=0, tint=A['tn'], rs=A['C'], C=A['C'])

    def sculpt(s, prims, mats_=None, res=0.010, sig=0.02, joint=None, disp=None, pad=0.03, tint=None, smooth_=1):
        """prims: list from cone()/egg()/slab(); each dict has j (joint) and m (material). Coordinates are canonical world unless joint is given (then local to it)"""
        o = s.P[joint] if joint else np.zeros(3)
        P = np.zeros((len(prims), 20), np.float32)
        lo = np.full(3, 9.0)
        hi = -lo
        for i, p in enumerate(prims):
            P[i] = p['row']
            b = p['box']
            if p['row'][1] == 0:
                lo = np.minimum(lo, b[0])
                hi = np.maximum(hi, b[1])
        lo -= pad
        hi += pad
        n = np.ceil((hi - lo) / res).astype(int) + 1
        g = np.zeros(n, np.float32)
        lo32 = lo.astype(np.float32).copy()
        LP.sdfgrid(cp(P), len(P), cp(lo32), ctypes.c_float(res), int(n[0]), int(n[1]), int(n[2]), cp(g))
        v, T, _, _ = measure.marching_cubes(g, 0.0)
        v = v * res + lo
        T = T[:, ::-1].astype(int)
        if np.einsum('ij,ij->i', np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]), v[T].mean(1) - v.mean(0)).sum() < 0:
            T = T[:, ::-1]
        if smooth_:
            v = smooth(v, T, smooth_)
        if disp is not None:
            v = v + tnorm(v, T) * disp(v)[:, None]
        e = np.zeros((len(v), len(P)), np.float32)
        vv = np.ascontiguousarray(v, np.float32)
        LP.sdfeach(cp(P), len(P), cp(vv), len(v), cp(e))
        un = P[:, 1] == 0
        e[:, ~un] = 9
        W = np.zeros((len(v), len(s.jn)))
        for i, p in enumerate(prims):
            if un[i]:
                k = s.jn.index(p.get('j') or joint)
                W[:, k] = np.maximum(W[:, k], np.exp(-np.maximum(e[:, i] + 0.004, 0) / sig) + 1e-6)
        W = W**2
        fm = np.array([p['m'] for p in prims])
        e2 = e - np.array([p.get('pri', 0.0) for p in prims])
        return s.put(v + o, T, fm[e2[T].mean(1).argmin(1)], W=W, space=1, tint=None if tint is None else tint(v), rs=v, C=v + o)

    # ---- finish and draw
    def build(s):
        o = 0
        V = []
        T = []
        m = []
        wi = []
        ww = []
        ti = []
        rs = []
        rn = []
        for p in s.parts:
            V.append(p['V'])
            T.append(p['T'] + o)
            o += len(p['V'])
            m.append(p['m'])
            wi.append(p['wi'] + p['space'] * len(s.jn))
            ww.append(p['ww'])
            ti.append(p['tint'])
            rs.append(p['rs'])
            rn.append(tnorm(p['rs'], p['T']))
        c = lambda x, t: np.ascontiguousarray(np.concatenate(x), t)
        s.b = dict(
            V=c(V, np.float32),
            T=c(T, np.int32),
            m=c(m, np.int32),
            wi=c(wi, np.int32),
            ww=c(ww, np.float32),
            ti=c(ti, np.float32),
            rs=c(rs, np.float32),
            rn=c(rn, np.float32),
        )
        s.mt = np.ascontiguousarray(np.array(s.M), np.float32)
        s.nj = len(s.jn)
        return s

    def posed(s, pose, scale=1.0):
        G = s.fk(pose, scale)
        M = s.mats(G)
        b = s.b
        o = np.zeros_like(b['V'])
        LP.skin(cp(b['V']), cp(b['wi']), cp(b['ww']), len(o), cp(np.ascontiguousarray(M)), cp(o))
        N = np.zeros_like(o)
        LP.vnormals(cp(o), len(o), cp(b['T']), len(b['T']), cp(N))
        return o, N, G


OPT = dict(
    key=0.96,
    amb=0.34,
    ao=1.25,
    cav=1.25,
    rim=0.7,
    edge=0.42,
    sharp=0.75,
    sat=1.10,
    con=1.14,
    gh=0.8,
    gk=0.28,
    sil=0,
    line=0.85,
    hard=0.80,
    plane=0.70,
    p0=0.18,
    p1=0.72,
    aor=1.0,
    age=0.0,
)


def g0(B, V, n):
    return V[B['joint-' + n]].mean(0)


def draw(s, o, N, ang, W=120, H=120, hx=60, hy=84, SS=4, zoom=1, **op):
    W, H, hx, hy = int(W * zoom), int(H * zoom), hx * zoom, hy * zoom
    q = {**OPT, **op}
    a = np.array([q[k] for k in OPT], np.float32)
    im = np.zeros((H, W, 4), np.uint8)
    pc = np.zeros((H, W), np.uint8)
    b = s.b
    c = ctypes.c_float
    LP.paint(
        cp(o),
        cp(N),
        cp(b['rs']),
        cp(b['rn']),
        cp(b['ti']),
        len(o),
        cp(b['T']),
        cp(b['m']),
        len(b['T']),
        cp(s.mt),
        c(ang),
        W,
        H,
        c(hx),
        c(hy),
        c(PX * zoom),
        SS,
        cp(a),
        cp(im),
        cp(pc),
    )
    return im, pc


CPUS = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1


def each(fn, jobs):
    """fn(*job) for every job, several at once: the renderer lets go of Python while it draws. The results stand in the order of the jobs"""
    with ThreadPoolExecutor(CPUS) as pool:
        return list(pool.map(lambda job: fn(*job), jobs))


def ground_shadow(o, T, ang, W, H, hx, hy, op=88, ss=3, zoom=1):
    out = np.zeros((int(H * zoom), int(W * zoom)), np.uint8)
    n = ctypes.c_float
    o = np.ascontiguousarray(o, np.float32)
    LF.ground(
        cp(o),
        len(o),
        cp(T),
        len(T),
        n(math.cos(ang)),
        n(math.sin(ang)),
        n(SUN_SH[0]),
        n(SUN_SH[1]),
        out.shape[1],
        out.shape[0],
        n(hx * zoom),
        n(hy * zoom),
        n(PX * zoom),
        ss,
        n(op),
        cp(out),
    )
    return out


def comp(im, sh, pc, bg=(104, 120, 78), col=(30, 72, 214)):
    a = im[..., 3:] / 255.0
    c = im[..., :3].astype(float)
    o = np.zeros_like(c) + np.array(bg, float) if np.ndim(bg) == 1 else bg.astype(float).copy()
    o *= 1 - sh[..., None] / 255.0
    g = c.mean(-1, keepdims=True) / 255
    t = np.array(col, float)
    p = pc[..., None] / 255.0
    c = c * (1 - p) + np.clip(g * 2 * t + np.maximum(0, g - 0.62) * 180, 0, 255) * p
    return (o * (1 - a) + c * a).clip(0, 255).astype(np.uint8)


def cone(a, b, r1, r2=None, j=None, m=0, k=0.02, sub=0, pri=0.0):
    a, b = np.array(a, float), np.array(b, float)
    r2 = r1 if r2 is None else r2
    row = np.zeros(20, np.float32)
    row[:3] = (0, sub, k)
    row[3:6] = a
    row[6:9] = b
    row[9:11] = (r1, r2)
    R = max(r1, r2)
    return dict(row=row, box=(np.minimum(a, b) - R, np.maximum(a, b) + R), j=j, m=m, pri=pri)


def egg(c, r, rot=(0, 0, 0), j=None, m=0, k=0.02, sub=0, pri=0.0):
    c = np.array(c, float)
    r = np.array((r,) * 3 if np.isscalar(r) else r, float)
    R = eul(rot)
    row = np.zeros(20, np.float32)
    row[:3] = (1, sub, k)
    row[3:6] = c
    row[6:9] = r
    row[9:18] = R.reshape(-1)
    q = np.sqrt(((R * r) ** 2).sum(1))
    return dict(row=row, box=(c - q, c + q), j=j, m=m, pri=pri)


def slab(c, h, rot=(0, 0, 0), rd=0.01, j=None, m=0, k=0.01, sub=0, pri=0.0):
    c = np.array(c, float)
    h = np.array(h, float)
    R = eul(rot)
    row = np.zeros(20, np.float32)
    row[:3] = (2, sub, k)
    row[3:6] = c
    row[6:9] = h
    row[9:18] = R.reshape(-1)
    row[18] = rd
    q = np.abs(R) @ h
    return dict(row=row, box=(c - q, c + q), j=j, m=m, pri=pri)


def biped(leg=0.42, torso=0.32, neck=0.05, sw=0.13, hw=0.06, ua=0.15, fa=0.14, ank=0.045, lean=0.0, hd=None, shz=0.80):
    """empty figure with the human joint names, for sculpted bodies"""
    f = Fig(human_=False)
    f.jn = list(J)
    f.par = dict(PAR)
    O = {
        'root': np.zeros(3),
        'hips': np.array([0, 0, leg + ank]),
        'spine': np.array([0, 0, torso * 0.18]),
        'chest': np.array([0, 0, torso * 0.34]),
        'neck': np.array([lean, 0, torso * 0.48]),
        'head': np.array([neck * 0.3, 0, neck]),
    }
    for a, y in (('L', 1), ('R', -1)):
        O['sh' + a] = np.array([lean * 0.5, y * sw, torso * (shz - 0.52)])
        O['el' + a] = np.array([0, 0, -ua])
        O['ha' + a] = np.array([0, 0, -fa])
        O['hp' + a] = np.array([0, y * hw, 0])
        O['kn' + a] = np.array([0, 0, -leg * 0.52])
        O['ft' + a] = np.array([0, 0, -leg * 0.48])
    f.O = O
    f.P = {}
    for n in f.jn:
        f.P[n] = O[n] + (f.P[f.par[n]] if f.par[n] else 0)
    f.hd = hd or {}
    f.p = dict(head=1.0)
    f.gr = {'L': np.array([0, 0, -0.03]), 'R': np.array([0, 0, -0.03])}
    return f


QJ = [
    'root',
    'body',
    'chest',
    'neck',
    'head',
    'jaw',
    'fLu',
    'fLl',
    'fLp',
    'fRu',
    'fRl',
    'fRp',
    'bLu',
    'bLl',
    'bLm',
    'bLp',
    'bRu',
    'bRl',
    'bRm',
    'bRp',
    't1',
    't2',
    't3',
]


def quad(
    L=0.46,
    H=0.42,
    w=0.09,
    neck=(0.14, 0.10),
    head=(0.10, 0.02),
    up=0.52,
    hind=(0.42, 0.36),
    tail=(0.10, 0.10, 0.10),
    chest_up=0.02,
    hipdrop=0.0,
    paw=0.04,
):
    """four legged figure: L = shoulder to hip distance, H = shoulder height"""
    f = Fig(human_=False)
    f.jn = list(QJ)
    par = {'root': None, 'body': 'root', 'chest': 'body', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 't1': 'body', 't2': 't1', 't3': 't2'}
    O = {
        'root': np.zeros(3),
        'body': np.array([-L * 0.45, 0, H - hipdrop]),
        'chest': np.array([L * 0.60, 0, chest_up + hipdrop]),
        'neck': np.array([L * 0.40, 0, 0.02]),
        'head': np.array([neck[0], 0, neck[1]]),
        'jaw': np.array([head[0] * 0.2, 0, -head[0] * 0.3]),
    }
    O['t1'] = np.array([-L * 0.12, 0, 0.03])
    O['t2'] = np.array([-tail[0], 0, 0])
    O['t3'] = np.array([-tail[1], 0, 0])
    for a, y in (('L', 1), ('R', -1)):
        Hc = H + chest_up
        par['f' + a + 'u'] = 'chest'
        par['f' + a + 'l'] = 'f' + a + 'u'
        par['f' + a + 'p'] = 'f' + a + 'l'
        O['f' + a + 'u'] = np.array([L * 0.33, y * w, -0.05])
        l = Hc - 0.05 - paw
        O['f' + a + 'l'] = np.array([-0.015, 0, -l * up])
        O['f' + a + 'p'] = np.array([0.015, 0, -l * (1 - up)])
        Hb = H - hipdrop
        par['b' + a + 'u'] = 'body'
        par['b' + a + 'l'] = 'b' + a + 'u'
        par['b' + a + 'm'] = 'b' + a + 'l'
        par['b' + a + 'p'] = 'b' + a + 'm'
        l = Hb - 0.03 - paw
        O['b' + a + 'u'] = np.array([-L * 0.05, y * w * 0.95, -0.03])
        O['b' + a + 'l'] = np.array([0.045, 0, -l * hind[0]])
        O['b' + a + 'm'] = np.array([-0.085, 0, -l * hind[1]])
        O['b' + a + 'p'] = np.array([0.040, 0, -l * (1 - hind[0] - hind[1])])
    f.par = par
    f.O = O
    f.P = {}
    for n in f.jn:
        f.P[n] = O[n] + (f.P[par[n]] if par[n] else 0)
    f.hd = {}
    f.p = dict(head=1.0)
    return f


def cut(n, h, j=None, k=0.0):
    """slice a sculpt flat: keeps the side where p.n < h. Gives chiselled planes with hard edges"""
    n = unit(np.array(n, float))
    row = np.zeros(20, np.float32)
    row[:3] = (3, 1, k)
    row[3:6] = n
    row[6] = h
    return dict(row=row, box=(np.zeros(3), np.zeros(3)), j=j, m=-1, pri=0.0)


def chisel(c, r, n=12, lo=0.86, hi=0.97, seed=1, j=None):
    """random flat facets around an egg of radii r at c"""
    g = np.random.default_rng(seed)
    c = np.array(c, float)
    r = np.array((r,) * 3 if np.isscalar(r) else r, float)
    out = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996 + g.uniform(-0.3, 0.3)
        d = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
        d = unit(d / r)
        h = np.sqrt(((d * r) ** 2).sum())
        out.append(cut(d, d @ c + h * g.uniform(lo, hi), j))
    return out


def tri(x):
    x = np.asarray(x)
    return 1 - 4 * np.abs(x - np.floor(x) - 0.5)  # sharp triangle wave, -1..1


def crease(x, p=0.55):
    t = tri(x)
    return np.sign(t) * np.abs(t) ** p  # broad ridge, knife valley
