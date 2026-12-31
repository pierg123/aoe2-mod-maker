"""Helpers for ground textures: 2048 by 2048 pixels cover ten by ten tiles, and the picture has to go on without a seam on all sides."""

import numpy as np

N = 2048


def waves(seed, lo, hi, p=1.0):
    """noise without a seam, about -2 to 2: only waves that fit between lo and hi times across the sheet"""
    g = np.random.default_rng(seed)
    f = np.fft.rfft2(g.normal(0, 1, (N, N)))
    k = np.hypot(np.fft.fftfreq(N)[:, None] * N, np.fft.rfftfreq(N)[None] * N)
    a = np.fft.irfft2(f * np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** p, 0), (N, N))
    return (a / a.std()).astype(np.float32)


def col(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)], np.float32)


def strokes(im, xs, ys, angle, length, width, colors, alpha=0.8):
    """blades of grass, straw, scratches: short painted strokes that wrap round the edges. All arguments are arrays with one entry per stroke"""
    from dds import L, P

    q = np.ascontiguousarray(
        np.c_[xs, ys, angle, length, np.broadcast_to(width, len(xs)), np.zeros(len(xs)), colors, np.broadcast_to(alpha, len(xs))], np.float32
    )
    im = np.ascontiguousarray(im, np.float32)
    L.strokes(P(im), N, P(q), len(q))
    return im


def flowers(im, xs, ys, radius, petals, colors, core, alpha_core=None):
    """small flowers or leaves seen from above"""
    from dds import L, P

    n = len(xs)
    g = np.random.default_rng(1)
    q = np.ascontiguousarray(
        np.c_[
            xs,
            ys,
            np.broadcast_to(radius, n),
            np.broadcast_to(petals, n),
            g.uniform(0, 6.28, n),
            np.full(n, 0.42),
            colors,
            np.broadcast_to(core, (n, 3)),
            np.broadcast_to(radius, n) * 0.28,
        ],
        np.float32,
    )
    im = np.ascontiguousarray(im, np.float32)
    L.petals(P(im), N, P(q), n)
    return im
