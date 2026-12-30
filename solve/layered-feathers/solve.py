#!/usr/bin/env python3
"""Verify the layered decoding for the supplied handout."""

import base64
import sys
from pathlib import Path


def caesar(text, shift):
    """Shift ASCII letters while leaving every other character unchanged."""
    result = []
    for char in text:
        if "a" <= char <= "z":
            result.append(chr((ord(char) - ord("a") + shift) % 26 + ord("a")))
        elif "A" <= char <= "Z":
            result.append(chr((ord(char) - ord("A") + shift) % 26 + ord("A")))
        else:
            result.append(char)
    return "".join(result)


def rot47(text):
    """Apply the printable-ASCII ROT47 transform."""
    return "".join(
        chr(33 + (ord(char) - 33 + 47) % 94) if 33 <= ord(char) <= 126 else char
        for char in text
    )


def decode_handout(raw):
    decimal_text = base64.b64decode(raw, validate=True).decode("ascii")
    hex_pairs = "".join(chr(int(value)) for value in decimal_text.split())
    hex_text = "".join(hex_pairs.split())
    layer = bytes.fromhex(hex_text).decode("ascii")
    return rot47(caesar(layer, -3))


def encode_handout(flag):
    """Reproduce the handout to check that the decoding is consistent."""
    layer = caesar(rot47(flag), 3)
    hex_text = layer.encode("ascii").hex().upper()
    pairs = " ".join(hex_text[index:index + 2] for index in range(0, len(hex_text), 2))
    decimal_text = " ".join(str(ord(char)) for char in pairs)
    return base64.b64encode(decimal_text.encode("ascii")).decode("ascii")


def main():
    if len(sys.argv) != 2:
        print("usage: python3 solve.py <chall.txt>", file=sys.stderr)
        return 2

    raw = Path(sys.argv[1]).read_text(encoding="ascii").strip()
    flag = decode_handout(raw)
    if encode_handout(flag) != raw:
        print("verification failed: re-encoding did not match the handout", file=sys.stderr)
        return 1

    print(flag)
    print(f"decoded_length={len(flag)}", file=sys.stderr)
    print("roundtrip=ok", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
