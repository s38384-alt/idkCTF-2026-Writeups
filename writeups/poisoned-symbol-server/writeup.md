# poisoned symbol server
**Category:** Reverse Engineering
**Points:** 300
**Author:** zemi · writeup by Zir (PJSEC)
**Tools:** Python 3, `sha256sum`
**Original challenge description:** "The symbol map is helpful in exactly the way a malicious symbol server would be helpful. Hints: 'Parse the block table before trusting the function names.'"

## Challenge
Two handout files were provided: a binary blob and a symbol map. The description hints that the symbol names are not reliable and that the block table holds the real information.

| File | Size | Observable contents |
|---|---|---|
| `binary.bin` | 315 bytes | Starts with `PSYM1`, followed by fixed-size records |
| `symbols.map` | 1292 bytes | 38 lines of `address name` |

![Challenge page](assets/poisoned_symbol_server_screenshot.png)

## What I tried
**Checking the file format.** `binary.bin` is not an ELF or PE file, so there was no code to disassemble. The magic `PSYM1` and the 38-entry header pointed to a custom block table.

**Trusting the symbol names.** The names suggest `xor`, `add`, and `rol` blocks, but the table did not match them. Block `0x1260` is named `validate_xor_block`, yet its type byte is 1. Per-character tests of the names alone gave at most 27 of 38 printable outputs, so the names are decoys.

**Single-operation fit for all blocks.** I tried a single 8-bit or 16-bit operation applied to every block. The best result was 27 printable characters out of 38, which is not a full fit.

**Two-operation compositions and chaining.** I tested pairs of operations, and output chained from the previous character, in both table and address order. The best was 23 of 38, so this was also ruled out.

**Per-type decoding.** Splitting the blocks by the type byte gave a clear result. Type 0 blocks gave 12 of 12 printable outputs under `lo ^ key`. Type 1 blocks gave 13 of 13 printable outputs under `key − lo`. Type 2 blocks gave 13 of 13 printable outputs under `ror(key, lo)`.

So: the type byte selects the operation, and the symbol names are not used.

## Solution
### Stage 1 — Parse the block table
After the 5-byte magic and a 6-byte header (block count is the first little-endian word, 38), each record is 8 bytes: a 2-byte little-endian address, a zero word, then `type`, `lo`, and `key` bytes.

```python
if hi == 0:   c = lo ^ key
elif hi == 1: c = (key - lo) & 0xFF
elif hi == 2: c = ror8(key, lo)
```

Checkpoint: every type group produced printable output, and the address of each record matches a line in `symbols.map`. So the table is consistent with the map, and the map's names are only labels.

### Stage 2 — Order the characters
Table order gives a scrambled string (`s13_3b0nki}{b3cs_...`). Sorting the decoded characters by address gives the readable flag. That confirms the addresses define the order, not the record position or the names.

Checkpoint: sorted by address, the 38 characters read as one string with no gaps or stray punctuation.

### Solver and verification
Command, run with `binary.bin` as the handout argument:

```
python3 solve.py binary.bin
```

- stdout: the flag only
- stderr: `blocks=38 size=315`
- Output length: 38 characters
- SHA-256 of stdout (first 16 hex digits): `1f2fa8a85ba06b8b`


## Why it worked
- **Decoys in the metadata.** The symbol names describe a plausible but false structure. The binary's own type byte is the truth.
- **Per-group testing.** Testing the whole table with one operation failed, but splitting by type gave a clean fit for each group.
- **Address order.** The readable flag comes from sorting by address, not from the record order in the file.

## Flag
```flag
idk{symb0ls_c4n_b3_s0c14l_3ng1n33r1ng}
```
