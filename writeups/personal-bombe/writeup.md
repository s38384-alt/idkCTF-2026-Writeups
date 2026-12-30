# Personal_Bombe
**Category:** crypto
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** custom C hill-climbing engine ("personal bombe"), py-enigma, pure-python Enigma (`solve.py`), English quadgram/trigram statistics
**Original challenge description:** I just got my hands on a beautiful Enigma machine from a German army veteran. Unfortunately, half of the plugboard cables were lost over the years.

## Challenge

The handout is a single file, `ciphertext.txt` (3137 bytes). It is lowercase gibberish, but the
shape is unusual for an Enigma output: spaces, commas and periods are still in place, digits and
underscores survive, and one braced lowercase-alphanumeric token sits near the end. Whatever
encrypted it only touched the letters and pasted everything else back.

![](assets/personal_bombe_screenshot.png)

| handout | observable contents |
|---|---|
| `ciphertext.txt` | 3137 bytes, 2608 letters |
| | 431 spaces, 28 commas, 20 periods, 30 digits, 6 underscores, one braced token |

## What I tried

**A monoalphabetic reading.** Before believing in rotors, I threw a 200-restart substitution
hill-climb at the letter stream. Every restart came back gibberish, and the letter IoC was
0.0386 — English sits at ≈0.066, random at ≈0.0385. A flat periodic polyalphabetic cipher,
i.e. a real stepping-rotor Enigma.

> `IoC = 0.0386 (English ≈ 0.066, random ≈ 0.0385)`

**The CTF shortcut: rings = AAA.** I wrote a fast C Enigma engine (validated byte-exact against
py-enigma and against the real 1930 Enigma manual message) and brute-forced every rotor order
(I–V), start position and UKW (A/B/C) across 16 model variants — straight vs QWERTZ entry wheel,
stepping on letters vs all characters, several stepping styles — with an IoC scorer. Everything
came back flat at the random ceiling, so the cheap key space was empty under every simple model
variant.

> `16/16 variants: top IoC 0.0393 — flat`

**Rings = AAA even with cables.** Next, a plugboard hill-climb (Sullivan swap moves, trigram
score) over all 60 rotor orders × 26³ positions × UKW B/C. Calibrated on a self-made ciphertext
with a known key: true keys score ≈ −643, noise ≈ −975…−1015. The challenge run topped out at
−799.98 with the top 25 packed into −800…−815 — pure noise. Ringstellung ≠ AAA.

> `#1 score=-799.98 order=532 refl=B pos=XCI plug=exczawihgkjlmnupyrstovfbqd`

**No cables or light cables with non-AAA rings.** I collapsed ring/position space to the
machine's core state and swept it IoC-wise with an identity plugboard (rotors I–VIII, UKW A/B/C,
both stepping modes). A correct cable-free config would score ≈0.066; the global ceiling was
≈0.055. The plugboard is real and loaded — four dead ends, four shrinking spaces.

> `#1 score=0.05507 order=483 refl=A rings=AAY pos=EUV (≈0.066 if true and cable-free)`

## Solution

### Stage 1 — locking the machine model

The preserved non-letters decided the semantics: py-enigma's `process_text` would have
overwritten them and stepped on them, so the author encrypted a letters-only stream — one step
per letter, everything else pasted back. With rings ≠ AAA and a loaded plugboard, the remaining
space was: 60 rotor orders × UKW A/B/C × right ring + right start + middle start + left start
(26⁴) × plugboard.

That confirmed the model and sized the problem: ≈54.8M core configurations before the cables.

### Stage 2 — the ring-aware climb (the bombe work)

The trick that makes this searchable: the core only ever sees the per-letter offsets
`k = pos − ring`, so the six ring/position letters collapse to four unknowns (right ring, right
start, middle start, left start), and inside a short prefix the left rotor never steps, so a
simplified core-stepping model is exact there. I climbed the plugboard for every configuration
on a 120-letter prefix with a trigram score:

