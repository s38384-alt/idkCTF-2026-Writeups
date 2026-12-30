# Stonkfish — session notes

## Challenge / initial data (website, no handout file)
- Challenge is the website https://qu1ck5h0t.xyz/stonkfish.html — there is
  no handout file. The page shows looping broadcast games, the move list,
  opponent/match labels, a `32 hex char seed` box with FLAG GET, and a
  DOWNLOAD STONKFISH link.
- Downloaded `stonkfish.c` via that link: 43,376 bytes, 1,341 lines, SHA-256
  `16e9848365e94794ddb6fe8f8bdf8b1eb8471f3afcef84d8ef01befae34dddab`.
- C11 UCI chess engine (“Stonkfish”, author string `StonkfishCTF`).
  Compiles with `gcc -O2 -std=c11 -Wall -Wextra`.
- UCI options advertised: `Seed` (string, default `0`),
  `Opponent` (string, default `Opponent`), `MultiPV` (spin, default 1).
- Goal from the site: enter a 32-hex-char seed in the broadcast page's
  FLAG GET box to obtain the flag.

## First checks
- Literal seed search: `grep -Eo '[0-9a-fA-F]{32}' stonkfish.c` → no output.
  Longest hex literals are the standard SHA-256 K/H constants and
  SplitMix64 constants; Zobrist seed is the dummy `0x123456789abcdef0`.
- No comments, non-ASCII bytes, or whitespace steganography found.
- Piece-square tables match a public tutorial; piece values match CPW.
  → Seed is not written in the source; it must be leaked by behaviour.

## Engine behaviour (the leak)
- `reset_prng`: `state0 = gf2_mul(seed, trunc128(SHA256(opponent)))`
  in GF(2^128) mod `x^128+x^7+x^2+x+1` (reduction `0x87`).
- `prng_next_bit`: two LFSR steps, returns `b1 & b2`.
- `handle_go`: computes an exact top-2 (score desc, UCI asc), then
  `bestmove = top2[prng_next_bit(...)]`. Exactly-1-legal-move positions
  print a forced move and consume no bit.
- `ucinewgame` and `setoption Seed|Opponent` both reset the PRNG.
- Python replica of gf2_mul+LFSR+AND reproduced local engine bit
  sequences exactly (multiple seeds/opponents).

## Dead ends (decisive outputs)
- One continuous bit sequence across games:
  `mismatches: 88 of 423` after solving the 1-bit linear system. Ruled out.
- Unknown global offset (capture started mid-sequence):
  offset search 0..5000, stride 1 → `best stride1: []`
  (no candidate under 20 mismatches). Ruled out.
- Regular extra `go` calls (stride 2..6 in observed bits):
  best mismatches `>=146`. Ruled out.
- Top-2 ordering variants, 100 sampled positions:
  `MultiPV2-moves vs MultiPV256-moves: same=80 order_swap=3 different_set=17`
  but engine moves are 423/423 inside the MultiPV=2 top-2, and
  `MultiPV2-moves vs MultiPV2-fen: same=100 ...`.
  → Site uses the MultiPV<=2 (probing) branch; position format irrelevant.
- Same reset state every game: per-game bit at t=1 is `ones 4/20`,
  neither 0/20 nor 20/20. Ruled out — state must differ per game.
- Pausing the site: Firefox debugger pause greys out the page;
  Offline mode did not stop the loop (moves are generated client-side,
  timers in the page). → Capture instead of pausing.

## Capture (no pause, no reload)
- Firefox DevTools Console `MutationObserver` snippet: repeatedly find
  the element whose text contains the most move numbers, store its
  `innerText` whenever it changes, download all snapshots as text.
- Result: `stonkfish-games.txt`, 275 KB, 847 snapshots.
- Parsing UCI tokens from snapshots and segmenting on move-list
  shrink/divergence reconstructs exactly 20 complete games
  (834 plies; already-game-over final positions, mostly 1-0).

## Per-game identification
- Engine colour per game by “100% of moves in recomputed top-2”:
  White in 16 games, Black in games 4, 8, 9, 18. Opponent side is
  only ~25–35% in top-2, so colour is unambiguous.
- Snapshot page text per game contains an `Opponent` label and a
  `Match` label; all snapshots in a game agree on one opponent name.
  20 distinct opponents, e.g. David An-bussin, Andrey Esi-poggers,
  Tigran Petros-npc, Hikarizz Gyattamura.
- Total engine bits: 423, ones: 100.

## Solve
- Per game: `state0_i = gf2_mul(Seed, H(opponent_i))`, bits restart at t=0.
- Bit=1 ⇒ both LFSR output forms (in Seed bits, via GF multiplication
  by the known H_i) equal 1: 200 linear equations, rank 128/128.
- Solution verifies against all 423 observed bits (including zeros).
- Consolidated `solve.py` rerun from the downloaded `stonkfish.c` + capture file:
  stdout is the recovered 32-hex seed; stderr ends with
  `verification: 423/423 bits match`.

## Checkpoints summary
- So the seed is behaviour-leaked, not stored in the source.
- So a single continuous sequence is ruled out; per-game opponent
  reset is the model that verifies 423/423.
