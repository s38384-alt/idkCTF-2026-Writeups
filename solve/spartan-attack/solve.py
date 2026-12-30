#!/usr/bin/env python3
"""Spartan_Attack solver: Spartan scytale (transposition) brute force.

Usage: python3 solve.py ciphertext.txt
  stdout: flag only
  stderr: diagnostics
"""
import hashlib
import re
import sys
from pathlib import Path

COMMON = [
    "the", "and", "ing", "ion", "ent", "for", "tha", "nth", "int",
    "ere", "tio", "ter", "est", "ers", "ati", "hat", "all", "ver",
    "his", "oft", "ith", "fth", "sth", "oth", "res", "ont",
]


def scytale_decrypt(ct: str, key: int) -> str:
    """Inverse scytale: fill column-by-column, read row-by-row."""
    n = len(ct)
    rows = (n + key - 1) // key
    grid = [[""] * key for _ in range(rows)]
    idx = 0
    for col in range(key):
        for row in range(rows):
            if idx < n:
                grid[row][col] = ct[idx]
                idx += 1
    return "".join("".join(r) for r in grid)


def score(text: str) -> int:
    low = text.lower()
    return sum(low.count(w) * len(w) for w in COMMON)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 solve.py ciphertext.txt", file=sys.stderr)
        return 2

    ct = Path(sys.argv[1]).read_text().strip()
    print(f"ciphertext length: {len(ct)}", file=sys.stderr)

    best_key, best_pt, best_score = None, "", -1
    for key in range(2, 129):
        pt = scytale_decrypt(ct, key)
        s = score(pt)
        if s > best_score:
            best_key, best_pt, best_score = key, pt, s

    print(f"best key: {best_key} (score {best_score})", file=sys.stderr)
    print(f"decoded length: {len(best_pt)}", file=sys.stderr)
    print(
        "decoded sha256: "
        + hashlib.sha256(best_pt.encode()).hexdigest(),
        file=sys.stderr,
    )
    print(f"decoded preview: {best_pt[:80]}...", file=sys.stderr)

    m = re.search(r"[A-Za-z][A-Za-z0-9_]*\{[^}]+\}", best_pt)
    if not m:
        print("flag pattern not found in decoded text", file=sys.stderr)
        return 1

    print(m.group(0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
