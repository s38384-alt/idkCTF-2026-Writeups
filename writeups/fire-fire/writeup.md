# FIRE_FIRE
**Category:** Crypto
**Points:** 100
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** `file`, `cat`, Python 3 (`solve.py` with an embedded English trigram table)
**Original challenge description:** Torches, torches on either side. A total of 12 I can see reside.

## Challenge
The handout is one plain-text file made of punctuation and digits. There are no letters at all,
and the only digits are 1 through 6. Most digit runs are long, and the last line has curly braces
and underscores woven into the digits.

| File | Size | Observable contents |
| --- | --- | --- |
| `ciphertext.txt` | 1260 bytes | 3 lines (965 / 0 / 293 chars); spaces, `, . { } _ * !`, digits 1–6 only |

![FIRE_FIRE](assets/fire_fire_screenshot.png)

## What I tried
First I ran `file ciphertext.txt` and `cat ciphertext.txt`. It was ASCII text with even-length
digit runs separated by spaces and punctuation, using only digits 1–6. Splitting every run into
pairs gave 569 pairs and 35 distinct symbols; six digits give 36 possible pairs, so the natural
reading was a 6×6 grid with one pair per character. The first line (442 pairs, 25 distinct) had
a clean English frequency profile — `22` appeared 53 times (12.0%), followed by `16 32 14 11 33` —
so it was enciphered English prose, while the last line (127 pairs, 30 distinct) carried the flag.

I tried pulling a ready-made English quadgram table off GitHub instead of building statistics
myself; the response was `404: Not Found`, so that shortcut was out and I built the statistics
from a local English corpus. My first solver run then stopped at `FileNotFoundError: 'big.txt'`
because the corpus was not yet in place; that ruled out the run, not the approach, so I fetched
the corpus and reran.

I tried shrinking the language model to keep `solve.py` compact, using only the top-N most common
n-grams. Convergence fell apart: `N=1000: converged 0/4 seeds`, and even the better trigram
variant gave `top 2000 trigrams: converged 3/6`. That ruled out truncated tables, so I kept the
full 26³ trigram table quantized into the solver.

Once the plaintext was readable, I tried explaining the trailing hex chunk as a hash prefix of
the leetspeak phrase (MD5, SHA1, SHA256): none matched `e9773ab1`. That ruled out a derivable
checksum; the chunk is simply part of the flag text and is copied verbatim from the ciphertext.

## Solution

### Stage 1 — Treat every digit pair as one symbol
I split each digit run into two-character pairs and kept the punctuation between runs. The prose
line used only 25 of the 36 possible pairs, matching an English cryptogram with one letter absent;
the ten pairs that appeared exclusively on the flag line were `53 54 55 56 61 62 63 64 65 66`.
That confirmed the 6×6 structure and separated the substitution target (prose) from the extra
symbols used only in the flag (digits).

### Stage 2 — Recover the letter mapping from the prose
I mapped the 25 prose symbols to letters ranked by English letter frequency and refined the
assignment with a hill-climb scored on English trigram log-probabilities. Each step swaps two
letters and keeps the swap only when the total score improves, with a handful of shuffled
restarts from the same frequency-based start:

```python
for _ in range(20000):
    a, b = rnd.sample(range(nsym), 2)
    cur[a], cur[b] = cur[b], cur[a]
    s = score(decrypt(cur))
    if s > cs:
        cs = s
        if s > best_score: best_score, best = s, dict(cur)
    else:
        cur[a], cur[b] = cur[b], cur[a]
```

The best run decoded the prose cleanly: `THEPOLYBIUSSQUARE,SOMETIMESCALLEDTHEPOLYBIUSCHECKERBOARD,
ISASYSTEMOFENCODINGDEVELOPEDBYTHEANCIENTGREEKINVENTORSCLEOJENUSANDDEMOCLEITUS...` — and went on
to describe signalling with torches. So the plaintext literally names the cipher: a Polybius square.

### Stage 3 — Rebuild the square and read the flag line
With the pair→letter mapping fixed, I placed each letter at (row, column) = (first digit, second
digit). That gave a 6×6 square containing A–Y plus ten empty cells:

```text
I K N O W T
H E P L Y B
U S A C D F
G ? M Q R V
J X 0 1 2 3
4 5 6 7 8 9
```

Cell `42` is `Z`, which never occurs in the handout. The ten pairs seen only on the flag line
are exactly ten grid cells, so they are the digits 0–9 in coordinate order:

```python
digit_cells = [f"{r}{c}" for r in range(1, 7) for c in range(1, 7)
               if f"{r}{c}" in set(pairs_of(flagline)) - set(sym)]
for p, d in zip(digit_cells, '0123456789'):
    square[p] = d
```

Decoding the last line with the completed square gave:
`THEORIGINALWAS5BY5BUTTHISONEIS6BY6.THEFLAGISIDK{...},ALLLOWERCASEAND8*8CHARACTERSLONG!`
The body is leetspeak for "26 LETTERS AND 10 NUMBERS MAKE 6 TIMES 6" followed by a 16-character
hex suffix. That confirmed all 36 cells are accounted for — 26 letters and 10 digits — and the
lowercase flag is 64 = 8×8 characters long.

### Solver and verification
Run from the repo root with the handout as the only argument:

```sh
python3 solve.py ciphertext.txt
```

stdout carries only the flag; stderr carries the recovered square, the decoded flag line, and the
flag length. A rerun reproduced the same square and the same flag deterministically:

```text
recovered square:
I K N O W T
H E P L Y B
U S A C D F
G ? M Q R V
J X 0 1 2 3
4 5 6 7 8 9
decoded flag line: THEORIGINALWAS5BY5BUTTHISONEIS6BY6.THEFLAGISIDK{...},ALLLOWERCASEAND8*8CHARACTERSLONG!
flag length: 64
```

Decoded flag length: 64 characters. SHA-256 of the final flag:
`80672cd80735b48cad61b318f1a9143f1b1a51ab92d5fc654be871979c82b520`.

## Why it worked
- Even-length digit runs over the alphabet `1–6` give 36 = 6×6 possible pairs, so the ciphertext
  splits into fixed-width symbols rather than a stream of decimal numbers.
- The prose line is ordinary English with 25 distinct symbols; a frequency-seeded trigram
  hill-climb recovers the substitution without needing to know the keyword or the cell order.
- The decoded prose names the Polybius square, which tells me pair `rc` is row `r`, column `c`
  — that, not a keyword alphabet, is the key to the square layout.
- The ten pairs unique to the flag line fill the ten digit cells, so no guessing is needed for
  the 0–9 part of the square, and `Z` stays unused throughout.

## Flag
```flag
idk{26_l3t7er5_4nd_10_numb3r5_m4k3_6_t1me5_6_e9773ab1edd0fc515b}
```
