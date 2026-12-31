"""Work motions with real weight in them.
The tool leads: every key says where the hands and the tool head are, where the hips are and how the back bends.
Feet stay planted and knees, elbows and shoulders are solved from that, so the whole body carries the stroke."""

import math, numpy as np
from geo import *
from wear import *
import anim as A


def _u(v):
    return v / (np.linalg.norm(v) + 1e-9)


def _frame(x, z):
    """rotation whose x axis is x and whose z axis is as close to z as possible"""
    x = _u(x)
    z = z - x * (z @ x)
    z = _u(z) if np.linalg.norm(z) > 1e-5 else _u(np.cross(x, [0, 1, 0]))
    return np.stack([x, np.cross(z, x), z], 1)


def bone2(a, t, l1, l2, pole):
    """two bone solve: returns the middle joint and the reached end"""
    d = t - a
    L = np.linalg.norm(d)
    L2 = min(max(L, abs(l1 - l2) + 1e-3), (l1 + l2) * 0.995)
    n = _u(d)
    t = a + n * L2
    c = (l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2)
    c = min(1, max(-1, c))
    s = math.sqrt(1 - c * c)
    p = pole - n * (pole @ n)
    p = _u(p) if np.linalg.norm(p) > 1e-5 else _u(np.cross(n, [0, 1, 0]))
    return a + n * (l1 * c) + p * (l1 * s), t


def _seg(u, bend):
    """frame of a hanging bone that points along u and bends towards bend"""
    z = -_u(u)
    x = bend - z * (bend @ z)
    x = _u(x) if np.linalg.norm(x) > 1e-5 else _u(np.cross([0, 1, 0], z))
    return np.stack([x, np.cross(z, x), z], 1)


