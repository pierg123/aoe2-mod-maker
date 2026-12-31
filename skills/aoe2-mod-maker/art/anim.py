"""Movements: every pose is a set of angles. aR.f right arm forward, aR.o out, aR.e elbow, aR.aim direction of what it holds; lL.f left leg forward, lL.k knee; sp spine, hd head, hi hips; .f forward, .t turn, .s side; rt whole body.\nWalk, idle, five attacks, two deaths, five kinds of work, and the same for four legs (q...)."""

import math, numpy as np
from core import *

ARM = ('f', 'o', 'e', 'aim', 'tw')


def pose(p):
    g = lambda k, d=0.0: p.get(k, d)
    q = {}
    for s, m in (('L', 1), ('R', -1)):
        f, o, e, tw = g('a' + s + '.f'), g('a' + s + '.o', 8), g('a' + s + '.e', 12), g('a' + s + '.tw')
        q['sh' + s] = ry(-f) @ rx(m * o) @ rz(m * tw)
        q['el' + s] = ry(-e)
        a = p.get('a' + s + '.aim')
        w = (f + e - a) if a is not None else g('a' + s + '.w')
        q['ha' + s] = ry(w) @ rx(m * g('a' + s + '.wr')) @ rz(m * g('a' + s + '.wt'))
        f, o, k, tw = g('l' + s + '.f'), g('l' + s + '.o', 2), g('l' + s + '.k', 2), g('l' + s + '.tw')
        q['hp' + s] = ry(-f) @ rx(m * o) @ rz(m * tw)
        q['kn' + s] = ry(k)
        q['ft' + s] = ry(f - k - g('l' + s + '.a'))
    q['hips'] = rz(g('hi.t')) @ ry(g('hi.f')) @ rx(-g('hi.s'))
    q['spine'] = rz(g('sp.t') * 0.5) @ ry(g('sp.f') * 0.5) @ rx(-g('sp.s') * 0.5)
    q['chest'] = rz(g('sp.t') * 0.5) @ ry(g('sp.f') * 0.5) @ rx(-g('sp.s') * 0.5)
    q['head'] = rz(g('hd.t')) @ ry(g('hd.f')) @ rx(-g('hd.s'))
    q['root'] = {'R': rz(g('rt.w')) @ ry(g('rt.p')) @ rx(-g('rt.r')), 't': (g('rt.x'), g('rt.y'), g('rt.z'))}
    for k, v in p.items():
        if k.startswith('J:'):
            q[k[2:]] = v
    return q


def ease(x):
    return x * x * (3 - 2 * x)


def keys(kf, n, loop=False, base=None):
    """kf: [(t,{param:val})]; missing params hold the previous key's value"""
    full = []
    cur = dict(base or {})
    names = set(cur) | {k for _, d in kf for k in d}
    for t, d in kf:
        cur = {**cur, **d}
        full.append((t, dict(cur)))
    out = []
    for i in range(n):
        t = i / n if loop else i / max(1, n - 1)
        a = full[0]
        b = full[-1]
        for x, y in zip(full, full[1:]):
            if x[0] <= t <= y[0]:
                a, b = x, y
                break
        u = ease((t - a[0]) / max(1e-6, b[0] - a[0])) if b[0] > a[0] else 1.0
        u = min(1, max(0, u))
        r = {}
        for k in names:
            va, vb = a[1].get(k), b[1].get(k)
            if va is None and vb is None:
                continue
            va = vb if va is None else va
            vb = va if vb is None else vb
            r[k] = va + (vb - va) * u
        out.append(r)
    return out


