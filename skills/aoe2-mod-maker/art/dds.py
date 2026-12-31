"""Writes the game's .dds pictures: save_bc1 for ground (no see-through parts), save_bc3 for icons and panels. Sizes must divide by four."""

import ctypes, struct, numpy as np
from core import lib

L = lib('tex')
P = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def _hdr(w, h, mips, four, size):
    return (
        b'DDS '
        + struct.pack('<7I', 124, 0xA1007 if mips > 1 else 0x81007, h, w, size, 0, mips)
        + b'\0' * 44
        + struct.pack('<2I4s5I', 32, 4, four, 0, 0, 0, 0, 0)
        + struct.pack('<5I', 0x401008 if mips > 1 else 0x1000, 0, 0, 0, 0)
    )


def half(a):
    h, w = a.shape[:2]
    return a.reshape(h // 2, 2, w // 2, 2, *a.shape[2:]).mean((1, 3))


def save_bc1(path, im, mips=3):
    im = np.ascontiguousarray(im, np.float32)
    h, w = im.shape[:2]
    out = []
    a = im
    for i in range(mips):
        hh, ww = a.shape[:2]
        b = np.zeros(hh * ww // 2, np.uint8)
        a = np.ascontiguousarray(a, np.float32)
        L.bc1(P(a), ww, hh, P(b))
        out.append(b.tobytes())
        a = half(a) if i < mips - 1 else a
    open(path, 'wb').write(_hdr(w, h, mips, b'DXT1', w * h // 2) + b''.join(out))


def save_bc3(path, rgb, al, mips=1):
    a = np.ascontiguousarray(rgb, np.float32)
    b = np.ascontiguousarray(al, np.float32)
    h, w = a.shape[:2]
    out = []
    for i in range(mips):
        hh, ww = a.shape[:2]
        o = np.zeros(hh * ww, np.uint8)
        a = np.ascontiguousarray(a, np.float32)
        b = np.ascontiguousarray(b, np.float32)
        L.bc3(P(a), P(b), ww, hh, P(o))
        out.append(o.tobytes())
        a, b = (half(a), half(b)) if i < mips - 1 else (a, b)
    open(path, 'wb').write(_hdr(w, h, mips, b'DXT5', w * h) + b''.join(out))
