#!/usr/bin/env python3
"""Polyleak solver.

Usage: python3 solve.py [output.txt]

Reads the handout (default: ./output.txt), eliminates y and z from the three
leaks to get a degree-24 polynomial in x, finds its roots over GF(modulus)
(Cantor-Zassenhaus, implemented here) and tests each candidate against the
RSA ciphertext. The flag goes to stdout, everything else to stderr.
"""
import sys
import secrets
import sympy as sp

# ---------------------------------------------------------------- GF(p) tools

def _trim(A):
    while len(A) > 1 and A[-1] == 0:
        A.pop()
    return A

def _add(A, B, P):
    n = max(len(A), len(B))
    out = [((A[i] if i < len(A) else 0) + (B[i] if i < len(B) else 0)) % P
           for i in range(n)]
    return _trim(out)

def _sub(A, B, P):
    n = max(len(A), len(B))
    out = [((A[i] if i < len(A) else 0) - (B[i] if i < len(B) else 0)) % P
           for i in range(n)]
    return _trim(out)

def _mul(A, B, P):
    out = [0] * (len(A) + len(B) - 1)
    for i, a in enumerate(A):
        if a:
            for j, b in enumerate(B):
                if b:
                    out[i + j] += a * b
    return _trim([v % P for v in out])

def _monic(A, P):
    inv = pow(A[-1], -1, P)
    return _trim([c * inv % P for c in A])

def _divmod(A, B, P):
    A, B, db = A[:], _monic(B, P), len(B) - 1
    if len(A) <= db:
        return [0], _trim(A)
    Q = [0] * (len(A) - db)
    for i in range(len(A) - 1, db - 1, -1):
        q = A[i] % P
        Q[i - db] = q
        if q:
            for j in range(db + 1):
                A[i - db + j] = (A[i - db + j] - q * B[j]) % P
    return _trim(Q), _trim(A[:db]) if db else [0]

def _mod(A, f, P):
    return _divmod(A, f, P)[1]

def _gcd(A, B, P):
    A, B = _trim(A[:]), _trim(B[:])
    while len(B) > 1 or B[0]:
        A, B = B, _mod(A, B, P)
        if len(A) == 1 and A[0] == 0:
            return [0]
    return _monic(A, P)

def _powmod(base, e, f, P):
    acc, b = [1], _mod(base, f, P)
    while e:
        if e & 1:
            acc = _mod(_mul(acc, b, P), f, P)
        b = _mod(_mul(b, b, P), f, P)
        e >>= 1
    return acc

def roots_mod_p(coeffs_desc, P):
    """All roots in F_P of sum coeffs_desc[i] * x^(n-i)."""
    f = _trim([c % P for c in reversed(coeffs_desc)])
    g = _gcd(f, [i * f[i] % P for i in range(1, len(f))] or [0], P)  # f'
    if len(g) > 1:
        f = _divmod(f, g, P)[0]
    f = _monic(f, P)
    lin = _gcd(f, _sub(_powmod([0, 1], P, f, P), [0, 1], P), P)      # gcd(f, x^p - x)
    if len(lin) <= 1:
        return []
    out, stack = [], [_monic(lin, P)]
    while stack:
        h = stack.pop()
        d = len(h) - 1
        if d <= 0:
            continue
        if d == 1:
            out.append(int(-h[0] * pow(h[1], -1, P) % P))
            continue
        while True:                                   # split a product of lines
            r = secrets.randbelow(P)
            acc = _powmod(_mod(_add([0, 1], [r], P), h, P), (P - 1) // 2, h, P)
            g = _gcd(h, _sub(acc, [1], P), P)
            if 0 < len(g) - 1 < d:
                stack.append(_monic(g, P))
                stack.append(_monic(_divmod(h, g, P)[0], P))
                break
    return out

# --------------------------------------------------------------------- attack

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "output.txt"
    v = {}
    for line in open(path):
        if "=" in line:
            k, val = line.split("=")
            v[k.strip()] = int(val.strip())
    N, ct = v["N"], v["ciphertext"]
    a, b, c, d, e, f, g, h, i = (v[k] for k in "abcdefghi")
    L1, L2, L3, P = v["leak1"], v["leak2"], v["leak3"], v["modulus"]
    print(f"[*] modulus bits={P.bit_length()}  N bits={N.bit_length()}", file=sys.stderr)

    x, y = sp.symbols("x y")
    # leak2 -> z = (L2 - d x^3 - e y^3) / (f x^2); substitute into leak3, clear f^2 x^4
    E1 = a * x**4 + c * x**3 * y + b * y**4 - L1
    E2 = g * (L2 - d * x**3 - e * y**3) ** 2 - f**2 * x**4 * (L3 - h * x * y - i * y**2)
    R = sp.resultant(sp.Poly(E1, x, y, modulus=P),
                     sp.Poly(E2, x, y, modulus=P), y)
    Rp = sp.Poly(R, x, modulus=P)
    print(f"[*] Res_y(E1,E2) has degree {Rp.degree()} in x", file=sys.stderr)

    cands = roots_mod_p([int(cf) % P for cf in Rp.all_coeffs()], P)
    print(f"[*] {len(cands)} root(s) in GF(p)", file=sys.stderr)

    for xx in cands:
        if pow(xx, 65537, N) == ct:
            raw = xx.to_bytes((xx.bit_length() + 7) // 8, "big")
            print(f"[*] x^65537 == ciphertext: flag field is {len(raw)} bytes", file=sys.stderr)
            print(raw[:raw.index(b"}") + 1].decode())
            return
    print("[!] no candidate matched", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
