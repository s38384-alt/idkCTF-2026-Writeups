# friend of a friend — session notes (Zir / PJSEC)

Challenge: idktheCTF 2026, misc 400, author Velta. Flag format idk{...}.
No handout. Description = riddle friend-chain starting at Onett (Bee Swarm Simulator dev).

## Initial data

- Onett = userId 1912490 (resolved via POST https://users.roblox.com/v1/usernames/users).
- Hints per hop: "claims that it's his game" / "a black potato" / "fan of peaches" /
  "name was taken" / author persona = super-smoothie + "my own beeswarm".

## Dead ends

- Persona username guesses (onettbuz, BasicallyOnett): profiles exist, no smoothie/bee link. Falsified.
- friends.roblox.com/v1/users/{id}/friends unauthenticated → 401. Auth-gated platform-wide since ~Nov 2026.
  Legacy endpoints, group walls, followings: all gated or dead.
- friendpath.arbastro.com: path API paid (ak_live_ key), web flow behind Cloudflare Turnstile. Abandoned.
- Wayback: only stale friend JSON for Onett; one Tysonwinfarms profile snapshot (20240405005127,
  old display name "NotDotCaseCuber", empty bio).
- Tysonwinfarms metadata sweep (all empty / no flag): bio (checked logged-in), creations, inventory
  (private), username history, favorites (72 game descs), group 566024026 "BSS - Reworked Community"
  (desc/shout/first 100 members), "Bee Swarm Incremental" uni 10772995410 (0 badges, 0 passes,
  empty desc), ALL 470 public games across his ~140 groups (batch desc grep for idk{ → nothing),
  thumbnails/icons (visual + strings/EXIF → nothing).

## Working pipeline

1. Fresh throwaway account (qwzkp1234x). Friend lists are visible to any logged-in account:
   open https://friends.roblox.com/v1/users/{id}/friends in logged-in browser, save JSON per hop.
2. Batch-resolve IDs unauthenticated: POST https://users.roblox.com/v1/users {"userIds":[...]}.
3. Grep usernames/display names against the hop hint.

## Chain (one unambiguous match per hop)

| hop | hint | user | id | friends n |
|---|---|---|---|---|
| 0 | BSS dev | Onett | 1912490 | 115 |
| 1 | "his game" | mygame43 | 912348 | 147 |
| 2 | "black potato" (kuro=black JP) | KuroPotat | 48940242 | 118 |
| 3 | "peaches" | amna_peaches | 2662388518 | 105 |
| 4 | "was taken" | neVheawastaken | 1628355446 | 141 |
| persona | "super smoothie" | Tysonwinfarms, display "SuperSmoothie" | 827574026 | — |

Saved: onett_live_ids/friends, mg43_*, kuro_*, amna_*, nev_* (json + ids.txt),
tyson_group_games.json (470 tuples), nev_friends_games.json.

## Endgame

- Game sweep over ALL 141 friends of neVheawastaken via
  games.roblox.com/v2/users/{uid}/games?limit=50, filter by created date →
  uni 10795233406 "simulator makeover!!!!!!!!!!!!!!!!!! hahahahah" by 0704915 (292570923,
  display "venti"), rootPlace 107522755266708, created 2026-12-26 (mid-CTF), 3 visits,
  desc: "thers like a super smoothie". No badges/passes; thumbnail = soyjak meme (no stego).
- Joined place 107522755266708 on throwaway: bee hive + smoothie dispenser + teal wall;
  flag printed on pink board behind the teal wall. Submitted, accepted.

## Verification

- POST v1/users resolves all 7 chain IDs to expected usernames (incl. displayName SuperSmoothie).
- Each hop ID present in previous hop's saved friend-ID list (incl. 292570923 ∈ nev_ids.txt).
- v1/games?universeIds=10795233406 returns the created date + smoothie description.
