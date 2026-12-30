#!/usr/bin/env python3
"""Recover the flag from the RSA parameters leaked in the deleted writeup screenshots.

Usage: python3 solve.py [params.json]
With no argument the transcribed parameters are used. An optional JSON file may
supply {"n": <int or decimal str>, "c": <int or decimal str>, "q_hi": <decimal str>}.
The flag goes to stdout; all diagnostics go to stderr.
"""

import json
import math
import sys
import time

import sympy
from fpylll import FPLLL, IntegerMatrix, LLL

# Transcribed from the three PNGs in the deleted ctf/writeups/writeup.html.
DEFAULT_N = 19227448310351052866524347849322313422589672156606532844304680013866033356014295898220480922903950738204548131228112042922804431221474488293480662853744426837550943762234809190381984463044177998388501359982737260338803377622252219110567444693295363607121167457243311316490167311536127966570186283993199423927267452147900819519625450489704324145630335585908119719654114932788725649501263987843834835058913842209004135218856269870754803125240684321487873842134951495916236254693904103833233563944076023891980670636745573926956217804574117541082373703794235142941132061416907019929199175596602943541317267724700407543017
DEFAULT_C = 9715292829550471403858518215031479266883421575609459181984987831684490868390948100351075118217353688695389319034913191457781790411716613846832245144875099072037713230772146767994710624014131234992036689645125165104273443722402956305924784900882777744698414838848007867102037985453100903643358070528051108280826269838125327929332205136302026290000920484780735352253944823401227299829631523710229407029304629230258229292834747713371370006560395371577578153852928841406429895893326420508021059792146446599302641982257392862933398536950446574971020675746033639799048381443550738627792690117454019988703277812021693742661
DEFAULT_Q_HI = ("147078326583991532198775131058785053638265324596883057095987983996"
                "196480451787224687794615447774454026721235459415692072779"
                "53013120611245779305257463224507917648121089")
E = 65537
M_PARAM, T_PARAM = 6, 6


def load_params(path):
    if path is None:
        return DEFAULT_N, DEFAULT_C, DEFAULT_Q_HI
    with open(path, "r") as fh:
        d = json.load(fh)
    return int(d["n"]), int(d["c"]), str(d["q_hi"])


def poly_mul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai:
            for j, bj in enumerate(b):
                out[i + j] += ai * bj
    return out


def build_rows(q_bar, X, n, m, t):
    """Coppersmith lattice for f(x) = q_bar + x, root x0 with |x0| < X, mod q | n."""
    dim = m + t + 1
    f = [q_bar, 1]
    rows = []
    for i in range(m + 1):
        poly = [n ** (m - i)]
        for _ in range(i):
            poly = poly_mul(poly, f)
        rows.append([poly[k] * X ** k if k < len(poly) else 0 for k in range(dim)])
    f_m = [1]
    for _ in range(m):
        f_m = poly_mul(f_m, f)
    for j in range(1, t + 1):
        poly = [0] * j + f_m
        rows.append([poly[k] * X ** k if k < len(poly) else 0 for k in range(dim)])
    return rows


def main():
    t0 = time.time()
    n, c, q_hi = load_params(sys.argv[1] if len(sys.argv) > 1 else None)
    rem = 309 - len(q_hi)
    X = 10 ** rem
    q_bar = int(q_hi) * X
    m, t = M_PARAM, T_PARAM
    dim = m + t + 1
    print(f"n={n.bit_length()} bits, q_hi={len(q_hi)} digits, rem={rem}, "
          f"X=10^{rem} ({math.log2(X):.1f} bits), q_bar^2/n={q_bar*q_bar/n:.6f}", file=sys.stderr)

    FPLLL.set_precision(3000)
    M = IntegerMatrix.from_matrix(build_rows(q_bar, X, n, m, t))
    LLL.reduction(M, delta=0.75)
    LLL.reduction(M, delta=0.99)
    print(f"LLL done in {time.time() - t0:.2f}s", file=sys.stderr)

    x = sympy.Symbol("x")
    polys = [sympy.Poly(list(reversed([int(M[i][k]) // X ** k for k in range(dim)])), x)
             for i in range(M.nrows)]
    root = None
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            g = sympy.gcd(polys[i], polys[j])
            if g.degree() == 1:
                cand = q_bar + int(-g.all_coeffs()[1] // g.all_coeffs()[0])
                if cand > 0 and n % cand == 0:
                    root = cand
                    break
        if root is not None:
            break
    if root is None:
        raise SystemExit("no factor found: check the transcribed digits of q_hi")

    q = root
    p = n // q
    d = pow(E, -1, (p - 1) * (q - 1))
    flag = pow(c, d, n).to_bytes((n.bit_length() + 7) // 8, "big").lstrip(b"\x00")
    print(f"p={p.bit_length()} bits, q={q.bit_length()} bits, total {time.time() - t0:.2f}s",
          file=sys.stderr)
    sys.stdout.buffer.write(flag + b"\n")


if __name__ == "__main__":
    main()
