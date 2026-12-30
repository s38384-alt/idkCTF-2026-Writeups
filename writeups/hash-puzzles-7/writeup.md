# Hash Puzzles 7
**Category:** Crypto
**Points:** 500
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and struct (search and full 64-sequence check)
**Original challenge description:**

```text
One collision was easy. Three were manageable.

How about sixty-four?

You are given a custom iterative hash function using SHA-256 with a 40-bit internal state.

Your objective is to construct six sequential collision pairs that generate 64 distinct messages with the same final hash.

Hash construction
The internal state is always exactly five bytes.

Initialize it as:
state = SHA256(b"idktheCTF|HashPuzzles7")[:5]

For each input nonce n, calculate:
state = SHA256(state || BE32(n))[:5]

Where:
- SHA256 produces a 32-byte digest.
- [:5] takes the first five raw bytes.
- BE32(n) is the nonce as exactly four bytes, unsigned, big-endian.
- || means byte concatenation.

Objective
Construct six pairs of 32-bit unsigned integers:
(a1, b1), (a2, b2), ..., (a6, b6)

For each pair:
1. Both values must be different.
2. Hashing either value from the current state must produce the same next state.
3. Continue to the next pair using that resulting state.

Each pair doubles the number of possible messages.

After six successful pairs, all 2^6 = 64 possible nonce sequences must produce the same final five-byte hash.

Submission format
Submit the six pairs separated by colons.

Within each pair, provide two 8-character lowercase hexadecimal integers separated by a comma.

Format:
aaaaaaaa,bbbbbbbb:cccccccc,dddddddd:...

Exactly six pairs are required.

All values must be valid unsigned 32-bit integers.

You are not being asked to find a full SHA-256 collision. You're being asked to exploit the structure of this truncated iterative hash.

Build sixty-four messages. Make them indistinguishable to the hash.
```

## Challenge
The state is five bytes, starting from `SHA256(b"idktheCTF|HashPuzzles7")[:5]`. Each step is `state = SHA256(state || BE32(n))[:5]`. Build six pairs `(a, b)` with `a ≠ b` and matching next states, chained through the stages.

![](assets/hash_puzzles_7_screenshot.png)

## What I tried
First check: the state is only 40 bits, so a birthday collision among states needs about 2^20 hashes, which is feasible in Python. A full SHA-256 collision was never needed.

Dead end: none recorded; the first version worked.

## Solution
### Stage 1 — birthday search on the 40-bit state
From the current state, hash nonces in order and store each resulting 5-byte state. Stop at the first repeat. That repeat is a pair with the same next state.

```python
while True:
    h = step(cur, n)
    k = int.from_bytes(h, "big")
    if k in seen and seen[k] != n:
        a, b = seen[k], n
        break
    seen[k] = n
    n += 1
```

Session counts for each stage: 1,381,383; 2,223,740; 278,105; 1,099,769; 962,713; 634,804 hashes.

Checkpoint: each pair satisfies `step(cur, a) == step(cur, b)`.

### Stage 2 — check all 64 sequences
Each stage advances the state with its chosen value. The check runs all 2^6 = 64 combinations of choices and collects the final states in a set.

Checkpoint: `distinct final states over 64 sequences: 1`, final state `9112a3cffd`.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 0004ac96,00151407:0003a857,0021ee7c:00011f6e,00043e59:00023837,0010c7f9:000e9570,000eb099:00082baf,0009afb4
stderr: distinct final states over 64 sequences: 1
stderr: final hash: 9112a3cffd
```

## Why it worked
- A pair doubles the number of valid histories, so six pairs give 2^6 = 64 messages.
- The state is small enough that a birthday repeat appears after about a million hashes.
- Each stage starts from the state the previous stage produced, so the chain stays consistent.

## Flag
```flag
0004ac96,00151407:0003a857,0021ee7c:00011f6e,00043e59:00023837,0010c7f9:000e9570,000eb099:00082baf,0009afb4
```
