# Laurel_Wreath
**Category:** Crypto
**Points:** 100
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3 (standard library), shell (`cat`, `wc`, `file`)
**Original challenge description:** "I remember seeing a laurel wreath
somewhere. Who wore it?"

## Challenge

This was a 100-point crypto challenge built around one short
question: who wore a laurel wreath? The title and description
both pointed at that clue, and the only downloadable file was
the ciphertext, so the task reduced to identifying the cipher
suggested by the clue and applying it to that one line.

| File | Size | Observable contents |
| --- | ---: | --- |
| `ciphertext.txt` | 65 bytes | One ASCII line (64 visible characters plus a newline): flag-like braces, underscores, digits, `!`, and mixed-case letters |

![](assets/laurel_wreath_screenshot.png)

So I started from the handout structure itself: whatever cipher
this was, it had left the framing and separators readable.

## What I tried

I first inspected the handout with `cat`, `wc -c`, and `file`.
That gave one 65-byte ASCII line with intact `{`/`}` framing,
underscore-separated chunks, and digits inside the chunks.
So a transform acting only on letters was plausible, because
such a transform would preserve exactly those separators.

Next I considered shifting every printable character, the way
ROT47-style ciphers do. One generated line was:

`LGN[o?6rZ?-XOoXs?&rHsDU?Zo7K?uK(?OrXUqo?ZUqDuK_?pDoIwtHEGDqGrFt]`

That moved braces, underscores, and digits around, so the
handout's readable chunk structure disappeared. So a
whole-printable-character shift did not fit the handout.

I also tried Atbash, the reverse-alphabet substitution, which
does preserve non-letters. Its full output was:

`otm{1_E4a_Ncl1c5_U4s5wf_a1Dp_7pS_l4cf31_af3w7p!_2w1r96svtw3t4u6}`

The framing survived, but no readable words appeared in any
chunk. So Atbash was ruled out, leaving a Caesar-style
letter shift as the next hypothesis to test carefully.

## Solution

### Stage 1 — Turn the wreath clue into a Caesar hypothesis

A laurel wreath is the classic visual marker of Julius Caesar,
so the description was effectively naming the cipher family:
a Caesar shift. In a Caesar cipher each letter moves by a
fixed amount in the alphabet, while case is preserved and
non-letters stay put — matching the intact braces,
underscores, digits, and `!` in the handout.

Because there are only 25 non-trivial Caesar shifts, I
enumerated all of them on letters only and inspected the
outputs by eye for English or leet-shaped words. Exactly one
shift stood out: shifting the ciphertext forward by 23
positions, equivalently shifting its letters back by 3,
produced a readable sentence naming Julius Caesar as the
wreath wearer. The other shifts produced gibberish chunks.

So the cipher was a letters-only Caesar shift of magnitude
3, and the remaining work was applying it cleanly.

### Stage 2 — Apply shift −3 and read the leet layer

The core of the solver is deliberately tiny. Only `a`–`z`
and `A`–`Z` move; everything else is copied through, which
is why the digits remain available to read as leet.

```python
def shift(text, amount):
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + amount) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + amount) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)

plain = shift(ciphertext.strip(), -3)
```

Interpreting the preserved digits contextually as leet —
`1` for I/L, `4` for A, `5` for S, `3` for E, and `7` for T —
the decrypted line reads as a short sentence saying that
Julius Caesar was seen wearing the laurel wreath, followed
by a short trailing token. Crucially, that reading is only
for humans: the decrypted text itself keeps the digits,
mixed case, and `!` exactly as they are.

So the trap was not to "clean up" the leet digits or the
capitalization; the flag is the exact decrypted string.

### Solver and verification

`solve.py` wraps the snippet above: it takes the handout
path as its only argument, writes only the decrypted flag
plus a newline to stdout, and sends usage/errors to stderr.
From the repository root I ran:

```bash
python3 solve.py ciphertext.txt
```

That rerun exited with code 0, produced empty stderr, and
printed one line to stdout. The decoded flag is 64
characters long; its SHA-256 (computed over those 64
characters, without the trailing newline) is
`afe11c9335d73ce084cfe9f7a54b26502a4e0b23e4ee083688b32c266c87b9dd`.
As an inverse check, shifting the result forward by 3
reproduced the original ciphertext exactly.

So the solver was verified both forward, by reading a
coherent sentence, and backward, by exact re-encryption.

## Why it worked

- The title and description were the key, not decoration:
  "laurel wreath" identified Julius Caesar, and therefore a
  Caesar cipher, before any brute force was needed.
- Letters-only shifting fit the evidence: it preserved the
  braces, underscores, digits, and `!` that a
  whole-printable shift destroyed in my earlier check.
- Enumerating all 25 Caesar shifts made the answer stand
  out instead of guessing a shift: only −3 yielded leet
  words forming a sentence about the wreath wearer.
- Re-encrypting with +3 matched the handout exactly,
  confirming the direction, magnitude, and exact
  case/leet characters of the result.

## Flag

```flag
idk{1_S4w_Jul1u5_C4e5ar_w1Th_7hE_l4ur31_wr3a7h!_2a1f96ebda3d4c6}
```
