# M1cro$oft — notes

## Initial data
- Handout: `sheet.xlsx` (184,852 bytes), one worksheet `Terminal`.
- Sheet XML: 19,437 cells in 15,670 rows; 15,739 formula cells; no macros.
- Challenge text: the hardware simulator licence has expired, but the spreadsheet still holds a trace of the transmission; recover it.
- Flag format: 64 lowercase hex characters inside the wrapper.

## First observations
- I unzipped the workbook and read `xl/worksheets/sheet1.xml` directly instead of fighting recalculation.
- Column J holds the symbol stream: 3,682 entries, values mostly 4/7 with 5/6/0 mixed in.
- The clock advances one frame per 57 ticks; the run is 64 blocks of 57 frames plus a short drain tail (frames recorded 0..3683).
- Formula rows split cleanly:
  - rows 23–28: six primary inputs (clock pulse, three symbol bits from J, route bit from B15/B28),
  - rows 721–1412: 692 state latches,
  - rows 1413–15678: `--NOT(AND(...))`, `--NOT(OR(...))`, `--NOT(...)` gates.
- Each latch row names its source gate in the `>=83` branch, which gives a direct next-state function.
- Packet framing check: each block's positions 1–56 form 7 MSB-first bytes; byte 5 is the block index and byte 6 is a CRC-8 (poly `0x07`, init `0x00`, no reflection) over bytes 0–5. This matched 64/64 blocks in both streams (`crcsearch.log` top hit has 64 matches). That confirmed the framing before I searched for any route.

## Key commands used during exploration
Run from the exploration folder (`ctf/`) unless noted:
- `python3 simulate.py lanes` — constant route-bit lanes 0/1.
- `python3 packets.py` / `python3 crcsearch.py` — packet layout and CRC identification.
- `python3 affine_readout.py` — XOR-superposition test.
- `python3 bddsim.py` — full symbolic BDD attempt.
- `python3 framesim.py` — symbolic pass restricted to framing bits.
- `python3 validate_abstraction.py` — block-end abstraction check against concrete runs.
- `python3 sat_test.py`, then `python3 sat_test2.py` — fixed-route encoder regression.
- `python3 sat_real.py` — assert drain-next at frame 3648 and solve.
- `python3 verify_route.py` — concrete full-sim verification of the found route.
- Final clean rerun from the workspace root: `python3 solve.py sheet.xlsx` (`solve.py` is self-contained; flag on stdout, logs on stderr).

## Timeline / what I tried
1. **Parse to a simulator.** I classified B23–B28 as primaries, B721–B1412 as state, B1413+ as gates, and collected latch sources from the `>=83` branches. A Numba replay reproduced the sheet's idle behaviour.
2. **Constant lanes.** Forcing the route bit to constant 0, then constant 1, gave FRAME OK but no captures:
   ```text
   capture valid count 0
   capture valid count 0
   ```
   So the route bit has to be chosen per block.
3. **Route entry point.** Cone analysis: B28 directly affects only next-state bits 56, 71, 77, 78, 79, and enters the payload chains only on symbols 5/6, advancing one chain step per frame. Output bits depend on 256 payload bits; those change only at block-end frames in blocks 0–47 and are frozen afterwards.
4. **XOR superposition dead end.** I predicted random routes by XORing single-block flip effects. It failed badly:
   ```text
   route0 ones=30 mismatches=130
   ```
   Random-route mismatches ranged 119–142 of 256 payload bits (`affine_readout.log`). So block effects interact nonlinearly.
5. **Full BDD dead end.** Carrying every state bit symbolically over the 64 route variables exploded:
   ```text
   frame 1000 nodes 2227270
   ```
   Payload bits are effectively hash-like in the route.
6. **Frame-only symbolic pass.** Restricting BDDs to framing bits (counters, symbol chain, checksums, bits 590–592) stayed tiny and every framing bit at a block end was constant or a single route literal:
   ```text
   done 6s nodes 130
   validate framebits lane0: 0/6016 mismatches
   validate framebits lane1: 0/6016 mismatches
   ```
7. **Drain condition.** The drain latch (bit 12) sets only when a counter-finished condition, a block-end pulse, and two cleared sticky bits coincide at the final block end (frame 3648). Single flips and random routes never achieved this, consistent with steps 2 and 4.
8. **Block-end abstraction.** Payload/track bits only change at block-end evaluations, so the run collapses to 64 transitions pinned by framing literals plus a concrete lane-0 baseline. Validation against full concrete simulations on 13 routes (all-A, all-B, seven single-block routes, four random routes) gave `mismatches=0` for every route.
9. **First SAT encoding was wrong.** The first encoding returned UNSAT. Fixed-route regression localized it:
   ```text
   allA encoding fix-route SAT: True
    boundary62 mismatches vs concrete@3592: 133 [...]
   allB encoding fix-route SAT: True
    boundary62 mismatches vs concrete@3592: 0 []
   ```
   Cause: a positive route literal for block 0 reused SAT variable 1, colliding with the constant `1` in my signal representation. Fix: offset route variables to 1000+block. After the fix both lanes matched exactly:
   ```text
   boundary62 mismatches vs concrete@3592: 0 []
   boundary62 mismatches vs concrete@3592: 0 []
   ```
10. **Solve and verify.** With the fixed encoding, asserting the drain-next signal at frame 3648 gave SAT:
    ```text
    SAT: True
    ROUTE: AAAAAAABABAAAAABBBABAABBBBBBBBBBABBABABBBBABBAABAAABBAABBBABABBB
    ```
    Concrete full-sim verification of that route:
    ```text
    idx3 valid count: 32
    ```
    i.e. drain asserted and exactly 32 valid bytes captured, assembled LSB-first from output bits 4–11.
11. **Clean solver rerun.** The self-contained `solve.py` at the workspace root (stdlib + NumPy/Numba/python-sat) parses only the handout argument and reproduces the same route and 32 captures; stdout is a single flag-formatted line, length 69, SHA-256 `76d37267996729d992bfe4c6ea153e7c94cf4db494eb00319e875f100cca6c91`.

## Dead ends kept for reference
- Constant lane 0/1 only: never asserts drain (`capture valid count 0` in both lanes).
- XOR/single-block superposition: 119–142 of 256 payload bits wrong on random routes.
- Full 64-variable BDD simulation: 2,227,270 nodes by frame 1000.
- First SAT encoding: false UNSAT caused by route-variable/constant collision (all-A boundary mismatches = 133, all-B = 0); fixed by offsetting route variables above 1000.
- Random route sampling / single-bit flips at the drain frame: never set the drain gates; the route has to be coordinated across blocks.

## Checkpoints
- Parsing/framing confirmed by the CRC-8 match (64/64 blocks) and by reproducing idle FRAME OK behaviour.
- Abstraction confirmed by 13/13 concrete-route comparisons with zero mismatches.
- Encoder confirmed by fixed-route regression (all-A and all-B both 0 boundary mismatches after the offset fix).
- Solution confirmed by concrete simulation: drain asserted, 32/32 valid captures.
