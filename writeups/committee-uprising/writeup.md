# Committee_Uprising

**Category:** crypto
**Points:** 300
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** python3, pycryptodome, gcc (small C helper for the GF(2^255−19) linear algebra)
**Original challenge description:** As founder and CEO of idkthefriedrice, you've led the company through ups and downs to become the world's number-one fried rice company. The key to your success has been your recipe, locked in a secret vault. As a well-versed cryptographer, you've used Shamir's Secret Sharing to distribute shares of the vault's key among the original 100 committee members, requiring 41 to cooperate to reconstruct it. Over the years, your committee has grown to 1,000 members, but only 41 members are still needed to reconstruct it. As tensions grow among the committee members, you know an uprising is coming. You need to unlock the vault now and take the secret recipe while you can. An emergency meeting is called, and to your amazement, everyone shows up. You collect everyone's shares and try to use 41 of them to reconstruct the key. The vault won't open. Everyone has left, and you have no idea which shares you can trust. Time is ticking, and you need to save the recipe.

## Challenge

1000 Shamir shares `(x = 1..1000, y)` over `GF(p)`, threshold 41, so the vault key is `f(0)` of a
degree-40 polynomial `f`; the flag is AES-ECB under `f(0)` written as 32 big-endian bytes.
The obvious reconstruction is a one-liner — the catch is that the committee lied: an unknown
number of shares are junk, and every 41-share subset you try yields a key that does not open the
vault. Only `encrypt.py` ships, not the share generator.

| handout | size | what you can see |
|---|---|---|
| `encrypt.py` | 237 B | `key = secret.to_bytes(32, "big")`, AES-ECB, PKCS#7 padding |
| `public_info.json` | 107.4 KiB | `p = 2^255−19`, 1000 `[index, "<decimal>"]` shares (`index = 1..1000`), 80-byte hex ciphertext |

![challenge page](assets/committee_uprising_screenshot.png)

## What I tried

**Local consistency first.** Before any machinery: fit a degree-40 polynomial through shares
`i..i+40` for every window and count how many of the 1000 shares it hits. Result:

```
windows with >41 matches: []
```

So the honest shares are not a contiguous block — either the set is scattered, or there are very
few of them.

**The textbook decoder, Berlekamp–Welch.** With `x_i = 1..1000` the code of valid share vectors is
Reed–Solomon `[n=1000, k=41, d=960]`, and the syndromes come from `w_i = 1/∏_{j≠i}(x_i−x_j)`:

```python
S = [sum(W[i]*Y[i]*pow(X[i], t, p) for i in range(n)) % p for t in range(n - 41)]
Lam = berlekamp_massey(S)          # shortest LFSR for the syndrome sequence
```

`deg Λ = 480` while the capacity is `(n−k)/2 = 479` — the classic "no valid error locator"
failure mode. I first re-ran the same code on synthetic data with 479 and 480 injected errors to
be sure of my own decoder: 479 recovers, 480 returns degree 480. So plain error correction is out.

**Do the good shares come from several different polynomials?** (Committee split into cliques,
each with its own polynomial but the same `f(0)`.) Tested `Q(x,y) = ∏_{j≤d}(y − f_j(x))` monic in
`y`, with the coefficient of `y^{d−t}` bounded by `deg ≤ 40t` — my first attempt bounded it by 40
for all `t`, which is only true for `t = 1` and made the test meaningless. With the correct
`(1,40)`-weighted bound, `d = 2..6`:

```
d= 2 nu= 122 rank= 122 inconsistent rows= 878
d= 6 nu= 846 rank= 846 inconsistent rows= 154
```

Rank is always full, so the union-of-a-few-polynomials model is dead.

**Small-noise fakes?** If bad shares were "real share + small delta", sorted `y` values would show
tiny gaps: `min gap = 232 bits`, `#gaps < 2^128 = 0`. Nothing there. Likewise `max(y)/p = 0.99916`
→ the modulus really is `p` (a smaller prime would cap the values).

**Multiplicity 2.** Guruswami–Sudan with a double point at each share (`D = 470`, 3012 monomials,
3000 equations) gives a 12-dimensional kernel, but none of the 12 polynomials is divisible by
`(y − f(x))`. That single fact certified "at least 530 shares are fake" and told me to go one
multiplicity higher.

## Solution

### Stage 1 — multiplicity-3 list decoding

