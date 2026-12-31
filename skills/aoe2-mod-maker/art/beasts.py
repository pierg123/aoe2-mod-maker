"""Animals, riders, wheels and machines. q=horse() or q=quad(...)+torso4(...) makes the animal, ride(q,rider,...) puts a figure on it, engine({...}) builds anything out of named moving parts."""

from wear import *
import anim as A


def mount(q, h, joint, seat, scale=0.88):
    """put figure h on quadruped q; h's joints are renamed h_*"""
    n0 = len(q.jn)
    m0 = len(q.M)
    q.M.extend(h.M)
    for j in h.jn:
        n = 'h_' + j
        q.jn.append(n)
        q.par[n] = joint if h.par[j] is None else 'h_' + h.par[j]
        q.P[n] = h.P[j]
        q.O[n] = np.array(seat, float) - np.array([0, 0, h.P['hips'][2] * scale]) if j == 'root' else h.O[j]
        if j in h.Bi:
            q.Bi[n] = h.Bi[j]
    for p in h.parts:
        p = dict(p)
        p['wi'] = p['wi'] + n0
        p['m'] = p['m'] + m0
        q.parts.append(p)
    q.hs = scale
    return q


def rideposes(f, ql, hl, mode='feet', lift=None):
    out = []
    for a, b in zip(ql, hl):
        d = A.qpose(a)
        hp = A.pose(b)
        r = hp.pop('root')
        d.update({'h_' + k: v for k, v in hp.items()})
        d['h_root'] = {'R': r['R'], 't': r['t'], 's': f.hs}
        A.ground(f, d, mode, A.QF)
        if lift:
            r = d['root']
            d['root'] = {**r, 't': (r['t'][0], r['t'][1], r['t'][2] + lift(a))}
        out.append(d)
    return out


RIDE = {
    'lL.f': 78,
    'lR.f': 78,
    'lL.o': 34,
    'lR.o': 34,
    'lL.k': 84,
    'lR.k': 84,
    'sp.f': 4,
    'hd.f': -8,
    'aL.f': 34,
    'aL.o': 10,
    'aL.e': 52,
    'aL.w': 0,
    'aR.f': 20,
    'aR.o': 28,
    'aR.e': 60,
    'aR.aim': 62,
}


def ridepack(f, qb, hb, hat, walk=None, scale=0.86, n=15, run=True):
    f.build()
    I = A.qidle(qb)
    W = walk or (A.qrun(qb, n) if run else A.qwalk(qb, n))
    At = [dict(qb) for _ in range(15)]
    for i, d in enumerate(At):
        u = math.sin(math.pi * i / 14)
        d['nk.f'] = d.get('nk.f', 0) - 10 * u
        d['ch.f'] = -5 * u
        d['fR.f'] = d.get('fR.f', 0) + 22 * u
        d['fR.k'] = d.get('fR.k', 0) - 30 * u
    hw = []
    for i in range(len(W)):
        ph = 2 * math.pi * i / len(W)
        d = dict(hb)
        d['sp.f'] = hb.get('sp.f', 0) + 12 + 5 * math.sin(ph)
        d['hd.f'] = -14
        d['rt.z'] = 0.012 * math.sin(ph + 1)
        hw.append(d)
    D = A.qdie(qb)
    hd = A.keys([(0, {}), (0.4, {'sp.f': 26, 'aR.f': 80, 'aL.f': 80, 'hd.f': 18}), (1, {'sp.f': 34, 'sp.s': 20})], 15, base=hb)
    z = lambda p: p.get('_z', 0.0)
    return dict(
        fig=f,
        scale=scale,
        idle=rideposes(f, I, A.idle(hb)),
        walk=rideposes(f, W, hw, lift=z),
        attack=rideposes(f, At, hat),
        death=rideposes(f, D, hd, 'all'),
    )


