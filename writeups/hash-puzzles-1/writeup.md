# Hash Puzzles 1
**Category:** Crypto
**Points:** 300
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** gcc with OpenMP and OpenSSL (search), Python 3 with hashlib (verification and folder solver)
**Original challenge description:**

```text

I've got a hash. You've got a computer.

Find the string that produces the exact SHA-256 digest below.

Target SHA-256:
5e90e15538b1c1985c83f6122e0452e9d4227474c2c7114a96c60c3131ad4e9c

Rules

Your submitted string must follow this format:

idktheCTF-2026:<nonce>

Where:
- <nonce> is a decimal integer between 0 and 20000000, inclusive.
- No leading zeroes are allowed, except for 0 itself.
- The hash is calculated over the complete ASCII string.
- The SHA-256 digest must match the target exactly.

Example candidate:
idktheCTF-2026:12345

That example is not the solution.

Submit the complete string, not the hash or the program used to discover it.
```

## Challenge
Find an ASCII string of the form `idktheCTF-2026:<nonce>` whose SHA-256 digest equals a 256-bit target. The nonce is a decimal integer from 0 to 20,000,000 with no leading zeroes (except `0`).

![](assets/hash_puzzles_1_screenshot.png)

## What I tried
First check: the nonce range is about 2×10^7 values, small enough for an exhaustive scan. I did not hit a dead end here; the direct search was the only approach needed.

## Solution
### Stage 1 — exhaustive scan of the nonce range
Hash each candidate string in ascending nonce order and compare it with the target. The session version was C with OpenMP, compiled with `gcc -O3 -march=native -fopenmp ... -lcrypto`.

```python
for n in range(20_000_001):
    s = f"{PREFIX}{n}"
    if hashlib.sha256(s.encode("ascii")).hexdigest() == TARGET:
        print(s)
```

So the scan finds a single match at nonce 19382417. That confirmed the digest with both Python `hashlib` and `sha256sum`.

### Solver and verification
From this folder, run `python3 solve.py`. Stdout gets the submission string. Stderr gets the progress line.

```
stdout: idktheCTF-2026:19382417
stderr: match at nonce 19382417
```

## Why it worked
- The nonce space is only 2×10^7, so a plain scan is enough; no structure needed.
- The fixed prefix means only the decimal suffix varies, so the search space is exactly the allowed nonce range.
- The solver recomputes each digest from scratch, so the match is checked, not assumed.

## Flag
```flag
idktheCTF-2026:19382417
```
