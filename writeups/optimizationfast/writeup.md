# optimizationfast

- **Category:** Reverse Engineering
- **Points:** 500
- **Author:** pork_roast/Highest-Climber
- **Tools:** `objdump`, `gcc` (ptrace dumpers, C simulator/inverter), `python3` with `numba`
- **Original description:** "This challenge is about a marvelous, animated, revolutionary, gargantuan, obscure, legendary, unforgettable, and spectacular neighborhood."

## Challenge

The hardest variant in the series: stripped PIE binary, same 64-byte
in / 128-hex out contract, but the transform stacks four phases — a
nonlinear feedback shift register per 8-byte slot, a bit unpack to a
512-cell grid, a cellular automaton run for tens of thousands of
sweeps, and a repack. The description's adjectives start with
M-A-R-G-O-L-U-S-N: a deliberate acrostic for the **Margolus
neighborhood**, the alternating 2×2-block CA tiling. That was worth
more than any web search (searching the phrase itself only returned
irrelevant pages — a dead end I closed quickly).

| File | Size | Observable contents |
|------|------|---------------------|
| `optimizationfast` | 18,592 bytes | Stripped PIE ELF executable (no symbols) |
| `output.txt` | 128 bytes | 128 lowercase hex characters (64 bytes) |

![](assets/optimizationfast_screenshot.png)

## What I tried

The interesting failure was in the CA phase. After building a full
forward simulator, phases 1 and 2 matched the binary's memory exactly,
but phase 3 (the CA) was wrong: 248 of 512 cells differed — yet the
popcount was identical (266/266). Same number of ones, wrong places.
That pattern pointed at geometry: maybe my 2×2 block partition (which
cells group together, wrap-around, parity order) was off, while the
rule itself conserved the count.

I was wrong. With no `gdb` available I wrote a small ptrace dumper
that stopped the binary at the CA outer-loop head and dumped the
512-cell grid after every single sweep. My rule/geometry reproduced
**every** binary step exactly — 0 differing cells per step — so the
block rule and parity alternation were right all along. The bug was
purely arithmetic: I had used 86,784 sweeps; the loop bound in the
disassembly is `0x15100` = **86,272**. After that one-constant fix,
all three phase boundaries matched the binary byte-for-byte. So:
identical popcount + wrong cells suggested geometry, but per-step
ground truth showed only the count was wrong.

## Solution

### Stage 1 — phases 1–2: NFSR slots, then unpack

`main` is again the zeroed-buffer `fgets(buf, 65, stdin)`. Phase 1
runs a nonlinear feedback shift register on eight 8-byte slots
rotated by 3 (slots at `3+8c`, plus a wrapped slot
`[59..63, 0, 1, 2]`). Each slot is unpacked MSB-first into a 64-bit
state `s[0..63]` and stepped `N_c = ((((2c)^c)^0x51) * 0xfa6e) ^ 0x7b8`
times (wrapped slot: `0x561268` steps):

```c
state = (state >> 1) | (f(state) << 63);   /* f = boolean circuit @0x1400 */
```

Phase 2 unpacks each byte MSB-first into cells `A[8i+lane]`, a
64-column × 8-row toroidal grid. That confirmed the front half:
ptrace dumps at the phase boundaries (`0x170d`, `0x17ab`) matched my
simulator exactly.

### Stage 2 — phase 3: the Margolus CA

86,272 sweeps alternating the 2×2 partition parity `p = 0,1,0,1,…`
(odd partitions wrap toroidally). Per block with one-count `t`:
`t=2` → unchanged; `t=3` → complement all four cells, then swap the
two diagonal pairs; otherwise → complement all four. With the correct
count (`0x15100`), the dump at `0x1b06` matched — the binary and my
sim agreed cell for cell. That confirmed the whole forward transform;
the simulator then matched the binary on 13/13 inputs (uniforms,
randoms, newline/short/empty).

### Stage 3 — invert: two small observations do all the work

Undo in reverse (unpack → CA⁻¹ → pack → NFSR⁻¹ per slot):

- **CA⁻¹ via output sum:** the forward rule's output sum identifies
  the case (`t_out = 2` → identity; `t_out = 1` → it was `t=3`:
  complement + diagonal swap; else complement). Applying the inverse
  rule for parities 86271…0 undoes every sweep — no state to recover.
- **NFSR⁻¹ via affineness:** the feedback circuit ends in
  `… ^ s[63] ^ s[62] ^ s[60]`, i.e. `f` is affine in the oldest bit
  `s[63]` with coefficient 1. So stepping backwards is unique: shift
  back, then `s[63] = new_bit ^ f(state with s[63] := 0)`.

```python
def ninv(Q):                      # one inverse NFSR step
    cand = (Q << 1) & ~1          # s'[63] unknown; everything else known
    old63 = bit63(Q) ^ f(cand)    # f is affine in s[63] with coeff. 1
    return cand | old63
```

Random tests confirmed `ninv(nfwd(x)) == x` (2000/2000), and inverting
six random binary outputs returned the original inputs — the whole
inverter was sound before touching the target. So both "hard" phases
fall to a one-line observation each.

### Solver and verification

From the challenge folder (with the handout `output.txt` next to
`solve.py`):

```bash
python3 solve.py output.txt > flag.bin
```

`stdout` receives the raw 64 flag bytes; `stderr` gets short progress
lines (`CA undone`, then one per chunk). It finishes in a few seconds.
`--forward input.bin` prints the hex the binary would print. The
decoded flag is 64 bytes with SHA-256 fingerprint
`b163362feced4c7e13c544f1b2d4af81e14ea52c74f2164876493b3618b7d792`.
That confirmed the recovery: feeding the flag to `optimizationfast`
prints exactly `output.txt`.

## Why it worked

- The acrostic named the CA neighborhood; per-step ptrace dumps then separated "rule wrong" from "count wrong" — the actual bug was one constant (`0x15100`, not 86784).
- When a phase's output popcount matches but cells differ, suspect count/geometry before rewriting the rule — and get ground truth one step at a time.
- A feedback function affine in the shifted-out bit makes an NFSR step uniquely invertible; check the last XORs of the circuit first.
- The Margolus rule is invertible from the output sum alone, so 86k sweeps undo without any search.

## Flag

```flag
idk{Th15_1s_T00_f4St_F0r_m3_8ut_h0W_Ab0ut_Y0u_cd1a8ee7fcae02f53}
```
