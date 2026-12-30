#!/usr/bin/env python3
"""Solver for JPEG Quantization Seance.

Usage: python3 solve.py path/to/portrait.jpg
Flag goes to stdout; diagnostics go to stderr.
"""
import sys


def dqt_bodies(data):
    """Yield the payload of every DQT (0xFFDB) segment in file order."""
    i = 0
    while i + 3 < len(data):
        if data[i] == 0xFF and data[i + 1] == 0xDB:
            seglen = int.from_bytes(data[i + 2:i + 4], "big")
            yield data[i + 4:i + 2 + seglen]
            i += 2 + seglen
        else:
            i += 1


def main():
    if len(sys.argv) != 2:
        print("usage: solve.py portrait.jpg", file=sys.stderr)
        sys.exit(1)
    data = open(sys.argv[1], "rb").read()
    fills = []
    for body in dqt_bodies(data):
        values = body[1:65]  # skip the Pq/Tq byte, take 64 entries
        if len(set(values)) != 1:
            print("warning: non-uniform table", file=sys.stderr)
        fills.append(values[0])
    print(f"{len(fills)} DQT fill bytes", file=sys.stderr)
    # Each fill byte XORed with the previous one; the first byte is kept as-is.
    out = [fills[0]] + [fills[i] ^ fills[i - 1] for i in range(1, len(fills))]
    text = bytes(out).decode("ascii", errors="replace")
    print(text)


if __name__ == "__main__":
    main()
