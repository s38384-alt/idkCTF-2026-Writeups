# optimization1 — solving notes

Handout:
- `optimization1` — 16,232 bytes, ELF. Not stripped: `nm` shows
  `create_bitarray`, `convert_bitarray`, `scramble`, `main`.
- `output.txt` — 128 hex chars (64 bytes).
- Description is a pie/PIE/Pi pun. Noted, parked — check the code
  shape first (the symbol names already say "bit shuffling").

## First probes (black box)

Zeros in → 128 zero hex chars out:

```
$ printf '\0%.0s' {1..64} | ./optimization1
0000...0000
```

Zeros→zeros kills a whole family at once: no XOR-with-index, no
addition, no constant anywhere (opt0's transform would show up here
immediately). Whatever this is preserves zero → structural, likely a
permutation of positions, not arithmetic on values.

## Reading the helpers

- `create_bitarray`: byte → 8 bits, MSB first (`bits[0]` = bit 7).
- `scramble`: copies old bit array into a new one via fixed index
  list `[7, 1, 4, 0, 2, 3, 5, 6]` (new[j] = old[list[j]]).
- `convert_bitarray`: packs bits back MSB-first.

Net effect per byte (bit 7 = MSB):

```
out7=in0  out6=in6  out5=in3  out4=in7
out3=in5  out2=in4  out1=in2  out0=in1
```

Same shuffle in every byte, bytes independent. Trap to avoid:
permuting array indices (MSB-first) vs permuting integer bit numbers
— easy to invert in the wrong direction on paper, and a wrong
direction still produces 64 plausible-looking bytes.

## Inversion

Inverse map (in_bit ← out_bit): `{0:7, 1:0, 2:1, 3:5, 4:2, 5:3, 6:6, 7:4}`.

```python
INV = {0: 7, 1: 0, 2: 1, 3: 5, 4: 2, 5: 3, 6: 6, 7: 4}
def unpermute(b):
    v = 0
    for ib, ob in INV.items():
        v |= ((b >> ob) & 1) << ib
    return v
flag = bytes(unpermute(b) for b in bytes.fromhex(hex_text))
```

## Verification

- Re-feeding the recovered 64 bytes to `./optimization1` reproduces
  `output.txt` exactly (128/128 chars) → direction confirmed.
- Recovered flag: 64 bytes, SHA-256
  `ba15788421ad2a8f7feb20b70cca179dff519ba08656f9378aad84beb65cb562`
  (flag text itself is in `writeup.md`).

So: fixed per-byte bit permutation; inverse permutation undoes it.
