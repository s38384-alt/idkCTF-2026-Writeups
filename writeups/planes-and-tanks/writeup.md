# Planes and tanks
**Category:** OSINT
**Points:** 300
**Author:** The Blank · writeup by Zir (PJSEC)
**Tools:** PIL crop/enlarge, web search, coordinates from aircraft/AFV registers
**Original challenge description:** I was competing at an event and when I got there the had a ton of cool military equipment. Flag: latitude, longitude-name of the event name. Flag format `idk{xx.xx,xx.xx-it_will_be_five_words}`

## Challenge
Two phone photos show military hardware next to what looks like a
competition venue. We need the coordinates of the event to two decimals and
the event's name; neither file has EXIF to shortcut the location.

| Handout | Size | Observable contents |
| --- | --- | --- |
| `1.jpg` | 2160x2880, 4,634,181 B, 0 EXIF | Crowd along a railed walkway, maroon T-shirt with large white "THE SOUNDS / GENERATION" lettering, two tanks on a lawn, canopy tents and stadium structure beyond |
| `2.jpg` | 2160x2880, 4,675,146 B, 0 EXIF | Gray jet on a pedestal at left, smaller tank in the middle, parking lot with cars and a van with a yellow plate |

![Planes and tanks challenge](assets/planes_and_tanks_screenshot.png)

## What I tried
Neither file has GPS EXIF, so the scene has to do the work. The key detail is
that the military display and the crowd are part of the same place: a person
in a maroon band shirt is walking past tanks toward a stadium and vendor
tents. That fits "competing at an event" much better than a museum or a base
open day — this is a marching band competition, and the planes and tanks are
a permanent veterans display next to the fields.

Enlarging the shirt settles which band: it reads `THE SOUNDS [OF A]
GENERATION` with `SHS MB` beneath, which is the Sylacauga High School
Marching Aggie Band's 2026 show *"The Sounds of a Generation"* (Sylacauga,
Alabama). That puts the photography in central Alabama in 2026 and confirms
the marching-contest reading.

Searching for an Alabama marching-band venue with a plane-and-tank veterans
display turns up the **Lake Martin Invitational Marching Contest** at Charles
E. Bailey, Sr. Sportplex in Alexander City, Alabama. Veterans Memorial Park
at the Sportplex has an A-7D Corsair II on a pylon alongside M42A1 Duster and
M60A0 tanks — exactly the hardware in `1.jpg` and `2.jpg`.

## Solution

### Stage 1 — Read the band shirt
Crop and enlarge the maroon shirt in `1.jpg`: `THE SOUNDS [OF A]
GENERATION`, with `SHS MB` below. Sylacauga High School's Marching Aggie
Band announced *"The Sounds of a Generation"* as its 2026 fall production,
so the crowd is a high-school marching band at a competition, not visitors to
a military museum.

That confirmed the event type and the state (Alabama).

### Stage 2 — Identify the display and the event
Charles E. Bailey, Sr. Sportplex, 1685 Arena Road, Alexander City, AL 35010
hosts the Lake Martin Invitational Marching Contest on Martin-Savarese Field
and Brooks-Jordan Field. Public registers match the exact hardware:

- Aerial Visuals, Veterans Memorial Park, Alexander City: Vought A-7D-15-CV Corsair II, s/n 73-1010, at `32.92629, -85.97681` — the jet on its pylon in `2.jpg`.
- USA Historical AFV Register, Charles E. Bailey, Sr. Sportsplex: M42A1 Duster SN 2532, M47 Patton SN 7002 and M60A0 SN 195 at `N32 55.587, W085 58.619` → `32.92645, -85.97698` — the tanks in both handouts.
- Waymarking `WMQAJB` (M42 Duster at the Sportplex): `N 32°55.556, W 085°58.609` → `32.92593, -85.97682`.

That confirmed both the venue and the five-word event name,
`lake_martin_invitational_marching_contest`.

### Stage 3 — Round the display coordinates
All three hardware positions are within about 60 m of each other and every
one rounds to the same two-decimal pair:

```
32.92629, -85.97681  ->  32.93, -85.98   (A-7D Corsair II)
32.92645, -85.97698  ->  32.93, -85.98   (AFV Register)
32.92593, -85.97682  ->  32.93, -85.98   (Waymarking WMQAJB)
```

That confirmed the coordinates: `32.93,-85.98`. (A general Sportplex POI
pin at `32.92520, -85.97420` would round to `32.93,-85.97`, so I used the
coordinates of the actual display shown in the photos.)

### Solver and verification
Manual OSINT — no solver file; the chain is shirt crop → hardware registers →
two-decimal rounding. The exact flag is 59 bytes, SHA-256
`117b7c3b0727028…`. Screenshot `planes_and_tanks_screenshot.png` is a
byte-for-byte copy of `planes_and_tanks.png`.

## Why it worked
- With no EXIF, the shirt turns "planes and tanks" from a vague military clue into a specific marching band competition, and the album of hardware becomes a venue identifier.
- Aircraft and AFV preservation registers publish decimal coordinates for individual display pieces, so the physical exhibit can be pinned far more precisely than a generic map POI.
- Three independent hardware coordinates all round to `32.93,-85.98`, and the official event name is exactly five words, matching `it_will_be_five_words`.

## Flag
```flag
idk{32.93,-85.98-lake_martin_invitational_marching_contest}
```
