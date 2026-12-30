# SigmaHash
**Category:** rev  
**Points:** 500  
**Author:** Qu1ck5h0t · writeup by Zir (PJSEC)  
**Tools:** Python, PyCryptodome, z3  
**Original challenge description:** Sigma sigma hash, sigma hash, sigma hash  
Every girl wants to crack the hash  
Sigma sigma hash, sigma hash, sigma hash  
It's the kind of hash you need a year to crack

## Challenge

SigmaHash is a reverse-engineering challenge.

| File | Size | Observable contents |
| --- | ---: | --- |
| `SigmaHash.png` | 30,050 bytes | Challenge metadata and project link |

![](assets/sigmahash_screenshot.png)

## What I tried

I started by checking the custom hash against a known input, then I looked for a practical way to recover the parts.

**Broad z3 inversion — ruled out as a practical route.** I hypothesized that z3 could invert the custom hash for p2 directly. The solver returned `unknown` after about 120 seconds. That ruled out relying on this solver configuration; it did not prove that no preimage exists.

I also checked short candidate spaces before the broader search. Exhaustive alphanumeric lengths 1–5 found no target match, so I ruled out only that length range and moved to the full eight-character search.

So I switched from general inversion to checking candidate parts directly against the four published hashes.

## Solution

### Stage 1 — Verify the four parts

The four recovered parts are checked independently against the published targets.

```python
parts = ["fndziut3", "bdtn90ga", "8vniyvah", "askatrg3"]
targets = ["c937b93b1122", "b70972c37a46",
           "833ad8185f4d", "f27a39da57ba"]
for part, target in zip(parts, targets):
    assert sigmahash(part) == target
password = "_".join(parts)
```

So all four target hashes reproduce. That confirmed the part order and the underscore-separated password.

### Stage 2 — Derive the key and decrypt

The password separators are not part of the AES key. The four 8-byte ASCII parts concatenate to exactly 32 bytes.

```python
key = "".join(parts).encode("ascii")
ciphertext = bytes.fromhex(ciphertext_hex)
plaintext = AES.new(key, AES.MODE_ECB).decrypt(ciphertext)
assert len(key) == 32
assert len(plaintext) == 32
assert AES.new(key, AES.MODE_ECB).encrypt(plaintext) == ciphertext
```

That confirmed AES-256-ECB with the raw 32-byte ASCII key. Re-encryption matched the ciphertext exactly.

### Solver and verification

The new standalone `solve.py` checks the recovered parts against the supplied hashes, derives the key, decrypts, and verifies the round trip.

```text
python solve.py c937b93b1122 b70972c37a46 833ad8185f4d f27a39da57ba 967A749C3A81A180D27C9A238543263AC3A670FC264BBB702C30724D324B7524
```

Argument order is four hashes in the displayed order, then ciphertext hex. stdout contains exactly one flag line; stderr contains the diagnostics below.

```text
hash 1: c937b93b1122 OK
hash 2: b70972c37a46 OK
hash 3: 833ad8185f4d OK
hash 4: f27a39da57ba OK
plaintext length: 32 bytes
plaintext sha256: 8200162c8e9bdc4500d9fc21ad8ca85c7d488808db39482a7db3d99ea70caeb6
round trip: verified
```

So the decoded plaintext is 32 bytes and the final consistency check passes.

[VERIFY] The original user-authored `notes.md` and `solve.py` were absent. These files were reconstructed from the existing verified local evidence; supply the originals if a different personal timeline or solver interface is required.

## Why it worked

- Each recovered part has an independent hash checkpoint.
- The password display and the AES key use different separator rules.
- The concatenated ASCII key has exactly the 32-byte AES-256 key length.
- ECB needs no IV, and exact re-encryption confirms the result.

## Flag

```flag
idk{d4mn_5cr4tch_R3_1s_he11_o7!}
```
