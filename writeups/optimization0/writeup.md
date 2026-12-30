# optimization0

- **Category:** Reverse Engineering
- **Points:** 100
- **Author:** pork_roast/Highest-Climber
- **Tools:** `objdump`, `python3`, the binary itself as an oracle
- **Original description:** "Reversing this is as simple as 0, 1, 2, 3!"

## Challenge

The handout is a small program that reads a 64-byte flag from stdin,
scrambles it, and prints 128 hex characters. I'm given one such output
and have to recover the flag that produced it.

| File | Size | Observable contents |
|------|------|---------------------|
| `optimization0` | 16,152 bytes | ELF executable; symbols retained, including a function named `scramble` |
| `output.txt` | 128 bytes | 128 lowercase hex characters (64 bytes) |

![](assets/optimization0_screenshot.png)

## What I tried

First real check: feed the binary 64 zero bytes and look at what comes
out. It printed a perfect counting sequence:

```
00010203040506070809...3f
```

That pattern is suggestive but ambiguous — both `in[i] XOR i` and
`in[i] + i (mod 256)` produce exactly this on zero input, so the zero
vector alone can't separate them. I ran `nm` next: the binary is not
stripped and exports `main` and `scramble`, so there was no reason to
guess — I could just read the ten lines of `scramble` at `0x120f` in
`objdump -d`. So on zero input both candidate models fit; the
disassembly had to be the decider.

## Solution

### Stage 1 — read `scramble` instead of guessing

The disassembly is a single loop over `i = 0..63` with one arithmetic
operation in the body:

```c
for (int i = 0; i < 64; i++)
    out[i] = in[i] ^ i;          /* the xor is against the loop counter */
    sprintf(hex + 2*i, "%02x", out[i]);
```

So byte `i` of the output is the input byte XORed with its own index,
printed as two hex digits. That confirmed the XOR model from the zero
vector and killed the addition model: there is no `add` in the loop,
only `xor` against `i`. The hint ("as simple as 0, 1, 2, 3") was
literal — the indices are the key.

### Stage 2 — invert by applying it again

XOR with a known value is its own inverse, so recovering the flag is
just: decode the 128 hex chars to 64 bytes, then XOR byte `i` with `i`
once more. No search, no algebra — the transform is byte-local and
involutive.

```python
out = bytes.fromhex(open("output.txt").read().strip())
flag = bytes(b ^ i for i, b in enumerate(out))
```

So the flag bytes are `output[i] XOR i`, nothing else.

### Solver and verification

```bash
python3 solve.py output.txt
```

`stdout` receives exactly the raw 64 flag bytes; `stderr` is unused.
The decoded result is 64 bytes with SHA-256 fingerprint
`d6bea5338d1c76f2f9a93871e0901c89c183245727f96126e99226086f5f5ac2`.
That confirmed the inversion is complete: feeding those 64 bytes back
into `optimization0` reproduces `output.txt` byte for byte.

## Why it worked

- A zero-input probe fingerprints index-dependent transforms instantly (`00 01 02 … 3f`).
- The binary kept its symbols, so the ground truth was one function away — reading beats guessing.
- XOR with a public counter is self-inverse, so the solver is the forward transform run backwards on paper.

## Flag

```flag
idk{7H47_W45_C0mP13731y_uN0P7!M!z3d_097c3079732b0815c032eae8fb4}
```
