# Pottuh
**Category:** OSINT
**Points:** 100
**Author:** Anna · writeup by Zir (PJSEC)
**Tools:** PIL crop/enlarge, web search
**Original challenge description:** Harry Potter: oi, Ronald! Went to the park today to feel closer to my mothuh. Bet you can't find it!

## Challenge
Two photos of one small park and a Harry Potter pun are all we get; there is
no flag format. The pun should tell you what kind of name to look for once
the park itself is pinned down.

| Handout | Size | Observable contents |
| --- | --- | --- |
| `1.jpg` | 2880x2160, 1,024,644 B, 0 EXIF | Wooden gazebo with copper-toned roof, patriotic bunting, white birdbath, small cannon, tropical plantings, street and houses behind |
| `2.jpg` | 2885x2160, 1,817,909 B, 1 EXIF entry | Base of a metal flagpole on a concrete plinth with a bronze donor plaque, mosaic-topped stone bench, brick-edged groundcover |

![Pottuh challenge](assets/pottuh_screenshot.png)

## What I tried
No GPS in either file, so the plaque in `2.jpg` is the real starting point.

```
This lampole [sic]
was generously donated by
GATTO'S TIRES AND AUTO SERVICE
April 2021
```

That gives a business name, a date and a geographic region once Gatto's Tires
is located: it is a Brevard County, Florida chain with shops in Melbourne,
Viera, Cocoa, Merritt Island and Palm Bay. Searching `"Gatto's flagpole"` by
itself, however, returned nothing usable, and Gatto's own site is
Cloudflare-blocked. I also tried listing named parks and gardens in Brevard
County from OpenStreetMap data; this one is too small to be tagged there, so
it was not in the list.

What unlocked it was tying the donor to a local park: the Garden Club by the
Sea in Indialantic, Florida documents a 25-ft hurricane-ready flagpole
donated by Gatto's Tires and Auto Service in April 2021, and a Brevard
County park search for "Lily" (echoing the Harry Potter hint) points to
Lily Park in the same town.

## Solution

### Stage 1 — Read the donor plaque
The enlarged bronze plate names **Gatto's Tires and Auto Service, April 2021**
(the inscription actually says "lampole"). That is a local sponsor, not a
park name — so the next step is to find which park received that pole.

That confirmed a Florida business lead and an April 2021 installation date.

### Stage 2 — Tie the donor to a park
Searching the donor together with "garden club" and "flagpole" lands on
Garden Club by the Sea's Beautification and Accomplishments pages. They
restored **Lily Park**, 407 S Riverside Dr at 8th Ave, Indialantic FL 32903,
with a 25-ft hurricane-ready flagpole donated by Gatto's, a 6'x6' gazebo with
a new copper top, a brick walkway ($100 per 4x8" brick), a bench, native
plants and QR plant-ID codes. The US and POW flags were raised there on
Friday May 28, 2021 by the Combat Veterans Association and the club, and a
Blue Star Memorial By-Way marker (approved Oct 2019) was dedicated on
Veterans Day 2021. Indialantic Living's "Play" page independently lists the
same gazebo, bench, Magnolia Pedway sidewalk, and Blue Star marker at 407
South Riverside Drive. Published park photos confirm the exact wooden gazebo
with its dark standing-seam metal roof, the scrolled concrete mosaic butterfly
bench, the glossy green ceramic planter, and the red brick and curved
flagstone garden edging seen in `1.jpg` and `2.jpg`.

So both photos are Lily Park: the gazebo from `1.jpg` and the flagpole base
with its donor plaque from `2.jpg`.

### Stage 3 — Check the wordplay
Lily Park is named for Lily Givens, a longtime local club member and wife of
retired Army Col. Willis Givens. The title "Pottuh" and "feel closer to my
mothuh" point to Harry Potter's mother, **Lily Potter** — Lily is the link
between the pun and the park's name.

That confirmed the intended answer is the park name, `lily_park`.

### Solver and verification
Manual OSINT — no solver file; the chain is plaque crop → donor + garden club
search → park confirmation on two independent local sources → pun check. The
flag string is 14 bytes, SHA-256 `6f61163600f22008…`.

## Why it worked
- The nearly illegible plaque is the only hard identifier; enlarging it reveals a sponsor name and month/year rather than a place name.
- Sponsor + local garden club + "flagpole" is far more selective than the donor alone, and connects to a documented park restoration.
- Small community parks are often missing from OpenStreetMap name indexes, while garden-club and town pages list every donor and amenity.
- The Harry Potter pun only makes sense after finding "Lily": Potter's mother is Lily, which confirms the park name rather than supplying it directly.

## Flag
```flag
idk{lily_park}
```
