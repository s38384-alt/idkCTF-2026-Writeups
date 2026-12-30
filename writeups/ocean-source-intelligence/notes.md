# Ocean Source Intelligence — working notes

## Initial data
- Handout: `chall.png`, 1468x567, 583,809 B, grayscale, no EXIF. Shows a deep blue-hole-like drop-off beside a pale sand beach, low chalky limestone cliffs on the left, a white rectangular floating platform near the cliff, tall pines on a low rounded point across the water and a tiny rocky islet at the bay mouth. No text.
- Challenge dialog: `ocean_source_intelligence.png`, 300 pts, author blzzxrd. "While touring the Caribbean..." flag format `idk{attraction_name}`.
- Desaturation check with PIL: R=G=B for every pixel, 223 distinct gray levels, single alpha value — genuinely desaturated, not a color-channel manipulation hiding data.

## Timeline
1. Confirmed the image is truly grayscale (no hidden color channel) and checked EXIF/metadata: nothing.
2. Visual candidates from the shape (steep dark hole right next to a bright sand shelf, limestone bank, floating platform): Curaçao's Boka Ascension / Playa Charomba, and Exuma spots (Shroud Cay, The Washing Machine, Lava Lazy River, Moriah Harbour Cay). All look plausible in grayscale; all were wrong.
3. Reverse image search: first attempt used a ~1060-character signed/restricted image URL, which the reverse image search engine silently failed on (no results, no error). Switching to a short public URL returned matches naming **Dean's Blue Hole**, Long Island, Bahamas — exact left headland and overhanging limestone tip, Casuarina pines on the right point, tiny rocky islet, sand shelf, and the white rectangular freediving platform in the left foreground.
4. Verified against Dean's Blue Hole details: west of Clarence Town, Long Island, Bahamas, 23°6'23"N 75°0'31"W (23.10639, -75.00861), 202 m (663 ft) deep, popular diving/freediving attraction with a permanent floating platform anchored over the hole.
5. Flag format `idk{attraction_name}` → `Deans_Blue_Hole` (apostrophe dropped, capitals kept). Casing variants noted: `deans_blue_hole`, `dean's_blue_hole`.

## Dead ends
- Curaçao (Boka Ascension, Playa Charomba): similar limestone coast and sand, but not the same cove.
- Exuma (Shroud Cay, Washing Machine, Lava Lazy River, Moriah Harbour Cay): same turquoise/sand palette when desaturated, wrong geography.
- Long signed reverse-image-search URL failed silently; short public URL is required.
- Google Maps geo-bias drifted to the Philippines from that connection; putting the town/island in the query or opening the place page fixed it.

## Verification
- Dean's Blue Hole location and depth verified on Wikipedia / Dean's Blue Hole dive references.
