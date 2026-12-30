# Smooth_Paint
**Category:** Crypto
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3, SymPy, PyCryptodome, GMP/gmpy2
**Original challenge description:** I love to paint my keys a silky smooth yellow.

## Challenge
The handout implements Diffie–Hellman key agreement followed by AES-ECB encryption. It prints the modulus, generator, two public values, and the ciphertext.

| File | Size | Observable contents |
| --- | ---: | --- |
| `encrypt.py` | 742 bytes | Key generation, shared-secret derivation, and encryption |
| `output.txt` | 2,668 bytes | `modulus`, `g`, `A`, `B`, and `ciphertext` |

![](assets/smooth_paint_screenshot.png)

## What I tried
I first checked whether the modulus itself was composite. The saved primality check printed:

```text
isprime True
```

That ruled out that hypothesis and directed me to the structure of `p−1`.

I also considered the cached factorization draft. Its product check printed:

```text
product==p-1 False
```

I ruled out that draft and rebuilt the factorization from the saved factor logs and the remaining composite cofactors. The corrected preparation run reported `verified p-1 factorization: 65 distinct primes`.

## Solution
### Stage 1 — Factor `p−1` and determine `ord(g)`
I factored `p−1` in bounded pieces, recursively splitting only composite cofactors. The decisive saved output line was:

```text
[*] p-1 = product of 65 primes, max bitlen=52
```

The largest prime factor was therefore 52 bits, while the other factors were small enough for subgroup discrete logarithms. I tested each prime power against `g` to determine exactly which factors divide `ord(g)`.

So the problem became a collection of Pohlig–Hellman subproblems instead of one 2,048-bit discrete logarithm.

### Stage 2 — Recover the exponent with Pohlig–Hellman
For each prime-power factor, I projected `g` and `A` into the corresponding subgroup. BSGS handled the small factors, and Pollard rho handled the single 52-bit factor. The core loop was:

```python
for prime, exponent in order_primes.items():
    order = prime**exponent
    gamma = pow(g, (modulus - 1) // order, modulus)
    target = pow(public_a, (modulus - 1) // order, modulus)
    if target == 1:
        residue = 0
    elif order < 2**40:
        residue = bsgs(gamma, target, modulus, order)
    else:
        residue = rho_dlog(gamma, target, modulus, order)
```

That confirmed a residue for every subgroup, with each candidate checked by re-exponentiating it in that subgroup.

### Stage 3 — Reconstruct the secret and decrypt
I combined the residues with CRT and checked that the resulting exponent reproduced `A`. I then computed `secret = pow(B, a, p)`, derived the AES key as SHA-256 of the secret's decimal string, and performed AES-ECB decryption followed by PKCS#7 unpadding.

That confirmed the exponent, shared secret, key derivation, and padding were consistent.

### Solver and verification
From the repository root, with the handout as the sole positional argument:

```sh
python3 solve.py output.txt > smooth_paint_flag.txt 2> smooth_paint_solver.log
```

The argument order is `solve.py`, then `output.txt`. Stdout contains only the recovered flag; stderr contains factorization, residue, and verification diagnostics. For the workspace rerun, the exact command was `python3 solve.py output.txt` from the workspace root, with both streams redirected to temporary files.

Verification result: exit status 0; all 65 subgroup residues and the CRT check against `A` passed. The decoded plaintext was 64 bytes with SHA-256 `2f3c0b66adf619bb83795795c145077dcf4e157d47ae0fe1d5385ae165e978a0`.

So the saved solver path reproduced a consistent, unpadded result.

## Why it worked
- The modulus was prime, but its smooth `p−1` structure made Pohlig–Hellman practical after the composite cofactors were split.
- Projecting into prime-power subgroups reduced the discrete logarithm to small BSGS and rho computations.
- The rho walk maintained the exponent invariant and verified each candidate before using it.
- CRT and the explicit check against `A` connected the residues to the original public key before decryption.

## Flag

```flag
idk{4_Gr0Up_15_0N1y_A5_5Tr0nG_4S_1t5_14rG35t_PR1m3_5d4b7040fd61}
```
