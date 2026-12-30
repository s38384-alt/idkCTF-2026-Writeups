# Multiple_Ciphers — my notes

## Initial data

- Handout page: **Multiple_Ciphers**, Crypto, 100 pts, by pork_roast/Highest-Climber.
- Description: "Instead of just having one cipher, let's have multiple!"
- Single attachment `ciphertext.txt`, 432 bytes (431 characters — one of them is
  multi-byte), sha256 `659d1f4ddf806a4f54fd36826f1fb4aac58aeba0614eb6ad4e7ee267013a10fb`.
- Flag format on the platform: `idk{...}`.

Contents (3 lines: two paragraphs, then a Q/A + token):

```
Mym Xseorèpx tqrrcb mw t dmvrmn sd xektindmrz rtrrylirbt bghr ewmgx i uopsiq ...
Prap'd rrer dvg rbcdxc miqeuw? Xs rkzkmc usxl myqu pjkk rafcir: gno{qN1k1X13_...
```

## Observations while poking at it

- Text keeps spaces, capitals after periods, `'` in `Prap'd`, `?`, `:`, `.` →
  word lengths and punctuation are original, so this is a substitution-family
  cipher, not a transposition, and spaces are not enciphered.
- Digits, `_`, `{`, `}` inside the token are unchanged → only letters move.
- There is a single accented character: `Xseorèpx` (2nd word). Uppercase/lowercase
  follows normal sentence case, so case is preserved too.
- 58 whitespace-separated tokens, 334 ASCII letters (+1 accented letter).
- Letter frequency of the whole file is flat-ish and `r` is far too frequent
  (30 hits, 9%) for English → not a simple substitution.

## Things I tried and what killed them

1. **Monoalphabetic substitution.** Killed by the one-letter words: the text has
   `t`, `i` and `e` as standalone words, English only has `a` and `I`.
   → three different shifts at once, so position-dependent.
2. **Per-word Caesar** (the many in-word double letters — `tqrrcb`, `tokkmlxu`,
   `pjkk`, `gcgkctscc` — made this look plausible). Brute-forced 26 shifts for
   every word: long words had no English candidate at all, `tqrrcb -> []`, same
   for most tokens. Discarded.
3. **Straight Vigenère, period 9.** Column IC spikes at 9, and decrypting 9
   columns gave `trickykee` → readable text, but every single error was off by
   exactly 6 and always in the 9th column. Classic "my period is a divisor"
   smell, so 9 was a red herring for the true 18.
4. **Column stats polluted by the accented letter.** My first pass collected all
   `isalpha()` characters into the analysis stream, so `è` shifted the column
   alignment by one from position 8 onwards (`period-18 consistent: False`).
   Collector fixed to `ch.isascii() and ch.isalpha()` → the derived shift stream
   became perfectly periodic and every column looked English.

## Timeline / commands

1. `file`, byte/char count, `repr()` of the file → noticed `è` (`\xc3\xa8`).
2. Frequency + index of coincidence over all letters: IC ≈ 0.044 (English 0.065,
   random 0.038) → polyalphabetic confirmed.
3. Column IC for periods 1..30 → `9:0.067`, and again at its multiples
   `18:0.064`, `27:0.064`. Period is 9 *or* a multiple.
4. Per-column chi-square (Caesar shifts vs English letter frequencies) at
   period 9 → key `trickykel`, one column clearly inconsistent.
5. Same at period 18 → `irickykeytrickykee`, i.e. 17 of 18 letters right, and
   the obvious word `trickykey|trickykee` visible.
6. Small word-list descent over the key (maximise share of dictionary words in
   the decryption) → exact keystream `trickykeytrickykee`, 54/77 tokens are
   dictionary words, remaining 23 are `Vigen`, `polyalphabetic`,
   `cryptanalysis` and the leetspeak flag body.
7. Full decrypt: perfect English prose describing the Vigenère cipher, then
   "No tricks with this flag though: " + the flag.

## Misc

- The keystream is `trickykey` with the last letter alternating y/e over an
  18-letter cycle — matches the author's "tricky key" joke and the "no tricks
  with this flag" line (the token only needed the same Vigenère pass, its
  digits/underscores/braces were never enciphered).
- Solver is `solve.py`, reads the handout path as `argv[1]`, flag on stdout.
- Flag recovered and copied into the writeup file (not duplicated here).