def torso4(
    f,
    fur,
    dark,
    ch=(0.13, 0.105, 0.13),
    be=(0.14, 0.09, 0.10),
    hi=(0.12, 0.10, 0.115),
    lr=(0.060, 0.042, 0.032),
    paw='paw',
    claw=None,
    hoof=None,
    tuft=0.6,
    amp=0.004,
    freq=20,
    nk=(0.085, 0.060),
    belly=None,
    ridge=0.0,
    k=0.05,
    tail=None,
    sig=0.035,
    res=0.0095,
):
    """a natural four legged body: ribcage, waist, haunches, muscled legs, paws or hooves"""
    P = f.P
    B, C_, N, H = P['body'], P['chest'], P['neck'], P['head']
    fd = lambda v: amp * crease(v[:, 0] * freq * 0.55 + v[:, 2] * freq * 0.6 + nz(v, freq * 0.7) * 1.3, 0.7)
    mid = (B + C_) / 2
    pr = [
        egg(B + [0, 0, 0], hi, j='body', m=fur),
        egg(mid + [-0.01, 0, -0.012], be, j='body', m=fur, k=k),
        egg(C_ + [0.045, 0, -0.008], ch, j='chest', m=fur, k=k),
        cone(C_ + [0.10, 0, 0.035], H + [-0.015, 0, -0.005], nk[0], nk[1], j='neck', m=fur, k=k * 0.8),
    ]
    if belly is not None:
        pr += [
            egg(mid + [0, 0, -be[2] * 0.62], (be[0] * 1.1, be[1] * 0.72, be[2] * 0.55), j='body', m=belly, k=0.02, pri=0.010),
            egg(C_ + [0.085, 0, -ch[2] * 0.55], (ch[0] * 0.6, ch[1] * 0.62, ch[2] * 0.5), j='chest', m=belly, k=0.02, pri=0.010),
        ]
    if ridge:
        pr += tufts(
            [('chest', C_ + [0.05 - 0.05 * i, 0, ch[2] * 0.82], C_ + [-0.03 - 0.05 * i, 0, ch[2] + ridge], 0.026) for i in range(3)]
            + [('body', B + [0.14 - 0.06 * i, 0, hi[2] * 0.80], B + [0.06 - 0.06 * i, 0, hi[2] + ridge * 0.6], 0.022) for i in range(3)],
            dark,
        )
    f.sculpt(pr, res=res, sig=sig, disp=fd, smooth_=0)

    def foot(j, p, r, front):
        if hoof is not None:
            return [cone(p + [0, 0, 0.02], p + [0.012, 0, -0.030], r * 0.95, r * 1.25, j=j, m=hoof, k=0.004), cut((0, 0, -1), -(p[2] - 0.042))]
        q = [slab(p + [0.022, 0, -0.018], (r * 1.35, r * 1.10, 0.020), rd=0.012, j=j, m=dark, k=0.010)] + [
            egg(p + [0.022 + r * 1.25, o * r * 0.72, -0.022], (0.017, 0.0105, 0.015), j=j, m=dark, k=0.004) for o in (-1, 0, 1)
        ]
        if claw is not None:
            q += [
                cone(p + [0.034 + r * 1.25, o * r * 0.72, -0.018], p + [0.064 + r * 1.25, o * r * 0.80, -0.034], 0.0075, 0.001, j=j, m=claw, k=0.0)
                for o in (-1, 0, 1)
            ]
        return q

    for a, s in (('L', 1), ('R', -1)):
        U, L_, Pw = P['f' + a + 'u'], P['f' + a + 'l'], P['f' + a + 'p']
        j = 'f' + a
        q = [
            egg(U + [0, s * 0.004, 0.030], (ch[0] * 0.52, ch[1] * 0.42, ch[2] * 0.66), (0, -14, 0), j=j + 'u', m=fur),
            cone(U, L_, lr[0], lr[1], j=j + 'u', m=fur, k=0.025),
            cone(L_, L_ + (Pw - L_) * 0.4, lr[1], lr[1] * 0.95, j=j + 'l', m=fur, k=0.012),
            cone(L_ + (Pw - L_) * 0.4, Pw, lr[1] * 0.95, lr[2], j=j + 'l', m=dark if hoof is None else fur, k=0.012),
            *foot(j + 'p', Pw, lr[2], True),
        ]
        if tuft:
            q += tufts(
                [
                    (j + 'l', L_ + [-0.02, 0, 0.0], L_ + [-0.06 * tuft - 0.03, s * 0.006, -0.050 * tuft], lr[1] * 0.5),
                    (j + 'u', U + [-0.02, s * 0.02, -0.05], U + [-0.05 * tuft - 0.035, s * 0.034, -0.110], lr[0] * 0.45),
                ],
                dark,
            )
        f.sculpt(q, res=res * 0.85, sig=sig * 0.6, disp=fd, smooth_=0)
        U, L_, Mt, Pw = P['b' + a + 'u'], P['b' + a + 'l'], P['b' + a + 'm'], P['b' + a + 'p']
        j = 'b' + a
        q = [
            egg(U + [0.008, s * 0.004, 0.0], (hi[0] * 0.72, hi[1] * 0.44, hi[2] * 0.86), (0, 14, 0), j=j + 'u', m=fur),
            cone(U, L_, lr[0] * 1.15, lr[1] * 1.1, j=j + 'u', m=fur, k=0.025),
            cone(L_, Mt, lr[1] * 1.05, lr[2] * 0.98, j=j + 'l', m=fur, k=0.014),
            cone(Mt, Pw, lr[2] * 0.98, lr[2] * 0.92, j=j + 'm', m=dark if hoof is None else fur, k=0.010),
            *foot(j + 'p', Pw, lr[2] * 0.95, False),
        ]
        if tuft:
            q += tufts(
                [
                    (j + 'u', U + [-0.04, s * 0.01, -0.05], U + [-0.075 * tuft - 0.04, s * 0.022, -0.100], lr[0] * 0.5),
                    (j + 'l', Mt + [-0.006, 0, 0.012], Mt + [-0.045 * tuft - 0.01, 0, -0.004], lr[2] * 0.55),
                ],
                dark,
            )
        f.sculpt(q, res=res * 0.85, sig=sig * 0.6, disp=fd, smooth_=0)
    return fd


