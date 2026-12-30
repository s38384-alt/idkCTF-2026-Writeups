#!/usr/bin/env python3
"""Hill_Climbing solver: known-plaintext attack on 9x9 Hill cipher (mod 26).

Usage: python3 solve.py ciphertext.txt
stdout: flag only. stderr: diagnostics.
"""
import sys
import re

BLOCK = 9

# Known-plaintext cribs: block_index -> 9-letter plaintext (lowercase).
# From opening sentence and the "1929" sentence alignment.
CRIBS = {
    0: "thehillci",
    1: "pherisapo",
    2: "lygraphic",
    3: "substitut",
    4: "ioncipher",
    14: "wasintrod",
    15: "ucedinbyt",
    16: "heamerica",
    17: "nmathemat",
    18: "icianlest",
}


def log(*a):
    print(*a, file=sys.stderr)


def solve_mod_p(C, P, p):
    """Solve C*X = P (mod p) for X. C,P are m x n. Returns (X, rank, consistent)."""
    m = len(C)
    n = len(C[0])
    # Augmented matrix [C | P]
    A = [[C[i][j] % p for j in range(n)] + [P[i][j] % p for j in range(n)] for i in range(m)]
    pivot_cols = []
    row = 0
    for col in range(n):
        piv = None
        for i in range(row, m):
            if A[i][col] % p != 0:
                piv = i
                break
        if piv is None:
            continue
        A[row], A[piv] = A[piv], A[row]
        inv = pow(A[row][col] % p, -1, p)
        A[row] = [(x * inv) % p for x in A[row]]
        for i in range(m):
            if i != row and A[i][col] % p != 0:
                f = A[i][col] % p
                A[i] = [(A[i][j] - f * A[row][j]) % p for j in range(n + n)]
        pivot_cols.append(col)
        row += 1
        if row >= m:
            break
    # Consistency: zero C-row with non-zero P-row => inconsistent
    consistent = True
    for i in range(m):
        if all(A[i][j] % p == 0 for j in range(n)) and any(A[i][n + j] % p != 0 for j in range(n)):
            consistent = False
    rank = len(pivot_cols)
    X = [[0] * n for _ in range(n)]
    if consistent and rank == n:
        for r, col in enumerate(pivot_cols):
            X[col] = A[r][n:]
    return X, rank, consistent


def crt(a2, a13):
    for x in range(26):
        if x % 2 == a2 and x % 13 == a13:
            return x
    raise ValueError("no CRT solution")


def main():
    if len(sys.argv) < 2:
        log("usage: python3 solve.py ciphertext.txt")
        return 1
    path = sys.argv[1]
    try:
        text = open(path, encoding="utf-8", errors="strict").read()
    except Exception as e:
        log(f"cannot read {path}: {e}")
        return 1

    letters = [ord(c.lower()) - 97 for c in text if c.isalpha()]
    log(f"letters={len(letters)} blocks={len(letters)//BLOCK} remainder={len(letters)%BLOCK}")
    if len(letters) % BLOCK != 0:
        log("letter count not divisible by block size")
        return 1
    blocks = [letters[i:i + BLOCK] for i in range(0, len(letters), BLOCK)]

    C = [blocks[i] for i in sorted(CRIBS)]
    P = [[ord(ch) - 97 for ch in CRIBS[i]] for i in sorted(CRIBS)]

    X2, rank2, ok2 = solve_mod_p(C, P, 2)
    X13, rank13, ok13 = solve_mod_p(C, P, 13)
    log(f"mod2 rank={rank2} consistent={ok2}")
    log(f"mod13 rank={rank13} consistent={ok13}")
    if not (ok2 and ok13 and rank2 == BLOCK and rank13 == BLOCK):
        log("crib system not uniquely solvable")
        return 1

    X = [[crt(X2[i][j], X13[i][j]) for j in range(BLOCK)] for i in range(BLOCK)]
    log("decryption matrix X (P_row = C_row * X mod 26):")
    for r in X:
        log(r)

    # Decrypt all blocks
    plain = []
    for b in range(0, len(letters), BLOCK):
        cvec = letters[b:b + BLOCK]
        pvec = [sum(cvec[i] * X[i][j] for i in range(BLOCK)) % 26 for j in range(BLOCK)]
        plain.extend(pvec)

    out = []
    idx = 0
    for ch in text:
        if ch.isalpha():
            base = 65 if ch.isupper() else 97
            out.append(chr(plain[idx] + base))
            idx += 1
        else:
            out.append(ch)
    pt = "".join(out)
    log(f"decrypted_chars={len(pt)}")

    m = re.search(r"idk\{[^}]+\}", pt)
    if not m:
        log("flag pattern not found in plaintext")
        log(pt[-500:])
        return 1
    print(m.group(0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
