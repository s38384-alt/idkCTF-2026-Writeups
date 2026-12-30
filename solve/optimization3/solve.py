#!/usr/bin/env python3
"""optimization3 solver: invert the per-chunk iterated map G (bit-by-bit
Hensel lifting in Z/2^64) and undo pass1, chunks 7 -> 0.

Usage: python3 solve.py [output.txt]   (reads stdin if no file argument)
Flag bytes are written to stdout; progress goes to stderr.
The heavy loop is numba-compiled (43.7M inverse steps); expect ~30-60 s.
"""
import sys

import numpy as np
from numba import njit


@njit(cache=True)
def F(x):
    x2 = x * x
    x3 = x2 * x
    x4 = x2 * x2
    hi = np.uint64(0x51B) + np.uint64(0xCBF01) * x + np.uint64(0x135754) * x2 \
        + np.uint64(0x12D57BA) * x3 + np.uint64(0xDCF20) * x4
    hi = hi * x4
    lo = np.uint64(0x13) + np.uint64(0x138D) * x + np.uint64(511) * x2 \
        + np.uint64(0x20B5) * x3
    return hi + lo


@njit(cache=True)
def G(x):
    x2 = x * x
    x4 = x2 * x2
    x6 = x4 * x2
    x13 = x4 * x4 * x4 * x
    s = ((x6 & np.uint64(0xA9C0)) + (x2 | np.uint64(0xA8F4B)) + F(x)) \
        ^ np.uint64(0x1BF0)
    t = (x13 << np.uint64(3)) ^ (np.uint64(0x5B) << np.uint64(8))
    return s + t


@njit(cache=True)
def invG(z):
    x = np.uint64(0)
    for k in range(64):
        g = G(x)  # bit k of x is still 0; flipping it flips bit k of G(x)
        if ((g >> np.uint64(k)) & np.uint64(1)) != ((z >> np.uint64(k)) & np.uint64(1)):
            x |= np.uint64(1) << np.uint64(k)
    return x


@njit(cache=True)
def undo_Gn(v, n):
    for _ in range(n):
        v = invG(v)
    return v


def pass1_inv(y):
    """Inverse of the in-place pass1 (recover x[63] down to x[0])."""
    x = [0] * 64
    pref, acc = [], 0
    for j in range(64):
        pref.append(acc)
        acc ^= y[j]
    suffix = 0
    for j in range(63, -1, -1):
        t = pref[j] ^ suffix
        dl = ((t << 1) | (t >> 7)) & 0xFF
        x[j] = (y[j] - dl) & 0xFF
        suffix ^= x[j]
    return bytearray(x)


def iters_for(c):
    b = ((c * 4) | c) & 0xFFFFFFFF
    return ((b * 0x4EEC6) & 0xFFFFFFFF) ^ 0x95CAA


def main():
    if len(sys.argv) > 1:
        data = open(sys.argv[1], "rb").read()
    else:
        data = sys.stdin.buffer.read()
    buf = bytearray(bytes.fromhex("".join(data.decode().split())))
    assert len(buf) == 64
    for chunk in range(7, -1, -1):
        v = int.from_bytes(buf[chunk * 8:chunk * 8 + 8], "little")
        v = int(undo_Gn(np.uint64(v), iters_for(chunk)))
        buf[chunk * 8:chunk * 8 + 8] = v.to_bytes(8, "little")
        buf = pass1_inv(buf)
        print(f"chunk {chunk} undone", file=sys.stderr)
    sys.stdout.buffer.write(bytes(buf))


if __name__ == "__main__":
    main()
