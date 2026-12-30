# Laurel_Wreath — notes

## Challenge page

- Title: `Laurel_Wreath`
- Points: 100
- Author: pork_roast/Highest-Climber
- Description: "I remember seeing a laurel wreath somewhere. Who wore it?"
- Supplied screenshot copied byte-for-byte as
  `laurel_wreath_screenshot.png`.

## Handout

- File: `ciphertext.txt`
- Size: 65 bytes (`wc -c`); `file` reports ASCII text.
- Contents: one line, 64 visible characters plus a trailing newline:

```text
lgn{1_V4z_Mxo1x5_F4h5du_z1Wk_7kH_o4xu31_zu3d7k!_2d1i96hegd3g4f6}
```

- Observable structure: flag-like `{`/`}` framing, underscore-
  separated chunks, digits and `!` inside chunks, mixed-case
  letters. The intact separators suggested a letters-only
  transform.

## First checks

- `cat ciphertext.txt` confirmed the single line above.
- `wc -c ciphertext.txt` gave 65 bytes.
- `file ciphertext.txt` gave ASCII text.
- Because braces, underscores, digits, and `!` were already in
  sensible positions, I favoured a cipher acting on letters
  only over one shifting every printable character.

## Exploratory Python pass

In one Python 3 pass I enumerated letters-only Caesar shifts
(all 26), Atbash, all printable-character shifts, an
alphanumeric (base-36) shift, and affine keys scored by plain
common words.

Decisive and ruled-out outputs:

- Printable-character shift sample (shift 62):

  `LGN[o?6rZ?-XOoXs?&rHsDU?Zo7K?uK(?OrXUqo?ZUqDuK_?pDoIwtHEGDqGrFt]`

  Framing and separators were destroyed, so this family did
  not fit the handout structure.

- Atbash:

  `otm{1_E4a_Ncl1c5_U4s5wf_a1Dp_7pS_l4cf31_af3w7p!_2w1r96svtw3t4u6}`

  Framing survived but no readable words appeared, so Atbash
  was ruled out.

- Affine brute force with plain common-word scoring: best
  score was a single hit, still gibberish, e.g.
  `rsb{1_P4j_Wzg1z5_N4x5dk_j1Um_7mX_g4zk31_jk3d7m!_2d1c96xisd3s4n6}`.
  Plain-word scoring turned out to be a poor fit because the
  eventual plaintext uses leet digits.

- Letters-only Caesar enumeration: the +23 forward shift of
  the ciphertext (equivalently −3) was the only readable
  line. It yields a leet sentence naming Julius Caesar as the
  wreath wearer. All other shifts gave gibberish chunks.

## Reading the decoded text

- A letters-only Caesar shift leaves digits, punctuation, and
  case unchanged.
- For readability only, the digits interpret contextually as
  leet: `1` = I/L, `4` = A, `5` = S, `3` = E, `7` = T.
- The exact decrypted text keeps those digits, its mixed
  case, and its `!` as-is; normalising the leet would change
  the flag.

## Solver verification

- Command from a clean directory containing only the solver
  and handout: `python3 solve.py ciphertext.txt`
- Exit code 0; stderr empty; stdout one line (65 bytes
  including the newline); decoded length 64 characters.
- SHA-256 of the decoded flag without trailing newline:
  `afe11c9335d73ce084cfe9f7a54b26502a4e0b23e4ee083688b32c266c87b9dd`
- Re-encrypting the result with +3 reproduced the original
  ciphertext exactly.
- Running with no argument exits 2, writes nothing to stdout,
  and prints usage to stderr.
