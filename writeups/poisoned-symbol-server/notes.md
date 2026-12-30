# Notes — poisoned symbol server

Session notes compiled from the commands run in this workspace. Solved by an AI agent (Arena Agent Mode) working with the user; no notes were supplied by the user.

## Initial data
- Handout from the challenge page: `binary.bin` (315 bytes), `symbols.map` (1292 bytes, 38 lines).
- Description hint: "Parse the block table before trusting the function names."
- `binary.bin` starts with `PSYM1`; not an ELF/PE file.

## Timeline
1. Dumped `binary.bin` as hex and confirmed a 38-record table (header word = 38).
2. Matched record addresses against `symbols.map` addresses (all 38 match).
3. Tested per-character ops (xor/add/sub/rol/ror/mul) against the names: at most 27/38 printable. Dead end.
4. Tested 16-bit ops on `hi<<8|lo`: no useful fit. Dead end.
5. Tested two-op compositions and chained-previous-character models: best 23/38. Dead end.
6. Split by type byte `hi`: type 0 fits `lo ^ key` (12/12 printable); type 1 fits `key - lo` (13/13); type 2 fits `ror(key, lo)` (13/13).
7. Ordered decoded characters by address (table order gave a scrambled string): 38 readable characters.
8. Wrote `solve.py` and ran it on `binary.bin`: stdout is the 38-character flag, stderr shows block count and size.

## Commands (key ones)
- `python3 -c "..."` hex dump and record decode
- `python3 solve.py binary.bin`

## Dead ends (summary)
- Symbol names as a direct guide to operations: names do not match the type byte.
- Single global operation: never fits all 38 blocks.
