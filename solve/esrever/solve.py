#!/usr/bin/env python3
import hashlib
import sys
from pathlib import Path


def atbash(c):
    if "a" <= c <= "z":
        return chr(ord("a") + ord("z") - ord(c))
    if "A" <= c <= "Z":
        return chr(ord("A") + ord("Z") - ord(c))
    return c


def main():
    if len(sys.argv) != 2:
        print("usage: python3 solve.py <ciphertext.txt>", file=sys.stderr)
        return 2

    ciphertext = Path(sys.argv[1]).read_text(encoding="ascii").strip()
    flag = "".join(atbash(c) for c in ciphertext)

    if "".join(atbash(c) for c in flag) != ciphertext:
        print("round trip: failed", file=sys.stderr)
        return 1

    print(flag)
    print(f"decoded length: {len(flag)}", file=sys.stderr)
    print(f"sha256: {hashlib.sha256(flag.encode('ascii')).hexdigest()}", file=sys.stderr)
    print("round trip: ok", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
