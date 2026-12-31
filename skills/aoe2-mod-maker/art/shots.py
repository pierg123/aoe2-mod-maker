"""Everything that flies: arrows, beams, rockets, stones, thrown blades. +x is the way it flies, its middle is the point 0, sizes are in tiles.
f = flyer(), then f.add('root', shape, material) as with units, and at the end shot(f, how):
  fly     the nose points the way it goes: 32 sides, 11 slopes from steeply up to steeply down. Arrows, beams, rockets
  whirl   turns head over heels: 32 sides, 10 steps. Axes, knives, hammers
  roll    looks alike from all sides and tumbles: 1 side, 30 steps. Stones, balls, bottles
What reads in the game: a shot is seen for less than a second and from far above. Make it longer and brighter than it would be. A glowing line of 15 pixels looks like a bullet, 40 to 60 look like
a beam, and a round ball always looks like a bullet or a stone. The game's pictures have no soft edges, so glow is a white core in a colored sheath, and smoke belongs into the trail.
"""

from wear import *
from houses import hull, boulder


def flyer():
    return Fig(human_=False)


def shot(f, how='fly', **k):
    """k: what sprites.projectile() should do with it unless told otherwise: speed (tiles per second), arc (0 straight, .06 arrow, .4 catapult), trail, hit, sound, shadow. trail and hit may name an effect of your own"""
    assert how in ('fly', 'whirl', 'roll')
    return dict(kind='shot', fig=f, how=how, **k)


def spun(f, line, m, seg=8, turn=0.0, hard=30):
    f.add(
        'root', move(lathe([(max(r, 0.0008), x) for x, r in line], seg), rot=(0, 0, turn)), m, rot=(0, 90, 0), hard=hard
    )  # a turned part. line: (x, radius) from back to front


def vanes(f, m, line, n=3, turn=0.0, th=0.005):
    """fins or feathers: line = (x, distance from the middle), repeated n times around the shaft"""
    for i in range(n):
        f.add('root', move(prism(line, th, -th / 2), rot=(90, 0, 0)), m, rot=(360 / n * i + turn, 0, 0), hard=20)


def arrowlike(f, shaft, tip, feather, L=0.50, r=0.0095, head=(0.11, 0.026)):
    """arrow, bolt, dart or spear. L: length, head: length and half width of the tip"""
    a, b = -L * 0.5, L * 0.5
    spun(f, [(a, r), (b - head[0] * 0.7, r)], shaft, 6)
    h, w = head
    f.add(
        'root',
        hull(np.array([(b - h, w, 0), (b - h, -w, 0), (b - h, 0, w * 0.5), (b - h, 0, -w * 0.5), (b - h * 1.25, 0, 0), (b, 0, 0)])),
        tip,
        hard=20,
    )
    if feather is not None:
        vanes(f, feather, [(a - 0.012, r * 0.6), (a + 0.125, r * 0.6), (a + 0.095, r + 0.026), (a - 0.034, r + 0.030)], 3, 90)


def beamlike(f, color, L=0.40, w=0.036, collars=3, core='#ffffff', drops=0):
    """a bar of light: a colored sheath and a white core that shines through it. L: half the length, w: half the width. collars: rings that break up the outline, drops: bits left behind"""
    glow = f.M(color, emit=1.35, noise=0, rough=1.0, spec=0)
    f.over = flyer()
    hot = f.over.M(core, emit=2.4, noise=0, rough=1.0, spec=0)  # f.over is drawn over everything else, whatever lies in front
    spun(f, [(-L, w * 0.30), (-L * 0.80, w), (L * 0.74, w), (L, w * 0.15)], glow, 6)
    spun(f.over, [(-L * 0.78, w * 0.14), (-L * 0.35, w * 0.36), (L * 0.66, w * 0.50), (L * 0.90, w * 0.12)], hot, 6)
    for i in range(collars):
        x = -L * 0.60 + 1.05 * L * i / max(1, collars - 1)
        spun(f, [(x - w * 0.45, w * 1.1), (x - w * 0.3, w * 1.7), (x + w * 0.3, w * 1.7), (x + w * 0.45, w * 1.1)], glow, 8)
    q = np.random.default_rng(5)
    for i in range(drops):
        a = q.uniform(0, 6.3)
        f.add(
            'root',
            boulder(w * (1.0 - 0.12 * i), i + 1, (1.7, 0.9, 0.9), 9),
            glow,
            loc=(-L * (1.0 + 0.22 * i), w * 1.1 * math.cos(a), w * 1.1 * math.sin(a)),
            hard=20,
        )