def tailof(f, m, tip, r=(0.030, 0.026, 0.020, 0.004), drop=0.0, bush=0.0):
    a, b, c = f.P['t1'], f.P['t2'], f.P['t3']
    e = c + [-0.10, 0, drop]
    q = [
        cone(a + [0.02, 0, 0], b, r[0], r[1], j='t1', m=m),
        cone(b, c, r[1] + bush, r[2] + bush, j='t2', m=m),
        cone(c, e, r[2] + bush, r[3], j='t3', m=tip),
    ]
    q += (
        tufts(
            [
                ('t2', b + [-0.02, 0, -0.01], b + [-0.10, 0, -0.05], 0.024),
                ('t3', c, c + [-0.10, 0, -0.045], 0.022),
                ('t3', c + [0, 0, 0.01], c + [-0.10, 0, 0.050], 0.020),
            ],
            tip,
        )
        if bush
        else []
    )
    f.sculpt(q, res=0.0085, sig=0.02, smooth_=0)


def wheelgeo(f, j, R, w, wood, iron_, hub, n=14, spk=8, sm=None, loc=(0, 0, 0)):
    k = dict(loc=loc, rot=(90, 0, 0))
    f.add(
        j,
        lathe([(R * 0.78, -w * 0.42), (R * 0.96, -w * 0.5), (R * 0.96, w * 0.5), (R * 0.78, w * 0.42), (R * 0.78, -w * 0.42)], n, False),
        wood,
        hard=30,
        **k,
    )
    f.add(j, lathe([(R * 0.955, -w * 0.42), (R * 1.03, -w * 0.42), (R * 1.03, w * 0.42), (R * 0.955, w * 0.42)], n, False), iron_, hard=30, **k)
    f.add(j, lathe([(R * 0.16, -w * 0.75), (R * 0.20, -w * 0.6), (R * 0.20, w * 0.6), (R * 0.16, w * 0.75), (0, w * 0.8)], 8), hub, hard=30, **k)
    for i in range(spk):
        f.add(
            j,
            move(box(R * 0.72, w * 0.42, R * 0.15, 0.003), (R * 0.46, 0, 0)),
            sm if sm is not None and i % 2 else wood,
            loc=loc,
            rot=(0, i * 360 / spk, 0),
        )


