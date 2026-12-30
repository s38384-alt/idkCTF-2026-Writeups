# Square_and_Fair

**Category:** crypto
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** python3, gcc, curl (Project Gutenberg quadgram corpus)
**Original challenge description:** "Who doesn't like squares? The bigger, the better!"

![challenge page](assets/square_and_fair_screenshot.png)

## Challenge

A single handout, no key, "find the flag":

| file | size | observable contents |
|---|---|---|
| `ciphertext.txt` | 612 B | ASCII text; 3 paragraphs; word spacing and punctuation preserved; lowercase letters mixed with digits 0–9; trailing `ebp{...}` token |

The text reads like filler ("...invented by ... in 1854...") with the last
line pointing at the flag token. The interesting surface structure: the
alphabet is exactly **a–z plus 0–9 = 36 symbols**, and word boundaries and
punctuation survived whatever encrypted this.

## What I tried

**Monoalphabetic substitution — ruled out immediately.** With spacing
preserved there are three *different* one-letter "words" (`s`, `m`, `x`); a
simple substitution of English can only ever produce `a`/`I`. So whatever
this is, it is polygraphic or polyalphabetic.

**Structure check that pinned the scheme.** 36 symbols = 6×6, and the title
is a pun ("Square **and Fair**"). For Playfair, the ciphertext can never
contain a doubled symbol inside one digraph under the true pairing. The alnum
stream is 504 chars → 252 digraphs at even/odd offsets of the stream:

- pairing `(2k, 2k+1)`: **0** doubled digraphs
- offset pairing `(2k−1, 2k)`: 6 doubled digraphs

That is decisive: 6×6 Playfair, digraph pairs aligned even/odd across the
whole stream, with spaces/punctuation sitting at plaintext positions (which
is exactly why those one-letter "words" exist — they are halves of digraphs
that straddle a space). *So the cipher was identified from structure alone,
before decrypting a single character.*

**Keyword squares — ruled out.** Filled 6×6 squares from plausible keywords
(`playfair`, `wheatstone`, `squareandfair`, `fairplay`, ... , digits first and
last) and checked them against the crib-derived digraph constraints:

```
best keyword square: 4 squareandfair of 47
```

No keyword square. *The key was not a dictionary word — the square had to be
recovered from the data.*

**Two wrong cribs — caught by the data.** I first guessed `umc` = "was" and
`1rx'h` = "don't" while planting word-length-aligned cribs. The constraint
bookkeeping immediately objected:

```
CONFLICTS: [(('i','r'),('l','n'),('s','e')), (('f','a'),('m','x'),('t','e')), ...]
```

Two different ciphertext digraphs cannot encode the same plaintext digraph,
so one of the colliding plants was wrong. Corrected both to "and" and
"you'd" — every conflict vanished. *That confirmed the crib set was internally
consistent (42 hard digraph constraints).*

## Solution

### Stage 1 — cipher identification

The whole identification is three lines of bookkeeping:

```python
S = ''.join(c for c in open('ciphertext.txt').read() if c.isalnum())
# Playfair output property: no digraph contains the same symbol twice
doubles = [k for k in range(len(S)//2) if S[2*k] == S[2*k+1]]
assert not doubles          # holds only for the (2k, 2k+1) pairing
```

36-symbol alphabet (→ 6×6 square, "the bigger, the better"), even stream
length, zero doubles — Playfair, and the even/odd alignment is global across
paragraph boundaries. Checkpoint: *scheme, square size and pairing all fixed
by structure.*

### Stage 2 — crib planting and cross-validation

Because spacing survived, ciphertext word shapes match plaintext word shapes.
Classic Playfair filler text gives long anchors:

| ciphertext | plaintext |
|---|---|
| `vgf lwi0rsxe bxlcne` | `the playfair cipher` |
| `uh2fmlog cz bjuekri vjmikq1gmf ue 2765` | `invented by charles wheatstone in 1854` |
| `lcn levdfe fmbe0kkq wxseq re djumsglfer` | `the cipher encrypts pairs of characters` |
| `tps3mxse` (×2) | `playfair` |

The plants cross-validate independently: `(t,h)→(v,g)` appears from both
"the…" and "this…", `(t,s)→(k,q)` from both "wheatstone" and "encrypts". Each
plant also pins the parity of its start position, which re-checks the Stage 1
alignment. Checkpoint: *42 mutually consistent digraph constraints, and the
text is recognizably the standard Playfair description.*

### Stage 3 — annealing the square

