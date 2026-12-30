# OTP Reuses Time — notes

## Handout

Three files:

```text
605 access.log
602 messages.enc
 98 ntp_drift.csv
```

- `access.log`: worker-online line, a perf-counter sync line with
  `boot_delta_ms=+137`, then 5 `POST /api/chat/0..4` lines. Each POST
  line has a wall timestamp, `mono_ms`, and a byte count
  (54, 54, 58, 60, 65).
- `messages.enc`: 5 lines `00:<hex>` … `04:<hex>`, decoded lengths
  54, 54, 58, 60, 65 bytes — matching the byte counts in the log.
- `ntp_drift.csv`: header plus 9 rows, `offset_ms` 0–6000 in steps
  of 750, `cumulative_drift_ms` 11–89.

## First checks

Wall-clock gaps and `mono_ms` gaps already disagree a little:

```text
wall-mono per message: 924, 931, 939, 951, 961
consecutive differences: 7, 8, 12, 10 ms
```

So the wall clock in the log runs slightly fast against the
monotonic counter, by an amount that grows over the messages —
the same shape as the cumulative drift in the csv.

## Dead end 1 — identical pad reused across messages

Hypothesis: if two messages were XORed with the same pad, the XOR
of the ciphertexts would be the XOR of two ASCII plaintexts, so
every byte would be < 128.

Evidence:

```text
all <128? False  printable-ish count 25
```

That was for pair 0^1; the other pairs looked the same, and
sliding one ciphertext against another gave no long ASCII-looking
run either (longest <128 run was about 13 bytes, random-looking).

So there is no pair of messages sharing one pad at a common
offset. Classic many-time-pad crib dragging was out.

## Dead end 2 — reseed the PRNG for every message

Hypothesis: the server reseeds per message from that message's
own time (wall time, mono_ms, drift-corrected time, ±137 ms
variants) using common Python constructions (`randbytes`,
`getrandbits(8)`, `randint`, hash-based streams).

Evidence:

```text
done msg 4, hits so far 0
```

No candidate seed/construction produced readable plaintext.
So if time seeded the pad, it was not reseeded per message
from those times.

## Clock fit

The drift csv endpoints give intercept 11 at offset 0 and slope
(89 − 11) / 6000 = 0.013. `round(11 + 0.013 * offset)` reproduces
all 9 rows (including the .5 rows: 30.5 → 30, 69.5 → 70).

Taking `offset_ms = mono_ms` and correcting each logged wall
time by `round(11 + 0.013 * mono_ms)`:

```text
mono=1842 drift=35 boot_epoch=1775979198000
mono=2417 drift=42 boot_epoch=1775979198000
mono=3019 drift=50 boot_epoch=1775979198000
mono=3928 drift=62 boot_epoch=1775979198000
mono=4701 drift=72 boot_epoch=1775979198000
```

All five collapse to one boot epoch, 2026-04-12T07:33:18.000Z.
That confirmed offset = mono_ms and the drift formula.

## Stream model that worked

Seed once with boot epoch + `boot_delta_ms` (+137):

```text
seed_ms = 1775979198000 + 137 = 1775979198137
```

`random.Random(seed_ms).randint(0, 255)`, consumed sequentially
across messages 00–04 in index order (not reseeded), XOR-decrypts
all five. Messages 00–03 decode to readable
`msg[NN]|from=...|body=...` lines; message 04 is from `flagbot`
and carries the flag pattern (kept out of these notes).

## Verification rerun

```text
$ python3 solve.py access.log messages.enc ntp_drift.csv
boot_epoch_ms=1775979198000 boot_delta_ms=137 seed_ms=1775979198137 drifts=[35, 42, 50, 62, 72]
decoded_bytes=291 decoded_sha256=3cdb21c63419a02deda1ab99ef97f174364713153d992168b1aacee9bc30a1e9
```