def engine(joints):
    """figure made of named moving parts: {name:(parent,offset)}"""
    f = Fig(human_=False)
    f.p = dict(head=1.0)
    f.hd = {}
    for n, (p, o) in joints.items():
        f.joint(n, p, o)
    return f


def epack(f, idle, walk, attack=None, death=None, scale=1.0, **k):
    """poses given directly as {joint: matrix or dict}"""
    f.build()
    P = lambda l: [
        (
            A.ground(
                f,
                {'root': {'R': q.get('_r', np.eye(3)), 't': (q.get('_x', 0), 0, q.get('_z', 0.0))}, **{a: b for a, b in q.items() if a[0] != '_'}},
                'all',
            )
            if not q.get('_fly')
            else {'root': {'R': q.get('_r', np.eye(3)), 't': (q.get('_x', 0), 0, q['_fly'])}, **{a: b for a, b in q.items() if a[0] != '_'}}
        )
        for q in l
    ]
    d = dict(fig=f, scale=scale, idle=P(idle), walk=P(walk), **k)
    d['attack'] = P(attack) if attack else d['idle']
    d['death'] = P(death) if death else d['idle'][:1] * 15
    return d


def collapse(n, parts, roll=0.0, drop=0.0):
    """a machine comes apart: parts = {joint:(axis fn, final angle, (dx,dy,dz))}"""
    out = []
    for i in range(n):
        u = min(1, i / (n * 0.62))
        e = u * u
        q = {}
        for j, (ax, a, d) in parts.items():
            q[j] = {'R': ax(a * e), 't': tuple(np.array(d) * e)}
        q['_r'] = rx(roll * e)
        q['_z'] = 0
        out.append(q)
    return out


def mantle(f, pc, tr, x0, x1, ry_, rz_, zc, reach=1.75, dag=3.5, j=('body', 'chest'), deep=0.055, n=30, rows=20):
    """cloth thrown over a beast's back, pointed hem"""
    if LV[0] in (0, 3):
        tr = f.M('#3a2718', noise=0.12, rough=0.6) if LV[0] == 0 else f.M.metal('#f4c542', rough=0.16)
    u = np.linspace(-1, 1, n)
    s_ = np.linspace(0, 1, rows)[:, None]
    th = u * reach
    X = x0 + (x1 - x0) * s_
    dr = 0.030 * crease(u * 5) * sst(0.5, 1.0, np.abs(u))
    Z = zc + rz_ * np.cos(th) * np.ones((rows, 1)) - deep * sst(0.80, 1.0, np.abs(u)) * (1 + tri(s_ * dag))
    Y = (ry_ + dr * 0.35) * np.sin(th)
    Vb = np.stack([X * np.ones(n), Y * np.ones((rows, 1)), Z], -1).reshape(-1, 3)
    T = quads(rows, n, False)
    r = T.min(1) // n
    c = T.min(1) % n
    ed = (c < 1) | (c >= n - 2) | (r < 1) | (r >= rows - 2)
    W = np.zeros((len(Vb), len(f.jn)))
    q = np.repeat(s_[:, 0], n)
    W[:, f.jn.index(j[0])] = 1 - sst(0.35, 0.85, q)
    W[:, f.jn.index(j[1])] = sst(0.35, 0.85, q)
    return f.put(
        np.concatenate([Vb, Vb * [1, 0.96, 1] - [0, 0, 0.010]]),
        np.concatenate([T, T[:, ::-1] + len(Vb)]),
        np.concatenate([np.where(ed, tr, pc)] * 2),
        W=np.concatenate([W, W]),
        tint=np.concatenate([1 + 0.22 * np.tile(crease(u * 5) * sst(0.4, 1.0, np.abs(u)), rows), 0.4 * np.ones(len(Vb))]),
    )


