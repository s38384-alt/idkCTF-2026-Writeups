# First_Cryptanalysis

**Category:** crypto
**Points:** 100
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3, curl + unzip, English quadgram statistics (practicalcryptography.com)
**Original challenge description:** "Atbash has 1 possibility and Caesar has 26. This one has 403291461126605635584000000. Surely it's unbreakable, right?"

## Challenge

A single text handout, no service to interact with:

| Handout        | Size  | Observable contents                                                                 |
|----------------|-------|-------------------------------------------------------------------------------------|
| ciphertext.txt | 628 B | ASCII, two paragraphs of English-shaped text in a scrambled alphabet, one flag-shaped token in the final line |

![](assets/first_cryptanalysis_screenshot.png)

The description does the crypto-101 labelling for us: Atbash is one fixed
permutation, Caesar is 26 shifts, and 403291461126605635584000000 is exactly
**26!** — the keyspace of a general **monoalphabetic substitution cipher**,
where every letter is relabelled through an arbitrary permutation.

## What I tried

**First look at the handout.** English word shapes and punctuation, wrong
letter identities, a `{...}` token in the last line — a substitution of some
sort. Combined with the 26! hint that pinned the cipher class before touching
any code: no brute force, straight to a statistical attack.

**Dead end 1 — quadgram stats source.** I grabbed the classic quadgram table
from a random GitHub mirror first, which served a prompt `404: Not Found`
(0 lines written). Switched to the original practicalcryptography.com zip:
975,928 B compressed, 389,373 quadgrams with counts like `TION 13168375`. That
confirmed the stats pipeline was loadable.

**Dead end 2 — first climb converged to garbage (the important one).** My first
end-to-end run hill-climbed confidently to fitness **-5731.5** for 496 letters
(**-11.6 per letter** — real English scores ≈ -4.5) and produced:

```
Ap-Bgisg, ai Acaj xazemxazgygai ais uegpnhnuemc, gh nozmi cmkacsms ...
```

Hypothesis: the climber was broken. Evidence: it moved *uphill* to garbage and
was proud of it. Ruled out: the climber itself — the stats file keys are
**UPPERCASE** (`TION`, `NTHE`, ...) while my scoring text was lowercase, so
every quadgram lookup missed and paid the floor log-probability: the climb was
optimizing noise perfectly. Lowercasing the keys at load time fixed it; the
same code then converged immediately — the scorer, not the search, had been
the problem.

## Solution

### Stage 1 — read the numbers, not the keyspace

26! ≈ 4.03·10²⁶ keys is marketing; the cipher's actual property is
**monoalphabetic**: one fixed permutation for the whole message, so every
statistical property of the underlying English survives encryption untouched.
This is exactly the cipher Al-Kindi dismantled in the 9th century — which,
spoiler, is what the plaintext turns out to be about. So: enumerate nothing,
*score* candidate keys instead.

### Stage 2 — a fitness function that speaks English

Each quadgram's log-probability turns "does this look like English" into one
number; a candidate key maps the ciphertext through the permutation and gets
scored over all its 4-grams:

```python
def fitness(key):                                   # key: cipher letter -> plain letter
    txt = "".join(key[c] for c in letters)          # letters = 496 ciphertext letters, a-z
    return sum(log10(quad[q] / n) if q in quad else floor
               for q in (txt[i:i+4] for i in range(len(txt) - 3))) / len(txt)
```

The floor value for unseen quadgrams keeps unseen guesses penalized instead of
crashing. One load-time detail that decides everything: **lowercase the stats
keys** (`TION` -> `tion`), because the scored text is lowercase.

Checkpoint: healthy English lands around **-4.5 per letter**, garbage around
**-11.6** — this number doubles as the run's sanity check.

### Stage 3 — climb, don't enumerate

Instead of 26! keys, hill-climb: start from a random permutation, try all 325
pairwise swaps of the mapping, keep any swap that raises the fitness, repeat
until nothing helps, then restart from a fresh random permutation:

```python
random.seed(1337)
for _ in range(40):                                 # random restarts
    perm = list(ALPHABET); random.shuffle(perm)
    key = dict(zip(ALPHABET, perm))
    while True:                                     # climb all 325 swap-neighbours
        if not any_swap_improves(key, fitness):
            break
```

Converged to clean English in ~16 s on this machine. Checkpoint: fitness
-4.4763/letter, and the plaintext reads as a small encyclopedia paragraph.

### Solver and verification

From the repo root (quadgram stats are used from `english_quadgrams.txt` if
present, otherwise downloaded from practicalcryptography.com automatically):

```
$ python3 solve.py uploads/ciphertext.txt
```

- **stdout:** the flag, one line, nothing else.
- **stderr:** progress, recovered key, fitness, full plaintext and its
  fingerprint. Decisive lines (plaintext elided):

```
[handout] 628 bytes read, 496 alphabetic characters
[stats] using local english_quadgrams.txt
[climb] best fitness -4.4763 per letter after 40 restarts
[key]   cipher->plain: oqlhamgkfcirsbdtupnjvwzyex
[plain] sha256=8021bec91462d17406a85c2f2143aca2298a73d49ad754308fcfefcdc3966999
```

Decrypted length: 628 bytes (the handout, letter-for-letter), SHA-256 as above.
Ran twice: stdout+stderr byte-identical (seeded run). The cipher letters `w`
and `z` never occur in the handout, so their key images are arbitrary and vary
between runs; the decrypted text is unaffected. The plaintext is a paragraph
on Al-Kindi's treatise *Risala fi Istikhraj al-Kutub al-Mu'ammah* ("A
Manuscript on Deciphering Cryptographic Messages"), ending with the flag.

## Why it worked

- **The huge keyspace was a distraction.** 26! only matters if you enumerate;
  a monoalphabetic cipher ships the statistics of the plaintext along with it,
  so 496 letters of ciphertext are more than enough signal (Stage 1).
- **Quadgram fitness makes "looks like English" a number**, and hill-climbing
  needs only uphill steps on that number — 325 swap-neighbours per iteration,
  40 restarts, no 4·10²⁶ scan (Stage 3).
- **The fitness magnitude is a built-in lie detector.** -11.6/letter vs
  -4.5/letter is what exposed the case-mismatch bug: the climb was succeeding,
  the scoring was deaf (dead end 2).
- **Fitting trap from the author:** the challenge teases you about key *count*
  while the plaintext celebrates the 1200-year-old idea that key *count* is
  the wrong thing to fear.

## Flag

```flag
idk{r34d_A_M4nu5Cr1p7_0n_D3c1PH3r1n6_Cryp706R4pH1c_Me5S4g3s!_39}
```
