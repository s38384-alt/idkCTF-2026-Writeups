#!/usr/bin/env python3
"""Decode the PSYM1 block table in binary.bin.

Usage: python3 solve.py binary.bin
Flag goes to stdout; everything else goes to stderr.
"""
import struct
import sys


def ror8(x, n):
    n &= 7
    return ((x >> n) | (x << (8 - n))) & 0xFF if n else x


def main():
    if len(sys.argv) != 2:
        print("usage: solve.py binary.bin", file=sys.stderr)
        return 1
    data = open(sys.argv[1], "rb").read()
    if data[:5] != b"PSYM1":
        print("bad magic", file=sys.stderr)
        return 1
    body = data[5:]
    count = struct.unpack("<H", body[:2])[0]
    print(f"blocks={count} size={len(data)}", file=sys.stderr)

    records = []
    for k in range(count):
        r = body[6 + 8 * k: 14 + 8 * k]
        addr = struct.unpack("<H", r[:2])[0]
        hi, lo, key = r[4], r[5], r[6]
        if hi == 0:
            c = lo ^ key                 # xor block
        elif hi == 1:
            c = (key - lo) & 0xFF        # sub block (key - lo)
        elif hi == 2:
            c = ror8(key, lo)            # rotate-right block
        else:
            print(f"unknown type {hi} at {addr:#x}", file=sys.stderr)
            return 1
        records.append((addr, chr(c) if 32 <= c < 127 else "?"))

    # Symbol names are decoys; the address order gives the readable flag.
    flag = "".join(ch for _, ch in sorted(records))
    print(flag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