def spines(f, m, p0, n, L, dx=0.082, joints=('body', 'chest')):
    for i in range(n):
        p = np.array(p0) + [dx * i, 0, 0.008 * i]
        j = joints[0] if i < n / 2 else joints[1]
        f.add(
            j,
            move(blade(L * (1 - 0.10 * abs(i - (n - 1) / 2)), L * 0.26, L * 0.26, 0.75, x0=-0.01), (0, 0, 0), (0, -112, 0)),
            m,
            loc=tuple(p - f.P[j]),
            hard=20,
        )


def beastplate(f, m, C_, ry_, rz_):
    """forged shoulder plates over a beast's withers"""
    for s in (1, -1):
        for i in range(2):
            f.add(
                'chest',
                move(
                    prism([(-0.075, -0.055), (0.0, -0.095), (0.075, -0.055), (0.085, 0.030), (0, 0.070), (-0.085, 0.030)], 0.016),
                    (0, 0, 0),
                    (90, 0, 0),
                ),
                m if i else (f.M.metal('#f4c542', rough=0.16) if LV[0] >= 3 else m),
                loc=(0.045 - 0.035 * i, s * (ry_ + 0.012 + 0.012 * i), 0.030 + 0.055 * i),
                rot=(s * (-18 - 16 * i), 0, 0),
                hard=20,
            )


def chamfron(f, m, loc, s=1.0, j='head'):
    """a ridged face plate with a spike"""
    g = f.M.metal('#f4c542', rough=0.16)
    f.add(
        j,
        move(
            (
                np.array(
                    [
                        (-0.050, -0.040, 0.0),
                        (0.040, -0.030, -0.006),
                        (0.090, -0.010, -0.030),
                        (0.090, 0.010, -0.030),
                        (0.040, 0.030, -0.006),
                        (-0.050, 0.040, 0.0),
                        (-0.046, 0, 0.024),
                        (0.040, 0, 0.022),
                        (0.095, 0, -0.018),
                    ],
                    float,
                )
                * s,
                [(0, 1, 7, 6), (1, 2, 8, 7), (8, 3, 4, 7), (7, 4, 5, 6), (2, 3, 8)],
            ),
            (0, 0, 0),
        ),
        m,
        loc=loc,
        hard=14,
    )
    f.add(j, move(blade(0.075 * s, 0.014 * s, 0.014 * s, 0.8, x0=0), (0, 0, 0), (0, -64, 0)), g, loc=(loc[0] + 0.0, 0, loc[2] + 0.018), hard=20)


