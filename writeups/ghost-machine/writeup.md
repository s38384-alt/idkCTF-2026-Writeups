# Ghost Machine
**Category:** Reverse Engineering
**Points:** 500
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Ghidra, objdump, strings, Python 3
**Original challenge description:** "A unknown machine is waiting for its final input... What is it?"

## Challenge

I was given a stripped x86-64 executable and one data file. Running the executable prompts for one line of input and then accepts or rejects it.

| File | Bytes | Observable contents |
| --- | ---: | --- |
| `ghost` | 43136 | ELF 64-bit LSB PIE executable, x86-64, stripped |
| `architecture.gvm` | 2973 | data beginning `GVM64\r\n\x1a` |

![Ghost Machine](assets/ghost_machine_screenshot.png)

## What I tried

First I ran `file`, `strings`, and the binary itself. `test` gave `flag> rejected`; `--help` gave `unable to open image`, showing the optional argument is an image path, with `architecture.gvm` as the default. So `ghost` is a loader/interpreter and the `.gvm` file is its program image.

**Dead end: literal opcode bytes.** Framing code as `[len][epoch][enc][operands...]` parsed cleanly, but the same structural instruction had a different third byte per epoch (e.g. `ab`, then `88`, then `20`). That ruled out a fixed physical opcode. So the opcode had to be decoded with epoch-dependent material.

**Dead end: section 2 as a 256-byte S-box.** Testing `section2[enc]` for the repeated instruction roles left unrelated values and no small operation set. That ruled out a simple substitution table. So those 256 bytes were likely a few multi-byte values, not 256 independent mappings.

**Dead end: placeholder as NOP.** The mutation table pointed exactly at the opcode byte of one logical-op-0 instruction per epoch, sitting in the second slot of a repeating three-op pattern. Treating it as NOP left that pattern incomplete. So this byte had to be patched at runtime into the missing operation.

## Solution

### Stage 1 — GVM loader layout

The header is magic `GVM64\r\n\x1a`, version `u16 = 1`, section count `u16 = 5`, header length `u32 = 0x20`, total size, and a CRC32 computed with its own field zeroed. The loader uses five sections:

| ID | Offset | Length | Use |
| ---: | ---: | ---: | --- |
| 1 | `0x70` | `0x9b9` | code |
| 2 | `0xa29` | `0x100` | 32 epoch keys (`u64` each) |
| 3 | `0xb29` | `0x20` | four `u64` verification constants |
| 4 | `0xb49` | `0x44` | mutation table: `u32` count, then `u16` targets |
| 5 | `0xb8d` | `0x10` | two `u64`s XORed with epoch keys 7 and 8 |

My parser’s decisive line was `crc32 match: True` for stored checksum `0x0cc99199`, at file size 2973. That confirmed the header and section layout.

### Stage 2 — Interpreter and opcode decoding

Ghidra showed `main` at `0x2960` contains the loader, validator, and a 36-entry dispatch table at `0x8030`. The length validator grouped logical ops as: 1, 5, 14, 15 → 12; 16–19, 34 → 7; 27–28 → 6; 35 → 4; 25, 26, 29, 30, 31 → 3; most others → 5; op 0 → 3 or 5. Register operands are logical registers below 16, mapped to physical `u64` slots.

The permutation helper at `0x59a0` is a splitmix64 Fisher–Yates shuffle:

```python
def make_perm(seed):
    p = list(range(256)); s = (seed ^ 0x47484F5354363444) & M64
    for i in range(255, 0, -1):
        s = (s + 0x9E3779B97F4A7C15) & M64
        z = ((s ^ (s >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        z = (z ^ (z >> 31)) & M64; j = z % (i + 1); p[i], p[j] = p[j], p[i]
    return p
logical = inv_perm[epoch][(enc - (key[epoch] & 0xff)) & 0xff]
```

The decisive rerun line was `instructions=491 length_mismatches=0`. That confirmed the seed constant, shuffle order, and decode formula together.

### Stage 3 — Epochs, mutation, and checkpoints

Each epoch is 76 bytes: `MUTATE` (op 27), four `ADD / ? / ROL` triplets, `CHECKPOINT` (op 34), and `EPOCH` advance (op 26), except in the final epoch. The `?` placeholder’s other triplet positions are XOR, so its intended patched operation is XOR. The checkpoint hash is:

```python
h = 0x243F6A8885A308D3
for v in regs:
    h = rol64(h ^ v, 9); h = (h + 0x9E3779B97F4A7C15) & M64
# require h & 0xffffffff == imm32 at pc+3
```

Mutation patches `code[target]` with a byte derived from that hash, a per-instruction ghost-state byte, and the `MUTATE` operand; the ghost state evolves as `rol32((op * 0x45d9f3b) ^ state ^ next_pc, 7) - 0x61c88647` per instruction. Epoch advance preserves logical register values while permuting physical slots, so hashes use logical order. Initially `R0,R1` are the input `u64`s and `R2,R3` are the section-5 values XORed with keys 7 and 8. That confirmed the placeholder executes as XOR, not NOP.

### Stage 4 — Invert from VERIFY

After the epoch-31 checkpoint, the tail calls a no-change `MOV R4,R4 / RET` subroutine, tests bit 0 of `R0`, then subtracts `R3` from `R2` if `R0` is even or adds it if `R0` is odd, before `VERIFY` checks `R0..R3` against section 3. Since `s3[0]` is odd, the after-epoch-31 state is `[s3[0], s3[1], s3[2]-s3[3], s3[3]]`; its hash matched checkpoint 31, giving a trusted endpoint.

Undoing an epoch is reversing `ADD/XOR/ROL`:

```python
for ins, op in reversed(epoch_ops):
    if op == 3:   R[dst] = (R[dst] - R[src]) & M64  # ADD
    elif op == 6: R[dst] ^= R[src]                  # XOR
    elif op == 12: R[dst] = ror64(R[dst], imm)      # ROL
```

Walking backwards through all epochs, the decisive lines were `checkpoints=32/32 matched` and `initial_r2_r3=match`. That confirmed the inverse chain, since the recovered initial `R2,R3` are 128 bits of independent checks.

### Solver and verification

From the repo root, with the handout image beside `solve.py`:

```bash
python3 solve.py architecture.gvm
```

The argument is the image path (default `architecture.gvm`). Stdout is only the flag line (37 characters); stderr carries the 491-instruction line, the 32/32 checkpoint line, `initial_r2_r3=match`, and `architecture_gvm_sha256=d233083f5b9229abfa80e4547afc45c364d0f776c29bdae34a6bb7128e1c970a`. Feeding the solver’s stdout to `./ghost` printed `flag> accepted`, exit 0. That confirmed the solver end to end.

## Why it worked

- Per-epoch splitmix permutations hid a regular triplet program; the length validator acted as a decoding oracle.
- Mutation is deterministic: checkpoint hash plus ghost state patch the placeholder to XOR.
- Epoch advance renames physical registers but preserves logical values, so logical inversion remains valid across epochs.
- `VERIFY` exposes the final state and `ADD/XOR/ROL` are invertible, so the 128-bit input can be recovered backwards instead of searched forwards.

## Flag

```flag
idk{e5c10859fcdd5a058a5bc9280b6461ac}
```
