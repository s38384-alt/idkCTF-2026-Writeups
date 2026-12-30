# Stale Cookies — working notes

## Initial material
- Host: `https://idkthectf-stale-cookies.chals.io/` (Cookie Jar shop front, staff kitchen at `/admin`)
- `robots.txt`: `Disallow: /admin`, `Disallow: /flag`
- `/flag` → JSON: refusal text + recipe + three integers
  - recipe: `cookie = ((int.from_bytes(base64(session_json), 'big') ^ xor_key) * multiplier) % modulus`
  - xor_key 308 digits, multiplier 385 digits, modulus 386 digits
- `session` cookie issued by the site: 385 digits (decimal, not base64)
- `/admin` HTML carries a comment: `NaiveCache v0.1: pages are cached by URL. Snapshot taken before the flag was published.`

## Observations
- Nothing in the handout is secret: the multiplier is public, so the cookie is a signature with a public key, not encryption.
- Cookie is a decimal integer; plaintext is base64 text of a JSON string, so `x` is ~44 B => 44 base64 bytes => the cookie sits near the modulus size (384-385 digits).
- `/admin` requires a staff session: as a guest the page is refused.
- Stale page shows `Page generated 24 Dec 2025, 00:45 UTC` + `idk{REDACTED_this_page_is_from_the_cache}`.

## Timeline / commands
1. Inverted the recipe with the printed constants → garbage plaintext (`41% printable`) => a constant is wrong.
2. Waited for the full multiplier (first copy was abbreviated as `612898...0781176…4315830701...186667330`).
   - With only head/tail known I tried middle bruteforce: `nothing found up to u=4`.
3. Known-plaintext oracle: `multiplier = cookie * (x ^ xor_key)^-1 mod modulus` checked against the leaked
   first 124 / last 123 digits. 134,596 template sessions => `no known-plaintext hit`.
4. Single-digit repair over all four constants, filter = plaintext must be all base64 chars:
   ```
   modulus[192]: printed 6 -> actual 5
   ```
   Then: plaintext `{"user": "guest", "admin": false}`, and re-signing it reproduces the issued cookie exactly.
   - Confirmed the `/flag` endpoint serves the same `6`, so the typo is published server-side.
5. Forged `{"user": "guest", "admin": true}` → `/admin` says `Hi, staff`, body still the Dec 2025 snapshot.
6. Cache key = URL: requested `/admin?x` → `Page generated 26 Dec 2026, 08:11 UTC` with the real code.

## Numbers to keep
- Corrected modulus digit index 192: `6` → `5`
- Forged cookie (staff, user guest): 384 digits, sha256
  `10087024bf9a1b6724b02e66721a5aa2ffad3034208ff1df9d5e17bfe5c7b01d`
- Signed plaintext: `{"user": "guest", "admin": true}` (44 B)

## Dead ends (kept for the writeup)
- "Printed constants are correct" → noise plaintext.
- "Multiplier middle digits are missing" → u=0..4 gave nothing; full value arrived and was fine.
- "Session JSON is a guessable shape" → 134,596 templates, no hit.
- `#fragment` cache busting → never sent by the browser, useless here.

## Follow-ups
- Category/description for `challenges.json` are inferred from the challenge card only.
- Flag recovered from the live `/admin` render; recorded once, in `writeup.md`.
