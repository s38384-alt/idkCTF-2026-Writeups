# fortnite world tour 1
**Category:** OSINT
**Points:** 100
**Author:** Velta · writeup by Zir (PJSEC)
**Tools:** PIL crop, web search, Street View, map
**Original challenge description:** i really like fortnite and im trying to find really cool places around the world. i heard theres a place named after a fortnite location near here! can you tell me where i am? Flag format: `idk{fortnite_location_state}`

## Challenge
A single street-level frame is the whole puzzle. It has to yield a real-world
spot, and from there a nearby real place whose name matches a Fortnite named
location; the flag wants that Fortnite location and the state.

| Handout | Size | Observable contents |
| --- | --- | --- |
| `chall.png` | 1206x657, 0 EXIF | Roadside STOP + right-turn-only sign, landscaped median, red freestanding sign at right with white `LUCK...` cut off by the frame |

![fortnite world tour 1 challenge](assets/fortnite_world_tour_1_screenshot.png)

## What I tried
The only text is the partial `LUCK` on the red sign, so I cropped the right
edge to be sure of the letters: definitely `LUCK`, with the rest outside the
frame. Tropical landscaping and US MUTCD signs put it somewhere in the
southern US, but that still leaves a lot of ground.

My first read was "Lucky Landing", a Fortnite location, so I went looking for
real-world Lucky Landing places — Jacksonville FL, Atkins AR, Glenburn ME,
Pierre SD, Lucky's Landing IL, Millsap TX. None of them had this red sign or
this tropical roadside, so that hypothesis died. The useful correction was
that `LUCK` is a *business* wordmark, not the Fortnite name: the sign tells
you where you are, and the Fortnite-named place is somewhere near it.

Red board, chunky white condensed capitals, `LUCK` — that is Lucky Strike
bowling, the chain rebranded from Bowlero in 2025. The Boca Raton, Florida
location at 21046 Commercial Trail matched both the sign and the landscaping.

## Solution

### Stage 1 — Identify the sign as a landmark
Cropping the right side gives `LUCK` in white on red. Searching that wordmark
with bowling leads to Lucky Strike's locations; the Boca Raton branch
(luckystrikeent.com/location/lucky-strike-boca-raton) lists 21046 Commercial
Trail, Boca Raton FL 33486, 64 lanes, arcade, billiards and a pro shop.

That confirmed a concrete candidate: Lucky Strike Boca Raton, at roughly
26.364342, -80.125305.

### Stage 2 — Match the exact viewpoint
The building fits too: 62,146 sq ft on a 4.2-acre lot, built in 1981 as Don
Carter's All-Star Lanes, leased by Bowlero in 2020 and rebranded Lucky Strike
in mid-2025 (sold for $15M in Dec 2025). Street View at the plaza exit near
26.36485, -80.12510 shows the STOP and right-turn-only sign beside the red
`LUCK...` board, with the same median and curb.

So the photo was taken at the Lucky Strike in Boca Raton, Florida.

### Stage 3 — Find the Fortnite-named place nearby
The description says a place *named after a Fortnite location* is near the
camera. About 1.2 km south of the alley is **Paradise Palms**, a Boca Raton
neighborhood at 26.353411, -80.126155 — north of Palmetto Park Rd, between
Military Trail and St Andrews Blvd, ZIP 33433. It was developed in the early
1960s by Dr. Ira Lee Eshleman, has no master HOA, and borders Cypress Knee
Slough Preserve. "Paradise Palms" is also the Chapter 1 Season 1 Fortnite
named location.

That confirmed the flag's two pieces: the Fortnite location is Paradise Palms
and the state is Florida.

### Solver and verification
Manual OSINT — no solver file; the chain is the three checks above (crop the
wordmark, pin the Lucky Strike address, then look 1.2 km south for a
Fortnite-named neighborhood). The exact flag is 27 bytes, SHA-256
`886c6d4b26292dcc…`.

## Why it worked
- `LUCK` cut off at the frame edge is misleading if you read it as a Fortnite place; it is a business wordmark that anchors your physical position.
- The rebrand from Bowlero to Lucky Strike (mid-2025) means current signage and slightly older writeups describe the same building under different names — the 1981 Don Carter's All-Star Lanes history ties them together.
- The Fortnite location is a real residential neighborhood about 1.2 km away, not the sign itself, so the last step is a map search around the pinned business, not a name search from the photo.

## Flag
```flag
idk{Paradise_Palms_Florida}
```
