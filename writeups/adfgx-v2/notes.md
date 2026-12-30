# ADFGX_V2 notes

## Initial data
- Challenge page: `ADFGX_V2`, 200 points, author `pork_roast/Highest-Climber`.
- Description: "We got an update in a record breaking 3 months! Unfortunately, it got broken in another record breaking 26 hours!"
- Handout: `ciphertext.txt`, 3320 bytes.
- After removing separators, the stream has 3018 letters over `ADFGVX`.
- Letter counts in the stripped stream: A 723, D 672, F 619, G 566, V 312, X 126.
- The file contains 302 separator characters in total: spaces, newlines,
  punctuation, braces, underscores, and one question mark.
- Even stream length means the fractionated plaintext should have
  3018 / 2 = 1509 symbols.

## First observations
- The alphabet and even length fit ADFGVX: 6x6 fractionation square plus
  columnar transposition.
- The key length was not obvious from IoC alone. Longer searches peaked
  around L=23 (IoC 0.0555) and L=29 (IoC 0.0499), still weaker than a clean
  English signal.
- Early decodes became readable but kept making the same kinds of errors,
  which suggested a structural mistake rather than random square noise.

## Timeline
1. Counted the handout and stripped it to the 3018-letter ADFGVX stream.
2. Searched columnar key lengths by IoC, then tried square/order hill
   climbing. The best early text was readable with errors and scored
   -8689.7.
3. I spent too long on local square swaps around that early decode.
   The diagnostic that changed the direction was column matching:
   columns 5..12 matched the expected columns 9..16, i.e. the middle block
   of the order was rotated by 4.
4. I annealed the column order against the expected ADFGVX opening. The
   runs converged to the same length-23 order:
   `[0, 13, 4, 16, 22, 11, 14, 3, 12, 6, 15, 7, 5, 8, 19, 21, 2, 18, 1, 20, 9, 10, 17]`.
5. With that order fixed, I re-solved the square. Dates and the explicit
   digit sequence in the text pinned the ambiguous digit cells.
   Final square rows (coordinates A,D,F,G,V,X):
   `IDONTK`, `WHCALP`, `BEUSFG`, `JMQRVX`, `YZ9876`, `543210`.
6. Round-trip check: fractionating the 1509-character decode with the
   inverse square and transposing with the recovered order reproduced the
   ciphertext stream exactly, case-insensitively.
7. Checked the braced tail separately. Direct pair decoding of the last
   100 braced letters began `SCEOSSNLND...`, and standalone detransposition
   searches stayed unreadable, so the tail was not an independent cipher.
8. Checked separate encryption for the prefix. Detransposing only the
   first 2918 letters against the article reached only 163/1459 matches,
   while the full stream matched 1509/1509. One whole-message
   transposition was confirmed.
9. Noticed the formatting invariant: every separator in the handout occurs
   after an even number of ADFGVX letters. Reinserting separators every
   two decoded symbols restored the spaced/punctuated plaintext.
10. Verification decode: stripped length 1509, SHA-256
    `6c542e91ad872fd352c1f7e94f3b5230c84619e317fc968d7fd95b2c6fb57b25`;
    formatted length 1811, SHA-256
    `56d231a6207494a2ea2285615f399b43a3c1f2c41423962c3797695de034846c`.

## Commands used
- `python3 deep_order.py` — deeper IoC/order searches for L=23/L=29.
- `python3 anneal_exp.py` — column-order annealing against the
  expected opening; produced the corrected order.
- `python3 resolve_square.py` — re-solved the square with the
  corrected order.
- `python3 solve.py ciphertext.txt` — verification rerun; flag on stdout,
  diagnostics on stderr.

## Dead ends
- Local square swaps around the first readable decode: still error-prone,
  ruled out by the rotated middle-block diagnostic.
- Braced last-100-letters as a standalone cipher: direct decode began
  `SCEOSSNLND...`, ruled out.
- Separate transposition for the first 2918 letters: best match 163/1459,
  ruled out against the full-stream 1509/1509 match.

## Checkpoint
The recovered decode is a coherent ADFGVX article. Restoring the preserved
formatting gives ordinary sentences and punctuation, and the final
formatted token is the flag source used by the verification solver.