def flame(f, x, r, L, outer='#ff7a14', inner='#ffe88c', n=6, seed=1):
    """a ragged jet that starts at x and points backwards"""
    M = f.M
    o = M(outer, emit=1.3, noise=0.05, rough=1.0, spec=0)
    h = M(inner, emit=2.0, noise=0, rough=1.0, spec=0)
    q = np.random.default_rng(seed)
    line = [(x - L * u, r * (1.10 - 1.0 * u) * (1.25 if i % 2 else 0.85)) for i, u in enumerate(np.linspace(1, 0, 9))]
    spun(f, line[:6], o, 7)
    spun(f, [(a, b * 1.06) for a, b in line[4:]], h, 7)  # white near the nozzle, colored behind it
    for i in range(n):
        a = q.uniform(0, 6.3)
        d = r * q.uniform(0.5, 1.0)
        f.add(
            'root',
            hull(np.array([(0, 0.3, 0), (0, -0.15, 0.26), (0, -0.15, -0.26), (0.55, 0, 0), (-1, 0, 0)]) * [L * 0.20, r, r]),
            o,
            loc=(x - L * q.uniform(0.45, 1.1), d * math.cos(a), d * math.sin(a)),
            hard=20,
        )


def rocketlike(f, body, nose, band, fin, s=1.0, fins=4, small=0, fire=('#ff7a14', '#ffe88c')):
    """body with nose, colored band, fins and a jet of fire. s: size, 1 is .29 tiles long without the fire. small: extra short fins in front"""
    p = lambda line: [(x * s, y * s) for x, y in line]
    spun(f, p([(-0.120, 0.024), (-0.100, 0.031), (0.060, 0.031), (0.075, 0.028)]), body, 10)
    spun(f, p([(0.073, 0.030), (0.115, 0.025), (0.170, 0.001)]), nose, 10)
    spun(f, p([(-0.032, 0.0340), (0.012, 0.0340)]), band, 10)
    vanes(f, fin, p([(-0.045, 0.028), (-0.110, 0.026), (-0.150, 0.080), (-0.100, 0.080)]), fins, 45, 0.007 * s)
    if small:
        vanes(f, fin, p([(0.066, 0.028), (0.030, 0.026), (0.012, 0.054), (0.036, 0.054)]), small, 0, 0.006 * s)
    if fire:
        flame(f, -0.115 * s, 0.026 * s, 0.25 * s, *fire)


def lightning(f, color, L=0.46, w=0.026, wild=0.080, n=10, branches=4, core='#ffffff', seed=3):
    """one jagged stroke with branches and a white core. wild: how far it leaves the straight line"""
    glow = f.M(color, emit=1.45, noise=0, rough=1.0, spec=0)
    f.over = getattr(f, 'over', None) or flyer()
    hot = f.over.M(core, emit=2.4, noise=0, rough=1.0, spec=0)
    q = np.random.default_rng(seed)
    P = np.array([(-L + 2 * L * i / (n - 1), *(q.uniform(-1, 1, 2) * wild if 0 < i < n - 1 else (0, 0))) for i in range(n)])
    R = np.array([w * (0.35 + 0.65 * i / (n - 1)) for i in range(n)])
    R[-1] = w * 0.1
    f.add('root', tube(P, R, 5), glow, hard=20)
    f.over.add('root', tube(P, R * 0.40, 5), hot, hard=20)
    for k in range(branches):
        i = 2 + k * (n - 4) // max(1, branches - 1)
        s = -1 if k % 2 else 1
        a = P[i] + [0.09, s * 0.075, q.uniform(-0.06, 0.06)]
        b = a + [0.10, s * -0.02, q.uniform(-0.05, 0.05)]
        f.add('root', tube(np.array([P[i], a, b]), [w * 0.6, w * 0.42, w * 0.08], 4), glow, hard=20)


