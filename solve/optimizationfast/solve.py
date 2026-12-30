#!/usr/bin/env python3
"""optimizationfast solver: invert the per-slot NFSR (affine in the last
state bit, so steps invert uniquely), undo the Margolus-neighborhood CA
(output-sum rule), and repack. Order: unpack -> CA^-1 -> pack -> NFSR^-1.

Usage: python3 solve.py [output.txt]   (reads stdin if no file argument)
       python3 solve.py --forward input.bin  (forward simulation, hex out)
Flag is written to stdout as raw bytes; progress goes to stderr.
"""
import sys

import numpy as np
from numba import njit



@njit
def sbit(P, j):
    """State bit s[j] = bit (63-j) of packed state P."""
    return (P >> np.uint64(63 - j)) & np.uint64(1)


@njit
def F1400(P):
    """Feedback bit f(state); state bit j = bit (63-j) of P."""
    s6 = sbit(P, 6)
    r8 = (sbit(P, 9) & s6) ^ (sbit(P, 61) | s6)
    r9 = sbit(P, 8) ^ s6
    E1 = ((sbit(P, 55) | sbit(P, 35) | sbit(P, 23)) | (sbit(P, 3) & sbit(P, 47))) ^ (sbit(P, 12) & sbit(P, 25))
    d8 = sbit(P, 8) & s6
    eax = r9 ^ r8
    eax |= E1 & d8
    eax ^= sbit(P, 36)
    eax &= (sbit(P, 45) ^ r8) & sbit(P, 51)
    eax ^= ((s6 | sbit(P, 50)) | (sbit(P, 10) ^ sbit(P, 0))) ^ sbit(P, 45)
    E2 = E1 ^ sbit(P, 45)
    ecx = (sbit(P, 16) | sbit(P, 31)) | (sbit(P, 0) ^ sbit(P, 32))
    ecx ^= r9
    ecx |= d8 & r8
    ecx ^= sbit(P, 36)
    ecx &= E2
    ecx ^= sbit(P, 36)
    eax &= ecx
    eax ^= sbit(P, 63) ^ sbit(P, 62) ^ sbit(P, 60)
    return eax & np.uint64(1)


@njit
def nfwd(P):
    return (P >> np.uint64(1)) | (F1400(P) << np.uint64(63))


@njit
def ninv(Q):
    cand = (Q << np.uint64(1)) & ~np.uint64(1)  # s'[63] unknown yet, others known
    old63 = ((Q >> np.uint64(63)) & np.uint64(1)) ^ F1400(cand)
    return cand | old63


@njit
def run_nfsr(buf, seq_idx, n, inv):
    seq = np.empty(8, np.uint8)
    for i in range(8):
        seq[i] = buf[seq_idx[i]]
    v = np.uint64(0)
    for i in range(8):
        v |= np.uint64(seq[i]) << np.uint64(8 * i)
    for _ in range(n):
        v = ninv(v) if inv else nfwd(v)
    for i in range(8):
        buf[seq_idx[i]] = np.uint8((v >> np.uint64(8 * i)) & np.uint64(0xFF))


def N1_for(c):
    t = ((2 * c) ^ c) ^ 0x51
    return ((t * 0xFA6E) ^ 0x7B8) & 0xFFFFFFFF


CA_STEPS = 0x15100  # 86272


