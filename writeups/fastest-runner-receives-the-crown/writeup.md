# The fastest runner receives the crown

**Category:** misc/forensics
**Points:** 300
**Author:** nulled · writeup by Zir (PJSEC)
**Tools:** curl, python3 (`json`, `re`, `hashlib`), node, grep
**Original challenge description:** "The fastest runner receives the crown — Did you know Run 3 was ported to HTML? My friends and I were racing to 100% the game when we mysteriously received the following numbers: `[22, 25, 18, 16, 2302, 2001, 2302, 27, 2, 32, 24, 0, 1, 21, 23, 10, 12, 4, 3, 2302, 2004, 13, 28]`"

## Challenge

The task ships no files: only a list of 23 integers and a link. Everything has to come
from the build that link serves (an HTML5 port of the browser game Run 3) and from the
event's own flag format.

| Handout | Size | Observable contents |
|---|---|---|
| — (none) | — | task text only: 23 integers, nothing else |
| `https://player03.com/run/3/beta/` | index 1 240 B → `Run3.js` 7 386 950 B | HTML5 game build: one obfuscated JS bundle plus JSON/PNG assets fetched at runtime |

![task page](assets/fastest_runner_receives_the_crown_screenshot.png)

## What I tried

My first check was the shape of the numbers, not the numbers themselves: all 23 values are
either small integers (`0…32`) or in a `2000`-series, and `2302` repeats three times
(positions 5, 7 and 20). Repetition plus a small range means these are *symbols in a small
alphabet* — 23 symbols that have to spell a 23-character message. Run 3 numbers its
achievements exactly that way (`0…49` for level achievements, `2000+` for the infinite
mode ones), and the title points at the achievements screen, so I went with "these are
achievement IDs" and started collecting names: wiki first, build second.

The hypothesis I wasted the most time on was "the flag is simply hidden inside the
obfuscated bundle, the numbers are decoration". Dumped the 15 672-entry string array,
resolved all 8 085 decoder aliases, inlined 134 720 decoder call sites into a 6.5 MB
readable file and looked for an orphan:

```
$ node run3/find_unused.js
distinct numeric call args 15702
unused count 0
```

Every string is referenced by real code, and `grep -i 'idk|flag|ctf'` over the decoded
set only returns library text (`_parseFlags`, `Unsupported flags`). No depth layer there.

Second dead end: stego in the achievement icons, since a crown is the one image the title
practically hands you. All 28 icons are clean — chunk walk gives only
`IHDR/pHYs/tIME/iTXt("Created with GIMP")/bKGD/IDAT/IEND` and `trail 0` bytes after `IEND`;
an LSB-of-R sweep gives no ASCII.

Third: alternative letter rules on the same 23 achievements, in case the first letter was
a coincidence — 2nd letter gives `WoeililalsaaoaanoJhlaut`, last letter gives
`esegaeapy?smetseestalhd`, description initials give `SASCIAIBCBFDCSLRARCIODD`. All noise.

## Solution

### Stage 1 — resolve the IDs to achievement names, from the build

The wiki had the list, but a wiki is not evidence, so I rebuilt the table from the game
itself. Level achievements come from the shipped JSON; ids `0–10, 22, 23` are in **no**
JSON at all — they are universal achievements created in code at `Achievements.init()`.

```python
table = {}
for f in glob("run3/json/*Achieve*.json"):          # shipped with the HTML5 build
    for e in json.load(open(f)):
        table[e["id"]] = e["name"]
init = open("run3/achievements_init.js").read()      # 13 universal achievements
for m in re.finditer(r'new _0x40cbe2\((0x[0-9a-f]+)\s*,\s*[\'"]([^\'"]+)', init):
    table[int(m.group(1), 16)] = m.group(2).replace("\\x20", " ")
```

So the build carries 94 achievements, all 23 handout values resolve, and `22` / `23`
(`I Would Bounce 500 More`, `Falling to Pieces`) exist only on the code side — which is
also why reading `Achievements.init()` was worth the deobfuscation.

### Stage 2 — first letters, in handout order, spell the message

```python
nums = [22,25,18,16,2302,2001,2302,27,2,32,24,0,1,21,23,10,12,4,3,2302,2004,13,28]
msg  = "".join(table[n][0] for n in nums)
# I Would Bounce 500 More -> I, Dodge the Squares -> D, Keep It Simple -> K, ...
```

```
5. 2302  Electrophobia        E
7. 2302  Electrophobia        E
20. 2302  Electrophobia       E
[*] message  : IDKREVERSINGBSFUCATEDJS  (len 23)
```

That confirmed the mechanism: 23 initials, one per number, no padding and no leftovers —
and the repeated id landed on the same repeated letter, so the ordering is the handout's.

### Stage 3 — the wrapper comes from the flag format

The decoded text starts with `IDK`, which is the event's flag prefix, so the first three
achievements were chosen to encode the wrapper and the rest is the body:
`REVERSING BSFUCATED JS`. The odd spelling is not a typo to "fix": no Run 3 achievement
begins with **O**, so "obfuscated" simply cannot be spelled in initials, and the author
took **BS** (bullshit) + (o)**fuscated** instead. Split the body into those three words
and join with underscores inside the format.

That confirmed the last stage: the message *is* the flag body, only the wrapper is implicit.

### Solver and verification

From the repo root:

```bash
python3 solve/fastest-runner-receives-the-crown/solve.py --verify-data run3 \
  22 25 18 16 2302 2001 2302 27 2 32 24 0 1 21 23 10 12 4 3 2302 2004 13 28
```

Argument order: optional `--verify-data <dir>` (folder holding `json/` and
`achievements_init.js`) re-derives the whole ID→name table from the shipped game files and
diffs it against the table embedded in the solver; then the handout integers in handout
order. `stdout` carries the flag and nothing else; `stderr` carries the per-ID mapping, the
message, the body split, the length and the sha256. Re-run output, decisive lines only:

```
stderr: [verify] achievements in build : 94
stderr: [verify] table mismatches       : 0 []
stderr: [*] message  : IDKREVERSINGBSFUCATEDJS  (len 23)
stderr: [*] body     : REVERSINGBSFUCATEDJS -> REVERSING_BSFUCATED_JS
stderr: [*] flag len : 27
```

Decoded body length 20, flag length 27, sha256
`4f6407340ac9639bb9355bb98b863eb726cad405a17f908d07080982d205f4e0`.

## Why it worked

- **Read the shape before the text.** Small range + one value repeating three times =
  23 symbols, one message character each; that guess alone fixes the whole solve.
- **Verified the mapping in the build, not the wiki.** Ids `0–10, 22, 23` live only in
  `Achievements.init()`, so the deobfuscation paid for itself by making the table provable.
- **The initialism trap.** `BSFUCATED` invites a "correction"; the real constraint is that
  no achievement name starts with `O`, so the misspelling is forced, not sloppy.
- **The format is part of the cipher.** Without the `idk{…}` wrapper the message is just a
  hint; with it, `IDK` is consumed as the wrapper and the rest is the body.

## Flag

```flag
idk{REVERSING_BSFUCATED_JS}
```