def walk(base, n=15, A=30, K=52, arm=22, bob=1, armR=None, armL=None, lean=4, sway=3, spread=2):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        d = dict(base)
        for s, o in (('R', 0), ('L', math.pi)):
            q = ph + o
            d['l' + s + '.f'] = A * math.sin(q) + 3
            d['l' + s + '.k'] = 6 + K * max(0, math.cos(q)) ** 1.3
            d['l' + s + '.a'] = -14 * max(0, -math.cos(q)) * (1 if math.sin(q) < 0 else 0)
            d['l' + s + '.o'] = spread
        for s, o, mv in (('R', math.pi, armR), ('L', 0, armL)):
            a = arm if mv is None else mv
            d['a' + s + '.f'] = d.get('a' + s + '.f', 0) + a * math.sin(ph + o)
            if a > 10:
                d['a' + s + '.e'] = d.get('a' + s + '.e', 12) + 6 * math.sin(ph + o)
        d['sp.f'] = d.get('sp.f', 0) + lean
        d['sp.t'] = d.get('sp.t', 0) + sway * 2 * math.sin(ph + math.pi)
        d['hi.t'] = sway * math.sin(ph)
        d['sp.s'] = d.get('sp.s', 0) + sway * math.cos(ph) * 0.6
        d['hd.t'] = d.get('hd.t', 0) - sway * math.sin(ph + math.pi)
        out.append(d)
    return out


def idle(base, n=12, amp=1.0):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        d = dict(base)
        s = math.sin(ph)
        d['sp.f'] = d.get('sp.f', 0) + 1.5 * s * amp
        d['hd.f'] = d.get('hd.f', 0) - 1.5 * s * amp
        d['hd.t'] = d.get('hd.t', 0) + 7 * amp * math.sin(ph + 0.6)
        d['sp.s'] = d.get('sp.s', 0) + 1.2 * amp * math.cos(ph)
        for q in 'LR':
            d['a' + q + '.f'] = d.get('a' + q + '.f', 0) + 2.5 * s * amp
            d['a' + q + '.o'] = d.get('a' + q + '.o', 8) + 1.5 * s * amp
        out.append(d)
    return out


STAND = {'lL.f': 8, 'lL.k': 8, 'lR.f': -6, 'lR.k': 8, 'lL.o': 6, 'lR.o': 6}


def attack_slash(b, n=15):
    return keys(
        [
            (0, {}),
            (0.32, {'aR.f': 150, 'aR.o': 25, 'aR.e': 60, 'aR.aim': 150, 'sp.t': -28, 'sp.f': -8, 'lL.f': 16}),
            (0.52, {'aR.f': 62, 'aR.o': 5, 'aR.e': 12, 'aR.aim': -25, 'sp.t': 26, 'sp.f': 18, 'lL.f': 28, 'lL.k': 26, 'lR.f': -20}),
            (0.68, {'aR.f': 40, 'aR.aim': -50}),
            (1, b),
        ],
        n,
        base=b,
    )


def attack_thrust(b, n=15):
    return keys(
        [
            (0, {}),
            (0.32, {'aR.f': -35, 'aR.e': 88, 'aR.aim': 4, 'sp.t': -30, 'sp.f': 0, 'lR.k': 20}),
            (0.5, {'aR.f': 68, 'aR.e': 14, 'aR.aim': 0, 'sp.t': 26, 'sp.f': 16, 'lL.f': 32, 'lL.k': 34, 'lR.f': -26, 'lR.k': 4}),
            (0.64, {'aR.f': 60}),
            (1, b),
        ],
        n,
        base=b,
    )


def attack_throw(b, n=15):
    return keys(
        [
            (0, {}),
            (0.36, {'aR.f': 170, 'aR.o': 30, 'aR.e': 95, 'aR.aim': 200, 'aL.f': 60, 'aL.e': 20, 'sp.t': -34, 'sp.f': -12, 'lL.f': 22, 'lR.k': 22}),
            (0.54, {'aR.f': 70, 'aR.o': 8, 'aR.e': 10, 'aR.aim': 10, 'aL.f': -10, 'sp.t': 28, 'sp.f': 20, 'lL.f': 28, 'lL.k': 26, 'lR.f': -24}),
            (0.72, {'aR.f': 30}),
            (1, b),
        ],
        n,
        base=b,
    )


