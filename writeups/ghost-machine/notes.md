# Ghost Machine — notes

## Handout

- `ghost` — 43136 bytes, ELF 64-bit LSB PIE x86-64, stripped, dynamically linked.
- `architecture.gvm` — 2973 bytes, data, begins with `GVM64\r\n\x1a`.

## First checks

- `printf 'test\n' | ./ghost` → `flag> rejected`
- `./ghost --help` → `unable to open image` (stderr, exit 2). The optional argument is an image path; the default is `architecture.gvm`.
- `strings ghost` showed a custom loader/VM vocabulary: GVM magic and header errors, section errors, mutation and epoch errors, checkpoint and verification errors, plus `flag> `, `accepted`, and `rejected`.
- Hexdump of `architecture.gvm`: 8-byte magic, then small integer header fields and five section descriptors. Header fields parsed as version `1`, section count `5`, header length `0x20`, total size `2973`. CRC32 over the file with the checksum field zeroed matched the stored checksum.

## Sections observed

| ID | Offset | Length | Later-confirmed use |
| ---: | ---: | ---: | --- |
| 1 | `0x70` | `0x9b9` | code |
| 2 | `0xa29` | `0x100` | 32 epoch keys (`u64` each) |
| 3 | `0xb29` | `0x20` | four `u64` verification constants |
| 4 | `0xb49` | `0x44` | mutation table: `u32` count = 32, then 32 `u16` targets |
| 5 | `0xb8d` | `0x10` | two `u64`s XORed with epoch keys 7 and 8 for initial `R2,R3` |

## Code framing observations

- Code section length is 2489 bytes and parses cleanly as `[len][epoch][enc][operands...]` instructions, 491 in total.
- Epochs 0–30 are each 76 bytes / 15 instructions; epoch 31 has the same core plus a tail.
- Repeated structure per epoch: one length-6 instruction, twelve length-5 instructions, one length-7 instruction, one length-3 instruction.
- Second operand-byte values in the twelve length-5 instructions cycle through register pairs using only registers 0–3, plus repeated bytes `0x0d`, `0x11`, `0x20`, `0x15`.
- Mutation targets are spaced 76 bytes apart (`13, 89, 165, ...`) and each points at the third byte of the second length-5 instruction in its epoch.

## Dead ends

- **Literal opcodes ruled out.** The third byte changed per epoch for the same structural role (examples: `ab`, `88`, `20`). A fixed physical opcode table could not explain that.
- **Section 2 as a 256-entry S-box ruled out.** Looking up `section2[enc]` for repeated roles gave unrelated values with no small operation set. It was later confirmed to be 32 `u64` epoch keys.
- **Placeholder as NOP ruled out.** Each mutation target points at an instruction whose decoded logical op is initially 0, in the second slot of a repeating `ADD / ? / ROL` triplet. A NOP left the triplet incomplete, and the runtime mutation handler patches that opcode byte before it executes.

## Interpreter notes

- Ghidra decompilation of `main` showed loader, validator, and interpreter in one large function, with a 36-entry dispatch jump table in `.rodata` at `0x8030`.
- Length validator (helper at `0x5540`) groups logical ops by expected instruction length: 12 for ops 1, 5, 14, 15; 7 for ops 16–19 and 34; 6 for ops 27–28; 4 for op 35; 3 for ops 25, 26, 29, 30, 31; 5 for most others; op 0 allows 3 or 5.
- Register helper reads an operand byte as a logical register (< 16), maps it through a register-map byte to a physical `u64` register slot, and returns a pointer to that slot.
- Immediate helper reads a `u64` at `code[pc+4...]` for length-12 instructions and throws `short immediate` if the length byte is not > 11.
- Permutation helper at `0x59a0`: Fisher–Yates over `0..255`, splitmix64-style step with increment `0x9e3779b97f4a7c15`, multipliers `0xbf58476d1ce4e5b9` and `0x94d049bb133111eb`, initial state `seed ^ 0x47484f5354363444`.
- Logical opcode decode: `inv_perm[epoch][(enc - (key[epoch] & 0xff)) & 0xff]`.
- Decisive output after implementing that decode: `instructions=491 length_mismatches=0`.

## Epoch program notes

- Decoded per-epoch pattern: `MUTATE` (op 27), then four triplets of `ADD` (op 3), placeholder patched to `XOR` (op 6), `ROL` (op 12) with amounts 13, 17, 32, 21 in order; then `CHECKPOINT` (op 34), then `EPOCH` advance (op 26). Epoch 31 has no epoch-advance; it has a tail instead.
- Checkpoint hash over logical registers: start `0x243f6a8885a308d3`; for each of `R0..R15`, xor the register, rotate-left 9, add `0x9e3779b97f4a7c15`. Checkpoint compares the low 32 bits with the `u32` operand.
- Mutation handler: target must be in the mutation set and in the instruction-boundary-related set; new byte is `code[target] ^= byte(hash ^ ghost_state_byte ^ mutate_operand)`.
- Ghost state: 32-bit state initialised to `0x6d2b79f5`; after each instruction, `state = rol32((op * 0x45d9f3b) ^ state ^ next_pc, 7) - 0x61c88647`; instruction budget starts at `0x30d40`.
- Epoch advance: increments the epoch byte, preserves logical register values, permutes their physical mapping using a shuffle seeded from the new epoch number, the new epoch key, and the register hash; it also rebuilds that epoch’s inverse opcode permutation. Hashes are over logical order.
- Initial logical registers: `R0,R1` are the two little-endian `u64`s packed from the 16 hex-decoded input bytes; `R2 = sec5[0] ^ key[7]`, `R3 = sec5[1] ^ key[8]`; `R4..R15 = 0`; initial register map is identity.

## Tail notes (epoch 31)

- After the epoch-31 checkpoint: `CALL` to a `MOV R4,R4 / RET` subroutine (no register change), then `TESTBIT R0, 0`.
- If the flag from `TESTBIT` is true (`R0` even): `SUB R2,R3`, then `VERIFY`, then `HALT`.
- If false (`R0` odd): `ADD R2,R3`; `MOVI R4, 0x9ab` (pc of `VERIFY`); `JMP_REG R4`; then `VERIFY`, then `HALT`.
- `VERIFY` requires logical `R0..R3` to equal the four section-3 `u64`s and sets the verified byte; `HALT` prints `accepted` only if verified, otherwise it throws before verification.

## Inversion and verification

- Since the first section-3 constant is odd, the state after epoch 31 is `[s3[0], s3[1], s3[2]-s3[3], s3[3], 0...]`. Its hash matched the epoch-31 checkpoint immediate.
- Inverting `ADD` (subtract), `XOR` (xor again), and `ROL` (rotate-right) in reverse order through all epochs gave: `checkpoints=32/32 matched` and `initial_r2_r3=match`.
- Solver rerun command used here: `python3 solve.py ghost/architecture.gvm` (also verified with the default path in a clean temp directory). Solver stdout is a single flag line; all diagnostics are on stderr.
- Feeding solver stdout to `./ghost` printed `flag> accepted` with exit code 0. A zero-valued hex input variant printed `flag> rejected` with exit code 1.
