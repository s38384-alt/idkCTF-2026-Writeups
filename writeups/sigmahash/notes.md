# SigmaHash notes

## Initial data

- Challenge: SigmaHash, reverse engineering, 500 points, by Qu1ck5h0t.
- Target hashes: `c937b93b1122`, `b70972c37a46`, `833ad8185f4d`, `f27a39da57ba`.
- Ciphertext: `967A749C3A81A180D27C9A238543263AC3A670FC264BBB702C30724D324B7524`.

## Observations

- Recovered parts: `fndziut3`, `bdtn90ga`, `8vniyvah`, `askatrg3`.
- Password: `fndziut3_bdtn90ga_8vniyvah_askatrg3`.
- AES key: the four parts concatenated as ASCII without underscores.
- The key is 32 bytes; the ciphertext uses AES-256-ECB.

## Checks and dead ends

- The custom hash check for `fndziut3` produced `c937b93b1122`.
- Broad z3 inversion for p2 returned `unknown` after about 120 seconds. This ruled out that solver configuration as a practical route, not the existence of a preimage.
- Exhaustive alphanumeric lengths 1–5 found no target matches; this ruled out only that search space.
- Restricted p2 and p3 patterns found no match; the broader lowercase/digit search was needed.

## Final solve

The standalone solver checks the recovered parts against the four supplied hashes, derives the key, decrypts the ciphertext, and checks re-encryption.

```text
python solve.py c937b93b1122 b70972c37a46 833ad8185f4d f27a39da57ba 967A749C3A81A180D27C9A238543263AC3A670FC264BBB702C30724D324B7524
```

Argument order: four hashes in the displayed order, then ciphertext hex.

## Verification

- stdout contains only the decrypted flag line.
- stderr contains the four hash checks, plaintext length, plaintext SHA-256, and round-trip status.
- Decoded plaintext length: 32 bytes.
- Plaintext SHA-256: `8200162c8e9bdc4500d9fc21ad8ca85c7d488808db39482a7db3d99ea70caeb6`.
- Re-encryption with the same key and mode reproduces the ciphertext exactly.