def attack_hammer(b, n=15):
    return keys(
        [
            (0, {}),
            (0.38, {'aR.f': 165, 'aL.f': 160, 'aR.o': 2, 'aL.o': 2, 'aR.e': 50, 'aL.e': 55, 'aR.aim': 165, 'sp.f': -14, 'lL.f': 18, 'lL.k': 10}),
            (0.56, {'aR.f': 52, 'aL.f': 55, 'aR.e': 10, 'aL.e': 12, 'aR.aim': -18, 'sp.f': 34, 'lL.f': 34, 'lL.k': 38, 'lR.f': -18}),
            (0.72, {'sp.f': 30}),
            (1, b),
        ],
        n,
        base=b,
    )


def attack_cast(b, n=18):
    return keys(
        [
            (0, {}),
            (0.35, {'aR.f': 135, 'aR.o': 18, 'aR.e': 20, 'aR.aim': 95, 'aL.f': 70, 'aL.o': 40, 'aL.e': 50, 'sp.f': -8, 'hd.f': -10}),
            (
                0.6,
                {'aR.f': 95, 'aR.o': 6, 'aR.e': 8, 'aR.aim': 55, 'aL.f': 95, 'aL.o': 14, 'aL.e': 10, 'sp.f': 12, 'hd.f': 4, 'lL.f': 18, 'lL.k': 14},
            ),
            (0.8, {}),
            (1, b),
        ],
        n,
        base=b,
    )


def die_back(b, n=15):
    return keys(
        [
            (0, {}),
            (0.25, {'sp.f': -22, 'hd.f': -20, 'aR.f': 40, 'aR.o': 60, 'aL.f': 40, 'aL.o': 60, 'lL.k': 30, 'lR.k': 26, 'rt.p': -12}),
            (
                0.62,
                {
                    'rt.p': -84,
                    'sp.f': -6,
                    'hd.f': 8,
                    'aR.f': 20,
                    'aR.o': 85,
                    'aL.f': 20,
                    'aL.o': 80,
                    'lL.f': 20,
                    'lL.k': 34,
                    'lR.f': 6,
                    'lR.k': 12,
                    'rt.x': -0.16,
                },
            ),
            (0.76, {'rt.p': -90, 'lL.f': 10, 'lL.k': 16, 'sp.f': 0}),
            (1, {'rt.p': -90}),
        ],
        n,
        base=b,
    )


def die_front(b, n=15):
    return keys(
        [
            (0, {}),
            (0.3, {'lL.f': 40, 'lL.k': 86, 'lR.f': 20, 'lR.k': 96, 'sp.f': 28, 'hd.f': 22, 'aR.f': 20, 'aL.f': 20, 'aR.aim': 0}),
            (
                0.66,
                {
                    'rt.p': 86,
                    'lL.f': 4,
                    'lL.k': 12,
                    'lR.f': 0,
                    'lR.k': 22,
                    'sp.f': 0,
                    'hd.f': -14,
                    'hd.t': 50,
                    'aR.f': 120,
                    'aR.o': 40,
                    'aL.f': 60,
                    'aL.o': 50,
                    'rt.x': 0.10,
                },
            ),
            (1, {'rt.p': 90}),
        ],
        n,
        base=b,
    )


# ---- worker tasks
def w_chop(b, n=15):
    return keys(
        [
            (0, {'sp.t': -42, 'aR.f': 50, 'aR.o': 46, 'aR.e': 42, 'aL.f': 78, 'aL.o': -24, 'aL.e': 42, 'aR.aim': 40, 'aR.wt': -40}),
            (0.45, {'sp.t': -52, 'aR.f': 64, 'aR.aim': 58}),
            (0.66, {'sp.t': 34, 'aR.f': 66, 'aR.o': -4, 'aR.e': 14, 'aL.f': 64, 'aL.o': 10, 'aL.e': 20, 'aR.aim': -4, 'aR.wt': 70, 'sp.f': 12}),
            (0.76, {'sp.t': 34}),
            (1, {'sp.t': -42, 'aR.f': 50, 'aR.o': 46, 'aR.e': 42, 'aL.f': 78, 'aL.o': -24, 'aL.e': 42, 'aR.aim': 40, 'aR.wt': -40, 'sp.f': 0}),
        ],
        n,
        True,
        {**b, **STAND, 'lL.f': 18, 'lR.f': -14},
    )


