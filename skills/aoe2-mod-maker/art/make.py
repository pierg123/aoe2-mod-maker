"""Turns what things.py draws into the game's files.

  python3 make.py captain look                  a picture to judge: all sides, all movements. out/captain_look.png, for units also .gif
  python3 make.py captain                       the files for the game: out/captain/*.sld, icon.png and thing.json (for sprites.py in a data mod)
  python3 make.py captain x2                    the double size as well. Needed only where a file takes the name of one of the game's own
  python3 make.py sparks as s_some_prop 90      an effect in both sizes under the name of a prop of the game, repeated to 90 frames: for scenario mods
  python3 make.py pictures <folder> <name>      your own pictures instead of a drawing, see pictures() below. Behind the name: effect or shot, if it is one

A name from another file: python3 make.py ships.galley. A name that ends with _ means all that begin with it. Units take about a minute, effects and buildings seconds.
"""

import sys, os, json, math, importlib, time, glob, re

os.environ.setdefault('OMP_NUM_THREADS', str(os.cpu_count() or 1))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *
from PIL import Image, ImageFilter

SIDES = [-k * math.pi / 8 for k in range(16)]  # the first side looks to the right, then on clockwise: 4 looks at the viewer, 8 to the left, 12 away
BLUE, RED, GRASS = (30, 72, 214), (205, 30, 28), (104, 120, 78)
SOLID = dict(
    edge=0.24, sharp=0.85, gh=1.4, gk=0.10, cav=1.35, line=0.80, aor=2.0, ao=1.45, amb=0.30, key=0.80, rim=0.20, age=1.0, con=1.12, sat=1.0
)  # how buildings are painted: more shade in the corners, some age


# File names begin with u_own_, b_own_, e_own_, p_own_: a file that has the name of one of the game's own (p_arrow_x1.sld) would replace that one everywhere.


# ================================================================ from a figure to pictures
def cell(vs, sides=SIDES):
    """the smallest frame that holds the figure and its shadow in every pose and from every side: width, height, and the point on the ground it stands on"""
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    for v in vs:
        for a in sides:
            c, s = math.cos(a), math.sin(a)
            x = v[:, 0] * c - v[:, 1] * s
            y = v[:, 0] * s + v[:, 1] * c
            z = v[:, 2]
            g = np.maximum(z, 0)
            X = PX * x
            Y = -(PX * 0.5 * y + PX * 0.8660254 * z)
            SX = PX * (x + g * SUN_SH[0])
            SY = -PX * 0.5 * (y + g * SUN_SH[1])
            x0 = min(x0, X.min(), SX.min())
            x1 = max(x1, X.max(), SX.max())
            y0 = min(y0, Y.min(), SY.min())
            y1 = max(y1, Y.max(), SY.max())
    left, right, up, down = max(8, int(-x0) + 4), max(8, int(x1) + 5), max(8, int(-y0) + 4), max(8, int(y1) + 5)
    return (left + right + 3) // 4 * 4, (up + down + 3) // 4 * 4, left, up


def frames(u, name, sides=SIDES, zoom=1):
    """picture, shadow and player color of every pose from every side, as arrays (side, pose, height, width)"""
    f = u['fig']
    tri_ = f.b['T']
    vs = [f.posed(p, u['scale'])[:2] for p in u[name]]
    w, h, hx, hy = cell([v for v, _ in vs])
    A = np.zeros((len(sides), len(vs), h * zoom, w * zoom, 4), np.uint8)
    S = np.zeros(A.shape[:-1], np.uint8)
    P = S.copy()
    for i, (v, n) in enumerate(vs):
        for k, a in enumerate(sides):
            A[k, i], P[k, i] = draw(f, v, n, a, w, h, hx, hy, zoom=zoom)
            S[k, i] = ground_shadow(v, tri_, a, w, h, hx, hy, zoom=zoom)
    return A, S, P, hx * zoom, hy * zoom


def measure(u):
    """size of the figure in tiles, and how far one round of the walk carries it: the feet that touch the ground tell"""
    f = u['fig']
    V = [f.posed(p, u['scale'])[0] for p in u['walk']]
    n = len(V)
    low = min(v[:, 2].min() for v in V) + 0.03
    d = []
    for a, b in zip(V, V[1:] + V[:1]):
        m = (a[:, 2] < low) & (b[:, 2] < low)
        x = (b - a)[m, 0]
        x = x[x < 0]
        d += [-np.percentile(x, 30)] if len(x) > 3 else []
    mz = {}
    if hasattr(f, 'shot') and 'attack' in u:
        G = f.fk(u['attack'][round(len(u['attack']) * 0.54)], u['scale'])[f.shot[0]]
        p = G[:3, :3] @ np.array(f.shot[1], float) + G[:3, 3]
        mz = dict(muzzle=[round(float(p[0]), 2), round(float(p[2]), 2)])  # where the shot leaves: how far in front, how high
    q = f.posed(u['idle'][0], u['scale'])[0]
    return dict(
        **mz,
        stride=round(float(np.median(d) * n), 3) if len(d) > n / 4 else 0,
        high=round(float(q[:, 2].max()), 2),
        long=round(float(np.ptp(q[:, 0])), 2),
        wide=round(float(np.ptp(q[:, 1])), 2),
    )


def house(b, zoom=1):
    """a building, seen from its corner. b.an={joint: function of the time 0..1} moves parts, b.frames says in how many steps"""
    f = b.f.build()
    n = getattr(b, 'frames', 1)
    a = math.pi / 4
    vs = [f.posed({k: g(i / n) for k, g in b.an.items()})[:2] for i in range(n)]
    w, h, hx, hy = cell([v for v, _ in vs], [a])
    A, S, P = [], [], []
    for v, nn in vs:
        x, y = draw(f, v, nn, a, w, h, hx, hy, SS=4 if zoom == 1 else 3, zoom=zoom, **SOLID)
        A.append(x)
        P.append(y)
        S.append(ground_shadow(v, f.b['T'], a, w, h, hx, hy, zoom=zoom))
    return np.array(A)[None], np.array(S)[None], np.array(P)[None], hx * zoom, hy * zoom


