# First_Cryptanalysis — session notes

## Handout
- `ciphertext.txt` — 628 bytes, ASCII. Two paragraphs of English-shaped text in a
  scrambled alphabet, last line ends with a `xxx{...}`-style token.
- Challenge page: 100 pts, author pork_roast/Highest-Climber.

## Timeline
- Description math first: 403291461126605635584000000 = 26!. Atbash = 1 fixed
  permutation, Caesar = 26 shifts → this challenge = general monoalphabetic
  substitution. Brute force off the table; the cipher preserves letter
  frequencies, so I went straight to a statistical attack.
- Plan: quadgram log-probability fitness + hill-climbing over key permutations
  (standard attack for this class; 628 B ≈ 496 letters is plenty of signal).

### Dead end — first climb converged to garbage (the important one)
- Hypothesis: climber + stats = readable English in a few restarts.
- Evidence: fitness came out at **-5731.5** total for 496 letters (**-11.6 per
  letter**; real English scores ≈ -4.5), output gibberish:
  `Ap-Bgisg, ai Acaj xazemxazgygai ais uegpnhnuemc, gh nozmi cmkacsms ...`
- Ruled out: the climber itself — the stats file keys are **UPPERCASE**
  (`TION`, `NTHE`, ...) while I scored lowercased text, so every quadgram
  lookup missed and hit the floor value. The climb was faithfully optimizing
  noise. Lowercasing keys at load time fixed it.

## Result
- Fitness after fix: -2220.2 total = **-4.48 per letter** → clean English.
- Plaintext: Al-Kindi, *Risala fi Istikhraj al-Kutub al-Mu'ammah* ("A Manuscript
  on Deciphering Cryptographic Messages") — the description of the very attack
  used to break it. Flag token in the last line (see writeup.md).
- Final solver (`solve.py`): takes the handout path as its only argument, flag
  on stdout, progress/key/fitness/fingerprint on stderr. Seeded (1337), 40
  restarts, ~16 s.

## Verification rerun (repo root)
```
$ python3 solve.py ciphertext.txt
[handout] 628 bytes read, 496 alphabetic characters
[stats] using local english_quadgrams.txt
[climb] best fitness -4.4763 per letter after 40 restarts
[key]   cipher->plain: oqlhamgkfcirsbdtupnjvwzyex
[plain] sha256=8021bec91462d17406a85c2f2143aca2298a73d49ad754308fcfefcdc3966999
```
- Ran twice: stdout+stderr byte-identical (seeded).
- Cipher letters `w` and `z` never appear in the handout → their images in the
  key are arbitrary and vary between runs; decrypted text is unaffected
  (byte-identical to the first session run).