def w_mine(b, n=15):
    return keys(
        [
            (0, {'sp.f': 26, 'aR.f': 52, 'aL.f': 56, 'aR.e': 14, 'aL.e': 14, 'aR.aim': -24, 'aR.o': -4, 'aL.o': -4}),
            (0.45, {'sp.f': -10, 'aR.f': 160, 'aL.f': 156, 'aR.e': 48, 'aL.e': 50, 'aR.aim': 170}),
            (0.66, {'sp.f': 34, 'aR.f': 50, 'aL.f': 54, 'aR.e': 10, 'aL.e': 10, 'aR.aim': -30}),
            (1, {'sp.f': 26, 'aR.aim': -24}),
        ],
        n,
        True,
        {**b, 'lL.f': 28, 'lL.k': 26, 'lR.f': -16, 'lR.k': 6, 'lL.o': 6, 'lR.o': 6},
    )


def w_build(b, n=12):
    return keys(
        [
            (0, {'aR.f': 58, 'aR.e': 34, 'aR.aim': 10, 'sp.f': 22}),
            (0.45, {'aR.f': 104, 'aR.e': 76, 'aR.aim': 120, 'sp.f': 12}),
            (0.68, {'aR.f': 52, 'aR.e': 26, 'aR.aim': -10, 'sp.f': 26}),
            (1, {'aR.f': 58, 'aR.e': 34, 'aR.aim': 10, 'sp.f': 22}),
        ],
        n,
        True,
        {**b, 'aL.f': 50, 'aL.e': 40, 'lL.f': 34, 'lL.k': 44, 'lR.f': -14, 'lR.k': 18},
    )


def w_farm(b, n=15):
    return keys(
        [
            (0, {'sp.f': 34, 'aR.f': 78, 'aL.f': 60, 'aR.e': 16, 'aL.e': 20, 'aR.aim': -34, 'aR.o': 0, 'aL.o': 0}),
            (0.5, {'sp.f': 22, 'aR.f': 46, 'aL.f': 30, 'aR.e': 52, 'aL.e': 64, 'aR.aim': -44}),
            (1, {'sp.f': 34, 'aR.f': 78, 'aL.f': 60, 'aR.e': 16, 'aL.e': 20, 'aR.aim': -34}),
        ],
        n,
        True,
        {**b, 'lL.f': 26, 'lL.k': 22, 'lR.f': -12, 'lR.k': 8},
    )


def w_forage(b, n=15):
    return keys(
        [
            (0, {'sp.f': 20, 'aR.f': 80, 'aR.e': 16, 'aL.f': 64, 'aL.e': 50}),
            (0.35, {'sp.f': 26, 'aR.f': 108, 'aR.e': 14, 'aR.o': 16}),
            (0.6, {'sp.f': 14, 'aR.f': 46, 'aR.e': 84, 'aR.o': -6}),
            (1, {'sp.f': 20, 'aR.f': 80, 'aR.e': 16, 'aR.o': 8}),
        ],
        n,
        True,
        {**b, 'lL.f': 16, 'lL.k': 14, 'lR.f': -8, 'lR.k': 8},
    )


FEET = ('ftL', 'ftR')


def ground(f, q, mode='feet', joints=FEET):
    key = (mode, tuple(joints or ()))
    if key not in f.__dict__.setdefault('gi', {}):
        b = f.b
        mj = b['wi'][np.arange(len(b['wi'])), b['ww'].argmax(1)] % len(f.jn)
        i = np.arange(len(mj)) if mode != 'feet' else np.where(np.isin(mj, [f.jn.index(j) for j in joints]))[0]
        i = i[::3] if len(i) > 3000 else i
        f.gi[key] = (np.ascontiguousarray(b['V'][i]), np.ascontiguousarray(b['wi'][i]), np.ascontiguousarray(b['ww'][i]))
    V, wi, ww = f.gi[key]
    M = np.ascontiguousarray(f.mats(f.fk(q)))
    o = np.zeros_like(V)
    LP.skin(cp(V), cp(wi), cp(ww), len(V), cp(M), cp(o))
    z = float(o[:, 2].min())
    r = q.get('root', {'R': np.eye(3), 't': (0, 0, 0)})
    t = r['t']
    q['root'] = {**r, 't': (t[0], t[1], t[2] - z)}
    return q


