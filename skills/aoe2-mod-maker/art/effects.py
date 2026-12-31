"""Spells, signs and other pictures without a body, drawn with lines and light. The game's pictures have no half transparent pixels, so soft light is made of single dots (finish).
c=Canvas(); c.line(points,1.); c.ring(60,.8); c.dot((0,-30),3,1.); picture=c.finish(FIRE). Points are pixels from the spot on the ground, y upwards is negative; circles on the ground are half as high as wide.
Smoke, dust, steam and flames are painted another way: clouds(). over() lays such pictures over each other.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

FIRE = [(0, (90, 12, 5)), (0.3, (200, 50, 10)), (0.6, (250, 150, 25)), (1, (255, 248, 190))]
ICE = [(0, (20, 60, 140)), (0.35, (50, 130, 215)), (0.7, (150, 220, 250)), (1, (245, 253, 255))]
VOLT = [(0, (50, 40, 150)), (0.35, (90, 110, 240)), (0.7, (185, 215, 255)), (1, (255, 255, 255))]
LIFE = [(0, (10, 80, 30)), (0.35, (40, 165, 60)), (0.7, (150, 235, 110)), (1, (250, 255, 215))]
ARCANE = [(0, (45, 10, 80)), (0.35, (125, 45, 190)), (0.7, (215, 130, 250)), (1, (255, 238, 255))]  # from the faint edge to the bright core
SMOKE = [(0, (70, 68, 66)), (0.45, (128, 124, 118)), (0.8, (188, 184, 176)), (1, (226, 222, 214))]
BLAST = [
    (0, (52, 46, 43)),
    (0.34, (92, 80, 72)),
    (0.48, (176, 52, 18)),
    (0.72, (250, 146, 28)),
    (1, (255, 248, 196)),
]  # BLAST: weak light is smoke, strong light is fire
DOTS = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


class Canvas:
    def __init__(s, w=240, h=260, x=120, y=200, zoom=1):
        s.w, s.h, s.x, s.y, s.z = w * zoom, h * zoom, x * zoom, y * zoom, zoom
        s.k = 3
        s.a = np.zeros((s.h, s.w), np.float32)

    def at(s, p):
        return [((q[0] * s.z + s.x) * s.k, (q[1] * s.z + s.y) * s.k) for q in p]

    def lay(s, v, draw, glow):
        im = Image.new('L', (s.w * s.k, s.h * s.k))
        draw(ImageDraw.Draw(im))
        im = im.resize((s.w, s.h), Image.BOX)
        a = np.asarray(im, np.float32) / 255 * v
        s.a = np.maximum(s.a, a) if v <= 1 else s.a + a
        if glow:
            s.a += np.asarray(im.filter(ImageFilter.GaussianBlur(glow * s.z)), np.float32) / 255 * v * 1.4
        return s

    def line(s, p, v=1.0, t=2, glow=0):
        return s.lay(v, lambda d: d.line(s.at(p), 255, max(1, round(t * s.k * s.z)), joint='curve'), glow)

    def shape(s, p, v=1.0, glow=0):
        return s.lay(v, lambda d: d.polygon(s.at(p), 255), glow)

    def ground(s, r, a):
        return np.stack([r * np.cos(a), 0.5 * r * np.sin(a)], -1)  # points of a circle that lies on the ground

    def ring(s, r, v=1.0, t=3, glow=0, start=0.0, end=2 * np.pi):
        return s.line(s.ground(r, np.linspace(start, end, 72)), v, t, glow)

    def dot(s, p, r=2, v=1.0, glow=0):
        x, y = s.at([p])[0]
        q = r * s.k * s.z
        return s.lay(v, lambda d: d.ellipse((x - q, y - q, x + q, y + q), 255), glow)

    def stir(s, amount=0.5, size=7, seed=0, up=0.0):
        """breaks flat areas up into swirls, for fire and smoke. size in pixels; up moves the pattern upwards, for instance 1.5 * i in frame i"""
        o = np.zeros_like(s.a)
        for k, w in ((1, 0.6), (2, 0.4)):
            g = np.random.default_rng(seed + k).normal(0, 1, (24, 24)).astype(np.float32)
            g = np.tile(g, (s.h // 24 + 3, s.w // 24 + 3))
            q = size * s.z / k
            y, x = np.mgrid[0 : s.h, 0 : s.w]
            y = (y + up * s.z) / q
            x = x / q
            i, j = np.floor(y).astype(int) % 24, np.floor(x).astype(int) % 24
            a, b = y % 1, x % 1
            a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
            o += w * ((g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a)
        s.a *= np.clip(1 + amount * o, 0.15, 1.9)
        return s

    def soften(s, r):
        s.a = gaussian_filter(s.a, r * s.z)
        return s  # melts what was drawn so far into one body

    def finish(s, colors, cut=0.30):
        """light -> colors with a hard edge that dissolves into dots"""
        v = np.clip(s.a, 0, 1.3)
        d = np.kron(DOTS, np.ones((s.z, s.z)))
        d = np.tile(d, (s.h // d.shape[0] + 1, s.w // d.shape[1] + 1))[: s.h, : s.w]
        x = [c[0] for c in colors]
        rgb = np.stack([np.interp(v, x, [c[1][i] for c in colors]) for i in range(3)], -1)
        return np.dstack([rgb, 255.0 * (v > cut * (0.45 + 1.1 * d))]).clip(0, 255).astype(np.uint8)


GRAIN = [np.random.default_rng(77 + i).random((64, 64)) for i in range(4)]


def swirl(u, v, rounds=3, seed=0.0):
    """swirling noise between 0 and 1. Every finer layer is turned against the one before, or the grid behind it shows as square corners"""
    out = all_ = 0.0
    weight = 0.56
    for i in range(rounds):
        turn, fine = 0.4 + 0.9 * seed + 0.83 * i, 2.07**i
        c, s = np.cos(turn) * fine, np.sin(turn) * fine
        x, y = u * c - v * s + 17.3 * i + seed, u * s + v * c + 9.1 * i + 1.7 * seed
        j, k = np.floor(y).astype(int), np.floor(x).astype(int)
        b, a = y - j, x - k
        b, a = b * b * (3 - 2 * b), a * a * (3 - 2 * a)
        g = GRAIN[i % 4]
        j0, j1, k0, k1 = j % 64, (j + 1) % 64, k % 64, (k + 1) % 64
        out = out + weight * ((g[j0, k0] * (1 - a) + g[j0, k1] * a) * (1 - b) + (g[j1, k0] * (1 - a) + g[j1, k1] * a) * b)
        all_ += weight
        weight *= 0.52
    return out / all_


def clouds(w, h, x, y, zoom, puffs):
    """Smoke, dust, steam and flames as a picture. A puff is swirling noise that is cut off sharply: torn at the edge, light above and dark below, thin and full of holes when it gets old.
    puffs is a list, the first lies behind the others: dict(at=(0, -20), r=9, age=0.3, color='#cdc7bb', seed=1, glow=0.0).
    at: pixels from the spot on the ground, y upwards is negative. r: radius in pixels. age: from 0 fresh to 1 almost gone. glow: 0 smoke, 1 fire. churn: how fast its shape changes, 1 calm, 4 for a trail,
    where many copies stand side by side and must not look alike. Give a puff the same seed in all its frames and let only at, r and age change"""
    im = np.zeros((h * zoom, w * zoom, 4), np.uint8)
    for q in puffs:
        r, age, seed, glow = q['r'], float(np.clip(q.get('age', 0.0), 0, 1)), q.get('seed', 1), q.get('glow', 0.0)
        k = 3 if r * zoom < 12 else 2  # finer than a pixel, so that the edge is clean
        cx, cy = x + q['at'][0], y + q['at'][1]
        e = 1.9 * r + 3
        x0, x1 = max(0, int((cx - e) * zoom)), min(w * zoom, int((cx + e) * zoom) + 1)
        y0, y1 = max(0, int((cy - e) * zoom)), min(h * zoom, int((cy + e) * zoom) + 1)
        if r <= 0 or x1 - x0 < 1 or y1 - y0 < 1:
            continue
        v, u = np.meshgrid(
            (((np.arange((y1 - y0) * k) + 0.5) / k + y0) / zoom - cy) / r,
            (((np.arange((x1 - x0) * k) + 0.5) / k + x0) / zoom - cx) / r,
            indexing='ij',
        )
        n = seed * 3.1
        go = age * q.get('churn', 1.0)
        fine = max(1.0, (r / 9.0) ** 0.45)  # large clouds have more billows, not larger ones
        a = u + 0.95 / fine * (
            swirl(1.1 * fine * u + 3, 1.1 * fine * v + 0.9 * go, 2, n) - 0.5
        )  # the noise is bent by another noise: billows instead of blots
        b = v + 0.95 / fine * (swirl(1.1 * fine * u + 31 + 0.5 * go, 1.1 * fine * v - 0.7 * go, 2, n * 1.7) - 0.5)
        d = np.sqrt(a * a + 1.12 * b * b)
        thick = 1.02 - d**1.25 - 1.45 * max(0, age - 0.12) ** 1.3
        thick = thick + (0.62 + 0.55 * age) * (2 * swirl(1.4 * fine * a + 0.5 * go, 1.4 * fine * b - 1.1 * go, 3, n * 2.5) - 1)
        lump = np.abs(2 * swirl(1.35 * fine * a + 5, 1.35 * fine * b - 0.6 * go, 1, n * 1.3) - 1) ** 0.6  # round lumps with creases between them
        thick = thick + 0.35 * (lump - 0.6) * (1 - 0.6 * age)
        on = thick > 0
        c = np.array([int(q.get('color', '#cdc7bb')[i : i + 2], 16) for i in (1, 3, 5)], float)
        if glow > 0.5:  # white-hot inside, its own color, darker at the rim
            hot, rim = (np.array([255, 240, 158.0]), c * (0.78, 0.52, 0.42)) if c[0] > c[2] + 60 else (c * 0.45 + 158, c * 0.6)
            deep = np.clip(1.35 * thick, 0, 1)[..., None]
            rgb = np.where(deep > 0.62, hot, np.where(deep > 0.26, c, rim))
        else:
            tone = np.clip(0.50 - 0.34 * v + 0.18 * u + 0.60 * (lump - 0.55) + 0.35 * (swirl(2.6 * fine * a, 2.6 * fine * b - go, 2, n) - 0.5), 0, 1)
            tone = (
                0.45 * np.where(tone > 0.66, 0.92, np.where(tone > 0.40, 0.62, 0.32)) + 0.55 * tone
            )  # three tones, softened: neither flat nor muddy
            dark, light = c * (0.52, 0.54, 0.62), np.clip(c * 1.08 + 12, 0, 255)
            tone = tone[..., None]
            rgb = np.where(tone < 0.5, dark + (0.88 * c - dark) * 2 * tone, 0.88 * c + (light - 0.88 * c) * (2 * tone - 1))
            rgb = rgb * (1 - glow) + np.maximum(rgb, c) * glow
        cell = (y1 - y0, k, x1 - x0, k)
        much = on.reshape(cell).mean((1, 3))
        rgb = (rgb * on[..., None]).reshape(cell + (3,)).sum((1, 3)) / np.maximum(1, on.reshape(cell).sum((1, 3)))[..., None]
        m = much >= 0.5
        im[y0:y1, x0:x1][m] = np.dstack([rgb, np.full(m.shape, 255.0)])[m].clip(0, 255).astype(np.uint8)
    return im


def over(*pictures):
    """lays pictures of the same size over each other, the last one on top"""
    out = pictures[0].copy()
    for p in pictures[1:]:
        m = p[..., 3] > 0
        out[m] = p[m]
    return out