class Body:
    def __init__(s, f):
        s.f = f
        P = f.P
        n = np.linalg.norm
        s.ua = n(f.O['elR'])
        s.fa = n(f.O['haR'])
        s.arm = s.ua + s.fa
        s.th = n(f.O['knR'])
        s.sh = n(f.O['ftR'])
        s.leg = s.th + s.sh
        s.ank = P['ftR'][2]
        s.hip = P['hips'][2]

    def solve(s, k):
        """k: hips shift hx hy hz (leg lengths), turn hi, back f t s, tool grip g (arm lengths from the shoulders), swing th r yw, second hand off, feet"""
        f = s.f
        g = lambda n, d=0.0: k.get(n, d)
        q = {}
        root = np.array([g('hx') * s.leg, g('hy') * s.leg, g('hz') * s.leg])
        q['root'] = {'R': np.eye(3), 't': tuple(root)}
        q['hips'] = rz(g('hi')) @ ry(g('hf'))
        q['spine'] = rz(g('t') * 0.5) @ ry(g('f') * 0.5) @ rx(-g('s') * 0.5)
        q['chest'] = rz(g('t') * 0.5) @ ry(g('f') * 0.5) @ rx(-g('s') * 0.5)
        G = f.fk(q)
        # head keeps its eyes on the work
        Rc = G['chest'][:3, :3]
        look = rz(g('ly')) @ ry(g('lp', 18))
        Rn = Rc.T @ look
        ang = math.degrees(math.acos(max(-1, min(1, (np.trace(Rn) - 1) / 2))))
        m = min(1, 62 / max(ang, 1e-3))
        q['head'] = _pow(Rn, m)
        # legs: planted feet
        for a, sy in (('L', 1), ('R', -1)):
            hp = G['hp' + a][:3, 3]
            ft = np.array(
                [
                    g('f' + a + 'x', 0.0) * s.leg,
                    sy * abs(f.O['hpL'][1]) * g('f' + a + 'w', 1.35) + g('f' + a + 'y', 0.0) * s.leg,
                    s.ank + g('f' + a + 'z', 0.0) * s.leg,
                ]
            )
            yw = g('f' + a + 't', sy * 14)
            fr = rz(yw) @ np.array([1.0, 0, 0])
            kn, ft2 = bone2(hp, ft, s.th, s.sh, fr + np.array([0, sy * 0.18, 0]))
            R1 = _seg(kn - hp, fr)
            R2 = _seg(ft2 - kn, R1[:, 0])
            Rh = G['hips'][:3, :3]
            q['hp' + a] = Rh.T @ R1
            q['kn' + a] = R1.T @ R2
            q['ft' + a] = R2.T @ (rz(yw) @ ry(g('f' + a + 'p', 0.0)))
        S = {a: G['sh' + a][:3, 3] for a in 'LR'}
        mid = (S['L'] + S['R']) / 2

        def arm(a, grip, Rh, pole):
            gr = f.gr[a]
            el = None
            w = grip - Rh @ gr
            el, w2 = bone2(S[a], w, s.ua, s.fa, pole)
            R1 = _seg(el - S[a], w2 - el)
            R2 = np.stack([_u(np.cross(R1[:, 1], -_u(w2 - el))), R1[:, 1], -_u(w2 - el)], 1)
            q['sh' + a] = Rc.T @ R1
            q['el' + a] = R1.T @ R2
            q['ha' + a] = R2.T @ Rh
            return w2 + Rh @ gr

        if 'th' in k:
            th = R_(k['th'])
            Q = rz(g('yw')) @ rx(g('r'))
            d = Q @ np.array([math.cos(th), 0, math.sin(th)])
            b = Q @ np.array([math.sin(th), 0, -math.cos(th)])
            Rh = _frame(d, -b)
            gp = mid + s.arm * np.array([g('gx', 0.5), g('gy'), g('gz')])
            back = G['hips'][:3, :3] @ np.array([-0.35, 0, 0])
            out = G['chest'][:3, :3]

            # hands may turn round the shaft: pick the wrist roll closest to the forearm
            def roll(a, p, own):
                best = None
                for t in range(-80, 81, 20):
                    R = Rh @ rx(t)
                    w = p - R @ f.gr[a]
                    el, w2 = bone2(S[a], w, s.ua, s.fa, out @ np.array([-0.3, (1 if a == 'L' else -1) * 0.75, -0.8]))
                    c = (-R[:, 2]) @ _u(w2 - el) - abs(t) * 0.0015
                    best = max(best, (c, t)) if best else (c, t)
                return best[1]

            pr = out @ np.array([-0.35, -0.75, -0.75])
            pl = out @ np.array([-0.35, 0.75, -0.75])
            act = arm('R', gp, Rh, pr)
            off = g('off', -0.5) * s.arm
            tgt = act + d * off
            r = roll('L', tgt, False)
            arm('L', tgt, Rh @ rx(r), pl)
        else:
            for a, sy in (('R', -1), ('L', 1)):
                gp = mid + s.arm * np.array([g('a' + a + 'x', 0.3), g('a' + a + 'y', sy * 0.3), g('a' + a + 'z', -0.6)])
                e = _u(gp - S[a])
                Rh = _frame(np.array([0.4, -sy * 0.5, 0.6]) if g('a' + a + 'x', 0.3) > 0.5 else np.array([0.9, 0, 0.3]), -e)
                arm(a, gp, Rh, out_(G) @ np.array([-0.35, sy * 0.8, -0.6]))
        for n, v in k.items():
            if n.startswith('J:'):
                q[n[2:]] = v
        return q


def out_(G):
    return G['chest'][:3, :3]


def _pow(Rm, m):
    """a fraction m of a rotation"""
    t = math.acos(max(-1, min(1, (np.trace(Rm) - 1) / 2)))
    if t < 1e-4:
        return Rm
    a = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]]) / (2 * math.sin(t))
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t *= m
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


EASE = dict(io=lambda u: u * u * (3 - 2 * u), i=lambda u: u**2.3, o=lambda u: 1 - (1 - u) ** 2.2, l=lambda u: u, h=lambda u: 0.0 if u < 1 else 1.0)