def poses(f, pl, mode='feet', joints=FEET, lift=None):
    o = []
    for i, p in enumerate(pl):
        q = ground(f, pose(p), mode, joints)
        if lift:
            r = q['root']
            q['root'] = {**r, 't': (r['t'][0], r['t'][1], r['t'][2] + (lift(p) if callable(lift) else lift))}
        o.append(q)
    return o


def cape_sway(pl, base=8, amp=6, walk=False):
    n = len(pl)
    for i, p in enumerate(pl):
        ph = 2 * math.pi * i / n
        p['J:cp1'] = ry(base + amp * 0.5 * math.sin(ph))
        p['J:cp2'] = ry(base * 0.7 + amp * math.sin(ph - 1.1))
    return pl


# ---------------------------------------------------------------- four legged motion
def qpose(p):
    g = lambda k, d=0.0: p.get(k, d)
    q = {
        'root': {'R': rz(g('rt.w')) @ ry(g('rt.p')) @ rx(-g('rt.r')), 't': (g('rt.x'), g('rt.y'), g('rt.z'))},
        'body': rz(g('bo.t')) @ ry(g('bo.f')) @ rx(g('bo.s')),
        'chest': rz(g('ch.t')) @ ry(g('ch.f')) @ rx(g('ch.s')),
        'neck': rz(g('nk.t')) @ ry(g('nk.f')),
        'head': rz(g('hd.t')) @ ry(g('hd.f')) @ rx(g('hd.s')),
        'jaw': ry(g('jw')),
        't1': rz(g('t.y')) @ ry(g('t.p', -35)),
        't2': rz(g('t.y') * 0.8) @ ry(g('t.q', 18)),
        't3': rz(g('t.y') * 0.8) @ ry(g('t.r', 22)),
    }
    for a in 'LR':
        u, l, o = g('f' + a + '.f'), g('f' + a + '.k'), g('f' + a + '.o')
        s = 1 if a == 'L' else -1
        q['f' + a + 'u'] = ry(-u) @ rx(s * o)
        q['f' + a + 'l'] = ry(-l)
        q['f' + a + 'p'] = ry(u + l + g('f' + a + '.p') - g('ch.f') - g('bo.f'))
        u, k, m, o = g('b' + a + '.f'), g('b' + a + '.k'), g('b' + a + '.m'), g('b' + a + '.o')
        q['b' + a + 'u'] = ry(-u) @ rx(s * o)
        q['b' + a + 'l'] = ry(k)
        q['b' + a + 'm'] = ry(-m)
        q['b' + a + 'p'] = ry(u - k + m + g('b' + a + '.p') - g('bo.f'))
    for k, v in p.items():
        if k.startswith('J:'):
            q[k[2:]] = v
    return q


QF = ('fLp', 'fRp', 'bLp', 'bRp')


def qposes(f, pl, mode='feet', joints=QF, lift=None):
    o = []
    for p in pl:
        q = ground(f, qpose(p), mode, joints)
        if lift:
            r = q['root']
            q['root'] = {**r, 't': (r['t'][0], r['t'][1], r['t'][2] + lift(p))}
        o.append(q)
    return o


def qwalk(b, n=15, A=24, K=34, order=(0, 0.5, 0.25, 0.75), bob=1.0, head=4):  # phases: back left, back right, front left, front right
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        d = dict(b)
        for a, o in (('bL', order[0]), ('bR', order[1])):
            q = ph + 2 * math.pi * o
            d[a + '.f'] = d.get(a + '.f', 0) + A * math.sin(q)
            lift = max(0, math.cos(q))
            d[a + '.k'] = d.get(a + '.k', 0) + K * 0.8 * lift
            d[a + '.m'] = d.get(a + '.m', 0) + K * 0.7 * lift
        for a, o in (('fL', order[2]), ('fR', order[3])):
            q = ph + 2 * math.pi * o
            d[a + '.f'] = d.get(a + '.f', 0) + A * math.sin(q) + K * 0.35 * max(0, math.cos(q))
            d[a + '.k'] = d.get(a + '.k', 0) - K * 1.15 * max(0, math.cos(q))
            d[a + '.p'] = d.get(a + '.p', 0) + 25 * max(0, math.cos(q))
        d['ch.t'] = 4 * math.sin(ph)
        d['bo.t'] = -3 * math.sin(ph)
        d['bo.s'] = 3 * math.cos(ph)
        d['nk.f'] = d.get('nk.f', 0) + head * math.sin(2 * ph)
        d['hd.f'] = d.get('hd.f', 0) - head * math.sin(2 * ph)
        d['t.y'] = 14 * math.sin(ph)
        out.append(d)
    return out


