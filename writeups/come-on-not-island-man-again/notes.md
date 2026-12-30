# Come on.. not Island Man again! — notes

Challenge: misc/forensics, 300 points, author zemi.
Description: "Investigate the Epstein contacts PDF for hidden data he may have stored inside."
Handout: `contracts.pdf` (saved locally as `contacts.pdf`), 13,920,338 bytes, PDF 1.7, 95 pages.

## Initial data
- `file contacts.pdf`: PDF document, version 1.7.
- Metadata: creator `Draw`, producer `LibreOffice 25.2.7.2 (X86_64)`, creation `D:20260201181929+05'30'`; no title/author/subject/keywords.
- Visible pages are a contact list with redacted blocks; page 94 has a small text overlay.
- Dialog showed 113 solves (not relevant to the solve).

## Timeline / commands / observations
1. Downloaded the handout from the challenge link and checked structure:
   - Single `%PDF-1.7`, single `%%EOF` at byte 13920199.
   - `strings` / raw scan: no `/EmbeddedFiles`, no `/JavaScript`, no `/Encrypt`, no ZIP or gzip magic, no literal `flag`/`FLAG`.
2. `pypdf.PdfReader("contacts.pdf")` failed: `PdfReadError: startxref not found`.
   Reason: a hidden PDF comment sits between the `startxref` value and `%%EOF`, breaking pypdf's backwards scan. Switched to `pymupdf`, which opened all 95 pages.
3. `pymupdf` document check: no embedded files, links, annotations, or widgets. Page text scan showed one deliberate clue on page 94: `XOR_KEY GHISLAINE`. Page 67 has `ISLAND(I)` (a distraction), page 95 is OCR-style noise.
4. Tail of the PDF around `%%EOF`:
   `523958DA31D6C21C90E39344B28E>]>>\nstartxref\n13814282\n% /Hidden (343c262121222c2229263a2d3c23337d7c)\n%%EOF\n`
   followed by 133 extra bytes starting at offset 13920205: `8c0d0409030a5f3a166d...`
5. XOR of the hex comment with repeating `GHISLAINE` gave `stormcellardoor42` — a passphrase, not a flag.
6. Page 94 content stream 5285 (FlateDecode) contains the hex text `[<584f525f4b455920474849534c41494e45>]TJ`, i.e. `XOR_KEY GHISLAINE`. The white rectangle drawn over that area is just a background box.
7. Dead ends:
   - Direct repeating XOR of the 133 trailing bytes with `GHISLAINE` and with `stormcellardoor42` (various offsets) produced no readable text; zlib/raw/gzip decompression at many offsets failed.
   - Embedded images (xrefs 2575-2669, e.g. page 94's xref 2658 = 24,625 bytes, 1039x1344, JFIF) all end exactly at JPEG EOI with no APPn/COM/trailing payload; the shared SMask xref 5149 is a grayscale Flate mask.
   - `steghide info page94_image.jpg` reported capacity 1.6 KB, and extraction with `stormcellardoor42` / `GHISLAINE` gave `steghide: could not extract any data with that passphrase!`.
8. `file` on the 133 bytes after `%%EOF\n`: `PGP symmetric key encrypted data - AES with 256-bit key salted & iterated - SHA512`.
   `gpg --batch --pinentry-mode loopback --passphrase-fd 0 --decrypt` with `stormcellardoor42` -> `gpg: AES256.CFB encrypted data`, `gpg: encrypted with 1 passphrase`, plaintext `vqx{96a2_a5_j9l_gu8_o6t_0gr6a_p5zz6g8q}` (39 bytes, sha256 3ef50b22c52428d70447d116dbe2d83090a8df62b01a9713dfdebd4d817b3a24).
9. The plaintext is ROT13 on letters + ROT5 on digits (ROT18). Applying it gives the final flag (39 bytes, sha256 c5d139af3c1a744b1a7682d3638b471ecb6ea470560dcdedca9ae81d04d7effc).

Solve chain: page 94 XOR key -> hidden trailer comment XOR -> GPG passphrase -> GPG symmetric decrypt of post-EOF bytes -> ROT18.
