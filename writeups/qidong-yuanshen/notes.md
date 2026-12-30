# Notes — Qǐdòng Yuánshén

## Initial files

- Outer zip: 67,053,812 bytes.
- `zipinfo -1` inside it:
  - `irminsul_dump.raw.zst` — 67,032,061 bytes uncompressed member size.
  - `chall.sage` — 4,382 bytes; a checker taking `<handout_dir> <solution.json>`,
    with `archon_params.bin` inside the handout dir.
- `zstd -l` on the dump: 1 frame, 67,256,320 bytes uncompressed.
- Raw dump = 16,420 frames of 4096 bytes. Frame 0 is mostly printable text.

## Page 0

First 4088 bytes + u64 trailer. Parsed `<II` at offset 8, roots `<5Q` at 16,
crc32 over preceding bytes matches, then u16 hint_len and the hint text.

```text
version byte 1 n_pages 16420 n_roots 5
roots (15415, 15918, 15383, 1, 15411)
crc stored 0xfea0c78f calc preceding 0xfea0c78f
hint_len 4029
```

Hint summary I relied on:

- frame = 4088 body bytes + u64 trailer; `ordinal = trailer ^ crc32(body)`.
- Page tables are 512 u64 entries; entry bit0 present, bits12..51 target frame,
  bit62 leyline chunk, bit61 archon chunk.
- Walk a root: non-leaf entries chain, leaves carry exactly one tag bit.
  True walk revisits no frame; tagged leaves decode to ordinals `0..K-1` once.
- Stream key: `E` = leaf entries ordered by decoded ordinal,
  `KS = SHAKE256(b"irminsul-ks" || E, K*4088)`, plaintext is one zstd frame
  holding `u64le leyline_len || u64le archon_len || leyline_map.bin || archon_params.bin`.
- Leyline records repeat edges; per unordered pair XOR all payloads.
  Real instance reduces to a spanning tree. `gamma = nrec-(n-1)`, `U = n`,
  `alpha = digit sum of bob mod 2`,
  `R_k` = pairs whose tree-path sum of reduced `w[k]` equals `targets[k]`,
  `lam = SHA256(b"irminsul" || u64le(gamma) || u64le(U) || u64le(R_0..R_6))`.
- Archon blob binds lam via `SHA256(b"beta" || lam)`, gate pair via lam's
  low 32 bits, `A = a*k+b` first QR, four roots of A mod N, GF(256)/0x11d
  whip matrix and four 12-byte cores pinned by SHA-256.

## Frames and roots

Decoded ordinal = trailer XOR crc32(body). Data frames triggered this first:

```text
29 dec 0 present 258 nonleaf 67 leaf62 58 leaf61 69 both 64
```

So data chunks parse like random tables. I classified frames whose every
entry is 0 or present with only bits 0, 12..51, 61, 62 set:

```text
clean tables count 68
runs (1, 28), (15383, 15418), (15918, 15921)
root 1: tables 28, leaves 12775, all tag2, decoded 0..12774 exactly once
root 15383: tables 28, leaves 12775, all tag1, decoded 0..12774 exactly once
root 15415: tables 4, leaves 499, all tag2, decoded 0..498 exactly once
root 15918: tables 4, leaves 498, all tag2, decoded 0..497 exactly once
root 15411: tables 4, leaves 156 (78 tag1 + 78 tag2), decoded not small
  tag1 count 78 decoded min 51484293031436332
```

Root 15411 is a dead end: mixed tags and huge decoded ordinals.

## Decrypting candidates

Ordered leaf entries by decoded ordinal, bodies as chunks, XOR with KS.
Root 15383 uses the same physical chunk pool 29..12803 as root 1 but tag bit61:

```text
ruled out: decrypted head 3bc8ec46 is not a zstd frame
```

Roots 15415 / 15918 do decrypt to zstd and parse as complete instances
(crc32 fields ok, archon alpha matches leyline bob). Root 1:

```text
payload: leyline_len=234741676 archon_len=561 total=234742253
ley ver=2 tier=1 flags=0 n=2000000 nrec=10670067 bob_len=120
targets=(1457, 1748, 1061, 1677, 1240, 1394, 1466)
arc ver=4 tier=1 alpha=1 whipc=0 corec=0
mid bytes 329..338 = [4, 64, 12, 32, 20, 16, 2, 14, 29, 1]
```