def track(kf, n, base=None):
    """kf: [(time, values, easing into this key)], looping; values not named keep the last one"""
    K = []
    cur = dict(base or {})
    for t, d, e in kf:
        cur = {**cur, **d}
        K.append((t, dict(cur), e))
    out = []
    for i in range(n):
        t = i / n
        a, b = K[0], K[-1]
        for x, y in zip(K, K[1:]):
            if x[0] <= t <= y[0]:
                a, b = x, y
                break
        u = (t - a[0]) / max(1e-6, b[0] - a[0])
        u = EASE[b[2]](min(1, max(0, u)))
        out.append({k: a[1].get(k, b[1].get(k, 0)) + (b[1].get(k, a[1].get(k, 0)) - a[1].get(k, b[1].get(k, 0))) * u for k in set(a[1]) | set(b[1])})
    return out


IMPACT = dict(axe=0.74, pick=0.74, hammer=0.70, hoe=0.46, none=0.30)  # where in the cycle the blow lands, for the sound


def w_chop(f, n=20):
    st = dict(fLx=0.42, fLy=0.05, fLt=2, fRx=-0.40, fRy=-0.10, fRt=-52, r=70, yw=0, off=-0.52, ly=8, lp=8, s=0)
    hit = dict(hx=0.10, hz=-0.13, hi=-8, hf=6, f=15, t=22, s=-3, gx=0.80, gy=0.10, gz=-0.34, th=-4, off=-0.46)
    return track(
        [
            (0, hit, 'l'),
            (0.07, dict(hx=0.085, gx=0.775, th=-1, f=13), 'o'),
            (0.13, dict(hx=0.10, gx=0.80, th=-4, f=15), 'io'),
            (0.24, dict(hx=0.0, hz=-0.10, hi=-26, f=4, t=-4, gx=0.50, gy=-0.18, gz=-0.26, th=38, off=-0.42), 'io'),
            (0.44, dict(hx=-0.17, hz=-0.10, hi=-46, hf=0, f=-4, t=-40, s=9, gx=0.02, gy=-0.60, gz=0.10, th=140, r=52, off=-0.36, ly=16), 'io'),
            (0.53, dict(hx=-0.19, hz=-0.12, t=-46, th=156, gy=-0.62), 'o'),
            (0.66, dict(hx=0.02, hz=-0.12, hi=-18, f=8, t=-10, s=2, gx=0.46, gy=-0.36, gz=-0.10, th=72, r=66, off=-0.42), 'i'),
            (0.74, {**hit, 'r': 70}, 'l'),
            (0.84, dict(th=-7, gx=0.81, hz=-0.15, f=17), 'o'),
            (1, {**hit, 'r': 70}, 'io'),
        ],
        n,
        st,
    )


def w_mine(f, n=20):
    st = dict(fLx=0.34, fLy=0.03, fLt=8, fRx=-0.34, fRy=-0.05, fRt=-34, r=10, yw=0, off=-0.50, lp=34, ly=2)
    hit = dict(hx=-0.04, hz=-0.24, hi=-6, hf=20, f=38, t=6, s=0, gx=0.60, gy=-0.02, gz=-0.70, th=-34, off=-0.42)
    return track(
        [
            (0, hit, 'l'),
            (0.08, dict(th=-24, gx=0.55, gz=-0.66, f=35), 'o'),
            (0.15, dict(th=-31, gx=0.58, gz=-0.69, f=37), 'io'),
            (0.29, dict(hx=0.0, hz=-0.10, hf=8, f=14, t=-6, gx=0.40, gy=-0.12, gz=-0.34, th=28, off=-0.40, lp=26), 'io'),
            (0.46, dict(hx=0.05, hz=-0.01, hi=-16, hf=-5, f=-15, t=-14, s=4, gx=0.16, gy=-0.14, gz=0.62, th=122, off=-0.30, lp=12, r=14), 'io'),
            (0.54, dict(hx=0.03, hz=0.0, f=-19, th=142, gz=0.64, gx=0.08), 'o'),
            (0.66, dict(hx=0.02, hz=-0.12, hi=-8, hf=8, f=12, t=0, gx=0.52, gy=-0.06, gz=0.10, th=52, off=-0.38, lp=26, r=10), 'i'),
            (0.74, hit, 'l'),
            (0.82, dict(hz=-0.27, f=41, th=-38, gz=-0.73), 'o'),
            (1, hit, 'io'),
        ],
        n,
        st,
    )


