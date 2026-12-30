#!/usr/bin/env python3
"""optimization0 solver: scramble does out[i] = in[i] ^ i, so invert by XORing
the decoded output bytes with their index again.

Usage: python3 solve.py [output.txt]   (reads stdin if no file argument)
Flag bytes are written to stdout; nothing else is printed.
"""
import sys


def main():
    if len(sys.argv) > 1:
        data = open(sys.argv[1], "rb").read()
    else:
        data = sys.stdin.buffer.read()
    out = bytes.fromhex("".join(data.decode().split()))
    flag = bytes(b ^ i for i, b in enumerate(out))
    sys.stdout.buffer.write(flag)


if __name__ == "__main__":
    main()
