#!/usr/bin/env python3
"""First_Cryptanalysis - monoalphabetic substitution solver.

Usage (from repo root):
    python3 solve.py <ciphertext.txt>

stdout: the flag, single line
stderr: progress, recovered key, fitness, plaintext + SHA-256 fingerprint
"""
import hashlib
import io
import math
import os
import random
import re
import sys
import urllib.request
import zipfile

STATS_URL = "http://practicalcryptography.com/media/cryptanalysis/files/english_quadgrams.txt.zip"
ALPHA = "abcdefghijklmnopqrstuvwxyz"


def load_stats():
    """Return raw quadgram stats text: local file if present, else download."""
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "english_quadgrams.txt")
    if os.path.exists(local):
        print("[stats] using local english_quadgrams.txt", file=sys.stderr)
        return open(local).read()
    print("[stats] downloading quadgram statistics ...", file=sys.stderr)
    data = urllib.request.urlopen(STATS_URL, timeout=60).read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read("english_quadgrams.txt").decode()


def build_model(raw):
    # NB: keys in the stats file are UPPERCASE (TION, NTHE, ...) - lowercase them,
    # otherwise every lookup misses and the hill-climb optimizes noise.
    quad = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) == 2:
            quad[parts[0].lower()] = int(parts[1])
    n = sum(quad.values())
    floor = math.log10(0.01 / n)
    return quad, n, floor


def main():
    if len(sys.argv) != 2:
        print("usage: python3 solve.py <ciphertext.txt>", file=sys.stderr)
        return 2

    cipher = open(sys.argv[1]).read()
    letters = [c.lower() for c in cipher if c.isalpha()]
    print(f"[handout] {len(cipher)} bytes read, {len(letters)} alphabetic characters", file=sys.stderr)

    quad, n, floor = build_model(load_stats())

    def fitness(key):
        txt = "".join(key[c] for c in letters)
        return sum(
            math.log10(quad[q] / n) if q in quad else floor
            for q in (txt[i:i + 4] for i in range(len(txt) - 3))
        ) / len(txt)

    def render(key):
        out = []
        for c in cipher:
            if "a" <= c <= "z":
                out.append(key[c])
            elif "A" <= c <= "Z":
                out.append(key[c.lower()].upper())
            else:
                out.append(c)
        return "".join(out)

    random.seed(1337)
    best_key, best_fit = None, -1e18
    for _ in range(40):                      # random restarts
        perm = list(ALPHA)
        random.shuffle(perm)
        key = dict(zip(ALPHA, perm))
        cur = fitness(key)
        improved = True
        while improved:                      # hill-climb all 325 pairwise swaps
            improved = False
            for i in range(26):
                for j in range(i + 1, 26):
                    a, b = ALPHA[i], ALPHA[j]
                    key[a], key[b] = key[b], key[a]
                    s = fitness(key)
                    if s > cur:
                        cur, improved = s, True
                    else:
                        key[a], key[b] = key[b], key[a]
        if cur > best_fit:
            best_fit, best_key = cur, dict(key)

    plain = render(best_key)
    print(f"[climb] best fitness {best_fit:.4f} per letter after 40 restarts", file=sys.stderr)
    print("[key]   cipher->plain: " + "".join(best_key[c] for c in ALPHA), file=sys.stderr)
    print("[plain] sha256=" + hashlib.sha256(plain.encode()).hexdigest(), file=sys.stderr)
    print("[plain] decrypted text follows on stderr", file=sys.stderr)
    print(plain, file=sys.stderr)

    m = re.search(r"[A-Za-z0-9_]{2,8}\{[^}\s]+\}", plain)
    if not m:
        print("[!] no flag-shaped token in plaintext", file=sys.stderr)
        return 1
    print(m.group(0))                        # stdout: flag only
    return 0


if __name__ == "__main__":
    sys.exit(main())
