# optimization2

- **Category:** Reverse Engineering
- **Points:** 200
- **Author:** pork_roast/Highest-Climber
- **Tools:** `objdump`, `python3`, `gcc` (C cross-check simulator)
- **Original description:** "I've saved so much time through compiler optimization. I've saved so much memory through stripping. But you're going to spend so much time because of it."

## Challenge

This time the binary is stripped and the transform is much heavier:
eight chunks, each pushed through several reversible stages with large
iteration counts. Same I/O shape as before — 64-byte flag in, 128 hex
chars out — and I'm given the output.

| File | Size | Observable contents |
|------|------|---------------------|
| `optimization2` | 14,496 bytes | Stripped ELF executable (no symbols) |
| `output.txt` | 128 bytes | 128 lowercase hex characters (64 bytes) |

![](assets/optimization2_screenshot.png)

## What I tried

Two things wasted real time here, and both are worth naming.

First, I modeled the input read as "first 64 bytes of stdin" (a raw
`fread`). My simulator kept disagreeing with the binary on some random
inputs. The deciding evidence: the raw-mode simulator mismatches the
binary **iff** a `0x0a` byte occurs at a position < 63. That pattern
points at one culprit — `main` zeroes the buffer and calls
`fgets(buf, 65, stdin)`, so the effective input is the first line
(up to and including the first newline), zero-padded. An interior
newline silently truncates everything after it.

Second, I tried to be clever about `pass1` (a per-chunk diffusion
pass over the whole 64-byte buffer): constant-state and
accumulate-sum shortcuts. They diverged from the binary on random
inputs. The literal reading — the XOR sum is taken over the
*partially updated* buffer, sequentially — matched immediately. So:
read the input the way the binary reads it, and simulate the pass
the way the loop runs it, not the way that looks cleaner.

## Solution

### Stage 1 — map the program before touching math

`main` @ `0x1169` is the `fgets` reader above. The transform @ `0x12f0`
works **in place on one 64-byte buffer**, 8 chunks of 8 bytes; chunk
outputs feed later chunks, so order matters. Two standalone helpers
(state-build @ `0x1220`, accumulate @ `0x1260`) are never called — but
inlined copies of them appear inside the chunk loop, and reading the
standalone versions first made the inlined ones legible, like a
Rosetta stone the compiler left behind. So the uncalled helpers were
documentation, not dead ends.

### Stage 2 — write down the per-chunk pipeline

For each chunk `c` (slot = 8 bytes, little-endian):

1. `pass1`: for `j = 0..63`: `dl = XOR(buf[k], k != j)` over the
   partially updated buffer; `dl = rol8(dl, 1)`; `buf[j] += dl`.
2. LCG: `v = v * 0xc5 + 0xa9 (mod 2^64)`, repeated
   `esi = (r9d ^ 0x30f9) & 0xfffff` times, where `r9d` starts at 0 and
   grows by `0x71edd` per chunk.
3. `pass1` again.
4. Unpack the slot MSB-first into a 64-bit state, then run a linear
   feedback shift register `r13d = (r10d ^ 0x5bd1) & 0xfffff` times
   (`r10d` grows by `0x38de82` per chunk); feedback is the XOR of state
   bits 13, 21, 34, 35, 43, 45, 51, 63, shifted in with `memmove`.
5. Repack the state into the slot.

The core of `pass1` is five lines:

```python
def pass1(buf):
    for j in range(64):
        dl = 0
        for k in range(64):
            if k != j: dl ^= buf[k]      # buf is being updated in place
        dl = ((dl << 1) | (dl >> 7)) & 0xFF
        buf[j] = (buf[j] + dl) & 0xFF
```

That confirmed the fgets model too: with literal `pass1` + `fgets`
semantics, my simulator matched the binary on 47/47 Python checks
(uniforms, randoms, newline positions, empty/short inputs) and 18/18
for a C transliteration.

### Stage 3 — invert every stage, chunks in reverse

Each stage is invertible, so I ran the pipeline backwards (chunks
7→0; per chunk: LFSR⁻¹, pass1⁻¹, LCG⁻¹, pass1⁻¹):

- `pass1`⁻¹: forward is `y[j] = x[j] + rol1(prefix_y[j] ^ suffix_x[j])`,
  so recovering `x` from `j = 63` down makes the suffix-XOR known step
  by step.
- LCG⁻¹: the `n`-fold map is affine `x ↦ A·x + C (mod 2^64)` with `A`
  odd, hence invertible (this also fast-forwards the huge counts).
- LFSR⁻¹: one step backwards is determined (tap 63 covers bit 0), and
  the same GF(2) matrix-power trick fast-forwards it.

So inversion is mechanical once the forward pipeline is exact — no
search anywhere.

### Solver and verification

```bash
python3 solve.py output.txt > flag.bin
```

In this default mode `stdout` receives the raw 64 flag bytes and
`stderr` stays empty; `--forward input.bin` instead prints the
128-char hex the binary would print. The decoded flag is 64 bytes with
SHA-256 fingerprint
`8fe6de557d873d706f07e1eebb66f7eca8aa1ccbe418062198d0beafa961303c`.
That confirmed the result end-to-end: re-running the flag through the
binary (with or without a trailing newline) prints exactly
`output.txt`.

## Why it worked

- The input-reader is part of the transform: `fgets` truncation explained every simulator mismatch at once.
- Uncalled helper functions, read first, decoded their inlined copies in the stripped hot loop.
- Affine (LCG) and linear (LFSR) stages fast-forward and invert by exponentiation instead of stepping millions of times.
- "Invert stage by stage, in reverse order" turns a scary pipeline into bookkeeping.

## Flag

```flag
idk{G3tT1ng_f4stEr_f0R_m3_4nd_S10w3r_For_y0U_7cb495cd50e9082f15}
```
