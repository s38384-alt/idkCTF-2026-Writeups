# optimization2 — solving notes

Handout:
- `optimization2` — 14,496 bytes, stripped ELF (no symbols).
- `output.txt` — 128 hex chars. Same I/O shape as opt0/opt1.

## Program map (from objdump)

- `main` @ 0x1169: zeroed 64-byte buf, prints "Enter flag: ",
  `fgets(buf, 65, stdin)`, calls transform @ 0x12f0, prints result.
- Transform @ 0x12f0: **in place on the single buffer**, 8 chunks × 8
  bytes. Chunk c's output is stored back and seen by later chunks.
- `pass1` @ 0x12a0 called twice per chunk (call sites 0x1332, 0x137b).
- Standalone helpers @ 0x1220 / 0x1260 are **never called**, but their
  inlined copies (state-build @ 0x13a0, accumulate @ 0x1460) are in
  the chunk loop. Reading the uncalled versions first made the
  inlined ones readable. Rosetta-stone effect.
- Recursion loop @ 0x13f0 uses `memmove@plt` for the shift.
- Counters (32-bit, input-independent): `r9d = 0`, `r10d = 0` at start;
  `r9d += 0x71edd`, `r10d += 0x38de82` after each chunk.

## Dead ends

DEAD END 1 — input model "first 64 raw bytes (fread)". Simulator
kept disagreeing with the binary on some random inputs. Deciding
evidence: raw-mode sim mismatches binary **iff** a `0x0a` byte sits
at position < 63. That pattern = `fgets`: effective input is the
first line (incl. newline, ≤64 bytes), zero-padded. Interior newline
truncates silently. With `\n` at position 63 the two models coincide.

DEAD END 2 — clever `pass1` shortcuts (constant-state / accumulate-
sum readings of the XOR). Diverged on random inputs. The literal
sequential version — XOR over the **partially updated** buffer —
matched. Simulate the loop as written, not as it looks cleaner.

## Per-chunk pipeline (chunk c, slot = buf[8c:8c+8] LE64)

1. pass1: for j=0..63: `dl = XOR(buf[k], k!=j)` (partially updated
   buf), `dl = rol8(dl,1)`, `buf[j] += dl`. Core:

```python
def pass1(buf):
    for j in range(64):
        dl = 0
        for k in range(64):
            if k != j: dl ^= buf[k]
        dl = ((dl << 1) | (dl >> 7)) & 0xFF
        buf[j] = (buf[j] + dl) & 0xFF
```

2. LCG: `v = LE64(slot)`; repeat `esi = (r9d ^ 0x30f9) & 0xfffff`
   times: `v = v*0xc5 + 0xa9 (mod 2^64)`; store back.
3. pass1 again.
4. State-build: `state[j] = (v >> (63-j)) & 1`, j=0..63.
5. Recursion: repeat `r13d = (r10d ^ 0x5bd1) & 0xfffff` times:
   `cl = st[13]^st[21]^st[34]^st[35]^st[43]^st[45]^st[51]^st[63]`;
   `memmove(state+1, state, 63)`; `state[0] = cl`.
6. Accumulate: `rbx += state[j] << (63-j)`; store LE into slot.

Per-chunk constants (deterministic):

| chunk | r9d (pre) | LCG iters esi | r10d (pre) | recursion r13d |
|-------|-----------|---------------|------------|----------------|
| 0 | 0x00000000 | 12537   | 0x00000000 | 23505  |
| 1 | 0x00071edd | 470564  | 0x0038de82 | 558419 |
| 2 | 0x000e3dba | 920899  | 0x0071bd04 | 124629 |
| 3 | 0x00155c97 | 355438  | 0x00aa9b86 | 704599 |
| 4 | 0x001c7b74 | 805773  | 0x00e37a08 | 205273 |
| 5 | 0x00239a51 | 240296  | 0x011c588a | 787291 |
| 6 | 0x002ab92e | 690647  | 0x0155370c | 355549 |
| 7 | 0x0031d80b | 125170  | 0x018e158e | 937567 |

Total recursion iterations = 3,696,832 (matches memmove-shim counts).

## Forward validation

- Literal sim (fgets semantics) vs binary: Python 47/47 exact —
  8 uniform inputs (00,41,01,7f,80,ff,0a,20 ×64), 30 randoms (seeds
  12345, 2026), newline-position + edge cases (empty, short line,
  64B+`\n`, 100B input, bare `\n`). C transliteration 18/18.
- Fast paths (affine-power LCG, GF(2) matrix-power LFSR) unit-checked
  against literal loops before trusting them.

## Inversion (chunks 7→0; per chunk: LFSR⁻¹, pass1⁻¹, LCG⁻¹, pass1⁻¹)

- pass1⁻¹: forward `y[j] = x[j] + rol1(prefix_y[j] ^ suffix_x[j])`.
  Recover x from j=63 down to 0 → suffix-XOR known each step.
- LCG⁻¹: n-fold map is affine `x ↦ A·x + C (mod 2^64)`, A odd →
  invertible via A⁻¹. Also the fast-forward path.
- LFSR⁻¹: step backwards determined: `x_i = y_{i-1}` (i≥1),
  `x_0 = y_63 ⊕ parity(x_high & TAPMASK_high)` (tap 63 covers bit 0);
  exponentiate over GF(2) like forward.

## Verification

- Inverting `output.txt` gives 64 bytes; feeding them to the binary
  (with or without trailing newline) prints exactly `output.txt`.
- Recovered flag: 64 bytes, SHA-256
  `8fe6de557d873d706f07e1eebb66f7eca8aa1ccbe418062198d0beafa961303c`
  (flag text itself is in `writeup.md`).

So: exact forward pipeline first (fgets + literal pass1), then
invert stage-by-stage in reverse. No search needed anywhere.