@njit
def ca_step(A, p, inv):
    q = (p + 7) & 7
    for k in range(32):
        r8c = (p + 1 + 2 * k) & 63
        base = 9 * p + 16 * k
        cells = np.empty((4, 4), np.int64)
        cells[0, 0] = base; cells[0, 1] = base + 1
        cells[0, 2] = 8 * r8c + p; cells[0, 3] = 8 * r8c + p + 1
        cells[1, 0] = base + 2; cells[1, 1] = base + 3
        cells[1, 2] = 8 * r8c + p + 2; cells[1, 3] = 8 * r8c + p + 3
        cells[2, 0] = base + 4; cells[2, 1] = base + 5
        cells[2, 2] = 8 * r8c + p + 4; cells[2, 3] = 8 * r8c + p + 5
        cells[3, 0] = q + 8 * p + 16 * k; cells[3, 1] = base + 6
        cells[3, 2] = 8 * r8c + p + 6; cells[3, 3] = 8 * r8c + q
        for b in range(4):
            a = cells[b, 0]; b1 = cells[b, 1]; c1 = cells[b, 2]; d = cells[b, 3]
            t = A[a] + A[b1] + A[c1] + A[d]
            if inv:
                if t == 2:
                    continue
                A[a] ^= 1; A[b1] ^= 1; A[c1] ^= 1; A[d] ^= 1
                if t == 1:  # was t==3 forward: complement + diagonal swap
                    if b == 3:
                        pr0, pr1 = a, c1
                        pr2, pr3 = b1, d
                    else:
                        pr0, pr1 = a, d
                        pr2, pr3 = b1, c1
                    tmp = A[pr0]; A[pr0] = A[pr1]; A[pr1] = tmp
                    tmp = A[pr2]; A[pr2] = A[pr3]; A[pr3] = tmp
            else:
                if t == 2:
                    continue
                A[a] ^= 1; A[b1] ^= 1; A[c1] ^= 1; A[d] ^= 1
                if t == 3:
                    if b == 3:
                        pr0, pr1 = a, c1
                        pr2, pr3 = b1, d
                    else:
                        pr0, pr1 = a, d
                        pr2, pr3 = b1, c1
                    tmp = A[pr0]; A[pr0] = A[pr1]; A[pr1] = tmp
                    tmp = A[pr2]; A[pr2] = A[pr3]; A[pr3] = tmp


def fgets_eff(data):
    buf = bytearray(64)
    for i, b in enumerate(data[:64]):
        buf[i] = b
        if b == 0x0A:
            break
    return np.frombuffer(bytes(buf), dtype=np.uint8).copy()


def forward(data):
    buf = np.array(fgets_eff(data), dtype=np.uint8)
    for c in range(7):
        seq = np.array([8 * c + 3 + i for i in range(8)], dtype=np.int64)
        run_nfsr(buf, seq, N1_for(c), False)
    seq = np.array([0, 1, 2, 59, 60, 61, 62, 63], dtype=np.int64)
    run_nfsr(buf, seq, 0x561268, False)
    A = np.empty(512, np.uint8)
    for i in range(64):
        for lane in range(8):
            A[8 * i + lane] = (int(buf[i]) >> (7 - lane)) & 1
    for step in range(CA_STEPS):
        ca_step(A, step & 1, False)
    out = bytearray(64)
    for i in range(64):
        v = 0
        for lane in range(8):
            v |= int(A[8 * i + lane]) << (7 - lane)
        out[i] = v
    return bytes(out)


def invert(buf_bytes):
    buf = np.array(list(buf_bytes), dtype=np.uint8)
    A = np.empty(512, np.uint8)
    for i in range(64):
        for lane in range(8):
            A[8 * i + lane] = (int(buf[i]) >> (7 - lane)) & 1
    print("undoing CA sweeps ...", file=sys.stderr)
    for step in range(CA_STEPS - 1, -1, -1):
        ca_step(A, step & 1, True)
    for i in range(64):
        v = 0
        for lane in range(8):
            v |= int(A[8 * i + lane]) << (7 - lane)
        buf[i] = v
    print("CA undone", file=sys.stderr)
    seq = np.array([0, 1, 2, 59, 60, 61, 62, 63], dtype=np.int64)
    run_nfsr(buf, seq, 0x561268, True)
    for c in range(6, -1, -1):
        seq = np.array([8 * c + 3 + i for i in range(8)], dtype=np.int64)
        run_nfsr(buf, seq, N1_for(c), True)
        print(f"chunk {c} undone", file=sys.stderr)
    return bytes(int(b) for b in buf)


def main():
    args = [a for a in sys.argv[1:]]
    forward_mode = "--forward" in args
    args = [a for a in args if a != "--forward"]
    if args:
        data = open(args[0], "rb").read()
    else:
        data = sys.stdin.buffer.read()
    if forward_mode:
        print(forward(data).hex())
    else:
        hex_text = "".join(data.decode().split())
        sys.stdout.buffer.write(invert(bytes.fromhex(hex_text)))


if __name__ == "__main__":
    main()
