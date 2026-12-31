"""People: clothes, armour, faces, hair, hats, hands, weapons and shields that fit any figure. The figure comes first: f=Fig(dict(male=1.,muscle=.7),dict(head=1.2)).
A garment is a field over the body (top, bottoms, cuffs...) laid on with f.shell(field,thickness,material); f.trim(part,radius,material) edges it."""

from core import *
from geo import *


# ---- body fields (f<=0 is covered)
def top(f, hem, sleeve=0.8, neck=0.45, vneck=0.0):
    z = f.C[:, 2]
    y = np.abs(f.C[:, 1])
    n = f.hw - neck
    n = np.maximum(n, np.where(f.C[:, 0] > 0, (z - (f.P['neck'][2] - vneck)) - y * 1.6, -9)) if vneck else n
    return (
        np.where(f.arm > 0.5, (f.ua - sleeve) * 0.15, np.maximum(np.maximum(hem - z, n * 0.1), -9))
        if np.ndim(sleeve) or sleeve > 0
        else np.maximum(np.maximum(hem - z, n * 0.1), (f.arm - 0.5) * 0.1)
    )


def bottoms(f, waist, leg=1.9):
    return np.where(f.arm > 0.3, 9.0, np.where(f.leg > 0.45, (f.ul - leg) * 0.2, f.C[:, 2] - waist))


def boots(f, t):
    return np.where((f.leg > 0.45) & (f.arm < 0.3), (t - f.ul) * 0.2, 9.0)


def cuffs(f, t0, t1):
    return np.where(f.arm > 0.5, np.maximum(t0 - f.ua, f.ua - t1) * 0.15, 9.0)


def greaves(f, t0, t1):
    return np.where((f.leg > 0.45) & (f.arm < 0.3), np.maximum(t0 - f.ul, f.ul - t1) * 0.2, 9.0)


def waistband(f, z, h):
    return np.where(f.arm > 0.4, 9.0, np.abs(f.C[:, 2] - z) - h / 2)


def section(f, z, dz=0.02):
    m = (f.arm[:13380] < 0.25) & (np.abs(f.C[:13380, 2] - z) < dz)
    c = f.C[:13380][m]
    a, b = c.min(0), c.max(0)
    return (a[0] + b[0]) / 2, (b[0] - a[0]) / 2, (b[1] - a[1]) / 2


def quads(n, m, wrap=True):
    i = np.arange(n - 1)[:, None]
    j = np.arange(m if wrap else m - 1)[None]
    k = (j + 1) % m
    a, b, c, d = i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j
    a, b, c, d = [np.broadcast_to(x, (n - 1, j.shape[1])).reshape(-1) for x in (a, b, c, d)]
    return np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])


def skirt(
    f,
    z0,
    z1,
    flare,
    m,
    folds=11,
    amp=0.018,
    p=1.3,
    n=88,
    rows=14,
    pad=0.012,
    hem=None,
    mhem=None,
    hemw=0.012,
    legw=0.72,
    seed=0.0,
    gap=None,
    colors=None,
    tintk=0.25,
    wave=0.0,
    dag=None,
    joints=('hips', 'hpL', 'hpR'),
    back=0.0,
):
    """flared cloth from waist z0 to hem z1; colors = f(theta)->material for coloured panels; gap=(centre deg,half width deg) leaves an opening; dag = (count, depth) cuts a pointed hem"""
    c0, a0, b0 = section(f, z0)
    cs = [section(f, z) for z in np.linspace(max(z1, f.P['knL'][2]), z0, 6)]
    am = max(c[1] for c in cs)
    bm = max(c[2] for c in cs)
    th = np.arange(n) / n * 2 * math.pi
    s = np.linspace(0, 1, rows)[:, None]
    g = sst(0, 0.35, s)
    A = (a0 + (am - a0) * g) + pad + flare * s**p
    B_ = (b0 + (bm - b0) * g) + pad + flare * s**p
    q = nz(np.stack([np.cos(th) * 1.5, np.sin(th) * 1.5, th * 0 + seed], 1), 1.3, seed) * 2.2
    w = 1.15 * crease((folds * th + q[None, :] + 0.6 * s) / (2 * math.pi)) + 0.40 * tri(
        (round(folds * 1.7) * th - q[None, :] * 1.6 + 1.0 + seed) / (2 * math.pi)
    )
    k = 1 + amp * w * sst(0.08, 0.8, s) / (am + flare * 0.6)
    X = c0 - back * s**1.5 + A * k * np.cos(th)
    Y = B_ * k * np.sin(th)
    Z = z0 + (z1 - z0) * s * np.ones_like(th) + wave * s * np.cos(3 * th + seed)
    if dag:
        u = np.abs(((th * dag[0] / (2 * math.pi)) % 1) - 0.5) * 2
        Z = Z + dag[1] * (u - 0.0) * sst(0.55, 1, s)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    T = quads(rows, n)[:, ::-1]
    ti = (1 - tintk * s * np.ones_like(th)).reshape(-1) * (1 + 0.10 * (w * s).reshape(-1) * 0.5)
    L = [len(V) - n + i for i in range(n)]
    tc = V[T].mean(1)
    ang = np.degrees(np.arctan2(tc[:, 1], tc[:, 0] - c0))
    if gap:
        cj = np.degrees((np.tile(np.arange(n), 2 * (rows - 1)) + 0.5) / n * 2 * math.pi)
        keep = np.abs((cj - gap[0] + 180) % 360 - 180) > gap[1]
        T = T[keep]
        ang = ang[keep]
    ml = np.array([colors(a) for a in ang]) if colors else np.full(len(T), m)
    if mhem is not None:
        row = T.min(1) // n
        ml = np.where(row >= rows - 1 - max(1, int(round(hemw / (abs(z1 - z0) / (rows - 1))))), mhem, ml)
    # inner side, so an open or lifted hem shows a dark lining
    Vi = V.copy()
    Vi[:, :2] = (Vi[:, :2] - [c0, 0]) * 0.965 + [c0, 0]
    V2 = np.concatenate([V, Vi])
    T2 = np.concatenate([T, T[:, ::-1] + len(V)])
    i = np.arange(n)
    j = (i + 1) % n
    o = (rows - 1) * n
    lip = np.concatenate([np.stack([o + i, o + i + len(V), o + j], 1), np.stack([o + j, o + i + len(V), o + j + len(V)], 1)])
    if gap:
        la = np.degrees((i + 0.5) / n * 2 * math.pi)
        lip = lip[np.tile(np.abs((la - gap[0] + 180) % 360 - 180) > gap[1], 2)]
    T2 = np.concatenate([T2, lip])
    ml = np.concatenate([ml, ml, np.full(len(lip), mhem if mhem is not None else m)])
    W = np.zeros((len(V), len(f.jn)))
    ss_ = (s * np.ones_like(th)).reshape(-1)
    lw = legw * sst(0.05, 0.9, ss_)
    sd = sst(-0.75, 0.75, np.sin(np.tile(th, rows)))
    W[:, f.jn.index(joints[0])] = 1 - lw
    if len(joints) > 1:
        W[:, f.jn.index(joints[1])] = lw * sd
        W[:, f.jn.index(joints[2])] = lw * (1 - sd)
    else:
        W[:, f.jn.index(joints[0])] = 1
    return f.put(V2, T2, ml, W=np.concatenate([W, W]), space=1, tint=np.concatenate([ti, ti * 0.35]), rs=np.concatenate([V - [c0, 0, 0]] * 2), C=V2)


