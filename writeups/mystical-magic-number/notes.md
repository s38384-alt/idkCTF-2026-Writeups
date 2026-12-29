# Mystical Magic Number — notes

## Challenge initial info

- Challenge: **Mystical Magic Number**
- Category: `crypto`
- Points: 100
- Author: Anna
- Handouts: `secret.txt` (311 bytes) and `glevwix.txt` (67 bytes), both printable
  ASCII.
- Original description, verbatim from the supplied screenshot:

  > I made an application for certain powers to a certain
  > Mason. He told me he accepted my application but
  > wanted to test me, and sent this strange file.
  >
  > No clue what to do with it!
  >
  > ...huh? What's this? Another file? Maybe I could use
  > it in decoding his message

## Approach

- `secret.txt` has 311 characters and 66 distinct symbols; `glevwix.txt` has 67
  characters and 67 distinct symbols. Their union has 67 symbols, and
  `glevwix.txt` supplies `E`, which is absent from `secret.txt`.
- `secret.txt` contains six `=` characters. Standard Base64 is ruled out because
  its alphabet and trailing-only padding do not match.
- Dead end: repeating XOR with `glevwix.txt`, forward and reversed. Printable
  ratios were 191/311 = 0.614 and 198/311 = 0.637; neither output was readable.
- Dead end: ASCII-sorted and seed-11377-shuffled 67-symbol alphabet orderings.
  Printable ratios were 0.386 and 0.377; neither yielded the readable message.
- Alternative digit directions with the file's alphabet: little-endian digit
  accumulation had printable ratio 0.424; the reversed alphabet had 0.343.
  These variants were rejected after inspection.
- Checkpoint: `glevwix.txt` is a 67-character permutation of the complete
  67-symbol union, so its positions are digit values 0–66 and the base is 67.

## Solution and verification

- Kept approach: use `glevwix.txt` as the base-67 digit table. Number its
  characters 0 through 66 in file order, then accumulate each digit of
  `secret.txt` with `n = n * 67 + digit` and write the integer as big-endian bytes.
- The decode produced readable English. The decoded message is 236 characters;
  UTF-8 SHA-256 is
  `3833f82c72685fc92cc978e8ae41ec25604b82ad16400759052123e9fd21d346`.
- The complete text is:

  ```text
  You thought I'd actually accept your pathetic application? Think again! I'd be surprised if you even managed to decode this; you don't seem like the type who knows much. Even if you did, I don't want you. idk{cuSt0m_ch4r53t_n_b4s3_ftw!}
  ```

## Flag submitted

```flag
idk{cuSt0m_ch4r53t_n_b4s3_ftw!}
```