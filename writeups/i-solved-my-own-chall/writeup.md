# I solved my own chall
**Category:** OSINT
**Points:** 400
**Author:** Qu1ck5h0t · writeup by Zir (PJSEC)
**Tools:** GitHub commit history, Python (PIL, sympy, fpylll), Coppersmith's method
**Original challenge description:** I made this really cool crypto chall that I solved but now I can't find it anywhere lololol

## Challenge
No files are distributed with this task; the only starting point is the challenge page for a
crypto problem whose author says they solved it and can't find it. The first job is therefore to
locate the original material, and the second is to break the crypto in it.

| Material | Size | Observable contents |
| --- | --- | --- |
| Challenge handout | — | No files distributed |
| `img_0.png` (recovered from deleted writeup) | 1462×280 | Green monospace text, two long decimal assignments |
| `img_1.png` | 991×191 | Green monospace Python snippet, one black redaction bar |
| `img_2.png` | 1243×148 | Green monospace numeric lines, two black redaction bars |

![](assets/i_solved_my_own_chall_screenshot.png)

## What I tried
The author handle led to `Qu1ck5h0t/qu1ck5h0t.github.io` (`qu1ck5h0t.xyz`), whose `ctf/writeups/`
contains a writeup titled "I solved my own chall". Commit `22c40b00e35` ("fahhh") added
`ctf/writeups/writeup.html`, and `0b501fc4058c` ("new writeup fah") deleted it the same day. So
the writeup was gone from HEAD but still in git history.

I pulled the raw HTML at `22c40b00e35` and decoded its three embedded PNGs. `img_1.png` showed
`n = p * q`, `e = 65537`, a redacted `flag`, and `c = pow(int.from_bytes(flag, "big"), e, n)`;
`img_0.png` showed a 617-digit `n` and 616-digit `c`. That confirmed textbook RSA with hidden key
material rather than a custom cipher.

Before building a lattice I checked `n` for easy structure: `n % 3 = 1`, `n % 9 = 4`, `n % 11 = 1`,
and no prime factor below 31; `n` is 2048 bits with 1024-bit primes. So trial division and Fermat
were out, and the redacted key digits in `img_2.png` had to be the way in.

My first LLL backend was `sympy`'s exact `DomainMatrix.lll()`, which died with
`OverflowError` in `sympy/external/pythonmpq.py:120`; a hand-written exact integer Cohen 2.6.7 LLL
did not finish in 120s at `m = 5, t = 5` because the determinants blow past 110,000 bits. That
ruled out exact-arithmetic LLL here — floating-point LLL via `fpylll` (3000-bit precision) reduced
the same 13×13 matrix in 0.05s with shortest norms around `2**6138`.

## Solution

### Stage 1 — Recover the visible digits of `q`
`img_2.png` has 123 visible digits on the first line of `q`, 44 on the second, and a black bar
covering the rest. My glyph templates matched `img_0.png` perfectly (`1233 chars checked,
0 outliers`, `pitch = 12.000000`), but constant-pitch matching on `img_2.png` gave `39–47
mismatches` on line 1, which ruled out a fixed-pitch read. I fell back to 3x nearest-neighbour
crops and raw 15-character glyph dumps and read the digits by eye.

The decisive correction was `447774454026721` (three `7`s), not the `4477774454` (four `7`s) I
had first copied. That mistake produced a 124-digit first line and shifted 73 digits by one
decimal place; `q_bar**2 / n` still printed `1.125060` because the extra digit and the shorter
remainder cancel in the leading digits, yet the erroneous `q_bar` was off by `~2**710` — far bigger
than the `~2**472` root bound — so every lattice attempt returned `sympy.roots = {}` and
`GCD(row0, row1)` of degree 0. So 167 correct leading decimal digits of `q` are visible, leaving
142 hidden.

