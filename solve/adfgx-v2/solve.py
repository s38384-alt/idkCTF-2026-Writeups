#!/usr/bin/env python3
"""ADFGX_V2 verification solver.

Usage: python3 solve.py ciphertext.txt
Flag goes to stdout; diagnostics go to stderr.
"""
import hashlib
import re
import sys
from pathlib import Path

COORDS = "ADFGVX"
KEY_LEN = 23
ORDER = [0, 13, 4, 16, 22, 11, 14, 3, 12, 6, 15, 7, 5, 8, 19, 21, 2, 18, 1, 20, 9, 10, 17]
SQUARE_ROWS = ["IDONTK", "WHCALP", "BEUSFG", "JMQRVX", "YZ9876", "543210"]
SQUARE = {
    row_char + col_char: SQUARE_ROWS[r][c]
    for r, row_char in enumerate(COORDS)
    for c, col_char in enumerate(COORDS)
}


def detranspose(stream: str) -> str:
    base, rem = divmod(len(stream), KEY_LEN)
    lengths = [base + 1 if j < rem else base for j in range(KEY_LEN)]
    cols = {}
    pos = 0
    for read_pos, orig_col in enumerate(ORDER):
        width = lengths[orig_col]
        cols[orig_col] = stream[pos:pos + width]
        pos += width
    return "".join(
        cols[col][row]
        for row in range(max(lengths))
        for col in range(KEY_LEN)
        if row < len(cols[col])
    )


def decode_pairs(stream: str) -> str:
    return "".join(SQUARE[stream[i:i + 2]] for i in range(0, len(stream), 2))


def restore_formatting(raw: str, decoded: str) -> str:
    chars = iter(decoded)
    out = []
    seen_letters = 0
    for ch in raw:
        if ch.upper() in COORDS:
            if seen_letters % 2 == 0:
                out.append(next(chars))
            seen_letters += 1
        else:
            out.append(ch)
    return "".join(out)


def main(argv: list[str]) -> int:
    path = Path(argv[1] if len(argv) > 1 else "ciphertext.txt")
    raw = path.read_text()
    stream = "".join(ch.upper() for ch in raw if ch.upper() in COORDS)
    decoded = decode_pairs(detranspose(stream))
    formatted = restore_formatting(raw, decoded)
    match = re.search(r"IDK\{[^}]+\}", formatted)
    if not match:
        print("no flag token found", file=sys.stderr)
        return 1
    print(
        f"stream={len(stream)} decoded={len(decoded)} "
        f"decoded_sha256={hashlib.sha256(decoded.encode()).hexdigest()} "
        f"formatted={len(formatted)} "
        f"formatted_sha256={hashlib.sha256(formatted.encode()).hexdigest()}",
        file=sys.stderr,
    )
    print(formatted.rsplit("FLAG IS ", 1)[-1].strip().lower())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
