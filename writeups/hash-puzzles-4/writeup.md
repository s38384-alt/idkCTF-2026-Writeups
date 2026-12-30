# Hash Puzzles 4
**Category:** Crypto
**Points:** 400
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and itertools
**Original challenge description:**

```text
Nine leaves. One root. The order matters.

You're given nine pieces of data and the SHA-256 Merkle root produced from a secret ordering of those pieces.

Reconstruct the original ordering.

Leaves
Each leaf has an index:
0: ember
1: cobalt
2: delta
3: quartz
4: orbit
5: willow
6: raven
7: atlas
8: pixel

Hashing rules
1. Convert each leaf's text to ASCII bytes.
2. Hash each leaf as SHA256(0x00 || leaf_bytes).
3. Hash each internal node as SHA256(0x01 || left_hash || right_hash).
4. If a tree level has an odd number of nodes, duplicate the final node at that level.
5. Continue until exactly one hash remains.

|| denotes byte concatenation. Internal hashes are raw 32-byte digests, not hexadecimal strings.

Target Merkle root
5c89132ff29b84f2fe5dee6ee6a5c37398b8795e77ed89d0319833640c5c8526

Submission
Submit the nine leaf indices in their correct order, separated by commas.

Example format:
0,1,2,3,4,5,6,7,8

Each index must occur exactly once.

The example is not necessarily the solution.
```

## Challenge
Nine named leaves (`0: ember` through `8: pixel`) and a target root. Leaves are hashed as `SHA256(0x00 || leaf)`, internal nodes as `SHA256(0x01 || left || right)`, and an odd level duplicates its last node. Submit the nine indices in order, separated by commas.

![](assets/hash_puzzles_4_screenshot.png)

## What I tried
First check: 9! = 362,880 orderings. Each ordering needs about 15 hashes, so an exhaustive search is cheap. I did not hit a dead end.

## Solution
### Stage 1 — exhaustive search over leaf orderings
Hash each leaf once with the 0x00 prefix, then for each permutation build the tree bottom-up, duplicating the last node at odd levels, and compare the root with the target.

```python
def root(order):
    level = [LEAF_HASH[i] for i in order]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [H(b"\x01" + level[k] + level[k + 1]) for k in range(0, len(level), 2)]
    return level[0].hex()
```

Checkpoint: exactly one ordering matches the target: leaf order `atlas, delta, pixel, ember, willow, cobalt, raven, quartz, orbit`, which is indices `7,2,8,0,5,1,6,3,4`. I checked that it is the only match across all 9! permutations.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 7,2,8,0,5,1,6,3,4
stderr: root matches for order (7, 2, 8, 0, 5, 1, 6, 3, 4)
```

## Why it worked
- Domain separation (0x00 for leaves, 0x01 for nodes) is what the rules define. Using the wrong prefix gives a different root, so the rules matter.
- The tree is small enough that the permutation space is the whole search.
- The odd-level duplication rule matters at the first level: nine leaves become ten, then five, and so on.

## Flag
```flag
7,2,8,0,5,1,6,3,4
```
