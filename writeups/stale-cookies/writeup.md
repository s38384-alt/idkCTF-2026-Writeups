# Stale Cookies
**Category:** Web [VERIFY]
**Points:** 100
**Author:** Halo · writeup by Zir (PJSEC)
**Tools:** Python 3 (stdlib only), browser DevTools
**Original challenge description:** not in the material I had — only the challenge card (title, 100 pts, author, host) [VERIFY]

## Challenge

A small shop front ("Cookie Jar") with a staff-only kitchen at `/admin`. `robots.txt` points at the two interesting paths, and `/flag` does not hand over a flag — it hands over the recipe for the session cookie:

```
cookie = ((int.from_bytes(base64(session_json), 'big') ^ xor_key) * multiplier) % modulus
```

together with the three constants it needs. Handout, before anything was attempted:

| item | size | observable contents |
|---|---|---|
| `/robots.txt` | 2 rules | `Disallow: /admin`, `Disallow: /flag` |
| `/flag` | ~1.2 KB of JSON | a refusal message, the recipe line above, three decimal integers (308, 385, 386 digits) |
| `session` cookie | 385 digits | one session value issued by the site |

![challenge card](assets/stale_cookies_screenshot.png)
![shop front](assets/stale_cookies_homepage.png)

## What I tried

My first assumption was that the published constants were correct, so I inverted the recipe as written. The inverse produced noise instead of text — `b':\xb9TZ\xbc\x9a<P>T\x04\x00k\x13\xfe\x97\xfb\xf3...'`, only 41% printable. That ruled out "the printed numbers are the numbers in use".

Dead end one: brute-forcing the middle of the `multiplier`. My first copy of it was abbreviated on screen with a `…`, and I assumed digits were missing from the middle. Searching every middle of 0–4 digits gave `nothing found up to u=4`, and the full value later arrived intact, so the truncation was never the issue.

Dead end two: known-plaintext guessing. Even with only the first 124 and last 123 digits of the multiplier, those digits pin `multiplier = cookie * (x ^ xor_key)^-1 mod modulus`, so any guessed session JSON can be checked against them. 134,596 template sessions (`{"admin": true}` and relatives) gave `no known-plaintext hit` — the real plaintext was not a guessable shape, and this Oracle was only useful later, as a way to verify a repair.

## Solution

### Stage 1 — the recipe is a signing function, not encryption

Everything needed to invert it is published, so the cookie is not a secret; it is a signature with a public key. Inverting is one modular inverse:

```python
y = cookie * pow(multiplier, -1, modulus) % modulus   # y = x ^ xor_key
x = y ^ xor_key
session_json = base64.b64decode(x.to_bytes((x.bit_length() + 7) // 8, "big"))
```

So the whole scheme runs backwards for anyone holding the constants, and forwards to mint any session I want.

### Stage 2 — one digit of the published modulus is wrong

Stage 1 still failed on live data, so a constant had to be off. What makes that searchable is an invariant from outside the maths: the plaintext is base64 text, so every byte after the inverse must sit in the base64 alphabet. Substituting each digit of each constant once and keeping only survivors is a few thousand attempts.

```python
for i in range(len(s)):
    for d in "0123456789":
        cand = int(s[:i] + d + s[i + 1:])
        if is_all_base64(recover(cookie, multiplier, xor_key, cand)):
            report(i, s[i], d)
```

```
[+] modulus[192]: printed 6 -> actual 5
[+] observed session plaintext: {"user": "guest", "admin": false}
[+] round trip re-encrypts to the same cookie: True
```

So the recipe is usable after one character, and the proof is not the pretty JSON but the round trip: re-signing the recovered plaintext reproduces the exact cookie the server issued, which only holds if `5` is the digit the server uses. The `/flag` endpoint serves the same `6`, so the bad digit is published, not a copy/paste artefact on my side.

### Stage 3 — sign a staff session

The same multiplication, forwards, with the one field the page cares about flipped:

```
[+] signing {"user": "guest", "admin": true}  (44 B b64)  ->  384 digit cookie
```

Set as `session`, `/admin` greeted me as staff — and served a body that was not live:

```
Page generated 24 Dec 2025, 00:45 UTC
Kitchen code: REDACTED_this_page_is_from_the_cache
```

![stale staff kitchen](assets/stale_cookies_admin_stale.png)

That confirmed authentication was done and the page itself was the remaining problem.

### Stage 4 — NaiveCache keys on the URL string

The HTML said it out loud: `NaiveCache v0.1: pages are cached by URL. Snapshot taken before the flag was published.` A cache keyed by URL that has never seen `/admin?x` has to render it, and the app routes on the path only, so the query is invisible to it: same path, same content, different URL, different cache entry.

```
https://<target>/admin?x

Page generated 26 Dec 2026, 08:11 UTC
```

![live staff kitchen](assets/stale_cookies_admin_live.png)

So the stale snapshot was the trap and an unvisited key was the exit. A fragment (`#x`) does not work — browsers never send it — and neither does repeating a value, since the first hit stores that new key too.

### Solver and verification

```
python3 solve.py handout_flag_endpoint.json <session_cookie> [target_json] [--html saved_admin_page.html]
```

Save the raw `/flag` body as `handout_flag_endpoint.json` and pass the decimal `session` value; stdout is the forged cookie, everything else (the repaired digit, the recovered plaintext, the round-trip check) goes to stderr. With `--html` on a saved live `/admin` page it prints the flag instead and refuses stale snapshots. Rerun from the workspace root: `[+] modulus[192]: printed 6 -> actual 5`, round trip `True`, forged cookie 384 digits, SHA-256 `10087024bf9a1b6724b02e66721a5aa2ffad3034208ff1df9d5e17bfe5c7b01d`, signed plaintext 44 bytes.

## Why it worked

- The scheme ships its own signing key. With `multiplier` and `modulus` public, "encrypt" is a single multiplication, so anyone can mint any session — the cookie was integrity theatre.
- The one wrong digit in the printed modulus is recoverable because the plaintext alphabet is an external invariant; the re-encryption round trip is what certifies the repair rather than a plausible-looking decode.
- `NaiveCache` keys on the URL while the router keys on the path, so an unbounded family of URLs all reach `/admin`: freshness becomes opt-out instead of enforced.
- The cached entry was itself an authenticated render stored under a cookie-blind key — a second, independent bug in the same cache, which is why a guest could have read staff content at all.

## Flag

```flag
idk{c00k1e_m0nst3r_4t3_th3_st4l3_c4ch3}
```