def cape(f, w0, w1, L, m, lining=None, top_z=None, folds=5, amp=0.018, curve=0.055, dx=-0.035, n=36, rows=16, trim_=None, ragged=0.0, collar=0.0):
    if 'cp1' not in f.jn:
        f.joint('cp1', 'chest', (-0.05, 0, f.P['neck'][2] - f.P['chest'][2] - 0.02))
        f.joint('cp2', 'cp1', (0, 0, -L * 0.45))
    z0 = top_z or f.P['neck'][2] - 0.005
    u = np.linspace(-1, 1, n)
    s = np.linspace(0, 1, rows)[:, None]
    c, a, b = section(f, f.P['shL'][2] - 0.05)
    w = w0 + (w1 - w0) * s**0.8
    q = nz(np.stack([u * 3, u * 0, u * 0], 1), 1.0, 3.1) * 1.5
    fold = (
        (crease((folds * math.pi * u + q[None]) / (2 * math.pi)) + 0.35 * tri((folds * 1.6 * math.pi * u - q[None]) / (2 * math.pi)))
        * amp
        * sst(0.05, 0.7, s)
    )
    X = c - a + dx - 0.02 * s - 0.05 * s**2 + curve * (u**2) * (1 - 0.35 * s) + fold
    Y = w * u * (1 - 0.02 * np.abs(fold) / amp)
    Z = z0 - L * s * np.ones_like(u) - 0.02 * (1 - np.abs(u)) * (1 - s) + (-0.018 * np.abs(u) * sst(0, 0.15, s))
    if ragged:
        Z = Z + ragged * (tri(u * 3.5 + 0.3) * 0.7 + nz(np.stack([u * 9, u * 0, u * 0 + 2], 1), 1.0) * 0.4 + 0.4)[None] * sst(0.6, 1, s)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    T = quads(rows, n, False)
    V2 = np.concatenate([V, V + np.array([0.009, 0, 0])])
    nT = len(T)
    T2 = np.concatenate([T, T[:, ::-1] + len(V)])
    ml = np.concatenate([np.full(nT, m), np.full(nT, m if lining is None else lining)])
    if trim_ is not None:
        r = T.min(1) // n
        cc = T.min(1) % n
        ed = (r >= rows - 2) | (cc < 1) | (cc >= n - 2)
        ml[:nT] = np.where(ed, trim_, ml[:nT])
        ml[nT:] = np.where(ed, trim_, ml[nT:])
    ss_ = np.repeat(s[:, 0], n)
    W = np.zeros((len(V), len(f.jn)))
    a1 = sst(0.05, 0.35, ss_)
    a2 = sst(0.35, 0.95, ss_)
    W[:, f.jn.index('chest')] = 1 - a1
    W[:, f.jn.index('cp1')] = a1 * (1 - a2)
    W[:, f.jn.index('cp2')] = a1 * a2
    ti = (1 - 0.22 * ss_) * (1 + 0.25 * np.tile(np.cos(folds * math.pi * u + q), rows) * sst(0, 0.5, ss_) * 0.6)
    return f.put(V2, T2, ml, W=np.concatenate([W, W]), space=1, tint=np.concatenate([ti, ti * 0.6]), rs=V2, C=V2)


# ---- faces
def face(f, skin_m, brow='#3a2a1c', lips=1.0, eye=True, blush=0.0, stubble=0.0):
    """paint sockets, brows, lips and cheeks into the head"""
    C = f.C - f.P['head']
    h = f.hd
    e = h['eye']
    t = np.ones((len(C), 3))
    hd = f.headw > 0.5
    x, y, z = C.T
    ay = np.abs(y)
    k = f.p['head']
    fr = x > e[0] * 0.55
    g = lambda cy, cz, sy, sz: np.exp(-(((ay - cy) / sy) ** 2) - ((z - cz) / sz) ** 2) * hd * fr
    so = g(e[1], e[2] + 0.002 * k, 0.013 * k, 0.008 * k)
    t *= 1 - 0.55 * so[:, None]
    bw = g(e[1] * 1.02, e[2] + 0.0145 * k, 0.015 * k, 0.0045 * k)
    b = np.array(lin(brow)) / 0.25
    t = t * (1 - bw[:, None] * 0.85) + np.clip(b, 0.05, 1) * bw[:, None] * 0.85 * 0.5
    lp = np.exp(-((y / (0.013 * k)) ** 2) - ((z - (e[2] - 0.0475 * k)) / (0.0055 * k)) ** 2) * hd * fr
    t *= 1 - lp[:, None] * np.array([0.18, 0.55, 0.5]) * lips
    mo = np.exp(-((y / (0.015 * k)) ** 2) - ((z - (e[2] - 0.0465 * k)) / (0.0022 * k)) ** 2) * hd * fr
    t *= 1 - 0.6 * mo[:, None]
    if blush:
        bl = g(e[1] * 1.35, e[2] - 0.021 * k, 0.012 * k, 0.011 * k)
        t *= 1 - bl[:, None] * np.array([0, 0.35, 0.35]) * blush
    if stubble:
        st = np.clip((e[2] - 0.028 * k - z) / (0.02 * k), 0, 1) * hd * (x > 0)
        t *= 1 - 0.45 * st[:, None] * stubble
    p = f.skin(skin_m, t)
    if eye:
        wh = f.M('#e9e4d6', noise=0, spec=1.2, rough=0.2)
        ir = f.M('#20150f', noise=0, spec=1.5, rough=0.1)
        r = f.eyer * 1.02
        f.sym('head', ball(r, seg=10, rings=7), wh, loc=tuple(e), hard=0)
        f.sym('head', ball(r * 0.62, seg=8, rings=5), ir, loc=(e[0] + r * 0.55, e[1], e[2]), hard=0)
    return p


def scalp(f, front=0.040, side=0.004, back=-0.052, wid=0.62, peak=0.0):  # field: inside the hairline
    k = f.p['head']
    C = f.C - f.P['head']
    x, y, z = C.T
    e = f.hd['eye'][2]
    a = np.abs(np.arctan2(y, x - 0.01)) / math.pi
    lo = e + k * np.where(
        a < 0.30,
        front - peak * np.clip(1 - a / 0.10, 0, 1),
        np.where(a < 0.5, front + (side - front) * sst(0.30, 0.44, a), side + (back - side) * sst(0.5, 0.78, a)),
    )
    return np.where(f.headw > 0.45, lo - z, 9.0)


def mop(f, m, length=0.0, vol=0.014, strands=0.006, front=0.040, side=0.004, back=-0.052, part=0.0, extra=(), peak=0.0, flick=0.0):
    """hair that grows from the skull, with combed locks and a real hairline"""
    C = f.C - f.P['head']
    x, y, z = C.T
    k = f.p['head']
    e = f.hd['eye'][2]
    a = np.arctan2(y, x - 0.01)
    loc = crease(a * 4.5 / math.pi * 2 + z * 9 + nz(C, 18.0) * 0.35, 0.6)
    f.shell(scalp(f, front, side, back, peak=peak), vol, m, sm=10, disp=strands * loc + 0.006 * sst(e, f.hd['top'], z), lip=vol * 0.9, hide=None)
    P = list(extra)
    h = f.hd
    if length:
        for i in range(7):
            u = (i - 3) / 3
            q = u * 1.15
            p0 = np.array([h['back'] * 0.55 * math.cos(q), h['side'] * 0.86 * math.sin(q), e - 0.004])
            p1 = p0 + [-0.012 * math.cos(q) - 0.008, 0.012 * u, -length * (1 - 0.18 * abs(u))]
            p2 = p1 + [-0.006 + flick * math.cos(q), 0.010 * u, -0.022]
            P += [cone(p0, p1, 0.026 * k, 0.021 * k, j='head', m=m, k=0.008), cone(p1, p2, 0.020 * k, 0.004, j='head', m=m, k=0.006)]
    if P:
        return f.sculpt(
            P,
            joint='head',
            res=0.0055,
            disp=lambda v: strands * 0.8 * crease(np.arctan2(v[:, 1], v[:, 0] + 0.02) * 9 / math.pi + nz(v, 20.0) * 0.4),
            smooth_=1,
        )


