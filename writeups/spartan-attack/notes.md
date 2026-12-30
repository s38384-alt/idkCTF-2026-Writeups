# Spartan_Attack — notes

## Initial data

- Challenge: `Spartan_Attack`, 100 points, author `pork_roast/Highest-Climber`.
- Description: "Do you like anagrams? The Spartans sure did!"
- Handout: `ciphertext.txt`, 561 bytes, one line, no trailing newline.
- Observable contents: mixed-case letters, digits, and `. , ! _ { }`.
  No spaces anywhere in the file.
- Screenshot: challenge page as supplied.

## Observations

- Letter frequencies look like ordinary English (`e` most common, then
  `t`, `a`, `s`, `r`, `i`), not like a substitution cipher.
- That points to a transposition: letters are reordered, not replaced.
- "Spartans" + "anagrams" points to the Spartan scytale: write a message
  across a rod, unwrap the strip, and the letters come out scrambled.
- 561 = 17 x 33, so a rectangular grid with 17 columns is a candidate.
- Uppercase `X` appears 9 times, all at the end after decoding, which
  fits scytale padding to fill the final row.

## Checks

- `cat ciphertext.txt` / `wc -c ciphertext.txt` — confirmed 561 bytes.
- Counted character frequencies — English-like, no substitution signal.
- Brute-forced scytale rod sizes, filling column-by-column and reading
  row-by-row, scoring common English fragments (`the`, `and`, `ing`, ...).
- Wrong keys gave gibberish, e.g. key 16 and key 18 (see writeup).
- Key 17 gave readable English starting with the scytale description.
- Decoded text ends with a flag-shaped string followed by 9 `X` padding
  characters. Stripping the padding leaves 552 characters.

## Commands

```bash
cat ciphertext.txt
python3 solve.py ciphertext.txt
```

`solve.py` prints the flag on stdout and diagnostics on stderr.
