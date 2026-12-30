# Hash Puzzles 12: Carry Chain
**Category:** Crypto
**Points:** 1000
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and numpy (vectorized joins, 120-bit arithmetic in two 64-bit words)
**Original challenge description:**

```text
Thirty-two inputs. One target.

You've spent the entire series making hashes collide, converge, and cancel.

Now the operation has changed.

There is no XOR this time.

You're working in the additive group of integers modulo 2^120.

Find 32 distinct nonces, one from each independent hash domain, whose hash values add up to the exact target.

Hash function
There are 32 independent lanes, numbered 0 through 31.

For lane i and nonce n, define:
H(i, n) = SHA256(b"HP12|lane|" + bytes([i]) + BE32(n))[:15]

Where:
- bytes([i]) is the single raw byte containing the lane number.
- BE32(n) is the nonce encoded as exactly four unsigned big-endian bytes.
- SHA256 is the standard SHA-256 hash function.
- [:15] means the first 15 raw digest bytes.

Interpret the 15-byte digest prefix as an unsigned 120-bit big-endian integer.

Objective
Find exactly 32 integers: n0, n1, ..., n31

Such that: (sum_{i=0}^{31} H(i,n_i)) mod 2^120 = T

The target T, expressed as exactly 30 lowercase hexadecimal characters, is:
0e7b7e0b4cf7a8308a1dd067f00c7f

Restrictions
Each nonce must satisfy: 0 <= n < 2097152

All 32 nonces must be pairwise distinct.

Every nonce must be assigned to its corresponding lane. You cannot reorder lanes or reuse values.

The hash results are treated as integers.

The operation is ordinary integer addition modulo 2^120, not bitwise XOR.

Every bit of the 120-bit result must match the target.

Submission format
Submit exactly 32 comma-separated nonces.

Each nonce must be written as exactly six lowercase hexadecimal characters.

The first value belongs to lane 0, the second to lane 1, continuing through lane 31.

For example: 000001,000002,000003,...

This is only an incomplete format example, not a solution.

Your submission must contain:
- Exactly 32 hexadecimal values.
- Exactly six lowercase hexadecimal characters per value.
- Exactly 31 commas.
- No duplicate nonces.
- No spaces, newlines, 0x prefixes, or additional text.

Objective
Find any valid 32-element solution.

Your program must account for carries between bit positions while solving the modular sum equation.

The full SHA-256 digest is not being attacked. This challenge uses a deliberately truncated 120-bit output.

Thirty-two hashes. One hundred and twenty bits. Make the numbers add up.
```

## Challenge
For lane i and nonce n in 0 to 2097151, `H(i,n) = SHA256(b"HP12|lane|" + bytes([i]) + BE32(n))[:15]`, read as a 120-bit big-endian integer. Choose one distinct nonce per lane so that the sum mod 2^120 equals `0e7b7e0b4cf7a8308a1dd067f00c7f`.

![](assets/hash_puzzles_12_screenshot.png)

## What I tried
First check: this is XOR's additive cousin. XOR matching works bit by bit, but addition carries from lower bits into higher ones, so the join logic has to account for carries.

Dead end (memory): the machine has 2 cores and about 1.0 GB free at the start of this task, so holding all 32 leaf arrays at once was not an option. The run builds one level at a time and discards leaves as it goes.

## Solution
### Stage 1 — fold the target into lane 0, then use exact 120-bit addition
Subtract the target from lane 0 so that the goal becomes a sum of zero mod 2^120. Each value is stored as two words: the top 56 bits and the low 64 bits. Addition carries from the low word into the high word.

```python
def add(ahi, alo, bhi, blo):
    lo = alo + blo
    carry = (lo < alo).astype(np.uint64)
    hi = (ahi + bhi + carry) & MASK56
    return hi, lo
```

Checkpoint: the target is folded in, so every valid answer sums to zero mod 2^120.

### Stage 2 — five levels of band joins
Each level pairs groups and matches a band of bits so that the band of their sum is zero. The bands are 22, 20, 20, 20, and a final 38 bits. The band residues ignore carries from lower bands, so the band join is a filter, not an exact carry model.

Checkpoint: level 4 gives two groups of about 1.04M each, then `final: 4 candidate solutions`.

### Stage 3 — exact check
Each candidate is traced back to 32 nonces. The solver checks the nonces are distinct and in range, then sums the 120-bit hashes exactly and compares the sum mod 2^120 with the target. This check is what guarantees correctness; the band joins only narrow the list.

Checkpoint: the first candidate passed. Nonces: `[901702, 1756278, 941059, 187180, 1192275, 1476242, 1908964, 214090, 1942882, 143795, 1815363, 1843982, 830443, 996103, 1875286, 1144233, 387628, 751566, 179064, 1498788, 1401724, 1723707, 411586, 718112, 387975, 143345, 388229, 1015531, 2059360, 1517986, 1820130, 978054]`.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 0dc246,1acc76,0e5c03,02db2c,123153,168692,1d20e4,03444a,1da562,0231b3,1bb343,1c230e,0cabeb,0f3307,1c9d56,1175a9,05ea2c,0b77ce,02bb78,16dea4,15637c,1a4d3b,0647c2,0af520,05eb87,022ff1,05ec85,0f7eeb,1f6c60,1729a2,1bc5e2,0eec86
stderr: final: 4 candidate solutions
```

## Why it worked
- Addition differs from XOR only in its carries, so the sum's band is determined by the bands below it plus the carry.
- Working in two 64-bit words makes the carry from the low word explicit and keeps the arithmetic exact.
- The exact check at the end is the proof of correctness, so the approximate band logic is safe to use.

## Flag
```flag
0dc246,1acc76,0e5c03,02db2c,123153,168692,1d20e4,03444a,1da562,0231b3,1bb343,1c230e,0cabeb,0f3307,1c9d56,1175a9,05ea2c,0b77ce,02bb78,16dea4,15637c,1a4d3b,0647c2,0af520,05eb87,022ff1,05ec85,0f7eeb,1f6c60,1729a2,1bc5e2,0eec86
```