def beard(f, m, L=0.12, w=0.05, thick=0.03, mous=True, z=None, strands=0.006, x=None, j2=None):
    h = f.hd
    k = f.p['head']
    zc = (h['eye'][2] - 0.048 * k) if z is None else z
    xf = (h['front'] * 0.62) if x is None else x
    P = [
        egg((xf * 0.75, 0, zc - 0.004), (thick * 1.2, w, 0.030 * k), j='head', m=m),
        cone((xf * 0.9, 0, zc - 0.02), (xf * 1.02, 0, zc - L), w * 0.80, w * 0.18, j='head', m=m, k=0.035),
        egg((xf * 0.95, 0, zc - L * 0.45), (thick, w * 0.72, L * 0.42), j='head', m=m, k=0.03),
    ]
    if mous:
        P += [
            cone((xf * 1.42, 0.004, zc + 0.012 * k), (xf * 1.28, w * 0.92, zc - 0.012 * k), 0.011 * k, 0.005 * k, j='head', m=m, k=0.006),
            cone((xf * 1.42, -0.004, zc + 0.012 * k), (xf * 1.28, -w * 0.92, zc - 0.012 * k), 0.011 * k, 0.005 * k, j='head', m=m, k=0.006),
        ]
    return f.sculpt(P, joint='head', res=0.0055, disp=lambda v: strands * 1.2 * crease(v[:, 1] * 42 + nz(v, 22.0) * 0.7, 0.6), smooth_=1)


# ---- hard gear, all in hand space: grip at the origin, weapon pointing along +x, edge down -z
def blade(L, w, t=0.010, tip=0.18, x0=0.0, taper=0.82, leaf=0.0):
    n = 9
    X = np.linspace(0, 1 - tip, n)
    W = w * (1 - (1 - taper) * X / (1 - tip)) * (1 + leaf * np.sin(math.pi * X / (1 - tip)))
    pr = [(x0 + L * x, ww, t) for x, ww in zip(X, W)] + [(x0 + L * (1 - tip * 0.45), W[-1] * 0.62, t * 0.7), (x0 + L, 0.0008, 0.0008)]
    V = []
    for x, a, b in pr:
        V += [(x, 0, a), (x, b, 0), (x, 0, -a), (x, -b, 0)]
    m = len(pr)
    F = [(0, 1, 2, 3)[::-1]] + [
        (i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k)[::-1] for i in range(m - 1) for k in range(4)
    ]
    return np.array(V, float), F


def rod(L0, L1, r, seg=8, r2=None):
    return tube([(L0, 0, 0), ((L0 + L1) / 2, 0, 0), (L1, 0, 0)], [r, (r + (r2 or r)) / 2, r2 or r], seg)


def sword(f, j, L=0.36, w=0.024, steel=None, gold=None, grip=None, rot=(0, 0, 0), loc=(0, 0, 0), guard=0.05, leaf=0.0, tip=0.2, t=0.010):
    s = steel
    g = gold
    k = dict(rot=rot, loc=loc)
    f.add(j, blade(L, w, t, tip, x0=0.035, leaf=leaf), s, hard=25, **k)
    f.add(
        j,
        join(
            move(
                tube([(0.034, 0, -guard), (0.030, 0, -guard * 0.4), (0.030, 0, guard * 0.4), (0.034, 0, guard)], [0.007, 0.010, 0.010, 0.007], 8),
                (0, 0, 0),
            ),
            move(ball(0.012), (0.034, 0, -guard)),
            move(ball(0.012), (0.034, 0, guard)),
            move(ball(0.015), (-0.062, 0, 0)),
        ),
        g,
        **k
    )
    f.add(j, rod(-0.055, 0.03, 0.011), grip, **k)


def polearm(f, j, back, front, wood, head, mh, r=0.0105, rot=(0, 0, 0), loc=(0, 0, 0)):
    f.add(j, rod(-back, front, r), wood, rot=rot, loc=loc)
    f.add(j, move(head, (front, 0, 0)), mh, rot=rot, loc=loc, hard=25)


def outline(kind, n=40):
    t = np.arange(n) / n * 2 * math.pi
    c, s = np.cos(t), np.sin(t)
    if kind == 'round':
        return np.stack([c, s], 1)
    if kind == 'heater':
        y = np.where(s > 0, np.minimum(s * 1.6, 0.78), s * 1.25)
        x = c * np.where(s < 0, np.sqrt(np.clip(1 + s * 0.92, 0, 1)), 1.0) * np.where(s > 0.45, 1.0, 1.0)
        x = np.where(s > 0.0, np.sign(c) * np.minimum(np.abs(c) * 1.5, 1.0), np.sign(c) * np.clip(1 - np.abs(s) ** 1.8, 0, 1))
        return np.stack([x * 0.86, y], 1)
    if kind == 'oval':
        return np.stack([c * 0.72, s], 1)
    if kind == 'kite':
        x = np.where(s > 0, c, np.sign(c) * np.clip(1 - np.abs(s) ** 1.25, 0, 1))
        y = np.where(s > 0, s * 0.62, s * 1.35)
        return np.stack([x * 0.74, y], 1)


def shield(
    f, j, kind, R, m, rim, boss=None, emblem=None, memb=None, bulge=0.03, loc=(0, 0, 0), rot=(0, 0, 0), rimr=0.010, rings=9, back=None, th=0.012
):
    """face looks along +x; outline in the y (width) and z (height) plane"""
    O = outline(kind) * R
    n = len(O)
    r = np.linspace(0, 1, rings)[:, None]
    Y = O[:, 0] * r
    Z = O[:, 1] * r
    X = bulge * (1 - r**2) * np.ones(n)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    T = quads(rings, n)
    c = V[T].mean(1)
    ml = np.full(len(T), m)
    if emblem:
        ml = np.where([emblem(a / R, b / R) for a, b in c[:, 1:]], memb, ml)
    e = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 0].sum()
    T = T if e > 0 else T[:, ::-1]
    f.add(j, (V, T), 0, loc=loc, rot=rot, hard=0)
    f.parts[-1]['m'] = ml
    f.add(j, (V - np.array([th, 0, 0]), T[:, ::-1]), back if back is not None else rim, loc=loc, rot=rot, hard=0, tint=lambda v: np.full(len(v), 0.6))
    P = np.concatenate([np.zeros((n, 1)) - th * 0.4, O], 1)
    P = np.concatenate([P, P[:2]])
    f.add(j, tube(P, rimr, 6, False), rim, loc=loc, rot=rot, hard=0)
    if boss is not None:
        f.add(
            j, ball(R * 0.23, R * 0.26, R * 0.26, zmin=-1), boss, loc=tuple(np.array(loc) + eul(rot) @ np.array([bulge * 0.9, 0, 0])), rot=rot, hard=0
        )


