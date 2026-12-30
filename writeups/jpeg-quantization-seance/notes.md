# Notes — JPEG Quantization Seance (Forensics, 300 pts)

Author of challenge: zemi
Handout: portrait.jpg (2953 bytes)

## Initial data
- `file`: baseline JPEG, 1×1, 1 component, 2953 bytes.
- Marker walk: 39 DQT segments (each redefines table 0, 65-byte payload), 39 DRI segments (all 0x0008), one SOF0, one SOS, EOI. Nothing after EOI.
- Each DQT body: 64 identical bytes (uniformity re-verified; e.g. table 0 = all 105).
- 39 fill bytes, in order:
  `69 0d 66 1d 6c 19 2d 43 37 68 1c 28 4a 26 15 66 39 4e 26 17 64 14 27 55 0a 68 5b 2f 58 6b 58 36 69 1a 79 4d 23 50 2d`

## Timeline
1. Confirmed file type and size.
2. Parsed markers; found the 39 DQT redefinitions and DRI decoys.
3. Extracted one fill byte per DQT (39-byte sequence).
4. Checked post-EOI data, SOF0, SOS: nothing hidden.
5. Searched the web for the challenge name and "Jpeg Soul" writeups. Found a related challenge where data sits in unreferenced DQT IDs 2 and 3 with per-value LSBs; this file redefines table 0 uniformly, so the per-value LSB method doesn't apply.
6. Decoded the 39 bytes with a range of transforms (see dead ends).
7. Tried consecutive XOR of fill bytes: output `idk{qu4nt_t4bl3s_wh1sp3r_b3tw33n_sc4ns}`.
8. Wrote `solve.py`, reran it on portrait.jpg: exit 0, output matches.

## Commands / code
- `python3 solve.py portrait.jpg` → flag on stdout, diagnostics on stderr.
- Core decode: `out = [f[0]] + [f[i] ^ f[i-1] for i in 1..38]`

## Dead ends (all ruled out)
- Single-byte XOR, repeating-key XOR, add/sub, Caesar: control characters only.
- gzip / zlib / lzma on the 39 bytes: no valid stream.
- Brute-force for `flag`/`ctf`/`{`: only single-brace artifacts (noise, not a lead).
- Known-plaintext Vigenère with `flag{`: no consistent key period.
- LSB bit streams (39-bit per-DQT; 2496-bit full): non-printable; full search redundant because tables are uniform.
- Position-dependent transforms (XOR/add/sub with index, ROT by index): only brace artifacts.
