# Pottuh — working notes

## Initial data
- Handouts: `1.jpg` 2880x2160 (1,024,644 B, 0 EXIF) and `2.jpg` 2885x2160 (1,817,909 B, 1 EXIF entry).
  - `1.jpg`: small wooden gazebo with a copper-colored metal roof, red-white-blue bunting, white birdbath, brass cannon, tropical plantings, brick edging, residential street behind.
  - `2.jpg`: base of a metal flagpole set in a concrete plinth with a bronze plaque, mosaic-topped stone bench, groundcover with red flowers, brick walkway edging.
- Challenge dialog: `pottuh.png`, 100 pts, author Anna. Harry Potter / "feel closer to my mothuh" hint.
- No flag format given in the dialog.

## Observations
- Enlarging the plaque (`pottuh_plaque.png`): "This lampole [sic] was generously donated by GATTO'S TIRES AND AUTO SERVICE April 2021".
- The "lampole" typo is a useful searchable string along with the donor name.
- Florida-ish: sand, live oaks, palms, crotons, tropical bedding, municipal park with a gazebo.
- Wordplay in the title/description: Pottuh = Potter, "mothuh" = mother → Lily Potter → the park name contains "Lily".

## Timeline
1. Checked EXIF on both handouts: `1.jpg` none, `2.jpg` one entry, no GPS. Visual only.
2. Enlarged the plaque from `2.jpg` and read the donor: GATTO'S TIRES AND AUTO SERVICE, April 2021 (first read as "Gaffo's" — correction to Gatto's).
3. Tried searching "Gatto's flagpole" alone -> nothing usable. Gatto's own site is Cloudflare-blocked.
   OSM name sweep over 212 Brevard County parks/gardens/memorials did not include this park (too small to be tagged by name).
4. Working query combined the donor with the garden club and flagpole: "Gatto's Tires" + garden club + flagpole → Garden Club by the Sea (Indialantic, FL) and Lily Park.
5. Garden Club by the Sea's Beautification / Accomplishments / Blue Star pages describe their restoration of Lily Park at 407 S Riverside Dr (corner of 8th Ave), Indialantic FL 32903, including a **25-ft hurricane-ready flagpole**, a 6'x6' gazebo with a copper top, brick walkway ($100 per 4x8" brick), bench, and native plants.
   - Combat Veterans Association + Garden Club by the Sea raised the US and POW flags there on Fri May 28, 2021.
   - Blue Star Memorial By-Way marker (12"x20", $510, approved Oct 16 2019, dedicated Veterans Day 2021).
   - 4x8" brick walkway, QR plant-ID codes funded by Keep Brevard Beautiful.
   - Park named for Lily Givens (active in the early 1970s), wife of retired Army Col. Willis Givens; maintained with the Town of Indialantic.
   - Mayor Dave Berkman proclaimed May 12, 2021 "Garden Club by the Sea Day"; NGC District VI Park City Planting 2022 and Blue Star Marker 2022 awards.
6. Indialantic Living's "Play" page independently confirms Lily Park at 407 South Riverside Drive with a 6'x6' gazebo, sidewalk from the Magnolia Pedway to the gazebo, a bench, native plants, and a Blue Star Memorial Highway Marker.
7. "Pottuh" + "mothuh" → Lily Potter → Lily Park; flag = `lily_park` with the `idk{...}` wrapper.

## Corrections
- Flagpole is **25 ft** (hurricane-ready), not 50 ft.
- Donor is GATTO'S, not Gaffo's.

## Dead ends
- "Gatto's flagpole" alone gives no usable result; Gatto's site blocked.
- OSM park-name list of Brevard County does not contain Lily Park.

## Verification
- Cross-checked gardenclubbythesea.com (Beautification, Accomplishments, Blue Star), veronews.com 2019-11-28 Blue Star marker article, indialanticliving.com/play.