def plume(f, j, pts, r0, m, loc=(0, 0, 0), dens=0.012, k=0.02):
    if LV[0] == 0:
        return None
    P = [
        cone(
            pts[i],
            pts[i + 1],
            r0 * (0.55 + 0.45 * math.sin(math.pi * min(1, (i + 0.6) / (len(pts) - 1)))),
            r0 * (0.55 + 0.45 * math.sin(math.pi * min(1, (i + 1.4) / (len(pts) - 1)))) if i < len(pts) - 2 else r0 * 0.3,
            j=j,
            m=m,
            k=k,
        )
        for i in range(len(pts) - 1)
    ]
    q = f.sculpt(
        [{**p, 'row': _sh(p['row'], loc), 'box': (p['box'][0] + loc, p['box'][1] + loc)} for p in P],
        joint=j,
        res=0.006,
        disp=lambda v: dens * nz(v, 55.0),
        smooth_=0,
    )
    return q


def _sh(r, l):
    r = r.copy()
    r[3:6] += np.array(l, np.float32)
    r[6:9] += np.array(l, np.float32)
    return r


def keel(y, h=0.012, w=0.030):
    return h * np.clip(1 - np.abs(y) / w, 0, 1)  # a crisp ridge down the middle


def lames(f, m, rim=None, n=3, a=-0.35, b=0.62, t=0.020, step=0.007, point=0.16, sm=7, r=0.0065, ridge=0.010, flare=0.012):
    """shoulder armour: overlapping fitted plates, each with a pointed lower edge and a ridge"""
    if LV[0] == 0:
        return
    if LV[0] == 1:
        b = a + (b - a) / n * max(1, n - 1)
        n = max(1, n - 1)
    e = np.linspace(a, b, n + 1)
    C = f.C
    sy = np.abs(C[:, 1]) - f.P['shL'][1]
    sx = C[:, 0] - f.P['shL'][0]
    pt = np.clip(1 - np.abs(sx) / 0.055, 0, 1) * point
    for i in range(n - 1, -1, -1):
        lo = e[i] - 0.14
        hi = e[i + 1] + pt - point * 0.5
        g = np.where(f.arm > 0.05, np.maximum(lo - f.ua, f.ua - hi) * 0.15, 9.0)
        g = np.maximum(g, (0.12 if i == 0 else 0.3) - f.arm)
        g = np.maximum(g, (-0.030 - sy) * 1.0)
        p = f.shell(
            g,
            t + step * (n - 1 - i) + flare * sst(lo + 0.1, hi, f.ua),
            m,
            sm=sm,
            disp=ridge * np.clip(1 - np.abs(sx) / 0.030, 0, 1),
            lip=0.014,
            hide=None,
        )
        if rim is not None:
            f.trim(p, r, rim)


def cuirass(f, m, rim=None, hem=0.60, point=0.030, t=0.024, sm=7, ridge=0.016, neck=0.36, r=0.0075, arm=0.42, waist=None):
    """breastplate fitted to the body with a centre ridge and a pointed waist"""
    if LV[0] == 0:
        m = f.M('#73492a', noise=0.14, rough=0.55, spec=0.5)
        rim = m if rim is None else rim
    C = f.C
    z = C[:, 2]
    y = C[:, 1]
    fr = C[:, 0] > 0
    edge = hem - point * np.clip(1 - np.abs(y) / 0.085, 0, 1)
    g = np.maximum(np.maximum(edge - z, (f.hw - neck) * 0.1), (f.arm - arm) * 0.12)
    g = np.maximum(g, -9)
    ch = sst(hem, f.P['shL'][2] - 0.06, z)
    p = f.shell(g, t, m, sm=sm, disp=np.where(fr, keel(y, ridge, 0.045) * (0.35 + 0.65 * ch), keel(y, -0.006, 0.02)) + 0.008 * ch, lip=0.016)
    if rim is not None:
        f.trim(p, r, rim)
    return p


def helm(f, m, rim=None, brow=0.012, cheek=-0.040, nape=-0.050, t=0.015, peak=0.03, ridge=0.016, sm=14, open_=0.60, nasal=0.0, r=0.0065, cone_=False):
    """helmet grown from the skull: ridge over the crown, cheek plates, pointed brow. Heights are from eye level"""
    k = f.p['head']
    C = f.C - f.P['head']
    x, y, z = C.T
    e = f.hd['eye'][2]
    a = np.abs(np.arctan2(y, x - 0.01)) / math.pi  # 0 front, 1 back
    lo = (
        np.where(
            a < open_ * 0.55,
            brow * k,
            np.where(
                a < open_, brow * k + (cheek * k - brow * k) * sst(open_ * 0.55, open_ * 0.72, a), cheek * k + (nape - cheek) * k * sst(open_, 1.0, a)
            ),
        )
        + e
        - 0.020 * k * np.clip(1 - a / 0.10, 0, 1) * (1 if nasal <= 0 else 1)
    )
    if nasal:
        lo = np.where(np.abs(y) < 0.0085 * k, e - nasal * k, lo)
    g = np.where(f.headw > 0.45, lo - z, 9.0)
    g = np.where((z < e + 0.004) & (x > -0.035), np.maximum(g, 0.040 * k - np.abs(y)), g)
    top_ = sst(e + 0.02 * k, f.hd['top'], z)
    p = f.shell(
        g,
        t + (peak * np.clip(1 - np.hypot(x - 0.012 * k, y) / (0.060 * k), 0, 1) ** 0.8 if cone_ else peak * top_**1.5),
        m,
        sm=sm,
        disp=np.clip(1 - np.abs(y) / 0.022, 0, 1) * ridge * sst(e, e + 0.05 * k, z),
        lip=0.014,
        hide=None,
    )
    if rim is not None:
        f.trim(p, r, rim)
    return p


def ribbonedge(P, w, h):  # square section strip along a path, for hard rims
    return tube(P, [w] * len(P), 4, False)


def gem_outline(w, h, cx=0.34, cy=0.26, drop=0.42):  # long cut stone with a pointed foot
    return np.array(
        [
            (-w * (1 - cx), h),
            (w * (1 - cx), h),
            (w, h * (1 - cy * 1.4)),
            (w * 0.94, -h * 0.42),
            (w * 0.42, -h * 0.86),
            (0, -h * (1 + drop * 0.45)),
            (-w * 0.42, -h * 0.86),
            (-w * 0.94, -h * 0.42),
            (-w, h * (1 - cy * 1.4)),
        ]
    )


def cutshield(f, j, w, h, m, rim, face_m=None, bulge=0.045, table=0.52, loc=(0, 0, 0), rot=(0, 0, 0), rimr=0.010, mark=None, mm=None, back=None):
    """shield cut like a stone: flat table, bevelled facets, every edge hard. Face looks along +x"""
    O = gem_outline(w, h)
    n = len(O)
    I = O * table + np.array([0, 0.0])
    V = [(0, a, b) for a, b in O] + [(bulge, a, b) for a, b in I]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    V = np.array(V, float)
    T = tris(F)
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 0].sum()
    T = T if nn > 0 else T[:, ::-1]
    q = V[T][:, :, 0].min(1) > bulge * 0.9
    f.add(j, (V, T[~q]), m, loc=loc, rot=rot, hard=12)
    f.add(j, (V, T[q]), face_m if face_m is not None else m, loc=loc, rot=rot, hard=12)
    f.add(
        j,
        (V * [0, 1, 1] - [0.012, 0, 0], T[:, ::-1]),
        back if back is not None else rim,
        loc=loc,
        rot=rot,
        hard=0,
        tint=lambda v: np.full(len(v), 0.55),
    )
    P = np.concatenate([np.zeros((n, 1)), O], 1)
    P = np.concatenate([P, P[:2]])
    f.add(j, tube(P, rimr, 4, False), rim, loc=loc, rot=rot, hard=20)
    P = np.concatenate([np.full((n, 1), bulge), I], 1)
    P = np.concatenate([P, P[:2]])
    f.add(j, tube(P, rimr * 0.62, 4, False), rim, loc=loc, rot=rot, hard=20)
    if mark is not None:
        f.add(
            j,
            move(prism(mark, 0.012), (0, 0, 0), (90, 0, 90)),
            mm,
            loc=tuple(np.array(loc) + eul(rot) @ np.array([bulge + 0.006, 0, 0])),
            rot=rot,
            hard=20,
        )