def qrun(b, n=12, A=46, stretch=14):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        d = dict(b)
        for a, o in (('bL', 0.0), ('bR', 0.35)):
            q = ph + o
            d[a + '.f'] = d.get(a + '.f', 0) + A * math.sin(q)
            l = max(0, math.cos(q))
            d[a + '.k'] = d.get(a + '.k', 0) + 40 * l
            d[a + '.m'] = d.get(a + '.m', 0) + 34 * l
        for a, o in (('fL', math.pi * 0.92), ('fR', math.pi * 1.12)):
            q = ph + o
            d[a + '.f'] = d.get(a + '.f', 0) + A * math.sin(q) + 14 * max(0, math.cos(q))
            d[a + '.k'] = d.get(a + '.k', 0) - 58 * max(0, math.cos(q))
            d[a + '.p'] = 30 * max(0, math.cos(q))
        d['bo.f'] = stretch * 0.6 * math.sin(ph + 1.2)
        d['ch.f'] = -stretch * math.sin(ph + 1.2)
        d['nk.f'] = d.get('nk.f', 0) + 8 * math.sin(ph + 0.6)
        d['_z'] = 0.05 * max(0, math.sin(ph + 2.6))
        d['t.p'] = -12 + 10 * math.sin(ph)
        d['t.q'] = 6
        d['t.r'] = 6 * math.cos(ph)
        out.append(d)
    return out


def qidle(b, n=12, amp=1.0):
    out = []
    for i in range(n):
        ph = 2 * math.pi * i / n
        d = dict(b)
        d['ch.f'] = d.get('ch.f', 0) + 1.6 * amp * math.sin(ph)
        d['nk.f'] = d.get('nk.f', 0) - 2.5 * amp * math.sin(ph)
        d['hd.t'] = d.get('hd.t', 0) + 12 * amp * math.sin(ph + 0.5)
        d['nk.t'] = d.get('nk.t', 0) + 8 * amp * math.sin(ph + 0.5)
        d['t.y'] = 22 * amp * math.sin(ph * 1.0 + 1)
        d['jw'] = d.get('jw', 0) + 4 * max(0, math.sin(2 * ph))
        out.append(d)
    return out


def qdie(b, n=15):
    return keys(
        [
            (0, {}),
            (0.25, {'bo.f': 10, 'fL.f': -20, 'fR.f': -24, 'fL.k': -50, 'fR.k': -60, 'nk.f': 30, 'jw': 30}),
            (
                0.65,
                {
                    'rt.r': -82,
                    'bo.f': 0,
                    'ch.f': 4,
                    'fL.f': 24,
                    'fL.k': -20,
                    'fR.f': 6,
                    'fR.k': -34,
                    'bL.f': 22,
                    'bR.f': -6,
                    'nk.f': 14,
                    'hd.f': -10,
                    't.p': -6,
                    'jw': 24,
                },
            ),
            (0.8, {'rt.r': -90}),
            (1, {'rt.r': -90, 'jw': 18}),
        ],
        n,
        base=b,
    )


def spread(pl, **amp):
    """add a swinging rotation to extra joints: name=(axis, base, amplitude, phase, cycles)"""
    n = len(pl)
    ax = {'x': rx, 'y': ry, 'z': rz}
    for i, p in enumerate(pl):
        for k, (a, b, m, f0, cy) in amp.items():
            p['J:' + k] = ax[a](b + m * math.sin(2 * math.pi * (cy * i / n + f0)))
    return pl