def w_build(f, n=20):
    st = dict(fLx=0.30, fLy=0.05, fLt=6, fRx=-0.32, fRy=-0.06, fRt=-46, r=36, yw=0, off=-0.40, lp=26, ly=4)
    hit = dict(hx=0.05, hz=-0.17, hi=-8, hf=10, f=24, t=16, s=-2, gx=0.72, gy=0.02, gz=-0.56, th=-14, off=-0.40)
    return track(
        [
            (0, hit, 'l'),
            (0.10, dict(gx=0.62, gz=-0.38, th=22, f=16, hz=-0.13, t=6), 'o'),
            (0.17, dict(hit), 'i'),
            (0.24, dict(th=-10, gz=-0.54), 'o'),
            (0.42, dict(hx=-0.12, hz=-0.07, hi=-34, hf=-2, f=-8, t=-32, s=8, gx=0.08, gy=-0.46, gz=0.34, th=128, off=-0.30, lp=14, ly=12), 'io'),
            (0.50, dict(hx=-0.14, th=146, t=-36, gz=0.37), 'o'),
            (0.62, dict(hx=0.0, hz=-0.12, hi=-16, hf=4, f=8, t=-4, s=2, gx=0.50, gy=-0.26, gz=0.04, th=64, off=-0.36, lp=22, ly=6), 'i'),
            (0.70, hit, 'l'),
            (0.78, dict(gz=-0.52, th=-6, f=22), 'o'),
            (0.88, dict(gz=-0.565, th=-15, f=25, hz=-0.18), 'io'),
            (1, hit, 'io'),
        ],
        n,
        st,
    )


def w_farm(f, n=20):
    st = dict(fLx=0.40, fLy=0.02, fLt=6, fRx=-0.34, fRy=-0.02, fRt=-30, r=6, yw=0, off=-0.62, lp=36, ly=0)
    return track(
        [
            (0, dict(hx=-0.06, hz=-0.10, hi=-8, hf=6, f=22, t=-6, gx=0.42, gy=-0.10, gz=-0.44, th=-52, off=-0.60), 'l'),
            (0.10, dict(hx=-0.03, hz=-0.05, hf=2, f=8, t=-12, gx=0.36, gy=-0.14, gz=-0.20, th=-8, off=-0.58), 'io'),
            (0.26, dict(hx=0.02, hz=-0.03, hi=-14, hf=-2, f=-3, t=-16, gx=0.38, gy=-0.18, gz=0.22, th=58, off=-0.52, lp=24), 'io'),
            (0.32, dict(th=66, gz=0.25), 'o'),
            (0.46, dict(hx=0.17, hz=-0.20, hi=2, hf=16, f=30, t=10, gx=0.74, gy=-0.04, gz=-0.42, th=-36, off=-0.62, lp=36), 'i'),
            (0.54, dict(hz=-0.22, f=33, gz=-0.46, th=-38), 'o'),
            (0.74, dict(hx=0.02, hz=-0.17, hi=-6, hf=10, f=28, t=0, gx=0.56, gy=-0.08, gz=-0.47, th=-46), 'io'),
            (0.88, dict(hx=-0.09, hz=-0.13, hi=-10, hf=6, f=22, t=-8, gx=0.40, gy=-0.12, gz=-0.46, th=-54), 'io'),
            (1, dict(hx=-0.06, hz=-0.10, hi=-8, hf=6, f=22, t=-6, gx=0.42, gy=-0.10, gz=-0.44, th=-52, off=-0.60), 'io'),
        ],
        n,
        st,
    )


FEM = [False]


