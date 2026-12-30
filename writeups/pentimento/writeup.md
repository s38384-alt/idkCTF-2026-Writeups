# Pentimento
**Category:** crypto
**Points:** 300
**Author:** jason · writeup by Zir (PJSEC)
**Tools:** Python 3, Pillow, NumPy, Yandex reverse image search, Wikimedia Commons
**Original challenge description:** This script and a locked vault were found on a small gallery's archive server. Flag format: idk{...}

## Challenge
The handout is a zip with a Python tool, a vault and a README. The README says the vault was locked with a
picture instead of a password, that the picture is a public-domain photo "anyone can download", and that
the curator retouched it before locking — the retouched copy is gone. All that is left of it is a small
preview inside the vault.

| File | Size | Observable contents |
|---|---|---|
| `pentimento.zip` | 65,085 B | the handout (sha256 `03f8e3b4…d4100`) |
| `README.txt` | 765 B | how to run TileVault |
| `tilevault.py` | 10,284 B | the locking tool |
| `vault.lock` | 82,202 B | JSON: `grid`, `code`, `note`, base64 `preview`, two slots `main` and `spare` |

![Pentimento](assets/pentimento_screenshot.png)

## What I tried
First, `python3 tilevault.py info vault.lock --preview preview.jpg`:

```
grid:   17x15 tiles
code:   RS(255,200) over GF(2^8), poly 0x11d, points alpha^0..alpha^254
slot:   main (42 bytes)
slot:   spare (291 bytes)
```

In the code, the picture is cut into 17×15 = 255 tiles, every tile is hashed to one byte, and the vault
stores `RS_encode(msg) XOR fingerprint`. The key and the stream cipher come from `msg`, so I needed the
exact pixels of the locked picture. Two decoy flags sit in plain sight (the `note` field, and later the
spare slot); I left both alone.

The preview showed a rusty swing truss with a road bridge behind it, and I first took it for the Saugatuck
River railroad bridge in Westport. Wrong bridge: the Commons candidates read
`File:Saugatuck River Railroad Bridge.jpg 2100 2940 image/jpeg … CC BY-SA 3.0` — wrong licence, wrong shape
(the preview is 800×596, ratio 1.342).

A reverse image search on the preview (Google and TinEye refused the upload, Yandex took it) gave
`File:Phila PW&B Railroad Bridge11.png`: public domain, 2772×2064. That photo does open the vault, but only
the spare slot — `opened slot 'spare':` — and its plaintext is a decoy. So the photo is right and the main
slot wants the retouched copy.

I then tried to rebuild the touch-up from the preview. That is hopeless: the preview is `(800, 596) RGB` of
a 2772×2064 picture, JPEG-compressed, and the fingerprint is `h.update(img.crop(box).tobytes())` — a hash
of exact pixels.

## Solution
### Stage 1 — Find which tiles the retouching touched
`tilevault.py` builds the preview with `resize((800, 596), LANCZOS)` and `save("JPEG", quality=70)`. I ran
the public photo through the same two steps and compared the result with the stored preview, tile by tile:

```python
prev = preview_image(vault)                    # stored 800x596 preview
mine = photo.resize(prev.size, Image.LANCZOS)  # same resize TileVault used
mine.save(buf, "JPEG", quality=70)             # same JPEG quality
# score[tile] = number of preview pixels where mine and prev differ by more than 8
```

206 of the 255 tiles matched exactly; 49 did not. Looking at those 49, the touch-up is four objects painted
out of the sky (two tower tops, a lamp, a small frame), four birds added, and about ten blurred smudges.
So the locked picture is the public photo with local edits only — no resize, no re-save. That confirmed
the public photo's fingerprint bytes are correct for every untouched tile.

### Stage 2 — Erase instead of reconstruct
An RS(255,200) codeword is a degree-199 polynomial evaluated at 255 points, so any 200 correct tiles
determine it. Unknown tiles are cheapest as erasures: the code copes with `2·errors + erasures ≤ 55`, an
erasure costing 1 and an error 2. So I dropped the least reliable tiles and let Berlekamp-Welch fix the few
my ranking had got wrong:

```python
noisy = _xor(helper, fingerprint(photo, salt))        # codeword ^ fingerprint
order = sorted(range(255), key=lambda i: score[i])    # most reliable tile first
for s in range(56):
    keep = sorted(order[:255 - s])
    msg = bw_decode([XS[i] for i in keep], bytes(noisy[i] for i in keep), K)
    if msg and hmac.compare_digest(_tag(_key(salt, msg), nonce, sealed), tag):
        print(_xor(sealed, _stream(_key(salt, msg), nonce, len(sealed))).decode())
```

It decoded at 29 erasures: 226 points left, 13 wrong tiles corrected, `29 + 2·13 = 55`. That means 42
tiles really differ from the public photo (my ranking missed 13), which is also why the plain `unlock`
failed — 42 is past the 27-tile tolerance. That confirmed the message: the slot's HMAC tag matches the key
derived from it.

### Solver and verification
From the repo root, with the handout next to the script:

```
python3 solve.py pentimento.zip          # optional 2nd arg: a local copy of the public photo
```

It unpacks the zip, fetches the public photo if it is not given, and logs to stderr
(`opened main slot with 29 erasures (42 tiles differ from the public photo)`). Only the flag goes to
stdout: 42 bytes plus a newline. `python3 solve.py pentimento.zip 2>/dev/null | sha256sum` prints
`731d09be20dd14fa24b97ca1f258c56c15339cb112f75d55bd6a394d180274e2`; the 42-byte plaintext itself hashes to
`3f1272ab09bbb39db1cb6bf9c3413aba82b6c937bd6d75ccb500f51685482878`.

## Why it worked
- The preview is a deterministic function of the locked picture, so rebuilding it from the public photo
  turns "which tiles were retouched?" into a pixel diff — no need to know what the retouching did.
- The fingerprint is a hash, so the retouched pixels are unrecoverable, but RS(255,200) only needs 200 good
  tiles: untouched tiles are known, touched tiles become erasures at half the cost of errors.
- The budget `2e + s ≤ 55` is hit exactly (29 + 26). A plain decode has no erasures to spend, which is why
  the public photo alone fails: 42 changed tiles against a tolerance of 27.
- The slot's HMAC tag is the oracle that turns a plausible decode into a verified key.

## Flag
```flag
idk{3r4sur3s_s33_und3r_th3_p41nt_01331f23}
```
