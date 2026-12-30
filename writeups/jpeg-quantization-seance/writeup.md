# JPEG Quantization Seance
**Category:** Forensics
**Points:** 300
**Author:** zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 (standard library only), `file`, a small marker parser
**Original challenge description:** "The image previews cleanly, but its quantization tables have a second opinion." Handout: `portrait.jpg`.

## Challenge
A single JPEG image is provided.

| Handout | Size | Observable contents |
|---|---|---|
| `portrait.jpg` | 2953 bytes | Baseline JPEG, 1 component, 1×1 frame, 39 DQT segments, 39 DRI segments, one SOS, EOI |

![Challenge page](assets/jpeg_quantization_seance_screenshot.png)

## What I tried
**Basic structure.** `file` reports a baseline 1×1 JPEG. A marker walk shows 39 DQT segments, each redefining table 0 with a 65-byte payload, and 39 DRI segments that are all identical (restart interval 0x0008). Nothing follows EOI, so there is no appended data.

**Table uniformity.** Each DQT body contains 64 copies of one byte (for example, all 105 for the first table). That rules out the per-value LSB technique for unreferenced tables, which I had considered from public writeups of a related challenge. Every DQT is a single byte, so the 39 values form the only candidate payload.

**Byte-level decodings of the 39 values (ruled out).** Single-byte XOR, repeating-key XOR, add/sub, Caesar, and gzip/zlib/lzma all produced control characters or nothing printable. A brute-force search for `flag`/`ctf`/`{` matched only single-brace artifacts, so those hits are noise. A known-plaintext Vigenère check using `flag{` gave no repeating key period.

**Bit-level LSB stream (ruled out).** The 39-bit LSB stream (one bit per DQT) decodes to non-printable bytes, and the full 2496-bit search adds nothing because the tables are uniform.

**Consecutive XOR (solved).** XORing each fill byte with the previous one yields readable text. I only tried this after the other decodings failed to produce anything readable.

## Solution
### Stage 1 — extract the 39 fill bytes
Walk the JPEG markers, read each DQT payload, and take the first of its 64 entries. Every entry in a given table is identical, so this loses nothing.

Checkpoint: 39 fill bytes, one per DQT, in file order. Printable subset: `i f l - C 7 h ( J & f 9 N & d ' U h [ / X k X 6 i y M # P -`. This is not a flag, so the payload must be decoded further.

### Stage 2 — XOR each byte with its predecessor
```python
out = [fills[0]] + [fills[i] ^ fills[i - 1] for i in range(1, len(fills))]
text = bytes(out).decode("ascii", errors="replace")
```

Checkpoint: the output is `idk{qu4nt_t4bl3s_wh1sp3r_b3tw33n_sc4ns}`. All 39 characters are printable and the braces close a flag-shaped string.

### Solver and verification
- Command: `python3 solve.py portrait.jpg`
- Argument: the handout path. Output on stdout is the decoded text (the flag). Diagnostics (fill-byte count, uniformity warnings) are on stderr.
- Verified by rerunning `solve.py` against `portrait.jpg`: exit code 0, 39 fill bytes, output `idk{qu4nt_t4bl3s_wh1sp3r_b3tw33n_sc4ns}`.
- `solve.py` SHA-256 prefix: `c3c3a1fb058c636d`.

## Why it worked
- **The payload lives in the table values, not the pixels.** The image decodes normally, so the data is in the DQT segments.
- **Uniform tables reduce each segment to one byte.** Once the table bodies are confirmed uniform, each DQT contributes a single byte.
- **Differences carry the message.** The raw bytes are scrambled, but the XOR of neighbouring bytes is printable. This fits the hint that the tables carry a "second opinion" on each other.
- **Dead ends were cheap to rule out.** Each simple decoding produced a clear negative result before the differential decoding was tried.

## Flag
```flag
idk{qu4nt_t4bl3s_wh1sp3r_b3tw33n_sc4ns}
```
