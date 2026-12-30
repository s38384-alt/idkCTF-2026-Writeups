# Committee_Uprising — my notes

## Handout / initial data

- `encrypt.py` (237 B):
  ```python
  def encrypt(secret, flag):
      key = secret.to_bytes(32, "big")
      cipher = Crypto.Cipher.AES.new(key, Crypto.Cipher.AES.MODE_ECB)
      return cipher.encrypt(Crypto.Util.Padding.pad(flag, 16))
  ```
  → secret is `f(0)`, exactly 32 big-endian bytes, AES-ECB + PKCS#7.
- `public_info.json` (107.4 KiB): `p`, `shares` = 1000 × `[i, "<decimal>"]` with `i = 1..1000`,
  `ciphertext` = 80 bytes hex (5 blocks → flag 65..80 chars).
- `p = 57896044618658097711785492504343953926634992332820282019728792003956564819949 = 2^255 - 19`.
- Threshold 41 → secret is `f(0)`, `deg f ≤ 40`.
- Everything else (share generation code) is not handed out; story says shares are untrustworthy.

## Timeline (stage order, measured durations)

1. First sanity checks on the pairs — values look uniform in `[0, p)`, `x` = 1..1000 unique.
2. Local consistency: fit deg-40 through shares `i..i+40`, count matches over all 1000 → always 41.
3. Berlekamp–Welch / Berlekamp–Massey on the RS syndromes → locator degree 480 (> capacity 479).
4. Validated my decoder on synthetic data (400/479 errors recovered, 480 fails) to trust step 3.
5. Sweep of assumptions: threshold `k`, contiguous blocks, `d = 2..6` polynomials (monic in `y`).
6. Multiplicity-2 list decoding (`D = 470`, 3012 unknowns) → kernel dim 12, nothing divisible by `y - f(x)`.
7. Multiplicity-3 list decoding (`D = 672`, 6001 unknowns, 6000 equations) → kernel dim 18.
8. Roth–Ruckenstein on the kernel vectors → degree-40 `f`, 230/1000 shares agree.
9. `f(0)` → AES-ECB decrypt → flag.

## Commands that mattered

```
python3 solve.py public_info.json            # full run: BW check + GS(m=3) + RR + AES
# inside solve.py: gcc -O3 -march=native -fopenmp -o gs gs.c
#                  ./gs points.bin 41 3 672 kernel.txt 1000
```

Elimination of the 6000×6001 system over GF(2^255-19): ~15 min, ~1.15 GB RAM, 2 threads.
Roth–Ruckenstein over the 18 kernel vectors: ~40 s.

## Dead ends (hypothesis → decisive output)

- **"41 consecutive shares are the honest ones"** / any contiguous block: fit through `i..i+40`,
  count over all shares → `windows with >41 matches: []`.
- **"A handful of bad shares, plain Shamir/RS error correction is enough"**: syndromes
  `S_t = Σ w_i y_i x_i^t` (`w_i = 1/∏_{j≠i}(x_i−x_j)`), BM → `deg Λ = 480`, capacity
  `(1000−41)/2 = 479`. Synthetic check: 479 errors decode, 480 do not.
- **"Shares come from `d` different polynomials with the same `f(0)`"**:
  `Q(x,y) = ∏_{j=1..d}(y − f_j(x))`, coefficients of `y^{d−t}` bounded by `deg ≤ 40t`
  (my first version bounded them by 40 — wrong, that bound only holds for `t = 1` and made
  the test useless). With the correct (1,40)-weighted bound: `d=2..6` → rank full,
  `inconsistent rows = 878, 757, 596, 395, 154`. Ruled out.
- **"Fake shares are small perturbations of real ones"**: sorted share gaps,
  `min gap = 232 bits`, `#gaps < 2^128 = 0` → no `y_true + small_noise` model.
- **Different field modulus**: `max(share)/p = 0.99916` → the field really is `GF(2^255−19)`
  (a smaller prime would cap the values).
- **Multiplicity 2 (GS with `m=2`, `D=470`)**: kernel dim 12, but no kernel vector is
  divisible by `(y − f(x))` → certified that at least 530 shares are bad, so `m=2` is not enough.

## Numbers that decided the parameters

- RS code: `n = 1000`, `k = 41`, distance `n − k + 1 = 960` → BW capacity `(n−k)/2 = 479`.
- GS list-decoding radius `n − √(n·(k−1)) = 1000 − 200 = 800`.
- `m = 3`: monomials with `i + 40j ≤ D` must outnumber the `6` conditions per share
  (`n·m(m+1)/2 = 6000`): smallest `D` with `#monomials > 6000` is `D = 672` → `nu = 6001`.
- Success criterion used: `(y − f)` divides every kernel vector as soon as the number of
  genuine shares `g` satisfies `(m−1)·g > D` → `g > 336`; observed `g = 230`, which is
  better than the bound promised (the sufficient condition is pessimistic).
- So the actual corruption is `770/1000` — inside the 800 radius, outside BW's 479.

## Misc

- `f(0) = 0x71f3f2350a4e52672d42eb3bad3ced9da2ce3017f1689e0c26fc71ce78fe769b`.
- Also tried `f(0) + t·p` for `t = 0..3` (since `p ≈ 2^255 < 2^256`, a 32-byte secret could
  be `f(0) mod p` of a larger integer) — `t = 0` decrypted.
