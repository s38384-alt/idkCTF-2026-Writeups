#!/usr/bin/env python3
"""optimization1 solver: scramble permutes the 8 bits inside every byte
(out7=in0, out6=in6, out5=in3, out4=in7, out3=in5, out2=in4, out1=in2,
out0=in1).  This applies the inverse permutation per output byte.

Usage: python3 solve.py [output.txt]   (reads stdin if no file argument)
Flag bytes are written to stdout; nothing else is printed.
"""
import sys

# in_bit <- out_bit (inverse of the forward permutation in scramble)
INV = {0: 7, 1: 0, 2: 1, 3: 5, 4: 2, 5: 3, 6: 6, 7: 4}


def unpermute(b):
    v = 0
    for in_bit, out_bit in INV.items():
        v |= ((b >> out_bit) & 1) << in_bit
    return v


def main():
    if len(sys.argv) > 1:
        data = open(sys.argv[1], "rb").read()
    else:
        data = sys.stdin.buffer.read()
    out = bytes.fromhex("".join(data.decode().split()))
    sys.stdout.buffer.write(bytes(unpermute(b) for b in out))


if __name__ == "__main__":
    main()
