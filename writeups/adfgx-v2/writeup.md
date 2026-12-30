# ADFGX_V2
**Category:** Cryptography
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3 standard library
**Original challenge description:** We got an update in a record breaking 3 months! Unfortunately, it got broken in another record breaking 26 hours!

## Challenge
One text handout containing a long stream over the six letters
A, D, F, G, V, X, grouped by spaces and ordinary punctuation.

| File | Size | Observable contents |
| --- | ---: | --- |
| `ciphertext.txt` | 3320 bytes | Lowercase ADFGVX letters with spaces, punctuation, and one braced tail segment |

![Challenge](assets/adfgx_v2_screenshot.png)

## What I tried
The first part was to check the shape of the handout. Stripping separators left
3018 ADFGVX letters, so the fractionated stream had the right parity for
1509 plaintext symbols. That pointed to a normal ADFGVX structure: a 6x6
fractionation square followed by columnar transposition.

So the stream length was consistent, and I focused on the square/order pair.

My first dead end was trusting weak IoC peaks and then polishing the square
with local swaps. Even a longer search only reached IoC 0.0555 at key length
23, and the best early decode still had score -8689.7 with visible errors.
The decisive diagnostic was that columns 5..12 matched the expected columns
9..16, so the middle block of my column order was rotated. That confirmed
the square swaps were the wrong place to keep pushing.

I also checked whether the braced tail was a standalone miniature cipher.
Pair-decoding its last 100 letters directly began `SCEOSSNLND...`, and a
standalone detransposition search stayed unreadable. That ruled out treating
the tail as independent ciphertext; it belonged to the full 3018-letter stream.

Finally, I tested separate encryption for the article prefix and the tail.
Detransposing only the first 2918 letters against the article reached only
163/1459 matches, while the full stream later matched 1509/1509. That
confirmed there was one transposition over the whole handout.

## Solution
### Stage 1 — fixing the column order
With the key length looking like 23, I annealed the column order against
the expected opening for an ADFGVX article. The seeds converged to the same
order, and the start of the text snapped into place.

So the main early error was a rotated middle block in the transposition
order, not a handful of bad square cells.

### Stage 2 — resolving the fractionation square
Once the order was fixed, I re-solved the 6x6 square by quadgram scoring.
Most cells fell out immediately; the remaining digit-labelled cells were
pinned by hard contexts in the article, including dates and the explicit
digit sequence.

That confirmed a clean 1509-character decode beginning `THEADFGVX...` and
ending with the words `...FLAG IS` before the final token.

### Stage 3 — restoring the preserved formatting
The last insight was in the handout layout. Every separator occurred after
an even number of ADFGVX letters, exactly where a fractionated plaintext
character would finish. Reinserting those separators into the decode
restored normal spaces and punctuation, including parentheses around dates
and the colon-separated alphabet list. The braced tail formatting was part
of that original formatted plaintext.

```python
stream = ''.join(c.upper() for c in raw if c.upper() in 'ADFGVX')
plain = detranspose(stream, ORDER, 23)
decoded = ''.join(SQUARE[plain[i:i+2]] for i in range(0, len(plain), 2))
formatted, chars, seen = [], iter(decoded), 0
for ch in raw:
    if ch.upper() in 'ADFGVX':
        if seen % 2 == 0:
            formatted.append(next(chars))
        seen += 1
    else:
        formatted.append(ch)
flag = re.search(r'IDK\{[^}]+\}', ''.join(formatted)).group(0).lower()
```

So the flag punctuation was recovered from the formatting invariant, not
from decoding the braced block on its own.

### Solver and verification
Run from the repo root with the handout in place:

```bash
python3 solve.py ciphertext.txt
```

Stdout contains only the flag. Stderr contains the stream, decoded, and
formatted lengths plus SHA-256 fingerprints for the verification decode:
decoded length 1509, SHA-256
`6c542e91ad872fd352c1f7e94f3b5230c84619e317fc968d7fd95b2c6fb57b25`;
formatted length 1811, SHA-256
`56d231a6207494a2ea2285615f399b43a3c1f2c41423962c3797695de034846c`.
My rerun exited 0 and the stdout matched the flag block below.

## Why it worked
- The even-boundary separator pattern preserved the plaintext formatting,
  which carried the exact flag punctuation.
- Column-order diagnostics localized the early decode failure to a rotated
  middle block instead of endless square-cell swaps.
- Hard digit contexts fixed the ambiguous square cells that quadgram score
  alone left unstable.
- The full-stream test matched 1509/1509 symbols, ruling out separate
  encryption for the braced tail.

## Flag
```flag
idk{d1d_y0u_501v3_7h1s_f45t3r_7h4n_th3_fr3nch?_20f57c21df8fc6df}
```
