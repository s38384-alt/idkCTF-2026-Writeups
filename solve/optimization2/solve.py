#!/usr/bin/env python3
"""
Solver for `optimization2` — reproduces the binary's flag output for
arbitrary inputs.

Usage:
    python3 solve.py < input.bin        # faithful to the binary (fgets)
    python3 solve.py --raw < input.bin  # transform first 64 raw bytes, no fgets truncation
    python3 solve.py input.bin          # read input from a file argument

The binary's transform (function at 0x12f0) works on a single 64-byte
buffer, in 8 chunks of 8 bytes.  Per chunk c (with counters r9d, r10d
starting at 0 and incremented by 0x71edd / 0x38de82 after each chunk):

  1. pass1(buf)                      -- helper at 0x12a0, in-place, sequential
  2. chunk = LE64(buf[8c:8c+8]); apply LCG  x -> x*0xc5 + 0xa9 (mod 2^64)
     exactly esi = (r9d ^ 0x30f9) & 0xfffff times; store back
  3. pass1(buf)                      -- same helper again
  4. state[j] = (chunk >> (63-j)) & 1 for j=0..63   (state-build, 0x13a0)
  5. recursion (0x13f0): repeat r13d = (r10d ^ 0x5bd1) & 0xfffff times:
         cl = st[13]^st[21]^st[34]^st[35]^st[43]^st[45]^st[51]^st[63]
         memmove(state+1, state, 63);  state[0] = cl
  6. chunk = sum(state[j] << (63-j))   (accumulate, 0x1460, starting from 0)
     store LE back into buf[8c:8c+8]   -- this mutated buffer feeds the
     next chunk's pass1 calls.

Finally each buf byte is printed as %02x (128 hex chars).

INPUT READING (the subtle part): the binary's main (0x1169) zeroes a
64-byte buffer and reads it with fgets(buf, 65, stdin).  So the effective
input is: bytes up to and including the first '\\n' (at most 64 bytes),
zero-padded to 64.  A 0x0a byte inside otherwise-random input therefore
truncates the input.  This solver replicates that by default; use --raw
to transform exactly the first 64 bytes instead.
"""
import sys

MASK64 = (1 << 64) - 1
MASK32 = (1 << 32) - 1
TAPS = (13, 21, 34, 35, 43, 45, 51, 63)
# Packed state: state[j] is bit (63-j).  Feedback tap mask in packed form.
TAPMASK = sum(1 << (63 - p) for p in TAPS)


# ---------------------------------------------------------------- pass1 (0x12a0)
def pass1(buf: bytearray) -> None:
    """In-place.  For each j: dl = XOR of buf[k] for k != j (reading the
    partially-updated buffer), dl = rol8(dl, 1), buf[j] += dl (mod 256)."""
    for j in range(64):
        dl = 0
        for k in range(64):
            if k != j:
                dl ^= buf[k]
        dl = ((dl << 1) | (dl >> 7)) & 0xFF
        buf[j] = (buf[j] + dl) & 0xFF


# ---------------------------------------------------------------- LCG (0x1360)
# Affine maps x -> A*x + C (mod 2^64); precompute base^(2^k) for fast apply.
def _affine_compose(a2, c2, a1, c1):
    """(a2,c2) after (a1,c1)."""
    return (a2 * a1) & MASK64, (a2 * c1 + c2) & MASK64


_LCG_POWERS = []
_a, _c = 0xC5, 0xA9
for _ in range(20):
    _LCG_POWERS.append((_a, _c))
    _a, _c = _affine_compose(_a, _c, _a, _c)


def lcg(x: int, n: int) -> int:
    k = 0
    while n:
        if n & 1:
            a, c = _LCG_POWERS[k]
            x = (a * x + c) & MASK64
        n >>= 1
        k += 1
    return x


# ---------------------------------------------------------------- recursion (0x13f0)
# Packed form: step(x) = (x >> 1) | (parity(x & TAPMASK) << 63).
# This is GF(2)-linear, so represent maps by basis images and exponentiate.
def _gf2_apply(img, x):
    r = 0
    while x:
        lsb = x & -x
        r ^= img[lsb.bit_length() - 1]
        x ^= lsb
    return r


def _gf2_compose(outer, inner):
    return [_gf2_apply(outer, y) for y in inner]


_step = []
for _i in range(64):
    _y = (1 << (_i - 1)) if _i > 0 else 0
    if (TAPMASK >> _i) & 1:
        _y |= 1 << 63
    _step.append(_y)

_LFSR_POWERS = [_step]
for _ in range(19):
    _LFSR_POWERS.append(_gf2_compose(_LFSR_POWERS[-1], _LFSR_POWERS[-1]))


def lfsr(x: int, n: int) -> int:
    k = 0
    while n:
        if n & 1:
            x = _gf2_apply(_LFSR_POWERS[k], x)
        n >>= 1
        k += 1
    return x


