#!/usr/bin/env python3
"""Two-time-pad solver for vernamvernamvernam.

Usage:
    python3 solve.py ciphertext1.bin ciphertext2.bin ciphertext3.bin

The flag is printed to stdout only. All stage logs go to stderr.
With no arguments the default handout filenames are used.
"""

import hashlib
import sys
import zipfile
from pathlib import Path


TAIL_OFFSET = 424
P1_TAIL = (
    b"through a mathematical operation, such as modular addition "
    b"or exclusive OR (XOR)."
)
EXPECTED_P2_TAIL = (
    b"ibuting and storing large quantities of random keys "
    b"limits its practical use."
)


def log(*args):
    print(*args, file=sys.stderr)


def resolve(path_str):
    path = Path(path_str)
    candidates = [
        path,
        Path(__file__).resolve().parent / path,
        Path(__file__).resolve().parent / "ctf" / path.name,
        Path.cwd() / "ctf" / path.name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return path


def read_handouts(argv):
    if len(argv) == 0:
        argv = ["ciphertext1.bin", "ciphertext2.bin", "ciphertext3.bin"]
    if len(argv) == 1 and argv[0].endswith(".zip"):
        archive = resolve(argv[0])
        with zipfile.ZipFile(archive) as zf:
            names = sorted(
                name for name in zf.namelist() if name.endswith(".bin")
            )
            if len(names) != 3:
                raise SystemExit("expected 3 .bin files in the archive")
            return [zf.read(name) for name in names]
    if len(argv) != 3:
        raise SystemExit(
            "usage: python3 solve.py ciphertext1.bin ciphertext2.bin ciphertext3.bin"
        )
    return [resolve(arg).read_bytes() for arg in argv]


def main(argv):
    c1, c2, c3 = read_handouts(argv)
    log(
        "lengths: "
        f"ciphertext1={len(c1)} ciphertext2={len(c2)} ciphertext3={len(c3)}"
    )

    if TAIL_OFFSET + len(P1_TAIL) != len(c1):
        log("crib check failed: message 1 tail does not align with its length")
        return 1

    # Reusing one keystream means C1 ^ P1_tail exposes the keystream there.
    key_tail = bytes(
        c1[TAIL_OFFSET + i] ^ byte for i, byte in enumerate(P1_TAIL)
    )
    p2_tail = bytes(
        byte ^ key
        for byte, key in zip(c2[TAIL_OFFSET:], key_tail)
    )
    if p2_tail != EXPECTED_P2_TAIL:
        log("crib check failed: derived message 2 tail does not match")
        return 1
    log("crib check: derived message 2 tail matches expected English")

    p3_tail = bytes(
        byte ^ key
        for byte, key in zip(c3[TAIL_OFFSET:], key_tail)
    )
    if len(p3_tail) < 5 or p3_tail[3:4] != b"{" or not p3_tail.endswith(b"}"):
        log("crib check failed: derived message 3 tail shape is unexpected")
        return 1

    digest = hashlib.sha256(p3_tail).hexdigest()
    log(f"decoded: message3 tail length={len(p3_tail)} sha256={digest}")

    sys.stdout.write(p3_tail.decode("ascii") + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
