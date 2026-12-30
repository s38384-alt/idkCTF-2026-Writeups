# I solved my own chall — notes

Event: idktheCTF 2026 · Category: OSINT · Points: 400 · Author: Qu1ck5h0t
Prompt: "I made this really cool crypto chall that I solved but now I can't find it anywhere lololol"
Handout files: none.

## Initial data and what I noticed

- The challenge page only gives the title, author and hint. The author's handle led me to
  `https://github.com/Qu1ck5h0t/qu1ck5h0t.github.io` (site `qu1ck5h0t.xyz`), where `ctf/writeups/`
  held a writeup named exactly "I solved my own chall".
- Commit history showed `22c40b00e35fa19f81841841b63329c413a5df0e` ("fahhh", added
  `ctf/writeups/writeup.html`) and `0b501fc4058c488d94194a8feee4a5a7ed3018ea` ("new writeup fah",
  deleted the same file) on Dec 25, 2026. So the writeup had been removed from HEAD but was still
  in git history.
- `curl -sL https://raw.githubusercontent.com/Qu1ck5h0t/qu1ck5h0t.github.io/22c40b00e35fa19f81841841b63329c413a5df0e/ctf/writeups/writeup.html`
  gave 124 KB of HTML with three embedded base64 PNGs. I decoded them to:
  - `img_0.png` (1462x280): green monospace `n` and `c`.
  - `img_1.png` (991x191): `n = p * q`, `e = 65537`, redacted `flag`, `c = pow(int.from_bytes(flag, "big"), e, n)`.
  - `img_2.png` (1243x148): `q =` with a long visible prefix and a black redaction bar, then `n = p * q`, `e = 65537`.
- No HTML comments and no trailing bytes after PNG `IEND`, so nothing else was hidden in the files.

## Transcribed values

```
e = 65537
n (617 digits, 2048 bits) =
19227448310351052866524347849322313422589672156606532844304680013866033356014295898220480922903950738204548131228112042922804431221474488293480662853744426837550943762234809190381984463044177998388501359982737260338803377622252219110567444693295363607121167457243311316490167311536127966570186283993199423927267452147900819519625450489704324145630335585908119719654114932788725649501263987843834835058913842209004135218856269870754803125240684321487873842134951495916236254693904103833233563944076023891980670636745573926956217804574117541082373703794235142941132061416907019929199175596602943541317267724700407543017
c (616 digits, 2047 bits) =
9715292829550471403858518215031479266883421575609459181984987831684490868390948100351075118217353688695389319034913191457781790411716613846832245144875099072037713230772146767994710624014131234992036689645125165104273443722402956305924784900882777744698414838848007867102037985453100903643358070528051108280826269838125327929332205136302026290000920484780735352253944823401227299829631523710229407029304629230258229292834747713371370006560395371577578153852928841406429895893326420508021059792146446599302641982257392862933398536950446574971020675746033639799048381443550738627792690117454019988703277812021693742661
q_l1 (123 digits, first visible row of q) =
147078326583991532198775131058785053638265324596883057095987983996196480451787224687794615447774454026721235459415692072779
q_l2 (44 digits, second visible row of q) =
53013120611245779305257463224507917648121089
```

`q_hi = q_l1 + q_l2` is 167 digits; with `q` 309 digits (1024-bit) and `p` 1024-bit, 142 low
decimal digits of `q` are hidden. Set `X = 10**142`, `q_bar = int(q_hi) * X`, so `q = q_bar + x0`
with `0 < x0 < X`.

## Observations and sizing

- `q_bar**2 / n = 1.125060`, i.e. `q_bar` is just above `sqrt(n)`.
- `X = 10**142 ~ 2**471.7`, while `n**(1/4) ~ 2**511.8`: more than a quarter of the bits of `q`
  are known, so Coppersmith's small-root method applies to `f(x) = q_bar + x` modulo the unknown
  divisor `q` of `n`.
- With `m = 6, t = 6` (13 rows, degree at most 12), the rows are
  `n**(m-i) * f(x)**i` for `i = 0..m` and `x**j * f(x)**m` for `j = 1..t`, column `k` scaled by
  `X**k`. Every row vanishes at `x0` mod `q**m`. Bareiss on this 13x13 matrix gave a determinant
  of 79786 bits (`det**(1/13) ~ 2**6137.4`), and `q**6 / sqrt(13) ~ 2**6142.2`, so a
  Howgrave-Graham short vector exists with roughly 30 bits of room.

