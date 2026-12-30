# Ocean Source Intelligence
**Category:** OSINT
**Points:** 300
**Author:** blzzxrd · writeup by Zir (PJSEC)
**Tools:** PIL channel check, reverse image search, maps
**Original challenge description:** While touring the Caribbean, I couldn't resist taking a picture of the beautiful waters! Could you identify the natural tourist attraction I was visiting? flag format idk{attraction_name}

## Challenge
One desaturated coastal photograph and a "Caribbean natural tourist
attraction" hint. The color has been removed, so the turquoise/deep-blue
contrast that would normally give away a blue hole or a sand shelf is gone.

| Handout | Size | Observable contents |
| --- | --- | --- |
| `chall.png` | 1468x567, 583,809 B, no EXIF | Grayscale coastal view: pale sand beach and shallow shelf on the right, steep dark drop-off and low rocky cliff on the left, white rectangular floating platform near the cliff, low wooded point across the water |

![Ocean Source Intelligence challenge](assets/ocean_source_intelligence_screenshot.png)

## What I tried
First I checked whether the grayscale was hiding anything: PIL showed
R=G=B for every pixel, 223 distinct gray levels, a single alpha value, and
no EXIF. It is a plain desaturation, so there is no color channel to recover
and no metadata shortcut — the identification has to come from the scene and
reverse image search.

The scene reads as a limestone coast with a sudden dark drop beside a bright
sand shelf, which sent me through a string of plausible Caribbean lookalikes:
Curaçao's Boka Ascension and Playa Charomba, then Exuma spots — Shroud Cay,
The Washing Machine, Lava Lazy River, Moriah Harbour Cay. Each matches the
cliff-plus-sand composition in grayscale, and none matched the exact cliff
profile, shoreline trees, or floating platform.

The first reverse-image-search attempt used a long signed image URL (about
1060 characters) and simply returned nothing — a silent failure caused by the
URL, not by the image. Serving the same file from a short public URL produced
matches naming Dean's Blue Hole on Long Island, Bahamas.

## Solution

### Stage 1 — Confirm the image has no hidden channel
A quick PIL check over `chall-2.png` gives R=G=B everywhere, 223 gray levels,
and no EXIF. The distinctive features are the low overhanging limestone
headland on the left, the curved boundary between dark and pale water, the
tall pines on the right point, and the white rectangular floating platform
moored over the hole.

That confirmed there is no metadata or color trick, and the photo must be
matched by its content.

### Stage 2 — Reverse image search with a usable URL
Re-running reverse image search against a short public URL for the same
image returns pages about **Dean's Blue Hole**: the same curved limestone
headland with its overhanging tip, the white freediving platform in the left
foreground, the small rounded point topped with Casuarina pines and the tiny
rocky islet across the bay mouth, and the sand shelf running along the right.

That confirmed the visual match and eliminated the Curaçao and Exuma
candidates, which only looked similar because the color was stripped.

### Stage 3 — Verify the attraction and format the name
Dean's Blue Hole is a marine sinkhole west of Clarence Town, Long Island,
Bahamas, at 23°6'23"N 75°0'31"W (23.10639, -75.00861), 202 m (663 ft) deep,
and a well-known freediving and dive attraction — the white platform is the
permanent freediving platform anchored over the hole. A side check on Google
Maps initially drifted to the Philippines because of connection-based
geo-bias; including Clarence Town / Long Island in the query and opening the
place page directly resolved it.

With `idk{attraction_name}`, the name becomes `Deans_Blue_Hole` — apostrophe
dropped, capital letters kept.

### Solver and verification
Manual OSINT — no solver file; the three checks above (grayscale/channel
check, reverse image search on a short URL, then place verification) are the
whole method. The exact flag is 20 bytes, SHA-256
`62a940a6ed57142d…`.

## Why it worked
- Desaturation removes the most obvious clue (blue hole vs. sand shelf), so visual similarity alone produces a long list of Caribbean lookalikes.
- The white rectangle is a permanent freediving platform, not a boat — recognizing it as a dive fixture points to a dive site rather than an ordinary cove.
- Reverse image search is decisive here, but a long signed URL can fail silently; a short public URL makes the same image match.
- Verifying the matched place against independent coordinates and depth (Long Island, Bahamas, 202 m) separates the real attraction from visually similar coves.

## Flag
```flag
idk{Deans_Blue_Hole}
```
