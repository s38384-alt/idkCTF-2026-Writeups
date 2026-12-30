# Hash Puzzles 10: Eightfold
**Category:** Crypto
**Points:** 800
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and numpy (vectorized joins)
**Original challenge description:**

```text
Eight different inputs.

Eight different hashes.

One impossible-looking equation.

You've reached the final hash puzzle. Your objective is to find eight integers that satisfy a 72-bit XOR constraint.

Brute force is not going to be your friend.

Hash function
There are eight independent input domains called lanes, numbered 0 through 7.

For each lane i and nonce n, define:
H(i, n) = SHA256(b"HP10|lane|" + bytes([i]) + BE32(n))[:9]

Where:
- i is an integer between 0 and 7.
- n is an unsigned integer between 0 and 262143.
- bytes([i]) is one raw byte containing the lane index, not its ASCII decimal representation.
- BE32(n) is the nonce encoded as four unsigned big-endian bytes.
- [:9] takes the first nine raw digest bytes, giving a 72-bit value.

Interpret each resulting nine-byte value as an unsigned big-endian integer.

Objective
Find eight integers: n0, n1, n2, n3, n4, n5, n6, n7

Such that:
H(0,n0) XOR H(1,n1) XOR H(2,n2) XOR H(3,n3) XOR H(4,n4) XOR H(5,n5) XOR H(6,n6) XOR H(7,n7) = 0

Every nonce must satisfy: 0 <= n < 262144

All eight nonce values must be distinct.

The operation is bitwise XOR, not addition.

All 72 bits of the result must equal zero.

Submission format
Submit exactly eight comma-separated nonce values.

Every nonce must be encoded using exactly five lowercase hexadecimal characters.

Example format:
00001,00002,00003,00004,00005,00006,00007,00008

This is only a formatting example and is not a valid solution.

The nonces must appear in lane order, from lane 0 through lane 7.

Restrictions
- Exactly one nonce per lane.
- No duplicate nonce values.
- All nonce values must be within the specified range.
- No extra spaces, text, or prefixes.
- The XOR of all eight 72-bit hash values must be exactly zero.

Your objective
Find a valid eight-element solution.

You are not required to find a full SHA-256 collision. This challenge uses a deliberately truncated hash and an eight-way XOR constraint.

Eight inputs. Seventy-two bits.

Make them disappear.
```

## Challenge
For lane i and nonce n in 0 to 262143, `H(i,n) = SHA256(b"HP10|lane|" + bytes([i]) + BE32(n))[:9]`, read as a 72-bit big-endian integer. Choose n0…n7 with distinct nonces, one per lane, so that the XOR of all eight values is zero. Submit five-hex-digit nonces in lane order.

![](assets/hash_puzzles_10_screenshot.png)

## What I tried
First check: brute force over all eight lanes is 2^144 combinations, which is out of reach. The XOR structure suggests a generalized birthday approach instead.

Dead end (back-tracing bug): the first version reported `level3: 56 solutions` and then `no valid solution in this batch`. The reconstruction mapped indices to the wrong lane pairs. I rewrote the back-trace so each level looks up the correct child indices, and the first candidate then passed the full check.

## Solution
### Stage 1 — three-level XOR join
Join lanes in pairs, matching the top 16 bits so their XOR has zero there. Then join pairs of pairs on 18 bits, and finally join the two halves on the remaining 38 bits.

```python
(hi, lo), ia, ib = join(lanes[2*k], lanes[2*k+1], 56, 72)   # level 1: top 16 bits
(hi, lo), ia, ib = join(L1[2*g], L1[2*g+1], 38, 56)         # level 2: 18 bits
(hi, lo), ia, ib = join(L2[0], L2[1], 0, 38)                # level 3: 38 bits
```

Checkpoint: `level1 group 0: 1048360 items`, `level2 group 0: 4195363 items`, `level3: 56 solutions`.

### Stage 2 — reconstruct and verify
Each level stores the child indices it used. A solution is traced back to eight nonces, then checked from scratch: the XOR of the eight SHA-256 prefixes must be zero, nonces must be distinct, and all must be in range.

Checkpoint: nonces `[4975, 77084, 56920, 143341, 216559, 230393, 39840, 235082]`.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 0136f,12d1c,0de58,22fed,34def,383f9,09ba0,3964a
stderr: nonces: [4975, 77084, 56920, 143341, 216559, 230393, 39840, 235082]
```

## Why it worked
- Joining on a band of bits turns a 72-bit XOR into a sequence of smaller matches, each about 2^20 items.
- The XOR of two values with equal band bits has zero in that band, so later levels only need to match the next band.
- The final check uses SHA-256 directly, so a mistake in the join or the trace cannot produce a false answer.

## Flag
```flag
0136f,12d1c,0de58,22fed,34def,383f9,09ba0,3964a
```
