# Polyleak
**Category:** crypto
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3, sympy (polynomial setup + resultant only), hand-rolled Cantor–Zassenhaus over GF(p)
**Original challenge description:** "Håstad needs several ciphertexts, and Bleichenbacher needs a million queries. Everywhere I search, three leaks are not enough. Can you prove that they are?"

## Challenge

`generate.py` builds a 2048-bit RSA modulus `N = p*q`, takes the flag padded with
random bytes to exactly 128 bytes as an integer `x`, draws two random 1024-bit values
`y, z`, and publishes three "leaks" reduced modulo a fresh 1025-bit prime:

```
leak1 = (a*x^4 + b*y^4 + c*x^3*y) % modulus
leak2 = (d*x^3 + e*y^3 + f*x^2*z) % modulus
leak3 = (g*z^2 + h*x*y + i*y^2)   % modulus
```

together with `ciphertext = pow(x, 65537, N)` and nine 64-bit coefficients `a..i`.
The description is the nudge: this is neither Håstad nor Bleichenbacher.

| file | size | observable contents |
|---|---|---|
| `generate.py` | 1.3 KB | keygen, leak formulas, output format |
| `output.txt` | 2.7 KB | `N`, `ciphertext`, `a..i`, `leak1..leak3`, `modulus` (15 lines) |

![challenge](assets/polyleak_screenshot.png)

## What I tried

First check was counting: three equations, three unknowns (`x, y, z`), every value an
integer below the 1025-bit modulus, so the system holds exactly in `F_modulus`. It is
zero-dimensional — Bézout caps it at 4·3·2 = 24 solutions, so the leaks alone pin `x`
up to decoys and `N` only confirms. That ruled out the lattice-flavoured path before
it cost me an hour.

Building the system, the first `Poly` died on the spot — a polynomial over `GF(P)`
must be declared in *both* generators, or the `x` part stays a symbolic coefficient:

```
sp.Poly(E1, y, modulus=P)  ->  CoercionFailed: expected an integer, got 17720…*x**4 - 1512…
```

With that fixed I still eliminated the wrong variable: the method form
`p1.resultant(p2, y)` ignores the generator argument and kills the *last* generator,
handing back `Poly(9233…*y**24 - 4719…*y**22 - …, y, modulus=25…)` — a degree-24
polynomial in `y`. Only the function form `sp.resultant(p1, p2, y)` honours it.

Third, the nasty one:

```
sp.roots(Rp, modulus=P)  ->  0 roots
```

Zero was impossible if the elimination was right, and `factor_list` on the same object
raised `OverflowError: int too large to convert to float` — sympy samples floats
internally and falls over at a 1025-bit modulus. To separate "my maths is wrong" from
"the tool is broken" I reran the pipeline on a toy instance (40-bit prime, 20-bit
`x, y, z`): `Rp.eval(x0) % P == 0` and a direct resultant of the specialised
polynomials at `x0` also gave `0`. The elimination was fine, only root-finding was
missing — I dropped sympy there.

## Solution

### Stage 1 — eliminate `z`

`leak2` is linear in `z`, `leak3` is quadratic, so `z` is a rational function of
`x, y`; substitute and multiply by `f^2 x^4` to stay polynomial (`x ≠ 0`):

```
z  = (L2 - d*x^3 - e*y^3) / (f*x^2)
E1 = a*x^4 + c*x^3*y + b*y^4 - L1
E2 = g*(L2 - d*x^3 - e*y^3)**2 - f**2*x**4*(L3 - h*x*y - i*y**2)
```

`E1` has bidegree (4,4), `E2` has bidegree (6,6). **So** the problem is two equations
in `x, y` — `z` never has to be recovered.

### Stage 2 — eliminate `y`: 24 candidates for `x`

```
R  = sp.resultant(sp.Poly(E1, x, y, modulus=P), sp.Poly(E2, x, y, modulus=P), y)
Rp = sp.Poly(R, x, modulus=P)        # -> [*] Res_y(E1,E2) has degree 24 in x
```

24 is exactly the Bézout bound for (4,6) against (6,6) — the elimination lost nothing
and invented nothing. **That confirmed** everything the flag needs sits in one
degree-24 polynomial over `F_modulus`.

### Stage 3 — its roots in `GF(p)`

I only want *linear* factors, so I never factor: `gcd(f, x^p - x)` is the product of
all distinct `F_p`-rational roots, and `gcd(h, (x+r)^((p-1)/2) - 1)` splits that
product for a random `r` — over `F_p` the power is a `±1` character.

```
f = squarefree_part(Rp)
h = gcd(f, x**P - x)                        # all F_p-roots as one product
g = gcd(h, (x + r)**((P-1)//2) - 1)         # random r: splits h
```

My first version skipped the `gcd(f, x^P - x)` step and split the raw cofactor: it
peeled off one root, then stalled on the degree-23 remainder with `deg 23, dg 0` two
hundred times running. An irreducible factor of degree > 1 is not a product of lines,
so a character test can never cut it — project onto the linear part first. Result:
`[*] 3 root(s) in GF(p)`.

**So** the 24 algebraic candidates collapse to three actual values of `x`.

### Stage 4 — pick the real flag

```
for xx in cands:
    if pow(xx, 65537, N) == ct:
        print(xx.to_bytes(128, "big")[: …b"}"] .decode())
# -> [*] x^65537 == ciphertext: flag field is 128 bytes
```

Exactly one root reproduces the ciphertext, and its big-endian decoding is readable
text followed by the 38 random padding bytes the generator appended.

**That confirmed** the leaks determined `x` completely, and `N` only vetoed decoys.

### Solver and verification

```
$ python3 solve.py output.txt
```

`output.txt` is the only argument (handout path). The flag is the single line on
stdout; diagnostics (`modulus bits=1025`, `degree 24 in x`, `3 root(s)`,
`flag field is 128 bytes`) go to stderr. Runtime ≈ 5 s, mostly the `x^p mod f`
exponentiation. Flag line: 64 ASCII chars, sha256
`b8faff4a33cfed737eb1f6f993636c50c58528ff316267e04de7b1447b1a22d2`; `solve.py` is
self-contained.

## Why it worked

- **The leaks are a system, not repeated samples.** Three equations in three
  unknowns is zero-dimensional; the hint pointed at lattice attacks, which need many
  samples of the *same* polynomial.
- **`z` costs nothing to remove** because `leak2` is linear in it, and multiplying
  by `f^2 x^4` keeps the system polynomial and exact mod `modulus`.
- **The degrees are small enough**: (4,4) vs (6,6) yields a degree-24 resultant, so
  candidates come from a character test in `GF(p)`, not from factoring.
- **Trust the algebra over the library**: sympy returned "0 roots" for a polynomial
  whose root I had verified by hand.

## Flag

```flag
idk{7h3S3_tHR33_L3ak5_4rE_En0u6h!?_385690a87949f27c407b51827a9e}
```
