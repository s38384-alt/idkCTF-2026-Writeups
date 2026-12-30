# Hill_Climbing
**Category:** Crypto
**Points:** 200
**Author:** pork_roast / Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3 (stdlib only: `re`, `collections`, `sys`)
**Original challenge description:** Will a hill climbing algorithm crack the Hill cipher? Go climb the hill to find out!

## Challenge

We get one handout file, `ciphertext.txt`:

| File | Size | Observable contents |
| --- | --- | --- |
| `ciphertext.txt` | 5574 bytes, 20 lines | ASCII prose, 73 distinct bytes; 4617 alphabetic characters and 957 non-letter characters (spaces, punctuation, digits, `{ } _`) left as-is. Letters keep their original casing. |

![challenge](assets/hill_climbing_screenshot.png)

The text looks like an English essay about the Hill cipher, but the words are nonsense:
it opens `Wfl Jxbz yzerfa on k lygrlhnmobc qdgkmaqthjwp jvnlkp ...`. Structure, spacing,
punctuation, and the final `idk{...}` flag shape all survived, only the letters are scrambled.

## What I tried

**Find the block size.** Only letters are encrypted, so I stripped everything else:
4617 letters, and `4617 = 9 * 513`. That already points at a 9-letter block; a 9x9 Hill cipher
is the natural fit for a challenge named "Hill".

**Try stats first.** Index of coincidence over the 4617 letters came out at `0.0384` — dead on
random (`0.0385`), nothing like English (`0.0667`). Top letter counts were flat
(`f 195, q 195, g 192, p 190, v 190, y 187`). So this is not a monoalphabetic or transposition
layer I can peel off with frequencies; each 9-letter vector is mixed as a whole.

**Repeated 9-grams as a Vigenere-style period signal.** Counting repeated n-grams for `n = 2..9`
gave 9 distinct repeated 9-grams in 19 places, and *every single occurrence sits at offset 0 mod 9*
(e.g. `wfljxbzyz` at letter offsets 0, 1314, 3474 = blocks 0, 146, 386). That rules out a running
key: the repeats are ECB block boundaries, the same ciphertext block reappearing because the same
plaintext block reappeared. Looking at the run after it confirms it — `wfljxbzyz` is followed by
`erfa` / `apfv` / `shci`, so the first 9 letters match and it diverges on the 10th. That is
exactly "the Hill ci" repeated in three places.

**Block size 3 with the same cribs.** Just to be sure, I ran the same known-plaintext system at
block size 3: overdetermined and `consistent=False` at rank 3/3. Ruled out; block size is 9.

## Solution

### Stage 1 — Pin known-plaintext blocks

The opening line reads as the essay's first sentence, so the first 5 blocks are known
(`thehillci / pherisapo / lygraphic / substitut / ioncipher`). For the second anchor I used the
`1929` sentence, whose letters around the year are
`wasintrod ucedinbyt heamerica nmathemat icianlest` — a datable, unambiguous phrase that lands on
blocks 14-18. That is 10 known `(ciphertext block, plaintext block)` pairs, more than the 9 rows
needed to pin a 9x9 matrix.

### Stage 2 — Solve for the decryption matrix mod 26

With row vectors, `P = C * X (mod 26)` where `X = K^-1`. Since 26 is not prime, I solved the
system twice — mod 2 and mod 13 — with Gaussian elimination, then combined the two solutions with
CRT. Both runs came back full rank and consistent, which is the real proof that the cribs are
right.

```python
C = [blocks[i] for i in sorted(CRIBS)]                    # known ciphertext rows
P = [[ord(ch)-97 for ch in CRIBS[i]] for i in sorted(CRIBS)]
X2,  r2,  ok2  = solve_mod_p(C, P, 2)                     # r2=9, ok2=True
X13, r13, ok13 = solve_mod_p(C, P, 13)                    # r13=9, ok13=True
X = [[crt(X2[i][j], X13[i][j]) for j in range(9)] for i in range(9)]

plain = []
for b in range(0, len(letters), 9):                       # 513 blocks, ECB
    c = letters[b:b+9]
    plain += [sum(c[i]*X[i][j] for i in range(9)) % 26 for j in range(9)]
```

Checkpoint: `mod2 rank=9 consistent=True`, `mod13 rank=9 consistent=True` — the known-plaintext
system has a unique, consistent solution, so the cribs and the block size are both confirmed.

### Stage 3 — Decrypt and read the flag

Mapping the recovered letters back onto the original casing and leaving every non-letter byte
untouched gives clean English across all 513 blocks (`decrypted_chars=5574`). Re-encrypting with
`K = X^-1 mod 26` reproduces the handout byte for byte.

Checkpoint: the closing line decrypts to
"Did you use hill climbing to solve this? If you did, you probably wouldn't know that the flag is
... and all lowercase." So the plaintext is real and the flag is the `idk{...}` token sitting
inside it.

### Solver and verification

```
python3 solve.py uploads/ciphertext.txt
```

- stdout: the flag only (65 bytes, SHA-256 `68c7c367520f27a3ad351463137195988a11a5b000138baa92e5961ba4d7e1bb`).
- stderr: `letters=4617 blocks=513 remainder=0`, `mod2 rank=9 consistent=True`,
  `mod13 rank=9 consistent=True`, the 9x9 matrix, `decrypted_chars=5574`.
- Runtime ~0.05 s, Python 3 stdlib only. Exit code 0.
- Handout fingerprint: `ciphertext.txt` SHA-256 `0cc0570468688c400d814ffff62b86d6ac793d9d294a048bd102a0b3e49668ba`.

## Why it worked

- **The block size is the whole puzzle.** 4617 letters = 9 x 513 and every repeated 9-gram sitting
  at offset 0 mod 9 pinned the 9-letter ECB stride, which makes the cipher a plain linear system
  instead of a search problem.
- **Known plaintext beats hill climbing.** A 9x9 Hill cipher has 81 unknowns; 10 aligned blocks
  give 90 equations per modulus. Ten crib rows, not a single fitness evaluation.
- **Mod 26 needs care.** Solving separately mod 2 and mod 13 (both fields) and CRT-ing the results
  is what makes the inversion valid; doing naive elimination mod 26 would have hit non-invertible
  pivots.
- **The challenge title is the bait.** Hill climbing (the optimisation heuristic) has nothing to
  do with Hill's cipher — the intended "climb the hill" is finding the cribs in an essay you can
  read almost word for word from its own first line.

## Flag

```flag
idk{y0u_c4nt_u53_h1l1_c1imb1ng_f0r_h11l_c1ph3r_dd76d36d84555c79}
```