def horse(
    coat='#6e4428',
    dark='#3a2214',
    mane='#2a1a10',
    mane2='#120a06',
    hoof='#221a14',
    muzzle=None,
    eye='#0e0806',
    H=0.50,
    L=0.50,
    fat=1.0,
    longm=1.0,
    glow=0.0,
    pat='plain',
):
    """a riding horse: dished face, arched neck, combed mane and tail"""
    q = quad(L=L, H=H, w=0.080, neck=(0.150, 0.225), up=0.52, hind=(0.38, 0.38), tail=(0.05, 0.05, 0.05), chest_up=0.02, head=(0.12, 0.02))
    M = q.M
    c = M(coat, noise=0.06, rough=0.6, spec=0.5, pat=pat, scale=14)
    d = M(dark, noise=0.08, rough=0.6, spec=0.5)
    mn = M(mane, pat='grain', scale=26, col2=mane2, noise=0.12)
    hf = M(hoof, rough=0.4, spec=0.8)
    ey = M(eye, noise=0, spec=1.8, emit=glow)
    mz = M(muzzle or dark, noise=0.05)
    P = q.P
    Hd, N = P['head'], P['neck']
    torso4(
        q,
        c,
        d,
        ch=(0.130 * fat, 0.100 * fat, 0.135 * fat),
        be=(0.16, 0.090 * fat, 0.100 * fat),
        hi=(0.118 * fat, 0.097 * fat, 0.116 * fat),
        lr=(0.050, 0.031, 0.023),
        hoof=hf,
        tuft=0,
        amp=0.0012,
        nk=(0.088, 0.052),
    )
    q.sculpt(
        [
            egg((0.004, 0, 0.010), (0.060, 0.045, 0.056), j='head', m=c),
            cone((0.03, 0, 0.0), (0.125, 0, -0.066), 0.044, 0.028, j='head', m=c, k=0.018),
            egg((0.138, 0, -0.074), (0.030, 0.028, 0.026), (0, 28, 0), j='head', m=mz, k=0.012),
            *[cone((-0.016, s * 0.028, 0.048), (-0.020, s * 0.044, 0.105), 0.016, 0.002, j='head', m=c, k=0.006) for s in (1, -1)],
            *[egg((0.162, s * 0.013, -0.070), (0.007, 0.006, 0.007), k=0.002, sub=1) for s in (1, -1)],
        ],
        joint='head',
        res=0.0062,
        smooth_=0,
    )
    q.sym(
        'head',
        move(prism([(-0.012, -0.008), (0.012, -0.009), (0.012, 0.008), (-0.010, 0.010)], 0.009), (0, 0, 0), (-90, 0, 0)),
        ey,
        loc=(0.044, 0.036, 0.014),
    )
    k = longm
    q.sculpt(
        [
            z
            for i in range(8)
            for u in ((i + 0.3) / 8,)
            for p in (N + (Hd - N) * u + [-0.050 + 0.012 * u, 0, 0.030 + 0.02 * u],)
            for z in (
                cone(p, p + [-0.055, 0.030 * (-1) ** i, -0.020], 0.032, 0.024, j='neck', m=mn, k=0.006),
                cone(p + [-0.055, 0.030 * (-1) ** i, -0.020], p + [-0.080, 0.055 * (-1) ** i, -0.110 * k], 0.024, 0.003, j='neck', m=mn, k=0.004),
            )
        ]
        + [cone(Hd + [0.0, 0, 0.055], Hd + [0.055, 0.012, 0.030], 0.022, 0.004, j='neck', m=mn, k=0.006)],
        res=0.0080,
        smooth_=0,
        disp=lambda v: 0.004 * crease(v[:, 2] * 20 + v[:, 0] * 10),
    )
    T = P['t1']
    q.sculpt(
        [
            cone(T + [0.02, 0, 0], T + [-0.05, 0, 0.02], 0.024, 0.030, j='t1', m=mn),
            cone(T + [-0.05, 0, 0.02], T + [-0.105, 0, -0.14], 0.034, 0.040, j='t2', m=mn),
            cone(T + [-0.105, 0, -0.14], T + [-0.075, 0, -0.32], 0.040, 0.004, j='t3', m=mn),
        ],
        res=0.0085,
        sig=0.03,
        smooth_=0,
        disp=lambda v: 0.006 * crease(v[:, 1] * 24 + v[:, 2] * 4),
    )
    return q


HB = {'nk.f': -6, 'hd.f': 14, 't.p': 0, 't.q': 0, 't.r': 0}


