#!/usr/bin/env python3
"""Decrypt the Laurel_Wreath handout.

Letters-only Caesar cipher: shift letters back by 3, preserving
case and leaving digits and punctuation unchanged.
The flag goes to stdout; diagnostics go to stderr.
"""

import sys


def shift(text, amount):
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + amount) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + amount) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


def main(argv):
    if len(argv) != 2:
        print(f"Usage: {argv[0]} <ciphertext.txt>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as handle:
            ciphertext = handle.read().strip()
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(shift(ciphertext, -3))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
