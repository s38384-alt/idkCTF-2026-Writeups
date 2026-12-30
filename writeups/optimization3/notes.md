# optimization3 — solving notes

Handout:
- `optimization3` — 14,488 bytes, stripped ELF.
- `output.txt` — 128 hex chars. Hint: Rivest + "a little known paper
  from 2001" → Rivest–Shamir–Tauman, ring signatures (trapdoor
  permutations on a ring). Kept in mind; turned out to be the method,
  not just flavour.

## Program map (from objdump)

- `main` @ 0x1169: same as optimization2 — zeroed buf,
  `fgets(buf, 65, stdin)` (first line incl. `\n`, ≤64B, zero-padded;
  interior 0x0a truncates), transform @ 0x13d0, print `%02x` ×64.
- Transform @ 0x13d0: in place on the single 64-byte buffer, 8 chunks.
  Per chunk: `pass1` once, then iterate map `G` exactly `N_c` times
  on the chunk's LE64 slot. Chunk outputs feed next chunk's pass1.
- `pass1` @ 0x1220 (inlined @ 0x13f0): identical to opt2 — XOR over
  partially updated buffer, rol1, add.

## Dead ends

DEAD END 1 — trusting the readable standalone helpers. Binary has a
pow-by-squaring @ 0x1270 (very RSA-shaped) and three stepwise
functions @ 0x1320 / 0x1340 / 0x1370 that build `G` term by term.
Deciding check: **none of them is ever called** (no call sites).
Only `F` @ 0x12b0 is called, from the worker's inlined `G` body
@ 0x1448–0x148d. Helpers = source building blocks the compiler kept;
inlined worker loop is ground truth.

DEAD END 2 — looking for a short cycle of `G` (Floyd) to shortcut
the `N_c` iterations. Probed to 5·10^7 steps: no cycle found. Counts
go up to 10,135,454 anyway — cycle-hunting won't save even one chunk.
Invert `G` itself instead.

## The map (all arithmetic mod 2^64), worker body only

```
F(x) = x^4 * (0x51b + 0xcbf01*x + 0x135754*x^2 + 0x12d57ba*x^3 + 0xdcf20*x^4)
     + (0x13 + 0x138d*x + 511*x^2 + 0x20b5*x^3)

G(x) = (((x^6 & 0xa9c0) + (x^2 | 0xa8f4b) + F(x)) ^ 0x1bf0)
     + ((x^13 << 3) ^ 0x5b00)
```

Iteration counts (32-bit, from @ 0x1422–0x1437):
`N_c = ((((4c) | c) * 0x4eec6) ^ 0x95caa)`

| chunk | N_c |
|-------|--------|
| 0 | 613546 |
| 1 | 1176948 |
| 2 | 3673878 |
| 3 | 4235568 |
| 4 | 7076818 |
| 5 | 7260820 |
| 6 | 10135454 |
| 7 | 9549136 |

Total 43,722,168 `G` iterations per transform (binary ~0.35 s).

## Forward validation

C simulator vs binary: exact on zeros, `41`×64, `ff`×64, three
random inputs, embedded-newline input — 7/7. Zeros input maps to
`b6b24dd1…d34d8ff` (see invert check below).

## Key property: G is bit-triangular → invertible by Hensel lifting

Bit k of `G(x)` depends only on bits 0..k of `x` (all ops — mul, add,
xor, and/or with constants, left-shift by constant — are 2-adically
compatible), and flipping input bit k flips output bit k, lower bits
unchanged. So `G` is a permutation of Z/2^k for every k (checked
exhaustively k ≤ 16). One inverse step closes the bits in order:

```python
def invG(z):                      # Hensel lift in Z/2^64
    x = 0
    for k in range(64):
        if bit_k(G(x)) != bit_k(z):   # bit k of x still 0
            x |= 1 << k
    return x
```

`invG(G(x)) == x` on 1000/1000 random x (~750 ns/step in C).

## Inversion (chunks 7→0)

Per chunk: apply `G`⁻¹ exactly `N_c` times to the slot, then
`pass1`⁻¹ the whole buffer:

- pass1⁻¹ (as opt2): `y[j] = x[j] + rol1(prefix_y[j] ^ suffix_x[j])`;
  recover x from j=63→0, suffix-XOR known step by step.

Cost: 43.7M inverse steps × 64 levels ≈ 2.8B `G` evals ≈ 26 s in C.

## Verification

- Inverter on zeros-output (`b6b24dd1…613418d34d8ff`) returns 64 zero
  bytes → inverter correct on a known answer before touching target.
- Inverting `output.txt` → 64 bytes; feeding them to the binary
  reproduces `output.txt` exactly.
- Recovered flag: 64 bytes, SHA-256
  `027fbc43572e182a6b2afc2cdde11fae92129ee4d95a1ce878127876fb0a69f7`
  (flag text itself is in `writeup.md`).