def w_gather(f, n=20):
    """down on one knee (or stooping, in a long gown), both hands busy: reach, pull, drop it in the bag"""
    if FEM[0]:
        st = dict(fLx=0.16, fLy=0.05, fLt=12, fRx=-0.16, fRy=-0.05, fRt=-20, hx=-0.10, hz=-0.17, hf=22, lp=38)
        return track(
            [
                (0, dict(f=46, t=-16, s=0, hi=-6, aRx=0.74, aRy=-0.08, aRz=-0.74, aLx=0.30, aLy=0.20, aLz=-0.66, ly=-8), 'l'),
                (0.08, dict(aRx=0.80, aRz=-0.80, f=52, t=-22), 'o'),
                (0.24, dict(f=30, t=8, s=-5, hz=-0.12, hi=4, aRx=0.34, aRy=0.02, aRz=-0.50, aLx=0.56, aLy=0.16, aLz=-0.62, ly=6, hx=-0.13), 'io'),
                (0.36, dict(f=44, t=20, hz=-0.17, aRx=0.16, aRy=-0.36, aRz=-0.74, aLx=0.74, aLy=0.08, aLz=-0.74, ly=12, hx=-0.10), 'io'),
                (0.44, dict(aLx=0.80, aLz=-0.80, f=52, t=26, aRx=0.14, aRy=-0.38, aRz=-0.78), 'o'),
                (0.60, dict(f=30, t=-2, s=5, hz=-0.12, hi=-4, aLx=0.36, aLy=0.06, aLz=-0.50, aRx=0.36, aRy=-0.24, aRz=-0.62, ly=0, hx=-0.13), 'io'),
                (0.76, dict(f=36, t=-10, hz=-0.15, aLx=0.30, aLy=0.20, aLz=-0.68, aRx=0.56, aRy=-0.14, aRz=-0.62, ly=-6, hx=-0.11), 'io'),
                (1, dict(f=46, t=-16, s=0, hi=-6, hz=-0.17, hx=-0.10, aRx=0.74, aRy=-0.08, aRz=-0.74, aLx=0.30, aLy=0.20, aLz=-0.66, ly=-8), 'io'),
            ],
            n,
            st,
        )
    st = dict(fLx=0.40, fLy=0.05, fLt=10, fRx=-0.52, fRy=-0.02, fRt=-8, fRp=62, fRz=0.12, hx=-0.06, hz=-0.46, hf=8, lp=34)
    return track(
        [
            (0, dict(f=28, t=-16, s=0, hi=-4, aRx=0.92, aRy=-0.10, aRz=-0.44, aLx=0.50, aLy=0.26, aLz=-0.62, ly=-8), 'l'),
            (0.08, dict(aRx=0.98, aRz=-0.52, f=34, t=-20), 'o'),
            (0.24, dict(f=18, t=8, s=-4, aRx=0.44, aRy=-0.02, aRz=-0.50, aLx=0.70, aLy=0.20, aLz=-0.46, ly=6, hx=-0.09), 'io'),
            (0.36, dict(f=26, t=18, aRx=0.20, aRy=-0.42, aRz=-0.80, aLx=0.92, aLy=0.12, aLz=-0.44, ly=12, hx=-0.04), 'io'),
            (0.44, dict(aLx=1.0, aLz=-0.54, f=34, t=22, aRx=0.18, aRy=-0.44, aRz=-0.84), 'o'),
            (0.60, dict(f=20, t=-2, s=4, aLx=0.46, aLy=0.10, aLz=-0.50, aRx=0.46, aRy=-0.30, aRz=-0.58, ly=0, hx=-0.09), 'io'),
            (0.76, dict(f=22, t=-12, aLx=0.40, aLy=0.24, aLz=-0.70, aRx=0.72, aRy=-0.16, aRz=-0.40, ly=-6, hx=-0.06), 'io'),
            (1, dict(f=28, t=-16, s=0, hi=-4, aRx=0.92, aRy=-0.10, aRz=-0.44, aLx=0.50, aLy=0.26, aLz=-0.62, ly=-8), 'io'),
        ],
        n,
        st,
    )