def boot(f, m, sole, top=1.25, cuff=None, point=0.0, wide=1.0, toe=1.0, r0=0.0, cuffm=None):
    """a made boot: shaft, ankle, instep, toe cap and a hard heeled sole, no toes showing"""
    fs = f.p['foot']
    li = f.p['limb']
    f.bf = np.minimum(f.bf, np.where((f.leg > 0.45) & (f.arm < 0.3), (top + 0.05 - f.ul) * 0.2, 9.0))
    for a, s in (('L', 1), ('R', -1)):
        A, K = f.P['ft' + a], f.P['kn' + a]
        H_ = f.P['hp' + a]
        T = K + (A - K) * (top - 1) if top >= 1 else K + (H_ - K) * (1 - top)
        c = (f.leg > 0.5) & (np.sign(f.C[:, 1]) == s) & (np.abs(f.C[:, 2] - T[2]) < 0.02)
        q = f.C[np.where(c)[0]]
        q = q[:]
        ce = (q[:, :2].min(0) + q[:, :2].max(0)) / 2
        rt = (np.ptp(q[:, 0]) + np.ptp(q[:, 1])) / 4 + 0.012 + r0
        g = s * 0.10
        j1 = 'kn' + a
        mid = K + (A - K) * 0.45
        cm = (f.leg > 0.5) & (np.sign(f.C[:, 1]) == s) & (np.abs(f.C[:, 2] - mid[2]) < 0.015)
        qm = f.C[np.where(cm)[0]]
        cc = (qm[:, :2].min(0) + qm[:, :2].max(0)) / 2
        rm = (np.ptp(qm[:, 0]) + np.ptp(qm[:, 1])) / 4 + 0.010
        tp = np.array([ce[0], ce[1], T[2]])
        md = np.array([cc[0], cc[1], mid[2]])
        an = A + [-0.004, 0, 0.012]
        P = (
            [cone(tp, K, rt, rt * 0.98, j='hp' + a, m=m, k=0.01), cone(K, md, rt * 0.98, rm, j=j1, m=m, k=0.01)]
            if top < 1
            else [cone(tp, md, rt, rm, j=j1, m=m, k=0.01)] if tp[2] > md[2] + 0.01 else [cone(tp, an, rt, 0.034 * li, j=j1, m=m, k=0.01)]
        ) + [
            cone(md if tp[2] > md[2] + 0.01 else tp, an, rm if tp[2] > md[2] + 0.01 else rt, 0.034 * li, j=j1, m=m, k=0.012),
            cone(A + [-0.014, 0, -0.014], A + [0.060 * fs * toe, 0.004 * s, -0.022], 0.032 * wide, 0.026 * wide, j='ft' + a, m=m, k=0.016),
            egg(A + [0.082 * fs * toe, 0.004 * s, -0.026], (0.040 * fs * toe, 0.028 * wide, 0.017), j='ft' + a, m=m, k=0.014),
            egg(A + [-0.026, 0, -0.018], (0.022, 0.025 * wide, 0.026), j='ft' + a, m=m, k=0.012),
        ]
        if point:
            P.append(
                cone(
                    A + [0.095 * fs * toe, 0.003 * s, -0.026],
                    A + [(0.12 + point) * fs, 0.002 * s, -0.018 + point * 0.35],
                    0.014,
                    0.003,
                    j='ft' + a,
                    m=m,
                    k=0.012,
                )
            )
        z0 = A[2] - 0.044
        P += [cut((0, 0, -1), -(z0 + 0.006)), cut((0, 0, 1), tp[2] + 0.012)]
        p = f.sculpt(P, res=0.0065, sig=0.012, smooth_=1)
        p['m'][:] = m
        zz = p['V'][:, 2]
        f.wrap(p, zz - (z0 + 0.0145), 0.006, sole, lip=0.006)
        f.add('ft' + a, prism([(-0.050, -0.024), (-0.012, -0.026), (-0.012, 0.026), (-0.050, 0.024)], 0.012), sole, loc=(0, 0, z0 - A[2] - 0.002))
        if cuff:
            pt = 0.022 * np.clip(1 - np.abs(np.arctan2(p['V'][:, 1] - tp[1], p['V'][:, 0] - tp[0])) / 1.1, 0, 1)
            w_ = f.wrap(p, np.maximum(tp[2] - cuff + pt * -1 - zz, -9), 0.010, cuffm if cuffm is not None else m, lip=0.012)
    return p


# ---- more for people and for bodies that are not flesh
def tufts(pts, m, k=0.006):
    """ragged fur: tapered points that break up a smooth outline. pts = (joint, base, tip, radius)"""
    return [cone(a, b, r, 0.0015, j=j, m=m, k=k) for j, a, b, r in pts]


def hand(H, s, m, j, r=0.0135, L=0.050, curl=1.0, n=4, sp=0.019, thumb=True):
    """a gripping hand: palm plus bent fingers, for sculpts. s=+1 left, -1 right"""
    P = [slab(H + [0.002, 0, -0.030], (0.036, 0.017, 0.032), rd=0.012, j=j, m=m, k=0.012)]
    for q in range(n):
        x = 0.030 - q * sp
        a = H + [x, s * 0.004, -0.055]
        b = a + [0.004, -s * 0.022 * curl, -0.018 * (1.6 - curl)]
        c = b + [0.002, -s * 0.020 * curl, 0.022 * curl - 0.016 * (1 - curl)]
        P += [cone(a, b, r, r * 0.92, j=j, m=m, k=0.005), cone(b, c, r * 0.92, r * 0.75, j=j, m=m, k=0.004)]
    if thumb:
        a = H + [0.034, -s * 0.004, -0.020]
        P += [
            cone(a, a + [0.016, -s * 0.018, -0.016], r * 1.1, r * 0.9, j=j, m=m, k=0.006),
            cone(a + [0.016, -s * 0.018, -0.016], a + [0.008, -s * 0.034, -0.024], r * 0.9, r * 0.7, j=j, m=m, k=0.004),
        ]
    return P