Nested zstd CLI exits 1 over the zero padding after the frame, but emits
the full payload; I parse by the two length fields.

## Leyline reduction

Records are contiguous runs per unordered pair, `u < v`, weights are primes
2..113. Per-pair XOR (`reduceat` over run starts) equals the first payload
in every run here — I checked that rather than assuming it.

Decisive decoy ruling:

```text
root15415 ruled out: distinct edges 80000 != n-1 = 79999
root15918 ruled out: distinct edges 79998 != n-1 = 79999
root1 tree ok: n=2000000 edges=1999999 nrec=10670067 xor_vs_first mismatches=0
```

For root 1 the run children are exactly `hi = 1..1999999` in order with
`parent = lo < child`, so it is a rooted tree at 0 (depth 35 hops).

## Path sums -> lam

Counting pairs by brute force over 2,000,000 nodes is impossible, so I used
bottom-up LCA merging per dimension: at each node keep
`freq[d] = #nodes in the processed subtree parts at distance d from the node`,
count cross-child pairs with `d1 + d2 + w == target`, then insert the child.
Target <= 1748 caps the distance arrays. Small C helper; I validated it
against brute force on random trees, a path and a star:

```text
path n 100 ... OK
star n 100 ... OK
all ok
```

Full run took about 3 seconds standalone:

```text
0 2260927968
1 1210074967
2 1793333193
3 1092926128
4 2329056375
5 2416714714
6 2333049398
gamma=8670068 lam=10ed3433528945b4a89ec2ff9858bc462a2083b27ea40a29f1010bacce16669f beta match OK
```

`alpha`: bob digit sum 569, odd, matches archon alpha byte 1.

## Gate pair and modulus

`rho = u64le(lam[0..8]) mod 2^32 = 859106576`. Best divisor pair of `m = rho`
is (1, m); the anchored gate pair from the hint/checker construction:

```text
gate pair: a0=4428384653558662654 b0=4902647659968469160964694085537805825
```

Modulus check: `A` is 122-bit while N is 1023-bit, and the N hex has a long
zero run — primes must be close. Fermat at the first step:

```text
Fermat: step 0, p<q, both 3 mod 4: True
A = a0*1+b0, QR mod p and q OK
```

Both primes are 3 mod 4, so roots mod p/q are `pow(A, (prime+1)//4, prime)`;
CRT gives four roots of A mod N, sorted, each `r^2 % N == A`.

## Cores over GF(256)

Field poly 0x11d as in `chall.sage`. I inverted the 56x56 whip matrix V
(`whipc=0`) and checked `V * f_minus == tprime`. Per ring member i (roots +
lam + alpha), E is 12x12 full-rank at `corec=0`; rows 0..11 give
`u*u ^ u = fm[j]` with exactly two solutions each (they differ by 1).
Trying all 2^12 sign choices, applying `E^-1`, filtering by kept rows 14/15
and by the SHA-256 core pin left exactly one core per member:

```text
whip inversion OK: V * f_minus == tprime
core1 recovered (hash match)
core2 recovered (hash match)
core3 recovered (hash match)
core4 recovered (hash match)
```

## Verification

Consolidated `solve.py`:

```text
$ python3 solve.py <handout.zip>
stdout: exactly one line (the flag), 38 bytes incl. newline in my rerun
stderr: per-root checkpoints shown above
exit 0 in ~14s
```

Checker rerun against the extracted `archon_params.bin` and the solution
data (lam, alpha, a0, b0, roots, cores):

```text
ALL CHECKS PASSED
```

Fingerprints from my rerun:

- raw dump: 67,256,320 bytes,
  sha256 31031cb9c2961f0d0b784c97f422f8c70bbc4122fd6d065321ccd4dc1f08c9e5
- nested decompressed payload: 234,742,253 bytes,
  sha256 7021c206df576a4a05630eddf17bab2e78e2c30216a9d242727a663fb541e579
- archon_params.bin: 561 bytes,
  sha256 5ae7470060096e945ef73a01b201fb670f1efd825824b2b356debc8a80c0dce9
