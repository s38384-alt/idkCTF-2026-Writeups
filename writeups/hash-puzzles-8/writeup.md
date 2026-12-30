# Hash Puzzles 8
**Category:** Crypto
**Points:** 600
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 with hashlib and struct
**Original challenge description:**

```text
Hash Puzzles 9: Second Opinion

One message. One hash.

Surely there can't be another.

You've been given a deterministic message consisting of 262,144 blocks and its cryptographic commitment.

Your objective is to construct a different message of exactly the same length that produces the same commitment.

You cannot submit the original message.

The hash function
The hash maintains a 40-bit internal state, represented as exactly five bytes.

The initial state is:
state = SHA256(b"HP9|IV")[:5]

Each message block is an unsigned 32-bit integer encoded as four bytes in big-endian order.

The compression function is:
F(state, word) = SHA256(state || BE32(word))[:5]

Here, || means byte concatenation. All truncation uses raw digest bytes, not hexadecimal characters.

Process each block in order, replacing the state with the result of F.

After all 262,144 blocks, calculate the commitment:
SHA256(b"HP9|FINAL|" || state || BE32(262144))

The final commitment is the full 32-byte SHA-256 digest, represented in lowercase hexadecimal.

The original message
The original message contains 262,144 blocks, indexed from 0 through 262143.

Generate block i as:
block[i] = int.from_bytes(SHA256(b"HP9|original|" + BE32(i))[:4], "big")

The original commitment is:
8b6844e8fbed3c74302032708b2ec42e8bc1ee225322157e044dbec9dbc085d2

Your objective
Construct a second message that:
- Contains exactly 262,144 blocks.
- Differs from the original message in at least 60,000 block positions.
- Produces the exact same final commitment.
- Can be reconstructed from the compact certificate described below.

Expandable message construction
Your certificate contains exactly 17 collision stages, indexed 0 through 16.

At stage i, the current hash state is S.

You must provide two unsigned 32-bit integers a[i] and b[i] that define two possible branches.

Short branch:
One block containing a[i].
Its resulting state is: F(S, a[i])

Long branch:
Exactly 2^i copies of a fixed filler block, followed by one block containing b[i].

The filler is:
FILL(i) = (0xA5A5A5A5 ^ ((0x9E3779B9 * (i + 1)) & 0xFFFFFFFF))

Both branches must produce the same resulting 40-bit state.

The next stage begins with that shared state.

Repeat for all 17 stages.

Bridging into the original message
Let H[j] represent the original hash state after processing its first j blocks.

After all 17 collision stages, call the resulting state S17.

Choose:
- An integer j satisfying 65536 <= j <= 131089.
- One 32-bit bridge block bridge.

The bridge must satisfy: F(S17, bridge) == H[j]

Expanding the certificate
The total number of blocks before the bridge must equal j - 1.

Calculate: mask = j - 1 - 17

For each stage i:
- If bit i of mask is zero, use the short branch.
- Otherwise, use the long branch.

The selected 17 branches must produce exactly j - 1 blocks.

Append the bridge as block j - 1.

Then append the original blocks with indices j through 262143.

This constructs a full message containing exactly 262,144 blocks.

Submission format
Submit one line:
j|bridge|a0,b0;a1,b1;...;a16,b16

Where:
- j is a decimal integer with no leading zeroes.
- Every block value is exactly eight lowercase hexadecimal characters.
- Pairs are separated by semicolons.
- Exactly 17 pairs are required.
- Do not include spaces or additional text.

Your goal
Produce a certificate whose reconstructed message has the same final commitment as the original, despite differing in at least 60,000 block positions.

Same length. Same hash. Different history.
```

## Challenge
A 40-bit state hash over 262,144 blocks, followed by a commitment `SHA256(b"HP9|FINAL|" || state || BE32(262144))`. The original message is generated from `SHA256(b"HP9|original|" || BE32(i))`. The certificate has 17 collision stages, a bridge block, and a choice of j in 65536 to 131089. The second message must differ in at least 60,000 positions.

![](assets/hash_puzzles_8_screenshot.png)

## What I tried
First check: recomputing the original commitment. The script asserts it equals `8b6844e8…d2`, so the message generator and the hash match the statement.

Dead end: none recorded in the session; the search design worked as planned.

## Solution
### Stage 1 — 17 expandable collision stages
At stage i, the short branch is one block `a`, and the long branch is 2^i filler blocks followed by `b`. Both must lead to the same state. The search is a birthday collision between the short state and the long state, computed from the current state.

```python
T = S
for _ in range(2 ** i):
    T = F(T, FILL(i))
a, b = collide(S, T)
stages.append((a, b))
S = F(S, a)
```

Checkpoint: each stage satisfies `F(S, a) == F(T, b)`. The stage outputs are in the submission.

### Stage 2 — bridge into the original message
After the stages, the state S17 is fixed. The script searches for a bridge block whose output equals an original prefix state `H[j]` for some j in 65536 to 131089.

Checkpoint: `bridge found after 767128 tries: j=93320 bridge=000bb497`.

### Stage 3 — expand the certificate and verify
The mask is `j - 1 - 17 = 93302`. For each stage, bit i selects the long branch or the short branch. The selected branches make exactly j − 1 blocks, then the bridge, then the original blocks from index j onward.

Checkpoint: `length: 262144 differing positions: 93320 commitment match: True`.

### Solver and verification
From this folder, run `python3 solve.py`.

```
stdout: 93320|000bb497|00020d55,00076fc8;0009ab71,000cfcaf;0001c864,0011f1b1;00026eba,002129f5;001361dd,0016d92d;0013cb54,0019a7af;00063aa7,0009499d;0010d371,001181e8;00049c89,002085c3;00098af2,000e034a;00092698,0009f6ed;001c1d8e,0025d135;0002cbf3,00235a81;0004ffa5,001c7a05;00005b5a,00250cfc;0008d693,000ba402;000018f3,00034cd4
stderr: original commitment verified
stderr: length: 262144 differing positions: 93320 commitment match: True
```

## Why it worked
- Each stage pairs a short and a long history into one state, so the bit mask chooses a length without changing the final state.
- The bridge matches one original prefix state, so the reconstructed message rejoins the original at block j.
- Checking the commitment and the difference count on the rebuilt message is what confirms the certificate.

## Flag
```flag
93320|000bb497|00020d55,00076fc8;0009ab71,000cfcaf;0001c864,0011f1b1;00026eba,002129f5;001361dd,0016d92d;0013cb54,0019a7af;00063aa7,0009499d;0010d371,001181e8;00049c89,002085c3;00098af2,000e034a;00092698,0009f6ed;001c1d8e,0025d135;0002cbf3,00235a81;0004ffa5,001c7a05;00005b5a,00250cfc;0008d693,000ba402;000018f3,00034cd4
```