def hat(
    f,
    m,
    h=0.12,
    r0=0.075,
    r1=0.05,
    brim=0.045,
    band=None,
    bend=0.0,
    tilt=0.0,
    lift=0.0,
    wave=0.012,
    crush=0.004,
    sq=1.10,
    pr=None,
    bm=None,
    n=20,
    j='head',
    lx=-0.004,
    side=0.0,
    flat=True,
):
    """hand made hat: crown with creases and a lean, uneven brim. pr = radius profile over the height"""
    hd = f.hd
    z0 = hd['eye'][2] + 0.040 * f.p['head'] + lift
    th = np.arange(n) / n * 2 * math.pi
    ir = 1 + 0.035 * np.cos(3 * th + 0.7) + 0.02 * np.cos(5 * th)
    vs = np.linspace(0, 1, 8)
    rp = pr if pr is not None else (lambda v: r0 + (r1 - r0) * v)
    R = []
    for v in vs:
        r = rp(v) * ir * (1 + crush * 8 * crease(v * 2.6 + 0.1 * np.cos(th)) * (v > 0.05))
        R.append(np.stack([r * sq * np.cos(th) - bend * v * v, r * np.sin(th) + side * v * v, np.full(n, h * v - abs(bend) * 0.35 * v**3)], 1))
    V = np.concatenate(R + [np.array([[-bend, side, h - abs(bend) * 0.35 + 0.002]])])
    T = np.concatenate([quads(8, n), np.array([(7 * n + i, 7 * n + (i + 1) % n, 8 * n) for i in range(n)])])
    kw = dict(loc=(lx, 0, z0), rot=(0, tilt, 0))
    f.add(j, (V, T), m, hard=38, **kw)
    if brim:
        b0 = np.stack([r0 * ir * sq * np.cos(th) * 0.98, r0 * ir * np.sin(th) * 0.98, np.full(n, 0.004)], 1)
        b1 = np.stack([(r0 + brim) * ir * sq * np.cos(th), (r0 + brim * 0.92) * ir * np.sin(th), wave * np.cos(2 * th + 0.4) - 0.3 * brim * 0], 1)
        V = np.concatenate([b0, b1, b0 - [0, 0, 0.010], b1 - [0, 0, 0.010]])
        q = quads(2, n)
        i = np.arange(n)
        k = (i + 1) % n
        e = np.concatenate([np.stack([n + i, 3 * n + i, n + k], 1), np.stack([n + k, 3 * n + i, 3 * n + k], 1)])
        f.add(j, (V, np.concatenate([q[:, ::-1], q + 2 * n, e])), bm if bm is not None else m, hard=38, **kw)
    if band is not None:
        r = rp(0.06) * 1.07
        f.add(
            j, lathe([(r, 0.004), (r * 1.02, 0.008), (rp(0.26) * 1.09, h * 0.24), (rp(0.26) * 1.0, h * 0.25)], n), band, hard=35, sc=(sq, 1, 1), **kw
        )
    return z0


def eyes(f, iris, white='#f6f2e6', s=1.0):
    e = f.hd['eye']
    f.sym(
        'head',
        move(
            prism([(-0.010 * s, -0.006 * s), (0.010 * s, -0.006 * s), (0.010 * s, 0.006 * s), (-0.010 * s, 0.005 * s)], 0.008), (0, 0, 0), (90, 0, 90)
        ),
        f.M(white, emit=0.2, noise=0),
        loc=(e[0] + 0.002, e[1], e[2]),
    )
    f.sym(
        'head',
        move(
            prism([(-0.005 * s, -0.005 * s), (0.005 * s, -0.005 * s), (0.005 * s, 0.005 * s), (-0.005 * s, 0.005 * s)], 0.006), (0, 0, 0), (90, 0, 90)
        ),
        f.M(iris, noise=0),
        loc=(e[0] + 0.009, e[1], e[2]),
    )


def backbanner(f, pc, pole, trim, j='chest', h=0.62, w=0.17, l=0.34, loc=(-0.10, 0.0, 0.06)):
    """a tall back banner that marks the top rank of a line"""
    x, y, z = loc
    f.add(j, tube([(0, 0, -0.04), (-0.02, 0, h * 0.5), (-0.03, 0, h)], 0.009, 5), pole, loc=loc)
    f.add(j, tube([(-0.03, -0.012, h - 0.012), (-0.03, w, h - 0.012)], 0.007, 5), pole, loc=loc)
    V = []
    n = 5
    m = 7
    for i in range(m):
        for k in range(n):
            u = k / (n - 1)
            v = i / (m - 1)
            V.append((-0.03 + 0.014 * math.sin(u * 5 + v * 4), u * w, h - 0.02 - v * l * (1 - 0.16 * abs(2 * u - 1) * (v > 0.9))))
    T = quads(m, n, False)
    V = np.array(V)
    r = T.min(1) // n
    f.add(j, (np.concatenate([V, V + [0.006, 0, 0]]), np.concatenate([T, T[:, ::-1] + len(V)])), 0, loc=loc, hard=0)
    f.parts[-1]['m'] = np.tile(np.where((r == 0) | (r == m - 2), trim, pc), 2)


def grow(f, joint, k, start=0):
    """make everything fixed to one joint larger, about that joint"""
    i = f.jn.index(joint)
    P = f.P[joint]
    for p in f.parts[start:]:
        if p['space'] == 1 and (p['wi'][:, 0] == i).all():
            p['V'] = P + (p['V'] - P) * k
            p['C'] = p['V']


def limbs(f, arm, leg, hand, shoe, ra=(0.030, 0.026, 0.022), rl=(0.044, 0.036, 0.028), sock=None, sole=None, round_=0, fist=True, res=0.0072):
    P = f.P
    for a, s in (('L', 1), ('R', -1)):
        S, E, H_ = P['sh' + a], P['el' + a], P['ha' + a]
        f.sculpt(
            [
                egg(S, (ra[0] * 1.25,) * 3, j='sh' + a, m=arm),
                cone(S, E, ra[0], ra[1], j='sh' + a, m=arm, k=0.012),
                cone(E, H_, ra[1], ra[2], j='el' + a, m=arm, k=0.012),
                *(
                    hand(H_ + [0, 0, 0.012], s, hand, 'ha' + a, r=0.0115, sp=0.0165)
                    if fist
                    else [egg(H_ + [0, 0, -0.022], (0.030, 0.026, 0.032), j='ha' + a, m=hand, k=0.004)]
                ),
            ],
            res=res,
            sig=0.014,
            smooth_=0,
        )
        T, K, F = P['hp' + a], P['kn' + a], P['ft' + a]
        f.sculpt(
            [
                egg(T, (rl[0] * 1.15,) * 3, j='hp' + a, m=leg),
                cone(T, K, rl[0], rl[1], j='hp' + a, m=leg, k=0.012),
                cone(K, F + [0, 0, 0.0], rl[1], rl[2], j='kn' + a, m=sock if sock is not None else leg, k=0.008),
            ],
            res=res,
            sig=0.014,
            smooth_=0,
        )
        z0 = F[2] - F[2]
        f.sculpt(
            [
                cone(F + [-0.012, 0, -0.004], F + [0.056, s * 0.004, -F[2] + 0.026], 0.030, 0.026, j='ft' + a, m=shoe, k=0.012),
                egg(F + [0.076, s * 0.004, -F[2] + 0.022], (0.040, 0.028, 0.022), j='ft' + a, m=shoe, k=0.012),
                egg(F + [-0.024, 0, -F[2] + 0.024], (0.022, 0.026, 0.026), j='ft' + a, m=shoe, k=0.012),
                cut((0, 0, -1), -0.004),
            ],
            res=0.0066,
            smooth_=0,
        )
        f.add(
            'ft' + a,
            prism([(-0.050, -0.026), (0.10, -0.024), (0.118, 0), (0.10, 0.026), (-0.050, 0.026)], 0.012),
            sole if sole is not None else shoe,
            loc=(0, 0, -F[2]),
        )