The 42 constraints alone under-determine the square, so I scored candidate
squares with English quadgrams (built from four Gutenberg novels) plus a hard
bonus for satisfied crib constraints, and annealed over cell swaps:

```python
score = 1000*n_constraints_satisfied + quadgram_log10_score(decrypted_stream)
move:  swap two random cells; accept by simulated annealing, T: 700 -> 0.3
```

The schedule mattered more than anything else: a cool run plateaued at
`cribs=32/42`, a greedy run at `cribs=37/42`, and only a properly hot
schedule walked out of the valley:

```
restart 20: score=35385.2 cribs=39/42
```

At 39/42 the entire message body was readable — every paragraph decrypted to
clean English ("...it takes its name from lord playfair, who promoted its
use... playfair and i love squares, but i bet you'd like this lowercase flag
more than anything else: ..."). Checkpoint: *the whole body text was now
known plaintext; only the flag token was still encrypted.*

### Stage 4 — exact square by pure logic

Planting the body yields **124 unique digraph constraints**. The key insight:
Playfair's rules make every constraint a statement about *rows and columns*:

- rectangle case: `row(p1)=row(c1)`, `col(p1)=col(c2)`, `row(p2)=row(c2)`, `col(p2)=col(c1)`
- same-row case: all four symbols share one row, plus column successors `col(c)=col(p)+1`
- same-column case: symmetric with rows/columns swapped

So I ran union-find over the 72 `(axis, symbol)` atoms, branching over the 3
possible cases per constraint, with (rowGroup, colGroup) cell injectivity as
the prune:

```python
if case == RECT:                      # rectangle
    uf.union(('r',a),('r',c)); uf.union(('r',b),('r',d))
    uf.union(('c',a),('c',d)); uf.union(('c',b),('c',c))
elif case == ROW:                     # same row: one row group + col offsets
    uf.union(('r',a),('r',b)); ...
    offs += [('c',a,c), ('c',b,d)]    # col(c) == col(a)+1 (mod 6)
```

The result partitions all 36 symbols into 6 row groups and 6 column groups;
a small completion step merges leftover fragments into size-6 bins, the
collected successor offsets order the groups, and the assembled square is
verified against all 124 constraints. The search finds the unique solution
essentially instantly:

```
[*] square recovered, all 124 constraints satisfied (0.0s):
    s i x q u a
    r e f o n m
    b c d g h j
    k l p t v w
    y z 0 1 2 3
    4 5 6 7 8 9
[*] verified: re-encrypting the plaintext reproduces the ciphertext
```

A neat post-script: rotating **every row** of a Playfair square by the same
amount (or every column) produces the *identical encryption function*, so the
square is only ever recoverable up to those 36 symmetric variants — which is
why my earlier "clean keyword" reconstruction failed with `violations=16`
(it mixed rows from different rotations). The canonical variant above is the
one with digits `0–9` in order. Checkpoint: *all 124 constraints satisfied
and re-encryption reproduces the handout byte-for-byte.*

### Solver and verification

Final consolidated solver: `python3 solve.py ciphertext.txt` (repo root,
handout path as the only argument). **stdout** carries only the flag;
**stderr** carries the stage log, the recovered square, the plaintext and the
verification result. The script re-derives everything from the handout (the
body text from Stage 3 is embedded as the known-plaintext table), is fully
deterministic, and runs in ~0.06 s.

```
$ python3 solve.py ciphertext.txt >flag.out 2>solve.log
flag: 64 chars, sha256 80bbc8baddc79df956c6b99012ec9ac673741cef4ce72ac4a9f7599cff9d4ff5
plaintext stream: 504 chars; handout sha256 14d17cda2ab773d8885acef3a30a2909f7dda9aa13526acd77672b549cdca295
```

## Why it worked

- The doubled-digraph test turned "some square cipher" into *6×6 Playfair
  with a known pairing* — pure structure, zero guessing.
- Preserved spacing turned the filler text into a crib machine: word shapes
  gave anchors, and shared digraphs between independent anchors (the→this,
  wheatstone→encrypts) caught both bad guesses before they could poison the
  search.
- Annealing only had to bridge 39/42 → readable body; after that the problem
  stopped being statistical at all.
- 124 constraints are row/column *equalities*, so the square fell out of
  union-find + a 6-element ordering search — exact, deterministic, and unique
  up to the row/column rotation symmetry.

## Flag

```flag
idk{p14yf41r_mu5tv3_rea1ly_l0v3d_squ4r35_0c5620c8c785ad46a5b7f5}
```
