# OTP Reuses Time
**Category:** Crypto
**Points:** 300
**Author:** Zemi · writeup by Zir (PJSEC)
**Tools:** Python 3 standard library (`random`, `re`, `datetime`); shell (`sha256sum`)
**Original challenge description:** A chat relay trusted local time for one-time pad generation. The logs disagree with the clock just enough to matter.

## Challenge

Three handout files: five hex-encoded chat messages, a server log, and an NTP drift table. The log lines carried two clocks at once — a wall-clock timestamp and a `mono_ms` monotonic counter — and the wall clock disagreed with the monotonic one by a growing amount. The description said the relay trusted local time to generate its one-time pads, so my job was to work out which clock, corrected how, actually seeded the pad generator.

| File | Size (bytes) | Observable contents |
|---|---|---|
| `access.log` | 605 | 7 lines: worker online, perf-counter sync (`boot_delta_ms=+137`), 5 POST lines with wall time, `mono_ms`, byte counts |
| `messages.enc` | 602 | 5 lines `NN:<hex>`; decoded lengths 54, 54, 58, 60, 65 |
| `ntp_drift.csv` | 98 | header + 9 rows; `offset_ms` 0–6000 step 750, `cumulative_drift_ms` 11–89 |

![](assets/otp_reuses_time_screenshot.png)

## What I tried

First checks: I unzipped the handout, read every log line, and compared the two clocks. The per-message `wall − mono` values were 924, 931, 939, 951, 961 ms — the gap grows by 7, 8, 12, 10 ms between consecutive messages. So the logged wall clock runs slightly fast against `mono_ms`, matching the shape of the cumulative drift in the csv. That confirmed the timestamps themselves were evidence, not just labels.

Dead end — a classic many-time pad. If two messages shared one pad, XORing their ciphertexts would give XOR of two ASCII plaintexts, so every byte would be < 128. I checked all pairs, aligned and slid against each other. Pair 0^1 already failed:

```text
all <128? False  printable-ish count 25
```

The sliding checks were no better (longest <128 run ≈ 13 bytes, random-looking). So no two messages share a pad at a common offset, and crib-dragging a reused pad was out.

Dead end — reseed per message. Next I assumed the server reseeded its PRNG for each message from that message's own time (wall time, `mono_ms`, drift-corrected time, ±137 ms variants) using common Python constructions such as `randbytes`, `getrandbits(8)`, `randint`, and hash-based streams. Nothing produced readable text:

```text
done msg 4, hits so far 0
```

So per-message reseeding from those candidate times was wrong. What remained was one seeding event followed by a continuing stream — seeded once, then consumed message after message.

## Solution

### Stage 1 — Correct the wall clock with the drift table

The drift csv endpoints give intercept 11 (at offset 0) and slope (89 − 11) / 6000 = 0.013, i.e. `drift(offset) = round(11 + 0.013 * offset)`. That formula reproduces all 9 rows, including the .5 rows under Python's round-half-to-even rule (30.5 → 30, 69.5 → 70) — a good sign I had the generator's own formula, not a rough fit.

I then took `offset_ms = mono_ms` (the only per-message elapsed counter in the log, and its values 1842–4701 sit inside the csv range) and computed a boot epoch per message:

```python
intercept = rows[0][1]                                    # 11
slope = (rows[-1][1] - rows[0][1]) / (rows[-1][0] - rows[0][0])  # 0.013
boots = {wall_ms - round(intercept + slope * mono) - mono
         for wall_ms, mono in events}
# boots == {1775979198000}  ->  2026-04-12T07:33:18.000Z
```

So all five messages collapse to a single boot epoch. That confirmed both the drift formula and `offset = mono_ms` — with any wrong offset the epochs would have drifted apart, following the growing 924→961 ms wall−mono gap.

### Stage 2 — Add the boot delta, seed once, stream sequentially

The sync line's `boot_delta_ms=+137` separates the true boot epoch from the local clock the relay actually seeded with, so the seed is 1775979198000 + 137 = 1775979198137 (epoch ms). I generated one `random.Random(seed)` stream and consumed it sequentially across messages 00–04, without reseeding:

```python
rng = random.Random(seed)          # seed = boot_epoch + 137
for ct in ciphertexts:             # index order, rng NOT reseeded
    pt = bytes(c ^ rng.randint(0, 255) for c in ct)
```

That confirmed the model immediately. The first four messages decode to coherent chat lines:

```text
msg[00]|from=ops|body=rotate the quarter-hour notebook
msg[01]|from=noc|body=packet captures begin after sync
msg[02]|from=ops|body=the same pad should never wake twice
msg[03]|from=auditor|body=clock drift is evidence, not noise
```

The fifth message follows the same `body=` format from `flagbot` and contains the flag pattern my solver extracts. So one seeding event plus a continuing stream — not five reseeds — is how the pads were made.

### Solver and verification

Exact command (argument order: access log, messages, drift csv):

```text
python3 solve.py access.log messages.enc ntp_drift.csv
```

stdout carries the flag only, one line (40 bytes including the newline in my rerun). stderr carries the diagnostics: the derived `boot_epoch_ms`, `boot_delta_ms`, `seed_ms`, the drift list `[35, 42, 50, 62, 72]`, and the fingerprint below. The solver derives the seed from the handout files (drift fit + single-boot-epoch check) rather than hard-coding it.

```text
decoded_bytes=291 decoded_sha256=3cdb21c63419a02deda1ab99ef97f174364713153d992168b1aacee9bc30a1e9
```

My verification rerun exited 0 and reproduced that stderr fingerprint, with stdout hashing (flag + newline) to `bf8884bfc7834c02126c119623b3918e9c6139a11776cd20b8d6e132121b7d3c`. That confirmed the committed solver reproduces the solve from the handout alone.

## Why it worked

- The disagreement was small but decisive: drift grows from 35 to 72 ms across the messages, and the seed is an exact millisecond value, so an uncorrected or roughly corrected clock gives a completely wrong MT19937 stream.
- The single-boot-epoch test validated the whole clock model at once — drift formula, `offset = mono_ms`, and the wall timestamps all had to agree for five messages simultaneously.
- `boot_delta_ms=+137` was a real offset, not flavour text: skipping it seeds the generator 137 ms early and decrypts nothing.
- The generator was seeded once and streamed; both obvious alternatives (identical pad per pair, reseed per message) fail against the ciphertexts, while sequential consumption in index order decodes every message.

## Flag

```flag
idk{tim3_b4s3d_crypto_w4s_n3v3r_r4nd0m}
```
