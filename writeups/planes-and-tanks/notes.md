# Planes and tanks — working notes

## Initial data
- Handouts: `1.jpg` 2160x2880 (4,634,181 B) and `2.jpg` 2160x2880 (4,675,146 B), both 0 EXIF.
  - `1.jpg`: crowd of band members along a paved walkway; a maroon shirt reads `THE SOUNDS [OF A] GENERATION` with `SHS MB` beneath; two military tanks parked on a lawn; canopy tents and a stadium/bleacher structure beyond.
  - `2.jpg`: gray jet on a pedestal at left, a smaller tank in the middle, parking lot, cars and a Chevrolet van with a yellow plate.
- Challenge dialog: `planes_and_tanks.png`, 300 pts, author The Blank. "I was competing at an event and when I got there the had a ton of cool military equipment." Flag: `idk{xx.xx,xx.xx-it_will_be_five_words}`.

## Timeline
1. Checked EXIF on both handouts: none. The two photos are from the same place: a military-equipment display (planes + tanks) right beside a competition venue.
2. Enlarged the shirt in `1.jpg`: `THE SOUNDS [OF A] GENERATION` with `SHS MB` beneath — the Sylacauga High School Marching Aggie Band's 2026 fall show "The Sounds of a Generation" (Sylacauga, AL).
3. Combined "marching contest" + military planes and tanks display + Alabama: **Lake Martin Invitational Marching Contest** at Charles E. Bailey, Sr. Sportplex, 1685 Arena Rd, Alexander City, AL 35010 (Martin-Savarese Field / Brooks-Jordan Field). Veterans Memorial Park at the Sportplex holds the display.
4. Exact hardware coordinates (the decisive geolocation):
   - LTV A-7D-15-CV Corsair II, USAF s/n 73-1010, c/n D-406 — Aerial Visuals #23 / Location Dossier #1521, Veterans Memorial Park, Alexander City: `32°55'34.64"N, 85°58'36.52"W` → `32.92629, -85.97681`.
   - M42A1 Duster SN 2532 and M60A0 SN 195 (also M47 Patton SN 7002) — USA Historical AFV Register, Charles E. Bailey, Sr. Sportsplex, 1685 Arena Rd: `N32 55.587, W085 58.619` → `32.92645, -85.97698`.
   - Waymarking `WMQAJB` (M42 Duster at the Sportplex): `N 32°55.556, W 085°58.609` → `32.92593, -85.97682`.
   - All three round to **`32.93,-85.98`**. (The general Sportplex POI on LakeMartin.com, `32.92520, -85.97420`, rounds to `32.93,-85.97` — use the display coordinates, not the park pin.)
5. Event name `lake_martin_invitational_marching_contest` = 5 words, matching `it_will_be_five_words`. Alternate listings say "Lake Martin Invitational Marching Competition" (also 5 words).

## Dead ends
- No EXIF/GPS shortcut; the tank/plane display alone is not unique to one town.
- Rounding a generic road/POI pin is sensitive: Photon gives Sportplex Blvd `32.9273,-85.9799` → `32.93,-85.98` and Arena Road `32.9227,-85.9730` → `32.92,-85.97`, so the exact display coordinates are what settle the rounding.

## Verification
- Aerial Visuals Location Dossier #1521, USA Historical AFV Register, Waymarking WMQAJB, Sylacauga News (Apr 3 2026), sites.google.com/acsk12.net/lakemartininvitationalmarching/home.