# ---------------------------------------------------------------- a finished unit
STANCE = {
    'hd.f': -13,
    'lL.f': 16,
    'lL.k': 12,
    'lR.f': -14,
    'lR.k': 10,
    'lL.o': 7,
    'lR.o': 9,
    'sp.t': -12,
    'hd.t': 10,
    'aR.f': 14,
    'aR.o': 34,
    'aR.e': 62,
    'aR.aim': 58,
    'aL.f': 30,
    'aL.o': 20,
    'aL.e': 62,
    'aL.aim': 2,
}  # weapon arm ready, the other in front: a shield or an open hand


def pack(f, base, attack, walk_=None, idle_=None, death=None, scale=0.8, cape=None, mode='feet', joints=FEET, wk=None):
    """figure, resting pose, attack -> a unit for make.py. wk: how it walks, for instance dict(armR=6) for a hand that holds something still. cape=(20,8) moves a cape made with wear.cape"""
    f.build()
    I = idle_ or idle(base)
    W = walk_ or walk(base, **(wk or {}))
    A_ = attack
    De = death or die_back(base)
    if cape:
        a, b = cape
        cape_sway(I, a * 0.35, b * 0.5)
        cape_sway(W, a, b)
        for i, p in enumerate(A_):
            p.update(
                {
                    'J:cp1': ry(a * 0.35 + 14 * math.sin(math.pi * i / len(A_))),
                    'J:cp2': ry(a * 0.3 + 18 * math.sin(math.pi * max(0, i - 2) / len(A_))),
                }
            )
        for i, p in enumerate(De):
            p.update({'J:cp1': ry(a * 0.4 * (1 - i / len(De))), 'J:cp2': ry(a * 0.3 * (1 - i / len(De)))})
    return dict(
        kind='unit',
        fig=f,
        scale=scale,
        idle=poses(f, I, mode, joints),
        walk=poses(f, W, mode, joints),
        attack=poses(f, A_, mode, joints),
        death=poses(f, De, 'all'),
    )


def two_hands(f, u, point, names=('idle', 'walk', 'attack')):
    """brings the left hand to a point of what the right hand holds, in every picture of a finished unit: guns, pikes, long axes. point: seen from the right hand, for a pole at loc=G it is (G[0]+.25,G[1],G[2])"""
    from work import bone2, _seg, _u

    ua, fa = (np.linalg.norm(f.O[n]) for n in ('elL', 'haL'))
    g = f.gr['L']
    for q in [q for n in names for q in u.get(n, [])]:
        G = f.fk(q)
        H = G['haR'][:3, :3]
        goal = G['haR'][:3, 3] + H @ np.array(point, float)
        C = G['chest'][:3, :3]
        S = G['shL'][:3, 3]
        pole = C @ np.array([-0.35, 0.75, -0.75])
        best = None
        for t in range(-100, 101, 20):  # the hand may turn around the shaft: the roll that spares the wrist
            R = H @ rx(t)
            el, w = bone2(S, goal - R @ g, ua, fa, pole)
            c = -R[:, 2] @ _u(w - el) - abs(t) * 0.0015
            if best is None or c > best[0]:
                best = (c, R, el, w)
        _, R, el, w = best
        R1 = _seg(el - S, w - el)
        z = -_u(w - el)
        R2 = np.stack([_u(np.cross(R1[:, 1], z)), R1[:, 1], z], 1)
        q['shL'] = C.T @ R1
        q['elL'] = R1.T @ R2
        q['haL'] = R2.T @ R
    return u


# ---------------------------------------------------------------- archers and gunners. The shot leaves in picture 8 of 15, where sprites.unit() expects it
BOWMAN = {
    'hd.f': -13,
    'lL.f': 16,
    'lL.k': 12,
    'lR.f': -14,
    'lR.k': 10,
    'lL.o': 7,
    'lR.o': 9,
    'sp.t': -26,
    'hd.t': 22,
    'aL.f': 48,
    'aL.o': 16,
    'aL.e': 20,
    'aL.aim': 0,
    'aR.f': 20,
    'aR.o': 22,
    'aR.e': 80,
    'aR.w': 0,
}
GUNNER = {
    'hd.f': -10,
    'lL.f': 16,
    'lL.k': 12,
    'lR.f': -14,
    'lR.k': 10,
    'lL.o': 7,
    'lR.o': 9,
    'sp.t': -10,
    'hd.t': 8,
    'aR.f': -20,
    'aR.o': 30,
    'aR.e': 100,
    'aR.tw': -30,
    'aR.aim': 40,
    'aL.f': 40,
    'aL.o': 0,
    'aL.e': 60,
}