# ---------------------------------------------------------------- transform (0x12f0)
def transform64(data64: bytes) -> bytes:
    """Exact 0x12f0 transform of a 64-byte buffer (no fgets semantics)."""
    assert len(data64) == 64
    buf = bytearray(data64)
    r9d = 0
    r10d = 0
    for chunk in range(8):
        off = 8 * chunk
        pass1(buf)
        v = int.from_bytes(buf[off:off + 8], 'little')
        v = lcg(v, (r9d ^ 0x30F9) & 0xFFFFF)
        buf[off:off + 8] = v.to_bytes(8, 'little')
        pass1(buf)
        v = int.from_bytes(buf[off:off + 8], 'little')
        # state-build packs chunk bits MSB-first, i.e. packed state == v;
        # recursion shifts it; accumulate re-packs it.  Net: v' = lfsr(v, r13d).
        v = lfsr(v, (r10d ^ 0x5BD1) & 0xFFFFF)
        buf[off:off + 8] = v.to_bytes(8, 'little')
        r9d = (r9d + 0x71EDD) & MASK32
        r10d = (r10d + 0x38DE82) & MASK32
    return bytes(buf)


def effective_input(data: bytes) -> bytes:
    """Replicate main's zeroed buffer + fgets(buf, 65, stdin)."""
    data = data[:64]
    nl = data.find(b'\n')
    if nl != -1:
        data = data[:nl + 1]
    return data.ljust(64, b'\x00')


# ---------------------------------------------------------------- inverses
def pass1_inv(y) -> bytearray:
    """Inverse of pass1.  Forward, y[j] = x[j] + rol1(prefix_y[j] ^ suffix_x[j])
    where prefix_y[j] = XOR_{k<j} y[k] and suffix_x[j] = XOR_{k>j} x[k].
    Recovering x from j=63 down to 0 makes the suffix known step by step."""
    y = list(y)
    x = [0] * 64
    pref = []
    acc = 0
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


def _lcg_affine(n: int):
    """(A, C) of the n-fold LCG map x -> A*x + C (mod 2^64)."""
    A, C = 1, 0
    k = 0
    while n:
        if n & 1:
            a2, c2 = _LCG_POWERS[k]
            A, C = (a2 * A) & MASK64, (a2 * C + c2) & MASK64
        n >>= 1
        k += 1
    return A, C


def lcg_inv(y: int, n: int) -> int:
    A, C = _lcg_affine(n)
    return (pow(A, -1, 1 << 64) * ((y - C) & MASK64)) & MASK64


def _lfsr_step_inv(y: int) -> int:
    """Inverse LFSR step: x_i = y_{i-1} for i>=1, and
    x_0 = y_63 ^ parity(x_high & TAPMASK_high)  (tap 63 includes bit 0)."""
    x_high = (y << 1) & MASK64 & ~1
    x0 = ((y >> 63) & 1) ^ (bin(x_high & TAPMASK & ~1).count('1') & 1)
    return x_high | x0


_LFSR_INV_POWERS = [[_lfsr_step_inv(1 << i) for i in range(64)]]
for _ in range(19):
    _LFSR_INV_POWERS.append(
        _gf2_compose(_LFSR_INV_POWERS[-1], _LFSR_INV_POWERS[-1]))


def lfsr_inv(y: int, n: int) -> int:
    k = 0
    while n:
        if n & 1:
            y = _gf2_apply(_LFSR_INV_POWERS[k], y)
        n >>= 1
        k += 1
    return y


def invert64(final_buf: bytes) -> bytes:
    """Inverse of transform64: undo chunks 7..0 (LFSR^-1, pass1^-1,
    LCG^-1, pass1^-1 per chunk) to recover the original 64-byte flag."""
    assert len(final_buf) == 64
    buf = bytearray(final_buf)
    for chunk in range(7, -1, -1):
        r9d = (chunk * 0x71EDD) & MASK32
        r10d = (chunk * 0x38DE82) & MASK32
        esi = (r9d ^ 0x30F9) & 0xFFFFF
        r13d = (r10d ^ 0x5BD1) & 0xFFFFF
        off = 8 * chunk
        v = int.from_bytes(buf[off:off + 8], 'little')
        buf[off:off + 8] = lfsr_inv(v, r13d).to_bytes(8, 'little')
        buf = pass1_inv(buf)
        v = int.from_bytes(buf[off:off + 8], 'little')
        buf[off:off + 8] = lcg_inv(v, esi).to_bytes(8, 'little')
        buf = pass1_inv(buf)
    return bytes(buf)


def flag(data: bytes, raw: bool = False) -> str:
    if raw:
        eff = data[:64].ljust(64, b'\x00')
    else:
        eff = effective_input(data)
    return transform64(eff).hex()


def main(argv):
    # Default: invert a handout output (128 hex chars) -> raw flag on stdout.
    # With --forward: transform input bytes (fgets semantics unless --raw)
    # and print the resulting hex, as the binary does.
    forward = False
    raw = False
    args = []
    for a in argv[1:]:
        if a == '--forward':
            forward = True
        elif a == '--raw':
            raw = True
        elif a == '--invert':
            pass  # default mode, accepted for explicitness
        else:
            args.append(a)
    if args:
        with open(args[0], 'rb') as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()
    if forward:
        print(flag(data, raw=raw))
    else:
        hex_text = ''.join(data.decode().split())
        sys.stdout.buffer.write(invert64(bytes.fromhex(hex_text)))


if __name__ == '__main__':
    main(sys.argv)