def dollhead(
    f,
    skin,
    hair=None,
    brow='#3a2414',
    eye='#1c100a',
    s=1.0,
    nose=1.0,
    jaw=1.0,
    cheeks=None,
    hairl=0.0,
    mous=None,
    lips=None,
    ears=True,
    old=0,
    wide=1.0,
):
    """a carved head: planed skull, brow, nose and jaw, eyes set under the brow"""
    M = f.M
    q = [
        egg((0.0, 0, 0.062 * s), (0.068 * s, 0.060 * s * wide, 0.074 * s), j='head', m=skin),
        slab((0.022 * s, 0, 0.020 * s), (0.040 * s, 0.044 * s * wide, 0.030 * s * jaw), rd=0.018 * s, j='head', m=skin, k=0.016 * s),
        cone((0.060 * s, -0.030 * s * wide, 0.076 * s), (0.064 * s, 0, 0.068 * s), 0.011 * s, 0.012 * s, j='head', m=skin, k=0.008 * s),
        cone((0.060 * s, 0.030 * s * wide, 0.076 * s), (0.064 * s, 0, 0.068 * s), 0.011 * s, 0.012 * s, j='head', m=skin, k=0.008 * s),
        cone((0.062 * s, 0, 0.064 * s), (0.084 * s * (0.6 + 0.4 * nose), 0, 0.036 * s), 0.010 * s, 0.014 * s * nose, j='head', m=skin, k=0.006 * s),
        *[egg((0.067 * s, q_ * 0.024 * s * wide, 0.056 * s), (0.012 * s, 0.013 * s, 0.008 * s), k=0.003, sub=1) for q_ in (1, -1)],
    ]
    if ears:
        q += [
            slab(
                (-0.004 * s, q_ * 0.060 * s * wide, 0.050 * s),
                (0.012 * s, 0.012 * s, 0.020 * s),
                (0, 0, q_ * 20),
                rd=0.007 * s,
                j='head',
                m=skin,
                k=0.005 * s,
            )
            for q_ in (1, -1)
        ]
    f.sculpt(q, joint='head', res=0.0056 * max(0.8, s), smooth_=0)
    f.hd = dict(
        top=0.136 * s,
        front=0.066 * s,
        back=-0.066 * s,
        side=0.060 * s * wide,
        chin=-0.012 * s,
        eye=np.array([0.060 * s, 0.024 * s * wide, 0.056 * s]),
        brow=(0.066 * s, -0.066 * s, 0.060 * s),
    )
    f.sym('head', ball(0.0082 * s, seg=7, rings=5), M(eye, noise=0, spec=1.8, rough=0.1), loc=(0.062 * s, 0.024 * s * wide, 0.055 * s), hard=0)
    f.sym(
        'head',
        move(
            prism([(-0.015 * s, -0.003 * s), (0.015 * s, -0.005 * s), (0.014 * s, 0.003 * s), (-0.013 * s, 0.004 * s)], 0.007), (0, 0, 0), (90, 0, 90)
        ),
        M(brow, noise=0.05),
        loc=(0.066 * s, 0.026 * s * wide, 0.076 * s),
        hard=20,
    )
    f.add(
        'head',
        move(
            prism([(-0.018 * s, -0.002 * s), (0.018 * s, -0.002 * s), (0.013 * s, 0.004 * s), (-0.013 * s, 0.004 * s)], 0.006), (0, 0, 0), (90, 0, 90)
        ),
        lips if lips is not None else M('#8a3a30', noise=0),
        loc=(0.060 * s, 0, 0.020 * s),
        hard=20,
    )
    if cheeks is not None:
        f.sym('head', ball(0.012 * s, 0.012 * s, 0.010 * s, seg=8, rings=5), cheeks, loc=(0.050 * s, 0.036 * s * wide, 0.034 * s), hard=0)
    if hair is not None:
        h = [egg((-0.010 * s, 0, 0.078 * s), (0.070 * s, 0.066 * s * wide, 0.066 * s), j='head', m=hair), cut((1, 0, -0.35), 0.026 * s)]
        if hairl:
            h += [
                cone(
                    (-0.030 * s, q_ * 0.040 * s, 0.050 * s),
                    (-0.040 * s, q_ * 0.050 * s, 0.050 * s - hairl),
                    0.030 * s,
                    0.012 * s,
                    j='head',
                    m=hair,
                    k=0.010 * s,
                )
                for q_ in (-1, 0, 1)
            ]
        f.sculpt(
            h, joint='head', res=0.0062, smooth_=0, disp=lambda v: 0.004 * crease(np.arctan2(v[:, 1], v[:, 0] + 0.02) * 8 / math.pi + v[:, 2] * 9)
        )
    if mous is not None:
        f.sym(
            'head',
            tube(
                [(0.074 * s, 0.002 * s, 0.030 * s), (0.072 * s, 0.026 * s, 0.024 * s), (0.060 * s, 0.052 * s, 0.034 * s)],
                [0.009 * s, 0.008 * s, 0.0015 * s],
                5,
            ),
            mous,
            hard=30,
        )


def ruff(f, m, r=0.105, h=0.034, n=22, z=None, j='neck', loc=(0, 0, 0.012)):
    th = np.arange(n * 2) / (n * 2) * 2 * math.pi
    V = []
    for rr, zz in ((r * 0.45, 0.5), (r, 1.0), (r, -1.0), (r * 0.45, -0.5)):
        V.append(np.stack([rr * np.cos(th), rr * np.sin(th), h * 0.5 * zz + (h * 0.30 * np.where(np.arange(n * 2) % 2, 1, -1)) * (rr == r)], 1))
    f.add(j, (np.concatenate(V), quads(4, n * 2)[:, ::-1]), m, loc=loc, hard=16)


def coat(f, m, trim, hem=0.34, flare=0.055, sleeve=1.72, gap=26, lap=None, folds=7, t=0.017, cuff=True, collar=0.030, sm=5, back=0.0):
    """tailored coat: fitted body, open skirt, turned cuffs and a standing collar"""
    c = f.shell(np.maximum(top(f, 0.575, sleeve, 0.36), -9), t, m, sm=sm, disp=0.005 * crease(f.ua * 3.2 + f.C[:, 0] * 6) * (f.arm > 0.5))
    f.trim(c, 0.006, trim)
    skirt(f, 0.585, hem, flare, m, folds=folds, amp=0.016, mhem=trim, hemw=0.014, gap=(0, gap), pad=0.016, back=back)
    if cuff:
        f.trim(f.shell(cuffs(f, 1.36, 1.80), t + 0.012, lap if lap is not None else trim), 0.005, trim)
    if collar:
        f.trim(
            f.shell(
                np.where(f.arm > 0.4, 9.0, np.abs(f.C[:, 2] - (f.P['neck'][2] + 0.006)) - collar),
                t + 0.016,
                lap if lap is not None else m,
                sm=8,
                hide=None,
            ),
            0.004,
            trim,
        )
    return c


def hood(f, m, lining, point=0.10, j='head', open_=(0.074, 0.058, 0.070)):
    f.sculpt(
        [
            egg((-0.004, 0, 0.050), (0.098, 0.092, 0.104), j=j, m=m),
            cone((-0.05, 0, 0.10), (-0.06 - point * 0.7, 0, 0.10 - point * 0.3), 0.050, 0.008, j=j, m=m, k=0.03),
            cone((0.0, 0, -0.02), (-0.01, 0, -0.095), 0.092, 0.122, j=j, m=m, k=0.03),
            egg((0.092, 0, 0.040), open_, k=0.010, sub=1),
        ],
        joint=j,
        res=0.0072,
        smooth_=0,
        disp=lambda v: 0.005 * crease(np.arctan2(v[:, 1], v[:, 2] + 0.02) * 1.6 + v[:, 0] * 7),
    )


