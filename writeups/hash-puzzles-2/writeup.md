# Hash Puzzles 2
**Category:** Crypto
**Points:** 300
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** gcc with OpenMP and OpenSSL, Python 3 with hashlib
**Original challenge description:**

```text
Two different messages. One matching fingerprint.

SHA-256 is supposed to make collisions practically impossible. Fortunately, we're only interested in part of the hash.

Your task is to construct two different ASCII strings whose SHA-256 digests have identical first 9 hexadecimal characters (36 bits).

Both strings must follow these formats:

First string:
left_<nonce>

Second string:
right_<nonce>

Where <nonce> is a decimal integer between 0 and 9999999, inclusive, without leading zeroes.

Submission format
left_<nonce1>|right_<nonce2>

Requirements
- The two strings must have matching first 9 hexadecimal characters in their SHA-256 digests.
- Both complete strings must follow their required formats.
- No leading zeroes in either nonce.
- Hash only the individual strings, not the separator or combined submission.

Example submission
left_12345|right_67890

This is only an example of the format, not a valid collision.

Find a collision. Submit the pair.
```

## Challenge
Two ASCII strings with decimal nonces from 0 to 9999999, no leading zeroes. Only the first 9 hex characters of each digest (36 bits) have to match. Submission is `left_<nonce1>|right_<nonce2>`.

![](assets/hash_puzzles_2_screenshot.png)

## What I tried
First check: the prefix is 36 bits, so a birthday search should need roughly 2^18 samples per side, not the full nonce range. Pure brute force against a fixed target was not needed.

Dead end: none in the session; the first collision-search design worked.

## Solution
### Stage 1 — hash both sides and match on the 36-bit prefix
Hash every `left_n` and `right_m` in range, keep the sorted prefixes, and look for a shared one. The session version (C, OpenMP) sorted both lists by prefix and found:

`left_3412607|right_7594535`, shared prefix `000feb8f0`.

Checkpoint: both digests start with `000feb8f0`, and the two strings are different.

### Stage 2 — folder solver (Python)
The folder solver indexes 2^20 `left_n` prefixes in a dict, then scans `right_m` upward until one hits. It found a different valid pair:

`left_199687|right_60438`, shared prefix `eb655fd58`.

Checkpoint: the solver asserts that the two prefixes match and that the strings differ.

### Solver and verification
From this folder, run `python3 solve.py`. Stdout gets the pair. Stderr gets the progress lines.

```
stdout: left_199687|right_60438
stderr: indexed 1048576 left strings
stderr: collision on first 9 hex chars: eb655fd58
```

## Why it worked
- A birthday search needs about the square root of the prefix space, so 2^36 becomes about 2^18 samples.
- Storing one side in a dict turns the match into a single lookup per candidate.
- The solver asserts that both strings produce the same 9-hex prefix, so the output is checked.

## Flag
```flag
left_199687|right_60438
```
