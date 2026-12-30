# M1cro$oft
**Category:** Hardware / reverse engineering
**Points:** 500
**Author:** Multiflora_Rose · writeup by Zir (PJSEC)
**Tools:** Python, NumPy, Numba, python-sat (CaDiCaL153), manual XML inspection
**Original challenge description:**
> The hardware simulator license has expired, but the spreadsheet still holds a trace of the transmission. Recover it. Flag format: idk{<64 lowercase hexadecimal characters>}

## Challenge
The handout is a single-worksheet workbook encoding a clocked logic circuit in cell formulas. Iterating it tick by tick clocks a symbol stream through the circuit; the readout cells should then emit the recovered trace as hex. I had to find the input condition that makes the circuit drain its buffer instead of idling.

| File | Size | Observable contents |
|---|---|---|
| `sheet.xlsx` | 184,852 bytes | 1 worksheet (`Terminal`), 19,437 cells in 15,670 rows, 15,739 formula cells, no macros |

![](assets/m1crosoft_screenshot.png)

## What I tried
First I unzipped the workbook and read `sheet1.xml` directly: the clock advances in fixed steps, the symbols live in column J, and the columns split into a header, a latch bank, and a gate network. Framing check: each 57-frame block carries 7 bytes whose last byte is a CRC-8 (poly `0x07`, init `0x00`) over the previous six, with byte 5 = block index — 64/64 blocks matched. That confirmed the parsing; the open problem was which per-block input choices make the circuit finish.

**Constant lanes are not enough.** With the route-select input forced to a constant 0 or 1, both runs ended in FRAME OK with zero captures:
```text
capture valid count 0
```
So … the route bit must be chosen per block.

**XOR superposition is not enough.** Predicting random routes by XORing single-block flip effects missed badly:
```text
route0 ones=30 mismatches=130
```
130 of 256 payload bits wrong. So … block effects interact nonlinearly; there is no shortcut around an exact search.

**Full symbolic execution explodes.** Carrying all state bits as BDDs over the 64 route variables hit:
```text
frame 1000 nodes 2227270
```
So … payload bits are hash-like in the route; I needed symbolic execution only on the bits that stay simple.

**My first SAT encoding lied.** It returned UNSAT, so I fixed the route to all-A/all-B and compared the encoded boundary state to concrete runs:
```text
allA boundary62 mismatches vs concrete@3592: 133 []
allB boundary62 mismatches vs concrete@3592: 0 []
```
So … the encoder was wrong, not the puzzle: a positive route literal for block 0 reused SAT variable 1, colliding with my constant-`1` signal. That confirmed I had to offset the route variables before trusting any UNSAT.

## Solution
### Stage 1 — Turn the sheet into a circuit simulator
By row range: rows 23–28 are the six primary inputs (clock pulse, three symbol bits, route bit), rows 721–1412 are the 692 state latches, rows 1413–15678 are `--NOT(AND(...))` / `--NOT(OR(...))` / `--NOT(...)` gates. Each latch row names its source gate in the `>=83` branch, giving a clean next-state function. Column J holds 3,682 symbols, one frame per 57 ticks: 64 blocks plus a drain tail. Replaying this in Python (Numba) reproduced the sheet's idle FRAME OK behaviour for constant inputs.

So … I had an exact simulator instead of waiting on recalculation. That confirmed the parse before I searched anything.

### Stage 2 — Find the route entry point and the drain condition
Cone analysis showed the route primary (B28) directly reaches only five next-state bits, entering the payload chains only on symbols 5/6, one step per frame. The output bytes depend on 256 payload bits that only change at block-end frames in blocks 0–47, then freeze. At the other end, the drain latch (bit 12) sets only when a counter-finished condition, a block-end pulse, and two cleared sticky bits coincide at the final block end. Single flips and random routes never achieved that, matching the dead ends.

So … the target was exact: find the 64-bit route making the drain condition true at frame 3648. That confirmed this is a 64-variable exact search, not a decoding exercise.

### Stage 3 — Collapse to 64 block transitions, then solve with SAT
Two facts made this tractable. First, a symbolic pass over only the framing bits (counters, symbol chain) showed every framing bit at every block end is a constant or one route literal — 130 BDD nodes total, validated at `0/6016` mismatches against both constant-lane runs. Second, the payload/track bits only change at block-end evaluations, collapsing the 3,684-frame run to 64 transitions pinned by framing literals plus one concrete baseline. I validated that abstraction on 13 routes (all-A, all-B, seven single-block, four random) with zero mismatches. Then I encoded the 63 transitions plus the drain cone at frame 3648:

```python
ROUTE_OFF = 1000  # route vars far from constants 0/1 (the Stage-0 bug)
for b in range(63):
    p = 57 * (b + 1)
    vals = enc.eval_gates(track_anc, get_state, prims, ops, inp)
    boundary = {idx: vals[698 + int(srcA[idx])] for idx in TRACK}
# boundary now holds the TRACK bits of state_3648:
sig12 = enc.eval_gates(final_anc, get_state64, prims64, ops, inp)[next12_root]
solver = Cadical153(bootstrap_with=enc.clauses + [[sig12]])
```

So … with the regression checks passing (all-A/all-B exact, 13/13 routes exact), CaDiCaL returned a concrete route. That confirmed the offset fix and the abstraction simultaneously.

### Stage 4 — Verify concretely and read out
Feeding the found route into the full frame-by-frame simulator asserts the drain bit, captures exactly 32 valid bytes, and each byte assembles LSB-first from the eight output bits — the same readout the sheet's capture cells perform.

So … the compressed encoding agrees with the unabbreviated circuit. That confirmed the route end to end.

### Solver and verification
From the repository root, handout alongside:
```bash
python3 solve.py sheet.xlsx
```
`stdout` carries only the flag line; route, clause count, capture count and fingerprint go to `stderr`. Trimmed stderr from my rerun:
```text
SAT encoding built: 916710 clauses
valid captures: 32, drain frames: 35
flag len=69 sha256=76d37267996729d992bfe4c6ea153e7c94cf4db494eb00319e875f100cca6c91
```
Decoded length is 69 characters; the fingerprint matches the rerun, and the standalone simulator re-check gives drain asserted with 32/32 valid captures in the required format.

So … the solver reproduces the solve from the handout alone. That confirmed no hidden state from my exploratory files is needed.

## Why it worked
- Payload bits only move at block ends, so 3,684 frames collapse to 64 transitions (payload/freeze checkpoint).
- Framing bits stay constant/literal symbolically (130 nodes, 0/6016 mismatches), so they pin the transitions instead of being searched.
- XOR/single-flip models failed measurably (130/256 bits wrong), so a coordinated SAT search over all 64 route bits was necessary.
- The fixed-route regression caught the literal/constant collision (133 mismatches all-A vs 0 all-B) behind the false UNSAT.

## Flag
```flag
idk{791e4da650212d4b62bcf3e3775643945cfafb0338933f8edae8ba9e83c0034f}
```
