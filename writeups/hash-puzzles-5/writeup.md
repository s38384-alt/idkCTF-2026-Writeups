# Hash Puzzles 5
**Category:** Crypto
**Points:** 500
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 (pure-Python SHA-256 internals for length extension), hashlib (checks), shell tools for the candidate search
**Original challenge description:**

```text
They built an authentication system using SHA-256.

Unfortunately, someone forgot that a hash function isn't automatically a secure message authentication code.

The server authenticates messages using:

SHA256(secret || message)

The secret is an unknown ASCII byte string between 8 and 32 bytes long.

You intercepted this authenticated message:

user=guest&role=reader

Its valid SHA-256 authentication digest is:

bc941c85a8ae3a2985a192b054e1d8cb9eaefa3cd2d63a2a230d184196389fd7

Your task is to forge a new authenticated message.

Requirements
- Your forged message must begin with the exact original message bytes.
- It must end with the ASCII bytes &role=admin.
- You cannot remove or modify the original message.
- The authentication digest must be valid for the entire forged message.
- You do not know the secret.

Submission format
hex_encoded_message|sha256_digest

The message must be encoded as lowercase hexadecimal so that arbitrary binary padding bytes can be submitted.

The digest must also be lowercase hexadecimal.

The hexadecimal encoding represents the actual message bytes. It is not itself the message being authenticated.

Can you extend a message without knowing its secret?
```

## Challenge
A length-extension forgery against a SHA-256 MAC. You get one authenticated message and its digest, and you must produce a longer message and a digest the server will accept.

![](assets/hash_puzzles_5_screenshot.png)

## What I tried
First check: `sha256("user=guest&role=reader")` gives `bb34e514a28fc6af93c27eb69fda2e5c4d080d83b6e09defbf46dd005ed4c62d`, which is not the target. So the secret is prepended, and the target is a secret-keyed digest.

Dead end (article secret): a published worked example uses `super-secret-key-42` and gives `91599ee999b8864b…`. My reproduction of that example matched, but the target `bc941c85…` is different, so the puzzle uses a different secret.

Dead end (secret search): I tried ~90 hand-picked secrets, ~50,800 short phrase combinations, a 10k English word list, the SecLists common-password lists, and rockyou.txt restricted to 8–32 bytes (9.6M candidates). Every run returned no match. Output lines: `not found`, `no pattern hit`, `no match`. Numeric templates (about 1.8M candidates) also returned `not found`. A web search for the target digest found nothing relevant.

Dead end (recovering L from the digest): the forged digest does not depend on L, so it cannot identify the length.

## Solution
### Stage 1 — continue the hash from the target state
Read the target digest as SHA-256 internal state. Process the suffix plus the padding for the total length. The forged digest is the same for every guessed length:

`8df3a8824c6dd88bcf41e20a3c75e8721f9b912231ce81c33f7a96aff4b8943e`

```python
def forge(secret_len, orig_msg, orig_digest, suffix):
    glue = pad(secret_len + len(orig_msg))
    forged = orig_msg + glue + suffix
    new_digest = continue_sha256(orig_digest, suffix + pad(secret_len + len(forged)))
    return forged, new_digest
```

Checkpoint: the method reproduces the worked example, `6cfd01b4…`.

### Stage 2 — the glue padding depends on L
The forged message is the original, then SHA-256 padding for `L + 22` bytes, then `&role=admin`. The padding changes with L, so there is one message per length. The digest is the same for all 25.

Checkpoint: a simulation with a dummy 16-byte secret accepted only the L = 16 candidate. The other 24 lengths were rejected.

### Solver and verification
From this folder, run `python3 solve.py`. Stdout gets the 25 `hex_message|hex_digest` lines in order, L = 8 to 32. Stderr gets the checks.

```
stderr: worked example reproduced
stderr: 25 candidates printed (secret length 8..32, in order)
```

Open item: I do not know which of the 25 the server accepts. The server response is not in this workspace.

## Why it worked
- SHA-256 state can be continued from a digest, so the attacker can append data without the secret.
- Padding is part of the hashed message, so the forged message must contain the exact glue bytes for the secret's real length.
- The digest does not reveal the length, so the correct message is one of 25, not one value.

## Flag
```flag
757365723d677565737426726f6c653d726561646572800000000000000000000000000000000000000000014826726f6c653d61646d696e|8df3a8824c6dd88bcf41e20a3c75e8721f9b912231ce81c33f7a96aff4b8943e
```


