# optimization3

- **Category:** Reverse Engineering
- **Points:** 300
- **Author:** pork_roast/Highest-Climber
- **Tools:** `objdump`, `gcc`, `python3` with `numba`
- **Original description:** "Everyone knows Rivest because of RSA. A little known paper from 2001 helped me write this challenge."

## Challenge

Stripped binary again, same I/O contract (64-byte flag in, 128 hex
chars out), but the per-chunk core is now a fixed polynomial map over
Z/2⁶⁴ iterated millions of times. The 2001 paper is Rivest–Shamir–
Tauman's ring-signatures work — trapdoor permutations on a ring — and
that flavour ("close the cycle in the ring") turned out to be the
actual solving idea, not just decoration.

| File | Size | Observable contents |
|------|------|---------------------|
| `optimization3` | 14,488 bytes | Stripped ELF executable (no symbols) |
| `output.txt` | 128 bytes | 128 lowercase hex characters (64 bytes) |

![](assets/optimization3_screenshot.png)

## What I tried

Two wrong turns, both instructive.

First, the binary contains very readable standalone helpers: a
power-by-squaring routine @ `0x1270` (very RSA-shaped, matching the
Rivest hint) and three stepwise functions @ `0x1320`/`0x1340`/`0x1370`
that seem to build the chunk map term by term. I started lifting
logic from them. The deciding check was boring: none of them is ever
called — only `F` @ `0x12b0` is, from inside the worker's inlined map
body. The helpers are the source-level building blocks the compiler
kept; the inlined worker loop @ `0x13d0` is the ground truth.

Second, since each chunk applies one map millions of times, my first
instinct was to look for a short cycle of the map (Floyd's algorithm)
and jump around it. I probed up to 5·10⁷ steps and found no cycle at
all — with per-chunk counts up to 10,135,454, cycle-hunting is hopeless
anyway. So the standalone helpers were decoys for call-graph purposes,
and there is no shortcut through periodicity; the map itself has to
be inverted.

## Solution

### Stage 1 — pin down the exact forward pipeline

`main` is the same `fgets` reader as optimization2. Per chunk `c`
(0..7), in place on the single buffer:

1. `pass1` once over the whole buffer (same partially-updated-buffer
   pass as optimization2).
2. Load the chunk slot as little-endian u64, apply the polynomial map
   `G` exactly `N_c` times (32-bit count formula
   `N_c = (((4c)|c) * 0x4eec6) ^ 0x95caa`):

   `N = [613546, 1176948, 3673878, 4235568, 7076818, 7260820, 10135454, 9549136]`

3. Store the slot back; the next chunk's `pass1` sees it.

`G` is built from a degree-8 polynomial `F` plus a few
mask/shift/xor terms; I only trusted the worker's inlined body, and
my C simulator reproduced the binary on zeros, `A`×64, `0xff`×64,
random and embedded-newline inputs (7/7). That confirmed the pipeline
exactly — including the counts, 43,722,168 iterations in total
(binary runtime ~0.35 s).

### Stage 2 — the real trick: invert G bit by bit (Hensel lifting)

`G` looks hostile, but it is *bit-triangular*: bit `k` of `G(x)`
depends only on bits `0..k` of `x` (adds, xors, AND/OR with constants,
left shifts — all 2-adically well-behaved), and flipping input bit `k`
flips output bit `k` while leaving lower bits alone. Equivalently, `G`
is a permutation of Z/2^k for every `k` — I verified exhaustively for
`k ≤ 16`. So one inverse step is just closing the bits one at a time,
the same "close the cycle in the ring" move as the 2001 paper:

```python
def invG(z):
    x = 0
    for k in range(64):
        if bit(G(x), k) != bit(z, k):   # bit k of x is still 0 here
            x |= 1 << k
    return x
```

Random testing gave `invG(G(x)) == x` every time (500/500 in the final
solver check). That confirmed `G` is a permutation in disguise — and
that no closed-form inverse is ever needed.

### Stage 3 — undo chunks 7 → 0

Per chunk, in reverse: apply `G`⁻¹ exactly `N_c` times to the slot,
then `pass1`⁻¹ the whole buffer (the optimization2 trick: recover
`x[63]` down to `x[0]` so the suffix-XOR is known each step). Total
work is 43.7M inverse steps × 64 Hensel levels ≈ 2.8B `G` evaluations
— about 26 s in optimized C, ~31 s for the numba Python solver.
Sanity check before touching the real target: inverting the all-zero
input's output returned 64 zero bytes. So the inverter was trustworthy
on a known answer before I pointed it at `output.txt`.

### Solver and verification

```bash
python3 solve.py output.txt > flag.bin
```

`stdout` receives the raw 64 flag bytes; `stderr` gets one
`chunk N undone` progress line per chunk. Expect roughly half a minute
(the loop is numba-compiled). The decoded flag is 64 bytes with
SHA-256 fingerprint
`027fbc43572e182a6b2afc2cdde11fae92129ee4d95a1ce878127876fb0a69f7`.
That confirmed the recovery: feeding those bytes to the binary
reproduces `output.txt` exactly.

## Why it worked

- In stripped binaries, call-graph beats readability: uncalled helpers describe the source, the inlined worker defines the truth.
- A map built from 2-adically compatible ops is a permutation mod 2^k for all k, so Hensel lifting inverts it bit by bit — no cycle search, no algebra system.
- Counts come from a fixed formula in the chunk index; reading the loop bound exactly matters more than cleverness.
- Validate the inverter on a known input (zeros → zeros) before spending 30 s on the real target.

## Flag

```flag
idk{7h1S_1s_s0_fa57_Bu7_cAn_w3_G0_f4St3r?_fc9387294f3b76861cf44}
```
