"""Reads .sld files back, to check what make.py has written: python3 sld.py file.sld   lists what is inside and draws file.png
How the file is built is described by the openage project (github.com/SFTtech/openage, doc/media/sld-files.md). In short: "SLDX", then for every frame its size, the point it
stands on and up to five layers in blocks of 4 by 4 pixels: 1 picture, 2 shadow, 4 which pixels the mouse can hit, 8 damage, 16 player color.
The game crashes when the mouse is over a picture without layer 4, so make.py always writes it."""

import struct, sys
import numpy as np

LAYERS = (1, 2, 4, 8, 16)
NAME = {1: 'picture', 2: 'shadow', 4: 'clicks', 8: 'damage', 16: 'player'}


def bc1(b):
    """blocks of eight bytes -> 4 by 4 pixels with four colors each"""
    c = b[:, :4].copy().view('<u2').astype(int)
    q = b[:, 4:].copy().view('<u4')[:, 0]
    rgb = np.stack([(c >> 11) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31], -1)
    x, y = rgb[:, 0], rgb[:, 1]
    four = (c[:, 0] > c[:, 1])[:, None]
    pal = np.zeros((len(b), 4, 4), int)
    pal[:, 0, :3] = x
    pal[:, 1, :3] = y
    pal[:, 2, :3] = np.where(four, (2 * x + y) // 3, (x + y) // 2)
    pal[:, 3, :3] = np.where(four, (x + 2 * y) // 3, 0)
    pal[:, :3, 3] = 255
    pal[:, 3, 3] = np.where(four[:, 0], 255, 0)
    return pal[np.arange(len(b))[:, None], q[:, None] >> 2 * np.arange(16, dtype=np.uint32) & 3].reshape(-1, 4, 4, 4).astype(np.uint8)


def bc4(b):
    """blocks of eight bytes -> 4 by 4 values between 0 and 255"""
    x, y = b[:, 0].astype(int), b[:, 1].astype(int)
    q = np.zeros(len(b), np.uint64)
    for i in range(6):
        q |= b[:, 2 + i].astype(np.uint64) << np.uint64(8 * i)
    pal = np.zeros((len(b), 8), int)
    pal[:, 0] = x
    pal[:, 1] = y
    pal[:, 7] = 255
    e = x > y
    for i in range(1, 7):
        pal[:, i + 1] = np.where(e, ((7 - i) * x + i * y) // 7, pal[:, i + 1])
    for i in range(1, 5):
        pal[:, i + 1] = np.where(e, pal[:, i + 1], ((5 - i) * x + i * y) // 5)
    pal[:, 6] = np.where(e, pal[:, 6], 0)
    return (
        pal[np.arange(len(b))[:, None], (q[:, None] >> (np.uint64(3) * np.arange(16, dtype=np.uint64)) & np.uint64(7)).astype(int)]
        .reshape(-1, 4, 4)
        .astype(np.uint8)
    )


def load(path):
    """list of frames: dict(w, h, hx, hy, layers, picture, shadow, player, damage), hx and hy being the point on the ground"""
    d = open(path, 'rb').read()
    assert d[:4] == b'SLDX', 'not an .sld file'
    n = struct.unpack_from('<H', d, 6)[0]
    p = struct.unpack_from('<H', d, 10)[0]
    out = []
    last = {}
    for _ in range(n):
        w, h, hx, hy, mask, _z, _i = struct.unpack_from('<HHhhBBH', d, p)
        p += 12
        f = dict(w=w, h=h, hx=hx, hy=hy, layers=[NAME[k] for k in LAYERS if mask & k])
        box = None
        for k in LAYERS:
            if not mask & k:
                continue
            size = struct.unpack_from('<I', d, p)[0]
            q = p + 4
            p += size + 3 & ~3
            if k in (1, 2):
                b = struct.unpack_from('<4H', d, q)
                q += 8
                box = b if k == 1 else box
            else:
                b = box
            if k == 4:
                continue
            flag, _u, m = struct.unpack_from('<BBH', d, q)
            q += 4
            runs = np.frombuffer(d, np.uint8, 2 * m, q).reshape(-1, 2).astype(int)
            q += 2 * m
            blocks = np.frombuffer(d, np.uint8, 8 * runs[:, 1].sum(), q).reshape(-1, 8)
            gw, gh = (b[2] - b[0]) // 4, (b[3] - b[1]) // 4
            px = bc1(blocks) if k in (1, 8) else bc4(blocks)
            keep = flag & 128 and k in last and last[k].shape[0] == gw * gh
            g = last[k].copy() if keep else np.zeros((gw * gh,) + px.shape[1:], np.uint8)
            at = np.concatenate([np.arange(s, s + c) for s, c in zip(np.cumsum(runs.sum(1)) - runs[:, 1], runs[:, 1])] or [np.zeros(0, int)])
            g[at] = px
            last[k] = g
            g = g.reshape((gh, gw) + g.shape[1:])
            im = np.moveaxis(g, 2, 1).reshape((gh * 4, gw * 4) + g.shape[4:])
            full = np.zeros((h + 8, w + 8) + im.shape[2:], np.uint8)
            full[b[1] : b[1] + gh * 4, b[0] : b[0] + gw * 4] = im
            f[NAME[k]] = full[:h, :w]
        out.append(f)
    return out


def flat(f, ground=(104, 120, 78), color=(30, 72, 214)):
    """one frame the way the game shows it, on grass, for a blue player"""
    from core import comp

    z = np.zeros((f['h'], f['w']), np.uint8)
    return np.asarray(
        comp(f.get('picture', np.zeros((f['h'], f['w'], 4), np.uint8)), f.get('shadow', z), f.get('player', z), ground, color), np.uint8
    )


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from PIL import Image

    F = load(sys.argv[1])
    n = len(F)
    a = F[0]
    print(
        n,
        'frames',
        f"{a['w']} by {a['h']}, stands on {a['hx']},{a['hy']}, layers:",
        ', '.join(a['layers']),
        '= 16 sides of %d poses and one more' % ((n - 1) // 16) if n > 16 and n % 16 == 1 else '',
    )
    k = max(1, (n - 1) // 16) if n % 16 == 1 else n
    c = min(k, 16)
    r = [flat(f) for f in F[: c * 16]]
    r += [np.full_like(r[0], 60)] * (-len(r) % c)
    out = sys.argv[1].rsplit('.', 1)[0] + '.png'
    Image.fromarray(np.vstack([np.hstack(r[i : i + c]) for i in range(0, len(r), c)])).save(out)
    print(out)