The trick is to stop looking for a *line* in `(x, y)` (which is all Shamir/BW is) and look for a
curve with a **triple point at every single share**. If `g` of the shares are genuine,
`Q(x, f(x))` is a polynomial in `x` of degree ≤ `D` with at least `2g` zeros, so as soon as
`2g > D` it is identically zero and `(y − f(x)) | Q` — every kernel vector then hands me `f`.

```python
cols = [(i, j) for j in range(17) for i in range(672 - 40*j + 1)]     # i + 40j <= 672 -> 6001 unknowns
for (x, y) in shares:                                                 # 6 conditions per share
    for a in range(3):
        for b in range(3 - a):        # Q, Qx, Qy, Qxx, Qxy, Qyy every vanish at (x, y)
            add_row([fall(i, a) * pow(x, i-a, p) * fall(j, b) * pow(y, j-b, p) for (i, j) in cols])
Ker = kernel(rows, p)                 # dim 18: 6000 equations over GF(2^255-19)
f = roth_ruckenstein(Ker[1], deg=40)  # pull the degree-40 factor out of a kernel polynomial
```

`D = 672` is the smallest weighted degree whose monomial count (6001) exceeds the 6000 conditions,
so this decoder tolerates up to `g > D/2 = 336`… and the count `g` is exactly what falls out of the
solve. Elimination of `6000 × 6001` over a 255-bit prime is ~7·10¹⁰ modular multiplications, which
pure Python will not finish. I wrote that elimination in C (4×64-bit limbs, Mersenne reduction by
`2^255 ≡ 19`, OpenMP): ~15 min, 1.15 GB RAM.

```
rank=5983 nullity=18
[*] kernel[1]: degree-40 factor, agrees with 230/1000 shares
[*] bad shares = 770, good shares = 230 (GS radius n - sqrt(nk) = 800)
```

**So:** 770 of the 1000 shares were lies — beyond BW's 479, inside the list-decoding radius
`n − √(n(k−1)) = 800`, and the recovered `f` is verified two ways (`Q(x,f(x)) ≡ 0`, and it matches
230 shares, far more than 41).

### Stage 2 — key

`f(0) = 71f3f2350a4e52672d42eb3bad3ced9da2ce3017f1689e0c26fc71ce78fe769b`, AES-ECB decrypt,
PKCS#7 unpad. `f(0) + t·p` (for `t ≤ 3`, since `p ≈ 2^255 < 2^256`) was also worth trying; `t = 0`
was the hit.

**So:** the vault opens with the polynomial that 230 members actually used.

### Solver and verification

Repo-root command, handout path as the only required argument:

```
python3 solve.py public_info.json
```

stdout: the flag only. stderr: progress and the decisive numbers above
(`--kernel FILE` reuses a previous elimination, `--workdir DIR` sets the scratch dir where
`points.bin`, `gs.c`, `gs` and `kernel.txt` are written).

Verification rerun from the handout: Berlekamp–Massey diagnostic `480 / 479`, then `rank=5983
nullity=18`, `kernel[1]: degree-40 factor, agrees with 230/1000 shares`, flag on stdout.
Flag length 64 chars, SHA-256 `dc5642a8355283da8f946c405938e07843a26b5bd9cd367dc14cf159b25a07b7`;
recovered AES key SHA-256 `919d0d5247a266e293ef19e9c5a78abef88307f2b78db58617fb8e73502e3a80`.

## Why it worked

- The trap is assuming "untrustworthy shares" still means a decodable number of errors: BW/RS
  stops at `(n−k)/2 = 479`, and the challenge sits at 770.
- Error correction is a spectrum, not a yes/no: plain BW (1 condition/share) failed, multiplicity 2
  (3 conditions/share, `D=470`) certified `g < 470`, multiplicity 3 (6 conditions/share, `D=672`)
  recovered `f` — 230 genuine shares were enough.
- The multiplicity is what buys the extra conditions; the weighted degree `D` is just the smallest
  one where monomials outnumber equations, so every parameter follows from `n`, `k` and `m`.
- Verifying `(y − f) | Q` and counting matching shares (230 ≫ 41) means the key is never guessed —
  decryption is the last, trivial step.

## Flag

```flag
idk{D4y_0LD_R1ce_4Nd_mon050dIuM_G1uT4mAT3_73f75787210ff17178150}
```
