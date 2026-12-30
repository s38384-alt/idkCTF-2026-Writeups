# Hash Puzzles 9
**Category:** Crypto
**Points:** 700
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and struct
**Original challenge description:**

```text
Hash construction
The internal state is exactly 40 bits, represented as five raw bytes.

The compression function is:
F(state, nonce) = SHA256(state || BE32(nonce))[:5]

Where:
- state is a five-byte chaining state.
- nonce is an unsigned 32-bit integer.
- BE32(nonce) encodes the nonce as exactly four big-endian bytes.
- || means byte concatenation.
- [:5] takes the first five raw digest bytes.

This is a deliberately truncated construction, not full SHA-256.

Initial states
There are 16 different starting states, numbered 0 through 15.

Generate each state using:
H[i] = SHA256(b"HP9|prefix|" + bytes([i]))[:5]

The diamond
You must construct a binary collision tree with four levels.

At every merge, you are given two existing states, L and R.

Find two unsigned 32-bit integers a and b such that:
F(L, a) == F(R, b)

The matching state becomes a node in the next level.

Level 0
Merge the 16 initial states into eight new states:
- Pair 0: states 0 and 1.
- Pair 1: states 2 and 3.
- Continue through states 14 and 15.

Level 1
Merge the eight resulting states into four.

Level 2
Merge the four resulting states into two.

Level 3
Merge the final two states into one.

In total, you must construct exactly 15 valid collision pairs.

Submission format
Submit all 15 collision pairs in level order, followed by the final state:
a0,b0;a1,b1;...;a14,b14|root

Rules:
- Each nonce must be exactly eight lowercase hexadecimal characters.
- Pairs must be separated by semicolons.
- The root must be exactly ten lowercase hexadecimal characters.
- Pairs must be listed in their processing order: eight from Level 0, four from Level 1, two from Level 2, and one from Level 3.
- The root must equal the final five-byte state produced by your diamond.
- No spaces, prefixes, or additional text are allowed.

Objective
Construct a valid diamond in which every one of the 16 different starting states reaches the same final 40-bit state after four compression steps.

Sixteen different histories. One identical ending.

Make them converge.
```

## Challenge
The compression function is `F(state, nonce) = SHA256(state || BE32(nonce))[:5]`. Sixteen starting states come from `SHA256(b"HP9|prefix|" + bytes([i]))[:5]`. At each merge of two states L and R, find a and b with `F(L, a) == F(R, b)`. There are 15 merges in total, and the root must be the common final state.

![](assets/hash_puzzles_9_screenshot.png)

## What I tried
First check: each merge is a 40-bit collision between two different states. That is a birthday problem with about 2^20 samples, so every merge is cheap in Python.

Dead end (quadratic scan): the first version added a check of the form `a in table.values()` inside the loop. Each step scanned the whole table, so the run did not finish. The bash call hit its 900-second limit with no output (`exit 124`). I removed the check, which left a plain dict lookup, and the run finished in about 47 seconds.

## Solution
### Stage 1 — one birthday merge
For a pair (L, R), store `F(L, a)` for each a in a dict. Then hash `F(R, b)` for each b, looking for a hit in the dict. A hit gives `a` and `b` with equal outputs.

```python
def find_collision(L, R):
    table = {}
    a = 0
    while True:
        table[F(L, a)] = a
        h = F(R, a)
        if h in table:
            return table[h], a
        a += 1
```

Checkpoint: `level 0 merge 0: a=0005e4e9 b=000cb177 -> 6982069e01`.

### Stage 2 — four levels, 15 merges
Level 0 merges states (0,1), (2,3), …, (14,15) into 8 states. Level 1 merges those into 4, level 2 into 2, and level 3 into the root. Each node also records which leaf nonces lead to it, so the path for every starting state can be replayed.

Checkpoint: `all 16 leaves converge to 2d2019aff1`. The script replays each starting state through its four recorded nonces and checks that it lands on the root.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 0005e4e9,000cb177;0008e3e6,0009f62f;00125958,0020947e;0000681e,000b4114;0005bccb,0007d770;0003473a,0026957e;0007d065,0007d2b1;0011f4b3,001b8994;0003c211,0018af8f;0005f7e6,00174a13;00029869,001b4f1d;0000ffa6,0006c88f;0000206a,000ae712;001505db,0025c479;0010771d,001159b4|2d2019aff1
stderr: all 16 leaves converge to 2d2019aff1
```

## Why it worked
- Truncating to 40 bits makes each merge a birthday problem, so 15 merges are feasible.
- The tree is built bottom-up, so each level's states become the next level's inputs.
- The replay check runs each starting state through its own path, which is the actual claim in the task.

## Flag
```flag
0005e4e9,000cb177;0008e3e6,0009f62f;00125958,0020947e;0000681e,000b4114;0005bccb,0007d770;0003473a,0026957e;0007d065,0007d2b1;0011f4b3,001b8994;0003c211,0018af8f;0005f7e6,00174a13;00029869,001b4f1d;0000ffa6,0006c88f;0000206a,000ae712;001505db,0025c479;0010771d,001159b4|2d2019aff1
```