def archer(f, base=None, scale=0.8, wk=None, **k):
    """a figure with wear.bow() -> a unit that draws and shoots"""
    b = base or BOWMAN
    H = getattr(f, 'bow', 0.33) * 1.02

    def strings(pl, draw, show):
        for p, d, s in zip(pl, draw, show):
            a = math.degrees(math.atan2(d, H))
            q = math.hypot(d, H) / H
            for n, z in (('stU', 1), ('stD', -1)):
                p['J:' + n] = {'R': ry(z * a) @ np.diag([1, 1, q])}
            p['J:ar'] = {'R': np.eye(3) * (1 if s else 0.001), 't': (0.235 - d, 0, 0)}
        return pl

    at = keys(
        [
            (0, {}),
            (
                0.24,
                {
                    'aL.f': 84,
                    'aL.e': 4,
                    'aL.o': 4,
                    'aL.aim': 4,
                    'aR.f': 84,
                    'aR.e': 34,
                    'aR.o': -10,
                    'sp.t': -34,
                    'hd.t': 32,
                    'lL.f': 20,
                    'lR.f': -18,
                },
            ),
            (0.46, {'aR.f': 74, 'aR.e': 128, 'aR.o': 40, 'sp.t': -52, 'hd.t': 48}),
            (0.56, {'aR.f': 74, 'aR.e': 128, 'aR.o': 40}),
            (0.62, {'aR.f': 60, 'aR.e': 120, 'aR.o': 62}),
            (0.8, {'aR.f': 40, 'aR.e': 90}),
            (1, b),
        ],
        15,
        base=b,
    )
    strings(at, [0, 0, 0, 0, 0.05, 0.13, 0.20, 0.25, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
    I = idle(b)
    W = walk(b, **(wk or dict(armR=16, armL=5)))
    D = die_back(b)
    [strings(L, [0] * len(L), [0] * len(L)) for L in (I, W, D)]
    return pack(f, b, at, W, I, D, scale, **k)


def gunner(f, base=None, scale=0.8, wk=None, **k):
    """a figure with wear.gun() -> a unit that takes aim and fires, with flash and smoke"""
    b = base or GUNNER

    def puffs(L, at=None):
        for i, p in enumerate(L if 'mf' in f.jn else []):
            a = -1 if at is None else i - at
            p['J:mf'] = {'R': np.eye(3), 't': (0, 0, 0), 's': 1.0 if a == 0 else 0.55 if a == 1 else 0.001}
            p['J:ms'] = {'R': rz(12 * a), 't': (0.05 * max(0, a), 0, 0.030 * max(0, a)), 's': (0.55 + 0.22 * a) if 1 <= a <= 4 else 0.001}
        return L

    at = puffs(
        keys(
            [
                (0, {}),
                (0.26, {'aR.f': 60, 'aR.o': 0, 'aR.e': 110, 'aR.aim': 1, 'sp.t': -20, 'hd.t': 16, 'sp.f': 6, 'hd.f': -4, 'lL.f': 22, 'lL.k': 20}),
                (0.56, {'aR.aim': 0}),
                (0.63, {'aR.f': 54, 'aR.e': 120, 'aR.aim': 12, 'sp.f': -6}),
                (0.78, {'aR.f': 40, 'aR.aim': 4}),
                (1, b),
            ],
            15,
            base=b,
        ),
        8,
    )
    u = pack(f, b, at, puffs(walk(b, **(wk or dict(armR=3, armL=3)))), puffs(idle(b)), puffs(die_back(b)), scale, **k)
    return two_hands(f, u, f.fore) if hasattr(f, 'fore') else u
