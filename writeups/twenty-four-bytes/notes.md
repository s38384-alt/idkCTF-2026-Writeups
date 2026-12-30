# twenty-four bytes — working notes

## Source material

- The handout:
	- `output.txt` contains the public key, nine signatures, a note, and `ct`.
	- `chall.py` contains the secp256k1 signing and encryption code.
- The other handout files are notes, a revoked key, logs, a vault, and timings.

## Checks and dead ends

- Parsed all nine signatures and checked for repeated `r` values.
  Output: `duplicate r pairs: []`.
- Compared the revoked key's public key with the output public key.
  Output: `old Q == output Q? False`.
- Decoded the note; it produced a different flag-shaped string, not the
  plaintext of `ct`.
- Tried remembered cookie names as vault passwords with several KDFs.
  Output: `no match with simple KDFs`; the scrypt attempt also failed.

## Solve notes

- The nonce is generated from 24 random bytes, so `0 <= k < 2^192` on a
  256-bit secp256k1 group.
- For each signature, with `z = SHA256(message) mod n`, define
  `a = r/s mod n` and `b = z/s mod n`. Then `k = a*d + b mod n`.
- The existing lattice approach used all nine equations in a scaled CVP
  instance, followed by LLL and Babai.
- Recovered `d = 0x339e34d106bfab49bbd130ce040834e662aa4b7927f8b84e5b542aaa16be5742`.
- Verified `dG == Q` and that every recovered nonce is below `2^192` and
  reproduces its signature.
- Applied the handout's SHA-256/SHAKE-256 decryption to `ct` and confirmed
  that it matched the previously verified plaintext.

## Verification

From the workspace root:

```bash
python3 solve.py work/leak/output.txt
```

The solver printed the decrypted flag on stdout and diagnostics on stderr.
The verification rerun used 9 signatures, reported `dG == Q: True`, reported
`nonces below 2^192: 9/9`, and produced a 35-byte decoded plaintext with
SHA-256 `a14c1eb2d4c484bee8e65a3847d0bc0be7cca0e81c2cecdea359d2eb7e1b4dd4`.
