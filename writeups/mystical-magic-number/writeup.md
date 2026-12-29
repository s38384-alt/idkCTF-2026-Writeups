# Mystical Magic Number

**Category:** Crypto  
**Points:** 100  
**Author:** Anna · writeup by Zir (PJSEC)  
**Tools:** python3 (standard library only)
**Original challenge description:**

> I made an application for certain powers to a certain
> Mason. He told me he accepted my application but
> wanted to test me, and sent this strange file.
>
> No clue what to do with it!
>
> ...huh? What's this? Another file? Maybe I could use
> it in decoding his message

## Challenge

Initially, two text files for a 100-point Crypto challenge by Anna, 
were available. I started by comparing their sizes and character sets.

| File | Size | Observable contents |
|---|---:|---|
| `secret.txt` | 311 B | 311 printable ASCII characters; 66 distinct symbols |
| `glevwix.txt` | 67 B | 67 printable ASCII characters; 67 distinct symbols |

![Cropped challenge page showing the title, points, solve count, author, prompt, and download buttons](assets/mystical_magic_number_screenshot.png)

## What I tried

I first inspected the character sets. The decisive output was:

```text
secret.txt: 311 characters, 66 unique symbols
glevwix.txt: 67 characters, 67 unique symbols
union: 67 symbols; '=' count in secret.txt: 6
```

**Base64 was ruled out.** The observed `-`, `_`, and `~` characters are outside
the standard alphabet, and six `=` characters do not match Base64's trailing-only
padding.

**Repeating XOR was ruled out.** I tried `glevwix.txt` as a repeating key in both
directions. The outputs were:

```text
forward printable ratio: 0.614; reversed printable ratio: 0.637
```

Neither output produced readable text.

## Solution

### Stage 1 — Determine the base and alphabet

The union contains 67 symbols, so the base is 67. `glevwix.txt` contains 67
distinct characters and exactly matches that union. Its positions therefore give
each symbol a digit value from 0 through 66.

**Checkpoint:** so `glevwix.txt` is the digit alphabet, not a repeating key.

### Stage 2 — Decode big-endian

The following core snippet reads both handouts and accumulates the base-67
digits most-significant first:

```python
sec = open("secret.txt", encoding="utf-8").read().strip()
glev = open("glevwix.txt", encoding="utf-8").read().strip()
values = {c: i for i, c in enumerate(glev)}
n = 0
for c in sec:
    n = n * 67 + values[c]
raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
message = raw.decode("utf-8")
```

The expression `n = n * 67 + values[c]` preserves the digit order, and
`to_bytes(..., "big")` converts the resulting integer to bytes. The decoded
text, with the flag omitted here, is:

```text
You thought I'd actually accept your pathetic application? Think again! I'd be surprised if you even managed to decode this; you don't seem like the type who knows much. Even if you did, I don't want you.
```

*Trimmed: the flag appears only in the final flag block.*

**Checkpoint:** that confirmed both the alphabet order and the big-endian
conversion.

### Solver and verification

The included solver is `solve/mystical-magic-number/solve.py`. From the repository
root, its command form is:

```text
python3 solve/mystical-magic-number/solve.py <secret.txt> <glevwix.txt>
```

The argument order is `secret.txt`, then `glevwix.txt`. It writes the full decoded
message to stderr and only the flag to stdout. Verification fingerprint: decoded
length **236 characters**; UTF-8 SHA-256
`3833f82c72685fc92cc978e8ae41ec25604b82ad16400759052123e9fd21d346`.

## Why it worked

- **Custom base-67 encoding:** the complete symbol set has 67 members, and the
  second file supplies their digit order.
- **The Base64 trap:** mid-string `=` and symbols outside the standard alphabet
  rule out ordinary Base64; here `=` is just another digit.
- **Big-endian accumulation:** using each file position as a digit value and
  preserving most-significant-first order recovers the readable message.

## Flag

```flag
idk{cuSt0m_ch4r53t_n_b4s3_ftw!}
```