def spit(f, color, dark, r=0.062, drops=6, light=None, seed=4):
    """a heavy drop of slime, acid or mud that pulls threads and small drops behind it"""
    m = f.M(color, emit=0.35, noise=0.10, spec=0.9, rough=0.18)
    d = f.M(dark, emit=0.10, noise=0.12, spec=0.7, rough=0.25)
    q = np.random.default_rng(seed)
    spun(
        f,
        [
            (-r * 3.4, r * 0.05),
            (-r * 2.2, r * 0.26),
            (-r * 1.1, r * 0.62),
            (-r * 0.2, r * 0.96),
            (r * 0.5, r * 0.98),
            (r * 1.05, r * 0.55),
            (r * 1.22, 0.001),
        ],
        m,
        9,
        hard=48,
    )
    f.add('root', boulder(r * 0.42, 3, (1.3, 1, 0.7), 14), f.M(light or '#ffffff', emit=0.9, noise=0, spec=0.9), loc=(r * 0.45, r * 0.1, r * 0.72))
    for i in range(drops):
        u = (i + 1) / drops
        a = q.uniform(0, 6.3)
        k = r * (0.50 - 0.30 * u)
        f.add(
            'root',
            boulder(k, i + 7, (1.8, 0.9, 0.9), 12),
            m if i % 2 else d,
            loc=(-r * (1.9 + 3.3 * u), r * (0.35 + 0.75 * u) * math.cos(a), r * (0.35 + 0.75 * u) * math.sin(a)),
            hard=40,
        )


def splinter(f, color, L=0.24, w=0.045, shine='#ffffff', small=3, seed=2):
    """a cut crystal: hard flat faces that catch the light, with splinters beside it"""
    m = f.M(color, emit=0.45, noise=0.03, spec=1.0, rough=0.08)
    h = f.M(shine, emit=0.8, noise=0, spec=1.0, rough=0.1)
    q = np.random.default_rng(seed)

    def one(L, w, at, mat, turn):
        a = np.radians(np.arange(0, 360, 72) + turn)
        f.add(
            'root',
            hull(
                np.array(
                    [(-L, 0, 0), (L, 0, 0)]
                    + [(L * 0.30, w * math.cos(b), w * math.sin(b)) for b in a]
                    + [(-L * 0.25, w * 0.8 * math.cos(b + 0.6), w * 0.8 * math.sin(b + 0.6)) for b in a]
                )
            ),
            mat,
            loc=at,
            hard=8,
        )

    one(L, w, (0, 0, 0), m, 0)
    one(L * 0.55, w * 0.30, (L * 0.12, 0, w * 0.82), h, 20)
    for i in range(small):
        a = q.uniform(0, 6.3)
        one(L * 0.30, w * 0.42, (-L * (0.75 + 0.35 * i), w * 1.5 * math.cos(a), w * 1.5 * math.sin(a)), m if i % 2 else h, 40 * i)