SKINS = ('#f0c8a4', '#e0a87e', '#d49a72', '#b87a4e', '#8d5a38', '#5c3a24')


# ---------------------------------------------------------------- bow and gun. Their moving parts (string, arrow, flash) are set by anim.archer and anim.gunner
def bow(f, wood, shaft, tip, string, H=0.33, quiver=None, rim=None):
    """a bow in the left hand, upright, with a string and an arrow that follow the drawing hand. quiver, rim: materials for arrows on the back"""
    P = [
        (-0.035, 0, -H * 1.02),
        (0.012, 0, -H * 0.92),
        (0.055, 0, -H * 0.55),
        (0.020, 0, -H * 0.12),
        (0.018, 0, 0),
        (0.020, 0, H * 0.12),
        (0.055, 0, H * 0.55),
        (0.012, 0, H * 0.92),
        (-0.035, 0, H * 1.02),
    ]
    g = f.gr['L']
    f.add('haL', tube(P, [0.005, 0.009, 0.0125, 0.0145, 0.0165, 0.0145, 0.0125, 0.009, 0.005], 6), wood, loc=tuple(g))
    f.bow = H
    f.joint('ar', 'haL', tuple(g))
    f.add('ar', tube([(-0.27, 0, 0), (0.10, 0, 0)], [0.0060, 0.0060], 5), shaft)
    f.add('ar', move(blade(0.055, 0.016, 0.007, 0.7, x0=0), (0.095, 0, 0)), tip, hard=20)
    [
        f.add('ar', move(prism([(0, 0), (0.055, 0), (0.030, 0.020), (-0.012, 0.020)], 0.004, -0.002), (-0.275, 0, 0), (90 * i, 0, 0)), string)
        for i in (0, 2, 1)
    ]
    for s, n in ((1, 'stU'), (-1, 'stD')):
        f.joint(n, 'haL', tuple(g + [-0.035, 0, s * H * 1.02]))
        f.add(n, tube([(0, 0, 0), (0, 0, -s * H * 1.02)], 0.0036, 4), string)
    if quiver is not None:
        for q, m in (
            ([(0.036, -0.17), (0.042, -0.16), (0.050, 0.10), (0.054, 0.112), (0.046, 0.112)], quiver),
            ([(0.051, 0.080), (0.058, 0.092), (0.058, 0.112), (0.050, 0.118)], rim if rim is not None else quiver),
        ):
            f.add('chest', lathe(q, 8), m, loc=(-0.115, -0.03, 0.05), rot=(24, -10, 0), hard=28)
        for i, a in enumerate(np.arange(5) * 1.257):
            f.add(
                'chest',
                tube(
                    [
                        (-0.115 + 0.018 * math.cos(a), -0.080 + 0.018 * math.sin(a), 0.14),
                        (-0.135 + 0.024 * math.cos(a), -0.125 + 0.024 * math.sin(a), 0.255),
                    ],
                    0.0052,
                    4,
                ),
                shaft,
            )
            f.add(
                'chest',
                move(prism([(-0.012, 0), (0.012, 0), (0.012, 0.045), (-0.012, 0.045)], 0.004, -0.002), (0, 0, 0), (114, 0, 50 * i)),
                string,
                loc=(-0.133 + 0.024 * math.cos(a), -0.118 + 0.024 * math.sin(a), 0.235),
                hard=20,
            )
    f.shot = ('haL', tuple(g + [0.12, 0, 0]))
    return f  # where the arrow leaves, for make.py


def flash(f, j, loc, s=1.0):
    """fire and smoke at a muzzle, on joints of their own, unseen until anim.gunner shows them"""
    M = f.M
    f1 = M('#fff0a0', emit=2.2, noise=0)
    f2 = M('#ff9a2a', emit=1.8, noise=0)
    sm = M('#d8d4cc', noise=0.08, rough=1.0, emit=0.06)
    f.joint('mf', j, loc)
    f.joint('ms', j, loc)
    f.sculpt(
        [
            egg((0.04 * s, 0, 0), (0.050 * s, 0.030 * s, 0.030 * s), j='mf', m=f1),
            *[
                cone((0.03 * s, 0, 0), (0.15 * s, 0.075 * s * math.cos(a), 0.075 * s * math.sin(a)), 0.024 * s, 0.002, j='mf', m=f2, k=0.01)
                for a in np.arange(5) * 1.257
            ],
            cone((0.04 * s, 0, 0), (0.23 * s, 0, 0), 0.028 * s, 0.003, j='mf', m=f1, k=0.01),
        ],
        joint='mf',
        res=0.0095 * max(0.8, s),
        smooth_=0,
    )
    f.sculpt(
        [
            egg((x * s, y * s, z * s), (a * s, b * s, c * s), j='ms', m=sm, k=0.012)
            for x, y, z, a, b, c in (
                (0.05, 0, 0, 0.055, 0.045, 0.045),
                (0.12, 0.02, 0.02, 0.050, 0.042, 0.045),
                (0.10, -0.03, 0.03, 0.042, 0.040, 0.040),
                (0.17, -0.01, 0.03, 0.036, 0.030, 0.034),
            )
        ],
        joint='ms',
        res=0.0100 * max(0.8, s),
        smooth_=0,
        disp=lambda v: 0.006 * nz(v, 18.0),
    )


def gun(f, wood, iron, brass, wide=False, fire=True):
    """a long gun held by the right hand, or a short one with a wide mouth"""
    G = f.gr['R']
    f.add(
        'haR',
        move(
            prism([(-0.27, -0.052), (-0.255, 0.010), (-0.05, 0.020), (0.24, 0.014), (0.24, -0.010), (0.0, -0.018), (-0.12, -0.046)], 0.034, -0.017),
            rot=(90, 0, 0),
        ),
        wood,
        loc=tuple(G),
        hard=22,
    )
    f.add(
        'haR',
        (
            tube([(-0.04, 0, 0.022), (0.20, 0, 0.020), (0.32, 0, 0.020), (0.37, 0, 0.020)], [0.017, 0.018, 0.024, 0.046], 8)
            if wide
            else tube([(-0.04, 0, 0.020), (0.30, 0, 0.018), (0.44, 0, 0.018)], [0.013, 0.012, 0.012], 8)
        ),
        iron,
        loc=tuple(G),
        hard=26,
    )
    for x in (0.10, 0.22):
        f.add(
            'haR',
            lathe([(0.017, x), (0.021, x + 0.004), (0.017, x + 0.016)], 8, False),
            brass,
            loc=(G[0], G[1], G[2] + 0.010),
            rot=(0, 90, 0),
            hard=24,
        )
    f.add('haR', tube([(-0.05, -0.020, 0.024), (-0.065, -0.024, 0.062), (-0.035, -0.024, 0.066)], [0.010, 0.008, 0.004], 4), brass, loc=tuple(G))
    f.add('haR', tube([(-0.02, 0, -0.018), (-0.01, 0, -0.050), (-0.07, 0, -0.050)], 0.005, 4), brass, loc=tuple(G))
    m = (G[0] + (0.38 if wide else 0.45), G[1], G[2] + 0.018)
    if fire:
        flash(f, 'haR', m, 0.9)
    f.shot = ('haR', m)
    f.fore = (G[0] + (0.10 if wide else 0.15), G[1], G[2] - 0.004)
    return f  # the muzzle, and where the left hand holds it
