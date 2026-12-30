# FIRE_FIRE — notes

## Initial data
- Handout: `ciphertext.txt`, 1260 bytes, ASCII text, a few very long lines.
- Observable contents: ASCII digit pairs separated by spaces/punctuation,
  digits 1–6 only, punctuation `, . { } _ * !`. No letters.
- Description: "Torches, torches on either side. A total of 12 I can see reside."
- 100 points, crypto. Author: pork_roast/Highest-Climber.

## Observations
- Every digit run has even length → split runs into pairs: 569 pairs,
  35 distinct. Six digits → 36 possible pairs = a 6×6 grid (Polybius-style).
- Prose (first line): 442 pairs, 25 distinct → English letters,
  one letter unused (Z). Most common pair ` 22` at ~12% (English "e").
- Flag line: 127 pairs, 30 distinct; 10 pairs appear only there:
  `53, 54, 55, 56, 61, 62, 63, 64, 65, 66`. Punctuation shows `{…}` with
  `_` separators and a trailing `*` / `!!`-style sentence ending.

## Dead ends
- Downloading a ready-made quadgrams table from GitHub returned
  `404: Not Found`; switched to building English statistics from a
  local corpus (`big.txt`) instead.
- First solver run failed with `FileNotFoundError: 'big.txt'` because the
  corpus was not yet in place; fetched the corpus and reran.
- Shrinking the language model (top-N quadgram / top-N trigram tables)
  broke convergence: `N=1000: converged 0/4 seeds` and
  `top 2000 trigrams: converged 3/6`. Kept the full trigram table.
- Guessing the trailing hex chunk as a hash prefix of the plaintext
  phrase with MD5/SHA1/SHA256: no match. It is only a suffix of the flag.

## Solve
- Hill-climbing substitution solver over the prose pairs, scored with
  English trigram log-probabilities (embedded in `solve.py`), frequency
  initialization plus shuffled restarts.
- Decoded prose explains the Polybius square → pairs are (row, column)
  coordinates of a 6×6 square.
- Rebuilt the square from the recovered mapping; the 10 pairs exclusive
  to the flag line map to digits `0–9` in order; Z does not occur.
- Flag line decodes to: "THE ORIGINAL WAS 5 BY 5 BUT THIS ONE IS 6 BY 6.
  THE FLAG IS IDK{…}, ALL LOWERCASE AND 8*8 CHARACTERS LONG!"
- Flag body is leetspeak: "26 LETTERS AND 10 NUMBERS MAKE 6 TIMES 6"
  followed by a hex suffix; lowercased flag length is 64 = 8×8.

## Commands
- `file ciphertext.txt`, `cat ciphertext.txt`
- `python3 solve.py ciphertext.txt` (flag on stdout, diagnostics on stderr)