def rings(f, color, R=0.14, n=3, gap=0.12, w=0.016, core='#ffffff'):
    """sound or a shock wave: bowls of light that stand across the flight, the largest in front. The arcs over the rings keep them visible from the side"""
    glow = f.M(color, emit=1.3, noise=0, rough=1.0, spec=0)
    f.over = getattr(f, 'over', None) or flyer()
    hot = f.over.M(core, emit=2.2, noise=0, rough=1.0, spec=0)
    a = np.radians(np.linspace(-90, 90, 13))
    for i in range(n):
        k = 1 - 0.26 * i
        x = gap * ((n - 1) / 2 - i)
        arc = np.stack([0.62 * R * k * np.cos(a), R * k * np.sin(a), 0 * a], 1)
        f.add('root', move(torus(R * k, w * k, 20, 5), rot=(0, 90, 0)), glow, loc=(x, 0, 0), hard=20)
        for t in (0, 90):
            f.add('root', move(tube(arc, [w * k] * 13, 5), rot=(t, 0, 0)), glow, loc=(x, 0, 0), hard=20)
            f.over.add('root', move(tube(arc[3:10], [w * k * 0.4] * 7, 4), rot=(t, 0, 0)), hot, loc=(x, 0, 0), hard=20)


def thorn(f, body, tip, L=0.48, w=0.036, hooks=3, band=None):
    """a sting, quill or bone spike with hooks that point backwards"""
    spun(f, [(-L * 0.5, w * 0.30), (-L * 0.38, w * 0.95), (-L * 0.1, w), (L * 0.22, w * 0.58)], body, 7)
    spun(f, [(L * 0.20, w * 0.60), (L * 0.36, w * 0.32), (L * 0.5, 0.001)], tip, 7)
    for i in range(hooks):
        vanes(f, tip, [(x := L * (0.16 - 0.16 * i), w * 0.5), (x - L * 0.13, w * 2.5), (x - L * 0.075, w * 0.5)], 4, 45 * (i % 2), 0.012)
    if band is not None:
        spun(f, [(-L * 0.33, w * 1.10), (-L * 0.24, w * 1.12)], band, 7)


def clot(f, outer='#ff6a12', inner='#ffc83c', core='#fff6dc', r=0.060, L=0.30, cinders=5, seed=8):
    """burning fuel, slag or plasma: a ragged lump that drags its own fire behind it. L: length of the fire, cinders: dark bits in it, 0 for pure fire"""
    M = f.M
    o = M(outer, emit=1.30, noise=0.06, rough=1.0, spec=0)
    h = M(inner, emit=1.70, noise=0.03, rough=1.0, spec=0)
    d = M('#3a2016', emit=0.12, noise=0.3)
    f.over = getattr(f, 'over', None) or flyer()
    c = f.over.M(core, emit=2.4, noise=0, rough=1.0, spec=0)
    q = np.random.default_rng(seed)
    f.add('root', boulder(r, seed, (1.15, 1.0, 1.0), 12), h, hard=20)
    f.over.add('root', boulder(r * 0.50, seed + 1, (1.2, 0.9, 0.9), 9), c, loc=(r * 0.25, 0, 0), hard=20)
    for i in range(11):
        a = i * 2.399 + q.uniform(-0.3, 0.3)
        k = q.uniform(0.5, 1.0)
        wide = r * (0.62 if i % 3 else 0.40)
        away = r * (0.35 + 0.45 * (i % 3) / 2)
        lean = 0.28 * k * L
        tongue = np.array(
            [(r * 0.5, 0, 0), (0, wide, 0), (0, -wide, 0), (0, 0, wide), (0, 0, -wide), (-L * k, lean * math.cos(a), lean * math.sin(a))]
        )
        f.add('root', hull(tongue), o if i % 3 else h, loc=(0, away * math.cos(a), away * math.sin(a)), hard=20)
    for i in range(cinders):
        a = q.uniform(0, 6.3)
        u = i / max(1, cinders - 1)
        f.add(
            'root',
            boulder(r * 0.26, i + 20, (1.3, 0.9, 0.9), 7),
            d,
            loc=(r * 0.7 - (L + r) * u, r * 0.95 * math.cos(a), r * 0.95 * math.sin(a)),
            hard=20,
        )
    for i in range(5):  # sparks that have come loose
        a = q.uniform(0, 6.3)
        f.add(
            'root',
            boulder(r * (0.30 - 0.04 * i), i + 40, (1.7, 0.8, 0.8), 7),
            o if i % 2 else h,
            loc=(-L * (0.75 + 0.16 * i), r * math.cos(a), r * math.sin(a)),
            hard=20,
        )