### Stage 2 — Size the Coppersmith lattice
With `q_hi` those 167 digits, set `X = 10**142`, `q_bar = int(q_hi) * X`, so
`q = q_bar + x0` for an unknown `0 < x0 < X`. Here `q_bar**2 / n = 1.125060` (a hair above
`sqrt(n)`) and `X ~ 2**471.7 < n**(1/4) ~ 2**511.8`, so Howgrave-Graham applies to the monic
linear polynomial `f(x) = q_bar + x` modulo the unknown divisor `q` of `n`.

For `m = t = 6` I used the 13 rows `n**(m-i) f(x)**i` (`i = 0..m`) and `x**j f(x)**m`
(`j = 1..t`), with column `k` scaled by `X**k`. All vanish at `x0` mod `q**m`, the determinant is
`2**79786` (`det**(1/13) ~ 2**6137.4`), and the Howgrave-Graham cutoff is
`q**6 / sqrt(13) ~ 2**6142.2`. That confirmed about 30 bits of slack for a short vector carrying
the root.

### Stage 3 — LLL, linear factor, decrypt
```python
FPLLL.set_precision(3000)
M = IntegerMatrix.from_matrix(build_rows(q_bar, X, n, 6, 6))   # rows above, column k * X**k
LLL.reduction(M, delta=0.75)
LLL.reduction(M, delta=0.99)
h = [Poly(list(reversed([int(M[i][k]) // X**k for k in range(13)])), x) for i in (0, 1)]
x0 = int(-gcd(h[0], h[1]).all_coeffs()[1] // gcd(h[0], h[1]).all_coeffs()[0])
q = q_bar + x0
assert n % q == 0
p = n // q
d = pow(65537, -1, (p - 1) * (q - 1))
flag = pow(c, d, n).to_bytes(256, "big").lstrip(b"\x00")
```
The shortest vectors land near `2**6138`, below the `2**6142` cutoff, and the GCD of the first
two reduced polynomials is linear over `Z`. That confirms `q` (309 digits, 1024 bits) and
`p = n // q` (1024 bits), so ordinary RSA decryption recovers the flag.

### Solver and verification
Command: `python3 solve.py` from the repo root (no arguments); optionally
`python3 solve.py params.json` with a JSON object `{"n": ..., "c": ..., "q_hi": ...}` for
different transcriptions. Argument order is just the optional JSON path. `stdout` receives only
the flag plus a trailing newline (55 bytes, SHA-256
`ab7b7cbf76b5af2f53fce30bae2df6e0ea73fbda555072038fde825b74215530`; the 54-byte flag itself
hashes to `c84083c5d04f11944a510e886f9b92db7559c9ad0c5ac5044c856799566c350a`), and `stderr`
receives the parameter sizes, `q_bar**2 / n` check, LLL timing and factor sizes. Both forms were
rerun and returned the same flag in 0.09s:
`n=2048 bits, q_hi=167 digits, rem=142, X=10^142 (471.7 bits), q_bar^2/n=1.125060`,
`p=1024 bits, q=1024 bits`.

## Why it worked
- "I solved my own chall" is a pointer to the author's own site: the deleted writeup was still
  reachable through the GitHub commit history, complete with screenshots of the RSA parameters.
- The redaction leaves 167 of 309 decimal digits of `q`, well past the `n**(1/4)` threshold, so a
  13-dimensional Coppersmith lattice finds `q - q_bar` directly instead of factoring 2048-bit `n`.
- The sneaky trap is a single duplicated `7` in the transcription: it keeps `q_bar**2 / n` at
  `1.125060` but shifts `q_bar` by `~2**710`, well outside the `X ~ 2**472` root bound, so no
  short vector can exist. Check the digit count (123 + 44) against `q`'s 309 digits before
  blaming the lattice.
- Taking the GCD of two short lattice polynomials gives a linear factor over `Z`, so the root
  comes out as an exact integer with no polynomial root-finding step.

## Flag
```flag
idk{c0pP3rsm1th_o3ly_usef00l_iff_yo_a_d4m_Ghub_L4rp3r}
```