## Timeline, commands and dead ends

1. First checks on `n`: `n % 3 = 1`, `n % 9 = 4`, `n % 11 = 1`, no prime factor below 31, so
   trial division was not the route. `img_1.png` pinned down textbook RSA with `e = 65537`.

2. `img_0.png` digit check: a template built from its own glyphs matched all 1233 digit positions
   exactly (`pitch = 12.000000`, `x0 = 7.000000`, `max_resid = 0.0000`, 0 outliers). So the `n`
   and `c` transcription was solid; any solve failure would come from `img_2.png` or the lattice.

3. Constant-pitch template matching on `img_2.png` (1x and 4x bicubic, subpixel alignment,
   shift-tolerant variants) gave `39–47 mismatches` on L1. Ruled out a constant-pitch OCR read;
   I switched to 3x nearest-neighbour crops and 15-character ASCII glyph dumps, which let me read
   every digit by eye.

4. LLL backend: `sympy.polys.matrices.DomainMatrix.lll()` on the 13x13 lattice died with
   `OverflowError` in `sympy/external/pythonmpq.py:120`. A pure-integer Cohen 2.6.7 LLL did not
   finish within 120s at `m = 5, t = 5` or `m = 6, t = 6` because the exact determinants run past
   110,000 bits. A floating-point LLL (fplll, 3000-bit precision) reduced the same matrix in 0.05s
   with shortest norms around `2**6138`. That confirmed the lattice itself was tractable.

5. The real trap was my first L1 transcription: I wrote `4477774454` (four `7`s) where the PNG
   shows `447774454` (three `7`s), giving 124 digits instead of 123 and shifting every digit from
   position 95 onward by one decimal place. Sneakily, `q_bar**2 / n` still printed `1.125060`,
   because the extra digit and the one-digit-shorter remainder cancel in the leading digits;
   the wrong `q_bar` differs from the right one by only `~2**710` (relative `2e-95`), which is
   still far larger than `X ~ 2**472`. So `f(x) = q_bar + x` had no root with `|x| < X`, and LLL
   returned `sympy.roots = {}` plus `GCD(row0, row1)` of degree 0. Trying `qlen` in 308/309/310,
   trimming 0–5 leading digits, and inserting each digit `0..9` as a single missing character
   between L1 and L2 all produced no root. The ASCII dump showed `447774454026721`; fixing that
   one `7` made the linear factor appear immediately.

## Solve and verification

- Corrected 167-digit `q_hi`, `rem = 142`, `X = 10**142`, `m = 6, t = 6`, `dim = 13`.
- `FPLLL.set_precision(3000)`, `LLL.reduction(M, delta=0.75)` then `LLL.reduction(M, delta=0.99)`:
  shortest vector ~`2**6138 < q**6 / sqrt(13)`.
- `GCD` of the first two reduced polynomials is linear; its root gives `x0`, hence
  `q = q_bar + x0` (309 digits, 1024 bits) with `n % q == 0`, and `p = n // q` (1024 bits).

```
q = 147078326583991532198775131058785053638265324596883057095987983996196480451787224687794615447774454026721235459415692072779530131206112457793052574632245079176481210890651538615351666030027466718386735491915896911972197052761389033597628963043799555662225766599728266537191342080303519574854970022519463610553
p = 130729311088339706699915249595638824478267583675844408011698396374444049407112839752049008521618553176997226648429460430119869201617892434498714904655524604301154729866555942729243476222578588362237178468587616839294895537034291046550316731389085398551240869938321398606076556690075662562936410106963872224689
```

- `d = pow(65537, -1, (p-1)*(q-1))`, `int.from_bytes(pow(c, d, n).to_bytes(256, "big"), "big")`
  decodes to the 54-byte flag.
- `python3 solve.py` reproduces it (0.09s total); stdout is the 54-byte flag plus newline,
  SHA-256 of stdout `ab7b7cbf76b5af2f53fce30bae2df6e0ea73fbda555072038fde825b74215530`,
  SHA-256 of the flag bytes `c84083c5d04f11944a510e886f9b92db7559c9ad0c5ac5044c856799566c350a`.
- `python3 solve.py /tmp/params.json` with `{"n", "c", "q_hi"}` reproduces the same output.
