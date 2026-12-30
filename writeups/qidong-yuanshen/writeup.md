# Qǐdòng Yuánshén
**Category:** Misc / Forensics
**Points:** 300
**Author:** unknown · writeup by Zir (PJSEC)
**Tools:** Python 3, `zstd`, NumPy, `cc` (embedded counting helper), `chall.sage` (verification only)
**Original challenge description:** Descend through Irminsul's frames, mend the Ley Lines until the world resonates, then reverse the seal at the gate and speak the Primordial Word.

## Challenge

I was given a zip with a compressed raw memory dump and a checker script.
Following the true stream of frames should recover a Ley Line map and an
Archon blob, and only the true instance satisfies every binding invariant.

| File | Size (bytes) | Observable contents |
|---|---|---|
| handout zip | 67,053,812 | zip archive |
| `irminsul_dump.raw.zst` | 67,032,061 | zstd-compressed raw dump |
| `chall.sage` | 4,382 | checker; reads a handout dir + `solution.json` |
| dump after `zstd -dc` | 67,256,320 | 16,420 frames × 4096 bytes, frame 0 starts `IRMSDMP\x01` |

![](assets/qidong_yuanshen_screenshot.png)

## What I tried

First I listed the zip, checked the zstd frame, and opened raw frame 0. It
parses as `n_pages=16420`, `n_roots=5`, roots `[15415, 15918, 15383, 1, 15411]`,
its crc32 matches, and the rest is a long text hint describing frames, page
tables, Ley Lines and the Archon blob. That confirmed the format was
documented in page 0, so I worked from the hint instead of guessing.

My first walker followed every present entry in every frame. Data chunks
parse like random page tables, so the queue explodes into data frames.
Classifying frames first fixed it: only 68 frames have every entry zero or
present with only bits 0, 12..51, 61, 62 — `clean tables count 68`. So I
only walked clean tables.

Root `15411` was a dead end: 78 tag61 + 78 tag62 leaves pointing at data
frames, decoded ordinals huge (`tag1 count 78 decoded min 51484293031436332`).
That ruled it out as a walk.

Root `15383` looked perfect (28 tables, 12,775 leaves, ordinals `0..12774`
once) but shares root `1`'s chunk pool with the other tag bit. Its decrypted
head was `3bc8ec46`, not a zstd frame. That confirmed the tag bit matters,
not just the chunks.

Roots `15415`/`15918` were the dangerous decoys: they decrypt, parse, and
pass both crc32 fields, but fall on the tree invariant — `distinct edges
80000 != n-1 = 79999` and `79998 != n-1`. A complete-looking instance is
not enough; the edge count decides.

## Solution

### Stage 1 — Read page 0, classify frames, walk roots

```python
ordinal = trailer ^ (zlib.crc32(body_4088) & 0xffffffff)
allowed = 1 | (((1 << 40) - 1) << 12) | (1 << 61) | (1 << 62)
clean = all(e == 0 or ((e & 1) and not (e & ~allowed)) for e in entries)
roots = unpack_from("<5Q", page0_body, 16)
```

So there are 68 clean tables, and walking only those gives four roots whose
leaves decode to `0..K-1` exactly once. That confirmed the candidate set.

### Stage 2 — Decrypt the walks, reduce the Ley Lines

```python
E  = b"".join(pack("<Q", leaf_entry[k]) for k in range(K))       # by ordinal
KS = shake_256(b"irminsul-ks" + E).digest(K * 4088)
plain = xor(chunk_bodies_by_ordinal, KS)                          # zstd frame
red = np.bitwise_xor.reduceat(w, run_starts, axis=0)              # per pair
```

So root `1` yields `n=2,000,000`, 1,999,999 runs ordered by child `1..n-1`
with `parent < child`, and the XOR reduction equals the first payload in
every run (mismatches = 0). That confirmed a rooted tree, not just a blob.

### Stage 3 — Tree-path sums give lam

```python
# per dimension k, bottom-up at each LCA: count cross-child pairs
pair_count += freq_child[d] * freq_here[target_k - (d + w)]
lam = sha256(b"irminsul" + u64(gamma) + u64(n) + u64s(R_0, ..., R_6))
```

I ran this as a small C helper (distances capped by the target, ≤1748) and
validated it against brute force on random trees, a path and a star first.
That confirmed the counts: `gamma=8670068`, lam =
`10ed3433528945b4a89ec2ff9858bc462a2083b27ea40a29f1010bacce16669f`, and
`SHA256(b"beta"||lam)` matched the Archon blob.

### Stage 4 — Reverse the seal, factor N, get the four roots

```python
rho = int.from_bytes(lam[:8], "little") % 2**32        # 859106576, pair (1, m)
a0, b0 = gate_pair(lam)                                 # smallest |a|+|b|
x = ceil_isqrt(N); y = isqrt(x*x - N)                   # hits at step 0
p, q = x - y, x + y                                     # both 3 mod 4
```

So `A = a0*1 + b0` and A is a QR mod p and q; CRT gives the four square
roots of A mod N. That confirmed the gate pair is the anchored member —
selected by lam, not by trial.

### Stage 5 — Invert the whip, solve the cores

```python
fm = V_inv @ tp                       # GF(256)/0x11d, check V @ fm == tp
opts = [u for u in range(256) if gmul(u, u) ^ u == fm[j]]   # exactly 2 each
core = E_inv @ uvec                   # 2^12 tries, rows 14/15 + SHA pin filter
```

So each ring member had exactly one core matching its SHA-256 pin — lam, roots and gate pair confirmed bound.

### Solver and verification

Repo-root command (stdout = flag line only, checkpoints on stderr):

```text
python3 solve.py qidong-yuanshen-player-handout.zip
```

Decisive stderr lines, trimmed: `[dump] clean table frames: 68`;
`root 15415 ruled out: distinct edges 80000 != n-1 = 79999`; `beta match OK`.
Fingerprints: raw dump SHA-256 `31031cb9…c9e5`; nested payload
`7021c206…e579` (full hashes in my notes).
I also ran `chall.sage` on the extracted Archon blob with the same values;
its first stdout line was `ALL CHECKS PASSED` (flag line not reproduced).

## Why it worked

- Clean-table classification pruned data frames mimicking page tables; the
  ordinal permutation and zstd magic separated the true tag62 stream from
  its tag61 twin sharing the same chunks.
- The decoys were complete except for the tree invariant: exactly `n-1`
  distinct edges with `parent < child` made root `1` a rooted tree, and
  only its lam satisfied the beta binding.
- Bottom-up LCA frequency merging counted target path-sums in seconds
  instead of enumerating ~10^12 pairs; capping by target and validating
  on small trees kept it trustworthy.
- The reversed seal is anchored by lam (`rho` → divisor pair → smallest
  `|a|+|b|`), and `A = a0*1+b0` pinned the same pair on the RSA side,
  where Fermat step 0 worked because the primes are close, both 3 mod 4.
- Inverting the whip over GF(256) undid the last mixing layer; `u^2+u`
  being 2-to-1 plus two kept rows and a SHA-256 pin made each core unique.

## Flag

```flag
idk{c4e29708f2a96c30901efbe08dfdf5db}
```
