# Hash Puzzles 3
**Category:** Crypto
**Points:** 400
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** gcc with OpenMP and OpenSSL, Python 3 with hashlib and collections
**Original challenge description:**

```text
Hash Puzzles 3
400 points · Zemi

Two was easy. How about three?

Find three distinct ASCII strings whose SHA-256 hashes share the exact same first 7 hexadecimal characters (28 bits).

Each string must have a specific prefix:
- red_<nonce>
- blue_<nonce>
- green_<nonce>

Each <nonce> must be a decimal integer between 0 and 9999999, inclusive, without leading zeroes.

Submission format
red_<nonce1>|blue_<nonce2>|green_<nonce3>

Rules
- All three SHA-256 digests must have identical first 7 hexadecimal characters.
- Hash each individual string separately.
- Do not include the | separator when hashing.
- The complete SHA-256 digests do not need to match.
- No leading zeroes in any nonce.

Example submission:
red_123|blue_456|green_789

This is not a valid collision.

Three messages. One fingerprint. Good luck.
```

## Challenge
Three different ASCII strings with decimal nonces from 0 to 9999999 and no leading zeroes. The 7-hex-character prefix (28 bits) must match across all three. Submission is `red_<n1>|blue_<n2>|green_<n3>`.

![](assets/hash_puzzles_3_screenshot.png)

## What I tried
First check: three colors, 28-bit prefix. A three-way match needs far fewer samples per color than a full scan, so I went for a sorted-bucket approach.

Dead end (packing bug): the first C version packed the nonce into the high bits of the sort key, so `qsort` ordered by nonce rather than prefix. The scan reported `buckets=29999997, multi=0`, which means every bucket had a single entry and no triple could be found. The first run printed `no triple collision found`.

Fix: put the 28-bit prefix in the high 32 bits, color in bits 24–31, nonce in the low bits (`prefix<<32 | color<<24 | nonce`). The rerun found a triple.

## Solution
### Stage 1 — index two colors, check the third
Index `red` and `blue` strings by their 7-hex prefix. For each `green` string, check whether its prefix appears in both indexes. Expected triples with 10^6 per color is about m³ / 2^56 ≈ 14.

Session answer (C, larger range): `red_9533849|blue_9688308|green_8549464`, shared prefix `0000d1b`.

Checkpoint: the three digests share `0000d1b`.

### Stage 2 — folder solver (Python)
The folder solver uses 10^6 nonces per color and returns the first triple it finds:

`red_147061|blue_280671|green_108489`, shared prefix `a30d022`.

Checkpoint: the solver asserts equal prefixes and three distinct strings.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: red_147061|blue_280671|green_108489
stderr: indexed 1000000 red and 1000000 blue strings
stderr: shared 7-hex prefix: a30d022
```

## Why it worked
- Indexing by prefix replaces a three-way search with lookups.
- Expected triples grow as the cube of the per-color count, so 10^6 per color is enough.
- Packing the prefix into the highest bits is what makes the sort group equal prefixes together. The packing bug showed what happens when it is wrong.

## Flag
```flag
red_147061|blue_280671|green_108489
```