WAYS = dict(
    ne=(math.pi / 4, 1, (72, -36)), se=(-math.pi / 4, 1, (-72, -36)), e=(0, math.sqrt(2), (144, 0)), n=(math.pi / 2, math.sqrt(2), (0, -72))
)  # how a wall runs over the screen: its angle, how much longer than a tile, and the place of a gate's rear post in pixels. The front one stands on the other side

LAP = 0.14  # what a piece adds at both ends, so that no gap shows at a post 0.72 tiles wide


def pieces(jobs, zoom=1):
    """several drawings in cells of the same size, so that they fit into one file. jobs: (function that draws into a House, angle)"""
    from houses import House

    F = []
    for job, a in jobs:
        b = House('wall')
        job(b)
        f = b.f.build()
        F.append((f, *f.posed({})[:2], a))
    q = np.array([cell([v], [a]) for _, v, _, a in F])
    hx, hy = q[:, 2].max(), q[:, 3].max()
    w, h = ((m + (q[:, i] - q[:, i + 2]).max() + 3) // 4 * 4 for i, m in ((0, hx), (1, hy)))
    w, h, hx, hy = (int(x) for x in (w, h, hx, hy))
    im = [draw(f, v, n, a, w, h, hx, hy, SS=4 if zoom == 1 else 3, zoom=zoom, **SOLID) for f, v, n, a in F]
    sh = [ground_shadow(v, f.b['T'], a, w, h, hx, hy, zoom=zoom) for f, v, _, a in F]
    return np.array([x for x, _ in im]), np.array(sh), np.array([y for _, y in im]), hx * zoom, hy * zoom


def beside(parts, zoom=1):
    """puts pictures together, the rear one first. parts: (picture, shadow, player's color, x, y of its foot in it, place in pixels)"""
    R = 260 * zoom
    A, S, P = np.zeros((2 * R, 2 * R, 4), np.uint8), np.zeros((2 * R, 2 * R), np.uint8), np.zeros((2 * R, 2 * R), np.uint8)
    for a, s, p, hx, hy, (x, y) in parts:
        c = np.s_[R - hy + y * zoom : R - hy + y * zoom + a.shape[0], R - hx + x * zoom : R - hx + x * zoom + a.shape[1]]
        m = a[..., 3] > 0
        A[c][m], P[c][m] = a[m], p[m]
        S[c] = np.maximum(S[c], s)
    return A, S, P


def wall(u, zoom=1, only=None):
    """all files of a wall: (end of the name, sides, frames, pictures ready for save). The order of the five pieces is the game's: up to the right, down to the right, post, across the screen, up the screen"""
    run = lambda way, k: (lambda b: u['run'](b, WAYS[way][1], LAP * WAYS[way][1], **k), WAYS[way][0])
    five = lambda **k: [run('ne', k), run('se', k), (lambda b: u['post'](b, **k), math.pi / 4), run('e', k), run('n', k)]
    shape = lambda q, sides: (*(x.reshape(sides, -1, *x.shape[1:]) for x in q[:3]), *q[3:])
    wanted = lambda name: only is None or name in only
    if wanted(''):
        yield '', 5, 1, shape(pieces(five(), zoom), 5)
    for k in (75, 50, 25):
        if wanted(f'_{k}'):
            yield f'_{k}', 5, 1, shape(pieces(five(left=k / 100), zoom), 5)
    if wanted('_site'):
        q = [five(built=k / 4) for k in (1, 2, 3, 4)]
        yield '_site', 5, 4, shape(pieces([q[k][i] for i in range(5) for k in range(4)], zoom), 5)
    if 'door' not in u:
        return
    if wanted('_post'):
        yield '_post', 1, 1, shape(pieces([five()[2]], zoom), 1)
    for way, (a, more, (x, y)) in WAYS.items():
        door = lambda **k: (lambda b: u['door'](b, 2 * more, LAP * more, **k), a)
        if wanted(f'_{way}'):
            for state in ('closed', 'open'):
                yield f'_{way}_{state}', 1, 1, shape(pieces([door(open=state == 'open')], zoom), 1)
            posts = pieces([(lambda b, k=k: u['post'](b, built=k / 3), math.pi / 4) for k in (1, 2, 3)], zoom)
            doors = pieces([door(built=k / 3) for k in (1, 2, 3)], zoom)
            q = []
            for k in range(3):
                p, d = ((*(m[k] for m in z[:3]), *z[3:]) for z in (posts, doors))
                q.append(beside([(*p, (x, y)), (*d, (0, 0)), (*p, (-x, -y))], zoom))
            yield f'_{way}_site', 3, 1, shape((*(np.array(m) for m in zip(*q)), 260 * zoom, 260 * zoom), 3)


SKY = {**SOLID, 'age': 0.0, 'edge': 0.30}
STEPS = dict(fly=(32, 11), whirl=(32, 10), roll=(1, 30))  # sides and steps of the three kinds of shots, as in the game's own arrows, axes and stones


def flight(u, zoom=1, sides=None, only=None):
    """a shot around its middle: from every side in every slope (fly) or turn (whirl, roll)"""
    f = u['fig'].build()
    v, n = f.posed({}, u.get('scale', 1.0))[:2]
    how = u['how']
    k, m = STEPS[how]
    r = u.get('box') or (int(np.linalg.norm(v, axis=1).max() * PX) + 7) // 4 * 4
    A, P = [], []
    turn = [
        ry(15 * i - 75) if how == 'fly' else ry(36 * i) if how == 'whirl' else rz(25) @ rx(20) @ ry(12 * i) for i in range(m)
    ]  # ry: the nose goes down
    for i in range(k) if sides is None else sides:
        q = [
            draw(
                f,
                np.ascontiguousarray(v @ R.T, np.float32),
                np.ascontiguousarray(n @ R.T, np.float32),
                -i * 2 * math.pi / k,
                2 * r,
                2 * r,
                r,
                r,
                zoom=zoom,
                **{**SKY, **u.get('paint', {})},
            )
            for R in (turn if only is None else [turn[j] for j in only])
        ]
        A.append([x for x, _ in q])
        P.append([y for _, y in q])
    A, P = np.array(A), np.array(P)
    if hasattr(f, 'over'):
        B = flight({**u, 'fig': f.over, 'box': r, 'paint': dict(edge=0, line=0, ao=0, cav=0, amb=1.0)}, zoom, sides, only)[0]
        m = B[..., 3] > 0
        A[m] = B[m]
        P[m] = 0  # light that shines through
    return A, np.zeros(P.shape, np.uint8), P, r * zoom, r * zoom


def vanish(A, S, P, steps=(0, 0.22, 0.5, 0.78)):
    """what is left of the fallen, crumbling away: the picture for the corpse"""
    h, w = A.shape[2:4]
    z = np.random.RandomState(5).rand(h // 2 + 1, w // 2 + 1).repeat(2, 0).repeat(2, 1)[:h, :w]
    a, s, p = (x[:, -1:].repeat(len(steps), 1).copy() for x in (A, S, P))
    for i, k in enumerate(steps):
        a[:, i, ..., :3] = a[:, i, ..., :3] * (1 - 0.45 * k)
        gone = z < k
        a[:, i][:, gone] = 0
        p[:, i][:, gone] = 0
        s[:, i] = s[:, i] * (1 - k)
    return a, s, p


def save(path, A, S, P, hx, hy, extra=1, click=1):
    """arrays (side, pose, height, width) -> one .sld. Files of units have one more frame at the end (extra). click=0 lets the mouse through"""
    n = A.shape[0] * A.shape[1]
    h, w = A.shape[2:4]
    C = max(200, (2 * max(hx, w - hx, hy, h - hy) + 11) // 8 * 8)
    c = C // 2
    q = np.s_[:, c - hy : c - hy + h, c - hx : c - hx + w]
    a = np.zeros((n, C, C, 4), np.uint8)
    s = np.zeros((n, C, C), np.uint8)
    p = s.copy()
    a[q] = A.reshape(n, h, w, 4)
    s[q] = S.reshape(n, h, w)
    p[q] = P.reshape(n, h, w)
    size = LF.encode_sld(cp(a), cp(s), cp(p) if p.any() else None, n, C, C, c, c, extra, click, path.encode())
    assert size > 0, 'cannot write ' + path
    return size


# ================================================================ icons
def icon(u, out, back=('#26303c', '#6d7f8c', '#d8c89a')):
    """the portrait for the button, 256 by 256: large, cut below the waist, in front of a quiet background. In the game's icons the alpha channel is no transparency: where it is 0 the player's color is mixed in"""
    if isinstance(u, dict):
        f = u['fig']
        v, n = f.posed(u['idle'][0], u['scale'])[:2]
        a = -math.pi * 0.36
        opt = dict(edge=0.42, line=0.7)
    else:
        f = u.f.build()
        v, n = f.posed({k: g(0) for k, g in u.an.items()})[:2]
        a = math.pi / 4
        opt = SOLID
    c, s = math.cos(a), math.sin(a)
    X = PX * (v[:, 0] * c - v[:, 1] * s)
    Y = -(PX * 0.5 * (v[:, 0] * s + v[:, 1] * c) + PX * 0.8660254 * v[:, 2])
    x0, x1 = np.percentile(X, 1.5), np.percentile(X, 98.5)
    y0, y1 = Y.min(), Y.max()
    w, h = x1 - x0, y1 - y0
    whole = not isinstance(u, dict) or w > 1.05 * h
    W = int(max(h, w) * 1.08 if whole else np.clip(max(h * 0.70, w * 0.78), 34, 150))
    z = max(1, min(7, math.ceil(256 / W)))
    mid = (x0 + x1) / 2 if whole else np.median(X[Y < y0 + 0.45 * h])
    hy = round(W / 2 - (y0 + y1) / 2) if whole else round(W * 0.075 - y0)
    im, pc = draw(f, v, n, a, W, W, round(W / 2 - mid), hy, SS=3, zoom=z, **opt)
    im = np.asarray(Image.fromarray(im).resize((256, 256), Image.LANCZOS), float)
    pc = np.asarray(Image.fromarray(pc).resize((256, 256), Image.LANCZOS), float)
    return button(im, pc, out, back)


def button(im, pc, out, back=('#26303c', '#6d7f8c', '#d8c89a')):
    """a cut-out figure, 256 by 256, in front of the background. pc: where it wears the player's color"""
    y, x = np.mgrid[0:256, 0:256] / 256
    lo, mi, hi = (np.array([int(q[i : i + 2], 16) for i in (1, 3, 5)], float) for q in back)
    t = np.clip(1.1 - y * 1.2, 0, 1)[..., None]
    g = np.exp(-(((x - 0.62) / 0.34) ** 2 + ((y - 0.34) / 0.30) ** 2))[..., None]
    bg = lo + (mi - lo) * t
    bg = bg + (hi - bg) * g * 0.40
    bg *= (1 - 0.34 * np.clip(((x - 0.5) ** 2 + (y - 0.5) ** 2) * 2.4, 0, 1))[..., None]
    al = im[..., 3:] / 255
    sh = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float) / 255
    sh = np.roll(np.roll(sh, 6, 0), -5, 1)
    sh[:6] = 0
    sh[:, -5:] = 0
    rgb = bg * (1 - 0.55 * sh[..., None]) * (1 - al) + im[..., :3] * al
    keep = 255 * (1 - np.clip(pc / 255 * al[..., 0] * 1.15, 0, 1))
    Image.fromarray(np.dstack([rgb, keep]).clip(0, 255).astype(np.uint8)).save(out)
    return rgb, keep


def tinted(rgb, keep, color=BLUE):
    """an icon the way the game shows it"""
    m = keep[..., None] / 255
    return (rgb * m + np.clip(np.array(color) * rgb.mean(-1, keepdims=True) / 128, 0, 255) * (1 - m)).clip(0, 255).astype(np.uint8)


# ================================================================ pictures to judge
def place(im, sh, pc, hx, hy, W, H, fx, fy, color, ground=GRASS):
    """one frame on a piece of grass, W by H, standing at fx, fy"""
    o = np.zeros((H, W, 4), np.uint8)
    s = np.zeros((H, W), np.uint8)
    p = s.copy()
    y, x = fy - hy, fx - hx
    h, w = im.shape[:2]
    a, b, c, d = max(0, y), max(0, x), min(H, y + h), min(W, x + w)
    r = np.s_[a - y : c - y, b - x : d - x]
    o[a:c, b:d] = im[r]
    s[a:c, b:d] = sh[r]
    p[a:c, b:d] = pc[r]
    return np.asarray(comp(o, s, p, ground, color), np.uint8)


def look_unit(u, name, out):
    """eight sides on top, then one row for each movement, and the icon"""
    W, H = 150, 130
    put = lambda F, k, i, col: place(F[0][k, i], F[1][k, i], F[2][k, i], F[3], F[4], W, H, 75, 100, col)
    F = frames({**u, 'one': u['idle'][:1]}, 'one', SIDES[::2])
    rows = [np.hstack([put(F, k, 0, (BLUE, RED)[k % 2]) for k in range(8)])]
    gif = []
    for an in [a for a in ('walk', 'attack', 'work', 'death') if a in u]:
        F = frames(u, an, [SIDES[2]])
        n = F[0].shape[1]
        q = [put(F, 0, i, BLUE) for i in range(n)]
        rows.append(np.hstack([q[i * (n - 1) // 7] for i in range(8)]))
        gif.append(q)
    im = np.vstack(rows)
    ic = np.asarray(Image.fromarray(tinted(*icon(u, f'{out}/{name}_icon.png'))).resize((130, 130), Image.LANCZOS))
    im = np.hstack([im, np.full((len(im), 140, 3), 40, np.uint8)])
    im[5:135, -135:-5] = ic
    Image.fromarray(im).save(f'{out}/{name}_look.png')
    n = max(map(len, gif))
    G = [Image.fromarray(np.hstack([q[min(i, len(q) - 1)] for q in gif])) for i in range(n)]
    G = [g.resize((g.width * 2, g.height * 2), Image.LANCZOS) for g in G]
    G[0].save(f'{out}/{name}_look.gif', save_all=True, append_images=G[1:], duration=66, loop=0)
    print(f'{out}/{name}_look.png, {name}_look.gif')


def look_house(b, name, out):
    """the building twice as large, with the tiles it stands on, and its icon"""
    A, S, P, hx, hy = house(b, 2)
    h, w = A.shape[2:4]
    g = np.zeros((h + 40, w + 40, 3)) + GRASS
    ty, tx = np.mgrid[0 : h + 40, 0 : w + 40]
    X, Y = (tx - hx - 20) / (2 * PX), -(ty - hy - 20) / PX
    r2 = math.sqrt(2)
    u, v = (X + Y) / r2, (Y - X) / r2
    fu, fv = np.abs(u - np.round(u)), np.abs(v - np.round(v))
    g[(np.minimum(fu, fv) < 0.012)] *= 0.86
    im = place(A[0, 0], S[0, 0], P[0, 0], hx, hy, w + 40, h + 40, hx + 20, hy + 20, BLUE, g)
    ic = tinted(*icon(b, f'{out}/{name}_icon.png'))
    o = np.full((max(len(im), 260), w + 40 + 260, 3), 40, np.uint8)
    o[: len(im), : w + 40] = im
    o[2:258, -258:-2] = ic
    Image.fromarray(o).save(f'{out}/{name}_look.png')
    print(f'{out}/{name}_look.png, one square is one tile')


def look_wall(u, name, out):
    """a piece of a fortress, the five pieces under fire and being built, and the gates open"""
    F = {k: q for k, _, _, q in wall(u)}
    W, H = 1480, 620
    im = np.zeros((H, W, 3), np.uint8) + np.array(GRASS, np.uint8)

    def put(q, side, x, y, frame=0):
        A, S, P, hx, hy = q
        h, w = A.shape[2:4]
        r = np.s_[max(0, y - hy) : min(H, y - hy + h), max(0, x - hx) : min(W, x - hx + w)]
        t = np.s_[r[0].start - y + hy : r[0].stop - y + hy, r[1].start - x + hx : r[1].stop - x + hx]
        im[r] = comp(A[side, frame][t], S[side, frame][t], P[side, frame][t], im[r], BLUE)

    cx, cy, n = 430, 250, 4  # a square of n tiles on each side of the middle, with a gate in front on the left
    ring = [
        (48 * (i - j), 24 * (i + j), 2 if abs(i) == n == abs(j) else 1 if abs(j) == n else 0)
        for i in range(-n, n + 1)
        for j in range(-n, n + 1)
        if max(abs(i), abs(j)) == n
    ]
    for x, y, side in sorted(ring, key=lambda q: q[1]):
        i, j = (y / 24 + x / 48) / 2, (y / 24 - x / 48) / 2
        gate = 'door' in u and j == n and -2 <= i <= 1  # as long as four pieces: post, door, post
        if not gate or i in (-2, 1):
            put(F[''], 2 if gate else side, cx + x, cy + y)
        if gate and i == 0:
            put(F['_se_closed'], 0, cx + int(48 * (-0.5 - n)), cy + int(24 * (n - 0.5)))
    for i, k in enumerate(('', '_75', '_50', '_25')):
        for side in range(5):
            put(F[k], side, 920 + 120 * side, 90 + 90 * i)
    for k in range(4):
        put(F['_site'], 0, 920 + 120 * k, 460, k)
    for i, way in enumerate(WAYS if 'door' in u else ()):
        put(F[f'_{way}_open'], 0, (150, 420, 700, 1400)[i], 560)
    Image.fromarray(im).save(f'{out}/{name}_look.png')
    print(f'{out}/{name}_look.png')


def effect(e, zoom=1):
    """all frames of an effect: pictures and shadows, one row for each look. An effect may have several looks (looks=16), so that not every one of them is the same on the map: draw then gets the number of the look as well"""
    A, S = [], []
    for k in range(e.get('looks', 1)):
        q = [e['draw'](i, zoom, k) if 'looks' in e else e['draw'](i, zoom) for i in range(e['frames'])]
        q = [x if isinstance(x, tuple) else (x, np.zeros(x.shape[:2], np.uint8)) for x in q]  # a second picture is the shadow
        for a, s in q:
            if not a[..., 3].any():
                a[e['at'][1] * zoom - 1, e['at'][0] * zoom - 1] = (*(int(0.8 * g) for g in GRASS), 255)  # no frame may be empty
        A.append([a for a, _ in q])
        S.append([s for _, s in q])
    return np.array(A), np.array(S)


def look_effect(e, name, out):
    """every third frame on grass, a row for each of the first four looks, and the whole as .gif"""
    A, S = effect(e)
    z = np.zeros(A.shape[2:4], np.uint8)
    q = [[np.asarray(comp(a, s, z, GRASS, BLUE), np.uint8) for a, s in zip(*r)] for r in zip(A[:4], S[:4])]
    Image.fromarray(np.vstack([np.hstack(r[::3]) for r in q])).save(f'{out}/{name}_look.png')
    G = [Image.fromarray(x) for x in q[0]]
    G[0].save(f'{out}/{name}_look.gif', save_all=True, append_images=G[1:], duration=53, loop=0)
    print(f'{out}/{name}_look.png, {name}_look.gif')


def look_shot(u, name, out, module=None):
    """top: 16 of the 32 sides. Below: the slopes or turns seen from the side. The .gif shows it in flight, with trail and hit if they are effects of this file"""
    W = H = max(72, 2 * int(np.linalg.norm(u['fig'].build().posed({})[0], axis=1).max() * PX) + 16)
    put = lambda F, k, i, W=W, H=H: place(F[0][k, i], F[1][k, i], F[2][k, i], F[3], F[4], W, H, W // 2, H // 2, BLUE)
    n, m = STEPS[u['how']]
    row = []
    flat_ = 5 if u['how'] == 'fly' else 0
    if n > 1:
        F = flight(u, sides=range(0, 32, 2), only=[flat_])
        row.append(np.hstack([put(F, k, 0) for k in range(16)]))
    F = flight(u, sides=[0])
    q = np.linspace(0, m - 1, min(m, 11)).round().astype(int)
    q = np.hstack([put(F, 0, i) for i in q])
    w = max([q.shape[1]] + [r.shape[1] for r in row])
    row.append(np.hstack([q, np.zeros((H, w - q.shape[1], 3), np.uint8) + np.array(GRASS, np.uint8)]))
    im = Image.fromarray(np.vstack(row))
    im.save(f'{out}/{name}_look.png')
    own = (
        {k for k, x in vars(module).items() if getattr(x, '__module__', '') == module.__name__} if module else ()
    )  # what is drawn in this file, not the helpers it uses
    ef = lambda k: getattr(module, u[k])() if u.get(k) in own else None
    tr, hit = ef('trail'), ef('hit')
    for e in (tr, hit):
        if e:
            e['seen'] = effect(e)[0][0]
    D, H2 = 520, 260
    ground_y = 210
    arc = u.get('arc', 0.06)
    v = u.get('speed', 7.0)
    T = 5.0 / v
    N = max(8, round(T * 30))
    G = []
    end = hit['frames'] if hit else 10
    for i in range(N + end):
        o = np.zeros((H2, D, 3), np.uint8) + np.array(GRASS, np.uint8)
        pos = lambda t: (50 + 5 * PX * t, ground_y - 40 * (1 - t) - 4 * arc * 5 * PX * 0.866 * t * (1 - t))

        def put2(im, x, y, hx, hy):
            x, y = round(x) - hx, round(y) - hy
            h, w = im.shape[:2]
            a, b, c, d = max(0, y), max(0, x), min(H2, y + h), min(D, x + w)
            if c > a and d > b:
                z = im[a - y : c - y, b - x : d - x]
                m = z[..., 3] > 127
                o[a:c, b:d][m] = z[..., :3][m]

        if tr:  # as the game does it: one copy after every so many tiles, each as old as the time since the shot was there
            far, wait = u.get('density', 0.2), tr.get('seconds', tr['frames'] / 24) / tr['frames']
            for j in range(int(5 * min(i, N) / N / far) + 1):
                k = int((i / 30 - j * far / v) / wait)
                if 0 <= k < tr['frames']:
                    put2(tr['seen'][k], *pos(j * far / 5), *tr['at'])
        if i < N:
            x0, y0 = pos(i / N)
            x1, y1 = pos((i + 1) / N)
            s_ = math.degrees(math.atan2((y0 - y1) / 0.866, x1 - x0))
            j = int(np.clip(round((75 - s_) / 15), 0, 10)) if u['how'] == 'fly' else i % m
            put2(np.dstack([tinted(F[0][0, j][..., :3].astype(float), 255 - F[2][0, j].astype(float)), F[0][0, j][..., 3]]), x0, y0, F[3], F[4])
        elif hit:
            put2(hit['seen'][i - N], *pos(1), *hit['at'])
        G.append(Image.fromarray(o))
    G[0].save(f'{out}/{name}_look.gif', save_all=True, append_images=G[1:], duration=33, loop=0)
    print(f'{out}/{name}_look.png, {name}_look.gif')


def look_ground(g, name, out):
    """four sheets side by side, turned and flattened like the game's ground: no seam may show"""
    a = Image.fromarray(np.tile(np.asarray(g['picture']).clip(0, 255).astype(np.uint8)[::2, ::2], (2, 2, 1)))
    r = a.rotate(45, Image.BICUBIC, expand=True)
    w = r.width
    r = r.resize((w * 2 // 3, w // 3), Image.LANCZOS)
    c = r.crop((r.width // 4, r.height // 4, r.width * 3 // 4, r.height * 3 // 4))
    c.save(f'{out}/{name}_look.png')
    print(f'{out}/{name}_look.png')


# ================================================================ your own pictures
def pictures(folder, name, kind=None, zooms=(1,)):
    """PNG files with a clear background -> the game's files. Everything is as large as in the game (a soldier is about 38 pixels high) or larger with a file size.txt that holds the
    factor, for instance 0.25. All pictures of one thing have the same size, and it stands at the same spot in all of them: the middle, 12 percent above the lower edge, or the
    two numbers in a file foot.txt. An icon.png in the folder becomes the button, otherwise it is cut out of a picture. Pure magenta tones (as much blue as red, hardly any green) take the player's color. Shadows are made from the outline.
      a unit:       folder/idle, walk, attack, death, each with <side>_<pose>.png, or all in one folder as walk_<side>_<pose>.png and so on. Side 0 looks to the right, then clockwise: 4 looks at the viewer, 8 to the left, 12 away.
                    All 16 sides, or every second one (0, 2, 4 ...), or only those that look to the right (12 to 15 and 0 to 4), the others are mirrored, or side 0 alone for things that look alike from everywhere
      a building:   folder/<step>.png, one picture or several that move
      an effect:    the same, and the word effect behind the name. foot.txt is the spot on the ground, or the middle of an explosion
      a shot:       one picture that points to the right, and the word shot: it is turned and shortened for all directions. Several pictures: a thing that tumbles. The middle of the picture is the middle of the shot
    """
    rd = lambda f, d: (
        [float(x) for x in open(os.path.join(folder, f)).read().replace(',', ' ').split()] if os.path.exists(os.path.join(folder, f)) else d
    )
    size = rd('size.txt', [1.0])[0]
    os.makedirs('out/' + name, exist_ok=True)
    found = {a: {} for a in ('idle', 'walk', 'attack', 'work', 'death')}  # movement -> (side, pose) -> file
    for p in glob.glob(os.path.join(folder, '*', '*.png')) + glob.glob(os.path.join(folder, '*.png')):
        m = re.fullmatch(r'(?:(\w+)/)?(?:([a-z]+)_)?(\d+)_(\d+)\.png', os.path.relpath(p, folder).replace(os.sep, '/'))
        if m and (m[1] or m[2]) in found:
            found[m[1] or m[2]][int(m[3]), int(m[4])] = p
    anims = [a for a in found if found[a]]
    kind = kind or ('unit' if anims else 'building')
    pre = dict(unit='u_own_', building='b_own_', effect='e_own_', shot='p_own_')[kind] + name
    info = dict(name=name, kind=kind, sides=16 if kind == 'unit' else 1, prefix=pre)

    def one(path, zoom, flip=False, lie=None):
        im = path if isinstance(path, Image.Image) else Image.open(path).convert('RGBA')
        foot = [im.width / 2, im.height / 2] if kind == 'shot' else rd('foot.txt', [im.width / 2, im.height * 0.88])
        if kind == 'unit':
            c = math.ceil(max(foot[0], im.width - foot[0]))
            q = Image.new('RGBA', (2 * c, im.height))
            q.paste(im, (round(c - foot[0]), 0))
            im = q
            foot = [c, foot[1]]  # the foot in the middle, so that a mirrored picture stands on the same spot
        a = np.asarray(im, float) / 255
        a = a[:, ::-1] if flip else a
        k = size * zoom
        w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
        mul = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
        if lie:  # a shot: its length points along lie (x, y on the screen, 1 = full length), its width stays
            r = math.ceil(max(w, h) / 2) + 2
            w = h = 2 * r
            c, s_ = lie
            L = max(0.12, math.hypot(c, s_))
            u, v = c / math.hypot(c, s_), s_ / math.hypot(c, s_)
            m = (u / (L * k), v / (L * k), foot[0] - r * (u + v) / (L * k), -v / k, u / k, foot[1] - r * (u - v) / k)
            q = np.dstack(
                [
                    np.asarray(
                        Image.fromarray(mul[..., i].astype(np.float32))
                        .resize((im.width, im.height))
                        .transform((w * 4, h * 4), Image.AFFINE, tuple(x / 4 if j % 3 < 2 else x for j, x in enumerate(m)), Image.BILINEAR)
                        .resize((w, h), Image.BOX)
                    )
                    for i in range(4)
                ]
            )
            foot = [r / k, r / k]
        else:
            q = np.dstack(
                [
                    np.asarray(Image.fromarray(mul[..., i].astype(np.float32)).resize((w, h), Image.LANCZOS if k < 1 else Image.BICUBIC))
                    for i in range(4)
                ]
            )
        al = q[..., 3]
        rgb = np.clip(q[..., :3] / np.maximum(al, 0.02)[..., None], 0, 1)
        on = al >= (0.5 if kind != 'shot' else 0.4)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        pc = on & (np.minimum(r, b) - g > 0.25) & (np.abs(r - b) < 0.18)
        v = (r + b) / 2
        rgb = np.where(pc[..., None], v[..., None] * 0.8, rgb)
        W, H = (w + 3) // 4 * 4, (h + 3) // 4 * 4
        out = np.zeros((H, W, 4), np.uint8)
        out[:h, :w] = np.dstack([rgb * 255, on * 255.0])
        P = np.zeros((H, W), np.uint8)
        P[:h, :w] = pc * 255
        fx, fy = round(foot[0] * k), round(foot[1] * k)
        S = np.zeros((H, W), np.uint8)
        if kind in ('effect', 'shot'):
            return out, S, P, fx, fy
        ys, xs = np.nonzero(on)
        up = np.maximum(0, fy - ys)
        X = np.round(xs - 0.46 * up).astype(int)
        Y = np.round(fy - 0.144 * up).astype(int)
        m = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
        S[Y[m], X[m]] = 255
        S = np.asarray(Image.fromarray(S).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(zoom)), float) * 0.34
        return out, S.astype(np.uint8), P, fx, fy

    def portrait(path):
        """the button: icon.png of the folder as it is, or the upper part of a picture"""
        own = os.path.join(folder, 'icon.png')
        if os.path.exists(own):
            Image.open(own).convert('RGBA').resize((256, 256), Image.LANCZOS).save(f'out/{name}/icon.png')
            return
        im = Image.open(path).convert('RGBA')
        x0, y0, x1, y1 = im.getbbox()
        w, h = x1 - x0, y1 - y0
        a = max(h * 0.66, w * 0.8) if kind == 'unit' and w < 1.05 * h else max(w, h) * 1.08
        top = y0 - a * 0.06 if kind == 'unit' and w < 1.05 * h else (y0 + y1 - a) / 2
        q = np.asarray(
            im.crop([round(v) for v in ((x0 + x1 - a) / 2, top, (x0 + x1 + a) / 2, top + a)]).resize((256, 256), Image.LANCZOS), float
        ).copy()
        r, g, b = q[..., 0], q[..., 1], q[..., 2]
        pc = (np.minimum(r, b) - g > 64) & (np.abs(r - b) < 46) & (q[..., 3] > 0)
        q[pc, :3] = ((r + b) / 2)[pc][:, None] * 0.8
        button(q, pc * 255.0, f'out/{name}/icon.png')

    def source(k, have):
        """which drawn side stands for side k: itself, its mirror image, or else a neighbor"""
        if len(have) == 1:
            return min(have), False
        for d in (0, 1, -1):
            for j, flip in (((k + d) % 16, False), ((8 - k - d) % 16, True)):
                if j in have:
                    return j, flip
        raise SystemExit(f'no picture for side {k}. Drawn: {sorted(have)}. Needed: 0 to 15, or 0, 2, 4 to 14, or 12 to 15 and 0 to 4')

    for z in zooms:
        stack = lambda R, j: np.array([[c[j] for c in r] for r in R])
        if kind == 'unit':
            info['anims'] = {}
            assert anims, f'no pictures called idle, walk, attack or death in {folder}'
            for an in anims:
                L = found[an]
                have = {k for k, _ in L}
                steps = sorted({i for _, i in L})
                n = len(steps)
                assert L and len(L) == len(have) * n, f'{an}: {len(L)} pictures, but {len(have)} sides with {n} poses need {len(have) * n}'
                R = [[one(L[j, i], z, flip) for i in steps] for j, flip in (source(k, have) for k in range(16))]
                hx, hy = R[0][0][3:]
                A, S, P = (stack(R, j) for j in range(3))
                save(f'out/{name}/{pre}_{an}A_x{z}.sld', A, S, P, hx, hy)
                info['anims'][an] = n
                if an == anims[0]:
                    portrait(L[source(2, have)[0], steps[0]])
                if an == 'idle':
                    ys = np.where(A[0, 0, ..., 3].any(1))[0]
                    info['height'] = int(hy - ys.min()) // z
                if an == 'death':
                    d = vanish(A, S, P)
                    save(f'out/{name}/{pre}_decayA_x{z}.sld', *d, hx, hy)
                    info['anims']['decay'] = d[0].shape[1]
            continue
        L = sorted(
            (p for p in glob.glob(os.path.join(folder, '*.png')) if os.path.basename(p) != 'icon.png'),
            key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', os.path.basename(p))],
        )
        assert L, 'no .png in ' + folder
        if kind == 'building':
            portrait(L[0])
        if kind == 'shot' and len(L) == 1:
            im = Image.open(L[0]).convert('RGBA')
            R = []
            for k in range(32):
                t = -k * math.pi / 16
                R.append(
                    [
                        one(im, z, lie=(math.cos(f) * math.cos(t), -(0.5 * math.cos(f) * math.sin(t) + 0.8660254 * math.sin(f))))
                        for f in (math.radians(75 - 15 * i) for i in range(11))
                    ]
                )
        else:
            R = [[one(p, z) for p in L]]
        save(f'out/{name}/{pre}_x{z}.sld', *(stack(R, j) for j in range(3)), *R[0][0][3:], extra=int(kind == 'shot'), click=int(kind == 'building'))
        info.update(sides=len(R), frames=len(R[0]))
        if kind == 'shot':
            info['how'] = 'fly' if len(L) == 1 else 'roll'
    json.dump(info, open(f'out/{name}/thing.json', 'w'), indent=1)
    print(info)


# ================================================================ the game's files
def build(u, name, zooms=(1,), as_=None, count=0):
    os.makedirs('out/' + name, exist_ok=True)
    D = 'out/' + name + '/'
    if isinstance(u, dict) and u['kind'] == 'ground':
        import dds

        a = np.asarray(u['picture'], np.float32).clip(0, 255)
        dds.save_bc1(f'{D}{as_ or "own_" + name}.dds', a, 3)
        print(f'{D}{as_ or "own_" + name}.dds', a.shape, 'middle color', a.mean((0, 1)).round())
        json.dump(dict(name=name, kind='ground'), open(D + 'thing.json', 'w'))
        return
    if isinstance(u, dict) and u['kind'] == 'effect':
        n = u['frames']
        k = max(1, -(-count // n))
        assert not count or n * k == count, f'{count} frames cannot be filled with rounds of {n}'
        sides = 32 if 'looks' in u else 1  # the looks are handed out by direction
        assert not (as_ and sides > 1), 'an effect with several looks cannot take the place of a prop'
        for z in (1, 2) if as_ else zooms:
            A, S = effect(u, z)
            A, S = (np.concatenate([x] * k, 1)[np.arange(sides) % len(x)] for x in (A, S))
            p = f"{D}{as_ or 'e_own_' + name}_x{z}.sld"
            size = save(p, A, S, np.zeros(S.shape, np.uint8), u['at'][0] * z, u['at'][1] * z, extra=0, click=0)
            print(p, n * k, 'frames', *([f'{sides} sides'] if sides > 1 else []), size // 1024, 'KB')
        more = {k: u[k] for k in ('sound', 'seconds') if k in u}
        json.dump(dict(name=name, kind='effect', sides=sides, frames=n * k, prefix='e_own_' + name, **more), open(D + 'thing.json', 'w'), indent=1)
        return
    if isinstance(u, dict) and u['kind'] == 'shot':
        for z in zooms:
            A, S, P, hx, hy = flight(u, z)
            p = f'{D}p_own_{name}_x{z}.sld'
            print(p, A.shape[0], 'sides,', A.shape[1], 'steps', save(p, A, S, P, hx, hy, click=0) // 1024, 'KB')
        v = u['fig'].posed({})[0]
        json.dump(
            dict(
                name=name,
                kind='shot',
                prefix='p_own_' + name,
                sides=A.shape[0],
                frames=A.shape[1],
                long=round(float(np.ptp(v[:, 0])), 2),
                **{k: x for k, x in u.items() if k not in ('kind', 'fig')},
            ),
            open(D + 'thing.json', 'w'),
            indent=1,
        )
        return
    if isinstance(u, dict) and u['kind'] == 'wall':
        from houses import House

        for z in zooms:
            for part, sides, n, (A, S, P, hx, hy) in wall(u, z):
                p = f'{D}b_own_{name}{part}_x{z}.sld'
                print(p, sides, 'pieces,', n, 'stages', save(p, A, S, P, hx, hy, extra=0) // 1024, 'KB')
                if not part and z == 1:
                    top = int(hy - np.where(A[..., 3].any((0, 1, 3)))[0].min())
        for end, job in (('', lambda b: u['run'](b, 1.3, 0)), ('_gate', lambda b: u['door'](b, 2, 0))):
            if not end or 'door' in u:  # the gate has a button of its own
                b = House(name)
                job(b)
                os.makedirs(f'out/{name}{end}', exist_ok=True)
                icon(b, f'out/{name}{end}/icon.png')
                info = dict(name=name + end, kind='wall', height=top, gate='door' in u, prefix='b_own_' + name)
                json.dump(info, open(f'out/{name}{end}/thing.json', 'w'), indent=1)
        return
    if not isinstance(u, dict):  # a building
        for z in zooms:
            A, S, P, hx, hy = house(u, z)
            p = f'{D}b_own_{name}_x{z}.sld'
            print(p, A.shape[1], 'frames', save(p, A, S, P, hx, hy, extra=0) // 1024, 'KB')
            if z == 1:
                top = int(hy - np.where(A[0, ..., 3].any((0, 2)))[0].min())  # how high it is, for the health bar
        icon(u, D + 'icon.png')
        info = dict(name=name, kind='building', sides=1, frames=getattr(u, 'frames', 1), height=top, prefix='b_own_' + name)
        json.dump(info, open(D + 'thing.json', 'w'), indent=1)
        return
    info = dict(name=name, kind='unit', sides=16, anims={}, prefix='u_own_' + name, **measure(u))
    for z in zooms:
        for an in [a for a in ('idle', 'walk', 'attack', 'work', 'death') if a in u.get('only', u)]:
            A, S, P, hx, hy = frames(u, an, zoom=z)
            p = f'{D}u_own_{name}_{an}A_x{z}.sld'
            print(p, A.shape[1], 'poses', save(p, A, S, P, hx, hy) // 1024, 'KB', flush=True)
            info['anims'][an] = A.shape[1]
            if an == 'idle' and z == 1:
                ys = np.where(A[0, 0, ..., 3].any(1))[0]
                info['height'] = int(hy - ys.min())
            if an == 'death':
                d = vanish(A, S, P)
                save(f'{D}u_own_{name}_decayA_x{z}.sld', *d, hx, hy)
                info['anims']['decay'] = d[0].shape[1]
    icon(u, D + 'icon.png')
    json.dump(info, open(D + 'thing.json', 'w'), indent=1)
    print(info)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == 'pictures':
        pictures(
            sys.argv[2],
            sys.argv[3],
            next((k for k in ('effect', 'shot', 'building', 'unit') if k in sys.argv[4:]), None),
            (1, 2) if 'x2' in sys.argv else (1,),
        )
        sys.exit()
    t = time.time()
    mod, _, name = sys.argv[1].rpartition('.')
    more = sys.argv[2:]
    os.makedirs('out', exist_ok=True)
    sys.path.insert(0, os.getcwd())
    module = importlib.import_module(mod or 'things')
    if name.endswith('_') and 'look' not in more:  # a whole family, one after the other: farmhand_ draws farmhand_axe, farmhand_pick and so on
        for n in [n for n in dir(module) if n.startswith(name)]:
            print('==', n, flush=True)
            build(getattr(module, n)(), n, (1, 2) if 'x2' in more else (1,))
        sys.exit(print(round(time.time() - t), 'seconds'))
    u = getattr(module, name)()
    if 'look' in more and isinstance(u, dict) and u['kind'] == 'shot':
        look_shot(u, name, 'out', module)
    elif 'look' in more:
        (look_house if not isinstance(u, dict) else dict(unit=look_unit, effect=look_effect, ground=look_ground, wall=look_wall)[u['kind']])(
            u, name, 'out'
        )
    else:
        build(
            u,
            name,
            (1, 2) if 'x2' in more else (1,),
            more[more.index('as') + 1] if 'as' in more else None,
            int(more[-1]) if 'as' in more and more[-1].isdigit() else 0,
        )
    print(round(time.time() - t), 'seconds')