WORK = dict(axe=w_chop, pick=w_mine, hammer=w_build, hoe=w_farm, none=w_gather)
# ---- chips, sparks and clods thrown up by the blow
FX = dict(
    axe=(('#e8c48a', '#b98a50'), 5, (0.86, 0.02, 0.52), 0.52, 1.0),
    pick=(('#ffe9a0', '#b9b2a6'), 5, (0.80, 0, 0.05), 0.46, 1.0),
    hammer=(('#d9c7a4', '#a8906a'), 4, (0.80, 0.0, 0.30), 0.36, 0.9),
    hoe=(('#6a4426', '#4a2e18'), 5, (0.86, 0, 0.03), 0.38, 1.15),
)


def fxparts(f, tl):
    if tl not in FX:
        return
    (a, b), n, o, _, s = FX[tl]
    r = np.random.default_rng(7)
    m = (f.M(a, noise=0.05, emit=0.55 if tl == 'pick' else 0.10), f.M(b, noise=0.08))
    H = f.P['shR'][2] / 0.80
    for i in range(n):
        j = f'fx{i}'
        f.joint(j, 'root', (0, 0, 0))
        k = r.uniform(0.8, 1.25) * s
        f.add(j, move_(k), m[i % 2], hard=20)


def move_(k):
    from geo import prism, move

    return move(prism([(-0.022, -0.010), (0.004, -0.016), (0.024, -0.002), (0.010, 0.014), (-0.016, 0.012)], 0.012, -0.006), (0, 0, 0), (0, 0, 0), k)


def fxpose(f, tl, q, i, n, tip=None):
    if tl not in FX:
        return q
    _, m, o, v, _ = FX[tl]
    H = f.P['shR'][2] / 0.80
    r = np.random.default_rng(11)
    hit = int(round(IMPACT[tl] * n))
    age = (i - hit) % n
    life = 6
    for c in range(m):
        an = r.uniform(-1.1, 1.1)
        sp = r.uniform(0.7, 1.2) * v
        up = r.uniform(0.8, 1.25) * v
        spin = r.uniform(-1, 1, 3) * 70
        t = age / 3.0
        p = (tip if tip is not None else np.array(o) * H) + np.array(
            [-math.cos(an) * sp * t * 0.55 * (1 if tl != 'pick' else 0.8), math.sin(an) * sp * t * 0.9, up * t - 0.42 * H * t * t]
        )
        on = 0 <= age < life and p[2] > 0.005 * H
        q[f'fx{c}'] = {'R': eul(spin * (age + 1)), 't': tuple(p) if on else (0, 0, 0.4 * H), 's': 1.0 if on else 0.0001}
    return q


def work(f, tl, n=20):
    B = Body(f)
    ks = WORK.get(tl, w_gather)(f, n)
    if FEM[0]:
        for k in ks:  # a long gown: a shorter stance
            if tl != 'none':
                k['fLx'] *= 0.62
                k['fRx'] *= 0.62
                k['hx'] *= 0.7
                k['hz'] *= 0.86
    hit = int(round(IMPACT.get(tl, 0.3) * n)) % n
    out = []
    tip = None
    if tl in FX:
        q = B.solve(ks[hit])
        G = f.fk(q)
        L = dict(axe=0.27, pick=0.27, hammer=0.17, hoe=0.38)[tl] * TS[tl]
        tip = (G['haR'] @ np.array([*(f.gr['R'] + [L, 0, -0.06 * TS[tl]]), 1.0]))[:3]
        tip[2] = max(tip[2], 0.02)
    for i, k in enumerate(ks):
        q = B.solve(k)
        out.append(fxpose(f, tl, q, i, n, tip))
    return out


TS = dict(axe=1.32, pick=1.30, hammer=1.40, hoe=1.18)  # tools drawn a little larger than life so they read from above
# ---- what a worker holds and all his movements
WOODC = '#7a4f2b'
TOOLS = ('none', 'pick', 'axe', 'hammer', 'hoe', 'sling', 'carry_wood', 'carry_gold', 'carry_stone', 'carry_food')


