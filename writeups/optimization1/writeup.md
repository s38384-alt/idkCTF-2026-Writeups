# optimization1

- **Category:** Reverse Engineering
- **Points:** 100
- **Author:** pork_roast/Highest-Climber
- **Tools:** `objdump`, `python3`, the binary itself as an oracle
- **Original description:** "Time for some... pie? PIE? Pi? I forgot."

## Challenge

Same shape as the first task in the series: a program reads a 64-byte
flag, scrambles it, prints 128 hex characters. Given the output, find
the flag. The description is a pun hunting for "pi" — I treated that
as decoration until the code said otherwise.

| File | Size | Observable contents |
|------|------|---------------------|
| `optimization1` | 16,232 bytes | ELF executable; symbols retained, including `create_bitarray`, `convert_bitarray`, `scramble` |
| `output.txt` | 128 bytes | 128 lowercase hex characters (64 bytes) |

![](assets/optimization1_screenshot.png)

## What I tried

My first probe was the same zero vector as optimization0: 64 zero
bytes in, and this time the output was 128 zero hex characters. That
single line — all zeros out on all zeros in — killed the whole family
of models from the previous challenge: no XOR-with-index, no addition,
no constant anywhere, because any of those would show up on zero input.
Whatever the transform is, it preserves zero, which points at something
structural like a permutation of positions rather than arithmetic on
values.

The pun was the next temptation: hunting for π constants or a table. I
dropped that when I listed the symbols — the binary exports
`create_bitarray`, `convert_bitarray`, and `scramble`, and those names
describe bit shuffling, not constants. So zeros→zeros ruled out every
arithmetic model; the symbol table said "bits are being rearranged."

## Solution

### Stage 1 — read the three helpers in order

`create_bitarray` expands each byte into 8 bits, most-significant first
(`bits[0]` is bit 7 of the byte). `scramble` then copies the old array
into a new one through a fixed index list, `[7, 1, 4, 0, 2, 3, 5, 6]`.
`convert_bitarray` packs the bits back into a byte, MSB first again.
Net effect per byte (bit 7 = MSB): `out7=in0, out6=in6, out5=in3,
out4=in7, out3=in5, out2=in4, out1=in2, out0=in1`. That confirmed it:
a fixed permutation of the 8 bit positions inside every byte,
independently per byte.

### Stage 2 — invert the permutation, carefully

The one place this can go wrong on paper is direction: permuting
indices in an MSB-first array is not the same operation as permuting
bit numbers of the integer, and applying the forward list instead of
its inverse still yields plausible-looking bytes. So I wrote the
inverse explicitly (input bit ← output bit) and let the binary-exact
check in Stage 3 be the judge.

```python
INV = {0: 7, 1: 0, 2: 1, 3: 5, 4: 2, 5: 3, 6: 6, 7: 4}  # in_bit <- out_bit

def unpermute(b):
    v = 0
    for in_bit, out_bit in INV.items():
        v |= ((b >> out_bit) & 1) << in_bit
    return v
```

Applying `unpermute` to each decoded output byte gives the flag bytes.
So the whole transform was "shuffle the bits of each byte the same
way," and the inverse shuffle undoes it.

### Solver and verification

From the challenge folder (with the handout `output.txt` next to
`solve.py`):

```bash
python3 solve.py output.txt > flag.bin
```

`stdout` receives exactly the raw 64 flag bytes; `stderr` is unused.
The decoded result is 64 bytes with SHA-256 fingerprint
`ba15788421ad2a8f7feb20b70cca179dff519ba08656f9378aad84beb65cb562`.
That confirmed the permutation direction is right: feeding those 64
bytes into `optimization1` reproduces `output.txt` exactly — a wrong
direction would have produced a different (still flag-shaped) answer.

## Why it worked

- The zero vector is a cheap filter: it eliminates every additive/XOR model in one run.
- Named helpers told me the abstraction level (bits, MSB-first) before I read a single instruction.
- A per-byte bit permutation is invertible by construction — the only real risk is direction, settled by re-feeding the binary.

## Flag

```flag
idk{D1d_y0U_n0t1C3_pi_1n_th3_p3rMu7A7i0n?_77d1989bea50162ae46b3}
```
