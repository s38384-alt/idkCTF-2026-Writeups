#!/usr/bin/env python3
"""Solve Mystical Magic Number (idkCTF 2026, Crypto, 100 pts).

secret.txt is the plaintext encoded as a big-endian base-67 number whose
digit alphabet is glevwix.txt (a character's position in the file is its
value). Decoding recovers a readable message ending in the flag.

Usage: python3 solve/mystical-magic-number/solve.py <secret.txt> <glevwix.txt>
Prints the flag to stdout; the full decoded message goes to stderr.
"""
import sys


def decode(secret: str, alphabet: str) -> str:
    base = len(alphabet)
    value = {ch: i for i, ch in enumerate(alphabet)}
    n = 0
    for ch in secret:
        n = n * base + value[ch]
    return n.to_bytes((n.bit_length() + 7) // 8, "big").decode("utf-8")


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python3 solve/mystical-magic-number/solve.py <secret.txt> <glevwix.txt>", file=sys.stderr)
        return 1
    secret = open(sys.argv[1], encoding="utf-8").read().strip()
    alphabet = open(sys.argv[2], encoding="utf-8").read().strip()
    message = decode(secret, alphabet)
    print(message, file=sys.stderr)  # diagnostic: full decoded message
    print(message[message.rfind("idk{"):])  # stdout: flag only
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
