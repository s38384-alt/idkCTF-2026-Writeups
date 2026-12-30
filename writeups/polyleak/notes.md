# Polyleak — my notes

## Initial data

- Event task page: **Polyleak**, category crypto, 200 points, author
  pork_roast/Highest-Climber.
- Handout: `generate.py` (1.3 KB) + `output.txt` (2.7 KB).
- `output.txt` holds exactly 15 values: `N`, `ciphertext`, `a`…`i`, `leak1`,
  `leak2`, `leak3`, `modulus`.
- Sizes from the handout: `N` 2048 bits, `modulus` 1025 bits, `a`…`i` 64 bits,
  `x` = flag padded to exactly 128 bytes, `y` and `z` random 1024-bit values.
- Flag format on the page: `idk{` prefix, closing `}` suffix.
- Screenshot of the task page kept as `polyleak_screenshot.png`.

## First observations

- Handout publishes three polynomial relations in three unknowns over
  `F_modulus`: degrees 4, 3, 2. Counting unknowns vs equations gives a
  zero-dimensional system → Bézout bound 4·3·2 = 24 candidate `x` values.
- `x`, `y`, `z` are all `< modulus` (128-byte flag vs 1025-bit modulus), so the
  relations hold exactly modulo `modulus`, no wrap-around ambiguity to worry about.
- `N` is a red herring for *recovery*: it only lets me veto the decoy roots with
  `pow(x, 65537, N) == ciphertext`.
- `(prime - 1) % 65537` in `getprime` only rules out awkward primes for `e`;
  nothing exploitable there.

## Timeline (ordered as worked)

1. Read `generate.py`, tabulated the values, checked bit sizes (`N` 2048,
   `modulus` 1025, coefficients 64 bits). Confirmed the flag field is exactly
   128 bytes with random padding at the end, so `x` is not small — no
   Coppersmith angle.
2. Rejected the hint's surface reading: Håstad needs several ciphertexts of the
   *same* polynomial and Bleichenbacher needs a decryption oracle; here I have
   three *different* polynomials in three unknowns. Went for elimination.
3. Wrote `z` out of the system using `leak2` (linear in `z`), substituted into
   `leak3`, cleared the denominator with `f^2 x^4`.
4. Computed `Res_y(E1, E2)` → degree 24 polynomial in `x`. Cross-checked the
   degree against the Bézout bound.
5. Root finding over `GF(modulus)` — this is where the time went, see dead ends.
6. Verified candidates with `pow(x, 65537, N) == ciphertext`; 1 of 3 matched.
7. Decoded the 128-byte field: flag text + 38 padding bytes.

## Commands

```
python3 solve.py output.txt          # final solver: flag on stdout, log on stderr
```

Diagnostics printed on the working run:

```
[*] modulus bits=1025  N bits=2048
[*] Res_y(E1,E2) has degree 24 in x
[*] 3 root(s) in GF(p)
[*] x^65537 == ciphertext: flag field is 128 bytes
```

## Dead ends

- `sp.Poly(E1, y, modulus=P)` → `CoercionFailed: expected an integer, got …*x**4 - …`.
  A `Poly` over `GF(P)` has to be built in both generators; fixed with
  `sp.Poly(E1, x, y, modulus=P)`.
- `p1.resultant(p2, y)` (method form) ignored the generator argument and
  eliminated the *last* generator — got back `Poly(…*y**24 … , y, modulus=…)`,
  i.e. it had removed `x`. Fixed with the function form
  `sp.resultant(p1, p2, y)`.
- `sp.roots(Rp, modulus=P)` → `0 roots`, which was impossible. `factor_list` on
  the same object raised `OverflowError: int too large to convert to float`
  (sympy samples floats internally), so its `GF(p)` factorisation is unusable at
  a 1025-bit modulus. Sanity check on a toy instance (40-bit prime, 20-bit
  `x, y, z`): `Rp.eval(x0) % P == 0` and a direct resultant at `x0` also gave
  `0` → elimination was right, only root finding was missing. Implemented
  Cantor–Zassenhaus by hand.
- First CZ version split the raw degree-24 cofactor directly (no
  `gcd(f, x^p - x)` step). It peeled off one root, then stalled on the
  degree-23 remainder printing `deg 23, dg 0` two hundred times — an irreducible
  factor of degree > 1 is not a product of lines, so the character test cannot
  cut it. Fix: project onto the linear part first, then split.

## Verification / fingerprints

- Recovered flag field: 128 bytes, big-endian, ends with `}` followed by 38
  random padding bytes.
- Flag line: 64 ASCII characters,
  `sha256 = b8faff4a33cfed737eb1f6f993636c50c58528ff316267e04de7b1447b1a22d2`
  (single trailing newline only).
- Solver runtime ≈ 5 s; the `x^p mod f` exponentiation dominates.
