# optimizationfast — solving notes

Handout:
- `optimizationfast` — 18,592 bytes, stripped PIE ELF.
- `output.txt` — 128 hex chars. Same 64B-in / hex-out contract.
- Description adjectives: marvelous, animated, revolutionary,
  gargantuan, obscure, legendary, unforgettable, spectacular,
  neighborhood → acrostic **MARGO-LUS-N** → Margolus neighborhood
  (alternating 2×2-block CA). Dead end checked first: web-searching
  the phrase returned only irrelevant pages. Binary evidence only.

## Program map (from objdump)

- `main` @ 0x1169: zeroed buf + `fgets(buf, 65, stdin)` as before.
  Transform @ 0x14b0, four phases on the 64-byte buffer.
- Dead code (never called — source building blocks): bit
  unpack/pack helpers @ 0x12a0/0x1330, output-bit extractors
  @ 0x1370–0x13e0, state-build/accumulate @ 0x1220/0x1260.

### Phase 1 — NFSR per slot (@ 0x1501–0x1708)

Slots rotated by 3: `[3..10], [11..18], …, [51..58]` plus wrapped
`[59..63, 0, 1, 2]`. Per slot: unpack to 64-bit state
(`state[j] = bit(63−j)`), then iterate

```
state = (state >> 1) | (f(state) << 63)    /* f = circuit @ 0x1400 */
```

`N_c = ((((2c)^c)^0x51) * 0xfa6e) ^ 0x7b8` (c=0..6), wrapped slot
`0x561268`. Counts:

| slot | bytes | iterations |
|------|-------|------------|
| 0 | 3–10 | 5192566 |
| 1 | 11–18 | 5255300 |
| 2 | 19–26 | 5577946 |
| 3 | 27–34 | 5385120 |
| 4 | 35–42 | 5963342 |
| 5 | 43–50 | 6026204 |
| 6 | 51–58 | 5833378 |
| wrapped | 59–63,0–2 | 5640808 |

Total ≈ 44.9M NFSR steps. Refs: state-build @ 0x1520, feedback call
@ 0x1561, `memmove(state+1, state, 63)` @ 0x1576, accumulate
@ 0x15a0, store @ 0x15bc.

### Phase 2 — unpack (@ 0x170f–0x17a5)

`A[8i+lane] = bit(7−lane)` of buf[i], MSB first. 512 cells viewed as
64 cols × 8 rows toroidal grid, index `8*col + row`.

### Phase 3 — Margolus CA (@ 0x17b8–0x1b00)

Sweeps = `0x15100` = **86272**, parity p = 0,1,0,1,… alternating the
2×2 partition (odd p wraps: col pairs (63,0), row pair (7,0)).
Per block, one-count t (scalar code @ 0x1850/0x18f2/0x1990/0x1a3b):
t=2 → unchanged; t=3 → complement all 4, then swap diagonal pairs;
else (t=0,1,4) → complement all 4.

### Phase 4 — pack (@ 0x1b06…)

Inverse of phase 2, SSE-vectorised (`movups` @ 0x1e66, 0x2158, 0x23b6…).

## Debugging: ptrace dumping (no gdb available)

Wrote a ptrace dumper: breakpoints at phase boundaries
0x170d / 0x17ab / 0x1b06 to snapshot the buffer/grid between phases.
First version failed (`base=0x0`, peek I/O error) — child did
`raise(SIGSTOP)` before exec; removed.

DEAD END — CA phase mismatch in my simulator: phases 1–2 matched the
binary exactly, phase 3 differed in **248/512 cells, popcount
identical (266/266)**. Hypothesis: block geometry/wrap wrong.
Deciding evidence: single-step dumper hitting the CA outer-loop head
@ 0x17b8, dumping the 512-byte grid at `rsp+0xa0` after every sweep.
My rule/geometry reproduced **every binary step exactly (0 diffs per
step**, parity alternation correct) → geometry was right; only the
sweep count was wrong (I had 86784; loop bound is `0x15100` = 86272).
One-constant fix → P1/P2/P3 all match byte-for-byte.

## Forward validation

Simulator vs binary: 13/13 exact (uniforms 0x00/`A`/0xff/0x80,
6 randoms, newline at byte 9, short input, empty). Known vectors:
zeros → 128 hex zeros; `A`×64 → `6db745cc…5e152b654d6565c3256465b8edd74e7c59f6a1f1586b1ebb71c3156f3`.

## Inversion (reverse order)

1. Unpack output hex (inverse of pack).
2. CA⁻¹: inverse block rule, parities 86271…0. Forward rule is a
   per-block permutation told apart by output sum: `t_out=2` →
   identity; `t_out=1` (was t_in=3) → complement + diagonal swap;
   else complement.
3. Pack (inverse of unpack) → phase-1 output buffer.
4. NFSR⁻¹ per slot: feedback `f` is **affine in s[63] with
   coefficient 1** (appears only in final `^ s[63] ^ s[62] ^ s[60]`),
   so inverse step is unique:

```python
def ninv(Q):
    cand = (Q << 1) & ~1                       # s'[63] unknown yet
    old63 = bit63(Q) ^ f(cand)                 # f affine in s[63]
    return cand | old63
```

Apply `N_c` times per slot (wrapped slot first, then chunks 6..0).

## Verification

- `ninv(nfwd(x)) == x`: 1000/1000 random unit test.
- Inverter on 6/6 random binary outputs returns the original inputs;
  all-zero output → all-zero input.
- Inverting `output.txt` → 64 bytes; feeding them to the binary
  prints exactly `output.txt`.
- Recovered flag: 64 bytes, SHA-256
  `b163362feced4c7e13c544f1b2d4af81e14ea52c74f2164876493b3618b7d792`
  (flag text itself is in `writeup.md`).

So: Margolus CA from the acrostic, ground truth per-step from
ptrace dumps, count `0x15100`; invert via output-sum rule and the
affine-in-last-bit NFSR step.