def tack(q, pc, trim, lea, saddle=True, deep=0.065, dag=3.0, ry_=0.122, rz_=0.138, full=0):
    """caparison, girth and breast strap; full = cloth to the knees"""
    B, C_ = q.P['body'], q.P['chest']
    mantle(
        q,
        pc,
        trim,
        x0=B[0] - 0.10 - 0.05 * full,
        x1=C_[0] + 0.05 + 0.05 * full,
        ry_=ry_ + 0.012 * full,
        rz_=rz_ + 0.01 * full,
        zc=B[2] - 0.004,
        deep=deep + 0.10 * full,
        dag=dag,
        reach=1.75 + 0.25 * full,
    )
    q.add(
        'chest',
        tube([(0.10, -0.095, 0.09), (0.150, -0.050, 0.0), (0.158, 0, -0.030), (0.150, 0.050, 0.0), (0.10, 0.095, 0.09)], 0.016, 4),
        pc,
        hard=22,
    )
    if saddle:
        q.add('body', move(prism([(-0.12, -0.09), (0.12, -0.09), (0.14, 0), (0.12, 0.09), (-0.12, 0.09), (-0.14, 0)], 0.030), (0.10, 0, 0.132)), lea)
    q.add(
        'head',
        tube([(0.085, -0.050, -0.050), (0.105, -0.036, -0.012), (0.110, 0, -0.002), (0.105, 0.036, -0.012), (0.085, 0.050, -0.050)], 0.007, 4),
        lea,
    )
    q.add(
        'head', tube([(0.010, -0.052, -0.030), (0.004, -0.054, 0.030), (0.0, 0, 0.066), (0.004, 0.054, 0.030), (0.010, 0.052, -0.030)], 0.007, 4), lea
    )


def ride(q, f, hb, ha, seat=(0.10, 0, 0.190), hs=0.82, scale=0.88, qb=None, run=True, n=12, A_=42, cape=0, jp=None, att='rear'):
    """horse q and rider f become one unit"""
    mount(q, f, 'body', seat, hs)
    qb = qb or HB
    W = A.qrun(qb, n, A_, 11) if run else A.qwalk(qb, n)
    [p.update({'t.p': 20 + 10 * math.sin(2 * math.pi * i / n), 't.q': 14, 't.r': 10}) for i, p in enumerate(W)]
    u = ridepack(q, qb, hb, ha, walk=W, scale=scale, n=n)
    if cape:
        for a, b0 in (('idle', 4), ('walk', 34), ('attack', 16), ('death', 2)):
            m = len(u[a])
            for i, p in enumerate(u[a]):
                ph = 2 * math.pi * i / m
                p['h_cp1'] = ry(b0 + 5 * math.sin(ph))
                p['h_cp2'] = ry(b0 * 0.6 + 8 * math.sin(ph - 1.1))
    return u


def swordarm(hb):
    return A.keys(
        [
            (0, {}),
            (0.32, {'aR.f': 155, 'aR.o': 30, 'aR.e': 50, 'aR.aim': 150, 'sp.t': -26}),
            (0.52, {'aR.f': 56, 'aR.o': 20, 'aR.e': 10, 'aR.aim': -28, 'sp.t': 26, 'sp.f': 18}),
            (1, hb),
        ],
        15,
        base=hb,
    )


def lancearm(hb):
    return A.keys(
        [
            (0, {}),
            (0.32, {'aR.f': -10, 'aR.e': 96, 'aR.aim': 6, 'sp.t': -24}),
            (0.52, {'aR.f': 62, 'aR.o': 14, 'aR.e': 14, 'aR.aim': -8, 'sp.t': 22, 'sp.f': 16}),
            (0.66, {'aR.f': 56}),
            (1, hb),
        ],
        15,
        base=hb,
    )


RIDEB = {**RIDE, 'aR.f': 30, 'aR.o': 40, 'aR.e': 70, 'aR.aim': 72}


def cartwheels(q, R, w, wood, iron_, hub, at, j='wg', spk=8, sm=None):
    """wheels as joints: at = list of (x, half width)"""
    o = []
    for i, (x, y) in enumerate(at):
        for s in (1, -1):
            n = f'w{len(o)+1}'
            q.joint(n, j, (x, s * y, R))
            wheelgeo(q, n, R, w, wood, iron_, hub, spk=spk, sm=sm)
            o.append(n)
        q.add(j, tube([(x, -y, R), (x, y, R)], 0.017, 6), iron_)
    return o
