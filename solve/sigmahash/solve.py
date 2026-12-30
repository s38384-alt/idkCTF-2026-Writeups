#!/usr/bin/env python3
"""Verify the recovered SigmaHash parts and decrypt the supplied ciphertext."""

import hashlib
import sys
from Crypto.Cipher import AES

PARTS = ("fndziut3", "bdtn90ga", "8vniyvah", "askatrg3")
MASK = 0xFFFFFFFF
MOD = 0x100000000


def xor32(x, y):
    return (x ^ y) & MASK


def rotl32(x, factor):
    shift = MOD // factor
    return ((x % shift) * factor + x // shift) & MASK


def mul32(x, y):
    a = x % 65536
    b = x // 65536
    c = y % 65536
    d = y // 65536
    return (a * c + (((b * c + a * d) % 65536) * 65536)) % MOD


def encode_ascii(text):
    return "".join(str(ord(char)) for char in text)


def decode_decimal_ascii(encoded):
    result = []
    index = 0
    while index < len(encoded):
        width = 3 if encoded[index] == "1" else 2
        if index + width > len(encoded):
            raise ValueError("incomplete decimal code")
        value = int(encoded[index:index + width])
        index += width
        if not 32 <= value <= 126:
            raise ValueError("invalid ASCII code")
        result.append(value)
    return result


def sigmahash(text):
    data = decode_decimal_ascii(encode_ascii(text))
    a = 608135816
    b = 2654435769
    for byte in data:
        a = mul32(xor32(a, byte), 2246822507)
        b = mul32(rotl32(xor32(b, a), 2048), 3266489909)
    a = xor32(a, len(data))
    for round_number in range(25):
        a = (mul32(xor32(a, b), 2246822507) + round_number) % MOD
        b = (mul32(rotl32(xor32(b, a), 8192), 3266489909) + 2654435769) % MOD
    high = xor32(a, rotl32(b, 131072))
    value = high * 65536 + (b % 65536)
    return f"{value:012x}"


def main(argv):
    if len(argv) != 6:
        print(
            "usage: python solve.py HASH1 HASH2 HASH3 HASH4 CIPHERTEXT_HEX",
            file=sys.stderr,
        )
        return 2

    targets = [value.lower() for value in argv[1:5]]
    try:
        ciphertext = bytes.fromhex(argv[5])
    except ValueError:
        print("ciphertext must be hexadecimal", file=sys.stderr)
        return 2
    if not ciphertext or len(ciphertext) % 16:
        print("ciphertext must be a nonzero multiple of 16 bytes", file=sys.stderr)
        return 2

    for index, (part, expected) in enumerate(zip(PARTS, targets), 1):
        actual = sigmahash(part)
        if actual != expected:
            print(f"hash {index}: {actual} != {expected}", file=sys.stderr)
            return 1
        print(f"hash {index}: {actual} OK", file=sys.stderr)

    key = "".join(PARTS).encode("ascii")
    plaintext = AES.new(key, AES.MODE_ECB).decrypt(ciphertext)
    if AES.new(key, AES.MODE_ECB).encrypt(plaintext) != ciphertext:
        print("round trip: failed", file=sys.stderr)
        return 1

    try:
        flag = plaintext.decode("ascii")
    except UnicodeDecodeError:
        print("plaintext is not ASCII", file=sys.stderr)
        return 1
    if not flag.startswith("idk{") or not flag.endswith("}"):
        print("plaintext does not have the expected flag format", file=sys.stderr)
        return 1

    print(f"plaintext length: {len(plaintext)} bytes", file=sys.stderr)
    print(f"plaintext sha256: {hashlib.sha256(plaintext).hexdigest()}", file=sys.stderr)
    print("round trip: verified", file=sys.stderr)
    print(flag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
