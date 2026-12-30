# Hash Puzzles 11: Sixteen Lanes
**Category:** Crypto
**Points:** 900
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and numpy (vectorized joins)
**Original challenge description:**

```text
Eight wasn't enough.

Sixteen independent hash domains. Ninety-six bits. One exact target.

Your objective is to construct a 16-element solution satisfying a 96-bit XOR equation.

Every element must originate from a different input domain. You may select only one integer from each domain.

Hash function
There are 16 lanes, numbered 0 through 15.

For lane i and nonce n, define:
H(i, n) = SHA256(b"HP11|lane|" + bytes([i]) + BE32(n))[:12]

Where:
- bytes([i]) represents one raw byte containing the lane index.
- BE32(n) encodes the integer as exactly four unsigned big-endian bytes.
- SHA256 produces a 32-byte digest.
- [:12] selects the first 12 raw bytes, producing a 96-bit value.

Interpret each 12-byte result as an unsigned big-endian integer.

Objective
Find 16 integers: n0, n1, ..., n15

Such that:
H(0,n0) XOR H(1,n1) XOR H(2,n2) XOR H(3,n3) XOR H(4,n4) XOR H(5,n5) XOR H(6,n6) XOR H(7,n7) XOR H(8,n8) XOR H(9,n9) XOR H(10,n10) XOR H(11,n11) XOR H(12,n12) XOR H(13,n13) XOR H(14,n14) XOR H(15,n15)

equals the following exact 96-bit hexadecimal value:
817e51a589d2db3b84a483da

Restrictions
Every nonce must satisfy: 0 <= n < 1048576

All 16 nonces must be distinct.

The operation is bitwise XOR, not integer addition.

All 96 bits must match the target exactly.

Submission format
Submit exactly 16 comma-separated hexadecimal values.

Each nonce must be represented using exactly five lowercase hexadecimal characters.

The nonces must appear in lane order, from lane 0 through lane 15.

Example format:
00001,00002,00003,...

The example is incomplete and is not a solution.

Do not include spaces, 0x prefixes, newlines, or additional text.

Objective
Find any valid 16-element solution.

There is no requirement to discover a particular predetermined set of nonces.

Sixteen inputs. One fingerprint. No shortcuts.
```

## Challenge
For lane i and nonce n in 0 to 1048575, `H(i,n) = SHA256(b"HP11|lane|" + bytes([i]) + BE32(n))[:12]`, read as a 96-bit big-endian integer. Choose one nonce per lane, distinct, so that the XOR equals `817e51a589d2db3b84a483da`.

| Input | Size | Observable contents |
|---|---|---|
| Challenge statement | 1 screenshot | hash definition, lane count, nonce range, target value |

![](assets/hash_puzzles_11_screenshot.png)

## What I tried
First check: 16 lanes, each with 2^20 candidates. A direct search is impossible, but a 96-bit target with 16 lists of about 2^20 values fits the same birthday-style approach as Puzzle 10, with one more level.

Dead end (tuple unpacking): the first run hashed all 16 lanes and built level 1, then failed with `ValueError: too many values to unpack (expected 2)`. The join expected two arrays, but I had passed a (hi, lo) tuple. I changed the call to pass the two halves explicitly.

## Solution
### Stage 1 — fold the target into lane 0
Subtract the target from one lane. The sum of all sixteen values then becomes a plain XOR equal to zero. This removes the constant from the problem.

```python
if i == 0:  # fold the target into lane 0 so the goal becomes XOR == 0
    hi ^= np.uint64(T_HI)
    lo ^= np.uint64(T_LO)
```

Checkpoint: the target is now the XOR of 16 values that must be zero.

### Stage 2 — four levels of joins
Pair lanes and match the top 20 bits. Then match 20 bits again at the next two levels. The final join matches the remaining 36 bits.

Checkpoint: level sizes near 1.05M per group, then `final: 17 candidate solutions`.

### Stage 3 — reconstruct and verify
Trace each candidate back to 16 nonces. The solver checks that the nonces are distinct, that they are in range, and that the XOR of the 96-bit hashes equals the target.

Checkpoint: nonces `[4286, 505866, 48133, 104086, 785333, 979571, 64381, 447087, 408870, 465879, 69510, 645990, 427073, 526710, 8618, 124299]`.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 010be,7b80a,0bc05,19696,bfbb5,ef273,0fb7d,6d26f,63d26,71bd7,10f86,9db66,68441,80976,021aa,1e58b
stderr: final: 17 candidate solutions
```

## Why it worked
- Folding the target into one lane turns a fixed-target problem into the zero-XOR problem from Puzzle 10.
- Each join removes 20 bits, so the list sizes stay near 2^20 rather than growing.
- The final check is exact, so a wrong candidate from the joins cannot pass.

## Flag
```flag
010be,7b80a,0bc05,19696,bfbb5,ef273,0fb7d,6d26f,63d26,71bd7,10f86,9db66,68441,80976,021aa,1e58b
```
