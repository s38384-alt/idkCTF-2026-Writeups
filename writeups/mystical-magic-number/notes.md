# Notes — Mystical Magic Number

Working notes behind `writeup.md`. Facts carried over from the
solve/writeup drafting; keep dead ends, they are the useful part.

## Metadata snapshot

- Category: Crypto · Points: 100 · Solves: 305
- Author: Anna · writeup by Zir (PJSEC)
- Flag format: `idk{...}` (exact flag only in `writeup.md` Flag section
  and `data/challenges.json`)
- Style chosen: dossier — charset/rejection analysis, then decode

## Timeline

- First checks: lengths and distinct-symbol counts for both files
  (secret.txt: 311 chars / 66 symbols; glevwix.txt: 67 / 67;
  union 67; `=` appears 6 times in secret.txt).
- Dead end: standard Base64 — ruled out by `-`, `_`, `~` outside the
  alphabet and six mid-string `=` (padding is trailing only).
- Dead end: repeating XOR with glevwix.txt (forward/reversed) —
  printable ratios 0.614 / 0.637, no readable text.
- Checkpoint: glevwix.txt is exactly the 67-symbol union with no
  repeats, i.e. a permutation → digit values 0..66, base 67.
- Decode: big-endian accumulation `n = n * 67 + digit`; readable
  English confirms alphabet order + endianness.
- Verification fingerprint: decoded length 236 characters;
  SHA-256 of decoded bytes recorded in `writeup.md`.