def slug(f, metal, band, color, core='#ffffff', L=0.26, w=0.034, tail=0.52, lines=3):
    """solid metal in front and thin lines of light behind it, for rail guns and other weapons that throw something heavy very fast"""
    spun(f, [(-L * 0.50, w * 0.75), (-L * 0.42, w), (L * 0.05, w), (L * 0.22, w * 0.78), (L * 0.50, 0.001)], metal, 8)
    spun(f, [(-L * 0.30, w * 1.16), (-L * 0.10, w * 1.16)], band, 8)
    glow = f.M(color, emit=1.4, noise=0, rough=1.0, spec=0)
    f.over = getattr(f, 'over', None) or flyer()
    hot = f.over.M(core, emit=2.4, noise=0, rough=1.0, spec=0)
    x = -L * 0.44
    spun(f, [(x - tail, w * 0.08), (x - tail * 0.45, w * 0.40), (x, w * 0.72)], glow, 6)
    spun(f.over, [(x - tail * 0.80, w * 0.05), (x - tail * 0.30, w * 0.20), (x, w * 0.34)], hot, 6)
    for i in range(lines):
        a = 2 * math.pi * i / lines + 0.5
        y, z = w * 1.25 * math.cos(a), w * 1.25 * math.sin(a)
        n = tail * (0.62 + 0.14 * i)
        f.add('root', tube(np.array([(x - n, y, z), (x - n * 0.5, y, z), (x, y * 0.8, z * 0.8)]), [w * 0.08, w * 0.20, w * 0.26], 4), glow, hard=20)


def crescents(f, color, R=0.29, n=3, gap=0.16, w=0.030, core='#ffffff', bow=66):
    """a wave that rolls over the ground: crescents that lie flat, the widest in front. For hammers that strike the earth, wing beats, machines that push"""
    glow = f.M(color, emit=1.35, noise=0, rough=1.0, spec=0)
    f.over = getattr(f, 'over', None) or flyer()
    hot = f.over.M(core, emit=2.3, noise=0, rough=1.0, spec=0)
    a = np.radians(np.linspace(-bow, bow, 13))
    thick = np.sin(np.linspace(0.12, math.pi - 0.12, 13)) ** 0.6
    for i in range(n):
        k = 1 - 0.27 * i
        x = gap * ((n - 1) / 2 - i)
        arc = np.stack([x + R * k * (np.cos(a) - 1), R * k * np.sin(a), 0 * a], 1)
        f.add('root', tube(arc, list(w * k * thick), 6), glow, hard=20)
        f.over.add('root', tube(arc[2:11], list(w * k * 0.42 * thick[2:11]), 4), hot, hard=20)


def spiky(f, body, spike, r=0.115, n=20, long=0.45, fire=None, seed=11):
    """something round with spikes all over it, for 'roll': a seed pod, a morning star, a heap of wreckage. long: length of the spikes as a part of r. fire: two colors, then it burns"""
    q = np.random.default_rng(seed)
    f.add('root', boulder(r * 0.92, seed, (1, 1, 1), 26), body, hard=20)
    if fire:
        glow = [f.M(c, emit=e, noise=0.05, rough=1.0, spec=0) for c, e in zip(fire, (1.3, 1.8))]
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.399
        d = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
        side = np.cross(d, (0, 0, 1) if abs(z) < 0.9 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(d, side)
        burns = fire and i % 2
        k = r * long * (q.uniform(1.0, 1.7) if burns else q.uniform(0.85, 1.1))
        wide = r * (0.30 if burns else 0.19)
        f.add(
            'root',
            hull(np.array([d * r * 0.80 + wide * (math.cos(t) * side + math.sin(t) * up) for t in (0, 1.57, 3.14, 4.71)] + [d * (r + k)])),
            glow[i % 4 // 2] if burns else spike,
            hard=20,
        )
