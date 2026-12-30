# Come on.. not Island Man again!
**Category:** misc/forensics
**Points:** 300
**Author:** zemi · writeup by Zir (PJSEC)
**Tools:** python3, pymupdf, gpg, `file`, `strings`, `steghide`
**Original challenge description:** Investigate the Epstein contacts PDF for hidden data he may have stored inside.

## Challenge
The handout is a large "Epstein contacts" PDF: pages of names and redacted blocks that look intentionally boring. That pushes the investigation toward the file container rather than the visible text — a layered PDF/crypto forensic hunt where each stage hands you the key for the next.

| File | Size | Observable contents |
| --- | --- | --- |
| `contracts.pdf` | 13,920,338 bytes | PDF 1.7, 95 pages, contact-list text and scanned page images; creator `Draw`, producer `LibreOffice 25.2.7.2`, no title/author/subject/keywords |

![](assets/come_on_not_island_man_again_screenshot.png)

## What I tried
I started with the outer file: `file` confirmed a single PDF 1.7, and a raw scan found one `%PDF-1.7`, one `%%EOF` at byte 13920199, and no `/EmbeddedFiles`, `/JavaScript`, `/Encrypt`, ZIP or gzip magic. `pypdf.PdfReader("contacts.pdf")` then failed with `PdfReadError: startxref not found`, which was itself useful — the bytes between `startxref` and `%%EOF` are not ordinary whitespace. I moved to `pymupdf`, which reads the document cleanly.

Next I checked the usual PDF hiding places. `pymupdf` reported no embedded files, links, annotations or widgets, and the catalog had no `/Names`, `/EmbeddedFiles`, `/JavaScript` or `/AA`; `strings` showed no literal `flag`/`FLAG`. So the payload was not a standard PDF attachment.

I then followed page 94's object graph: `/Contents [5281 0 R 5280 0 R 5282 0 R 5283 0 R 5285 0 R]`, where 5280 draws the page and its blue outlined box, 5283 draws a white rectangle, and 5285 is a Flate stream containing `[<584f525f4b455920474849534c41494e45>]TJ` → `XOR_KEY GHISLAINE`. That was the only deliberate text anomaly (page 67's `ISLAND(I)` and page 95's OCR-style noise are distractions). XORing the trailer's hidden hex comment with that key produced `stormcellardoor42`, which is a passphrase rather than a flag — so there was at least one more layer.

I tried applying the keys directly to the 133 bytes appended after `%%EOF\n` (`8c0d0409030a5f3a166d...`). Repeating XOR with `GHISLAINE` or `stormcellardoor42` gave no readable text, and direct zlib/gzip/raw decompression produced nothing valid. That ruled out a simple XOR-ed or compressed tail.

Because `stormcellardoor42` looked like an image-stego password, I checked the 95 embedded JPEGs. Page 94's image (xref 2658, 24,625 bytes, 1039x1344, JFIF) and all the others ended exactly at `FFD9` with no trailing data or comment marker; the shared SMask xref 5149 was a grayscale Flate mask, not a payload. `steghide info` gave `capacity: 1.6 KB`, but extraction with both passphrases returned `steghide: could not extract any data with that passphrase!` — so the image was a decoy.

## Solution
### Stage 1 — Read the XOR key off page 94
`pymupdf` text extraction on page 94 returns `*Redacted to protect potential victim information` followed by `XOR_KEY GHISLAINE`. In the Flate-compressed content stream 5285, that line is drawn as `[<584f525f4b455920474849534c41494e45>]TJ` — hex for the same ASCII string — inside a white-box overlay. So the repeating XOR key is `GHISLAINE`.

### Stage 2 — Decode the hidden comment in the trailer
The PDF tail reads `startxref\n13814282\n% /Hidden (343c262121222c2229263a2d3c23337d7c)\n%%EOF\n`, followed by 133 extra bytes. This comment is what broke `pypdf`'s backwards parse. XORing the hex payload against the repeating key yields the passphrase:

```python
key = b"GHISLAINE"
hidden = bytes.fromhex("343c262121222c2229263a2d3c23337d7c")
password = bytes(c ^ key[i % len(key)] for i, c in enumerate(hidden))  # stormcellardoor42
```
That confirmed the key/password chain: the page-94 clue unlocks the trailer comment, which yields `stormcellardoor42`.

### Stage 3 — Decrypt the post-EOF bytes and undo the substitution
`file` on the 133 bytes after `%%EOF\n` (offset 13920205 to EOF) identifies them as `PGP symmetric key encrypted data - AES with 256-bit key salted & iterated - SHA512`, not XOR data at all. Feeding them to GPG as a file and passing the passphrase on stdin gives `gpg: AES256.CFB encrypted data` and `gpg: encrypted with 1 passphrase`, with a 39-byte plaintext `vqx{96a2_a5_j9l_gu8_o6t_0gr6a_p5zz6g8q}`. That is ROT13 on letters plus ROT5 on digits (ROT18), so one last decode finishes it:

```python
plain = subprocess.run(["gpg", "--batch", "--pinentry-mode", "loopback",
                        "--passphrase-fd", "0", "--decrypt", "payload.gpg"],
                       input=password + b"\n", capture_output=True, check=True).stdout.decode().strip()
flag = codecs.decode(plain, "rot_13").translate(str.maketrans("0123456789", "5678901234"))
```
So the final layer is a plain substitution over the GPG plaintext, and every stage fed directly into the next.

### Solver and verification
From the repo root, with the handout named `contacts.pdf`:

```
python3 solve.py contacts.pdf
```

`stdout` carries only the flag (one line); all diagnostics go to `stderr` (`xor key: GHISLAINE`, `passphrase: stormcellardoor42`, `gpg: AES256.CFB encrypted data`, `gpg: encrypted with 1 passphrase`). Rerunning it produced a 39-byte GPG plaintext with SHA-256 `3ef50b22c52428d70447d116dbe2d83090a8df62b01a9713dfdebd4d817b3a24` and a 39-byte flag with SHA-256 `c5d139af3c1a744b1a7682d3638b471ecb6ea470560dcdedca9ae81d04d7effc`, matching the manual solution.

## Why it worked
- The PDF has two out-of-band clue locations: a visible hex-encoded text object on page 94 and a PDF comment smuggled between `startxref` and `%%EOF`. Neither is in `/EmbeddedFiles` or page text alone.
- Standard stego tools were a deliberate trap: `stormcellardoor42` decrypts GPG bytes appended after the EOF marker, not the embedded JPEGs.
- The final ROT13+ROT5 wrapping is cheap, so checking the alphabet of the decrypted flag is essential rather than assuming GPG output is the end.
- `pypdf`'s failure on the hidden comment was a strong signal of tampering in the trailer, exactly where the passphrase was hidden.

## Flag
```flag
idk{41n7_n0_w4y_th3_b1g_5te1n_c0mm1t3d}
```