```
$ ./climb4 climb4 5 2 120 0 0 < ciphertext.txt     # 54.8M configs, ~4.6 h on 2 cores
#1 score=-312.96 order=251 refl=C rings=AAN pos=CFA plug=amldgfeihjkcbnopqrtsuvwxyz
#2-#6: same order/UKW/plug, rings AAM…AAO, pos CFZ…CFC   <- same physical state, shifted
#7 and below: -385…-391                                   <- noise floor
```

A 70+ point gap between #1 and the floor, and the top six hits being the *same physical state*
modulo ring/position shifts — the classic true-hit fingerprint. Rotors **II-V-I**, UKW **C**,
right ring **N**, plugs clustering around `{BM, CL, EG, HI}`.

That confirmed the rotor family, reflector and the right-hand half of the key; only the middle
ring stayed ambiguous (ring M and the middle start trade off when the prefix never crosses a
middle-notch).

### Stage 3 — the last ring and the missing cable

Stage-B: sweep the middle display position φ over all 26 values, re-derive ring M, and re-climb
the plugboard on the *full* message with exact stepping and a quadgram score. One φ wins
decisively:

> `best score=-10972.70 phiM=17 (R) ringM=12 plug=amldgfeihjkcbnopqrtsuvwxyz`

The full-message decrypt with four cables was already readable English — except a systematic
`t↔s` scatter over a few hundred letters. That is the textbook signature of exactly one missing
plugboard cable: adding **ST** made all three engines (C engine, py-enigma, `solve.py`) produce
the same byte-perfect plaintext. The flavor text even confesses it — *half of the plugboard
cables were lost* — five of ten cables remain, and exactly five are in the key.

Final key: rotors **II-V-I**, UKW **C**, rings **A M N**, start **C R A**, plugs
**BM CL EG HI ST**, letters-only stepping. That confirmed the full key; the plaintext is a short
history of the Enigma machine whose last line names the flag.

### Solver and verification

`solve.py` is a dependency-free pure-python Enigma (rotors I–VIII, UKW A/B/C, plugboard,
double-stepping) that decrypts the handout with the recovered key:

```
$ python3 solve.py ciphertext.txt        # stdout: the flag, nothing else
# stderr: key line, full plaintext, then:
key: rotors=II-V-I ukw=C rings=A,M,N pos=C,R,A plugs="BM CL EG HI ST"
bytes: 3136  sha256: 9adfc07692b9925c2fc2dfd583f73d273b9ba0c2bcac043b1f86737a532d188c
```

The output is byte-identical to the C-engine decrypt and to py-enigma (3136 bytes). One
verification trap worth recording: my first from-scratch decryptor used the classic published
turnover table and corrupted a 26-letter window at each of the four middle-rotor double-steps in
this message — the encrypting model follows py-enigma's rotor data, whose turnover letters for
rotors II–VIII sit one position earlier (E/V/J/Z/ZM vs F/W/K/A/AN; rotor I matches at Q).

## Why it worked

- The preserved non-letters pinned the stepping semantics (letters-only stream) before any
  search started — one assumption instead of sixteen model variants.
- Collapsing ring/position to core offsets cut 26⁶ to 26⁴ and made a per-configuration plugboard
  climb affordable — the "personal bombe" — while the flat IoC sweeps converted dead ends into a
  guarantee that only rings and cables remained.
- True hits are loud: −313 vs a −385…−391 floor, plus a cluster of equivalent ring/position
  encodings of the same core state, is unmistakable against a −800…−815 noise plateau.
- The last cable announced itself: a systematic `t↔s` swap is the signature of one missing
  stecker pair — and the flavor text had promised exactly five cables.

## Flag

```flag
idk{m0dern_c0mput3r5_4r3_b3t73r_7h4n_b0mbe5_f46eb5bd4bf1dc1d3ce}
```
