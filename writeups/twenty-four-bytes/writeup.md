# twenty-four bytes
**Category:** Crypto  
**Points:** 300  
**Author:** Halo · writeup by Zir (PJSEC)  
**Tools:** Python 3, fpylll (LLL/CVP)

**Original challenge description:** Cookie Jar now signs every receipt with ECDSA on secp256k1. The intern swears the nonces are safe: "24 fresh bytes from os.urandom. 192 bits. Nobody's cracking that." Their laptop just leaked. Most of it is crumbs. Find the cookie.

## Challenge

I had a laptop leak from a receipt-signing service. I started with the signing source and the saved output, then checked the other artifacts as possible context rather than assuming they were relevant.

| Handout file | Size | Observable contents |
|---|---:|---|
| `chall.py` | 2512 bytes | Python signing and encryption source |
| `intern_notes.md` | 814 bytes | Markdown notes |
| `old_signing_key.json` | 419 bytes | Revoked-key JSON |
| `output.txt` | 2207 bytes | Public key, nine signatures, note, ciphertext |
| `oven_log.txt` | 2511 bytes | Timestamped log lines |
| `recipe_vault.bin` | 4096 bytes | Binary vault with an ASCII header |
| `signing_timings.csv` | 228 bytes | Timing, temperature, and cache-miss CSV |

![Challenge page](assets/twenty_four_bytes_screenshot.png)

## What I tried

I began with the obvious ECDSA failure modes and then checked the leaked key and note artifacts.

**Direct nonce reuse.** I parsed all nine `(r, s)` pairs and looked for a repeated `r`. The duplicate check returned:

`duplicate r pairs: []`

That ruled out the simple two-signature reused-nonce recovery.

**Revoked key.** I checked whether `old_signing_key.json` described the public key in `output.txt`. The comparison returned:

`old Q == output Q? False`

That ruled out using the revoked key to decrypt the saved ciphertext.

**Encoded note and vault password.** I decoded the note and tried the remembered cookie names with several standard password KDFs. The vault attempts returned:

`no match with simple KDFs`

The scrypt attempt also failed, so I did not treat either artifact as the answer.

## Solution

### Stage 1 — Convert each signature into a nonce equation

For a signature `(r_i, s_i)` on message `m_i`, I computed the values below. The important bound is that the nonce is only 192 bits while the group order is 256 bits.

```python
z = int.from_bytes(hashlib.sha256(m).digest(), "big") % n
a = r * pow(s, -1, n) % n
b = z * pow(s, -1, n) % n
# ECDSA: s*k = z + r*d (mod n)
# therefore: k = a*d + b (mod n)
# nonce bound: 0 <= k < 2^192
```

So each signature supplies a linear equation for the same unknown `d`, with a small known bound on `k`; this is a Hidden Number Problem.

### Stage 2 — Recover `d` with a lattice

I scaled the nine equations into a CVP lattice, ran LLL, and used Babai's nearest-plane result. I checked the candidate before decrypting anything:

```text
d = 0x339e34d106bfab49bbd130ce040834e662aa4b7927f8b84e5b542aaa16be5742
dG == Q: True
nonces below 2^192: 9/9
```

That confirmed the candidate was the private key for the saved public key, not merely a lattice coincidence.

### Stage 3 — Decrypt the saved ciphertext

The handout derives a stream from `sha256(d.to_bytes(32, "big"))` and `shake_256`. I applied the same operations to `ct`:

```python
key = hashlib.sha256(d.to_bytes(32, "big")).digest()
stream = hashlib.shake_256(key).digest(len(ct))
plaintext = bytes(a ^ b for a, b in zip(ct, stream))
```

That confirmed the plaintext was the flag-shaped output, so I used the decrypted `ct` rather than the source placeholder.

### Solver and verification

I saved the reproducible solver as `solve.py`. From the workspace root, with the handout path as the first and only argument:

```bash
python3 solve.py output.txt
```

`stdout` contains only the decrypted flag line. `stderr` contains the signature count, recovered key, public-key check, nonce-bound check, decoded length, and SHA-256 fingerprint. The verification rerun exited `0` and reported:

```text
signatures used: 9
dG == Q: True
nonces below 2^192: 9/9
decoded length: 35 bytes
decoded sha256: a14c1eb2d4c484bee8e65a3847d0bc0be7cca0e81c2cecdea359d2eb7e1b4dd4
```

The solver also matched the previously verified plaintext without printing it in this writeup. That confirmed the flat solver reproduces the complete solve.

## Why it worked

- The nonce bound was the real weakness: 24 random bytes produce a 192-bit value, not a full 256-bit secp256k1 nonce.
- All nine signatures shared the same unknown `d`, so their linear equations could be combined into one lattice instance.
- Direct reuse was not needed; the distinct `r` values were consistent with the truncated-nonce attack.
- The old key, encoded note, and vault were distractions; the public-key and nonce checks provided independent confirmation.

## Flag

```flag
idk{tw3nty_f0ur_byt3s_w4snt_3n0ugh}
```
