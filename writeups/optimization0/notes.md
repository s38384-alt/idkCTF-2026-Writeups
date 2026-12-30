# optimization0 — solving notes

Handout:
- `optimization0` — 16,152 bytes, ELF. Not stripped: `nm` shows
  `main` and a function literally named `scramble`.
- `output.txt` — 128 hex chars (64 bytes of transformed flag).
- Prompt reads `Enter flag:`, reads stdin, prints hex. Same shape
  as the rest of the series: recover the 64-byte input from output.

## First probes (black box)

Zeros in:

```
$ printf '\0%.0s' {1..64} | ./optimization0
00010203040506070809...3f
```

Counting pattern. Two candidate models fit zero input equally well:
`out[i] = in[i] ^ i` and `out[i] = in[i] + i (mod 256)`. Zeros alone
cannot separate XOR from ADD — need the code, or a nonzero probe
interpreted carefully. Binary has symbols, so just read it.

## Reading `scramble` @ 0x120f

One loop, i = 0..63. Body (from `objdump -d`):

```c
for (int i = 0; i < 64; i++) {
    out[i] = in[i] ^ i;                    /* xor against loop counter */
    sprintf(hex + 2*i, "%02x", out[i]);
}
```

- Single `xor`, no `add` → XOR model confirmed, ADD model dead.
- Transform is byte-local: output byte i depends only on input byte i.
- Hint text ("as simple as 0, 1, 2, 3") is literal: the index is the key.

## Inversion

XOR with a known value is its own inverse:

```python
out = bytes.fromhex(open("output.txt").read().strip())
flag = bytes(b ^ i for i, b in enumerate(out))
```

## Verification

- Re-feeding the recovered 64 bytes to `./optimization0` prints
  exactly the given `output.txt` (all 128 chars).
- Recovered flag: 64 bytes, SHA-256
  `d6bea5338d1c76f2f9a93871e0901c89c183245727f96126e99226086f5f5ac2`
  (flag text itself is in `writeup.md`).

So: `out[i] = in[i] ^ i`, invert by XORing with the index again.
