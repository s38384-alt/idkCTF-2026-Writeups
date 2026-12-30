# friend of a friend
**Category:** misc
**Points:** 400
**Author:** Velta · writeup by Zir (PJSEC)
**Tools:** browser, curl, Python (urllib), Roblox public web APIs, a throwaway Roblox account, Wayback Machine
**Original challenge description:** "I'm like BASICALLY friends with Onett, which is why I think he should give me infinite super smoothies in Bee Swarm Simulator. So like Onett has this friend who "claims that it's his game", then that friend has a friend who is "a black potato", then that other friend has a friend who is a fan of "peaches", but that friend has a friend who wanted a name but it "was taken", and I'm friends with him. I have an idea, ILL MAKE MY OWN BEESWARM, with INFINITE super smoothies. Might add some other stuff there as well…"

## Challenge

Pure Roblox OSINT. No handout files — the only inputs are the description and the flag format `idk{...}`. The description encodes a friend chain starting at **Onett** (the creator of Bee Swarm Simulator), with one riddle-hint per hop:

| Hop | Hint |
|---|---|
| start | Onett (Bee Swarm Simulator dev) |
| 1 | "claims that it's his game" |
| 2 | "a black potato" |
| 3 | "a fan of peaches" |
| 4 | "wanted a name but it was taken" |
| end | the author's persona, obsessed with "super smoothies", who "made his own beeswarm" |

![challenge](assets/friend_of_a_friend_screenshot.png)

## What I tried

**Username guessing first.** Before walking any chain I tried obvious persona candidates via `users.roblox.com/v1/usernames/users` — accounts like `onettbuz` and `BasicallyOnett` exist but their profiles/ages made no sense for a 2026 challenge. Ruled out: neither had any smoothie/beeswarm connection. So the chain had to be walked for real.

**Unauthenticated friends API.** The classic `friends.roblox.com/v1/users/1912490/friends` returns `401 Unauthorized` — Roblox auth-gated friend lists platform-wide around Nov 2026. Every mirror/legacy endpoint and third-party checker I tried either returned counts only or was dead. That killed the "pure curl" approach.

**FriendPath (friendpath.arbastro.com).** A third-party friend-path finder with its own signed-in backend. Its path API needs a paid key, and the free web flow sits behind Cloudflare Turnstile. Dead end for anything scripted — but it confirmed the chain was findable in principle.

**Wayback Machine.** Archived friend-list JSON for Onett was stale (years old). Useful later only for one profile snapshot.

The unblock: friend lists are visible to **any logged-in account**. I made a fresh throwaway, opened the friends JSON endpoints in the logged-in browser, and saved the raw JSON per hop. Everything else stayed unauthenticated `curl`.

## Solution

### Stage 1 — walk the chain, one riddle per hop

For each hop I saved the authed friends JSON, then resolved all IDs in one batch (the authed response can omit names):

```python
import json, urllib.request
ids = [int(x) for x in open("hop_ids.txt").read().split()]
req = urllib.request.Request("https://users.roblox.com/v1/users",
    data=json.dumps({"userIds": ids, "excludeBannedUsers": False}).encode(),
    headers={"Content-Type": "application/json"})
for u in json.load(urllib.request.urlopen(req))["data"]:
    print(u["id"], u["name"], "|", u["displayName"])
```

Then grep the name list against the hint:

| Hint | Match | ID |
|---|---|---|
| "claims that it's his game" | **mygame43** | 912348 |
| "a black potato" | **KuroPotat** (*kuro* = black in Japanese) | 48940242 |
| "a fan of peaches" | **amna_peaches** | 2662388518 |
| "name was taken" | **neVheawastaken** | 1628355446 |

Each hop had exactly one convincing match in 105–147 friends. So the chain resolved cleanly: Onett → mygame43 → KuroPotat → amna_peaches → neVheawastaken.

### Stage 2 — find the persona among the last friend list

In neVheawastaken's 141 friends, one display name matched the smoothie fixation: **Tysonwinfarms (827574026), display name "SuperSmoothie"**. That confirmed the persona — but his profile was a wall: empty bio (verified logged-in), no creations, private inventory, no username history, badges endpoint 403.

### Stage 3 — "ILL MAKE MY OWN BEESWARM": find the game

The flag had to live in a game, so I enumerated every public game reachable from the persona, unauthenticated:

```python
# games of a user / of a group (accessFilter=2 = public)
https://games.roblox.com/v2/users/{uid}/games?limit=50
https://games.roblox.com/v2/groups/{gid}/games?accessFilter=2&limit=100
# then batch descriptions:
https://games.roblox.com/v1/games?universeIds=id1,id2,...
```

Tysonwinfarms had 0 user games, but ~140 groups → **470 public group games**. I batch-pulled all 470 descriptions and grepped for `idk{` — nothing. Badges and gamepasses of every bee/smoothie-named candidate universe ("Bee Swarm Incremental", "Hive Incremental", "Smoothie Factory Tycoon", …) — nothing. So the group-game branch was metadata-clean, and I widened the net: the same `v2/users/{uid}/games` scan across **all 141 friends of neVheawastaken**, filtered by creation date. One hit stood out:

```
(292570923, '0704915', 'simulator makeover!!!!!!!!!!!!!!!!!! hahahahah',
 10795233406, 107522755266708, 3 visits, created 2026-12-26)
desc: 'thers like a super smoothie'
```

A game created **during the CTF**, 3 visits, whose description quotes the persona. That confirmed the target: place `107522755266708`.

### Stage 4 — join and read the wall

Joined the game on the throwaway. The map is exactly what the description promised — a bee hive and a smoothie dispenser ("my own beeswarm, with infinite super smoothies"), plus a teal wall. Behind the teal wall, the flag is printed on a pink board:

![flag wall](assets/friend_of_a_friend_flagwall.png)

### Solver and verification

No `solve.py` — the solve is manual OSINT (authed friend lists cannot be fetched unauthenticated, and the flag is rendered in-world, not in any API response). Verification rerun (public APIs only) re-resolved all chain IDs and re-checked membership of each hop in the saved friend lists:

```
OK: 1912490→Onett  912348→mygame43  48940242→KuroPotat
OK: 2662388518→amna_peaches  1628355446→neVheawastaken
OK: 827574026→Tysonwinfarms (display: SuperSmoothie)
onett_live_ids.txt contains 912348? True … nev_ids.txt contains 292570923? True
GAME: simulator makeover!!! | desc: 'thers like a super smoothie' | created 2026-12-26
ALL CONSISTENT
```

## Why it worked

- Each riddle hint ("black potato" → KuroPotat, "was taken" → neVheawastaken) had exactly one match per friend list, so the chain walk was deterministic once friend lists were readable.
- Roblox's Nov-2026 auth-gating of friend lists only blocks *anonymous* reads — any fresh account restores visibility, and `POST users.roblox.com/v1/users` batch-resolves IDs without auth.
- The persona (display name "SuperSmoothie") was a honeypot of clean metadata; the real pointer was a *freshly created* game in the final friend list whose description quoted the persona. Sorting candidate games by creation date against the CTF window is what surfaced it.
- The flag itself was placed in-world behind a wall — invisible to every API, trivially visible to anyone who actually joins the 3-visit game.

## Flag

```flag
idk{r08lox_f14gs_4re_har5_t0_fi8d}
```
