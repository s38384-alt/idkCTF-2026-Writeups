# Spartan_Attack

**Category:** Crypto
**Points:** 100
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3, terminal
**Original challenge description:** Do you like anagrams? The Spartans sure did!

## Challenge

A single ciphertext file is given, with a hint that Spartans liked
anagrams. I treated it as a classical cipher problem first: look at the
file, count what is in it, and only then guess a cipher family.

| File | Size | Observable contents |
|---|---|---|
| `ciphertext.txt` | 561 bytes | One line, no spaces, mixed-case letters, digits, `. , ! _ { }` |

![Spartan_Attack challenge page](assets/spartan_attack_screenshot.png)

## What I tried

First I read the handout with `cat` and checked its size with `wc -c`.
It is 561 bytes with no trailing newline and no spaces at all, which
already rules out a plain English sentence with word spacing.

Next I counted character frequencies. The order looked like ordinary
English — `e` most common, then `t`, `a`, `s`, `r`, `i` — so a
substitution cipher was unlikely. If letters had been replaced, the
frequencies would still be English-like, but I had no shift or alphabet
hint, whereas a transposition preserves the exact letters. That made
"anagram" in the description the stronger lead.

Dead end: trying the wrong scytale rod sizes. With key 3 the output
starts `Tf,taepnc,seotaiitihhrhlndis9pr5netatehmpsttardorator!da4bl8,...`
and never forms words, so key 3 was ruled out.

Dead end: keys near the answer were still wrong. Key 16 starts
`TtogsaerTheoyaaatcpsdntmoa2weyWnpernlrygnfXvAalo,parnto.t3slwnrwoaseiuanleohc...`
and key 18 starts
`T935_tiinTssnrhemrthb3aThnoohtaaeesephe65nhegnwihglsru,tesa2d1ft.nseelesotooc2935lhGatiber...`,
both gibberish, so the correct key is not in that neighbourhood by
accident — it has to be found by scoring, not by eye.

## Solution

### Stage 1 — Name the cipher

Spartans are tied to the scytale: a strip is wrapped around a rod of a
fixed diameter, the message is written across the windings, and
unwrapping scrambles the order. In grid terms, encryption writes the
plaintext row-by-row into a fixed number of columns and reads it
column-by-column. Decryption is the reverse: fill column-by-column,
read row-by-row. The only secret is the number of columns.

So … the problem reduces to trying column counts and recognising
English when it appears.

### Stage 2 — Brute force the rod size

I tried every key from 2 to 128, decrypted with the inverse scytale,
and scored each result by counting common English fragments such as
`the`, `and`, `ing`, and `ion`. Wrong keys score near zero; the right
key makes whole words appear at once. The core of that loop is:

```python
def scytale_decrypt(ct, key):
    n = len(ct)
    rows = (n + key - 1) // key
    grid = [[""] * key for _ in range(rows)]
    idx = 0
    for col in range(key):
        for row in range(rows):
            if idx < n:
                grid[row][col] = ct[idx]
                idx += 1
    return "".join("".join(r) for r in grid)
```

That confirmed … key 17 is the clear winner, and its output starts
`Thescytaleisoneoftheoldestknowncryptographicdevices,traditionallyassociatedwiththeancientS...`,
which is readable English with the spaces removed.

### Stage 3 — Read the decoded text and strip padding

The full decoded text is a short explanation of the scytale itself,
ending with an invitation to enjoy the flag and then a flag-shaped
string. After that string there are 9 uppercase `X` characters. Those
are not part of the message: 561 = 17 x 33, and padding with `X` fills
the last row of the grid. Removing them leaves 552 characters of real
plaintext.

That confirmed … the flag is the brace-delimited string at the end of
the decoded text, before the padding.

### Solver and verification

Exact command from the repo root:

```bash
python3 solve.py ciphertext.txt
```

`solve.py` takes the handout path as its only argument. It prints
diagnostics — ciphertext length, best key, decoded length, SHA-256,
and a short preview — on stderr, and prints only the flag on stdout.
Verification rerun gave best key 17, decoded length 561, and decoded
SHA-256 `7c6e62cbbdd9ef6a673bcb6198b4f16928df87d871806a0744bcf080d5c19258`.

That confirmed … the solver reproduces the same decoded text and the
same flag on a clean rerun, with nothing hardcoded.

## Why it worked

- Frequency analysis ruled out substitution and pointed to transposition:
  the letters were English, just in the wrong order.
- The scytale has a tiny key space — only the column count — so scoring
  every key with common English fragments finds the rod size instantly.
- The padding `X` characters and the exact factorisation 561 = 17 x 33
  cross-checked the key: the grid is a perfect rectangle once padding
  is accounted for.

## Flag

```flag
idk{S3nd_Th15_f14g_t0_Ly5and3r_3e89636e333529e53e27d71629b6a25a}
```
