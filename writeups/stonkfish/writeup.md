# Stonkfish
**Category:** Crypto
**Points:** 400
**Author:** Qu1ck5h0t · writeup by Zir (PJSEC)
**Tools:** gcc, Python 3, python-chess, Firefox DevTools
**Original challenge description:** “Tuff mango phonk sigma edit 🔥🔥💀🪦” — https://qu1ck5h0t.xyz/stonkfish.html

## Challenge
The challenge is the website
https://qu1ck5h0t.xyz/stonkfish.html, which plays looping broadcast chess games,
shows the move list and opponent labels, and asks for a 32-hex-char seed.

| Page element | Observable contents |
|---|---|
| Broadcast | board, move list, `Opponent` / `Match` labels, LIVE |
| Controls | `32 hex char seed` box + FLAG GET; DOWNLOAD STONKFISH link |

![Stonkfish](assets/stonkfish_screenshot.png)
![Stonkfish broadcast](assets/stonkfish_screenshot2.png)

## What I tried
First I downloaded `stonkfish.c` from the page's DOWNLOAD STONKFISH link
(43,376 bytes, 1,341 lines) and grep'd it for a literal seed: the longest
hex runs are textbook SHA-256 constants, defaults are `Seed ... default 0`.
So the seed is not stored in the source — it is leaked by what it plays.

Pausing the broadcast was the next problem: debugger pause greys the page
out, and Offline changed nothing (the loop is driven by page timers). So
I captured the move list automatically instead of trying to freeze it.

Then I tried the obvious bit model — one continuous PRNG sequence
across all games. Solving the 1-bit equations gave a full-rank system,
but verification against the recorded moves failed:
`mismatches: 88 of 423`. Ruled out.

Maybe the capture had started mid-sequence, so I searched global
offsets 0..5000: `best stride1: []` (nothing under 20 mismatches).
Regular stride 2–6 (extra analysis `go` calls) was no better: best
mismatches `>=146`. Ruled out.

I also suspected my top-2 ordering: on 100 sampled positions MultiPV=256
disagreed with MultiPV=2 probing on 20 (`same=80 order_swap=3 different_set=17`),
but engine moves are 423/423 inside the MultiPV=2 top-2 and FEN vs move-history
agreed 100/100. So the site uses the MultiPV<=2 branch; ordering was not the bug.

## Solution
### Stage 1 — the engine leaks one PRNG bit per move
Reading the non-chess code at the top of the file gave the whole trick:

```c
static void reset_prng(EngineState *es) {
    u128_t h = hash_opponent(es->opponent);   // trunc128(SHA256(opponent))
    es->prng_state = gf2_mul(es->seed, h);    // GF(2^128), reduction 0x87
    es->prng_steps = 0;
}
static int prng_next_bit(u128_t *st) {
    int b1 = lfsr_step(st);
    int b2 = lfsr_step(st);
    return b1 & b2;
}
// in handle_go: bestmove = moves[prng_next_bit(&es->prng_state)].uci;
```

`handle_go` finds an exact top-2 (score desc, UCI asc), then plays
`top2[bit]`; a one-legal-move `go` consumes no bit. So each engine move
leaks one bit: `bit = 1` iff it played its 2nd-best move.

### Stage 2 — capture the loop without pausing or reloading
Reloading was a trap: a fresh page means a fresh first game, so the
reliable method was a console snippet that records the move list
whenever it changes, then downloads the log:

```js
window._cap=[];
window._grab=()=>{                 // element with most move numbers
  let best=null,bs=0;
  document.querySelectorAll('div,ol,ul,section,aside').forEach(e=>{
    const s=((e.innerText||'').match(/\d+\./g)||[]).length;
    if(s>bs){bs=s;best=e.innerText.trim();}
  });
  if(best && best!==window._cap[window._cap.length-1]) window._cap.push(best);
};
new MutationObserver(()=>{ if(!window._busy){window._busy=true;
  setTimeout(()=>{window._busy=false;window._grab();},250);}})
  .observe(document.body,{subtree:true,childList:true,characterData:true});
```

That produced 847 snapshots; splitting on move-list restarts reconstructs
exactly 20 complete games (834 plies) — a clean corpus, no hand-copying.

### Stage 3 — bits per game, and the opponent hiding in plain sight
For every position I recompiled the engine locally and asked for its
top-2 (`MultiPV=2`), then labelled the played move:

```python
top2 = query_top2(f"position startpos moves {' '.join(moves[:ply])}")
bit = 0 if played == top2[0] else 1        # played is top2[1]
```

The colour whose moves are 100% inside its own top-2 is Stonkfish:
White in 16 games, Black in 4 — the other side only hits top-2
about a third of the time. Total: 423 engine bits, 100 of them 1.

The snapshots also named the opponent every game (`Opponent` /
`David An-bussin`, `Match: Stonkfish vs David An-bussin`) — a *different*
name each game (Tigran Petros-npc, Hikarizz Gyattamura, …). Bit t=1 across
games is `ones 4/20`, so games share neither one reset state nor one
continuous sequence: they share the Seed, resetting per opponent.

### Stage 4 — linear equations in the Seed itself
Per game `state0 = gf2_mul(Seed, H(opponent))` with known H, and
the LFSR outputs are linear forms in `state0`, hence in the Seed:

```python
H = trunc128(sha256(opponent))
# every 1-bit: both output forms (mapped through *H into Seed bits) == 1
rows += [(seed_form_u, 1), (seed_form_v, 1)]
seed = gf2_solve(rows)
```

100 one-bits give 200 equations in 128 unknowns: rank 128/128, and the
solution reproduces all 423 observed bits, zeros included. Entering the
seed in FLAG GET returned the flag.

### Solver and verification
Command: `python3 solve.py stonkfish.c stonkfish-games.txt`
Stdout is only the seed (32 hex chars, 16 bytes):
`3a12dbd4531eb1e9fd0daed230a4cc94`
(SHA-256 of that ASCII string: `f6f73f0dd7d5ee1e5b4596e87c39eb48b8d0197ff7aa60d4d656881d642c7354`.)
Stderr carries the diagnostics, ending with:
`equations=200 rank=128/128 total_bits=423`
`verification: 423/423 bits match`
So the consolidated solver reruns the whole pipeline — compile,
capture parse, top-2 labelling, GF(2) solve — to the same seed.

## Why it worked
- Top-1/top-2 choice is a 1-bit oracle for a 128-bit LFSR state, and a
  captured broadcast supplies hundreds of samples for free.
- AND-ing pairs of LFSR bits blocks plain Berlekamp–Massey, but a 1
  still exposes *both* underlying bits as linear equations.
- The per-game opponent name is the twist: it changes `state0` per
  game while the Seed stays fixed, turning 20 short games into one
  full-rank system in the Seed.
- Capturing DOM text instead of pausing kept the sequence gap-free, so every later model failure was informative rather than a capture gap.

## Flag
![Stonkfish flag](assets/stonkfish_screenshot3.png)
```flag
idk{1_h0p3_y0u_3nj0y3d_my_f1n4l_f1shy_ch4l1}
```
