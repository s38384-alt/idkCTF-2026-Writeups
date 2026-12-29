# Notes — 😋 (crypto, 100 pts)

## Initial data
- Handout: `chall.png`, 716×656 RGBA PNG, 189,490 bytes.
- Visible text: three lines of prose and a 4-line hex block on the plate. Flag format `idk{original_text}`.

## Timeline

1. SHA-256 food brute force (about 250 foods, idk{} variants): no match. Sanity check: sha256("pancakes") does not start with the target prefix.
2. Truncated-hash check of each line against nltk words (sha256/md5/sha1): no match.
3. XOR, RC4, AES-ECB and AES-CBC with food-derived keys over the 32-byte ciphertext: no `idk{`.
4. Single-byte XOR (keys 0–255): no printable plaintext.
5. Byte-wise modular Vigenère with breakfast-themed keys, plus hex-digit rotation: no printable output.
6. Wider SHA-256 test (about 7.6k variants and about 107k two-word combinations): one single-word candidate matched the full 64-character digest.
7. Traced the match to a whitespace-split token "browns" with a trailing-s strip, a tokenization artifact in the candidate list rather than a deliberate hypothesis.
8. Wrote `solve.py`. Verified rerun: OCR reads 64 characters, the preimage is found, the flag is printed on stdout, and diagnostics go to stderr.

## Commands
- `python3 solve.py chall.png` → flag on stdout, `[diag]` lines on stderr.

## Notes
- The four hex lines are 17, 16, 16, and 15 characters long.
- The "hash browns" hypothesis is wrong; the match is the single word described above.
- The flag has not been submitted to the platform.
