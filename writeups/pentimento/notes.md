# Pentimento — notes

## Initial data
- Challenge page: Pentimento, crypto, 300 pts, author jason, attachment `pentimento.zip`.
  "This script and a locked vault were found on a small gallery's archive server. Flag format: idk{...}"
- `pentimento.zip` — 65,085 B, sha256 `03f8e3b434deb2deebd531bfe223204eecfbff0a624a6bebab1b7e5b938d4100`
  - `README.txt` (765 B), `tilevault.py` (10,284 B), `vault.lock` (82,202 B)

## tilevault.py (how the lock works)
- Picture -> grid 17x15 (landscape) = 255 tiles; for a 2772x2064 photo a tile is 163x137 px.
- Fingerprint: one byte per tile = SHA-256("TileVault/1/tile" + salt + index + tw + th + raw tile pixels)[0].
  Exact pixels, so a resized or re-saved copy changes every byte.
- `helper = RS_encode(msg) XOR fingerprint`, `msg` = 200 random bytes, RS(255,200) over GF(2^8), poly 0x11d.
- `key = SHA-256("TileVault/1/key" + salt + msg)`, stream = SHAKE-256("TileVault/1/stream" + key + nonce),
  `tag = HMAC-SHA256(key, "TileVault/1/tag" + nonce + sealed)[:16]`.
- `open_slot`: `noisy = helper XOR fingerprint(picture)`, Berlekamp-Welch decode (corrects up to 27 wrong
  tiles), then the tag check.
- Preview stored in the vault: resize to max side 800 with LANCZOS, save as JPEG quality 70.

## vault.lock
- grid 17x15, preview 800x596, slots `main` (42 B sealed) and `spare` (291 B sealed).
- The `note` field carries a decoy flag worded as an "audit reference" — trap, not the answer.
- The `spare` plaintext is a decoy message ending in a second decoy flag — also a trap.

## Timeline
1. Unzipped, read README and `tilevault.py`, ran `python3 tilevault.py info vault.lock --preview preview.jpg`.
2. Preview: rusty riveted through-truss swing bridge, road bridge behind it, water, a few gulls.
3. Guessed Saugatuck River railroad bridge (Westport, CT). Commons search: wrong licence and wrong shape
   (`File:Saugatuck River Railroad Bridge.jpg 2100 2940 image/jpeg ... CC BY-SA 3.0`). Dead end.
4. Reverse image search on the preview: Google Lens wanted a captcha, TinEye returned 403, Bing did not
   take the upload; Yandex matched `File:Phila PW&B Railroad Bridge11.png` — public domain, 2772x2064,
   sha1 `168dcbb3e1b5043c24e6e94ea91f922030b876c7`.
5. `python3 tilevault.py unlock original.png vault.lock` -> `opened slot 'spare':` only. The main slot does
   not open with the public photo.
6. Rebuilt the preview from the public photo (LANCZOS to 800x596, JPEG q70) and diffed it against the stored
   preview per tile: 206 tiles identical, 49 differ (35 clearly, 14 by a few pixels). So the locked picture
   is the public photo plus local edits — no resize, no re-save.
7. Inspected every differing region: 4 objects painted out of the sky (two tower tops, a lamp, a small
   frame), 4 birds added, about 10 blurred smudges. Rebuilding those edits exactly is not possible from an
   800x596 JPEG, and the fingerprint hashes exact pixels.
8. Erasure decoding instead: rank tiles by mismatch count, drop the worst s as erasures, Berlekamp-Welch on
   the rest (`2*errors + erasures <= 55`). s = 29 decodes and the HMAC tag verifies. 42 tiles differ from
   the public photo in total (29 erased + 13 corrected), which is why a plain unlock with the public photo
   fails (tolerance 27).
9. `main` plaintext: 42 bytes, sha256 `3f1272ab09bbb39db1cb6bf9c3413aba82b6c937bd6d75ccb500f51685482878`.

## Commands
- `python3 solve.py pentimento.zip` (optional 2nd arg: a local copy of the public photo) — flag on stdout,
  progress on stderr.

## Dead ends
- Saugatuck River bridge guess: wrong bridge (licence and dimensions did not fit).
- Public photo alone on `main`: 42 tiles differ, tolerance is 27.
- Reconstructing the retouched pixels from the preview: lossy, downscaled, and the hash needs exact pixels.
