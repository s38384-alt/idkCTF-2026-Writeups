# notes — The fastest runner receives the crown (idktheCTF 2026, misc/forensics)

## Initial data
- Task text: "The fastest runner receives the crown / Did you know Run 3 was ported to
  HTML? My friends and I were racing to 100% the game when we mysteriously received the
  following numbers: [22, 25, 18, 16, 2302, 2001, 2302, 27, 2, 32, 24, 0, 1, 21, 23, 10,
  12, 4, 3, 2302, 2004, 13, 28]" + link https://player03.com/run/3/beta/
- Task page: 300 points, author `nulled`.
- No handout files — the task ships text + a URL only.
- Event flag format: `idk{...}`.
- Working dir: `/home/user/run3` (all artefacts of the solve). Task page screenshot for
  the repo asset was supplied by the user (506x510 PNG).

## Handout inventory (what is needed to reproduce, and where it is)
- none from the challenge itself (no files attached to the task).
- `https://player03.com/run/3/beta/index.html` — 1 240 B → saved as `run3/index.html`.
- `https://player03.com/run/3/beta/Run3.js` — 7 386 950 B → saved as `run3/Run3.js`
  (the obfuscated build: 15 672-string array + decoder).
- `https://player03.com/run/3/beta/text/content/**` → saved under `run3/json/` (9 JSON
  files, 6 of them `*Achieve*.json`, 81 achievement entries) and `run3/content/`
  (`BuildNumber.txt` = 26461, `Affliction.txt`, `TellAFriend.txt`, `ExploreLevels.txt`,
  `InfiniteLevels.txt`).
- `https://player03.com/run/3/beta/img/achievement/*.png` → 28 icons in `run3/img/`.

## Timeline / commands (re-runnable, cwd = /home/user)
1. `curl -s https://player03.com/run/3/beta/ -o run3/index.html` — 1 240 B, loads only
   `./Run3.js`. (fetch_page on the same URL returned HTTP 500; plain curl works.)
2. `curl -s https://player03.com/run/3/beta/Run3.js -o run3/Run3.js` — 7 386 950 B,
   javascript-obfuscator layout: string array `a0_0xebf0` (15 672 entries) + decoder
   `a0_0x3910`, base `0xfd`.
3. Wiki `https://run.miraheze.org/wiki/Category:Achievement` — achievement list with the
   game's IDs; used as a cross-check only, the build was the real source (step 5).
4. Dumped the string array to `run3/strings_decoded.txt` (15 672 strings), then resolved
   all 8 085 decoder aliases and inlined 134 720 decoder call sites into
   `run3/Run3.deob3.js` (6.5 MB).
5. Achievement names: `text/content/*/*Achieve*.json` for level achievements;
   `Achievements.init()` in `Run3.js` for the 13 hard-coded universal ones (ids 0-10,
   22, 23) — sliced to `run3/achievements_init.js`, e.g. `new Achievement(0x16, "I Would
   Bounce 500 More", ...)` (0x16 = 22).
6. `python3 run3/verify_solve.py` — rebuilds the ID→name table from `run3/json/` +
   `run3/achievements_init.js` and prints the decoded message + hashes.
7. `python3 solve/fastest-runner-receives-the-crown/solve.py --verify-data run3 <numbers>` —
   the delivered solver, same result.

## Decisive outputs kept
- `achievements known: 94`
- `message : IDKREVERSINGBSFUCATEDJS`, `length: 23`
- flag `idk{REVERSING_BSFUCATED_JS}` — 27 chars,
  sha256 `4f6407340ac9639bb9355bb98b863eb726cad405a17f908d07080982d205f4e0`
- `node run3/find_unused.js` → `distinct numeric call args 15702`, `unused count 0`
- `2302` appears 3× in the handout (positions 5, 7, 20) → the same letter 3× in the
  message (E at 5, 7, 20), and the message has no `O` at all — hence "BS-fucated".

## Dead ends (each ruled out by one check)
- Flag literal hidden in Run3.js: all 15 672 strings decoded, all 134 720 call sites
  inlined, `unused count 0`, and `grep -i 'idk|flag|ctf'` returns only library text
  (`_parseFlags`, `Unsupported flags`, `projectF`).
- Stego in the achievement art (28 icons incl. `Crown.png`): chunk walk gives only
  `IHDR/pHYs/tIME/iTXt("Created with GIMP")/bKGD/IDAT/IEND`, `trail 0` bytes after `IEND`,
  LSB-of-R sweep yields no ASCII.
- Tampered content data: all `*Achieve*.json` end with `}]`, 0 lines with trailing
  whitespace, `text/ExploreLevels.txt` / `text/InfiniteLevels.txt` contain no non-ASCII
  or payload-looking bytes.
- Other letter rules on the same 23 achievements: 2nd letter
  `WoeililalsaaoaanoJhlaut`, last letter `esegaeapy?smetseestalhd`, description initials
  `SASCIAIBCBFDCSLRARCIODD`.
- Numbers as string-array indices (`run3/try_idx.js`): decoder output at those offsets is
  engine junk (`getSquared`, `errorText`, `8e167d93…`), so they are not string offsets.
- Reversing the handout order → `SJDETACUFSBGNISREVERKDI`; ROT13/Atbash/all-Caesar over
  the message and over all decoded strings → nothing.
- Payout/ID arithmetic (`/25`, `%26`, digit sums, reversed digits) → non-English noise.
