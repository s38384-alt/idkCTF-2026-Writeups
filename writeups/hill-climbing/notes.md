# Hill_Climbing — notes

## Initial data

- Challenge: Hill_Climbing, 200 pts, created by pork_roast / Highest-Climber.
- Description: "Will a hill climbing algorithm crack the Hill cipher? Go climb the hill to find out!"
- Handout: `ciphertext.txt` — 5574 bytes, 20 lines, ASCII only, 73 distinct bytes.
- Letters only: 4617 = 9 * 513. Non-alpha characters (spaces, punctuation, digits, `{ } _`) kept in place, case kept on the letters.
- Flag format implied by the text itself: `idk{...}` (seen in the last line of the handout).

## Observations

- Ciphertext opens `Wfl Jxbz yzerfa on k lygrlhnmobc qdgkmaqthjwp jvnlkp ...`.
  Reading it as "The Hill cipher is a polygraphic substitution cipher ..." gives 9-letter blocks
  `wfljxbzyz` / `erfaonkly` / `grlhnmobc` / `qdgkmaqth` / `jwpjvnlkp`.
- Index of coincidence over the 4617 letters: 0.0384 (random ~0.0385, English ~0.0667).
  Top counts are flat: f 195, q 195, g 192, p 190, v 190, y 187.
- Repeated 9-grams: 9 distinct ones, 19 occurrences, *all* at offsets 0 mod 9.
  `wfljxbzyz` @ 0, 1314, 3474 (blocks 0, 146, 386).
  Context: `wfljxbzyz` + `erfa` / `apfv` / `shci` — same first 9 letters, diverges at the 10th.
- Letters around the `1929` sentence: `wasintrod ucedinbyt heamerica nmathemat icianlest`.

## Timeline / commands

1. Sized the handout, counted letters, factored 4617 -> 9 * 513.
2. Repeated n-gram / IC scan (`n=2..9`) to look for period alignment.
3. Checked repeated 9-gram contexts + 1-letter words (`a`, `I`) to pin the 1929 sentence alignment.
4. Built 10 crib blocks (0-4 and 14-18), solved `C * X = P` mod 2 and mod 13 with Gaussian
   elimination: rank 9/9, consistent for both.
5. CRT-combined the two solutions into `X` mod 26, decrypted all 513 blocks, read the flag off the
   last line.

## Dead ends

- Single-letter frequency attack: IC 0.0384 ~ random, flat top counts -> the 9x9 matrix mixes every
  letter of a block, so letter stats are gone.
- Treating repeated 9-grams as a key-period signal (Vigenere style): every repeat sits at 0 mod 9,
  i.e. it is the ECB block boundary, not a key length.
- Block size 3 with the same cribs: overdetermined system came back inconsistent (rank 3/3,
  consistent=False) -> block is not 3.
- 1-letter words as a crib: the single-letter `k` / `a` / `I` positions line up with the plaintext
  reading, useful as a sanity check but not enough to solve anything alone.