def tool(f, name, s=1.0):
    """what a worker is holding; long tools are a little oversized so they read from above"""
    M = f.M
    wd = M(WOODC, pat='grain', scale=40, noise=0.12)
    st = M.metal('#c4ccd6', rough=0.3)
    dk = M.metal('#5c646e', rough=0.45)
    g = f.gr['R']
    L = tuple(g)
    s = s * TS.get(name, 1.0)
    if name == 'pick':
        f.add('haR', tube([(-0.20 * s, 0, 0), (0.27 * s, 0, 0)], 0.0135 * s, 6), wd, loc=L)
        f.add(
            'haR',
            tube(
                [(0.215 * s, 0, 0.165 * s), (0.258 * s, 0, 0.080 * s), (0.27 * s, 0, 0), (0.258 * s, 0, -0.080 * s), (0.215 * s, 0, -0.165 * s)],
                [0.003, 0.019 * s, 0.026 * s, 0.019 * s, 0.003],
                4,
            ),
            st,
            loc=L,
            hard=20,
        )
        f.add('haR', move(box(0.040 * s, 0.044 * s, 0.050 * s, 0.005), (g[0] + 0.268 * s, g[1], g[2])), dk, hard=20)
    elif name == 'axe':
        f.add('haR', tube([(-0.22 * s, 0, -0.010), (-0.08 * s, 0, 0.002), (0.27 * s, 0, 0)], 0.0135 * s, 6), wd, loc=L)
        f.add(
            'haR',
            move(
                prism(
                    [
                        (-0.024 * s, -0.026 * s),
                        (0.024 * s, -0.026 * s),
                        (0.028 * s, 0.040 * s),
                        (0.068 * s, 0.104 * s),
                        (-0.068 * s, 0.104 * s),
                        (-0.028 * s, 0.040 * s),
                    ],
                    0.024 * s,
                    -0.012 * s,
                ),
                (g[0] + 0.235 * s, g[1], g[2]),
                (-90, 0, 0),
            ),
            st,
            hard=20,
        )
    elif name == 'hammer':
        f.add('haR', tube([(-0.18 * s, 0, 0), (0.17 * s, 0, 0)], 0.0135 * s, 6), wd, loc=L)
        f.add(
            'haR',
            move(box(0.066 * s, 0.064 * s, 0.128 * s, 0.008), (g[0] + 0.175 * s, g[1], g[2])),
            M('#8a5a30', pat='grain', scale=34, col2='#5a3618', noise=0.12),
            hard=20,
        )
        [
            f.add('haR', move(box(0.072 * s, 0.070 * s, 0.016 * s, 0.003), (g[0] + 0.175 * s, g[1], g[2] + z * s)), dk, hard=20)
            for z in (-0.050, 0.050)
        ]
    elif name == 'hoe':
        f.add('haR', tube([(-0.30 * s, 0, 0), (0.38 * s, 0, 0)], 0.0125 * s, 6), wd, loc=L)
        f.add(
            'haR',
            move(
                prism([(-0.050 * s, 0.010 * s), (0.050 * s, 0.010 * s), (0.068 * s, -0.096 * s), (-0.068 * s, -0.096 * s)], 0.014 * s, -0.007 * s),
                (g[0] + 0.375 * s, g[1], g[2]),
                (90, 0, 90),
            ),
            st,
            hard=20,
        )
    elif name == 'sling':
        f.add('haR', tube([(0, 0, 0), (0.07, 0, -0.05), (0.10, 0, -0.15)], 0.006, 4), M('#caa472'), loc=L)
        f.add(
            'haR',
            move(
                prism([(-0.022, -0.012), (0, -0.026), (0.022, -0.012), (0.018, 0.016), (-0.018, 0.016)], 0.030, -0.015),
                (g[0] + 0.10, g[1], g[2] - 0.16),
            ),
            M('#8a8478', noise=0.2),
            hard=20,
        )
    elif name.startswith('carry'):
        k = name[6:]
        if k == 'wood':
            for i, (y, z) in enumerate(((0, 0), (0.052, 0.006), (0.026, 0.048))):
                f.add(
                    'chest',
                    tube([(-0.20 + 0.02 * i, y, z), (0.24 - 0.02 * i, y + 0.01, z + 0.01)], [0.028, 0.025], 6),
                    M('#8a6238', pat='grain', scale=30, noise=0.15),
                    loc=(-0.02, 0.075, 0.165),
                )
                f.add(
                    'chest',
                    move(
                        prism([(-0.020, -0.012), (0, -0.024), (0.020, -0.012), (0.020, 0.012), (0, 0.024), (-0.020, 0.012)], 0.004),
                        (0, 0, 0),
                        (0, 90, 0),
                    ),
                    M('#d8b27a'),
                    loc=(0.22 - 0.02 * i, 0.085 + y, 0.175 + z),
                )
        else:
            c = {'gold': ('#f4c63a', '#a87414'), 'stone': ('#b9b6ac', '#77746a'), 'food': ('#d9452e', '#8c2416')}[k]
            f.add(
                'chest',
                move(prism([(-0.075, -0.082), (0.075, -0.082), (0.090, 0.0), (0.075, 0.082), (-0.075, 0.082), (-0.090, 0)], 0.13), (0, 0, 0)),
                M('#8a5c30', pat='quilt', scale=40, col2='#4f3218', noise=0.12),
                loc=(-0.165, 0, 0.02),
                rot=(0, -6, 0),
            )
            r = np.random.default_rng(3)
            m1 = M(c[0], emit=0.18 if k == 'gold' else 0, spec=1.6 if k == 'gold' else 0.4, rough=0.12 if k == 'gold' else 0.7, noise=0.06)
            for i in range(9):
                a = i * 2.4
                q = 0.055 * math.sqrt(i / 9)
                z = 0.150 + 0.028 * (1 - q / 0.06) + r.uniform(0, 0.018)
                f.add(
                    'chest',
                    move(
                        prism([(-0.020, -0.012), (0, -0.024), (0.020, -0.010), (0.016, 0.016), (-0.012, 0.020)], 0.046, -0.02),
                        (0, 0, 0),
                        (r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(0, 90)),
                        1.15,
                    ),
                    m1,
                    loc=(-0.165 + q * math.cos(a), q * math.sin(a), 0.02 + z),
                    hard=20,
                )


