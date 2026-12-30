# Multiple_Ciphers

**Category:** Crypto
**Points:** 100
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3, stdlib only (`re`, `collections`, `hashlib`)
**Original challenge description:** Instead of just having one cipher, let's have multiple!

## Challenge

One text file and a title that promises layers: no key, no hint which ciphers, so the
first job is classifying what is in front of me.

| File | Size | Observable contents |
|---|---|---|
| `ciphertext.txt` | 432 bytes / 431 chars | Three lines of English-looking prose with spaces, `'`, `?`, `:` and `.` intact; one word contains an accented letter; the last line ends with a `xxx{...}` token that keeps digits and underscores |

![](assets/multiple_ciphers_screenshot.png)

## What I tried

**Monoalphabetic substitution.** Natural first guess for readable text with intact
spacing. Killed by the one-letter words: the ciphertext has three (`t`, `i`, `e`) while
English only has `a` and `I` — three different shifts at three positions, so the cipher
is position dependent.

**Per-word Caesar.** In-word double letters (`tqrrcb`, `tokkmlxu`, `pjkk`) look like a
constant shift applied per word over a plaintext double letter. Brute-forcing 26 shifts
per token and keeping only real words left most tokens empty: `tqrrcb -> []  dmvrmn -> []`.

**Straight Vigenère at period 9.** A clear column-IC spike sits at 9, and this gave
readable English with errors — but every error was off by exactly 6, always in the 9th
column: the signature of a period that is a *multiple* of the one I guessed.

**Trusting my own column statistics.** My first script collected every `isalpha()`
character, accented ones included, so `è` shifted the column alignment by one from the
second word on — the shift stream came out periodic-but-not-quite:

```
period-18 consistent: False
trickykeaytrickykee...
```

## Solution

### Stage 1 — Classify and get the period

Frequency is flat and `r` alone is 9% of the letters, which rules out simple
substitution; the index of coincidence agrees: 0.044 (English 0.065, random 0.038).
So it is polyalphabetic. Splitting the letters into columns and averaging the IC per
column gives a spike exactly where a repeating key sits:

```
3:0.049  6:0.048  9:0.067  12:0.046  18:0.064  27:0.064
```

`9`, `18`, `27` — one period or a multiple of it.

So: repeating-key Vigenère, period in {9, 18, 27}.

### Stage 2 — The accented letter explains the key scheduling

`Xseorèpx` contains `è`, something no 26-letter cipher can produce. The plaintext of
that word is *Vigenère* — so the implementation only shifts ASCII `a–z`/`A–Z`
(case preserved), and never consumes a key letter on anything else: spaces, digits,
`_`, `{}` and the accented letter itself sit out the keystream. That also means the
`{...}` token in the handout is *already* plaintext except for its letters, which is
why it looked like leetspeak from the start.

Re-running the column statistics on ASCII letters only made every column look like
English. So: letters-only, case-preserving Vigenère, key advances on letters only.

### Stage 3 — Break the columns, then fix the one noisy column

Each column is now an independent Caesar, so a chi-square test against English letter
frequencies picks the shift per column. At period 9 that yields `trickykel` with one
column clearly worse than the rest; at period 18 it yields `irickykeytrickykee` —
17 of 18 letters, and the readable `trickykey|trickykee`. A short descent over the
key (maximise the share of dictionary words in the decryption) settles it on the exact
keystream, and the decrypt is then flawless English:

```python
k, out, i = [ord(c) - 97 for c in key], [], 0
for ch in ct:
    if ch.isascii() and ch.isalpha():          # letters only, case preserved
        base = ord("A") if ch.isupper() else ord("a")
        out.append(chr((ord(ch) - base - k[i % len(k)]) % 26 + base))
        i += 1                                 # only letters consume a key letter
    else:
        out.append(ch)                         # " ", ".", "1", "_", "{", "}", "è"
```

Keystream `trickykeytrickykee` — the key `trickykey` with its last letter alternating
y/e over an 18-letter cycle. The plaintext is a textbook description of the Vigenère
cipher ("a series of interwoven Caesar ciphers..."), followed by the author's jab that
the key was tricky but *"No tricks with this flag though"*.

Decrypting is enough: the token only ever went through the same Vigenère pass, its
digits and underscores were never enciphered.

### Solver and verification

Repo root, handout next to the solver, argument = the attachment path:

```
$ python3 solve.py ciphertext.txt
```

`stdout` carries exactly the one line with the flag (and nothing else); all progress
goes to `stderr`:

```
[i] file          : ciphertext.txt (432 bytes)
[i] sha256        : 659d1f4ddf806a4f54fd36826f1fb4aac58aeba0614eb6ad4e7ee267013a10fb
[i] ascii letters : 334, overall IC 0.0437
[i] best periods  : 9:0.067, 18:0.064, 27:0.064, 21:0.054, 14:0.053, 28:0.051
[i] period 9      : key trickykee            dictionary words 52/77
[i] period 18     : key trickykeytrickykee   dictionary words 67/77
[i] key stream    : trickykeytrickykee (period 18)
[i] plaintext     : 431 chars, sha256 fb5c6eefdd48754995b4aaaa87770755b2d8deeb3d29f3572e5726e1f81062ee
```

The solver picks the period by itself (18 wins on the word ratio), never needs the
key, and prints the same keystream and the same plaintext sha256 on repeated runs.

## Why it worked

- The one-letter words (`t`, `i`, `e`) killed monoalphabetic substitution in one line,
  and the flat frequency spectrum pointed straight at polyalphabetic.
- The accented `è` was the giveaway for the *implementation* detail: non-letters do
  not consume a key letter. Without that, the column statistics fight each other
  around position 8 and the period never looks clean.
- Reading the period from the periodic shift stream instead of stopping at the first
  IC spike: 9 decrypts *almost*, and "almost, with errors always off by 6 in the same
  column" is the tell for a doubled period.
- The handout tells me the answer: it is a Vigenère demo text, and it explicitly says
  the flag itself is not layered any further.

## Flag

```flag
idk{mU1t1P13_C1ph3r5_d0nT_b3aT_0nE_6feda6998b1a21a0d787208eafbb}
```
