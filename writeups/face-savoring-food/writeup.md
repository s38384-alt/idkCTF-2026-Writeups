# 😋
**Category:** Crypto
**Points:** 100
**Author:** nila · writeup by Zir (PJSEC)
**Tools:** Python 3, RapidOCR (rapidocr-onnxruntime 1.2.3, onnxruntime 1.32.0), hashlib, Pillow, pycryptodome, nltk wordlist, a small custom candidate list
**Original challenge description:** "This is one of my favorite foods, but can you figure out what it is?" Flag format: `idk{original_text}`

## Challenge
A single PNG handout shows a plate illustration with three lines of prose at the top and a short block of hex text on the plate. The task asks for the food, and the flag is the food name.

| File | Size | Observable contents |
|------|------|---------------------|
| `chall.png` | 716×656 RGBA PNG, 189,490 bytes | Three lines of prose, a plate illustration, a 4-line hex block |

![Challenge page](assets/face_savoring_food_screenshot.png)

## What I tried
**1. Read the image.** Used RapidOCR. Output: the prose and the four hex lines are read correctly.

**2. Hash each food name.** I assumed the 64 hex characters are `sha256(food)`. A script tried about 250 breakfast foods with case, space, `_`, `-`, and `idk{}` variants. Output: no match. A sanity check showed the hash function is right: `sha256("pancakes")` starts with `d0403be2`, not the target prefix `5eb67f9f`. So the preimage is not a plain food name hashed with SHA-256.

**3. Treat each line as a truncated hash.** Each line was tested as a truncated sha256/md5/sha1 of nltk's 236k-word list plus breakfast extras. Output: no match.

**4. Treat the hex as ciphertext.** I decoded the 64 hex characters to 32 bytes. Single-byte XOR over keys 0–255 gave no printable plaintext. Repeating-key XOR, RC4, and AES-ECB/CBC with keys derived from about 500 food-name variants gave no `idk{`. A web search for a breakfast-themed CTF turned up a different challenge, so I did not follow it.

**5. Modular Vigenère and hex-digit rotation.** Byte-wise `(c ± k) mod 256` with keys such as `breakfast` and `every week`, plus a rotation of the hex digits. Output: no printable result.

So what the dead ends taught me: the artifact is an exact 64-hex SHA-256 digest, but the preimage is not a common food name hashed directly.

## Solution
### Stage 1 — Read the 64 hex characters
RapidOCR reads the four hex lines. They are not all 16 characters (they are 17, 16, 16, and 15). The solver keeps any 12–20 character hex token and sorts them top-to-bottom.

```python
result, _ = RapidOCR()(path)
hex_boxes = []
for box, text, _ in (result or []):
    t = text.strip().lower()
    if 12 <= len(t) <= 20 and all(c in "0123456789abcdef" for c in t):
        hex_boxes.append((box[0][1], t))
digest = "".join(t for _, t in sorted(hex_boxes))
```

**So:** the lines concatenate to exactly 64 hex characters, which matches SHA-256 length. The target digest is `5eb67f9f8409b9c3f739735633cbdf92121393d0e13bd0f464b1b2a6a15ad2dc`.

### Stage 2 — Find the preimage
The 64 hex characters are the SHA-256 of one candidate word. The solver hashes each candidate and compares the full 64-character digest.

```python
for cand in candidates():
    if hashlib.sha256(cand.encode()).hexdigest() == TARGET:
        print(f"idk{{{cand}}}")
```

I found the match only by accident at first. My earlier word list was built with `split()`, which broke "hash browns" into "hash" and "browns", and a trailing-s strip then produced the matching candidate. "Hash browns" itself does not hash to the target.

**So:** exactly one candidate matches all 64 characters of the digest, and that is the preimage.

### Solver and verification
Run from the workspace root:

```
python3 solve.py chall.png
```

- **argv:** one argument, the handout PNG path.
- **stdout:** one line, the flag.
- **stderr:** `[diag]` lines only: the OCR hex length and the matching candidate.

Verified rerun: stderr reported `OCR hex length=64` and `preimage found`, stdout contained the single flag line, and the exit code was 0. Running with no argument prints the usage line to stderr and exits with code 2. The target digest's SHA-256 fingerprint is `5eb67f9f8409b9c3f739735633cbdf92121393d0e13bd0f464b1b2a6a15ad2dc`.

## Why it worked
- **The text gives the domain, the hex gives the check.** The prose says the answer is a food, but the digest is the only thing that proves a candidate. Comparing the full 64 characters, not a prefix, makes the check exact.
- **Each dead end was cheap to rule out.** Each check printed one decisive line, so the search stayed short.

## Flag
```flag
idk{brown}
```
