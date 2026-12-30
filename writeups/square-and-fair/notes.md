# Square_and_Fair — session notes

## Initial data
- Handout: `ciphertext.txt`, 612 bytes ASCII, sha256 14d17cda2ab773d8885acef3a30a2909f7dda9aa13526acd77672b549cdca295
- 3 paragraphs of lowercase text, spaces/punctuation intact, alphabet a–z mixed with 0–9
- ends with a token `ebp{t0s4r6yo_...}` — clearly the encrypted flag
- prompt: "Who doesn't like squares? The bigger, the better!"

## Observations / timeline

1. Alphabet = 36 symbols (26 letters + 10 digits). 36 = 6² → "the bigger, the
   better" smells like a 6×6 variant of a classic square cipher.
2. Word spacing/punctuation preserved → plaintext-structural info survived.
   But three DIFFERENT one-letter "words" (`s`, `m`, `x`) kill monoalphabetic
   substitution (English has only a/I) → not simple substitution.
3. Title → Playfair pun. Decisive structural test: Playfair ciphertext can
   never contain a doubled symbol inside a digraph under the true pairing.
   Alnum stream = 504 chars → 252 digraphs at even/odd offsets:
   - pairing (2k, 2k+1): 0 doubled digraphs  ✓
   - offset pairing (2k-1, 2k): 6 doubled digraphs ✗
   → 6×6 Playfair, digraphs aligned even/odd across the whole stream,
     spaces/punct occupying plaintext positions.
4. Planted word-length-aligned cribs (classic Playfair intro text):
   - `vgf lwi0rsxe bxlcne` = "the playfair cipher"
   - `uh2fmlog cz bjuekri vjmikq1gmf ue 2765` = "invented by charles wheatstone in 1854"
   - `ql wqlri xkq murf oenr tefb tps3mxse, vjf tenrnloc xkq aio` = "it takes its name from lord playfair, who promoted its use"
   - `lcn levdfe fmbe0kkq wxseq re djumsglfer, ...` = "the cipher encrypts pairs of characters, ..."
   Cross-checks: (t,h)→(v,g) from "the" and independently "this"; (t,s)→(k,q)
   from "wheatstone" and "encrypts". Cribs confirm each other.

## Dead ends
- Keyword squares (`playfair`, `wheatstone`, `squareandfair`, `fairplay`, ...,
  digits first/last): best `squareandfair` satisfied only 4/47 constraints →
  no keyword square.
- First crib set contained two guessed words that were WRONG:
  `umc`="was", `1rx'h`="don't". Constraint conflict output:
  `CONFLICTS: [(('i','r'),('l','n'),('s','e')), (('f','a'),('m','x'),('t','e')), ...]`
  → corrected to "and" / "you'd"; all conflicts vanished.
- Annealing at low temperature (crib weight 200): plateaued
  `BEST score=5044.18 cribs=32/42` — readable-ish but broken.
- Greedy weight 1000 with T0=40: 37/42 — temperature too low to cross valleys.

## Path to the flag
5. Rebuilt annealer scoring (weight 1000·cribs + English quadgrams from
   Gutenberg corpus) with hotter schedule T0=700 → T1=0.3, 2M steps/restart:
   `restart 20: score=35385.2 cribs=39/42` → body fully readable:
   "...playfair and i love squares, but i bet you'd like this lowercase flag
   more than anything else: ..."
6. Planted the entire body as known plaintext → 447/504 chars known →
   124 unique digraph constraints, zero conflicts. Recovered square satisfies
   124/124. Probe: no single symbol swap preserves all 124 constraints.
7. "Clean keyword square" reconstruction (unshifted digit rows yz0123/456789
   combined with the annealer's letter rows) → `violations=16` → wrong variant;
   the annealer's rows were cyclically shifted versions.
8. Wrote exact solver (`solve.py`): every constraint is a set of row/column
   equality relations (rectangle) plus row/col successor offsets (same-row /
   same-column cases). Union-find over (axis, symbol) atoms with backtracking
   over the 3 cases per constraint, injectivity of (rowGroup, colGroup) cells
   as pruning → partitions → complete fragments to 6×6 bins → order groups by
   the successor offsets → verify all 124 constraints. Solves in ~0.06 s.
9. Symmetry discovered: a uniform rotation of every row (or every column) of
   the square is the SAME cipher — 36 equivalent squares. Canonical form =
   the one with digits 0–9 in order:
   `sixqua / refonm / bcdghj / klptvw / yz0123 / 456789`
10. Verification: re-encrypting the recovered plaintext reproduces the
    ciphertext exactly; solver stdout byte-identical across runs.

## Result
Flag recovered (64 chars, sha256 80bbc8baddc79df956c6b99012ec9ac673741cef4ce72ac4a9f7599cff9d4ff5) —
see the flag block at the end of `writeup.md`.