CARRY = {'aR.f': 96, 'aR.e': 74, 'aR.o': 20, 'aL.f': 96, 'aL.e': 74, 'aL.o': 20, 'aR.w': 20, 'aL.w': 20, 'sp.f': 16}


def workpack(f, tl, b, scale=0.78, wk=None):
    """all the motions a worker needs for one tool"""
    if not tl.startswith('carry') and tl != 'sling':
        fxparts(f, tl)
    f.build()
    b = dict(b)
    carry = tl.startswith('carry')
    wb = {**b, **CARRY} if carry else b
    W = A.walk(wb, **{**dict(armR=6 if tl != 'none' else 22, armL=22, A=30, K=52), **({'armR': 0, 'armL': 0} if carry else {}), **(wk or {})})
    at = A.attack_throw(b) if tl == 'sling' else A.attack_slash(b)
    fx = {f'fx{i}': {'t': (0, 0, 0.4), 's': 0.0001} for i in range(6) if f'fx{i}' in f.jn}

    def P(l, m='feet'):
        o = []
        for p in l:
            q = A.pose(p)
            q.update(fx)
            o.append(A.ground(f, q, m))
        return o

    wk_ = work(f, tl) if not carry and tl != 'sling' else P(at)
    only = (
        ('walk',)
        if carry
        else ('walk', 'attack') if tl == 'sling' else ('idle', 'walk', 'work', 'attack', 'death') if tl == 'pick' else ('idle', 'walk', 'work')
    )  # what the game needs of this set, all workers die alike
    return dict(fig=f, scale=scale, idle=P(A.idle(wb)), walk=P(W), work=wk_, attack=P(at), death=P(A.die_back(b), 'all'), only=only)


WB = {
    'hd.f': -10,
    'lL.f': 8,
    'lL.k': 8,
    'lR.f': -6,
    'lR.k': 8,
    'lL.o': 6,
    'lR.o': 6,
    'aR.f': 14,
    'aR.o': 20,
    'aR.e': 52,
    'aR.aim': 40,
    'aL.f': 6,
    'aL.o': 16,
    'aL.e': 26,
    'sp.f': 3,
}
